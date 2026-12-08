# -*- coding: utf-8 -*-
"""fetch_data.py 단위 테스트 (네트워크 없이). 실행: pytest tests/

listing 픽스처는 FinanceData/fdr_krx_data_cache 실제 파일의 일부(37종목)예요.
같은 2026-10-29.csv 가 하루 세 번 덮어써진 버전을 그대로 잘라 왔습니다.
  2026-10-29_0544  장 시작 전 — 시가총액이 전부 빈 값
  2026-10-29_1319  장중 — 값은 차 있지만 장중 가격
  2026-10-29_1958  장 마감 후 — 최종본
"""
import collections
import datetime as dt
import json
import math
import re
import os
import sys

import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "listing")
KST = F.KST


def fixture(name):
    with open(os.path.join(FIX, name + ".csv"), encoding="utf-8") as f:
        return F.parse_listing_csv(f.read())


def at(d, hhmm):
    return dt.datetime.combine(d, dt.time(int(hhmm[:2]), int(hhmm[2:])), KST)


D28, D29, D30 = dt.date(2026, 10, 28), dt.date(2026, 10, 29), dt.date(2026, 10, 30)


def sources(files, commits):
    """files: {date: fixture name}, commits: {date: 'HHMM' or None}. 없는 날짜는 404."""
    def fetch_csv(d):
        return fixture(files[d]) if d in files else None

    def commit_kst(d):
        hm = commits.get(d)
        return at(d, hm) if hm else None
    return fetch_csv, commit_kst


# ── _fin ────────────────────────────────────────────────────
@pytest.mark.parametrize("x", [None, float("nan"), float("inf"), float("-inf"), np.float64("nan"),
                               "abc", "", "-", True, False, pd.NA, [1], {}])
def test_fin_rejects_non_numbers(x):
    assert F._fin(x) is None


@pytest.mark.parametrize("x,want", [(0, 0.0), (3, 3.0), (-1.5, -1.5), ("12.5", 12.5), (np.int64(7), 7.0),
                                    (np.float32(2.5), 2.5)])
def test_fin_keeps_finite_numbers(x, want):
    assert F._fin(x) == want


def test_nan_or_zero_is_still_nan():
    # 이 함정 때문에 2026-10 에 NaN 이 JSON 에 들어갔어요. _fin 은 막습니다.
    assert math.isnan(float("nan") or 0)
    assert F._fin(float("nan")) is None


# ── write_json ──────────────────────────────────────────────
def strict_load(path):
    def bad(tok):
        raise ValueError(tok)
    with open(path, encoding="utf-8") as f:
        return json.load(f, parse_constant=bad)


def test_write_json_replaces_nan_and_inf(tmp_path):
    p = str(tmp_path / "x.json")
    obj = {"a": float("nan"), "b": [1.0, float("inf"), {"c": float("-inf"), "d": np.float64("nan")}],
           "e": np.int64(5), "f": np.float64(1.25), "g": "NaN 은 글자로는 괜찮아요", "h": True, "i": None}
    n = F.write_json(p, obj)
    assert n == 4
    got = strict_load(p)  # NaN 이 남아 있으면 여기서 실패
    assert got == {"a": None, "b": [1.0, None, {"c": None, "d": None}], "e": 5, "f": 1.25,
                   "g": "NaN 은 글자로는 괜찮아요", "h": True, "i": None}
    with open(p, encoding="utf-8") as f:
        text = f.read()
    assert "NaN," not in text and "Infinity" not in text
    assert not os.path.exists(p + ".tmp")


def test_write_json_keeps_korean_and_compact(tmp_path):
    p = str(tmp_path / "k.json")
    F.write_json(p, {"nk": "삼성전자", "v": [1, 2]})
    with open(p, encoding="utf-8") as f:
        assert f.read() == '{"nk":"삼성전자","v":[1,2]}'


# ── 최종본 목록 고르기 ──────────────────────────────────────
def test_fixtures_are_what_they_claim():
    assert F.listing_cap_share(fixture("2026-10-29_0544")) == 0.0
    assert F.listing_cap_share(fixture("2026-10-29_1319")) == 1.0
    assert F.listing_cap_share(fixture("2026-10-29_1958")) == 1.0
    # 장중 파일과 최종본은 가격이 달라요 (그래서 '차 있음'만으로는 최종본을 알 수 없어요)
    a = fixture("2026-10-29_1319").set_index("Code")["Close"]
    b = fixture("2026-10-29_1958").set_index("Code")["Close"]
    assert (a != b).mean() > 0.5


def test_picks_final_1958_version():
    fetch, commit = sources({D29: "2026-10-29_1958", D28: "2026-10-28_1921"}, {D29: "1958", D28: "1921"})
    d, df, note, _ = F.pick_final_listing(D30, fetch, commit)
    assert d == D29 and "최종본" in note and "19:58" in note
    assert F.listing_cap_share(df) == 1.0


def test_skips_intraday_1319_version():
    fetch, commit = sources({D29: "2026-10-29_1319", D28: "2026-10-28_1921"}, {D29: "1319", D28: "1921"})
    d, _, _, notes = F.pick_final_listing(D30, fetch, commit)
    assert d == D28
    assert any("16시 전" in n for n in notes)


def test_1749_commit_counts_as_final_from_v17_5():
    # 4월 이후 거래일 5일에 하루꼴로 마지막 커밋이 16~18시 사이였어요. 16:00 부터 최종본으로 인정.
    fetch, commit = sources({D29: "2026-10-29_1958", D28: "2026-10-28_1921"}, {D29: "1749", D28: "1921"})
    d, _, note, _ = F.pick_final_listing(D30, fetch, commit)
    assert d == D29 and "17:49" in note
    fetch, commit = sources({D29: "2026-10-29_1958", D28: "2026-10-28_1921"}, {D29: "1559", D28: "1921"})
    assert F.pick_final_listing(D30, fetch, commit)[0] == D28


def test_skips_premarket_0544_version():
    fetch, commit = sources({D29: "2026-10-29_0544", D28: "2026-10-28_1921"}, {D29: "0544", D28: "1921"})
    d, _, _, notes = F.pick_final_listing(D30, fetch, commit)
    assert d == D28
    assert any("시가총액 0%" in n for n in notes)


def test_never_uses_today_even_if_final():
    # 오늘 날짜 파일은 아직 장이 안 끝났을 수 있어요. 항상 '오늘 이전'만.
    fetch, commit = sources({D30: "2026-10-29_1958", D29: "2026-10-29_1958"}, {D30: "1958", D29: "1958"})
    d, _, _, _ = F.pick_final_listing(D30, fetch, commit)
    assert d == D29


def test_weekend_files_are_skipped():
    mon, sun, sat, fri = dt.date(2026, 10, 26), dt.date(2026, 10, 25), dt.date(2026, 10, 24), dt.date(2026, 10, 23)
    fetch, commit = sources({sun: "2026-10-24_0444", sat: "2026-10-24_0444", fri: "2026-10-29_1958"},
                            {sun: "0444", sat: "0444", fri: "2251"})
    d, _, _, _ = F.pick_final_listing(mon, fetch, commit)
    assert d == fri


def test_commit_time_unknown_needs_next_trading_day_file():
    # 커밋 시각을 못 보면: 그 뒤 날짜에 시가총액이 찬 파일이 있어야만 '끝난 날'로 인정
    files = {D30: "2026-10-30_0549", D29: "2026-10-29_1958", D28: "2026-10-28_1921"}
    fetch, commit = sources(files, {})
    d, _, note, _ = F.pick_final_listing(dt.date(2026, 10, 31), fetch, commit)
    # 10/30 파일은 장 전(빈 값) → 10/29 는 확인 불가 → 10/28 (10/29 파일이 차 있으니 끝난 날)
    assert d == D28 and "확인 불가" in note
    files[D30] = "2026-10-29_1319"  # 다음 거래일 장중 파일이 생기면 10/29 도 인정
    d2, _, _, _ = F.pick_final_listing(dt.date(2026, 10, 31), fetch, commit)
    assert d2 == D29


def test_no_final_file_returns_none():
    fetch, commit = sources({D29: "2026-10-29_0544", D28: "2026-10-29_1319"}, {D29: "0544", D28: "1319"})
    d, df, note, _ = F.pick_final_listing(D30, fetch, commit)
    assert d is None and df is None and "최종본이 없어요" in note


def test_download_failure_is_logged_not_hidden():
    def fetch(d):
        if d == D29:
            raise RuntimeError("timeout")
        return fixture("2026-10-28_1921") if d == D28 else None
    d, _, _, notes = F.pick_final_listing(D30, fetch, lambda d: at(d, "1921"))
    assert d == D28
    assert any(n.startswith("!!") and "받기 실패" in n for n in notes)


# ── v17.5.4: 최종본 = 그날 KRX 마감 + 30분 (특별 거래시간 표 data/krx_special_sessions.csv) ──
CSAT, CSAT_PREV, CSAT_NEXT = dt.date(2026, 11, 19), dt.date(2026, 11, 18), dt.date(2026, 11, 20)
CSAT_NOTE = "2026-11-19 특별 거래시간(수능): 마감 16:30 → 최종본은 17:00 이후 커밋만"
SPECIAL_HEAD = "date,open,close,kind,reason,source\n"


def csat_sources(hm):
    """수능일(11/19 목, 10:00~16:30) 파일의 마지막 커밋이 hm, 전날(11/18)은 19:21 최종본."""
    return sources({CSAT: "2026-10-29_1958", CSAT_PREV: "2026-10-28_1921"}, {CSAT: hm, CSAT_PREV: "1921"})


def test_normal_day_cut_is_still_1600():
    # 표에 없는 보통 날은 v17.5 그대로: 15:59 는 아니고 16:00 부터 최종본
    sp = F.load_krx_special_sessions()
    assert D29 not in sp and F.listing_final_cut(D29, sp) == at(D29, "1600")
    files = {D29: "2026-10-29_1958", D28: "2026-10-28_1921"}
    d, _, _, notes = F.pick_final_listing(D30, *sources(files, {D29: "1559", D28: "1921"}))
    assert d == D28 and any("16시 전이라 최종본이 아님" in n for n in notes)
    assert not any("특별 거래시간" in n for n in notes)
    d, _, note, _ = F.pick_final_listing(D30, *sources(files, {D29: "1600", D28: "1921"}))
    assert d == D29 and "16:00 KST 커밋" in note


@pytest.mark.parametrize("hm", ["1610", "1659"])
def test_csat_day_commit_before_1700_is_not_final(hm):
    # 수능일은 16:30 마감이라 16:10 커밋은 아직 장중이에요. 고정 16:00 이면 장중 가격을 종가로 발행했을 거예요.
    d, _, _, notes = F.pick_final_listing(CSAT_NEXT, *csat_sources(hm))
    assert d == CSAT_PREV                      # 전날 최종본으로 물러나요 (관문의 '끝난 거래일 빠짐'이 발행을 막아요)
    assert CSAT_NOTE in notes
    assert any(n.startswith("2026-11-19 마지막 커밋") and "17시 전이라 최종본이 아님" in n for n in notes)


def test_csat_day_commit_at_1700_is_final():
    d, _, note, notes = F.pick_final_listing(CSAT_NEXT, *csat_sources("1700"))
    assert d == CSAT and "17:00 KST 커밋" in note and CSAT_NOTE in notes


def test_csat_rule_is_logged_with_its_close_time(monkeypatch, capsys):
    fetch, commit = csat_sources("1610")
    monkeypatch.setattr(F, "_fetch_listing_csv", fetch)
    monkeypatch.setattr(F, "_listing_commit_kst", commit)
    d, _ = F.load_kr_listing(CSAT_NEXT)
    out = capsys.readouterr().out
    assert d == CSAT_PREV and f"· {CSAT_NOTE}" in out and "17시 전이라 최종본이 아님" in out


def test_csat_day_as_previous_session_needs_1700_for_d1():
    files = {CSAT: "2026-10-29_1958", CSAT_PREV: "2026-10-28_1921"}
    for hm, want in (("1610", False), ("1659", False), ("1700", True)):
        ss, notes, final = F.kr_recent_sessions(CSAT_NEXT, *sources(files, {CSAT: hm, CSAT_PREV: "1921"}), n=5)
        # 최종본이 아닌 수능일 파일은 d1 만 비우는 게 아니라 가격 고정·거래대금에서도 빠져요 (장중 값이 종가 기록에 들지 않게)
        assert [d for d, _ in ss] == ([CSAT, CSAT_PREV] if want else [CSAT_PREV]) and final is want, hm
        assert f"직전 거래일 {CSAT_NOTE}" in notes, hm


def test_an_older_session_that_is_not_final_is_left_out_of_pinning_and_val20():
    # 기준일 이틀 앞(수능일)의 파일이 장중 커밋으로 끝났으면 그날 값은 가격 고정·거래대금에 쓰지 않고 크게 알려요
    nxt2 = dt.date(2026, 11, 23)                                          # 월요일 · 직전 거래일은 11-20(금)
    d20 = dt.date(2026, 11, 20)
    files = {d20: "2026-10-29_1958", CSAT: "2026-10-29_1958", CSAT_PREV: "2026-10-28_1921"}
    ss, notes, final = F.kr_recent_sessions(nxt2, *sources(files, {d20: "1930", CSAT: "1610", CSAT_PREV: "1921"}), n=5)
    assert [d for d, _ in ss] == [d20, CSAT_PREV] and final is True
    assert any(n.startswith("!! 2026-11-19 파일의 마지막 커밋이 11-19 16:10 KST") and "가격 고정·거래대금" in n for n in notes), notes
    ss, _, _ = F.kr_recent_sessions(nxt2, *sources(files, {d20: "1930", CSAT: "1700", CSAT_PREV: "1921"}), n=5)
    assert [d for d, _ in ss] == [d20, CSAT, CSAT_PREV]


def test_missing_special_sessions_table_stops_loudly(tmp_path):
    with pytest.raises((FileNotFoundError, RuntimeError)):
        F.load_krx_special_sessions(str(tmp_path / "nope.csv"))


class _Resp:
    def __init__(self, js, status=200):
        self._js, self.status_code = js, status

    def json(self):
        return self._js


