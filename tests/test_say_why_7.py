# -*- coding: utf-8 -*-
"""say-why, batch E (Jack, 2026-12-13, his answers § 4, say-why audit rows 7, 14 to 21, 24 and 25) — run in Node.

Each line shows only where it is true (src/v2/company.js), next to the thing it explains:
- 14: the 출렁임 tile reads 자료가 없어요 and the 가치 tab has no 출렁임 card. No beta and no 1-year statistics at all (a record shorter
  than 250 closes): '주가 기록이 모자라 계산하지 못했어요.'; a beta whose error is above 0.5: '오차가 너무 커서 보여 드리지 않아요.'.
  Not for a stock halted all year (a drawdown of 0 and no beta), not for a usable beta.
- 15 (KR): the 실적 tile, the 실적 tab (the 영업이익 chart's place) and 실적 자세히: '사업보고서에서 영업이익을 찾지 못했어요.' when a report
  was filed but every operating-profit year is blank, or one is blank with an older one read. Not when only the oldest years are
  blank (a company younger than three reports), not without a report year, not for a 우선주 or a company with no statements.
- 16 (KR): the 가치 tile and tab: '사업보고서 자료가 없어 PBR을 계산하지 못했어요.' when no PBR and no equity figure at all. Not for an
  equity of 0 or below (자본잠식), not where the pipeline read one from the latest quarter (the 자본잠식 check ran: #252 review B1,
  제일엠앤에스) or made a debt ratio or ROE from one, not for a US stock.
- 17: the 배당 tile and tab: '사업보고서에서 주당 배당을 찾지 못했어요.' when the report's dividend per share is blank (no mark of the
  pipeline's own: dvLine has its line).
- 18: 주가는 무엇으로 움직였나's 자료가 없어요: '3년 주가 기록이 없어 나눠 볼 수 없어요.' (no 3-year price change) or '사업보고서 자료가
  모자라 나눠 볼 수 없어요.' (EPS now, the net income two years back or the share count blank). Not for a loss (its own line).
- 19: 지금 가격이 가정하는 것 keeps its card when the 사업보고서's net income is blank: '사업보고서에서 순이익을 찾지 못해 이 계산은 빼
  두었어요.'. Not for another missing input (no card, as before).
- 20: the card with its rate, without the 지난 2년 bar: '2년 전 순이익이 없거나 적자라 지난 2년과 비교하지 않았어요.'. Not for exactly 0,
  and only when the whole company's 순이익 two years back (the 실적 tab's) is blank or a loss too (#252 review S1).
- 21: a payer with no 배당성향: '순이익이 없거나 적자라 배당성향을 계산하지 않았어요.' / '배당금이 순이익보다 많아 배당성향은 빼 두었어요.',
  only when the whole company's 순이익 (the 실적 tab's) tells the same story as the owners' share the ratio uses (#252 review S1).
- 24: the 공시 tab with more than 10 reports: '가장 최근 10건만 보여 드려요.' under the list (DISC_ROWS 10).
- 25: a US company: '재무 경고 신호와 공시는 미국 공시(SEC) 자료를 더한 뒤에 보여 드려요.' where the 재무 경고 card would be, and '지금
  가격이 가정하는 것은 미국 공시(SEC) 자료를 더한 뒤에 보여 드려요.' on the 가치 tab. Never on a Korean page.
- 7: the 재무 경고 0개 rule tile (포트폴리오 and 홈) when a holding is a US stock or an ETF: '미국 종목과 ETF는 재무 경고를 아직 확인하지
  않아요'. Not for a listed infrastructure fund or KRX 금현물 (not ETFs: fetch_data.py KR_LISTED_FUNDS · GOLD_SPOT). When every
  unchecked holding is a US stock or an ETF, "규칙이 {n}개" does not count the rule again (#252 review S2); any other unchecked holding
  still counts.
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
MODS = {"E": "src/v2/engine.js", "K": "src/v2/company.js", "CO": "src/v2/company.jsx", "CT": "src/v2/cotabs.jsx", "CP": "src/copy/v2.js",
        "P": "src/v2/pf.js", "PV": "src/v2/pfview.jsx", "H2": "src/v2/home2.jsx", "UI": "src/v2/ui.jsx", "Y": "src/v2/y2022.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
# Jack, 2026-12-13 (§ 4 approved lines), verbatim
RISK_SHORT = "주가 기록이 모자라 계산하지 못했어요."
RISK_SE = "오차가 너무 커서 보여 드리지 않아요."
OP = "사업보고서에서 영업이익을 찾지 못했어요."
PBR = "사업보고서 자료가 없어 PBR을 계산하지 못했어요."
DPS = "사업보고서에서 주당 배당을 찾지 못했어요."
DEC_PRICE = "3년 주가 기록이 없어 나눠 볼 수 없어요."
DEC_REPORT = "사업보고서 자료가 모자라 나눠 볼 수 없어요."
NO_NI = "사업보고서에서 순이익을 찾지 못해 이 계산은 빼 두었어요."
NO_PAST = "2년 전 순이익이 없거나 적자라 지난 2년과 비교하지 않았어요."
PAY_LOSS = "순이익이 없거나 적자라 배당성향을 계산하지 않았어요."
PAY_OVER = "배당금이 순이익보다 많아 배당성향은 빼 두었어요."
TOP10 = "가장 최근 10건만 보여 드려요."
US_WARN = "재무 경고 신호와 공시는 미국 공시(SEC) 자료를 더한 뒤에 보여 드려요."
US_DCF = "지금 가격이 가정하는 것은 미국 공시(SEC) 자료를 더한 뒤에 보여 드려요."
US_ETF = "미국 종목과 ETF는 재무 경고를 아직 확인하지 않아요"
NEW = {("co", "tiles", "riskShort"): RISK_SHORT, ("co", "tiles", "riskBigSe"): RISK_SE, ("co", "tiles", "opMissing"): OP,
       ("co", "tiles", "pbrMissing"): PBR, ("co", "tiles", "dpsMissing"): DPS, ("co", "decomp", "noPrice"): DEC_PRICE,
       ("co", "decomp", "noReport"): DEC_REPORT, ("co", "dcf", "noNi"): NO_NI, ("co", "dcf", "noPast"): NO_PAST,
       ("co", "div", "payoutLoss"): PAY_LOSS, ("co", "div", "payoutOver"): PAY_OVER, ("co", "disc", "top10"): TOP10,
       ("co", "warn", "usLater"): US_WARN, ("co", "dcf", "usLater"): US_DCF, ("pfr", "usEtf"): US_ETF}
# the data-ui-v2 marks of the new lines (the 12px check reads their style)
MARKS = ["tile-risk-short", "tile-risk-big-se", "tile-op-missing", "tile-pbr-missing", "tile-dps-missing", "co-earn-op-missing",
         "co-earn-more-op-missing", "co-pbr-missing", "co-div-dps-missing", "co-decomp-why", "co-dcf-no-ni", "co-dcf-no-past",
         "co-disc-top10", "co-warn-us-later", "warn-us-etf", "co-risk-why-line", "co-dcf-us-line", "co-payout-why-line"]
_B = {}


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-saywhy7-")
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
    "const { E, K, CO, CT, CP, P, PV, H2, UI, Y } = B; const C2 = CP.C;\n"
    "console.warn = () => {}; console.info = () => {};\n"
    "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
    "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\\n'));\n"
    "const lines = (html) => text(html).split('\\n').map((x) => x.trim()).filter(Boolean);\n"
    "const count = (html, s) => text(html).split(s).length - 1;\n"
    "const ui = (html, name) => (html.match(new RegExp('data-ui-v2=\"' + name + '\"', 'g')) || []).length;\n"
    "const css = (html, name) => (html.match(new RegExp('data-ui-v2=\"' + name + '\"[^>]*? style=\"([^\"]*)\"')) || [])[1] || '';\n"
    f"const DATA0 = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
    f"const CORP0 = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
    f"const MACRO = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'macro.json'))}, 'utf8'));\n"
    "const clone = (x) => JSON.parse(JSON.stringify(x));\n"
    # exact data, as the pipeline writes it (test_say_why_3's way): every Korean payer's dividend history on today's share basis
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
    "const page = (L, code, ctab = null, disc = { status: 'none' }) => renderToStaticMarkup(h(UI.ModeContext.Provider, { value: { preview: false } },"
    " h(CO.Company, { load: L, store: STORE, setStoreData() {}, pad: 0, code, ctab, disc, nav: NAV })));\n"
    # every tab of a company page: { summary, earn, more (실적 자세히), value, div }
    "const tabs = (L, code) => ({ summary: page(L, code), earn: page(L, code, 'earn'), more: /^[0-9]/.test(code) ? page(L, code, 'earn-more') : '',"
    " value: page(L, code, 'value'), div: page(L, code, 'div') });\n"
    "const all = (T) => Object.values(T).join('');\n"
)


def run(body):
    code = HARNESS + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=bundle_dir(), capture_output=True, text=True, timeout=300)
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
        assert key in rows and rows[key][0] == v and rows[key][1].startswith("Jack, 2026-12-13"), key
    src = read("src/copy/v2.js")
    for v in NEW.values():
        assert src.count(json.dumps(v, ensure_ascii=False)) == 1, v          # one key per line
    # rows 15 and 16 for US stocks are approved but not shipped (spec ≠ code): recorded without a key, in no page
    nk = read("docs/tasks/v18.3-approved-in-chat.md").split("## Approved but not shipped", 1)[1]
    assert "{출처} 자료에 매출 증가율이 없어요." in nk and "{출처} 자료에 PBR이 없어요." in nk
    assert "자료에 매출 증가율이 없어요" not in src and "자료에 PBR이 없어요" not in src


@pytest.mark.parametrize("built", ["app.html", "app-preview.html"])
def test_built_once_into_the_app(built):
    html = read(built)
    for v in NEW.values():
        assert html.count(v) == 1, (built, v)


def test_risk_row_14():
    got = run("""
      const one = (L, t) => { const T = tabs(L, t); return { tile: ui(T.summary, 'tile-risk-short') + ':' + ui(T.summary, 'tile-risk-big-se'),
        card: (T.value.match(/data-ui-v2="co-risk-why" data-why="([a-zA-Z]+)"/) || [])[1] || null, risk: ui(T.value, 'co-risk'),
        short: count(all(T), C2.co.tiles.riskShort), se: count(all(T), C2.co.tiles.riskBigSe), na: lines(T.summary).includes(C2.co.tiles.na),
        size: [css(T.summary, 'tile-risk-short'), css(T.summary, 'tile-risk-big-se'), css(T.value, 'co-risk-why-line')].filter(Boolean) }; };
      const blank = (s) => { s.beta = null; s.betaSE = null; s.mdd = null; s.vol = null; };
      out = { short: one(LOAD('005930', blank), '005930'), bigSe: one(LOAD('005930', (s) => { s.betaSE = 0.6; }), '005930'),
        halted: one(LOAD('005930', (s) => { s.beta = null; s.betaSE = null; s.mdd = 0; s.vol = null; }), '005930'),
        mddOnly: one(LOAD('005930', (s) => { s.beta = null; s.betaSE = null; s.vol = null; }), '005930'),
        ok: one(LOAD('005930'), '005930'), usShort: one(LOAD('AAPL', blank), 'AAPL'), usSe: one(LOAD('AAPL', (s) => { s.betaSE = 0.51; }), 'AAPL'),
        edge: one(LOAD('005930', (s) => { s.betaSE = 0.5; }), '005930') };""")
    for k in ("short", "usShort"):
        assert got[k]["tile"] == "1:0" and got[k]["card"] == "short" and got[k]["short"] == 2 and got[k]["se"] == 0 and got[k]["risk"] == 0, (k, got[k])
    for k in ("bigSe", "usSe"):
        assert got[k]["tile"] == "0:1" and got[k]["card"] == "bigSe" and got[k]["se"] == 2 and got[k]["short"] == 0 and got[k]["risk"] == 0, (k, got[k])
    # a stock halted all year (drawdown 0, no beta) or with 1-year statistics but no beta: 자료가 없어요 without a reason that would not be true
    for k in ("halted", "mddOnly"):
        assert got[k]["tile"] == "0:0" and got[k]["card"] is None and got[k]["short"] == got[k]["se"] == 0 and got[k]["na"], (k, got[k])
    # a usable beta (its error 0.5 at most): the 출렁임 card as before, no line
    for k in ("ok", "edge"):
        assert got[k]["tile"] == "0:0" and got[k]["card"] is None and got[k]["risk"] == 1 and got[k]["short"] == got[k]["se"] == 0, (k, got[k])
    for k in ("short", "bigSe"):
        for st in got[k]["size"]:
            small_ok(st)


def test_operating_profit_row_15():
    got = run("""
      const one = (L, t) => { const T = tabs(L, t); return [ui(T.summary, 'tile-op-missing'), ui(T.earn, 'co-earn-op-missing'),
        ui(T.more, 'co-earn-more-op-missing'), count(all(T), C2.co.tiles.opMissing)]; };
      const op = (v) => (o) => { o.op = v; };
      out = { allBlank: one(LOAD('005930', () => {}, op([null, null, null])), '005930'),
        gap: one(LOAD('005930', () => {}, op([436010.5, null, 65669.8])), '005930'),
        young: one(LOAD('005930', () => {}, op([436010.5, null, null])), '005930'),
        youngOne: one(LOAD('005930', () => {}, op([436010.5, 327259.6, null])), '005930'),
        noYear: one(LOAD('005930', (s) => { s.fy = null; }, (o) => { o.op = [null, null, null]; o.fy = null; }), '005930'),
        ok: one(LOAD('005930'), '005930'),
        noStmt: one(LOAD('0011T0', (s) => { s.fy = null; }, (o) => { o.fy = null; }), '0011T0'),   // 채비 as on the 12-11 data: no report year
        pref: one(LOAD('005935', () => {}, op([null, null, null])), '005935'), us: one(LOAD('AAPL', (s) => { s.g3 = null; }), 'AAPL') };
      // the 실적 tab's note sits where the 영업이익 chart would be: only while 영업이익 is the metric shown (its default)
      { const L = LOAD('005930', () => {}, op([null, null, null])); const html = page(L, '005930', 'earn');
        const at = html.indexOf('data-ui-v2="co-earn-op-missing"'), dec = html.indexOf('data-ui-v2="co-decomp"');
        out.place = at > html.indexOf('data-ui-v2="co-earn"') && (dec < 0 || at < dec) && ui(html, 'co-earn-big') === 0;
        out.size = [css(page(L, '005930'), 'tile-op-missing'), css(html, 'co-earn-op-missing')]; }""")
    assert got["allBlank"] == [1, 1, 1, 3] and got["gap"] == [1, 1, 1, 3], got
    # a company younger than three reports (only the oldest years blank), no report year, no statements at all (their own line),
    # a 우선주 (its header line), a usual company, a US stock: no line
    for k in ("young", "youngOne", "noYear", "ok", "noStmt", "pref", "us"):
        assert got[k] == [0, 0, 0, 0], (k, got[k])
    assert got["place"]
    for st in got["size"]:
        small_ok(st)


def test_pbr_row_16():
    got = run("""
      const one = (L, t) => { const T = tabs(L, t); return [ui(T.summary, 'tile-pbr-missing'), ui(T.value, 'co-pbr-missing'), count(all(T), C2.co.tiles.pbrMissing)]; };
      // no equity figure anywhere: no PBR, no BPS, no 사업보고서 equity, no debt ratio or ROE made from one, no 자본잠식 check run
      const noPbr = (s) => { s.pbr = null; s.bps = null; s.roe = null; s.debt = null; };
      const noEq = (o) => { o.eq = null; o.roe = null; o.debt = null; o.bps = null; o.flRan = ['cr', 'icr', 'l3']; o.fl = null; };
      out = { none: one(LOAD('005930', noPbr, noEq), '005930'),
        impaired: one(LOAD('005930', noPbr, (o) => { noEq(o); o.eq = -1200; }), '005930'),
        eqNoBps: one(LOAD('005930', noPbr, (o) => { noEq(o); o.eq = 1200; }), '005930'),
        bpsOnly: one(LOAD('005930', (s) => { noPbr(s); s.bps = 99090; }, noEq), '005930'),
        // #252 review B1 (제일엠앤에스): the latest quarter's equity read, below its capital (flRan imp · fl.imp), the 사업보고서's blank
        impQ: one(LOAD('005930', noPbr, (o) => { noEq(o); o.flRan = ['cr', 'icr', 'l3', 'imp']; o.fl = { imp: 1 }; }), '005930'),
        impRan: one(LOAD('005930', noPbr, (o) => { noEq(o); o.flRan = ['cr', 'icr', 'l3', 'imp']; }), '005930'),
        debt: one(LOAD('005930', noPbr, (o) => { noEq(o); o.debt = 30; }), '005930'),
        roe: one(LOAD('005930', noPbr, (o) => { noEq(o); o.roe = 10.4; }), '005930'),
        bpsIn: one(LOAD('005930', noPbr, (o) => { noEq(o); o.bpsIn = { eq: 1200, b: 'o', sh: 1 }; }), '005930'),
        ok: one(LOAD('005930'), '005930'), us: one(LOAD('AAPL', noPbr), 'AAPL'), pref: one(LOAD('005935', noPbr, noEq), '005935') };
      out.size = css(page(LOAD('005930', noPbr, noEq), '005930', 'value'), 'co-pbr-missing');""")
    assert got["none"] == [1, 1, 2], got["none"]
    # an equity figure was read somewhere (0 or below — 자본잠식 — from the 사업보고서 or the latest quarter, one the pipeline made no
    # BPS from, or one a debt ratio or ROE was made from): "자료가 없어" would not be true; the US: spec ≠ code
    for k in ("impaired", "eqNoBps", "bpsOnly", "impQ", "impRan", "debt", "roe", "bpsIn", "ok", "us", "pref"):
        assert got[k] == [0, 0, 0], (k, got[k])
    small_ok(got["size"])


def test_dividend_per_share_row_17():
    got = run("""
      const one = (L, t) => { const T = tabs(L, t); return [ui(T.summary, 'tile-dps-missing'), ui(T.div, 'co-div-dps-missing'),
        count(all(T), C2.co.tiles.dpsMissing), lines(T.div).includes(C2.co.tiles.na)]; };
      const blank = (s) => { s.dps = null; s.dps3a = [null, null, null]; s.dps3 = [null, null, null]; delete s.dyt; };
      out = { blank: one(LOAD('005930', blank), '005930'), marked: one(LOAD('005930', (s) => { blank(s); s.dvLine = 4; }), '005930'),
        noYear: one(LOAD('005930', (s) => { blank(s); s.fy = null; }, (o) => { o.fy = null; }), '005930'),
        ok: one(LOAD('005930'), '005930'), us: one(LOAD('AAPL', (s) => { s.dy = null; }), 'AAPL') };
      out.size = css(page(LOAD('005930', blank), '005930', 'div'), 'co-div-dps-missing');""")
    assert got["blank"] == [1, 1, 2, True], got["blank"]
    for k in ("marked", "noYear", "ok", "us"):
        assert got[k][:3] == [0, 0, 0], (k, got[k])
    small_ok(got["size"])


def test_price_split_row_18():
    got = run("""
      const one = (L) => { const html = page(L, '005930', 'earn');
        return [(html.match(/data-ui-v2="co-decomp-why" data-why="([a-z]+)"/) || [])[1] || null, count(html, C2.co.decomp.noPrice), count(html, C2.co.decomp.noReport),
          count(html, C2.co.tiles.na), count(html, C2.co.decomp.none)]; };
      out = { price: one(LOAD('005930', () => {}, (o) => { o.r36 = null; })), eps: one(LOAD('005930', () => {}, (o) => { o.eps = null; })),
        niThen: one(LOAD('005930', () => {}, (o) => { o.ni = [452068.0, 344513.5, null]; })), shares: one(LOAD('005930', () => {}, (o) => { o.shm = null; })),
        loss: one(LOAD('005930', () => {}, (o) => { o.ni = [452068.0, 344513.5, -10]; })), ok: one(LOAD('005930')) };
      out.size = css(page(LOAD('005930', () => {}, (o) => { o.r36 = null; }), '005930', 'earn'), 'co-decomp-why');""")
    assert got["price"] == ["price", 1, 0, 1, 0], got["price"]
    for k in ("eps", "niThen"):
        assert got[k] == ["report", 0, 1, 1, 0], (k, got[k])
    assert got["loss"] == [None, 0, 0, 0, 1] and got["ok"][:3] == [None, 0, 0], got
    small_ok(got["size"])


def test_implied_growth_rows_19_and_20():
    got = run("""
      const one = (L) => { const html = page(L, '005930', 'value');
        return { card: ui(html, 'co-dcf'), noNi: ui(html, 'co-dcf-no-ni'), noPast: ui(html, 'co-dcf-no-past'), past: ui(html, 'co-dcf-past'),
          n: count(html, C2.co.dcf.noNi) + count(html, C2.co.dcf.noPast), title: count(html, C2.co.dcf.title) }; };
      const own = (nio3, ni) => (o) => { o.epsIn = { ni: nio3[0], b: 'o', p: 'fy', sh: 5969782550 }; o.nio3 = nio3; o.ni = ni; };
      out = { noNi: one(LOAD('005930', () => {}, (o) => { o.ni = [null, 344513.5, 154871.0]; o.dcfReady = false; })),
        notReady: one(LOAD('005930', () => {}, (o) => { o.dcfReady = false; })),
        noNiYear: one(LOAD('005930', (s) => { s.fy = null; }, (o) => { o.ni = [null, 344513.5, 154871.0]; o.dcfReady = false; o.fy = null; })),
        lossAgo: one(LOAD('005930', () => {}, (o) => { o.ni = [452068.0, 344513.5, -100]; })),
        blankAgo: one(LOAD('005930', () => {}, (o) => { o.ni = [452068.0, 344513.5, null]; })),
        zeroAgo: one(LOAD('005930', () => {}, (o) => { o.ni = [452068.0, 344513.5, 0]; })), ok: one(LOAD('005930')),
        // #252 review S1: on the owners' basis (epsIn b "o": nio3) the line needs the whole company's 순이익 two years back (ni[2], the
        // 실적 tab's) blank or a loss too; 비츠로테크: owners −8.1억, whole 223.6억 — no line
        ownLossWholeProfit: one(LOAD('005930', () => {}, own([452068.0, 344513.5, -100], [452068.0, 344513.5, 154871.0]))),
        ownBlankWholeProfit: one(LOAD('005930', () => {}, own([452068.0, 344513.5, null], [452068.0, 344513.5, 154871.0]))),
        ownLossWholeLoss: one(LOAD('005930', () => {}, own([452068.0, 344513.5, -100], [452068.0, 344513.5, -50]))),
        ownBlankWholeBlank: one(LOAD('005930', () => {}, own([452068.0, 344513.5, null], [452068.0, 344513.5, null]))),
        ownProfitWholeLoss: one(LOAD('005930', () => {}, own([452068.0, 344513.5, 154871.0], [452068.0, 344513.5, -50]))) };
      { const L = LOAD('005930', () => {}, (o) => { o.ni = [452068.0, 344513.5, -100]; }); out.size = [css(page(L, '005930', 'value'), 'co-dcf-no-past'),
        css(page(LOAD('005930', () => {}, (o) => { o.ni = [null, 344513.5, 154871.0]; o.dcfReady = false; }), '005930', 'value'), 'co-dcf-no-ni')]; }""")
    assert got["noNi"] == {"card": 1, "noNi": 1, "noPast": 0, "past": 0, "n": 1, "title": 1}, got["noNi"]
    # another missing input, or no report year: no card, as before
    for k in ("notReady", "noNiYear"):
        assert got[k]["card"] == 0 and got[k]["n"] == 0, (k, got[k])
    for k in ("lossAgo", "blankAgo"):
        assert got[k]["card"] == 1 and got[k]["noPast"] == 1 and got[k]["past"] == 0 and got[k]["n"] == 1, (k, got[k])
    assert got["zeroAgo"]["noPast"] == 0 and got["zeroAgo"]["n"] == 0            # exactly 0 is neither "없거나" nor "적자"
    assert got["ok"]["past"] == 1 and got["ok"]["n"] == 0
    # the owners' figure and the whole company's agree: the line; they disagree: the card without the bar and without the line
    for k in ("ownLossWholeLoss", "ownBlankWholeBlank"):
        assert got[k]["card"] == 1 and got[k]["noPast"] == 1 and got[k]["past"] == 0 and got[k]["n"] == 1, (k, got[k])
    for k in ("ownLossWholeProfit", "ownBlankWholeProfit"):
        assert got[k]["card"] == 1 and got[k]["noPast"] == 0 and got[k]["past"] == 0 and got[k]["n"] == 0, (k, got[k])
    assert got["ownProfitWholeLoss"]["past"] == 1 and got["ownProfitWholeLoss"]["n"] == 0, got["ownProfitWholeLoss"]   # the bar, as before
    for st in got["size"]:
        small_ok(st)


def test_payout_row_21():
    got = run("""
      const one = (L) => { const html = page(L, '005930', 'div');
        return [(html.match(/data-ui-v2="co-payout-why" data-why="([a-z]+)"/) || [])[1] || null, ui(html, 'co-payout'), count(html, C2.co.div.payoutLoss),
          count(html, C2.co.div.payoutOver)]; };
      const cash = (x) => (o) => { o.cash3 = [x, null, null]; };
      out = { ring: one(LOAD('005930', () => {}, cash(98000))), over: one(LOAD('005930', () => {}, (o) => { cash(98000)(o); o.ni = [50000, 344513.5, 154871.0]; })),
        loss: one(LOAD('005930', () => {}, (o) => { cash(98000)(o); o.ni = [-50000, 344513.5, 154871.0]; })),
        blank: one(LOAD('005930', () => {}, (o) => { cash(98000)(o); o.ni = [null, 344513.5, 154871.0]; })),
        zero: one(LOAD('005930', () => {}, (o) => { cash(98000)(o); o.ni = [0, 344513.5, 154871.0]; })),
        noCash: one(LOAD('005930', () => {}, (o) => { o.ni = [-50000, 344513.5, 154871.0]; })),
        nonPayer: one(LOAD('005930', (s) => { s.dps = 0; s.dps3a = [0, 0, 0]; s.dps3 = [0, 0, 0]; delete s.dyt; s.dy = 0; }, (o) => { cash(0)(o); o.ni = [-50000, 1, 1]; })),
        us: [ui(page(LOAD('AAPL'), 'AAPL', 'div'), 'co-payout-why')] };
      // #252 review S1: the ratio uses the owners' share (epsIn b "o": nio3[0]); the 실적 tab shows the whole company's 순이익 (ni[0])
      const own = (nio0, ni0) => (o) => { cash(98000)(o); o.epsIn = { ni: nio0, b: 'o', p: 'fy', sh: 5969782550 }; o.nio3 = [nio0, 344513.5, 154871.0];
        o.ni = [ni0, 344513.5, 154871.0]; };
      Object.assign(out, {
        overBoth: one(LOAD('005930', () => {}, own(50000, 60000))),          // dividends above both: the line
        overWholeMore: one(LOAD('005930', () => {}, own(50000, 452068.0))),  // 신세계: dividends below the whole company's 순이익
        overWholeLoss: one(LOAD('005930', () => {}, own(50000, -10))),       // the whole company made a loss: the other story
        overWholeBlank: one(LOAD('005930', () => {}, own(50000, null))),
        lossBoth: one(LOAD('005930', () => {}, own(-50000, -10))),           // both a loss: the line
        lossBlankBoth: one(LOAD('005930', () => {}, own(null, null))),
        lossWholeProfit: one(LOAD('005930', () => {}, own(-50000, 452068.0))),   // 현대제철: owners a loss, whole a profit
        lossWholeZero: one(LOAD('005930', () => {}, own(-50000, 0))) });
      out.size = css(page(LOAD('005930', () => {}, (o) => { cash(98000)(o); o.ni = [-50000, 344513.5, 154871.0]; }), '005930', 'div'), 'co-payout-why-line');""")
    assert got["ring"][0] is None and got["ring"][1] == 1 and got["ring"][2:] == [0, 0], got["ring"]
    assert got["over"] == ["over", 0, 0, 1] and got["loss"] == ["loss", 0, 1, 0] and got["blank"] == ["loss", 0, 1, 0], got
    for k in ("zero", "noCash", "nonPayer"):
        assert got[k][0] is None and got[k][2:] == [0, 0], (k, got[k])
    assert got["us"] == [0]
    assert got["overBoth"] == ["over", 0, 0, 1] and got["lossBoth"] == ["loss", 0, 1, 0] and got["lossBlankBoth"] == ["loss", 0, 1, 0], got
    # the owners' share and the whole company's 순이익 tell different stories: no line (spec ≠ code, a question for Jack)
    for k in ("overWholeMore", "overWholeLoss", "overWholeBlank", "lossWholeProfit", "lossWholeZero"):
        assert got[k][0] is None and got[k][2:] == [0, 0], (k, got[k])
    small_ok(got["size"])


def test_disclosures_row_24():
    got = run("""
      const rows = (n) => Array.from({ length: n }, (_, i) => ({ t: '005930', d: '202610' + String(10 + i).padStart(2, '0'), q: i % 2 ? 100 : -100,
        nm: '임원' + i, pos: '-', rc: '2026101000' + String(1000 + i) }));
      const disc = (n) => ({ status: 'ok', data: { asOf: '2026-10-30', newest: '2026-10-29', listOk: true, insider: rows(n), nps: [] } });
      const one = (n) => { const html = page(LOAD('005930'), '005930', 'disc', disc(n)); return [ui(html, 'co-disc-row'), ui(html, 'co-disc-top10'), count(html, C2.co.disc.top10),
        css(html, 'co-disc-top10')]; };
      out = { n11: one(11), n10: one(10), n3: one(3), n0: one(0), rowsMax: CT.DISC_ROWS };""")
    assert got["rowsMax"] == 10                                          # the line says "10건": the list's own limit
    assert got["n11"][:3] == [10, 1, 1], got["n11"]
    small_ok(got["n11"][3])
    for k in ("n10", "n3", "n0"):
        assert got[k][1:3] == [0, 0], (k, got[k])


def test_us_pages_row_25():
    got = run("""
      const one = (t) => { const L = LOAD(t); const T = tabs(L, t); return { warn: ui(T.summary, 'co-warn-us'), warnN: count(all(T), C2.co.warn.usLater),
        dcf: ui(T.value, 'co-dcf-us'), dcfN: count(all(T), C2.co.dcf.usLater), kr: ui(T.summary, 'co-warn') + ui(T.summary, 'co-warn-unchecked'),
        size: css(T.summary, 'co-warn-us-later'), dsize: css(T.value, 'co-dcf-us-line') }; };
      out = { aapl: one('AAPL'), msft: one('MSFT'), sam: one('005930'), chabi: one('0011T0'), pref: one('005935') };""")
    for k in ("aapl", "msft"):
        assert got[k]["warn"] == 1 and got[k]["warnN"] == 1 and got[k]["dcf"] == 1 and got[k]["dcfN"] == 1 and got[k]["kr"] == 0, (k, got[k])
        small_ok(got[k]["size"])
        small_ok(got[k]["dsize"])
    for k in ("sam", "chabi", "pref"):
        assert got[k]["warn"] == 0 and got[k]["warnN"] == 0 and got[k]["dcf"] == 0 and got[k]["dcfN"] == 0, (k, got[k])


def test_warn_rule_row_7():
    got = run("""
      const d = clone(DATA0), c = clone(CORP0); const L = mk(d, c);
      const ctx = { state: { ok: true }, byT: L.byT, coByT: L.coByT, fx: 1400, pxDate: d.pxDate };
      const nk = (t) => L.byT.get(t).nk;
      const deckOf = (ts) => ({ id: 'd', name: 'p', kind: 'imported', settings: { points: { value: 3 }, strict: 'normal' },
        holdings: ts.map((t) => ({ t, nk: nk(t), cls: L.byT.get(t).cls })), purchases: [],
        imported: ts.map((t) => ({ t, nk: nk(t), ccy: L.byT.get(t).cls === 'us' && t !== '379800' ? 'USD' : 'KRW', qty: 1 })) });
      const one = (ts) => { const st = P.pfState(deckOf(ts), ctx, d.stocks); const r = st.rules.find((x) => x.id === 'warn');
        const tile = renderToStaticMarkup(h(PV.RuleTile, { r })), hero = renderToStaticMarkup(h(H2.RulesHero, { block: { st, deck: { id: 'd', name: 'p' } }, many: false, narrow: false }));
        return { state: r.state, usEtf: !!r.usEtf, tile: count(tile, C2.pfr.usEtf), hero: count(hero, C2.pfr.usEtf), size: css(tile, 'warn-us-etf') }; };
      out = { samUs: one(['005930', 'AAPL']), us: one(['AAPL']), usEtf: one(['005930', 'ARKK']), krEtf: one(['005930', '069500']),
        krUsEtf: one(['005930', '379800']), bond: one(['005930', '114260']), gold: one(['005930', '04020000']), sam: one(['005930']),
        notEtf: [...P.NOT_ETF].sort(), isUsEtf: ['AAPL', 'ARKK', '069500', '379800', '114260', '132030', '04020000', '005930'].map((t) => P.usEtfOf(L.byT.get(t))) };
      // #252 review S2: "규칙이 {n}개" (daily.notChecked, on 홈 and 포트폴리오) does not count the 재무 경고 rule again when every holding it
      // could not check is a US stock or an ETF (its line says why); any other unchecked holding still counts. ok: 005930 with every check run.
      const nc = (ts, checked) => { const d2 = clone(DATA0), c2 = clone(CORP0); if (checked) { const o = c2.companies.find((x) => x.t === '005930');
          o.flRan = ['cr', 'icr', 'l3', 'imp']; o.fl = null; o.flNa = null; o.flWhy = null; }
        const L2 = mk(d2, c2); const ctx2 = { state: { ok: true }, byT: L2.byT, coByT: L2.coByT, fx: 1400, pxDate: d2.pxDate };
        const st = P.pfState(deckOf(ts), ctx2, d2.stocks); const r = st.rules.find((x) => x.id === 'warn');
        const others = PV.notCheckedN({ rules: st.rules.filter((x) => x.id !== 'warn') }), n = PV.notCheckedN(st);
        const line = (k) => k > 0 ? C2.daily.notChecked.replace('{n}', String(k)) : null;
        const hero = renderToStaticMarkup(h(H2.RulesHero, { block: { st, deck: { id: 'd', name: 'p' } }, many: false, narrow: false }));
        const head = renderToStaticMarkup(h(PV.RulesHead, { st, pxDate: d2.pxDate }));
        return { state: r.state, usEtfOnly: !!r.usEtfOnly, n, others, heroLine: ui(hero, 'home-not-checked') ? count(hero, line(n)) : 0,
          headLine: ui(head, 'pf-not-checked') ? count(head, line(n)) : 0, heroUs: count(hero, C2.pfr.usEtf), headUs: count(head, C2.pfr.usEtf) }; };
      out.nc = { samOkUs: nc(['005930', 'AAPL'], true), us: nc(['AAPL'], false), usEtfOnly: nc(['005930', 'AAPL', 'ARKK', '069500'], true),
        samOk: nc(['005930'], true), samUs: nc(['005930', 'AAPL'], false), goldUs: nc(['04020000', 'AAPL'], true) };""")
    for k in ("samUs", "us", "usEtf", "krEtf", "krUsEtf", "bond"):
        assert got[k]["state"] == "unknown" and got[k]["usEtf"] and got[k]["tile"] == 1 and got[k]["hero"] == 1, (k, got[k])
        small_ok(got[k]["size"])
    # KRX 금현물 is not an ETF: 확인하지 못했어요 without this line, as before; a portfolio of Korean companies only: no line
    assert got["gold"]["state"] == "unknown" and not got["gold"]["usEtf"] and got["gold"]["tile"] == 0 and got["gold"]["hero"] == 0, got["gold"]
    assert not got["sam"]["usEtf"] and got["sam"]["tile"] == 0 and got["sam"]["hero"] == 0      # Korean companies only (the fixture's checks did not all run)
    assert got["isUsEtf"] == [True, True, True, True, True, True, False, False]
    # the funds that are not ETFs are the pipeline's own list (fetch_data.py KR_LISTED_FUNDS and GOLD_SPOT), so the two cannot drift
    src = read("fetch_data.py")
    funds = re.search(r"^KR_LISTED_FUNDS = \{([^}]*)\}", src, re.M).group(1)
    gold = re.search(r'^GOLD_SPOT = "(\d+)"', src, re.M).group(1)
    assert got["notEtf"] == sorted(re.findall(r'"(\d{6})"\s*:', funds) + [gold]), got["notEtf"]
    nc = got["nc"]
    assert nc["samOk"]["state"] == "ok" and nc["samOk"]["n"] == nc["samOk"]["others"], nc["samOk"]
    # only US stocks and ETFs unchecked: the rule's line shows (tile and 홈) and the count leaves the rule out
    for k in ("samOkUs", "us", "usEtfOnly"):
        x = nc[k]
        assert x["state"] == "unknown" and x["usEtfOnly"] and x["n"] == x["others"] and x["heroUs"] == 1 and x["headUs"] == 1, (k, x)
        assert x["heroLine"] == (1 if x["n"] else 0) and x["headLine"] == (1 if x["n"] else 0), (k, x)
    # a Korean holding unchecked for a reason with no line, or KRX 금현물 (not an ETF): the rule still counts, as before
    for k in ("samUs", "goldUs"):
        x = nc[k]
        assert x["state"] == "unknown" and not x["usEtfOnly"] and x["n"] == x["others"] + 1, (k, x)
        assert x["heroLine"] == 1 and x["headLine"] == 1, (k, x)


def test_marks_are_12px_or_more_in_source():
    """Every new line renders through Note (SIZE.xs) or a span with SIZE.xs; nothing under 12px (CLAUDE.md, 2.0 screens)."""
    for f in ("src/v2/cotabs.jsx", "src/v2/company.jsx", "src/v2/fixnote.jsx"):
        src = read(f)
        for m in MARKS:
            for hit in re.finditer(r'data-ui-v2="%s"' % re.escape(m), src):
                line = src[src.rfind("\n", 0, hit.start()) + 1: src.find("\n", hit.end())]
                assert "SIZE.xxs" not in line, (f, m, line)


def test_implied_growth_row_19_needs_both_net_incomes_blank():
    """Batch F (#252 round 2): row 19 says '사업보고서에서 순이익을 찾지 못해 …' only when the whole company's 순이익 (corp.json ni[0], the
    실적 tab's) and the owners' share it would start from (epsIn b "o": nio3[0]) are both blank, the guard rows 20 and 21 have. With only
    the owners' share blank, the 실적 tab still shows a 순이익: no line (and no card, as for any other missing input)."""
    got = run("""
      const one = (L) => { const html = page(L, '005930', 'value');
        return { card: ui(html, 'co-dcf'), noNi: ui(html, 'co-dcf-no-ni'), n: count(html, C2.co.dcf.noNi) }; };
      const own = (nio0, ni0, ready) => (o) => { o.epsIn = { ni: nio0, b: 'o', p: 'fy', sh: 5969782550 }; o.nio3 = [nio0, 344513.5, 154871.0];
        o.ni = [ni0, 344513.5, 154871.0]; o.dcfReady = ready; };
      out = { bothBlank: one(LOAD('005930', () => {}, own(null, null, false))),
        ownBlankWholeShown: one(LOAD('005930', () => {}, own(null, 452068.0, true))),
        ownBlankWholeLoss: one(LOAD('005930', () => {}, own(null, -100.0, true))),
        wholeBlankOwnShown: one(LOAD('005930', () => {}, own(452068.0, null, false))),
        todayBasisBlank: one(LOAD('005930', () => {}, (o) => { o.ni = [null, 344513.5, 154871.0]; o.dcfReady = false; })) };""")
    for k in ("bothBlank", "todayBasisBlank"):
        assert got[k] == {"card": 1, "noNi": 1, "n": 1}, (k, got[k])
    # one of the two figures is there: "순이익을 찾지 못해" would not be true next to the 실적 tab; no card, as for any other missing input
    for k in ("ownBlankWholeShown", "ownBlankWholeLoss", "wholeBlankOwnShown"):
        assert got[k] == {"card": 0, "noNi": 0, "n": 0}, (k, got[k])
