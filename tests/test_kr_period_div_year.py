# -*- coding: utf-8 -*-
"""짧은 회계기간 배당 회사의 1년 치 배당수익률 (Jack, 2026-12-23 A1 · A3 · A4 · A5 · A6 · 줄 1b · 1c).

#287 이 줄 1a 로 숨긴 종목 (divCheck.per.hid) 마다 Jack 의 규칙 (A3) 으로 셈해요: 배당기준일이 종가일까지 12달 (12달 앞 그날은 빼요) 안에 든
1주당 현금배당을 더해 오늘 종가로 나눠요 (fetch_data.kr_per_year_step · 배당결정 공시 원문). 그 값은 dyt · dpsY · dvYn · dvPer 2 (줄 1b), 상장한 지
12달이 안 된 회사는 dvPer 3 (줄 1c), 의심스러운 종목은 줄 1a 그대로. 관문은 'dyt = dps3a[0] ÷ 종가' 줄이 그 기록의 종목에서만 dyt = 기록의 합 ÷ 종가
를 받고 (12-07 규칙), 기록은 경고 줄 하나 (A6).

픽스처: tests/fixtures/kr_period/year_2026-12-23.json — 2026-12-24 에 읽은 거래소 공시 목록의 배당결정과 원문에서 읽은 사실 · 그날 발행본
(pxDate 2026-12-23) 의 숨긴 16종목 칸. doc_*.xml — 배당결정 원문 셋 (이리츠코크렙 · 신한서부티엔디리츠 정정 · SK리츠 분기).
"""
import collections
import copy
import datetime as dt
import json
import os
import sys
import threading

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
from test_v191b_data import check, rows_of  # noqa: E402
from test_kr_period_div import with_per, PROOF_ROW  # noqa: E402
from fixture_data import good_pair  # noqa: E402

FIXDIR = os.path.join(ROOT, "tests", "fixtures", "kr_period")
LINE_1B = "최근 1년 동안 준 배당 {n}번을 합쳐서 계산했어요."                          # Jack, 2026-12-23 (A 1b), 글자 그대로
LINE_1C = "배당을 주기 시작한 지 1년이 안 돼 1년 치를 합칠 수 없어 비워 두었어요."     # Jack, 2026-12-23 (A 1c), 글자 그대로
DYT_ROW = "국내 오늘 배당수익률 dyt = dps3a[0] ÷ 종가 · dz"
PX = dt.date(2026, 12, 23)
OK_11 = {"088260": (13.12, 2), "293940": (6.43, 2), "330590": (7.82, 2), "350520": (9.55, 2), "377190": (19.05, 2), "395400": (5.18, 4),
         "396690": (26.27, 2), "400760": (12.42, 2), "404990": (6.98, 2), "451800": (6.32, 2), "481850": (22.01, 2)}
ONE_5 = {"338100", "348950", "357120", "357250", "365550"}      # 창 안 배당이 하나뿐 (다음 기간의 결정이 아직 없어요 · 회생 중인 제이알글로벌리츠)


def fx():
    with open(os.path.join(FIXDIR, "year_2026-12-23.json"), encoding="utf-8") as f:
        return json.load(f)


def doc(rc):
    with open(os.path.join(FIXDIR, f"doc_{rc}.xml"), "rb") as f:
        return {f"{rc}.xml": f.read()}


def m(e):
    return F._per_month(e)


# ── 창 · 같은 상수 ──

def test_the_window_is_twelve_months_up_to_the_price_date():
    for px, ws in ((dt.date(2026, 12, 23), dt.date(2025, 12, 23)), (dt.date(2028, 2, 29), dt.date(2027, 2, 28)),
                   (dt.date(2026, 3, 31), dt.date(2025, 3, 31)), (dt.date(2027, 1, 2), dt.date(2026, 1, 2))):
        assert F.per_yr_ws(px) == ws and V.per_yr_ws(px) == ws


def test_gate_and_pipeline_write_the_same_constants():
    assert V.PER_YR_LEN == F.KR_PER_YR_LEN and V.DIV_TOL >= 0.01
    assert set(F.KR_PER_YR_NO) >= set(V.PER_YR_FAIL) - {"off"}
    assert {"dpsY", "dvYn", "dvPer", "dyt"} <= set(F.CORP_DIV_KEYS)
    assert "dvLine" not in F.CORP_DIV_KEYS


# ── 배당결정 원문 ──

