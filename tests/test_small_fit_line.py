# -*- coding: utf-8 -*-
"""차등배당 회사의 '내 기준과 맞는 정도' 배당 줄 (#210 follow-up; #210 review S2) — Node runs the shipped src/v2 code (adds only).

Jack, 2026-12-07, answer 8 (verbatim): "Yes, ship now. Use "배당 순위는 모든 주주에게 똑같이 주는 배당으로 매겨요. 이 회사는 주주마다
배당금이 달라서 순위에 넣지 않았어요." in the follow-up."
Jack, 2026-12-07, answer 7 (verbatim): "No name-based exception. Accept the labelled 소액주주 yield for any company the data marks as a
differential-dividend payer, so a second such company can never hold the publish."

The 배당 card ranks the yield every shareholder gets (dyt), so a company whose page shows its 소액주주 yield (company.js divSmallView) has a
blank 배당 row. Under the rows of 내 기준과 맞는 정도 (the card on 요약 and its 8-card sheet) Jack's line shows once, exactly when that
section's 배당 row is blank for this reason (company.js smallRowsBlank · fixnote.jsx SmallFitNote):
- TPC로보틱스 (048770) with its rows exactly as the 2026-12-04 publish has them (tests/fixtures/small_fit_048770.json), and a second,
  made-up marked company (SK하이닉스 in the v2 fixture): the line, once, under the rows, after the blank 배당 row;
- never on a company the data does not mark (a hidden yield for another reason, numbers that disagree, a yield that shows), never when
  the 배당 row has a rank, never on a 우선주 (its own line), a US stock, with the switch off or without the words, and never on other screens;
- on the repository's data.json (the daily run's file): every marked company the page shows a 소액주주 yield for gets it, no other does;
- 관심 종목's real-data leak check (tests/test_v196c_watch.py, made data-based by answer 7) passes with a second company the data marks.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node 가 없어요")
MODS = {"E": "src/v2/engine.js", "K": "src/v2/company.js", "CO": "src/v2/company.jsx", "FN": "src/v2/fixnote.jsx", "SC": "src/v2/smallcfg.js",
        "CP": "src/copy/v2.js", "Wt": "src/v2/watch.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
TPC = os.path.join(ROOT, "tests", "fixtures", "small_fit_048770.json")
LINE = "배당 순위는 모든 주주에게 똑같이 주는 배당으로 매겨요. 이 회사는 주주마다 배당금이 달라서 순위에 넣지 않았어요."
SMALL_LINE = "이 회사는 소액주주에게 배당을 더 줘요(차등배당). 소액주주가 받는 1주당 배당금으로 계산했어요."
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-smallfit-")
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            for k, v in MODS.items():
                f.write(f"export * as {k} from {json.dumps(os.path.join(ROOT, v))};\n")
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


PRELUDE = """
import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';
import fs from 'fs';
const { E, K, CO, FN, SC, CP, Wt } = B; const C2 = CP.C;
console.warn = () => {}; console.info = () => {};
const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&amp;/g, '&');
const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\\n'));
const count = (html, s) => text(html).split(s).length - 1;
const marks = (html, id) => (html.match(new RegExp('data-ui-v2="' + id + '"', 'g')) || []).length;
const loadOf = (data, corp) => ({ status: 'ok', data, corp, fresh: { md: null, days: 0, stale: false }, byT: new Map(data.stocks.map((s) => [s.t, s])),
  coByT: new Map(corp.companies.map((x) => [x.t, x])), preview: false });
const STORE = { data: { decks: [], notes: {}, assume: {} }, writable: false };
const page = (load, code, store = STORE, ctab = null) => renderToStaticMarkup(h(CO.Company, { load, store, setStoreData() {}, pad: 0, code, ctab,
  disc: { status: 'none' }, nav: { setTab() {}, more() {}, back() {}, onWhy() {} } }));
