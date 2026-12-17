# -*- coding: utf-8 -*-
"""야후 상세 정보(info)가 거의 빈 미국 회사 채우기 (2026-12-17 · Fiserv FISV) — fetch_data.py. (네트워크 없음)

- 업종: data/industry_overrides.csv 의 FISV → it_service (미국 티커에도 고정표가 먼저예요)
- 재무제표 통화: 야후가 주지 않은 S&P 500 회사는 외국 회사 판별과 같은 S&P 500 규칙(us_sp500_home)으로 달러 (us_sp500_usd) — 통화를 모르는
  회사(usFcurUnknown)가 아니고 크기 단계가 받아요 (_usCur). 목록을 믿을 수 없는 날 · 지난 발행본을 읽지 못한 날 · 손으로 정한 외국 회사 · ETF ·
  지난 발행본에서 달러 아닌 재무제표(fcur)이던 회사는 아니에요 (#271 리뷰 B1: 관문의 '어제 통화가 있던 종목' 실패를 그대로)
- 매출 증가율 g3: 야후 revenueGrowth 가 없고 야후 상세 정보에 재무제표가 아예 없을 때만 (financialCurrency 없음), 크기 보관본의 같은 분기 줄로
  야후의 정의 그대로 (최근 분기 ÷ 1년 전 같은 분기 − 1 · us_g3_quarters). 1년 전 분기가 없거나 약 12개월 전이 아니거나 최근 보고 분기라고
  확인되지 않거나 두 분기 매출 중 하나가 0 이하면 (#271 리뷰 S1) 빈 칸
- 배당수익률 0: 야후 dividendYield 가 없고 g3 와 같은 빈 껍데기일 때만 (#271 리뷰 N3), Jack 2026-11-13 규칙(us_no_dividend_12m) + 가격
  다운로드의 지난 365일 배당 없음(us_div_none)
- 모두 로그에 수와 이름 · 까닭 (CLAUDE.md: No silent failure)
"""
import datetime as dt
import json
import os
import sys
import types

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import fetch_data as F  # noqa: E402

TODAY = dt.date(2026, 12, 17)
PX = dt.date(2026, 12, 16)          # 미국 기준일
QS = ["2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30"]


def epoch(d):
    return int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())


def table(rows):
    """야후 분기 표 모양 (줄 = 항목, 칸 = 분기 말)."""
    cols = sorted({c for v in rows.values() for c in v})
    return pd.DataFrame({pd.Timestamp(c): {r: v.get(c, np.nan) for r, v in rows.items()} for c in cols})


# FISV 2026-12-17: 야후 분기 표에 TotalRevenue 줄이 없고 OperatingRevenue (SEC 10-Q 매출과 같아요 · 5,196M ÷ 5,263M)
FISV_REV = {"2025-09-30": 5263e6, "2025-12-31": 5285e6, "2026-03-31": 4912e6, "2026-06-30": 5093e6, "2026-09-30": 5196e6}
FISV_EQ = {"2025-09-30": 25.6e9, "2025-12-31": 25.1e9, "2026-03-31": 24.9e9, "2026-06-30": 24.7e9, "2026-09-30": 24.5e9}
# FISV 의 야후 상세 정보 (2026-12-17 · 거의 빈 껍데기)
FISV_INFO = {"shortName": "Fiserv, Inc.", "longName": "Fiserv, Inc.", "quoteType": "EQUITY", "currency": "USD", "marketCap": 2.53e10,
             "priceToBook": 1.19, "averageVolume": 9.1e6, "trailingAnnualDividendRate": 0.0,
             "earningsTimestampStart": epoch(dt.date(2027, 2, 10)), "isEarningsDateEstimate": True}


def fisv_entry(**kw):
    e = {"at": "2026-12-16", "qrev": ["2026-09-30", 5196000000], "qrevY": ["2025-09-30", 5263000000], "qeq": ["2026-09-30", 24500000000],
         "rs": {"qrev": "OperatingRevenue"}, "seen": True, "alt": True}
    e.update(kw)
    return e


def logs(monkeypatch):
    lines = []
    monkeypatch.setattr(F, "log", lines.append)
    return lines


# ── 1. 크기 보관본: 1년 전 같은 분기 (qrevY) ─────────────────────────────
def test_pick_prev_takes_the_same_quarter_a_year_earlier():
    df = table({"OperatingRevenue": FISV_REV})
    assert F.us_size_pick_prev(df, "OperatingRevenue", "2026-09-30") == ["2025-09-30", 5263000000]
    # 52 · 53주 회계연도 (364일 · 371일 앞) 도 같은 분기예요
    df2 = table({"TotalRevenue": {"2025-11-02": 100.0, "2026-02-01": 90.0, "2026-11-01": 120.0}})
    assert F.us_size_pick_prev(df2, "TotalRevenue", "2026-11-01") == ["2025-11-02", 100]
    df3 = table({"TotalRevenue": {"2025-10-26": 100.0, "2026-11-01": 120.0}})
    assert F.us_size_pick_prev(df3, "TotalRevenue", "2026-11-01") == ["2025-10-26", 100]


@pytest.mark.parametrize("rows, row, d0", [
    ({"OperatingRevenue": {c: FISV_REV[c] for c in QS[2:]}}, "OperatingRevenue", "2026-09-30"),   # 1년 전 칸 없음 (3분기만)
    ({"OperatingRevenue": {**FISV_REV, "2025-09-30": np.nan}}, "OperatingRevenue", "2026-09-30"),  # 1년 전 칸이 빈 값
    ({"OperatingRevenue": {**FISV_REV, "2025-09-30": np.inf}}, "OperatingRevenue", "2026-09-30"),  # 무한대
    ({"OperatingRevenue": FISV_REV}, "TotalRevenue", "2026-09-30"),                                 # 그 줄이 없음
    ({"OperatingRevenue": FISV_REV}, "OperatingRevenue", "언젠가"),                                  # 날짜를 읽지 못함
    ({"OperatingRevenue": {"2025-06-30": 1.0, "2026-09-30": 2.0}}, "OperatingRevenue", "2026-09-30"),   # 15개월 전 (범위 밖)
    ({"OperatingRevenue": {"2025-12-31": 1.0, "2026-09-30": 2.0}}, "OperatingRevenue", "2026-09-30"),   # 9개월 전 (범위 밖)
])
def test_pick_prev_leaves_blank_without_a_year_earlier_quarter(rows, row, d0):
    assert F.us_size_pick_prev(table(rows), row, d0) is None
    assert F.us_size_pick_prev(None, row, d0) is None and F.us_size_pick_prev(pd.DataFrame(), row, d0) is None


