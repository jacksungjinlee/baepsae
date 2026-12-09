# -*- coding: utf-8 -*-
"""어느 목록에도 없는 주식 수 사건 (보유 종목 빼기 목록 splitsKr.hold 의 odd · data/kr_hold_seed.csv · tools/kr_hold_seed.py · 2026-12-09 · 새 시험 파일).

감사 (2026-12-09): 다음(Daum) 일별 시세로 오늘 목록의 종목을 모두 보니 주주의 주식 수가 바뀐 사건 131건 (인적분할 63 · 회생 · 워크아웃 감자 37 · 깨끗하지
않은 배율의 감자 · 병합 24 · 다른 일과 겹친 분할 7) 이 어느 목록에도 없었어요. 그 전에 산 2.0 보유 종목은 옛 주식 수로 줄도 없이 세어졌어요 (오리온홀딩스
−97%). 이제 사람이 판정한 시드의 사건을 출처 odd 로 늘 실어요 (2.0 은 다른 출처와 똑같이 그 전에 산 보유 종목을 빼요 · spheld.js).
- 1. 시세 규칙 (fetch_data.kr_hold_odd_find · 순수 함수 · 2단계의 매일 찾기가 다시 써요): 진짜 다음 줄을 줄인 픽스처로 찾는 것 · 찾지 않는 것
- 2. 시드 파일: 줄 수 · 종류 · 다른 목록과 겹치지 않음 · 로더가 틀린 줄 하나로 파일 전체를 받지 않아요
- 3. 목록에 더하기: 오늘 목록의 종목만 · 실린 줄 · nofile · 고정 표 · 주식 수가 바뀌지 않은 사건 (± 10일) 이면 빠져요 · 같은 (코드, 날짜) 는 한 줄
- 4. 시드를 읽지 못한 날 · 더하다 멈춘 날: 지난 발행본의 odd 줄을 잇고 holdErr (크게)
- 5. 관문의 이름 · 도구 (tools/kr_hold_seed.py) 의 쓰기 · 받기 · 후보 보여 주기 — 네트워크 없이
픽스처: tests/fixtures/kr_hold_odd/daum_rows.json (다음 일별 시세 여덟 종목 · 사건 날 앞 거래정지 줄과 앞뒤 몇 줄만 · 2026-12-09 에 받은 것).
"""
import collections
import datetime as dt
import gzip
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import kr_hold_seed as T  # noqa: E402
import test_kr_splits as K  # noqa: E402  (Log · kr_rows · 관문 픽스처)
import test_v196a_fxhist_splits as T196  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "kr_hold_odd")
TODAY = dt.date(2026, 12, 9)
PX = "2026-12-08"
with open(os.path.join(FIX, "daum_rows.json"), encoding="utf-8") as _f:
    DAUM = json.load(_f)
SEED = F.load_kr_hold_odd(today=TODAY)
LG = "003550,2021-05-27,,126500,119500,172557131,157300993,spin,20210311000768"


@pytest.fixture
def log(monkeypatch):
    return K.Log(monkeypatch)


def find(code, **kw):
    return F.kr_hold_odd_find(F.kr_hold_odd_seq(F.daum_rows_by_day(DAUM[code])), **kw)


def one(code, d, **kw):
    xs = [e for e in find(code, **kw) if e["d"] == d]
    assert len(xs) == 1, (code, d, find(code, **kw))
    return xs[0]


def seed_rows(path=F.KR_HOLD_ODD_PATH):
    with open(path, encoding="utf-8") as f:
        return f.read().splitlines()


def odd_of(hold):
    return [x for x in hold if x[2] == "odd"]


def entry(t, d, dp=None):
    return {"t": t, "d": d, "dp": dp, "day": max(d, dp or d)}