// the 내 기준과 맞는 정도 card of a rendered page: from its mark to the end of the page (the sheet is closed, so it is not in the page)
const fitOf = (html) => { const i = html.indexOf('data-ui-v2="co-fit"'); return i < 0 ? '' : html.slice(i); };
const rowsOf = (html) => [...fitOf(html).matchAll(/data-ui-v2="rank-row" data-card="([a-zA-Z]+)" data-side="([a-z]+)"/g)].map((m) => [m[1], m[2]]);
const view = (load, t, store = STORE) => {
  const html = page(load, t, store), fit = fitOf(html);
  const at = fit.indexOf('data-ui-v2="co-fit-small"'), div = fit.indexOf('data-card="div"');
  return { all: count(html, C2.co.fit.smallDiv), fit: count(fit, C2.co.fit.smallDiv), marks: marks(html, 'co-fit-small'), rows: rowsOf(html),
           afterDiv: at > 0 && div > 0 && at > div, beforeNote: at < 0 || fit.indexOf(C2.co.fit.sample) < 0 || at < fit.indexOf(C2.co.fit.sample),
           small: count(html, C2.co.div.smallLine), basis: count(html, C2.co.div.smallBasis) };
};
"""

# The v2 fixture as an exact-data file (divCheck): Korean yields are the verified dyt (each payer's own, as tests/test_smallholder_app.py
# builds it), plus TPC로보틱스 exactly as published on 2026-12-04, and a second company marked by made-up numbers of the same kind:
# SK하이닉스 (fixture price 1,418,000원) with its all-holder yield hidden (dvLine 3) and a 소액주주 dividend of 3,000원 -> 0.21%.
# Not marked: 기아 (dvLine 3, 소액주주 numbers that disagree: the page shows no 소액주주 yield), 현대차 (dvLine 2: a rights issue),
# 삼성전자 (its yield shows, with 소액주주 numbers that are ignored), 삼성전자우 (a 우선주 given the same kind of numbers).
FIXTURE = """
const DATA = JSON.parse(fs.readFileSync(%(data)s, 'utf8'));
const CORP = JSON.parse(fs.readFileSync(%(corp)s, 'utf8'));
const TPC = JSON.parse(fs.readFileSync(%(tpc)s, 'utf8'));
const hide = (s) => { s.dps3a = s.dps3.map((d) => (d > 0 ? null : d)); s.dpsF = [null, null, null]; s.divSt = 'nd'; delete s.dyt; delete s.dz; };
const st = (t) => DATA.stocks.find((x) => x.t === t), co = (t) => CORP.companies.find((x) => x.t === t);
DATA.divCheck = { v: 1 };
for (const s of DATA.stocks) if (s.cls === 'kr' && Array.isArray(s.dps3)) { s.dps3a = s.dps3.slice(); s.dpsF = [1, 1, 1]; s.divSt = 'same';
  if (s.price > 0 && s.dps3[0] != null) s.dyt = Math.round(s.dps3[0] / s.price * 10000) / 100; }
DATA.stocks.push(JSON.parse(JSON.stringify(TPC.data))); CORP.companies.push(JSON.parse(JSON.stringify(TPC.corp)));
hide(st('000660')); Object.assign(st('000660'), { dvLine: 3, dpsSmall: 3000, dytSmall: Math.round(3000 / 1418000 * 10000) / 100 });
Object.assign(co('000660'), { dpsSmall: 3000, dytSmall: st('000660').dytSmall });
hide(st('000270')); Object.assign(st('000270'), { dvLine: 3, dpsSmall: 1, dytSmall: 9.99 });
hide(st('005380')); Object.assign(st('005380'), { dvLine: 2 });
Object.assign(st('005930'), { dvLine: 3, dpsSmall: 1, dytSmall: 0.01 });
Object.assign(st('005935'), { dps: 1669, dps3: [1669, 1447, 1445], dps3a: [null, null, null], dpsF: [null, null, null], divSt: 'nd', dvLine: 3,
  dpsSmall: 1669, dytSmall: Math.round(1669 / 174100 * 10000) / 100 });