def test_size_entry_keeps_the_year_earlier_quarter_from_the_same_row():
    got = table({"OperatingRevenue": FISV_REV, "CommonStockEquity": FISV_EQ})
    e = F.us_size_entry(got, None, TODAY)
    assert e["qrev"] == ["2026-09-30", 5196000000] and e["rs"] == {"qrev": "OperatingRevenue"}
    assert e["qrevY"] == ["2025-09-30", 5263000000]
    json.dumps(e, allow_nan=False)
    # 최근 분기를 TotalRevenue 줄에서 골랐으면 1년 전도 그 줄에서만 (다른 줄의 값과 섞지 않아요)
    got2 = table({"TotalRevenue": {"2026-06-30": 5.0e9, "2026-09-30": 5.2e9}, "OperatingRevenue": FISV_REV, "CommonStockEquity": FISV_EQ})
    e2 = F.us_size_entry(got2, None, TODAY)
    assert e2["qrev"] == ["2026-09-30", 5200000000] and "rs" not in e2 and "qrevY" not in e2
    # 3분기만 온 표 (예전 시험 모양): qrevY 칸 없음 — 예전 항목 모양 그대로
    got3 = table({"TotalRevenue": {c: FISV_REV[c] for c in QS[2:]}, "CommonStockEquity": FISV_EQ})
    assert "qrevY" not in F.us_size_entry(got3, None, TODAY)


def test_size_entry_keeps_the_old_year_earlier_quarter_only_with_the_old_revenue():
    old = fisv_entry()
    e = F.us_size_entry(None, old, TODAY)                     # 받지 못한 날: qrev 와 함께 예전 qrevY 그대로
    assert e["qrev"] == old["qrev"] and e["qrevY"] == old["qrevY"] and e["due"] is True and "qrev" in e["old"]
    e2 = F.us_size_entry(None, {**old, "qrev": None}, TODAY)  # 예전 qrev 가 없으면 qrevY 도 두지 않아요
    assert "qrevY" not in e2
    e3 = F.us_size_entry(None, {**old, "qrevY": ["2025-09-30", float("nan")]}, TODAY)   # 깨진 예전 값은 두지 않아요
    assert "qrevY" not in e3
    # 받은 날에 1년 전 칸이 없으면 예전 qrevY 를 쓰지 않아요 (새 qrev 와 짝이 아니에요)
    got = table({"OperatingRevenue": {c: FISV_REV[c] for c in QS[2:]}, "CommonStockEquity": FISV_EQ})
    assert "qrevY" not in F.us_size_entry(got, old, TODAY)


# ── 2. 재무제표 통화: S&P 500 규칙 ────────────────────────────────────
def co(t, **kw):
    r = {"t": t, "cls": "us", "price": 47.12, "etf": False}
    r.update(kw)
    return r


def test_sp500_rule_is_the_foreign_check_rule():
    sp = frozenset({"FISV", "AAPL", "AZN"})
    floor = sorted(F.US_FOREIGN)[0]
    assert F.us_sp500_home("FISV", sp) is True and F.us_sp500_home("FISV", None) is False and F.us_sp500_home("ZZZ", sp) is False
    assert F.us_sp500_home("AZN", sp) is False and "AZN" in F.US_FOREIGN             # 손으로 정한 외국 회사는 아니에요
    assert F.us_sp500_home(floor, sp | {floor}) is False


def test_sp500_usd_only_for_s_and_p_companies_without_a_currency():
    floor = sorted(F.US_FOREIGN)[0]
    sp = frozenset({"FISV", "AAPL", "SPY", "GONE", "VFIAX", floor, "NOQ"})
    us = [co("FISV"), co("AAPL"), co("SPY", etf=True), co("GONE"), co("VFIAX", fund=True), co(floor), co("NOQ"), co("OUT")]
    infos = {"FISV": dict(FISV_INFO), "AAPL": {"financialCurrency": "USD"}, "SPY": {}, "GONE": {}, "VFIAX": {}, floor: {},
             "NOQ": {"quoteType": "ETF"}, "OUT": {}}
    none = frozenset()                                                                 # 지난 발행본에 달러 아닌 재무제표 회사 없음
    assert F.us_sp500_usd(us, infos, sp, no_info={"GONE"}, had_fcur=none) == ["FISV"]
    assert F.us_sp500_usd(us, infos, None, had_fcur=none) == []                         # 목록을 믿을 수 없는 날
    assert F.us_sp500_usd(us, infos, sp, had_fcur=none) == ["FISV", "GONE"]             # 상세 정보를 붙인 종목이면 들어가요
    gone = {"GONE"}
    assert F.us_sp500_usd(us, {**infos, "FISV": {**FISV_INFO, "financialCurrency": "EUR"}}, sp, gone, had_fcur=none) == []   # 야후가 준 통화가 먼저
    assert F.us_sp500_usd(us, {**infos, "FISV": {**FISV_INFO, "financialCurrency": "USD"}}, sp, gone, had_fcur=none) == []


def test_sp500_usd_skips_yesterdays_non_dollar_filers_and_needs_the_previous_publish():
    """#271 리뷰 B1: 지난 발행본에서 재무제표 통화가 달러가 아니던(fcur) 회사는 S&P 500 규칙으로 달러로 보지 않아요 (관문의 '어제 통화가 있던
    종목' 실패를 그대로) · 지난 발행본을 읽지 못하면(had_fcur None) 아무 회사도 달러로 보지 않아요."""
    sp = frozenset({"FISV", "XEU"})
    us = [co("FISV"), co("XEU")]
    infos = {"FISV": dict(FISV_INFO), "XEU": dict(FISV_INFO)}
    assert F.us_sp500_usd(us, infos, sp, had_fcur=frozenset()) == ["FISV", "XEU"]
    assert F.us_sp500_usd(us, infos, sp, had_fcur=frozenset({"XEU"})) == ["FISV"]
    assert F.us_sp500_usd(us, infos, sp) == [] and F.us_sp500_usd(us, infos, sp, had_fcur=None) == []    # 기본값: 모름 → 아무도


