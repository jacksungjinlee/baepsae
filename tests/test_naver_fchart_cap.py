"""네이버 일봉 요청 크기 (2026-12-30 밤 KST): 네이버가 count 3,001 이상을 HTTP 403 으로 막기 시작했어요.
FinanceDataReader 0.9.202 는 국내 일봉을 늘 count=6,000 으로 물어 2,500종목이 모두 비었어요 (dry run 52768704702).
fetch_data.fdr_naver_cap() 은 그 라이브러리의 국내 일봉 함수를 같은 결과를 내는 _naver_fchart_reader 로 바꿔 끼우고,
묻는 봉 수를 시작일부터 오늘까지 평일 + 여유로 줄여요 (3,000 이하). 네트워크 없이 가짜 응답으로 확인해요."""
import datetime as dt
import sys

import pandas as pd
import pytest

sys.path.insert(0, ".")
import fetch_data as F  # noqa: E402

nd = pytest.importorskip("FinanceDataReader.naver.data")


def _xml(rows):
    items = "\n".join(f'\t\t\t\t<item data="{d}|{o}|{h}|{l}|{c}|{v}" />' for d, o, h, l, c, v in rows)
    return f'<?xml version="1.0" encoding="EUC-KR" ?>\n<protocol>\n\t<chartdata symbol="005930" name="삼성전자" count="5" timeframe="day" precision="0" origintime="19900103">\n{items}\n\t</chartdata>\n</protocol>'


ROWS = [("20261222", 177000, 186000, 177500, 177600, 14124846), ("20261223", 180600, 185700, 179100, 182300, 16117509),
        ("20261224", 184100, 185000, 181600, 183900, 12222643), ("20261228", 180800, 182600, 178500, 179100, 19618779),
        ("20261229", 179000, 181800, 178300, 180400, 14275270), ("20261230", 177300, 177600, 175100, 176500, 10969439)]


class _Resp:
    def __init__(self, text, status=200):
        self.text, self.status_code = text, status


def _fake_get(calls, status=200, rows=ROWS):
    def get(url, params=None, timeout=None, **kw):
        calls.append({"url": url, "params": dict(params or {}), "timeout": timeout})
        return _Resp(_xml(rows) if status == 200 else "", status)
    return get


def test_count_covers_start_with_pad_and_never_over_3000():
    today = dt.date(2026, 12, 30)                                    # 수요일
    assert F.naver_fchart_count(today, today) == 1 + F.NAVER_FCHART_PAD
    assert F.naver_fchart_count(dt.date(2026, 12, 26), today) == 3 + F.NAVER_FCHART_PAD    # 토요일 → 28 · 29 · 30
    assert F.naver_fchart_count("2026-12-28", today) == 3 + F.NAVER_FCHART_PAD
    three_y = today - dt.timedelta(days=int(365.25 * F.YEARS) + 40)  # fetch_data 의 국내 시계열 시작일
    n = F.naver_fchart_count(three_y, today)
    assert 780 < n <= 900 and n <= F.NAVER_FCHART_MAX
    assert F.naver_fchart_count(dt.date(1990, 1, 1), today) == F.NAVER_FCHART_MAX == 3000
    assert F.naver_fchart_count(None, today) == F.NAVER_FCHART_MAX
    assert F.naver_fchart_count(pd.Timestamp("2026-12-29"), today) == 2 + F.NAVER_FCHART_PAD


