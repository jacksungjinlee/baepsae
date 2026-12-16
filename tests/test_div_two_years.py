# -*- coding: utf-8 -*-
"""배당 탭의 최근 2년 (Jack's decision of 2026-12-16 evening, #249) — run in Node through the app's own modules.

A Korean payer whose share count changed (engine.divShareChanged: data.json divSt nc, no pipeline mark other than 1 · 2, not on
the unsure lists) used to show 배당을 줘요 with no bars and "주식 수가 바뀐 해가 있어 해마다 배당을 비교하지 않았어요." on its 배당 tab,
even when this year and last year were both on today's share count. Now, when only the year two back could not be put on today's
share count (engine.divTwoYears: this report and last year are the cut check's first pair as the report gave them, divCutPairs
case b, and the year two back has a report figure but no figure on today's share count), the company page compares those two
years like any other stock (the trend headline, the 요약 tile's phrase, two bars) with Jack's line under the bars:
「{y}년 배당은 지금 주식 수 기준으로 맞추지 못해 빼고 최근 2년만 비교했어요.」 ({y}: the year left out). The old line no longer shows
there. Everything else stays as it was: divSt nd (the factor could not be derived), last year not on today's share count, a
recalculated last year, a year two back with no report figure, a pipeline mark 3 · 4 or an unsure check, no verified yield, a
우선주, a US stock and files before exact data. Fixture-only: no stock or day of real data is needed.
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
MODS = {"E": "src/v2/engine.js", "K": "src/v2/company.js", "CO": "src/v2/company.jsx", "CP": "src/copy/v2.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
# Jack, 2026-12-16 evening (#249), verbatim
TWO = "{y}년 배당은 지금 주식 수 기준으로 맞추지 못해 빼고 최근 2년만 비교했어요."
# say-why 11 (Jack, 2026-12-13): still the line where the years really are not compared
YEARS = "주식 수가 바뀐 해가 있어 해마다 배당을 비교하지 않았어요."
_B = {}


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-divtwo-")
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


# Fixture stocks (tests/fixtures/v2), made exact data as the pipeline would (divSt same unless set below), with the 12-16 shapes:
#   011200 HMM-like      nc, [700, 600, -] on today's count, 2023 left out      -> raised, two bars, Jack's line (2023)
#   017670 cut           nc, [1660, 3540, -]                                     -> cut, two bars, Jack's line
#   003670 포스코퓨처엠-like nc, last year paid 0: [250, 0, -]                      -> raised (0 -> 250), bars 0 and 250, Jack's line
#   051910 nd            nd, [2000, 1000, -] (the factor could not be derived)    -> as before: 배당을 줘요, no bars, no line
#   012450 한화에어로-like nc, last year not on today's count: [7000, -, 1800]      -> as before: the years line
#   010950 recalculated  nc, last year 125 per old share = 62.5 today (dpsF 2)   -> as before: the years line
#   086520 no figure     nc, the report has no figure two years back (dps3 [150, 100, -]) -> as before: the years line
#   000270 mark 3        nc with dvLine 3 (the dividend table disagrees)         -> as before: no line
#   012330 unsure        nc, divCheck proof.dataT                                -> as before: no line
#   034730 no yield      nc, [8000, 7000, -] but no verified yield (dyt blank)   -> as before: no line, no trend
#   066570 all three     nc, yet all three years on today's count (nothing left out) -> as before: the years line
#   000150 no dividend   nc, 0 this year and last ([0, 0, -])                    -> as before: 배당이 없어요
#   042700 drift 9.7%    nc, [800, 720, -], shares paid +9.7% between the two years -> raised, Jack's line (within the 15% band)
#   024110 rights issue  nc, [1048, 1065, -], shares paid +48% between the two years -> as before: the years line (2024 not clearly
#                        on today's share count either: 신한알파리츠 · 디앤디플랫폼리츠 on the 12-16 data)
#   033780 no totals     nc, [6000, 5400, -], no 현금배당금총액                     -> as before: the years line
#   005935 우선주          nc, [361, 300, -]                                       -> as before (never compared)
#   005930 same          comparable as a whole                                   -> unchanged (3 bars, no line)
SHAPES = """
const set = (t, o) => Object.assign(st(t), o);
// the report's own 현금배당금총액 (corp.json cash3, 억원): shares paid = cash ÷ 주당 배당
const cash = (t, c) => { CORP.companies.find((x) => x.t === t).cash3 = c; };
set('011200', { divSt: 'nc', dps: 700, dps3: [700, 600, 700], dps3a: [700, 600, null], dpsF: [1, 1, null] });
cash('011200', [6602.68, 5286.24, 4823.28]);                       // HMM: 943M · 881M shares paid (+7%, within the band)
set('017670', { divSt: 'nc', dps3a: [1660, 3540, null], dpsF: [1, 1, null] });
cash('017670', [3486, 7434, 7434]);                                 // 210M shares paid both years
set('003670', { divSt: 'nc', dps: 250, dps3: [250, 0, 250], dps3a: [250, 0, null], dpsF: [1, null, null] });
cash('003670', [222.38, 0, 193.55]);                                // last year paid 0: no count needed
set('051910', { divSt: 'nd', dps3a: [2000, 1000, null], dpsF: [1, 1, null] });
// the pages left as they are have totals that agree (the same shares paid both years), so each stays for its own reason
for (const [t, d] of [['051910', [2000, 1000, 3500]], ['086520', [150, 100, null]], ['066570', [1350, 1000, 800]], ['000270', [6800, 6500, 5600]],
  ['012330', [6500, 6000, 4500]]]) cash(t, d.map((x) => (x == null ? null : x / 10)));