def test_prev_fcur_is_the_gates_set():
    """us_prev_fcur = 관문 check_us_fcur_more 의 '어제 재무제표 통화가 있던 미국 종목' (validate_data.us_stocks · fcur 있음)."""
    import validate_data as V
    prev = {"stocks": [co("XEU", fcur="EUR"), co("TSM", fcur="TWD"), co("AAPL"), {"t": "005930", "cls": "kr", "fcur": "KRW"},
                       co("VFUND", fund=True, fcur="EUR"), co("BLANK", fcur="")]}
    got = F.us_prev_fcur(prev)
    assert got == frozenset({"XEU", "TSM"})
    assert got == {s.get("t") for s in V.us_stocks(prev) if s.get("fcur")}            # 관문과 같은 모임
    assert F.us_prev_fcur({"stocks": []}) == frozenset()
    for bad in (None, {}, [], "x", {"stocks": None}, {"stocks": {"t": "XEU"}}):
        assert F.us_prev_fcur(bad) is None


def test_fcur_summary_moves_s_and_p_companies_out_of_unknown_and_logs_them(monkeypatch):
    us = [co("FISV"), co("ODD"), co("AAPL")]
    infos = {"FISV": dict(FISV_INFO), "ODD": {"shortName": "Odd"}, "AAPL": {"financialCurrency": "USD"}}
    sm = F.us_fcur_summary(us, infos, usd=frozenset({"FISV"}))
    assert sm["unknown"] == ["ODD"] and sm["spUsd"] == ["FISV"]
    assert F.us_fcur_summary(us, infos)["unknown"] == ["FISV", "ODD"]                # usd 없이: 예전 그대로
    lines = logs(monkeypatch)
    F.log_us_fcur(sm)
    unk = [x for x in lines if "재무제표 통화를 모르는 회사" in x]
    assert len(unk) == 1 and unk[0].startswith("  !! 미국 재무제표 통화를 모르는 회사 1곳") and unk[0].endswith("ODD")
    assert lines.index(unk[0]) < lines.index([x for x in lines if "S&P 500 회사라" in x][0])   # 새 줄은 모르는 회사 줄 뒤 (예전 줄 순서 그대로)
    sp = [x for x in lines if "S&P 500 회사라 달러 재무제표로 본 회사" in x]
    assert len(sp) == 1 and sp[0].startswith("  !! ") and "1곳" in sp[0] and sp[0].endswith(": FISV")
    lines.clear()
    F.log_us_fcur(F.us_fcur_summary([co("AAPL")], infos))                             # 0곳이어도 찍어요
    assert any(x.startswith("· 야후가 재무제표 통화(financialCurrency)를 주지 않았지만") and "0곳" in x for x in lines), lines


# ── 3. 매출 증가율 (us_g3_quarters) ────────────────────────────────────
def test_g3_is_yahoos_definition_on_the_fisv_quarters():
    g, why, det = F.us_g3_quarters(fisv_entry(), FISV_INFO, PX)
    assert (g, why) == (-1.3, None) and det == {"q": ["2026-09-30", "2025-09-30"], "row": "OperatingRevenue"}
    assert g == round((5196 / 5263 - 1) * 100, 1)
    # 야후가 mostRecentQuarter 를 주면 그 분기와 맞아야 해요 (52 · 53주 회계연도의 며칠 차이는 괜찮아요)
    g2, why2, _ = F.us_g3_quarters(fisv_entry(), {"mostRecentQuarter": epoch(dt.date(2026, 9, 27))}, PX)
    assert (g2, why2) == (-1.3, None)
    # 2026-12-17 실제로 맞춘 값 (야후 revenueGrowth 를 주는 회사): AAPL 11.72 → 야후 11.7
    aapl = {"qrev": ["2026-09-30", 102466000000], "qrevY": ["2025-09-30", 94930000000]}
    assert F.us_g3_quarters(aapl, {"mostRecentQuarter": epoch(dt.date(2026, 9, 27))}, PX)[0] == round((102466 / 94930 - 1) * 100, 1)


@pytest.mark.parametrize("entry, info, why", [
    (None, FISV_INFO, "noEntry"),
    ({"qrev": None, "qrevY": ["2025-09-30", 1]}, FISV_INFO, "noQ"),
    (fisv_entry(qrevY=None), FISV_INFO, "noPrev"),
    ({k: v for k, v in fisv_entry().items() if k != "qrevY"}, FISV_INFO, "noPrev"),    # 이 칸을 담기 전의 보관본 항목
    (fisv_entry(qrevY=["2025-06-30", 5000000000]), FISV_INFO, "gap"),                 # 15개월 전 (1년 전 같은 분기가 아님)
    (fisv_entry(qrevY=["2026-03-31", 5000000000]), FISV_INFO, "gap"),
    (fisv_entry(qrev=["2026-12-31", 5300000000], qrevY=["2025-12-31", 5285000000]), FISV_INFO, "future"),
    (fisv_entry(), {**FISV_INFO, "mostRecentQuarter": epoch(dt.date(2026, 12, 31))}, "stale"),   # 표가 한 분기 늦음 (WMT · NVDA 모양)
    (fisv_entry(), {**FISV_INFO, "mostRecentQuarter": "soon"}, "mrqBad"),
    (fisv_entry(qrevY=["2025-09-30", 0]), FISV_INFO, "base"),                         # 1년 전 매출 0 (신약 회사)
    (fisv_entry(qrevY=["2025-09-30", -5]), FISV_INFO, "base"),
    (fisv_entry(qrev=["2026-09-30", -233000000], qrevY=["2025-09-30", 147000000]), FISV_INFO, "neg"),   # #271 리뷰 S1: AGNC 모양 (야후도 비워요)
    (fisv_entry(qrev=["2026-09-30", 0], qrevY=["2025-09-30", 147000000]), FISV_INFO, "neg"),
    (fisv_entry(qrev=["2026-09-30", 5000000000000], qrevY=["2025-09-30", 1000000]), FISV_INFO, "range"),
])
def test_g3_leaves_blank_with_the_reason(entry, info, why):
    g, w, _ = F.us_g3_quarters(entry, info, PX)
    assert g is None and w == why and w in F.US_G3_WHY_KO


