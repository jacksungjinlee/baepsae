# -*- coding: utf-8 -*-
"""say-why, batch D (Jack, 2026-12-13, his answers § 4, say-why audit rows 41 to 60) — run in Node.

- 43: the company header, in the 52주 bar's place, when a stock has a price but no 52-week low and high (or the two are equal):
  '52주 주가 기록이 모자라 범위를 그리지 않았어요.' (company.js rangeShortOf). Not for a stock with no trade today (its "거래 없음" line;
  a whole year halted is not a short record), not where the pipeline's own blanking line shows (pxBad · spNo).
- 47: the Korean 실적 tile showing the amount because two years ago was a loss (this year is not one): '2년 전이 적자라 금액으로 보여
  드려요.' under its number. Not when this year is a loss too, not when two years ago was exactly 0.
- 49: the US won line names the rate's date: '약 {won} · {md} 환율 {fx}원' ({md} = data.json fxDate); without a readable fxDate the
  line main showed, '약 {won} · 환율 {fx}원' (co.usWonNoDate, Jack 2026-11-06), never a broken date (#251 review N2).
- 51: 점검 says '회사마다 사업보고서 연도가 달라요.' under its date line when the Korean holdings' report years differ.
- 52: a 시장 tile with "–" says '자료를 받지 못했어요' under it; the general "–" line (co.fit.dash) follows #242's rule (only while a
  "–" tile says nothing of its own). 53: 국고채 3년 says '하루 변화 자료는 없어요.' in the change's place (macro.json has the 3-year
  rate only as now and a year ago, the curve's now · ago: no daily series). 원/달러 (12-15 update, question 14) shows its change from
  macro.json fxHist and says the same line only when that cannot be worked out (tests/test_v2_fxday.py); the fixture has no fxHist.
- 54: each 준비 중 빼기 switch: '아직 자료가 없어 켤 수 없어요.'. 55: the 배당 성장 card: '배당 증가율 자료가 아직 없어요.' (주주환원: none).
- 56: the not-ready block of 포트폴리오 만들기 and 가진 종목 넣기: '필요한 데이터가 아직 다 들어오지 않았어요.'.
- 57: 가진 종목 넣기, under a stock with no price today: '오늘 가격이 없는 종목은 넣을 수 없어요.'.
- 59: the example page's Korean company page: '미리 보기에는 공시가 없어요.' (never on app.html, never on a US page).
- 60: 최근 본 종목 when one left today's data: '오늘 데이터에 없는 종목은 빼고 보여 드려요.'.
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
MODS = {"E": "src/v2/engine.js", "K": "src/v2/company.js", "CO": "src/v2/company.jsx", "CP": "src/copy/v2.js", "CF": "src/v2/cofmt.js",
        "MK": "src/v2/market.jsx", "P": "src/v2/pf.js", "RP": "src/v2/report.jsx", "BU": "src/v2/build.jsx", "IM": "src/v2/import.jsx",
        "ST": "src/v2/stocks.jsx", "UI": "src/v2/ui.jsx", "Y": "src/v2/y2022.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
# Jack, 2026-12-13 (§ 4 approved lines), verbatim
RANGE = "52주 주가 기록이 모자라 범위를 그리지 않았어요."
LOSS_AGO = "2년 전이 적자라 금액으로 보여 드려요."
US_WON = "약 {won} · {md} 환율 {fx}원"
YEARS = "회사마다 사업보고서 연도가 달라요."
NO_DATA = "자료를 받지 못했어요"
NO_DAY = "하루 변화 자료는 없어요."
PENDING_WHY = "아직 자료가 없어 켤 수 없어요."
DIV_GROWTH = "배당 증가율 자료가 아직 없어요."
NOT_READY = "필요한 데이터가 아직 다 들어오지 않았어요."
NO_PRICE = "오늘 가격이 없는 종목은 넣을 수 없어요."
PREVIEW_DISC = "미리 보기에는 공시가 없어요."
RECENT_GONE = "오늘 데이터에 없는 종목은 빼고 보여 드려요."
DASH = "자료가 없는 칸은 \u2013로 표시했어요."
OLD_US_WON = "약 {won} · 환율 {fx}원"      # Jack, 2026-11-06: kept as co.usWonNoDate, only for a fxDate that cannot be read
NEW = {("co", "rangeShort"): RANGE, ("co", "tiles", "opLossAgo"): LOSS_AGO, ("co", "usWon"): US_WON, ("rpt", "years"): YEARS,
       ("market", "noData"): NO_DATA, ("market", "noDay"): NO_DAY, ("build", "s3", "pendingWhy"): PENDING_WHY,
       ("build", "s1", "divGrowthWhy"): DIV_GROWTH, ("app", "dataNotReady"): NOT_READY, ("imp", "noPrice"): NO_PRICE,
       ("co", "previewDisc"): PREVIEW_DISC, ("stocks", "recentGone"): RECENT_GONE}
_B = {}


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-saywhy6-")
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
    # a small localStorage for 최근 본 종목 (recent.js), set before the bundle loads
    "const MEM = new Map(); globalThis.localStorage = { getItem: (k) => (MEM.has(k) ? MEM.get(k) : null), setItem: (k, v) => MEM.set(k, String(v)),"
    " removeItem: (k) => MEM.delete(k) };\n"
    "const B = await import('./b.mjs'); const { renderToStaticMarkup } = await import('react-dom/server'); const { createElement: h } = await import('react');\n"
    "const fs = await import('fs');\n"
    "const { E, K, CO, CP, CF, MK, P, RP, BU, IM, ST, UI, Y } = B; const C2 = CP.C;\n"
    "const WARN = []; console.warn = (m) => WARN.push(String(m)); console.info = () => {};\n"
    "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
    "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\\n'));\n"
    "const count = (html, s) => text(html).split(s).length - 1;\n"
    "const ui = (html, name) => (html.match(new RegExp('data-ui-v2=\"' + name + '\"', 'g')) || []).length;\n"
    # the text of every element carrying data-ui-v2="name", in order
    "const tagged = (html, name) => { const out = []; const re = new RegExp('<(\\\\w+)[^>]*data-ui-v2=\"' + name + '\"[^>]*>', 'g'); let m;"
    " while ((m = re.exec(html))) { const tag = m[1]; const from = m.index + m[0].length; let depth = 1, i = from;"
    " const open = new RegExp('<' + tag + '[\\\\s>]', 'g'), close = new RegExp('</' + tag + '>', 'g');"
    " while (depth > 0) { open.lastIndex = i; close.lastIndex = i; const o = open.exec(html), c = close.exec(html); if (!c) break;"
    " if (o && o.index < c.index) { depth++; i = o.index + 1; } else { depth--; i = c.index + 1; if (!depth) out.push(text(html.slice(from, c.index)).replace(/\\n/g, '').trim()); } } }"
    " return out; };\n"
    "const css = (html, name) => (html.match(new RegExp('data-ui-v2=\"' + name + '\" style=\"([^\"]*)\"')) || [])[1] || '';\n"
    f"const DATA = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
    f"const CORP = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
    f"const MACRO = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'macro.json'))}, 'utf8'));\n"
    "E.setDataShape(DATA);\n"
    "const clone = (x) => JSON.parse(JSON.stringify(x));\n"
    "const mk = (d, c = CORP, extra = {}) => ({ status: 'ok', data: d, corp: c, macro: MACRO, missing: [], fresh: { md: null, days: 0, stale: false },"
    " r2022: Y.R2022, byT: new Map(d.stocks.map((s) => [s.t, s])), coByT: new Map(c.companies.map((x) => [x.t, x])), preview: false, ...extra });\n"
    "const LOAD = mk(DATA);\n"
    "const STORE = { data: { decks: [], notes: {}, assume: {} }, writable: false };\n"
    "const NAV = { setTab() {}, more() {}, back() {}, onWhy() {} };\n"
    "const withMode = (el, preview) => h(UI.ModeContext.Provider, { value: { preview } }, el);\n"
    "const page = (code, L = LOAD, preview = false) => renderToStaticMarkup(withMode(h(CO.Company, { load: L, store: STORE, setStoreData() {}, pad: 0, code,"
    " ctab: null, disc: { status: 'none' }, nav: NAV }), preview));\n"
    "const PXD = DATA.pxDate;\n"
)


def run(body):
    code = HARNESS + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=bundle_dir(), capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def small_ok(style):
    size = re.search(r"font-size:(\d+)px", style)
    assert size and int(size.group(1)) >= 12 and "var(--" in style, style       # 12px 밑 없음 · 테마 토큰


def test_the_lines_are_jacks_words_and_recorded():
    got = run("out = " + json.dumps([list(k) for k in NEW]) + ".map((k) => k.reduce((a, x) => (a ? a[x] : undefined), C2));")
    assert got == list(NEW.values()), got
    doc = read("docs/tasks/v18.3-approved-in-chat.md")
    rows = {}
    for line in doc.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0].startswith("`"):
            rows[cells[0].strip("`")] = cells
    for k, s in NEW.items():
        key = ".".join(k)
        assert key in rows and rows[key][1] == s and rows[key][2].startswith("Jack, 2026-12-13"), key
    # the old won line is kept under its own key for an unreadable fxDate only (#251 review N2), with its 11-06 approval
    assert rows["co.usWonNoDate"][1] == OLD_US_WON and rows["co.usWonNoDate"][2].startswith("Jack, 2026-11-06"), rows["co.usWonNoDate"]
    assert got_old(OLD_US_WON) == ["co.usWonNoDate"]
    src = read("src/copy/v2.js")
    for k, v in NEW.items():                                     # each key carries its approval in the copy file, on its own line
        line = next(x for x in src.splitlines() if f'{k[-1]}: {json.dumps(v, ensure_ascii=False)},' in x)
        assert "chat (Jack, 2026-12-13, his answers § 4: say-why" in line, k


def got_old(s):
    # every copy key whose value is s, with its real section: a walk of src/copy/v2.js's C in Node (#251 round 2: no guessed prefix)
    return run("const S = " + json.dumps(s, ensure_ascii=False) + "; const paths = [];"
               " const walk = (o, p) => { for (const [k, v] of Object.entries(o)) { if (v === S) paths.push(p.concat(k).join('.'));"
               " else if (v && typeof v === 'object') walk(v, p.concat(k)); } }; walk(C2, []); out = paths;")


def test_built_once_into_the_app_and_the_old_won_line_kept_once():
    for page in ("app.html", "app-preview.html"):
        html = read(page)
        for s in NEW.values():
            assert html.count(json.dumps(s, ensure_ascii=False)) == 1, (page, s)
        assert html.count(json.dumps(OLD_US_WON, ensure_ascii=False)) == 1, page      # co.usWonNoDate only
        assert html.count(json.dumps(DASH, ensure_ascii=False)) == 1, page    # row 52 reuses the one co.fit.dash


def test_the_range_line_is_for_a_short_record_only():
    got = run(r"""
