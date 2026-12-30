# -*- coding: utf-8 -*-
"""12개월보다 짧은 회계기간의 배당수익률 숨김 (Jack, 2026-12-23 A2 · A5 · A6 · 줄 1a).

리츠 대부분은 한 해에 사업보고서를 두 번 넘게 내요 (6개월 · 3개월 회계기간). DART 배당 표의 1주 배당은 한 기간의 것이라 그 값 ÷ 오늘 종가는
1년 치 배당수익률이 아니에요 (신한알파리츠 3.07% · 1년 치 약 6.5%). 파이프라인 (fetch_data.kr_per_step · apply_div_basis) 이 모든 회사의 사업보고서
목록에서 규칙으로 고른 종목 (A5 · 손으로 고른 목록 없음) 중 배당 종목의 배당수익률 · 오늘 기준 주당 배당을 비우고 dvLine 5 (2.0 의 줄 1a) · dvPer 1
(예전 앱의 줄 1a · DART 배당수익률 dy 도 비움). 관문은 dvLine 5 를 기록 (divCheck.per.hid) 의 종목에서만 받고, 기록은 경고 줄 하나 (A6).

픽스처 tests/fixtures/kr_period/a001_2026-12-23.json: 2026-12-23 에 읽은 OpenDART 사업보고서 목록 (A001 · 2025-12-24 ~ 2026-12-23 · 39쪽) 의
회계기간 끝과 그날 발행본 (pxDate 2026-12-22) 의 걸린 종목 배당 칸. 그날의 발행을 읽지 않아요.
"""
import collections
import copy
import datetime as dt
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
from test_v191b_data import check, rows_of, recount  # noqa: E402
from test_v191i_div_proof import with_proof  # noqa: E402
from fixture_data import good_pair  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "kr_period", "a001_2026-12-23.json")
LINE_1A = "한 해에 여러 번 주는 배당을 한 번만 세고 있어, 고치는 동안 배당수익률을 비워 두었어요."   # Jack, 2026-12-23 (A 1a), 글자 그대로
PROOF_ROW = "배당 기준 증명 기록 (divCheck.proof)"
REITS_20 = {"365550", "432320", "400760", "338100", "395400", "0030R0", "377190", "330590", "396690", "357250", "448730", "481850",
            "404990", "293940", "088260", "350520", "334890", "348950", "357120", "451800"}
HID_16 = REITS_20 - {"448730", "334890", "432320", "0030R0"}       # 줄 2 셋 (삼성FN · 이지스밸류플러스 · KB스타) · 줄 4 (대신밸류) 는 그 줄 그대로


def fx():
    with open(FIX, encoding="utf-8") as f:
        return json.load(f)


# ── 규칙 (A5) ──

def test_the_period_end_comes_from_the_report_name_also_on_corrected_reports():
    assert F.kr_per_end("사업보고서 (2026.09)") == "2026.09"
    assert F.kr_per_end("[기재정정]사업보고서 (2025.12)") == "2025.12"
    assert F.kr_per_end("[첨부추가]사업보고서 (2026.03)") == "2026.03"
    for bad in ("반기보고서 (2026.06)", "사업보고서 (2026.13)", "사업보고서", None, 12):
        assert F.kr_per_end(bad) is None


def test_two_period_ends_closer_than_twelve_months_inside_fifteen_months():
    px = dt.date(2026, 12, 22)
    ends = {"2025.12": ["A00001", "A00002", "A00004"], "2026.03": ["A00002"], "2026.06": ["A00003"], "2026.09": ["A00003", "A00005"],
            "2025.09": ["A00005"], "2025.06": ["A00006"], "2026.05": ["A00006"], "2024.12": ["A00004"]}
    got = F.kr_per_caught(ends, px)
    assert set(got) == {"A00002", "A00003"}                         # 6개월 · 3개월 회계기간 (이엠티처럼 결산월을 바꾼 해도)
    assert got["A00003"] == ["2026.06", "2026.09"]
    # 12달 (2025.09 → 2026.09) 은 짧은 기간이 아니에요 · 15달 밖 (2025.06) 은 보지 않아요 · 같은 기간 두 번 (정정) 은 하나
    assert "A00005" not in got and "A00006" not in got and "A00004" not in got
    assert F.kr_per_caught({"2026.09": ["A00007", "A00007"]}, px) == {}
    assert V.per_caught(ends, px).keys() == got.keys()