def test_g3_without_most_recent_quarter_needs_a_fresh_quarter():
    """야후가 mostRecentQuarter 를 주지 않으면 (FISV): 표의 최근 분기 말이 미국 기준일보다 90일 안이어야 해요 — 넘으면 다음 분기 보고가
    표에 아직 없을 수 있어 빈 칸 (낡은 '최근 분기' 를 싣지 않아요)."""
    e = fisv_entry()
    assert F.us_g3_quarters(e, FISV_INFO, dt.date(2026, 9, 30) + dt.timedelta(days=90))[0] == -1.3
    g, why, _ = F.us_g3_quarters(e, FISV_INFO, dt.date(2026, 9, 30) + dt.timedelta(days=91))
    assert g is None and why == "stale"


# ── 4. 배당수익률 0 (us_no_dividend_12m · us_div_none) ─────────────────
NO_DIV = {"dividendYield": 0.0, "trailingAnnualDividendRate": 0.0}


def test_no_dividend_rule_default_is_unchanged():
    ok = F.us_no_dividend_12m
    assert ok(NO_DIV, TODAY) is True
    assert ok({"trailingAnnualDividendRate": 0.0}, TODAY) is False                    # 예전 그대로: 배당수익률 칸이 없으면 불분명
    assert ok({**NO_DIV, "dividendYield": None}, TODAY) is False


def test_no_dividend_rule_with_the_download_evidence():
    ok = F.us_no_dividend_12m
    base = {"trailingAnnualDividendRate": 0.0}
    assert ok(base, TODAY, div_none=True) is True                                     # FISV: 배당수익률 칸 없음 · 지난 12개월 배당 0
    assert ok({**base, "dividendYield": 0.0}, TODAY, div_none=True) is True
    assert ok({**base, "dividendYield": 0.4}, TODAY, div_none=True) is False          # 칸이 있으면 언제나 정확히 0
    assert ok({**base, "dividendYield": float("nan")}, TODAY, div_none=True) is False # 읽을 수 없는 값은 없는 것과 달라요
    assert ok({}, TODAY, div_none=True) is False                                      # 지난 12개월 배당 칸도 없으면 불분명
    assert ok({"trailingAnnualDividendRate": 0.25}, TODAY, div_none=True) is False
    assert ok({**base, "dividendRate": 1.1}, TODAY, div_none=True) is False
    assert ok({**base, "exDividendDate": epoch(TODAY + dt.timedelta(days=20))}, TODAY, div_none=True) is False
    assert ok({**base, "lastDividendDate": epoch(TODAY - dt.timedelta(days=200))}, TODAY, div_none=True) is False
    assert ok({**base, "lastDividendDate": epoch(TODAY - dt.timedelta(days=400))}, TODAY, div_none=True) is True
    assert ok(base, None, div_none=True) is False
    assert ok(base, TODAY, div_none=1) is False                                       # 참(True)만


def div_frame(days, divs=None, holes=()):
    close = pd.Series(50.0, index=days)
    col = pd.Series(0.0, index=days)
    for d, v in (divs or {}).items():
        col[pd.Timestamp(d)] = v
    for d in holes:
        col[pd.Timestamp(d)] = np.nan
    return col, close


DAYS = pd.bdate_range(PX - dt.timedelta(days=400), PX)


def test_div_none_needs_full_cover_and_no_dividend():
    col, close = div_frame(DAYS)
    assert F.us_div_none(col, close, PX) == (True, None)
    assert F.us_div_none(*div_frame(DAYS, {PX - dt.timedelta(days=100): 0.55}), PX) == (False, "paid")
    assert F.us_div_none(*div_frame(DAYS, {PX - dt.timedelta(days=380): 0.55}), PX) == (True, None)    # 365일보다 앞의 배당
    assert F.us_div_none(*div_frame(DAYS, holes=[DAYS[-30]]), PX) == (False, "gap")                     # 모르는 날
    assert F.us_div_none(None, close, PX) == (False, "col") and F.us_div_none(col, None, PX) == (False, "col")
    short = pd.bdate_range(PX - dt.timedelta(days=200), PX)                          # 새로 상장 · 기록이 1년이 안 됨
    assert F.us_div_none(*div_frame(short), PX) == (False, "cover")
    old = pd.bdate_range(PX - dt.timedelta(days=400), PX - dt.timedelta(days=20))     # 기록이 기준일 앞에서 끊김
    assert F.us_div_none(*div_frame(old), PX) == (False, "cover")
    # 기준일 뒤 날짜의 배당 (다운로드가 하루 더 왔을 때)도 '있음'이에요
    late = pd.DatetimeIndex(list(DAYS) + [pd.Timestamp(PX + dt.timedelta(days=1))])
    col2, close2 = div_frame(late, {PX + dt.timedelta(days=1): 0.3})
    assert F.us_div_none(col2, close2, PX) == (False, "paid")


# ── 5. 채우는 단계 (us_fill_step · us_fill_safe) ──────────────────────
def download(tickers, days, divs=None):
    cols = {}
    for t in tickers:
        col, close = div_frame(days, (divs or {}).get(t))
        cols[(t, "Close")], cols[(t, "Dividends")] = close, col
    return pd.DataFrame(cols)


def step(monkeypatch, out, infos, size, data, sp_usd=("FISV",), no_info=frozenset(), today=TODAY):
    lines = logs(monkeypatch)
    cur = {r["t"]: (F.us_fin_currency(infos.get(r["t"]) or {}) or ("USD" if r["t"] in sp_usd else None)) for r in out}
    rec = F.us_fill_safe(out, infos, PX, today, no_info, cur.get, data, size, list(sp_usd))
    return rec, lines