const s0 = LOAD.byT.get('005930');
const f = (patch) => K.rangeShortOf({ ...s0, ...patch });
const unit = [f({}), f({ lo: null, hi: null }), f({ lo: s0.price, hi: s0.price }), f({ lo: undefined }), f({ price: null, lo: null, hi: null }),
  f({ lo: s0.price, hi: s0.price, noTrade: true, pxd: null }), f({ lo: null, hi: null, noTrade: true, pxd: '2026-10-29' }),
  K.rangeShortOf({ ...LOAD.byT.get('AAPL'), lo: null, hi: null }), K.rangeShortOf(null)];
const d = clone(DATA); const z = d.stocks.find((s) => s.t === '005930'); z.lo = z.price; z.hi = z.price;
const short = page('005930', mk(d));
const d2 = clone(DATA); const z2 = d2.stocks.find((s) => s.t === '005930'); z2.lo = z2.price; z2.hi = z2.price; z2.noTrade = true; delete z2.pxd;
const halted = page('005930', mk(d2));
const plain = page('005930');
// a stock the pipeline marked (pxBad, here a partial mark that leaves the range to the page): never this line
const d3 = clone(DATA); const z3 = d3.stocks.find((s) => s.t === '005930'); z3.lo = null; z3.hi = null; z3.pxBad = PXD; z3.pxBadF = ['vol', 'beta'];
const marked = page('005930', mk(d3));
const head = (html) => { const i = html.indexOf('data-ui-v2="co-head"'); return html.slice(i, html.indexOf('data-ui-v2="co-tabs"', i)); };
out = { unit, short: [tagged(short, 'co-range-short'), ui(short, 'co-range'), tagged(head(short), 'co-range-short').length],
  halted: [ui(halted, 'co-range-short'), ui(halted, 'co-range'), count(halted, '거래 없음')], plain: [ui(plain, 'co-range-short'), ui(plain, 'co-range')],
  marked: [ui(marked, 'co-range-short'), ui(marked, 'co-range'), K.rangeShortOf(z3)], css: css(short, 'co-range-short') };
