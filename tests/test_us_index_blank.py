# -*- coding: utf-8 -*-
"""2026-12-17: 야후 S&P 500 (^GSPC) 종가 빈 칸 → 직전 발행본의 같은 날 종가 (fetch_data.us_index_prev · 관문 'S&P 500 종가 출처' 줄).

12-16 저녁 야후의 12-15 종가가 몇 시간 비었어요: _yf_close 가 그 줄을 버려 미국 기준일이 12-14 로 하루 뒤로 가고 다섯 실행이 '날짜가 뒤로 가요' 로
보류됐어요. 여기서 보는 것 (네트워크 없음 · 더한 시험만):
- 12-16 의 모양: 야후 12-15 빈 칸 · 직전 발행본이 12-15 를 발행함 · 그날 봉이 있는 미국 종목 98% 이상 → 미국 기준일 12-15 그대로 · usSrc.idx src prev ·
  지수 이력의 마지막 줄 = usPxDate · 관문 줄 경고 (실패 없음)
- 발행한 적 없는 날 · 98% 미만 · 앞 거래일 종가가 다름 · 다른 발행본 · 표가 덮지 않는 날 · 오류 → 예전 그대로 (파일이 똑같아요 · 까닭을 크게)
- 진짜 미국 휴장일 (추수감사절 · 성탄절) 에는 일어나지 않아요
"""
import copy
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
import validate_data as V  # noqa: E402

HOL = F.load_market_holidays()
D = dt.date(2026, 12, 15)                     # 12-16 저녁의 마지막 끝난 미국 거래일 (화)
PUB = "2026-12-16T06:33:12+09:00"             # 그날 아침 발행 (data.json · macro.json 이 같은 시각)
LINE_OK = "  !! 야후 S&P 500 종가가 비어 있어요 (2026-12-15) → 직전 발행본의 같은 날 종가 "
LINE_NO = "  !! 야후 S&P 500 종가가 비어 있어요 (2026-12-15) → 직전 발행본의 종가를 쓰지 않아요 ("


def us_days(end, n=520):
    """end 까지의 미국 거래일 (주말 · 표의 미국 휴장일 빼고)."""
    days = pd.bdate_range(end - dt.timedelta(days=n), end)
    return days[[d.date() not in HOL["US"] for d in days]]


def walk(days, seed, last):
    rnd = np.random.default_rng(seed)
    s = pd.Series(np.exp(np.cumsum(rnd.normal(0, 0.01, len(days)))), index=days)
    return s * last / float(s.iloc[-1])


def world(n_syms=50, missing=0, day=D):
    """야후가 줄 시계열 (그날까지) — spx 는 그날 값이 있는 원본 (빈 칸은 fake_yf 가 만들어요) · missing 종목은 그날 봉이 빔."""
    days = us_days(day)
    syms = [f"S{i:02d}" for i in range(n_syms)]
    series = {"_spx": walk(days, 1, 6893.459961)}
    for i, t in enumerate(syms):
        s = walk(days, 10 + i, 100.0 + i)
        if i < missing:
            s = s.copy()
            s.iloc[-1] = np.nan
        series[t] = s
    return syms, series


def multi(series, syms):
    cols = {}
    for t in syms:
        if t not in series:
            continue
        cols[(t, "Close")] = series[t]
        cols[(t, "Dividends")] = pd.Series(0.0, index=series[t].index)
        cols[(t, "Stock Splits")] = pd.Series(0.0, index=series[t].index)
    return pd.DataFrame(cols)


def fake_yf(series, blank_spx=()):
    spx = series["_spx"].copy()
    for d in blank_spx:
        spx[pd.Timestamp(d)] = np.nan                                  # 야후가 그날 S&P 500 종가를 비움 (12-16 의 모양)

    def download(tickers, **kw):
        if isinstance(tickers, str):
            return pd.DataFrame({"Close": spx if "GSPC" in tickers else pd.Series(1400.0, index=spx.index)})
        return multi(series, tickers)

    class Ticker:
        def __init__(self, t):
            self.t = t

        def get_info(self):
            return {"shortName": self.t + " Co", "longName": self.t + " Inc.", "quoteType": "EQUITY", "sector": "Technology",
                    "industry": "Software", "financialCurrency": "USD", "currency": "USD", "trailingPE": 20.0, "priceToBook": 4.0,
                    "marketCap": 1e11, "averageVolume": 1e6, "country": "United States"}
    return types.SimpleNamespace(download=download, Ticker=Ticker)


