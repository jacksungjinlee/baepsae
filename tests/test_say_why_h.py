# -*- coding: utf-8 -*-
"""say-why, batch H (Jack, 2026-12-16, his answers B and H to the 12-16 update) — run in Node.

Each line shows only where it is true, next to the thing it explains. Fixture data only (no stock or day of real data is needed):
- B: 점검's 2022 section: 'ETF의 위험 숫자는 보여 드리지 않아요.' for the real ETFs the 2022 figure leaves out (pf.etfOut2022). Their
  reason is not a missing β or volatility (every ETF in the data has both): 뱁새 never estimates an ETF's 2022 fall from its β and has a
  real 2022 result for two ETFs only (114260 · 132030, which stay in the figure and never bring the line). Not for the listed funds or
  KRX 금현물 (pf.NOT_ETF: they keep the line they had, with their own share). Without a 2022 figure for the money (half · none): the ETF
  line instead of '베타·변동성 자료가 없는 종목이 투자금의 절반을 넘어 …', which still shows when the other holdings left out are by
  themselves more than half, and never '담은 종목 모두 베타·변동성 자료가 없어 …' with an ETF. 매수 계획 cannot hold such an ETF.
- H (map): 가치 자세히, in the 업종 지도 card's place (its title kept): '같은 업종에 숫자 차이가 너무 큰 회사가 한 곳 있어 이 지도는 그리지
  않았어요.' only when exactly ONE other company with both numbers has a ROE beyond ±100% and the other four are inside it
  (company.js roePbrMapOneFar). Never with two or more far companies, never with a map, never where the few-companies line shows.
- H (equity below zero): '주주 몫의 순자산이 마이너스라 ROE와 PBR을 계산하지 않았어요.' is not shipped: both pages it was meant for have a
  ROE (only the PBR is missing), so the line would not be true. It is recorded as approved but not shipped.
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
MODS = {"E": "src/v2/engine.js", "K": "src/v2/company.js", "CO": "src/v2/company.jsx", "CP": "src/copy/v2.js", "UI": "src/v2/ui.jsx",
        "Y": "src/v2/y2022.js", "P": "src/v2/pf.js", "RP": "src/v2/report.jsx", "DC": "src/v2/deckcalc.js", "F": "src/v2/format.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
# Jack, 2026-12-16, verbatim
ETF = "ETF의 위험 숫자는 보여 드리지 않아요."
FAR = "같은 업종에 숫자 차이가 너무 큰 회사가 한 곳 있어 이 지도는 그리지 않았어요."
OWNERS = "주주 몫의 순자산이 마이너스라 ROE와 PBR을 계산하지 않았어요."
NEW = {("plan", "riskEtf"): ETF, ("co", "map", "oneFar"): FAR}
_B = {}


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-saywhyh-")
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
    "const { E, K, CO, CP, UI, Y, P, RP, DC, F } = B; const C2 = CP.C;\n"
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
    # exact data, as the pipeline writes it (test_say_why_g2's way): every β with a usable error band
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
    # an imported portfolio (store.js kind imported) like test_say_why_5's deckOf: rows [t, qty]
    "const deckOf = (rows) => { const imp = [], hold = [];"
    " for (const [t, q] of rows) { const s = DATA0.stocks.find((x) => x.t === t); imp.push({ t, nk: s.nk, ccy: s.ccy === 'USD' ? 'USD' : 'KRW', qty: q });"
    " hold.push({ t, nk: s.nk, cls: s.cls, ind: s.ind || null }); }"
    " return { id: 'd1', name: '포트폴리오', createdAt: PXD, pxDate: PXD, kind: 'imported', settings: { points: { value: 3, div: 2 }, strict: 'normal' },"
    " holdings: hold, purchases: [], imported: imp }; };\n"
    "const ctxOf = (L) => ({ state: { ok: true }, byT: L.byT, coByT: L.coByT, fx: L.data.fx, pxDate: L.data.pxDate, aged: new Map() });\n"
    # one or more stocks changed (on fresh copies): fs(row) per code
    "const LOADW = (ch = {}) => { const d = clone(DATA0), c = clone(CORP0); for (const [t, f] of Object.entries(ch)) f(d.stocks.find((x) => x.t === t)); return mk(d, c); };\n"
    "const noBeta = (s) => { s.beta = null; s.betaSE = null; };\n"
    # 점검 section 5, its notes in order: [kind, text] (beta · fig · etf; half · none: the old lines without a data-ui mark)
    "const y5 = (L, rows) => { const html = renderToStaticMarkup(h(RP.Report, { load: L, deck: deckOf(rows) }));"
    " const at = html.indexOf('data-ui-v2=\"report-2022\"'); if (at < 0) throw new Error('no 2022 section');"
    " const sec = html.slice(at + 10); const nx = sec.search(/data-ui-v2=\"report-[a-z0-9-]+\"/); const body = nx > 0 ? sec.slice(0, nx) : sec;"
    " const t = text(body);"
    " return { etf: count(body, C2.plan.riskEtf), half: count(body, C2.plan.riskHalf), none: count(body, C2.plan.riskNone),"
    " fig: (body.match(/data-kind=\"fig\"[^>]*>([^<]*)</g) || []).map((m) => ent(m.replace(/^[^>]*>/, '').replace(/<$/, ''))),"
    " beta: ui(body, 'y2022-partial') - (body.match(/data-kind=\"fig\"/g) || []).length,"
    " etfUi: ui(body, 'y2022-etf'), oldWords: count(body, '베타·변동성 자료가 없'), css: css(body, 'y2022-etf'), mine: ui(body, 'y2022-line') }; };\n"
    "const share = (L, rows, ts) => { const v = P.pfRows(deckOf(rows), ctxOf(L)); return v.rows.filter((r) => ts.includes(r.t)).reduce((a, r) => a + r.w, 0); };\n"
    "const STORE = { data: { decks: [], notes: {}, assume: {} }, writable: false };\n"
    "const NAV = { setTab() {}, more() {}, back() {}, onWhy() {} };\n"
    "const page = (L, code, ctab = null) => renderToStaticMarkup(h(UI.ModeContext.Provider, { value: { preview: false } },"
    " h(CO.Company, { load: L, store: STORE, setStoreData() {}, pad: 0, code, ctab, disc: { status: 'none' }, nav: NAV })));\n"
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


def test_the_lines_are_jacks_words_and_recorded():
    got = run("out = " + json.dumps([list(k) for k in NEW]) + ".map((k) => k.reduce((a, x) => (a ? a[x] : undefined), C2));")
    assert got == list(NEW.values())
    rows = approved_rows()
    for k, v in NEW.items():
        key = ".".join(k)
        assert key in rows and rows[key][0] == v and rows[key][1].startswith("Jack, 2026-12-16"), key
    src = read("src/copy/v2.js")
    for v in NEW.values():
        assert src.count(json.dumps(v, ensure_ascii=False)) == 1, v          # one key per line


@pytest.mark.parametrize("built", ["app.html", "app-preview.html"])
def test_built_once_into_the_app(built):
    html = read(built)
    for v in NEW.values():
        assert html.count(v) == 1, (built, v)
    assert OWNERS not in html, built                                         # not shipped (not true: those pages have a ROE)


def test_the_owners_equity_line_is_recorded_as_not_shipped():
    assert OWNERS not in read("src/copy/v2.js")
    doc = read("docs/tasks/v18.3-approved-in-chat.md")
    line = next((x for x in doc.splitlines() if OWNERS in x), None)
    assert line is not None and "**Not shipped**" in line and "Jack, 2026-12-16" in line, line
    assert not line.startswith("| `"), line                                 # no key: tests/copytrace.py does not read it


def test_real_etfs_are_the_etf_and_fund_listings_but_the_funds_and_gold():
    got = run("""
      const L = mk(DATA0, CORP0);
      const flagged = DATA0.stocks.filter((s) => s.etf === true || s.fund);
      out = { real: flagged.filter((s) => P.realEtf(s)).map((s) => s.t).sort(), not: flagged.filter((s) => !P.realEtf(s)).map((s) => s.t).sort(),
        notEtf: [...P.NOT_ETF].sort(), company: ['005930', 'AAPL'].map((t) => P.realEtf(L.byT.get(t))), none: P.realEtf(null),
        // every ETF in the data has a β and a volatility: "베타·변동성 자료가 없어요" was never their reason
        noRisk: flagged.filter((s) => P.realEtf(s) && (s.beta == null || s.vol == null)).map((s) => s.t),
        fig: Object.keys(Y.R2022.etf).sort() };""")
    assert got["not"] == ["04020000", "088980", "094800", "415640"] == got["notEtf"], got
    assert "QQQ" in got["real"] and "069500" in got["real"] and "153130" in got["real"] and "144600" in got["real"] and "379800" in got["real"]
    assert got["company"] == [False, False] and got["none"] is False
    assert got["noRisk"] == [], got["noRisk"]
    assert got["fig"] == ["114260", "132030"]                                # the only ETFs with a real 2022 result


def test_the_etf_line_b_with_a_2022_figure():
    got = run("""
      const L = LOADW({ '005380': noBeta });
      out = {
        etf: y5(L, [['005930', 60], ['QQQ', 1]]),                                  // an ETF left out: his line, nothing else
        etfs: y5(L, [['005930', 60], ['069500', 10], ['153130', 5], ['144600', 20], ['379800', 10]]),   // KR · bond · metal ETFs, one line
        stockEtf: y5(L, [['005930', 60], ['005380', 5], ['QQQ', 1]]),             // a stock with no β: his β line, and the ETF line
        fund: y5(L, [['005930', 60], ['088980', 100]]),                           // a listed fund: the line it had, as before
        gold: y5(L, [['005930', 60], ['04020000', 5]]),
        reit: y5(L, [['005930', 60], ['094800', 100]]), bal: y5(L, [['005930', 60], ['415640', 100]]),
        fundEtf: y5(L, [['005930', 60], ['QQQ', 1], ['088980', 100]]),            // both: each its line, the old one with the fund's share
        cushion: y5(L, [['005930', 60], ['114260', 10], ['132030', 10]]),          // ETFs with a real 2022 result: in the figure, no line
        plain: y5(L, [['005930', 60], ['000660', 5]]) };
      out.fundShare = DC.missingPct(share(L, [['005930', 60], ['QQQ', 1], ['088980', 100]], ['088980']));
      out.fundOnly = DC.missingPct(share(L, [['005930', 60], ['088980', 100]], ['088980']));
      out.eo = P.etfOut2022(P.pfRows(deckOf([['005930', 60], ['QQQ', 1], ['088980', 100]]), ctxOf(L)), Y.R2022);""")
    for k in ("etf", "etfs"):
        g = got[k]
        assert g["mine"] == 1 and g["etf"] == 1 and g["etfUi"] == 1 and g["fig"] == [] and g["beta"] == 0 and g["oldWords"] == 0, (k, g)
        assert g["half"] == 0 and g["none"] == 0, (k, g)
        small_ok(g["css"])
    g = got["stockEtf"]
    assert g["etf"] == 1 and g["beta"] == 1 and g["fig"] == [] and g["oldWords"] == 0, g
    for k in ("fund", "gold", "reit", "bal"):
        g = got[k]
        assert g["etf"] == 0 and len(g["fig"]) == 1 and g["fig"][0].startswith("일부 종목(비중 ") and g["oldWords"] == 1, (k, g)
    assert got["fund"]["fig"][0] == f"일부 종목(비중 {got['fundOnly']}%)은 베타·변동성 자료가 없어요. 위험 수치는 나머지 종목으로 계산했어요."
    g = got["fundEtf"]
    assert g["etf"] == 1 and g["fig"] == [f"일부 종목(비중 {got['fundShare']}%)은 베타·변동성 자료가 없어요. 위험 수치는 나머지 종목으로 계산했어요."], g
    assert got["eo"]["etf"] > 0 and abs(got["eo"]["fig"] - got["eo"]["rest"]) < 1e-12, got["eo"]
    for k in ("cushion", "plain"):
        g = got[k]
        assert g["etf"] == 0 and g["fig"] == [] and g["beta"] == 0 and g["oldWords"] == 0 and g["mine"] == 1, (k, g)


def test_the_etf_line_b_without_a_2022_figure():
    # more than half of the money left out (half) or all of it (none): the ETF line in place of the old lines, which stay only where true
    got = run("""
      const L = LOADW({ '005380': noBeta, '000660': noBeta });
      out = {
        etfHalf: y5(L, [['005930', 1], ['QQQ', 10]]),                                 // the ETF is most of the money
        etfNone: y5(L, [['QQQ', 1]]),                                                 // only an ETF
        etfsNone: y5(L, [['QQQ', 1], ['SPY', 1], ['069500', 10]]),
        stockNone: y5(L, [['005380', 10]]),                                           // as before: no ETF, the old lines
        stockHalf: y5(L, [['005930', 1], ['005380', 10]]),
        fundNone: y5(L, [['088980', 100]]),                                           // a listed fund alone: as before
        // an ETF and stocks without β that are by themselves more than half: the half line is true for them, with the ETF line
        bigRest: y5(L, [['005930', 1], ['005380', 10], ['QQQ', 1]]),
        // an ETF and stocks without β that are not more than half by themselves: the ETF line only
        smallRest: y5(L, [['005930', 4], ['005380', 3], ['QQQ', 1]]),
        // all left out: an ETF and a fund (the fund by itself not more than half · more than half)
        fundSmall: y5(L, [['QQQ', 1], ['088980', 50]]), fundBig: y5(L, [['QQQ', 1], ['088980', 200]]) };
      const v = (rows) => { const vw = P.pfRows(deckOf(rows), ctxOf(L)); const r = P.range2022(vw, Y.R2022); const e = P.etfOut2022(vw, Y.R2022);
        return [r.ok, r.why || null, Math.round(e.rest * 1000) / 1000, Math.round((e.etf + e.rest) * 1000) / 1000]; };
      out.why = { bigRest: v([['005930', 1], ['005380', 10], ['QQQ', 1]]), smallRest: v([['005930', 4], ['005380', 3], ['QQQ', 1]]),
        fundSmall: v([['QQQ', 1], ['088980', 50]]), fundBig: v([['QQQ', 1], ['088980', 200]]), etfHalf: v([['005930', 1], ['QQQ', 10]]) };""")
    w = got["why"]
    assert w["bigRest"][:2] == [False, "half"] and w["bigRest"][2] > 0.5, w
    assert w["smallRest"][:2] == [False, "half"] and w["smallRest"][2] <= 0.5 and w["smallRest"][3] > 0.5, w
    assert w["fundSmall"][:2] == [False, "none"] and w["fundSmall"][2] <= 0.5 and w["fundBig"][:2] == [False, "none"] and w["fundBig"][2] > 0.5, w
    assert w["etfHalf"][:2] == [False, "half"] and w["etfHalf"][2] == 0, w
    for k in ("etfHalf", "etfNone", "etfsNone", "smallRest", "fundSmall"):
        g = got[k]
        assert g["etf"] == 1 and g["half"] == 0 and g["none"] == 0 and g["oldWords"] == 0 and g["mine"] == 0, (k, g)
    for k in ("bigRest", "fundBig"):
        g = got[k]
        assert g["etf"] == 1 and g["half"] == 1 and g["none"] == 0, (k, g)
    assert got["stockNone"]["none"] == 1 and got["stockNone"]["half"] == 0 and got["stockNone"]["etf"] == 0
    assert got["stockHalf"]["half"] == 1 and got["stockHalf"]["none"] == 0 and got["stockHalf"]["etf"] == 0
    assert got["fundNone"]["none"] == 1 and got["fundNone"]["etf"] == 0


def test_the_plan_cannot_hold_an_etf_without_a_2022_figure():
    # 매수 계획 (plan.jsx) keeps its lines: its holdings are company shares from the screen or 꼭 담을 종목, and the cushion ETFs, which have
    # their real 2022 result, so no ETF there is ever left out of its 2022 figure
    got = run("""
      const L = mk(DATA0, CORP0);
      out = { uni: ['kr', 'us'].flatMap((m) => E.universe(DATA0.stocks, m)).filter((s) => s.etf === true || s.fund).map((s) => s.t),
        pin: DC.pinnable(L, 'KODEX', []).concat(DC.pinnable(L, 'QQQ', []), DC.pinnable(L, '088980', [])).map((s) => s.t),
        cushion: E.CUSHION_ASSETS.map((c) => Y.R2022.etf[c.t] != null) };""")
    assert got["uni"] == [] and got["pin"] == [] and got["cushion"] == [True, True], got
    assert "riskEtf" not in read("src/v2/plan.jsx")


def test_the_map_one_far_line_h_only_with_exactly_one_far_company():
    got = run("""
      const one = (L, t) => { const html = page(L, t, 'value-more');
        return [ui(html, 'co-map-far'), ui(html, 'co-map-far-line'), count(html, C2.co.map.oneFar), ui(html, 'co-map'), ui(html, 'co-map-few'),
          count(html, C2.co.map.title)]; };
      // 방산 in the fixture: 012450 with 3 other Korean companies; two more join it, one far (ROE 150%) or more
      const grp = (extra) => LOADW({ '373220': (s) => { s.ind = 'defense'; s.roe = 12; s.pbr = 2.1; },
        '402340': (s) => { s.ind = 'defense'; s.roe = 150; s.pbr = 3.3; }, ...extra });
      const L1 = grp({}), L2 = grp({ '000660': (s) => { s.ind = 'defense'; s.roe = -220; s.pbr = 1.4; } });
      const L0 = grp({ '402340': (s) => { s.ind = 'defense'; s.roe = 40; s.pbr = 3.3; } });           // none far: the map
      const L3 = LOADW({ '402340': (s) => { s.ind = 'defense'; s.roe = 150; s.pbr = 3.3; } });          // 3 inside + 1 far: too few
      out = { one: one(L1, '012450'), two: one(L2, '012450'), none: one(L0, '012450'), few: one(L3, '012450'),
        far: one(L1, '402340'),                                         // the far company's own page: its map (5 inside), never the line
        noRoe: one(grp({ '012450': (s) => { s.roe = null; } }), '012450'), noPbr: one(grp({ '012450': (s) => { s.pbr = null; s.bps = null; } }), '012450') };
      out.css = css(page(L1, '012450', 'value-more'), 'co-map-far-line');
      // the helper against roePbrMap and roePbrMapFew: at most one of the three, the line exactly for one far company
      const me = { t: 'X0', cls: 'kr', ind: 'g', roe: 10, pbr: 1, price: 1 };
      const peer = (i, roe = 5 + i, pbr = 1 + i / 10) => ({ t: 'P' + i + '0', cls: 'kr', ind: 'g', roe, pbr, price: 1 });
      const g = (n, extra = []) => [me, ...Array.from({ length: n }, (_, i) => peer(i)), ...extra];
      const tri = (s, grp) => [K.roePbrMapOneFar(s, grp), K.roePbrMapFew(s, grp), K.roePbrMap(s, grp) != null];
      out.helper = { oneFar: tri(me, g(4, [peer(8, 150)])), oneFarNeg: tri(me, g(4, [peer(8, -101)])), edge: tri(me, g(4, [peer(8, 100)])),
        twoFar: tri(me, g(4, [peer(8, 150), peer(9, -220)])), fiveIn: tri(me, g(5, [peer(8, 150)])), threeIn: tri(me, g(3, [peer(8, 150)])),
        farNoPbr: tri(me, g(4, [peer(8, 150, 0)])), farNoRoe: tri(me, g(4, [peer(8, null)])),
        meNoRoe: tri({ ...me, roe: null }, g(4, [peer(8, 150)])), meNoPbr: tri({ ...me, pbr: 0 }, g(4, [peer(8, 150)])),
        meFar: tri({ ...me, roe: 300 }, g(4, [peer(8, 150)])),
        pref: K.roePbrMapOneFar({ ...me, t: 'X5' }, g(4, [peer(8, 150)])), etc: K.roePbrMapOneFar({ ...me, ind: 'etc' }, g(4, [peer(8, 150)])),
        fund: K.roePbrMapOneFar({ ...me, cls: 'bond' }, g(4, [peer(8, 150)])), us: K.roePbrMapOneFar({ ...me, cls: 'us' }, g(4, [peer(8, 150)])) };""")
    assert got["one"] == [1, 1, 1, 0, 0, 1], got["one"]                  # the card with its title and the line, no map, no few line
    assert got["two"][:5] == [0, 0, 0, 0, 0], got["two"]                 # two far companies: "한 곳" would not be true, as before
    assert got["none"][:5] == [0, 0, 0, 1, 0], got["none"]
    assert got["few"][:5] == [0, 0, 0, 0, 1], got["few"]                 # 4 other companies with both numbers: the few line, not this
    assert got["far"][:5] == [0, 0, 0, 1, 0], got["far"]
    for k in ("noRoe", "noPbr"):
        assert got[k][:5] == [0, 0, 0, 0, 0], (k, got[k])
    small_ok(got["css"])
    h = got["helper"]
    assert h["oneFar"] == [True, False, False] and h["oneFarNeg"] == [True, False, False], h
    assert h["edge"] == [False, False, True], h                          # exactly 100% is inside the map
    assert h["twoFar"] == [False, False, False] and h["fiveIn"] == [False, False, True] and h["threeIn"] == [False, True, False], h
    assert h["farNoPbr"] == [False, True, False] and h["farNoRoe"] == [False, True, False], h   # without both numbers: not a company to compare
    assert h["meNoRoe"] == [False, False, False] and h["meNoPbr"] == [False, False, False], h
    assert h["meFar"] == [True, False, False], h                         # the company's own ROE does not matter
    assert h["pref"] is False and h["etc"] is False and h["fund"] is False and h["us"] is True, h
    for k, v in h.items():
        if isinstance(v, list):
            assert sum(v) <= 1, (k, v)                                    # never two of map · few line · this line