""")
    # a short record: lo/hi missing or equal, a price, a trade today (KR or US); never a halted stock, never without a price
    assert got["unit"] == [False, True, True, True, False, False, True, True, False], got["unit"]
    assert got["short"] == [[RANGE], 0, 1], got["short"]             # once, in the header, in the bar's place
    assert got["halted"][0] == 0 and got["halted"][1] == 0 and got["halted"][2] >= 1, got["halted"]
    assert got["plain"] == [0, 1], got["plain"]
    assert got["marked"] == [0, 0, True], got["marked"]                # rangeShortOf alone would say yes: the header's mark check says no
    small_ok(got["css"])
    src = read("src/v2/company.jsx")
    head = src.split("function Header(", 1)[1].split("\n}\n", 1)[0]
    # the pipeline's own blanking line (pxBad · spNo) comes first; this line only where the bar would be
    assert head.index("pxBadFullFor(") < head.index("rangeShortOf(s)") < head.index("<RangeBar s={s} />")
    assert "rangeShortOf(s) && !pxBadFor(s, load.coByT.get(s.t) || null) && C.co.rangeShort" in head


def test_the_loss_two_years_ago_is_said_under_the_amount():
    got = run(r"""
const r = (op) => K.opLossAgoOf(K.earnKr({ op, fy: 2025 }));
const unit = [r([100, 50, -20]), r([100, 150, -20]), r([-10, 5, -20]), r([100, 50, 0]), r([100, 50, 20]), r([100, null, -20]), K.opLossAgoOf(null)];
const tile = (op) => { const c = clone(CORP); c.companies.find((x) => x.t === '005930').op = op; const html = page('005930', mk(DATA, c));
  const i = html.indexOf('data-topic="earn"'); const t = html.slice(i, html.indexOf('data-ui-v2="co-tile"', i + 1));
  return { why: tagged(t, 'earn-loss-ago'), num: tagged(t, 'tile-number'), all: count(html, LOSS_AGO_),
    order: t.indexOf('data-ui-v2="tile-number"') < t.indexOf('data-ui-v2="earn-loss-ago"'), css: css(t, 'earn-loss-ago') }; };
