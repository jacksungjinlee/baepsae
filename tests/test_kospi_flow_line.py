# -*- coding: utf-8 -*-
"""뱁새 2.0 코스피 비교 밑의 한 줄 (Jack 2026-12-03, answer 10) — Node 에서 돌려봐요.

Jack (그대로): "add "코스피 수익률은 내 돈이 들어가고 나간 날짜에 맞춰 계산했어요." under the comparison, here and in 내 수익."
- 이번 주 정리 (src/v2/weekly.jsx, C.weekly.kospiFlow): 내 포트폴리오 칸이 코스피를 보여 주고, 그 코스피를 이번 주 산 · 판 기록의 돈으로
  셌을 때만 (weekly.js kospiWeek flows > 0) 칸들 바로 밑에. 산 · 판 기록이 없는 주, 코스피를 빼고 보여 주는 칸 (이유가 무엇이든) 에는 없어요.
- 포트폴리오의 내 포트폴리오 · 코스피 두 칸 (src/v2/tracking.jsx DeckSummary, C.deck.vsFlow; 내 수익의 규칙 lots.kospiMirror): 두 칸이 보이고
  시작한 날 뒤에 돈이 들어가거나 나갔을 때만 (그 뒤 날짜의 샀어요 기록 · 팔았어요 기록: track.indexSince flows) 두 칸 바로 밑, 원래 있던
  vsSold · vsNoDiv 줄보다 앞. 한 날짜에 산 포트폴리오에 판 기록이 없으면 없어요 (그때 코스피는 시작 전 종가부터의 그냥 변화와 같아요).
- 숫자는 그대로: 같은 입력에서 main 의 코드 (tests/fixtures/kospi_flow_before_a01740d: lots.js · track.js · tracking.jsx · weekly.jsx,
  a01740d1) 와 보이는 % 가 글자까지 같고, 화면 HTML 은 새 줄 하나만 달라요.
Adds only. Every company and number is made up.
"""
import json
import os
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None or not os.path.exists(os.path.join(ROOT, "node_modules", ".bin", "esbuild")),
                                reason="node · esbuild 가 없어요")
FIX = os.path.join(ROOT, "tests", "fixtures", "kospi_flow_before_a01740d")
LINE = "코스피 수익률은 내 돈이 들어가고 나간 날짜에 맞춰 계산했어요."
MODS = (("W", "weekly.js"), ("WV", "weekly.jsx"), ("Tr", "track.js"), ("TK", "tracking.jsx"), ("R", "rules.js"), ("L", "lots.js"),
        ("S", "store.js"))
_B = {}


