# -*- coding: utf-8 -*-
"""2026-12-24: 미국 d1 은 그 전 미국 거래일(P) 종가 대비 (fetch_data.us_d1_pick · us_index_gap · 관문 '미국 그 전 거래일 종가' 줄).

12-24 아침 야후가 12-22 일봉의 종가를 모든 미국 종목과 ^GSPC 에서 비웠어요. _yf_close 가 빈 줄을 버려 us_d1 이 12-23 ÷ 12-21 (이틀 치) 을 d1 으로
냈고 (AAPL 0.12 · 하루는 +0.26), macro.json idxHist.SP500 에서 12-22 줄이 빠져 앱의 S&P 500 하루 변화도 이틀 치였어요. 여기서 보는 것 (네트워크
없음 · 더한 시험만):
- 12-24 의 모양: 야후가 P 를 비움 · 직전 발행본이 P 를 발행 → 모든 종목 d1 = D ÷ 직전 발행본의 P 종가 − 1 (하루 변화) · usSrc.d1Prev · 지수 이력이
  P 줄을 지켜요 (앱의 S&P 500 하루 변화도 하루 치)
- 맞춰 보기 다름 (가격 · 배당락 · 분할) · 직전 발행본이 없거나 다른 날 · 그 종목이 없음 → 그 종목은 예전 그대로 (야후의 그 전 봉 대비 · 여러 날
  변화 · 행이 예전 코드와 칸 하나까지 같아요) · 이름과 까닭을 usSrc.d1Prev.old · 로그 · 관문 경고에 (그날 빼는 것은 Jack 의 결정을 기다려요)
- 같은 기준일 다시 돈 실행 · 휴장일 사이 (추수감사절) · 표가 덮지 않는 날 · 보통 날 (파일이 칸 하나까지 같아요)
- 관문 줄은 경고만 (실패 없음 · 보통 날 통과)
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
D = dt.date(2026, 12, 23)                     # 12-24 아침의 미국 기준일 (수)
P = dt.date(2026, 12, 22)                     # 그 전 미국 거래일 (화) — 야후가 비운 날
Q = dt.date(2026, 12, 21)                     # P 앞 미국 거래일 (월)
PUB = "2026-12-23T06:40:54+09:00"             # P 를 발행한 아침 (data.json · macro.json 이 같은 시각)
NO_TABLE = {"KR": {}, "US": {}, "start": None, "end": None}


def us_days(end, n=520):
    days = pd.bdate_range(end - dt.timedelta(days=n), end)
    return days[[d.date() not in HOL["US"] for d in days]]


def walk(days, seed, last):
    rnd = np.random.default_rng(seed)
    s = pd.Series(np.exp(np.cumsum(rnd.normal(0, 0.01, len(days)))), index=days)
    return s * last / float(s.iloc[-1])


def world(n_syms=20, day=D):
    """야후가 비우기 전의 진짜 시계열 (그날까지) — _spx 와 종목들."""
    days = us_days(day)
    syms = [f"S{i:02d}" for i in range(n_syms)]
    series = {"_spx": walk(days, 1, 7378.44)}
    for i, t in enumerate(syms):
        series[t] = walk(days, 10 + i, 40.0 + 17.0 * i)
    return syms, series


def frame(series, syms, blank=None, divs=None):
    """yf.download(group_by='ticker', actions=True) 모양 · blank {티커: [날짜]} 는 그날 줄을 모두 빈 값으로 (12-24 의 모양) · divs {티커: {날짜: 금액}}."""
    cols = {}
    for t in syms:
        if t not in series:
            continue
        c = series[t].copy()
        dv = pd.Series(0.0, index=c.index)
        sp = pd.Series(0.0, index=c.index)
        for d, a in ((divs or {}).get(t) or {}).items():
            dv[pd.Timestamp(d)] = a
        for d in (blank or {}).get(t) or []:
            c[pd.Timestamp(d)] = np.nan
            dv[pd.Timestamp(d)] = np.nan
            sp[pd.Timestamp(d)] = np.nan
        cols[(t, "Close")], cols[(t, "Dividends")], cols[(t, "Stock Splits")] = c, dv, sp
    return pd.DataFrame(cols)


def fake_yf(series, blank=None, divs=None):
    spx = series["_spx"].copy()
    for d in (blank or {}).get("_spx") or []:
        spx[pd.Timestamp(d)] = np.nan

    def download(tickers, **kw):
        if isinstance(tickers, str):
            return pd.DataFrame({"Close": spx if "GSPC" in tickers else pd.Series(1400.0, index=spx.index)})
        return frame(series, tickers, blank, divs)

    class Ticker:
        def __init__(self, t):
            self.t = t

        def get_info(self):
            return {"shortName": self.t + " Co", "longName": self.t + " Inc.", "quoteType": "EQUITY", "sector": "Technology",
                    "industry": "Software", "financialCurrency": "USD", "currency": "USD", "trailingPE": 20.0, "priceToBook": 4.0,
                    "marketCap": 1e11, "averageVolume": 1e6, "country": "United States"}
    return types.SimpleNamespace(download=download, Ticker=Ticker)


def close(series, t, d):
    return float(series[t][pd.Timestamp(d)])


def prev_pair(series, syms, upto=P, before=Q, pub=PUB):
    """upto 를 발행한 직전 발행본 (그날 야후가 비우기 전): 가격 = upto 종가 (센트) · d1 = upto ÷ before (소수 둘째 자리) · 지수 이력은 idx_hist 그대로."""
    data = {"pxDate": upto.isoformat(), "usPxDate": upto.isoformat(), "publishedAt": pub,
            "stocks": [{"t": t, "cls": "us", "price": round(close(series, t, upto), 2),
                        "d1": round((close(series, t, upto) / close(series, t, before) - 1) * 100, 2)} for t in syms]}
    macro = {"publishedAt": pub, "idxHist": {"SP500": F.idx_hist(F.cut_at(series["_spx"], upto))}}
    return data, macro


def run_us(tmp_path, monkeypatch, series, syms, prev, prev_macro, hol, blank=None, divs=None, last_ok=D, tag="a"):
    monkeypatch.setitem(sys.modules, "yfinance", fake_yf(series, blank, divs))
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
    """두 실행의 미국 행과 기록이 칸 하나까지 같은지 (지수 시계열도)."""
    (oa, ma), (ob, mb) = a, b
    ia, ib = ma.pop("_index"), mb.pop("_index")
    try:
        assert ia.equals(ib)
        assert json.dumps([oa, ma], sort_keys=True, default=str) == json.dumps([ob, mb], sort_keys=True, default=str)
    finally:
        ma["_index"], mb["_index"] = ia, ib


def all_blank(syms, day=P):
    return {t: [day] for t in list(syms) + ["_spx"]}


def by_t(out):
    return {r["t"]: r for r in out}


def one_day(series, t, d=D, p=P):
    return round((close(series, t, d) / close(series, t, p) - 1) * 100, 2)


def line_of(lines, head="  !! 미국 d1: 그 전 거래일("):
    hit = [x for x in lines if x.startswith(head)]
    assert len(hit) <= 1, hit
    return hit[0] if hit else None


def old_d1(series, t, before, d=D):
    """예전 코드의 d1: 야후의 기준일 봉 ÷ 그 전 봉 (빈 날을 건너뛴 여러 날 변화)."""
    return round((close(series, t, d) / close(series, t, before) - 1) * 100, 2)


def old_rows(tmp_path, monkeypatch, series, syms, prev, blank=None, divs=None, last_ok=D):
    """같은 야후 · 같은 직전 발행본을 예전 길 (휴장일 표 없음 · 이 PR 의 단계가 하나도 일하지 않아요) 로 → {티커: 행}."""
    out, _meta, _lines = run_us(tmp_path, monkeypatch, series, syms, prev, None, None, blank=blank, divs=divs, last_ok=last_ok, tag="old")
    return by_t(out)


def kept_old(got, old, names):
    """names 의 행이 예전 코드의 행과 칸 하나까지 같아요 (예전 d1 그대로 · 빠지지 않음)."""
    for t in names:
        assert t in got and got[t] == old[t], t


# ── 12-24 의 모양 ─────────────────────────────────────────────
def test_the_12_24_shape_gives_every_stock_its_one_day_change_from_the_previous_publish(tmp_path, monkeypatch):
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    out, meta, lines = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, blank=all_blank(syms))
    assert meta["usPxDate"] == D.isoformat()
    got = by_t(out)
    assert sorted(got) == sorted(syms) and all("pxd" not in r for r in out)
    for t in syms:
        want = round((close(series, t, D) / round(close(series, t, P), 2) - 1) * 100, 2)
        assert got[t]["d1"] == want, t                                             # D ÷ 직전 발행본의 P 종가 − 1
        assert abs(got[t]["d1"] - one_day(series, t)) <= 0.011, t                  # = 진짜 하루 변화 (반올림 안)
    rec = meta["usSrc"]["d1Prev"]
    assert rec == {"v": 1, "P": "2026-12-22", "d": "2026-12-23", "from": PUB, "pd": "2026-12-22", "n": 20, "a": 20, "b": 0, "c": 0, "old": []}
    ln = line_of(lines)
    assert ln == ("  !! 미국 d1: 그 전 거래일(2026-12-22) 야후 종가 빈 칸 20 → 직전 발행본 종가로 계산 20 · 확인하지 못해 예전 방식(여러 날 변화) "
                  f"그대로 0: 맞춰 보기 다름 0 · 직전 발행본에 쓸 값이 없음 0 — 직전 발행본 {PUB} (미국 기준일 2026-12-22) · 까닭 없음 · usSrc.d1Prev"), lines
    # 지수 이력: 직전 발행본의 P 줄을 지켜요 → 앱의 S&P 500 하루 변화 (마지막 두 줄) 가 하루 치
    ih = F.idx_hist(meta["_index"])
    p_row = pmacro["idxHist"]["SP500"]["rows"][-1]
    assert p_row[0] == "2026-12-22" and p_row in ih["rows"] and ih["rows"][-2] == p_row and ih["rows"][-1][0] == "2026-12-23"
    true_pct = (close(series, "_spx", D) / close(series, "_spx", P) - 1) * 100
    assert abs((ih["rows"][-1][1] / ih["rows"][-2][1] - 1) * 100 - true_pct) < 0.001
    assert ih["rows"][:-1] == pmacro["idxHist"]["SP500"]["rows"][len(pmacro["idxHist"]["SP500"]["rows"]) - len(ih["rows"]) + 1:]
    assert meta["usSrc"]["idxGap"] == {"v": 1, "rows": [p_row], "left": [], "from": PUB}
    assert any(x.startswith("  !! 야후 S&P 500 일봉에 직전 발행본이 실은 미국 거래일 1일이 비어 있어요 → 직전 발행본의 값으로 다시 넣음 1 (2026-12-22 ")
               for x in lines), lines
    # 예전 길 (표 없음): 그 전 봉(12-21) 대비 — 이 PR 이 고치는 이틀 치 변화 · 지수 이력에 구멍
    out0, meta0, lines0 = run_us(tmp_path, monkeypatch, series, syms, prev, None, None, blank=all_blank(syms), tag="b")
    assert by_t(out0)["S03"]["d1"] == round((close(series, "S03", D) / close(series, "S03", Q) - 1) * 100, 2)
    assert "d1Prev" not in meta0["usSrc"] and "idxGap" not in meta0["usSrc"]
    assert "2026-12-22" not in [r[0] for r in F.idx_hist(meta0["_index"])["rows"]]
    assert line_of(lines0, "  !! 미국 d1: 2026-12-23 앞의 미국 거래일을 정할 수 없어요") is not None


def test_only_the_stocks_yahoo_blanked_are_touched(tmp_path, monkeypatch):
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    blank = {"S02": [P], "S07": [P]}
    out, meta, _lines = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, blank=blank)
    got = by_t(out)
    for t in syms:
        if t in blank:
            assert got[t]["d1"] == round((close(series, t, D) / round(close(series, t, P), 2) - 1) * 100, 2)
        else:
            assert got[t]["d1"] == one_day(series, t)                              # 야후의 P 봉 그대로 (예전과 같아요)
    assert {k: meta["usSrc"]["d1Prev"][k] for k in ("n", "a", "b", "c")} == {"n": 2, "a": 2, "b": 0, "c": 0}
    assert "idxGap" not in meta["usSrc"]                                           # ^GSPC 는 P 가 있어요


# ── 맞춰 보기 다름 → 예전 그대로 (이름을 크게) ───────────────────────
def test_a_cross_check_mismatch_keeps_the_old_d1_and_names_the_stock(tmp_path, monkeypatch):
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    pb = {s["t"]: s for s in prev["stocks"]}
    pb["S03"]["price"] = round(pb["S03"]["price"] * 1.01, 2)                      # 직전 발행본의 가격이 1% 다름 (기준이 다름)
    pb["S05"]["d1"] = round(pb["S05"]["d1"] + 0.3, 2)                             # 직전 발행본이 다른 날과 견줌
    out, meta, lines = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, blank=all_blank(syms))
    got = by_t(out)
    assert sorted(got) == sorted(syms)                                             # 아무것도 빠지지 않아요
    kept_old(got, old_rows(tmp_path, monkeypatch, series, syms, prev, blank=all_blank(syms)), ["S03", "S05"])
    assert got["S03"]["d1"] == old_d1(series, "S03", Q) and got["S05"]["d1"] == old_d1(series, "S05", Q)   # 12-23 ÷ 12-21 (예전 그대로)
    rec = meta["usSrc"]["d1Prev"]
    assert {k: rec[k] for k in ("n", "a", "b", "c")} == {"n": 20, "a": 18, "b": 2, "c": 0}
    assert rec["old"] == [["S03", "chk", "diff"], ["S05", "chk", "diff"]]
    ln = line_of(lines)
    assert "확인하지 못해 예전 방식(여러 날 변화) 그대로 2: 맞춰 보기 다름 2 (S03(diff), S05(diff)) · 직전 발행본에 쓸 값이 없음 0 —" in ln, ln
    assert "까닭 diff 맞춰 보기 다름 (직전 발행본과 야후의 기준이 다름) 2 · usSrc.d1Prev" in ln, ln


def test_an_ex_dividend_day_on_d_is_caught_by_the_action_column_or_the_price(tmp_path, monkeypatch):
    """야후 수정 종가는 배당락일(D)에 그 앞 종가를 모두 줄여요 — 직전 발행본과 기준이 달라 쓰지 않아요 (배당 칸에 있으면 act, 없으면 값이 달라 diff)."""
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    adj = dict(series)
    for t in ("S04", "S06"):
        s = series[t].copy()
        s[s.index < pd.Timestamp(D)] *= 0.99                                     # 배당 1% (야후가 그 앞을 모두 줄임)
        adj[t] = s
    out, meta, _lines = run_us(tmp_path, monkeypatch, adj, syms, prev, pmacro, HOL, blank=all_blank(syms),
                               divs={"S04": {D: 0.5}})                            # S04 만 배당 칸에 그날 배당이 있어요
    got = by_t(out)
    kept_old(got, old_rows(tmp_path, monkeypatch, adj, syms, prev, blank=all_blank(syms), divs={"S04": {D: 0.5}}), ["S04", "S06"])
    assert meta["usSrc"]["d1Prev"]["old"] == [["S04", "chk", "act"], ["S06", "chk", "diff"]] and len(got) == 20


def test_yahoo_blank_on_the_day_before_too_keeps_the_old_d1(tmp_path, monkeypatch):
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    blank = all_blank(syms)
    blank["S01"] = [Q, P]                                                         # 그 앞 거래일 종가도 없어 맞춰 볼 수 없어요
    out, meta, _lines = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, blank=blank)
    got = by_t(out)
    kept_old(got, old_rows(tmp_path, monkeypatch, series, syms, prev, blank=blank), ["S01"])
    assert got["S01"]["d1"] == old_d1(series, "S01", dt.date(2026, 12, 18))       # 12-23 ÷ 12-18 (사흘 치 · 예전 그대로)
    assert meta["usSrc"]["d1Prev"]["old"] == [["S01", "chk", "noQ"]]


# ── 직전 발행본이 없거나 다른 날 · 그 종목이 없음 → 예전 그대로 (이름을 크게) ─────────
@pytest.mark.parametrize("which", ["none", "older", "newer_no_record"])
def test_no_usable_previous_publish_keeps_the_old_d1_of_the_blanked_stocks(tmp_path, monkeypatch, which):
    syms, series = world()
    if which == "none":
        prev, pmacro = None, None
    elif which == "older":
        prev, pmacro = prev_pair(series, syms, upto=Q, before=dt.date(2026, 12, 18))   # 직전 발행본이 P 앞 (P 를 발행하지 않음)
    else:
        prev, pmacro = prev_pair(series, syms, upto=D, before=P)                  # 같은 기준일인데 그 기록(usSrc.d1Prev)이 없음 (예전 코드의 발행본)
    blank = {t: [P] for t in ("S02", "S09", "S11")}
    out, meta, lines = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, blank=blank)
    got = by_t(out)
    assert sorted(got) == sorted(syms)
    kept_old(got, old_rows(tmp_path, monkeypatch, series, syms, prev, blank=blank), syms)   # 모든 행이 예전 코드와 같아요
    assert all(got[t]["d1"] == (old_d1(series, t, Q) if t in blank else one_day(series, t)) for t in got)
    rec = meta["usSrc"]["d1Prev"]
    assert {k: rec[k] for k in ("n", "a", "b", "c")} == {"n": 3, "a": 0, "b": 0, "c": 3}
    assert rec["old"] == [["S02", "none", "prev"], ["S09", "none", "prev"], ["S11", "none", "prev"]]
    assert "그대로 3: 맞춰 보기 다름 0 · 직전 발행본에 쓸 값이 없음 3 (S02(prev), S09(prev), S11(prev)) —" in line_of(lines)


def test_a_stock_the_previous_publish_cannot_vouch_for_keeps_the_old_d1(tmp_path, monkeypatch):
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    prev["stocks"] = [s for s in prev["stocks"] if s["t"] != "S04"]               # 새로 들어온 종목 (12-24 의 LNG)
    pb = {s["t"]: s for s in prev["stocks"]}
    pb["S06"]["pxd"] = "2026-12-19"                                                # 직전 발행본에서 자기 날짜 가격
    pb["S07"]["pxc"] = True
    pb["S08"].pop("d1")                                                            # d1 이 없어 맞춰 볼 수 없음
    pb["S10"]["price"] = 0
    out, meta, _lines = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, blank=all_blank(syms))
    kept_old(by_t(out), old_rows(tmp_path, monkeypatch, series, syms, prev, blank=all_blank(syms)), ["S04", "S06", "S07", "S08", "S10"])
    assert meta["usSrc"]["d1Prev"]["old"] == [["S04", "none", "abs"], ["S06", "none", "pxd"], ["S07", "none", "pxc"],
                                              ["S08", "none", "d1"], ["S10", "none", "px"]]
    assert meta["usSrc"]["d1Prev"]["a"] == 15


# ── 같은 기준일 다시 돈 실행 ─────────────────────────────────
def test_a_rerun_on_the_same_us_day_keeps_the_d1_the_first_run_published(tmp_path, monkeypatch):
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    out1, meta1, _l1 = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, blank=all_blank(syms), tag="a")
    pub2 = "2026-12-24T06:40:58+09:00"
    prev2 = {"pxDate": D.isoformat(), "usPxDate": D.isoformat(), "publishedAt": pub2, "stocks": copy.deepcopy(out1),
             "usSrc": copy.deepcopy({k: v for k, v in meta1["usSrc"].items()})}
    pmacro2 = {"publishedAt": pub2, "idxHist": {"SP500": F.idx_hist(meta1["_index"])}}
    out2, meta2, lines2 = run_us(tmp_path, monkeypatch, series, syms, prev2, pmacro2, HOL, blank=all_blank(syms), tag="b")
    assert [(r["t"], r["d1"], r["price"]) for r in out2] == [(r["t"], r["d1"], r["price"]) for r in out1]
    rec = meta2["usSrc"]["d1Prev"]
    assert rec["same"] is True and {k: rec[k] for k in ("n", "a", "b", "c")} == {"n": 20, "a": 20, "b": 0, "c": 0}
    assert "같은 기준일 직전 발행본의 d1 그대로 20" in line_of(lines2)
    assert "2026-12-22" in [r[0] for r in F.idx_hist(meta2["_index"])["rows"]]    # 지수 이력의 P 줄도 이어져요
    # 그 기록이 다른 P 를 말하거나 old 목록이 b + c 개가 아니면 쓰지 않아요 (그 종목들은 예전 그대로)
    blank3 = {t: [P] for t in ("S01", "S02")}
    for bad in ({"P": "2026-12-18"}, {"b": 1}, {"old": None}):
        prev3 = copy.deepcopy(prev2)
        prev3["usSrc"]["d1Prev"].update(bad)
        out3, meta3, _l3 = run_us(tmp_path, monkeypatch, series, syms, prev3, pmacro2, HOL, blank=blank3, tag="c")
        assert sorted(by_t(out3)) == sorted(syms) and all(by_t(out3)[t]["d1"] == old_d1(series, t, Q) for t in blank3), bad
        assert meta3["usSrc"]["d1Prev"]["old"] == [["S01", "none", "prev"], ["S02", "none", "prev"]] and "same" not in meta3["usSrc"]["d1Prev"]


def test_a_rerun_does_not_pass_off_a_kept_old_d1_as_checked(tmp_path, monkeypatch):
    """첫 실행이 확인하지 못해 예전 d1 (여러 날 변화) 로 둔 종목은, 같은 기준일 다시 돈 실행이 '직전 발행본의 d1 그대로' 로 세지 않아요 (old)."""
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    pb = {s["t"]: s for s in prev["stocks"]}
    pb["S03"]["price"] = round(pb["S03"]["price"] * 1.01, 2)
    prev["stocks"] = [s for s in prev["stocks"] if s["t"] != "S04"]
    out1, meta1, _l1 = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, blank=all_blank(syms), tag="a")
    assert meta1["usSrc"]["d1Prev"]["old"] == [["S03", "chk", "diff"], ["S04", "none", "abs"]]
    pub2 = "2026-12-24T06:40:58+09:00"
    prev2 = {"pxDate": D.isoformat(), "usPxDate": D.isoformat(), "publishedAt": pub2, "stocks": copy.deepcopy(out1),
             "usSrc": copy.deepcopy(meta1["usSrc"])}
    pmacro2 = {"publishedAt": pub2, "idxHist": {"SP500": F.idx_hist(meta1["_index"])}}
    out2, meta2, lines2 = run_us(tmp_path, monkeypatch, series, syms, prev2, pmacro2, HOL, blank=all_blank(syms), tag="b")
    assert [(r["t"], r["d1"]) for r in out2] == [(r["t"], r["d1"]) for r in out1]
    rec = meta2["usSrc"]["d1Prev"]
    assert rec["same"] is True and {k: rec[k] for k in ("n", "a", "b", "c")} == {"n": 20, "a": 18, "b": 0, "c": 2}
    assert rec["old"] == [["S03", "none", "old"], ["S04", "none", "old"]]
    assert "(S03(old), S04(old))" in line_of(lines2)


def test_the_live_12_24_shape_publishes_exactly_what_main_would(tmp_path, monkeypatch):
    """12-24 오늘의 모양: 직전 발행본이 이미 기준일 D (예전 코드 · 기록 없음) 인데 야후가 P 를 비움 — 확인할 수 없어 모든 종목이 예전 그대로예요.
    빠지는 종목이 없어 관문의 미국 종목 수 줄이 볼 것이 달라지지 않아요 (발행을 멈추지 않아요)."""
    syms, series = world()
    prev, _pm = prev_pair(series, syms, upto=D, before=P)
    pmacro = {"publishedAt": PUB, "idxHist": {"SP500": F.idx_hist(F.cut_at(series["_spx"], D).drop(pd.Timestamp(P)))}}   # 그 발행본도 P 줄이 없어요
    out, meta, lines = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, blank=all_blank(syms), tag="a")
    old = run_us(tmp_path, monkeypatch, series, syms, prev, None, None, blank=all_blank(syms), tag="b")
    assert out == old[0]                                                           # 행이 칸 하나까지 예전 코드와 같아요
    assert meta["usSrc"]["d1Prev"]["c"] == 20 and all(x[1:] == ["none", "prev"] for x in meta["usSrc"]["d1Prev"]["old"])
    assert "idxGap" not in meta["usSrc"] and meta["_index"].equals(old[1]["_index"])   # 그 발행본에도 없는 날은 만들지 않아요
    assert "직전 발행본에 쓸 값이 없음 20 (S00(prev), S01(prev)" in line_of(lines)


# ── 휴장일 사이 · 표가 덮지 않는 날 · 보통 날 ───────────────────────
def test_a_holiday_between_is_an_ordinary_day(tmp_path, monkeypatch):
    """추수감사절 (11-26) 다음 날 11-27: 그 전 미국 거래일은 표로 11-25 — 야후의 그 전 봉도 11-25 라 예전 그대로예요 (기록 없음)."""
    d0, p0 = dt.date(2026, 11, 27), dt.date(2026, 11, 25)
    assert F.us_last_session(d0 - dt.timedelta(days=1), HOL) == p0
    syms, series = world(day=d0)
    assert pd.Timestamp("2026-11-26") not in series["S00"].index
    prev, pmacro = prev_pair(series, syms, upto=p0, before=dt.date(2026, 11, 24))
    new = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, last_ok=d0, tag="a")
    old = run_us(tmp_path, monkeypatch, series, syms, prev, None, None, last_ok=d0, tag="b")
    assert "d1Prev" not in new[1]["usSrc"] and "idxGap" not in new[1]["usSrc"]
    assert all(r["d1"] == one_day(series, r["t"], d0, p0) for r in new[0])
    same_files(new[:2], old[:2])
    assert line_of(new[2]) is None
    # 그날 야후가 11-25 를 비우면: 그 앞 거래일은 11-24 (맞춰 봄) — 직전 발행본의 11-25 종가로
    out, meta, _lines = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, blank=all_blank(syms, p0), last_ok=d0, tag="c")
    assert meta["usSrc"]["d1Prev"]["P"] == "2026-11-25" and meta["usSrc"]["d1Prev"]["a"] == 20
    assert all(r["d1"] == round((close(series, r["t"], d0) / round(close(series, r["t"], p0), 2) - 1) * 100, 2) for r in out)


def test_a_day_the_table_does_not_cover_behaves_as_before_and_says_so(tmp_path, monkeypatch):
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    new = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, NO_TABLE, blank=all_blank(syms), tag="a")
    old = run_us(tmp_path, monkeypatch, series, syms, prev, None, None, blank=all_blank(syms), tag="b")
    same_files(new[:2], old[:2])
    assert line_of(new[2], "  !! 미국 d1: 2026-12-23 앞의 미국 거래일을 정할 수 없어요 (휴장일 표가 그 앞을 덮지 않거나 읽지 못함) → 예전처럼") is not None


def test_an_ordinary_day_is_the_same_file_key_for_key(tmp_path, monkeypatch):
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    new = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, tag="a")
    old = run_us(tmp_path, monkeypatch, series, syms, prev, None, None, tag="b")
    same_files(new[:2], old[:2])
    assert "d1Prev" not in new[1]["usSrc"] and "idxGap" not in new[1]["usSrc"]
    assert all(r["d1"] == one_day(series, r["t"]) for r in new[0])
    assert not any("미국 d1:" in x or "S&P 500 일봉에" in x for x in new[2])
    assert F.us_d1_prev_rec(F.us_d1_prev_ctx(prev, D, HOL), {"fill": [], "same": [], "chk": [], "none": []}) is None


def test_a_stock_with_its_own_date_is_not_touched(tmp_path, monkeypatch):
    syms, series = world()
    prev, pmacro = prev_pair(series, syms)
    blank = all_blank(syms)
    blank["S12"] = [P, D]                                                         # 기준일 봉도 없음 → 예전처럼 자기 날짜 · 마지막 확인 종가 길
    out, meta, _lines = run_us(tmp_path, monkeypatch, series, syms, prev, pmacro, HOL, blank=blank)
    rec = meta["usSrc"]["d1Prev"]
    assert rec["n"] == 19 and "S12" not in [x[0] for x in rec["old"]]
    s12 = by_t(out).get("S12")
    assert s12 is None or s12.get("d1") is None


# ── 순수 함수 ─────────────────────────────────────────────────
def ctx_for(prev, d=D, hol=HOL):
    return F.us_d1_prev_ctx(prev, d, hol)


def test_the_rounding_of_the_previous_publish_always_checks_out():
    """직전 발행본은 가격을 센트로, d1 을 소수 둘째 자리로 반올림해요 — 그 차이만으로는 맞춰 보기가 다르다고 하지 않아요 (가격 1달러 ~ 5,000달러)."""
    rnd = np.random.default_rng(7)
    idx = pd.DatetimeIndex([pd.Timestamp(Q), pd.Timestamp(D)])
    n = 0
    for _ in range(4000):
        q = float(np.exp(rnd.uniform(0, np.log(5000))))
        p = q * float(np.exp(rnd.normal(0, 0.03)))
        d = p * float(np.exp(rnd.normal(0, 0.03)))
        prev = {"usPxDate": P.isoformat(), "publishedAt": PUB,
                "stocks": [{"t": "X", "cls": "us", "price": round(p, 2), "d1": round((p / q - 1) * 100, 2)}]}
        d1, kind, why = F.us_d1_pick(pd.Series([q, d], index=idx), D, ctx_for(prev), "X")
        assert kind == "fill" and why is None, (q, p, d)
        assert abs(d1 - (d / p - 1) * 100) <= 0.005 + (d / p) * 0.5 / round(p, 2) + 1e-9, (q, p, d, d1)   # 센트 반올림만큼
        n += 1
    assert n == 4000


def test_a_small_dividend_moves_the_check_past_its_tolerance():
    idx = pd.DatetimeIndex([pd.Timestamp(Q), pd.Timestamp(D)])
    prev = {"usPxDate": P.isoformat(), "stocks": [{"t": "X", "cls": "us", "price": 50.4, "d1": 0.8}]}
    q = 50.4 / 1.008
    assert F.us_d1_pick(pd.Series([q, 51.0], index=idx), D, ctx_for(prev), "X") == (round((51.0 / 50.4 - 1) * 100, 2), "fill", None)
    px = pd.Series([q * 0.999, 51.0], index=idx)
    assert F.us_d1_pick(px, D, ctx_for(prev), "X") == (F.us_d1(px, D), "chk", "diff")                      # 배당 0.1% → 예전 d1
    px = pd.Series([q, 51.0], index=idx)
    assert F.us_d1_pick(px, D, ctx_for(prev), "X", acts=lambda: True) == (F.us_d1(px, D), "chk", "act")


def test_the_pick_keeps_the_old_path_whenever_the_bar_before_is_the_previous_session():
    idx = pd.DatetimeIndex([pd.Timestamp(Q), pd.Timestamp(P), pd.Timestamp(D)])
    px = pd.Series([10.0, 11.0, 12.1], index=idx)
    for prev in (None, {}, {"usPxDate": "2026-12-01"}):
        assert F.us_d1_pick(px, D, ctx_for(prev), "X") == (F.us_d1(px, D), None, None) == (10.0, None, None)
    assert F.us_d1_pick(px.iloc[:2], D, ctx_for(None), "X") == (None, None, None)          # 마지막 봉이 기준일이 아님 (자기 날짜)
    assert F.us_d1_pick(px.iloc[-1:], D, ctx_for(None), "X") == (None, None, None)
    assert F.us_d1_pick(px.drop(pd.Timestamp(P)), D, ctx_for(None, hol=NO_TABLE), "X") == (21.0, None, None)   # 표가 없으면 예전 그대로


def test_the_context_knows_the_previous_sessions_from_the_table():
    c = ctx_for({"usPxDate": "2026-12-22", "publishedAt": PUB, "stocks": [{"t": "A", "cls": "us"}, {"t": "B", "cls": "kr"}]})
    assert (c["P"], c["Q"], c["mode"], c["from"], sorted(c["by"])) == (P, Q, "prev", PUB, ["A"])
    assert F.us_d1_prev_ctx(None, dt.date(2026, 12, 28), HOL)["P"] == dt.date(2026, 12, 24)    # 성탄절 (금) 을 건너요
    assert F.us_d1_prev_ctx(None, dt.date(2026, 11, 27), HOL)["Q"] == dt.date(2026, 11, 24)
    assert ctx_for({"usPxDate": "2026-12-23"})["mode"] is None                                  # 같은 날인데 기록 없음
    rec = {"P": "2026-12-22", "d": "2026-12-23", "b": 1, "c": 1, "old": [["A", "chk", "diff"], ["B", "none", "abs"]]}
    c = ctx_for({"usPxDate": "2026-12-23", "usSrc": {"d1Prev": rec}})
    assert c["mode"] == "same" and c["old"] == {"A", "B"}
    for bad in ({"old": [["A", "chk", "diff"]]}, {"old": None}, {"b": None}, {"P": "2026-12-21"}):
        assert ctx_for({"usPxDate": "2026-12-23", "usSrc": {"d1Prev": {**rec, **bad}}})["mode"] is None, bad
    assert ctx_for(None, hol=NO_TABLE)["P"] is None and ctx_for(None, hol=None)["P"] is None


def test_errors_in_the_gap_path_keep_the_old_d1_of_that_stock(monkeypatch):
    idx = pd.DatetimeIndex([pd.Timestamp(Q), pd.Timestamp(D)])
    prev = {"usPxDate": P.isoformat(), "stocks": [{"t": "X", "cls": "us", "price": 10.0, "d1": 1.0}]}

    def boom(*a, **k):
        raise RuntimeError("x")
    monkeypatch.setattr(F, "us_acts_between", boom)
    px = pd.Series([9.9, 10.5], index=idx)
    assert F.us_d1_pick_safe(px, D, ctx_for(prev), "X", None) == (F.us_d1(px, D), "chk", "err") and F.us_d1(px, D) == 6.06


# ── 지수 이력 (순수 함수) ─────────────────────────────────────
def spx_world():
    syms, series = world(n_syms=1)
    spx = F.cut_at(series["_spx"], D)
    _prev, pmacro = prev_pair(series, syms)
    return spx, {"publishedAt": PUB}, pmacro


def test_the_index_history_keeps_a_published_row_yahoo_blanks():
    spx, prev, pmacro = spx_world()
    y = spx.drop(pd.Timestamp(P))
    before = y.copy()
    out, rec, line = F.us_index_gap(y, D, HOL, prev, pmacro)
    assert y.equals(before) and out is not y
    p_row = pmacro["idxHist"]["SP500"]["rows"][-1]
    assert rec == {"v": 1, "rows": [p_row], "left": [], "from": PUB} and p_row[0] == "2026-12-22"
    assert F.idx_hist(out)["rows"][-2:] == [p_row, [D.isoformat(), round(float(spx.iloc[-1]), 2)]]
    assert F.us_index_gap(spx, D, HOL, prev, pmacro) == (spx, None, None)          # 보통 날: 아무것도 하지 않아요


@pytest.mark.parametrize("break_it, why", [
    ("cent", "앞 5줄 중 야후와 1센트 안으로 같은 줄 4"),
    ("pub", "data.json · macro.json 의 발행 시각이 달라 같은 발행본인지 모름"),
    ("zero", "직전 발행본의 값을 읽을 수 없음"),
    ("two", "앞 5줄 중 야후와 1센트 안으로 같은 줄 4"),
])
def test_a_gap_row_that_does_not_check_out_is_not_put_back(break_it, why):
    spx, prev, pmacro = spx_world()
    y = spx.drop(pd.Timestamp(P))
    rows = pmacro["idxHist"]["SP500"]["rows"]
    if break_it == "cent":
        rows[-3][1] = round(rows[-3][1] + 0.02, 2)
    elif break_it == "pub":
        prev = {"publishedAt": "2026-12-22T06:40:00+09:00"}
    elif break_it == "zero":
        rows[-1][1] = 0
    else:
        y = y.drop(pd.Timestamp("2026-12-18"))                                    # 야후가 이틀 비움 → 늦은 날은 앞 줄이 모자라요
    out, rec, line = F.us_index_gap(y, D, HOL, prev, pmacro)
    assert any(d == "2026-12-22" and why in w for d, w in rec["left"]), rec
    assert "2026-12-22" not in [r[0] for r in rec["rows"]]
    assert line.startswith("  !! 야후 S&P 500 일봉에 직전 발행본이 실은 미국 거래일")


def test_a_row_on_a_table_holiday_is_never_put_back():
    """직전 발행본에 (있을 수 없는) 휴장일 줄이 있어도 다시 넣지 않아요 — 휴장일 표가 미국 거래일이라고 하는 날만."""
    spx, prev, pmacro = spx_world()
    rows = pmacro["idxHist"]["SP500"]["rows"]
    rows.append(["2026-11-26", 7000.0])                                           # 추수감사절
    rows.sort()
    out, rec, line = F.us_index_gap(spx, D, HOL, prev, pmacro)
    assert out is spx and rec == {"v": 1, "rows": [], "left": [["2026-11-26", "휴장일 표로 미국 거래일이 아님"]], "from": PUB}
    assert "넣지 못함 1 (2026-11-26: 휴장일 표로 미국 거래일이 아님)" in line


def test_the_index_gap_waits_when_yahoo_is_behind_and_has_a_cap():
    spx, prev, pmacro = spx_world()
    y = spx.drop([pd.Timestamp(P), pd.Timestamp(D), pd.Timestamp("2026-12-17")])   # 야후의 마지막 봉이 12-21 (기준일이 하루 뒤로 가는 날)
    out, rec, line = F.us_index_gap(y, D, HOL, prev, pmacro)
    assert out is y and rec is None and line == ("  !! 야후 S&P 500 일봉에 직전 발행본이 실은 날 1일이 비어 있어요 (2026-12-17) → 다시 넣지 않아요 "
                                                 "(야후의 마지막 봉 2026-12-21 이 마지막 끝난 미국 거래일 2026-12-23 이 아님 · 예전 그대로)")
    many = spx.drop([pd.Timestamp(x) for x in ("2026-11-02", "2026-11-09", "2026-11-16", "2026-11-23", "2026-11-30", "2026-12-07")])
    out, rec, line = F.us_index_gap(many, D, HOL, prev, pmacro)
    assert out is many and rec["rows"] == [] and len(rec["left"]) == 6 and all("6일 (5일 넘음)" in w for _d, w in rec["left"])
    assert F.us_index_gap_safe(None, D, HOL, prev, pmacro)[2].startswith("  !! S&P 500 지수 이력의 빈 날 확인이 오류로 멈췄어요")


# ── 관문 '미국 그 전 거래일 종가' (경고만) ─────────────────────────
def rows_of(cur):
    import fixture_data as FX
    return V.run_checks(cur, None, None, dt.date(2026, 10, 31), mode="publish", count_between=lambda a, b: 1,
                        sessions={"dates": [dt.date(2026, 10, d) for d in (13, 14, 15, 16, 17, 20, 21, 22, 23, 26, 27, 28, 29, 30)],
                                  "src": "시험"},
                        now=dt.datetime(2026, 10, 31, 11, 0, tzinfo=V.KST), hilo=FX.hilo_of(cur, V.MUST))


OWN = {"v": 1, "max": 5, "n": 0, "codes": [], "same": [], "from": {}, "newer": [], "split": [], "unconf": 0, "why": {}, "drop": {},
       "dropEx": [], "bad": {"n": 0, "rows": []}, "aged": []}


def test_the_gate_row_passes_on_an_ordinary_day_and_only_warns_otherwise():
    import fixture_data as FX
    cur, _prev, _final = FX.good_pair()
    cur["data"]["usSrc"] = {"v": 1, "own": copy.deepcopy(OWN)}
    base = rows_of(copy.deepcopy(cur))
    b = {r[0]: r for r in base.rows}
    assert b[V.US_D1_PREV_ROW][1] == "없음 (야후에 그 전 거래일 종가가 있어요)" and b[V.US_D1_PREV_ROW][3] == "PASS"
    rows = cur["macro"]["idxHist"]["SP500"]["rows"]
    cur["data"]["usSrc"]["d1Prev"] = {"v": 1, "P": "2026-10-29", "d": "2026-10-30", "from": "2026-10-30T06:40:00+09:00", "pd": "2026-10-29",
                                      "n": 600, "a": 598, "b": 1, "c": 1, "old": [["ZZZA", "chk", "diff"], ["ZZZB", "none", "abs"]]}
    cur["data"]["usSrc"]["idxGap"] = {"v": 1, "rows": [rows[-2]], "left": [], "from": "2026-10-30T06:40:00+09:00"}
    rep = rows_of(cur)
    r = {x[0]: x for x in rep.rows}
    assert r[V.US_D1_PREV_ROW][3] == "WARN"
    assert r[V.US_D1_PREV_ROW][1] == (
        "그 전 거래일 2026-10-29 야후 종가 빈 칸 600 → 직전 발행본 종가로 계산 598 · 그 전 거래일 종가를 확인하지 못해 예전 방식(여러 날 변화) "
        "그대로: 2 — ZZZA (chk · diff), ZZZB (none · abs) (맞춰 보기 다름 1 · 쓸 값이 없음 1) · 직전 발행본 2026-10-30T06:40:00+09:00 (미국 "
        "기준일 2026-10-29) · S&P 500 지수 이력의 빈 날에 "
        f"직전 발행본 값을 다시 넣음 1 ({rows[-2][0]} {rows[-2][1]:,.2f}) · 직전 발행본 2026-10-30T06:40:00+09:00")
    assert {k: v for k, v in r.items() if k != V.US_D1_PREV_ROW} == {k: v for k, v in b.items() if k != V.US_D1_PREV_ROW}   # 다른 줄은 그대로
    assert [x[0] for x in rep.failed] == [x[0] for x in base.failed]
    assert rep.details[-1] == ("그 전 미국 거래일 종가를 확인하지 못해 예전 방식(여러 날 변화) 그대로인 미국 종목 (usSrc.d1Prev.old)",
                               ["ZZZA (chk · diff)", "ZZZB (none · abs)"])


@pytest.mark.parametrize("src, has", [
    ({"d1Prev": "x"}, "usSrc.d1Prev 모양이 잘못됨"),
    ({"d1Prev": {"P": "2026-10-29", "d": "2026-10-30", "n": 3, "a": 1, "b": 1, "c": 0, "old": [["A", "chk", "diff"]]}}, "usSrc.d1Prev 모양이 잘못됨"),
    ({"d1Prev": {"P": "2026-10-30", "d": "2026-10-30", "n": 0, "a": 0, "b": 0, "c": 0, "old": []}}, "usSrc.d1Prev 모양이 잘못됨"),
    ({"d1Prev": {"P": "2026-10-29", "d": "2026-10-30", "n": 2, "a": 0, "b": 1, "c": 1, "old": [["AAPL", "chk", "diff"]]}},
     "usSrc.d1Prev 모양이 잘못됨"),                                          # old 가 b + c 개가 아님
    ({"d1Prev": {"P": "2026-10-29", "d": "2026-10-30", "n": 1, "a": 0, "b": 1, "c": 0, "old": [["AAPL", "drop", "diff"]]}},
     "usSrc.d1Prev 모양이 잘못됨"),
    ({"d1Prev": {"P": "2026-10-29", "d": "2026-10-30", "n": 1, "a": 0, "b": 1, "c": 0, "old": [["AAPL", "chk", "diff"]]}},
     "그대로: 1 — AAPL (chk · diff) (맞춰 보기 다름 1 · 쓸 값이 없음 0)"),
    ({"d1Prev": {"P": "2026-10-28", "d": "2026-10-29", "n": 1, "a": 1, "b": 0, "c": 0, "old": []}}, "그런데 기록의 미국 기준일 2026-10-29 이"),
    ({"idxGap": {"rows": "x", "left": []}}, "usSrc.idxGap 모양이 잘못됨"),
    ({"idxGap": {"rows": [["2026-10-29", 5390.0]], "left": []}}, "그런데 macro.json idxHist.SP500 에 그 줄이 그 값으로 없음: 2026-10-29"),
])
def test_the_gate_row_names_what_is_odd_and_still_only_warns(src, has):
    data = {"usPxDate": "2026-10-30", "usSrc": {"v": 1, "own": OWN, **src}, "stocks": [{"t": "AAPL", "cls": "us"}]}
    macro = {"idxHist": {"SP500": {"asOf": "2026-10-30", "rows": [["2026-10-29", 5386.5], ["2026-10-30", 5387.0]]}}}
    rep = V.Report()
    V.check_us_d1_prev(rep, data, macro)
    assert len(rep.rows) == 1 and rep.rows[0][0] == V.US_D1_PREV_ROW and rep.rows[0][3] == "WARN" and has in rep.rows[0][1], rep.rows
    assert not rep.failed


def test_the_gate_row_cannot_stop_the_gate(monkeypatch):
    import fixture_data as FX
    cur, _prev, _final = FX.good_pair()

    def boom(*a, **k):
        raise KeyError("x")
    monkeypatch.setattr(V, "check_us_d1_prev", boom)
    rep = rows_of(cur)
    row = next(r for r in rep.rows if r[0] == V.US_D1_PREV_ROW)
    assert row[3] == "WARN" and row[1].startswith("확인하다 오류 (KeyError")


def test_the_fields_are_documented_for_data_json():
    assert "d1Prev (2026-12-24 · 있을 때만" in F.UNITS["usSrc"] and "us_d1_pick" in F.UNITS["usSrc"]
    assert "idxGap (2026-12-24 · 있을 때만)" in F.UNITS["usSrc"] and "us_index_gap" in F.UNITS["usSrc"]
    assert "미국은 그 전 미국 거래일 종가 대비" in F.UNITS["d1"]
    assert set(F.US_D1_PREV_WHY) >= {"abs", "pxd", "pxc", "px", "d1", "prev", "old", "noQ", "diff", "act", "err"}
    assert "old [[티커, chk|none" in F.UNITS["usSrc"] and "예전 d1 (야후의 그 전 봉 대비 · 여러 날 변화) 그대로인 수" in F.UNITS["usSrc"]
    assert "확인하지 못한 종목은 예전처럼 야후의 그 전 봉 대비 (여러 날 변화)" in F.UNITS["d1"]