out = { unit, ago: tile([5e11, 3e11, -1e11]), loss: tile([-5e11, 3e11, -1e11]), zero: tile([5e11, 3e11, 0]), up: tile([5e11, 3e11, 1e11]),
  us: count(page('AAPL'), LOSS_AGO_) };
""".replace("LOSS_AGO_", json.dumps(LOSS_AGO, ensure_ascii=False)))
    assert got["unit"] == [True, True, False, False, False, False, False], got["unit"]
    ago = got["ago"]
    assert ago["why"] == [LOSS_AGO] and ago["all"] == 1 and ago["order"], ago
    assert ago["num"] and ago["num"][0].startswith("영업이익 ") and "2년 새" not in ago["num"][0], ago["num"]
    small_ok(ago["css"])
    for k in ("loss", "zero", "up"):
        assert got[k]["why"] == [] and got[k]["all"] == 0, (k, got[k])
    assert got["us"] == 0


def test_the_us_won_line_names_the_rates_date():
    got = run(r"""
const s = LOAD.byT.get('AAPL');
const fxd = (v) => { const d = clone(DATA); d.fxDate = v; return mk(d); };
const won = (L) => tagged(page('AAPL', L), 'co-won');
const fxl = (L) => tagged(page('AAPL', L), 'co-fx');
const n = WARN.length;
const bad = fxd('어제');
const badPage = page('AAPL', bad), goodPage = page('AAPL', LOAD);
out = { leak: { bad: [count(badPage, '어제'), count(badPage, '{md}')], good: [count(goodPage, '어제'), count(goodPage, '{md}')] },
  line: CF.wonLineUsd(LOAD, s.price), won: won(LOAD), fx: fxl(LOAD), md: CP.C.app.md, fxDate: DATA.fxDate, fxv: DATA.fx, price: s.price,
  bad: [won(bad), fxl(bad), CF.wonLineUsd(bad.data ? bad : bad, s.price)], warned: WARN.slice(n).filter((w) => w.includes('fxDate')).length,
  other: [won(fxd(DATA.usPxDate.slice(0, 8) + '29')), fxl(fxd(DATA.usPxDate.slice(0, 8) + '29'))] };