def plus(d, n):
    return (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()


# ── 1. 시세 규칙: 찾는 것 · 찾지 않는 것 ────────────────────────────────────────────────────────────────────────────────

def test_the_rule_finds_spin_offs_after_a_halt():
    """인적분할 셋 (같은 날 주식 수와 기준가가 함께 움직이고 그 앞 거래정지): SK텔레콤 2021-11-29 (5:1 분할 + SK스퀘어 인적분할 · 사람이 확인한 표
    KR_HOLD_MANUAL 의 상수와 같아요 · 그래서 시드에는 없어요) · LG 2021-05-27 (LX홀딩스 · 시드 줄과 숫자가 같아요) · 한화 2026-08-25 (오늘 nofile 에 있어
    시드에는 보통주 대신 우선주 00088K 줄만)."""
    skt = one("017670", "2021-11-29")
    assert skt["how"] == "same" and skt["hit"] and skt["z"] >= F.KR_HOLD_ODD_HALT and not skt["kx"]
    assert (skt["close"], skt["base"], skt["sa"], skt["sb"]) == F.KR_HOLD_MANUAL[("017670", "2021-11-29")][:4]
    lg = one("003550", "2021-05-27")
    assert lg["how"] == "same" and lg["hit"] and lg["z"] == 18 and lg["dp"] is None
    assert T.seed_line("003550", lg, "spin", "20210311000768") == LG and LG in seed_rows()
    hw = one("000880", "2026-08-25")
    assert hw["how"] == "same" and hw["hit"] and hw["sb"] / hw["sa"] < 0.97
    assert not [c for c in SEED if c["t"] == "000880"] and [c["d"] for c in SEED if c["t"] == "00088K"] == ["2026-08-25"]


def test_the_rule_pairs_rows_and_reads_a_hidden_base():
    """두 날 (043220 2025-12-09 · 거래정지 중인 1:10 병합 — 주식 수는 그날, 기준가는 거래 재개 날 12-10) · 기준가를 숨긴 날 (101140 2023-10-23 · 20:1
    병합 · 종가가 가격제한폭 밖이고 그날 거래가 없어 종가가 기준가 · 사람이 확인한 표와 같아요)."""
    p = one("043220", "2025-12-09")
    assert p["how"] == "pair" and p["dp"] == "2025-12-10" and (p["close"], p["base"]) == (171, 1710) and p["z"] == 169 and p["hit"]
    assert round(p["sb"] / p["sa"], 3) == 0.1
    h = one("101140", "2023-10-23")
    assert h["how"] == "hidden" and h["base"] == 9340 and h["z"] == 135 and h["hit"]
    assert (h["close"], h["base"], h["sa"], h["sb"]) == F.KR_HOLD_MANUAL[("101140", "2023-10-23")][:4]


def test_the_rule_leaves_out_a_konex_move_and_a_rights_coincidence():
    """비나텍 126340 2020-09-23 (코넥스 → 코스닥 이전상장 공모 · 거래정지 없이 거래량이 크게 뛰어요 · kx) · 이루온 065440 2016-08-31 (유상증자 권리락 다음
    날 신주인수권 행사 상장 · 거래정지 없음): 규칙을 지나지 않아요. 거래정지 조건 없이 (zmin 0 · 감사의 197건) 는 이루온도 후보예요 — 사람이 아니라고
    판정해 tools/kr_hold_seed_no.csv 에 있어요."""
    kx = one("126340", "2020-09-23")
    assert kx["kx"] and kx["z"] == 0 and not kx["hit"] and ("126340", "2020-09-23") in F.KR_HOLD_NO_EFFECT
    assert not one("126340", "2020-09-23", zmin=0)["hit"]                                          # 코넥스처럼 보이면 zmin 0 에서도
    ru = one("065440", "2016-08-31")
    assert ru["z"] == 0 and not ru["hit"] and one("065440", "2016-08-31", zmin=0)["hit"]
    no = {(r["code"], r["date"]): r for r in T.load_no(T.NO_PATH)}
    assert no[("065440", "2016-08-31")]["verdict"] == "FP"


def test_a_treasury_only_capital_reduction_needs_a_person():
    """한솔홀딩스 004150 2020-05-22 (자기주식만 소각한 감자 + 액면 감액 · 주주의 주식 수는 그대로): 다음 시세로는 진짜 감자와 같아 보여요 (주식 수 ×0.89 ·
    기준가가 움직임 · 거래정지 14줄) — 규칙은 후보로 보여 주고 사람이 판정해요. 그래서 시드에 없고 판정 목록에 있어 · 오늘 목록에 있어도 odd 줄이 생기지
    않아요 · 도구도 새 후보로 보이지 않아요 (judgedNo)."""
    e = one("004150", "2020-05-22")
    assert e["hit"] and e["z"] == 14 and 0.85 < e["sb"] / e["sa"] < 0.9
    no = {(r["code"], r["date"]): r for r in T.load_no(T.NO_PATH)}
    assert no[("004150", "2020-05-22")]["verdict"] == "FP" and "자기주식" in no[("004150", "2020-05-22")]["note"]
    assert not [c for c in SEED if c["t"] == "004150"]
    hold, _carried, _n = F.kr_hold_odd_add([], None, {"004150": 1.0, "003550": 1.0}, [], [], SEED)
    assert odd_of(hold) == [["003550", "2021-05-27", "odd"]]
    known = T.known_lists({}, (), SEED, T.load_no(T.NO_PATH))
    assert T.match(known, "004150", ["2020-05-22"]) == ["judgedNo"]


def test_the_rule_is_pure_bounded_and_never_stops_on_junk():
    seq = F.kr_hold_odd_seq(F.daum_rows_by_day(DAUM["003550"]))
    snap = json.dumps(seq)
    assert [e["d"] for e in F.kr_hold_odd_find(seq)] == ["2021-05-27"] and json.dumps(seq) == snap
    assert F.kr_hold_odd_find(seq, start="2021-05-28") == [] and F.kr_hold_odd_find(seq, end="2021-05-26") == []
    assert [e["d"] for e in F.kr_hold_odd_find(seq, start="2021-05-27", end="2021-05-27")] == ["2021-05-27"]
    for junk in (None, [], [None, 5, "x"], [{"d": "2021-01-04"}], [{"d": "2021-01-04", "c": 1, "s": 1}, {"d": "2021-01-05", "c": "x", "s": None}],
                 [{"d": "2021-01-04", "c": 100, "s": 100, "v": 0}, {"d": "2021-01-05", "c": 0, "s": 50, "b": 100, "v": 0}]):
        assert F.kr_hold_odd_find(junk) == [], junk
    # 기준가를 읽을 수 없는 날 (다음이 숨기고 그날 거래가 있음): base None — 도구가 시드 줄을 만들지 않아요
    rows = [{"d": "2021-01-04", "c": 1000, "b": 1000, "s": 1000, "v": 0}, {"d": "2021-01-05", "c": 1000, "b": 1000, "s": 1000, "v": 0},
            {"d": "2021-01-06", "c": 1000, "b": 1000, "s": 1000, "v": 0}, {"d": "2021-01-07", "c": 1000, "b": 1000, "s": 1000, "v": 10},
            {"d": "2021-01-08", "c": 5000, "b": None, "s": 200, "v": 10}]
    rows[3]["v"] = 0
    e = F.kr_hold_odd_find(rows)
    assert len(e) == 1 and e[0]["how"] == "hidden" and e[0]["base"] is None and T.seed_line("000100", e[0], "merge") is None


def test_the_seed_numbers_check_is_the_rule_on_one_line():
    assert F.kr_hold_odd_ok(126500, 119500, 172557131, 157300993)
    assert F.kr_hold_odd_ok(1000, 995, 1000, 1030) and not F.kr_hold_odd_ok(1000, 996, 1000, 1030)       # 0.5% 이상 · 3% 이상
    assert not F.kr_hold_odd_ok(1000, 995, 1000, 1029) and F.kr_hold_odd_ok(1000, 1005, 1030, 1000)
    for bad in ((0, 995, 1000, 1030), (1000, 995.5, 1000, 1030), (None, 1, 1, 2), (float("nan"), 1, 1, 2), (1000, 995, -1000, 1030), (2e8, 1, 1, 2),
                (1000, 995, 1000, 2e11), ("x", 1, 1, 2)):
        assert not F.kr_hold_odd_ok(*bad), bad


# ── 2. 시드 파일 ──────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_seed_file_loads_whole_with_the_counts_its_header_names():
    kinds = collections.Counter(c["kind"] for c in SEED)
    assert len(SEED) == 139 and len({c["t"] for c in SEED}) == 119
    assert kinds == {"spin": 63, "restructure": 37, "reduce": 16, "merge": 8, "split": 7, "bonus": 3, "unclear": 5}
    head = [ln for ln in seed_rows() if ln.startswith("# 줄 ")]
    assert head == [f"# 줄 {len(SEED)} · 종목 {len({c['t'] for c in SEED})} — " + " · ".join(f"{k} {kinds[k]}" for k in F.KR_HOLD_ODD_KINDS) + "."]
    assert all(c["day"] == max(c["d"], c["dp"] or c["d"]) for c in SEED) and sum(1 for c in SEED if c["dp"]) == 12
    assert all(F.kr_hold_odd_ok(c["close"], c["base"], c["sa"], c["sb"]) for c in SEED)
    assert F.load_kr_hold_odd() == SEED                                                            # 오늘 날짜 (KST) 로도


def test_the_seed_does_not_repeat_another_list():
    """시드의 사건은 같은 종목 ± KR_HOLD_NEAR_DAYS 안에 분할 시드 · 무상증자 시드 · KR_HOLD_MANUAL · KR_HOLD_NO_EFFECT · 고정 표 · 판정 목록 (사건이 아님)
    의 날이 없어요 (감사가 그렇게 골랐어요 · 겹치면 사람이 둘 중 하나를 정해야 해요)."""
    known = T.known_lists({}, (), [], T.load_no(T.NO_PATH))
    clash = [(c["t"], c["d"], T.match(known, c["t"], [c["d"], c["dp"]])) for c in SEED if T.match(known, c["t"], [c["d"], c["dp"]])]
    assert clash == []


def tampered(tmp_path, fn, name="seed.csv"):
    lines = seed_rows()
    i = lines.index(LG)
    lines[i] = fn(lines[i])
    p = tmp_path / name
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(p)


def cols(ln, **kw):
    p = ln.split(",")
    for k, v in kw.items():
        p[F.KR_HOLD_ODD_HEAD.split(",").index(k)] = v
    return ",".join(p)


@pytest.mark.parametrize("fn, why", [
    (lambda ln: cols(ln, kind="spinoff"), "모르는 종류"),
    (lambda ln: cols(ln, code="03550"), "코드 모양"),
    (lambda ln: cols(ln, code="003550", date="2015-12-30"), "2016 앞"),
    (lambda ln: cols(ln, date="2026-12-10"), "오늘 뒤"),
    (lambda ln: cols(ln, date="2021-5-27"), "날짜 모양"),
    (lambda ln: cols(ln, price_date="2021-05-27"), "두 날이 같음"),
    (lambda ln: cols(ln, price_date="2021-07-01"), "두 날이 31일 넘게 떨어짐"),
    (lambda ln: cols(ln, shares_after="175000000"), "주식 수가 3% 미만으로 바뀜"),
    (lambda ln: cols(ln, base="126500"), "기준가가 그대로"),
    (lambda ln: cols(ln, base="126000"), "기준가가 0.5% 미만으로 움직임"),
    (lambda ln: cols(ln, close="126500.5"), "정수가 아님"),
    (lambda ln: cols(ln, base="0"), "0"),
    (lambda ln: cols(ln, base="nan"), "숫자가 아님"),
    (lambda ln: cols(ln, base=""), "빈 칸"),
    (lambda ln: ln + ",x", "칸이 열"),
    (lambda ln: ",".join(ln.split(",")[:8]), "칸이 여덟"),
    (lambda ln: cols(ln, rcept_no="2021031100076"), "접수번호 13자리"),
    (lambda ln: cols(ln, rcept_no="20261210000001"), "접수번호가 오늘 뒤"),
    (lambda ln: cols(ln, rcept_no="20211331000001"), "접수번호 날짜가 틀림"),
    (lambda ln: ln + "\n" + ln, "같은 줄 두 번"),
])
def test_the_loader_rejects_the_whole_file_on_one_bad_line(tmp_path, fn, why):
    p = tampered(tmp_path, fn)
    with pytest.raises(RuntimeError, match=r"seed\.csv \d+번째 줄: 0?03550,"):
        F.load_kr_hold_odd(p, today=TODAY)


def test_the_loader_rejects_a_wrong_header_and_a_missing_file(tmp_path):
    p = tmp_path / "seed.csv"
    p.write_text("\n".join(seed_rows()).replace(F.KR_HOLD_ODD_HEAD, "code,date,close,base") + "\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="머리줄"):
        F.load_kr_hold_odd(str(p), today=TODAY)
    p.write_text("# 머리말만\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="머리줄"):
        F.load_kr_hold_odd(str(p), today=TODAY)
    with pytest.raises(OSError):
        F.load_kr_hold_odd(str(tmp_path / "없음.csv"), today=TODAY)
    good = tampered(tmp_path, lambda ln: ln, "same.csv")                                            # 그대로 옮긴 사본은 받아요
    assert F.load_kr_hold_odd(good, today=TODAY) == SEED


# ── 3. 목록에 더하기 ────────────────────────────────────────────────────────────────────────────────────────────────

def test_only_stocks_in_todays_list_get_odd_entries_and_a_pair_uses_the_later_day():
    pair = [c for c in SEED if c["t"] == "000300"][0]
    assert (pair["d"], pair["dp"], pair["day"]) == ("2024-10-25", "2024-10-28", "2024-10-28")
    listed = {"003550": 1.0, "012450": 1.0, "000300": 1.0}
    hold, carried, n = F.kr_hold_odd_add([], None, listed, [], [], SEED)
    assert hold == [["000300", "2024-10-28", "odd"], ["003550", "2021-05-27", "odd"], ["012450", "2024-09-27", "odd"]]
    assert carried is None and n == {"odd": 3, "unlisted": len(SEED) - 3}


def test_an_entry_near_a_row_nofile_fixed_table_or_no_effect_event_drops(monkeypatch):
    """같은 종목의 실린 줄 · nofile (기준가의 날 칸 포함) · 고정 표 · 주식 수가 바뀌지 않은 사건 (KR_HOLD_NO_EFFECT) 이 그 사건의 두 날 ± KR_HOLD_NEAR_DAYS
    안이면 빠져요 (앱이 이미 그 줄로 주식 수를 바꾸거나 빼요). 한 날 넘게 떨어진 것은 다른 사건이라 남아요."""
    n = F.KR_HOLD_NEAR_DAYS
    odd = [entry("000100", "2020-03-02"), entry("000200", "2020-03-02"), entry("000300", "2020-03-02", "2020-03-04"), entry("000400", "2020-03-02"),
           entry("126340", "2020-09-25"), entry("000500", "2020-03-02")]
    rows = [["000100", plus("2020-03-02", n), 0.5], ["000500", plus("2020-03-02", n + 1), 0.5]]
    nofile = [["000200", plus("2020-03-02", -n), 0.2, "nodoc"], ["000300", "2019-01-01", 0.2, "nodoc", plus("2020-03-04", n)]]
    monkeypatch.setitem(F.KR_SPLIT_OVERRIDES, ("000400", plus("2020-03-02", 3)), 2.0)
    listed = {x["t"]: 1.0 for x in odd}
    hold, _c, cnt = F.kr_hold_odd_add([], None, listed, rows, nofile, odd)
    assert hold == [["000500", "2020-03-02", "odd"]]
    assert cnt == {"row": 1, "nofile": 2, "fixed": 1, "noeffect": 1, "odd": 1}


def test_hanwha_on_nofile_is_not_listed_twice():
    """한화 000880 2026-08-25 (인적분할 · 오늘 nofile 에 있어요): 규칙이 찾아도 (도구가 시드에 적어도) nofile 이 이겨요 — odd 줄이 생기지 않아요."""
    e = one("000880", "2026-08-25")
    c = {"t": "000880", "d": e["d"], "dp": None, "day": e["d"]}
    hold, _c, n = F.kr_hold_odd_add([], None, {"000880": 1.0}, [], [["000880", "2026-08-25", 0.756, "nodoc"]], [c])
    assert hold == [] and n == {"nofile": 1, "odd": 0}


def test_the_same_code_and_day_keeps_the_other_source_and_other_days_stay():
    """오늘 목록에 같은 (코드, 날짜) 가 다른 출처로 있으면 그 줄 그대로 (dup · 한 줄만) · 같은 종목의 다른 날 줄과는 견주지 않아요 (다른 사건일 수 있어요)."""
    base = [["003550", "2021-05-27", "manual"], ["012450", "2024-09-30", "wait"]]
    hold, _c, n = F.kr_hold_odd_add(base, None, {"003550": 1.0, "012450": 1.0}, [], [], SEED)
    assert hold == [["003550", "2021-05-27", "manual"], ["012450", "2024-09-27", "odd"], ["012450", "2024-09-30", "wait"]]
    assert n["dup"] == 1 and n["odd"] == 1


def test_the_pipeline_adds_the_seed_entries_and_logs_the_count(log):
    """kr_splits_fields (oseed) · kr_splits_step (bonus · 시드를 스스로 읽어요 · main 그대로): LG · 한화에어로스페이스 · 한화3우B 의 odd 줄 · 사람이 확인한
    표 (manual) 는 그대로 · 시드를 주지 않은 부름 (시험의 예전 길) 은 odd 줄 없이."""
    kr = K.kr_rows("003550", "012450", "00088K", "005930")
    _rows, info = F.kr_splits_fields(None, kr, [], None, TODAY, seed=[], px_date=PX, bseed=[], oseed=SEED)
    assert odd_of(info["hold"]) == [["00088K", "2026-08-25", "odd"], ["003550", "2021-05-27", "odd"], ["012450", "2024-09-27", "odd"]]
    assert [x for x in info["hold"] if x[2] == "manual"] == sorted([t, d, "manual"] for t, d in F.KR_HOLD_MANUAL) and "holdErr" not in info
    assert log.has("· 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd · data/kr_hold_seed.csv) 139 중 3줄을 더했어요", "unlisted 136")
    _rows, info = F.kr_splits_fields(None, kr, [], None, TODAY, seed=[], px_date=PX, bseed=[])
    assert odd_of(info["hold"]) == []
    sp = {"splits": [], "splitsFrom": V.SPLITS_FROM}
    out = F.kr_splits_step(sp, None, kr, None, TODAY, [], px_date=PX, daum=lambda c, n: 1 / 0, bonus=True, bseed=[])
    assert odd_of(out["splitsKr"]["hold"]) == [["00088K", "2026-08-25", "odd"], ["003550", "2021-05-27", "odd"], ["012450", "2024-09-27", "odd"]]
    assert not out["splitsKr"].get("holdErr")


def test_the_published_entries_are_codes_dates_and_a_known_source():
    _rows, info = F.kr_splits_fields(None, K.kr_rows(*{c["t"] for c in SEED}), [], None, TODAY, seed=[], px_date=PX, bseed=[], oseed=SEED)
    odd = odd_of(info["hold"])
    assert len(odd) == len(SEED) and sorted(x[:2] for x in odd) == sorted([c["t"], c["day"]] for c in SEED)
    for x in info["hold"]:
        assert len(x) == 3 and F.kr_split_code(x[0]) and F._kr_day(x[1]) and x[2] in F.KR_HOLD_SRC, x
    assert V.kr_hold_list(info) == (info["hold"], 0, 0, None)


# ── 4. 시드를 읽지 못한 날 · 더하다 멈춘 날 ─────────────────────────────────────────────────────────────────────────────

PREV = {"splitsKr": {"hold": [["003550", "2021-05-27", "odd"], ["999990", "2020-01-02", "odd"], ["000100", "2026-01-05", "wait"],
                              ["000300", "2024-10-28", "odd"]]}}


def step(prev, kr, monkeypatch=None):
    sp = {"splits": [], "splitsFrom": V.SPLITS_FROM}
    return F.kr_splits_step(sp, prev, kr, None, TODAY, [], px_date=PX, daum=lambda c, n: 1 / 0, bonus=True, bseed=[])["splitsKr"]


def test_an_unreadable_seed_carries_the_last_odd_entries_and_sets_holderr(log, monkeypatch, tmp_path):
    """시드를 읽지 못한 날 (파일이 없음 · 틀린 줄 하나): 지난 발행본의 odd 줄을 이어요 (오늘 목록의 종목만 · 실린 줄 등은 빠져요) · holdErr (관문 경고) ·
    크게 (수와 함께). 지난 발행본의 다른 출처 줄은 오늘 만든 것 그대로."""
    monkeypatch.setattr(F, "KR_HOLD_ODD_PATH", str(tmp_path / "없음.csv"))
    sk = step(PREV, K.kr_rows("003550", "000300", "005930"))
    assert odd_of(sk["hold"]) == [["000300", "2024-10-28", "odd"], ["003550", "2021-05-27", "odd"]] and sk["holdErr"] is True
    assert log.has("!! 보유 종목 빼기 목록의 시드 (data/kr_hold_seed.csv", "FileNotFoundError", "지난 발행본의 odd 줄을 이어요")
    assert log.has("!! 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd) — 시드를 읽지 못했어요", "이어 2줄", "unlisted 1", "holdErr")
    log.lines.clear()
    monkeypatch.setattr(F, "KR_HOLD_ODD_PATH", tampered(tmp_path, lambda ln: cols(ln, kind="spinoff")))
    sk = step(PREV, K.kr_rows("003550", "012450"))
    assert odd_of(sk["hold"]) == [["003550", "2021-05-27", "odd"]] and sk["holdErr"] is True             # 012450 은 시드에만 · 오늘은 잇기만
    assert log.has("!! 보유 종목 빼기 목록의 시드", "RuntimeError", "번째 줄: 003550")
    # 지난 발행본에 목록이 없으면 이을 것 없이 (그래도 holdErr · 크게)
    log.lines.clear()
    sk = step(None, K.kr_rows("003550"))
    assert odd_of(sk["hold"]) == [] and sk["holdErr"] is True and log.has("!! 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd)", "이어 0줄")


def test_carried_entries_still_drop_near_a_row():
    hold, carried, n = F.kr_hold_odd_add([], PREV, {"003550": 1.0, "000300": 1.0}, [["003550", "2021-05-30", 0.9]], [], None)
    assert hold == [["000300", "2024-10-28", "odd"]] and carried and n == {"row": 1, "unlisted": 1, "odd": 1}


def test_a_stop_while_adding_carries_and_a_second_stop_adds_nothing(log, monkeypatch):
    real = F.kr_hold_odd_add
    calls = []

    def once(*a):
        calls.append(a[-1])
        if len(calls) == 1:
            raise KeyError("x")
        return real(*a)
    monkeypatch.setattr(F, "kr_hold_odd_add", once)
    hold, err = F.kr_hold_odd_step([["000100", "2026-01-05", "wait"]], PREV, {"003550": 1.0, "000100": 1.0}, [], [], SEED)
    assert err is True and calls[1] is None and hold == [["000100", "2026-01-05", "wait"], ["003550", "2021-05-27", "odd"]]
    assert log.has("!! 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd) — 시드의 줄을 더하다 멈췄어요 (KeyError", "이어 1줄")
    monkeypatch.setattr(F, "kr_hold_odd_add", lambda *a: 1 / 0)
    hold, err = F.kr_hold_odd_step([["000100", "2026-01-05", "wait"]], PREV, {"003550": 1.0}, [], [], SEED)
    assert err is True and hold == [["000100", "2026-01-05", "wait"]]
    assert log.has("!! 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd)", "잇지 못했어요 (ZeroDivisionError)", "splitsKr.holdErr")
    # 파이프라인 전체: 멈춰도 오늘 목록은 싣고 holdErr
    _rows, info = F.kr_splits_fields(None, K.kr_rows("003550"), [], None, TODAY, seed=[], px_date=PX, bseed=[], oseed=SEED)
    assert info["holdErr"] is True and odd_of(info["hold"]) == []


def test_when_the_whole_step_stops_the_last_odd_entries_are_carried(log, monkeypatch):
    """한국 분할 단계 전체가 멈춘 날 (kr_splits_carry): 지난 발행본의 목록을 그대로 (odd 줄 포함) · holdErr."""
    monkeypatch.setattr(F, "_kr_splits_fields", lambda *a: 1 / 0)
    _rows, info = F.kr_splits_fields(PREV, K.kr_rows("003550"), [], None, TODAY, seed=[], px_date=PX, bseed=[], oseed=SEED)
    assert info["holdErr"] is True and ["003550", "2021-05-27", "odd"] in info["hold"] and ["000300", "2024-10-28", "odd"] in info["hold"]


# ── 5. 관문의 이름 · 파일 설명 · 도구 ──────────────────────────────────────────────────────────────────────────────────

def test_the_gate_names_the_source_and_only_warns():
    """관문 줄 (경고만): odd 줄은 '목록 밖 사건 (시드)' 로 세요 · 필수 종목 (012450 한화에어로스페이스 2024-09-27 인적분할) 은 예전처럼 경고 줄에 이름이
    나와요 (그 전에 산 보유를 빼요 · 사람이 볼 일)."""
    assert V.KR_HOLD_SRC_KO["odd"] == "목록 밖 사건 (시드)" and set(F.KR_HOLD_SRC) == set(V.KR_HOLD_SRC_KO)
    cur, _p, _f = K.gate_pair()
    cur["data"]["splitsKr"]["hold"] = [["003550", "2021-05-27", "odd"]]
    rep = V.Report()
    V.check_kr_split_hold(rep, cur["data"])
    r = T196.row(rep, V.KR_HOLD_ROW)
    assert r[3] == "PASS" and "목록 밖 사건 (시드) 1" in r[1], r
    cur["data"]["splitsKr"]["hold"] = [["012450", "2024-09-27", "odd"]]
    rep = V.Report()
    V.check_kr_split_hold(rep, cur["data"])
    r = T196.row(rep, V.KR_HOLD_ROW)
    assert r[3] == "WARN" and "필수 종목 1: 012450" in r[1], r
    assert "012450" in V.KR_SPLIT_MUST and [c["d"] for c in SEED if c["t"] == "012450"] == ["2024-09-27"]


def test_the_file_description_names_the_source():
    u = F.UNITS["splitsKr"]
    assert "odd 어느 목록에도 없어" in u and "data/kr_hold_seed.csv" in u
    assert not [p for p, v in V.text_values({"splitsKr": u}) if V.BAD_WORD.search(v)]
    assert "odd" in F.KR_HOLD_SRC and list(F.KR_HOLD_SRC).index("odd") == list(F.KR_HOLD_SRC).index("manual") + 1


def test_the_tool_writes_a_line_only_when_the_file_reads_back(tmp_path):
    p = tmp_path / "seed.csv"
    p.write_text("\n".join(seed_rows()) + "\n", encoding="utf-8")
    e = one("000880", "2026-08-25")
    ln = T.seed_line("000880", e, "spin", "20260514000430")
    assert ln == "000880,2026-08-25,,%d,%d,%d,%d,spin,20260514000430" % (e["close"], e["base"], e["sa"], e["sb"])
    assert T.write_seed(str(p), [ln], TODAY) == len(SEED) + 1
    back = F.load_kr_hold_odd(str(p), today=TODAY)
    assert [c["t"] for c in back].count("000880") == 1 and [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("#")] == \
        [ln for ln in seed_rows() if ln.startswith("#")]
    before = p.read_text(encoding="utf-8")
    with pytest.raises(RuntimeError):
        T.write_seed(str(p), [cols(ln, code="000990", base=str(int(e["close"])))], TODAY)               # 기준가가 그대로 — 받지 않아요
    assert p.read_text(encoding="utf-8") == before and not os.path.exists(str(p) + ".tmp")


def test_the_tool_reads_accept_arguments():
    assert T.parse_accept(["003550:2021-05-27:spin:20210311000768", "000880:2026-08-25:unclear"]) == [
        ("003550", "2021-05-27", "spin", "20210311000768"), ("000880", "2026-08-25", "unclear", "")]
    for bad in ("003550:2021-05-27", "003550:2021-05-27:spinoff", "3550:2021-05-27:spin", "003550:2021-05-27:spin:123", "003550:어제:spin"):
        with pytest.raises(ValueError):
            T.parse_accept([bad])


def run_tool(tmp_path, capsys, data, *more):
    cache = tmp_path / "daum"
    cache.mkdir(exist_ok=True)
    for c, js in DAUM.items():
        with gzip.open(cache / f"{c}.json.gz", "wb") as f:
            f.write(json.dumps(js).encode("utf-8"))
    dp = tmp_path / "data.json"
    dp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    code = T.main(["--data", str(dp), "--cache", str(cache), *more])
    return code, capsys.readouterr().out


def test_the_tool_shows_only_new_candidates_without_the_network(tmp_path, capsys, monkeypatch):
    """받아 둔 다음 줄 (픽스처) 로만 (받지 않아요): 여덟 종목의 후보 8 이 모두 이미 목록에 있어 사람이 판정할 새 후보 0 (SK텔레콤 · 101140 은 사람이 확인한
    표 · 043220 · 한화 · 비나텍은 분할 시드 · 비나텍은 KR_HOLD_NO_EFFECT 도 · LG 는 이 시드 · 한솔 · 이루온은 판정 목록). 시드 줄을 다음 시세로 다시 봐요
    (LG: 규칙이 다시 찾고 숫자가 같아요). 감사 다시 하기 (--ignore-seed: 이 시드와 판정 목록을 목록으로 치지 않아요) 는 LG · 한솔이 새 후보 · --all 은 규칙
    밖의 이루온도."""
    monkeypatch.setattr(F, "_fetch_daum_days", lambda *a: pytest.fail("네트워크"))
    data = {"asOf": "2026-12-09", "pxDate": PX, "stocks": [{"t": c, "nk": c, "cls": "kr"} for c in DAUM], "splitsKr": {}}
    code, out = run_tool(tmp_path, capsys, data)
    assert code == 0, out
    assert "· 후보 8 (종목 8 · 같은 날 6 · 두 날 1 · 기준가를 숨긴 날 1) · 규칙을 지남 (거래정지 · 코넥스 이전상장 아님) 6 · 이미 목록에 있음 8 " \
        "(출처별: judgedNo 2 · manual 2 · noEffect 1 · oddSeed 1 · splitSeed 3)" in out, out
    assert "· 사람이 판정할 새 후보 (어느 목록에도 없고 규칙을 지남) 0" in out
    assert "!! 다음 줄이 시작일 2016-01-01 뒤에야 시작하는 종목 8" in out                                 # 픽스처는 사건 앞뒤만
    assert "시드 139줄을 다음 시세로 다시 봤어요: 규칙이 다시 찾지 못함 0 · 숫자가 다름 0 · 오늘 다음에서 읽지 않은 종목 118" in out
    code, out = run_tool(tmp_path, capsys, data, "--ignore-seed", "--all")
    assert code == 0, out
    new = out.split("새 후보 (어느 목록에도 없고 규칙을 지남) ")[1].split("\n· 규칙 밖")[0]
    assert new.startswith("2:") and "003550" in new and "004150" in new and "LG" not in new, new
    rest = out.split("어느 목록에도 없는 후보 ")[1]
    assert rest.startswith("1:") and "065440" in rest and "거래정지 0줄" in rest, rest


def test_the_tool_writes_only_todays_unlisted_candidates(tmp_path, capsys, monkeypatch):
    """--accept: 오늘 찾은 후보 (주식 수가 바뀐 날) 이고 어느 목록에도 없을 때만 · 하나라도 틀리면 아무것도 쓰지 않아요 · 이미 시드에 있는 사건을 감사 다시
    하기로 또 적으면 다시 읽기가 받지 않아 쓰지 않아요 (종료 코드 2). 시드에서 LG 줄을 뺀 사본에 다시 적으면 그 줄과 똑같아요."""
    monkeypatch.setattr(F, "_fetch_daum_days", lambda *a: pytest.fail("네트워크"))
    seed = tmp_path / "seed.csv"
    seed.write_text("\n".join(ln for ln in seed_rows() if ln != LG) + "\n", encoding="utf-8")
    data = {"asOf": "2026-12-09", "pxDate": PX, "stocks": [{"t": c, "nk": c, "cls": "kr"} for c in DAUM], "splitsKr": {}}
    before = seed.read_text(encoding="utf-8")
    code, out = run_tool(tmp_path, capsys, data, "--seed", str(seed), "--accept", "017670:2021-11-29:spin", "003550:2021-05-28:spin")
    assert code == 2 and "017670 2021-11-29 (이미 목록에 있어요: manual)" in out and "003550 2021-05-28 (오늘 찾은 후보가 아니에요" in out, out
    assert seed.read_text(encoding="utf-8") == before
    code, out = run_tool(tmp_path, capsys, data, "--seed", str(seed), "--accept", "003550:2021-05-27:spin:20210311000768")
    assert code == 0 and "· 시드에 1줄을 더했어요" in out, out
    assert seed.read_text(encoding="utf-8").splitlines() == seed_rows() and F.load_kr_hold_odd(str(seed), today=TODAY) == SEED
    code, out = run_tool(tmp_path, capsys, data, "--seed", str(seed), "--ignore-seed", "--accept", "003550:2021-05-27:spin")
    assert code == 2 and "!! 시드에 적지 않았어요" in out and seed.read_text(encoding="utf-8").splitlines() == seed_rows()
    assert T.main(["--data", str(tmp_path / "data.json"), "--cache", str(tmp_path / "daum"), "--accept", "003550:2021-05-27"]) == 1