def test_reader_matches_library_output_and_asks_small_count(monkeypatch):
    lib_calls, our_calls = [], []
    monkeypatch.setattr(nd.requests, "get", lambda url, **kw: (lib_calls.append(url), _Resp(_xml(ROWS)))[1])
    start, end = pd.Timestamp("2026-12-23"), pd.Timestamp("2026-12-29")
    want = F._FDR_NAVER["orig"](  "005930", start, end) if F._FDR_NAVER["orig"] else nd._naver_data_reader("005930", start, end)
    assert "count=6000" in lib_calls[0]
    monkeypatch.setattr(F.requests, "get", _fake_get(our_calls))
    got = F._naver_fchart_reader("005930", start, end)
    pd.testing.assert_frame_equal(got, want)
    assert list(got.columns) == ["Open", "High", "Low", "Close", "Volume", "Change"]
    assert [d.strftime("%Y%m%d") for d in got.index] == ["20261223", "20261224", "20261228", "20261229"]
    p = our_calls[0]["params"]
    assert our_calls[0]["url"] == F.NAVER_FCHART_URL and p["symbol"] == "005930" and p["timeframe"] == "day"
    assert 1 <= p["count"] <= F.NAVER_FCHART_MAX and our_calls[0]["timeout"] == F.NAVER_FCHART_TIMEOUT


def test_reader_raises_with_status_when_naver_refuses(monkeypatch):
    calls = []
    monkeypatch.setattr(F.requests, "get", _fake_get(calls, status=403))
    with pytest.raises(RuntimeError, match="HTTP 403"):
        F._naver_fchart_reader("005930", pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-29"))


def test_reader_empty_answer_is_an_empty_table_like_the_library(monkeypatch, capsys):
    monkeypatch.setattr(F.requests, "get", _fake_get([], rows=[]))
    got = F._naver_fchart_reader("999999", pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-29"))
    assert got.empty and "invalid symbol or has no data" in capsys.readouterr().out


def test_cap_swaps_the_library_function_once_and_datareader_uses_it(monkeypatch):
    monkeypatch.setitem(F._FDR_NAVER, "done", False)
    orig = nd._naver_data_reader if nd._naver_data_reader is not F._naver_fchart_reader else F._FDR_NAVER["orig"]
    monkeypatch.setattr(nd, "_naver_data_reader", orig)
    logs = []
    monkeypatch.setattr(F, "log", lambda *a: logs.append(" ".join(map(str, a))))
    assert F.fdr_naver_cap() is True and F.fdr_naver_cap() is True
    assert nd._naver_data_reader is F._naver_fchart_reader and F._FDR_NAVER["orig"] is orig
    assert sum("네이버 일봉" in m for m in logs) == 1
    import FinanceDataReader as fdr
    calls = []
    monkeypatch.setattr(F.requests, "get", _fake_get(calls))
    px = fdr.DataReader("005930", dt.date(2026, 12, 23), dt.date(2026, 12, 29))["Close"].dropna()
    assert list(px) == [182300, 183900, 179100, 180400]
    assert len(calls) == 1 and calls[0]["params"]["count"] <= F.NAVER_FCHART_MAX


def test_cap_without_the_real_library_says_so_loudly(monkeypatch):
    import types
    monkeypatch.setitem(F._FDR_NAVER, "done", False)
    monkeypatch.setitem(sys.modules, "FinanceDataReader", types.ModuleType("FinanceDataReader"))
    monkeypatch.setitem(sys.modules, "FinanceDataReader.naver", None)
    monkeypatch.setitem(sys.modules, "FinanceDataReader.naver.data", None)
    logs = []
    monkeypatch.setattr(F, "log", lambda *a: logs.append(" ".join(map(str, a))))
    assert F.fdr_naver_cap() is False
    assert any(m.lstrip().startswith("!!") and "네이버 일봉" in m for m in logs)


def test_long_start_is_counted_loudly(monkeypatch):
    monkeypatch.setitem(F._FDR_NAVER, "long", 0)
    monkeypatch.setattr(F.requests, "get", _fake_get([]))
    assert F.fdr_naver_cap_note() is None
    F._naver_fchart_reader("005930", pd.Timestamp("1990-01-01"), pd.Timestamp("2026-12-29"))
    note = F.fdr_naver_cap_note()
    assert note and note.lstrip().startswith("!!") and "1건" in note


def test_both_korean_series_call_sites_install_the_cap():
    import inspect
    assert "fdr_naver_cap()" in inspect.getsource(F.kr_fund_series)
    assert "fdr_naver_cap()" in inspect.getsource(F.fetch_korea)