""")
    md = f"{int(got['fxDate'][5:7])}월 {int(got['fxDate'][8:])}일"
    wonv = int(round(got["price"] * got["fxv"] / 100) * 100)
    exp = US_WON.replace("{won}", f"{wonv:,}원").replace("{md}", md).replace("{fx}", f"{round(got['fxv'], 1):,.1f}")
    assert got["line"] == exp and got["won"] == [exp] and got["fx"] == [], got
    # no readable rate date (#251 review N2): main's line, the rate without its date, never a broken date; said once in the console
    old = OLD_US_WON.replace("{won}", f"{wonv:,}원").replace("{fx}", f"{round(got['fxv'], 1):,.1f}")
    assert got["bad"][0] == [old] and got["bad"][1] == [] and got["bad"][2] == old, got["bad"]
    # the unreadable fxDate never reaches the page, and no {md} is left anywhere on it (#251 round 2: a check that can fail)
    assert got["leak"]["bad"] == got["leak"]["good"] and got["leak"]["good"][1] == 0, got["leak"]
    assert got["warned"] == 1, got["warned"]
    # a rate from another day than the price: its date in the line, and (batch G, #255) no "원화는 {md} 환율 …" sentence under it: the
    # date once. Jack's 12-13 table gave only the line's wording (row 49); Jack said yes to dropping it (2026-12-17)
    assert got["other"][0][0].endswith(" 환율 " + f"{round(got['fxv'], 1):,.1f}원") and " 29일 환율 " in got["other"][0][0], got["other"]
    assert got["other"][1] == [], got["other"]


def test_the_preview_says_it_has_no_disclosures():
    got = run(r"""
const kr = page('005930', LOAD, true), us = page('AAPL', LOAD, true), live = page('005930', LOAD, false);
const i = kr.indexOf('data-ui-v2="co-tabs"'), j = kr.indexOf('data-ui-v2="co-preview-disc"');
out = { kr: tagged(kr, 'co-preview-disc'), us: ui(us, 'co-preview-disc'), live: ui(live, 'co-preview-disc'), after: i >= 0 && j > i,
  tabs: (kr.match(/data-tab="disc"/g) || []).length, css: css(kr, 'co-preview-disc') };
""")
    assert got["kr"] == [PREVIEW_DISC] and got["us"] == 0 and got["live"] == 0 and got["after"], got
    assert got["tabs"] == 0
    small_ok(got["css"])


def test_the_market_tiles_say_why():
    got = run(r"""
