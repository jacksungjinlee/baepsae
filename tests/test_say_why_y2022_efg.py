# -*- coding: utf-8 -*-
"""점검's 2022 card: the ETFs, funds and gold its figure leaves out (Jack, 2026-12-16 evening, problem 3, replacing his 12-16 ETF line).

Fixture data only (no stock or day of real data is needed). Each line shows only where it is true:
- With a figure: '2022년 가격 기록이 없는 ETF·펀드·금(비중 {pct}%)은 빼고 계산했어요.' with exactly their share of the money (deckcalc
  missingPct). Their reason: 뱁새 works out a 2022 fall from β for company shares only and has a real 2022 result for two ETFs only
  (114260 · 132030, which stay in the figure and never bring a line); its own price history does not reach 2022. Never a missing β or
  volatility (every ETF, fund and gold listing has both), so '베타·변동성 자료가 없어요' no longer shows for them. The listed infrastructure
  and real-estate funds and KRX 금현물 are left out for the same reason and get the same line. Stocks without a usable β keep their own
  line with their own share; the holdings added by name keep theirs. Together the lines account for exactly what the figure leaves out.
- Without a figure (more than half of the money left out, or all of it): '2022년 가격 기록이 없는 ETF·펀드·금이 투자금의 절반을 넘어 위험
  수치를 계산할 수 없어요.' only when they alone are more than half. With none of them held, the old lines as before. With some, the old
  half line only when the other holdings left out are by themselves more than half; never '담은 종목 모두 …'; otherwise no line.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")
MODS = {"E": "src/v2/engine.js", "CP": "src/copy/v2.js", "Y": "src/v2/y2022.js", "P": "src/v2/pf.js", "RP": "src/v2/report.jsx",
        "DC": "src/v2/deckcalc.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
# Jack, 2026-12-16 evening, problem 3, verbatim
PART = "2022년 가격 기록이 없는 ETF·펀드·금(비중 {pct}%)은 빼고 계산했어요."
HALF = "2022년 가격 기록이 없는 ETF·펀드·금이 투자금의 절반을 넘어 위험 수치를 계산할 수 없어요."
NEW = {("rpt", "y2022Efg"): PART, ("rpt", "y2022EfgHalf"): HALF}
OLD_1216 = "ETF의 위험 숫자는 보여 드리지 않아요."                          # his 12-16 line, replaced before it shipped
C_BETA = "일부 종목(비중 {pct}%)은 베타가 없거나 오차가 너무 커요. 위험 수치는 나머지 종목으로 계산했어요."   # say-why 33 (Jack, 12-13)
_B = {}


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-y2022efg-")
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            f.write("".join(f"export * as {k} from {json.dumps(os.path.join(ROOT, v))};\n" for k, v in MODS.items()))
        exe = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
        r = subprocess.run([exe, entry, "--bundle", "--format=esm", "--platform=node", "--jsx=automatic", "--loader:.js=jsx",
                            "--charset=utf8", f"--outfile={tmp}/b.mjs", "--log-level=error",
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


HARNESS = (
    "const B = await import('./b.mjs'); const { renderToStaticMarkup } = await import('react-dom/server'); const { createElement: h } = await import('react');\n"
    "const fs = await import('fs');\n"
    "const { E, CP, Y, P, RP, DC } = B; const C2 = CP.C;\n"
    "console.warn = () => {}; console.info = () => {};\n"
    "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
    "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\\n'));\n"
    "const count = (html, s) => text(html).split(s).length - 1;\n"
    "const ui = (html, name) => (html.match(new RegExp('data-ui-v2=\"' + name + '\"', 'g')) || []).length;\n"
    "const css = (html, name) => (html.match(new RegExp('data-ui-v2=\"' + name + '\"[^>]*? style=\"([^\"]*)\"')) || [])[1] || '';\n"
    f"const DATA0 = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
    f"const CORP0 = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
    f"const MACRO = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'macro.json'))}, 'utf8'));\n"
    "const clone = (x) => JSON.parse(JSON.stringify(x));\n"
    # exact data, as the pipeline writes it: every β with a usable error band
    "DATA0.divCheck = { v: 1 };\n"
    "for (const s of DATA0.stocks) if (s.cls === 'kr' && Array.isArray(s.dps3)) { s.dps3a = s.dps3.slice(); s.dpsF = [1, 1, 1]; s.divSt = 'same';"
    " if (s.price > 0 && s.dps3[0] != null) s.dyt = Math.round(s.dps3[0] / s.price * 10000) / 100; }\n"
    "for (const s of DATA0.stocks) if (s.beta != null) s.betaSE = 0.1;\n"
    # the listed funds as the live data flags them (etf true; fetch_data.py KR_LISTED_FUNDS), two of them added from 088980's row
    "{ const b = DATA0.stocks.find((s) => s.t === '088980'); b.etf = true;"
    " DATA0.stocks.push({ ...clone(b), t: '415640', nk: 'KB발해인프라' }, { ...clone(b), t: '094800', nk: '맵스리얼티', beta: 0.23 }); }\n"
    "E.setDataShape(DATA0);\n"
    "const mk = (d, c) => ({ status: 'ok', data: d, corp: c, macro: MACRO, missing: [], fresh: { md: null, days: 0, stale: false },"
    " r2022: Y.R2022, byT: new Map(d.stocks.map((s) => [s.t, s])), coByT: new Map(c.companies.map((x) => [x.t, x])), preview: false });\n"
    "const PXD = DATA0.pxDate;\n"
    # an imported portfolio (store.js kind imported): rows [t, qty], or ['name:<nk>', won] for a holding added by name with an amount
    "const deckOf = (L, rows) => { const imp = [], hold = [];"
    " for (const [t, q] of rows) { if (t.startsWith('name:')) { imp.push({ nk: t.slice(5), ccy: 'KRW', amountWon: q, date: PXD, unscored: true }); continue; }"
    " const s = L.byT.get(t); imp.push({ t, nk: s.nk, ccy: s.ccy === 'USD' ? 'USD' : 'KRW', qty: q });"
    " hold.push({ t, nk: s.nk, cls: s.cls, ind: s.ind || null }); }"
    " return { id: 'd1', name: '포트폴리오', createdAt: PXD, pxDate: PXD, kind: 'imported', settings: { points: { value: 3, div: 2 }, strict: 'normal' },"
    " holdings: hold, purchases: [], imported: imp }; };\n"
    "const ctxOf = (L) => ({ state: { ok: true }, byT: L.byT, coByT: L.coByT, fx: L.data.fx, pxDate: L.data.pxDate, aged: new Map() });\n"
    "const LOADW = (ch = {}) => { const d = clone(DATA0), c = clone(CORP0); for (const [t, f] of Object.entries(ch)) f(d.stocks.find((x) => x.t === t)); return mk(d, c); };\n"
    "const noBeta = (s) => { s.beta = null; s.betaSE = null; };\n"
    "const pxOf = (p) => (s) => { s.price = p; };\n"
    # 점검 section 5: its notes, in order, as [kind, text]; the figure row and sentence; the shares range2022 and noRecord2022 count
    "const y5 = (L, rows) => { const deck = deckOf(L, rows); const html = renderToStaticMarkup(h(RP.Report, { load: L, deck }));"
    " const at = html.indexOf('data-ui-v2=\"report-2022\"'); if (at < 0) throw new Error('no 2022 section');"
    " const sec = html.slice(at + 10); const nx = sec.search(/data-ui-v2=\"report-[a-z0-9-]+\"/); const body = nx > 0 ? sec.slice(0, nx) : sec;"
    " const notes = []; const re = /data-ui-v2=\"(y2022-efg|y2022-efg-half|y2022-out|y2022-partial)\"(?: data-kind=\"([a-z]+)\")?[^>]*>([^<]*)</g; let m;"
    " while ((m = re.exec(body))) notes.push([m[1] === 'y2022-partial' ? m[2] : m[1].replace('y2022-', ''), ent(m[3])]);"
    " const v = P.pfRows(deck, ctxOf(L)); const r = P.range2022(v, Y.R2022); const n = P.noRecord2022(v, Y.R2022);"
    " const named = v.rows.filter((x) => !x.s).reduce((a, x) => a + x.w, 0);"
    " return { notes, half: count(body, C2.plan.riskHalf), none: count(body, C2.plan.riskNone), efgHalf: count(body, C2.rpt.y2022EfgHalf),"
    " oldWords: count(body, '베타·변동성 자료가 없'), old1216: count(body, '" + OLD_1216 + "'), mine: ui(body, 'y2022-line'),"
    " mineRow: (body.match(/data-y2022=\"mine\"/g) || []).length, css: css(body, 'y2022-efg'), cssHalf: css(body, 'y2022-efg-half'),"
    " ok: r.ok, why: r.why || null, known: r.known || 0, noBeta: r.noBetaShare || 0, efg: n.efg, rest: n.rest, other: n.other, named,"
    " w: Object.fromEntries(v.rows.map((x) => [x.t || x.nk, x.w])),"
    " pEfg: DC.missingPct(n.efg), pBeta: DC.missingPct(r.noBetaShare || 0) }; };\n"
)


def run(body):
    code = HARNESS + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    try:
        r = subprocess.run([NODE, path], cwd=bundle_dir(), capture_output=True, text=True, timeout=300)
    finally:
        os.unlink(path)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def small_ok(style):
    size = re.search(r"font-size:(\d+)px", style)
    assert size and int(size.group(1)) >= 12 and "var(--" in style, style       # 12px 밑 없음 · 테마 토큰


def approved_rows():
    rows = {}
    for line in read("docs/tasks/v18.3-approved-in-chat.md").splitlines():
        m = re.match(r"^\| `([^`]+)` \| (.*?) \| (.*) \|$", line)
        if m:
            rows[m.group(1)] = (m.group(2), m.group(3))
    return rows


def part(pct):
    return PART.replace("{pct}", pct)


def test_the_lines_are_jacks_words_and_recorded():
    got = run("out = " + json.dumps([list(k) for k in NEW]) + ".map((k) => k.reduce((a, x) => (a ? a[x] : undefined), C2))"
              ".concat([C2.plan.riskEtf === undefined]);")
    assert got == list(NEW.values()) + [True]
    rows = approved_rows()
    for k, v in NEW.items():
        key = ".".join(k)
        assert key in rows and rows[key][0] == v and rows[key][1].startswith("Jack, 2026-12-16 evening"), key
    assert "plan.riskEtf" not in rows
    src = read("src/copy/v2.js")
    for v in NEW.values():
        assert src.count(json.dumps(v, ensure_ascii=False)) == 1, v          # one key per line
    assert OLD_1216 not in src


@pytest.mark.parametrize("built", ["app.html", "app-preview.html"])
def test_built_once_into_the_app(built):
    html = read(built)
    for v in NEW.values():
        assert html.count(v) == 1, (built, v)
    assert OLD_1216 not in html, built


def test_only_the_2022_card_uses_them():
    rep = read("src/v2/report.jsx")
    assert rep.count("fill(C.rpt.y2022Efg, { pct: missingPct(nr.efg) })") == 1
    assert rep.count("C.rpt.y2022EfgHalf") == 2                                # the guard and the note
    for p in ("src/v2/plan.jsx", "src/v2/build.jsx", "src/v2/pfview.jsx"):
        s = read(p)
        assert "y2022Efg" not in s, p


def test_etf_fund_and_gold_are_every_etf_or_fund_listing_and_all_have_a_beta_and_volatility():
    got = run("""
      const L = mk(DATA0, CORP0);
      const flagged = DATA0.stocks.filter((s) => s.etf === true || s.fund);
      out = { notEfg: flagged.filter((s) => !P.efgOf(s)).map((s) => s.t),
        company: ['005930', 'AAPL', '005380'].map((t) => P.efgOf(L.byT.get(t))), none: P.efgOf(null),
        kinds: ['069500', 'QQQ', '153130', '144600', '379800', '088980', '415640', '094800', '04020000'].map((t) => P.efgOf(L.byT.get(t))),
        // every one has a β and a volatility: "베타·변동성 자료가 없어요" was never their reason
        noRisk: flagged.filter((s) => s.beta == null || s.vol == null).map((s) => s.t),
        fig: Object.keys(Y.R2022.etf).sort() };""")
    assert got["notEfg"] == [] and got["company"] == [False, False, False] and got["none"] is False, got
    assert got["kinds"] == [True] * 9, got["kinds"]
    assert got["noRisk"] == [], got["noRisk"]
    assert got["fig"] == ["114260", "132030"]                                  # the only ETFs with a real 2022 result


def accounted(g):
    # the lines account for exactly what the figure leaves out: no line says more or less was used than was
    assert abs(g["efg"] + g["noBeta"] + g["named"] + g["other"] - (1 - g["known"])) < 1e-9, g


def test_with_a_2022_figure_each_kind_its_line_and_exact_share():
    got = run("""
      const L = LOADW({ '005380': noBeta });
      out = {
        stocks: y5(L, [['005930', 60], ['000660', 5]]),
        etf: y5(L, [['005930', 60], ['069500', 40]]),                                   // a Korean ETF
        us: y5(L, [['005930', 60], ['QQQ', 1]]),                                        // a US ETF with a good β
        etfFund: y5(L, [['005930', 60], ['069500', 40], ['088980', 300]]),              // ETF and fund: one line, both shares (#264 review B1)
        fund: y5(L, [['005930', 60], ['088980', 300]]), bal: y5(L, [['005930', 60], ['415640', 300]]),
        reit: y5(L, [['005930', 60], ['094800', 300]]), gold: y5(L, [['005930', 60], ['04020000', 10]]),
        kinds: y5(L, [['005930', 60], ['153130', 10], ['144600', 100], ['SPY', 2], ['379800', 20]]),
        stockEtf: y5(L, [['005930', 60], ['005380', 5], ['069500', 40]]),               // a stock with no β: its own line and share
        named: y5(L, [['005930', 60], ['name:비상장 회사', 2000000], ['069500', 40]]),  // added by name: its line (the names)
        cushion: y5(L, [['005930', 60], ['114260', 10], ['132030', 10]]) };             // ETFs with a real 2022 result: in the figure""")
    g = got["stocks"]
    assert g["notes"] == [] and g["mineRow"] == 1 and g["efg"] == 0 and g["oldWords"] == 0, g
    for k in ("etf", "us", "etfFund", "fund", "bal", "reit", "gold", "kinds"):
        g = got[k]
        assert g["ok"] and g["mineRow"] == 1 and g["efg"] > 0, (k, g)
        assert g["notes"] == [["efg", part(g["pEfg"])]], (k, g["notes"])
        assert abs(g["efg"] - (1 - g["known"])) < 1e-9, (k, g)                   # exactly the money left out
        assert g["oldWords"] == 0 and g["half"] == 0 and g["none"] == 0 and g["efgHalf"] == 0 and g["old1216"] == 0, (k, g)
        accounted(g)
        small_ok(g["css"])
    # #264 review B1: with an ETF and a fund, the share is the two together (either one's share alone would say more was used)
    w = got["etfFund"]["w"]
    assert abs(got["etfFund"]["efg"] - (w["069500"] + w["088980"])) < 1e-9 and w["069500"] > 0.1 and w["088980"] > 0.1, w
    g = got["stockEtf"]
    assert g["notes"] == [["beta", C_BETA.replace("{pct}", g["pBeta"])], ["efg", part(g["pEfg"])]], g["notes"]
    assert g["noBeta"] > 0 and g["efg"] > 0 and g["oldWords"] == 0, g
    accounted(g)
    g = got["named"]
    assert [k for k, _ in g["notes"]] == ["out", "efg"] and g["notes"][1][1] == part(g["pEfg"]) and "비상장 회사" in g["notes"][0][1], g
    accounted(g)
    g = got["cushion"]
    assert g["notes"] == [] and g["efg"] == 0 and g["known"] > 0.999999 and g["mineRow"] == 1, g