def test_the_rule_on_the_real_list_catches_twenty_reits_and_one_non_reit():
    f = fx()
    px = dt.date.fromisoformat(f["pxDate"])
    got = F.kr_per_caught(f["ends"], px)
    listed = {t for t in got if t in f["listed"]}
    assert listed == REITS_20 | {"232530"}                          # 21곳: 리츠 20 + 이엠티 (코넥스 · 결산월을 2025.12 → 2026.03 으로 바꿈)
    assert f["listed"]["232530"] == "이엠티" and got["232530"] == ["2025.12", "2026.03"]
    assert set(got) - listed == {"357430", "417310"}                # 오늘 목록에 없는 두 리츠 (그날 발행본에 없어요)
    assert "145270" not in got                                      # 케이탑리츠: 12개월 회계기간
    assert all(len(es) >= 2 for es in got.values())
    for d in (dt.date(2026, 12, 22), dt.date(2027, 3, 31), dt.date(2026, 7, 1)):
        assert set(V.per_caught(f["ends"], d)) == set(F.kr_per_caught(f["ends"], d))   # 관문이 따로 적은 규칙도 같아요


def test_gate_and_pipeline_write_the_same_constants():
    assert (V.PER_LINE, V.PER_LOOK, V.PER_GAP, V.PER_STALE) == (F.KR_PER_LINE, F.KR_PER_LOOK, F.KR_PER_GAP, F.KR_PER_STALE)
    assert V.PER_LINE not in V.PROVE_LINE.values() and F.KR_PER_LINE not in F.PROVE_LINE.values()


def test_the_state_is_ready_only_when_it_covers_fifteen_months():
    px = dt.date(2026, 12, 22)
    assert F.kr_per_ready({"to": "2026-12-22", "since": "2025-09-30", "ends": {}}, px)
    assert not F.kr_per_ready({"to": "2026-12-22", "since": "2025-10-01", "ends": {}}, px)
    assert not F.kr_per_ready({"to": None, "since": "2025-01-01", "ends": {}}, px)
    assert F.kr_per_ready({"to": "2026-01-20", "since": "2024-10-01", "ends": {}}, dt.date(2026, 1, 20))   # 해가 바뀌는 달
    assert dt.date(2026, 12, 23) - dt.timedelta(days=F.KR_PER_BACK) <= dt.date(2025, 9, 30)


# ── 목록 읽기 ──

class Client:
    """list.json 만 받는 가짜 DART: pages {(bgn, end): [줄]} — 100건씩 쪽으로 나눠 줘요. fail {(bgn, page)}: 그 쪽은 연결 실패."""

    def __init__(self, rows_by_window=None, fail=(), status=None):
        self.rows, self.fail, self.st = rows_by_window or {}, set(fail), status
        self.status = collections.Counter()
        self.calls = []
        self.no_call = self.down = self.fatal = None

    def get(self, endpoint, params, timeout=25):
        assert endpoint == "list.json" and params["pblntf_detail_ty"] == "A001" and "pblntf_ty" not in params and "corp_code" not in params
        b, e, p = params["bgn_de"], params["end_de"], int(params["page_no"])
        self.calls.append((b, e, p))
        assert (dt.date(int(e[:4]), int(e[4:6]), int(e[6:])) - dt.date(int(b[:4]), int(b[4:6]), int(b[6:]))).days < 92   # 3개월까지
        if (b, p) in self.fail:
            self.status["예외"] += 1
            return None
        if self.st:
            self.status[self.st] += 1
            return {"status": self.st}
        rows = [r for (lo, hi), rs in self.rows.items() for r in rs if b <= lo <= e]
        if not rows:
            self.status["013"] += 1
            return {"status": "013"}
        self.status["000"] += 1
        return {"status": "000", "total_count": len(rows), "list": rows[(p - 1) * 100:p * 100]}


def row(t, end, d):
    return {"stock_code": t, "report_nm": f"사업보고서 ({end})", "rcept_dt": d, "corp_code": "0" + t[:7], "rcept_no": d + "000001"}