const tiles = (L, cols = 2) => renderToStaticMarkup(h(MK.MarketTiles, { load: L, cols }));
const tileOf = (html, id) => { const i = html.indexOf('data-id="' + id + '"'); const j = html.indexOf('data-ui-v2="market-tile"', i + 1); return html.slice(i, j < 0 ? undefined : j); };
const all = tiles(LOAD);
const noMacro = tiles({ ...LOAD, macro: null });
const per = (html) => Object.fromEntries(['kospi', 'sp500', 'kr3y', 'usdkrw'].map((id) => [id, [tagged(tileOf(html, id), 'tile-no-data'), tagged(tileOf(html, id), 'tile-no-day'), ui(tileOf(html, id), 'tile-change')]]));
const keep = C2.market.noData; C2.market.noData = undefined;
const bare = tiles({ ...LOAD, macro: null });
C2.market.noData = keep;
const noFxHist = (() => { const m = clone(LOAD.macro || {}); delete m.fxHist; return tiles({ ...LOAD, macro: m }); })();
const fxOnly = { all: per(all).usdkrw, noMacro: per(noMacro).usdkrw, noFxHist: per(noFxHist).usdkrw, side: per(tiles(LOAD, 1)).usdkrw };
out = { all: per(all), noMacro: per(noMacro), fxOnly, dash: [ui(all, 'market-dash'), ui(noMacro, 'market-dash'), tagged(bare, 'market-dash')],
  css: [css(noMacro, 'tile-no-data'), css(all, 'tile-no-day')] };
""")
    a, n = got["all"], got["noMacro"]
    assert a["kospi"] == [[], [], 1] and a["sp500"] == [[], [], 1], a        # the indices: today's change, no line
    assert a["kr3y"] == [[], [NO_DAY], 0], a
    # 원/달러 (12-15 update, question 14): its change from macro.json fxHist; the fixture has none, so its level and the row-53 line
    assert a["usdkrw"] == [[], [NO_DAY], 0], a
    # macro.json did not load: the three tiles from it read "–" and say why; 원/달러 comes from data.json and keeps its value
    assert n["kospi"] == [[NO_DATA], [], 0] and n["sp500"] == [[NO_DATA], [], 0] and n["kr3y"] == [[NO_DATA], [], 0], n
    assert n["usdkrw"] == [[], [NO_DAY], 0], n
    for k, v in got["fxOnly"].items():
        assert v == [[], [NO_DAY], 0], (k, v)
    assert 'const NO_DAY = new Set(["kr3y", "usdkrw"]);' in read("src/v2/market.jsx")
    # #242's rule: the general "–" line only while a "–" tile says nothing of its own
    assert got["dash"] == [0, 0, [DASH]], got["dash"]
    for c in got["css"]:
        small_ok(c)
    assert "C.co.fit.dash" in read("src/v2/market.jsx")


def test_the_report_says_the_report_years_differ():
    got = run(r"""
const hold = (rows) => ({ id: 'd1', name: '포트폴리오', createdAt: PXD, pxDate: PXD, kind: 'imported', settings: { points: { value: 3 }, strict: 'normal' },
  holdings: rows.map((t) => { const s = DATA.stocks.find((x) => x.t === t); return { t, nk: s.nk, cls: s.cls, ind: s.ind || null }; }),
  purchases: [], imported: rows.map((t) => { const s = DATA.stocks.find((x) => x.t === t); return { t, nk: s.nk, ccy: 'KRW', qty: 10 }; }) });
