# -*- coding: utf-8 -*-
"""say-why, batch G (#255; Jack's answers of 2026-12-13, § 4, say-why audit rows 5, 6, 22, 29 and 49): his words in place of older
approved lines, each only where it is literally true — run in Node. Two parts were the session lead's and have Jack's yes of 2026-12-17
(his answers to the 12-17 midday update): row 6's placement (where no check ran) and row 49's dropping of the older sentence.

- 5: the 내 점수 meter's line, '거래대금이 하루 5억원보다 적은 종목과 우선주는 처음부터 빼고 셌어요.' (build.s1.remainWhy). "처음부터" holds:
  engine.screen drops both in its first two steps (universe, then the trading-value floor), before any 빼기 switch counts them.
- 6: '필요한 자료가 없어 재무 경고 신호를 다 확인하지 못했어요.' (co.warn.noData) wherever the older line showed: the company page's 재무
  경고 card when no check could run, the 담기 sheet's row, 두 종목 비교's 재무 경고 cell and the 재무 경고 0개 rule tile. The count line
  (co.warn.uncheckedN) keeps its own words.
- 22: '우선주예요. 회사 숫자는 보통주 페이지에서 볼 수 있어요.' (co.pref), the whole line a button with its last sentence underlined
  (cut at a sentence end, so every piece on screen is a whole approved sentence), opening the common share's company page (engine.prefCommonOf: the code with its last character 0, the pipeline's pair) where the app shell gives a way to open
  one and that page is in today's data. Known limit (session lead, 12-14, option B): without that page the line shows without a link,
  exactly as main's line does (0 of 59 우선주 pages on the 12-11 data).
- 29: '기준 점수를 매길 수 없는 우선주·ETF {n}개({names})는 비중 계산에만 넣었어요.' (rpt.unscoredPrefEtf) when every unscored holding is
  literally a 우선주 or an ETF; with a listed fund that is not an ETF or KRX 금현물 among them, the "…처럼" line as before.
- 49: under a US price, "원화는 {md} 환율 {fx}원으로 바꾼 값이에요." no longer comes under "약 {won} · {md} 환율 {fx}원", which names the
  rate's date itself; it stays only where it is the one line that dates the rate. Jack's table gives only the wording of the won line;
  Jack said yes to dropping it (2026-12-17).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_fin_warn_partial import REAL, WARN_KEYS  # noqa: E402  (the 11-14 publish's 재무 경고 fields, as the other 재무 경고 tests use them)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")
MODS = {"E": "src/v2/engine.js", "CO": "src/v2/company.jsx", "CP": "src/copy/v2.js", "P": "src/v2/pf.js", "PV": "src/v2/pfview.jsx",
        "R": "src/v2/report.jsx", "FN": "src/v2/fixnote.jsx", "CF": "src/v2/cofmt.js", "CMP": "src/v2/compare.jsx",
        "EP": "src/v2/editparts.jsx", "WA": "src/v2/watch.jsx", "UI": "src/v2/ui.jsx", "Y": "src/v2/y2022.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
# Jack, 2026-12-13 (§ 4 approved lines), verbatim
METER = "거래대금이 하루 5억원보다 적은 종목과 우선주는 처음부터 빼고 셌어요."
NO_DATA = "필요한 자료가 없어 재무 경고 신호를 다 확인하지 못했어요."
PREF = "우선주예요. 회사 숫자는 보통주 페이지에서 볼 수 있어요."
PREF_LINK = "회사 숫자는 보통주 페이지에서 볼 수 있어요."                 # the underlined sentence of PREF
UNSC = "기준 점수를 매길 수 없는 우선주·ETF {n}개({names})는 비중 계산에만 넣었어요."
NEW = {("build", "s1", "remainWhy"): METER, ("co", "warn", "noData"): NO_DATA, ("co", "pref"): PREF,
       ("rpt", "unscoredPrefEtf"): UNSC}
# the lines they replace (gone from the app as whole lines)
OLD = {"remainWhy": "하루 거래대금 5억원 미만 종목과 우선주는 빼고 셌어요.", "noData": "필요한 자료가 없어서 확인하지 못했어요.",
       "pref": "우선주라 회사 숫자는 보통주 페이지에서 볼 수 있어요."}
LIKE = "우선주·ETF처럼 기준 점수가 없는 종목 {n}개({names})는 비중에만 넣었어요."    # rpt.unscoredPref, kept for the funds that are not ETFs
FX_WON = "원화는 {md} 환율 {fx}원으로 바꾼 값이에요."                              # co.fxWon, kept where it is the one line
_B = {}


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-saywhyg-")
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
    "const { E, CO, CP, P, PV, R, FN, CF, CMP, EP, WA, UI, Y } = B; const C2 = CP.C;\n"
    "console.warn = () => {}; console.info = () => {};\n"
    "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
    "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, ''));\n"
    "const tagged = (html, name) => { const out = []; const re = new RegExp('<([a-z]+)[^>]*data-ui-v2=\"' + name + '\"[^>]*>', 'g'); let m;"
    " while ((m = re.exec(html))) { let depth = 1, i = re.lastIndex; const tag = m[1]; const open = new RegExp('<' + tag + '[ >]', 'g'), close = '</' + tag + '>';"
    " while (depth > 0) { open.lastIndex = i; const o = open.exec(html); const c = html.indexOf(close, i); if (o && o.index < c) { depth++; i = o.index + 1; } else { depth--; i = c + close.length; } }"
    " out.push(html.slice(m.index, i)); } return out; };\n"
    "const ui = (html, name) => (html.match(new RegExp('data-ui-v2=\"' + name + '\"', 'g')) || []).length;\n"
    f"const DATA0 = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
    f"const CORP0 = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
    f"const MACRO = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'macro.json'))}, 'utf8'));\n"
    "const clone = (x) => JSON.parse(JSON.stringify(x));\n"
    "E.setDataShape(DATA0);\n"
    "const mk = (d, c) => ({ status: 'ok', data: d, corp: c, macro: MACRO, missing: [], fresh: { md: null, days: 0, stale: false },"
    " r2022: Y.R2022, byT: new Map(d.stocks.map((s) => [s.t, s])), coByT: new Map(c.companies.map((x) => [x.t, x])), preview: false });\n"
    "const LOAD = mk(DATA0, CORP0);\n"
    "const STORE = { data: { decks: [], notes: {}, assume: {} }, writable: false };\n"
    "const NAV = { setTab() {}, more() {}, back() {}, onWhy() {} };\n"
    "const OPENED = [];\n"
    "const SHELL = { openMenu: null, menuOpen: false, openStock: (t) => OPENED.push(t), goHome: null };\n"
    # shell: inside the app shell (NavContext with openStock), as on the live page; else the context's default (no openStock)
    "const page = (L, code, shell = true, ctab = null) => { const el = h(UI.ModeContext.Provider, { value: { preview: false } },"
    " h(CO.Company, { load: L, store: STORE, setStoreData() {}, pad: 0, code, ctab, disc: { status: 'none' }, nav: NAV }));"
    " return renderToStaticMarkup(shell ? h(UI.NavContext.Provider, { value: SHELL }, el) : el); };\n"
)


def run(body):
    code = (HARNESS + f"const REALW = {json.dumps(REAL)};\nconst WARN_KEYS = {json.dumps(list(WARN_KEYS))};\n"
            + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));")
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=bundle_dir(), capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def approved_rows():
    rows = {}
    for line in read("docs/tasks/v18.3-approved-in-chat.md").splitlines():
        m = re.match(r"^\| `([^`]+)` \| (.*?) \| (.*) \|$", line)
        if m:
            rows[m.group(1)] = (m.group(2), m.group(3))
    return rows


def test_the_lines_are_jacks_words_and_recorded():
    got = run("out = { v: " + json.dumps([list(k) for k in NEW]) + ".map((k) => k.reduce((a, x) => (a ? a[x] : undefined), C2)),"
              " like: C2.rpt.unscoredPref, fxWon: C2.co.fxWon, keys: Object.keys(C2.co) };")
    assert got["v"] == list(NEW.values())
    assert got["like"] == LIKE and got["fxWon"] == FX_WON                     # kept, each where it is still the true line
    rows = approved_rows()
    for k, v in NEW.items():
        key = ".".join(k)
        assert key in rows and rows[key][0] == v and rows[key][1].startswith("Jack, 2026-12-13"), key
    assert PREF.endswith(" " + PREF_LINK) and PREF.count(PREF_LINK) == 1        # the underlined words are the line's own last sentence
    assert "prefLink" not in got.get("keys", [])
    src = read("src/copy/v2.js")
    for v in NEW.values():
        assert src.count(json.dumps(v, ensure_ascii=False)) == 1, v          # one key per line
    for v in OLD.values():
        assert not re.search(r"[A-Za-z0-9_]+:\s*" + re.escape(json.dumps(v, ensure_ascii=False)), src), v   # gone as values (comments keep them)


@pytest.mark.parametrize("built", ["app.html", "app-preview.html"])
def test_built_once_into_the_app(built):
    html = read(built)
    for v in (METER, NO_DATA, PREF, UNSC, LIKE, FX_WON):
        assert html.count(v) == 1, (built, v)
    for v in OLD.values():
        assert html.count(json.dumps(v, ensure_ascii=False)) == 0, (built, v)


def test_meter_row_5_leaves_them_out_before_anything_else():
    """'처음부터': a 우선주 or a stock under the trading-value floor never reaches the 빼기 step (its 적자 is not even counted there),
    with no points or with points, at any strictness."""
    got = run("""
      const kr = (t, o = {}) => ({ t, nk: t, cls: 'kr', price: 1000, cap: 1, val20: 50, ind: 'x', roe: 10, pbr: 1, ...o });
      const stocks = [kr('000010'), kr('000020', { opm: -5 }), kr('005935', { opm: -5 }), kr('000030', { val20: 1, opm: -5 })];
      const S = (o = {}) => ({ mix: 'kr', points: {}, strict: 'loose', exclude: { loss: false, debt: false, noDiv: false, holding: false }, pinned: [], ...o });
      const r0 = E.screen(stocks, S()), r1 = E.screen(stocks, S({ points: { value: 5 } }));
      const ex = (s) => E.exclusionsHit(s);
      out = { pool: r0.pool, liqOut: r0.liqOut, counted: r0.excludeCounts.loss, lossHit: stocks.map((s) => ex(s).includes('loss')),
        n0: E.meterCount(r0), n1: E.meterCount(r1), uni: E.universe(stocks, 'kr').map((s) => s.t) };""")
    assert got["uni"] == ["000010", "000020", "000030"]                      # the 우선주 is out at the first step
    assert got["pool"] == 2 and got["liqOut"] == 1                           # the 1억 stock is out at the second
    # the 우선주 and the 1억 stock are losses too, but only 000020 reaches 빼기 and is counted there
    assert got["lossHit"] == [False, True, True, True] and got["counted"] == 1, got
    assert got["n0"] == {"pool": True, "n": 2} and got["n1"]["n"] <= 2, got


def test_no_data_row_6_everywhere_it_showed():
    got = run("""
      // the 11-14 publish's own 재무 경고 fields (tests/test_fin_warn_partial.py REAL), as the other 재무 경고 tests use them
      const c = clone(CORP0); for (const [t, rec] of Object.entries(REALW)) { const o = c.companies.find((x) => x.t === t);
        for (const k of WARN_KEYS) delete o[k]; Object.assign(o, rec); }
      const d = clone(DATA0); d.stocks.find((x) => x.t === '0011T0').fy = null;
      const L = mk(d, c), t = '0011T0', s = L.byT.get(t), co = L.coByT.get(t);
      const html = page(L, t), card = tagged(html, 'co-warn-unchecked')[0] || '';
      const cmp = CMP.compareCells(s, co, { load: L, stocks: L.data.stocks, points: null, names: new Map(), groups: null, row: null });
      const sheet = EP.addWarnView(s, co);
      const kia = EP.addWarnView(L.byT.get('000270'), L.coByT.get('000270'));
      const ctx = { state: { ok: true }, byT: L.byT, coByT: L.coByT, fx: 1400, pxDate: L.data.pxDate };
      const deck = { id: 'd', name: 'p', kind: 'imported', settings: { points: { value: 3 }, strict: 'normal' },
        holdings: [{ t: '000270', nk: '기아', cls: 'kr' }], purchases: [], imported: [{ t: '000270', nk: '기아', ccy: 'KRW', qty: 1 }] };
      const st = P.pfState(deck, ctx, L.data.stocks), r = st.rules.find((x) => x.id === 'warn');
      const tile = renderToStaticMarkup(h(PV.RuleTile, { r }));
      out = { card: tagged(card, 'co-warn-nodata').map(text), cell: [cmp.warn.text, cmp.warn.note, cmp.warn.data.kind],
        sheet: [sheet.kind, sheet.why, sheet.whyKind], kia: [kia.kind, kia.whyKind, kia.why], tile: tagged(tile, 'warn-nodata').map(text),
        noData: !!r.noData };""")
    assert got["card"] == [NO_DATA]                                          # 회사 페이지: '재무 경고' 밑
    assert got["cell"] == [NO_DATA, None, "unchecked"]                       # 두 종목 비교의 재무 경고 칸
    assert got["sheet"] == ["unchecked", NO_DATA, "noData"]                  # 담기 시트의 줄 밑
    assert got["noData"] is True and got["tile"] == [NO_DATA]                # 재무 경고 0개 칸 밑 (기아: 자본잠식 못 돌림)
    # some ran (기아): the count line keeps its own words, never this one
    assert got["kia"][0] == "some" and got["kia"][1] == "count" and got["kia"][2] != NO_DATA and "4가지 중 " in got["kia"][2], got["kia"]


def test_pref_row_22_line_and_link():
    got = run("""
      const L = LOAD;
      const prefs = L.data.stocks.filter((s) => E.isPreferred(s)).map((s) => s.t);
      const one = (Lx, t, shell = true) => { const html = page(Lx, t, shell); const line = tagged(html, 'co-pref');
        return { n: line.length, text: line.map(text), common: (line[0] || '').match(/data-common="([^"]+)"/)?.[1] || null,
          link: tagged(line[0] || '', 'co-pref-link').length, under: ((line[0] || '').match(/text-decoration:underline[^>]*>([^<]*)</) || [])[1] || null,
          h44: /data-ui-v2="co-pref-link"[^>]*min-height:44px/.test(line[0] || '') }; };
      const all = Object.fromEntries(prefs.map((t) => [t, one(L, t)]));
      // a 우선주 whose common share is not in the data: the line as on main, without a link (known limit, option B)
      const d2 = clone(DATA0); d2.stocks = d2.stocks.filter((s) => s.t !== '005930'); const L2 = mk(d2, clone(CORP0));
      const s2 = L2.byT.get('005935');
      const cmp = (Lx) => CMP.compareCells(Lx.byT.get('005935'), Lx.coByT.get('005935') || null, { load: Lx, stocks: Lx.data.stocks, points: null, names: new Map(), groups: null, row: null }).pbr;
      // the common share is an ETF row: no company page, so no link
      const d3 = clone(DATA0); d3.stocks.find((s) => s.t === '005930').etf = true; const L3 = mk(d3, clone(CORP0));
      out = { prefs, all, plain: one(L, '005935', false), gone: one(L2, '005935'), text2: FN.prefText(s2, L2.byT), common3: E.prefCommonOf(L3.byT.get('005935'), L3.byT),
        sam: one(L, '005930'), cmp: cmp(L), cmp2: cmp(L2), noMap: FN.prefText(L.byT.get('005935')), parts: FN.prefLinkParts(C2.co.pref),
        commonOf: prefs.map((t) => (E.prefCommonOf(L.byT.get(t), L.byT) || {}).t || null), us: E.prefCommonOf(L.byT.get('AAPL'), L.byT) };""")
    assert got["prefs"] == ["005935", "005387", "005385", "002795", "37550K", "004365"], got["prefs"]
    # 세방우 (004365): its common share 세방 is not in the test data: the line as on main, without a link (known limit, option B)
    x = got["all"]["004365"]
    assert x["n"] == 1 and x["text"] == [PREF] and x["link"] == 0 and x["common"] is None and got["commonOf"][-1] is None, x
    for t in got["prefs"][:-1]:
        x = got["all"][t]
        assert x["n"] == 1 and x["text"] == [PREF] and x["link"] == 1 and x["under"] == PREF_LINK and x["h44"], (t, x)
        assert x["common"] == t[:5] + "0", (t, x)                              # the pipeline's pair (fetch_data.py: t[:5] + "0")
    assert got["commonOf"][:-1] == [t[:5] + "0" for t in got["prefs"][:-1]] and got["us"] is None
    assert got["parts"] == ["우선주예요. ", PREF_LINK, ""]                    # cut at the sentence end: each piece a whole sentence
    # outside the app shell (no way to open a page): the same line, no link
    assert got["plain"]["n"] == 1 and got["plain"]["text"] == [PREF] and got["plain"]["link"] == 0 and got["plain"]["common"] is None
    # no common share page in today's data: the line as on main, without a link (known limit, option B)
    assert got["gone"]["n"] == 1 and got["gone"]["text"] == [PREF] and got["gone"]["link"] == 0 and got["gone"]["common"] is None, got["gone"]
    assert got["text2"] == PREF and got["common3"] is None
    assert got["cmp"]["note"] == PREF and got["cmp2"]["note"] == PREF, (got["cmp"], got["cmp2"])   # 두 종목 비교: words only, no link
    assert got["noMap"] == PREF                                               # called without the data (main's watch.jsx fixture): as before
    assert got["sam"]["n"] == 0                                               # a common share: no line


def test_pref_row_22_watch_card_link():
    """관심 종목: a 우선주 whose PBR condition reads blank gets the line under its card, with the link inside the app shell; without
    its common share's page, the line without a link, as on main (known limit, option B)."""
    got = run("""
      const storeOf = (watch) => ({ data: { v: 1, decks: [], watch }, writable: true, key: 'baepsae2.v1' });
      const watch = { '005935': { at: '2026-11-02', ts: 1, conds: [{ k: 'pbrBelow', v: 1 }] }, '005930': { at: '2026-11-01', ts: 2, conds: [{ k: 'pbrBelow', v: 1 }] } };
      const screen = (L, shell) => { const el = h(WA.WatchScreen, { load: L, store: storeOf(watch), setStoreData() {}, pad: 0, onBack() {}, onAdd() {} });
        return renderToStaticMarkup(shell ? h(UI.NavContext.Provider, { value: SHELL }, el) : el); };
      const card = (html, t) => tagged(html, 'watch-card').find((x) => x.includes('data-t="' + t + '"')) || '';
      const d2 = clone(DATA0); d2.stocks = d2.stocks.filter((s) => s.t !== '005930'); const L2 = mk(d2, clone(CORP0));
      const a = screen(LOAD, true), b = screen(LOAD, false), c = screen(L2, true);
      const one = (html, t) => { const x = card(html, t); const line = tagged(x, 'co-pref');
        return { pbr: LOAD.byT.get(t).pbr ?? null, n: line.length, text: line.map(text), link: tagged(x, 'co-pref-link').length,
          common: (line[0] || '').match(/data-common="([^"]+)"/)?.[1] || null }; };
      const g = card(c, '005935');
      out = { shell: one(a, '005935'), plain: one(b, '005935'), sam: one(a, '005930'),
        gone: [tagged(g, 'co-pref').length, tagged(g, 'co-pref').map(text), tagged(g, 'co-pref-link').length] };""")
    assert got["shell"]["pbr"] is None                                        # the 우선주 has no PBR: its condition reads blank
    assert got["shell"]["n"] == 1 and got["shell"]["text"] == [PREF] and got["shell"]["link"] == 1 and got["shell"]["common"] == "005930", got["shell"]
    assert got["plain"]["n"] == 1 and got["plain"]["text"] == [PREF] and got["plain"]["link"] == 0, got["plain"]
    assert got["sam"]["n"] == 0 and got["gone"] == [1, [PREF], 0], got["gone"]