def test_a_reit_decision_gives_its_record_date_and_per_share_dividend():
    text, err = F.issue_doc_main(doc("20260828800397"), "20260828800397")         # 이리츠코크렙 2026.06 기
    assert err is None
    f, why = F.per_yr_parse(text)
    assert why is None and f == {"r": "2026-06-30", "d": 173.0, "tot": 11006349578.0, "y": 5.0}
    text, _ = F.issue_doc_main(doc("20260204800925"), "20260204800925")           # SK리츠 분기 배당
    f, _ = F.per_yr_parse(text)
    assert f == {"r": "2025-12-31", "d": 66.0, "tot": 19797222720.0, "y": 1.16}


def test_a_corrected_decision_reads_the_form_after_the_correction_table():
    text, _ = F.issue_doc_main(doc("20260921800634"), "20260921800634")           # 신한서부티엔디리츠: 정정 (주식 수가 늘어 주당 배당 변경)
    assert "정정사유" in F._kr_sdiv_plain(text) and "주당 배당금 변경" in F._kr_sdiv_plain(text)     # 정정 표가 먼저, 고친 양식 전체가 뒤에
    f, why = F.per_yr_parse(text)
    assert why is None and f["r"] == "2026-09-14" and f["d"] == 135.0 and f["tot"] == 8291425275.0


@pytest.mark.parametrize("text, says", [
    ("현금ㆍ현물배당 결정 1. 배당구분 결산배당 2. 배당종류 현금배당 3. 1주당 배당금(원) 보통주식 500 4. 배당기준일 2025-12-31", "양식이 아니에요"),
    ("부동산투자회사 금전배당 결정 1. 배당금총액(원) 100 2. 1주당 배당금(원) 보통주식 - 종류주식 - 4. 배당기준일 2026-06-30", "1주당 배당금"),
    ("부동산투자회사 금전배당 결정 1. 배당금총액(원) 100 2. 1주당 배당금(원) 보통주식 0 종류주식 - 4. 배당기준일 2026-06-30", "0 이에요"),
    ("부동산투자회사 금전배당 결정 1. 배당금총액(원) 100 2. 1주당 배당금(원) 보통주식 10 4. 배당기준일 2026-13-40", "배당기준일"),
    ("부동산투자회사 금전배당 결정 1. 배당금총액(원) 100 2. 1주당 배당금(원) 보통주식 10 8. 기타 투자판단과 관련한 중요사항 배당기준일 2026-06-30",
     "배당기준일"),                                                                # 기타 칸의 날짜는 읽지 않아요
])
def test_anything_else_is_unreadable_never_a_guess(text, says):
    f, why = F.per_yr_parse(text)
    assert f is None and says in why


def test_decision_names():
    assert F.per_yr_name("[기재정정]부동산투자회사금전배당결정") == "부동산투자회사금전배당결정"
    assert F.per_yr_name("현금ㆍ현물배당결정") == "현금ㆍ현물배당결정"
    for nm in ("주주명부폐쇄기간또는기준일설정", "[기재정정]배당기준일결정", "유상증자결정", None):
        assert F.per_yr_name(nm) is None


# ── 규칙 (순수 함수) ──

def dec(rc, at, r, d, tot=None, y=None):
    return {"rc": rc, "at": at, "f": {"r": r, "d": d, "tot": tot, "y": y}, "why": None}


SEMI = [m("2025.06"), m("2025.12"), m("2026.06")]
DECS = [dec("20250901000001", "2025-09-01", "2025-06-30", 170.0), dec("20260227000001", "2026-02-27", "2025-12-31", 176.0),
        dec("20260828000001", "2026-08-28", "2026-06-30", 173.0)]


def rule(ends=SEMI, decs=DECS, price=2660.0, shr=None, s0="2023-01-02", ev=frozenset(), px=PX):
    return F.per_yr_rule(ends, copy.deepcopy(decs), px, price, shr, s0, None if ev is None else set(ev))


def test_two_half_year_dividends_in_the_window_make_the_year():
    kind, out = rule()
    assert kind == "ok" and out["n"] == 2 and out["s"] == 349.0 and out["y"] == round(349 / 2660 * 100, 2) and out["L"] == 6
    assert [r[0] for r in out["d"]] == ["2025-12-31", "2026-06-30"]                   # 2025-06-30 은 창 밖