def test_the_share_is_rounded_as_the_app_rounds_shares():
    # exactly half of the money in an ETF: not more than half, so the figure shows with 비중 50%; a tiny share: one decimal
    got = run("""
      const L = LOADW({ '005930': pxOf(100000), '069500': pxOf(100000) });
      out = { half: y5(L, [['005930', 1], ['069500', 1]]), tiny: y5(L, [['005930', 1000], ['069500', 1]]),
        third: y5(L, [['005930', 2], ['069500', 1]]) };""")
    assert got["half"]["ok"] and got["half"]["notes"] == [["efg", part("50")]], got["half"]
    assert got["tiny"]["notes"] == [["efg", part("0.1")]], got["tiny"]               # 1 / 1001 = 0.0999% → 0.1 (missingPct)
    assert got["third"]["notes"] == [["efg", part("33")]], got["third"]


def test_without_a_2022_figure_the_half_line_only_where_true():
    got = run("""
      const L = LOADW({ '005380': (s) => { noBeta(s); s.price = 100000; }, '000660': noBeta, '005930': pxOf(100000), '069500': pxOf(100000), '088980': pxOf(100000),
        '04020000': pxOf(100000) });
      out = {
        etfOnly: y5(L, [['QQQ', 1]]), goldOnly: y5(L, [['04020000', 3]]), fundEtf: y5(L, [['QQQ', 1], ['088980', 50]]),
        etfBig: y5(L, [['005930', 3], ['069500', 7]]),                                  // 70% ETF, 30% with a figure
        etfBigAll: y5(L, [['069500', 6], ['005380', 1]]),                               // all left out, ETF by itself more than half
        restBig: y5(L, [['005930', 1], ['069500', 3]].concat([['000660', 1]])),         // stocks without β by themselves more than half
        restBigAll: y5(L, [['069500', 4], ['name:비상장 회사', 600000]]),               // all left out, the others more than half
        neither: y5(L, [['005930', 45], ['069500', 30], ['name:비상장 회사', 2500000]]),  // 30% + 25% left out: neither alone more than half
        evenAll: y5(L, [['069500', 1], ['005380', 1]]),                                 // all left out, exactly half each: not "절반을 넘어"
        stockHalf: y5(L, [['005930', 1], ['005380', 10]]), stockNone: y5(L, [['005380', 10]]) };   // no ETF, fund or gold: as before""")
    for k in ("etfOnly", "goldOnly", "fundEtf", "etfBig", "etfBigAll"):
        g = got[k]
        assert not g["ok"] and g["efg"] > 0.5, (k, g)
        assert g["notes"] == [["efg-half", HALF]] and g["efgHalf"] == 1, (k, g)
        assert g["half"] == 0 and g["none"] == 0 and g["oldWords"] == 0 and g["mineRow"] == 0 and g["mine"] == 0, (k, g)
        small_ok(g["cssHalf"])
    for k in ("restBig", "restBigAll"):
        g = got[k]
        assert not g["ok"] and 0 < g["efg"] <= 0.5 and g["rest"] > 0.5, (k, g)
        assert g["notes"] == [] and g["half"] == 1 and g["none"] == 0 and g["efgHalf"] == 0 and g["mineRow"] == 0, (k, g)
    for k, why in (("neither", "half"), ("evenAll", "none")):
        g = got[k]
        assert not g["ok"] and g["why"] == why and 0 < g["efg"] <= 0.5 and 0 < g["rest"] <= 0.5, (k, g)
        assert g["notes"] == [] and g["half"] == 0 and g["none"] == 0 and g["efgHalf"] == 0 and g["oldWords"] == 0 and g["mineRow"] == 0, (k, g)
    assert abs(got["evenAll"]["efg"] - 0.5) < 1e-12, got["evenAll"]
    assert got["stockHalf"]["half"] == 1 and got["stockHalf"]["none"] == 0 and got["stockHalf"]["efgHalf"] == 0
    assert got["stockNone"]["none"] == 1 and got["stockNone"]["half"] == 0 and got["stockNone"]["efgHalf"] == 0
    assert got["etfOnly"]["why"] == "none" and got["etfBig"]["why"] == "half"