def prev_pair(series, syms, upto=D, pub=PUB, macro_pub=None):
    """직전 발행본 (data.json · macro.json) — upto 까지 발행했어요 (지수 이력은 파이프라인의 idx_hist 그대로)."""
    data = {"pxDate": upto.isoformat(), "usPxDate": upto.isoformat(), "publishedAt": pub,
            "stocks": [{"t": t, "cls": "us", "price": round(float(F.cut_at(series[t], upto).dropna().iloc[-1]), 2), "d1": 0.3}
                       for t in syms]}
    macro = {"publishedAt": macro_pub or pub, "idxHist": {"SP500": F.idx_hist(F.cut_at(series["_spx"], upto))}}
    return data, macro


def run_us(tmp_path, monkeypatch, series, syms, prev, prev_macro, hol, blank_spx=(D,), last_ok=D, tag="a"):
    monkeypatch.setitem(sys.modules, "yfinance", fake_yf(series, blank_spx))
    monkeypatch.setattr(F, "us_tickers", lambda names: list(syms))
    monkeypatch.setattr(F, "us_last_complete_day", lambda now=None: last_ok)
    monkeypatch.setattr(F.time, "sleep", lambda s: None)
    monkeypatch.setattr(F, "US_INFO_PATH", str(tmp_path / f"us-info-{tag}.json.gz"))
    lines = []
    monkeypatch.setattr(F, "log", lines.append)
    today = last_ok + dt.timedelta(days=1)
    out, *_rest, meta = F.fetch_us(today - dt.timedelta(days=500), today, 0.03, prev=copy.deepcopy(prev),
                                   prev_macro=copy.deepcopy(prev_macro), hol=hol)
    return out, meta, lines


def same_files(a, b):
    """두 실행의 미국 행과 기록이 같은지 (지수 시계열은 따로)."""
    (oa, ma), (ob, mb) = a, b
    ia, ib = ma.pop("_index"), mb.pop("_index")
    try:
        assert ia.equals(ib)
        assert json.dumps([oa, ma], sort_keys=True, default=str) == json.dumps([ob, mb], sort_keys=True, default=str)
    finally:
        ma["_index"], mb["_index"] = ia, ib


# ── 12-16 의 모양 ─────────────────────────────────────────────
def test_the_12_16_shape_keeps_the_us_date_and_says_where_the_close_came_from(tmp_path, monkeypatch):
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    close = round(float(series["_spx"].iloc[-1]), 2)
    assert pmacro["idxHist"]["SP500"]["rows"][-1] == ["2026-12-15", close] and close == 6893.46
    out, meta, lines = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL)
    assert meta["usPxDate"] == "2026-12-15"                                       # 하루 뒤로 가지 않아요
    assert meta["usSrc"]["idx"] == {"v": 1, "src": "prev", "d": "2026-12-15", "close": close, "from": PUB, "bars": [50, 50], "chk": 5}
    assert len(out) == 50 and all(r.get("d1") is not None and "pxd" not in r for r in out)   # 모든 종목이 그날 종가 (잘리지 않음)
    ih = F.idx_hist(meta["_index"])
    assert ih["asOf"] == meta["usPxDate"] and ih["rows"][-1] == ["2026-12-15", close]       # 관문 '지수 이력' 의 마지막 줄 = usPxDate
    assert ih["rows"][:-1] == pmacro["idxHist"]["SP500"]["rows"][len(pmacro["idxHist"]["SP500"]["rows"]) - len(ih["rows"]):-1]
    hit = [x for x in lines if x.startswith(LINE_OK)]
    assert hit == [LINE_OK + "6,893.46 를 썼어요 · 그날 봉이 있는 미국 종목 50 / 50 (100.0% · 98% 이상) · 앞 거래일 5일 종가가 야후와 같아요 "
                   f"(직전 발행본 {PUB} · usSrc.idx)"], lines
    assert any("미국 기준일(S&P500 마지막 봉) 2026-12-15" in x for x in lines)
    # 예전 길 (표 · 직전 macro.json 없음): 미국 기준일이 12-14 로 하루 뒤 — 이 PR 이 고치는 모양
    out0, meta0, lines0 = run_us(tmp_path, monkeypatch, series, syms, prev, None, None, tag="b")
    assert meta0["usPxDate"] == "2026-12-14" and "idx" not in meta0["usSrc"] and not any("S&P 500 종가" in x for x in lines0)


