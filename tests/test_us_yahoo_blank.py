# -*- coding: utf-8 -*-
"""US 실적 tab: ROE and 영업이익률 left blank because Yahoo sent no value (Jack's 12-17 answers, question 6).

The US 실적 tab shows 영업이익률 and ROE from Yahoo's details (fetch_data.apply_us_info). When Yahoo sends no value for one, the card
just left it out. Now:
- the daily run lists the fields Yahoo sent no value for at all (missing, null or not a number) in data.json yNo, in the order roe ·
  opm · debt; never a value it dropped as out of range, never a 0 % 영업이익률 with no revenue (us_info_cuts): those are blank for another
  reason; company shares only; cleared every time the details are applied; the run log counts them per field;
- the app shows Jack's line 「{names} 자료를 받지 못해 비워 두었어요.」 once on that tab, with the blank names joined by "·" in the order
  ROE · 영업이익률 (company.js usYahooNoOf): only a figure that is blank on the tab and listed in yNo; never for a company whose statements
  are not in dollars (fcur), never a ROE whose equity is below 0 (qeq), never an ETF or fund. 차입금 비율 is not on that tab.
Fixture data only (no stock or day of real data is needed).
"""
import json
import os
import shutil
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402
import test_us_small_groups as T  # noqa: E402  (its fixture-data Node harness: bundle, page renderer)

LINE = "{names} 자료를 받지 못해 비워 두었어요."                 # Jack, 2026-12-17 (question 6), verbatim
ROE = "ROE 자료를 받지 못해 비워 두었어요."                       # his example
BOTH = "ROE·영업이익률 자료를 받지 못해 비워 두었어요."             # his example
read, run, node = T.read, T.run, T.node


@pytest.fixture(autouse=True, scope="module")
def cleanup():
    yield
    if "p" in T._B:
        shutil.rmtree(T._B.pop("p"), ignore_errors=True)


def info(**kw):
    i = {"shortName": "Example Co", "returnOnEquity": 0.21, "operatingMargins": 0.15, "debtToEquity": 45.0, "revenueGrowth": 0.05,
         "totalRevenue": 1e9, "priceToBook": 3.0, "trailingPE": 20.0, "marketCap": 1e10, "quoteType": "EQUITY"}
    for k, v in kw.items():
        if v is ...:
            i.pop(k, None)
        else:
            i[k] = v
    return i


def apply(i, **rec):
    r = {"t": "EX", "cls": "us", "price": 10.0, "etf": False, **rec}
    assert F.apply_us_info(r, i, 10.0, 1400.0)
    return r


# ── the pipeline mark ──
def test_fields_yahoo_sent_no_value_for_are_listed_in_order():
    assert "yNo" not in apply(info())
    assert apply(info(returnOnEquity=...))["yNo"] == ["roe"]                      # missing
    assert apply(info(returnOnEquity=None))["yNo"] == ["roe"]                     # null
    assert apply(info(returnOnEquity=float("nan")))["yNo"] == ["roe"]             # not a number
    r = apply(info(debtToEquity=..., operatingMargins=None, returnOnEquity=...))
    assert r["yNo"] == ["roe", "opm", "debt"] and "roe" not in r and "opm" not in r and "debt" not in r
    assert apply(info(debtToEquity=...))["yNo"] == ["debt"]
    assert apply(info(revenueGrowth=..., trailingPE=..., priceToBook=...)).get("yNo") is None   # only ROE · 영업이익률 · 차입금 비율


def test_values_dropped_or_cut_are_never_listed():
    # sent, but out of range: dropped (blank for that reason, not because Yahoo sent nothing)
    for kw in ({"returnOnEquity": 26.8}, {"returnOnEquity": -7.6}, {"operatingMargins": -12.0}, {"debtToEquity": 2500.0},
               {"debtToEquity": 0.0}):
        r = apply(info(**kw))
        k = {"returnOnEquity": "roe", "operatingMargins": "opm", "debtToEquity": "debt"}[next(iter(kw))]
        assert k not in r and "yNo" not in r, (kw, r)
    r = apply(info(operatingMargins=0.0, totalRevenue=0))                         # a 0 % with no revenue: us_info_cuts
    assert "opm" not in r and "yNo" not in r


