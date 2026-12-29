# -*- coding: utf-8 -*-
"""소수주주가 있는 회사의 최근 사업보고서 다시 읽기 (2026-12-29 · Jack 12-19 질문 15 · 12-23 답 · fetch_data.py NIO_LATEST_TAG "nio4" ·
needs_nio_latest · nio_latest_scan · nio_latest_hold · nio_latest_start · nio_latest_end · nio_minority 의 pl0 · data.json nioChk.w4).

지배주주 순이익 검사의 합계 검사는 사업보고서의 줄 전부(3년 증거 nioEv)가 있어야 돌아요. #262 전에 저장된 캐시 항목은 그 증거가 없어, 소수주주가
있는 회사의 틀린 지배주주 순이익이 보이지 않았어요. 오늘 종목 중 소수주주가 있는 회사의 최근 연결 사업보고서를 한 번 다시 받아요 — 시가총액 큰
순 · 실행당 NIO_LATEST_PER_RUN 곳 · 다른 다시 읽기와 함께 DART_REDO_PER_RUN 안. 잡은 것은 예전 길 그대로예요 (E1 · 비움 줄 · E2 · 2% 기준 ·
#262 의 한도 25 · Jack 12-17 낮 답 3: 비지배지분 순이익 줄이 0 이면 E1). 지난 실행이 다시 읽은 것이 아직 발행되지 않았으면 쉬어요.
DART 를 부르지 않아요: 픽스처 tests/fixtures/dart_nio_latest_samples.json 은 저장해 둔 실제 연결 사업보고서의 줄이에요 (가짜 DART 가 돌려줘요).
dart_nio_wide_samples.json 은 더 넓은 검사(nio3)의 픽스처를 그대로 함께 써요 (소수주주가 없는 회사 · 겹치지 않는지)."""
import collections
import copy
import datetime as dt
import gzip
import inspect
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402


def _load(name):
    with open(os.path.join(ROOT, "tests", "fixtures", name), encoding="utf-8") as fh:
        return json.load(fh)["statements"]


ST = _load("dart_nio_latest_samples.json")
WIDE = _load("dart_nio_wide_samples.json")
TODAY = dt.date(2026, 12, 29)
YEAR = TODAY.year - 1
CATCH = ("009150", "017000")                 # 삼성전기 · 신원종합개발: 캐시 값으로는 의심스럽지 않은데 합계 검사에 걸려요
CLEAN = ("021240", "012330", "277810")       # 코웨이 · 현대모비스 · 레인보우로보틱스: 걸리지 않아요


def parsed(t, src=ST):
    return F.parse_dart_list(copy.deepcopy(src[t]["rows"]))


def old_d(t, src=ST):
    """#262 전에 저장된 캐시 항목처럼 (증거 nioEv 없이)"""
    d = parsed(t, src)
    d["_fin"] = {k: v for k, v in d["_fin"].items() if k != F.NIO_EV_KEY}
    return d


def entry(d, at="2026-12-20", **k):
    return {"st": "000", "at": at, "d": d, **k}


# ── 1. 대상: 소수주주가 있는 회사의 최근 연결 사업보고서 · 증거 없이 저장된 것 ─────────────────────
def test_the_fixture_reads_like_the_saved_replies():
    for t in CATCH:
        f = parsed(t)["_fin"]
        assert F.nio_check(f)["bad"] == {0: "sum", 1: "sum", 2: "sum"}, t
        assert not F.nio_suspect(f), t           # 캐시 값으로는 의심스럽지 않아요 (nio1 이 다시 받지 않았어요)
    for t in CLEAN:
        f = parsed(t)["_fin"]
        assert F.nio_check(f)["bad"] == {} and F.nio_check_wide(f)["bad"] == {}, t
    f = parsed("009150")["_fin"]                 # 삼성전기 2022: 표준 계정 지배주주 줄 10,097.4억 + 비지배 129.7억 ≠ 당기순이익 9,935.2억
    assert (f["nio3"][0], f["ni"][0], f[F.NIO_EV_KEY]["m"][0]) == (10097.4, 9935.2, 129.7)


def test_minority_is_the_exact_opposite_of_the_no_minority_test():
    assert F.nio_has_minority({"nciBs": 0.05})
    assert not F.nio_has_minority({"nciBs": 0.04})
    assert F.nio_has_minority({"nciPl": -0.3})
    assert F.nio_has_minority({"eq": 100.0, "eqo": 99.8})
    assert not F.nio_has_minority({"eq": 100.0, "eqo": 99.9})          # 0.1억까지는 같은 값
    assert not F.nio_has_minority({"eq": 100.0})                         # 지배기업 소유주지분이 없으면 판정하지 않아요
    assert not F.nio_has_minority({})                                    # 세 칸이 모두 없으면 소수주주가 있다고 하지 않아요
    assert not F.nio_has_minority(None) and not F.nio_has_minority("x")
    for t in (*CATCH, *CLEAN):
        assert F.nio_has_minority(parsed(t)["_fin"]), t
    for t in ("302430", "0007C0", "014950", "022220"):                   # 더 넓은 검사(nio3)의 회사: 소수주주가 보이지 않아요
        assert not F.nio_has_minority(old_d(t, WIDE)["_fin"]), t
    for v in ({"nciBs": 0.0, "nciPl": None, "eq": 5.0, "eqo": 5.0}, {"nciBs": 2.0}, {"nciPl": 0.04, "eq": 1.0, "eqo": 0.5}):
        assert F.nio_has_minority(v) == (not F.nio_now_nomin(v))