def test_fill_step_fills_the_fisv_shell_and_logs_it(monkeypatch):
    out = [co("FISV"), co("KO", g3=5.2, dy=2.9)]
    infos = {"FISV": dict(FISV_INFO), "KO": {"financialCurrency": "USD", "revenueGrowth": 0.052, "dividendYield": 2.9}}
    data = download(["FISV", "KO"], DAYS, {"KO": {PX - dt.timedelta(days=60): 0.51}})
    rec, lines = step(monkeypatch, out, infos, {"FISV": fisv_entry()}, data)
    by = {r["t"]: r for r in out}
    assert by["FISV"]["g3"] == -1.3 and by["FISV"]["dy"] == 0.0 and isinstance(by["FISV"]["dy"], float)
    assert by["KO"]["g3"] == 5.2 and by["KO"]["dy"] == 2.9                              # 야후 값이 있는 회사는 그대로
    assert rec == {"v": 1, "cur": ["FISV"], "g3": {"FISV": ["2026-09-30", "2025-09-30", "OperatingRevenue"]}, "dy0": ["FISV"],
                   "g3Blank": {}, "dyBlank": {}}
    json.dumps(rec, allow_nan=False) and json.dumps(out, allow_nan=False)
    g = [x for x in lines if x.startswith("· 매출 성장 분기 매출로 채움: ")]
    assert len(g) == 1 and g[0].startswith("· 매출 성장 분기 매출로 채움: 1곳 (FISV -1.3% = 2026-09-30 51.96억 달러 ÷ 2025-09-30 52.63억 달러")
    d = [x for x in lines if x.startswith("· 배당수익률 0% 를 배당 기록으로 채움: ")]
    assert len(d) == 1 and "1곳 (FISV)" in d[0] and "us_no_dividend_12m" in d[0]
    assert any(x.startswith("· 야후 상세 정보에 재무제표가 없어 매출 증가율을") and "0곳" in x for x in lines), lines
    assert any(x.startswith("· 배당수익률이 야후에 없고 배당 없음도 확인되지 않은 회사 0곳") for x in lines), lines


def test_fill_step_leaves_yahoos_own_blank_growth_alone(monkeypatch):
    """야후가 재무제표(통화)를 주면서 매출 증가율을 비웠으면 야후의 판단이에요 (2026-12-17 AGNC: 최근 분기 매출이 음수라 분기 표로는 −259%)."""
    out = [co("AGNC"), co("PCVX")]
    infos = {"AGNC": {"financialCurrency": "USD", "dividendYield": 13.9}, "PCVX": {"financialCurrency": "USD", "dividendYield": 0.0}}
    size = {"AGNC": fisv_entry(qrev=["2026-09-30", -233000000], qrevY=["2025-09-30", 147000000])}
    rec, lines = step(monkeypatch, out, infos, size, download(["AGNC", "PCVX"], DAYS), sp_usd=())
    assert all("g3" not in r for r in out) and rec["g3"] == {} and rec["g3Blank"] == {}
    assert any(x.startswith("· 야후가 재무제표는 주면서 매출 증가율을 비운 회사 2곳") and x.endswith("AGNC, PCVX") for x in lines), lines


def test_fill_step_blank_cases_one_by_one(monkeypatch):
    shell = dict(FISV_INFO)
    out = [co("A1"), co("A2"), co("A3"), co("A4"), co("TSMX", fcur="TWD"), co("GONE"), co("SPY", etf=True)]
    infos = {t: dict(shell) for t in ("A1", "A2", "A3", "A4", "GONE", "SPY")}
    infos["TSMX"] = {"financialCurrency": "TWD"}
    infos["A4"]["trailingAnnualDividendRate"] = 0.4                                    # 야후 지난 12개월 배당이 0 이 아님
    data = download(["A1", "A2", "A4", "TSMX", "GONE", "SPY"], DAYS, {"A2": {PX - dt.timedelta(days=30): 0.2}})
    size = {"A1": fisv_entry(qrevY=None), "A2": fisv_entry(), "A4": fisv_entry()}
    rec, lines = step(monkeypatch, out, infos, size, data, sp_usd=("A1", "A2", "A4"), no_info={"GONE"})
    by = {r["t"]: r for r in out}
    assert rec["g3Blank"] == {"A1": "noPrev", "A3": "cur"}                             # A3: S&P 500 규칙에 들지 않아 통화 모름
    assert by["A2"]["g3"] == -1.3 and by["A4"]["g3"] == -1.3 and "g3" not in by["A1"] and "g3" not in by["A3"]
    assert rec["dyBlank"] == {"A2": "paid", "A3": "col", "A4": "info"}                 # TSMX(fcur) · GONE · SPY 는 보지 않아요
    assert rec["dy0"] == ["A1"] and by["A1"]["dy"] == 0.0 and all("dy" not in by[t] for t in ("A2", "A3", "A4", "TSMX", "GONE", "SPY"))
    gb = [x for x in lines if "채우려 했는데 채우지 못한 회사" in x]
    assert len(gb) == 1 and gb[0].startswith("  !! ") and "2곳" in gb[0] and "A1(1년 전 같은 분기 매출 없음" in gb[0]
    db = [x for x in lines if x.startswith("  !! 배당수익률이 야후에 없고 배당 없음도 확인되지 않은 회사 3곳")]
    assert len(db) == 1 and "A2(가격 다운로드에 지난 365일 배당 기록이 있음)" in db[0], lines


def test_fill_step_leaves_a_shell_with_negative_latest_revenue_blank(monkeypatch):
    """#271 리뷰 S1: 빈 껍데기라도 최근 분기 매출이 0 이하면 빈 칸 (야후도 그때 비워요 · AGNC 모양 −233M ÷ 147M) — 까닭과 함께 크게."""
    out = [co("SHL")]
    size = {"SHL": fisv_entry(qrev=["2026-09-30", -233000000], qrevY=["2025-09-30", 147000000])}
    rec, lines = step(monkeypatch, out, {"SHL": dict(FISV_INFO)}, size, download(["SHL"], DAYS), sp_usd=("SHL",))
    assert "g3" not in out[0] and rec["g3"] == {} and rec["g3Blank"] == {"SHL": "neg"}
    gb = [x for x in lines if "채우려 했는데 채우지 못한 회사" in x]
    assert len(gb) == 1 and gb[0].startswith("  !! ") and "SHL(최근 분기 매출이 0 이하 (야후도 매출 증가율을 비워요))" in gb[0], gb