def test_the_window_edges():
    ends = [m("2025.05"), m("2025.11"), m("2026.05")]                                 # 5월 · 11월 결산 (기준일이 기간 끝 뒤)
    d = [dec("20260115000001", "2026-01-15", "2025-12-24", 120.0), dec("20260701000001", "2026-07-01", "2026-05-31", 130.0)]
    kind, out = rule(ends=ends, decs=d, price=4000.0)
    assert kind == "ok" and out["s"] == 250.0                                         # 창의 첫날 (12달 앞 다음 날) 은 들어가요
    d[0]["f"]["r"] = "2025-12-23"                                                       # 창의 시작 그날은 빼요
    assert rule(ends=ends, decs=d, price=4000.0)[1][0] == "count"
    d = [dec("20260701000001", "2026-07-01", "2026-05-31", 130.0), dec("20261220000001", "2026-12-20", "2026-12-23", 120.0)]
    kind, out = rule(ends=ends, decs=d, price=4000.0)
    assert kind == "ok" and out["d"][-1][0] == "2026-12-23"                             # 종가일 그날은 들어가요 (기간 2026.11 · 보고서 마감 전)
    d[1]["f"]["r"] = "2026-12-24"
    assert rule(ends=ends, decs=d, price=4000.0)[1][0] == "count"                       # 종가일 뒤는 아직이에요


def test_one_dividend_in_the_window_stays_on_line_1a():
    kind, out = rule(decs=DECS[:2])
    assert kind == "no" and out[0] == "count" and "1 / 2" in out[1]


def test_quarterly_payers_need_four():
    ends = [m(e) for e in ("2025.06", "2025.09", "2025.12", "2026.03", "2026.06", "2026.09")]
    d = [dec(f"2026{i:02d}01000001", f"2026-{i:02d}-01", r, 68.0) for i, r in ((2, "2025-12-31"), (5, "2026-03-31"), (8, "2026-06-30"), (11, "2026-09-30"))]
    kind, out = rule(ends=ends, decs=d, price=5290.0)
    assert kind == "ok" and out["n"] == 4 and out["L"] == 3
    assert rule(ends=ends, decs=d[1:], price=5290.0)[1][0] == "count"


def test_a_changed_fiscal_calendar_is_not_a_year():
    kind, out = rule(ends=[m("2025.09"), m("2025.12"), m("2026.06")])                 # 결산월을 바꾼 회사 (아시아종묘 · 이엠티 꼴)
    assert kind == "no" and out[0] == "len"
    assert rule(ends=[m("2026.06")])[1][0] == "len"


def test_a_missing_report_past_its_deadline_is_a_gap():
    kind, out = rule(ends=[m("2025.06"), m("2025.12")], decs=DECS, px=dt.date(2026, 12, 23))
    assert kind == "no" and out[0] == "gap" and "2026.06" in out[1]
    # 마감 (기간 끝 뒤 90일) 전이면 아직 빠진 것이 아니에요: 그 기간의 배당도 셀 수 있어요
    kind, out = rule(ends=[m("2025.06"), m("2025.12")], decs=DECS, px=dt.date(2026, 8, 15))
    assert kind == "ok" and [r[0] for r in out["d"]] == ["2025-12-31", "2026-06-30"]


def test_the_first_period_needs_its_own_length_known():
    kind, out = rule(ends=[m("2025.12"), m("2026.06")])
    assert kind == "no" and out[0] == "first"


def test_two_dividends_for_one_period_are_not_a_year():
    d = [DECS[1], dec("20260301000001", "2026-03-01", "2026-01-15", 50.0)]
    kind, out = rule(decs=d)
    assert kind == "no" and out[0] == "map"


def test_a_share_count_change_inside_the_window_stays_on_line_1a():
    assert rule(ev={"2026-03-02"})[1][0] == "share"
    assert rule(ev={"2025-12-22"})[0] == "ok"                                             # 창 앞의 사건은 괜찮아요
    assert rule(ev=None)[1][0] == "share"                                                 # 사건 목록이 없으면 확인하지 못해요


def test_a_per_share_figure_that_is_not_per_share_stays_on_line_1a():
    d = copy.deepcopy(DECS)
    d[1]["f"]["tot"] = 176.0 * 63_000_000
    assert rule(decs=d, shr=63_341_590)[0] == "ok"
    d[2]["f"]["tot"] = 173.0 * 20_000_000                                                  # 총액 ÷ 1주당 = 상장 주식의 1/3
    assert rule(decs=d, shr=63_341_590)[1][0] == "tot"


def test_no_price_or_over_thirty_percent_shows_nothing():
    assert rule(price=None)[1][0] == "price"
    assert rule(price=1000.0)[1][0] == "max"