def test_a_fresh_scan_reads_back_in_three_month_windows_and_pages():
    today = dt.date(2026, 12, 23)
    rows = {("20260310", "20260310"): [row(f"{i:06d}", "2025.12", "20260310") for i in range(250)],
            ("20260601", "20260601"): [row("293940", "2026.03", "20260601")], ("20261201", "20261201"): [row("293940", "2026.09", "20261201")]}
    c = Client(rows)
    calls, st, rec = F.kr_per_scan(c, today, {"to": None, "since": None, "ends": {}}, F.KR_PER_MAX)
    assert rec["note"] is None and calls == len(c.calls) == rec["pages"]
    assert st["since"] == (today - dt.timedelta(days=F.KR_PER_BACK)).isoformat() and st["to"] == "2026-12-22"
    assert len(st["ends"]["2025.12"]) == 250 and st["ends"]["2026.03"] == ["293940"]
    assert sum(1 for b, e, p in c.calls if b <= "20260310" <= e) == 3                       # 250줄 = 3쪽
    assert F.kr_per_ready(st, dt.date(2026, 12, 22)) and "293940" in F.kr_per_caught(st["ends"], dt.date(2026, 12, 22))
    # 다음 날: 읽은 끝의 KR_PER_OVERLAP 일 앞부터 한 토막 (보통 날 1쪽)
    c2 = Client(rows)
    calls2, st2, _ = F.kr_per_scan(c2, today + dt.timedelta(days=1), st, F.KR_PER_MAX)
    assert calls2 == 1 and c2.calls[0][0] == (dt.date(2026, 12, 22) - dt.timedelta(days=F.KR_PER_OVERLAP - 1)).strftime("%Y%m%d")
    assert st2["since"] == st["since"] and st2["to"] == "2026-12-23" and st2["ends"] == st["ends"]


def test_a_failed_page_or_the_cap_stops_in_that_window_and_keeps_what_was_read():
    today = dt.date(2026, 12, 23)
    st0 = {"to": "2026-09-30", "since": "2025-08-01", "ends": {"2026.03": ["293940"], "2025.12": ["005930"]}}
    c = Client({("20261005", "20261005"): [row("395400", "2026.06", "20261005")]}, fail={("20260928", 1)})
    calls, st, rec = F.kr_per_scan(c, today, st0, F.KR_PER_MAX)
    assert "조회 실패" in rec["note"] and st["to"] == st0["to"] and st["ends"]["2026.03"] == ["293940"]   # 그 토막은 다음 실행에
    for bad in ("020", "100"):
        c = Client(status=bad)
        _, st, rec = F.kr_per_scan(c, today, st0, F.KR_PER_MAX)
        assert f"상태 {bad}" in rec["note"] and st["to"] == st0["to"]
    c = Client({("20261005", "20261005"): [row(f"{i:06d}", "2026.06", "20261005") for i in range(500)]})
    calls, st, rec = F.kr_per_scan(c, today, st0, 2)
    assert calls == 2 and "한도 2회" in rec["note"] and st["to"] == st0["to"]


def test_ends_older_than_the_keep_window_drop_out_of_the_state():
    today = dt.date(2026, 12, 23)
    st0 = {"to": "2026-12-20", "since": "2025-08-01", "ends": {"2024.06": ["000001"], "2025.03": ["000002"], "2026.09": ["293940"]}}
    _, st, _ = F.kr_per_scan(Client(), today, st0, F.KR_PER_MAX)
    assert set(st["ends"]) == {"2025.03", "2026.09"}


# ── 이 실행의 결과 (kr_per_step) ──

def prev_with(rec):
    return {"divCheck": {"v": 1, "per": rec}}


KR = [{"t": "293940", "nk": "신한알파리츠", "cls": "kr"}, {"t": "005930", "nk": "삼성전자", "cls": "kr"}, {"t": "232530", "nk": "이엠티", "cls": "kr"}]
READY = {"v": 1, "src": "dart", "to": "2026-12-21", "since": "2025-08-01", "T": ["293940"],
         "ends": {"2026.03": ["293940", "232530"], "2026.09": ["293940"], "2025.12": ["005930", "232530"]}}