def test_only_minority_statements_saved_without_the_evidence_are_read_again():
    for t in (*CATCH, *CLEAN):
        assert F.needs_nio_latest(old_d(t)), t
        assert not F.needs_nio_latest(parsed(t)), t                     # 새 해석 (증거 · x 칸까지)
    d = old_d("021240")
    ev = {k: v for k, v in parsed("021240")["_fin"][F.NIO_EV_KEY].items() if k != "x"}
    assert F.needs_nio_latest({**d, "_fin": {**d["_fin"], F.NIO_EV_KEY: ev}})        # x 칸이 없는 증거 (nio3 와 같은 말)
    assert not F.needs_nio_latest({**d, "_fin": {**d["_fin"], "cur": "USD"}})       # 원화가 아닌 재무제표 (nio_guard 가 보지 않아요)
    assert not F.needs_nio_latest({k: v for k, v in d.items() if k != "_inc"})      # v19.1f 전 해석은 own1 이 맡아요
    assert not F.needs_nio_latest(None) and not F.needs_nio_latest({"_inc": {}, "_fin": None})
    for t in ("302430", "0007C0", "014950"):                                        # 소수주주가 보이지 않는 곳은 nio3 가 맡아요
        assert not F.needs_nio_latest(old_d(t, WIDE)) and F.needs_nio_wide(old_d(t, WIDE)), t


def test_statements_another_reread_takes_first_are_left_to_it():
    d = old_d("021240")
    sus = copy.deepcopy(d)
    sus["_fin"]["nio3"][1] = -abs(sus["_fin"]["ni"][1])               # 부호가 다른 해 → nio1 (needs_nio_ev) 이 맡아요
    assert F.needs_nio_ev(sus) and not F.needs_nio_latest(sus)
    cap = {k: v for k, v in d.items() if k != "_cap"}
    cap["_fin"] = {k: v for k, v in d["_fin"].items() if k != "cs3"}
    assert F.needs_capital(cap) and not F.needs_nio_latest(cap)        # 자본금 (cap1)
    own = copy.deepcopy(d)
    own["_fin"].pop("nciBs")
    own["_fin"]["nio"] = None
    own["_fin"]["eqo"] = 1.0                                             # (소수주주가 보이게)
    assert F.needs_owners(own) and not F.needs_nio_latest(own)         # 지배주주 줄 (own1)
    bal = copy.deepcopy(d)
    bal["_inc"].pop("bs")
    bal["_fin"]["li"] = None
    assert F.needs_bs_totals(bal) and not F.needs_nio_latest(bal)      # 부채총계 · 자본총계 (bal1)
    assert F.needs_nio_latest(d)


def test_the_tag_and_its_cap():
    tags = {F.CAP_REDO_TAG, F.OWN_REDO_TAG, F.UNIT_REDO_TAG, F.NIO_REDO_TAG, F.NIO_HAND_REDO_TAG, F.NIO_WIDE_TAG, F.BS_REDO_TAG,
            F.NIO_LATEST_TAG}
    assert len(tags) == 8 and F.NIO_LATEST_TAG == "nio4"
    assert F.NIO_LATEST_TAG in F.REDO_LABEL and F.NIO_LATEST_TAG not in F.RP_MARK_TAGS     # 표시는 nioEv 칸 (nio1 · nio3 처럼)
    assert F.REDO_LABEL[F.NIO_LATEST_TAG] == "지배주주 순이익 최근 사업보고서"
    # 다른 다시 읽기는 늘 실행당 한도의 절반 넘게 남아요 · 약 1,200곳이 약 세 번의 실행
    assert F.NIO_LATEST_PER_RUN == 400 and F.NIO_LATEST_PER_RUN * 2 <= F.DART_REDO_PER_RUN == 800
    assert F.nio_latest_runs_left(1200) == 3
    assert [F.nio_latest_runs_left(n) for n in (0, -3, 1, 400, 401, 1150)] == [0, 0, 1, 1, 2, 3]
    # 안전 규칙은 그대로예요 (#262 의 한도 · 2% 기준 · 더 넓은 검사의 한도)
    assert F.NIO_CHK_MAX == 25 and F.NIO_CHK_NCI_MAX == 0.02 and F.NIO_WIDE_MAX == 25


# ── 2. 이번 실행이 쓰는 사업보고서 (올해 → 지난해 · 연결 → 별도) · 고르는 순서 ─────────────────────
def test_the_statement_picked_is_the_one_the_run_uses():
    d = old_d("021240")
    e = {"A|2025|11011|CFS": entry(d), "A|2024|11011|CFS": entry(d)}
    assert F.nio_latest_pick(e, "A", 2025)[:2] == (2025, "CFS")
    e = {"A|2025|11011|CFS": entry({"_cap": {"x": 1}, "_inc": {}}), "A|2025|11011|OFS": entry(d), "A|2024|11011|CFS": entry(d)}
    assert F.nio_latest_pick(e, "A", 2025)[:2] == (2025, "OFS")                     # 자본금만 읽힌 연결 → 별도 (dart_financials 처럼)
    e = {"A|2025|11011|CFS": {"st": "013", "at": "2026-12-20", "d": None}, "A|2024|11011|CFS": entry(d)}
    assert F.nio_latest_pick(e, "A", 2025)[:2] == (2024, "CFS")                     # 올해 사업보고서가 없으면 지난해 것
    assert F.nio_latest_pick(e, "B", 2025) is None and F.nio_latest_pick({}, "A", 2025) is None