set('012450', { divSt: 'nc', dps3a: [7000, null, 1800], dpsF: [1, null, 1] });
set('010950', { divSt: 'nc', dps3a: [330, 62.5, null], dpsF: [1, 2, null] });
set('086520', { divSt: 'nc', dps3: [150, 100, null], dps3a: [150, 100, null], dpsF: [1, 1, null] });
set('000270', { divSt: 'nc', dvLine: 3, dps3a: [6800, 6500, null], dpsF: [1, 1, null] });
set('012330', { divSt: 'nc', dps3a: [6500, 6000, null], dpsF: [1, 1, null] });
set('034730', { divSt: 'nc', dps3a: [8000, 7000, null], dpsF: [1, 1, null] }); delete st('034730').dyt;
cash('034730', [800, 700, 500]);                                    // 10M shares paid both years: only the yield is missing
set('066570', { divSt: 'nc', dps3a: [1350, 1000, 800], dpsF: [1, 1, 1] });
set('000150', { divSt: 'nc', dps: 0, dps3: [0, 0, 2000], dps3a: [0, 0, null], dpsF: [null, null, null], dyt: 0 });
set('042700', { divSt: 'nc', dps3a: [800, 720, null], dpsF: [1, 1, null] });
cash('042700', [836, 686.2, 400]);                                  // 동운아나텍-like: 104.5M · 95.3M shares paid (+9.7%: a 10% 주식배당)
set('024110', { divSt: 'nc', dps3a: [1048, 1065, null], dpsF: [1, 1, null] });
cash('024110', [1310, 900, 850]);                                   // 신한알파리츠-like: 125M · 84.5M shares paid (+48%: a rights issue)
set('033780', { divSt: 'nc', dps3a: [6000, 5400, null], dpsF: [1, 1, null] });
cash('033780', null);                                               // no totals: the shares paid can't be counted
set('005935', { divSt: 'nc', dps: 361, dps3: [361, 300, 400], dps3a: [361, 300, null], dpsF: [1, 1, null], fy: 2025,
  dyt: Math.round(361 / st('005935').price * 10000) / 100 });