def test_fill_step_fills_dividend_zero_only_on_empty_shells(monkeypatch):
    """#271 리뷰 N3: 야후가 재무제표(통화)는 주면서 배당수익률만 비운 회사는 채우지 않아요 — 배당 기록이 깨끗하고 지난 12개월 배당이 0 이어도
    빈 칸 그대로 (Jack 2026-11-13: 분명하지 않으면 빈 칸). 기록(dyBlank)에도 넣지 않고 로그에 한 줄로 세요."""
    own = {"shortName": "Own Co", "quoteType": "EQUITY", "financialCurrency": "USD", "trailingAnnualDividendRate": 0.0, "priceToBook": 2.0,
           "revenueGrowth": 0.1}
    out = [co("OWN"), co("FISV")]
    rec, lines = step(monkeypatch, out, {"OWN": own, "FISV": dict(FISV_INFO)}, {"FISV": fisv_entry()}, download(["OWN", "FISV"], DAYS))
    by = {r["t"]: r for r in out}
    assert "dy" not in by["OWN"] and by["FISV"]["dy"] == 0.0
    assert rec["dy0"] == ["FISV"] and rec["dyBlank"] == {}
    assert F.us_no_dividend_12m(own, TODAY, div_none=True) is True                     # 규칙만 보면 0 이 되는 회사예요
    d = [x for x in lines if x.startswith("· 야후가 재무제표는 주면서 배당수익률을 비운 회사 ")]
    assert len(d) == 1 and d[0].startswith("· 야후가 재무제표는 주면서 배당수익률을 비운 회사 1곳 — 채우지 않아요") and d[0].endswith(": OWN"), d
    out2 = [co("FISV")]
    _, lines2 = step(monkeypatch, out2, {"FISV": dict(FISV_INFO)}, {"FISV": fisv_entry()}, download(["FISV"], DAYS))
    d0 = [x for x in lines2 if "배당수익률을 비운 회사" in x]
    assert d0 == ["· 야후가 재무제표는 주면서 배당수익률을 비운 회사 0곳 — 채우지 않아요 (빈 칸 그대로 · Jack 2026-11-13: 분명하지 않으면 빈 칸)"]   # 0곳이어도 찍어요


def test_fill_step_reads_the_size_cache_only_when_needed(monkeypatch, tmp_path):
    monkeypatch.setenv("US_SIZE_CACHE", str(tmp_path / "none.json.gz"))
    out = [co("KO", g3=5.2)]
    rec, lines = step(monkeypatch, out, {"KO": {"financialCurrency": "USD", "revenueGrowth": 0.05, "dividendYield": 2.9}}, None,
                      download(["KO"], DAYS), sp_usd=())
    assert not any("크기 보관본" in x for x in lines) and rec["g3"] == {}
    F.save_us_size({"FISV": fisv_entry()}, str(tmp_path / "s.json.gz"))
    monkeypatch.setenv("US_SIZE_CACHE", str(tmp_path / "s.json.gz"))
    out2 = [co("FISV")]
    rec2, lines2 = step(monkeypatch, out2, {"FISV": dict(FISV_INFO)}, None, download(["FISV"], DAYS))
    assert out2[0]["g3"] == -1.3 and any("미국 회사 크기 보관본 1곳" in x for x in lines2)


def test_fill_safe_touches_nothing_when_it_stops(monkeypatch):
    out = [co("FISV")]
    lines = logs(monkeypatch)

    def boom(*a, **k):
        raise ValueError("깨진 표")
    monkeypatch.setattr(F, "log_us_fill", boom)                                        # 다 계산한 뒤 로그에서 멈춰도
    rec = F.us_fill_safe(out, {"FISV": dict(FISV_INFO)}, PX, TODAY, frozenset(), {"FISV": "USD"}.get, download(["FISV"], DAYS),
                         {"FISV": fisv_entry()}, ["FISV"])
    assert rec["err"] == "ValueError" and rec["g3"] == {} and rec["dy0"] == [] and rec["cur"] == ["FISV"]
    assert "g3" not in out[0] and "dy" not in out[0]                                   # 다 계산한 뒤 로그에서 멈춰도 붙지 않아요
    assert any(x.startswith("  !! 야후 상세 정보의 빈 칸(매출 증가율 · 배당수익률 0) 채우기가 오류로 멈췄어요 (ValueError") for x in lines)


def test_fill_safe_stopping_mid_loop_leaves_every_row(monkeypatch):
    out = [co("A1"), co("A2")]
    infos = {"A1": dict(FISV_INFO), "A2": dict(FISV_INFO)}
    calls = []

    def g3(entry, info, px):
        calls.append(1)
        if len(calls) == 2:
            raise KeyError("x")
        return -1.3, None, {"q": ["2026-09-30", "2025-09-30"], "row": "OperatingRevenue"}
    monkeypatch.setattr(F, "us_g3_quarters", g3)
    lines = logs(monkeypatch)
    rec = F.us_fill_safe(out, infos, PX, TODAY, frozenset(), {"A1": "USD", "A2": "USD"}.get, download(["A1", "A2"], DAYS),
                         {"A1": fisv_entry(), "A2": fisv_entry()}, ["A1", "A2"])
    assert rec["err"] == "KeyError" and all("g3" not in r and "dy" not in r for r in out)     # 첫 회사도 붙지 않았어요


# ── 6. 업종 고정표 ─────────────────────────────────────────────────────
def test_fisv_override_is_it_service_and_applies_to_us_tickers():
    tables = F.load_industry_tables()
    assert tables["over"]["FISV"][0] == "it_service" and tables["usmap"].get("Information Technology Services") == "it_service"
    us = [{"t": t, "cls": "us", "_yind": "Information Technology Services"} for t in ("FIS", "JKHY", "ACN", "SAIC", "EXLS")]
    us.append({"t": "FISV", "cls": "us", "_yind": ""})                                  # 야후 업종 없음
    F.assign_industries(us, tables, {})
    assert {s["t"]: s.get("ind") for s in us} == {t: "it_service" for t in ("FIS", "JKHY", "ACN", "SAIC", "EXLS", "FISV")}


# ── 7. fetch_us 에서 처음부터 끝까지 (가짜 야후) ───────────────────────
def _fake_yf(syms, infos, start, end, divs=None):
    days = pd.bdate_range(start, end)

    def series(seed):
        rnd = np.random.default_rng(seed)
        return pd.Series(100 * np.exp(np.cumsum(rnd.normal(0, 0.01, len(days)))), index=days)

    def dl(tickers, **kw):
        if isinstance(tickers, str):
            return pd.DataFrame({"Close": series(len(tickers))})
        cols = {}
        for i, t in enumerate(tickers):
            cols[(t, "Close")] = series(i + 3)
            d = pd.Series(0.0, index=days)
            for day, v in ((divs or {}).get(t) or {}).items():
                d[pd.Timestamp(day)] = v
            cols[(t, "Dividends")] = d
        return pd.DataFrame(cols)

    class Ticker:
        def __init__(self, t):
            self.t = t

        def get_info(self):
            return dict(infos[self.t])
    return types.SimpleNamespace(download=dl, Ticker=Ticker)