def test_exactly_98_percent_of_stocks_with_the_bar_is_enough(tmp_path, monkeypatch):
    syms, series = world(missing=1)                                               # 49 / 50 = 98%
    prev, pmacro = prev_pair(series, syms)
    out, meta, lines = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL)
    assert meta["usPxDate"] == "2026-12-15" and meta["usSrc"]["idx"]["bars"] == [49, 50]
    assert any(x.startswith(LINE_OK) and "49 / 50 (98.0% · 98% 이상)" in x for x in lines), lines
    assert F.US_IDX_PREV_BARS_PCT == 98.0 == V.US_D1_COVER


# ── 조건이 맞지 않으면 예전 그대로 ─────────────────────────────
def test_a_day_never_published_behaves_exactly_as_before(tmp_path, monkeypatch):
    syms, series = world()
    prev, pmacro = prev_pair(series, syms, upto=dt.date(2026, 12, 14))            # 직전 발행본은 12-14 까지 (12-15 는 아직)
    new = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, tag="a")
    old = run_us(tmp_path, monkeypatch, series, syms, prev, None, None, tag="b")
    assert new[1]["usPxDate"] == "2026-12-14" and "idx" not in new[1]["usSrc"]
    same_files(new[:2], old[:2])
    assert [x for x in new[2] if x.startswith(LINE_NO)] == [
        LINE_NO + "직전 발행본의 미국 기준일 2026-12-14 이 그날이 아님 · 직전 발행본 macro.json idxHist.SP500 의 마지막 줄이 그날이 아님) — 미국 "
        "기준일은 야후의 마지막 봉 2026-12-14 그대로예요 (예전처럼)"], new[2]


def test_under_98_percent_of_stocks_with_the_bar_behaves_exactly_as_before(tmp_path, monkeypatch):
    syms, series = world(missing=2)                                               # 48 / 50 = 96%
    prev, pmacro = prev_pair(series, syms)
    new = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, tag="a")
    old = run_us(tmp_path, monkeypatch, series, syms, prev, None, None, tag="b")
    assert new[1]["usPxDate"] == "2026-12-14" and "idx" not in new[1]["usSrc"]
    same_files(new[:2], old[:2])
    assert any(x.startswith(LINE_NO) and "그날 봉이 있는 미국 종목 48 / 50 (96.0% · 98% 미만)" in x for x in new[2]), new[2]


@pytest.mark.parametrize("break_it, why", [
    ("value", "앞 거래일 종가가 야후와 다름: 2026-12-14 발행본 "),
    ("pub", "data.json · macro.json 의 발행 시각이 달라 같은 발행본인지 모름"),
    ("asof", "직전 발행본 macro.json idxHist.SP500 의 마지막 줄이 그날이 아님"),
    ("zero", "직전 발행본의 그날 종가를 읽을 수 없음 (0)"),
])
def test_a_previous_publish_that_does_not_check_out_is_not_used(tmp_path, monkeypatch, break_it, why):
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    rows = pmacro["idxHist"]["SP500"]["rows"]
    if break_it == "value":
        rows[-2][1] += 0.02                                                       # 앞 거래일 종가가 2센트 다름
    elif break_it == "pub":
        pmacro["publishedAt"] = "2026-12-15T06:40:00+09:00"                       # 다른 발행본의 macro.json
    elif break_it == "asof":
        pmacro["idxHist"]["SP500"]["asOf"] = "2026-12-14"
    else:
        rows[-1][1] = 0
    new = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, tag="a")
    old = run_us(tmp_path, monkeypatch, series, syms, prev, None, None, tag="b")
    assert new[1]["usPxDate"] == "2026-12-14" and "idx" not in new[1]["usSrc"]
    same_files(new[:2], old[:2])
    assert any(x.startswith(LINE_NO) and why in x for x in new[2]), new[2]