E.setDataShape(DATA);
const LOAD = loadOf(DATA, CORP);
""" % {"data": json.dumps(os.path.join(FIX, "data.json")), "corp": json.dumps(os.path.join(FIX, "corp.json")), "tpc": json.dumps(TPC)}


def run(body, fixture=True):
    code = PRELUDE + (FIXTURE if fixture else "") + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=bundle_dir(), capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_the_line_is_jacks_words_recorded_and_built():
    got = run("out = { line: C2.co.fit.smallDiv, on: SC.SMALL_YIELD.on, small: C2.co.div.smallLine };", fixture=False)
    assert got == {"line": LINE, "on": True, "small": SMALL_LINE}
    with open(os.path.join(ROOT, "docs", "tasks", "v18.3-approved-in-chat.md"), encoding="utf-8") as fh:
        appr = fh.read()
    assert f"| `co.fit.smallDiv` | {LINE} | Jack, 2026-12-07 (answer 8, verbatim: " in appr
    with open(os.path.join(ROOT, "app.html"), encoding="utf-8") as fh:
        assert fh.read().count(LINE) == 1                                            # built into 2.0 once (the copy file)
    with open(os.path.join(ROOT, "baepsae.html"), encoding="utf-8") as fh:
        assert LINE not in fh.read()                                                 # 예전 뱁새: not this PR


def test_tpc_as_published_shows_the_line_once_under_the_blank_dividend_row():
    got = run("""
      const s = LOAD.byT.get('048770');
      out = { v: view(LOAD, '048770'), small: K.divSmallView(s, LOAD.coByT.get('048770')), dyt: s.dyt ?? null, mark: s.dvLine };""")
    v = got["v"]
    assert got["dyt"] is None and got["mark"] == 3 and got["small"] == {"y": 0.25, "dps": 10}      # the real shape: no all-holder yield
    assert v["rows"] == [["value", "top"], ["div", "blank"]] or v["rows"] == [["value", "bottom"], ["div", "blank"]], v["rows"]
    assert v["all"] == 1 and v["fit"] == 1 and v["marks"] == 1, v                   # once on the page, in the card
    assert v["afterDiv"] and v["beforeNote"], v                                      # under the rows, before the card's own note
    assert v["small"] == 1 and v["basis"] == 1, v                                    # the 배당 tile above still shows its 소액주주 yield


def test_a_second_made_up_marked_company_shows_it_too():
    got = run("out = { both: [view(LOAD, '000660'), view(LOAD, '048770')] };")
    for v in got["both"]:
        assert dict(v["rows"])["div"] == "blank" and v["all"] == 1 and v["fit"] == 1 and v["marks"] == 1 and v["afterDiv"], v


def test_no_line_on_companies_the_data_does_not_mark_or_that_cannot_be_ranked():
    got = run("""
      const ts = ['005930', '000270', '005380', '035420', '105560', '005935', 'AAPL'];
      out = Object.fromEntries(ts.map((t) => [t, view(LOAD, t)]));
      out.pref = count(page(LOAD, '005935'), C2.co.fit.pref);
      out.prefMarked = K.divSmallView(LOAD.byT.get('005935'), LOAD.coByT.get('005935') || null) != null;   // the same mark as TPC's
      out.aapl = LOAD.byT.has('AAPL');""")
    assert dict(got["005930"]["rows"])["div"] in ("top", "bottom")                  # its yield shows: ranked, 소액주주 numbers ignored
    assert dict(got["000270"]["rows"])["div"] == "blank" and dict(got["005380"]["rows"])["div"] == "blank"   # blank, but not why
    for t in ("005930", "000270", "005380", "035420", "105560", "005935", "AAPL"):
        assert got[t]["all"] == 0 and got[t]["marks"] == 0, (t, got[t])
    assert got["pref"] == 1 and got["prefMarked"] is True and got["aapl"] is True    # 우선주: its own line only, though marked


def test_never_beside_a_rank_and_only_where_the_row_is_shown():
    got = run("""
      const s = LOAD.byT.get('048770'), c = LOAD.coByT.get('048770');
      const rows = K.cardRanks(s, DATA.stocks, 'market').rows;
      const res = { blankRows: K.smallRowsBlank(s, c, rows),
        ranked: K.smallRowsBlank(s, c, rows.map((r) => (r.id === 'div' ? { id: 'div', side: 'top', pct: 3 } : r))),
        noDiv: K.smallRowsBlank(s, c, rows.filter((r) => r.id !== 'div')), none: K.smallRowsBlank(s, c, null),
        us: K.smallRowsBlank({ ...s, cls: 'us' }, c, rows) };
      // a user whose cards leave out 배당: no 배당 row on the card, so no line there (the 8-card sheet has every row: smallRowsBlank above)
      const picked = { ...STORE, data: { ...STORE.data, decks: [{ id: 'd', name: 'p', settings: { points: { value: 2, growth: 1 } }, holdings: [], purchases: [] }] } };
      res.picked = view(LOAD, '048770', picked);
      // the same company once its all-holder yield is back (the pipeline verified it): ranked, so no line, and no 소액주주 yield either
      // (a new stock list: the ranks are worked out once per list)
      const d2 = { ...DATA, stocks: DATA.stocks.map((x) => (x.t === '048770' ? { ...x, dyt: 0.25, dps3a: [10, 10, 25], divSt: 'same' } : x)) };
      res.back = view(loadOf(d2, CORP), '048770');
      out = res;""")
    assert got["blankRows"] is True
    for k in ("ranked", "noDiv", "none", "us"):
        assert got[k] is False, k
    assert [r[0] for r in got["picked"]["rows"]] == ["value", "growth"] and got["picked"]["all"] == 0, got["picked"]
    assert dict(got["back"]["rows"])["div"] in ("top", "bottom") and got["back"]["all"] == 0 and got["back"]["small"] == 0, got["back"]


def test_off_switch_or_missing_words_no_line():
    got = run("""
      const res = {};
      SC.SMALL_YIELD.on = false; res.off = view(LOAD, '048770'); SC.SMALL_YIELD.on = true;
      const keep = { ...C2.co.fit }, keepDiv = { ...C2.co.div };
      C2.co.fit.smallDiv = null; res.noWords = view(LOAD, '048770'); C2.co.fit.smallDiv = keep.smallDiv;
      C2.co.div.smallBasis = null; res.noBasis = view(LOAD, '048770'); C2.co.div.smallBasis = keepDiv.smallBasis;
      C2.co.div.smallLine = null; res.noSmallLine = view(LOAD, '048770'); C2.co.div.smallLine = keepDiv.smallLine;
      E.setDataShape({}); res.older = K.smallRowsBlank(LOAD.byT.get('048770'), LOAD.coByT.get('048770'), [{ id: 'div', blank: true }]); E.setDataShape(DATA);
      res.again = view(LOAD, '048770');
      out = res;""")
    for k in ("off", "noWords", "noBasis", "noSmallLine"):
        assert got[k]["all"] == 0 and got[k]["marks"] == 0, (k, got[k])
    assert got["older"] is False
    assert got["again"]["all"] == 1                                                  # back once everything is back


def test_only_the_company_page_summary_shows_it():
    got = run("""
      const tabs = ['earn', 'value', 'div'].map((ctab) => count(page(LOAD, '048770', STORE, ctab), C2.co.fit.smallDiv));
      out = { tabs };""")
    assert got["tabs"] == [0, 0, 0]
    # the words are read in one place (fixnote.jsx smallFitText), drawn by one component used only in the company page's Fit card
    # (twice: the card and its sheet)
    reads, uses = {}, {}
    for base, _, names in os.walk(os.path.join(ROOT, "src")):
        for n in names:
            if n.endswith((".js", ".jsx")):
                rel = os.path.relpath(os.path.join(base, n), ROOT)
                with open(os.path.join(base, n), encoding="utf-8") as fh:
                    src = fh.read()
                if "C.co.fit.smallDiv" in src:
                    reads[rel] = src.count("C.co.fit.smallDiv")
                if "<SmallFitNote" in src or "smallFitText(" in src:
                    uses[rel] = src.count("<SmallFitNote") + src.count("smallFitText(")
    assert reads == {"src/v2/fixnote.jsx": 2}, reads
    assert uses == {"src/v2/fixnote.jsx": 1, "src/v2/company.jsx": 3}, uses
    # company.jsx: drawn twice (the Fit card and its sheet); read once more, only to know whether this line explains a "–" row
    # (say-why 23, Jack 2026-12-13: fitDashShown), which draws nothing of it
    with open(os.path.join(ROOT, "src", "v2", "company.jsx"), encoding="utf-8") as fh:
        co_src = fh.read()
    fit = co_src.split("function Fit(", 1)[1].split("\n}\n", 1)[0]
    dash = co_src.split("export function fitDashShown(", 1)[1].split("\n}\n", 1)[0]
    assert co_src.count("<SmallFitNote") == fit.count("<SmallFitNote") == 2
    assert co_src.count("smallFitText(") == dash.count("smallFitText(") == 1


def test_the_card_and_its_sheet_each_judge_their_own_rows():
    """Review NIT 3: the sheet (every card) must judge its own rows, not the card's chosen ones. With the default cards both
    include 배당, so the rendered scenes can't tell them apart; this pins the two calls in company.jsx."""
    with open(os.path.join(ROOT, "src", "v2", "company.jsx"), encoding="utf-8") as fh:
        src = fh.read()
    calls = re.findall(r"<SmallFitNote s=\{s\} co=\{co\} rows=\{(.*?)\} />", src)
    assert calls == ["mine.ids.map((id) => m.get(id))", "cur.rows"], calls
    # the sheet's rows are the section's own rows (every card), and its note sits in the sheet's section loop
    sheet = src[src.index("rows={mine.ids.map((id) => m.get(id))}"):]
    assert "rows={cur.rows}" in sheet