def test_unscored_row_29_only_when_literally_true():
    got = run("""
      const L = LOAD, st = L.data.stocks;
      const r = (t) => ({ t, nk: (L.byT.get(t) || {}).nk || t, s: L.byT.get(t) || null });
      // a listed infrastructure fund (etf true in data.json, not an ETF) and a US preferred share by name, added to a copy
      const d = clone(DATA0); d.stocks.push({ t: '088980', nk: '맥쿼리인프라', cls: 'kr', etf: true, price: 1 },
        { t: 'PFDX', nk: 'Pfdco 8% Series A Preferred Stock', cls: 'us', price: 20, cap: 1 });
      const by = new Map(d.stocks.map((s) => [s.t, s])); const r2 = (t) => ({ t, nk: by.get(t).nk, s: by.get(t) });
      const k = (rows, stocks = st) => R.unscoredKey(rows, stocks);
      out = { pref: k([r('005935')]), prefEtf: k([r('005935'), r('069500')]), bond: k([r('005935'), r('114260')]), gold: k([r('132030')]),
        usEtf: k([r('ARKK'), r('SPY')]), strc: k([r('STRC')]), krUs: k([r('379800')]), spot: k([r('005935'), r('04020000')]),
        infra: k([r2('088980')], d.stocks), infraPref: k([r2('005935'), r2('088980')], d.stocks), usPref: k([r2('PFDX'), r2('005935')], d.stocks),
        named: k([r('005935'), { t: null, nk: '비상장 회사', s: null }]), off: R.unscoredKey([r('005935')], st, false),
        fill: CP.fill ? null : null, line: C2.rpt[k([r('005935'), r('069500')])].replace('{n}', '2').replace('{names}', '삼성전자우, KODEX 200') };""")
    for k in ("pref", "prefEtf", "bond", "gold", "usEtf", "strc", "krUs", "usPref"):
        assert got[k] == "unscoredPrefEtf", (k, got[k])                     # every one a 우선주 or an ETF: Jack's 12-13 line
    for k in ("spot", "infra", "infraPref"):
        assert got[k] == "unscoredPref", (k, got[k])                        # KRX 금현물 · 상장 인프라 펀드 among them: "…처럼" as before
    assert got["named"] == "unscored" and got["off"] == "unscored"
    assert got["line"] == "기준 점수를 매길 수 없는 우선주·ETF 2개(삼성전자우, KODEX 200)는 비중 계산에만 넣었어요."