def test_an_unreadable_decision_near_the_window_stays_on_line_1a():
    d = copy.deepcopy(DECS)
    d[2] = {"rc": "20260828000001", "at": "2026-08-28", "f": None, "why": ("nf", "보통주 1주당 배당금을 읽지 못했어요")}
    assert rule(decs=d)[1][0] == "read"
    d[2]["why"] = ("fail", "원문 조회 실패")
    assert rule(decs=d)[1][0] == "doc"
    d = copy.deepcopy(DECS) + [{"rc": "20240301000001", "at": "2024-03-01", "f": None, "why": ("nf", "양식이 아니에요")}]
    assert rule(decs=d)[0] == "ok"                                                         # 창보다 한참 앞의 결정은 상관없어요


def test_listed_inside_the_window_with_no_earlier_dividend_is_line_1c():
    kind, out = rule(decs=DECS[2:], s0="2026-02-10", ends=[m("2026.06")])
    assert kind == "short" and out["s0"] == "2026-02-10" and [r[0] for r in out["d"]] == ["2026-06-30"]
    assert rule(decs=DECS, s0="2026-02-10")[0] != "short"                                  # 창 앞 배당이 있으면 1c 가 아니에요
    assert rule(decs=DECS[:2], s0="2023-01-02")[1][0] == "count"                           # 오래 상장한 회사는 1c 가 아니에요 (1a)


# ── 실제 사실 (2026-12-23 발행본 · 12-24 에 읽은 배당결정) ──

def real_rule(t, s):
    decs = [{"rc": x["rc"], "at": x["at"], "f": x["f"], "why": None if x["f"] else ("nf", "읽지 못함")} for x in s["decs"]]
    return F.per_yr_rule([m(e) for e in s["ends"]], decs, PX, s["price"], s["shr"], "2020-01-02", set())


def test_on_the_real_filings_eleven_reits_get_a_year_and_five_stay_on_line_1a():
    f = fx()
    assert f["pxDate"] == PX.isoformat() and len(f["stocks"]) == 16
    got = {t: real_rule(t, s) for t, s in f["stocks"].items()}
    ok = {t: (v["y"], v["n"]) for t, (k, v) in got.items() if k == "ok"}
    assert ok == OK_11
    assert {t for t, (k, v) in got.items() if k == "no" and v[0] == "count"} == ONE_5
    # 신한글로벌액티브리츠 · 미래에셋글로벌리츠: 17.12% · 20.06% 는 주식 수 문제가 아니에요 — 한 기간 배당 (127 · 142원) ÷ 반 넘게 떨어진 오늘
    # 종가였고, 총액 ÷ 1주당 배당은 상장 주식 수와 맞아요. 1년 치는 그 두 기간의 합 ÷ 오늘 종가
    for t, n0 in (("481850", 127.0), ("396690", 142.0)):
        s = f["stocks"][t]
        assert s["dps3"][0] == n0
        for r in got[t][1]["d"]:
            x = next(d for d in s["decs"] if d["rc"] == r[2])["f"]
            assert 0.99 <= x["tot"] / x["d"] / s["shr"] <= 1.02
    # 줄 1b 의 {n} 은 늘 2 이상 · 더한 배당은 모두 창 안
    for t, (k, v) in got.items():
        if k == "ok":
            assert v["n"] >= 2 and all("2025-12-23" < r[0] <= "2026-12-23" for r in v["d"])


# ── 단계 (가짜 DART) ──

class Client:
    """list.json · document.xml 만 받는 가짜 DART (보관본 entries · no_call)."""

    def __init__(self, lists, docs, today=dt.date(2026, 12, 24)):
        self.lists, self.docs, self.today = lists, docs, today
        self.entries, self.lock, self.status = {}, threading.Lock(), collections.Counter()
        self.meta = {"corpMap": {t: f"C{t}" for t in lists}}
        self.no_call = self.down = self.fatal = None
        self.calls = []

    def get(self, endpoint, params, timeout=25):
        assert endpoint == "list.json" and params["pblntf_ty"] == "I" and params["last_reprt_at"] == "Y"
        self.calls.append(("list", params["corp_code"]))
        self.status["000"] += 1
        rows = self.lists[params["corp_code"][1:]]
        return {"status": "000", "total_page": 1, "list": rows} if rows else {"status": "013"}

    def get_zip(self, endpoint, params, timeout=40):
        self.calls.append(("doc", params["rcept_no"]))
        self.status["000"] += 1
        return self.docs.get(params["rcept_no"])