# 지난 발행본 (data.json): 두 회사 모두 달러 아닌 재무제표 표시(fcur)가 없어요
PREV = {"stocks": [{"t": "AAPL", "cls": "us", "nk": "Apple Inc."}, {"t": "FISV", "cls": "us", "nk": "Fiserv, Inc."}]}
_NO_PREV = object()


def _run(tmp_path, monkeypatch, sp, size=None, prev=_NO_PREV, fisv_info=None):
    prev = PREV if prev is _NO_PREV else prev
    syms = ["AAPL", "FISV"]
    infos = {"AAPL": {"shortName": "Apple Inc.", "quoteType": "EQUITY", "financialCurrency": "USD", "currency": "USD", "priceToBook": 50.0,
                      "trailingPE": 35.0, "revenueGrowth": 0.117, "dividendYield": 0.4, "trailingAnnualDividendRate": 1.04,
                      "marketCap": 3.9e12, "averageVolume": 5e7, "sector": "Technology", "industry": "Consumer Electronics"},
             "FISV": dict(FISV_INFO if fisv_info is None else fisv_info)}
    monkeypatch.setitem(sys.modules, "yfinance", _fake_yf(syms, infos, TODAY - dt.timedelta(days=500), TODAY,
                                                          {"AAPL": {PX - dt.timedelta(days=40): 0.26}}))

    def tickers(names):
        names.sp500 = sp
        return list(syms)
    monkeypatch.setattr(F, "us_tickers", tickers)
    monkeypatch.setattr(F, "US_SP500_MIN", 1)
    monkeypatch.setattr(F, "us_last_complete_day", lambda now=None: PX)
    monkeypatch.setattr(F.time, "sleep", lambda s: None)
    path = str(tmp_path / "us-info.json.gz")
    monkeypatch.setattr(F, "US_INFO_PATH", path)
    monkeypatch.delenv("US_SIZE_CACHE", raising=False)
    if size is not None:
        F.save_us_size(size, F.us_size_path())
    lines = logs(monkeypatch)
    us, *_rest, meta = F.fetch_us(TODAY - dt.timedelta(days=500), TODAY, 0.03, prev=prev)
    return {r["t"]: r for r in us}, meta, lines


def test_fetch_us_fills_fisv_from_the_s_and_p_rule_and_the_quarters(tmp_path, monkeypatch):
    by, meta, lines = _run(tmp_path, monkeypatch, frozenset({"AAPL", "FISV"}), size={"FISV": fisv_entry()})
    assert meta["usFcurUnknown"] == [] and meta["_usCur"] == {"AAPL": "USD", "FISV": "USD"}
    assert by["FISV"]["g3"] == -1.3 and by["FISV"]["dy"] == 0.0 and by["FISV"]["pbr"] > 0 and "fcur" not in by["FISV"]
    assert by["AAPL"]["g3"] == 11.7 and by["AAPL"]["dy"] == 0.4
    uf = meta["usFill"]
    assert uf["cur"] == ["FISV"] and uf["dy0"] == ["FISV"] and uf["g3"] == {"FISV": ["2026-09-30", "2025-09-30", "OperatingRevenue"]}
    json.dumps(uf, allow_nan=False) and json.dumps(list(by.values()), allow_nan=False)
    assert any("S&P 500 회사라 달러 재무제표로 본 회사 1곳" in x and x.endswith(": FISV") for x in lines), lines
    assert any(x.startswith("· 매출 성장 분기 매출로 채움: 1곳 (FISV -1.3%") for x in lines), lines


def test_fetch_us_keeps_fisv_unknown_when_the_list_is_not_trusted(tmp_path, monkeypatch):
    by, meta, lines = _run(tmp_path, monkeypatch, None, size={"FISV": fisv_entry()})
    assert meta["usFcurUnknown"] == ["FISV"] and meta["_usCur"]["FISV"] is None and meta["usFill"]["cur"] == []
    assert "g3" not in by["FISV"] and meta["usFill"]["g3Blank"] == {"FISV": "cur"}
    assert by["FISV"]["dy"] == 0.0                                                     # 배당 없음은 통화와 상관없어요 (0 은 어느 통화로도 0)
    assert any("통화를 모르는 회사 1곳" in x and x.endswith("FISV") for x in lines), lines


def test_fetch_us_without_the_previous_publish_keeps_fisv_unknown_loudly(tmp_path, monkeypatch):
    """#271 리뷰 B1: 지난 발행본을 읽지 못한 날(prev None)은 S&P 500 규칙을 쓰지 않아요 — 예전처럼 통화를 모르는 회사 · 크게."""
    by, meta, lines = _run(tmp_path, monkeypatch, frozenset({"AAPL", "FISV"}), size={"FISV": fisv_entry()}, prev=None)
    assert meta["usFcurUnknown"] == ["FISV"] and meta["_usCur"]["FISV"] is None and meta["usFill"]["cur"] == []
    assert "g3" not in by["FISV"] and meta["usFill"]["g3Blank"] == {"FISV": "cur"}
    assert any(x.startswith("  !! 지난 발행본(data.json)을 읽지 못했거나 종목 목록이 없어 S&P 500 규칙으로 재무제표 통화를 정하지 않았어요") for x in lines), lines