@pytest.mark.parametrize("blank, why", [
    ((D, dt.date(2026, 12, 14)), "야후에 그 앞 거래일 2026-12-14 종가도 없음 (마지막 봉 2026-12-11)"),
    ((D, dt.date(2026, 12, 14), dt.date(2026, 12, 11)), "야후에 그 앞 거래일 2026-12-14 종가도 없음 (마지막 봉 2026-12-10)"),
    ((D, dt.date(2026, 12, 10)), "앞 거래일 종가를 야후와 맞춰 본 날이 4일 (5일보다 적음)"),
])
def test_yahoo_blank_on_more_than_the_one_day_behaves_exactly_as_before(tmp_path, monkeypatch, blank, why):
    """리뷰 12-17 (S1): 야후가 그날과 그 앞 거래일까지 비우거나, 맞춰 볼 앞 다섯 줄 중 하나가 비면 이어 쓰지 않아요 — 이어 쓰면 지수 이력에
    구멍이 난 채 (12-10, 12-11, 12-15 처럼) 발행돼요. 예전처럼 미국 기준일은 야후의 마지막 봉이고, 까닭을 크게 남겨요."""
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    new = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, blank_spx=blank, tag="a")
    old = run_us(tmp_path, monkeypatch, series, syms, prev, None, None, blank_spx=blank, tag="b")
    assert "idx" not in new[1]["usSrc"]
    assert new[1]["usPxDate"] == old[1]["usPxDate"] != D.isoformat()
    same_files(new[:2], old[:2])
    assert any(x.startswith(LINE_NO) and why in x for x in new[2]), new[2]


def test_the_session_before_a_table_edge_is_not_judged():
    """그 앞 거래일을 표로 판단할 수 없으면 (표가 그날부터 시작) 이어 쓰지 않아요."""
    spx, data_, syms, prev, pmacro = pure_world(D)
    edge = dict(HOL, start=D)
    out, rec, line = F.us_index_prev(spx, D, edge, prev, pmacro, data_, syms)
    assert out is spx and rec is None and "그 앞 미국 거래일을 휴장일 표로 판단할 수 없음" in line


def test_one_cent_of_rounding_still_checks_out(tmp_path, monkeypatch):
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    pmacro["idxHist"]["SP500"]["rows"][-2][1] += 0.004                            # 반올림 차이 (1센트 안)
    _out, meta, _lines = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL)
    assert meta["usPxDate"] == "2026-12-15" and meta["usSrc"]["idx"]["chk"] == 5


# ── 순수 함수: 휴장일 · 표 · 오류 ─────────────────────────────
def pure_world(day, prev_day=None, all_bars=True):
    syms, series = world(n_syms=20, day=day)
    spx = F.cut_at(series["_spx"].drop(pd.Timestamp(day)) if pd.Timestamp(day) in series["_spx"].index else series["_spx"], day)
    data = multi(series, syms)
    prev, pmacro = prev_pair(series, syms, upto=prev_day or day)
    return spx, data, syms, prev, pmacro


def test_last_session_follows_the_holiday_table():
    assert F.us_last_session(dt.date(2026, 12, 15), HOL) == dt.date(2026, 12, 15)
    assert F.us_last_session(dt.date(2026, 12, 19), HOL) == dt.date(2026, 12, 18)          # 토요일 → 금요일
    assert F.us_last_session(dt.date(2026, 11, 26), HOL) == dt.date(2026, 11, 25)          # 추수감사절 → 수요일
    assert F.us_last_session(dt.date(2026, 12, 26), HOL) == dt.date(2026, 12, 24)          # 성탄절 (금) 다음 토요일 → 목요일
    assert F.us_last_session(dt.date(2028, 1, 4), HOL) is None                              # 표가 덮지 않는 날: 판단하지 않아요
    assert F.us_last_session(dt.date(2026, 12, 15), {"KR": {}, "US": {}, "start": None, "end": None}) is None   # 표를 읽지 못한 날 (main)
    assert F.us_last_session(dt.date(2026, 12, 15), None) is None


@pytest.mark.parametrize("last_ok, yahoo_last", [(dt.date(2026, 11, 26), dt.date(2026, 11, 25)),      # 추수감사절
                                                 (dt.date(2026, 12, 25), dt.date(2026, 12, 24))])     # 성탄절
