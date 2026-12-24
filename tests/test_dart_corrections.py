# -*- coding: utf-8 -*-
"""(2026-12-24) 정정 공시 · 같은 키의 새 보고서 다시 읽기 (fetch_data dart_corr_* · DartClient.report · 네트워크 없음).

찾은 DART 정기보고서(000)는 90일 뒤에야 다시 확인해서, 그 사이에 낸 [기재정정] 보고서를 읽지 않았어요 (12-24 확인: 412540 제일엠앤에스 PER 9.8 ·
정정본은 적자 · 자본 −789.7억). 6개월 회계기간 리츠는 한 해에 반기보고서를 두 번 같은 키로 내서 둘째 것도 읽지 않았어요 (350520).

픽스처 tests/fixtures/dart_corrections_samples.json 은 2026-12-24 에 받은 실제 DART 응답에서 옮긴 거예요: 정기보고서 목록(list.json) 줄 7개와
재무제표(fnlttSinglAcntAll) · 배당(alotMatter) 응답의 줄 몇 개 (412540 정정본 · 350520 둘째 반기보고서 · 365340 은 목록에 정정이 있는데 DART 가 아직
예전 보고서 20260602000219 를 줘요). 인증키는 응답에 없어요.
"""
import datetime as dt
import gzip
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402

with open(os.path.join(ROOT, "tests", "fixtures", "dart_corrections_samples.json"), encoding="utf-8") as _f:
    FIX = json.load(_f)
CORP = FIX["corp"]                                   # 종목 코드 → 기업코드
LIST = FIX["list"]
ST = FIX["statements"]
TODAY = dt.date(2026, 12, 25)


def row(t, nm):
    return dict(next(r for r in LIST if r["stock_code"] == t and r["report_nm"] == nm))


def ent(at, d=None, **x):
    return {"st": "000", "at": at, "d": {"old": 1} if d is None else d, **x}


def old_d(key, f=0.5):
    """저장된 예전 보고서처럼: 픽스처 줄의 금액을 바꿔 지금 해석으로 읽은 값 (다른 다시 받기 표시에 걸리지 않게 · 값만 달라요)."""
    rows = []
    for r in ST[key]["rows"]:
        r = dict(r)
        for c in ("thstrm_amount", "frmtrm_amount", "bfefrmtrm_amount"):
            if str(r.get(c) or "").lstrip("-").isdigit():
                r[c] = str(int(int(r[c]) * f))
        rows.append(r)
    parse = F.parse_dart_dividend if key.endswith("DIV2") else F.parse_dart_quarter if "|11011|" not in key else F.parse_dart_list
    return parse(rows)


# ── 1. 보고서 이름 → 키 ────────────────────────────────────────────────
def test_report_names_map_to_cache_keys():
    assert F.dart_corr_key("[기재정정]사업보고서 (2025.12)") == (2025, "11011", True)
    assert F.dart_corr_key("반기보고서 (2026.09)") == (2026, "11012", False)          # 리츠의 둘째 반기보고서 (그해 · 11012)
    assert F.dart_corr_key("반기보고서 (2026.10)") == (2026, "11012", False)
    assert F.dart_corr_key("[기재정정]분기보고서 (2026.03)") == (2026, "11013", True)
    assert F.dart_corr_key("분기보고서 (2026.09)") == (2026, "11014", False)
    assert F.dart_corr_key("분기보고서 (2026.06)") == (2026, "11013", False)          # 3월 결산 1분기
    assert F.dart_corr_key("분기보고서 (2026.12)") == (2026, "11014", False)          # 3월 결산 3분기
    for nm in ("[첨부정정]사업보고서 (2024.12)", "[첨부추가]분기보고서 (2026.09)", "[기타]사업보고서 (2025.12)", "증권신고서",
               "사업보고서 (2025.13)", "", None):
        assert F.dart_corr_key(nm) is None, nm


def test_rcept_takes_the_newest_receipt_number():
    assert F.dart_rcept(ST["412540|2025|11011|CFS"]["rows"]) == "20261214000488"
    assert F.dart_rcept([{"rcept_no": "20250922000269"}, {"rcept_no": "20260323001319"}, {"rcept_no": "x"}]) == "20260323001319"
    assert F.dart_rcept([{"a": 1}]) is None and F.dart_rcept(None) is None


# ── 2. 고르는 규칙 ────────────────────────────────────────────────────
def test_a_correction_filed_after_the_saved_copy_is_picked():
    it = {"rc": "20261214000488", "d": "2026-12-15", "c": True}
    assert F.dart_corr_due(ent("2026-11-09"), it)                       # 412540: 11-09 에 저장 · 12-15 정정
    assert F.dart_corr_due(ent("2026-12-15"), it)                       # 정정한 날 저장한 항목은 정정 전 것일 수 있어요 → 다시
    assert not F.dart_corr_due(ent("2026-12-19"), it)                   # 정정 뒤 3일(DART_CORR_MARGIN)이 넘어 저장 → 이미 정정본 (리뷰 #295 S2)
    assert not F.dart_corr_due(ent("2026-11-09", rc="20261214000488"), it)       # 접수번호가 있으면 그것으로: 같은 보고서
    assert F.dart_corr_due(ent("2026-12-20", rc="20260615000296"), it)  # 저장한 날이 나중이어도 접수번호가 앞이면 다시
    assert not F.dart_corr_due({"st": "013", "at": "2026-11-09", "d": None}, it)  # 아직 없음은 예전 규칙이 읽어요
    assert not F.dart_corr_due(None, it)


def test_an_original_filed_the_day_it_was_saved_is_not_picked_but_a_later_one_is():
    orig = {"rc": "20261113001702", "d": "2026-11-16", "c": False}
    assert not F.dart_corr_due(ent("2026-11-16"), orig)                 # 처음 낸 보고서를 낸 날 저장 = 바로 그 보고서
    assert F.dart_corr_due(ent("2026-11-09"), orig)                     # 리츠: 첫 반기보고서로 저장한 키에 둘째 반기보고서


