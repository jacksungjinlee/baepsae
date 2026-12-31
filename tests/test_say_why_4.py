# -*- coding: utf-8 -*-
"""say-why, fourth round (Jack, 2026-12-13, his answers § 4, say-why audit rows 23, 44, 46 and 48) — run in Node.

- 44: the 실적 tab of a Korean company with its growth, its basis and an industry group, whose 업종 comparison card is left out
  because fewer than 5 companies of the group have growth on the same basis: '같은 업종에 비교할 회사가 5곳이 안 돼요.' in the
  card's place (company.js growthVsIndFew, cotabs.jsx GrowthVs). Not for a company with no group, no growth or no basis.
- 46 (second line): 가치 자세히's 업종 지도 when the company's ROE lies outside its peers' range (roePbrMap pos "out"):
  'ROE가 같은 업종 회사들보다 너무 높거나 낮아 추세선과 비교하지 않았어요.' in the sentence's place. The first line of row 46
  is not used (say-why inventory 2026-12-13: spec ≠ code, for Jack).
- 23 (with 35 and 52, here 내 기준과 맞는 정도 only): '자료가 없는 칸은 –로 표시했어요.' once under the rows, in the card and in its
  sheet, when a shown row reads "–" and no other line of that section says why (company.jsx fitDashShown).
- 48: the 8-card sheet of a stock whose industry group has fewer than 5 companies: '같은 업종 회사가 5곳이 안 돼 업종 안 순위는
  매기지 않았어요.' in the 업종 안에서 switch's place. Not for a stock with no industry group (the line would not be true).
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
MODS = {"E": "src/v2/engine.js", "K": "src/v2/company.js", "CO": "src/v2/company.jsx", "CT": "src/v2/cotabs.jsx", "CP": "src/copy/v2.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
# Jack, 2026-12-13 (§ 4 approved lines), verbatim
VS_FEW = "같은 업종에 비교할 회사가 5곳이 안 돼요."
OUT_WHY = "ROE가 같은 업종 회사들보다 너무 높거나 낮아 추세선과 비교하지 않았어요."
DASH = "자료가 없는 칸은 \u2013로 표시했어요."
IND_FEW = "같은 업종 회사가 5곳이 안 돼 업종 안 순위는 매기지 않았어요."
MAP_46A = "같은 업종 회사가 5곳이 안 돼 지도를 그리지 않았어요."      # row 46's first line: not used (spec ≠ code)
PREF = "우선주는 순위를 매기지 않아요."
_B = {}


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-saywhy4-")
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


def run(body):
    code = ("import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "import fs from 'fs';\n"
            "const { E, K, CO, CT, CP } = B; const C2 = CP.C;\n"
            "console.warn = () => {}; console.info = () => {};\n"
            "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
            "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\\n'));\n"
            "const count = (html, s) => text(html).split(s).length - 1;\n"
            f"const DATA = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
            f"const CORP = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
            "E.setDataShape(DATA);\n"
            "const mk = (d, c) => ({ status: 'ok', data: d, corp: c, fresh: { md: null, days: 0, stale: false }, byT: new Map(d.stocks.map((s) => [s.t, s])),"
            " coByT: new Map(c.companies.map((x) => [x.t, x])), preview: false });\n"
            "const LOAD = mk(DATA, CORP);\n"
            "const S = (t) => LOAD.byT.get(t), O = (t) => LOAD.coByT.get(t) || null;\n"
            "const STORE = { data: { decks: [], notes: {}, assume: {} }, writable: false };\n"
            "const NAV = { setTab() {}, more() {}, back() {}, onWhy() {} };\n"
            "const page = (code, ctab = null, L = LOAD) => renderToStaticMarkup(h(CO.Company, { load: L, store: STORE, setStoreData() {}, pad: 0, code, ctab,"
            " disc: { status: 'none' }, nav: NAV }));\n"
            "const earn = (t, L = LOAD) => renderToStaticMarkup(h(CT.EarnTab, { load: L, s: L.byT.get(t), onMore() {} }));\n"
            "const more = (t, L = LOAD) => renderToStaticMarkup(h(CT.ValueMore, { load: L, s: L.byT.get(t), store: STORE, setStoreData() {}, pad: 0,"
            " onBack() {}, backLabel: '' }));\n"
            "const css = (html, ui) => (html.match(new RegExp('data-ui-v2=\"' + ui + '\" style=\"([^\"]*)\"')) || [])[1] || '';\n"
            "let out;\n" + body + "\nconsole.log(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=bundle_dir(), capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def j(s):
    return json.dumps(s, ensure_ascii=False)


def small_ok(style):
    size = re.search(r"font-size:(\d+)px", style)
    assert size and int(size.group(1)) >= 12 and "var(--" in style, style       # 12px 밑 없음 · 테마 토큰


def test_the_copy_is_jacks_lines_verbatim():
    got = run("out = [C2.co.earn.vsFew, C2.co.map.outWhy, C2.co.fit.dash, C2.co.fit.indFew, C2.co.fit.pref];")
    assert got == [VS_FEW, OUT_WHY, DASH, IND_FEW, PREF]
    assert "\u2013" in DASH and "-로" not in DASH                                  # the dash the rows show (U+2013), not a hyphen


# Fixture stocks (tests/fixtures/v2) for the 업종 rows. The fixture's 방산 group (012450 · 079550 · 047810 · 288180) has 4
# Korean companies, fewer than GROUP_MIN 5: no 업종 comparison (44) and no 업종 안 순위 (48). 증권 (006800 …) has 6 companies but
# fewer than 5 with growth on the same basis (44 only). 반도체 (005930, 000660 …) has more. 012450 has no growth of its own.
def test_the_growth_card_says_why_only_when_few_peers_share_the_basis():
    got = run("""
      const T = ['079550', '006800', '005930', '000660', '012450', '005935'];
      const kr = DATA.stocks.filter((s) => s.cls === 'kr');
      const noGroup = kr.find((s) => !E.hasGroup(s) && E.growthBasis(s, O(s.t)) && s.g3 != null);
      const fewAll = kr.filter((s) => K.growthVsIndFew(s, O(s.t), DATA.stocks, LOAD.coByT)).map((s) => s.t);
      out = { few: T.map((t) => K.growthVsIndFew(S(t), O(t), DATA.stocks, LOAD.coByT)),
              vs: T.map((t) => !!K.growthVsInd(S(t), O(t), DATA.stocks, LOAD.coByT)),
              noGroup: noGroup ? [noGroup.t, K.growthVsIndFew(noGroup, O(noGroup.t), DATA.stocks, LOAD.coByT)] : null,
              us: K.growthVsIndFew(S('AAPL'), null, DATA.stocks, LOAD.coByT), none: K.growthVsIndFew(null, null, DATA.stocks, LOAD.coByT),
              fewAll, bothNever: kr.filter((s) => K.growthVsIndFew(s, O(s.t), DATA.stocks, LOAD.coByT) && K.growthVsInd(s, O(s.t), DATA.stocks, LOAD.coByT)).length,
              tab: T.map((t) => [count(earn(t), VS_), (earn(t).match(/data-ui-v2="co-growth-few"/g) || []).length]),
              page: count(page('079550', 'earn'), VS_) };
      const html = earn('079550'); const i = html.indexOf('data-ui-v2="co-growth-few"');
      out.noteCss = (html.slice(i).match(/style="([^"]*)"[^>]*>같은 업종에/) || [])[1] || '';
      out.order = [html.indexOf('data-ui-v2="co-earn"') < i, i < (html.indexOf('data-ui-v2="co-decomp"') < 0 ? Infinity : html.indexOf('data-ui-v2="co-decomp"'))];
      """.replace("VS_", j(VS_FEW)))
    assert got["few"] == [True, True, False, False, False, False]   # 방산 · 증권: few on the basis · 반도체: the card · no growth · 우선주
    assert got["vs"] == [False, False, True, True, False, False]
    assert (got["noGroup"] is None or got["noGroup"][1] is False) and got["us"] is False and got["none"] is False
    assert "079550" in got["fewAll"] and "012450" not in got["fewAll"] and got["bothNever"] == 0   # never beside the comparison
    assert got["tab"] == [[1, 1], [1, 1], [0, 0], [0, 0], [0, 0], [0, 0]]
    assert got["page"] == 1
    small_ok(got["noteCss"])
    assert got["order"] == [True, True]                          # in the card's place: after the amounts, before 주가 분해


def test_the_map_says_why_when_the_roe_is_outside_the_peers():
    got = run("""
      const T = ['000660', '005930', '009150', '012450'];
      const pos = (t) => { const m = K.roePbrMap(S(t), K.groupOf(DATA.stocks, S(t))); return m ? m.pos : null; };
      out = { pos: T.map(pos), map: T.map((t) => { const html = more(t);
                return [count(html, OUT_), (html.match(/data-ui-v2="co-map-out"/g) || []).length,
                        [C2.co.map.below, C2.co.map.above, C2.co.map.near].filter((x) => count(html, x)).length, count(html, A46_)]; }),
              css: css(more('000660'), 'co-map-out') };
      """.replace("OUT_", j(OUT_WHY)).replace("A46_", j(MAP_46A)))
    assert got["pos"] == ["out", "below", "above", None]
    assert got["map"][0] == [1, 1, 0, 0]                       # out: the reason in the sentence's place, no sentence
    assert got["map"][1] == [0, 0, 1, 0] and got["map"][2] == [0, 0, 1, 0]
    assert got["map"][3] == [0, 0, 0, 0]                       # no map at all: no line (row 46's first line is not used)
    small_ok(got["css"])


def test_the_fit_dash_line_needs_a_dash_no_other_reason_and_no_preferred():
    got = run("""
      const R = (t, sc = 'market') => K.cardRanks(S(t), DATA.stocks, sc).rows;
      const blank = { id: 'value', blank: true }, ranked = { id: 'value', side: 'top', pct: 10 }, na = { id: 'value', na: true };
      out = { rows: [K.cardRanks(S('005930'), DATA.stocks).rows.length],
              shown: [CO.fitDashShown(S('005930'), O('005930'), [ranked, blank]), CO.fitDashShown(S('005930'), O('005930'), [ranked, na]),
                      CO.fitDashShown(S('005930'), O('005930'), [ranked]), CO.fitDashShown(S('005930'), O('005930'), []),
                      CO.fitDashShown(S('005930'), O('005930'), [undefined, blank]), CO.fitDashShown(S('005935'), O('005935'), [blank]),
                      CO.fitDashShown(null, null, [blank]), CO.fitDashShown(S('AAPL'), null, [blank])] };
      // the other sections' own lines win: a 가치 row blank because PBR rounds to 0.00 (data.json pbrZero) says so itself
      const L2 = JSON.parse(JSON.stringify(DATA)); const z = L2.stocks.find((s) => s.t === '005930'); z.pbrZero = 1;
      E.setDataShape(L2);
      out.zero = [CO.fitDashShown(z, O('005930'), [{ id: 'value', blank: true }]), CO.fitDashShown(z, O('005930'), [{ id: 'growth', blank: true }])];
      E.setDataShape(DATA);
      // #242 review NIT: a US row blank because its statements are not in dollars counts as explained only when the currency line
      // really shows (fixnote.fcurNoteText: a currency with a Korean name); with no name the line is not there, so the dash line is
      const fc = (code) => { const x = JSON.parse(JSON.stringify(S('AAPL'))); x.fcur = code; x.per = null; x.pbr = null; x.dy = null; delete x.fcurTot; return x; };
      out.fcur = [CO.fitDashShown(fc('JPY'), null, [{ id: 'value', blank: true }]), CO.fitDashShown(fc('XYZ'), null, [{ id: 'value', blank: true }])];""")
    assert got["rows"] == [8]
    assert got["shown"] == [True, False, False, False, True, False, False, True]   # 우선주: its own line · a NA row is not a dash
    assert got["zero"][1] is True
    assert got["fcur"] == [False, True], got["fcur"]                   # JPY: the currency line says it · XYZ (no name): no line, so the dash


def test_the_fit_dash_line_is_once_under_the_rows_in_the_card():
    got = run("""
      // a stock with a "–" row and no other line, made by hand: 005930 with no 가치 score (data.json vz: the 가치 row has no input)
      const L2 = JSON.parse(JSON.stringify(DATA)); const z = L2.stocks.find((s) => s.t === '005930');
      const L = mk(L2, CORP); E.setDataShape(L2);
      const before = K.cardRanks(L.byT.get('005930'), L2.stocks).rows.filter((r) => r.blank).map((r) => r.id);
      const html0 = page('005930', null, L);
      delete z.vz;
      const L3 = mk(L2, CORP);
      const after = K.cardRanks(L3.byT.get('005930'), L2.stocks).rows.filter((r) => r.blank).map((r) => r.id);
      const html = page('005930', null, L3);
      out = { before, after, n0: count(html0, DASH_), n: count(html, DASH_), ui: (html.match(/data-ui-v2="co-fit-dash"/g) || []).length,
              css: css(html, 'co-fit-dash'), pref: [count(page('005935'), DASH_), count(page('005935'), PREF_)],
              others: ['000660', '009150', '012450', 'AAPL'].map((t) => count(page(t), DASH_)) };
      const f = html.indexOf('data-ui-v2="co-fit"'), d = html.indexOf('data-ui-v2="co-fit-dash"');
      out.inFit = f >= 0 && d > f && html.lastIndexOf('data-ui-v2="co-fit"', d) === f;
      E.setDataShape(DATA);""".replace("DASH_", j(DASH)).replace("PREF_", j(PREF)))
    assert got["before"] == [] and got["n0"] == 0                          # no "–" row: no line
    assert got["after"] == ["value"] and got["n"] == 1 and got["ui"] == 1   # a "–" row with no other line: once
    assert got["inFit"]
    small_ok(got["css"])
    assert got["pref"][0] == 0 and got["pref"][1] >= 1                     # 우선주: its own line, never this one
    assert got["others"] == [0, 1, 0, 0]       # 000660 · 012450 · AAPL: both rows ranked · 009150: its 배당 row is "–" (no yield in the file)


def test_the_fit_sheet_wires_the_dash_and_the_few_line():
    src = read("src/v2/company.jsx")
    fit = src.split("function Fit(", 1)[1].split("\n}\n", 1)[0]
    assert fit.count("fitDashShown(") == 2
    # the card also counts the rows 요약's tiles already explain (Jack 2026-12-15, answer 9e: company.jsx pageSaidRows); the sheet does not
    assert '{F.dash && fitDashShown(s, co, mine.ids.map((id) => m.get(id)), page) && <Note data-ui-v2="co-fit-dash">{F.dash}</Note>}' in fit
    # Jack's 12-23 answers, question 4 (tests/test_us_saywhy_45.py): the sheet's 재무 안정 row also counts as explained when the line
    # 「차입금 비율 자료를 받지 못해 비워 두었어요.」 shows above (UsDebtFitNote), or, since #289 (Jack 12-30, line 10b), the line
    # 「주주 몫의 순자산이 마이너스라 차입금 비율을 계산하지 않았어요.」 — usDebtFitText returns whichever line shows, and only then
    assert ('{F.dash && fitDashShown(s, co, cur.rows, usDebtFitText(s, cur.rows, load.data.stocks) ? new Set(["stable"]) : null)'
            ' && <Note data-ui-v2="co-fit-sheet-dash">{F.dash}</Note>}') in fit
    assert ('{ind.few && hasGroup(s) && !pref && F.indFew && <Note data-ui-v2="co-fit-ind-few" style={{ marginTop: 0 }}>{F.indFew}</Note>}'
            in fit)
    # the few line sits where the switch would be (right after it), the dash line after the section's other lines, before 순위 범위
    sheet = fit.split("<BottomSheet", 1)[1]
    assert sheet.index("{indOk && <Segmented") < sheet.index('data-ui-v2="co-fit-ind-few"') < sheet.index("RANK_CARDS.map(")
    assert sheet.index("pxBadRowsBlank(s, co, cur.rows)") < sheet.index('data-ui-v2="co-fit-sheet-dash"') < sheet.index("where(cur,")
    card = fit.split("<BottomSheet", 1)[0]
    assert card.index("pxBadRowsBlank(s, co, mine.ids") < card.index('data-ui-v2="co-fit-dash"') < card.index("(note || where(mk")


def test_the_few_line_is_for_a_small_group_not_for_no_group():
    got = run("""
      const kr = DATA.stocks.filter((s) => s.cls === 'kr');
      const noGroup = kr.find((s) => !E.hasGroup(s) && !E.isPreferred(s));
      const f = (s) => { const r = K.cardRanks(s, DATA.stocks, 'ind'); return [!!r.few, E.hasGroup(s), E.isPreferred(s)]; };
      out = { defense: f(S('012450')), semi: f(S('005930')), noGroup: noGroup ? f(noGroup) : null };""")
    assert got["defense"] == [True, True, False]       # the line shows (fewer than 5, a group of its own)
    assert got["semi"] == [False, True, False]         # the switch shows instead
    assert got["noGroup"] is None or got["noGroup"][:2] == [True, False]   # few, but no group: not this line


def test_each_new_line_is_built_once_into_the_app():
    app = read("app.html")
    for line in (VS_FEW, OUT_WHY, DASH, IND_FEW):
        assert app.count(line) == 1, line
    assert MAP_46A not in app