def run(body):
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-kospiflow-")
        # main's code: today's src/ with the four files as main had them (a01740d1); every other module is today's
        old = os.path.join(tmp, "old")
        shutil.copytree(os.path.join(ROOT, "src"), os.path.join(old, "src"))
        for f in ("lots.js", "track.js", "tracking.jsx", "weekly.jsx"):
            shutil.copy(os.path.join(FIX, f), os.path.join(old, "src", "v2", f))
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as fh:
            for name, mod in MODS:
                fh.write(f"export * as {name} from {json.dumps(os.path.join(ROOT, 'src', 'v2', mod))};\n")
                fh.write(f"export * as O{name} from {json.dumps(os.path.join(old, 'src', 'v2', mod))};\n")
            fh.write(f"export {{ C }} from {json.dumps(os.path.join(ROOT, 'src', 'copy', 'v2.js'))};\n")
        exe = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
        r = subprocess.run([exe, entry, "--bundle", "--format=esm", "--platform=node", "--jsx=automatic", f"--outfile={tmp}/k.mjs",
                            "--log-level=error", "--loader:.js=jsx", "--charset=utf8", "--external:react", "--external:react-dom"],
                           cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        os.symlink(os.path.join(ROOT, "node_modules"), os.path.join(tmp, "node_modules"))
        _B["p"] = tmp
    names = ", ".join([n for n, _ in MODS] + ["O" + n for n, _ in MODS] + ["C"])
    code = (f"import {{ {names} }} from './k.mjs';\nimport {{ renderToStaticMarkup }} from 'react-dom/server'; import {{ createElement as h }} from 'react';\n"
            + HELP + "let out;\n" + body + "\nprocess.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=_B["p"], capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B["p"], ignore_errors=True)


# 이번 주 정리의 시험 주 (tests/test_weekly_kospi_flows.py 와 같아요): 월 11-16 ~ 일 11-22, 금 11-20 종가를 토 11-21 에 발행 · 지난주 종가 11-13 ·
# 코스피 11-13 4,000 · 11-16 4,010 · 11-17 4,020 · 11-18 3,980 · 11-19 4,050 · 11-20 4,080 (한 주 전체 +2.0%).
# 포트폴리오의 시험 덱: pxDate 11-06 · 코스피 09-30 100 · 10-01 104 · 10-09 120 · 10-30 125 · 11-05 128 · 11-06 130 · 기록은 그 날짜 바로 앞 종가에.
HELP = """
const warns = [];
console.warn = (m) => warns.push(String(m)); console.info = () => {};
globalThis.localStorage = { getItem: () => null, setItem: () => {}, removeItem: () => {}, get length() { return 0; }, key: () => null };
const NEW = { W, WV, Tr, TK, R, L, S }, OLD = { W: OW, WV: OWV, Tr: OTr, TK: OTK, R: OR, L: OL, S: OS };
// ---- 이번 주 정리 ----
const T = '2026-11-20', PUB = '2026-11-21T06:45:00+09:00', NOW = Date.parse('2026-11-21T09:00:00+09:00');
const kr = (t, more = {}) => ({ t, nk: '종목' + t, cls: 'kr', ccy: 'KRW', price: 100000, ind: 'semi', ...more });
const us = (t, more = {}) => ({ t, nk: t + ' Inc.', cls: 'us', ccy: 'USD', price: 200, ind: 'elec', ...more });
const dataOf = (stocks, more = {}) => ({ pxDate: T, usPxDate: T, publishedAt: PUB, wkFrom: '2026-11-13', usWkFrom: '2026-11-13', fx: 1450, stocks, ...more });
const KROWS = [['2026-11-12', 3990], ['2026-11-13', 4000], ['2026-11-16', 4010], ['2026-11-17', 4020], ['2026-11-18', 3980], ['2026-11-19', 4050], ['2026-11-20', 4080]];
const macroOf = (rows = KROWS) => ({ idxHist: { KOSPI: { asOf: rows.length ? rows[rows.length - 1][0] : T, rows } },
  fxHist: { asOf: T, final: true, rows: [['2026-11-12', 1395], ['2026-11-13', 1400], ['2026-11-16', 1420], ['2026-11-20', 1450]] } });
const loadOf = (stocks, more = {}, macro = macroOf()) => ({ status: 'ok', data: dataOf(stocks, more), macro, byT: new Map(stocks.map((s) => [s.t, s])),
  coByT: new Map(), fresh: { stale: false, days: 0 } });
const imp = (t, qty, more = {}) => ({ t, nk: '종목' + t, ccy: /^[0-9]/.test(t) ? 'KRW' : 'USD', qty, ...more });
const deckOf = (rows, more = {}) => ({ id: 'd1', name: '내 포트폴리오', createdAt: '2026-09-01', kind: 'imported', settings: { points: {}, strict: 'normal' },
  holdings: rows.filter((r) => r.t).map((r) => ({ t: r.t, nk: r.nk, cls: r.ccy === 'USD' ? 'us' : 'kr' })), purchases: [], imported: rows, ...more });
const buy = (t, qty, price, date, more = {}) => ({ t, qty, price, ccy: /^[0-9]/.test(t) ? 'KRW' : 'USD', date, ...more });
const sale = (t, qty, price, date) => ({ t, qty, price, ccy: 'KRW', date });
const model = (N, deck, load) => N.W.weeklyModel({ deck, load, ctx: { byT: load.byT, fx: load.data.fx }, now: NOW });
const card = (N, deck, load) => renderToStaticMarkup(h(N.WV.WeeklyCards, { blocks: [{ deck, st: null }], load, ctx: { byT: load.byT, fx: load.data.fx }, disc: null }));
const FLOW_P = /<p data-ui-v2="weekly-kospi-flow"[^>]*>[^<]*<\\/p>/g;
const ST = [kr('005930', { c1w: 100000, price: 110000 }), kr('005380', { c1w: 200000, price: 190000, ind: 'auto' }), us('AAPL', { c1w: 200, price: 210 }),
  kr('000660', { price: 50000 })];
const WEEKS = {
  buy: deckOf([imp('005930', 10)], { purchases: [buy('005930', 5, 105000, '2026-11-18')] }),
  sell: deckOf([imp('005380', 20)], { sales: [sale('005380', 5, 210000, '2026-11-19')] }),
  both: deckOf([imp('005930', 10), imp('005380', 20), imp('AAPL', 4)], { purchases: [buy('005930', 5, 105000, '2026-11-18')],
    sales: [sale('005380', 5, 210000, '2026-11-19')] }),
  plain: deckOf([imp('005930', 10), imp('AAPL', 4)]),
  // records outside the week (Sunday 11-15 counts as held at the start, Monday 11-23 is after the week)
  outside: deckOf([imp('005930', 10)], { purchases: [buy('005930', 1, 100000, '2026-11-15'), buy('005930', 1, 100000, '2026-11-23')] }),
  // a stock left out of the week (no last-week close) takes its buy out with it: 코스피 is the plain week
  leftOut: deckOf([imp('005930', 10), imp('000660', 2)], { purchases: [buy('000660', 2, 48000, '2026-11-18')] }),
};
// ---- 포트폴리오 ----
const PX = '2026-11-06';
const IDX = { asOf: PX, rows: [['2026-09-30', 100], ['2026-10-01', 104], ['2026-10-09', 120], ['2026-10-30', 125], ['2026-11-05', 128], [PX, 130]] };
const band = (t) => [{ id: 'band', kind: 'band', check: 'checked', target: t, bands: [0.75 * t, 1.25 * t, 1.4 * t] }];
const built = (rows, extra = {}) => ({ id: 'd', name: 'p', createdAt: '2026-09-01', planFx: 1300,
  holdings: rows.map(([t, nk, target]) => ({ t, nk, cls: /^[0-9]/.test(t) ? 'kr' : 'us', target, rules: band(target) })), purchases: [], ...extra });
const pb = (t, qty, price, date, extra = {}) => ({ t, qty, price, date, ccy: /^[0-9]/.test(t) ? 'KRW' : 'USD', ...extra });
const div = (t, amount, date) => ({ t, amount, date, ccy: 'KRW' });
const kp = (t, price) => ({ t, nk: t, cls: 'kr', ccy: 'KRW', price });
const STOCKS = [kp('000010', 1200), kp('000020', 5000), { t: 'AAA', nk: 'AAA', cls: 'us', ccy: 'USD', price: 110 }];
const ctxOf = () => ({ state: { ok: true }, byT: new Map(STOCKS.map((s) => [s.t, s])), coByT: new Map(), fx: 1400, pxDate: PX });
const TWO = [['000010', 'a', 0.5], ['000020', 'b', 0.5]];
const DECKS = {
  oneDay: built(TWO, { purchases: [pb('000010', 10, 1000, '2026-10-01'), pb('000020', 2, 5000, '2026-10-01')] }),
  oneDayTwoRecords: built(TWO, { purchases: [pb('000010', 4, 1000, '2026-10-01'), pb('000010', 6, 1010, '2026-10-01'), pb('000020', 2, 5000, '2026-10-01')] }),
  oneDayDivs: built(TWO, { purchases: [pb('000010', 10, 1000, '2026-10-01'), pb('000020', 2, 5000, '2026-10-01')], divs: [div('000010', 300, '2026-10-20')] }),
  laterBuy: built(TWO, { purchases: [pb('000010', 10, 1000, '2026-10-01'), pb('000020', 2, 5000, '2026-10-10')] }),
  laterBuySame: built(TWO, { purchases: [pb('000010', 10, 1000, '2026-10-01'), pb('000010', 5, 1100, '2026-10-10'), pb('000020', 2, 5000, '2026-10-01')] }),
  laterBuyDivs: built(TWO, { purchases: [pb('000010', 10, 1000, '2026-10-01'), pb('000020', 2, 5000, '2026-10-10')], divs: [div('000010', 300, '2026-10-20')] }),
  sold: built(TWO, { purchases: [pb('000010', 10, 1000, '2026-10-01'), pb('000020', 2, 5000, '2026-10-01')], sales: [pb('000010', 4, 1500, '2026-10-10')] }),
  soldSameDay: built(TWO, { purchases: [pb('000010', 10, 1000, '2026-10-01'), pb('000020', 2, 5000, '2026-10-01')], sales: [pb('000010', 4, 1000, '2026-10-01')] }),
  soldDivs: built(TWO, { purchases: [pb('000010', 10, 1000, '2026-10-01'), pb('000020', 2, 5000, '2026-10-01')], sales: [pb('000010', 4, 1500, '2026-10-10')],
    divs: [div('000020', 500, '2026-10-20')] }),
  usFx: built([['000010', 'a', 0.5], ['AAA', 'A', 0.5]], { purchases: [pb('000010', 10, 1000, '2026-10-01'), pb('AAA', 2, 100, '2026-10-10', { fx: 1300 })] }),
};
// 000020 taken out (기록 없이 빼기) with only a dividend: a history entry without a sale (its money leaves both sides)
const takeOut = (d, t) => S.withoutHolding({ v: 2, decks: [d] }, d.id, t, '2026-10-25', 5).decks[0];
DECKS.outNoSale = takeOut(built(TWO, { purchases: [pb('000010', 10, 1000, '2026-10-01'), pb('000020', 2, 5000, '2026-10-10')], divs: [div('000020', 500, '2026-10-20')] }), '000020');
DECKS.outSold = takeOut(built(TWO, { purchases: [pb('000010', 10, 1000, '2026-10-01'), pb('000020', 2, 5000, '2026-10-01')], sales: [pb('000020', 1, 5200, '2026-10-10')] }), '000020');
// the summary as 포트폴리오 draws it (portfolio.jsx: only when deckMoney is ok) and the comparison under it
const summary = (N, deck, idx = IDX) => { const ctx = ctxOf(); const de = N.R.evaluateDeck(deck, ctx); const m = N.Tr.deckMoney(deck, de, ctx);
  const load = { macro: idx ? { idxHist: { KOSPI: idx } } : {}, data: { pxDate: PX } };
  const k = m.cost != null && idx ? N.Tr.indexSince(N.Tr.withoutAbsent(deck, de), idx, PX, (t) => (m.per[t] ? m.per[t].value : null)) : null;
  return { ok: m.ok, html: m.ok ? renderToStaticMarkup(h(N.TK.DeckSummary, { deck, de, m, load })) : null, k }; };
const at = (html, ui) => html.indexOf(`data-ui-v2="${ui}"`);
const textOf = (html, ui) => { const m = html.match(new RegExp(`data-ui-v2="${ui}"[^>]*>([^<]*)<`)); return m ? m[1] : null; };
const FLOW_DIV = /<div data-ui-v2="vs-flow"[^>]*>[^<]*<\\/div>/g;
"""


# ── 이번 주 정리 ────────────────────────────────────────────────────────────────
def test_weekly_line_shows_only_when_kospi_was_counted_with_the_weeks_buys_or_sales():
    got = run("""
      out = {};
      for (const [k, deck] of Object.entries(WEEKS)) {
        const m = model(NEW, deck, loadOf(ST)); const v = NEW.WV.weeklyView(m); const pf = v.tiles.find((t) => t.id === 'pf');
        out[k] = { flows: m.kospi.flows == null ? null : m.kospi.flows, line: v.kospiFlow, sub: pf ? pf.sub : null };
      }""")
    for k in ("buy", "sell", "both"):
        assert got[k]["line"] == LINE and got[k]["flows"] >= 1 and "코스피" in got[k]["sub"], (k, got[k])
    assert got["buy"]["flows"] == 1 and got["sell"]["flows"] == 1 and got["both"]["flows"] == 2
    # a plain week (no counted buy or sale): the tile shows 코스피's plain week and no line
    for k in ("plain", "outside", "leftOut"):
        assert got[k]["line"] is None and got[k]["flows"] is None and got[k]["sub"].endswith("· 코스피 +2.0%"), (k, got[k])


def test_weekly_line_never_shows_when_the_tile_leaves_kospi_out_whatever_the_why():
    got = run("""
      const deck = WEEKS.both;
      const without = (d) => macroOf(KROWS.filter((r) => r[0] !== d));
      const g = (macro) => { const m = model(NEW, deck, loadOf(ST, {}, macro)); const v = NEW.WV.weeklyView(m); const pf = v.tiles.find((t) => t.id === 'pf');
        return { why: m.kospi.why, line: v.kospiFlow, sub: pf ? pf.sub : null }; };
      const base = model(NEW, deck, loadOf(ST));
      // every why kospiWeek can give, on the same week with its buy and sale (the tile leaves 코스피 out for each)
      const forced = Object.fromEntries(['rows', 'start', 'end', 'flow', 'sum', 'units'].map((why) => {
        const v = NEW.WV.weeklyView({ ...base, kospi: { pct: null, why } }); const pf = v.tiles.find((t) => t.id === 'pf');
        return [why, { line: v.kospiFlow, sub: pf.sub }]; }));
      // no 내 포트폴리오 tile at all: no stock's week, or a stock left out while its line has no words
      const noTile = NEW.WV.weeklyView({ ...base, money: { ...base.money, ok: false } });
      const keep = C.weekly.leftOut; C.weekly.leftOut = null;
      const lm = model(NEW, deckOf([imp('005930', 10), imp('000660', 2)], { purchases: [buy('005930', 5, 105000, '2026-11-18')] }), loadOf(ST));
      const noWords = NEW.WV.weeklyView(lm); C.weekly.leftOut = keep;
      out = { dayBefore: g(without('2026-11-17')), start: g(without('2026-11-13')), end: g(without('2026-11-20')), rows: g(macroOf([])), forced,
        noTile: [noTile.tiles.map((t) => t.id), noTile.kospiFlow], noWords: [noWords.tiles.map((t) => t.id), lm.kospi.flows, noWords.kospiFlow] };""")
    for k in ("dayBefore", "start", "end", "rows"):
        assert got[k]["line"] is None and got[k]["sub"] is not None and "코스피" not in got[k]["sub"], (k, got[k])
    assert [got[k]["why"] for k in ("dayBefore", "start", "end", "rows")] == ["flow", "start", "end", "rows"]
    for why, x in got["forced"].items():
        assert x["line"] is None and "코스피" not in x["sub"], (why, x)
    assert "pf" not in got["noTile"][0] and got["noTile"][1] is None
    assert "pf" not in got["noWords"][0] and got["noWords"][1] == 1 and got["noWords"][2] is None


def test_weekly_line_needs_the_tiles_kospi_even_when_a_model_carries_flows():
    """#214 review: the line's own rule is the tile's 코스피 (weekly.jsx `k != null`), not only flows. kospiWeek never gives flows without
    a pct today (every why returns { pct: null, why }; the one return with flows computes pct from checked closes): the first half pins
    that on every week and every why the model can reach. The second half feeds weeklyView a model with flows and no pct (a stub: no
    kospiWeek gives it), so the line keeps following the tile if kospiWeek's shape ever changes."""
    got = run("""
      const without = (d) => macroOf(KROWS.filter((r) => r[0] !== d));
      const macros = { normal: macroOf(), dayBefore: without('2026-11-17'), start: without('2026-11-13'), end: without('2026-11-20'), rows: macroOf([]) };
      const shapes = [];
      for (const [mk, macro] of Object.entries(macros)) for (const [k, deck] of Object.entries(WEEKS)) {
        const kw = model(NEW, deck, loadOf(ST, {}, macro)).kospi;
        shapes.push({ at: mk + '.' + k, pct: kw.pct, finite: Number.isFinite(kw.pct), flows: 'flows' in kw ? kw.flows : '-', why: kw.why || null });
      }
      const base = model(NEW, WEEKS.both, loadOf(ST));
      const stub = Object.fromEntries(['rows', 'start', 'end', 'flow', 'sum', 'units'].map((why) => {
        const v = NEW.WV.weeklyView({ ...base, kospi: { pct: null, why, flows: 2 } }); const pf = v.tiles.find((t) => t.id === 'pf');
        return [why, { line: v.kospiFlow, sub: pf ? pf.sub : null }]; }));
      const ctl = NEW.WV.weeklyView(base);
      out = { shapes, stub, ctl: [base.kospi.flows, ctl.kospiFlow] };""")
    assert len(got["shapes"]) == 30
    for s in got["shapes"]:
        if s["flows"] != "-":
            assert s["finite"] and s["why"] is None and s["flows"] > 0, s           # flows only beside a number
        else:
            assert s["finite"] or (s["pct"] is None and s["why"]), s               # no flows: a plain week, or a why without a number
    assert any(s["flows"] != "-" for s in got["shapes"]) and any(s["pct"] is None for s in got["shapes"])
    for why, x in got["stub"].items():
        assert x["line"] is None and x["sub"] is not None and "코스피" not in x["sub"], (why, x)
    assert got["ctl"] == [2, LINE]                                                  # the same model with its pct: the line


def test_weekly_line_sits_right_under_the_tiles_before_the_mover_and_the_notes():
    got = run("""
      const L0 = loadOf(ST);
      const html = card(NEW, WEEKS.both, L0), plain = card(NEW, WEEKS.plain, L0);
      // a stock left out (no last-week close) and a mid-week buy: the left-out note still comes after the mover
      const left = card(NEW, deckOf([imp('005930', 10), imp('000660', 2)], { purchases: [buy('005930', 5, 105000, '2026-11-18')] }), L0);
      const pos = (s) => ['weekly-tiles', 'weekly-kospi-flow', 'weekly-mover', 'weekly-note-left'].map((u) => at(s, u));
      out = { pos: pos(html), left: pos(left), text: textOf(html, 'weekly-kospi-flow'), leftText: textOf(left, 'weekly-kospi-flow'),
        flows: (html.match(/data-ui-v2="weekly-kospi-flow" data-flows="(\\d+)"/) || [])[1], plain: at(plain, 'weekly-kospi-flow'), plainCard: at(plain, 'weekly-tiles'),
        style: (html.match(/<p data-ui-v2="weekly-kospi-flow"[^>]*style="([^"]*)"/) || [])[1], count: (html.match(FLOW_P) || []).length };""")
    t, f, mv, note = got["pos"]
    assert 0 < t < f < mv and note == -1, got["pos"]
    t, f, mv, note = got["left"]
    assert 0 < t < f < mv < note, got["left"]
    assert got["text"] == LINE and got["leftText"] == LINE and got["flows"] == "2" and got["count"] == 1
    assert got["plain"] == -1 and got["plainCard"] > 0                      # the plain week's card is there, without the line
    # the notes' own style: 13px (SIZE.xs, never under 12px), the text colour token, words kept whole
    st = got["style"]
    assert "font-size:13px" in st and "var(--bs-" in st and "word-break:keep-all" in st, st


def test_weekly_numbers_and_card_are_mains_but_for_the_one_line():
    got = run("""
      out = {};
      const loads = { normal: loadOf(ST), dayBefore: loadOf(ST, {}, macroOf(KROWS.filter((r) => r[0] !== '2026-11-17'))) };
      for (const [lk, ld] of Object.entries(loads)) for (const [k, deck] of Object.entries(WEEKS)) {
        const mn = model(NEW, deck, ld), mo = model(OLD, deck, ld);
        const vn = NEW.WV.weeklyView(mn), vo = OLD.WV.weeklyView(mo);
        const strip = (v) => JSON.stringify({ tiles: v.tiles, mover: v.mover, notes: v.notes, say: v.say, show: v.show });
        const hn = card(NEW, deck, ld), ho = card(OLD, deck, ld);
        out[lk + '.' + k] = { same: strip(vn) === strip(vo), pct: [mn.kospi.pct === mo.kospi.pct, mn.money.pct === mo.money.pct],
          html: hn.replace(FLOW_P, '') === ho, line: (hn.match(FLOW_P) || []).length, oldKeys: Object.keys(vo).includes('kospiFlow') };
      }""")
    assert len(got) == 12
    for k, x in got.items():
        assert x["same"] and x["pct"] == [True, True] and x["html"] and not x["oldKeys"], (k, x)
    shown = sorted(k for k, x in got.items() if x["line"])
    # without Tuesday 11-17's row the Wednesday buy has no close (코스피 left out, no line); the Thursday sale still has its close
    assert shown == ["dayBefore.sell", "normal.both", "normal.buy", "normal.sell"], shown


# ── 포트폴리오: 내 포트폴리오 · 코스피 두 칸 ────────────────────────────────────────
def test_portfolio_line_shows_when_money_went_in_or_out_after_the_start():
    got = run("""
      out = {};
      for (const [k, deck] of Object.entries(DECKS)) {
        const s = summary(NEW, deck);
        out[k] = { ok: s.ok, flows: s.k && s.k.ok ? s.k.flows : null, boxes: at(s.html, 'vs-kospi'), flow: at(s.html, 'vs-flow'), note: at(s.html, 'vs-note'),
          text: textOf(s.html, 'vs-flow'), noteText: textOf(s.html, 'vs-note'), why: (s.html.match(/data-ui-v2="vs-note" data-why="(\\w+)"/) || [])[1] || null,
          data: (s.html.match(/data-ui-v2="vs-flow" data-flows="(\\d+)"/) || [])[1] || null };
      }""")
    for k, x in got.items():
        assert x["ok"] and x["boxes"] > 0, (k, x)
    # a later buy, a sale (on any date, the first day too), a later buy of a stock already held: the line, right under the two boxes
    for k, n in (("laterBuy", 1), ("laterBuySame", 1), ("laterBuyDivs", 1), ("sold", 1), ("soldSameDay", 1), ("soldDivs", 1), ("usFx", 1), ("outSold", 1)):
        x = got[k]
        assert x["flows"] == n and x["text"] == LINE and x["data"] == str(n) and x["boxes"] < x["flow"], (k, x)
    # one date of purchases and no sale (several stocks, several records): no line, whatever the dividends; and a stock taken out
    # without a sale adds nothing to either side, so its later purchase is no flow
    for k in ("oneDay", "oneDayTwoRecords", "oneDayDivs", "outNoSale"):
        assert got[k]["flows"] == 0 and got[k]["flow"] == -1, (k, got[k])
    # the existing notes are unchanged, word for word, and come after the new line
    for k in ("sold", "soldSameDay", "soldDivs", "outSold"):
        x = got[k]
        assert x["why"] == "sold" and x["noteText"] == "판 금액까지 넣어서 비교했어요. 배당은 넣지 않았어요." and x["flow"] < x["note"], (k, x)
    assert got["laterBuyDivs"]["why"] == "divs" and got["laterBuyDivs"]["noteText"] == "배당은 빼고 비교했어요." and got["laterBuyDivs"]["flow"] < got["laterBuyDivs"]["note"]
    assert got["oneDayDivs"]["why"] == "divs" and got["oneDayDivs"]["noteText"] == "배당은 빼고 비교했어요." and got["outNoSale"]["why"] == "divs"
    for k in ("oneDay", "oneDayTwoRecords", "laterBuy", "laterBuySame", "usFx"):
        assert got[k]["note"] == -1, (k, got[k])


def test_portfolio_without_a_flow_kospi_is_its_plain_change_since_the_start():
    # flows 0 means exactly that: the KOSPI figure is the plain change from the close before the first purchase (09-30's 100 → 130)
    got = run("""
      out = Object.fromEntries(['oneDay', 'oneDayTwoRecords', 'oneDayDivs', 'outNoSale', 'laterBuy', 'sold'].map((k) => {
        const s = summary(NEW, DECKS[k]); return [k, { flows: s.k.flows, ret: s.k.ret }]; }));""")
    for k in ("oneDay", "oneDayTwoRecords", "oneDayDivs", "outNoSale"):
        assert got[k]["flows"] == 0 and abs(got[k]["ret"] - (130 / 100 - 1)) < 1e-12, (k, got[k])
    # with a flow it is not: 2,000원 at 10-09's 120 (laterBuy) · 40% of 000010's part sold at 120 (sold)
    assert abs(got["laterBuy"]["ret"] - ((10000 / 100 + 10000 / 120) * 130 / 20000 - 1)) < 1e-12
    assert abs(got["sold"]["ret"] - ((60 + 100) * 130 / 20000 + 40 * 120 / 20000 - 1)) < 1e-12


def test_portfolio_line_never_shows_without_the_two_boxes():
    got = run("""
      const g = (deck, idx) => { const s = summary(NEW, deck, idx); return { ok: s.ok, boxes: at(s.html, 'vs-kospi'), flow: at(s.html, 'vs-flow'), note: at(s.html, 'vs-note') }; };
      const noRate = { ...DECKS.usFx, planFx: null, purchases: [pb('000010', 10, 1000, '2026-10-01'), pb('AAA', 2, 100, '2026-10-10')] };
      out = { noIndex: g(DECKS.sold, null), asOf: g(DECKS.sold, { ...IDX, asOf: '2026-11-05' }), endRow: g(DECKS.sold, { asOf: PX, rows: IDX.rows.slice(0, -1) }),
        noRate: g(noRate, IDX), before: g(built(TWO, { purchases: [pb('000010', 10, 1000, '2026-09-30'), pb('000020', 2, 5000, '2026-10-10')] }), IDX) };""")
    for k, x in got.items():
        assert x["ok"] and x["boxes"] == -1 and x["flow"] == -1 and x["note"] == -1, (k, x)


def test_portfolio_line_never_shows_when_my_side_has_no_number_though_money_moved():
    """#214 review: the comparison worked out (k.ok) with money moving after the start (flows > 0), but 내 포트폴리오 has no number on
    the same basis (k.mine null: a stock the records hold has no value of its own today), so neither box shows (tracking.jsx `both`)
    and neither does the line. stray goes through the app's own steps (evaluateDeck, deckMoney, indexSince): a 샀어요 record of a stock
    that is not one of the holdings. unknown / unknownSold hand DeckSummary a deckMoney result with one held stock's value unknown,
    the case DeckSummary's own comment names (deckMoney itself leaves the whole total out when a held stock has no price). main's code
    draws the same summary for each."""
    got = run("""
      const ctx = ctxOf();
      const load = { macro: { idxHist: { KOSPI: IDX } }, data: { pxDate: PX } };
      const g = (N, deck, edit) => { const de = N.R.evaluateDeck(deck, ctx); let m = N.Tr.deckMoney(deck, de, ctx); if (edit) m = edit(m);
        const k = N.Tr.indexSince(N.Tr.withoutAbsent(deck, de), IDX, PX, (t) => (m.per[t] ? m.per[t].value : null));
        return { m: [m.ok, m.cost], k, html: renderToStaticMarkup(h(N.TK.DeckSummary, { deck, de, m, load })) }; };
      const unknown = (t) => (m) => ({ ...m, per: { ...m.per, [t]: { ...m.per[t], value: null } } });
      const cases = {
        stray: [built([['000010', 'a', 1]], { purchases: [pb('000010', 10, 1000, '2026-10-01'), pb('000020', 2, 5000, '2026-10-10')] }), null],
        unknown: [DECKS.laterBuy, unknown('000020')],
        unknownSold: [DECKS.sold, unknown('000010')],
        unknownDivs: [DECKS.laterBuyDivs, unknown('000010')],
      };
      out = {};
      for (const [c, [deck, edit]] of Object.entries(cases)) {
        const a = g(NEW, deck, edit), b = g(OLD, deck, edit);
        out[c] = { m: a.m, ok: a.k.ok, mine: a.k.mine, flows: a.k.flows, boxes: at(a.html, 'vs-kospi'), flow: at(a.html, 'vs-flow'), note: at(a.html, 'vs-note'),
          money: at(a.html, 'deck-money'), main: a.html === b.html };
      }""")
    for c, x in got.items():
        assert x["m"][0] is True and x["m"][1] > 0 and x["ok"] is True and x["mine"] is None and x["flows"] >= 1, (c, x)
        assert x["boxes"] == -1 and x["flow"] == -1 and x["note"] == -1 and x["money"] > 0 and x["main"], (c, x)


def test_portfolio_numbers_and_summary_are_mains_but_for_the_one_line():
    got = run("""
      out = {};
      // the hand-made decks, and 200 random ones (seeded): purchases and sales on random dates, dividends, a stock taken out
      let seed = 20261203; const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
      const DAYS = ['2026-10-01', '2026-10-02', '2026-10-09', '2026-10-10', '2026-10-20', '2026-10-31', '2026-11-05'];
      const day = () => DAYS[Math.floor(rnd() * DAYS.length)];
      const decks = { ...DECKS };
      for (let i = 0; i < 200; i++) {
        const purchases = [], sales = [], divs = [];
        const first = rnd() < 0.5 ? '2026-10-01' : day();
        for (const t of ['000010', '000020']) {
          const n = 1 + Math.floor(rnd() * 3);
          let q = 0;
          for (let j = 0; j < n; j++) { const d = rnd() < 0.5 ? first : day(); const qty = 1 + Math.floor(rnd() * 9); q += qty; purchases.push(pb(t, qty, 900 + Math.floor(rnd() * 300), d)); }
          if (rnd() < 0.4) { const last = purchases.filter((p) => p.t === t).map((p) => p.date).sort().pop(); const d = DAYS.find((x) => x >= last && rnd() < 0.6) || last;
            sales.push(pb(t, 1 + Math.floor(rnd() * (q - 1 || 1)), 1000 + Math.floor(rnd() * 400), d)); }
          if (rnd() < 0.3) divs.push(div(t, 100 + Math.floor(rnd() * 400), '2026-11-05'));
        }
        let d = built(TWO, { id: 'd', purchases, sales, divs });
        if (rnd() < 0.2) { const t = rnd() < 0.5 ? '000010' : '000020'; const x = S.withoutHolding({ v: 2, decks: [d] }, 'd', t, '2026-11-06', 5); if (x) d = x.decks[0]; }
        decks['r' + i] = d;
      }
      const tally = { n: 0, line: 0, zero: 0, diffs: [] };
      for (const [k, deck] of Object.entries(decks)) {
        const a = summary(NEW, deck), b = summary(OLD, deck);
        if (!a.ok || !b.ok) { if (a.ok !== b.ok) tally.diffs.push(k + ': ok'); continue; }
        tally.n++;
        const same = a.k && b.k ? a.k.ok === b.k.ok && a.k.ret === b.k.ret && a.k.mine === b.k.mine && a.k.start === b.k.start : a.k === b.k;
        const lines = (a.html.match(FLOW_DIV) || []).length;
        if (!same) tally.diffs.push(k + ': numbers');
        if (a.html.replace(FLOW_DIV, '') !== b.html) tally.diffs.push(k + ': html');
        if (b.k && b.k.ok && 'flows' in b.k) tally.diffs.push(k + ': old has flows');
        // the line shows exactly when the boxes show and the money moved after the start (a sale, or a later purchase of a stock still held)
        const boxes = at(a.html, 'vs-kospi') > 0;
        const hist = new Set((deck.history || []).map((e) => e.t));
        const ps = (deck.purchases || []).filter((p) => !hist.has(p.t)).map((p) => p.date);
        const moved = (deck.sales || []).length + (deck.history || []).reduce((n, e) => n + (e.sales || []).length, 0) > 0 || new Set(ps).size > 1;
        if (lines !== (boxes && moved ? 1 : 0)) tally.diffs.push(k + `: line ${lines} boxes ${boxes} moved ${moved}`);
        if (lines) tally.line++;
        if (boxes && !moved) { tally.zero++; if (Math.abs(a.k.ret - (130 / IDX.rows.filter((r) => r[0] < ps.slice().sort()[0]).pop()[1] - 1)) > 1e-12) tally.diffs.push(k + ': not plain'); }
      }
      // kospiMirror itself: without withFlows its result has main's keys and values (only indexSince asks for flows)
      const sets = NEW.L.recordSets(DECKS.sold), osets = OLD.L.recordSets(DECKS.sold);
      const a5 = NEW.L.kospiMirror(sets, IDX.rows, IDX.rows[IDX.rows.length - 1], () => 7200, NEW.Tr.closeBefore);
      const o5 = OLD.L.kospiMirror(osets, IDX.rows, IDX.rows[IDX.rows.length - 1], () => 7200, OLD.Tr.closeBefore);
      const a6 = NEW.L.kospiMirror(sets, IDX.rows, IDX.rows[IDX.rows.length - 1], () => 7200, NEW.Tr.closeBefore, true);
      const { flows, ...rest } = a6;
      out = { tally, mirror: [JSON.stringify(a5) === JSON.stringify(o5), JSON.stringify(rest) === JSON.stringify(o5), flows] };""")
    t = got["tally"]
    assert t["diffs"] == [], t["diffs"][:10]
    assert t["n"] >= 180 and t["line"] >= 40 and t["zero"] >= 10, t
    assert got["mirror"] == [True, True, 1]