def form(rc, r, d, tot):
    body = (f"부동산투자회사 금전배당 결정 1. 배당금총액(원) {tot:,} 2. 1주당 배당금(원) 보통주식 {d} 종류주식 - 3. 시가배당률(%) 보통주식 3.0 "
            f"4. 배당기준일 {r} 5. 배당금지급 예정일 정기주주총회일로부터 1개월 이내 8. 기타 투자판단과 관련한 중요사항 -")
    return {f"{rc}.xml": f"<html><body><p>{body}</p></body></html>".encode("utf-8")}


def item(rc, nm="부동산투자회사금전배당결정"):
    return {"rcept_no": rc, "rcept_dt": rc[:8], "report_nm": nm}


def kr_world(hid=("293940", "338100")):
    kr = [{"t": "293940", "nk": "신한알파리츠", "cls": "kr", "price": 5690.0, "shr": 1_000_000, "dps3": [184.0, 182.0, 175.0], "dps": 184.0,
           "dps3a": [None] * 3, "dpsF": [None] * 3, "divSt": "nd", "dvLine": 5, "dvPer": 1},
          {"t": "338100", "nk": "NH프라임리츠", "cls": "kr", "price": 4000.0, "shr": 1_000_000, "dps3": [837.0, 100.0, 100.0], "dps": 837.0,
           "dps3a": [None] * 3, "dpsF": [None] * 3, "divSt": "nd", "dvLine": 5, "dvPer": 1},
          {"t": "005930", "nk": "삼성전자", "cls": "kr", "price": 100000.0, "dyt": 1.67}]
    counts = {"dyt": 1, "per": {"v": 1, "hid": list(hid), "T": list(hid),
                                "ends": {"2025.09": ["293940"], "2026.03": ["293940"], "2026.09": ["293940"], "2025.11": ["338100"], "2026.05": ["338100"]}}}
    lists = {"293940": [item("20260424000001"), item("20261026000001"), item("20250601000001", "[기재정정]부동산투자회사금전배당결정"),
                        item("20260601000009", "주주명부폐쇄기간또는기준일설정")],
             "338100": [item("20260701000001")]}
    docs = {rc: form(rc, *a) for rc, a in (("20260424000001", ("2026-06-12", 182, 182_000_000)), ("20261026000001", ("2026-12-14", 184, 184_000_000)),
                                           ("20250601000001", ("2025-06-12", 175, 175_000_000)), ("20260701000001", ("2026-05-31", 837, 837_000_000)))}
    sp = {"splits": [], "splitsKr": {"rows": [], "hold": []}}
    return kr, counts, lists, docs, sp


def test_the_step_writes_the_year_on_every_stock_it_can_and_logs_the_rest(capsys):
    kr, counts, lists, docs, sp = kr_world()
    c = Client(lists, docs)
    rec = F.kr_per_year_step(kr, c, counts, sp, {}, PX, dt.date(2026, 12, 24))
    a, b = kr[0], kr[1]
    assert a["dyt"] == round(366 / 5690 * 100, 2) and a["dpsY"] == 366.0 and a["dvYn"] == 2 and a["dvPer"] == 2 and "dvLine" not in a
    assert b.get("dyt") is None and b["dvLine"] == 5 and b["dvPer"] == 1 and "dpsY" not in b                  # 하나뿐 → 줄 1a 그대로
    assert counts["dyt"] == 2 and counts["per"]["yr"] is rec
    assert set(rec["ok"]) == {"293940"} and rec["no"] == {"338100": ["count", "1 / 2 (기준일 2026-05-31)"]} and rec["src"] == "dart"
    assert ("doc", "20260601000009") not in c.calls                                                           # 기준일 설정은 배당결정이 아니에요
    assert rec["calls"] == len(c.calls) and rec["lists"] == 2 and rec["docs"] == 4
    out = capsys.readouterr().out
    assert "짧은 회계기간 1년 치 배당수익률" in out and "줄 1a 그대로 1" in out and "338100 NH프라임리츠" in out
    r, probs = V.per_yr_rec({"per": counts["per"]}, PX)
    assert not probs, probs
    json.dumps(rec, allow_nan=False)
    # 같은 날 다시 도는 실행 (DART 를 부르지 않아요): 보관본 그대로 같은 결과
    kr2, counts2, *_ = kr_world()
    c.no_call, c.calls = "같은 기준일", []
    rec2 = F.kr_per_year_step(kr2, c, counts2, sp, {}, PX, dt.date(2026, 12, 24))
    assert not c.calls and rec2["ok"] == rec["ok"] and rec2["src"] == "cache" and kr2[0]["dyt"] == a["dyt"]