def test_fx_row_49_the_rates_date_once():
    got = run("""
      const us = { t: 'AAA', cls: 'us', ccy: 'USD', price: 100 };
      const ld = (fxDate, extra = {}) => ({ data: { pxDate: '2026-11-06', usPxDate: '2026-11-05', fxDate, fx: 1390.46, ...extra } });
      const lines = () => ({ other: CF.fxDateLine(ld('2026-11-06'), us), same: CF.fxDateLine(ld('2026-11-05'), us),
        own: CF.fxDateLine(ld('2026-11-05'), { ...us, pxd: '2026-11-04' }), won: CF.wonLineUsd(ld('2026-11-06'), 100) });
      const now = lines();
      // where it is the one line that dates the rate (the won line without {md}), it stays, as before
      const keep = C2.co.usWon; C2.co.usWon = '약 {won} · 환율 {fx}원'; const undated = lines(); C2.co.usWon = keep;
      // the company page: a rate from another day than the price, the date once in the header
      const d = clone(DATA0); d.fxDate = '2026-10-29'; const L = mk(d, clone(CORP0)); const html = page(L, 'AAPL');
      const head = tagged(html, 'co-head')[0] || '';
      out = { now, undated, fx: ui(html, 'co-fx'), won: tagged(html, 'co-won').map(text), dates: text(head).split('10월 29일').length - 1 };""")
    assert got["now"]["other"] is None and got["now"]["same"] is None and got["now"]["own"] is None, got["now"]
    assert got["now"]["won"] == "약 139,000원 · 11월 6일 환율 1,390.5원"
    assert got["undated"]["other"] == "원화는 11월 6일 환율 1,390.5원으로 바꾼 값이에요.", got["undated"]
    assert got["undated"]["own"] == "원화는 11월 5일 환율 1,390.5원으로 바꾼 값이에요." and got["undated"]["same"] is None
    assert got["fx"] == 0 and len(got["won"]) == 1 and "10월 29일 환율 " in got["won"][0] and got["dates"] == 1, got


def test_new_marks_are_12px_or_more_in_source():
    """The 우선주 line and its button render through Note (SIZE.xs, font inherited); nothing under 12px (CLAUDE.md, 2.0 screens)."""
    src = read("src/v2/fixnote.jsx")
    body = src.split("export function PrefNote", 1)[1].split("\n}\n", 1)[0]
    assert "<Note" in body and 'font: "inherit"' in body and "fontSize" not in body and "SIZE." not in body