def test_never_on_an_etf_or_fund_and_cleared_when_applied_again():
    for rec, i in (({"etf": True}, info(returnOnEquity=...)), ({"fund": True}, info(returnOnEquity=...)),
                   ({}, info(returnOnEquity=..., quoteType="ETF")), ({}, info(returnOnEquity=..., quoteType="MUTUALFUND"))):
        assert "yNo" not in apply(i, **rec), (rec, i.get("quoteType"))
    r = apply(info(returnOnEquity=...))
    assert r["yNo"] == ["roe"]
    assert F.apply_us_info(r, info(), 10.0, 1400.0) and "yNo" not in r and r["roe"] == 21.0
    # a company whose statements are not in dollars is marked like any other (the app leaves its line out: fcur)
    r = apply(info(returnOnEquity=..., financialCurrency="CNY"))
    assert r.get("fcur") == "CNY" and r["yNo"] == ["roe"]


def test_the_log_line_counts_each_field_even_at_zero():
    rows = [{"t": "A", "yNo": ["roe"]}, {"t": "B", "yNo": ["roe", "opm", "debt"]}, {"t": "C"}, {"t": "D", "yNo": ["debt"]},
            {"t": "E", "etf": True, "yNo": ["roe"]}]
    line = F.us_yno_line(rows)
    assert line.startswith("· 야후가 값을 보내지 않은 칸 (data.json yNo): ROE 2 · 영업이익률 1 · 차입금 비율 2 — "), line
    assert F.us_yno_line([]).startswith("· 야후가 값을 보내지 않은 칸 (data.json yNo): ROE 0 · 영업이익률 0 · 차입금 비율 0 — ")


def test_the_daily_run_logs_it_once_the_details_are_applied():
    src = read("fetch_data.py")
    a = src.index("if a is None or a > US_INFO_MAX_AGE_DAYS or not apply_us_info(rec, cache[rec[\"t\"]][\"info\"]")
    b = src.index("    save_us_info(cache)\n    log(us_yno_line(out))")
    assert a < b and src.count("log(us_yno_line(") == 1
    assert "yNo" in F.UNITS and "야후가 값을 아예 보내지 않은 칸" in F.UNITS["yNo"]


def test_the_mark_reaches_data_json_as_plain_text():
    r = apply(info(returnOnEquity=..., operatingMargins=None))
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "data.json")
        F.write_json(p, {"stocks": [r]})
        with open(p, encoding="utf-8") as f:
            assert json.load(f)["stocks"][0]["yNo"] == ["roe", "opm"]


# ── the app (run in Node, on the fixture data) ──
# US: the first two US company shares of the fixture (by ticker) with 영업이익률, ROE and a revenue growth figure; the line is made to
# show by blanking a figure and listing it in yNo, as the daily run would.
SCENE = (
    "const US = DATA0.stocks.filter((s) => s.cls === 'us' && E.isStockLike(s) && s.roe != null && s.opm != null && s.g3 != null)"
    ".map((s) => s.t).sort();\n"
    "const UA = US[0], UB = US[1];\n"
    "const yn = (f = () => {}) => { const d = clone(DATA0), c = clone(CORP0); f(d, (t) => d.stocks.find((x) => x.t === t)); return mk(d, c); };\n"
    "const NO = (o = {}) => yn((d, by) => { Object.assign(by(UA), { roe: null, yNo: ['roe'] }, o.a || {});\n"
    "  Object.assign(by(UB), { roe: null, opm: null, yNo: ['roe', 'opm'] }, o.b || {}); });\n"
)


def frun(body):
    return run(SCENE + body)


@node
def test_the_line_is_jacks():
    got = frun("const f = (n) => C2.co.earn.usNo.replace('{names}', n);"
               "out = [C2.co.earn.usNo, f('ROE'), f(['ROE', C2.co.earn.opm].join('·')), C2.co.earn.opm, US.length >= 2];")
    assert got == [LINE, ROE, BOTH, "영업이익률", True]


