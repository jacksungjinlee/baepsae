# -*- coding: utf-8 -*-
"""뱁새 2.0 내 덱 · 오늘 · 왜 움직였나 계산 (src/v2/track.js, v18.3 Part E) — Node 로 직접 돌려봐요.

추가로 넣을 돈: 규칙 깨짐 · 확인 필요 · 지켜봐요 · 목표 1.25배 초과(그만 살 차례 · 줄일 차례)는 건너뛰고, 가장 덜 담긴 종목부터,
한국·미국 모두 1주 단위, 남는 돈은 정확히 · 사지 않은 계획 종목(0주)에는 넣지 않아요 · 멈춘·실패한 데이터로는 계산하지 않아요 ·
계획대로 산 덱은 첫날 비중 표시도 건너뛰는 종목도 없어요.
코스피 비교: 같은 날짜(산 날 직전 종가 → 오늘 종가 = pxDate), 여러 날 샀으면 넣은 돈으로 가중 · 날짜가 안 맞으면 숫자 없음.
원금: 미국 매수는 기록한 환율로만 (없으면 원금·수익률 없음). 같은 업종 점 띠: 진짜 업종 · 같은 시장 · 5종목 이상, other·etc 는 절대 아님.
"""
import json
import os
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node 가 없어요")
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp()
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            f.write(f"export * from {json.dumps(os.path.join(ROOT, 'src/v2/track.js'))};\n"
                    f"export * as R from {json.dumps(os.path.join(ROOT, 'src/v2/rules.js'))};\n"
                    f"export * as E from {json.dumps(os.path.join(ROOT, 'src/v2/engine.js'))};\n")
        exe = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
        r = subprocess.run([exe, entry, "--bundle", "--format=esm", "--platform=node", f"--outfile={tmp}/track.mjs",
                            "--log-level=warning"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        _B["p"] = tmp
    return _B["p"]


# TREND: the Korean dividend-trend switch (engine.js KR_DIV_TREND). A test that needs a dividend drop to fire passes
# trend=True (the switch on, behaviour as before). Every other test runs twice (the autouse fixture below): with the switch
# as coded (지금은 꺼짐) and with it on.
HELPERS = """
const ctxOf = (stocks, corps, fx = 1300) => ({ state: { ok: true }, byT: new Map(stocks.map((s) => [s.t, s])),
  coByT: new Map((corps || []).map((c) => [c.t, c])), fx, pxDate: '2026-10-30', ...(TREND === undefined ? {} : { krDivTrend: TREND }) });
// A deck as 샀어요 stores it: rule books from engine.ruleBook, purchases at the given price (US with the plan's fx).
const mkDeck = (rows, fx = 1300) => ({ id: 'd1', name: 'deck', createdAt: '2026-10-01',
  holdings: rows.map((r) => ({ t: r.s.t, nk: r.s.nk, cls: r.s.cls, kind: 'core', target: r.target, plannedQty: r.qty,
    rules: T.E.ruleBook(r.s, r.co || null, r.points || {}, r.target) })),
  purchases: rows.filter((r) => r.qty > 0).map((r) => ({ t: r.s.t, date: r.date || '2026-10-01', qty: r.qty, price: r.price ?? r.s.price,
    ccy: r.s.cls === 'us' ? 'USD' : 'KRW', ...(r.s.cls === 'us' && r.fx !== null ? { fx: r.fx ?? fx } : {}) })) });
// A daily evaluation written by hand: only the fields addMoney reads (t, nk, qty, value, target, status, w; no band
// result, so the 1.25x edge is 1.25 x target).
const deOf = (rows) => { const total = rows.reduce((a, r) => a + r[1], 0); return { ok: true, weights: { ok: true }, unheld: [],
  holdings: rows.map(([t, value, px, target, status]) => ({ t, nk: 'N' + t, qty: value / px, value, target, status, w: value / total, rules: [] })) }; };
"""


_STATE = {"on": False}


@pytest.fixture(autouse=True, params=["coded", "on"], ids=["switch-as-coded", "switch-on"])
def trend_state(request):
    _STATE["on"] = request.param == "on"
    yield request.param
    _STATE["on"] = False


def run(body, trend=None, **data):
    decl = "".join(f"const {k} = {json.dumps(v, ensure_ascii=False)};\n" for k, v in data.items())
    if trend is None and _STATE["on"]:
        trend = True
    decl += f"const TREND = {'undefined' if trend is None else json.dumps(trend)};\n"
    code = "import * as T from './track.mjs';\n" + HELPERS + decl + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=bundle_dir(), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def kr(t, **kw):
    s = {"t": t, "nk": "K" + t, "cls": "kr", "price": 10000.0, "roe": 10.0, "debt": 80.0, "dps": 500.0, "dps3": [500.0, 450.0, 400.0],
         "fy": 2025, "d1": 0.5, "ind": "machine", "indName": "기계", "vol": 30.0, "beta": 1.0, "val20": 1000.0, "etf": False}
    s.update(kw)
    return {k: v for k, v in s.items() if v is not None}


def us(t, **kw):
    s = {"t": t, "nk": "U" + t, "cls": "us", "price": 100.0, "roe": 20.0, "debt": 60.0, "d1": 0.2, "ind": "soft", "indName": "소프트웨어",
         "vol": 25.0, "beta": 1.0, "val": 1000.0, "etf": False, "cap": 50.0}
    s.update(kw)
    return {k: v for k, v in s.items() if v is not None}


# ── 추가로 넣을 돈 ──
def test_add_money_skips_broken_check_watch_and_anything_above_125x_target():
    got = run("""
const de = deOf([['A', 1e6, 1e4, 0.125, 'broken'], ['B', 1e6, 1e4, 0.125, 'check'], ['C', 1e6, 1e4, 0.125, 'watch'],
                 ['D', 1.6e6, 1e4, 0.125, 'high'], ['E', 1.8e6, 1e4, 0.125, 'trim'],
                 ['F', 0.4e6, 1e4, 0.125, 'low'], ['G', 1e6, 1e4, 0.125, 'none'], ['H', 1.2e6, 1e4, 0.125, 'none']]);
const r = T.addMoney(de, 5e6);
out = { eligible: r.eligible, skipped: r.skipped, bought: r.buys.map((b) => b.t) };""")
    assert got["eligible"] == ["F", "G", "H"], got
    assert {s["t"]: s["why"] for s in got["skipped"]} == {"A": "broken", "B": "check", "C": "watch", "D": "high", "E": "trim"}
    assert set(got["bought"]) <= {"F", "G", "H"} and "F" in got["bought"], got


def test_add_money_fills_the_most_underweight_first_in_whole_shares_and_shows_the_money_left():
    # 600만원 덱, 목표 30% · 40% · 30%: A 100만(목표의 0.56배, 가장 덜 담김) · B 300만(정확히 1.25배: 아직 살 수 있음) · C 200만.
    # 50만원 → A 만 7주(1주 7만원) · 1만원 남음
    got = run("""
const de = deOf([['A', 1e6, 7e4, 0.3, 'low'], ['B', 3e6, 5e4, 0.4, 'none'], ['C', 2e6, 3e4, 0.3, 'none']]);
const small = T.addMoney(de, 5e5);
const big = T.addMoney(de, 3e6);
const tiny = T.addMoney(de, 2e4);
const zero = T.addMoney(de, 0);
// 둘 다 목표보다 적을 때: A(목표의 0.73배)가 C(0.91배)보다 먼저. 30만원이면 A 4주(28만원)로 A가 C보다 덜 담긴 동안만 사고 2만원 남아요.
const two = T.addMoney(deOf([['A', 1e6, 7e4, 0.25, 'low'], ['B', 3e6, 5e4, 0.45, 'none'], ['C', 1.5e6, 3e4, 0.3, 'none']]), 3e5);
out = { small, big, tiny: [tiny.buys, tiny.left, tiny.eligible.length], zero: [zero.buys, zero.left],
        two: [two.buys.map((b) => [b.t, b.shares, b.cost]), two.left] };""")
    s = got["small"]
    assert s["eligible"] == ["A", "B", "C"], s                   # 목표의 정확히 1.25배는 아직 살 수 있어요
    assert [(b["t"], b["shares"], b["cost"]) for b in s["buys"]] == [("A", 7, 490000)], s
    assert s["spent"] == 490000 and s["left"] == 10000
    b = got["big"]
    assert b["buys"][0]["t"] == "A", b                          # 가장 덜 담긴 종목이 먼저
    assert all(isinstance(x["shares"], int) and x["shares"] > 0 for x in b["buys"])
    assert all(abs(x["cost"] - x["shares"] * {"A": 7e4, "B": 5e4, "C": 3e4}[x["t"]]) < 1e-6 for x in b["buys"])   # 1주 단위
    assert b["spent"] <= 3e6 and b["spent"] + b["left"] == 3e6
    costs = {x["t"]: x["cost"] for x in b["buys"]}
    T = 6e6 + 3e6
    for t, v0, tg in (("A", 1e6, 0.3), ("B", 3e6, 0.4), ("C", 2e6, 0.3)):
        assert v0 + costs.get(t, 0) <= 1.25 * tg * T + 1e-6, (t, costs)
    assert costs["A"] == max(costs.values()), costs
    assert got["tiny"] == [[], 20000, 3]                         # 1주도 못 사면 아무것도 사지 않고 그대로 남아요
    assert got["zero"] == [[], 0]
    assert got["two"] == [[["A", 4, 280000]], 20000], got["two"]


def test_add_money_never_takes_a_stock_above_125x_target_even_when_one_share_is_big():
    # A: 1주 100만원, 지금 1주 · 목표 4.5%. B 2,900만원 · 목표 95.5%. 400만원을 넣으면 덱 3,400만원 · A 목표 153만원:
    # 53만원이 모자라(반 주 넘게) 보통이면 1주를 더 사지만, 그러면 200만원 = 목표의 1.31배라 사지 않아요. B 는 목표까지 사요.
    got = run("""
const de = deOf([['A', 1e6, 1e6, 0.045, 'low'], ['B', 29e6, 1e4, 0.955, 'none']]);
const r = T.addMoney(de, 4e6);
out = { buys: r.buys.map((b) => [b.t, b.shares]), eligible: r.eligible, left: r.left, spent: r.spent };""")
    assert got["eligible"] == ["A", "B"], got
    assert [t for t, _ in got["buys"]] == ["B"], got
    assert got["spent"] + got["left"] == 4e6
    # 1주가 큰 두 종목(300만원씩, 목표 50%씩)에 500만원: A 1주를 사면 600 : 300 = 67%. B 는 남은 200만원으로 1주도 못 사니
    # 그대로 끝나요 → A 도 사지 않아요 (경계는 그때그때의 덱 값으로 재요)
    chunky = run("""
const r = T.addMoney(deOf([['A', 3e6, 3e6, 0.5, 'none'], ['B', 3e6, 3e6, 0.5, 'none']]), 5e6);
out = { buys: r.buys.map((b) => [b.t, b.shares]), left: r.left, msg: T.addMessage(r, 5e6) };""")
    assert chunky == {"buys": [], "left": 5e6, "msg": "noneEligible"}, chunky


def test_a_balanced_deck_takes_all_the_new_money_in_proportion():
    # 건너뛰는 종목이 없으면 넣은 돈이 모두 들어가요(1주 단위로 남는 돈만 빼고). 목표만큼 담긴 덱도 그대로 커져요.
    got = run("""
const de = deOf([['A', 2e6, 1e4, 1 / 3, 'none'], ['B', 2e6, 1e4, 1 / 3, 'none'], ['C', 2e6, 1e4, 1 / 3, 'none']]);
const r = T.addMoney(de, 6e6);
out = { buys: r.buys.map((b) => [b.t, b.shares]), left: r.left };""")
    assert sorted(got["buys"]) == [["A", 200], ["B", 200], ["C", 200]] and got["left"] == 0, got


def test_buying_what_add_money_suggests_never_makes_a_new_high_or_trim_status():
    # 제안대로 산 뒤 Part C 의 evaluateDeck 를 다시 돌려요. 건너뛴 종목이 있고 넣는 돈이 덱보다 커도 새 '그만 살 차례'·'줄일 차례'는 없어요.
    # (예전 계산은 남는 돈까지 덱에 들어간다고 보고 사서, 산 종목이 목표의 1.33배 · 1.83배가 됐어요.)
    drop_buy = kr("000100", fy=2024, dps=500.0, dps3=[500.0, 450.0, 400.0])
    drop_now = kr("000100", fy=2025, dps=400.0, dps3=[400.0, 500.0, 450.0])           # 배당 감소 → 확인 필요 (추세 스위치 켜짐)
    debt_buy = kr("000400", fy=2024, debt=80.0)
    debt_now = kr("000400", fy=2025, debt=150.0)                                      # 부채비율 기준(100%) 넘음 → 지켜봐요
    got = run("""
const cases = {
  check: { rows: [{ s: DB, target: 1 / 3, qty: 50 }, { s: B, target: 1 / 3, qty: 20 }, { s: C, target: 1 / 3, qty: 29 }], now: [DN, B, C], amount: 3e6 },
  watch: { rows: [{ s: WB, target: 0.5, qty: 50, points: { stable: 3 } }, { s: B, target: 0.5, qty: 30 }], now: [WN, B], amount: 1e7 },
  big: { rows: [{ s: B, target: 0.5, qty: 10 }, { s: C, target: 0.3, qty: 20 }, { s: D, target: 0.2, qty: 3 }], now: [B, C, D], amount: 5e6 },
};
const res = {};
for (const [k, c] of Object.entries(cases)) {
  const d = mkDeck(c.rows);
  const ctx = ctxOf(c.now, []);
  const before = T.R.evaluateDeck(d, ctx);
  const r = T.addMoney(before, c.amount);
  const by = new Map(c.now.map((s) => [s.t, s]));
  const d2 = { ...d, purchases: [...d.purchases, ...r.buys.map((b) => ({ t: b.t, date: '2026-10-30', qty: b.shares, price: by.get(b.t).price, ccy: 'KRW' }))] };
  const after = T.R.evaluateDeck(d2, ctx);
  res[k] = { before: before.holdings.map((x) => [x.t, x.status]), after: after.holdings.map((x) => [x.t, x.status, Math.round(x.w * 1000) / 1000]),
    buys: r.buys.map((b) => [b.t, b.shares]), skipped: r.skipped.map((x) => x.t + ':' + x.why), left: r.left, spent: r.spent };
}
out = res;""", trend=True, DB=drop_buy, DN=drop_now, WB=debt_buy, WN=debt_now, B=kr("000200"), C=kr("000300"), D=kr("000500", price=50000.0))
    for k, g in got.items():
        before = dict((t, s) for t, s in g["before"])
        assert g["buys"], (k, g)                                               # 실제로 사는 경우예요
        for t, st, w in g["after"]:
            assert st not in ("high", "trim") or before[t] in ("high", "trim"), (k, t, st, w, g)
        assert g["spent"] + g["left"] == {"check": 3e6, "watch": 1e7, "big": 5e6}[k]
    assert got["check"]["skipped"] == ["000100:check"] and got["check"]["left"] > 2e6, got["check"]   # 남는 돈이 덱에 들어가지 않아요
    assert got["watch"]["skipped"] == ["000400:watch"] and got["watch"]["buys"] == [["000200", 20]], got["watch"]   # 목표(50%)까지만 (50 : 50)
    assert got["check"]["buys"] == [["000200", 30], ["000300", 21]] and got["check"]["left"] == 3e6 - 510000, got["check"]   # 50 : 50 : 50


def test_add_money_edge_exactly_125x_is_still_bought_just_above_is_skipped():
    # Part C 의 판정(evaluateDeck)으로: 두 종목 목표 50%, 첫 종목 비중이 목표의 정확히 1.25배 · 그보다 조금 위
    got = run("""
const res = {};
for (const [k, w] of Object.entries(CASES)) {
  const a = { ...A, price: w * 1000 }, b = { ...B, price: (1 - w) * 1000 };
  // bought at the same price (as-bought weights 50% · 50%: no gap), then today's prices moved
  const d = mkDeck([{ s: a, target: 0.5, qty: 10000, price: 500 }, { s: b, target: 0.5, qty: 10000, price: 500 }]);
  const de = T.R.evaluateDeck(d, ctxOf([a, b], []));
  const r = T.addMoney(de, 1e9);
  res[k] = { st: de.holdings.map((x) => x.status), eligible: r.eligible, skipped: r.skipped.map((s) => s.t + ':' + s.why),
    edge: Math.round(de.holdings[0].rules.find((x) => x.id === 'band').bands[1] * 1e9) / 1e9 };
}
out = res;""", CASES={"1.25": 0.625, "above": 0.64}, A=kr("000100"), B=kr("000200"))
    assert got["1.25"]["st"][0] == "none" and "000100" in got["1.25"]["eligible"], got
    assert got["above"]["st"][0] == "high" and got["above"]["skipped"] == ["000100:high"], got
    assert got["above"]["edge"] == 0.625 and got["1.25"]["edge"] == 0.625, got          # Part C 의 경계 그대로


def test_add_money_us_shares_are_whole_and_priced_in_won():
    got = run("""
const d = mkDeck([{ s: K, target: 0.5, qty: 30 }, { s: U, target: 0.5, qty: 1 }]);
const de = T.R.evaluateDeck(d, ctxOf([K, U], [], 1300));
const r = T.addMoney(de, 1e6);
out = r.buys.map((b) => [b.t, b.shares, b.cost]);""", K=kr("000100", price=10000.0), U=us("AAPL", price=100.0))
    by = {t: (sh, c) for t, sh, c in got}
    assert "AAPL" in by and by["AAPL"][1] == by["AAPL"][0] * 130000 and isinstance(by["AAPL"][0], int), got


def test_add_money_never_runs_on_stale_failed_or_unpriced_data_and_skips_unbought_planned_stocks():
    got = run("""
const d = mkDeck([{ s: A, target: 0.4, qty: 10 }, { s: B, target: 0.4, qty: 10 }, { s: C, target: 0.2, qty: 0 }]);
const fresh = T.R.evaluateDeck(d, ctxOf([A, B, C], []));
const stale = T.R.evaluateDeck(d, { ...ctxOf([A, B, C], []), state: { ok: false, why: 'stale', days: 6 } });
const noPrice = T.R.evaluateDeck(d, ctxOf([A, { ...B, price: null }, C], []));
const r = T.addMoney(fresh, 1e6);
out = { stale: T.addMoney(stale, 1e6), fail: T.addMoney({ ok: false, why: 'fail' }, 1e6), noPrice: T.addMoney(noPrice, 1e6),
        unheld: r.unheld, eligible: r.eligible, bought: r.buys.map((b) => b.t) };""", A=kr("000100"), B=kr("000200"), C=kr("000300"))
    assert got["stale"] == {"ok": False} and got["fail"] == {"ok": False} and got["noPrice"] == {"ok": False}
    assert got["unheld"] == ["000300"] and "000300" not in got["eligible"] and "000300" not in got["bought"], got


def test_a_deck_bought_exactly_as_planned_has_no_band_flags_and_no_skips_on_day_one():
    # 매수 계획 그대로(engine.size → planShares, 남는 돈 · 1주도 못 산 계획 종목 포함)로 샀어요 → 같은 날 데이터로 점검
    stocks = [kr(f"0001{i}0", nk=f"S{i}", ind=f"g{i}", indName=f"g{i}", price=p) for i, p in enumerate([73000.0, 21450.0, 158000.0, 9870.0])]
    stocks.append(kr("000500", nk="BIG", ind="g5", indName="g5", price=25_000_000.0))     # 1주가 예산보다 비싸요 → 0주
    got = run("""
const st = { ...T.E.defaultSettings(), mix: 'kr', count: 5, maxPct: 25, method: 'even' };
const amount = 1e7;
const sz = T.E.size({ picks: STOCKS.map((s, i) => ({ t: s.t, s, total: 80 - i })), cushion: [], settings: st, amountWon: amount });
const plan = T.E.planShares(sz.items, amount, 1300);
const d = { id: 'd1', name: 'deck', createdAt: '2026-10-30',
  holdings: plan.rows.map((x) => ({ t: x.t, nk: x.s.nk, cls: x.s.cls, kind: x.kind, target: x.targetW, plannedQty: x.shares,
    rules: T.E.ruleBook(x.s, null, st.points, x.targetW) })),
  purchases: plan.rows.filter((x) => x.shares > 0).map((x) => ({ t: x.t, date: '2026-10-30', qty: x.shares, price: x.s.price, ccy: 'KRW' })) };
const de = T.R.evaluateDeck(d, ctxOf(STOCKS, []));
const r = T.addMoney(de, 3e6);
out = { ok: sz.ok, left: plan.left, zero: plan.rows.filter((x) => !x.shares).map((x) => x.t), st: de.holdings.map((x) => [x.t, x.status]),
  unheld: de.unheld, skipped: r.skipped, eligible: r.eligible };""", STOCKS=stocks)
    assert got["ok"] and got["zero"] == ["000500"] and got["left"] > 0, got
    assert got["unheld"] == ["000500"], got                              # 0주 계획 종목은 점검하지 않아요
    assert all(s == "none" for _, s in got["st"]), got["st"]              # 첫날 비중 표시 없음
    assert got["skipped"] == [] and len(got["eligible"]) == 4, got        # 추가로 넣을 돈이 건너뛰는 종목 없음


# ── 원금 · 코스피 비교 ──
IDX = {"asOf": "2026-10-30", "rows": [["2026-09-29", 100.0], ["2026-09-30", 110.0], ["2026-10-01", 120.0], ["2026-10-02", 121.0],
                                      ["2026-10-30", 132.0]]}


def test_kospi_comparison_uses_the_same_dates_and_weights_purchases_by_the_money_put_in():
    got = run("""
const deck = (ps) => ({ purchases: ps.map(([date, qty, price, ccy, fx]) => ({ t: 'X', date, qty, price, ccy: ccy || 'KRW', ...(fx ? { fx } : {}) })) });
out = {
  one: T.indexSince(deck([['2026-10-01', 1, 1e6]]), IDX, '2026-10-30'),
  sameDay: T.indexSince(deck([['2026-10-31', 1, 1e6]]), IDX, '2026-10-30'),
  two: T.indexSince(deck([['2026-10-01', 1, 1e6], ['2026-10-02', 3, 1e6]]), IDX, '2026-10-30'),
  usFx: T.indexSince(deck([['2026-10-01', 1, 1e6], ['2026-10-02', 1, 1000, 'USD', 3000]]), IDX, '2026-10-30'),
  usNoFx: T.indexSince(deck([['2026-10-01', 1, 1e6], ['2026-10-02', 1, 1000, 'USD']]), IDX, '2026-10-30'),
  endDiffers: T.indexSince(deck([['2026-10-01', 1, 1e6]]), IDX, '2026-10-31'),
  asOfDiffers: T.indexSince(deck([['2026-10-01', 1, 1e6]]), { ...IDX, asOf: '2026-10-29' }, '2026-10-30'),
  beforeHistory: T.indexSince(deck([['2026-09-29', 1, 1e6]]), IDX, '2026-10-30'),
  unsorted: T.indexSince(deck([['2026-10-01', 1, 1e6]]), { asOf: '2026-10-30', rows: [IDX.rows[1], IDX.rows[0], IDX.rows[4]] }, '2026-10-30'),
  missing: T.indexSince(deck([['2026-10-01', 1, 1e6]]), null, '2026-10-30'),
};""", IDX=IDX)
    # 10월 1일 산 덱: 9월 30일 종가(110) → 10월 30일 종가(132) = +20%
    assert got["one"]["ok"] and abs(got["one"]["ret"] - 0.2) < 1e-12 and got["one"]["start"] == "2026-10-01" and got["one"]["end"] == "2026-10-30"
    assert got["sameDay"]["ok"] and abs(got["sameDay"]["ret"]) < 1e-12        # 오늘 종가로 오늘 산 덱: 0%
    # 100만원은 10월 1일(110 → 132), 300만원은 10월 2일(120 → 132): (100×1.2 + 300×1.1) / 400 − 1 = 12.5%
    assert abs(got["two"]["ret"] - 0.125) < 1e-12, got["two"]
    assert abs(got["usFx"]["ret"] - (1e6 * 1.2 + 3e6 * 1.1) / 4e6 + 1) < 1e-12   # 미국 매수는 기록한 환율의 원화로 가중
    for k in ("usNoFx", "endDiffers", "asOfDiffers", "beforeHistory", "unsorted", "missing"):
        assert got[k]["ok"] is False, (k, got[k])


def test_money_put_in_value_and_return_and_us_purchases_without_a_rate():
    got = run("""
const d = mkDeck([{ s: A, target: 0.5, qty: 10, price: 8000 }, { s: U, target: 0.5, qty: 1, price: 90 }], 1250);
const de = T.R.evaluateDeck(d, ctxOf([A, U], [], 1300));
const noFx = mkDeck([{ s: A, target: 0.5, qty: 10, price: 8000 }, { s: U, target: 0.5, qty: 1, price: 90, fx: null }]);
const de2 = T.R.evaluateDeck(noFx, ctxOf([A, U], [], 1300));
const c = ctxOf([A, U], [], 1300);
const planFx = { ...noFx, planFx: 1250 };                      // Part C 의 덱 planFx (같은 순간에 저장한 같은 환율)
out = { m: T.deckMoney(d, de, c), noFx: T.deckMoney(noFx, de2, c), stale: T.deckMoney(d, { ok: false, why: 'stale' }, c),
        planFx: T.deckMoney(planFx, T.R.evaluateDeck(planFx, c), c),
        noPrice: T.deckMoney(d, de, ctxOf([A, { ...U, price: null }], [], 1300)) };""",
              A=kr("000100", price=10000.0), U=us("AAPL", price=100.0))
    m = got["m"]
    assert m["ok"] and m["value"] == 10 * 10000 + 130000 and m["cost"] == 80000 + 90 * 1250, m
    assert abs(m["ret"] - (230000 / 192500 - 1)) < 1e-12 and m["gain"] == 230000 - 192500 and m["start"] == "2026-10-01"
    assert abs(m["per"]["000100"]["ret"] - 0.25) < 1e-12 and abs(m["per"]["AAPL"]["ret"] - (130000 / 112500 - 1)) < 1e-12
    n = got["noFx"]                                            # 환율 없이 저장된 미국 매수: 오늘 환율로 바꾸지 않아요
    assert n["ok"] and n["cost"] is None and n["ret"] is None and n["noFx"] == ["AAPL"] and n["per"]["AAPL"]["cost"] is None
    assert got["stale"]["ok"] is False and got["noPrice"]["ok"] is False     # 값을 모르는 종목이 있으면 평가 금액도 없어요
    assert got["planFx"]["cost"] == got["m"]["cost"] and got["planFx"]["noFx"] == []   # 매수 환율이 없으면 덱의 planFx


def test_today_move_of_the_deck_needs_every_d1_and_no_us_stock():
    got = run("""
const mk = (rows) => ({ ok: true, weights: { ok: true }, holdings: rows.map(([value, d1, cls]) => ({ value, d1, cls: cls || 'kr' })) });
out = [T.deckDayChange(mk([[110, 10], [90, -10]])), T.deckDayChange(mk([[110, 10], [90, null]])), T.deckDayChange(mk([[110, 10], [90, -10, 'us']])),
       T.deckDayChange({ ok: false })];""")
    assert abs(got[0] - ((200 / (100 + 100)) - 1) * 100) < 1e-9
    assert got[1:] == [None, None, None]


# ── 같은 업종 점 띠 ──
def test_dot_strip_needs_a_real_group_with_five_members_in_the_same_market():
    base = [kr(f"0002{i}0", ind="semi", indName="반도체", d1=-1.0 - i) for i in range(5)]
    got = run("""
const me = S[0];
const g = (stocks, s = me) => T.peerGroup(s, stocks);
const four = S.slice(0, 4);
const usSame = [0, 1, 2].map((i) => ({ ...S[0], t: 'U' + i, cls: 'us', price: 10 }));
out = {
  five: g(S), four: g(four),
  fourPlusUs: g([...four, ...usSame]),
  pref: g([...four, { ...S[1], t: '000205' }]), etf: g([...four, { ...S[1], t: '000990', etf: true }]),
  noD1: g([...four, { ...S[4], d1: null }]),
  other: g(S.map((s) => ({ ...s, ind: 'other' })), { ...me, ind: 'other' }),
  etc: g(S.map((s) => ({ ...s, ind: 'etc' })), { ...me, ind: 'etc' }),
  none: g(S.map((s) => { const { ind, ...x } = s; return x; }), (() => { const { ind, ...x } = me; return x; })()),
  meNoD1: g(S, { ...me, d1: null }),
};""", S=base)
    assert got["five"]["ok"] and got["five"]["n"] == 5 and got["five"]["fell"] == 5, got["five"]
    for k in ("four", "fourPlusUs", "pref", "etf", "noD1", "other", "etc", "none", "meNoD1"):
        assert got[k]["ok"] is False, (k, got[k])


def test_the_group_fell_together_only_when_the_stock_and_80_percent_of_the_group_fell():
    got = run("""
const mk = (d1s) => d1s.map((d1, i) => ({ ...S0, t: '0003' + i + '0', d1 }));
const tog = (d1s) => { const s = mk(d1s); return T.peerGroup(s[0], s); };
out = { all: tog([-6, -3, -2, -1, -0.5]), four: tog([-6, -3, -2, -1, 0.4]), three: tog([-6, -3, -2, 1, 0.4]), up: tog([6, -3, -2, -1, -0.5]),
        avg: tog([-6, -3, -2, -1, -0.5]).avg, items: tog([-6, -3, -2, -1, -0.5]).items.length };""", S0=kr("000300", ind="semi"))
    assert got["all"]["together"] and got["four"]["together"], got          # 5개 중 4개(80%) 이상
    assert not got["three"]["together"] and not got["up"]["together"], got  # 60% · 이 종목은 올랐어요
    assert abs(got["avg"] - (-12.5 / 5)) < 1e-12 and got["items"] == 5


# Jack, 2026-11-02: 이/가 는 마지막 글자(받침 · 숫자 · 영문 글자 이름)로 고르고, 낱말로 읽는 이름은 예외 표로.
# 아래 표는 2026-11-02 의 실제 데이터(1,000종목 시험 실행 + 저장소 data.json)에서 영문·숫자로 끝나는 한국 종목 이름 전부예요.
PARTICLE_GA = ["3S", "APS", "BGF", "BYC", "CJ", "CJ CGV", "DB", "DGI", "DKME", "DMS", "DXVX", "DYP", "EDGC", "EG", "EMB", "F&F",
               "GRT", "GS", "GST", "HDC", "HDC현대EP", "HL D&I", "HLB", "HPSP", "HRS", "INVENI", "ISC", "JTC", "JYP Ent.", "KBG",
               "KCC", "KCTC", "KEC", "KT", "KT&G", "KTcs", "KTis", "KX", "LF", "LG", "LS", "MSDI", "NAVER", "NC", "NEW", "NHN KCP",
               "NICE", "NPC", "OCI", "PKC", "RFHIC", "SBS", "SFA", "SG", "SG&G", "SGC E&C", "SK", "SKAI", "SKC", "SM C&C", "STX",
               "SYTS", "TP", "YG PLUS", "YW", "iMBC", "나무AX", "나우IB", "넥센타이어1우B", "뉴엔AI", "대신증권2우B", "동국S&C",
               "두산2우B", "두산퓨얼셀2우B", "마음AI", "무림P&P", "무림SP", "미래에셋증권2우B", "백금T&A", "비큐AI", "삼성E&A", "삼성SDI",
               "삼성물산우B", "삼익THK", "서부T&D", "세이브존I&C", "셀바스AI", "시선AI", "신세계 I&C", "아모레퍼시픽홀딩스3우C",
               "아시아나IDT", "엔키AX", "예스24", "원익IPS", "원익QnC", "카페24", "파수AI", "포스코DX", "폴라리스AI", "한국경제TV",
               "한라IMS", "한전KPS", "한화3우B", "현대차2우B", "현대차3우B", "효성ITX"]
PARTICLE_I = ["CJ ENM", "DL", "DSR", "E1", "FSN", "GKL", "HMM", "KNN", "KODEX 200", "LS ELECTRIC", "M83", "NHN", "S-Oil", "SDN",
              "SIMPAC", "SJM", "SM Life Design", "SOOP", "THE E&M", "TYM", "WISCOM", "YTN"]


def test_subject_particle_follows_how_the_name_is_read():
    cases = {"SK": "ga", "LG": "ga", "KT&G": "ga", "삼성SDI": "ga", "HMM": "i", "NAVER": "ga", "삼성전자": "ga", "현대차": "ga",
             "마루식품": "i", "KB금융": "i", "SK하이닉스": "ga", "예스24": "ga", "M83": "i", "E1": "i", "XYZ 7": "i", "XYZ 9": "ga",
             "SOOP": "i", "SIMPAC": "i", "LS ELECTRIC": "i", "JYP Ent.": "ga", "S-Oil": "i", "Apple Inc.": "ga",
             "Microsoft Corporation": "i", "Acme Group": "i", "LG에너지솔루션": "i", "": "ga", "KT&G  ": "ga", "(The": "ga",
             "HMM.": "i", "ABC (L)": "i", "DSR -": "i", "엠씨넥스 ·": "ga", "SM C&C,": "ga"}   # 끝의 문장부호는 빼고 읽어요
    names = list(cases) + PARTICLE_GA + PARTICLE_I
    got = run("out = Object.fromEntries(NAMES.map((n) => [n, T.subjectParticle(n)]));", NAMES=names)
    for n, want in cases.items():
        assert got[n] == want, (n, got[n], want)
    assert [n for n in PARTICLE_GA if got[n] != "ga"] == [] and [n for n in PARTICLE_I if got[n] != "i"] == [], got
    assert len(PARTICLE_GA) + len(PARTICLE_I) == 128


def test_object_particle_for_the_one_check_line():
    # Jack, 2026-11-03: 확인한 항목이 하나면 "{check}을 / 를 확인했어요" — 받침이 있으면 을, 없으면 를 (이 / 가 와 같은 읽기)
    real = ["PBR", "부채비율", "매출", "영업이익", "변동성", "배당"]          # 지금 이 줄에 들어가는 이름은 모두 받침이 있어요
    other = {"주가": "reul", "ABC": "reul", "LG": "reul", "KT&G": "reul", "HMM": "eul", "배당수익률": "eul", "PER": "eul"}
    got = run("out = Object.fromEntries(NAMES.map((n) => [n, T.objectParticle(n)]));", NAMES=real + list(other))
    assert all(got[n] == "eul" for n in real), got
    assert all(got[n] == want for n, want in other.items()), got


def test_checks_run_line_uses_the_matched_particle_for_one_check():
    tmp = tempfile.mkdtemp()
    entry = os.path.join(tmp, "entry.js")
    with open(entry, "w", encoding="utf-8") as f:
        f.write(f"export {{ checksRunLine }} from {json.dumps(os.path.join(ROOT, 'src/v2/pick.jsx'))};\n")
    exe = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
    r = subprocess.run([exe, entry, "--bundle", "--format=esm", "--platform=node", "--loader:.jsx=jsx", "--jsx=automatic",
                        f"--outfile={tmp}/pick.mjs", "--log-level=warning"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    code = ("import { checksRunLine } from './pick.mjs';\n"
            "console.log(JSON.stringify([['매출'], ['주가'], ['PBR'], ['LG'], ['매출', '변동성'], ['PBR', '부채비율', '배당']].map(checksRunLine)));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=tmp, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == ["매출을 확인했어요. 주의할 점은 없어요.", "주가를 확인했어요. 주의할 점은 없어요.",
                                    "PBR을 확인했어요. 주의할 점은 없어요.", "LG를 확인했어요. 주의할 점은 없어요.",
                                    "매출 · 변동성 모두 확인했어요. 주의할 점은 없어요.",
                                    "PBR · 부채비율 · 배당 모두 확인했어요. 주의할 점은 없어요."]


# ── 리뷰 수정 (Part E): 금액 조언 · 넓어진 경계 · 지켜지고 있는 규칙 수 · 오늘의 개수 ──
def test_more_money_is_advised_only_when_one_share_costs_more_than_the_amount():
    got = run("""
const de = deOf([['A', 1e6, 7e4, 0.3, 'low'], ['B', 3e6, 5e4, 0.4, 'none'], ['C', 2e6, 3e4, 0.3, 'none']]);
const allSkipped = deOf([['A', 1e6, 7e4, 0.5, 'watch'], ['B', 1e6, 5e4, 0.5, 'check']]);
// 금액이 아니라 목표·경계가 막아요: A 1주(100만원)는 살 수 있는 돈이지만 B 를 건너뛰면 A 가 받을 몫이 반 주도 안 돼요
const edges = deOf([['A', 1e6, 1e6, 0.045, 'low'], ['B', 29e6, 1e4, 0.955, 'watch']]);
const m = (d, a) => T.addMessage(T.addMoney(d, a), a);
out = { cheap: m(de, 2e4), buys: m(de, 5e5), zero: m(de, 0), skipped: m(allSkipped, 1e7), edges: m(edges, 4e6) };""")
    assert got == {"cheap": "none", "buys": None, "zero": None, "skipped": "noneEligible", "edges": "noneEligible"}, got


def test_the_plain_band_caption_only_when_no_holding_uses_widened_edges():
    got = run("""
const band = (bands, refBands) => ({ id: 'band', kind: 'band', check: 'checked', result: 'ok', bands, refBands });
const h = (rules) => ({ t: 'X', status: 'none', rules });
out = {
  plain: T.plainEdges({ holdings: [h([band([0.375, 0.625, 0.7], [0.375, 0.625, 0.7])]), h([])] }),
  widened: T.plainEdges({ holdings: [h([band([0.375, 0.625, 0.7], [0.375, 0.625, 0.7])]), h([band([0.15, 0.31, 0.35], [0.15, 0.25, 0.28])])] }),
  missing: T.plainEdges({ holdings: [h([{ id: 'band', check: 'checked', result: 'missing', bands: [1, 2, 3] }])] }),
};""")
    assert got == {"plain": True, "widened": False, "missing": True}, got


def test_rules_kept_count_only_what_a_newer_report_or_todays_weight_checked():
    got = run("""
const div = (o) => ({ id: 'divCut', kind: 'sell', check: 'checked', result: 'ok', newer: true, ...o });
const debt = (o) => ({ id: 'debtCeiling', kind: 'keep', check: 'checked', result: 'ok', newer: true, ...o });
const roe = { id: 'roeFloor', kind: 'keep', check: 'checked', result: 'ok', newer: true };
const band = (o) => ({ id: 'band', kind: 'band', check: 'checked', result: 'ok', ...o });
const pend = { id: 'audit', kind: 'sell', check: 'pending', result: 'pending' };
const k = (rules, status = 'none', shown) => T.keptCount({ status, rules }, shown);
out = {
  newer: k([div(), debt(), band(), pend]),                                   // 2 newer + band = 3 (준비 중은 세지 않아요)
  purchaseReport: k([div({ newer: false }), debt({ newer: false }), band()]), // 산 때 보고서뿐: 비중만 1
  onlyOld: k([div({ newer: false })]),                                       // 새로 확인한 것이 없으면 0 (줄을 빼요)
  failing: k([div(), debt({ result: 'fail' }), band()]),
  bandOut: k([div(), band({ result: 'band' })], 'low'),
  watch: k([div(), band()], 'watch'),
  na: k([div(), debt({ result: 'na' }), band()]),                            // 금융회사 해당 없음은 세지 않아요
  hiddenRoe: k([div(), roe, band()]), shownRoe: k([div(), roe, band()], 'none', { roe: true }),
  bandResult: k([div(), band({ result: 'band' })]),                          // 비중이 벗어났으면 상태와 상관없이 0
};""")
    assert got == {"newer": 3, "purchaseReport": 1, "onlyOld": 0, "failing": 0, "bandOut": 0, "watch": 0, "na": 2,
                   "hiddenRoe": 2, "shownRoe": 3, "bandResult": 0}, got


def test_rules_kept_never_counts_a_korean_dividend_rule_the_trend_switch_left_unchecked():
    # '규칙 n개가 모두 지켜지고 있어요'는 배당이 줄지 않았다는 말도 돼요: 한국 배당 추세 스위치(engine.js KR_DIV_TREND)가 꺼져 있으면
    # 배당 삭감 규칙은 준비 중이라 세지 않아요 (이 변경 전에 저장한 덱도). 켜짐: 예전처럼 새 보고서로 확인한 배당 규칙을 세요.
    buy = kr("000100", fy=2024, dps=500.0, dps3=[500.0, 450.0, 400.0])
    now = kr("000100", fy=2025, dps=550.0, dps3=[550.0, 500.0, 450.0])               # 새 보고서: 배당은 늘었어요
    got = run("""
const ev = (trend) => {
  const d = mkDeck([{ s: BUY, target: 1, qty: 10 }]);
  const c = ctxOf([NOW], []); delete c.krDivTrend;                 // trend undefined: the code's switch
  const x = T.R.evaluateDeck(d, trend === undefined ? c : { ...c, krDivTrend: trend }).holdings[0];
  return { kept: T.keptCount(x), s: x.status, div: x.rules.find((r) => r.id === 'divCut').result };
};
out = { sw: T.E.KR_DIV_TREND, on: ev(true), off: ev(false), dflt: ev() };""", BUY=buy, NOW=now)
    assert got["on"] == {"kept": 2, "s": "none", "div": "ok"}, got                 # 배당(새 보고서) + 비중
    assert got["off"] == {"kept": 1, "s": "none", "div": "pending"}, got          # 비중만
    assert got["dflt"] == (got["on"] if got["sw"] else got["off"]), got


def test_today_counts_distinct_stocks_and_the_calm_eyebrow_needs_every_holding_clear():
    got = run("""
const d = (id, rows) => ({ id, holdings: rows.map(([t, status]) => ({ t, status })) });
const c = (decks) => { const r = T.todayCounts(decks); return { todo: r.todoTs.size, rest: r.rest, restCalm: r.restCalm, allNone: r.allNone }; };
out = {
  twoDecks: c([d('a', [['X', 'check'], ['Y', 'none']]), d('b', [['X', 'check'], ['Y', 'none'], ['Z', 'none']])]),
  mixed: c([d('a', [['X', 'broken'], ['Y', 'watch']])]),
  calm: c([d('a', [['X', 'none'], ['Y', 'none']]), d('b', [['X', 'none']])]),
  watch: c([d('a', [['X', 'none'], ['Y', 'watch']])]),
  low: c([d('a', [['X', 'none'], ['Y', 'low']])]),
  high: c([d('a', [['X', 'high']])]),
};""")
    assert got["twoDecks"] == {"todo": 1, "rest": 2, "restCalm": True, "allNone": False}, got   # 두 덱의 같은 종목은 하나
    assert got["mixed"] == {"todo": 1, "rest": 1, "restCalm": False, "allNone": False}, got
    assert got["calm"]["allNone"] is True and got["calm"]["todo"] == 0
    for k in ("watch", "low", "high"):
        assert got[k]["allNone"] is False, k                     # 지켜봐요 · 비중 벗어남이 있으면 '오늘은 할 일이 없어요' 아님


# ── v19.0c: a saved stock missing from today's data (Jack's design) ──
# Its row stays (확인 필요: each input it read is "missing", its price too); the other stocks keep their own checks; the
# other weight bands are "paused" (no status, no weight, no 추가로 넣을 돈) until it comes back or is removed; the totals
# (value · 원금 · return · today's move · the KOSPI comparison) leave it out and name it with its money put in. A stock
# that is in the data but has no price is the older case: every band is "missing" (test_v2_rules.py), unchanged.
def test_a_stock_missing_from_todays_data_keeps_its_row_and_pauses_the_other_bands():
    got = run("""
const d = mkDeck([{ s: A, target: 0.4, qty: 10 }, { s: B, target: 0.4, qty: 10 }, { s: G, target: 0.2, qty: 5 }]);
const de = T.R.evaluateDeck(d, ctxOf([A, B], []));
const full = T.R.evaluateDeck(d, ctxOf([A, B, G], []));
const h = (e, t) => e.holdings.find((x) => x.t === t);
const view = (x) => ({ s: x.status, w: x.w, target: x.target, value: x.value, absent: x.absent, band: x.rules.find((r) => r.id === 'band').result,
  codes: x.reasons.map((r) => r.code + ':' + (r.input || '')) });
out = { absent: de.absent, w: de.weights, n: de.holdings.length, g: view(h(de, G.t)), a: view(h(de, A.t)), b: view(h(de, B.t)),
  fullA: view(h(full, A.t)), fullAbsent: full.absent, fullW: full.weights.ok, add: T.addMoney(de, 1e6), day: T.deckDayChange(de),
  counts: de.counts, todo: de.todo };""", A=kr("000100"), B=kr("000200", d1=-1.0), G=kr("000300"))
    assert got["absent"] == ["000300"] and got["n"] == 3, got                     # 줄은 남아요 (지워지지 않아요)
    assert got["w"] == {"ok": False, "missing": ["000300"], "paused": True}, got["w"]
    g = got["g"]
    assert g["s"] == "check" and g["absent"] is True and g["band"] == "missing" and "missing:price" in g["codes"], g
    for k in ("a", "b"):                                                          # 다른 종목: 자기 규칙은 그대로, 비중은 멈춤
        x = got[k]
        assert x["s"] == "none" and x["band"] == "paused" and x["w"] is None and x["target"] is None and x["absent"] is False, (k, x)
        assert not x["codes"], (k, x)                                             # 비중 때문에 확인 필요가 되지 않아요
        assert x["value"] == 100000, (k, x)                                       # 값은 남아요 (합계에 써요)
    assert got["fullAbsent"] == [] and got["fullW"] is True and got["fullA"]["band"] == "ok" and got["fullA"]["w"] is not None, got
    assert got["add"] == {"ok": False}, got["add"]                               # 추가로 넣을 돈도 멈춰요
    assert got["counts"]["check"] == 1 and got["counts"]["none"] == 2 and got["todo"] == 1, got
    want = (200000 / (100000 / 1.005 + 100000 / 0.99) - 1) * 100                   # 오늘 움직임: 빠진 종목을 빼고
    assert got["day"] is not None and abs(got["day"] - want) < 1e-9, (got["day"], want)


def test_totals_leave_the_missing_stock_out_and_name_it_with_its_money_put_in():
    got = run("""
const d = mkDeck([{ s: A, target: 0.5, qty: 10, price: 9000 }, { s: G, target: 0.5, qty: 5 }]);
const noFx = { ...d, purchases: d.purchases.map((p) => (p.t === G.t ? { ...p, fx: undefined } : p)) };
const c = ctxOf([A], [], 1300);
const de = T.R.evaluateDeck(d, c);
const all = T.R.evaluateDeck(d, ctxOf([], [], 1300));
const noPrice = ctxOf([{ ...A, price: null }], [], 1300);
out = { m: T.deckMoney(d, de, c), none: T.deckMoney(d, all, ctxOf([], [], 1300)), noFx: T.deckMoney(noFx, T.R.evaluateDeck(noFx, c), c),
  priceGone: T.deckMoney(d, T.R.evaluateDeck(d, noPrice), noPrice), kept: T.withoutAbsent(d, de).purchases.map((p) => p.t),
  same: T.withoutAbsent(d, T.R.evaluateDeck(d, ctxOf([A, G], [], 1300))) === d, cost: T.heldCost(d, G.t) };""",
              A=kr("000100"), G=us("STRC", price=100.0))
    m = got["m"]
    assert m["ok"] is True and m["value"] == 100000 and m["cost"] == 90000 and abs(m["ret"] - (100000 / 90000 - 1)) < 1e-12, m
    assert list(m["per"]) == ["000100"], m["per"]                                 # 빠진 종목은 어느 합계에도 없어요
    assert m["absent"] == [{"t": "STRC", "nk": "USTRC", "cls": "us", "cost": 650000}], m["absent"]   # 5주 × $100 × 1,300원
    assert got["cost"] == 650000
    assert got["none"]["ok"] is False and got["none"]["why"] == "absent" and len(got["none"]["absent"]) == 2, got["none"]
    assert got["noFx"]["absent"][0]["cost"] is None and got["noFx"]["cost"] == 90000, got["noFx"]   # 원화 원금을 모르면 이름만
    # say-why 38 (Jack, 2026-12-13): the held stock without today's price is named for his line (track.js noPx)
    assert got["priceGone"] == {"ok": False, "why": "price", "noPx": ["K000100"], "absent": m["absent"]}, got["priceGone"]   # 가격이 없으면 합계 없음, 빠진 종목은 그래도 이름으로
    assert got["kept"] == ["000100"] and got["same"] is True, got                 # 코스피 비교도 같은 돈으로


def test_a_stock_without_a_price_still_needs_checking_while_another_is_missing_from_the_data():
    """빠진 종목 때문에 비중이 멈춰도, 오늘 데이터에 있는데 가격이 없는 종목은 예전처럼 확인 필요(가격 자료 없음)예요 (멈춤이 가리지 않아요).
    합계는 만들 수 없고(가격을 몰라서), 빠진 종목은 그래도 이름과 원금으로 남아요."""
    got = run("""
const d = mkDeck([{ s: A, target: 0.4, qty: 10 }, { s: B, target: 0.4, qty: 10 }, { s: G, target: 0.2, qty: 5 }]);
const c = ctxOf([A, { ...B, price: null }], []);
const de = T.R.evaluateDeck(d, c);
const h = (t) => de.holdings.find((x) => x.t === t);
const view = (x) => ({ s: x.status, band: x.rules.find((r) => r.id === 'band').result, codes: x.reasons.map((r) => r.code + ':' + (r.input || '')),
  miss: (x.reasons.find((r) => r.code === 'missing' && r.input === 'price') || {}).missingPrice });
out = { w: de.weights, a: view(h(A.t)), b: view(h(B.t)), g: view(h(G.t)), m: T.deckMoney(d, de, c), add: T.addMoney(de, 1e6), day: T.deckDayChange(de) };""",
              A=kr("000100"), B=kr("000200"), G=kr("000300"))
    assert got["w"] == {"ok": False, "missing": ["000300"], "paused": True}, got["w"]
    assert got["a"]["s"] == "none" and got["a"]["band"] == "paused" and not got["a"]["codes"], got["a"]        # 가격이 있는 종목만 멈춤
    b = got["b"]
    assert b["s"] == "check" and b["band"] == "missing" and "missing:price" in b["codes"] and "000200" in b["miss"], b   # 가려지지 않아요
    assert got["g"]["s"] == "check" and "missing:price" in got["g"]["codes"], got["g"]
    assert got["m"]["ok"] is False and got["m"]["why"] == "price" and [x["t"] for x in got["m"]["absent"]] == ["000300"], got["m"]
    assert got["add"] == {"ok": False} and got["day"] is None