def test_on_the_repository_data_every_marked_company_and_no_other():
    """The daily run's file (data.json · corp.json at the repository root): each company the page shows a 소액주주 yield for gets the line
    once in its card when its 배당 row shows there (the default cards: 가치 · 배당), and no other company does. No company is named."""
    p, q = os.path.join(ROOT, "data.json"), os.path.join(ROOT, "corp.json")
    if not (os.path.isfile(p) and os.path.isfile(q)):
        pytest.skip("data.json · corp.json 이 없어요")
    got = run(f"""
      const DATA = JSON.parse(fs.readFileSync({json.dumps(p)}, 'utf8')), CORP = JSON.parse(fs.readFileSync({json.dumps(q)}, 'utf8'));
      E.setDataShape(DATA);
      const LOAD = loadOf(DATA, CORP);
      const res = {{ kr: 0, marked: [], lined: [], wrong: [], pages: [] }};
      for (const s of DATA.stocks) {{
        if (s.cls !== 'kr') continue;
        res.kr++;
        const c = LOAD.coByT.get(s.t) || null;
        const shown = K.divSmallView(s, c) != null;
        if (Number.isFinite(s.dytSmall)) res.marked.push(s.t);
        const rows = K.cardRanks(s, DATA.stocks, 'market').rows;
        if (K.smallRowsBlank(s, c, rows)) res.lined.push(s.t);
        // the line only where the page shows a 소액주주 yield (so dyt is blank) and the 배당 row is blank
        if (K.smallRowsBlank(s, c, rows) !== (shown && E.inUniverse(s) && rows.some((r) => r.id === 'div' && r.blank))) res.wrong.push(s.t);
        if (K.smallRowsBlank(s, c, rows) && !(Number.isFinite(s.dytSmall) && s.dyt == null)) res.wrong.push(s.t + ':unmarked');
      }}
      // rendered: every company with the line, plus the first Korean common stocks whose 배당 row is blank for any other reason and the
      // first ones ranked on it
      const blankOther = DATA.stocks.filter((s) => s.cls === 'kr' && E.inUniverse(s) && !res.lined.includes(s.t)
        && K.cardRanks(s, DATA.stocks, 'market').rows.some((r) => r.id === 'div' && r.blank)).slice(0, 12).map((s) => s.t);
      const ranked = DATA.stocks.filter((s) => s.cls === 'kr' && E.inUniverse(s)
        && K.cardRanks(s, DATA.stocks, 'market').rows.some((r) => r.id === 'div' && r.side)).slice(0, 12).map((s) => s.t);
      for (const t of [...res.lined, ...blankOther, ...ranked]) {{ const v = view(LOAD, t); res.pages.push([t, res.lined.includes(t), v.all, v.fit]); }}
      res.blankOther = blankOther.length; res.ranked = ranked.length;
      out = res;""", fixture=False)
    assert got["kr"] > 1000 and not got["wrong"], got["wrong"][:5]
    assert set(got["lined"]) <= set(got["marked"]), (got["lined"], got["marked"])
    assert got["blankOther"] == 12 and got["ranked"] == 12, got
    for t, lined, n, fit in got["pages"]:
        assert (n, fit) == ((1, 1) if lined else (0, 0)), (t, lined, n, fit)