def test_the_scan_keeps_the_order_and_counts_each_kind():
    d, new = old_d("021240"), parsed("021240")
    marked = copy.deepcopy(new)
    marked["_fin"][F.NIO_EV_KEY][F.NIO_LATEST_MARK] = F.NIO_LATEST_TAG
    e = {"C1|2025|11011|CFS": entry(d), "C2|2025|11011|CFS": entry(d),
         "C3|2025|11011|OFS": entry(d),                                             # 별도 재무제표 (소수주주가 없어요)
         "C4|2025|11011|CFS": entry(new),                                           # 이미 증거가 있어요
         "C5|2025|11011|CFS": entry(marked),                                        # 이 다시 읽기가 증거를 가져왔어요
         "C6|2025|11011|CFS": entry(d, rpTry="2026-12-26"),                         # 찾은 보고서가 없다는 답 (7일 뒤 다시)
         "C7|2025|11011|CFS": entry(d, rpTry="2026-12-20"),                         # 7일이 지났어요
         "C8|2024|11011|CFS": entry(d),                                             # 올해 것이 없어 지난해 것을 써요
         "C9|2025|11011|CFS": entry(d), "C9|2024|11011|CFS": entry(d),              # 손 목록 (nio2 가 맡아요)
         "CA|2025|11011|CFS": entry(old_d("302430", WIDE)),                         # 소수주주가 보이지 않아요 (nio3)
         "CB|2024|11011|CFS": entry(d), "CB|2025|11011|CFS": entry(new)}            # 쓰는 것(2025)은 증거가 있어요 (2024 는 보지 않아요)
    corps = ["C2", "C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "CA", "CB", "CZ"]
    sc = F.nio_latest_scan(e, corps, 2025, TODAY, skip=frozenset({("C9", 2025)}))
    assert sc == {"due": [("C2", 2025), ("C1", 2025), ("C7", 2025), ("C8", 2024)], "wait": 1, "done": 1}
    assert F.nio_latest_scan(e, corps, 2025, dt.date(2027, 1, 2), skip=frozenset({("C9", 2025)}))["wait"] == 0   # 7일 뒤


# ── 3. 쉬는 실행 (지난 발행본 · nio_latest_hold) ─────────────────────────────
def test_a_run_rests_when_the_last_publish_cannot_count_its_catches():
    ok = {"v": 1, "bad": {}, "hy": {}, "capped": False, "wide": {"capped": False}}
    assert F.nio_latest_hold(ok, 0) is None                                     # 첫 실행 (w4 기록이 아직 없어요)
    assert F.nio_latest_hold({**ok, "w4": {"v": 1, "n": 400}}, 400) is None    # 지난 실행 몫이 발행됐어요
    assert F.nio_latest_hold({**ok, "w4": {"v": 1, "n": 400}}, 390) is None    # 줄었어요 (오늘 종목이 아닌 회사)
    why = F.nio_latest_hold({**ok, "w4": {"v": 1, "n": 400}}, 800)
    assert why == "지난 실행이 다시 읽은 400곳이 아직 발행되지 않았어요 (지난 발행본 400곳 · 지금 캐시 800곳)"
    assert F.nio_latest_hold(ok, 3).startswith("지난 실행이 다시 읽은 3곳이")    # w4 가 없는 발행본은 0 으로 세요
    assert F.nio_latest_hold({**ok, "w4": {"n": True}}, 1).startswith("지난 실행이 다시 읽은 1곳이")
    for prev in (None, {}, "x", {"v": 1, "err": "KeyError", "bad": {}}, {"v": 2, "bad": {}}, {"v": 1, "bad": None}):
        assert F.nio_latest_hold(prev, 0) == "지난 발행본에 지배주주 순이익 검사 기록이 없어요 (새로 걸린 회사를 셀 기준이 없어요)"
    for prev in ({**ok, "capped": True}, {**ok, "wide": {"capped": True}}):
        assert F.nio_latest_hold(prev, 0) == "지난 발행본의 지배주주 순이익 검사가 한도에 걸렸어요 (사람이 볼 때까지 더 읽지 않아요)"


# ── 4. 사업보고서 읽기: dart_financials 가 고른 회사 · 해에만 표시를 붙여요 ─────────────────────
class FakeDart:
    def __init__(self, late=None, cfs=True):
        self.redos, self.cfs = [], cfs
        if late is not None:
            self.nio_latest_ev = late

    def report(self, endpoint, corp, year, reprt, tag, parse, extra=None, redo=None):
        self.redos.append((corp, year, tag, [(t, f) for t, f in redo]))
        if tag == "CFS" and not self.cfs:
            return None
        return {"_fin": {"nio3": [1.0, 1.0, 1.0], "ni": [1.0, 1.0, 1.0]}, "_inc": {}}


def test_the_annual_read_asks_for_the_latest_statement_only_for_picked_companies():
    base = [F.CAP_REDO_TAG, F.OWN_REDO_TAG, F.NIO_REDO_TAG]
    c = FakeDart(frozenset({("00000001", 2025)}))
    F.dart_financials(c, "00000001", 2025)
    F.dart_financials(c, "00000001", 2024)
    F.dart_financials(c, "00000002", 2025)
    assert [[t for t, _ in r[3]] for r in c.redos] == [base + [F.NIO_LATEST_TAG], base, base]
    assert dict(c.redos[0][3])[F.NIO_LATEST_TAG] is F.needs_nio_latest
    c = FakeDart(frozenset({("00000001", 2025)}), cfs=False)                  # 연결이 없으면 별도에는 붙지만 늘 거짓이에요 (연결만)
    F.dart_financials(c, "00000001", 2025)
    assert [r[2] for r in c.redos] == ["CFS", "OFS"] and dict(c.redos[1][3])[F.NIO_LATEST_TAG] is F._never
    c = FakeDart()                                                             # 고른 것이 없는 실행: 예전과 같아요
    F.dart_financials(c, "00000001", 2025)
    assert [t for t, _ in c.redos[0][3]] == base


def reply_of(t, st="000"):
    return {"status": st, "list": copy.deepcopy(ST[t]["rows"]) if st == "000" else []}


def client_with(tmp_path, monkeypatch, entries, answer, today=TODAY, prev=None):
    calls = []

    def get(self, endpoint, params, timeout=25):
        calls.append((params.get("corp_code"), params.get("bsns_year"), params.get("reprt_code"), params.get("fs_div")))
        j = answer(params)
        if j is not None:
            with self.lock:
                self.status[j["status"]] += 1
        return j
    monkeypatch.setattr(F.DartClient, "get", get)
    path = tmp_path / "c.json.gz"
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump({"v": F.DART_CACHE_VERSION, "meta": {}, "entries": entries}, fh)
    c = F.DartClient("k", today=today, path=str(path))
    c.nio_prev = prev
    return c, calls


def read_annual(c, corp, year=YEAR):
    return F.dart_financials(c, corp, year)


def test_a_picked_statement_gets_the_evidence_and_the_mark(tmp_path, monkeypatch):
    ents = {"C1|2025|11011|CFS": entry(old_d("009150")), "C2|2025|11011|CFS": entry(old_d("021240"))}
    c, calls = client_with(tmp_path, monkeypatch, ents, lambda p: reply_of({"C1": "009150", "C2": "021240"}[p["corp_code"]]))
    c.nio_latest_ev = frozenset({("C1", 2025)})
    f1, f2 = read_annual(c, "C1"), read_annual(c, "C2")
    assert calls == [("C1", "2025", "11011", "CFS")]                          # 고르지 않은 회사는 다시 받지 않아요
    ev = c.entries["C1|2025|11011|CFS"]["d"]["_fin"][F.NIO_EV_KEY]
    assert ev["x"] == 4 and ev[F.NIO_LATEST_MARK] == F.NIO_LATEST_TAG and f1["_fin"][F.NIO_EV_KEY][F.NIO_LATEST_MARK] == "nio4"
    assert c.entries["C1|2025|11011|CFS"].get("rp") != F.NIO_LATEST_TAG and F.NIO_EV_KEY not in f2["_fin"]   # 표시는 nioEv 칸 (rp 가 아니에요)
    assert (c.redo_tags[F.NIO_LATEST_TAG], c.redone_tags[F.NIO_LATEST_TAG], c.redo_left) == (1, 1, F.DART_REDO_PER_RUN - 1)
    assert F.nio_latest_marked(c.entries["C1|2025|11011|CFS"]) and not F.nio_latest_marked(c.entries["C2|2025|11011|CFS"])
    # 한 번만: 다음 실행에서 골라도 (이미 증거가 있어) 다시 받지 않아요
    assert not F.needs_nio_latest(c.entries["C1|2025|11011|CFS"]["d"])
    c2 = F.DartClient("k", today=TODAY + dt.timedelta(days=1), path=None)
    c2.entries = copy.deepcopy(c.entries)
    c2.nio_latest_ev = frozenset({("C1", 2025)})
    read_annual(c2, "C1")
    assert c2.redo_tags[F.NIO_LATEST_TAG] == 0 and len(calls) == 1


def test_the_mark_stays_when_the_statement_is_read_again_later(tmp_path, monkeypatch):
    # 90일 재확인 · 정정 공시 다시 읽기로 같은 항목을 다시 읽어도 표시가 이어져요 (화면의 줄이 날마다 바뀌지 않게)
    d = parsed("009150")
    d["_fin"][F.NIO_EV_KEY][F.NIO_LATEST_MARK] = F.NIO_LATEST_TAG
    ents = {"C1|2025|11011|CFS": entry(d, at="2026-08-01"), "C2|2025|11011|CFS": entry(parsed("021240"), at="2026-08-01")}
    c, calls = client_with(tmp_path, monkeypatch, ents, lambda p: reply_of({"C1": "009150", "C2": "021240"}[p["corp_code"]]))
    read_annual(c, "C1")
    read_annual(c, "C2")
    assert c.revalidated == 2 and len(calls) == 2
    assert F.nio_latest_marked(c.entries["C1|2025|11011|CFS"]) and c.entries["C1|2025|11011|CFS"]["at"] == TODAY.isoformat()
    assert not F.nio_latest_marked(c.entries["C2|2025|11011|CFS"])           # 이 다시 읽기와 상관없는 항목은 표시하지 않아요


def test_a_picked_statement_read_by_the_90_day_check_is_marked_too(tmp_path, monkeypatch):
    ents = {"C1|2025|11011|CFS": entry(old_d("009150"), at="2026-08-01")}
    c, calls = client_with(tmp_path, monkeypatch, ents, lambda p: reply_of("009150"))
    c.nio_latest_ev = frozenset({("C1", 2025)})
    read_annual(c, "C1")
    assert c.revalidated == 1 and c.redo_tags[F.NIO_LATEST_TAG] == 0 and len(calls) == 1
    assert F.nio_latest_marked(c.entries["C1|2025|11011|CFS"])


def test_a_failed_or_empty_reply_keeps_the_old_values_and_is_counted(tmp_path, monkeypatch):
    ents = {"C1|2025|11011|CFS": entry(old_d("009150")), "C2|2025|11011|CFS": entry(old_d("021240"))}
    c, _ = client_with(tmp_path, monkeypatch, ents, lambda p: {"status": "013", "list": []} if p["corp_code"] == "C1" else None)
    c.nio_latest_ev = frozenset({("C1", 2025), ("C2", 2025)})
    read_annual(c, "C1")
    read_annual(c, "C2")
    assert c.redo_kept_tags[F.NIO_LATEST_TAG] == 1 and c.redo_failed_tags[F.NIO_LATEST_TAG] == 1
    assert c.redo_kept == 1 and c.redo_failed == 1 and c.redone_tags[F.NIO_LATEST_TAG] == 0
    e1 = c.entries["C1|2025|11011|CFS"]
    assert e1["rpTry"] == TODAY.isoformat() and e1["d"] == old_d("009150") and not F.nio_latest_marked(e1)
    assert c.entries["C2|2025|11011|CFS"]["d"] == old_d("021240") and "rpTry" not in c.entries["C2|2025|11011|CFS"]


# ── 5. enrich_with_dart: 시가총액 큰 순 · 실행당 한도 · 여러 날 · 함께 쓰는 한도 · 로그 ─────────────────────
N = 14
SAMPLES = (*CATCH, *CLEAN)


def stocks_of(n=N):
    return [{"t": f"{i:06d}", "nk": f"회사{i}", "cls": "kr", "cap": float(100 + i), "shr": 1_000_000, "price": 10000.0} for i in range(n)]


def sample_of(i):
    return SAMPLES[i % len(SAMPLES)]


def annual_dart(calls):
    def get(self, endpoint, params, timeout=25):
        corp, r, fs = params.get("corp_code") or "", params.get("reprt_code"), params.get("fs_div")
        calls[self.today.isoformat()].append((corp, params.get("bsns_year"), r, fs))
        ok = endpoint.startswith("fnlttSinglAcntAll") and r == "11011" and fs == "CFS" and params.get("bsns_year") == str(YEAR)
        st = "000" if ok else "013"
        with self.lock:
            self.status[st] += 1
        return {"status": st, "list": copy.deepcopy(ST[sample_of(int(corp[1:]))]["rows"]) if ok else []}
    return get


def run_day(monkeypatch, tmp_path, day, prev, calls, n=N, seed=True):
    monkeypatch.setattr(F.DartClient, "get", annual_dart(calls))
    monkeypatch.setattr(F, "dart_corp_map", lambda client: {f"{i:06d}": f"C{i}" for i in range(n)})
    path = tmp_path / "c.json.gz"
    if seed and not path.exists():
        ents = {f"C{i}|{YEAR}|11011|CFS": entry(old_d(sample_of(i))) for i in range(n)}
        with gzip.open(path, "wt", encoding="utf-8") as fh:
            json.dump({"v": F.DART_CACHE_VERSION, "meta": {}, "entries": ents}, fh)
    c = F.DartClient("k", today=day, path=str(path))
    c.nio_prev = prev
    kr, fin = F.enrich_with_dart(stocks_of(n), c, {}, nio_hand=[])
    return c, kr, fin


def prev_rec(w4=None, **k):
    return {"v": 1, "bad": {}, "hy": {}, "capped": False, "wide": {"v": 1, "capped": False}, **({"w4": w4} if w4 else {}), **k}


def nio4_lines(out):
    return [x for x in out.splitlines() if F.NIO_LATEST_LABEL in x]


def test_runs_take_the_largest_companies_first_and_spread_the_backlog(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(F, "NIO_LATEST_PER_RUN", 5)
    calls = collections.defaultdict(list)
    d1 = dt.date(2026, 12, 29)
    c, kr, fin = run_day(monkeypatch, tmp_path, d1, prev_rec(), calls)
    read = [x[0] for x in calls[d1.isoformat()] if x[2] == "11011" and x[3] == "CFS" and x[1] == str(YEAR)]
    assert sorted(read) == ["C10", "C11", "C12", "C13", "C9"]                 # 시가총액 큰 다섯 곳만 다시 받아요 (여러 줄기로 읽어 순서는 섞여요)
    assert c.nio_latest_ev == frozenset((f"C{i}", YEAR) for i in (9, 10, 11, 12, 13))
    assert c.redo_tags[F.NIO_LATEST_TAG] == 5 and c.redone_tags[F.NIO_LATEST_TAG] == 5
    assert c.nio_latest_rec == {"v": 1, "n": 5, "left": 9, "pick": 5, "tried": 5, "read": 5, "hold": False}
    out = capsys.readouterr().out
    start, end = nio4_lines(out)
    assert start.startswith("· DART 지배주주 순이익 최근 사업보고서 다시 읽기 대상 (2026-12-29 · Jack 12-19 질문 15 · ")
    assert "14곳 · 이번 실행 5곳 (실행당 최대 5 · 시가총액 큰 순 · 다른 다시 읽기와 합쳐 최대 800건)" in start
    assert end == ("· DART 지배주주 순이익 최근 사업보고서 다시 읽기 5건 시도 (실행당 최대 5): 고른 5곳 · 새로 읽음 5 · 찾은 보고서가 없다는 답이라 "
                   "예전 값을 둔 0 · 연결 문제·해석 오류 0 · 재확인 · 정정 공시 다시 읽기로 함께 읽음 0 · 남은 9곳 (며칠 뒤 다시 해 볼 0 포함) · "
                   "남은 실행 약 2번 · 이미 받은 곳 5")
    assert " · 지배주주 순이익 최근 사업보고서 다시 읽기 5건 시도 (실행당 최대 800): 새로 읽음 5" in out   # DART 요약 줄
    for i in (9, 10, 11, 12, 13):
        assert F.NIO_EV_KEY in fin[f"{i:06d}"] and fin[f"{i:06d}"][F.NIO_EV_KEY][F.NIO_LATEST_MARK] == "nio4"
    assert F.NIO_EV_KEY not in fin["000008"]
    # 다음 날: 지난 발행본이 그 다섯 곳을 셌어요 → 다음 다섯 곳 (겹치지 않아요)
    d2 = d1 + dt.timedelta(days=1)
    c, kr, fin = run_day(monkeypatch, tmp_path, d2, prev_rec({"v": 1, "n": 5}), calls)
    assert c.nio_latest_ev == frozenset((f"C{i}", YEAR) for i in (4, 5, 6, 7, 8)) and c.redone_tags[F.NIO_LATEST_TAG] == 5
    assert c.nio_latest_rec["n"] == 10 and c.nio_latest_rec["left"] == 4
    # 그다음 날 발행이 멈췄어요 (지난 발행본은 아직 다섯 곳): 쉬어요 — 하나도 고르지 않고 크게
    capsys.readouterr()
    d3 = d2 + dt.timedelta(days=1)
    c, kr, fin = run_day(monkeypatch, tmp_path, d3, prev_rec({"v": 1, "n": 5}), calls)
    assert c.nio_latest_ev == frozenset() and c.redo_tags[F.NIO_LATEST_TAG] == 0
    assert c.nio_latest_rec == {"v": 1, "n": 10, "left": 4, "pick": 0, "tried": 0, "read": 0, "hold": True}
    start, end = nio4_lines(capsys.readouterr().out)
    assert start.startswith("  !! ") and start.endswith("이번 실행은 쉬어요: 지난 실행이 다시 읽은 5곳이 아직 발행되지 않았어요 (지난 발행본 5곳 · "
                                                         "지금 캐시 10곳) (다음 실행에서 이어서 받아요)")
    assert end.startswith("  !! ") and "남은 4곳" in end and "남은 실행 약 1번" in end and end.endswith("이번 실행은 쉬었어요: 지난 실행이 다시 읽은 "
                                                                                                "5곳이 아직 발행되지 않았어요 (지난 발행본 5곳 · 지금 캐시 10곳)")
    # 발행된 뒤: 남은 네 곳 · 끝
    d4 = d3 + dt.timedelta(days=1)
    c, kr, fin = run_day(monkeypatch, tmp_path, d4, prev_rec({"v": 1, "n": 10}), calls)
    assert c.nio_latest_ev == frozenset((f"C{i}", YEAR) for i in (0, 1, 2, 3)) and c.nio_latest_rec["left"] == 0
    assert c.nio_latest_rec["n"] == 14
    capsys.readouterr()
    d5 = d4 + dt.timedelta(days=1)
    c, kr, fin = run_day(monkeypatch, tmp_path, d5, prev_rec({"v": 1, "n": 14}), calls)
    assert c.redo_tags[F.NIO_LATEST_TAG] == 0 and nio4_lines(capsys.readouterr().out) == []       # 끝난 뒤에는 조용해요
    assert c.nio_latest_rec == {"v": 1, "n": 14, "left": 0, "pick": 0, "tried": 0, "read": 0, "hold": False}


def test_no_record_of_the_last_publish_means_no_reread(tmp_path, monkeypatch, capsys):
    calls = collections.defaultdict(list)
    c, kr, fin = run_day(monkeypatch, tmp_path, TODAY, None, calls)
    assert c.nio_latest_ev == frozenset() and c.redo_tags[F.NIO_LATEST_TAG] == 0
    start, end = nio4_lines(capsys.readouterr().out)
    assert start.startswith("  !! ") and "이번 실행은 쉬어요: 지난 발행본에 지배주주 순이익 검사 기록이 없어요" in start


def test_the_shared_budget_still_caps_the_run_and_says_so(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(F, "DART_REDO_PER_RUN", 3)
    calls = collections.defaultdict(list)
    c, kr, fin = run_day(monkeypatch, tmp_path, TODAY, prev_rec(), calls)
    assert len(c.nio_latest_ev) == N and c.redo_tags[F.NIO_LATEST_TAG] == 3 and c.redo_left == 0
    assert c.nio_latest_rec["tried"] == 3 and c.nio_latest_rec["left"] == N - 3
    start, end = nio4_lines(capsys.readouterr().out)
    assert end.startswith("  !! ") and f"고르고도 시도하지 못한 {N - 3} (다시 읽기 한도 3에 닿았거나 DART 가 멈췄어요)" in end


def test_other_rereads_keep_their_share_of_the_budget(tmp_path, monkeypatch):
    # 다른 다시 읽기(여기서는 자본금 cap1)가 먼저 쓴 몫은 그대로예요 — 이 다시 읽기는 실행당 NIO_LATEST_PER_RUN 곳을 넘지 않아요
    monkeypatch.setattr(F, "NIO_LATEST_PER_RUN", 4)
    monkeypatch.setattr(F, "DART_REDO_PER_RUN", 8)
    calls = collections.defaultdict(list)
    monkeypatch.setattr(F, "dart_corp_map", lambda client: {f"{i:06d}": f"C{i}" for i in range(N)})
    path = tmp_path / "c.json.gz"
    ents = {}
    for i in range(N):
        d = old_d(sample_of(i))
        if i < 6:                                                    # 자본금 없이 저장된 여섯 곳 (cap1 이 먼저 맡아요)
            d.pop("_cap", None)
            d["_fin"].pop("cs3", None)
        ents[f"C{i}|{YEAR}|11011|CFS"] = entry(d)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump({"v": F.DART_CACHE_VERSION, "meta": {}, "entries": ents}, fh)
    monkeypatch.setattr(F.DartClient, "get", annual_dart(calls))
    c = F.DartClient("k", today=TODAY, path=str(path))
    c.nio_prev = prev_rec()
    F.enrich_with_dart(stocks_of(), c, {}, nio_hand=[])
    assert c.redo_tags[F.CAP_REDO_TAG] == 6 and c.redo_tags[F.NIO_LATEST_TAG] == 2 and c.redo_left == 0
    assert c.nio_latest_ev == frozenset((f"C{i}", YEAR) for i in (10, 11, 12, 13))
    assert c.nio_latest_rec["read"] == 2 and c.nio_latest_rec["left"] == N - 6 - 2


@pytest.mark.parametrize("mode, why", [("full", "전체 DART 실행이라"), ("cache", "같은 날")])
def test_a_full_run_or_a_run_that_does_not_call_dart_picks_nothing(tmp_path, monkeypatch, capsys, mode, why):
    calls = collections.defaultdict(list)
    monkeypatch.setattr(F.DartClient, "get", annual_dart(calls))
    monkeypatch.setattr(F, "dart_corp_map", lambda client: {f"{i:06d}": f"C{i}" for i in range(N)})
    path = tmp_path / "c.json.gz"
    ents = {f"C{i}|{YEAR}|11011|CFS": entry(old_d(sample_of(i))) for i in range(N)}
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump({"v": F.DART_CACHE_VERSION, "meta": {}, "entries": ents}, fh)
    c = F.DartClient("k", today=TODAY, path=str(path))
    c.mode = mode
    if mode == "cache":
        c.no_call = "같은 날 다시 하는 실행"
    c.nio_prev = prev_rec()
    st = F.nio_latest_start(c, stocks_of(), {f"{i:06d}": f"C{i}" for i in range(N)}, YEAR)
    assert st["pick"] == [] and c.nio_latest_ev == frozenset() and st["loud"] is None and why in st["hold"]
    line = nio4_lines(capsys.readouterr().out)[0]
    assert line.startswith("· ") and "이번 실행은 쉬어요: " in line


def test_a_test_double_client_is_left_alone(capsys):
    # 시험용 가짜 클라이언트 (DartClient 가 아님 · report 가 다시 읽기를 몰라요): dart_late_start · dart_corr_start 처럼 보지 않아요
    class Fake:
        entries, today, mode = {}, TODAY, "cache"
    c = Fake()
    assert F.nio_latest_start(c, stocks_of(), {f"{i:06d}": f"C{i}" for i in range(N)}, YEAR) is None
    assert F.nio_latest_end(c, None) is None and not hasattr(c, "nio_latest_ev") and nio4_lines(capsys.readouterr().out) == []


def test_enrich_and_main_wire_it_in_this_order():
    src = inspect.getsource(F.enrich_with_dart)
    i, j = src.index("nio4 = nio_latest_start(client, targets, cmap, year)"), src.index("list(ex.map(one, targets))")
    k = src.index("nio_latest_end(client, nio4)")
    assert i < j < k and src.index("client.nio_hand_ev = frozenset(") < i
    main = inspect.getsource(F.main)
    a = main.index('client.nio_prev = (prev or {}).get("nioChk")')
    b = main.index('kr, fin_map = ph.run("DART", enrich_with_dart, kr, client')
    g = main.index("nio_chk = nio_guard(kr, fin_map")
    w = main.index('nio_chk["w4"] = client.nio_latest_rec')
    assert a < b < g < w < main.index('**({"nioChk": nio_chk} if nio_chk else {})')
    assert "w4 (2026-12-29)" in F.UNITS["nioChk"]


# ── 6. 잡은 것: 예전 길 그대로 (E1 · 비움 · E2 · 2% · 비지배지분 순이익 줄이 0 이면 E1) ─────────────────────
def mfin(nio3, ni, mark=True, m=(0.0, 0.0, 0.0), c=None, nci_bs=0.5, x=2, b=0.5, eq=500.0):
    """소수주주가 있는 회사 (캐시 값: 재무상태표 비지배지분 nci_bs) 의 새 해석 · mark 면 이 다시 읽기가 증거를 가져왔어요"""
    ev = {"m": list(m) if m is not None else None, "e": [1.0, 1.0, 1.0], "c": c, "b": b, "x": x}
    if mark:
        ev[F.NIO_LATEST_MARK] = F.NIO_LATEST_TAG
    return {"nio3": list(nio3), "ni": list(ni), "eq": eq, "eqo": eq - nci_bs, "nciBs": nci_bs, "nciPl": m[0] if m else None,
            F.NIO_EV_KEY: ev, "fs": "CFS"}


def test_a_catch_from_this_reread_follows_the_wider_check_rule():
    # Jack 12-17 낮 답 3 "In the wider check, a company whose filing shows a minority profit of 0 gets the E1 line with the whole
    # company's profit, not the blank" — 이 다시 읽기(Jack 12-19 질문 15 의 더 넓은 찾기)가 잡은 올해도 그래요
    f = mfin([95.0, 80.0, 70.0], [100.0, 80.0, 70.0])
    assert F.nio_check(f)["bad"] == {0: "sum"} and F.nio_has_minority(f)
    mm = F.nio_minority(f, "sum")
    assert mm["ok"] and mm.get("pl0") and mm["why"] == "small" and mm["pct"] == 0.5
    assert F.nio_minority(f, "sum+eps")["ok"]
    # 표시가 없으면 (90일 재확인 · #262 의 nio1 로 받은 증거) 예전처럼 잴 수 없어 비워요
    g = mfin([95.0, 80.0, 70.0], [100.0, 80.0, 70.0], mark=False)
    r = F.nio_minority(g, "sum")
    assert not r["ok"] and r["why"] == "noCi" and "pl0" not in r
    g[F.NIO_EV_KEY][F.NIO_LATEST_MARK] = "nio9"                                # 다른 값은 표시가 아니에요
    assert F.nio_minority(g, "sum")["why"] == "noCi"
    # 주당이익 부호로만 잡은 해 · 손 목록으로만 잡은 해는 예전처럼 (리뷰 #274 B1)
    for why in ("eps", "hand"):
        r = F.nio_minority(f, why)
        assert not r["ok"] and r["why"] == "noCi" and "pl0" not in r, why
    # 비지배지분 순이익 줄이 0 이 아니면 예전처럼 잴 수 없어요 (포괄손익 줄이 없어요)
    r = F.nio_minority(mfin([95.0, 80.0, 70.0], [100.0, 80.0, 70.0], m=(1.0, 0.0, 0.0)), "sum")
    assert not r["ok"] and r["why"] == "noCi"


@pytest.mark.parametrize("kw, why", [
    ({"nci_bs": 2.0}, "big"),                         # 재무상태표 비지배지분 2.0억 ÷ 100억 = 2% — 2% 기준은 그대로예요 (미만이어야 작아요)
    ({"nci_bs": 1.9}, "small"),                       # (0.1억 단위로 재요)
    ({"nci_bs": 0.5, "b": 2.5}, "big"),               # 지난해 말 비지배지분 (해 중간에 나갔어요)
    ({"c": [2.0, 0.0, 0.0]}, "ci"),                   # 포괄손익의 비지배지분 몫 2%
    ({"c": [1.9, 0.0, 0.0]}, "small"),
])
def test_the_two_percent_line_does_not_move(kw, why):
    r = F.nio_minority(mfin([95.0, 80.0, 70.0], [100.0, 80.0, 70.0], **kw), "sum")
    assert r["why"] == why and r["ok"] == (why == "small")


def guard(fm, **k):
    kr = [{"t": t, "nk": f"회사{t}", "cls": "kr", "fy": 2025, "shr": 1_000_000, "price": 5000.0} for t in fm]
    return kr, F.nio_guard(kr, fm, {}, must=(), **k)


def test_the_guard_gives_these_catches_the_existing_lines(capsys):
    marked = copy.deepcopy(parsed("009150")["_fin"])
    marked["fs"] = "CFS"
    marked[F.NIO_EV_KEY][F.NIO_LATEST_MARK] = F.NIO_LATEST_TAG
    fm = {"111110": mfin([95.0, 80.0, 70.0], [100.0, 80.0, 70.0]),                       # 소수주주 몫이 0 · 작아요 → E1
          "111120": mfin([95.0, 80.0, 70.0], [100.0, 80.0, 70.0], mark=False),           # 표시가 없어요 → 비움 (예전처럼)
          "009150": marked,                                                                # 삼성전기: 소수주주 몫 15.6% → 비움
          "111130": mfin([100.0, 75.0, 70.0], [100.0, 80.0, 70.0]),                       # 지난 해만 → E2 (그 해만)
          "021240": dict(parsed("021240")["_fin"], fs="CFS")}                              # 맞아요
    kr, rec = guard(fm, prev={"v": 1, "bad": {}, "hy": {}})
    assert rec["hit"] == ["009150", "111110", "111120", "111130"] and not rec["capped"]
    assert rec["bad"] == {"009150": [2023, 2024, 2025], "111110": [2025], "111120": [2025], "111130": [2024]}
    assert rec["na"] == ["009150", "111120"] and rec["min"] == {"009150": 15.6, "111110": 0.5, "111120": 0.5}
    assert rec["wide"]["pl0"] == ["111110"]
    assert fm["111110"]["nioMin"]["ok"] and not fm["111110"].get("nioNa")
    assert fm["111120"]["nioNa"] and fm["009150"]["nioNa"] and fm["111130"]["nio3"] == [100.0, None, 70.0]
    assert fm["021240"].get("nioBad") is None


def test_more_than_25_new_catches_still_blank_nothing():
    # 이 다시 읽기로 새로 걸린 회사도 #262 의 한도(25 · 그대로)에 세요 — 넘으면 그날 아무것도 비우지 않아요 (관문 경고)
    fm = {f"{100000 + i}": mfin([95.0, 80.0, 70.0], [100.0, 80.0, 70.0]) for i in range(F.NIO_CHK_MAX + 1)}
    kr, rec = guard(fm, prev={"v": 1, "bad": {}, "hy": {}})
    assert rec["capped"] and rec["bad"] == {} and len(rec["new"]) == 26
    assert all(f["nio3"][0] == 95.0 for f in fm.values())
    fm = {f"{100000 + i}": mfin([95.0, 80.0, 70.0], [100.0, 80.0, 70.0]) for i in range(F.NIO_CHK_MAX)}
    kr, rec = guard(fm, prev={"v": 1, "bad": {}, "hy": {}})
    assert not rec["capped"] and len(rec["bad"]) == 25


def test_the_hold_reads_the_record_the_last_publish_wrote():
    # data.json nioChk 에 붙는 w4 (main) → 다음 실행의 nio_latest_hold
    fm = {"111110": mfin([95.0, 80.0, 70.0], [100.0, 80.0, 70.0])}
    kr, rec = guard(fm, prev={"v": 1, "bad": {}, "hy": {}})
    rec["w4"] = {"v": 1, "n": 400, "left": 800, "pick": 400, "tried": 400, "read": 398, "hold": False}
    js = json.loads(json.dumps(rec, allow_nan=False))
    assert F.nio_latest_hold(js, 400) is None and F.nio_latest_hold(js, 401) is not None
    assert F.nio_known(js) == {"111110": {2025}}                               # w4 는 #262 의 '이미 걸림'을 바꾸지 않아요
