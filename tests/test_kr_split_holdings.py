# -*- coding: utf-8 -*-
"""공시로 확인하지 못한 분할 전에 산 보유 종목 (#186 후속 · Jack 2026-12-03 답 9) — Node 로 직접 돌려봐요.

Jack, 2026-12-03 (답 9, PR #186 질문 2에 대한 답, 그대로): "yes, without the comma: "주식 수가 크게 바뀌었는데 공시로 확인하지 못한 종목
{n}개({종목명})는 빼고 계산했어요." Drop the comma in the matching 비워 두었어요 line too."

data.json · corp.json 의 spNo (주식 수가 깨끗한 배율로 바뀌고 기준가도 그만큼 움직였는데 확인해 주는 DART 공시가 없는 날, 새 주식 수의 첫날) 가
달린 한국 종목은 splits 줄이 없어서 기록(held.js)이 새 주식 수로 옮겨지지 않아요. 그날을 넘겨 가진 기록(그날 전에 산 주식이 남은 기록)은 옛 주식
수로 세어서 평가금액 · 수익이 배율만큼 틀려요. 그래서 (src/v2/spheld.js):
- 그 보유 종목의 평가금액 · 수익은 비우고 그 자리에 Jack 의 줄 (co.spNo, 쉼표 없이)
- 합계(평가금액 · 원금 · 수익 · 오늘 · 내 수익 · 이번 주)에서는 빼고 '오늘 데이터에 없는 종목' 줄과 같은 자리 · 같은 이름 모양으로 새 줄 (missing.spNo)
- 그날이나 그 뒤에만 산 보유 종목, 그날 전에 다 판 종목은 그대로 세어요 · 그런 종목이 없으면 줄도 없어요
- 비중은 빠진 종목 때처럼 기다려요 (rules.js pausedWeights)
모든 회사 · 숫자는 시험용으로 지어냈어요 (실제 데이터의 특정 종목이나 날짜에 기대지 않아요).
"""
import json
import os
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None or not os.path.exists(os.path.join(ROOT, "node_modules", ".bin", "esbuild")), reason="node · esbuild 가 없어요")
MODS = {"S": "src/v2/spheld.js", "R": "src/v2/rules.js", "T": "src/v2/track.js", "P": "src/v2/pf.js", "H": "src/v2/home.js", "L": "src/v2/lots.js",
        "W": "src/v2/weekly.js", "WV": "src/v2/weekly.jsx", "FX": "src/v2/fix.js", "TR": "src/v2/tracking.jsx", "FN": "src/v2/fixnote.jsx",
        "E": "src/v2/engine.js", "CP": "src/copy/v2.js", "ED": "src/v2/edit.js"}
# Jack, 2026-12-03 (답 9): 두 줄 모두 쉼표 없이
HELD = "주식 수가 크게 바뀌었는데 공시로 확인하지 못해서 이 숫자는 비워 두었어요."
LEFT = "주식 수가 크게 바뀌었는데 공시로 확인하지 못한 종목 {n}개({names})는 빼고 계산했어요."
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-spheld-")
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


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B["p"], ignore_errors=True)


# 시험 종목: 가나전자(099990, 2026-10-20 부터 새 주식 수 · spNo) · 다라화학(099980, 표시 없음) · 마바테크(099970, 표시 날짜를 읽을 수 없음) ·
# 미국 USX (spNo 가 달려도 한국 종목이 아니라서 해당 없음). 가격 날짜 2026-10-30.
HELP = r"""
const { S, R, T, P, H, L, W, WV, FX, TR, FN, E, CP, ED } = B; const C = CP.C;
const warns = []; console.warn = (m) => warns.push(String(m)); console.info = () => {};
globalThis.localStorage = { getItem: () => null, setItem: () => {}, removeItem: () => {}, get length() { return 0; }, key: () => null };
const SP = '2026-10-20';
const kr = (t, nk, price, more = {}) => ({ t, nk, cls: 'kr', ccy: 'KRW', price, ind: 'semi', d1: 1.0, ...more });
const GA = kr('099990', '가나전자', 5000, { spNo: SP, spNoF: ['r1y', 'beta'], ind: 'elec_parts' });
const DA = kr('099980', '다라화학', 100000, { ind: 'chem' });
const MA = kr('099970', '마바테크', 20000, { spNo: '어느 날', ind: 'auto' });
const USX = { t: 'USX', nk: 'USX Inc.', cls: 'us', ccy: 'USD', price: 100, ind: 'elec', d1: 1.0, spNo: SP };
const STOCKS = [GA, DA, MA, USX];
const ctxOf = (stocks = STOCKS, corps = []) => ({ state: { ok: true }, byT: new Map(stocks.map((s) => [s.t, s])),
  coByT: new Map(corps.map((c) => [c.t, c])), fx: 1300, pxDate: '2026-10-30' });
const buy = (t, qty, price, date, more = {}) => ({ t, date, qty, price, ccy: t === 'USX' ? 'USD' : 'KRW', ...(t === 'USX' ? { fx: 1300 } : {}), ...more });
const sell = (t, qty, price, date) => ({ t, date, qty, price, ccy: 'KRW' });
// 포트폴리오 만들기로 만든 포트폴리오 (규칙 책은 engine.ruleBook, 비중 규칙 목표 0.5 씩)
const built = (rows, purchases, sales = [], more = {}) => ({ id: 'b1', name: '만든 포트폴리오', createdAt: '2026-09-01', settings: { points: {}, strict: 'normal' },
  holdings: rows.map((s) => ({ t: s.t, nk: s.nk, cls: s.cls, kind: 'core', target: 1 / rows.length, plannedQty: 1,
    rules: E.ruleBook(s, null, {}, 1 / rows.length) })), purchases, sales, ...more });
// 가진 종목 넣기로 만든 포트폴리오 (날짜 없는 줄의 날짜는 만든 날: held.js splitDateOf)
const imported = (rows, createdAt = '2026-09-01', more = {}) => ({ id: 'i1', name: '넣은 포트폴리오', kind: 'imported', createdAt, settings: { points: {}, strict: 'normal' },
  holdings: rows.map((r) => ({ t: r.t, nk: r.nk, cls: 'kr' })), purchases: [], sales: [],
  imported: rows.map((r) => ({ t: r.t, nk: r.nk, ccy: 'KRW', qty: r.qty, ...(r.avg ? { avg: r.avg } : {}) })), ...more });
"""