def test_a_real_us_holiday_never_reuses_anything(last_ok, yahoo_last):
    """휴장일에는 야후에 그날 봉이 없는 게 맞아요 — 직전 발행본이 (있을 수 없는) 그날 줄을 갖고 있고 종목마다 그날 봉이 있어도 쓰지 않아요."""
    syms, series = world(n_syms=20, day=yahoo_last)
    spx = F.cut_at(series["_spx"], last_ok)
    data_ = multi(series, syms)
    for t in syms:                                                                # 있을 수 없는 휴장일 봉까지 줘 봐요
        data_.loc[pd.Timestamp(last_ok), (t, "Close")] = 100.0
    prev = {"usPxDate": last_ok.isoformat(), "publishedAt": PUB}
    pmacro = {"publishedAt": PUB, "idxHist": {"SP500": {"asOf": last_ok.isoformat(),
                                                        "rows": F.idx_hist(spx)["rows"] + [[last_ok.isoformat(), 7000.0]]}}}
    out, rec, line = F.us_index_prev(spx, last_ok, HOL, prev, pmacro, data_.sort_index(), syms)
    assert out is spx and rec is None and line is None


def test_a_day_the_table_does_not_cover_is_not_judged():
    spx, data_, syms, prev, pmacro = pure_world(D)
    no_table = {"KR": {}, "US": {}, "start": None, "end": None}
    out, rec, line = F.us_index_prev(spx, D, no_table, prev, pmacro, data_, syms)
    assert out is spx and rec is None
    assert line.startswith("  !! 야후 S&P 500 마지막 봉 2026-12-14 이 평일 규칙의 마지막 날 2026-12-15 보다 앞인데, 휴장일 표가") and "쓰지 않아요" in line
    # 보통 날 (야후에 그날 종가가 있어요): 아무 말도 하지 않아요
    full = F.cut_at(world(n_syms=20)[1]["_spx"], D)
    assert F.us_index_prev(full, D, no_table, prev, pmacro, data_, syms) == (full, None, None)
    assert F.us_index_prev(full, D, HOL, prev, pmacro, data_, syms) == (full, None, None)


def test_the_pure_step_never_changes_its_input_and_errors_keep_the_old_path(monkeypatch):
    spx, data_, syms, prev, pmacro = pure_world(D)
    before = spx.copy()
    out, rec, line = F.us_index_prev(spx, D, HOL, prev, pmacro, data_, syms)
    assert spx.equals(before) and out is not spx and out.index[-1].date() == D and rec["src"] == "prev"
    assert F.us_data_date(out, D) == D and F.us_data_date(spx, D) == dt.date(2026, 12, 14)

    def boom(*a, **k):
        raise RuntimeError("x")
    monkeypatch.setattr(F, "us_day_bars", boom)
    out2, rec2, line2 = F.us_index_prev_safe(spx, D, HOL, prev, pmacro, data_, syms)
    assert out2 is spx and rec2 is None
    assert line2.startswith("  !! 야후 S&P 500 종가 빈 칸 확인이 오류로 멈췄어요 (RuntimeError: x)") and "예전 그대로" in line2


def test_bar_count_reads_only_finite_positive_closes_of_that_day():
    syms, series = world(n_syms=6)
    series["S01"] = series["S01"].copy()
    series["S01"].iloc[-1] = 0.0                                                  # 0 은 빈 칸으로
    series["S02"] = series["S02"].copy()
    series["S02"].iloc[-1] = np.inf
    data_ = multi(series, syms[:5])                                               # S05 는 다운로드에 없음
    assert F.us_day_bars(data_, syms, D) == (3, 1)
    assert F.us_day_bars(data_, syms, dt.date(2026, 12, 16)) == (0, 1)            # 그날 봉이 없는 날


# ── 관문 'S&P 500 종가 출처' (경고만) ────────────────────────────
def rows_of(cur):
    import fixture_data as FX
    rep = V.run_checks(cur, None, None, dt.date(2026, 10, 31), mode="publish", count_between=lambda a, b: 1,
                       sessions={"dates": [dt.date(2026, 10, d) for d in (13, 14, 15, 16, 17, 20, 21, 22, 23, 26, 27, 28, 29, 30)],
                                 "src": "시험"},
                       now=dt.datetime(2026, 10, 31, 11, 0, tzinfo=V.KST), hilo=FX.hilo_of(cur, V.MUST))
    return rep


OWN = {"v": 1, "max": 5, "n": 0, "codes": [], "same": [], "from": {}, "newer": [], "split": [], "unconf": 0, "why": {}, "drop": {},
       "dropEx": [], "bad": {"n": 0, "rows": []}, "aged": []}