for (const t of ['011200', '003670']) { const x = st(t); x.dyt = Math.round(x.dps3a[0] / x.price * 10000) / 100; }
DATA.divCheck = { v: 1, proof: { dataT: ['012330'] } };
E.setDataShape(DATA);
"""
CODES = ["011200", "017670", "003670", "051910", "012450", "010950", "086520", "000270", "012330", "034730", "066570", "000150",
         "042700", "024110", "033780", "005935", "005930"]


def run(body):
    code = ("import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "import fs from 'fs';\n"
            "const { E, K, CO, CP } = B; const C2 = CP.C;\n"
            "console.warn = () => {}; console.info = () => {};\n"
            "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
            "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\\n'));\n"
            "const count = (html, s) => text(html).split(s).length - 1;\n"
            f"const DATA = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
            f"const CORP = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
            "const st = (t) => DATA.stocks.find((x) => x.t === t);\n"
            "for (const s of DATA.stocks) if (s.cls === 'kr' && Array.isArray(s.dps3)) { s.dps3a = s.dps3.slice(); s.dpsF = [1, 1, 1]; s.divSt = 'same';"
            " if (s.price > 0 && s.dps3[0] != null) s.dyt = Math.round(s.dps3[0] / s.price * 10000) / 100; }\n"
            + SHAPES +
            "const mk = (d, c) => ({ status: 'ok', data: d, corp: c, fresh: { md: null, days: 0, stale: false }, byT: new Map(d.stocks.map((s) => [s.t, s])),"
            " coByT: new Map(c.companies.map((x) => [x.t, x])), preview: false });\n"
            "const LOAD = mk(DATA, CORP);\n"
            "const S = (t) => LOAD.byT.get(t), O = (t) => LOAD.coByT.get(t) || null;\n"
            "const STORE = { data: { decks: [], notes: {}, assume: {} }, writable: false };\n"
            "const page = (code, ctab = null) => renderToStaticMarkup(h(CO.Company, { load: LOAD, store: STORE, setStoreData() {}, pad: 0, code, ctab,"
            " disc: { status: 'none' }, nav: { setTab() {}, more() {}, back() {}, onWhy() {} } }));\n"
            "const bars = (html) => [...html.matchAll(/data-year=\"(\\d+)\" data-v=\"([-\\d.]+)\"/g)].map((m) => [Number(m[1]), Number(m[2])]);\n"
            "let out;\n" + body + "\nconsole.log(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=bundle_dir(), capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_the_copy_is_jacks_line_verbatim():
    got = run("out = [C2.co.div.twoYears, C2.co.div.yearsNc];")
    assert got == [TWO, YEARS]


def test_only_the_oldest_year_left_out_compares_the_last_two_years():
    got = run("""
      out = CODES.map((t) => { const r = K.divKr(S(t), O(t)); return [r.rule, r.d3 || null, r.leftOut ?? null, E.divTwoYears(S(t), O(t))]; });
      E.setDataShape({}); out.push(K.divKr(S('011200'), O('011200')).leftOut ?? null); out.push(E.divTwoYears(S('011200'), O('011200')));
      E.setDataShape(DATA);""".replace("CODES", json.dumps(CODES)))
    want = {
        "011200": ["raised", [700, 600, None], 2023, [700, 600, None]],
        "017670": ["cut", [1660, 3540, None], 2023, [1660, 3540, None]],
        "003670": ["raised", [250, 0, None], 2023, [250, 0, None]],       # last year paid 0: 0 on any share count
        "051910": ["pays", None, None, None],                             # nd: the share count may not have changed
        "012450": ["pays", None, None, None],                             # last year is not on today's share count
        "010950": ["pays", None, None, None],                             # a recalculated last year is never compared
        "086520": ["pays", None, None, None],                             # nothing left out: no figure two years back
        "000270": ["pays", None, None, None],                             # mark 3: the table disagrees with the share counts
        "012330": ["pays", None, None, None],                             # the pipeline's check doubts the table
        "034730": ["pays", None, None, [8000, 7000, None]],               # no verified yield: the page draws nothing
        "066570": ["pays", None, None, None],                             # no year left out: nothing to name
        "000150": ["none", None, None, None],                             # pays nothing this year: no trend to show
        "042700": ["raised", [800, 720, None], 2023, [800, 720, None]],  # within the pipeline's 15% band (DRIFT_TOL)
        "024110": ["pays", None, None, None],                             # a share count change between the two years too
        "033780": ["pays", None, None, None],                             # no totals to count the shares paid
        "005935": ["pays", None, None, None],                             # 우선주
    }
    for code, row in zip(CODES, got[:len(CODES)]):
        if code in want:
            assert row == want[code], (code, row)
    assert got[CODES.index("005930")][:3] == ["streak", [1668, 1446, 1444], None]   # comparable as a whole: unchanged
    assert got[-2] is None and got[-1] is None                                                  # files before exact data


def test_the_tab_draws_two_bars_with_jacks_line_and_drops_the_old_line():
    got = run("""
      out = CODES.map((t) => { const html = page(t, 'div');
        return { bars: bars(html), two: count(html, TWO_.replace('{y}', '2023')), anyTwo: count(html, TWO_.split('{y}')[1]), years: count(html, YEARS_),
          head: (html.match(/data-ui-v2="co-div" data-cls="kr" data-rule="([a-z]+)"/) || [])[1] || null,
          order: ['data-ui-v2="bars"', 'data-ui-v2="co-div-two-years"', 'data-ui-v2="co-million"'].map((m) => html.indexOf(m)) }; });
      out.push((page('011200', 'div').match(/data-ui-v2="co-div-two-years" style="([^"]*)"/) || [])[1] || '');"""
              .replace("CODES", json.dumps(CODES)).replace("TWO_", json.dumps(TWO, ensure_ascii=False))
              .replace("YEARS_", json.dumps(YEARS, ensure_ascii=False)))
    css = got.pop()
    by = dict(zip(CODES, got))
    assert by["011200"]["bars"] == [[2024, 600], [2025, 700]] and by["011200"]["head"] == "raised"
    assert by["017670"]["bars"] == [[2024, 3540], [2025, 1660]] and by["017670"]["head"] == "cut"
    assert by["003670"]["bars"] == [[2024, 0], [2025, 250]] and by["003670"]["head"] == "raised"
    for code in ("011200", "017670", "003670", "042700"):
        x = by[code]
        assert x["two"] == 1 and x["anyTwo"] == 1 and x["years"] == 0, (code, x)       # Jack's line once, the old line gone
        assert -1 < x["order"][0] < x["order"][1] < x["order"][2], (code, x["order"])   # under the bars, in the first card
    for code in ("051910", "000270", "012330", "034730", "000150", "005935", "005930"):
        assert by[code]["anyTwo"] == 0, code
    for code in ("051910", "000270", "012330", "034730"):
        assert by[code]["bars"] == [] and by[code]["years"] == 0, (code, by[code])      # as before: no bars, no line
    for code in ("012450", "010950", "086520", "066570", "024110", "033780", "005935"):
        assert by[code]["bars"] == [] and by[code]["years"] == 1 and by[code]["head"] == "pays", (code, by[code])   # the old line stays true there
    assert len(by["005930"]["bars"]) == 3 and by["005930"]["years"] == 0
    size = re.search(r"font-size:(\d+)px", css)
    assert size and int(size.group(1)) >= 12 and "var(--" in css, css                    # 12px 밑 없음 · 테마 토큰