def test_without_a_cache_a_no_call_run_keeps_line_1a_loudly(capsys):
    kr, counts, lists, docs, sp = kr_world()
    c = Client(lists, docs)
    c.no_call = "같은 기준일"
    rec = F.kr_per_year_step(kr, c, counts, sp, {}, PX, dt.date(2026, 12, 24))
    assert not c.calls and rec["ok"] == {} and set(rec["no"]) == {"293940", "338100"} and rec["no"]["293940"][0] == "list"
    assert kr[0].get("dyt") is None and kr[0]["dvLine"] == 5 and counts["dyt"] == 1
    assert "!! 짧은 회계기간 1년 치" in capsys.readouterr().out


def test_a_dart_off_run_and_a_switched_off_step_change_nothing():
    kr, counts, lists, docs, sp = kr_world()
    rec = F.kr_per_year_step(kr, None, counts, sp, {}, PX, dt.date(2026, 12, 24))
    assert rec["src"] == "none" and rec["ok"] == {} and kr[0]["dvLine"] == 5
    kr, counts, lists, docs, sp = kr_world()
    F.KR_PER_YR_ON, was = False, F.KR_PER_YR_ON
    try:
        rec = F.kr_per_year_step(kr, Client(lists, docs), counts, sp, {}, PX, dt.date(2026, 12, 24))
    finally:
        F.KR_PER_YR_ON = was
    assert rec["src"] == "off" and set(rec["no"]) == {"293940", "338100"} and kr[0]["dvLine"] == 5


def test_a_listed_this_year_stock_gets_line_1c():
    kr, counts, lists, docs, sp = kr_world(hid=("293940",))
    lists["293940"] = [item("20261026000001")]
    rec = F.kr_per_year_step(kr, Client(lists, docs), counts, sp, {"293940": {"s": "2026-03-02"}}, PX, dt.date(2026, 12, 24))
    assert set(rec["short"]) == {"293940"} and kr[0]["dvPer"] == 3 and kr[0]["dvLine"] == 5 and kr[0].get("dyt") is None


def test_a_share_event_list_reaches_the_rule():
    kr, counts, lists, docs, sp = kr_world(hid=("293940",))
    sp["splitsKr"]["hold"] = [["293940", "2026-08-01", "manual"]]
    rec = F.kr_per_year_step(kr, Client(lists, docs), counts, sp, {}, PX, dt.date(2026, 12, 24))
    assert rec["no"]["293940"][0] == "share" and kr[0]["dvLine"] == 5
    kr, counts, lists, docs, sp = kr_world(hid=("293940",))
    kr[0]["spNo"] = "2026-07-01"                                                  # 공시로 확인하지 못한 분할
    assert F.kr_per_year_step(kr, Client(lists, docs), counts, sp, {}, PX, dt.date(2026, 12, 24))["no"]["293940"][0] == "share"
    kr, counts, lists, docs, sp = kr_world(hid=("293940",))
    rec = F.kr_per_year_step(kr, Client(lists, docs), counts, {"splits": []}, {}, PX, dt.date(2026, 12, 24))
    assert rec["no"]["293940"][0] == "share"                                      # splitsKr 이 없으면 확인하지 못해요


def test_the_caps_stop_reading_and_keep_line_1a():
    kr, counts, lists, docs, sp = kr_world()
    F.KR_PER_YR_DOC_MAX, was = 1, F.KR_PER_YR_DOC_MAX
    try:
        rec = F.kr_per_year_step(kr, Client(lists, docs), counts, sp, {}, PX, dt.date(2026, 12, 24))
    finally:
        F.KR_PER_YR_DOC_MAX = was
    assert rec["ok"] == {} and rec["no"]["293940"][0] == "doc" and kr[0]["dvLine"] == 5


def test_a_broken_step_changes_no_stock():
    kr, counts, lists, docs, sp = kr_world()
    before = copy.deepcopy(kr)

    class Boom(Client):
        def get_zip(self, endpoint, params, timeout=40):
            raise RuntimeError("x")
    with pytest.raises(RuntimeError):
        F.kr_per_year_step(kr, Boom(lists, docs), counts, sp, {}, PX, dt.date(2026, 12, 24))
    assert kr == before
    rec = F.kr_per_year_fail(counts, RuntimeError("x"))
    assert rec["src"] == "err" and set(rec["no"]) == {"293940", "338100"}