def test_the_gate_row_warns_only_and_changes_nothing_else():
    import fixture_data as FX
    cur, _prev, _final = FX.good_pair()
    cur["data"]["usSrc"] = {"v": 1, "own": copy.deepcopy(OWN)}
    base = rows_of(copy.deepcopy(cur))
    last = cur["macro"]["idxHist"]["SP500"]["rows"][-1]
    assert last[0] == cur["data"]["usPxDate"] == "2026-10-30"
    cur["data"]["usSrc"]["idx"] = {"v": 1, "src": "prev", "d": "2026-10-30", "close": last[1], "from": "2026-10-31T06:40:00+09:00",
                                   "bars": [790, 801], "chk": 5}
    rep = rows_of(cur)
    b = {r[0]: r for r in base.rows}
    r = {x[0]: x for x in rep.rows}
    assert b[V.US_IDX_SRC_ROW][1:] == ("야후", "야후 ^GSPC 종가가 아니면 경고 (직전 발행본의 같은 날 종가를 다시 쓴 날 · 실패 없음)", "PASS")
    assert r[V.US_IDX_SRC_ROW][3] == "WARN"
    assert r[V.US_IDX_SRC_ROW][1] == (f"직전 발행본의 같은 날 종가 (2026-10-30 · {last[1]:,.2f} · 발행 2026-10-31T06:40:00+09:00) · 그날 봉이 있는 "
                                      "미국 종목 790 / 801 · 앞 거래일 5일 야후와 같음")
    assert {k: v for k, v in r.items() if k != V.US_IDX_SRC_ROW} == {k: v for k, v in b.items() if k != V.US_IDX_SRC_ROW}   # 다른 줄은 그대로
    assert r["지수 이력 (KOSPI·S&P500 3년)"][3] == "PASS"                         # 마지막 줄 = usPxDate (그대로 실패할 수 있는 줄)
    assert [x[0] for x in rep.failed] == [x[0] for x in base.failed]


@pytest.mark.parametrize("idx, has", [
    ("x", "usSrc.idx 모양이 잘못됨"),
    ({"v": 1, "src": "naver", "d": "2026-10-30", "close": 1.0, "bars": [1, 1]}, "usSrc.idx 모양이 잘못됨"),
    ({"v": 1, "src": "prev", "d": "2026-10-30", "close": 0, "bars": [1, 1]}, "usSrc.idx 모양이 잘못됨"),
    ({"v": 1, "src": "prev", "d": "어제", "close": 1.0, "bars": [1, 1]}, "usSrc.idx 모양이 잘못됨"),
    ({"v": 1, "src": "prev", "d": "2026-10-30", "close": 1.0, "bars": [1]}, "usSrc.idx 모양이 잘못됨"),
    ({"v": 1, "src": "prev", "d": "2026-10-29", "close": 5386.5, "bars": [1, 1]}, "그런데 그날이 usPxDate (2026-10-30) 가 아님"),
    ({"v": 1, "src": "prev", "d": "2026-10-30", "close": 5390.0, "bars": [1, 1]}, "그런데 macro.json idxHist.SP500 의 그날 줄이 그 종가가 아님"),
])
def test_the_gate_row_names_what_is_odd_and_still_only_warns(idx, has):
    data = {"usPxDate": "2026-10-30", "usSrc": {"v": 1, "own": OWN, "idx": idx}}
    macro = {"idxHist": {"SP500": {"asOf": "2026-10-30", "rows": [["2026-10-29", 5386.5], ["2026-10-30", 5387.0]]}}}
    rep = V.Report()
    V.check_us_idx_src(rep, data, macro)
    assert len(rep.rows) == 1 and rep.rows[0][0] == V.US_IDX_SRC_ROW and rep.rows[0][3] == "WARN" and has in rep.rows[0][1], rep.rows
    assert not rep.failed


def test_the_gate_row_cannot_stop_the_gate(monkeypatch):
    import fixture_data as FX
    cur, _prev, _final = FX.good_pair()

    def boom(*a, **k):
        raise KeyError("x")
    monkeypatch.setattr(V, "check_us_idx_src", boom)
    rep = rows_of(cur)
    row = next(r for r in rep.rows if r[0] == V.US_IDX_SRC_ROW)
    assert row[3] == "WARN" and row[1].startswith("확인하다 오류 (KeyError")


def test_the_field_is_documented_for_data_json():
    assert "idx (2026-12-17 · 있을 때만 · 없으면 야후)" in F.UNITS["usSrc"] and "us_index_prev" in F.UNITS["usSrc"]