def test_the_plan_cannot_hold_an_etf_fund_or_gold_without_a_2022_figure():
    # 매수 계획 (plan.jsx) keeps its lines: its holdings are company shares from the screen or 꼭 담을 종목, and the cushion ETFs, which have
    # their real 2022 result, so no ETF, fund or gold there is ever left out of its 2022 figure
    got = run("""
      const L = mk(DATA0, CORP0);
      out = { uni: ['kr', 'us'].flatMap((m) => E.universe(DATA0.stocks, m)).filter((s) => s.etf === true || s.fund).map((s) => s.t),
        pin: DC.pinnable(L, 'KODEX', []).concat(DC.pinnable(L, 'QQQ', []), DC.pinnable(L, '088980', []), DC.pinnable(L, '금현물', [])).map((s) => s.t),
        cushion: E.CUSHION_ASSETS.map((c) => Y.R2022.etf[c.t] != null) };""")
    assert got["uni"] == [] and got["pin"] == [] and got["cushion"] == [True, True], got


def test_an_uncertain_figure_still_says_which_etf_fund_or_gold_it_left_out():
    # #264 round-2 review N1: the figure is "uncertain" (its low end is not a fall: β 0.1 ∓ 2 × 0.1), so the card says
    # 「오차가 너무 커서 추정하지 않았어요.」 with no 내 포트폴리오 row; the ETF it left out still gets Jack's line with its exact share
    got = run("""
      const L = LOADW({ '005930': (s) => { s.beta = 0.1; s.betaSE = 0.1; } });
      out = { g: y5(L, [['005930', 60], ['069500', 40]]), unsure: C2.rpt.y2022Unsure };""")
    g = got["g"]
    assert g["ok"] and g["mineRow"] == 0 and g["mine"] == 1 and g["efg"] > 0, g
    assert g["notes"] == [["efg", part(g["pEfg"])]], g["notes"]
    assert abs(g["efg"] - (1 - g["known"])) < 1e-9, g
    assert g["half"] == 0 and g["none"] == 0 and g["efgHalf"] == 0 and g["oldWords"] == 0, g
    accounted(g)