def test_apply_div_basis_clears_last_runs_year_fields():
    s = {"t": "293940", "nk": "x", "cls": "kr", "price": 5000.0, "dps3": [100.0, 100.0, 100.0], "dps": 100.0, "shr": 1, "dpsY": 200.0, "dvYn": 2,
         "dvPer": 2}
    F.apply_div_basis([s], {"293940": {"cs3": [1.0] * 3}}, {}, why=None, per=None)
    assert "dpsY" not in s and "dvYn" not in s and "dvPer" not in s


# ── 관문 ──

def with_year(files, n_ok=1, n_short=0):
    """with_per (숨긴 종목) 위에 파이프라인처럼 1년 치를 적어요: 앞의 n_ok 종목 줄 1b · 그다음 n_short 종목 줄 1c · 기록 divCheck.per.yr."""
    files, hid, kept = with_per(files, n=max(2, n_ok + n_short + 1))
    d = files["data"]
    px = dt.date.fromisoformat(d["pxDate"])
    ws = V.per_yr_ws(px)
    per = d["divCheck"]["per"]
    yr = {"v": 1, "on": True, "src": "dart", "ws": ws.isoformat(), "lists": 3, "docs": 3, "calls": 6, "note": None, "ok": {}, "short": {}, "no": {}}
    r1, r2 = (px - dt.timedelta(days=200)).isoformat(), (px - dt.timedelta(days=20)).isoformat()
    for i, s in enumerate(hid):
        if i < n_ok:
            a, b = 120.0, 130.0
            y = round((a + b) / s["price"] * 100, 2)
            s.update(dyt=y, dz=50, dpsY=a + b, dvYn=2, dvPer=2)
            s.pop("dvLine", None)
            yr["ok"][s["t"]] = {"n": 2, "s": a + b, "y": y, "L": 6, "d": [[r1, a, "20260101000001", None], [r2, b, "20260601000001", 3.1]]}
        elif i < n_ok + n_short:
            s.update(dvPer=3)
            yr["short"][s["t"]] = {"s0": (px - dt.timedelta(days=100)).isoformat(), "d": [[r2, 130.0, "20260601000002", None]]}
        else:
            yr["no"][s["t"]] = ["count", "1 / 2"]
    per["yr"] = yr
    d["divCheck"]["dyt"] = sum(1 for s in d["stocks"] if s.get("cls") == "kr" and V.num(s.get("dyt")) is not None)
    for s in hid:
        for c in files["corp"]["companies"]:
            if c["t"] == s["t"]:
                for k in ("dyt", "dz", "dvPer", "dpsY", "dvYn"):
                    if k in s:
                        c[k] = copy.deepcopy(s[k])
                    else:
                        c.pop(k, None)
    return files, hid


@pytest.fixture
def year_pair():
    cur, prev, _ = good_pair()
    files, hid = with_year(cur, n_ok=1, n_short=1)
    return files, prev, hid


def test_a_year_on_recorded_stocks_passes_every_row(year_pair):
    cur, prev, hid = year_pair
    rep = check(cur, prev)
    assert not rep.failed, rep.table()
    r = rows_of(rep)
    assert r[DYT_ROW][3] == "PASS" and r[PROOF_ROW][3] == "PASS"
    assert r[V.PER_ROW][3] == "PASS", r[V.PER_ROW]
    assert r[V.PER_YR_ROW][3] == "PASS" and "1년 치 1" in r[V.PER_YR_ROW][1] and "1년이 안 됨 1" in r[V.PER_YR_ROW][1], r[V.PER_YR_ROW]


@pytest.mark.parametrize("change", [
    lambda d, hid: hid[0].update(dyt=round(hid[0]["dyt"] + 0.5, 2)),                       # 기록과 다른 수익률
    lambda d, hid: d["divCheck"]["per"].pop("yr"),                                           # 기록이 없는 날의 1년 치
    lambda d, hid: d["divCheck"]["per"]["yr"].update(v=2),                                   # 모양이 틀린 기록
    lambda d, hid: d["divCheck"]["per"]["yr"]["ok"][hid[0]["t"]].update(s=999.0),            # 합이 d 와 달라요
    lambda d, hid: d["divCheck"]["per"]["yr"]["ok"][hid[0]["t"]]["d"][0].__setitem__(0, "2020-01-01"),   # 창 밖 기준일
    lambda d, hid: d["divCheck"]["per"]["yr"]["ok"][hid[0]["t"]].update(n=1, L=12),          # 한 번 (12달 기간) 은 1년 치가 아니에요
    lambda d, hid: d["divCheck"]["per"]["hid"].remove(hid[0]["t"]),                          # 숨김 기록 밖
    lambda d, hid: hid[0].update(dvYn=3),
    lambda d, hid: hid[0].update(dpsY=251.0),
    lambda d, hid: hid[0].update(dvPer=1),
    lambda d, hid: hid[0].update(dvLine=5),
])
def test_a_year_dyt_without_a_matching_record_fails_as_before(year_pair, change):
    cur, prev, hid = year_pair
    change(cur["data"], hid)
    rep = check(cur, prev)
    assert rep.failed and (rows_of(rep)[DYT_ROW][3] == "FAIL" or rows_of(rep)[PROOF_ROW][3] == "FAIL"), rep.table()