def test_a_run_without_dart_uses_the_last_published_state_loudly(capsys):
    rec = F.kr_per_step(KR, None, prev_with(READY), dt.date(2026, 12, 23), dt.date(2026, 12, 22))
    assert rec["src"] == "prev" and rec["calls"] == 0 and rec["T"] == ["232530", "293940"] and rec["ready"]
    assert "지난 발행본의 상태 그대로" in capsys.readouterr().out
    c = Client()
    c.no_call = "같은 기준일"
    rec = F.kr_per_step(KR, c, prev_with(READY), dt.date(2026, 12, 23), dt.date(2026, 12, 22))
    assert rec["src"] == "prev" and not c.calls


def test_no_state_and_no_result_hides_nothing_and_says_so(capsys):
    rec = F.kr_per_step(KR, None, {}, dt.date(2026, 12, 23), dt.date(2026, 12, 22))
    assert rec["src"] == "none" and rec["T"] == [] and not rec["ready"]
    out = capsys.readouterr().out
    assert "!! 짧은 회계기간" in out and "아무 종목도 숨기지 않아요" in out


def test_a_state_not_yet_ready_keeps_the_last_published_result(capsys):
    prev = prev_with({**READY, "since": "2026-06-01"})        # 15달을 덮지 못한 상태
    rec = F.kr_per_step(KR, None, prev, dt.date(2026, 12, 23), dt.date(2026, 12, 22))
    assert rec["src"] == "prevT" and rec["T"] == ["293940"] and not rec["ready"]
    assert "!! 짧은 회계기간" in capsys.readouterr().out


def test_a_broken_step_falls_back_to_the_last_result():
    rec = F.kr_per_fail(prev_with(READY), RuntimeError("x"))
    assert rec["src"] == "prevT" and rec["T"] == ["293940"]
    assert F.kr_per_fail({}, RuntimeError("x"))["src"] == "none"


def test_a_misshapen_state_is_dropped_loudly(capsys):
    st, T = F.kr_prev_per(prev_with({"to": "2026-13-01", "since": None, "ends": {"2026.03": ["293940", 5, "bad code"], "x": []}, "T": ["293940"]}))
    assert st["to"] is None and st["ends"] == {"2026.03": ["293940"]} and T == ["293940"]
    assert "모양이 틀린 칸" in capsys.readouterr().out


# ── 숨김 (apply_div_basis) ──

def stock(t, nk, dps3, price, dy, **kw):
    return {"t": t, "nk": nk, "cls": "kr", "price": price, "dps3": list(dps3), "dps": dps3[0], "dy": dy, "shr": 10_000_000, **kw}


def basis():
    return {"cs3": [500.0, 500.0, 500.0]}


def same_basis(dps3, *a, **kw):
    """div_basis 대신: 세 해 모두 오늘 주식 수 기준 그대로 (same · 배율 1) — 숨김만 시험해요."""
    d = F._three(dps3)
    st3 = ["zero" if x == 0 else ("same" if x is not None else None) for x in d]
    paid = [x for x in st3 if x == "same"]
    return {"dps3a": [x for x in d], "dpsF": [1.0 if x not in (None, 0) else None for x in d], "st3": st3,
            "divSt": "same" if paid else "zero", "f0": 1.0, "lo": 1.0, "hi": 1.0}


@pytest.fixture(autouse=True)
def _same(monkeypatch):
    monkeypatch.setattr(F, "div_basis", same_basis)


def run_basis(stocks, T, why=None, per=True):
    fin = {s["t"]: {"cs3": [500.0] * 3} for s in stocks}
    rec = {"v": 1, "on": True, "src": "dart", "T": sorted(T), "ready": True} if per is True else per
    counts, _ = F.apply_div_basis(stocks, fin, {}, why=why, per=rec)
    return {s["t"]: s for s in stocks}, counts


