# -*- coding: utf-8 -*-
"""Two say-why lines Jack approved on 12-23 (his answers to the 12-23 update, questions 4 and 5), each only where it is true.

Question 4 (US debt figure): 「{names} 자료를 받지 못해 비워 두었어요.」, the US 실적 tab's line (co.earn.usNo), unchanged, with
{names} = 「차입금 비율」, where the US 차입금 비율 (data.json debt, Yahoo debtToEquity) is blank because Yahoo sent no value for it
(data.json yNo lists debt; company.js usDebtNoOf): 포트폴리오 만들기's 후보 receipts (in the 차입금 비율 row's place) and the 8-card sheet
(under its rows when its 재무 안정 row reads "–"). Never with statements not in dollars (fcur), never with equity below 0 (qeq: Yahoo leaves
the ratio out then, as for ROE), never a financial company (its 재무 안정 is 해당 없음), never a figure 뱁새 dropped itself (not in yNo).
Not on 종목 순위's 재무 안정: a company without the figure is left off that list, so nothing on it is blank.

Question 5 (업종 비교 자료가 부족해요 with no reason): under 「업종 비교 자료가 부족해요」 (요약 가치 tile) and 「업종과 비교할 자료가 부족해요」
(가치 tab), the line for the true reason (company.js valueFewWhyOf): 「같은 업종으로 묶을 회사가 {n}곳뿐이라 업종 비교는 하지 않았어요.」 for a
company with no group because the group the daily run dropped for size (indSmall) has only n companies, itself included, n ≥ 2, counting
companies, not listings (two share classes of one company are one; #291 review S1); n ≤ 1: no line, by rule. Not for a US fine group under 5
(indFine): whether the line is true there waits for Jack (#291 review S2), so those pages keep today's screen. 「같은 업종 회사들의 자료가
모자라 업종 비교는 하지 않았어요.」 for a group of 5 or more of which fewer than 5 have a PBR.
Fixture data only (no stock or day of real data is needed): the companies are picked by rule in test_us_small_groups.

The pipeline side (#291 review S3): Yahoo leaves debtToEquity out when a company's total debt is 0, so for those the blank is not "the data did
not arrive". fetch_data.apply_us_info does not list debt in yNo when Yahoo's totalDebt is a finite 0 (us_debt_zero); totalDebt absent, not 0
or not a number keeps the old rule. The run logs those companies by name (us_debt_zero_line). The cache keeps no None fields, so an entry
fetched before totalDebt was asked for looks like "Yahoo sent none": each refreshed entry now carries a marker outside "info"
(US_INFO_TD_SEEN), and without it the daily run does not list debt (the reason is unknown; td_seen=False) and logs how many wait for it.
"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import test_us_small_groups as T  # noqa: E402  (its fixture-data Node harness: page renderer, the scene picked by rule)
import fetch_data as F  # noqa: E402
from copytrace import chat_approved  # noqa: E402

USNO = "{names} 자료를 받지 못해 비워 두었어요."                                  # Jack, 2026-12-17 (question 6), unchanged
DEBT = "차입금 비율 자료를 받지 못해 비워 두었어요."                             # Jack, 2026-12-23 (question 4): the same line, 차입금 비율
FEW_COS = "같은 업종으로 묶을 회사가 {n}곳뿐이라 업종 비교는 하지 않았어요."       # Jack, 2026-12-23 (question 5), verbatim
FEW_DATA = "같은 업종 회사들의 자료가 모자라 업종 비교는 하지 않았어요."           # Jack, 2026-12-23 (question 5), verbatim
read, node = T.read, T.node
MODS = {**T.MODS, "FX": "src/v2/fixnote.jsx", "PK": "src/v2/pick.jsx", "LD": "src/v2/load.js"}
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-saywhy45-")
        with open(os.path.join(tmp, "entry.js"), "w", encoding="utf-8") as f:
            f.write("".join(f"export * as {k} from {json.dumps(os.path.join(ROOT, v))};\n" for k, v in MODS.items()))
        exe = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
        r = subprocess.run([exe, os.path.join(tmp, "entry.js"), "--bundle", "--format=esm", "--platform=node", "--jsx=automatic",
                            "--loader:.js=jsx", "--charset=utf8", f"--outfile={tmp}/b.mjs", "--log-level=error",
                            "--external:react", "--external:react-dom"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        os.symlink(os.path.join(ROOT, "node_modules"), os.path.join(tmp, "node_modules"))
        _B["p"] = tmp
    return _B["p"]


@pytest.fixture(autouse=True, scope="module")
def cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B.pop("p"), ignore_errors=True)


# DEBT_A, DEBT_B: the first two US company shares of the fixture (by ticker) that are not financial companies and have a debt figure,
# ROE and a PBR; the line is made to show by blanking the figure and listing it in yNo, as the daily run would. FIN: the first financial
# one with a debt figure. fine(k): the first k of SMALL marked with a US fine group ('game', no US listing of the fixture has it).
SCENE = (
    "const { FX, PK, LD } = B;\n"
    "const lines = (html) => text(html).split('\\n').map((x) => x.trim()).filter(Boolean);\n"
    "const US = DATA0.stocks.filter((s) => s.cls === 'us' && E.inUniverse(s) && !E.isFin(s) && s.debt != null && s.roe != null && s.pbr > 0)"
    ".map((s) => s.t).sort();\n"
    "const DEBT_A = US[0], DEBT_B = US[1];\n"
    "const FIN = DATA0.stocks.filter((s) => s.cls === 'us' && E.inUniverse(s) && E.isFin(s) && s.debt != null).map((s) => s.t).sort()[0];\n"
    "const edit = (f = () => {}) => { const d = clone(DATA0), c = clone(CORP0); f(d, (t) => d.stocks.find((x) => x.t === t)); return mk(d, c); };\n"
    # the daily run's 12-24 record (data.json usYNoDebt); the engine reads it with the data shape, as resolveLoad does for the file on screen
    "const RULE = { v: 1, zero: 0, unknown: 0 };\n"
    "const noDebt = (o = {}, rule = RULE) => { const L = edit((d, by) => { if (rule !== null) d.usYNoDebt = clone(rule);\n"
    "  for (const t of [DEBT_A, DEBT_B, FIN]) Object.assign(by(t), { debt: null, yNo: ['debt'] }, o[t] || {}); });\n"
    "  E.setDataShape(L.data); return L; };\n"
    "const fine = (k) => { const d = clone(DATA0), c = clone(CORP0);\n"
    "  for (const s of d.stocks) if (SMALL.slice(0, k).includes(s.t)) { delete s.ind; delete s.indName; s.indFine = 'game'; }\n"
    "  return mk(d, c); };\n"
    "const KR_THIN = DATA0.stocks.filter((s) => s.cls === 'kr' && E.inUniverse(s) && E.hasGroup(s) && K.groupOf(DATA0.stocks, s).length >= 5"
    " && K.valueTile(s, K.groupOf(DATA0.stocks, s)).rule === 'few').map((s) => s.t).sort();\n"
    "const RC = (L, t) => renderToStaticMarkup(h(PK.Receipts, { s: S(L, t), co: L.coByT.get(t) || null, c: { total: null, scores: {} },"
    " st: { points: {} }, load: L }));\n"
)


def run(body):
    code = T.HARNESS + SCENE + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    try:
        r = subprocess.run([T.NODE, path], cwd=bundle_dir(), capture_output=True, text=True, timeout=300)
    finally:
        os.unlink(path)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


# ── the words ──
@node
def test_the_lines_are_jacks_and_the_debt_line_is_the_earn_tabs_line_unchanged():
    got = run("out = [C2.co.earn.usNo, FX.usDebtNoText(S(noDebt(), DEBT_A)), C2.co.value.fewCos, C2.co.value.fewData, C2.pick.receipt.debtUs,"
              " !!DEBT_A && !!DEBT_B && !!FIN && DEBT_A !== DEBT_B];")
    assert got == [USNO, DEBT, FEW_COS, FEW_DATA, "차입금 비율 (차입금 ÷ 자기자본)", True]


def test_each_new_line_is_recorded_as_approved_on_12_23():
    ap = chat_approved()
    assert ap["co.value.fewCos"] == FEW_COS and ap["co.value.fewData"] == FEW_DATA and ap["co.earn.usNo"] == USNO
    doc = read("docs/tasks/v18.3-approved-in-chat.md")
    for key in ("co.value.fewCos", "co.value.fewData"):
        row = [l for l in doc.splitlines() if l.startswith(f"| `{key}` |")]
        assert len(row) == 1 and row[0].split("|")[3].strip().startswith("Jack, 2026-12-23"), key
    usno = [l for l in doc.splitlines() if l.startswith("| `co.earn.usNo` |")]
    assert len(usno) == 1 and "Jack, 2026-12-23" in usno[0] and "question 4" in usno[0]


# ── question 4: the US debt figure ──
@node
def test_the_debt_line_only_where_yahoo_sent_nothing_and_no_other_reason_applies():
    got = run("""
      const L = noDebt(), a = S(L, DEBT_A), f = (x) => FX.usDebtNoText(x), o = K.usDebtNoOf;
      const before = S(mk(clone(DATA0), clone(CORP0)), DEBT_A);
      out = { a: f(a), b: f(S(L, DEBT_B)), fin: f(S(L, FIN)), finOf: o(S(L, FIN)), before: f(before),
        shown: f({ ...a, debt: 45.0 }),                         // listed but there: nothing to explain
        notListed: f({ ...a, yNo: undefined }), roeOnly: f({ ...a, yNo: ['roe'] }),   // 뱁새 dropped it (not in yNo), or another figure
        fcur: f({ ...a, fcur: 'EUR' }), neg: f({ ...a, qeq: -5e8 }), zero: f({ ...a, qeq: 0 }), noQeq: f({ ...a, qeq: undefined }),
        etf: f({ ...a, etf: true }), fund: f({ ...a, fund: true }), kr: f({ ...a, cls: 'kr' }), str: f({ ...a, yNo: 'debt' }),
        // the 실적 tab's names never take the debt figure (it is not on that tab)
        earn: K.usYahooNoOf({ ...a, roe: null, yNo: ['roe', 'debt'] }), earnNeg: K.usYahooNoOf({ ...a, qeq: -5e8 }, ['debt']) };""")
    assert got["a"] == DEBT and got["b"] == DEBT
    assert got["fin"] is None and got["finOf"] is False               # a financial company: 재무 안정 is 해당 없음 anyway
    assert got["before"] is None and got["shown"] is None
    for k in ("notListed", "roeOnly", "fcur", "neg", "etf", "fund", "kr", "str"):
        assert got[k] is None, (k, got[k])
    assert got["zero"] == DEBT and got["noQeq"] == DEBT                 # equity 0 or unknown: as the ROE rule
    assert got["earn"] == ["roe"] and got["earnNeg"] == []


@node
def test_the_receipts_say_why_in_the_debt_rows_place_once():
    got = run("""
      const one = (L, t) => { const html = RC(L, t), x = text(html);
        return [ui(html, 'receipt-debt-us-yno'), count(html, DEBT_LINE), ui(html, 'debt-us'), x.indexOf(DEBT_LINE), x.indexOf('ROE')]; };
      const DEBT_LINE = FX.usDebtNoText(S(noDebt(), DEBT_A));
      const L = noDebt(), L0 = mk(clone(DATA0), clone(CORP0));
      out = { a: one(L, DEBT_A), b: one(L, DEBT_B), fin: one(L, FIN), before: one(L0, DEBT_A),
        neg: one(noDebt({ [DEBT_A]: { qeq: -5e8 } }), DEBT_A), fcur: one(noDebt({ [DEBT_A]: { fcur: 'EUR' } }), DEBT_A),
        dropped: one(noDebt({ [DEBT_A]: { yNo: undefined } }), DEBT_A) };""")
    a = got["a"]
    assert a[:3] == [1, 1, 0] and 0 <= a[4] < a[3], a                  # once, no 차입금 비율 row, where that row stands (after ROE)
    assert got["b"][:3] == [1, 1, 0]
    assert got["before"][:3] == [0, 0, 1]                              # the figure is there: the row, no line
    for k in ("fin", "neg", "fcur", "dropped"):
        assert got[k][:3] == [0, 0, 0], (k, got[k])                    # no row and no line, as before


@node
def test_the_sheet_says_why_when_its_stable_row_is_blank_for_that_reason():
    got = run("""
      const L = noDebt(), st = L.data.stocks;
      const one = (L2, t, sc = 'market') => { const s = S(L2, t), rows = K.cardRanks(s, L2.data.stocks, sc).rows;
        return [FX.usDebtFitText(s, rows, L2.data.stocks), (rows.find((r) => r.id === 'stable') || {}).blank === true,
                CO.fitDashShown(s, L2.coByT.get(t) || null, rows, new Set(['stable'])), CO.fitDashShown(s, L2.coByT.get(t) || null, rows)]; };
      out = { a: one(L, DEBT_A), ind: one(L, DEBT_A, 'ind'), fin: one(L, FIN), before: one(mk(clone(DATA0), clone(CORP0)), DEBT_A),
        // not in the market's ranked list (every row "–" for that other reason): no line
        out: FX.usDebtFitText({ ...S(L, DEBT_A), t: 'ZZZQ' }, K.cardRanks(S(L, DEBT_A), st, 'market').rows, st),
        noStocks: FX.usDebtFitText(S(L, DEBT_A), K.cardRanks(S(L, DEBT_A), st, 'market').rows, null),
        neg: one(noDebt({ [DEBT_A]: { qeq: -5e8 } }), DEBT_A) };""")
    assert got["a"] == [DEBT, True, False, True]                       # the line; the dash line is not needed for that row
    assert got["ind"][0] in (DEBT, None) and (got["ind"][0] == DEBT) == got["ind"][1]
    assert got["fin"][0] is None and got["fin"][1] is False            # 해당 없음, not "–"
    assert got["before"][0] is None and got["before"][1] is False
    assert got["out"] is None and got["noStocks"] is None
    assert got["neg"][0] is None and got["neg"][1] is True and got["neg"][3] is True   # equity below 0: "–" with the general line only


def test_the_sheet_wires_the_line_once_under_its_rows_and_the_card_does_not():
    src = read("src/v2/company.jsx")
    fit = src.split("function Fit(", 1)[1].split("\n}\n", 1)[0]
    card, sheet = fit.split("<BottomSheet", 1)
    assert "UsDebtFitNote" not in card and "usDebtFitText" not in card          # the 요약 card: not one of Jack's three places
    note = "<UsDebtFitNote s={s} rows={cur.rows} stocks={load.data.stocks} />"
    dash = 'fitDashShown(s, co, cur.rows, usDebtFitText(s, cur.rows, load.data.stocks) ? new Set(["stable"]) : null)'
    assert sheet.count(note) == 1 and sheet.count(dash) == 1
    assert sheet.index("RANK_CARDS.map(") < sheet.index(note) < sheet.index(dash) < sheet.index('data-ui-v2="co-fit-sheet-dash"')
    # 종목 순위: a company without the figure is left off the list, so the list never carries the line
    assert "usNo" not in read("src/v2/rank.jsx") and "usDebtNo" not in read("src/v2/rank.jsx")


# ── question 5: 업종 비교 자료가 부족해요 ──
@node
def test_value_few_why_by_rule():
    got = run("""
      const w = (L, t) => K.valueFewWhyOf(L.data.stocks, S(L, t));
      const grp = (L) => K.groupOf(L.data.stocks, S(L, KEEP));
      // a group of 5 or more where fewer than 5 have a PBR: blank the PBR of every member but the company and three others
      const thin = edit((d, by) => { const g = d.stocks.filter((x) => x.cls === 'us' && x.ind === big && E.inUniverse(x)).map((x) => x.t).filter((t) => t !== KEEP);
        for (const t of g.slice(3)) by(t).pbr = null; });
      // two listings of one company (the same name and share count: engine.sameCompany) in the dropped group: one company
      const twin = (d) => { const a = d.stocks.find((x) => x.t === SMALL[0]), b = d.stocks.find((x) => x.t === SMALL[1]);
        b.nk = a.nk; b.cap = a.cap * b.price / a.price; };
      const pair = scene((d) => twin(d));                                                       // 2 companies: SMALL[0] = SMALL[1], SMALL[2]
      const pairOnly = scene((d) => { twin(d); delete d.stocks.find((x) => x.t === SMALL[2]).indSmall; });   // 1 company, 2 listings
      out = { small: SMALL.map((t) => w(scene(), t)), bare: w(scene(), BARE), keep: w(scene(), KEEP),
        pair: SMALL.map((t) => w(pair, t)), pairOnly: SMALL.slice(0, 2).map((t) => w(pairOnly, t)),
        pairCount: E.companyCount(K.smallGroupOf(pair.data.stocks, S(pair, SMALL[0]))), pairLen: K.smallGroupOf(pair.data.stocks, S(pair, SMALL[0])).length,
        fine3: w(fine(3), SMALL[0]), fine2: [w(fine(2), SMALL[0]), w(fine(2), SMALL[1])], fine1: w(fine(1), SMALL[0]),
        thin: w(thin, KEEP), thinSize: grp(thin).length, thinOwnNo: K.valueFewWhyOf(thin.data.stocks, { ...S(thin, KEEP), pbr: null }),
        before: w(mk(clone(DATA0), clone(CORP0)), SMALL[0]),
        // a mark the company's own list does not hold (outside the universe): no line
        noPrice: K.valueFewWhyOf(scene().data.stocks, { ...S(scene(), SMALL[0]), t: 'ZZZQ' }),
        // a Korean company in the same state (a group of 5 or more, fewer than 5 with a PBR): Jack's question was about US pages
        kr: KR_THIN.map((t) => w(mk(clone(DATA0), clone(CORP0)), t)), krN: KR_THIN.length };""")
    assert got["small"] == [{"why": "fewCos", "n": 3}] * 3             # the dropped group's 3 companies, the company included
    assert got["bare"] is None and got["keep"] is None and got["before"] is None   # no group and no mark · a group with 5 PBRs
    assert got["pairLen"] == 3 and got["pairCount"] == 2
    assert got["pair"] == [{"why": "fewCos", "n": 2}] * 3               # 3 listings, 2 companies: n counts companies
    assert got["pairOnly"] == [None, None]                            # 2 listings of 1 company: n = 1, no line
    # a US fine group under 5 (indFine): waits for Jack (#291 review S2), whatever its size; n = 1 never (DOW's rule)
    assert got["fine3"] is None and got["fine2"] == [None, None] and got["fine1"] is None
    assert got["thin"] == {"why": "fewData"} and got["thinSize"] >= 5
    assert got["thinOwnNo"] is None and got["noPrice"] is None         # no PBR of its own: 자료가 없어요, not this
    assert got["krN"] >= 1 and got["kr"] == [None] * got["krN"]


@node
def test_the_tile_and_the_value_tab_say_why_once_under_the_existing_text():
    got = run("""
      const one = (L, t) => { const sum = page(L, t), val = page(L, t, 'value'), xs = lines(sum), xv = lines(val);
        const lc = (x) => x.filter((l) => l.startsWith('같은 업종으로 묶을 회사가')), ld = (x) => x.filter((l) => l === C2.co.value.fewData);
        return { tileCos: lc(xs), tileData: ld(xs).length, tabCos: lc(xv), tabData: ld(xv).length, fineLine: count(val, C2.co.value.fine),
          uiTile: ui(sum, 'tile-value-few-cos') + ui(sum, 'tile-value-few-data'), uiTab: ui(val, 'co-value-few-why'),
          tileOrder: xs.indexOf(C2.co.tiles.value.few) >= 0 && xs.indexOf(C2.co.tiles.value.few) < xs.findIndex((l) => l.startsWith('같은 업종')),
          tabOrder: xv.indexOf(C2.co.value.head.few) >= 0 && xv.indexOf(C2.co.value.head.few) < xv.findIndex((l) => l.startsWith('같은 업종')) }; };
      const thin = edit((d, by) => { const g = d.stocks.filter((x) => x.cls === 'us' && x.ind === big && E.inUniverse(x)).map((x) => x.t).filter((t) => t !== KEEP);
        for (const t of g.slice(3)) by(t).pbr = null; });
      out = { small: one(scene(), SMALL[0]), fine2: one(fine(2), SMALL[0]), fine1: one(fine(1), SMALL[0]), thin: one(thin, KEEP),
        bare: one(scene(), BARE), keep: one(scene(), KEEP), kr: one(mk(clone(DATA0), clone(CORP0)), KR_THIN[0]) };""")
    s = got["small"]
    assert s["tileCos"] == ["같은 업종으로 묶을 회사가 3곳뿐이라 업종 비교는 하지 않았어요."] and s["tabCos"] == s["tileCos"], s
    assert s["uiTile"] == 1 and s["uiTab"] == 1 and s["tileOrder"] and s["tabOrder"] and s["fineLine"] == 0
    f2 = got["fine2"]                                                 # a fine group: today's screen (the 가치 tab's 12-17 line, no tile line)
    assert f2["tileCos"] == [] and f2["tabCos"] == [] and f2["uiTile"] == 0 and f2["uiTab"] == 0 and f2["fineLine"] == 1, f2
    f1 = got["fine1"]                                                 # n = 1: no new line anywhere; the 가치 tab keeps its fine-group line
    assert f1["tileCos"] == [] and f1["tabCos"] == [] and f1["uiTile"] == 0 and f1["uiTab"] == 0 and f1["fineLine"] == 1, f1
    t = got["thin"]
    assert t["tileData"] == 1 and t["tabData"] == 1 and t["tileCos"] == [] and t["tabCos"] == [] and t["tileOrder"] and t["tabOrder"], t
    for k in ("bare", "keep", "kr"):
        g = got[k]
        assert g["tileCos"] == [] and g["tileData"] == 0 and g["tabCos"] == [] and g["tabData"] == 0 and g["uiTile"] == 0 and g["uiTab"] == 0, (k, g)


@pytest.mark.parametrize("built", ["app.html", "app-preview.html"])
def test_the_built_app_has_each_line_once(built):
    html = read(built)
    assert html.count(FEW_COS) == 1 and html.count(FEW_DATA) == 1 and html.count(USNO) == 1, built
    assert "receipt-debt-us-yno" in html and "co-fit-debt-yno" in html and "co-value-few-why" in html, built


# ── #291 review S3: no debt line where Yahoo left the ratio out because the company has no debt ──
def _info(**kw):
    i = {"shortName": "Example Co", "returnOnEquity": 0.21, "operatingMargins": 0.15, "debtToEquity": 45.0, "revenueGrowth": 0.05,
         "totalRevenue": 1e9, "priceToBook": 3.0, "trailingPE": 20.0, "marketCap": 1e10, "quoteType": "EQUITY"}
    for k, v in kw.items():
        if v is ...:
            i.pop(k, None)
        else:
            i[k] = v
    return i


def _apply(i, **rec):
    r = {"t": "EX", "cls": "us", "price": 10.0, "etf": False, **rec}
    assert F.apply_us_info(r, i, 10.0, 1400.0)
    return r


def test_a_ratio_left_out_for_zero_debt_is_not_listed():
    r = _apply(_info(debtToEquity=..., totalDebt=0))
    assert "debt" not in r and "yNo" not in r                                    # no debt: the blank is not "did not arrive"
    for td in (0.0, -0.0, "0"):
        assert "yNo" not in _apply(_info(debtToEquity=..., totalDebt=td)), td
    assert "yNo" not in _apply(_info(debtToEquity=None, totalDebt=0))           # null ratio, zero debt
    r = _apply(_info(debtToEquity=..., totalDebt=0, returnOnEquity=...))
    assert r["yNo"] == ["roe"]                                                  # only the debt field changes
    assert F.us_debt_zero(_info(debtToEquity=..., totalDebt=0)) is True


def test_any_other_total_debt_keeps_the_old_rule():
    for td in (..., None, 501e6, 1.0, float("nan"), float("inf"), "n/a"):
        r = _apply(_info(debtToEquity=..., totalDebt=td))
        assert r["yNo"] == ["debt"] and "debt" not in r, td
        assert F.us_debt_zero(_info(debtToEquity=..., totalDebt=td)) is False, td
    for de in (45.0, 0.5):                                                       # a ratio sent: shown, never listed, whatever totalDebt says
        r = _apply(_info(debtToEquity=de, totalDebt=0))
        assert r["debt"] == round(de, 1) and "yNo" not in r
        assert F.us_debt_zero(_info(debtToEquity=de, totalDebt=0)) is False
    r = _apply(_info(debtToEquity=2500.0, totalDebt=0))                          # sent but out of range: dropped, never listed (as before)
    assert "debt" not in r and "yNo" not in r
    assert F.us_debt_zero(None) is False and F.us_debt_zero({}) is False


def test_the_run_reads_total_debt_from_the_info_it_already_fetches_and_logs_the_names():
    assert "totalDebt" in F.US_INFO_KEYS and F.US_INFO_SCHEMA == 3                # no new schema: no extra Yahoo calls
    src = read("fetch_data.py")
    a = src.index("    save_us_info(cache)\n    log(us_yno_line(out))")
    b = src.index("    log(us_debt_zero_line(applied, ")
    assert a < b and src.count("log(us_debt_zero_line(") == 1
    rows = [{"t": "B"}, {"t": "A"}, {"t": "C"}, {"t": "E", "etf": True}, {"t": "F", "fund": True}, {"t": "G"}, {"t": "H", "debt": 10.0}]
    infos = {"A": _info(debtToEquity=..., totalDebt=0), "B": _info(debtToEquity=..., totalDebt=0.0), "C": _info(debtToEquity=..., totalDebt=5e8),
             "E": _info(debtToEquity=..., totalDebt=0), "F": _info(debtToEquity=..., totalDebt=0),
             "G": _info(debtToEquity=..., totalDebt=0, quoteType="ETF"), "H": _info(totalDebt=0)}
    line = F.us_debt_zero_line(rows, infos)
    assert line == ("· 빚이 0이라 야후가 차입금 비율을 보내지 않은 미국 종목 (totalDebt 0 · yNo 에 debt 를 적지 않아요): 2 (A, B)"
                    " · 차입금 비율 — 보관본이 이 규칙 전에 받은 것이라 아직 모름 0"), line
    assert F.us_debt_zero_line([], {}).endswith(": 0 · 차입금 비율 — 보관본이 이 규칙 전에 받은 것이라 아직 모름 0")
    many = F.us_debt_zero_line([{"t": f"T{i:02d}"} for i in range(45)], {f"T{i:02d}": _info(debtToEquity=..., totalDebt=0) for i in range(45)})
    assert many.endswith(" 외 5) · 차입금 비율 — 보관본이 이 규칙 전에 받은 것이라 아직 모름 0") and ": 45 (T00, " in many
    assert "totalDebt" in F.UNITS["yNo"] and "야후가 값을 아예 보내지 않은 칸" in F.UNITS["yNo"]


# ── #291 review S3, round 2: a cached entry fetched before totalDebt was asked for carries no marker → the reason is unknown ──
def _apply_seen(i, seen):
    r = {"t": "EX", "cls": "us", "price": 10.0, "etf": False}
    assert F.apply_us_info(r, i, 10.0, 1400.0, td_seen=seen)
    return r


def test_the_marker_decides_whether_a_missing_ratio_is_listed():
    assert F.US_INFO_TD_SEEN == "tdSeen"
    for td, listed in ((0, False), (None, True), (..., True), (float("nan"), True), (501e6, True)):
        i = _info(debtToEquity=..., totalDebt=td)
        assert (_apply_seen(dict(i), True).get("yNo") == ["debt"]) is listed, td        # marker: zero debt → not listed · anything else → listed
        r = _apply_seen(dict(i), False)
        assert "yNo" not in r and "debt" not in r, td                                   # no marker: reason unknown → never listed
    r = _apply_seen(_info(debtToEquity=..., totalDebt=..., returnOnEquity=...), False)
    assert r["yNo"] == ["roe"]                                                          # only the debt field waits for the marker
    assert _apply_seen(_info(debtToEquity=45.0), False)["debt"] == 45.0                 # a ratio sent is shown either way
    assert _apply(_info(debtToEquity=..., totalDebt=...))["yNo"] == ["debt"]            # default (a caller's own info as fetched): the old rule


def test_the_daily_run_marks_each_refreshed_entry_and_passes_the_marker():
    src = read("fetch_data.py")
    a = src.index('        entry = {"at": tday, "px": anchor, "pd": us_px_date.isoformat(), "k": US_INFO_SCHEMA, "info": merged}\n'
                  '        entry[US_INFO_TD_SEEN] = True')
    b = src.index("        cache[rec[\"t\"]] = entry\n        return True")
    assert a < b and src.count("entry[US_INFO_TD_SEEN] = True") == 1
    assert src.count("split=sk, td_seen=bool(cache[rec[\"t\"]].get(US_INFO_TD_SEEN))):") == 1
    assert src.count("{r[\"t\"] for r in applied if not (cache.get(r[\"t\"]) or {}).get(US_INFO_TD_SEEN)}") == 1
    assert "td_seen" in F.apply_us_info.__doc__ and "US_INFO_TD_SEEN" in F.apply_us_info.__doc__


def test_the_marker_stays_outside_info_and_survives_merge_save_and_load(tmp_path):
    prev = {"at": "2026-12-23", "px": 10.0, "pd": "2026-12-23", "k": F.US_INFO_SCHEMA, F.US_INFO_TD_SEEN: True,
            "info": _info(debtToEquity=..., totalDebt=0)}
    merged, kept, age = F.us_info_merge(_info(debtToEquity=..., totalDebt=0), prev, dt.date(2026, 12, 24))
    assert F.US_INFO_TD_SEEN not in merged and kept == [] and age == 1                  # merge reads info only; the marker never enters info
    assert F.us_info_due(prev, dt.date(2026, 12, 24)) is False                           # the marker does not change when an entry is refetched
    assert F.us_info_due({k: v for k, v in prev.items() if k != F.US_INFO_TD_SEEN}, dt.date(2026, 12, 24)) is False
    path = str(tmp_path / "us-info.json.gz")
    F.save_us_info({"ANET": prev, "OLD": {k: v for k, v in prev.items() if k != F.US_INFO_TD_SEEN}}, path)
    back = F.load_us_info(path)
    assert back["ANET"][F.US_INFO_TD_SEEN] is True and F.US_INFO_TD_SEEN not in back["ANET"]["info"]
    assert F.US_INFO_TD_SEEN not in back["OLD"]
    assert back["ANET"]["info"]["totalDebt"] == 0 and "debtToEquity" not in back["ANET"]["info"]


def test_the_log_counts_entries_whose_reason_is_not_known_yet():
    rows = [{"t": "A"}, {"t": "B"}, {"t": "C"}, {"t": "D"}, {"t": "E", "etf": True}, {"t": "F", "debt": 10.0}, {"t": "G"}]
    infos = {"A": _info(debtToEquity=..., totalDebt=0), "B": _info(debtToEquity=...), "C": _info(debtToEquity=None),
             "D": _info(debtToEquity=..., totalDebt=0), "E": _info(debtToEquity=...), "F": _info(), "G": _info(debtToEquity=45.0)}
    line = F.us_debt_zero_line(rows, infos, {"B", "C", "D", "E", "F", "G"})
    assert line == ("  !! 빚이 0이라 야후가 차입금 비율을 보내지 않은 미국 종목 (totalDebt 0 · yNo 에 debt 를 적지 않아요): 1 (A)"
                    " · 차입금 비율 — 보관본이 이 규칙 전에 받은 것이라 아직 모름 3"), line   # loud while some are unknown                  # B, C, D: no marker, ratio blank (E is an ETF · F, G have a ratio)


def test_the_daily_run_end_to_end_marks_refreshed_entries_and_waits_for_old_ones(tmp_path, monkeypatch):
    import test_us_fcur as FC                                                           # its fake Yahoo (no network) and info set
    today = dt.date(2026, 11, 12)
    syms = ["ANET", "SUPN", "OLDZ", "OLDN"]
    infos = {t: {k: v for k, v in FC.info("USD", shortName=f"{t} Inc.").items() if k != "debtToEquity"} for t in syms}
    infos["ANET"]["totalDebt"], infos["SUPN"]["totalDebt"], infos["OLDZ"]["totalDebt"] = 0, 501e6, 0   # OLDN: Yahoo sends no totalDebt
    calls = []
    monkeypatch.setitem(sys.modules, "yfinance", FC._fake_yf(syms, infos, calls, today - dt.timedelta(days=500), today))
    monkeypatch.setattr(F, "us_tickers", lambda names: list(syms))
    monkeypatch.setattr(F, "us_last_complete_day", lambda now=None: today - dt.timedelta(days=1))
    monkeypatch.setattr(F.time, "sleep", lambda s: None)
    path = str(tmp_path / "us-info.json.gz")
    monkeypatch.setattr(F, "US_INFO_PATH", path)
    # yesterday's entries for OLDZ · OLDN, fetched before totalDebt was asked for (no totalDebt in info, no marker): not due today
    old = {t: {"at": "2026-11-11", "px": 100.0, "k": F.US_INFO_SCHEMA, "info": {k: v for k, v in infos[t].items() if k != "totalDebt"}}
           for t in ("OLDZ", "OLDN")}
    F.save_us_info(old, path)
    lines = []
    monkeypatch.setattr(F, "log", lines.append)
    us, *_, meta = F.fetch_us(today - dt.timedelta(days=500), today, 0.03)
    assert sorted(calls) == ["ANET", "SUPN"]                                            # no extra Yahoo calls for the old entries
    assert meta["usYNoDebt"] == {"v": 1, "zero": 1, "unknown": 2}                      # the record, with the log line's counts
    by = {r["t"]: r for r in us}
    assert "yNo" not in by["ANET"] and by["SUPN"]["yNo"] == ["debt"]                    # marker: zero debt → not listed · 501e6 → listed
    assert "yNo" not in by["OLDZ"] and "yNo" not in by["OLDN"]                          # no marker: reason unknown → not listed
    assert not any("debt" in r for r in us)
    zl = [x for x in lines if "빚이 0이라 야후가 차입금 비율을 보내지 않은 미국 종목" in x]
    assert zl == ["  !! 빚이 0이라 야후가 차입금 비율을 보내지 않은 미국 종목 (totalDebt 0 · yNo 에 debt 를 적지 않아요): 1 (ANET)"
                  " · 차입금 비율 — 보관본이 이 규칙 전에 받은 것이라 아직 모름 2"], zl
    back = F.load_us_info(path)
    assert back["ANET"][F.US_INFO_TD_SEEN] is True and back["SUPN"][F.US_INFO_TD_SEEN] is True
    assert F.US_INFO_TD_SEEN not in back["OLDZ"] and F.US_INFO_TD_SEEN not in back["OLDN"]
    assert back["ANET"]["info"]["totalDebt"] == 0 and F.US_INFO_TD_SEEN not in back["ANET"]["info"]
    # the old entries come due (3 days) → refetched in the normal way → marked; OLDN (Yahoo sends no totalDebt) is now listed
    for t in ("OLDZ", "OLDN"):
        back[t]["at"] = "2026-11-09"
    F.save_us_info(back, path)
    calls.clear()
    lines.clear()
    us2, *_, meta2 = F.fetch_us(today - dt.timedelta(days=500), today, 0.03)
    assert sorted(calls) == ["OLDN", "OLDZ"]
    assert meta2["usYNoDebt"] == {"v": 1, "zero": 2, "unknown": 0}
    by2 = {r["t"]: r for r in us2}
    assert by2["OLDN"]["yNo"] == ["debt"] and "yNo" not in by2["OLDZ"] and "yNo" not in by2["ANET"] and by2["SUPN"]["yNo"] == ["debt"]
    assert [x for x in lines if "빚이 0이라 야후가" in x] == [
        "· 빚이 0이라 야후가 차입금 비율을 보내지 않은 미국 종목 (totalDebt 0 · yNo 에 debt 를 적지 않아요): 2 (ANET, OLDZ)"
        " · 차입금 비율 — 보관본이 이 규칙 전에 받은 것이라 아직 모름 0"]
    assert all(v.get(F.US_INFO_TD_SEEN) is True for v in F.load_us_info(path).values())
    json.dumps(us2, allow_nan=False)


# ── #291 review: the debt line only on a file the 12-24 rule wrote (data.json usYNoDebt) ──
# Data written by the old rule (no record) can mark a company that has no debt at all: there, no debt line anywhere, and the sheet's
# general dash line stays as today. The 업종 lines do not depend on it.
@node
def test_no_debt_line_on_a_file_without_the_12_24_record():
    got = run(f"const DEBT_LINE = {json.dumps(DEBT, ensure_ascii=False)};\n" + """
      const one = (rule) => { const L = noDebt({}, rule), s = S(L, DEBT_A), st = L.data.stocks, co = L.coByT.get(DEBT_A) || null;
        const rows = K.cardRanks(s, st, 'market').rows, fit = FX.usDebtFitText(s, rows, st), html = RC(L, DEBT_A);
        return { rule: E.usDebtRule(), text: FX.usDebtNoText(s), fit, rc: [ui(html, 'receipt-debt-us-yno'), count(html, DEBT_LINE), ui(html, 'debt-us')],
          blank: (rows.find((r) => r.id === 'stable') || {}).blank === true, dash: CO.fitDashShown(s, co, rows, fit ? new Set(['stable']) : null) }; };
      out = { none: one(null), v0: one({ v: 0, zero: 0, unknown: 0 }), str: one({ v: '1' }), frac: one({ v: 1.5 }), arr: one([1]), nul: one({ v: null }),
        on: one(RULE), v2: one({ v: 2 }), onlyV: one({ v: 1 }) };
      E.setDataShape(noDebt().data); const inside = E.withDataShape({ stocks: [] }, () => E.usDebtRule()), after = E.usDebtRule();
      E.setDataShape(null); out.shape = [inside, after, E.usDebtRule()];
      // the 업종 lines are not tied to it: CRH-like companies (SMALL, a dropped group of 3) keep their line on a file without the record
      E.setDataShape(DATA0); const L0 = scene(); out.few = K.valueFewWhyOf(L0.data.stocks, S(L0, SMALL[0]));""")
    for k in ("none", "v0", "str", "frac", "arr", "nul"):
        g = got[k]
        assert g["rule"] is False and g["text"] is None and g["fit"] is None, (k, g)
        assert g["rc"] == [0, 0, 0], (k, g)                                   # no line in the receipts, and no debt row (as before)
        assert g["blank"] is True and g["dash"] is True, (k, g)               # the sheet: "–" with the general dash line, as today
    for k in ("on", "v2", "onlyV"):
        g = got[k]
        assert g["rule"] is True and g["text"] == DEBT and g["fit"] == DEBT and g["rc"] == [1, 1, 0] and g["dash"] is False, (k, g)
    assert got["shape"] == [False, True, False]                               # withDataShape puts it back; no file → off
    assert got["few"] == {"why": "fewCos", "n": 3}


@node
def test_the_app_reads_the_record_of_the_file_it_loads():
    got = run("""
      const ok = (d) => ({ ok: true, data: d }), NOW = Date.parse('2026-12-24T09:00:00+09:00');
      const load = (d) => LD.resolveLoad({ data: ok(d), corp: ok(clone(CORP0)), macro: ok(clone(MACRO)) }, NOW, { preview: true });
      const on = clone(DATA0); on.usYNoDebt = clone(RULE);
      const a = load(on).status, ra = E.usDebtRule(), b = load(clone(DATA0)).status, rb = E.usDebtRule();
      out = { a, ra, b, rb, fixture: 'usYNoDebt' in DATA0 };""")
    assert got == {"a": "ok", "ra": True, "b": "ok", "rb": False, "fixture": False}, got


def test_the_daily_run_always_writes_the_record():
    rec = F.us_debt_rec([], {})
    assert rec == {"v": 1, "zero": 0, "unknown": 0} and all(type(v) is int for v in rec.values())      # n = 0 too
    rows = [{"t": "A"}, {"t": "B"}, {"t": "C"}, {"t": "E", "etf": True}]
    infos = {"A": _info(debtToEquity=..., totalDebt=0), "B": _info(debtToEquity=...), "C": _info(debtToEquity=..., totalDebt=0),
             "E": _info(debtToEquity=..., totalDebt=0)}
    assert F.us_debt_rec(rows, infos, {"B", "C"}) == {"v": 1, "zero": 1, "unknown": 2}
    assert F.US_YNO_DEBT_REC == "usYNoDebt" and F.US_YNO_DEBT_V == 1
    src = read("fetch_data.py")
    assert src.count("debt_rec = us_debt_rec(applied, debt_infos, debt_unseen)") == 1
    assert src.count("            US_YNO_DEBT_REC: debt_rec,") == 1                                   # fetch_us's meta, every run
    assert src.count("**({US_YNO_DEBT_REC: umeta[US_YNO_DEBT_REC]} if US_YNO_DEBT_REC in umeta else {}),") == 1   # into data.json
    assert src.index("    payload = {") < src.index("**({US_YNO_DEBT_REC: umeta[US_YNO_DEBT_REC]}")
    assert "usYNoDebt" in F.UNITS and "zero" in F.UNITS["usYNoDebt"] and "unknown" in F.UNITS["usYNoDebt"]
    assert "usYNoDebt" in F.UNITS["yNo"]
    app = read("src/v2/engine.js")
    assert "US_DEBT_RULE = usDebtRuleOf(data);" in app and app.count("d.usYNoDebt") == 1