const rep = (d, deck) => renderToStaticMarkup(h(RP.Report, { load: mk(d), deck }));
const deck = hold(['005930', '005380']);
const same = rep(DATA, deck);
// engine.fyOf: the stock's own fy (data.json) first, then corp.json's
const d2 = clone(DATA); const y = d2.stocks.find((x) => x.t === '005380'); y.fy = (y.fy || 2025) - 1;
const diff = rep(d2, deck);
const view = (d) => { const L = mk(d); return P.reportDates(P.pfState(deck, { state: { ok: true }, byT: L.byT, coByT: L.coByT, fx: d.fx, pxDate: PXD, aged: new Map() }, d.stocks).view, { pxDate: PXD }, L.coByT); };
out = { same: [tagged(same, 'report-years'), tagged(same, 'report-dates')], diff: [tagged(diff, 'report-years'), tagged(diff, 'report-dates')],
  d: [view(DATA), view(d2)], order: diff.indexOf('data-ui-v2="report-dates"') < diff.indexOf('data-ui-v2="report-years"'), css: css(diff, 'report-years') };
""")
    assert got["d"][0]["krYears"] == 1 and got["d"][0]["krYear"] is not None, got["d"]
    assert got["d"][1]["krYears"] == 2 and got["d"][1]["krYear"] is None, got["d"]
    assert got["same"][0] == [] and "사업보고서" in got["same"][1][0], got["same"]
    assert got["diff"][0] == [YEARS] and "사업보고서" not in got["diff"][1][0] and got["order"], got["diff"]
    small_ok(got["css"])


def test_the_builder_says_why_its_pending_parts_wait():
    got = run(r"""
const b = (step, L = LOAD) => renderToStaticMarkup(h(BU.Build, { load: L, builder: { ...BU.newBuilder(), step }, setBuilder() {}, onExit() {}, store: STORE,
  setStoreData() {}, goToday() {}, goPortfolio() {} }));
const ex = b(2), cards = b(1);
const cardOf = (html, id) => { const i = html.indexOf('data-card="' + id + '"'); const j = html.indexOf('data-card="', i + 1); return html.slice(i, j < 0 ? undefined : j); };
const sw = (html) => { const out = {}; const re = /<button type="button" role="switch"[^>]*aria-label="([^"]*)"/g; let m; const idx = [];
  while ((m = re.exec(html))) idx.push([m[1], m.index]); idx.forEach(([l, i], k) => { const part = html.slice(i, k + 1 < idx.length ? idx[k + 1][1] : undefined);
  out[l] = [tagged(part, 'exclude-pending-why'), ui(part, 'pending')]; }); return out; };
out = { ex: sw(ex), names: Object.fromEntries(E.EXCLUDE_PENDING.map((k) => [k, C2.build.s3.switches[k].name])),
  div: tagged(cardOf(cards, 'divGrowth'), 'card-pending-why'), payout: ui(cardOf(cards, 'payout'), 'card-pending-why'),
  live: ui(cardOf(cards, 'value'), 'card-pending-why'), pend: count(cards, C2.build.s1.pendingCard),
  css: [css(ex, 'exclude-pending-why'), css(cards, 'card-pending-why')] };
""")
    pend = set(got["names"].values())
    assert len(pend) == 4
    for label, (why, chip) in got["ex"].items():
        if label in pend:
            assert why == [PENDING_WHY] and chip == 1, (label, why)
        else:
            assert why == [] and chip == 0, (label, why)
    assert pend <= set(got["ex"]), got["ex"]
    assert got["div"] == [DIV_GROWTH] and got["payout"] == 0 and got["live"] == 0 and got["pend"] == 2, got
    for c in got["css"]:
        small_ok(c)


def test_the_not_ready_screens_say_why():
    got = run(r"""
