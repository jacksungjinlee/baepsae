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
    assert not F.dart_corr_due(ent("2026-12-16"), it)                   # 정정 뒤에 저장 → 이미 정정본
    assert not F.dart_corr_due(ent("2026-11-09", rc="20261214000488"), it)       # 접수번호가 있으면 그것으로: 같은 보고서
    assert F.dart_corr_due(ent("2026-12-20", rc="20260615000296"), it)  # 저장한 날이 나중이어도 접수번호가 앞이면 다시
    assert not F.dart_corr_due({"st": "013", "at": "2026-11-09", "d": None}, it)  # 아직 없음은 예전 규칙이 읽어요
    assert not F.dart_corr_due(None, it)


def test_an_original_filed_the_day_it_was_saved_is_not_picked_but_a_later_one_is():
    orig = {"rc": "20261113001702", "d": "2026-11-16", "c": False}
    assert not F.dart_corr_due(ent("2026-11-16"), orig)                 # 처음 낸 보고서를 낸 날 저장 = 바로 그 보고서
    assert F.dart_corr_due(ent("2026-11-09"), orig)                     # 리츠: 첫 반기보고서로 저장한 키에 둘째 반기보고서


def test_the_receipt_date_is_the_early_one_for_originals_and_the_late_one_for_corrections():
    """412540 3분기 원본: 접수번호 20261113… · 목록 접수일 11-16 (금요일 근무시간 뒤). 11-14 에 저장한 3분기 항목은 바로 그 보고서예요."""
    k3 = f"{CORP['412540']}|2026|11014|CFS"
    pend = {}
    F.dart_corr_pick([row("412540", "분기보고서 (2026.09)")], CORP, {k3: ent("2026-11-14")}, TODAY, pend)
    assert pend == {}
    F.dart_corr_pick([row("412540", "분기보고서 (2026.09)")], CORP, {k3: ent("2026-11-12")}, TODAY, pend)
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
        f"{c['368970']}|2025|11011|CFS": ent("2026-12-25"),             # 정정 뒤에 저장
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
