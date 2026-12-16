# -*- coding: utf-8 -*-
"""say-why, batch G (Jack, 2026-12-15, his answers to the 12-14 question 9 b · e and the 12-15 questions 17, 18c and 19) — run in Node.

Each line shows only where it is true, next to the thing it explains. Fixture data only (no stock or day of real data is needed):
- 9 b (audit row 46): 가치 자세히, in the 업종 지도's place (its title kept): '같은 업종에 비교할 회사가 5곳이 안 돼 지도를 그리지 않았어요.'
  when fewer than 5 OTHER companies of the group have both numbers (ROE and a PBR above 0; a peer the map leaves out only for its
  |ROE| above 100% still counts: #261 review B1) while the company has its own ROE and PBR (company.js roePbrMapFew). Never with a map,
  never where 5 or more other companies have both numbers, never without the company's own numbers, never for a 우선주 or a company
  with no industry group.
- 9 c (row 48, '업종 분류가 없어 …') is not in this batch (#261 review B2: the app cannot tell a company with no classification from one
  whose small group the pipeline dropped or whose Yahoo industry it does not map).
- 9 e (row 23): the 내 기준 card's '자료가 없는 칸은 –로 표시했어요.' leaves out the rows 요약's tiles already explain in words
  (company.jsx pageSaidRows). The sheet keeps its own rule (it covers the tiles).
- 18c · 19: the 가치 tile and tab: '순자산이 마이너스라 PBR을 계산하지 않았어요.' when there is no PBR because the equity is below zero:
  Korean, the 사업보고서's equity below 0 and the latest 자본잠식 check below the capital; US, Yahoo's latest-quarter common equity
  (qeq) below 0 (company.js pbrNegOf). 부분 자본잠식 (equity above 0) usually keeps its PBR and never gets the line (036420 · 284620:
  no PBR on the owners' basis, no line).
- 17: 두 종목 비교's PBR cell: "–" with '인프라펀드와 금현물은 회사가 아니라서 PER·PBR이 없어요.' for exactly 088980 · 415640 · 04020000
  (fcur.js INFRA_GOLD, equal to fetch_data.py's 인프라 funds and GOLD_SPOT). Never 094800 맵스리얼티 (a real-estate fund).
"""
import ast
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
MODS = {"E": "src/v2/engine.js", "K": "src/v2/company.js", "CO": "src/v2/company.jsx", "CT": "src/v2/cotabs.jsx", "CP": "src/copy/v2.js",
        "UI": "src/v2/ui.jsx", "Y": "src/v2/y2022.js", "FC": "src/v2/fcur.js", "Cm": "src/v2/compare.jsx", "Ed": "src/v2/edit.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
# Jack, 2026-12-15, verbatim
MAP = "같은 업종에 비교할 회사가 5곳이 안 돼 지도를 그리지 않았어요."
NEG = "순자산이 마이너스라 PBR을 계산하지 않았어요."
INFRA = "인프라펀드와 금현물은 회사가 아니라서 PER·PBR이 없어요."
DASH = "자료가 없는 칸은 –로 표시했어요."
NEW = {("co", "map", "few"): MAP, ("co", "tiles", "pbrNeg"): NEG, ("co", "infraPbr"): INFRA}
_B = {}


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-saywhyg2-")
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
    "const { E, K, CO, CT, CP, UI, Y, FC, Cm, Ed } = B; const C2 = CP.C;\n"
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
    # exact data, as the pipeline writes it (test_say_why_7's way)
    "DATA0.divCheck = { v: 1 };\n"
    "for (const s of DATA0.stocks) if (s.cls === 'kr' && Array.isArray(s.dps3)) { s.dps3a = s.dps3.slice(); s.dpsF = [1, 1, 1]; s.divSt = 'same';"
    " if (s.price > 0 && s.dps3[0] != null) s.dyt = Math.round(s.dps3[0] / s.price * 10000) / 100; }\n"
    "for (const s of DATA0.stocks) if (s.beta != null) s.betaSE = 0.1;\n"
    "E.setDataShape(DATA0);\n"
    "const mk = (d, c) => ({ status: 'ok', data: d, corp: c, macro: MACRO, missing: [], fresh: { md: null, days: 0, stale: false },"
    " r2022: Y.R2022, byT: new Map(d.stocks.map((s) => [s.t, s])), coByT: new Map(c.companies.map((x) => [x.t, x])), preview: false });\n"
    # one stock changed (fs: its data.json row, fc: its corp.json row), on fresh copies
    "const LOAD = (t, fs = () => {}, fc = () => {}) => { const d = clone(DATA0), c = clone(CORP0); const s = d.stocks.find((x) => x.t === t);"
    " const o = c.companies.find((x) => x.t === t); fs(s); if (o) fc(o); return mk(d, c); };\n"
    "const STORE = { data: { decks: [], notes: {}, assume: {} }, writable: false };\n"
    "const NAV = { setTab() {}, more() {}, back() {}, onWhy() {} };\n"
    "const page = (L, code, ctab = null) => renderToStaticMarkup(h(UI.ModeContext.Provider, { value: { preview: false } },"
    " h(CO.Company, { load: L, store: STORE, setStoreData() {}, pad: 0, code, ctab, disc: { status: 'none' }, nav: NAV })));\n"
    "const tabs = (L, code) => ({ summary: page(L, code), value: page(L, code, 'value'), more: page(L, code, 'value-more') });\n"
    "const all = (T) => Object.values(T).join('');\n"
    # no PBR (and so no 가치 score) · an equity below zero, as the pipeline writes them
    "const noPbr = (s) => { s.pbr = null; s.bps = null; delete s.vz; };\n"
    "const neg = (o) => { o.eq = -1200; o.fl = { ...(o.fl || {}), imp: 1 }; o.flRan = ['cr', 'icr', 'l3', 'imp']; };\n"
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
        assert key in rows and rows[key][0] == v and rows[key][1].startswith("Jack, 2026-12-15"), key
    src = read("src/copy/v2.js")
    for v in NEW.values():
        assert src.count(json.dumps(v, ensure_ascii=False)) == 1, v          # one key per line


@pytest.mark.parametrize("built", ["app.html", "app-preview.html"])
def test_built_once_into_the_app(built):
    html = read(built)
    for v in NEW.values():
        assert html.count(v) == 1, (built, v)


def test_the_map_few_line_9b_only_where_the_peers_are_too_few():
    got = run("""
      const one = (L, t) => { const html = page(L, t, 'value-more');
        return [ui(html, 'co-map-few'), ui(html, 'co-map-few-line'), count(html, C2.co.map.few), ui(html, 'co-map'), count(html, C2.co.map.title)]; };
      out = { few: one(LOAD('012450'), '012450'),                                   // 방산: 3 other companies in the fixture
        drawn: one(LOAD('005930'), '005930'),                                       // a map: no line
        noRoe: one(LOAD('012450', (s) => { s.roe = null; }), '012450'),             // no own ROE: the map is out for that, no line
        noPbr: one(LOAD('012450', (s) => { s.pbr = null; s.bps = null; }), '012450'),
        usAlone: one(LOAD('AAPL', (s) => { s.ind = 'zzz-alone'; }), 'AAPL'),        // a US group of one
        usNoGroup: one(LOAD('AAPL', (s) => { delete s.ind; }), 'AAPL'),             // no group at all: not this reason
        usEtc: one(LOAD('AAPL', (s) => { s.ind = 'etc'; }), 'AAPL') };
      out.css = css(page(LOAD('012450'), '012450', 'value-more'), 'co-map-few-line');
      // the helper against roePbrMap itself: the line exactly when the map is out for too few peers
      const me = { t: 'X0', cls: 'kr', ind: 'g', roe: 10, pbr: 1, price: 1 };
      const peer = (i, roe = 5 + i, pbr = 1 + i / 10) => ({ t: 'P' + i + '0', cls: 'kr', ind: 'g', roe, pbr, price: 1 });
      const g = (n, extra = []) => [me, ...Array.from({ length: n }, (_, i) => peer(i)), ...extra];
      const pair = (s, grp) => [K.roePbrMapFew(s, grp), K.roePbrMap(s, grp) != null];
      out.helper = { four: pair(me, g(4)), five: pair(me, g(5)), farRoe: pair(me, g(4, [peer(8, 150)])), zeroPbr: pair(me, g(4, [peer(8, 8, 0)])),
        noPeerRoe: pair(me, g(4, [peer(8, null)])), meNoRoe: pair({ ...me, roe: null }, g(4)), meNoPbr: pair({ ...me, pbr: 0 }, g(4)),
        pref: K.roePbrMapFew({ ...me, t: 'X5' }, g(4)), etc: K.roePbrMapFew({ ...me, ind: 'etc' }, g(4)), fund: K.roePbrMapFew({ ...me, cls: 'bond' }, g(4)),
        meFarRoe: pair({ ...me, roe: 150 }, g(4)),
        // #261 review B1: 5 other companies with both numbers, one of them (or two) beyond the map's ±100% ROE: no map and no line
        fiveOneFar: pair(me, g(4, [peer(8, 150)])), fiveTwoFar: pair(me, g(3, [peer(8, 150), peer(9, -220)])),
        fourOneFar: pair(me, g(3, [peer(8, 150)])) };
      // #261 round-2 review S1: the page itself, not only the helper: 방산 with 5 other companies that have ROE and PBR, one of them
      // beyond ±100% ROE (so the map is out), must show no card, no line and no map
      const L5 = (() => { const d = clone(DATA0), c = clone(CORP0);
        const set = (t, roe, pbr) => { const s = d.stocks.find((x) => x.t === t); s.ind = 'defense'; s.roe = roe; s.pbr = pbr; };
        set('373220', 12, 2.1); set('402340', 150, 3.3);
        return mk(d, c); })();
      out.fiveFarPage = one(L5, '012450');""")
    assert got["few"] == [1, 1, 1, 0, 1], got["few"]                 # the card with its title and the line, no map
    assert got["drawn"][:4] == [0, 0, 0, 1], got["drawn"]
    for k in ("noRoe", "noPbr", "usNoGroup", "usEtc"):
        assert got[k][:4] == [0, 0, 0, 0], (k, got[k])
    assert got["usAlone"][:4] == [1, 1, 1, 0], got["usAlone"]
    small_ok(got["css"])
    h = got["helper"]
    assert h["four"] == [True, False] and h["five"] == [False, True]
    # a peer without both numbers (PBR 0, no ROE) is not one to compare with; a peer the map leaves out only for its |ROE| above 100%
    # has both numbers, so it counts (#261 review B1): with 4 + that one there are 5, so no line (and no map: its wording waits for Jack)
    assert h["farRoe"] == [False, False] and h["zeroPbr"] == [True, False] and h["noPeerRoe"] == [True, False]
    assert h["fiveOneFar"] == [False, False] and h["fiveTwoFar"] == [False, False]
    assert h["fourOneFar"] == [True, False]                          # 4 with both numbers, one of them far: fewer than 5, the line
    assert h["meNoRoe"] == [False, False] and h["meNoPbr"] == [False, False]
    assert h["pref"] is False and h["etc"] is False and h["fund"] is False
    assert h["meFarRoe"] == [True, False]                            # the company's own ROE does not matter for the count
    assert got["fiveFarPage"][:4] == [0, 0, 0, 0], got["fiveFarPage"]   # 5 other companies, one far: no card, no line, no map


def test_the_negative_equity_line_18c_19():
    got = run("""
      const one = (L, t) => { const T = tabs(L, t); return [ui(T.summary, 'tile-pbr-neg'), ui(T.value, 'co-pbr-neg'), count(all(T), C2.co.tiles.pbrNeg),
        count(all(T), C2.co.tiles.pbrMissing)]; };
      const tileNum = (L, t) => (text(page(L, t)).match(/PBR [0-9.]+배[^\\n]*/) || [null])[0];
      out = { kr: one(LOAD('005930', noPbr, neg), '005930'),
        // the latest check found the equity at or above the capital: a later quarter is positive, no line
        krLater: one(LOAD('005930', noPbr, (o) => { neg(o); o.fl = {}; }), '005930'),
        krNoCheck: one(LOAD('005930', noPbr, (o) => { neg(o); o.fl = null; o.flRan = ['cr', 'icr', 'l3']; }), '005930'),
        // 부분 자본잠식: the equity above 0 (below the capital) and no PBR for another reason: not this line
        krPartialNoPbr: one(LOAD('005930', noPbr, (o) => { neg(o); o.eq = 300; }), '005930'),
        krZero: one(LOAD('005930', noPbr, (o) => { neg(o); o.eq = 0; }), '005930'),
        pref: one(LOAD('005935', noPbr, neg), '005935'),
        us: one(LOAD('AAPL', (s) => { noPbr(s); s.qeq = -500; }), 'AAPL'),
        usPos: one(LOAD('AAPL', (s) => { noPbr(s); s.qeq = 500; }), 'AAPL'), usZero: one(LOAD('AAPL', (s) => { noPbr(s); s.qeq = 0; }), 'AAPL'),
        usNone: one(LOAD('AAPL', noPbr), 'AAPL'),
        usPbr0: one(LOAD('AAPL', (s) => { noPbr(s); s.pbrZero = true; s.qeq = -500; }), 'AAPL'),
        usFcur: one(LOAD('AAPL', (s) => { noPbr(s); s.per = null; s.dy = null; s.fcur = 'JPY'; s.qeq = -500; }), 'AAPL'),
        usFgn: one(LOAD('AAPL', (s) => { noPbr(s); s.fgnCut = { pbr: 'nocompare' }; s.qeq = -500; }), 'AAPL') };
      // a PBR in the data (부분 자본잠식, or a later quarter positive): the PBR as usual, never the line
      { const L = LOAD('005930', () => {}, (o) => { o.eq = 300; o.fl = { imp: 1 }; o.flRan = ['cr', 'icr', 'l3', 'imp']; });
        out.partial = [one(L, '005930'), tileNum(L, '005930'), K.valueTile(L.byT.get('005930'), K.groupOf(L.data.stocks, L.byT.get('005930'))).rule]; }
      { const L = LOAD('005930', () => {}, neg); out.krPbr = [one(L, '005930'), tileNum(L, '005930')]; }
      { const L = LOAD('AAPL', (s) => { s.qeq = -500; }); out.usPbr = [one(L, 'AAPL'), tileNum(L, 'AAPL')]; }
      out.css = [css(page(LOAD('005930', noPbr, neg), '005930'), 'tile-pbr-neg'), css(page(LOAD('005930', noPbr, neg), '005930', 'value'), 'co-pbr-neg')];""")
    assert got["kr"] == [1, 1, 2, 0], got["kr"]                      # the tile and the tab, never with row 16's line
    assert got["us"] == [1, 1, 2, 0], got["us"]
    for k in ("krLater", "krNoCheck", "krPartialNoPbr", "krZero", "pref", "usPos", "usZero", "usNone", "usPbr0", "usFcur", "usFgn"):
        assert got[k][:3] == [0, 0, 0], (k, got[k])
    assert got["partial"][0] == [0, 0, 0, 0] and got["partial"][1] and got["partial"][1].startswith("PBR 2.27배") and got["partial"][2] != "na"
    assert got["krPbr"][0] == [0, 0, 0, 0] and got["krPbr"][1] and got["krPbr"][1].startswith("PBR 2.27배")
    assert got["usPbr"][0] == [0, 0, 0, 0] and got["usPbr"][1]
    for st in got["css"]:
        small_ok(st)


def test_the_card_dash_line_leaves_out_rows_the_tiles_explain_9e():
    got = run("""
      const rows = (L, t) => { const s = L.byT.get(t); const m = new Map(K.cardRanks(s, L.data.stocks).rows.map((r) => [r.id, r]));
        return ['value', 'div'].map((id) => m.get(id)); };
      const one = (L, t) => { const s = L.byT.get(t), co = L.coByT.get(t) || null, html = page(L, t);
        return { card: ui(html, 'co-fit-dash'), sheet: CO.fitDashShown(s, co, rows(L, t)), page: [...CO.pageSaidRows(L, s)].sort(),
                 blank: rows(L, t).filter((r) => r && r.blank).map((r) => r.id) }; };
      out = { neg: one(LOAD('005930', noPbr, neg), '005930'),                     // 가치 blank, the tile says why
        bare: one(LOAD('005930', (s) => { delete s.vz; }), '005930'),             // 가치 blank, nothing says why
        mixed: one(LOAD('009150', (s) => { noPbr(s); s.dyt = null; }, neg), '009150'),   // 가치 explained, 배당 not (no verified yield, no mark)
        usNeg: one(LOAD('AAPL', (s) => { noPbr(s); s.qeq = -500; }), 'AAPL'),
        ok: one(LOAD('005930'), '005930') };
      // a dividend per share not found (row 17's tile line): the 배당 row is explained by it
      out.dps = one(LOAD('005930', (s) => { s.dps = null; s.dps3a = [null, 361, 361]; s.dyt = null; s.dy = null; }), '005930');
      // a hidden yield the pipeline marked (dvLine 4: the 배당 tile's own hidden-yield line): the 배당 row is explained by it (#261 review N1)
      { const hid = (s) => { s.dps = null; s.dps3a = [null, null, null]; s.dps3 = [null, null, null]; delete s.dyt; s.dvLine = 4; };
        out.hid = one(LOAD('005930', hid), '005930'); const html = page(LOAD('005930', hid), '005930');
        out.hidTile = [ui(html, 'div-missing-hidden'), count(html, C2.co.div.missingHidden)]; }
      // no statements at all: the rows made from statements, never 낮은 변동성 · 추세 · 규모
      out.noStmt = [...CO.pageSaidRows(LOAD('0011T0', (s) => { s.fy = null; }, (o) => { o.fy = null; }), DATA0.stocks.find((x) => x.t === '0011T0'))].sort();
      { const L = mk(DATA0, CORP0); const seen = new Set();
        for (const s of DATA0.stocks) if (K.findCompany(L, s.t)) for (const id of CO.pageSaidRows(L, s)) seen.add(id);
        out.seen = [...seen].sort(); }""")
    assert got["neg"]["blank"] == ["value"] and got["neg"]["page"] == ["value"] and got["neg"]["card"] == 0
    assert got["neg"]["sheet"] is True                               # the sheet covers the tiles: its rule is unchanged
    assert got["bare"]["blank"] == ["value"] and got["bare"]["page"] == [] and got["bare"]["card"] == 1
    assert got["mixed"]["blank"] == ["value", "div"] and got["mixed"]["page"] == ["value"] and got["mixed"]["card"] == 1
    assert got["usNeg"]["blank"] == ["value"] and got["usNeg"]["page"] == ["value"] and got["usNeg"]["card"] == 0
    assert got["ok"]["blank"] == [] and got["ok"]["card"] == 0
    assert "div" in got["dps"]["blank"] and "div" in got["dps"]["page"] and got["dps"]["card"] == 0, got["dps"]
    assert got["hidTile"][0] == 1 and got["hidTile"][1] >= 1, got["hidTile"]            # the tile says why the yield is hidden
    assert "div" in got["hid"]["blank"] and "div" in got["hid"]["page"] and got["hid"]["card"] == 0, got["hid"]
    assert got["hid"]["sheet"] is True                               # the sheet keeps its own rule (it covers the tiles)
    assert got["noStmt"] == ["div", "growth", "profit", "stable", "value"], got["noStmt"]
    assert set(got["seen"]) <= {"value", "div", "growth", "profit", "stable"}, got["seen"]


def test_infra_funds_and_gold_in_compare_17():
    got = run("""
      const L = mk(DATA0, CORP0);
      const ctx = { stocks: L.data.stocks, points: { value: 3, div: 2 }, names: Ed.indNames(L.data.stocks), load: L, groups: null, row: null };
      const cells = (s) => Cm.compareCells(s, s ? L.coByT.get(s.t) || null : null, ctx);
      const pbr = (s) => { const c = cells(s).pbr; return [c.text, c.note, c.data.blank || null]; };
      const base = L.byT.get('088980');
      const as = (t, nk) => ({ ...base, t, nk, etf: true, fund: true });          // the real rows are flagged as funds
      out = { k088980: pbr(base), k415640: pbr(as('415640', 'KB발해인프라')), gold: pbr(L.byT.get('04020000')),
        k094800: pbr(as('094800', '맵스리얼티')), k069500: pbr(L.byT.get('069500')), spy: pbr({ ...L.byT.get('SPY'), pbr: null }),
        withPbr: pbr({ ...base, pbr: 1.1 }), na: C2.co.tiles.na,
        once: Cm.oneFundLine(cells(base), cells(L.byT.get('04020000'))).map((c) => [c.pbr.text, c.pbr.note]),
        set: [...FC.INFRA_GOLD].sort() };""")
    for k in ("k088980", "k415640", "gold"):
        assert got[k] == ["–", INFRA, "infra"], (k, got[k])
    assert got["k094800"] == [got["na"], None, None], got["k094800"]          # a real-estate fund: as before, no line
    assert got["k069500"] == [got["na"], None, None], got["k069500"]
    assert got["spy"][2] == "fund" and got["spy"][1] != INFRA
    assert got["withPbr"][0].endswith("배") and got["withPbr"][1] is None   # never beside a number
    assert got["once"] == [["–", INFRA], ["–", None]]                       # once per table
    assert got["set"] == ["04020000", "088980", "415640"]


def test_the_infra_set_is_the_pipelines():
    src = read("fetch_data.py")
    funds = ast.literal_eval(re.search(r"^KR_LISTED_FUNDS = (\{.*?\})", src, re.M).group(1))
    gold = ast.literal_eval(re.search(r"^GOLD_SPOT = (\"[^\"]+\")", src, re.M).group(1))
    want = sorted([t for t, nm in funds.items() if "인프라" in nm] + [gold])
    js = read("src/v2/fcur.js")
    got = sorted(re.findall(r'"([0-9A-Z]+)"', re.search(r"export const INFRA_GOLD = new Set\(\[(.*?)\]\)", js).group(1)))
    assert got == want == ["04020000", "088980", "415640"], (got, want)
    assert "094800" in funds and "094800" not in got                       # 맵스리얼티 (부동산 펀드): the line would not be true
    not_etf = re.findall(r'"([0-9A-Z]+)"', re.search(r"export const NOT_ETF = new Set\(\[(.*?)\]\)", read("src/v2/pf.js")).group(1))
    assert set(got) <= set(not_etf)