@pytest.mark.parametrize("change, says", [
    (lambda d, hid: d["divCheck"]["per"]["yr"].update(src="cache", note="DART 를 부르지 않는 실행 (보관본만)"), "보관본만"),
    (lambda d, hid: d["divCheck"]["per"]["yr"]["no"].update({hid[2]["t"]: ["list", "목록 조회 실패"]}), "읽지 못해"),
    (lambda d, hid: d["divCheck"]["per"]["yr"]["no"].pop(hid[2]["t"]), "숨긴 종목과 기록이 달라요"),
    (lambda d, hid: hid[1].update(dvPer=1), "1년이 안 됨"),
    (lambda d, hid: d["divCheck"]["per"]["yr"]["ok"][hid[0]["t"]].update(L=3, n=4, d=[[x[0], x[1], f"2026010100000{i}", None]
                                                                                        for i, x in enumerate(
        [["2026-01-10", 60.0], ["2026-04-10", 60.0], ["2026-07-10", 65.0], ["2026-10-10", 65.0]])]), "기간 달수가 회계기간 끝의 간격과 달라요"),
    (lambda d, hid: d["divCheck"]["per"]["yr"].update(ok=[]), "모양"),
])
def test_year_record_problems_are_warnings_never_failures_of_its_row(change, says):
    cur, prev, _ = good_pair()
    files, hid = with_year(cur, n_ok=1, n_short=1)
    change(files["data"], hid)
    rep = check(files, prev)
    r = rows_of(rep)[V.PER_YR_ROW]
    assert r[3] == "WARN" and says in r[1], r
    assert not [x for x in rep.rows if x[0] == V.PER_YR_ROW and x[3] == "FAIL"]


def test_no_year_record_yet_is_only_a_warning_and_line_1a_still_passes():
    cur, prev, _ = good_pair()
    files, hid, kept = with_per(cur)
    rep = check(files, prev)
    assert not rep.failed, rep.table()
    r = rows_of(rep)
    assert r[V.PER_YR_ROW][3] == "WARN" and "기록 없음" in r[V.PER_YR_ROW][1]
    assert r[V.PER_ROW][3] == "PASS"


def test_a_crashing_year_check_is_a_warning():
    class Rep:
        rows = []

        def add(self, name, ok, val, want, warn=False):
            self.rows.append((name, ok, val, warn))
    rep = Rep()
    V.check_div_per_year(rep, {"divCheck": {"per": {"v": 1, "src": "dart", "T": [], "hid": [], "dy": [], "kept": {}, "ends": {}, "yr": 5}},
                               "pxDate": "2026-12-22"}, [None])
    assert rep.rows and rep.rows[0][0] == V.PER_YR_ROW and rep.rows[0][1] is True and rep.rows[0][3] is True


# ── 글자 ──

def test_the_lines_are_jacks_lines_byte_for_byte():
    src = open(os.path.join(ROOT, "src", "copy", "v2.js"), encoding="utf-8").read()
    assert f'periodYear: "{LINE_1B}"' in src and "chat (Jack, 2026-12-23, A 1b)" in src
    assert f'periodShort: "{LINE_1C}"' in src and "chat (Jack, 2026-12-23, A 1c)" in src
    old = open(os.path.join(ROOT, "src", "data.js"), encoding="utf-8").read()
    assert f'export const OLD_DIV_PER_YEAR = "{LINE_1B}";' in old and f'export const OLD_DIV_PER_SHORT = "{LINE_1C}";' in old
    table = open(os.path.join(ROOT, "docs", "tasks", "v18.3-approved-in-chat.md"), encoding="utf-8").read()
    assert f"| `co.div.periodYear` | {LINE_1B} |" in table and f"| `co.div.periodShort` | {LINE_1C} |" in table
