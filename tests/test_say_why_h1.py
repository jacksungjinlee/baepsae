# -*- coding: utf-8 -*-
"""say-why, batch H1 (Jack, 2026-12-16, his answer H to the 12-16 update) — run in Node.

Each line shows only where it is true, next to the thing it explains. Fixture data only (no stock or day of real data is needed):
- H (map): 가치 자세히, in the 업종 지도 card's place (its title kept): '같은 업종에 숫자 차이가 너무 큰 회사가 한 곳 있어 이 지도는 그리지
  않았어요.' only when exactly ONE other company with both numbers has a ROE beyond ±100% and the other four are inside it, so that
  counting that one inside the range would make the five the map needs (company.js roePbrMapOneFar). Never with two or more far
  companies, never with a map, never where the few-companies line shows.
- H (equity below zero): '주주 몫의 순자산이 마이너스라 ROE와 PBR을 계산하지 않았어요.' is not shipped for the Korean pages it was meant for:
  both have a ROE (only the PBR is missing), so the line would not be true there; that case is still recorded as approved but not
  shipped. Since 2026-12-23 it ships for US companies whose equity is below zero, where ROE and PBR are both blank (key
  co.tiles.roePbrNeg; tests/test_us_neg_eq.py checks where it shows and that a Korean company never gets it).
(Answer B, the ETF line in 점검, is held for Jack's wording and is not in this file.)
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
        "Y": "src/v2/y2022.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
# Jack, 2026-12-16, verbatim
FAR = "같은 업종에 숫자 차이가 너무 큰 회사가 한 곳 있어 이 지도는 그리지 않았어요."
OWNERS = "주주 몫의 순자산이 마이너스라 ROE와 PBR을 계산하지 않았어요."
NEW = {("co", "map", "oneFar"): FAR}
_B = {}


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-saywhyh1-")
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
    "const { E, K, CO, CP, UI, Y } = B; const C2 = CP.C;\n"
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
    # exact data, as the pipeline writes it (test_say_why_g2's way)
    "DATA0.divCheck = { v: 1 };\n"
    "for (const s of DATA0.stocks) if (s.cls === 'kr' && Array.isArray(s.dps3)) { s.dps3a = s.dps3.slice(); s.dpsF = [1, 1, 1]; s.divSt = 'same';"
    " if (s.price > 0 && s.dps3[0] != null) s.dyt = Math.round(s.dps3[0] / s.price * 10000) / 100; }\n"
    "E.setDataShape(DATA0);\n"
    "const mk = (d, c) => ({ status: 'ok', data: d, corp: c, macro: MACRO, missing: [], fresh: { md: null, days: 0, stale: false },"
    " r2022: Y.R2022, byT: new Map(d.stocks.map((s) => [s.t, s])), coByT: new Map(c.companies.map((x) => [x.t, x])), preview: false });\n"
    # one or more stocks changed (on fresh copies): fs(row) per code
    "const LOADW = (ch = {}) => { const d = clone(DATA0), c = clone(CORP0); for (const [t, f] of Object.entries(ch)) f(d.stocks.find((x) => x.t === t)); return mk(d, c); };\n"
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
    assert html.count(OWNERS) == 1, built                                    # 2026-12-23: shipped once, for US companies (co.tiles.roePbrNeg)


def test_the_owners_equity_line_is_recorded_as_not_shipped():
    # 2026-12-23: one key, for the US case (tests/test_us_neg_eq.py); the Korean case stays recorded as approved but not shipped
    assert read("src/copy/v2.js").count(json.dumps(OWNERS, ensure_ascii=False)) == 1
    assert approved_rows()["co.tiles.roePbrNeg"][0] == OWNERS and approved_rows()["co.tiles.roePbrNeg"][1].startswith("Jack, 2026-12-16")
    doc = read("docs/tasks/v18.3-approved-in-chat.md")
    line = next((x for x in doc.splitlines() if OWNERS in x and not x.startswith("| `")), None)
    assert line is not None and "**Not shipped**" in line and "Jack, 2026-12-16" in line and "036420" in line, line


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