def test_listing_commit_time_is_read_as_kst_for_that_file(monkeypatch):
    # GitHub 의 커밋 시각은 UTC: 07:59Z = 16:59 KST (수능일엔 아직 최종본이 아님) · 08:00Z = 17:00 KST (최종본)
    seen = []
    for utc, kst_hm, final in (("2026-11-19T07:59:00Z", (16, 59), False), ("2026-11-19T08:00:00Z", (17, 0), True)):
        def get(url, params=None, headers=None, timeout=None, utc=utc):
            seen.append(params)
            return _Resp([{"commit": {"committer": {"date": utc}}}])
        monkeypatch.setattr(F.requests, "get", get)
        ct = F._listing_commit_kst(CSAT)
        assert ct.utcoffset() == dt.timedelta(hours=9) and (ct.hour, ct.minute) == kst_hm, (utc, ct)
        assert (ct >= F.listing_final_cut(CSAT, F.load_krx_special_sessions())) is final, utc
    assert all(p and "2026-11-19" in p["path"] for p in seen), seen        # 그 날짜 파일의 커밋 (저장소 전체의 마지막 커밋이 아니라)


def test_explicit_table_drives_the_cut():
    # 표에 없는 날이 특별 거래시간이 되면 그 마감 + 30분 (16:15 마감 → 16:45)
    sp = {D29: {"open": dt.time(10), "close": dt.time(16, 15), "kind": "기타", "reason": "시험", "source": "시험"}}
    files = {D29: "2026-10-29_1958", D28: "2026-10-28_1921"}
    d, _, _, notes = F.pick_final_listing(D30, *sources(files, {D29: "1644", D28: "1921"}), special=sp)
    assert d == D28 and any("16시 45분 전" in n for n in notes)
    assert F.pick_final_listing(D30, *sources(files, {D29: "1645", D28: "1921"}), special=sp)[0] == D29


def test_special_session_table_is_reviewed_and_has_csat_2026():
    sp = F.load_krx_special_sessions()
    assert sp[CSAT]["open"] == dt.time(10) and sp[CSAT]["close"] == dt.time(16, 30) and sp[CSAT]["kind"] == "수능"
    assert sp[dt.date(2026, 1, 2)]["close"] == dt.time(15, 30)       # 연초 개장일: 늦게 열지만 마감은 같아요
    assert all(v["reason"] and v["source"] and v["close"] >= F.KRX_CLOSE for v in sp.values())


@pytest.mark.parametrize("row,why", [
    ("2026-11-19,10:00,16:30,수능,이유", "칸 5개"),
    ("2026-11-19,10:00,16:30,수능,이유,출처,더", "칸 7개"),
    ("2026/11/19,10:00,16:30,수능,이유,출처", "날짜는 YYYY-MM-DD"),
    ("2026-02-30,10:00,16:30,수능,이유,출처", "날짜는 YYYY-MM-DD"),
    ("2026-11-19,10시,16:30,수능,이유,출처", "시각은 HH:MM"),
    ("2026-11-19,10:00,25:00,수능,이유,출처", "시각은 HH:MM"),
    ("2026-11-19,16:30,10:00,수능,이유,출처", "개장이 마감보다 앞"),
    ("2026-11-19,10:00,14:30,수능,이유,출처", "보통 마감 15:30 보다 일러요"),     # 마감을 앞당기면 규칙이 느슨해져요
    ("2026-11-21,10:00,16:30,수능,이유,출처", "주말"),
    ("2026-01-02,10:00,15:30,연초 개장,이유,출처", "두 번"),
    ("2026-11-19,10:00,16:30,시험,이유,출처", "kind"),
    ("2026-11-19,10:00,16:30,수능,이유,", "reason·source"),
])
def test_broken_special_session_row_stops_loudly(tmp_path, row, why):
    p = tmp_path / "s.csv"
    p.write_text(SPECIAL_HEAD + "2026-01-02,10:00,15:30,연초 개장,이유,출처\n" + row + "\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match=f"s.csv 3번째 줄이 이상해요 \\(.*{why}"):
        F.load_krx_special_sessions(str(p))


def test_special_session_table_header_must_match(tmp_path):
    p = tmp_path / "s.csv"
    p.write_text("date,open,close,reason,source\n2026-11-19,10:00,16:30,이유,출처\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="머리줄"):
        F.load_krx_special_sessions(str(p))


# ── 종목 선정 ───────────────────────────────────────────────
def test_universe_is_top_by_market_cap():
    # 픽스처 37종목 중 한국전력(015760)이 시총 31위 → 상위 31개면 필수 종목이 다 들어와요
    u = F.select_kr_universe(fixture("2026-10-29_1958"), 31)
    assert len(u) == 31
    caps = pd.to_numeric(u["Marcap"]).tolist()
    assert caps == sorted(caps, reverse=True)
    assert u.iloc[0]["Code"] == "005930"
    assert set(F.MUST_KR) <= set(u["Code"])
    names = list(u["Name"].head(20))
    assert names != sorted(names)  # 가나다순이 아니어야 해요


def test_alphabetical_universe_fails_loudly():
    # 시가총액이 빈 파일 → 정렬이 안 되고 가나다순만 남는 2026-10 사고 재현
    blank = fixture("2026-10-29_0544").sort_values("Name")
    with pytest.raises(RuntimeError, match="꼭 있어야 할 종목"):
        F.select_kr_universe(blank, 10)


# ── 날짜는 한국 시간 ────────────────────────────────────────
def test_today_kst_uses_korean_date_not_utc():
    utc = dt.timezone.utc
    # 예약 실행 시각(UTC 21:30)은 한국으로는 이미 다음 날 06:30 이에요
    assert F.today_kst(dt.datetime(2026, 10, 29, 21, 30, tzinfo=utc)) == dt.date(2026, 10, 30)
    assert F.today_kst(dt.datetime(2026, 10, 29, 14, 59, tzinfo=utc)) == dt.date(2026, 10, 29)
    assert F.today_kst(dt.datetime(2026, 10, 29, 15, 0, tzinfo=utc)) == dt.date(2026, 10, 30)


def test_no_utc_today_left_in_pipeline():
    with open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8") as f:
        src = f.read()
    assert "date.today()" not in src


def test_only_write_json_writes_published_files():
    """data/corp/macro/disc.json 은 write_json 만 써요. json.dump 는 write_json 과 DART 캐시 저장 두 곳뿐."""
    import ast
    with open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    owners = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef,)):
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call) and getattr(sub.func, "attr", "") == "dump":
                    owners.append(node.name)
    assert sorted(owners) == ["save", "save_us_info", "write_json"]   # 캐시 파일 둘 + 발행 파일


# ── 워크플로 안전장치 ───────────────────────────────────────
def load_workflow():
    path = os.path.join(ROOT, ".github", "workflows", "update-data.yml")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    return text, yaml.safe_load(text)


def test_workflow_never_hides_failures():
    text, wf = load_workflow()
    assert "|| true" not in text
    assert "continue-on-error" not in text
    steps = wf["jobs"]["update"]["steps"]
    names = [s.get("name") or s.get("uses") for s in steps]
    # v17.6 3b: 발행 단계는 'data 브랜치에 올리기' 하나 (main 에 커밋하던 '커밋 & 푸시' 는 없어요 · 그 자리를 이어받아요)
    order = ["라이브러리 설치", "DART 캐시 불러오기", "데이터 수집", "DART 캐시 저장", "발행 관문 (validate_data.py)", "data 브랜치에 올리기"]
    assert "커밋 & 푸시" not in names
    idx = [names.index(n) for n in order]
    assert idx == sorted(idx), names                     # 스펙 H 순서
    by = dict(zip(names, steps))
    # always() 는 캐시 저장에만
    for n, st in by.items():
        if "always()" in str(st.get("if", "")):
            assert n == "DART 캐시 저장", n
    assert "if" not in by["발행 관문 (validate_data.py)"]          # 관문은 조건 없이 늘 실행
    assert by["data 브랜치에 올리기"]["if"].replace(" ", "") == "${{!inputs.dry_run&&steps.hold.outputs.hold!='true'}}"
    assert 'if [ "$GITHUB_REF" != "refs/heads/main" ]' in by["data 브랜치에 올리기"]["run"]
    assert "validate_data.py" in by["발행 관문 (validate_data.py)"]["run"]
    # 시험용 입력은 main 에서 거부
    guard = by["입력 확인"]["run"]
    assert 'refs/heads/main' in guard and 'DART_MODE" = "off"' in guard and "PREV_REF" in guard and "SELFTEST" in guard
    assert "exit 1" in guard
    # 입력: dry_run · dart(cache/full/off) · bootstrap 은 기본값이 꺼짐/cache
    inp = wf[True]["workflow_dispatch"]["inputs"]
    assert inp["dry_run"]["default"] is False and inp["bootstrap"]["default"] is False
    assert inp["dart"]["default"] == "cache" and inp["dart"]["options"] == ["cache", "full", "off"]
    assert inp["selftest"]["default"] == "none"
    # DART 캐시 키 (스펙 C · v19.1f 에 v3)
    assert by["DART 캐시 불러오기"]["with"]["restore-keys"].split() == ["dart-cache-v3-", "dart-cache-v2-"]
    assert by["DART 캐시 저장"]["with"]["key"].startswith("dart-cache-v3-${{ github.run_id }}")
    assert wf["jobs"]["update"]["timeout-minutes"] == 300
    assert "inputs.dry_run" in wf["concurrency"]["group"]
    assert wf["concurrency"]["cancel-in-progress"] is False


def test_pipeline_refuses_test_inputs_on_main(monkeypatch):
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    monkeypatch.setenv("BAEPSAE_SELFTEST", "corrupt-price")
    with pytest.raises(RuntimeError, match="main"):
        F.main()
    monkeypatch.delenv("BAEPSAE_SELFTEST")
    monkeypatch.setenv("DART_MODE", "off")
    with pytest.raises(RuntimeError, match="main"):
        F.main()


def test_sample_runs_only_as_dry_runs_off_main(monkeypatch):
    # 표본 실행은 DART 호출을 아끼는 시험용 — main 에서도, 발행하는 실행에서도 안 돼요
    monkeypatch.setenv("SAMPLE_KR", "400")
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    monkeypatch.setenv("DRY_RUN", "true")
    with pytest.raises(RuntimeError, match="시험 실행"):
        F.main()
    monkeypatch.setenv("GITHUB_REF", "refs/heads/claude/x")
    monkeypatch.setenv("DRY_RUN", "false")
    with pytest.raises(RuntimeError, match="시험 실행"):
        F.main()
    monkeypatch.setenv("SAMPLE_KR", "abc")
    with pytest.raises(RuntimeError, match="정수"):
        F.sample_size()


def test_sample_keeps_must_haves_and_top_caps():
    codes = [f"{i:05d}0" for i in range(1, 3000)] + list(F.MUST_KR) + list(F.SAMPLE_KEEP)
    df = pd.DataFrame({"Code": codes, "Marcap": range(len(codes), 0, -1)})
    got = set(F.sample_universe(df, 400)["Code"])
    assert set(F.MUST_KR) <= got and set(F.SAMPLE_KEEP) <= got and len(got) <= 400 + len(F.MUST_KR) + len(F.SAMPLE_KEEP)


def test_workflow_refuses_sample_on_main_and_outside_dry_runs():
    text, wf = load_workflow()
    assert "sample" in wf[True]["workflow_dispatch"]["inputs"] if True in wf else "sample" in wf["on"]["workflow_dispatch"]["inputs"]
    assert '[ "$SAMPLE_KR" != "0" ]' in text and '[ "$DRY_RUN" != "true" ]' in text


# ── v17.5: 공식 종가 · 시계열 자르기 ───────────────────────
def test_official_close_is_marcap_over_stocks_not_close_column():
    df = fixture("2026-10-29_1958").set_index("Code")
    row = df.loc["005930"]
    assert float(row["Close"]) == 230500                 # 저녁 파일의 Close = 시간외 가격
    assert F.kr_official_close(row) == 232000.0          # 시가총액 ÷ 상장주식수 = 공식 종가
    # 다음 날(10/30) 네이버의 '전일 대비' 기준가도 232,000 (220,500 + 11,500)
    assert F.kr_official_close({"Marcap": None, "Stocks": 10}) is None
    assert F.kr_official_close({"Marcap": float("nan"), "Stocks": 10}) is None


def series(pairs):
    return pd.Series([v for _, v in pairs], index=pd.to_datetime([d for d, _ in pairs]))


def test_cut_at_drops_bars_after_pxdate():
    px = series([("2026-10-28", 1), ("2026-10-29", 2), ("2026-10-30", 3)])
    assert list(F.cut_at(px, D29)) == [1, 2]


def test_pin_close_sets_pxdate_bar_to_official_close():
    px = series([("2026-10-28", 100.0), ("2026-10-29", 230500.0), ("2026-10-30", 220500.0)])
    out, how = F.pin_close(px, D29, 232000.0)
    assert how == "fixed" and out.index[-1] == pd.Timestamp(D29) and out.iloc[-1] == 232000.0 and len(out) == 2
    out, how = F.pin_close(px.iloc[:1], D29, 232000.0)
    assert how == "added" and out.iloc[-1] == 232000.0
    out, how = F.pin_close(series([("2026-10-29", 5.0)]), D29, 5.0)
    assert how == "same"


# ── v17.5: 시장별 팩터 · 단위 · 인기 목록 ─────────────────
def test_factors_are_ranked_within_one_market():
    kr = [{"t": f"K{i}", "cls": "kr", "cap": float(i + 1), "pbr": 1.0 + i, "mom": i, "roe": i, "vol": 10 + i} for i in range(10)]
    us = [{"t": f"U{i}", "cls": "us", "cap": 1000.0 * (i + 1), "pbr": 0.1, "mom": 99, "roe": 99, "vol": 1} for i in range(10)]
    with pytest.raises(ValueError, match="섞였어요"):
        F.add_percentiles(kr + us)
    F.add_percentiles(kr)
    assert kr[0]["pz"] == 90 and kr[-1]["pz"] == 0      # 한국 안에서 가장 작은 회사가 규모 점수 최고
    assert kr[0]["vz"] == 90                             # PBR 가장 낮음
    blank = [{"t": "A", "cls": "kr", "cap": None, "pbr": float("nan")}, {"t": "B", "cls": "kr", "cap": None, "pbr": None}]
    F.add_percentiles(blank)                             # 빈 열이 있어도 죽지 않아요
    assert "pz" not in blank[0] and "vz" not in blank[0]