def test_a_short_period_payer_loses_its_one_period_yield_and_gets_line_five():
    ss = [stock("293940", "신한알파리츠", [173.0, 175.0, 642.0], 5630.0, 3.0), stock("232530", "이엠티", [0.0, 0.0, 0.0], 1000.0, 0.0),
          stock("005930", "삼성전자", [1668.0, 1446.0, 1444.0], 100000.0, 1.7)]
    by, counts = run_basis(ss, {"293940", "232530"})
    a = by["293940"]
    assert a["dvLine"] == F.KR_PER_LINE and a["divSt"] == "nd" and a.get("dyt") is None and "dy" not in a and a["dvPer"] == 1
    assert a["dps3a"] == [None, None, None] and a["dpsF"] == [None, None, None] and a["dps"] == 173.0     # 사업보고서 숫자는 그대로
    z = by["232530"]                                              # 배당 0 은 0 이 맞아요 (줄 1a 는 맞지 않아요)
    assert z.get("dyt") == 0.0 and z["dy"] == 0.0 and "dvLine" not in z and "dvPer" not in z
    s = by["005930"]
    assert s.get("dyt") is not None and s["dy"] == 1.7 and "dvLine" not in s and "dvPer" not in s
    p = counts["per"]
    assert p["hid"] == ["293940"] and p["kept"] == {} and p["dy"] == ["293940"] and p["T"] == ["232530", "293940"]
    assert counts["nd"] == 1 and counts["dyt"] == 2 and counts["payers"] == 2
    for s in ss:                                                   # 관문의 'dps3a = dps3 ÷ 배율 · divSt 맞음' 과 같은 모양
        assert V.div_row_problem(s) is None


def test_an_already_hidden_payer_keeps_its_own_line_and_only_loses_dy():
    class Why:
        prove_on = False

        def check(self, s, r):
            return r

        def prove(self, s, r, bas):
            if s["t"] == "448730":                                 # 삼성FN리츠: 주주배정 유상증자 (줄 2)
                s["dvLine"] = 2
                return {**r, "dps3a": [None] * 3, "dpsF": [None] * 3, "divSt": "nc"}
            return r

        def raw_hidden(self, s, raw):
            pass

        def summary(self):
            return []

        def counts(self):
            return {}
    ss = [stock("448730", "삼성FN리츠", [73.0, 66.0, 65.0], 4600.0, 1.59), stock("395400", "SK리츠", [70.0, 66.0, 66.0], 5200.0, 1.39)]
    by, counts = run_basis(ss, {"448730", "395400"}, why=Why())
    assert by["448730"]["dvLine"] == 2 and "dy" not in by["448730"] and by["448730"]["dvPer"] == 1       # 한 자리에 줄 하나
    assert by["395400"]["dvLine"] == 5
    assert counts["per"]["kept"] == {"448730": "line"} and counts["per"]["hid"] == ["395400"]


def test_without_a_record_nothing_changes():
    ss = [stock("293940", "신한알파리츠", [173.0, 175.0, 642.0], 5630.0, 3.0)]
    by, counts = run_basis(ss, (), per=None)
    assert "per" not in counts and ss[0].get("dyt") is not None and ss[0]["dy"] == 3.0 and "dvLine" not in ss[0]


def test_the_switch_off_hides_nothing():
    ss = [stock("293940", "신한알파리츠", [173.0, 175.0, 642.0], 5630.0, 3.0)]
    by, counts = run_basis(ss, (), per={"on": False, "T": ["293940"]})
    assert ss[0].get("dyt") is not None and "dvLine" not in ss[0] and ss[0]["dy"] == 3.0


def test_old_marks_never_survive_a_run():
    ss = [stock("005930", "삼성전자", [1668.0, 1446.0, 1444.0], 100000.0, 1.7, dvPer=1, dvLine=5)]
    by, counts = run_basis(ss, ())
    assert "dvPer" not in ss[0] and "dvLine" not in ss[0] and counts["per"]["hid"] == []


def test_dvper_reaches_corp_json():
    assert "dvPer" in F.CORP_DIV_KEYS and "dvLine" not in F.CORP_DIV_KEYS


# ── 관문 ──