@node
def test_the_names_only_where_yahoo_sent_nothing_and_no_other_reason_applies():
    got = frun("""
      const s0 = S(NO(), UA), s1 = S(NO(), UB), f = K.usYahooNoOf;
      out = { a: f(s0), b: f(s1),
        order: f({ ...s1, yNo: ['debt', 'opm', 'roe'] }), debt: f({ ...s0, roe: 12.0, yNo: ['debt'] }),
        shown: f({ ...s0, roe: 12.0 }),                                   // listed but on the tab: nothing to explain
        fcur: f({ ...s1, fcur: 'CNY' }), neg: f({ ...s1, qeq: -5e8 }), zero: f({ ...s0, qeq: 0 }), noQeq: f({ ...s0, qeq: undefined }),
        etf: f({ ...s0, etf: true }), fund: f({ ...s0, fund: true }), kr: f({ ...s0, cls: 'kr' }),
        none: f({ ...s0, yNo: undefined }), str: f({ ...s0, yNo: 'roe' }), nan: f({ ...s0, roe: 'x' }) };""")
    assert got["a"] == ["roe"] and got["b"] == ["roe", "opm"]
    assert got["order"] == ["roe", "opm"]                                 # always ROE · 영업이익률; 차입금 비율 never named
    assert got["debt"] == [] and got["shown"] == []
    assert got["fcur"] == []                                              # statements not in dollars: never
    assert got["neg"] == ["opm"]                                          # equity below 0: not the ROE (Yahoo sends none then)
    assert got["zero"] == ["roe"] and got["noQeq"] == ["roe"]
    for k in ("etf", "fund", "kr", "none", "str"):
        assert got[k] == [], (k, got[k])
    assert got["nan"] == ["roe"]                                          # a ROE that is not a number is blank on the tab


@node
def test_the_earn_tab_shows_the_line_once_under_the_figures_and_nowhere_else():
    got = frun("""
      const L = NO(), L0 = yn(), Lf = NO({ a: { fcur: 'CNY' }, b: { qeq: -5e8 } });
      const one = (L2, t, tab) => { const h = page(L2, t, tab), x = text(h);
        return [ui(h, 'co-earn-us-yno'), count(h, 'ROE 자료를 받지 못해 비워 두었어요.'), count(h, 'ROE·영업이익률 자료를 받지 못해 비워 두었어요.'),
                count(h, '자료를 받지 못해 비워 두었어요.'), x.indexOf('자료를 받지 못해'), x.indexOf(C2.co.earn.usLater), x.indexOf(C2.co.earn.opm)]; };
      out = { a: one(L, UA, 'earn'), b: one(L, UB, 'earn'), a0: one(L0, UA, 'earn'), b0: one(L0, UB, 'earn'), af: one(Lf, UA, 'earn'), bn: one(Lf, UB, 'earn'),
        other: [null, 'value', 'div'].flatMap((tab) => [one(L, UA, tab)[3], one(L, UB, tab)[3]]) };""")
    a, b = got["a"], got["b"]
    assert a[:4] == [1, 1, 0, 1] and 0 <= a[6] < a[4] < a[5], a           # after 영업이익률, before the 연도별 line
    assert b[:4] == [1, 0, 1, 1] and b[6] == b[4] - len("영업이익률 "), b   # the first 영업이익률 is the line's (no figure)
    assert got["a0"][:4] == [0, 0, 0, 0] and got["b0"][:4] == [0, 0, 0, 0]  # nothing blank: as before
    assert got["af"][:4] == [0, 0, 0, 0]                                  # fcur: no line
    assert got["bn"][:4] == [1, 0, 0, 1]                                  # equity below 0: 영업이익률 only
    assert got["other"] == [0] * 6                                        # 요약 · 가치 · 배당: none


@node
def test_a_line_alone_leaves_no_empty_row_above_it():
    got = frun("""
      const L = NO({ b: { g3: null } }), hh = page(L, UB, 'earn');
      const card = hh.split('data-ui-v2="co-earn"')[1].split('data-ui-v2="co-earn-us-yno"')[0] + 'data-ui-v2="co-earn-us-yno"'
        + hh.split('data-ui-v2="co-earn-us-yno"')[1].split('>')[0];
      out = { grid: (card.match(/grid-template-columns:repeat\\(2, minmax\\(0, 1fr\\)\\)/g) || []).length,
        top0: /data-ui-v2="co-earn-us-yno"[^>]*margin-top:0/.test(card) };""")
    assert got == {"grid": 0, "top0": True}, got


@pytest.mark.parametrize("built", ["app.html", "app-preview.html"])
def test_the_built_app_has_the_line_once_and_reads_the_mark(built):
    html = read(built)
    assert html.count(LINE) == 1 and "yNo" in html, built