def test_the_receipt_date_is_the_early_one_for_originals_and_the_late_one_for_corrections():
    """412540 3분기 원본: 접수번호 20261113… · 목록 접수일 11-16 (금요일 근무시간 뒤). 11-14 에 저장한 항목은 바로 그 보고서예요.
    (리뷰 #295 S1: 정정이 아닌 분기보고서는 고르지 않아서, 같은 접수번호 · 접수일을 반기보고서 (리츠의 둘째 원본) 로 봐요)"""
    k3 = f"{CORP['412540']}|2026|11012|CFS"
    half = dict(row("412540", "분기보고서 (2026.09)"), report_nm="반기보고서 (2026.09)")
    pend = {}
    F.dart_corr_pick([half], CORP, {k3: ent("2026-11-14")}, TODAY, pend)
    assert pend == {}
    F.dart_corr_pick([half], CORP, {k3: ent("2026-11-12")}, TODAY, pend)
    assert pend[k3]["d"] == "2026-11-13"
    ka = f"{CORP['412540']}|2025|11011|CFS"                                  # 정정: 접수번호 20261214… · 목록 접수일 12-15 → 12-15
    F.dart_corr_pick([row("412540", "[기재정정]사업보고서 (2025.12)")], CORP, {ka: ent("2026-12-15")}, TODAY, pend)
    assert pend[ka]["d"] == "2026-12-15"


def pick_entries():
    c = CORP
    return {
        f"{c['412540']}|2025|11011|CFS": ent("2026-11-09", old_d("412540|2025|11011|CFS")),
        f"{c['412540']}|2025|11011|DIV2": ent("2026-11-09", old_d("412540|2025|11011|DIV2")),
        f"{c['412540']}|2026|11014|CFS": ent("2026-11-16"),             # 3Q 원본을 낸 날 저장
        f"{c['350520']}|2026|11012|CFS": ent("2026-11-09", old_d("350520|2026|11012|CFS")),   # 리츠: 5월 반기보고서로 저장
        f"{c['024900']}|2024|11011|CFS": ent("2026-11-09"),             # 첨부정정
        f"{c['037460']}|2026|11013|CFS": ent("2026-05-15"),             # 1분기 정정 (이 회사가 쓰는 분기는 3분기)
        f"{c['037460']}|2026|11014|CFS": ent("2026-11-14"),
        f"{c['365340']}|2025|11011|CFS": ent("2026-11-09", old_d("365340|2025|11011|CFS", 1)),
        f"{c['368970']}|2025|11011|CFS": ent("2026-12-25", rc="20261224000526"),   # 정정 뒤에 저장 (그 정정의 접수번호 · 리뷰 #295 S2 뒤)
    }


def test_pick_keeps_only_newer_filings_for_saved_keys_of_our_stocks():
    pend = {}
    n = F.dart_corr_pick(LIST, CORP, pick_entries(), TODAY, pend)
    c = CORP
    assert set(pend) == {f"{c['412540']}|2025|11011|CFS", f"{c['412540']}|2025|11011|DIV2", f"{c['350520']}|2026|11012|CFS",
                         f"{c['037460']}|2026|11013|CFS", f"{c['365340']}|2025|11011|CFS"}
    assert n["rows"] == 7 and n["attach"] == 1 and n["corr"] == 4 and n["orig"] == 2 and n["keys_new"] == 5
    it = pend[f"{c['412540']}|2025|11011|CFS"]
    assert it == {"rc": "20261214000488", "d": "2026-12-15", "c": True, "nm": "[기재정정]사업보고서 (2025.12)", "t": "412540",
                  "n": "제일엠앤에스", "f": "2026-12-25"}
    pend2 = {}
    F.dart_corr_pick(LIST, {"412540": CORP["412540"]}, pick_entries(), TODAY, pend2)     # 우리 종목이 아니면 빼요
    assert {k.split("|")[0] for k in pend2} == {CORP["412540"]}


def test_a_newer_filing_replaces_an_older_pending_one_and_an_older_never_does():
    k = f"{CORP['412540']}|2025|11011|CFS"
    pend = {k: {"rc": "20260615000296", "d": "2026-06-15", "c": True, "f": "2026-12-20"}}
    n = F.dart_corr_pick([row("412540", "[기재정정]사업보고서 (2025.12)")], CORP, pick_entries(), TODAY, pend)
    assert pend[k]["rc"] == "20261214000488" and pend[k]["f"] == "2026-12-25" and n["keys_newer"] == 1 and n["keys_new"] == 1   # CFS 는 바꿔요 · DIV2 는 새로
    old = dict(row("412540", "[기재정정]사업보고서 (2025.12)"), rcept_no="20260331004970", rcept_dt="20260331")
    F.dart_corr_pick([old], CORP, {k: ent("2026-01-01")}, TODAY, pend)
    assert pend[k]["rc"] == "20261214000488"


# ── 3. DartClient 로: 쓰는 항목만 한 번 다시 읽기 ────────────────────────
class Fake:
    """DartClient.get 을 바꿔요: list.json 은 픽스처 목록 (쪽마다 · total_count), 재무제표 · 배당은 키마다 정한 응답. 부른 것을 적어요."""
    def __init__(self, list_rows=LIST, answers=None):
        self.list_rows, self.answers, self.calls, self.strict = list(list_rows), dict(answers or {}), [], True

    def __call__(self, client, endpoint, params, timeout=25):
        p = dict(params)
        self.calls.append((endpoint, p))
        if endpoint == "list.json":       # 그 토막(bgn_de ~ end_de)에 낸 줄만 · 한 쪽 (100건 아래)
            got = [r for r in self.list_rows if p["bgn_de"] <= r["rcept_dt"] <= p["end_de"]]
            j = {"status": "000", "total_count": len(got), "list": got} if got else {"status": "013", "message": "조회된 데이타가 없습니다."}
        else:
            j = self.answers.get((endpoint, p["corp_code"], p["bsns_year"], p["reprt_code"], p.get("fs_div")))
            if j is None:
                if self.strict:
                    raise AssertionError(f"부르면 안 되는 조회: {endpoint} {p}")
                j = {"status": "013", "message": "조회된 데이타가 없습니다."}
        st = str(j.get("status")) if j else "예외"
        with client.lock:
            client.status[st] += 1
        return j

    def reads(self):
        return [(e, p["corp_code"], p["bsns_year"], p["reprt_code"], p.get("fs_div")) for e, p in self.calls if e != "list.json"]

    def lists(self):
        return [p for e, p in self.calls if e == "list.json"]


def answers():
    c = CORP
    fn = "fnlttSinglAcntAll.json"
    return {
        (fn, c["412540"], "2025", "11011", "CFS"): {"status": "000", "list": ST["412540|2025|11011|CFS"]["rows"]},
        ("alotMatter.json", c["412540"], "2025", "11011", None): {"status": "000", "list": ST["412540|2025|11011|DIV2"]["rows"]},
        (fn, c["350520"], "2026", "11012", "CFS"): {"status": "000", "list": ST["350520|2026|11012|CFS"]["rows"]},
        (fn, c["365340"], "2025", "11011", "CFS"): {"status": "000", "list": ST["365340|2025|11011|CFS"]["rows"]},   # 아직 예전 보고서
    }