def with_per(files, n=2, kept=0):
    """좋은 픽스처의 배당 회사 n 곳을 파이프라인처럼 숨겨요 (dvLine 5 · divSt nd · dyt · dz · dy 없음 · dvPer 1) + 기록 divCheck.per."""
    files, _ = with_proof(files)
    kr = [s for s in files["data"]["stocks"] if s.get("cls") == "kr" and not s.get("fund")]
    pick = [s for s in kr if s.get("divSt") == "same" and s["t"] not in V.MUST and s.get("dyt") and (s.get("dps3") or [0])[0] > 0
            and "dvProof" not in s and "dvWhy" not in s][:n + kept]
    hid = pick[:n]
    for s in hid:
        s.update(dps3a=[0.0 if d == 0 else None for d in s["dps3"]], dpsF=[None] * 3, divSt="nd", dvLine=5, dvPer=1)
        for k in ("dyt", "dz", "dy"):
            s.pop(k, None)
    for s in pick[n:]:
        s.update(dvPer=1)
        s.pop("dy", None)
    for s in pick:
        for c in files["corp"]["companies"]:
            if c["t"] == s["t"]:
                for k in ("dps3a", "dpsF", "divSt", "dyt", "dz", "dy", "dvPer"):
                    if k in s:
                        c[k] = copy.deepcopy(s[k])
                    else:
                        c.pop(k, None)
    keep = {k: v for k, v in files["data"]["divCheck"].items() if isinstance(v, dict)}     # why · proof · proofSub (recount 은 수만 다시 써요)
    recount(files)
    files["data"]["divCheck"].update(keep)
    px = dt.date.fromisoformat(files["data"]["pxDate"])
    m = px.year * 12 + px.month - 1
    e1, e2 = f"{(m - 6) // 12}.{(m - 6) % 12 + 1:02d}", f"{m // 12}.{m % 12 + 1:02d}"
    T = sorted(s["t"] for s in pick)
    files["data"]["divCheck"]["per"] = {"v": 1, "on": True, "src": "dart", "calls": 1, "pages": 1, "note": None, "ready": True,
                                        "to": (px - dt.timedelta(days=1)).isoformat(), "since": (px - dt.timedelta(days=480)).isoformat(),
                                        "ends": {e1: T, e2: T}, "T": T, "hid": sorted(s["t"] for s in hid),
                                        "kept": {s["t"]: "line" for s in pick[n:]}, "dy": T}
    return files, hid, pick[n:]


@pytest.fixture
def per_pair():
    cur, prev, _ = good_pair()
    files, hid, kept = with_per(cur)
    return files, prev, hid


def test_line_five_on_recorded_stocks_passes_every_row(per_pair):
    cur, prev, hid = per_pair
    rep = check(cur, prev)
    assert not rep.failed, rep.table()
    r = rows_of(rep)
    assert r[PROOF_ROW][3] == "PASS"
    assert r[V.PER_ROW][3] == "PASS" and f"숨김 dvLine 5 {len(hid)}" in r[V.PER_ROW][1]


@pytest.mark.parametrize("change", [
    lambda d, hid: d["divCheck"]["per"]["hid"].remove(hid[0]["t"]),                 # 기록에 없는 dvLine 5
    lambda d, hid: d["divCheck"].pop("per"),                                        # 기록이 없는 날의 dvLine 5
    lambda d, hid: d["divCheck"]["per"].update(v=2),                                # 모양이 틀린 기록
    lambda d, hid: d["divCheck"]["per"].update(T=[hid[1]["t"]]),                    # hid 가 걸린 종목 밖
    lambda d, hid: d["divCheck"]["per"].update(hid="x"),
])
def test_line_five_without_a_matching_record_fails_as_before(per_pair, change):
    cur, prev, hid = per_pair
    change(cur["data"], hid)
    rep = check(cur, prev)
    assert rows_of(rep)[PROOF_ROW][3] == "FAIL", rep.table()


@pytest.mark.parametrize("change", [
    lambda d, s: s.update(dvLine=True),                                             # bool 은 줄이 아니에요
    lambda d, s: s.update(dvProof={"v": 1, "y0": "today", "yrs": [], "c": [1, 1, 1], "shr": 1}),
    lambda d, s: s.update(dyt=1.0, dz=50),                                          # 배당수익률이 보이는 종목에 줄
])
def test_the_other_line_rules_still_hold_on_line_five(per_pair, change):
    cur, prev, hid = per_pair
    change(cur["data"], hid[0])
    rep = check(cur, prev)
    assert rep.failed and rows_of(rep)[PROOF_ROW][3] == "FAIL", rep.table()