const L = mk(DATA, CORP, { missing: ['sh'] });
const bu = renderToStaticMarkup(h(BU.Build, { load: L, builder: BU.newBuilder(), setBuilder() {}, onExit() {}, store: STORE, setStoreData() {} }));
const im = renderToStaticMarkup(h(IM.Import, { load: L, store: STORE, setStoreData() {}, importer: IM.newImporter(), setImporter() {}, onExit() {}, onSaved() {} }));
const ok = renderToStaticMarkup(h(BU.Build, { load: LOAD, builder: BU.newBuilder(), setBuilder() {}, onExit() {}, store: STORE, setStoreData() {} }));
const fail = renderToStaticMarkup(h(BU.Build, { load: { status: 'fail', missing: [] }, builder: BU.newBuilder(), setBuilder() {}, onExit() {}, store: STORE, setStoreData() {} }));
const inBlock = (html, id) => { const i = html.indexOf('data-ui-v2="' + id + '"'); return i >= 0 && html.indexOf('data-ui-v2="pending-why"', i) > i; };
out = { bu: tagged(bu, 'pending-why'), im: tagged(im, 'pending-why'), inB: inBlock(bu, 'build-not-ready'), inI: inBlock(im, 'import-not-ready'),
  ok: ui(ok, 'pending-why'), fail: ui(fail, 'pending-why'), css: css(bu, 'pending-why'), digits: /[0-9]/.test(C2.app.dataNotReady) };
""")
    assert got["bu"] == [NOT_READY] and got["im"] == [NOT_READY] and got["inB"] and got["inI"], got
    assert got["ok"] == 0 and got["fail"] == 0, got
    assert not got["digits"]                       # beside 뱁이: words only, never a number
    small_ok(got["css"])


def test_the_import_row_says_why_a_stock_without_a_price_waits():
    got = run(r"""
const d = clone(DATA); d.stocks.find((s) => s.t === '000660').price = null;
const L = mk(d);
const drafts = [{ t: '005930', mode: 'qty', qty: '10', amount: '', avg: '', avgOpen: false }, { t: '000660', mode: 'qty', qty: '3', amount: '', avg: '', avgOpen: false },
  { key: 'n1', t: null, name: '비상장 회사', mode: 'amount', qty: '', amount: '100', avg: '', avgOpen: false }];
const html = renderToStaticMarkup(h(IM.Import, { load: L, store: STORE, setStoreData() {}, importer: { ...IM.newImporter(), drafts }, setImporter() {}, onExit() {}, onSaved() {} }));
const rowOf = (key) => { const i = html.indexOf('data-import-row="' + key + '"'); const j = html.indexOf('data-import-row="', i + 1); return html.slice(i, j < 0 ? undefined : j); };
const plain = renderToStaticMarkup(h(IM.Import, { load: LOAD, store: STORE, setStoreData() {}, importer: { ...IM.newImporter(), drafts }, setImporter() {}, onExit() {}, onSaved() {} }));
out = { sk: tagged(rowOf('000660'), 'import-no-price'), sam: ui(rowOf('005930'), 'import-no-price'), name: ui(rowOf('name'), 'import-no-price'),
  all: ui(html, 'import-no-price'), plain: ui(plain, 'import-no-price'), css: css(html, 'import-no-price') };
""")
    assert got["sk"] == [NO_PRICE] and got["sam"] == 0 and got["name"] == 0 and got["all"] == 1, got
    assert got["plain"] == 0
    small_ok(got["css"])


def test_recently_viewed_says_it_left_some_out():
    got = run(r"""
const st = (codes) => { MEM.clear(); MEM.set('baepsae2.recent.v1', JSON.stringify(codes)); return renderToStaticMarkup(h(ST.Stocks, { load: LOAD, store: STORE, pad: 0 })); };
const one = st(['005930', '999999']), none = st(['999998', '999999']), plain = st(['005930']), empty = st([]);
out = { one: [tagged(one, 'recent-gone'), ui(one, 'recent')], none: [tagged(none, 'recent-gone'), ui(none, 'recent'), ui(none, 'stock-row')],
  plain: [ui(plain, 'recent-gone'), ui(plain, 'recent')], empty: [ui(empty, 'recent')], css: css(one, 'recent-gone') };
""")
    assert got["one"] == [[RECENT_GONE], 1], got["one"]
    assert got["none"][0] == [RECENT_GONE] and got["none"][1] == 1, got["none"]     # every one left: the card stays, with the line
    assert got["plain"] == [0, 1] and got["empty"] == [0], got
    small_ok(got["css"])