def write_cache(path, entries, meta=None):
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump({"v": F.DART_CACHE_VERSION, "meta": meta or {}, "entries": entries}, f, ensure_ascii=False)


def read_cache(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def env(monkeypatch, tmp_path):
    for k in ("BAEPSAE_AUTO_RUN", "GITHUB_EVENT_NAME", "DRY_RUN"):
        monkeypatch.delenv(k, raising=False)
    lines = []
    monkeypatch.setattr(F, "log", lambda *a: lines.append(" ".join(str(x) for x in a)))
    fake = Fake(answers=answers())
    monkeypatch.setattr(F.DartClient, "get", lambda self, endpoint, params, timeout=25: fake(self, endpoint, params, timeout))
    path = str(tmp_path / "dart.json.gz")
    write_cache(path, pick_entries())
    return {"path": path, "lines": lines, "fake": fake, "mp": monkeypatch}


TARGETS = [{"t": t, "nk": ""} for t in CORP]


def start(env, today=TODAY, mode="cache"):
    c = F.DartClient("k", mode=mode, today=today, path=env["path"])
    on = F.dart_corr_start(c, TARGETS, CORP)
    return c, on


def run_site(c):
    """사이트가 쓰는 항목만 (enrich_with_dart 처럼): 사업보고서 · 배당 · 쓰는 분기 (037460 은 3분기 · 1분기는 쓰지 않아요)."""
    f1 = F.dart_financials(c, CORP["412540"], 2025)
    dv = F.dart_dividend(c, CORP["412540"], 2025)
    q = F.dart_quarter(c, CORP["350520"], 2026, "11012", fs="CFS")
    q3 = F.dart_quarter(c, CORP["037460"], 2026, "11014", fs="CFS")
    f2 = F.dart_financials(c, CORP["365340"], 2025)
    return f1, dv, q, q3, f2


def test_used_keys_are_read_again_once_and_unused_keys_never(env):
    c, on = start(env)
    assert on and [p["bgn_de"] for p in env["fake"].lists()] == ["20261105", "20261115", "20261125", "20261205", "20261215", "20261225"]
    f1, dv, q, q3, f2 = run_site(c)
    fn = "fnlttSinglAcntAll.json"
    assert env["fake"].reads() == [(fn, CORP["412540"], "2025", "11011", "CFS"), ("alotMatter.json", CORP["412540"], "2025", "11011", None),
                                   (fn, CORP["350520"], "2026", "11012", "CFS"), (fn, CORP["365340"], "2025", "11011", "CFS")]
    assert f1["_fin"]["eq"] == -789.7                                          # 412540 정정본 (자본 −789.7억)
    assert q["eq"] == 3201.4                                                   # 350520 둘째 반기보고서
    assert q3 == {"old": 1}                                                    # 037460 3분기: 정정은 1분기 → 부르지 않아요
    e = c.entries
    assert e[f"{CORP['412540']}|2025|11011|CFS"]["rc"] == "20261214000488" and e[f"{CORP['412540']}|2025|11011|CFS"]["at"] == "2026-12-25"
    assert e[f"{CORP['350520']}|2026|11012|CFS"]["rc"] == "20261116002219"
    assert c.corr_n["ok"] == 3 and c.corr_n["old"] == 1 and c.corr_n["fail"] == 0
    assert c.redo_tags == {} and c.revalidated == 0                           # 다른 다시 받기 · 90일 재확인이 아니라 이 길로 읽었어요
    pend = c.corr_st["pend"]
    assert set(pend) == {f"{CORP['037460']}|2026|11013|CFS", f"{CORP['365340']}|2025|11011|CFS"}
    assert pend[f"{CORP['365340']}|2025|11011|CFS"]["lt"] == "2026-12-25" and "u" not in pend[f"{CORP['037460']}|2026|11013|CFS"]
    # 같은 실행에서 또 불러도 다시 읽지 않아요 (하루 한 번)
    n0 = len(env["fake"].calls)
    run_site(c)
    assert len(env["fake"].calls) == n0
    F.dart_corr_end(c)
    end = [x for x in env["lines"] if "DART 정정 공시 다시 읽기: 새 보고서로 읽음" in x][-1]
    assert end.startswith("  !! ") and "새 보고서로 읽음 3: 350520 이지스레지던스리츠 (2026.2Q CFS), 412540 제일엠앤에스 (2025.연간 CFS), " \
                                       "412540 제일엠앤에스 (2025.연간 DIV2)" in end
    assert "DART 가 아직 예전 보고서를 줌 1 · 365340 성일하이텍 2025.연간 CFS 응답 20260602000219 < 목록 20261224000546" in end


def test_the_state_is_saved_with_the_cache_and_nothing_is_deleted(env):
    keys0 = set(read_cache(env["path"])["entries"])
    c, _ = start(env)
    run_site(c)
    c.save()
    js = read_cache(env["path"])
    assert js["v"] == F.DART_CACHE_VERSION == 3 and set(js["entries"]) == keys0         # 버전 그대로 · 항목을 지우지 않아요
    cs = js["meta"]["corrScan"]
    assert cs["to"] == "2026-12-24" and cs["day"] == "2026-12-25" and set(cs["pend"]) == set(c.corr_st["pend"])
    assert all(e["st"] == "000" for e in js["entries"].values())


def test_once_a_day_then_the_next_day_again_with_the_overlap(env):
    c, _ = start(env)
    run_site(c)
    c.save()
    assert env["fake"].lists()[0]["bgn_de"] == "20261105"                    # 상태가 없어요 → 50일 앞부터 (그보다 오래 읽지 않아요)
    n_list = len(env["fake"].lists())                                         # 10일 토막 6개 (11-05 ~ 12-25)
    assert n_list == 6
    c2, on = start(env)                                                        # 같은 날 둘째 실행: 목록을 다시 읽지 않아요
    assert on and len(env["fake"].lists()) == n_list
    assert any("오늘(KST 2026-12-25) 이미 읽었어요" in x for x in env["lines"])
    c3, _ = start(env, today=TODAY + dt.timedelta(days=1))                    # 다음 날: 지난번 읽은 끝(12-24) 의 3일 앞부터
    assert env["fake"].lists()[-1]["bgn_de"] == "20261222" and env["fake"].lists()[-1]["pblntf_ty"] == "A"
    assert env["fake"].lists()[-1]["last_reprt_at"] == "Y"


@pytest.mark.parametrize("to,bgn,loud", [(None, "20261105", False), ("2026-09-01", "20261105", True), ("2026-12-20", "20261218", False)])
def test_the_start_window_is_never_more_than_50_days(env, to, bgn, loud):
    write_cache(env["path"], pick_entries(), {"corrScan": {"v": 1, "to": to, "day": None, "pend": {}}} if to else {})
    start(env)
    assert env["fake"].lists()[0]["bgn_de"] == bgn and env["fake"].lists()[0]["end_de"] <= "20261225"
    line = next(x for x in env["lines"] if "DART 정정 공시 목록" in x)
    assert line.startswith("  !! ") == loud
    assert ("50일 앞부터만" in line) == loud


def test_the_cap_carries_the_rest_to_the_next_run(env):
    env["mp"].setattr(F, "DART_CORR_PER_RUN", 2)
    c, _ = start(env)
    run_site(c)
    assert len(env["fake"].reads()) == 2 and c.corr_n["ok"] == 2
    assert c.corr_carry == {f"{CORP['350520']}|2026|11012|CFS", f"{CORP['365340']}|2025|11011|CFS"}
    F.dart_corr_end(c)
    assert any("한도(2)로 다음 실행에 2" in x for x in env["lines"])
    c.save()
    c2, _ = start(env)                                                         # 같은 날 다음 실행이 이어서 (목록은 다시 읽지 않아요)
    run_site(c2)
    assert len(env["fake"].reads()) == 4 and c2.corr_n["ok"] == 1 and c2.corr_n["old"] == 1
    assert len(env["fake"].lists()) == 6


def test_old_version_still_served_is_retried_daily_then_dropped_loudly(env):
    c, _ = start(env)
    run_site(c)
    c.save()
    k = f"{CORP['365340']}|2025|11011|CFS"
    for i in range(1, F.DART_CORR_PEND_DAYS):                                  # 다음 날들: 날마다 한 번 다시 (아직 예전 보고서)
        ci, _ = start(env, today=TODAY + dt.timedelta(days=i))
        assert k in ci.corr_st["pend"]
        F.dart_financials(ci, CORP["365340"], 2025)
        assert ci.corr_n["old"] == 1 and ci.corr_st["pend"][k]["tries"] == i + 1
        ci.save()
    n_reads = sum(1 for r in env["fake"].reads() if r[1] == CORP["365340"])
    assert n_reads == F.DART_CORR_PEND_DAYS
    env["lines"].clear()
    c5, _ = start(env, today=TODAY + dt.timedelta(days=F.DART_CORR_PEND_DAYS))
    assert k not in c5.corr_st["pend"]
    F.dart_financials(c5, CORP["365340"], 2025)                                # 그만해요: 더 부르지 않아요
    assert sum(1 for r in env["fake"].reads() if r[1] == CORP["365340"]) == n_reads
    loud = [x for x in env["lines"] if "일 안에 새 보고서로 읽지 못해 그만해요" in x]
    assert len(loud) == 1 and loud[0].startswith("  !! ") and "365340 성일하이텍 (2025.연간 CFS)" in loud[0] and "20261224000546" in loud[0]
    assert any("쓰지 않는 보고서라 5일 뒤 뺀 1건" in x for x in env["lines"])     # 037460 1분기 (쓰지 않아요 · 조용히)


def test_old_version_then_new_version_resolves(env):
    c, _ = start(env)
    run_site(c)
    c.save()
    k = f"{CORP['365340']}|2025|11011|CFS"
    rows = [dict(r, rcept_no="20261224000546") for r in ST["365340|2025|11011|CFS"]["rows"]]
    env["fake"].answers[("fnlttSinglAcntAll.json", CORP["365340"], "2025", "11011", "CFS")] = {"status": "000", "list": rows}
    c2, _ = start(env, today=TODAY + dt.timedelta(days=1))
    F.dart_financials(c2, CORP["365340"], 2025)
    assert c2.corr_n["ok"] == 1 and k not in c2.corr_st["pend"] and c2.entries[k]["rc"] == "20261224000546"


@pytest.mark.parametrize("answer", [{"status": "013", "message": "조회된 데이타가 없습니다."}, {"status": "800", "message": "점검"}, None])
def test_a_reply_that_is_not_000_keeps_the_saved_entry(env, answer):
    k = f"{CORP['412540']}|2025|11011|CFS"
    env["fake"].answers[("fnlttSinglAcntAll.json", CORP["412540"], "2025", "11011", "CFS")] = answer
    if answer is None:                                                         # 연결 문제 (get 이 None)
        env["fake"].answers.pop(("fnlttSinglAcntAll.json", CORP["412540"], "2025", "11011", "CFS"))
        orig = env["fake"].__call__

        def flaky(client, endpoint, params, timeout=25):
            if endpoint == "fnlttSinglAcntAll.json" and params["corp_code"] == CORP["412540"]:
                with client.lock:
                    client.status["예외"] += 1
                return None
            return orig(client, endpoint, params, timeout)
        env["mp"].setattr(F.DartClient, "get", lambda self, endpoint, params, timeout=25: flaky(self, endpoint, params, timeout))
    c, _ = start(env)
    before = dict(c.entries[k])
    d = F.dart_financials(c, CORP["412540"], 2025)
    assert d["_fin"]["eq"] == before["d"]["_fin"]["eq"] == -394.8                    # 예전 값 그대로 돌려줘요 (정정본 −789.7 이 아니라)
    assert c.entries[k] == before and "rc" not in c.entries[k]                        # 저장된 항목 그대로 (013 으로 바꾸지 않아요)
    assert c.redo_tags == {} and "rpTry" not in c.entries[k]                         # 다른 다시 받기가 아니라 이 길로 읽었어요
    assert c.corr_n["fail"] == 1 and k in c.corr_st["pend"] and c.corr_st["pend"][k]["lt"] == "2026-12-25"


def test_every_fresh_000_read_keeps_the_receipt_number(env):
    write_cache(env["path"], {"X|2025|11011|CFS": ent("2026-11-09")})          # 빈 캐시가 아니게
    env["fake"].answers[("fnlttSinglAcntAll.json", "Y", "2026", "11012", "CFS")] = {"status": "000", "list": ST["350520|2026|11012|CFS"]["rows"]}
    c = F.DartClient("k", today=TODAY, path=env["path"])
    F.dart_quarter(c, "Y", 2026, "11012", fs="CFS")                            # 처음 받는 항목
    assert c.entries["Y|2026|11012|CFS"]["rc"] == "20261116002219" and c.entries["Y|2026|11012|CFS"]["d"]["eq"] == 3201.4


# ── 4. 하지 않는 실행 ─────────────────────────────────────────────────
def test_full_empty_no_call_down_and_busy_days_do_nothing(env):
    c, on = start(env, mode="full")
    assert not on and c.corr_st is None and env["fake"].lists() == []
    for attr, val in (("no_call", "같은 날 다시 도는 실행"), ("down", "ConnectTimeout"), ("fatal", ("020", "한도"))):
        c = F.DartClient("k", today=TODAY, path=env["path"])
        setattr(c, attr, val)
        assert not F.dart_corr_start(c, TARGETS, CORP) and c.corr_st is None
    c = F.DartClient("k", today=TODAY, path=env["path"])
    c.meta["dartDay"] = {"d": "2026-12-25", "n": F.DART_LATE_DAY_STOP + 1}
    c.now_day = lambda: TODAY
    assert not F.dart_corr_start(c, TARGETS, CORP)
    assert any("정정 공시 다시 읽기를 이번 실행에서 쉬어요" in x for x in env["lines"])
    write_cache(env["path"], {})
    c = F.DartClient("k", today=TODAY, path=env["path"])
    assert c.started_empty and not F.dart_corr_start(c, TARGETS, CORP)
    assert env["fake"].lists() == [] and env["fake"].reads() == []
    env["fake"].strict = False
    run_site(c)                                                                # 꺼진 실행의 report() 는 예전과 같아요
    assert c.corr_n == {} and env["fake"].reads()


def test_a_full_run_skips_and_leaves_the_saved_state(env):
    st = {"v": 1, "to": "2026-12-24", "day": "2026-12-24", "pend": {f"{CORP['412540']}|2025|11011|CFS": {
        "rc": "20261214000488", "d": "2026-12-15", "c": True, "f": "2026-12-24"}}}
    write_cache(env["path"], pick_entries(), {"corrScan": st})
    c, on = start(env, mode="full")
    assert not on
    F.dart_financials(c, CORP["412540"], 2025)                                 # full 은 어차피 모두 다시 읽어요
    c.save()
    assert read_cache(env["path"])["meta"]["corrScan"] == st


def test_a_scan_that_stops_keeps_the_last_finished_chunk(env):
    calls = []

    def get(self, endpoint, params, timeout=25):
        calls.append(params["bgn_de"])
        with self.lock:
            self.status["000" if len(calls) < 3 else "800"] += 1
        return {"status": "000", "total_count": 0, "list": []} if len(calls) < 3 else {"status": "800"}
    env["mp"].setattr(F.DartClient, "get", get)
    c, on = start(env)
    assert on and calls == ["20261105", "20261115", "20261125"]
    assert c.corr_st["to"] == "2026-11-24" and c.corr_st["day"] is None            # 다음 실행이 11-24 의 3일 앞부터
    assert any(x.startswith("  !! DART 정정 공시 목록") and "다 읽지 못했어요" in x for x in env["lines"])


def test_a_malformed_saved_state_drops_only_the_bad_parts():
    st, bad = F.dart_corr_state({"corrScan": {"v": 1, "to": "2026-13-01", "day": "2026-12-24", "pend": {
        "A|2025|11011|CFS": {"rc": "20261214000488", "d": "2026-12-15", "f": "2026-12-24"}, "B|x": {"rc": "1"}, "C|2025|11011|CFS": "x"}}})
    assert bad == 3 and st["to"] is None and st["day"] == "2026-12-24" and list(st["pend"]) == ["A|2025|11011|CFS"]
    assert F.dart_corr_state({"corrScan": [1]})[1] == 1 and F.dart_corr_state({})[0]["pend"] == {}


def test_enrich_with_dart_turns_it_on_before_the_quarter_choice_and_logs_at_the_end():
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    i = src.index("def enrich_with_dart(")
    body = src[i:src.index("\ndef ", i + 10)]
    a, b, z = body.index("corr_on = dart_corr_start(client, targets, cmap)"), body.index("got = top_filed(r)"), body.index("dart_corr_end(client)")
    assert a < b < z


# ── 5. 리뷰 #295 1차 (S1 · S2 · N1 ~ N8) ─────────────────────────────────
# 2026-12-24 의 실제 목록 줄: 6월 결산 회사의 1분기 원본 (기간 끝 2026.09 → 달 규칙으로는 3분기 키 (2026, 11014) · 그 키에는 5월에 낸 3분기가 있어요)
JUNE_FY = [
    {"corp_code": "00877174", "corp_name": "엠브레인", "stock_code": "169330", "corp_cls": "K", "report_nm": "분기보고서 (2026.09)",
     "rcept_no": "20261113001015", "flr_nm": "엠브레인", "rcept_dt": "20261113", "rm": ""},
    {"corp_code": "01258428", "corp_name": "프레스티지바이오로직스", "stock_code": "334970", "corp_cls": "K", "report_nm": "분기보고서 (2026.09)",
     "rcept_no": "20261113001422", "flr_nm": "프레스티지바이오로직스", "rcept_dt": "20261113", "rm": ""},
    {"corp_code": "00136341", "corp_name": "신성통상", "stock_code": "005390", "corp_cls": "E", "report_nm": "분기보고서 (2026.09)",
     "rcept_no": "20261116001954", "flr_nm": "신성통상", "rcept_dt": "20261116", "rm": ""},
]


def test_s1_original_quarterly_reports_are_never_picked_but_corrections_and_reit_halves_are():
    corp = {**CORP, **{r["stock_code"]: r["corp_code"] for r in JUNE_FY}}
    ents = pick_entries()
    for r in JUNE_FY:                                                          # 11-08 ~ 10 에 다시 받은 3분기 (5월 보고서)
        ents[f"{r['corp_code']}|2026|11014|CFS"] = ent("2026-11-08")
        ents[f"{r['corp_code']}|2026|11014|OFS"] = ent("2026-11-08")
    ents[f"{CORP['412540']}|2026|11014|CFS"] = ent("2026-11-08")                  # 12월 결산 3분기 원본도 (같은 키에 둘째 원본은 없어요)
    pend = {}
    n = F.dart_corr_pick(LIST + JUNE_FY, corp, ents, TODAY, pend)
    assert n["orig_q"] == 4 and n["orig"] == 5
    assert not any(k.startswith(tuple(r["corp_code"] + "|" for r in JUNE_FY)) for k in pend)
    assert f"{CORP['412540']}|2026|11014|CFS" not in pend
    assert f"{CORP['350520']}|2026|11012|CFS" in pend                           # 리츠의 둘째 반기보고서 (원본) 는 그대로 골라요
    assert f"{CORP['037460']}|2026|11013|CFS" in pend                           # 분기보고서 정정은 그대로 골라요
    half = dict(row("412540", "분기보고서 (2026.09)"), report_nm="사업보고서 (2026.09)")     # 6개월 리츠의 둘째 사업보고서 (원본)
    pend2 = {}
    F.dart_corr_pick([half], CORP, {f"{CORP['412540']}|2026|11011|CFS": ent("2026-11-09")}, TODAY, pend2)
    assert list(pend2) == [f"{CORP['412540']}|2026|11011|CFS"]


def test_s2_entries_saved_within_three_days_after_a_correction_are_picked_but_not_for_originals():
    corr = {"rc": "20261116000794", "d": "2026-11-16", "c": True}
    assert F.DART_CORR_MARGIN == 3
    for at in ("2026-11-13", "2026-11-16", "2026-11-17", "2026-11-19"):
        assert F.dart_corr_due(ent(at), corr), at                             # 정정 뒤 3일 안에 저장 → 정정 전 것일 수 있어요
    assert not F.dart_corr_due(ent("2026-11-20"), corr)
    assert not F.dart_corr_due(ent("2026-11-17", rc="20261116000794"), corr)  # 접수번호가 있으면 여유 없이 그것으로
    assert F.dart_corr_due(ent("2026-11-25", rc="20260515000100"), corr)
    orig = {"rc": "20261116001954", "d": "2026-11-16", "c": False}
    assert not F.dart_corr_due(ent("2026-11-17"), orig) and not F.dart_corr_due(ent("2026-11-16"), orig)   # 원본은 여유 없이
    assert F.dart_corr_due(ent("2026-11-15"), orig)
    k = f"{CORP['037460']}|2026|11013|CFS"                                     # 목록에서: 12-15 정정 · 12-17 에 저장한 항목 → 다시
    pend = {}
    F.dart_corr_pick([row("037460", "[기재정정]분기보고서 (2026.03)")], CORP, {k: ent("2026-12-17")}, TODAY, pend)
    assert list(pend) == [k]
    pend = {}
    F.dart_corr_pick([row("037460", "[기재정정]분기보고서 (2026.03)")], CORP, {k: ent("2026-12-19")}, TODAY, pend)
    assert pend == {}


def test_n1_a_corrupt_pending_item_cannot_stop_the_run():
    k = f"{CORP['412540']}|2025|11011|CFS"
    st, bad = F.dart_corr_state({"corrScan": {"v": 1, "to": "2026-12-24", "day": None, "pend": {k: {
        "rc": "20261214000488", "d": "2026-12-15", "c": True, "f": "2026-12-24", "tries": "x", "lt": 5, "u": [1], "t": 7, "n": None,
        "nm": 3}}}})
    assert bad == 6 and st["pend"][k] == {"rc": "20261214000488", "d": "2026-12-15", "c": True, "f": "2026-12-24"}
    assert F.dart_corr_state({"corrScan": {"pend": {k: {"rc": "20261214000488", "d": "2026-12-15", "f": "2026-12-24", "tries": True}}}})[1] == 1
    assert F.dart_corr_state({"corrScan": {"pend": {k: {"rc": "20261214000488", "d": "2026-12-15", "f": "2026-12-24", "tries": 2,
                                                         "lt": "2026-12-24", "u": "2026-12-24", "t": "412540"}}}})[1] == 0


def test_n1_a_run_with_a_corrupt_saved_state_reads_and_logs(env):
    k = f"{CORP['412540']}|2025|11011|CFS"
    k2 = f"{CORP['350520']}|2026|11012|CFS"
    st = {"v": 1, "to": "2026-12-24", "day": "2026-12-25", "pend": {
        k: {"rc": "20261214000488", "d": "2026-12-15", "c": True, "f": "2026-12-24", "tries": "x", "t": 7},
        k2: {"rc": "20261116002219", "d": "2026-11-13", "c": False, "f": "2026-12-24", "t": "350520", "n": "이지스레지던스리츠"}}}
    write_cache(env["path"], pick_entries(), {"corrScan": st})
    c, on = start(env)
    assert on
    F.dart_financials(c, CORP["412540"], 2025)
    F.dart_quarter(c, CORP["350520"], 2026, "11012", fs="CFS")
    F.dart_corr_end(c)
    assert c.corr_n["ok"] == 2 and k not in c.corr_st["pend"] and k2 not in c.corr_st["pend"]
    assert any("새 보고서로 읽음 2:" in x for x in env["lines"])


def test_n3_the_dividend_checks_re_reads_are_logged_too(env):
    c, _ = start(env)
    run_site(c)
    F.dart_corr_end(c)
    n_lines = len(env["lines"])
    F.dart_corr_end(c, again=True)                                             # 그 뒤로 바뀐 것이 없으면 줄을 더 쓰지 않아요
    assert len(env["lines"]) == n_lines
    with c.lock:
        c.corr_n["fail"] += 1                                                 # 배당 이유 확인(DivWhy)이 주식의 총수를 다시 읽다 실패했다면
    F.dart_corr_end(c, again=True)
    assert len(env["lines"]) == n_lines + 1 and env["lines"][-1].startswith("  !! DART 정정 공시 다시 읽기 (배당 이유 확인까지 합쳐)")
    c0 = F.DartClient("k", today=TODAY, path=env["path"])                     # 켜지 않은 실행은 아무것도 하지 않아요
    n_lines = len(env["lines"])
    F.dart_corr_end(c0, again=True)
    assert len(env["lines"]) == n_lines
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    i = src.index("div_small = small_holder_div(kr, why, client, px_date, corp_extra)")
    assert i < src.index("dart_corr_end(client, again=True)", i) < src.index("inc_check = income_check(", i)


def test_n4_a_list_that_cannot_connect_turns_re_reads_off_for_the_run(env):
    k = f"{CORP['412540']}|2025|11011|CFS"
    st = {"v": 1, "to": "2026-12-23", "day": "2026-12-24", "pend": {k: {"rc": "20261214000488", "d": "2026-12-15", "c": True, "f": "2026-12-24"}}}
    write_cache(env["path"], pick_entries(), {"corrScan": st})
    fake = env["fake"]

    def get(self, endpoint, params, timeout=25):
        if endpoint == "list.json":
            fake.calls.append((endpoint, dict(params)))
            with self.lock:
                self.status["예외"] += 1
            return None
        return fake(self, endpoint, params, timeout)
    env["mp"].setattr(F.DartClient, "get", get)
    c, on = start(env)
    assert on and c.corr_left == 0 and len(fake.lists()) == 1
    assert any(x.startswith("  !! DART 정정 공시 다시 읽기 대상") and "연결하지 못해" in x for x in env["lines"])
    d = F.dart_financials(c, CORP["412540"], 2025)
    assert fake.reads() == [] and d["_fin"]["eq"] == -394.8 and k in c.corr_st["pend"]       # 부르지 않아요 · 저장된 값 · 다음 실행이 이어서
    assert c.corr_st["to"] == "2026-12-23" and c.corr_st["day"] == "2026-12-24"


def test_n6_a_saved_end_later_than_today_counts_as_missing(env):
    write_cache(env["path"], pick_entries(), {"corrScan": {"v": 1, "to": "2027-01-10", "day": "2027-01-10", "pend": {}}})
    c, on = start(env)
    assert on and env["fake"].lists()[0]["bgn_de"] == "20261105"
    assert c.corr_st["to"] == "2026-12-24" and c.corr_st["day"] == "2026-12-25"
    assert any(x.startswith("  !! ") and "2027-01-10 이 오늘(KST 2026-12-25) 보다 뒤예요" in x for x in env["lines"])


def _list_get(calls, big_chunk=None, big_day=None):
    """list.json 만: big_chunk 를 담은 여러 날 토막은 전체 5,000건 (45쪽보다 많아요) · big_day 하루도 5,000건 · 그 밖은 빈 날 (013)."""
    def get(self, endpoint, params, timeout=25):
        p = dict(params)
        calls.append(p)
        with self.lock:
            self.status["000"] += 1
        a, b = p["bgn_de"], p["end_de"]
        if (big_chunk and a < b and a <= big_chunk <= b) or (big_day and a == b == big_day):
            return {"status": "000", "total_count": 5000, "list": [{"page": p["page_no"]}]}
        return {"status": "013", "message": "조회된 데이타가 없습니다."}
    return get


def test_n2_a_chunk_over_the_page_cap_is_read_one_day_at_a_time_then_back_to_ten_days(env):
    calls = []
    env["mp"].setattr(F.DartClient, "get", _list_get(calls, big_chunk="20261110"))
    c, on = start(env)
    got = [(p["bgn_de"], p["end_de"]) for p in calls]
    assert got[0] == ("20261105", "20261114")                                  # 첫 쪽의 전체 건수가 45쪽보다 많아요 → 그 토막부터 하루씩
    assert got[1:11] == [(f"202611{d:02d}", f"202611{d:02d}") for d in range(5, 15)]
    assert got[11] == ("20261115", "20261124") and len(got) == 16               # 그 토막 뒤에는 다시 10일 토막
    assert c.corr_st["to"] == "2026-12-24" and c.corr_st["day"] == "2026-12-25"


def test_n2_n8_one_day_over_the_page_cap_stops_and_keeps_the_last_finished_day(env):
    calls = []
    env["mp"].setattr(F.DartClient, "get", _list_get(calls, big_chunk="20261107", big_day="20261107"))
    c, on = start(env)
    assert on and [(p["bgn_de"], p["end_de"]) for p in calls[:3]] == [("20261105", "20261114"), ("20261105", "20261105"), ("20261106", "20261106")]
    assert len(calls) == 3 + F.DART_CORR_PAGES and calls[-1]["page_no"] == str(F.DART_CORR_PAGES)
    assert c.corr_st["to"] == "2026-11-06" and c.corr_st["day"] is None        # 다음 실행이 11-06 의 3일 앞부터
    assert any(x.startswith("  !! DART 정정 공시 목록") and f"2026-11-07 ~ 2026-11-07 이 {F.DART_CORR_PAGES}쪽을 넘어요" in x for x in env["lines"])


def test_n8_a_000_reply_that_cannot_be_parsed_counts_as_a_failure_and_keeps_the_entry(env):
    k = f"{CORP['412540']}|2025|11011|CFS"
    c, _ = start(env)
    before = dict(c.entries[k])
    real = F.parse_dart_list

    def boom(rows):
        if any(str(r.get("rcept_no")) == "20261214000488" for r in rows):
            raise ValueError("이상한 응답")
        return real(rows)
    env["mp"].setattr(F, "parse_dart_list", boom)
    d = F.dart_financials(c, CORP["412540"], 2025)
    assert d["_fin"]["eq"] == -394.8 and c.entries[k] == before
    assert c.corr_n["fail"] == 1 and c.corr_n["ok"] == 0 and c.parse_errors["ValueError"] == 1
    assert c.corr_st["pend"][k]["lt"] == "2026-12-25"


def test_n8_expire_drops_items_whose_entry_is_already_that_report_or_gone():
    it = {"rc": "20261214000488", "d": "2026-12-15", "c": True, "f": "2026-12-24"}
    pend = {"A|2025|11011|CFS": dict(it), "B|2025|11011|CFS": dict(it), "C|2025|11011|CFS": dict(it), "D|2025|11011|CFS": dict(it)}
    ents = {"A|2025|11011|CFS": ent("2026-11-09", rc="20261214000488"),        # 이미 그 보고서
            "B|2025|11011|CFS": ent("2026-11-09", rc="20261224000999"),        # 그 뒤 것
            "D|2025|11011|CFS": ent("2026-11-09")}                              # C 는 항목이 없어졌어요 · D 는 아직
    cur, loud, quiet = F.dart_corr_expire(pend, ents, TODAY)
    assert cur == 3 and loud == [] and quiet == 0 and list(pend) == ["D|2025|11011|CFS"]


def test_n8_another_path_that_gets_the_old_version_ends_the_day_for_that_item(env):
    """90일 재확인이 (이 길이 아니라) 365340 을 읽었는데 DART 가 아직 예전 보고서를 줘요 → 그날은 끝 (같은 실행에서 또 부르지 않아요)."""
    k = f"{CORP['365340']}|2025|11011|CFS"
    ents = pick_entries()
    ents[k] = ent("2026-08-01", old_d("365340|2025|11011|CFS", 1))
    write_cache(env["path"], ents)
    c, _ = start(env)
    F.dart_financials(c, CORP["365340"], 2025)
    assert c.revalidated == 1 and c.corr_n["old"] == 1 and c.corr_left == F.DART_CORR_PER_RUN
    assert c.corr_st["pend"][k]["lt"] == "2026-12-25" and "tries" not in c.corr_st["pend"][k]
    F.dart_financials(c, CORP["365340"], 2025)
    assert sum(1 for r in env["fake"].reads() if r[1] == CORP["365340"]) == 1


def test_n8_the_90_day_recheck_goes_first_and_resolves_the_item(env):
    k = f"{CORP['412540']}|2025|11011|CFS"
    ents = pick_entries()
    ents[k] = ent("2026-08-01", old_d("412540|2025|11011|CFS"))
    write_cache(env["path"], ents)
    c, _ = start(env)
    assert k in c.corr_st["pend"]
    d = F.dart_financials(c, CORP["412540"], 2025)
    assert d["_fin"]["eq"] == -789.7 and c.revalidated == 1
    assert c.corr_left == F.DART_CORR_PER_RUN and c.corr_n["ok"] == 1 and k not in c.corr_st["pend"]
    assert env["fake"].reads() == [("fnlttSinglAcntAll.json", CORP["412540"], "2025", "11011", "CFS")]


def test_n5_other_tags_and_unreadable_rows_are_counted_apart_from_attachments():
    base = row("412540", "[기재정정]사업보고서 (2025.12)")
    rows = [dict(base, report_nm="[첨부정정]사업보고서 (2025.12)"), dict(base, report_nm="[첨부추가]사업보고서 (2025.12)"),
            dict(base, report_nm="[기타정정]사업보고서 (2025.12)"), dict(base, rcept_no="2026121400048"), dict(base, report_nm="등록법인결산서류")]
    n = F.dart_corr_pick(rows, CORP, pick_entries(), TODAY, {})
    assert n["rows"] == 3 and n["attach"] == 2 and n["other"] == 1 and n["skip"] == 2 and n["keys_new"] == 0


# dry run 1 (51585234803) 의 '아직 예전 보고서' 넷 중 셋: 900120 · 900290 (6월 결산 1분기 원본 → S1 이 빼요) · 950210 (1분기 정정 · 아래 규칙)
P950 = [{"corp_code": "01510489", "corp_name": "프레스티지바이오파마", "stock_code": "950210", "corp_cls": "K", "report_nm": "분기보고서 (2026.09)",
         "rcept_no": "20261125000219", "flr_nm": "프레스티지바이오파마", "rcept_dt": "20261125", "rm": ""},
        {"corp_code": "01510489", "corp_name": "프레스티지바이오파마", "stock_code": "950210", "corp_cls": "K",
         "report_nm": "[기재정정]분기보고서 (2026.09)", "rcept_no": "20261126000822", "flr_nm": "프레스티지바이오파마", "rcept_dt": "20261126", "rm": ""}]


def test_s1_other_q_rule():
    k = "01510489|2026|11014|CFS"
    assert F.dart_corr_other_q(k, "[기재정정]분기보고서 (2026.09)", "20260529002121")      # 그 분기 전에 낸 보고서 → 다른 분기의 키
    assert F.dart_corr_other_q(k, "[기재정정]분기보고서 (2026.09)", "20260930000001")
    assert not F.dart_corr_other_q(k, "[기재정정]분기보고서 (2026.09)", "20261114000500")  # 12월 결산: 원본 (DART 가 정정을 늦게 줘요 → 다음 날 다시)
    assert not F.dart_corr_other_q("X|2026|11014|CFS", "[기재정정]분기보고서 (2026.12)", "20270214000100")   # 3월 결산 3분기
    assert not F.dart_corr_other_q("X|2026|11012|CFS", "반기보고서 (2026.09)", "20260515000100")   # 반기 키는 아니에요 (리츠는 다음 날 다시)
    assert not F.dart_corr_other_q("X|2025|11011|CFS", "[기재정정]사업보고서 (2025.12)", "20250602000219")
    assert not F.dart_corr_other_q(k, "[기재정정]분기보고서 (2026.09)", None) and not F.dart_corr_other_q(k, None, "20260529002121")


def test_s1_a_june_year_end_quarterly_correction_is_dropped_after_one_read_without_an_alarm(env):
    corp = {**CORP, "950210": "01510489"}
    k = "01510489|2026|11014|CFS"
    ents = pick_entries()
    ents[k] = ent("2026-11-08", old_d("350520|2026|11012|CFS"))               # 11-08 에 다시 받은 키 (5월에 낸 3분기)
    write_cache(env["path"], ents)
    env["fake"].list_rows += P950
    rows = [dict(r, rcept_no="20260529002121") for r in ST["350520|2026|11012|CFS"]["rows"]]
    env["fake"].answers[("fnlttSinglAcntAll.json", "01510489", "2026", "11014", "CFS")] = {"status": "000", "list": rows}
    c = F.DartClient("k", today=TODAY, path=env["path"])
    assert F.dart_corr_start(c, TARGETS + [{"t": "950210", "nk": ""}], corp)
    assert k in c.corr_st["pend"] and c.corr_st["pend"][k]["rc"] == "20261126000822"    # 원본은 S1 이 빼고 정정만
    F.dart_quarter(c, "01510489", 2026, "11014", fs="CFS")
    assert c.corr_n["other_q"] == 1 and c.corr_n["old"] == 0 and k not in c.corr_st["pend"]
    assert c.entries[k]["rc"] == "20260529002121"
    F.dart_corr_end(c)
    end = env["lines"][-1]
    assert end.startswith("· ") and "다른 분기의 키라" in end and "950210 프레스티지바이오파마 (2026.3Q CFS)" in end
    c.save()
    n_reads = len(env["fake"].reads())
    c2 = F.DartClient("k", today=TODAY + dt.timedelta(days=1), path=env["path"])     # 다음 날: 접수번호가 있어서 목록이 다시 고르지 않아요
    c2.corr_st = None
    st, _ = F.dart_corr_state(c2.meta)
    n = F.dart_corr_pick(P950, corp, c2.entries, TODAY + dt.timedelta(days=1), st["pend"])
    assert n["other_q"] == 1 and k not in st["pend"]
    F.dart_quarter(c2, "01510489", 2026, "11014", fs="CFS")
    assert len(env["fake"].reads()) == n_reads
    pend = {k: {"rc": "20261126000822", "d": "2026-11-26", "c": True, "nm": "[기재정정]분기보고서 (2026.09)", "f": "2026-12-24"}}
    assert F.dart_corr_expire(pend, c2.entries, TODAY)[0] == 1 and pend == {}           # 남아 있던 항목도 빼요