def run(body, **data):
    decl = "".join(f"const {k} = {json.dumps(v, ensure_ascii=False)};\n" for k, v in data.items())
    code = ("import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
            "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, ''));\n"
            + HELP + decl + "let out;\n" + body + "\nprocess.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=bundle_dir(), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_jacks_two_lines_are_verbatim_without_a_comma_and_recorded():
    got = run("out = { held: C.co.spNo, left: C.missing.spNo, line: C.missing.line };")
    assert got["held"] == HELD and got["left"] == LEFT
    assert "," not in HELD and "," not in LEFT                                    # Jack: 쉼표 없이 (두 줄 모두)
    # 새 줄은 '오늘 데이터에 없는 종목' 줄과 같은 모양 ({n}개({names})는 빼고 계산했어요.)
    assert LEFT.endswith("종목 {n}개({names})는 빼고 계산했어요.") and got["line"].endswith("종목 {n}개({names})는 빼고 계산했어요.")
    appr = open(os.path.join(ROOT, "docs", "tasks", "v18.3-approved-in-chat.md"), encoding="utf-8").read()
    assert f"| `missing.spNo` | {LEFT} | Jack, 2026-12-03" in appr
    assert f"| `co.spNo` | {HELD} | Jack, 2026-11-27" in appr
    row = next(x for x in appr.splitlines() if x.startswith("| `co.spNo` |"))
    assert "Jack 승인 2026-12-03, answer 9" in row
    copy = open(os.path.join(ROOT, "src", "copy", "v2.js"), encoding="utf-8").read()
    assert copy.count("Jack 승인 2026-12-03, answer 9") >= 2                       # 두 줄의 승인 기록
    for f in ("app.html", "app-preview.html"):
        with open(os.path.join(ROOT, f), encoding="utf-8") as fh:
            t = fh.read()
        assert t.count(HELD) == 1 and t.count(LEFT) == 1, f                        # 2.0 에 한 번씩 (글은 한 곳에)
        assert "크게 바뀌었는데," not in t, f                                       # 옛 쉼표 줄은 어디에도 없어요
    with open(os.path.join(ROOT, "baepsae.html"), encoding="utf-8") as fh:
        old = fh.read()
    assert HELD not in old and LEFT not in old                                     # 예전 뱁새에는 새 줄이 없어요


def test_only_records_that_held_shares_over_the_marks_day_are_left_out():
    got = run("""
      const f = (recs, t = GA.t, s = GA, co = null) => S.spHeld(recs, t, s, co);
      const d = (purchases, sales = [], more = {}) => ({ createdAt: '2026-09-01', purchases, sales, ...more });
      out = {
        before: f(d([buy(GA.t, 10, 6000, '2026-10-01')])),
        onTheDay: f(d([buy(GA.t, 10, 6000, SP)])),                                         // 그날 기록은 이미 새 주식 수
        after: f(d([buy(GA.t, 10, 6000, '2026-10-25')])),
        soldOutBefore: f(d([buy(GA.t, 10, 6000, '2026-10-01'), buy(GA.t, 4, 5000, '2026-10-25')], [sell(GA.t, 10, 6500, '2026-10-10')])),
        soldAfter: f(d([buy(GA.t, 10, 6000, '2026-10-01')], [sell(GA.t, 4, 5000, '2026-10-25')])),
        // 그날 뒤에 옛 주식 수를 다 팔아도 기록이 모르는 주식이 남아요 (옛 수로 센 판매): 그대로 빼요
        soldAllAfter: f(d([buy(GA.t, 10, 6000, '2026-10-01'), buy(GA.t, 3, 5000, '2026-10-26')], [sell(GA.t, 10, 5000, '2026-10-25')])),
        importedBefore: f({ createdAt: '2026-09-01', imported: [{ t: GA.t, qty: 10, ccy: 'KRW' }], purchases: [], sales: [] }),
        importedAfter: f({ createdAt: '2026-10-21', imported: [{ t: GA.t, qty: 10, ccy: 'KRW' }], purchases: [], sales: [] }),
        importedDated: f({ createdAt: '2026-09-01', imported: [{ t: GA.t, qty: 10, ccy: 'KRW', date: '2026-10-22' }], purchases: [], sales: [] }),
        notMarked: f(d([buy(DA.t, 1, 90000, '2026-10-01')]), DA.t, DA),
        usStock: f(d([buy('USX', 1, 90, '2026-10-01')]), 'USX', USX),
        corpMark: f(d([buy(DA.t, 1, 90000, '2026-10-01')]), DA.t, DA, { t: DA.t, spNo: '2026-10-05' }),   // corp.json 의 표시도 읽어요
        corpMarkAfter: f(d([buy(DA.t, 1, 90000, '2026-10-06')]), DA.t, DA, { t: DA.t, spNo: '2026-10-05' }),
        unreadable: f(d([buy(MA.t, 1, 20000, '2026-10-25')]), MA.t, MA),                // 날짜를 읽을 수 없는 표시: 안전한 쪽 (모두 빼요)
        warned: 0, noRecs: f(null), other: f(d([buy(DA.t, 1, 90000, '2026-10-01')])),
      };
      out.warned = warns.filter((w) => w.includes(MA.t) && w.includes('cannot be read')).length;""")
    assert got == {"before": True, "onTheDay": False, "after": False, "soldOutBefore": False, "soldAfter": True, "soldAllAfter": True,
                   "importedBefore": True, "importedAfter": False, "importedDated": False, "notMarked": False, "usStock": False,
                   "corpMark": True, "corpMarkAfter": False, "unreadable": True, "warned": 1, "noRecs": False, "other": False}, got


def test_a_built_portfolio_blanks_the_holding_and_leaves_it_out_of_every_total():
    got = run("""
      const ctx = ctxOf();
      const one = (deck) => { const de = R.evaluateDeck(deck, ctx); const m = T.deckMoney(deck, de, ctx); const hm = H.homeMoney(deck, de, ctx);
        return { spl: de.spl ?? null, paused: !!de.weights.paused, ok: de.weights.ok, flags: de.holdings.map((x) => [x.t, !!x.spl, x.value ?? null]),
          // no holding left out: main's shape, key for key (tests/test_v2_split_round.py compares it with main's code)
          keys: ['spl' in de, 'spl' in m, 'spl' in hm, H.holdingRows(deck, de, ctx).rows.some((r) => 'spl' in r)],
          m: { ok: m.ok, why: m.why || null, value: m.value ?? null, cost: m.cost ?? null, per: Object.keys(m.per || {}), spl: m.spl || null, absent: m.absent || null },
          home: { ok: hm.ok, value: hm.value ?? null, spl: hm.spl ?? null, gainN: hm.gain ? hm.gain.n : null },
          day: T.deckDayMove(de, deck, ctx.pxDate), rows: H.holdingRows(deck, de, ctx).rows.map((r) => [r.t, !!r.spl, r.w]),
          without: (T.withoutAbsent(deck, de).purchases || []).map((p) => p.t) }; };
      out = {
        // 다라화학 1주 9만원 (오늘 10만원) + 가나전자 10주 6,000원 (그날 전): 가나전자는 빼고 다라화학만
        crossed: one(built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 6000, '2026-10-01')])),
        // 가나전자를 그날 뒤에만 산 포트폴리오: 그대로 세어요 (줄 없음)
        after: one(built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 4800, '2026-10-25')])),
        // 가진 종목이 가나전자뿐: 합계 없음, 이름은 남아요
        only: one(built([GA], [buy(GA.t, 10, 6000, '2026-10-01')])),
      };""")
    c = got["crossed"]
    assert c["spl"] == ["099990"] and c["paused"] is True and c["ok"] is False                 # 비중은 빠진 종목 때처럼 기다려요
    assert c["flags"] == [["099980", False, 100000], ["099990", True, None]], c["flags"]       # 그 종목의 평가금액은 비워요
    assert c["m"] == {"ok": True, "why": None, "value": 100000, "cost": 90000, "per": ["099980"],
                      "spl": [{"t": "099990", "nk": "가나전자", "cls": "kr", "cost": 60000}], "absent": []}, c["m"]
    assert c["home"] == {"ok": True, "value": 100000, "spl": c["m"]["spl"], "gainN": 1}
    assert c["day"] is not None and abs(c["day"]["pct"] - 1.0) < 1e-9                         # 오늘도 다라화학만 (1.0%)
    assert c["rows"] == [["099980", False, None], ["099990", True, None]]
    assert c["without"] == ["099980"]                                                          # 코스피 비교도 같은 돈만
    a = got["after"]
    assert a["spl"] is None and a["ok"] is True and a["m"]["spl"] is None and a["m"]["value"] == 100000 + 10 * 5000
    assert a["keys"] == [False, False, False, False] and a["home"]["spl"] is None and c["keys"] == [True, True, True, True]
    assert a["flags"] == [["099980", False, 100000], ["099990", False, 50000]]
    o = got["only"]
    assert o["m"] == {"ok": False, "why": "spl", "value": None, "cost": None, "per": [],
                      "spl": [{"t": "099990", "nk": "가나전자", "cls": "kr", "cost": 60000}], "absent": []}, o["m"]
    assert o["home"]["ok"] is False and o["home"]["spl"] == o["m"]["spl"]


def test_a_sale_on_or_after_the_day_hides_the_money_put_in_beside_the_name():
    got = run("""
      const ctx = ctxOf();
      const deck = built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 6000, '2026-10-01')], [sell(GA.t, 4, 5000, '2026-10-25')]);
      const early = built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 6000, '2026-10-01')], [sell(GA.t, 4, 6500, '2026-10-10')]);
      const m = (d) => T.deckMoney(d, R.evaluateDeck(d, ctx), ctx).spl;
      out = { late: m(deck), early: m(early) };""")
    # 그날 뒤의 판매는 옛 주식 수로 센 것이라 남은 원금을 알 수 없어요: 이름만 · 그날 전의 판매는 남은 6주 36,000원
    assert got["late"] == [{"t": "099990", "nk": "가나전자", "cls": "kr", "cost": None}]
    assert got["early"] == [{"t": "099990", "nk": "가나전자", "cls": "kr", "cost": 36000}]


def test_an_imported_portfolio_blanks_the_row_and_leaves_it_out_of_value_and_today():
    got = run("""
      const ctx = ctxOf();
      const one = (deck) => { const de = R.evaluateDeck(deck, ctx); const v = P.pfRows(deck, ctx); const m = T.deckMoney(deck, de, ctx); const hm = H.homeMoney(deck, de, ctx);
        const st = P.pfState(deck, ctx, STOCKS);
        return { rows: v.rows.map((r) => [r.t, !!r.spl, r.value]), ok: v.ok, spl: v.spl ?? null, m: { ok: m.ok, value: m.value ?? null, spl: m.spl ?? null, why: m.why || null },
          home: { value: hm.value ?? null, day: hm.day ? Math.round(hm.day.amount) : null, spl: hm.spl ?? null }, quiet: H.quietBlock({ st, money: hm }),
          stock: st.rules.find((r) => r.id === 'stock').state, held: H.holdingRows(deck, de, ctx).rows.map((r) => [r.t, !!r.spl, r.w]),
          keys: ['spl' in v, v.rows.some((r) => 'spl' in r), 'spl' in de, 'spl' in m, 'spl' in hm] }; };
      out = {
        before: one(imported([{ t: DA.t, nk: DA.nk, qty: 1, avg: 90000 }, { t: GA.t, nk: GA.nk, qty: 10, avg: 6000 }])),
        after: one(imported([{ t: DA.t, nk: DA.nk, qty: 1, avg: 90000 }, { t: GA.t, nk: GA.nk, qty: 10, avg: 4800 }], '2026-10-21')),
      };""")
    b = got["before"]
    assert b["rows"] == [["099980", False, 100000], ["099990", True, None]] and b["ok"] is False and b["spl"] == ["099990"]
    assert b["m"] == {"ok": True, "value": 100000, "spl": [{"t": "099990", "nk": "가나전자", "cls": "kr", "cost": None}], "why": None}
    # 오늘: 다라화학 10만원이 1.0% 오른 몫만 (100,000 − 100,000 / 1.01 = 990원)
    assert b["home"] == {"value": 100000, "day": 990, "spl": b["m"]["spl"]} and b["quiet"] is False
    assert b["stock"] == "unknown" and b["held"] == [["099980", False, None], ["099990", True, None]]   # 비중 규칙은 확인하지 못했어요
    a = got["after"]
    assert a["rows"] == [["099980", False, 100000], ["099990", False, 50000]] and a["ok"] is True and a["spl"] is None
    assert a["m"]["spl"] is None and a["m"]["value"] == 150000 and a["home"]["spl"] is None and a["stock"] != "unknown"
    assert a["keys"] == [False, False, False, False, False] and b["keys"] == [True, True, False, True, True]   # 없으면 main 과 같은 모양


def test_my_returns_leave_the_whole_stock_out_and_name_it():
    got = run("""
      const ctx = ctxOf();
      const q = (deck) => ({ pxOf: (t) => (ctx.byT.get(t) || {}).price || null, fx: 1300, absent: new Set(),
        spl: (set) => { const s = ctx.byT.get(set.t); return !!s && S.spHeld(S.setRecs(set), set.t, s, null); } });
      const deck = built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 6000, '2026-10-01')], [], { divs: [{ t: GA.t, date: '2026-10-15', won: 1000, ccy: 'KRW' }] });
      const r = L.returnsOf(deck, q(deck));
      const after = built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 4800, '2026-10-25')]);
      const r2 = L.returnsOf(after, q(after));
      // 그날을 넘겨 가진 뒤 빼낸 종목 (기록은 history 에): 그 판매도 옛 주식 수라 함께 빠져요
      const hist = { ...built([DA], [buy(DA.t, 1, 90000, '2026-10-01')]), history: [{ t: GA.t, nk: GA.nk, out: '2026-10-26', purchases: [buy(GA.t, 10, 6000, '2026-10-01')], sales: [sell(GA.t, 10, 1000, '2026-10-25')] }] };
      const r3 = L.returnsOf(hist, q(hist));
      out = { spl: r.spl, held: r.held, divs: r.divs, cost: r.cost, n: r.n, absent: r.absent, spl2: 'spl' in r2 ? r2.spl : 'none', held2: r2.held, n2: r2.n,
        spl3: r3.spl, sold3: r3.sold, plain: 'spl' in L.returnsOf(deck, { ...q(deck), spl: undefined }) };""")
    assert got["spl"] == ["099990"] and got["held"] == 10000 and got["divs"] == 0 and got["cost"] == 90000 and got["n"] == 1   # 배당도 함께 (전부 아니면 전부)
    assert got["absent"] == []
    assert got["spl2"] == "none" and got["held2"] == 10000 + 10 * (5000 - 4800) and got["n2"] == 2   # 없으면 main 과 같은 모양
    assert got["spl3"] == ["099990"] and got["sold3"] == 0
    assert got["plain"] is False                                                    # q.spl 없이 부르는 곳은 예전 그대로


def test_my_returns_leave_the_stock_out_whole_even_when_it_was_bought_again_after_the_day():
    """#213 review (NIT 4): all or nothing per stock, not per set of records, so the line that names the stock is true. 가나전자 held over
    the day, sold after it and taken out (its records in history), then bought again after the day: the new position leaves with it."""
    got = run("""
      const ctx = ctxOf();
      const q = (deck) => ({ pxOf: (t) => (ctx.byT.get(t) || {}).price || null, fx: 1300, absent: new Set(),
        spl: (set) => { const s = ctx.byT.get(set.t); return !!s && S.spHeld(S.setRecs(set), set.t, s, null); } });
      const again = { ...built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 4800, '2026-10-27')]),
        history: [{ t: GA.t, nk: GA.nk, out: '2026-10-26', purchases: [buy(GA.t, 10, 6000, '2026-10-01')], sales: [sell(GA.t, 10, 1000, '2026-10-25')] }] };
      const r = L.returnsOf(again, q(again));
      // control: only the new position (no history held over the day): counted as before
      const fresh = built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 4800, '2026-10-27')]);
      const r2 = L.returnsOf(fresh, q(fresh));
      out = { spl: r.spl ?? null, held: r.held, sold: r.sold, cost: r.cost, n: r.n, spl2: r2.spl ?? null, held2: r2.held, n2: r2.n };""")
    assert got["spl"] == ["099990"] and got["n"] == 1                                # 이름이 나온 종목은 기록이 하나도 세어지지 않아요
    assert got["held"] == 10000 and got["sold"] == 0 and got["cost"] == 90000        # 다라화학만: 9만원 → 10만원
    assert got["spl2"] is None and got["n2"] == 2 and got["held2"] == 10000 + 10 * (5000 - 4800)


def test_the_week_names_it_with_the_existing_left_out_line():
    got = run("""
      const T0 = '2026-11-20', PUB = '2026-11-21T06:45:00+09:00', NOW = Date.parse('2026-11-21T09:00:00+09:00');
      const g = kr('099990', '가나전자', 5000, { c1w: 5100, spNo: '2026-11-02' }), dd = kr('099980', '다라화학', 110000, { c1w: 100000, ind: 'chem' });
      const data = { pxDate: T0, usPxDate: T0, publishedAt: PUB, wkFrom: '2026-11-13', usWkFrom: '2026-11-13', fx: 1450, stocks: [g, dd] };
      const macro = { idxHist: { KOSPI: { asOf: T0, rows: [['2026-11-13', 4000], ['2026-11-20', 4080]] } }, fxHist: { asOf: T0, final: true, rows: [['2026-11-13', 1400], ['2026-11-20', 1450]] } };
      const load = { status: 'ok', data, macro, byT: new Map(data.stocks.map((s) => [s.t, s])), coByT: new Map(), fresh: { stale: false, days: 0 } };
      const m = (deck) => { const x = W.weeklyModel({ deck, load, ctx: { byT: load.byT, fx: 1450 }, now: NOW }); const t = WV.weeklyView(x).notes || [];
        return { left: x.money.left, n: x.money.n, pct: x.money.pct == null ? null : Math.round(x.money.pct * 1000) / 1000, notes: t.map((n) => n.text) }; };
      out = {
        crossed: m(imported([{ t: '099980', nk: '다라화학', qty: 1 }, { t: '099990', nk: '가나전자', qty: 10 }])),
        after: m(imported([{ t: '099980', nk: '다라화학', qty: 1 }, { t: '099990', nk: '가나전자', qty: 10 }], '2026-11-03')),
      };""")
    c = got["crossed"]
    assert c["left"] == [{"t": "099990", "nk": "가나전자", "why": "spl"}] and c["n"] == 1 and c["pct"] == 10.0   # 다라화학만: 10만원 → 11만원
    assert c["notes"] == ["이번 주 움직임을 확인하지 못한 종목 1개(가나전자)는 빼고 계산했어요."]
    a = got["after"]
    assert a["left"] == [] and a["n"] == 2 and a["notes"] == []


def test_the_two_screen_pieces_say_jacks_lines_and_nothing_when_nothing_is_affected():
    got = run("""
      const spl = [{ t: '099990', nk: '가나전자', cls: 'kr', cost: 60000 }, { t: 'USX', nk: 'USX Inc.', cls: 'us', cost: null }];
      const one = renderToStaticMarkup(h(TR.SpNote, { spl: spl.slice(0, 1), deckId: 'b1' }));
      const two = renderToStaticMarkup(h(TR.SpNote, { spl, deckId: 'b1' }));
      const held = renderToStaticMarkup(h(FN.SpHeldNote, { t: '099990' }));
      const inline = renderToStaticMarkup(h(FN.SpHeldNote, { t: '099990', block: false }));
      const off = renderToStaticMarkup(h(FN.SpHeldNote, { show: false }));
      out = { one: text(one), two: text(two), oneId: /data-ui-v2="sp-no-line"/.test(one), held: text(held), heldId: /data-ui-v2="sp-no-held"/.test(held) && /data-t="099990"/.test(held),
        inlineTag: inline.startsWith('<span'), off, missing: text(renderToStaticMarkup(h(TR.MissingNote, { absent: spl.slice(0, 1), deckId: 'b1' }))) };""")
    assert got["one"] == "주식 수가 크게 바뀌었는데 공시로 확인하지 못한 종목 1개(가나전자 6만원)는 빼고 계산했어요."
    assert got["two"] == "주식 수가 크게 바뀌었는데 공시로 확인하지 못한 종목 2개(가나전자 6만원, USX)는 빼고 계산했어요."
    assert got["missing"] == "오늘 데이터에 없는 종목 1개(가나전자 6만원)는 빼고 계산했어요."             # 같은 이름 모양
    assert got["oneId"] is True and got["held"] == HELD and got["heldId"] is True and got["inlineTag"] is True and got["off"] == ""


def test_the_blank_dash_stands_in_the_numbers_place_with_the_line_under_it():
    """#213 review (SHOULD 1): Jack's line always sits under a visible "–" in the blanked number's own place (as co.pxBadOne), never only
    beside a number that is not blank: 홈 가진 종목 (비중), 포트폴리오 두 종류 (수익률 · 비중), 회사 페이지 (평가금액), 팔았어요 (산 가격보다)."""
    got = run("""
      const d = renderToStaticMarkup(h(FN.SpDash, { t: '099990' }));
      out = { dash: FN.SP_DASH, text: text(d), id: /data-ui-v2="sp-no-dash"/.test(d) && /data-t="099990"/.test(d) };""")
    assert got["dash"] == "–" and got["text"] == "–" and got["id"] is True             # 2.0 의 빈 숫자 "–" (0 이 아니에요)
    src = {f: open(os.path.join(ROOT, "src", "v2", f), encoding="utf-8").read()
           for f in ("home2.jsx", "portfolio.jsx", "pfview.jsx", "company.jsx", "records.jsx")}
    for f, s in src.items():
        assert "<SpDash" in s, f
    # the "–" comes before the line in each place (the line under it); the screens check where it lands (tests/smoke_v2.py 분할 전 보유)
    assert src["home2.jsx"].index("<SpDash") < src["home2.jsx"].index("<SpHeldNote")
    assert src["pfview.jsx"].index("<SpDash") < src["pfview.jsx"].index("<SpHeldNote")
    assert src["portfolio.jsx"].index("value={!gone && x && x.spl") < src["portfolio.jsx"].index("<SpHeldNote t={t}")
    assert src["company.jsx"].index("<SpDash") < src["company.jsx"].index("<SpHeldNote")
    rec = src["records.jsx"]
    assert rec.index("<SpDash") < rec.index('data-ui-v2="sp-no-held"')


def test_the_missing_rows_remove_button_takes_it_out_and_ends_the_pause():
    """Jack, 2026-12-07 (answer 3 on #213, verbatim): "Keep the pause only if the same PR adds the remove button to that row; the screen
    already promises it." The row of a holding bought before the day (its weights waiting) gets the missing row's 포트폴리오에서 빼기, the
    same removal (edit.js withRemoval -> store.js withoutHolding): the holding and its purchases go, sales and dividends move to history
    (내 수익 keeps them; a set held over the day is still left out there, named: all or nothing per stock), a removal mark is kept. Then
    the pause ends, no line is left, and the totals are those of the portfolio without it."""
    got = run("""
      const ctx = ctxOf();
      const view = (deck) => { const de = R.evaluateDeck(deck, ctx); const m = T.deckMoney(deck, de, ctx);
        return { spl: de.spl ?? null, paused: !!de.weights.paused, ok: de.weights.ok, m: { ok: m.ok, value: m.value ?? null, cost: m.cost ?? null, spl: m.spl ?? null } }; };
      const q = (deck) => ({ pxOf: (t) => (ctx.byT.get(t) || {}).price || null, fx: 1300, absent: new Set(),
        spl: (set) => { const s = ctx.byT.get(set.t); return !!s && S.spHeld(S.setRecs(set), set.t, s, null); } });
      const deck = built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 6000, '2026-10-01')]);
      const after = ED.withRemoval({ v: 2, decks: [deck] }, 'b1', GA.t, '2026-10-30', 1).decks[0];
      // with a dividend recorded: it moves to history, and 내 수익 still leaves the stock out (its records held over the day)
      const withDiv = built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 6000, '2026-10-01')], [], { divs: [{ t: GA.t, date: '2026-10-15', won: 1000, ccy: 'KRW' }] });
      const afterDiv = ED.withRemoval({ v: 2, decks: [withDiv] }, 'b1', GA.t, '2026-10-30', 1).decks[0];
      const r = L.returnsOf(afterDiv, q(afterDiv));
      const imp = imported([{ t: DA.t, nk: DA.nk, qty: 1, avg: 90000 }, { t: GA.t, nk: GA.nk, qty: 10, avg: 6000 }]);
      const impAfter = ED.withRemoval({ v: 2, decks: [imp] }, 'i1', GA.t, '2026-10-30', 1).decks[0];
      const pv = (d) => { const v = P.pfRows(d, ctx); return { ok: v.ok, spl: v.spl ?? null, rows: v.rows.map((x) => [x.t, x.w]) }; };
      out = { before: view(deck), after: view(after), kept: { holdings: after.holdings.map((h) => h.t), purchases: after.purchases.map((p) => p.t),
          removed: (after.removed || []).map((x) => x.t), history: after.history || null, log: (after.changes || []).map((c) => c.kind + ':' + c.t) },
        hist: (afterDiv.history || []).map((e) => [e.t, e.purchases.length, e.divs.length]), ret: { spl: r.spl ?? null, divs: r.divs, n: r.n },
        imp: pv(imp), impAfter: pv(impAfter) };""")
    b, a = got["before"], got["after"]
    assert b["spl"] == ["099990"] and b["paused"] is True and b["m"]["spl"] == [{"t": "099990", "nk": "가나전자", "cls": "kr", "cost": 60000}]
    assert a == {"spl": None, "paused": False, "ok": True, "m": {"ok": True, "value": 100000, "cost": 90000, "spl": None}}, a   # 멈춤 끝 · 줄 없음
    assert a["m"]["value"] == b["m"]["value"]                                          # 합계는 그 종목이 없는 포트폴리오와 같아요
    k = got["kept"]
    assert k["holdings"] == ["099980"] and k["purchases"] == ["099980"] and k["removed"] == ["099990"] and k["history"] is None
    assert k["log"] == ["remove:099990"]                                                # 바뀐 기록에 '뺌'
    assert got["hist"] == [["099990", 1, 1]]                                            # 판 · 배당 기록이 있으면 history 로 옮겨요
    assert got["ret"] == {"spl": ["099990"], "divs": 0, "n": 1}                         # 내 수익: 그날을 넘겨 가진 기록이라 여전히 빼고 이름
    assert got["imp"]["ok"] is False and got["imp"]["spl"] == ["099990"]
    assert got["impAfter"] == {"ok": True, "spl": None, "rows": [["099980", 1.0]]}       # 넣은 포트폴리오도 비중 규칙이 다시 돌아요
    # the screens: the button on that row only (the missing row's own button, its approved label), the same removal
    pfs = open(os.path.join(ROOT, "src", "v2", "portfolio.jsx"), encoding="utf-8").read()
    pv = open(os.path.join(ROOT, "src", "v2", "pfview.jsx"), encoding="utf-8").read()
    assert 'const spOut = !gone && !!(x && x.spl) && paused;' in pfs and '{spOut && <RemoveButton onClick={() => onRemove(d.id, t, "spl")} />}' in pfs
    assert "{((r.absent && !late) || r.spl) && onRemove && (" in pv and pv.count("{C.missing.remove}") == 1


def test_every_screen_that_shows_a_total_places_the_new_line_beside_the_missing_one():
    """화면 코드: '오늘 데이터에 없는 종목' 줄이 있는 곳마다 새 줄도 (홈 카드 · 오늘 · 포트폴리오 두 종류 · 내 수익), 보유 줄마다 Jack 의 줄."""
    src = {f: open(os.path.join(ROOT, "src", "v2", f), encoding="utf-8").read()
           for f in ("home2.jsx", "today.jsx", "portfolio.jsx", "pfview.jsx", "returns.jsx", "company.jsx", "records.jsx")}
    for f in ("home2.jsx", "today.jsx", "portfolio.jsx", "pfview.jsx"):
        s = src[f]
        assert s.count("<MissingNote") == 1 and s.count("<SpNote") == 1, f
        assert s.index("<SpNote") > s.index("<MissingNote"), f                       # 빠진 종목 줄 바로 뒤
    assert "ret-missing" in src["returns.jsx"] and "ret-sp-no" in src["returns.jsx"]
    assert src["returns.jsx"].index("ret-sp-no") > src["returns.jsx"].index("ret-missing")
    for f in ("home2.jsx", "portfolio.jsx", "pfview.jsx", "company.jsx"):
        assert "<SpHeldNote" in src[f], f
    assert "sp={spSale}" in src["records.jsx"]


# ---- #213 review (2026-12-07): after 포트폴리오에서 빼기 or 종목 바꾸기's 빼기, 내 포트폴리오 · 코스피 and 내 수익 agree on whether the stock is in ----
# The removal (store.js withoutHolding) moves a stock's sales into the portfolio's history. 내 수익 (lots.js returnsOf) leaves a stock out
# whole when any set of its records held shares over the day (spheld.spStocks); 포트폴리오's comparison (track.withoutAbsent) left out only
# the held stocks (rules.js de.spl), so after the tap the history entry came back at the old number of shares, with no line. Now both read
# spheld.spSet + spStocks (track.spOut), and the line (SpNote) names every stock the comparison leaves out while it shows (tracking.spLine).
# 코스피: 09-30 100 · 10-09 102 · 10-24 105 · 10-30 108 (+8.0% from before 10-01 to the price date).
VS = r"""
const ctx = ctxOf();
const IDX = { asOf: '2026-10-30', rows: [['2026-09-30', 100], ['2026-10-09', 102], ['2026-10-24', 105], ['2026-10-30', 108]] };
const load = { status: 'ok', macro: { idxHist: { KOSPI: IDX } }, data: { pxDate: '2026-10-30' } };
const r4 = (x) => (x == null ? null : Math.round(x * 1e4) / 1e4);
const grab = (html, id) => { const m = html.match(new RegExp('data-ui-v2="' + id + '"[^>]*>([^<]*)<')); return m ? ent(m[1]) : null; };
// the card as portfolio.jsx builds it: the daily check, deckMoney, spOut, deckVsKospi, spLine, DeckSummary and the one SpNote
const card = (deck, c = ctx) => { const de = R.evaluateDeck(deck, c); const m = T.deckMoney(deck, de, c); const spT = T.spOut(deck, c);
  const vs = m.ok ? T.deckVsKospi(deck, de, m, load, spT) : null; const spl = TR.spLine(deck, m, spT, vs);
  const html = m.ok ? renderToStaticMarkup(h(TR.DeckSummary, { deck, de, m, load, spT, vs })) : '';
  const note = html.match(/data-ui-v2="vs-note"[^>]*data-why="(\w+)"/);
  return { mine: vs && vs.mine != null ? r4(vs.mine) : null, kospi: vs && vs.ok ? r4(vs.ret) : null,
    boxes: [grab(html, 'vs-mine'), grab(html, 'vs-index')], note: note ? note[1] : null,
    // PR #214 (Jack 12-03, answer 10) adds indexSince flows and the vs-flow line: a record set left out never counts as a flow there
    flows: vs && vs.ok ? vs.flows ?? null : null, flowLine: /data-ui-v2="vs-flow"/.test(html),
    line: spl.length ? text(renderToStaticMarkup(h(TR.SpNote, { spl, deckId: deck.id }))) : null }; };
// 내 수익 as returns.jsx asks it (q.spl: spheld.spSet with the same ctx)
const mine = (deck, c = ctx) => { const r = L.returnsOf(deck, { pxOf: (t) => (c.byT.get(t) || {}).price || null, fx: 1300, absent: new Set(), spl: (set) => S.spSet(set, c) });
  return { spl: r.spl ?? null, n: r.n, held: r.held, sold: r.sold, cost: r.cost }; };
const tap = (deck, t = GA.t) => ED.withRemoval({ v: 2, decks: [deck] }, deck.id, t, '2026-10-30', 1).decks[0];
// the reviewer's portfolio: 다라화학 1주 9만원 · 가나전자 10주 6,000원 (10-01) · 가나전자 4주 5,000원에 판 기록 (saleDate)
const reviewer = (saleDate) => built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 6000, '2026-10-01')], [sell(GA.t, 4, 5000, saleDate)]);
const control = () => built([DA], [buy(DA.t, 1, 90000, '2026-10-01')]);      // the same portfolio without 가나전자 at all
"""
LINE_GA = "주식 수가 크게 바뀌었는데 공시로 확인하지 못한 종목 1개(가나전자)는 빼고 계산했어요."


def test_after_the_tap_with_a_sale_after_the_day_the_comparison_still_leaves_the_stock_out_and_says_so():
    """The reviewer's case (#213 fresh-eyes review): before the tap 내 포트폴리오 / 코스피 = +11.1% / +8.0% with 가나전자 left out. main's rule
    after the tap read the history entry: the sale of 4 (at the new count) against 10 bought at the old count, 40% of the position, so
    +5.3% / +7.4% here, no line, and 'sold' under the boxes, while 내 수익 still left it out. Now the numbers stay those of the portfolio without
    가나전자, Jack's line names it, and the note under the boxes speaks only of the records counted (no sale of them: no note)."""
    got = run(VS + """
      const before = reviewer('2026-10-25'), after = tap(reviewer('2026-10-25'));
      out = { before: card(before), after: card(after), control: card(control()), ret: mine(after), retBefore: mine(before),
        hist: (after.history || []).map((e) => [e.t, e.sales.length]), held: after.holdings.map((x) => x.t),
        logged: warns.filter((w) => w.includes('099990') && w.includes('left out of the KOSPI comparison whole')).length };""")
    c = got["control"]
    assert c["mine"] == 0.1111 and c["kospi"] == 0.08 and c["boxes"] == ["내 포트폴리오 +11.1%", "코스피 +8.0%"] and c["line"] is None, c
    assert c["flows"] == 0 and c["flowLine"] is False, c                                  # one date, no sale: no #214 line
    assert got["hist"] == [["099990", 1]] and got["held"] == ["099980"]                    # the tap moved the sale into history
    assert got["logged"] == 1                                                              # said once in the console too (never silent)
    for k in ("before", "after"):
        x = got[k]
        assert [x["mine"], x["kospi"], x["boxes"]] == [c["mine"], c["kospi"], c["boxes"]], (k, x)   # the portfolio without 가나전자
        assert x["note"] is None, (k, x)                       # the only sale is 가나전자's, not in the comparison: no 'sold' note
        assert x["line"] == LINE_GA, (k, x)                    # Jack's line names it, before and after the tap (name only: sold after the day)
        assert x["flows"] == 0 and x["flowLine"] is False, (k, x)   # #214: its sale is no flow (main's rule read 1 after the tap: the line)
    assert got["retBefore"]["spl"] == ["099990"] and got["ret"] == {"spl": ["099990"], "n": 1, "held": 10000, "sold": 0, "cost": 90000}   # 내 수익 agrees


def test_after_the_tap_with_a_sale_before_the_day_the_stock_still_leaves_both_screens_whole():
    """A sale on 10-10 (before the day) is at the old count, so main's numbers after the tap were sums of right parts, but 내 수익 left the
    stock out (all or nothing per stock: 6 shares were still held over the day) while 포트폴리오 counted it (+5.3% / +6.7% here). Now both
    leave it out and the line says so."""
    got = run(VS + """
      const after = tap(reviewer('2026-10-10'));
      out = { after: card(after), control: card(control()), ret: mine(after), set: S.spSet(L.recordSets(after).find((s) => s.history), ctx) };""")
    a, c = got["after"], got["control"]
    assert got["set"] is True                                                             # 10 − 4 = 6 shares held over 10-20
    assert [a["mine"], a["kospi"], a["boxes"]] == [c["mine"], c["kospi"], c["boxes"]] and a["note"] is None and a["line"] == LINE_GA, a
    assert got["ret"]["spl"] == ["099990"] and got["ret"]["sold"] == 0 and got["ret"]["n"] == 1


def test_the_edit_screens_take_out_reads_the_same_rule():
    """종목 바꾸기's 빼기 (edit.js applyEdit -> takeOut -> store.withoutHolding, with its reason) leaves the same history entry: the same rule
    leaves it out of the comparison, names it, and 내 수익 agrees."""
    got = run(VS + """
      const ld = { status: 'ok', data: { fx: 1300, pxDate: '2026-10-30' }, byT: ctx.byT, coByT: ctx.coByT };
      const draft = { ...ED.emptyDraft(), removed: [{ t: GA.t, reason: 'other' }], over: { [DA.t]: 100 } };
      const r = ED.applyEdit({ v: 2, decks: [reviewer('2026-10-25')] }, 'b1', draft, { load: ld, today: '2026-10-30', ts: 1 });
      const after = r.data.decks[0];
      out = { ok: r.ok, hist: (after.history || []).map((e) => [e.t, e.reason, e.sales.length]), after: card(after), control: card(control()), ret: mine(after) };""")
    a, c = got["after"], got["control"]
    assert got["ok"] is True and got["hist"] == [["099990", "other", 1]]
    assert [a["mine"], a["kospi"], a["boxes"]] == [c["mine"], c["kospi"], c["boxes"]] and a["note"] is None and a["line"] == LINE_GA, a
    assert got["ret"]["spl"] == ["099990"] and got["ret"]["sold"] == 0


def test_a_history_entry_not_held_over_the_day_still_counts_as_before():
    """Only stocks with a record set held over the day leave. 가나전자 bought and sold out before the day, then taken out: its history entry
    is right and counts exactly as before (track.indexSince on the records as main read them), sale note included; 하나소재 (marked too, 4
    of 10 sold after the day, taken out) leaves whole, alone in the line. With no marked stock the deck comes back untouched."""
    got = run(VS + """
      const HA = kr('099960', '하나소재', 8000, { spNo: SP, ind: 'chem' });
      const c2 = ctxOf([...STOCKS, HA]);
      const gaOut = { t: GA.t, nk: GA.nk, cls: 'kr', out: '2026-10-12', purchases: [buy(GA.t, 10, 6000, '2026-10-01')], sales: [sell(GA.t, 10, 6500, '2026-10-10')], divs: [] };
      const haOut = { t: HA.t, nk: HA.nk, cls: 'kr', out: '2026-10-26', purchases: [buy(HA.t, 10, 8000, '2026-10-01')], sales: [sell(HA.t, 4, 7000, '2026-10-25')], divs: [] };
      const both = { ...control(), sales: [], history: [gaOut, haOut] };
      const gaOnly = { ...control(), sales: [], history: [gaOut] };
      // as main read it: no stock left out (de.spl empty), every history entry in
      const plain = (deck) => { const de = R.evaluateDeck(deck, c2); const m = T.deckMoney(deck, de, c2);
        const k = T.indexSince(T.withoutAbsent(deck, de), IDX, '2026-10-30', (t) => (m.per[t] ? m.per[t].value : null)); return [r4(k.mine), r4(k.ret)]; };
      const de = R.evaluateDeck(control(), c2);
      out = { both: card(both, c2), gaOnly: card(gaOnly, c2), plainGa: plain(gaOnly), spT: [...T.spOut(both, c2)], ret: mine(both, c2),
        same: [T.withoutAbsent(control(), de, new Set()) === null, T.spOut(gaOnly, c2).size],
        untouched: (() => { const d = control(); return T.withoutAbsent(d, de, T.spOut(d, c2)) === d && T.withoutAbsent(d, de) === d; })() };""")
    b, g = got["both"], got["gaOnly"]
    assert got["spT"] == ["099960"] and got["same"] == [False, 0] and got["untouched"] is True
    assert [g["mine"], g["kospi"]] == got["plainGa"] and g["line"] is None and g["note"] == "sold"   # 가나전자: as before
    assert [b["mine"], b["kospi"], b["boxes"], b["note"]] == [g["mine"], g["kospi"], g["boxes"], "sold"], (b, g)   # 하나소재 leaves whole
    assert g["mine"] != 0.1111                                                             # 가나전자's sale really counts (+5,000원)
    # #214's line: 가나전자's sale (kept) is one flow and shows it; 하나소재's (left out whole) is none, so both portfolios count 1, not 2
    assert [g["flows"], g["flowLine"], b["flows"], b["flowLine"]] == [1, True, 1, True], (b, g)
    assert b["line"] == "주식 수가 크게 바뀌었는데 공시로 확인하지 못한 종목 1개(하나소재)는 빼고 계산했어요."
    assert got["ret"]["spl"] == ["099960"] and got["ret"]["sold"] == 10 * (6500 - 6000)   # 내 수익: 가나전자 counted, 하나소재 left out


def test_the_line_names_them_once_and_only_while_the_comparison_shows():
    """tracking.spLine: the held ones deckMoney names (m.spl, with their amount) first, then the others the comparison leaves out, name only,
    in one line; when the comparison does not show (no 코스피 rows today) only the held ones, as before. portfolio.jsx draws that one line."""
    got = run(VS + """
      // 가나전자 held over the day (its sale before it: 6 shares left, 36,000원, shown as 4만원) and 하나소재 taken out after a sale after the day
      const HA = kr('099960', '하나소재', 8000, { spNo: SP, ind: 'chem' });
      const c2 = ctxOf([...STOCKS, HA]);
      const haOut = { t: HA.t, nk: HA.nk, cls: 'kr', out: '2026-10-26', purchases: [buy(HA.t, 10, 8000, '2026-10-01')], sales: [sell(HA.t, 4, 7000, '2026-10-25')], divs: [] };
      const deck = { ...reviewer('2026-10-10'), history: [haOut] };
      const de = R.evaluateDeck(deck, c2), m = T.deckMoney(deck, de, c2), spT = T.spOut(deck, c2);
      const noIdx = T.deckVsKospi(deck, de, m, { macro: {}, data: { pxDate: '2026-10-30' } }, spT);
      out = { card: card(deck, c2), noIdx: [noIdx.ok, noIdx.why], quiet: TR.spLine(deck, m, spT, noIdx).map((a) => a.t), none: TR.spLine(deck, m, null, null) === (m.spl || []) };""")
    assert got["card"]["line"] == "주식 수가 크게 바뀌었는데 공시로 확인하지 못한 종목 2개(가나전자 4만원, 하나소재)는 빼고 계산했어요.", got["card"]
    assert got["card"]["boxes"] == ["내 포트폴리오 +11.1%", "코스피 +8.0%"] and got["card"]["note"] is None
    assert got["noIdx"] == [False, "noIndex"] and got["quiet"] == ["099990"] and got["none"] is True
    pfs = open(os.path.join(ROOT, "src", "v2", "portfolio.jsx"), encoding="utf-8").read()
    assert "const spl = spLine(d, m, spT, vs);" in pfs and "{spl.length > 0 && <SpNote spl={spl} deckId={d.id} />}" in pfs
    assert "<DeckSummary deck={d} de={de} m={m} load={load} spT={spT} vs={vs} />" in pfs
    ret = open(os.path.join(ROOT, "src", "v2", "returns.jsx"), encoding="utf-8").read()
    assert "const spl = (set) => spSet(set, ctx);" in ret                                 # 내 수익 asks the same spSet