def test_us_cap_and_val_are_in_won():
    cap, val = F.us_cap_val(4.0e12, 50_000_000, 230.0, 1333.3)   # 시총 4조 달러, 하루 5천만 주
    assert cap == round(4.0e12 * 1333.3 / 1e12, 3)               # 5,333.2 조원
    assert 5000 < cap < 5500
    assert val == round(50_000_000 * 230 * 1333.3 / 1e8, 1)      # 억원
    assert F.us_cap_val(None, None, 230.0, 1333.3) == (None, None)
    assert F.us_cap_val(float("nan"), 1, 1, 1333.3)[0] is None


def test_popular_is_ranked_per_market():
    kr = [{"t": "005930", "val": 20000.0}, {"t": "000660", "val": 15000.0}, {"t": "X", "val": None}]
    us = [{"t": "AAPL", "val": 160000.0}]
    assert F.popular_list(kr, us) == ["005930", "000660", "AAPL"]   # 미국 거래대금이 커도 한국이 앞


def test_us_bar_counts_only_after_new_york_close():
    utc = dt.timezone.utc
    # 한국 10:00 = 뉴욕 전날 21:00 → 그날 장은 끝남
    assert F.us_last_complete_day(dt.datetime(2026, 10, 30, 1, 0, tzinfo=utc)) == dt.date(2026, 10, 29)
    # 뉴욕 14:00 (장중) → 전날까지만
    assert F.us_last_complete_day(dt.datetime(2026, 10, 30, 18, 0, tzinfo=utc)) == dt.date(2026, 10, 29)
    # 뉴욕 17:00 → 오늘 봉도 완성
    assert F.us_last_complete_day(dt.datetime(2026, 10, 30, 21, 0, tzinfo=utc)) == dt.date(2026, 10, 30)


# ── v17.5: DART 캐시 ───────────────────────────────────────
def test_report_dates():
    assert F.report_deadline(2026, "11014") == dt.date(2026, 11, 14)
    assert F.report_deadline(2025, "11011") == dt.date(2026, 3, 31)
    assert F.report_period_end(2026, "11012") == dt.date(2026, 6, 30)


def test_dart_entry_due_rules():
    due = F.dart_entry_due
    today = dt.date(2026, 10, 27)
    assert due(None, 2026, "11014", today) is True                    # 처음
    assert due(None, 2026, "11014", dt.date(2026, 9, 30)) is False    # 분기가 안 끝남
    assert due({"st": "000", "at": "2026-01-01", "d": {}}, 2026, "11012", today) is False   # 찾은 건 확정
    assert due({"st": "000", "at": "2026-01-01", "d": {}}, 2026, "11012", today, revalidate=True) is True
    assert due({"st": "013", "at": "2026-10-25"}, 2026, "11014", today) is False   # 7일 안
    assert due({"st": "013", "at": "2026-10-20"}, 2026, "11014", today) is True    # 7일 지남
    assert due({"st": "013", "at": "2026-11-08"}, 2026, "11014", dt.date(2026, 11, 9)) is True   # 마감 주간엔 매일
    assert due({"st": "013", "at": "2026-11-16"}, 2026, "11014", dt.date(2026, 11, 17)) is False  # 마감+3일부턴 다시 7일


def fake_dart(statuses):
    """statuses: {(year, reprt, fs): status} — 없으면 013."""
    calls = []

    def get(self, endpoint, params, timeout=25):
        calls.append(params)
        st = statuses.get((int(params.get("bsns_year", 0)), params.get("reprt_code"), params.get("fs_div")), "013")
        with self.lock:
            self.status[st] += 1
            if st in F.DART_FATAL and not self.fatal:
                self.fatal = (st, "test")
        if st in F.DART_FATAL:
            return None
        return {"status": st, "list": [{"account_nm": "매출액", "sj_div": "IS", "thstrm_amount": "1e10"}]}
    return get, calls


def test_dart_cache_reuses_found_reports(tmp_path, monkeypatch):
    get, calls = fake_dart({(2026, "11012", "CFS"): "000"})
    monkeypatch.setattr(F.DartClient, "get", get)
    path = str(tmp_path / "c.json.gz")
    c = F.DartClient("k", today=dt.date(2026, 10, 31), path=path)
    assert F.dart_quarter(c, "C1", 2026, "11012")["rev"] == 100.0
    assert F.dart_quarter(c, "C1", 2026, "11014") is None             # 아직 안 냄 (CFS·OFS 둘 다 013)
    n = len(calls)
    c.save()
    c2 = F.DartClient("k", today=dt.date(2026, 11, 1), path=path)
    assert F.dart_quarter(c2, "C1", 2026, "11012")["rev"] == 100.0
    assert F.dart_quarter(c2, "C1", 2026, "11014") is None
    assert len(calls) == n                                            # 다음 날엔 호출 0번
    assert c2.cache_hits >= 2


def test_dart_quota_exceeded_fails_loudly(tmp_path, monkeypatch):
    get, _ = fake_dart({(2026, "11012", "CFS"): "020"})
    monkeypatch.setattr(F.DartClient, "get", get)
    c = F.DartClient("k", today=dt.date(2026, 10, 31), path=str(tmp_path / "c.json.gz"))
    assert F.dart_quarter(c, "C1", 2026, "11012") is None
    with pytest.raises(RuntimeError, match="일일 한도 초과"):
        c.raise_if_fatal()
    assert "020" in c.summary()


def test_dart_full_only_once_per_kst_day(tmp_path, monkeypatch):
    path = str(tmp_path / "c.json.gz")
    c = F.DartClient("k", mode="full", today=dt.date(2026, 10, 31), path=path)
    c.save()
    with pytest.raises(RuntimeError, match="하루 한 번"):
        F.DartClient("k", mode="full", today=dt.date(2026, 10, 31), path=path)
    F.DartClient("k", mode="full", today=dt.date(2026, 11, 1), path=path)   # 다음 날은 괜찮아요


def test_current_quarter_needs_seventy_percent():
    assert F.pick_current_quarter([("11014", 0.64), ("11012", 0.98)]) == "11012"
    assert F.pick_current_quarter([("11014", 0.70)]) == "11014"
    assert F.pick_current_quarter([("11013", 0.2)]) is None


# ── v17.5 리뷰 반영: 계절별 TTM · 오류 내성 · 캐시 저장 · 재확인 ────
def fake_calendar_dart(n=300, filers=0.8):
    """사업보고서는 모두 3/25 에, 분기보고서는 상위 80% 기업이 마감 5일 전에 내는 가짜 DART."""
    def rows(amount):
        return [{"account_nm": "매출액", "sj_div": "IS", "thstrm_amount": str(amount), "frmtrm_amount": str(amount * 0.9),
                 "bfefrmtrm_amount": str(amount * 0.8), "thstrm_add_amount": str(amount)},
                {"account_nm": "당기순이익", "sj_div": "IS", "thstrm_amount": str(amount / 10), "frmtrm_amount": "1",
                 "bfefrmtrm_amount": "1", "thstrm_add_amount": str(amount / 10)},
                {"account_nm": "자본총계", "sj_div": "BS", "thstrm_amount": str(amount * 5)},
                {"account_nm": "부채총계", "sj_div": "BS", "thstrm_amount": str(amount * 2)}]

    def get(self, endpoint, params, timeout=25):
        i = int(params["corp_code"][1:])
        y, r, fs = int(params["bsns_year"]), params["reprt_code"], params.get("fs_div")
        filed = False
        if endpoint.startswith("fnltt") and fs == "CFS":
            if r == "11011":
                filed = self.today >= dt.date(y + 1, 3, 25)
            else:
                filed = i < n * filers and self.today >= F.report_deadline(y, r) - dt.timedelta(days=5)
        st = "000" if filed else "013"
        with self.lock:
            self.status[st] += 1
        return {"status": st, "list": rows(1e11) if filed else []}
    return get


def run_enrich(monkeypatch, tmp_path, today, n=300):
    monkeypatch.setattr(F.DartClient, "get", fake_calendar_dart(n))
    monkeypatch.setattr(F, "dart_corp_map", lambda client: {f"{i:06d}": f"C{i}" for i in range(n)})
    stocks = [{"t": f"{i:06d}", "cls": "kr", "cap": float(n - i), "shr": 1_000_000, "price": 10000.0} for i in range(n)]
    c = F.DartClient("k", today=today, path=str(tmp_path / f"{today}.json.gz"))
    _, fin = F.enrich_with_dart(stocks, c)
    return collections.Counter(v.get("bq") for v in fin.values())


@pytest.mark.parametrize("today,want", [
    (dt.date(2026, 10, 30), {"2026.2Q": 240}),      # 2Q 가 현재 분기, 안 낸 20% 는 표시 없음
    (dt.date(2027, 2, 1), {"2026.3Q": 240}),        # 사업보고서 전: 2025 연간 + 2026 3Q 누적
    (dt.date(2027, 4, 10), {"2026.4Q": 300}),       # 봄: 2026 사업보고서가 곧 최근 4개 분기 (예전엔 0곳 → 검증 실패)
    (dt.date(2027, 5, 13), {"2027.1Q": 240}),       # 1Q 70% 넘음 → 1Q 기준
])
def test_ttm_basis_through_the_year(monkeypatch, tmp_path, today, want):
    got = run_enrich(monkeypatch, tmp_path, today)
    got.pop(None, None)
    assert dict(got) == want


def test_one_bad_company_does_not_stop_the_run(monkeypatch, tmp_path):
    base = fake_calendar_dart()

    def get(self, endpoint, params, timeout=25):
        j = base(self, endpoint, params, timeout)
        if params["corp_code"] == "C7" and j["list"]:
            j["list"][0]["thstrm_amount"] = "-5"        # 음수 매출 → 예전엔 복소수 TypeError
        return j
    monkeypatch.setattr(F.DartClient, "get", get)
    monkeypatch.setattr(F, "dart_corp_map", lambda client: {f"{i:06d}": f"C{i}" for i in range(20)})
    stocks = [{"t": f"{i:06d}", "cls": "kr", "cap": float(20 - i), "shr": 1000, "price": 1.0} for i in range(20)]
    c = F.DartClient("k", today=dt.date(2026, 10, 30), path=str(tmp_path / "c.json.gz"))
    _, fin = F.enrich_with_dart(stocks, c)
    assert len(fin) >= 19


def test_parse_error_is_counted_not_cached(tmp_path, monkeypatch):
    monkeypatch.setattr(F.DartClient, "get", lambda self, e, p, timeout=25: {"status": "000", "list": [{}]})
    c = F.DartClient("k", today=dt.date(2026, 10, 30), path=str(tmp_path / "c.json.gz"))

    def boom(rows):
        raise ValueError("이상한 응답")
    assert c.report("x", "C1", 2026, "11012", "CFS", boom) is None
    assert c.parse_errors["ValueError"] == 1 and "해석 오류" in c.summary()
    assert "C1|2026|11012|CFS" not in c.entries