def test_gate_still_fails_when_yesterdays_non_dollar_filer_loses_its_currency(tmp_path, monkeypatch):
    """#271 리뷰 B1: 어제 발행본에 재무제표 통화(fcur)가 있던 S&P 500 회사를 오늘 야후가 통화 없이 주면 — 관문 줄 '어제 재무제표 통화가 있던
    미국 종목이 오늘 통화 없음' 이 main 과 똑같이 실패해야 해요 (그 줄은 고장을 잡는 줄 · 파이프라인이 S&P 500 규칙으로 달러라고 해서 경고로
    낮아지면 안 돼요)."""
    import validate_data as V
    lost = "어제 재무제표 통화가 있던 미국 종목이 오늘 통화 없음"
    prev = {"stocks": [{"t": "AAPL", "cls": "us", "nk": "Apple Inc."}, {"t": "FISV", "cls": "us", "nk": "Fiserv, Inc.", "fcur": "EUR"}]}
    by, meta, lines = _run(tmp_path, monkeypatch, frozenset({"AAPL", "FISV"}), size={"FISV": fisv_entry()}, prev=prev)
    assert meta["usFcurUnknown"] == ["FISV"] and meta["_usCur"]["FISV"] is None and meta["usFill"]["cur"] == []
    assert by["FISV"]["pbr"] > 0 and "fcur" not in by["FISV"] and "g3" not in by["FISV"]
    assert any(x.startswith("  !! S&P 500 회사인데 야후가 재무제표 통화를 주지 않았고 지난 발행본에는 달러가 아닌 재무제표 통화(fcur)가 있던 회사 1곳")
               and x.endswith(": FISV") for x in lines), lines
    us = V.us_stocks({"stocks": list(by.values())})

    def gate(unknown):
        rep = V.Report()
        V.check_us_fcur_more(rep, {"usFcurUnknown": unknown}, us, prev)
        return {r[0]: r for r in rep.rows}[lost]
    branch = gate(meta["usFcurUnknown"])
    assert branch[3] == "FAIL" and "통화 정보 없이 숫자 있음 1곳: FISV" in branch[1], branch
    # main 의 입력 (S&P 500 규칙 없음: 야후가 통화를 주지 않은 회사는 모두 통화를 모르는 회사) → 같은 실패
    infos = {"AAPL": {"financialCurrency": "USD"}, "FISV": dict(FISV_INFO)}
    main_unknown = F.us_fcur_summary(us, infos)["unknown"]
    assert main_unknown == ["FISV"] and gate(main_unknown) == branch
    # 막지 않았다면 (어제의 fcur 를 보지 않고 S&P 500 규칙으로 달러): '달러로 바뀜' 경고로 낮아졌을 거예요 — 그래서 막아요
    sp_usd = F.us_sp500_usd(us, infos, frozenset({"AAPL", "FISV"}), had_fcur=frozenset())
    unguarded = gate(F.us_fcur_summary(us, infos, usd=frozenset(sp_usd))["unknown"])
    assert sp_usd == ["FISV"] and unguarded[3] == "WARN" and "달러로 바뀜 1곳" in unguarded[1], unguarded


def test_gate_row_stays_a_warning_when_yesterdays_non_dollar_filer_comes_back_empty(tmp_path, monkeypatch):
    """#271 리뷰 2 S-A: 어제 발행본에 재무제표 통화(fcur)가 있던 S&P 500 회사를 오늘 야후가 통화 · PER · PBR · 배당수익률 없이 (지난 12개월
    배당 0) 주면 — 배당수익률 0 을 채우지 않아요 (dyBlank "fcurY" · 크게). 그래서 관문 줄은 main 과 똑같이 경고예요 ('통화 정보 · 숫자 없음').
    0 을 채웠다면 '통화 정보 없이 숫자 있음' 실패로 바뀌어 모두의 발행을 멈췄을 거예요."""
    import validate_data as V
    lost = "어제 재무제표 통화가 있던 미국 종목이 오늘 통화 없음"
    prev = {"stocks": [{"t": "AAPL", "cls": "us", "nk": "Apple Inc."}, {"t": "FISV", "cls": "us", "nk": "Fiserv, Inc.", "fcur": "EUR"}]}
    shell = {k: v for k, v in FISV_INFO.items() if k not in ("priceToBook", "trailingPE")}
    by, meta, lines = _run(tmp_path, monkeypatch, frozenset({"AAPL", "FISV"}), size={"FISV": fisv_entry()}, prev=prev, fisv_info=shell)
    assert meta["usFcurUnknown"] == ["FISV"] and meta["usFill"]["cur"] == [] and meta["usFill"]["dy0"] == []
    assert meta["usFill"]["dyBlank"] == {"FISV": "fcurY"}
    assert all(by["FISV"].get(k) is None for k in ("per", "pbr", "dy")) and "fcur" not in by["FISV"]
    assert any(x.startswith("  !! 배당수익률이 야후에 없고 배당 없음도 확인되지 않은 회사 1곳") and "FISV(지난 발행본에는 달러가 아닌 재무제표 통화(fcur)가 있던 회사"
               in x for x in lines), lines
    us = V.us_stocks({"stocks": list(by.values())})
    rep = V.Report()
    V.check_us_fcur_more(rep, {"usFcurUnknown": meta["usFcurUnknown"]}, us, prev)
    row = {r[0]: r for r in rep.rows}[lost]
    assert row[3] == "WARN" and "통화 정보 · 숫자 없음 1곳: FISV" in row[1], row
    # main 의 입력 (채우는 단계 없음 · 같은 행에 숫자 없음) → 같은 경고
    rep2 = V.Report()
    V.check_us_fcur_more(rep2, {"usFcurUnknown": ["FISV"]}, V.us_stocks({"stocks": [{**r, "dy": None} for r in by.values()]}), prev)
    assert {r[0]: r for r in rep2.rows}[lost] == row


def test_fetch_us_first_run_has_no_size_entry_yet(tmp_path, monkeypatch):
    by, meta, _ = _run(tmp_path, monkeypatch, frozenset({"AAPL", "FISV"}))
    assert "g3" not in by["FISV"] and meta["usFill"]["g3Blank"] == {"FISV": "noEntry"} and meta["_usCur"]["FISV"] == "USD"


def test_meta_drop_removes_dropped_tickers_from_the_fill_record():
    um = {"usFill": {"v": 1, "cur": ["FISV", "X"], "g3": {"FISV": ["a", "b", "c"], "X": ["a", "b", "c"]}, "dy0": ["X"],
                     "g3Blank": {"X": "cur"}, "dyBlank": {"X": "col"}}}
    F.us_meta_drop(um, [{"t": "X"}, {"t": "FISV"}], {"X"})
    assert um["usFill"] == {"v": 1, "cur": ["FISV"], "g3": {"FISV": ["a", "b", "c"]}, "dy0": [], "g3Blank": {}, "dyBlank": {}}


def test_units_describe_the_fill_record():
    import validate_data as V
    assert "usFill" in F.UNITS and "us_no_dividend_12m" not in F.UNITS["usFill"] and "Jack 2026-11-13" in F.UNITS["usFill"]
    assert [p for p, v in V.text_values(F.UNITS) if V.BAD_WORD.search(v)] == []