def test_before_the_first_publish_the_record_is_only_a_warning():
    cur, prev, _ = good_pair()
    cur, _ = with_proof(cur)
    rep = check(cur, prev)
    assert not rep.failed, rep.table()
    r = rows_of(rep)[V.PER_ROW]
    assert r[3] == "WARN" and "기록 없음" in r[1]


@pytest.mark.parametrize("change, says", [
    (lambda d, hid: d["divCheck"]["per"].update(src="none", T=[], hid=[], kept={}, dy=[]), "아무 종목도"),
    (lambda d, hid: d["divCheck"]["per"].update(src="prev"), "지난 발행본"),
    (lambda d, hid: d["divCheck"]["per"].update(to="2025-01-01"), "오래예요"),
    (lambda d, hid: d["divCheck"]["per"].update(ready=False), "읽히지 않았어요"),
    (lambda d, hid: d["divCheck"]["per"]["ends"].clear(), "다시 센 종목과 달라요"),
    (lambda d, hid: d["divCheck"]["per"].update(note="이 실행의 한도 80회"), "멈춤"),
    (lambda d, hid: hid[0].update(dy=3.1), "dy"),
    (lambda d, hid: hid[0].pop("dvPer"), "dvPer"),
    (lambda d, hid: d["divCheck"]["per"]["kept"].update({next(iter(d["divCheck"]["per"]["kept"])): "proof"}), "그대로 둔"),
    (lambda d, hid: d["divCheck"]["per"].update(src="what"), "모양"),
])
def test_record_problems_are_warnings_never_failures(change, says):
    cur, prev, _ = good_pair()
    files, hid, kept = with_per(cur, n=2, kept=1)
    change(files["data"], hid)
    rep = check(files, prev)
    r = rows_of(rep)[V.PER_ROW]
    assert r[3] == "WARN" and says in r[1], r
    assert not [x for x in rep.rows if x[0] == V.PER_ROW and x[3] == "FAIL"]


def test_a_crashing_check_is_a_warning():
    class Rep:
        rows = []

        def add(self, name, ok, val, want, warn=False):
            self.rows.append((name, ok, val, warn))
    rep = Rep()
    V.check_div_per(rep, {"divCheck": {"per": {"v": 1}}, "pxDate": "2026-12-22"}, [None])
    assert rep.rows and rep.rows[0][0] == V.PER_ROW and rep.rows[0][1] is True and rep.rows[0][3] is True


# ── 실제 데이터 (2026-12-23 발행본의 걸린 종목) ──

def test_on_the_real_list_sixteen_reits_hide_and_four_keep_their_lines():
    f = fx()
    fields = f["fields"]
    hid = {t for t, s in fields.items() if (s["dps3"] or [0])[0] and (s["dps3"][0] > 0) and s.get("dvLine") is None and s.get("dyt") is not None}
    assert hid == HID_16
    keep = {t: s["dvLine"] for t, s in fields.items() if s.get("dvLine") is not None}
    assert keep == {"448730": 2, "334890": 2, "432320": 2, "0030R0": 4}
    assert fields["232530"]["dps3"] == [0.0, 0.0, 0.0] and fields["232530"]["dyt"] == 0.0     # 이엠티: 그대로
    # 줄 1a 가 그대로 맞아요: 걸린 배당 종목은 모두 한 기간의 배당을 한 번만 셌어요 (한 기간 배당 ÷ 오늘 종가 = 지금 보이는 dyt)
    for t in hid:
        s = fields[t]
        assert abs(s["dps3a"][0] / s["price"] * 100 - s["dyt"]) < 0.011


def test_the_line_is_jacks_line_byte_for_byte():
    src = open(os.path.join(ROOT, "src", "copy", "v2.js"), encoding="utf-8").read()
    assert f'periodHidden: "{LINE_1A}"' in src and "chat (Jack, 2026-12-23, A 1a)" in src
    old = open(os.path.join(ROOT, "src", "data.js"), encoding="utf-8").read()
    assert f'export const OLD_DIV_PER_HIDDEN = "{LINE_1A}";' in old
    assert "periodHidden" in F.__doc__ or "dvLine 5" in F.__doc__


def test_no_nan_in_the_record():
    st, _ = F.kr_prev_per(prev_with(READY))
    rec = {**READY, **st, "hid": [], "kept": {}, "dy": []}
    json.dumps(rec, allow_nan=False)