def test_the_summary_tile_reads_the_same_two_years():
    got = run("""
      const tile = (t) => { const v = CO.tileViews(LOAD, S(t)).find((x) => x.topic === 'div'); return v ? [v.rule, v.phrase, v.note ?? null] : null; };
      out = { tile: ['011200', '017670', '003670', '051910', '012450'].map(tile), T: C2.co.tiles.div };""")
    T = got["T"]
    assert got["tile"][0] == ["raised", T["raised"], None]
    assert got["tile"][1] == ["cut", T["cut"], None]
    assert got["tile"][2] == ["raised", T["raised"], None]
    assert got["tile"][3] == ["pays", T["pays"], None] and got["tile"][4] == ["pays", T["pays"], None]   # as before


def test_the_shares_paid_band_is_the_pipelines():
    got = run("out = E.DIV_SHARES_DRIFT;")
    assert got == 0.15
    assert re.search(r"^DRIFT_TOL = 0\.15 ", read("fetch_data.py"), re.M)      # the pipeline's own year-to-year band for shares paid


def test_the_line_is_built_once_into_the_app_and_sits_under_the_bars():
    app = read("app.html")
    assert app.count(TWO.split("{y}")[1]) == 1
    tab = read("src/v2/cotabs.jsx")
    line = ('{!us && bars && bars.length === 2 && r.leftOut != null && Dv.twoYears && <Note data-ui-v2="co-div-two-years">'
            '{fill(Dv.twoYears, { y: r.leftOut })}</Note>}')
    assert line in tab
    assert tab.index("{bars && <Bars") < tab.index(line) < tab.index("{showDps && <Src>{yearText(fy)}</Src>}")