def test_parallel_cache_saves_never_corrupt_the_file(tmp_path):
    import gzip
    import threading as th
    c = F.DartClient("k", today=dt.date(2026, 10, 30), path=str(tmp_path / "c.json.gz"))
    c.entries = {f"K{i}": {"st": "000", "at": "2026-10-30", "d": {"rev": [float(i)] * 50}} for i in range(3000)}
    ts = [th.Thread(target=c.save) for _ in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    with gzip.open(str(tmp_path / "c.json.gz"), "rt", encoding="utf-8") as f:
        assert len(json.load(f)["entries"]) == 3000


def test_revalidation_only_for_used_entries_within_budget(tmp_path, monkeypatch):
    calls = []

    def get(self, endpoint, params, timeout=25):
        calls.append(params["corp_code"])
        with self.lock:
            self.status["000"] += 1
        return {"status": "000", "list": [{"account_nm": "매출액", "sj_div": "IS", "thstrm_amount": "1"}]}
    monkeypatch.setattr(F.DartClient, "get", get)
    monkeypatch.setattr(F, "DART_REVALIDATE_PER_RUN", 2)
    c = F.DartClient("k", today=dt.date(2026, 10, 30), path=str(tmp_path / "c.json.gz"))
    old = {"st": "000", "at": "2026-06-01", "d": {"rev": 9.0}}
    c.entries = {f"C{i}|2026|11012|CFS": dict(old) for i in range(5)}
    c.entries["GONE|2020|11012|CFS"] = dict(old)                 # 더는 쓰지 않는 항목은 재확인하지 않아요
    for i in range(5):
        c.report("x", f"C{i}", 2026, "11012", "CFS", F.parse_dart_quarter)
    c.report("x", "C0", 2026, "11012", "CFS", F.parse_dart_quarter)   # 같은 실행에서 두 번째는 다시 안 물어요
    assert calls == ["C0", "C1"]
    assert c.revalidated == 2 and c.entries["GONE|2020|11012|CFS"]["at"] == "2026-06-01"


# ── v17.5: 미국 상세 정보 보관 · ECOS 장애 때 지난 커브 ─────────────
def test_us_info_rescaled_to_todays_price():
    info = {"shortName": "Apple Inc.", "sector": "Technology", "industry": "Consumer Electronics",
            "trailingPE": 30.0, "priceToBook": 40.0, "marketCap": 4.0e12, "dividendYield": 0.5,
            "averageVolume": 5e7, "longBusinessSummary": "Makes phones.", "returnOnEquity": float("nan")}
    rec = {"t": "AAPL", "nk": "AAPL", "price": 220.0}
    assert F.apply_us_info(rec, info, px_then=200.0, fx=1333.3) is True
    assert rec["nk"] == "Apple Inc." and rec["de"] == "Makes phones."
    assert rec["per"] == 33.0 and rec["pbr"] == 44.0                  # 가격 10% 오름 → 10% 높게
    assert rec["cap"] == round(4.0e12 * 1.1 * 1333.3 / 1e12, 3)
    assert rec["dy"] == round(0.5 / 1.1, 2)                          # 0.5% → 가격이 오르면 낮아져요 (100배 아님)
    r2 = {"t": "X", "price": 10.0}
    F.apply_us_info(r2, {"shortName": "X", "dividendYield": 0.31}, 10.0, 1333.3)
    assert r2["dy"] == 0.31                                          # 애플이 31% 로 나오던 버그
    r3 = {"t": "Y", "price": 10.0}
    F.apply_us_info(r3, {"shortName": "Y", "dividendYield": 45.0}, 10.0, 1333.3)
    assert "dy" not in r3
    assert "roe" not in rec                                          # NaN 은 버려요
    assert F.apply_us_info({"t": "X", "price": 1.0}, {}, None, 1333.3) is False


def test_us_info_cache_refresh_and_max_age(tmp_path, monkeypatch):
    path = str(tmp_path / "us.json.gz")
    F.save_us_info({"AAPL": {"at": "2026-10-29", "px": 1.0, "info": {"shortName": "Apple", "trailingPE": float("nan")}}}, path)
    back = F.load_us_info(path)                                       # NaN 이 있어도 저장·읽기가 돼요
    assert back["AAPL"]["info"]["shortName"] == "Apple" and back["AAPL"]["info"]["trailingPE"] is None
    assert F.US_INFO_FRESH_DAYS == 3 and F.US_INFO_MAX_AGE_DAYS == 14


def test_ecos_outage_keeps_last_published_curve(tmp_path):
    prev = {"curve": {"tenors": [3, 10], "now": [3.1, 4.0], "ago": [3.0, 3.5], "date": "2026-10-29"},
            "sprKr": {"m": ["26.10"], "v": [0.9]}, "credit": {"now": 0.7}, "g10": {"kr": {"m": ["26.10"], "v": [4.0]}}}
    p = tmp_path / "macro.json"
    p.write_text(json.dumps(prev), encoding="utf-8")
    out, g10 = {"curve": None, "sprKr": None, "tenor": None, "credit": None}, {}
    F.keep_prev_ecos(out, g10, path=str(p))
    assert out["curve"]["date"] == "2026-10-29" and out["ecosKept"] is True   # 날짜는 옛 날짜 그대로
    assert g10["kr"]["v"] == [4.0]
    out2 = {"curve": None}
    F.keep_prev_ecos(out2, {}, path=str(tmp_path / "없음.json"))
    assert out2["curve"] is None


def test_workflow_pins_runner_and_current_action_majors():
    text, wf = load_workflow()
    assert wf["jobs"]["update"]["runs-on"] == "ubuntu-24.04"      # ubuntu-latest 가 몰래 바뀌지 않게
    uses = [s["uses"] for s in wf["jobs"]["update"]["steps"] if "uses" in s]
    # 2026-11-12 (Jack): 발행 전 화면 검사가 node(setup-node)와 브라우저 보관본(cache restore · save 한 쌍 더)을 써요 (tests/test_screen_check.py)
    assert sorted(uses) == sorted(["actions/checkout@v7", "actions/setup-python@v7", "actions/cache/restore@v6",
                                   "actions/cache/save@v6", "actions/upload-artifact@v7",
                                   "actions/setup-node@v7", "actions/cache/restore@v6", "actions/cache/save@v6"])


# ── 배당: 모르면 빈 칸, 배당이 없으면 0 (PR #4 리뷰 3번 · v17.5.1 추가 6) ──────────
# v17.5.1 정정: DART 배당 표의 '-' 는 '배당 없음'이에요. 삼성바이오로직스(배당한 적 없음)의 2025년 사업보고서가
# 주당 현금배당금 '-', '-', '-' 로 나와요 (2026-11-01 확인). 예전 테스트는 '-' 를 '모름'으로 봐서 배당 안 하는 회사가
# '–' 로 보였어요. '모름'은 표에 그 줄이 아예 없을 때예요.
def test_dart_dividend_dash_means_no_dividend_and_missing_row_is_unknown():
    rows = [{"stock_knd": "보통주", "se": "현금배당수익률(%)", "thstrm": "-", "frmtrm": "-", "lwfr": "-"},
            {"stock_knd": "보통주", "se": "주당 현금배당금(원)", "thstrm": "-", "frmtrm": "-", "lwfr": "-"}]
    assert F.parse_dart_dividend(rows) == {"dy": 0.0, "dps": 0.0, "dps3": [0.0, 0.0, 0.0]}
    rows = [{"stock_knd": "보통주", "se": "현금배당수익률(%)", "thstrm": "0", "frmtrm": "0", "lwfr": "0"}]
    assert F.parse_dart_dividend(rows) == {"dy": 0.0}               # 주당 배당금 줄이 없으면 그건 모름
    assert F.parse_dart_dividend([]) == {}                            # 표가 없으면 둘 다 모름
    rows = [{"stock_knd": "보통주", "se": "현금배당수익률(%)", "thstrm": "2.35"},
            {"stock_knd": "보통주", "se": "주당 현금배당금(원)", "thstrm": "1,444", "frmtrm": "1,444", "lwfr": "1,444"}]
    got = F.parse_dart_dividend(rows)
    assert got["dy"] == 2.35 and got["dps"] == 1444


def test_dart_dividend_first_payment_keeps_earlier_zero_years():
    # 알테오젠 2025: 처음 배당 371원, 그 전 두 해는 '-' (배당 없음)
    rows = [{"stock_knd": "보통주", "se": "주당 현금배당금(원)", "thstrm": "371", "frmtrm": "-", "lwfr": "-"},
            {"stock_knd": "상환전환우선주", "se": "주당 현금배당금(원)", "thstrm": "999", "frmtrm": "-", "lwfr": "-"}]
    assert F.parse_dart_dividend(rows) == {"dps": 371.0, "dps3": [371.0, 0.0, 0.0]}


def test_dart_dividend_table_without_share_class_is_read():
    # HLB 2025: 종류 칸이 '-' (종류 구분 없는 표) — 예전엔 '보통주'가 아니라며 건너뛰어 '모름'이 됐어요
    rows = [{"stock_knd": "-", "se": "주당 현금배당금(원)", "thstrm": "-", "frmtrm": "-", "lwfr": "-"},
            {"stock_knd": "-", "se": "현금배당수익률(%)", "thstrm": "-", "frmtrm": "-", "lwfr": "-"}]
    assert F.parse_dart_dividend(rows) == {"dps": 0.0, "dps3": [0.0, 0.0, 0.0], "dy": 0.0}


def test_dividend_cache_tag_changed_with_the_new_reading():
    # 해석이 바뀌면 캐시에 남은 옛 해석을 쓰면 안 돼요 — 배당 항목만 새 태그로 다시 받아요
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    assert '"11011", "DIV2", parse_dart_dividend' in src and '"11011", "DIV", parse_dart_dividend' not in src


def test_unknown_korean_dividend_yield_is_not_written_as_zero():
    # fetch_korea 는 네트워크가 필요해서, 레코드를 만드는 그 한 줄을 직접 확인해요 (예전: "else 0.0")
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    lines = [ln for ln in src.splitlines() if '"dy": round(dyv' in ln]
    assert len(lines) == 1 and "else None" in lines[0] and "else 0" not in lines[0], lines


# ── v17.5.1: 설명 열 · d1 · val20 · etf · fy · idxHist ────────────────────────
def test_description_uses_industry_and_products_columns():
    # KRX-DESC: Sector = 소속부(코스피는 빈 칸), Industry = 업종, Products = 주요제품 (2026-11-01 확인)
    dk = F.kr_desc_text("통신 및 방송 장비 제조업", "반도체 제조(메모리) 제품 등", "KOSPI", 1300.0)
    assert dk == "통신 및 방송 장비 제조업 · 주요제품: 반도체 제조(메모리) 제품 등 · KOSPI 상장 · 시가총액 1,300.0조원"


@pytest.mark.parametrize("bad", [None, float("nan"), "nan", "NaN", "None", "-", "－", "  "])
def test_description_skips_blank_and_nan_parts(bad):
    dk = F.kr_desc_text(bad, bad, bad, 0.5)
    assert dk == "시가총액 5,000억원" and "nan" not in dk


def test_description_never_shows_market_section_in_industry_slot():
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    assert 'r.get("Sector"' not in src          # 소속부(Sector)를 업종으로 읽던 줄이 없어야 해요


def _listing(rows):
    return pd.DataFrame(rows, columns=["Code", "Name", "Marcap", "Stocks", "Amount"])


def test_d1_and_val20_from_previous_final_files():
    cur = _listing([["005930", "삼성전자", 225000 * 100, 100, 9e11], ["999990", "신규", 30000 * 10, 10, 1e9]])
    prev = _listing([["005930", "삼성전자", 232000 * 100, 100, 8e11], ["999990", "신규", 10000 * 10, 10, 1e9]])
    older = [(D28 - dt.timedelta(days=i), _listing([["005930", "삼성전자", 230000 * 100, 100, 7e11]])) for i in range(9)]
    d1, v20, cnt = F.kr_d1_val20(cur, [(D29, prev)] + older, prev_final=True)
    assert d1["005930"] == round((225000 / 232000 - 1) * 100, 2)       # −3.02%
    assert "999990" not in d1 and cnt["d1 범위 밖 → 빈 칸"] == 1        # +200% (신규 상장·분할) → 빈 칸
    assert v20["005930"] == round((9e11 + 8e11 + 9 * 7e11) / 11 / 1e8, 1)
    assert "999990" not in v20 and cnt["val20 날짜 부족 → 빈 칸"] == 1  # 이틀뿐


def test_d1_is_blank_when_previous_file_is_not_final():
    cur = _listing([["005930", "삼성전자", 225000 * 100, 100, 9e11]])
    prev = _listing([["005930", "삼성전자", 232000 * 100, 100, 8e11]])
    d1, _, _ = F.kr_d1_val20(cur, [(D29, prev)], prev_final=False)
    assert d1 == {}


def test_previous_session_must_match_the_kospi_calendar():
    # 리뷰 1번: 10/29 파일이 없으면 10/28 파일이 '직전'으로 잡혀요 → KOSPI 의 직전 거래일(10/29)과 달라서 d1 을 비워요
    idx = pd.to_datetime(["2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30"])
    assert F.kr_prev_session(D30, idx) == D29
    fetch_csv, commit_kst = sources({D28: "2026-10-28_1921"}, {D28: "1921"})
    ss, notes, final = F.kr_recent_sessions(D30, fetch_csv, commit_kst, n=5)
    assert [d for d, _ in ss] == [D28] and final is True
    assert F.prev_session_ok(ss, final, F.kr_prev_session(D30, idx)) is False
    fetch_csv, commit_kst = sources({D29: "2026-10-29_1958", D28: "2026-10-28_1921"}, {D29: "1958", D28: "1921"})
    ss, _, final = F.kr_recent_sessions(D30, fetch_csv, commit_kst, n=5)
    assert F.prev_session_ok(ss, final, D29) is True


def test_recent_naver_bars_are_pinned_to_official_closes():
    idx = pd.to_datetime(["2026-10-27", "2026-10-28", "2026-10-29"])
    px = pd.Series([181400.0, 100.0, 200.0], index=idx)           # 10/27 네이버 181,400 (공식 174,300)
    off = {pd.Timestamp("2026-10-27"): {"035420": 174300.0}, pd.Timestamp("2026-10-26"): {"035420": 1.0}}
    got, n = F.pin_recent(px, off, "035420")
    assert n == 1 and got.loc["2026-10-27"] == 174300.0 and px.loc["2026-10-27"] == 181400.0   # 원본은 그대로, 없는 날은 안 넣어요


def test_word_cut_never_leaves_a_fragment_like_nan():
    text = "Leading maker of advanced nanometer chips and null-modem cables for industry."
    cut = F.cut_words(text, 31)
    assert cut == "Leading maker of advanced" and not re.search(r"(?<![A-Za-z])nan(?![A-Za-z])", cut)
    assert F.cut_words("short text", 400) == "short text"


def test_us_d1_only_when_last_bar_is_the_us_date():
    idx = pd.to_datetime(["2026-10-29", "2026-10-30"])
    px = pd.Series([100.0, 103.0], index=idx)
    assert F.us_d1(px, D30) == 3.0
    assert F.us_d1(px, dt.date(2026, 10, 31)) is None          # 거래 정지로 낡은 봉
    assert F.us_d1(px.iloc[:1], D30) is None


def test_us_own_date_is_set_only_when_the_last_bar_is_not_the_us_date():
    idx = pd.to_datetime(["2026-11-04", "2026-11-05", "2026-11-06"])
    px = pd.Series([1.0, 2.0, 3.0], index=idx)
    assert F.us_own_date(px, dt.date(2026, 11, 6)) is None                     # 기준일 봉 → 칸 없음
    assert F.us_own_date(px.iloc[:2], dt.date(2026, 11, 6)) == "2026-11-05"    # 야후가 11-06 봉을 빠뜨림 → 자기 날짜


def test_market_holidays_table_is_read_strictly():
    hol = F.load_market_holidays()
    assert hol["end"].month == 12 and hol["end"].day == 31 and hol["end"] >= dt.date(2027, 12, 31)   # 해 단위 · 다음 해를 더해도 그대로
    assert dt.date(2026, 11, 26) in hol["US"] and dt.date(2026, 11, 26) not in hol["KR"]       # 추수감사절
    assert dt.date(2026, 12, 31) in hol["KR"] and dt.date(2026, 12, 31) not in hol["US"]       # 한국거래소 연말 휴장
    assert dt.date(2026, 7, 17) in hol["KR"] and dt.date(2026, 6, 3) in hol["KR"]              # 2026 KOSPI 일봉으로 확인한 날


@pytest.mark.parametrize("line, said", [
    ("2026-11-07,KR,토요일,x", "주말"),
    ("2026-11-26,US,Thanksgiving Day,again", "두 번"),
    ("2026-11-09,JP,x,y", "market"),
    ("2026-11-09,KR,이름,", "출처"),
    ("2026/11/09,KR,x,y", "YYYY-MM-DD"),
    ("2026-11-09,KR,x,y,z", "칸"),
])
def test_market_holidays_refuses_odd_rows(tmp_path, line, said):
    src = open(F.MARKET_HOLIDAYS_PATH, encoding="utf-8").read()
    p = tmp_path / "h.csv"
    p.write_text(src + line + "\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match=said):
        F.load_market_holidays(str(p))
    p.write_text("".join(l for l in src.splitlines(True) if not (l.startswith("2027") and ",US," in l)), encoding="utf-8")
    with pytest.raises(RuntimeError, match="해마다"):                   # 2027 미국 줄이 빠진 표 → 해가 빈 채로 덮지 않아요
        F.load_market_holidays(str(p))
    keep = [l for l in src.splitlines(True) if not l.startswith("2027") or ",US," not in l] + \
        [l for l in src.splitlines(True) if l.startswith("2027") and ",US," in l][:3]
    p.write_text("".join(keep), encoding="utf-8")
    with pytest.raises(RuntimeError, match="8일보다 적어요"):            # 2027 미국 줄이 세 개뿐 → 반쯤 적은 해
        F.load_market_holidays(str(p))


@pytest.mark.parametrize("px, usd, want", [
    ("2026-11-06", "2026-11-06", "2026-11-10"),   # 금요일 발행본 → 다음은 화요일 아침 (주말·월요일은 조용)
    ("2026-11-09", "2026-11-09", "2026-11-11"),   # 평일
    ("2026-11-25", "2026-11-25", "2026-11-27"),   # 추수감사절(미국 11-26 휴장)에도 한국 11-26 종가가 금요일에
    ("2026-11-26", "2026-11-25", "2026-11-28"),   # 그다음: 한국 금 · 미국 금(조기 폐장) → 토요일
    ("2026-12-24", "2026-12-24", "2026-12-29"),   # 성탄절(둘 다 휴장) + 주말 → 화요일
    ("2026-12-30", "2026-12-30", "2027-01-01"),   # 한국 연말 휴장 12-31 · 미국 12-31 은 열림 → 1월 1일 아침에 미국 종가
    ("2026-12-30", "2026-12-31", "2027-01-05"),   # 그다음: 둘 다 1월 4일(월) → 화요일
    ("2027-02-05", "2027-02-05", "2027-02-09"),   # 설 연휴(한국 2-8·2-9) · 미국 2-8 열림 → 2-9
    ("2027-01-15", "2027-01-15", "2027-01-19"),   # 미국만 쉬는 월요일(MLK 1-18) · 한국 1-18 열림 → 1-19
    ("2027-02-26", "2027-02-26", "2027-03-02"),   # 한국만 쉬는 월요일(삼일절 3-1) · 미국 3-1 열림 → 3-2
    ("2027-03-25", "2027-03-25", "2027-03-27"),   # 미국 성금요일(3-26) · 한국 3-26 열림 → 3-27(토)
    ("2027-09-13", "2027-09-13", "2027-09-15"),   # 추석(한국 9-14~16) · 미국 9-14 열림 → 9-15
    ("2027-09-17", "2027-09-16", "2027-09-18"),   # 그다음: 한국 9-17(금) · 미국 9-17 → 9-18(토)
])
def test_next_publish_follows_both_calendars(px, usd, want):
    hol = F.load_market_holidays()
    got = F.next_publish(dt.date.fromisoformat(px), dt.date.fromisoformat(usd), hol)
    assert got.isoformat() == want and got.weekday() in (1, 2, 3, 4, 5)       # 늘 화~토
    assert F.stale_after(got) == f"{want}T16:47:00+09:00"


def test_next_publish_beyond_the_table_uses_weekdays_and_never_stops_the_run():
    """Jack (2026-11-07): 표는 '늦음' 경고 시각에만 써요 — 모자라도 멈추지 않고 평일 규칙으로 (경고가 일찍 뜰 수는 있어도 늦지 않아요)."""
    hol = F.load_market_holidays()
    end = hol["end"]
    after = end + dt.timedelta(days=30)
    while after.weekday() != 4:                     # 표 밖의 금요일
        after += dt.timedelta(days=1)
    assert F.next_publish(after, after, hol) == after + dt.timedelta(days=4)           # 금 → 화 (평일 규칙)
    none = {"KR": {}, "US": {}, "start": None, "end": None}                             # 표를 못 읽었을 때
    assert F.next_publish(dt.date(2026, 11, 25), dt.date(2026, 11, 25), none) == dt.date(2026, 11, 27)
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    i = src.index("    try:                                  # 휴장일 표도 (v19.1c)")
    assert "raise" not in src[i:i + 900] and "except Exception as e:" in src[i:i + 900]   # 시작할 때 멈추지 않아요


def test_next_publish_agrees_with_the_gates_own_calculation_everywhere():
    """파이프라인과 관문이 따로 구현한 예정일이 표가 덮는 모든 날짜 쌍(10일 안)에서 같아요."""
    import validate_data as V
    hol = F.load_market_holidays()
    vhol, vend = V.load_holidays()
    none_f, none_v = {"KR": {}, "US": {}, "start": None, "end": None}, {"KR": set(), "US": set(), "start": None}
    short_end = dt.date(hol["start"].year, 12, 31)                           # 첫 해만 있는 표
    short_f = {"KR": {d: n for d, n in hol["KR"].items() if d <= short_end}, "US": {d: n for d, n in hol["US"].items() if d <= short_end},
               "start": hol["start"], "end": short_end}
    short_v = {"KR": {d for d in vhol["KR"] if d <= short_end}, "US": {d for d in vhol["US"] if d <= short_end}, "start": vhol["start"]}
    d = hol["start"]
    n = 0
    while d <= hol["end"]:
        for lag in range(0, 11):
            u = d - dt.timedelta(days=lag)
            for px, usd in ((d, u), (u, d)):
                f = F.next_publish(px, usd, hol)                       # 예외 없이 (표 밖은 평일 규칙)
                assert f == V.expected_next_pub(px, usd, vhol, vend), (px, usd)
                for fh, vh, ve in ((none_f, none_v, None), (short_f, short_v, short_end)):   # 표가 없거나 짧을 때도 같고, 늦지 않아요
                    g = F.next_publish(px, usd, fh)
                    assert g == V.expected_next_pub(px, usd, vh, ve) and g <= f, (px, usd)
                n += 1
        d += dt.timedelta(days=1)
    assert n > 10000


def test_us_d1_is_blank_on_a_broken_previous_bar_and_fetch_drops_that_stock():
    idx = pd.to_datetime(["2026-11-05", "2026-11-06"])
    assert F.us_d1(pd.Series([0.0, 3.0], index=idx), dt.date(2026, 11, 6)) is None          # 0 으로 나누지 않아요
    assert F.us_d1(pd.Series([float("inf"), 3.0], index=idx), dt.date(2026, 11, 6)) is None
    assert F.us_own_date(pd.Series([0.0, 3.0], index=idx), dt.date(2026, 11, 6)) is None   # 날짜는 기준일 → fetch_us 가 빼요
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    assert "if us_d1(px, us_px_date) is None and us_own_date(px, us_px_date) is None:\n                bad_bar.append(sym)" in src


def test_stale_time_follows_the_last_scheduled_start_of_the_daily_run():
    """앱의 '늦음' 시각은 그날 마지막 정해진 시각 실행 + 2시간 — workflow 를 바꾸면 이 값도 같이 바꿔야 해요."""
    import yaml
    import validate_data as V
    with open(os.path.join(ROOT, ".github", "workflows", "update-data.yml"), encoding="utf-8") as f:
        crons = [c["cron"] for c in yaml.safe_load(f)[True]["schedule"]]
    kst = [((int(c.split()[1]) * 60 + int(c.split()[0])) + 9 * 60) % (24 * 60) for c in crons]
    last = max(kst)
    assert (F.LAST_RETRY_KST.hour * 60 + F.LAST_RETRY_KST.minute) == last == (V.LAST_RETRY.hour * 60 + V.LAST_RETRY.minute)
    assert F.STALE_GRACE == dt.timedelta(hours=V.STALE_GRACE_H) == dt.timedelta(hours=2)


def test_us_data_date_and_d1_on_a_us_holiday_and_a_half_day():
    """Jack 2026-11-07 (a): 미국 휴장일·조기 폐장일에는 d1 이 비지 않아요 — 미국 기준일이 S&P 500 의 마지막 '끝난' 봉이고,
    종목도 같은 날에서 잘라 d1 을 내니까요 (fetch_us 와 같은 순서). 발행 관문의 '미국 d1 채움'은 그래서 야후가 기준일 봉을
    빠뜨린 종목만 세요."""
    # 2026 추수감사절: 11-26(목) 휴장 → 야후 일봉에 11-26 봉이 없어요. 11-27(금) 13:00 ET 조기 폐장 → 봉은 있어요.
    idx = pd.to_datetime(["2026-11-20", "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-27"])
    spx = pd.Series([6800.0, 6810.0, 6790.0, 6820.0, 6850.0], index=idx)
    stocks = {t: pd.Series([100.0 + k, 101.0 + k, 99.0 + k, 102.0 + k, 103.0 + k], index=idx)
              for k, t in enumerate(("AAPL", "MSFT", "NVDA", "KO"))}
    utc = dt.timezone.utc
    for now, want in ((dt.datetime(2026, 11, 26, 22, 0, tzinfo=utc), dt.date(2026, 11, 25)),   # 11-27 07:00 KST: 휴장일 다음 아침
                      (dt.datetime(2026, 11, 27, 19, 0, tzinfo=utc), dt.date(2026, 11, 25)),   # 조기 폐장(13:00) 뒤, 16:30 ET 전
                      (dt.datetime(2026, 11, 27, 22, 0, tzinfo=utc), dt.date(2026, 11, 27))):  # 11-28 07:00 KST: 조기 폐장일 봉
        d = F.us_data_date(spx, F.us_last_complete_day(now))
        assert d == want, (now, d)
        d1 = {t: F.us_d1(F.cut_at(px, d), d) for t, px in stocks.items()}
        assert all(v is not None for v in d1.values()), (now, d1)
    # 2026-11-07 10시 야후: S&P 500 에는 11-06 봉이 있는데 개별 종목에는 없었어요 → 기준일 11-06, 그 종목 d1 은 빈 칸
    idx = pd.to_datetime(["2026-11-04", "2026-11-05", "2026-11-06"])
    spx = pd.Series([7688.62, 7353.73, 7376.86], index=idx)
    aapl = pd.Series([349.51, 344.17], index=idx[:2])
    d = F.us_data_date(spx, dt.date(2026, 11, 6))
    assert d == dt.date(2026, 11, 6) and F.us_d1(F.cut_at(aapl, d), d) is None


def test_yahoo_quote_type_safety_net_marks_unlisted_etfs():
    out = [{"t": "NEWETF", "etf": False}, {"t": "AAPL", "etf": False}]
    cache = {"NEWETF": {"info": {"quoteType": "ETF"}}, "AAPL": {"info": {"quoteType": "EQUITY"}}}
    assert F.etf_from_quote_type(out, cache) == ["NEWETF"]
    assert out[0]["etf"] is True and out[1]["etf"] is False


def test_description_ignores_nan_market_cap():
    assert F.kr_desc_text("반도체 제조업", "", "KOSPI", float("nan")) == "반도체 제조업 · KOSPI 상장"


def test_report_year_follows_the_fallback_year(monkeypatch, tmp_path):
    # 올해 사업보고서가 없으면 작년 것을 쓰고, 배당도 같은 해에서 — fy 는 그 해여야 해요
    c = F.DartClient("k", mode="cache", today=dt.date(2026, 11, 2), path=str(tmp_path / "c.json.gz"))
    monkeypatch.setattr(F, "dart_corp_map", lambda client: {"005930": "00126380"})
    monkeypatch.setattr(F, "dart_quarter", lambda *a, **k: None)
    monkeypatch.setattr(F, "dart_financials", lambda client, corp, yr: {"debt": 30.0} if yr == 2024 else {})
    seen = []
    monkeypatch.setattr(F, "dart_dividend", lambda client, corp, yr: seen.append(yr) or {"dps": 1444.0})
    kr = [{"t": "005930", "cap": 1300.0}]
    F.enrich_with_dart(kr, c)
    assert kr[0]["fy"] == 2024 and seen == [2024] and kr[0]["dps"] == 1444.0


def test_recent_sessions_skip_holidays_and_check_previous_final():
    files = {D29: "2026-10-29_1958", D28: "2026-10-28_1921"}
    fetch_csv, commit_kst = sources(files, {D29: "1958", D28: "1921"})
    ss, notes, final = F.kr_recent_sessions(D30, fetch_csv, commit_kst, n=5)
    assert [d for d, _ in ss] == [D29, D28] and final is True
    fetch_csv, commit_kst = sources({D29: "2026-10-29_1319"}, {D29: "1319"})
    ss, notes, final = F.kr_recent_sessions(D30, fetch_csv, commit_kst, n=5)
    assert final is False and any("최종본이 아니라" in n for n in notes)
    fetch_csv, commit_kst = sources({D29: "2026-10-29_0544"}, {D29: "0544"})   # 장 전 파일(시총 빈 칸)은 거래일로 안 봐요
    ss, _, final = F.kr_recent_sessions(D30, fetch_csv, commit_kst, n=5)
    assert ss == [] and final is False


def test_every_extra_us_ticker_has_an_etf_decision():
    assert F.US_ETFS | F.US_NOT_ETF == set(F.EXTRA_US)
    assert {"BRK-B", "TSM", "ASML", "BABA", "NVO", "SHOP"} <= F.US_NOT_ETF
    assert {"SPY", "QQQ", "SCHD", "TLT", "GLD", "JEPI"} <= F.US_ETFS


def test_report_year_reaches_corp_json():
    s = {"t": "005930", "nk": "삼성전자", "cls": "kr", "price": 225000, "s": "semi", "fy": 2025, "dps": 0.0}
    corp = F.build_corp([s], {}, "2026-11-02")
    c = corp["companies"][0]
    assert c["fy"] == 2025 and c["dps"] == 0.0


def test_index_history_is_three_years_ending_at_its_own_date():
    idx = pd.date_range("2022-06-01", "2026-10-30", freq="B")
    ser = pd.Series(range(len(idx)), index=idx, dtype=float) + 2000
    h = F.idx_hist(ser)
    assert h["asOf"] == "2026-10-30" and h["rows"][-1][0] == "2026-10-30"
    assert h["rows"][0][0] > "2023-10-30" and len(h["rows"]) > 700
    assert all(isinstance(r[1], float) for r in h["rows"][:3])


def test_series_stats_d1_is_last_over_previous():
    idx = pd.date_range("2026-01-01", periods=80, freq="B")
    px = pd.Series([100.0] * 79 + [103.0], index=idx)
    bench = px.pct_change().dropna()
    assert F.series_stats(px, bench, 0.03)["d1"] == 3.0


# ── v17.5.1 PR 2: 업종 그룹 (ind · indName) ─────────────────────────────────
TABLES = F.load_industry_tables()


def test_industry_tables_are_consistent():
    g = TABLES["groups"]
    assert 50 <= len(g) <= 70                                      # v18.0: 투자자가 쓰는 50~70개 그룹
    assert all(re.fullmatch(r"[a-z_]+", k) for k in g)            # 그룹 id 는 영문 (bond 의 grp 와 다른 필드 ind)
    assert all(v["name"] and not re.search(r"[A-Za-z]{3}", v["name"]) for v in g.values())   # 한국어 이름
    assert {k for k, v in g.items() if v["financial"] == "yes"} == {"bank", "insurance", "securities", "finance", "fin"}
    # 상위 그룹(합칠 때 쓰는 우산)은 이름이 자식을 덮어야 해요 — 리뷰: 애플이 '전자부품', 금광이 '철강'으로 보였어요
    umbrellas = {"chems": "화학·소재", "metals": "철강·금속", "hardware": "전자·하드웨어", "health": "제약·바이오·헬스케어",
                 "autos": "자동차·부품", "transport": "운송", "mediaent": "미디어·엔터", "softnet": "소프트웨어·인터넷", "fin": "금융"}
    assert {k: g[k]["name"] for k in umbrellas} == umbrellas
    assert g["metal"]["parent"] == "metals" and g["appliance"]["parent"] == "hardware" and g["auto"]["parent"] == "autos"
    assert "etc" not in g and "other" not in g                    # '기타'를 하나의 그룹으로 쓰지 않아요
    for k, v in g.items():                                        # 상위 그룹을 따라가면 끝나요 (순환 없음)
        seen, cur = set(), k
        while g[cur]["parent"]:
            assert cur not in seen, k
            seen.add(cur)
            cur = g[cur]["parent"]


def test_broken_industry_table_stops_the_run(tmp_path):
    for name in ("industry_groups.csv", "industry_map.csv", "industry_us.csv", "industry_overrides.csv", "industry_refine.csv"):
        (tmp_path / name).write_text(open(os.path.join(ROOT, "data", name), encoding="utf-8").read(), encoding="utf-8")
    with open(tmp_path / "industry_map.csv", "a", encoding="utf-8") as f:
        f.write("999,nosuchgroup,없는 그룹\n")
    with pytest.raises(RuntimeError, match="없는 그룹"):
        F.load_industry_tables(str(tmp_path))


@pytest.mark.parametrize("code, want", [("29271", "semi_eq"), ("2927", "semi_eq"), ("29272", "display"), ("292", "machinery"),
                                        ("64992", "holding"), ("649", "finance"), ("66121", "securities"), ("661", "finance"),
                                        ("20423", "cosmetics"), ("204", "spchem"), ("264", "telecom_eq"), ("2612", "semi"),
                                        ("30121", "auto"), ("99999", None), ("", None), (None, None)])
def test_ksic_longest_prefix_wins(code, want):
    assert F.ksic_group(code, TABLES["kmap"]) == want


def _kr(t, n=None):
    return {"t": t, "nk": n or t, "cls": "kr", "etf": False}


def test_assign_industries_overrides_preferred_refine_and_merge():
    stocks = [_kr("005930"), _kr("005935", "삼성전자우"), _kr("105560"), _kr("034730"), _kr("240810"), _kr("088980")]
    stocks[-1]["etf"] = True                                         # 상장 펀드는 그룹 없음
    stocks += [_kr(f"9{i:04d}0") for i in range(12)]                 # 반도체 장비 5 · 반도체 7 (코드 끝자리 0 = 보통주)
    ksic = {"005930": "264", "105560": "64992", "034730": "64992", "240810": "292", "088980": "64201"}
    ksic.update({f"9{i:04d}0": ("29271" if i < 5 else "2612") for i in range(12)})
    prod = {"240810": "반도체 제조용 기계"}
    cnt = F.assign_industries(stocks, TABLES, ksic, min_members=5, products=prod)
    by = {s["t"]: s for s in stocks}
    assert by["005930"]["ind"] == "semi" and by["005930"]["indName"] == "반도체"        # 고정표 (KSIC 264 → 반도체)
    assert by["005935"]["ind"] == "semi"                                                # 우선주는 보통주를 따라요
    assert by["240810"]["ind"] == "semi_eq"                                             # 292 + '반도체' → 반도체 장비
    assert "ind" not in by["088980"]                                                    # ETF·펀드는 그룹 없음
    # 은행 1명·지주 1명은 5명이 안 돼요: 은행 → 상위 '금융'(1명, 상위 없음) → 그룹 없음 · 지주회사 → 그룹 없음
    assert "ind" not in by["105560"] and "ind" not in by["034730"]
    assert cnt["kr bank→fin"] == 1
    assert cnt["kr 우선주 → 보통주"] == 1 and cnt["kr KSIC+주요제품"] == 1


def test_small_group_merges_into_parent_before_being_dropped():
    # 미국 비철금속 3 + 철강 2 = 5 → 이름이 둘 다 덮는 '철강·금속'으로 살아남아요 (금광이 '철강'으로 보이지 않게)
    us = [{"t": f"M{i}", "cls": "us", "etf": False, "_yind": "Gold"} for i in range(3)]
    us += [{"t": f"S{i}", "cls": "us", "etf": False, "_yind": "Steel"} for i in range(2)]
    F.assign_industries(us, TABLES, {}, min_members=5)
    assert {(s.get("ind"), s.get("indName")) for s in us} == {("metals", "철강·금속")} and all("_yind" not in s for s in us)


def test_consumer_electronics_maker_is_not_called_electronic_parts():
    # 리뷰: 애플(가전 1명)이 '전자부품'이 됐어요 → 미국 Consumer Electronics·Computer Hardware 는 '전자·하드웨어'
    us = [{"t": "AAPL", "cls": "us", "etf": False, "_yind": "Consumer Electronics"}]
    us += [{"t": f"H{i}", "cls": "us", "etf": False, "_yind": "Computer Hardware"} for i in range(5)]
    us += [{"t": f"E{i}", "cls": "us", "etf": False, "_yind": "Electronic Components"} for i in range(6)]
    F.assign_industries(us, TABLES, {}, min_members=5)
    by = {s["t"]: s for s in us}
    assert by["AAPL"]["indName"] == "전자·하드웨어" and by["E0"]["indName"] == "전자부품"


def test_lone_member_of_an_umbrella_gets_no_group_rather_than_a_wrong_one():
    us = [{"t": "AAPL", "cls": "us", "etf": False, "_yind": "Consumer Electronics"}]
    us += [{"t": f"E{i}", "cls": "us", "etf": False, "_yind": "Electronic Components"} for i in range(6)]
    F.assign_industries(us, TABLES, {}, min_members=5)
    assert "ind" not in us[0] and us[1]["ind"] == "elec_parts"


def test_holding_companies_under_financial_code_become_holding():
    # 리뷰: KSIC 649(기타 금융업)에 오리온홀딩스·쿠쿠홀딩스 같은 일반 지주회사가 있어요 → 이름 규칙 · 효성은 고정표
    stocks = [_kr("001800", "오리온홀딩스"), _kr("004800", "효성"), _kr("100790", "미래에셋벤처투자")]
    stocks += [_kr(f"8{i:04d}0", f"지주{i}홀딩스") for i in range(5)] + [_kr(f"7{i:04d}0", f"벤처{i}") for i in range(5)]
    ksic = {s["t"]: "649" for s in stocks}
    F.assign_industries(stocks, TABLES, ksic, min_members=5)
    by = {s["t"]: s for s in stocks}
    assert by["001800"]["ind"] == "holding" and by["004800"]["ind"] == "holding"
    assert by["100790"]["ind"] == "finance"


def test_preferred_shares_follow_common_and_do_not_count_as_members():
    stocks = [_kr(f"0{i:04d}0") for i in range(4)] + [_kr(f"0{i:04d}5") for i in range(4)] + [_kr("00680K")]
    ksic = {s["t"]: "2612" for s in stocks if s["t"].endswith("0")}
    F.assign_industries(stocks, TABLES, ksic, min_members=5)
    assert all("ind" not in s for s in stocks)     # 보통주 4명뿐 → 반도체 그룹이 안 돼요 (우선주로 채우지 않아요)
    ksic["000040"] = "2612"
    stocks.append(_kr("000040"))
    F.assign_industries(stocks, TABLES, ksic, min_members=5)
    by = {s["t"]: s for s in stocks}
    assert by["000005"]["ind"] == "semi" and "ind" not in by["00680K"]   # 우선주는 보통주를 따라요 (006800 은 없음)


def test_unmapped_codes_are_counted_by_name():
    us = [{"t": "X", "cls": "us", "etf": False, "_yind": "Software—Application"}]
    cnt = F.assign_industries(us, TABLES, {"005930": "99999"}, min_members=1)
    assert cnt["us 없음:Software—Application"] == 1


def test_us_industry_from_yahoo_and_unknown_stays_ungrouped():
    us = [{"t": f"B{i}", "cls": "us", "etf": False, "_yind": "Biotechnology"} for i in range(5)]
    us += [{"t": "X", "cls": "us", "etf": False, "_yind": "Something New"}, {"t": "SPY", "cls": "us", "etf": True, "_yind": "x"}]
    F.assign_industries(us, TABLES, {}, min_members=5)
    assert [s.get("ind") for s in us] == ["bio"] * 5 + [None, None]
    assert all("_yind" not in s for s in us)                         # 임시 필드는 파일에 나가지 않아요


def test_overrides_have_reasons_and_cover_the_must_have_checks():
    over = TABLES["over"]
    assert all(r for _, r in over.values())
    assert over["005930"][0] == "semi"
    assert {over[t][0] for t in ("105560", "086790", "055550", "316140")} == {"bank"}


def test_dart_company_cache_is_used_even_in_full_mode(tmp_path, monkeypatch):
    # 리뷰: full 실행에서 업종 코드까지 다시 받으면 하루 한도(약 2만 건)에 닿을 수 있어요
    c = F.DartClient("k", mode="cache", today=dt.date(2026, 11, 2), path=str(tmp_path / "c.json.gz"))
    calls = []
    monkeypatch.setattr(c, "get", lambda ep, p, timeout=25: calls.append(1) or {"status": "000", "induty_code": "264"})
    c.company("00126380")
    c.mode = "full"
    c.company("00126380")
    assert len(calls) == 1


def test_dart_company_is_cached_for_months(tmp_path, monkeypatch):
    calls = []
    c = F.DartClient("k", mode="cache", today=dt.date(2026, 11, 2), path=str(tmp_path / "c.json.gz"))
    monkeypatch.setattr(c, "get", lambda ep, p, timeout=25: calls.append(p["corp_code"]) or {"status": "000", "induty_code": "264"})
    assert c.company("00126380") == {"induty": "264"}
    assert c.company("00126380") == {"induty": "264"} and calls == ["00126380"]          # 두 번째는 캐시
    c.today = dt.date(2027, 9, 1)                                                            # 300일 뒤 → 다시 받아요
    c.company("00126380")
    assert calls == ["00126380", "00126380"]


def test_industry_csv_with_a_stray_comma_stops_loudly(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("code,group,reason\n005930,semi,이유, 쉼표\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="칸 수"):
        F._read_csv(str(p))


def test_jacks_group_decisions_2026_11_01():
    # 미국 Conglomerates 는 지주회사가 아니라 기계 · 에코프로는 SK스퀘어처럼 지주회사 · 이름 셋 바꿈
    assert TABLES["usmap"]["Conglomerates"] == "machinery"
    assert "086520" not in TABLES["over"]
    assert F.ksic_group("64992", TABLES["kmap"]) == "holding"
    names = {k: v["name"] for k, v in TABLES["groups"].items()}
    assert (names["furniture"], names["logistics"], names["services"]) == ("가구·기타 제조", "물류·운송", "기업 서비스")


# ── v17.5.2: 미국 우선주·예탁증서 · 한국 종목의 미국 상장분 · DART 연결 끊김 · 쓸 수 없는 매출의 g3 ─────────
def us_rows(n_common, no_cap=(), extra=()):
    """회사 주식 n_common 개(시가총액·거래대금 있음) + 시가총액 없는 티커들 + 그 밖의 줄."""
    rows = [{"t": f"C{i:03d}", "price": 10.0, "cap": 5.0, "val": 100.0, "etf": False} for i in range(n_common)]
    rows += [{"t": t, "price": 25.0, "val": 900.0, "etf": False} for t in no_cap]
    return rows + list(extra)


# 2026-11-03 야후가 실제로 준 이름 (짧은 이름은 31자에서 잘려요). STRC 의 긴 이름은 'Strategy Inc' 뿐이고 종류는 모두 EQUITY 예요.
YAHOO_2026_11_03 = {
    "STRC": {"shortName": "Strategy Inc - Variable Rate Se", "longName": "Strategy Inc", "quoteType": "EQUITY"},
    "STRF": {"shortName": "Strategy Inc - 10.00% Series A ", "longName": "Strategy Inc", "quoteType": "EQUITY"},
    "STRK": {"shortName": "Strategy Inc - 8.00% Series A P", "longName": "Strategy Inc", "quoteType": "EQUITY"},
    "GOOGM": {"shortName": "Alphabet Inc. - Depositary Shar", "quoteType": "EQUITY", "longName":
              "Alphabet Inc. Depositary Shares representing a 1/20th Interest in a Share of Series A Mandatory Convertible Preferred Stock"},
    # 리뷰(2026-11-03)가 찾은 두 우선주: HBANL 은 야후 이름이 회사 이름뿐이라 목록의 이름(listName)으로만, AGNCL 은 31자에서 잘린 '- Deposit'
    "HBANL": {"shortName": "Huntington Bancshares Incorpora", "longName": "Huntington Bancshares Incorporated", "quoteType": "EQUITY",
              "listName": "Huntington Bancshares Incorporated - Depositary Shares Each Representing a 1/40th Interest in a Share of "
                          "6.875% Series J Non-Cumulative Perpetual Preferred Stock"},
    "AGNCL": {"shortName": "AGNC Investment Corp. - Deposit", "longName": "AGNC Investment Corp.", "quoteType": "EQUITY"},
    # 남아야 하는 진짜 회사 주식: ADR · 트래킹 주식(' - Ser…') · 이름에 Preferred 가 든 은행 · 다섯 글자 티커 · 클래스 주식
    "TSM": {"shortName": "Taiwan Semiconductor Manufactur", "quoteType": "EQUITY",
            "longName": "Taiwan Semiconductor Manufacturing Company Limited American Depositary Shares"},
    "FWONK": {"shortName": "Liberty Media Corporation - Ser", "longName": "Liberty Media Corporation - Series C Liberty Formula One",
              "quoteType": "EQUITY"},
    "PFBC": {"shortName": "Preferred Bank", "longName": "Preferred Bank", "quoteType": "EQUITY"},
    "RYAAY": {"shortName": "Ryanair Holdings plc", "quoteType": "EQUITY",
              "listName": "Ryanair Holdings plc - American Depositary Shares, each representing two Ordinary Shares"},
    "BIDU": {"shortName": "Baidu, Inc. - American Deposit", "quoteType": "EQUITY", "listName": "Baidu, Inc. ADS"},   # 잘린 ADR 이름
    "AAPL": {"shortName": "Apple Inc.", "longName": "Apple Inc.", "quoteType": "EQUITY", "listName": "Apple Inc. Common Stock"},
    "GOOGL": {"shortName": "Alphabet Inc.", "quoteType": "EQUITY"},
    "BRK-B": {"shortName": "Berkshire Hathaway Inc. New", "quoteType": "EQUITY"},
}


def test_us_preferred_reason_by_name_ticker_and_quote_type():
    def why(t, info=None):
        info = info if info is not None else YAHOO_2026_11_03.get(t, {})
        return F.us_preferred_reason(t, (info.get("shortName"), info.get("longName"), info.get("listName")), info.get("quoteType"))
    assert why("STRC") == "이름 'Variable Rate'"
    assert why("STRF") == "이름 '10.00% Series'" and why("STRK") == "이름 '8.00% Series'"
    assert why("GOOGM") == "이름 'Depositary Shares'"
    assert why("GOOGM", {"longName": YAHOO_2026_11_03["GOOGM"]["longName"]}) == "이름 'Preferred Stock'"
    assert why("HBANL") == "이름 '6.875% Series'" and why("AGNCL") == "이름 'Depositary Shares'"
    assert why("HBANL", {k: v for k, v in YAHOO_2026_11_03["HBANL"].items() if k != "listName"}) is None   # 목록 이름이 없으면 못 잡아요
    assert why("XPFD", {"shortName": "X Corp 6.5% Pfd"}) == "이름 'Pfd'"
    assert why("XNOTE", {"shortName": "X Corp 7.75% Notes due 2029"}) == "이름 'Notes due'"
    assert why("BAC-PL", {"shortName": "Bank of America Corporation"}) == "티커"           # 야후 우선주 티커 꼴
    assert why("ABCDP", {"shortName": "ABCD Inc"}) == "티커" and why("GOOGN", {}) == "티커"   # 나스닥 다섯째 글자 P·N
    assert why("XIDX", {"shortName": "X", "quoteType": "INDEX"}) == "야후 종류 INDEX"
    for t in ("TSM", "FWONK", "PFBC", "RYAAY", "BIDU", "AAPL", "GOOGL", "BRK-B"):
        assert why(t) is None, t
    for qt in ("EQUITY", "ETF", "MUTUALFUND", None):
        assert why("AAPL", {"shortName": "Apple Inc.", "quoteType": qt}) is None, qt


def test_us_preferred_and_depositary_shares_are_left_out(capsys):
    # 티커·이름·야후 종류로만 봐요 (Jack, 2026-11-03). 시가총액이 없다는 것만으로는 빼지 않아요.
    infos = dict(YAHOO_2026_11_03)
    extra = [{"t": t, "nk": i["shortName"], "ne": i["shortName"], "price": 25.0, "val": 900.0, "etf": False}
             for t, i in YAHOO_2026_11_03.items()]
    extra += [{"t": "XCAP", "nk": "Real Company Inc.", "price": 30.0, "val": 500.0, "etf": False},   # 진짜 회사, 시가총액만 빠짐
              {"t": "SPY", "nk": "SPDR S&P 500 ETF Trust", "price": 500.0, "val": 9e4, "etf": True},
              {"t": "PFFX", "nk": "X Preferred Stock ETF", "price": 20.0, "val": 50.0, "etf": True},  # ETF 는 보지 않아요
              {"t": "NOINFO", "price": 3.0, "etf": False}]
    us = us_rows(740, extra=extra)
    found = F.us_preferred_like(us, infos)
    pref = ["AGNCL", "GOOGM", "HBANL", "STRC", "STRF", "STRK"]
    assert [t for t, _ in found] == pref, found
    out, left = F.clean_us_list(us, frozenset(), {}, infos)
    assert left == {"preferred": pref, "krListing": []}                                     # data.json usLeftOut (검증이 세요)
    kept = {r["t"] for r in out}
    assert set(pref).isdisjoint(kept) and len(out) == len(us) - len(pref)
    assert {"XCAP", "SPY", "PFFX", "NOINFO", "TSM", "FWONK", "PFBC", "RYAAY", "BIDU", "AAPL", "GOOGL", "BRK-B", "C000"} <= kept
    log = capsys.readouterr().out
    assert "STRC(이름 'Variable Rate')" in log and "GOOGM(이름 'Depositary Shares')" in log      # 뺀 목록을 이유와 함께 남겨요
    assert "시가총액이 없는 미국 회사 주식" in log and "XCAP" in log                                # 빼지 않은 빈 칸도 크게 알려요


def test_us_rows_without_market_cap_are_never_left_out_as_preferred():
    # 야후가 시가총액을 하나도 안 보낸 날에도 회사 주식은 그대로 남아요 (검증의 '미국 시가총액 채움'이 실패로 잡아요)
    us = us_rows(0, [f"N{i:02d}" for i in range(50)])
    assert F.us_preferred_like(us) == []
    out, left = F.clean_us_list(us, frozenset(), {})
    assert len(out) == 50 and left["preferred"] == []


def test_us_preferred_patterns_match_the_2_0_engine():
    with open(os.path.join(ROOT, "src", "v2", "engine.js"), encoding="utf-8") as f:
        js = f.read()
    for name in ("US_PREF_NAME", "US_DEPOSITARY", "US_ADR", "US_PREF_TICKER"):
        m = re.search(rf"export const {name} = /(.+)/(i?);\n", js)
        py = getattr(F, name)
        assert m and m.group(1) == py.pattern, (name, m and m.group(1), py.pattern)
        assert bool(m.group(2)) == bool(py.flags & re.I), name
    assert "?<" not in js, "앞쪽 보기(lookbehind)는 예전 아이폰에서 앱 전체를 멈춰요"
    assert "US_NO_CAP_MAX_SHARE" not in js and not hasattr(F, "US_NO_CAP_MAX_SHARE")


def test_us_listing_of_a_korean_company_is_dropped(capsys):
    dups = F.load_us_kr_duplicates()
    us = us_rows(10, extra=[{"t": "SKHY", "nk": "SK hynix Inc.", "price": 500.0, "cap": 1400.0, "val": 9e4, "etf": False}])
    out, left = F.clean_us_list(us, frozenset({"000660", "005930"}), dups)
    assert "SKHY" not in {r["t"] for r in out} and len(out) == 10 and left == {"preferred": [], "krListing": ["SKHY"]}
    assert "SKHY(=000660)" in capsys.readouterr().out


def test_mapped_us_ticker_stays_when_the_korean_stock_is_missing(capsys):
    # 국내 목록에서 000660 이 빠진 날 SKHY 까지 빼면 SK하이닉스가 통째로 사라져요 → 남기고 크게 알려요
    us = us_rows(10, extra=[{"t": "SKHY", "price": 500.0, "cap": 1400.0, "val": 9e4, "etf": False}])
    out, left = F.clean_us_list(us, frozenset({"005930"}), F.load_us_kr_duplicates())
    assert "SKHY" in {r["t"] for r in out} and left["krListing"] == []
    log = capsys.readouterr().out
    assert "!!" in log and "SKHY(≠000660)" in log


def test_us_kr_duplicate_table_is_reviewed_and_strict(tmp_path):
    dups = F.load_us_kr_duplicates()
    assert dups["SKHY"][0] == "000660"
    assert all(len(k) == 6 and why for k, why in dups.values())
    assert "CPNG" not in dups                       # 쿠팡은 미국 회사예요 (한국 상장 종목 없음) — 중복이 아니에요
    p = tmp_path / "d.csv"
    for bad in ("ticker,krx,reason\nskhy,000660,소문자\n", "ticker,krx,reason\nSKHY,660,코드 짧음\n",
                "ticker,krx,reason\nSKHY,000660,\n", "ticker,krx,reason\nSKHY,000660,a\nSKHY,000660,b\n"):
        p.write_text(bad, encoding="utf-8")
        with pytest.raises(RuntimeError):
            F.load_us_kr_duplicates(str(p))


class _Answer:
    """가짜 DART 응답 (bad=True 면 JSON 이 아닌 응답 — 서버는 답했어요)."""
    def __init__(self, js=None, bad=False):
        self.js, self.bad, self.status_code = js, bad, 200

    def json(self):
        if self.bad:
            raise ValueError("JSON 아님")
        return self.js


def fake_requests(monkeypatch, plan):
    """requests.get 을 가짜로: plan(n) 이 n 번째 호출의 결과 (예외면 던져요). 호출 기록을 돌려줘요."""
    calls = []

    def get(url, params=None, timeout=None):
        calls.append(url)
        x = plan(len(calls))
        if isinstance(x, BaseException):
            raise x
        return x
    monkeypatch.setattr(F.requests, "get", get)
    return calls


def test_dart_stops_calling_after_30_network_failures_in_a_row(tmp_path, monkeypatch, capsys):
    # 2026-11-02 01:44–03:40 KST: 모든 호출이 연결 시간 초과 → 2시간을 기어갔어요
    calls = fake_requests(monkeypatch, lambda n: F.requests.exceptions.ConnectTimeout("connect timeout"))
    c = F.DartClient("k", today=dt.date(2026, 10, 31), path=str(tmp_path / "c.json.gz"))
    for _ in range(100):
        assert c.get("list.json", {}) is None
    assert len(calls) == F.DART_DOWN_AFTER == 30
    assert c.down == "ConnectTimeout" and c.skipped_down == 70
    assert "!! DART 연결 안 됨: 연속 30회 실패" in c.summary()
    assert "DART 연결 안 됨" in capsys.readouterr().out
    # 멈춘 뒤에도 예전에 찾은 값(보관본)은 그대로 써요 — 네트워크 호출 없이
    c.entries["C1|2026|11012|CFS"] = {"st": "000", "at": "2026-01-01", "d": {"rev": 7.0}}   # 90일 지나 재확인 대상
    left = c.revalidate_left
    assert c.report("x", "C1", 2026, "11012", "CFS", F.parse_dart_quarter) == {"rev": 7.0}
    assert c.revalidated == 0 and c.revalidate_left == left and "재확인" not in c.summary()   # 멈춘 동안은 재확인으로 세지 않아요
    assert c.report("x", "C2", 2026, "11012", "CFS", F.parse_dart_quarter) is None
    assert "C2|2026|11012|CFS" not in c.entries          # '없음'으로 저장하지 않아요 (다음 실행이 다시 물어봐요)
    assert len(calls) == 30
    assert c.raise_if_fatal() is None                     # 실행은 이어가고, 빠진 새 값은 검증의 채움 검사가 잡아요


def test_dart_down_counter_resets_when_the_server_answers(tmp_path, monkeypatch):
    def plan(n):
        if n in (30, 60):
            return _Answer({"status": "000", "list": []}) if n == 30 else _Answer(bad=True)   # 정상 답 · JSON 아닌 답
        return F.requests.exceptions.ReadTimeout("read timeout") if n < 30 else F.requests.exceptions.ConnectionError("reset")
    calls = fake_requests(monkeypatch, plan)
    c = F.DartClient("k", today=dt.date(2026, 10, 31), path=str(tmp_path / "c.json.gz"))
    for _ in range(89):                                   # 29 실패 · 답 · 29 실패 · 답 · 29 실패
        c.get("list.json", {})
    assert not c.down and len(calls) == 89 and c.net_streak == 29
    c.get("list.json", {})                                # 30번째 연속 실패
    assert c.down == "ConnectionError"
    c.get("list.json", {})
    assert len(calls) == 90


def test_dart_status_codes_never_count_as_network_failures(tmp_path, monkeypatch):
    # '아직 없음'(013)·점검(800) 같은 상태 코드는 서버가 답한 거예요: 세지 않고 오히려 0 으로 돌려요
    def plan(n):                                          # 29 번 시간 초과 · 상태 코드 답 · 29 번 시간 초과 · …
        if n % 30:
            return F.requests.exceptions.ConnectTimeout("t")
        return _Answer({"status": "013" if n % 60 else "800"})
    calls = fake_requests(monkeypatch, plan)
    c = F.DartClient("k", today=dt.date(2026, 10, 31), path=str(tmp_path / "c.json.gz"))
    for _ in range(300):
        c.get("list.json", {})
    assert not c.down and len(calls) == 300 and (c.status["013"], c.status["800"]) == (5, 5)
    calls2 = fake_requests(monkeypatch, lambda n: _Answer({"status": "013"}))
    for _ in range(100):
        c.get("list.json", {})
    assert not c.down and len(calls2) == 100


@pytest.mark.parametrize("rev, g3, ok", [
    ([0.0, 0.0, 0.0], 13.0, False),              # 코오롱티슈진 (2026-11-03 발행본)
    ([0.0, 0.0, 0.0], -46.6, False),             # 네오이뮨텍
    ([0.1, 0.0, 0.0], 813.5, False),             # 프레스티지바이오파마: 0.0 으로 보이는 전전기 매출 대비 연평균
    ([21.7, 275.1, 0.0], -92.1, True),           # 에이프릴바이오: 전전기 0 → 전기 대비 1년 성장
    ([481.6, 104.7, 0.0], 359.8, True),          # 뉴온
    ([3008709.0, 2589355.0, 2702900.0], 5.5, True),
    ([70.6, 19.0, 0.1], 2167.6, True),           # 전전기 0.1억원: 발행되는 값으로 보이니 써요
    ([100.0, 80.0, None], 25.0, True),           # 전전기 빈 칸 → 1년 성장
    ([100.0, 80.0, -3.0], 25.0, True),           # 전전기 음수 → 1년 성장
    ([100.0, 0.0, None], 999.0, False),
    ([-5.0, 10.0, None], -150.0, False),         # 음수 매출
    ([50.0, 40.0, 0.0], 400.0, False),           # 전전기 0.0 인데 1년 성장(25%)으로 설명 안 됨 → 아주 작은 값 대비였던 것
    (None, 10.0, False),
    ([100.0, 80.0, 60.0], None, False),
    ([100.0, 80.0, 60.0], float("nan"), False),
])
def test_g3_needs_usable_revenue(rev, g3, ok):
    assert F.g3_usable(rev, g3) is ok


def test_g3_without_usable_revenue_is_not_published(monkeypatch, tmp_path, capsys):
    import copy
    c = F.DartClient("k", mode="cache", today=dt.date(2026, 11, 2), path=str(tmp_path / "c.json.gz"))
    monkeypatch.setattr(F, "dart_corp_map", lambda client: {"950160": "C1", "005930": "C2"})
    monkeypatch.setattr(F, "dart_quarter", lambda *a, **k: None)
    fins = {"C1": {"debt": 562.0, "opm": -432.7, "g3": 13.0,
                   "_fin": {"rev": [0.0, 0.0, 0.0], "op": [-0.2, -0.2, -0.2], "ni": [-1.4, -0.2, -0.1], "eq": 0.4}},
            "C2": {"debt": 27.0, "g3": 5.5,
                   "_fin": {"rev": [3008709.0, 2589355.0, 2702900.0], "op": [1.0, 1.0, 1.0], "ni": [1.0, 1.0, 1.0]}}}
    monkeypatch.setattr(F, "dart_financials", lambda client, corp, yr: copy.deepcopy(fins[corp]) if yr == 2025 else {})
    monkeypatch.setattr(F, "dart_dividend", lambda client, corp, yr: {})
    kr = [{"t": "950160", "nk": "코오롱티슈진", "cap": 1.2}, {"t": "005930", "nk": "삼성전자", "cap": 1300.0}]
    _, fin = F.enrich_with_dart(kr, c)
    assert "g3" not in kr[0] and kr[0]["debt"] == 562.0 and fin["950160"]["rev"] == [0.0, 0.0, 0.0]
    assert kr[1]["g3"] == 5.5                             # 쓸 수 있는 매출이면 값은 그대로
    corp = F.build_corp([dict(s, cls="kr", price=1.0) for s in kr], fin, "2026-11-02")
    assert corp["companies"][0]["g3"] is None and corp["companies"][1]["g3"] == 5.5
    assert "비운 곳 1: 950160 코오롱티슈진" in capsys.readouterr().out


# ── v17.5.2: 공시 목록을 못 받으면 지난 발행본의 국민연금·내부자 항목을 자기 날짜 그대로 ─────────
PREV_DISC = {"asOf": "2026-10-30", "newest": "2026-10-28", "listOk": True,
             "insider": [{"rc": "R1", "d": "20261020", "t": "005930", "nk": "삼성전자", "q": -10},
                         {"rc": "R0", "d": "20260601", "t": "005930", "nk": "삼성전자", "q": 5}],          # 90일 지난 것
             "nps": [{"d": "20261028", "t": "005930", "nk": "삼성전자", "s": "semi", "cap": 1300.0, "rt": 7.3, "chg": 0.2},
                     {"d": "20260701", "t": "035420", "nk": "NAVER", "s": "platform", "cap": 30.0, "rt": 9.1, "chg": 1.0}]}


class FakeDisc:
    """가짜 DART: list.json 은 list_ok 일 때만 답하고 000660 의 국민연금 보고 하나를 알려요."""
    def __init__(self, list_ok=True, down=None, major_ok=True):
        self.list_ok, self.down, self.major_ok = list_ok, down, major_ok

    def get(self, endpoint, params):
        if endpoint == "list.json":
            return {"status": "000", "total_count": 1, "list": [{"report_nm": "주식등의대량보유상황보고서", "flr_nm": "국민연금공단",
                                                                 "corp_code": "C2"}]} if self.list_ok else None
        if endpoint == "majorstock.json" and self.major_ok:
            return {"status": "000", "list": [{"repror": "국민연금공단", "rcept_dt": "2026-11-01", "stkrt": "7.10", "stkrt_irds": "0.50"}]}
        return None

    def raise_if_fatal(self):
        pass


def run_disc(monkeypatch, tmp_path, client):
    p = tmp_path / "disc.json"
    p.write_text(json.dumps(PREV_DISC, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(F, "OUT_DISC", str(p))
    kr = [{"t": "005930", "nk": "삼성전자", "cls": "kr", "s": "semi", "cap": 1300.0, "price": 1.0},
          {"t": "000660", "nk": "SK하이닉스", "cls": "kr", "s": "semi", "cap": 1000.0, "price": 1.0}]
    return F.fetch_disclosures(kr, {"005930": "C1", "000660": "C2"}, dt.date(2026, 11, 2), client)


def test_failed_disclosure_list_keeps_previous_entries_with_their_dates(monkeypatch, tmp_path, capsys):
    out = run_disc(monkeypatch, tmp_path, FakeDisc(list_ok=False))
    assert out["listOk"] is False
    assert out["nps"] == PREV_DISC["nps"][:1]                     # 날짜 그대로 · 90일 지난 NAVER 는 빠져요
    assert [r["rc"] for r in out["insider"]] == ["R1"] and out["insider"][0]["d"] == "20261020"
    assert out["newest"] == "2026-10-28" and out["asOf"] == "2026-11-02"      # 화면 날짜는 가장 최근 공시일 (오늘 아님)
    assert "!! 공시 목록을 받지 못해 지난 발행본의 2건을 그대로 둬요 (최근 공시 2026-10-28)" in capsys.readouterr().out


def test_successful_disclosure_list_replaces_previous_nps(monkeypatch, tmp_path, capsys):
    out = run_disc(monkeypatch, tmp_path, FakeDisc())
    assert out["listOk"] is True
    assert [(r["t"], r["d"]) for r in out["nps"]] == [("000660", "20261101")]   # 지난 삼성전자 항목은 다시 싣지 않아요
    assert out["newest"] == "2026-11-01" and "그대로 둬요" not in capsys.readouterr().out


def test_dart_stop_during_disclosures_keeps_previous_nps(monkeypatch, tmp_path, capsys):
    out = run_disc(monkeypatch, tmp_path, FakeDisc(down="ConnectTimeout", major_ok=False))
    assert [(r["t"], r["d"]) for r in out["nps"]] == [("005930", "20261028")]
    assert "!! DART 연결이 끊겨 지난 발행본의 2건을 그대로 둬요 (최근 공시 2026-10-28)" in capsys.readouterr().out


def test_carry_prev_nps_prefers_fresh_and_keeps_dates():
    fresh = [{"t": "005930", "d": "20261101"}]
    prev = [{"t": "005930", "d": "20261028"}, {"t": "000660", "d": "20261020"}, {"t": "035420", "d": "20260701"}]
    got, n = F.carry_prev_nps(fresh, prev, "20260805")
    assert got == [{"t": "005930", "d": "20261101"}, {"t": "000660", "d": "20261020"}] and n == 1


# ── v17.5.2 항목 7 (Jack 승인 2026-11-03): 해외 기업(9…)의 원화가 아닐 수 있는 금액 ─────────
def kr_trio():
    """해외 기업 둘(코오롱티슈진: 배당 없음 · GRT: 배당 있음, 2026-11-03 발행본 값)과 국내 기업 하나(삼성전자) — DART·KRX 값이 다 붙은 상태."""
    def one(t, nk, pbr, per, dps, dy, dps3):
        return {"t": t, "nk": nk, "cls": "kr", "s": "bio", "price": 13900.0, "cap": 1.181, "shr": 84970160, "mom": -68.9,
                "vol": 88.1, "per": per, "pbr": pbr, "eps": -2.0, "bps": 2.0, "dps": dps, "dps3": dps3, "dy": dy,
                "roe": -303.2, "opm": -432.7, "debt": 562.0, "g3": 13.0, "fy": 2025}
    kr = [one("950160", "코오롱티슈진", 9085.27, None, 0.0, 0.0, [0.0, 0.0, 0.0]),
          one("900290", "GRT", 57.37, 674.9, 50.0, 1.2, [50.0, 0.0, None]),
          one("005930", "삼성전자", 1.9, 25.0, 1668.0, 2.1, [1668.0, 1444.0, 1416.0])]
    fin = {t: {"rev": [10000.0, 9000.0, 8000.0], "op": [5.0, 4.0, 3.0], "ni": [-1.4, -0.2, -0.1], "eq": 0.4, "ocf": 1.0,
               "dep": 1.0, "bor": 1.0, "cash": 1.0, "ca": 1.0, "cl": 2.0, "bq": "2026.2Q"} for t in ("950160", "900290", "005930")}
    return kr, fin


@pytest.mark.parametrize("code, want", [("950160", True), ("900290", True), ("950250", True), ("005930", False),
                                        ("0126Z0", False), ("095720", False), ("9", False), ("95016", False),
                                        ("04020000", False), (None, False)])
def test_foreign_issuer_codes(code, want):
    assert F.is_foreign_issuer(code) is want


def test_foreign_issuer_won_amounts_are_blanked_and_ratios_kept(capsys):
    kr, fin = kr_trio()
    before = json.loads(json.dumps(kr[2]))
    assert F.blank_foreign_dart(kr) == ["950160 코오롱티슈진", "900290 GRT"]
    F.fill_multiples(kr, fin)
    F.add_percentiles(kr)
    k, g, s = kr
    for x in (k, g):
        assert not {"per", "pbr", "eps", "bps", "vz"} & set(x)                   # 가치 점수(vz)도 매기지 않아요
        assert (x["roe"], x["opm"], x["debt"], x["g3"], x["price"], x["cap"]) == (-303.2, -432.7, 562.0, 13.0, 13900.0, 1.181)
        assert "qz" in x and "pz" in x                           # 통화와 상관없는 값으로 만든 점수는 남아요
    # 배당 0 = 배당 없음은 어느 통화로도 같은 뜻이라 남겨요 (2.0 의 '무배당 빼기'가 dps === 0 을 봐요). 0 이 아닌 금액만 비워요
    assert (k["dps"], k["dy"], k["dps3"]) == (0.0, 0.0, [0.0, 0.0, 0.0])
    assert "dps" not in g and "dy" not in g and g["dps3"] == [None, 0.0, None]
    assert {key: s[key] for key in before} == before and "vz" in s     # 국내 기업은 그대로
    corp = {c["t"]: c for c in F.build_corp(kr, fin, "2026-11-02")["companies"]}
    for t in ("950160", "900290"):
        c = corp[t]
        assert c["rev"] == c["op"] == c["ni"] == [None, None, None] and c["eq"] is None and c["dcfReady"] is False
        assert not {"evE", "evR", "pcf", "bq"} & set(c) and c["pbr"] is None and c["roe"] == -303.2
        assert c["fl"] == {"cr": 50.0, "l3": 1}                # 재무 신호(유동비율·3년 적자)는 비율·부호라 남겨요
    assert corp["950160"]["dps"] == 0.0 and corp["900290"]["dps"] is None
    assert corp["005930"]["rev"] == [10000.0, 9000.0, 8000.0] and corp["005930"]["dcfReady"] is True
    assert "evR" in corp["005930"] and corp["005930"]["bq"] == "2026.2Q"        # 같은 원값이면 국내 기업엔 배수·TTM 이 붙어요
    out = capsys.readouterr().out
    assert "!! 해외 기업 2곳: DART 금액이 원화가 아닐 수 있어 PBR·PER·EPS·배당·금액을 비웠어요" in out and "900290 GRT" in out
    json.dumps(corp, allow_nan=False)                        # NaN 없음


def test_foreign_issuer_is_never_refilled_or_published_with_amounts():
    # 순서가 바뀌거나 blank_foreign_dart 가 빠져도: fill_multiples 는 해외 기업을 건너뛰고, build_corp 는 금액을 비워요
    kr, fin = kr_trio()
    for x in kr:
        for key in ("per", "pbr", "eps", "bps"):
            x.pop(key)
    F.fill_multiples(kr, fin)
    assert not {"per", "pbr", "eps", "bps"} & set(kr[0]) and kr[2]["pbr"] is not None
    c = F.build_corp(kr, fin, "2026-11-02")["companies"][0]
    assert c["rev"] == [None, None, None] and c["dcfReady"] is False and "evR" not in c


def test_no_foreign_issuer_leaves_everything_alone(capsys):
    kr, fin = kr_trio()
    kr = kr[2:]
    snap = json.dumps(kr, sort_keys=True)
    assert F.blank_foreign_dart(kr) == []
    assert json.dumps(kr, sort_keys=True) == snap and "해외 기업(종목코드 9…): 없음" in capsys.readouterr().out


def test_main_blanks_foreign_issuers_before_scores_and_corp_json():
    # 점수(vz)는 비운 뒤의 PBR 로 매겨야 해요 — 순서가 바뀌면 낡은 PBR 로 점수가 매겨져요
    import inspect
    src = inspect.getsource(F.main)
    i = src.find("blank_foreign_dart(kr)")
    assert i > 0 and src.count("blank_foreign_dart(") == 1
    assert i < src.find("add_percentiles(kr)") and i < src.find("build_corp(kr, fin_map")