# ── 관심 종목: the real-data leak check of tests/test_v196c_watch.py (answer 7 made it data-based) with a second marked company ──
LEAK_TEST = "test_on_todays_real_data_every_value_is_a_shown_number_or_blank_and_pipeline_blanks_stay_blank"


def second_marked(data, corp):
    """A copy of the daily run's file with one more company marked as a 차등배당 payer the way the pipeline marks one
    (fetch_data.small_holder_div): all-holder yield hidden (no dyt, dps3a blank, divSt nd), dvLine 3, dpsSmall and dytSmall = dpsSmall ÷ today's
    close (2 decimals). The first Korean common stock (by code) that pays, has a price and is not marked yet, off a rounding edge. -> its code."""
    by_co = {c["t"]: c for c in corp["companies"]}
    for s in sorted(data["stocks"], key=lambda x: x["t"]):
        if s.get("cls") != "kr" or not s["t"].endswith("0") or s.get("etf") or s.get("fund") or s.get("dytSmall") is not None:
            continue
        dps, px = s.get("dps"), s.get("price")
        if not (isinstance(dps, (int, float)) and dps > 0 and isinstance(px, (int, float)) and px > 0):
            continue
        y = round(dps / px * 100, 2)
        if not (0.05 <= y <= 20) or abs(dps / px * 100 - y) > 0.004:
            continue
        s.update(dyt=None, dps3a=[None, None, None], dpsF=[None, None, None], divSt="nd", dvLine=3, dpsSmall=dps, dytSmall=y)
        if s["t"] in by_co:
            by_co[s["t"]].update(dps3a=[None, None, None], dpsF=[None, None, None], divSt="nd", dpsSmall=dps, dytSmall=y)
        return s["t"]
    raise AssertionError("no Korean payer to mark")


def test_watch_leak_check_passes_with_a_second_company_the_data_marks():
    p, q = os.path.join(ROOT, "data.json"), os.path.join(ROOT, "corp.json")
    if not (os.path.isfile(p) and os.path.isfile(q)):
        pytest.skip("data.json · corp.json 이 없어요")
    with open(p, encoding="utf-8") as fh:
        data = json.load(fh)
    with open(q, encoding="utf-8") as fh:
        corp = json.load(fh)
    before = {s["t"] for s in data["stocks"] if s.get("dytSmall") is not None}
    t = second_marked(data, corp)
    tmp = tempfile.mkdtemp(prefix="baepsae-smallfit-leak-")
    try:
        for name, obj in (("data.json", data), ("corp.json", corp)):
            with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
                json.dump(obj, fh, ensure_ascii=False, allow_nan=False)
        # the made-up company really takes the labelled 소액주주 yield on 관심 종목 (else the check below would pass for nothing), and gets
        # the line on its company page too
        got = run(f"""
          const DATA = JSON.parse(fs.readFileSync({json.dumps(os.path.join(tmp, 'data.json'))}, 'utf8'));
          const CORP = JSON.parse(fs.readFileSync({json.dumps(os.path.join(tmp, 'corp.json'))}, 'utf8'));
          E.setDataShape(DATA);
          const LOAD = loadOf(DATA, CORP), s = LOAD.byT.get({json.dumps(t)});
          out = {{ small: Wt.watchSmall(s, 'dyAtLeast'), value: Wt.watchValue(s, 'dyAtLeast'), y: s.dytSmall, page: view(LOAD, s.t).all,
                  marked: DATA.stocks.filter((x) => Number.isFinite(x.dytSmall) && Wt.watchSmall(x, 'dyAtLeast')).map((x) => x.t) }};""", fixture=False)
        assert got["small"] is True and got["value"] is not None and abs(got["value"] - got["y"]) < 0.051, got
        assert got["page"] == 1, got
        assert t in got["marked"] and len(got["marked"]) >= 1 + len(before & set(got["marked"])), got
        # tests/test_v196c_watch.py's own check, unchanged, on that copy (its module, loaded under another name; only where it reads the file)
        spec = importlib.util.spec_from_file_location("v196c_watch_for_small_fit", os.path.join(ROOT, "tests", "test_v196c_watch.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        try:
            mod.run("out = 0;")                       # its bundle from this repository's src, built before it reads the copy
            mod.ROOT = tmp
            getattr(mod, LEAK_TEST)()
        finally:
            mod.ROOT = ROOT
            if "p" in mod._B:
                shutil.rmtree(mod._B.pop("p"), ignore_errors=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
