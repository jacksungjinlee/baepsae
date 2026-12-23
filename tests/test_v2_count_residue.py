# -*- coding: utf-8 -*-
"""주식 수: 주식배당 · 무상증자의 새 온주는 그날 가진 주식 (증권 계좌가 가진 대로) 에서 세요 (#281 리뷰 · #282 · 새 시험 파일) — src/v2/sdiv.js · held.js ·
lots.js · store.js 를 Node 로 돌려봐요.

#281 의 리뷰가 찾은 것 (main 의 틀린 주식 수): sdiv.js sdivAdds 는 n = floor(S × x) 의 S 를 기록의 합으로 셌어요. 그런데 1:3 처럼 비율 × 10,000 이 정수가
아닌 병합 뒤에 팔았어요의 다 팔기 수량 (sellAllUnits, 1 단위로 올려 센 수) 으로 다 팔고 다시 사면, 합이 그 몫만큼 작아요. 025620: 2016-03-02 2주 →
2016-05-23 1:3 병합 (0.6666…주) → 2018-03-02 0.6667주 다 팔기 → 2019-03-04 5주 → 합 4.9999667주 → 2021-08-02 무상증자 ×1.2 에서 floor(4.9999667 × 0.2) = 0
(main). 주식 수는 5주를 보여 주고 증권사는 1주를 줘요. 시트는 「… 1주가 안 되는 몫은 현금으로 …」 라고 했어요 (참이 아니에요).
이제 S 는 그날 가진 주식이에요 (sdiv.js holdingOn · unitsBefore): 주식 수 (오늘 기준) 가 다 판 것으로 닫은 판매 앞의 기록은 0 · 손으로 넣은 판매가 남긴 것은
분할 비율이 허락하는 수 (1:3 뒤면 1/3 주 단위) 에 반 단위 안이면 그 수 · 가진 것보다 많이 판 것은 0 · 나머지는 정확히 (10주가 1:3 을 지나면 3.33333…주:
#282 리뷰 1회차, 첫 판처럼 3.3333주로 반올림하면 × 0.3 에서 1주를 잃어요) · 반 단위 밑은 0. n · part · 시트의 "가졌다" (lots.heldOn) 가 모두 이 하나의 수를
읽어요. 새 문구는 없어요.
여기서 보는 것 (모두 이 파일의 고정 값 · data 브랜치를 읽지 않아요):
 1. 025620 의 세 줄 그대로: 다 팔고 다시 산 5 · 10 · 100주가 1 · 2 · 20주를 받아요 (main: 0 · 1 · 19) · 줄은 몫이 없는 rec.bonus · 7주면 몫이 있어요
 2. 1:20 병합이 없어도, 두 묶음 (1주 + 1주) 을 다 팔아도 같아요
 3. 1주가 남도록 손으로 넣은 판매 (1.6667주 중 0.6667주): 1주 → ×2 무상증자 · 주식배당 x 1 에서 1주 (main: 0)
 4. 그날 뒤의 병합은 그날 가진 주식을 바꾸지 않아요 (#281 리뷰 SHOULD 1: 10주 · ×1.2000004 · 뒤의 1:3 → 2주)
 5. 주식배당 + 무상증자: 짧은 꼴의 행이 +1 · +1 (어디에도 +0주 없음) · 머리줄 2주
 6. 몫 (#281 의 세 경우): 가진 것보다 많이 판 기록 (E1) 은 그날 가진 것이 없어요 · 합에만 있는 몫과 주식 수의 반올림에만 있는 몫은 몫이 아니에요
 7. 하나의 수: 여러 포트폴리오와 사건에서 heldOn · n · part · unitsBefore 가 sdivAdds 의 S 와 맞아요 · 온주로 산 기록뿐이면 S 는 기록의 합 그대로
 8. 병합이 남긴 몫은 그대로 세요 (#282 리뷰 1회차의 BLOCKER): 1:3 뒤 10주 × 0.3 = 1 · 4주 · 10주 × 1.5 = 2 · 5 · 1주 × 3 = 1 · 100주 × 0.03 = 1 ·
    1:7 뒤 100주 × 0.07 = 1 (첫 판: 하나씩 모자랐어요, main 과 같아요)
 9. main 에서 저장한 기록이 그대로 열려요 (#282 리뷰 1회차 p3: 1:3 앞 100주 · 주식배당 3% · main 의 다 팔기 34.3333주)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_v2_record_compact as Cx  # noqa: E402  (같은 꾸러미 · 도우미: dataB · v1 · sheet · full · buy · sell · deckOf)

pytestmark = Cx.pytestmark
OLD = "{date} 무상증자로 1주당 {x}주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요."
PART = "{date} 전에 갖고 있던 주식은 무상증자로 1주당 {x}주를 더 받았어요. 1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는 넣지 않았어요."
T = "025620"
# 025620 의 data 브랜치 줄 (12-18): ['025620', '2016-05-23', 1/3] (병합) · ['025620', '2021-08-02', 1.2] (bonus) · ['025620', '2022-12-19', 0.05]
JS = """
const T = '025620';
const M13 = { t: T, date: '2016-05-23', r: 1 / 3 }, B21 = { t: T, date: '2021-08-02', r: 1.2 }, M22 = { t: T, date: '2022-12-19', r: 0.05 };
// 팔았어요's quantity for every share held on `date` (held.js sellAllUnits), as a sale record
const sellAll = (data, ps, date, id) => sell(T, date, H.sellAllUnits(v1(deckOf(T, ps), data), T, date) / UNIT, 1000, id);
const ev3 = (v) => H.unitEvents(v, T).filter((e) => e.kind === 3).map((e) => [e.date, e.r.qty]);
// sdivAdds' reading of the event of day D: S (held, shares on D's basis), n, part
const add = (v, D, bonus) => { const a = Sd.sdivAdds(v, T, HH).find((x) => x.date === D && !!x.bonus === bonus); return a ? { S: a.held, n: a.n, part: a.part } : null; };
// the exact sum of the records before D on D's share basis with the new shares of earlier events (main's S), re-read from the records
const exact = (v, D) => {
  const sp = H.splitsOf(v);
  let x = 0;
  const one = (l, sign, units) => { for (const r of Array.isArray(l) ? l : []) { if (!r || r.t !== T) continue; const u = units(r); if (u == null) continue;
    const d = H.splitDateOf(r, v); if (d && d < D) x += sign * u * H.splitFactor(sp, T, d); } };
  one(v.imported, 1, H.importedUnits);
  one(v.purchases, 1, (p) => (Number.isInteger(p.qty) && p.qty > 0 ? p.qty * UNIT : null));
  one(v.sales, -1, (s) => (H.okUnits(s.qty) ? H.toUnits(s.qty) : null));
  for (const e of H.unitEvents(v, T)) if (e.kind === 3 && e.date < D) x += e.r.qty * UNIT * H.splitFactor(sp, T, e.date);
  return x / H.splitFactor(sp, T, D) / UNIT;
};
const ok = (v) => !H.belowZero(v) && H.fracSalesOk(v, T);
"""
# an exact-fraction reference, written apart from the app (the brokerage account: whole shares through the split ratios exactly; a
# sell-all closes the position; a typed sale leaves the nearest whole number of 1/Lden shares within half a unit, Lden the product of the
# split denominators since the position began; below 0 leaves 0): ref(recs, spl, whole) -> Map(date -> new shares)
REF = """
const gcdB = (a, b) => { a = a < 0n ? -a : a; b = b < 0n ? -b : b; while (b) [a, b] = [b, a % b]; return a; };
const Q = (n, d = 1) => { n = BigInt(n); d = BigInt(d); if (d < 0n) { n = -n; d = -d; } const g = gcdB(n, d) || 1n; return [n / g, d / g]; };
const qadd = (a, b) => Q(a[0] * b[1] + b[0] * a[1], a[1] * b[1]), qmul = (a, b) => Q(a[0] * b[0], a[1] * b[1]);
const qfloor = (a) => (a[0] >= 0n ? a[0] / a[1] : -((-a[0] + a[1] - 1n) / a[1]));
function ref(recs, spl, whole) {
  const tl = [...spl.map((s) => ({ date: s.date, o: 0, s })), ...whole.map((w) => ({ date: w.date, o: 1, w })),
    ...recs.map((r, i) => ({ date: r.date, o: r.kind === 'buy' ? 3 : 4, r, i }))];
  tl.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : a.o - b.o || (a.i ?? 0) - (b.i ?? 0)));
  let H = Q(0), Ld = 1n;
  const out = new Map(), U = 10000n;
  for (const e of tl) {
    if (e.s) { H = qmul(H, e.s.f); Ld *= e.s.f[1]; continue; }
    if (e.w) { const n = qfloor(qmul(H, e.w.x)); out.set(e.w.date, Number(n)); H = qadd(H, Q(n)); continue; }
    if (e.r.kind === 'buy') { H = qadd(H, e.r.q); continue; }
    if (e.r.all) { H = Q(0); Ld = 1n; continue; }
    let R = qadd(H, Q(-e.r.q[0], e.r.q[1]));
    if (R[0] < 0n) { R = Q(0); Ld = 1n; }
    else {
      const k = qfloor(qadd(qmul(R, Q(Ld)), Q(1, 2))), sn = Q(k, Ld), dd = qadd(R, Q(-sn[0], sn[1]));
      const ad = dd[0] < 0n ? -dd[0] : dd[0];
      if (ad * 2n * U < dd[1]) R = sn; else Ld = (Ld * U) / gcdB(Ld, U);
      if (R[0] === 0n) Ld = 1n;
    }
    H = R;
  }
  return out;
}
"""


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    for B in (Cx._B, _BS):
        p = B.pop("p", None)
        if p:
            shutil.rmtree(p, ignore_errors=True)


def run(body):
    return Cx.run(JS + body)


# with store.js too (St), in its own bundle folder
_BS = {}


def run_st(body):
    if "p" not in _BS:
        tmp = tempfile.mkdtemp(prefix="baepsae-countres-")
        with open(os.path.join(tmp, "entry.js"), "w", encoding="utf-8") as fh:
            for name, mod in Cx.MODS + (("St", "store.js"),):
                fh.write(f"export * as {name} from {json.dumps(os.path.join(Cx.ROOT, 'src', 'v2', mod))};\n")
        r = subprocess.run([Cx.ESBUILD, os.path.join(tmp, "entry.js"), "--bundle", "--format=esm", "--platform=node", f"--outfile={tmp}/m.mjs",
                            "--log-level=error", "--loader:.js=jsx", "--charset=utf8", "--external:react", "--external:react-dom"],
                           cwd=Cx.ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        _BS["p"] = tmp
    names = ", ".join(n for n, _ in Cx.MODS) + ", St"
    code = (f"import {{ {names} }} from './m.mjs';\nconsole.warn = () => {{}}; console.info = () => {{}};\n" + Cx.W.HELP
            + f"const CEL = {json.dumps(Cx.W.CEL)}, CEL_X = {json.dumps(Cx.W.CEL_X)}, TODAY = {json.dumps(Cx.TODAY)};\n"
            + Cx.CHELP + JS + "let out;\n{\n" + body + "\n}\nprocess.stdout.write(JSON.stringify(out));")
    r = subprocess.run([Cx.NODE, "--input-type=module", "-e", code], cwd=_BS["p"], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def f(tpl, **kw):
    for k, v in kw.items():
        tpl = tpl.replace("{" + k + "}", str(v))
    return tpl


def test_025620_sold_out_and_bought_back_gets_every_whole_new_share():
    """025620 의 세 줄 그대로 (1:3 · ×1.2 · 1:20): 2016-03-02 q0주 → 2018-03-02 팔았어요의 다 팔기 → 2019-03-04 qb주 → 2021-08-02 무상증자.
    q0 = 2 · 5 · 8 · 11 · 14 (다 팔기 0.6667 · 1.6667 · … 1 단위로 올려 셌어요) · 16 (5.334: 1:20 뒤 기준의 다 팔기) · qb = 5 · 10 · 100:
    그날 S = qb 그대로 (정확한 합은 qb − 0.0000333 · qb − 0.0006667) → 새 온주 qb × 0.2 = 1 · 2 · 20 (main: 0 · 1 · 19) · 줄은 몫이 없는 rec.bonus
    (main: rec.bonusPart 「… 1주가 안 되는 몫은 …」) · 주식 수 (qb + n) / 20. qb = 7 이면 7 × 0.2 = 1.4: 1주 · 몫이 있으니 rec.bonusPart."""
    got = run("""
      const data = dataB([], [B21], [M13, M22]);
      const res = [];
      for (const q0 of [2, 5, 8, 11, 14, 16]) for (const qb of [5, 10, 100, 7]) {
        const ps = [buy(T, '2016-03-02', q0, 1000, 'a')];
        const sl = sellAll(data, ps, '2018-03-02', 's');
        const v = v1(deckOf(T, [...ps, buy(T, '2019-03-04', qb, 1000, 'c')], [sl]), data);
        const sh = sheet(v, T, data);
        res.push({ q0, qb, sold: sl.qty, ok: ok(v), a: add(v, B21.date, true), exact: exact(v, B21.date), ev3: ev3(v), held: sh.held,
          bon: L.bonusFor(v, T).map((e) => [e.date, e.part]), line: sh.full.filter((x) => x.includes('2021년 8월 2일')), on: L.heldOn(v, T)(B21.date) });
      }
      out = res;
    """)
    assert len(got) == 24
    sold = {g["q0"]: g["sold"] for g in got}
    assert sold == {2: 0.6667, 5: 1.6667, 8: 2.6667, 11: 3.6667, 14: 4.6667, 16: 5.334}
    for g in got:
        qb, n = g["qb"], g["qb"] // 5
        assert g["ok"] is True and g["on"] is True
        assert g["a"] == {"S": qb, "n": n, "part": qb == 7}, g
        assert qb - 0.001 < g["exact"] < qb                          # main's S: a part of a share short
        assert g["ev3"] == [["2021-08-02", n]] and g["held"] == round((qb + n) / 20, 4)
        if qb == 7:
            assert g["bon"] == [["2021-08-02", True]] and g["line"] == [f(PART, date="2021년 8월 2일", x="0.2")]
        else:
            assert g["bon"] == [["2021-08-02", False]] and g["line"] == [f(OLD, date="2021년 8월 2일", x="0.2")]


def test_without_the_later_merge_and_with_two_lots_it_is_the_same():
    """1:20 병합이 없는 025620 (1:3 · ×1.2): 2주 → 0.6667주 다 팔기 → 5주 → +1 · 주식 수 6 (main: 5). 1:3 앞의 1주 둘 (2016-03-02 · 03-03, 주식 수는
    3,333 + 3,334 단위) → 다 팔기 0.6667주 → 5주 → +1 · 6주 · 줄은 rec.bonus."""
    got = run("""
      const data = dataB([], [B21], [M13]);
      const res = {};
      for (const [k, ps] of [['one', [buy(T, '2016-03-02', 2, 1000, 'a')]], ['two', [buy(T, '2016-03-02', 1, 1000, 'a'), buy(T, '2016-03-03', 1, 1000, 'a2')]]]) {
        const sl = sellAll(data, ps, '2018-03-02', 's');
        const v = v1(deckOf(T, [...ps, buy(T, '2019-03-04', 5, 1000, 'c')], [sl]), data);
        const sh = sheet(v, T, data);
        res[k] = { sold: sl.qty, ok: ok(v), a: add(v, B21.date, true), ev3: ev3(v), held: sh.held, line: sh.full.filter((x) => x.includes('무상증자')) };
      }
      out = res;
    """)
    for k in ("one", "two"):
        g = got[k]
        assert g["sold"] == 0.6667 and g["ok"] is True
        assert g["a"] == {"S": 5, "n": 1, "part": False} and g["ev3"] == [["2021-08-02", 1]] and g["held"] == 6
        assert g["line"] == [f(OLD, date="2021년 8월 2일", x="0.2")]


def test_a_sale_typed_to_leave_whole_shares_keeps_them_whole():
    """1:3 앞의 5주 (1.6666…주) 중 1주가 남도록 0.6667주를 판 기록 (증권사가 현금으로 준 몫): 주식 수 1주. 그 뒤 무상증자 ×2 (1주당 1주) 와 주식배당 x 1 에서
    1주씩 더 받아요 (main: 정확한 합 0.9999667주 → 0주). "다 판 판매가 나머지를 지운다" 만으로는 고칠 수 없는 모양이에요 (다 판 판매가 아니에요)."""
    got = run("""
      const res = {};
      for (const [k, data] of [['bonus', dataB([], [{ t: T, date: '2021-08-02', r: 2 }], [M13])], ['sdiv', dataB([{ t: T, date: '2021-08-02', x: 1 }], [], [M13])]]) {
        const v = v1(deckOf(T, [buy(T, '2016-03-02', 5, 1000, 'a')], [sell(T, '2018-03-02', 0.6667, 1000, 's')]), data);
        res[k] = { ok: ok(v), a: add(v, '2021-08-02', k === 'bonus'), exact: exact(v, '2021-08-02'), ev3: ev3(v), held: (H.heldUnits(v).get(T) || 0) / UNIT,
          before: (H.heldUnits(v, '2021-07-30').get(T) || 0) / UNIT, sd: L.sdivsFor(v, T), bon: L.bonusFor(v, T).map((e) => [e.date, e.part]) };
      }
      out = res;
    """)
    for k in ("bonus", "sdiv"):
        g = got[k]
        assert g["ok"] is True and g["before"] == 1 and 0.99996 < g["exact"] < 1
        assert g["a"] == {"S": 1, "n": 1, "part": False} and g["ev3"] == [["2021-08-02", 1]] and g["held"] == 2
    assert got["sdiv"]["sd"] == [{"date": "2021-08-02", "x": 1, "n": 1}] and got["bonus"]["bon"] == [["2021-08-02", False]]


def test_a_merge_after_the_day_does_not_change_what_was_held_that_day():
    """#281 리뷰 SHOULD 1: 2019-03-04 10주 → 시험용 무상증자 2021-08-02 ×1.2000004 → 시험용 1:3 병합 2022-12-19. 그날 가진 것은 10주 (S = 10,
    그날 기준으로 센 주식 수: unitsBefore 100,000 단위) → floor(10 × 0.2000004) = 2주 · 몫 있음 · 주식 수 12 / 3 = 4주. 오늘의 주식 수 (병합 뒤 33,333 단위) 를
    그날 기준으로 되돌려 읽으면 9.9999주 → 1주가 되었을 거예요: 그래서 그날 기준으로 세요."""
    got = run("""
      const data = dataB([], [{ t: T, date: '2021-08-02', r: 1.2000004 }], [{ t: T, date: '2022-12-19', r: 1 / 3 }]);
      const v = v1(deckOf(T, [buy(T, '2019-03-04', 10, 1000, 'a')]), data);
      out = { a: add(v, '2021-08-02', true), units: Sd.unitsBefore(v, T, HH)('2021-08-02'), today: H.heldUnits(v, '2021-08-01').get(T), ev3: ev3(v),
              held: (H.heldUnits(v).get(T) || 0) / UNIT, bon: L.bonusFor(v, T).map((e) => [e.date, e.part]) };
    """)
    assert got["units"] == 100000 and got["today"] == 33333
    assert got["a"] == {"S": 10, "n": 2, "part": True} and got["ev3"] == [["2021-08-02", 2]] and got["held"] == 4
    assert got["bon"] == [["2021-08-02", True]]


def test_stock_dividend_and_bonus_rows_never_show_plus_zero():
    """025620 모양에 시험용 주식배당 2020-12-29 x 0.2: 2주 → 0.6667주 다 팔기 → 2019-03-04 5주 → 주식배당 +1 (5 × 0.2) → 무상증자 ×1.2 +1 (6 × 0.2 = 1.2,
    몫 있음). 짧은 꼴: 「주식배당과 무상증자로 2주가 늘었어요.」 · +1 · +1 · 현금 줄 한 번 · 주식 수 7 (main: 주식배당 0 · 무상증자 0 → 짧은 꼴 없음 · 5주)."""
    got = run("""
      const S20 = { t: T, date: '2020-12-29', x: 0.2 };
      const data = dataB([S20], [B21], [M13]);
      const ps = [buy(T, '2016-03-02', 2, 1000, 'a')];
      const v = v1(deckOf(T, [...ps, buy(T, '2019-03-04', 5, 1000, 'c')], [sellAll(data, ps, '2018-03-02', 's')]), data);
      out = { s: sheet(v, T, data), ev3: ev3(v), sd: L.sdivsFor(v, T), a: [add(v, S20.date, false), add(v, B21.date, true)] };
    """)
    s = got["s"]
    assert got["a"] == [{"S": 5, "n": 1, "part": False}, {"S": 6, "n": 1, "part": True}]
    assert got["ev3"] == [["2020-12-29", 1], ["2021-08-02", 1]] and s["held"] == 7
    assert got["sd"] == [{"date": "2020-12-29", "x": 0.2, "n": 1}]
    cp, text = s["cp"], s["text"]
    assert s["why"] is None and cp["kind"] == "both" and cp["k"] == 2 and cp["part"] is True
    assert text["head"] == "주식배당과 무상증자로 2주가 늘었어요."
    assert text["rows"] == ["2020년 12월 29일 · 주식배당 · 1주당 0.2주 · +1주", "2021년 8월 2일 · 무상증자 · 1주당 0.2주 · +1주"]
    assert text["cash"] == "1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는 넣지 않았어요."


def test_the_part_sentence_reads_the_same_number():
    """몫 (rec.bonusPart · 짧은 꼴의 현금 줄) 도 같은 S 에서 와요 (#281 의 lots.partOn 이 따로 하던 것; 셋 다 #282 리뷰의 기준 ref.mjs 와 같아요):
    - E1 (#280 리뷰 2회차): 1:3 앞의 2주 다섯 묶음 (가진 것 10/3 = 3.33333…주 · 주식 수는 묶음마다 반올림해 3.3335주) → 3.3334주 판매: 가진 것보다
      0.67 단위 많이 팔았으니 남은 것은 없어요 → 2021-08-02 줄은 없어요 (가진 날이 아님: main 은 rec.bonus · 첫 판은 주식 수의 1 단위로 rec.bonusPart) ·
      2023-06-01 의 S 는 다시 산 10주 → +5 · 몫 없음 · 주식 수 15.0001 (주식 수의 1 단위는 그대로) (main: 합 9.99993주 → +4 · 14.0001, 1주가 모자라요)
    - 정확한 합에만 있는 몫: 10주 → 다 팔기 3.3333주 (0.0000333주) → 2019-03-04 5주 → ×1.2 (+1) · 시험용 2023-06-01 ×1.5 (+3): 두 줄 모두 rec.bonus ·
      짧은 꼴 「무상증자로 4주가 늘었어요.」 · 현금 줄 없음 (main: rec.bonusPart · 현금 줄)
    - 주식 수의 반올림에만 있는 몫: 5주 → ×2 (5 × 1 = 5) → 시험용 1:3 (2022-12-19): rec.bonus (오늘의 주식 수는 1.6667주 + 1.6666주)"""
    got = run("""
      const B23 = { t: T, date: '2023-06-01', r: 1.5 };
      const d1 = dataB([], [B21, B23], [M13]);
      const ps = ['2016-03-02', '2016-03-03', '2016-03-04', '2016-03-07', '2016-03-08'].map((d, i) => buy(T, d, 2, 1000, 'p' + i));
      const e1 = v1(deckOf(T, [...ps, buy(T, '2022-03-02', 10, 1000, 'b')], [sell(T, '2018-03-02', 3.3334, 1000, 's')]), d1);
      const ps2 = [buy(T, '2016-03-02', 10, 1000, 'a')];
      const crumb = v1(deckOf(T, [...ps2, buy(T, '2019-03-04', 5, 1000, 'b')], [sellAll(d1, ps2, '2018-03-02', 's')]), d1);
      const d3 = dataB([], [{ t: T, date: '2021-08-02', r: 2 }], [{ t: T, date: '2022-12-19', r: 1 / 3 }]);
      const rnd = v1(deckOf(T, [buy(T, '2019-03-04', 5, 1000, 'a')]), d3);
      const one = (v, data) => { const sh = sheet(v, T, data); return { ok: ok(v), exact: exact(v, B21.date), a: add(v, B21.date, true), a23: add(v, B23.date, true), bon: L.bonusFor(v, T).map((e) => [e.date, e.part]),
        full: sh.full.filter((x) => x.includes('무상증자')), cp: sh.cp, text: sh.text, held: sh.held, ev3: ev3(v), on: L.heldOn(v, T)(B21.date) }; };
      out = { e1: one(e1, d1), crumb: one(crumb, d1), rnd: one(rnd, d3) };
    """)
    e1, crumb, rnd = got["e1"], got["crumb"], got["rnd"]
    assert e1["ok"] is True and e1["exact"] < 0 and e1["a"] == {"S": 0, "n": 0, "part": False} and e1["on"] is False
    assert e1["bon"] == [["2023-06-01", False]] and e1["full"] == [f(OLD, date="2023년 6월 1일", x="0.5")]
    assert e1["held"] == 15.0001 and e1["ev3"] == [["2023-06-01", 5]] and e1["a23"] == {"S": 10, "n": 5, "part": False}
    assert crumb["ok"] is True and 5 < crumb["exact"] < 5.0001 and crumb["a"] == {"S": 5, "n": 1, "part": False}
    assert crumb["bon"] == [["2021-08-02", False], ["2023-06-01", False]]
    assert crumb["full"] == [f(OLD, date="2021년 8월 2일", x="0.2"), f(OLD, date="2023년 6월 1일", x="0.5")]
    assert crumb["cp"]["k"] == 4 and crumb["cp"]["part"] is False and [r["n"] for r in crumb["cp"]["rows"]] == [1, 3]
    assert crumb["text"]["head"] == "무상증자로 4주가 늘었어요." and crumb["text"]["cash"] is None and crumb["held"] == 9
    assert rnd["a"] == {"S": 5, "n": 5, "part": False} and rnd["bon"] == [["2021-08-02", False]]
    assert rnd["full"] == [f(OLD, date="2021년 8월 2일", x="1")] and rnd["held"] == 3.3333


def test_held_n_and_part_read_one_number():
    """여러 포트폴리오 (025620 모양: 1:3 앞 q0주 · 다 팔기나 손으로 넣은 판매 · 다시 산 qb주 · 뒤의 1:20 이 있거나 없거나 · 무상증자 ×1.2 와 시험용 주식배당
    2020-12-29 x 0.05) 의 모든 사건에서: S (sdivAdds 의 held) 는 0 이거나 반 단위 이상 · lots.heldOn(그날) = S > 0 · n = floor(S × x) · part = S 가 있고
    S × x 가 온주가 아님 · unitsBefore(그날) = S × 10,000. n 은 따로 만든 정확한 분수 계산 (증권 계좌: 다 팔기는 0 · 손으로 넣은 판매는 분할 비율의 몫에
    반 단위 안이면 그 몫 · 0 아래는 0) 과도 같아요. 그리고 온주로 산 기록뿐인 포트폴리오 (분할 없음) 에서는 S 가 기록의 합 그대로예요."""
    got = run(REF + """
      const bad = [];
      let n = 0, held = 0, parts = 0;
      for (const later of [false, true]) {
        const data = dataB([{ t: T, date: '2020-12-29', x: 0.05 }], [B21], later ? [M13, M22] : [M13]);
        const spl = [{ date: M13.date, f: Q(1, 3) }, ...(later ? [{ date: M22.date, f: Q(1, 20) }] : [])];
        const whole = [{ date: '2020-12-29', x: Q(1, 20) }, { date: B21.date, x: Q(1, 5) }];
        for (const q0 of [1, 2, 4, 5, 10, 16]) for (const how of ['all', 'typed', 'none']) for (const qb of [0, 3, 5, 20]) {
          const ps = [buy(T, '2016-03-02', q0, 1000, 'a')];
          const sl = how === 'all' ? [sellAll(data, ps, '2018-03-02', 's')] : how === 'typed' ? [sell(T, '2018-03-02', Math.floor(q0 / 3 * UNIT) / UNIT, 1000, 's')] : [];
          const v = v1(deckOf(T, [...ps, ...(qb ? [buy(T, '2019-03-04', qb, 1000, 'c')] : [])], sl), data);
          if (!ok(v)) continue;
          const recs = [{ date: '2016-03-02', kind: 'buy', q: Q(q0) }, ...sl.map((x) => ({ date: x.date, kind: 'sell', q: Q(Math.round(x.qty * UNIT), UNIT), all: how === 'all' })),
            ...(qb ? [{ date: '2019-03-04', kind: 'buy', q: Q(qb) }] : [])];
          const rn = ref(recs, spl, whole);
          const on = L.heldOn(v, T), ub = Sd.unitsBefore(v, T, HH);
          for (const a of Sd.sdivAdds(v, T, HH)) {
            n++;
            const S = a.held;
            if (on(a.date)) held++;
            if (a.part) parts++;
            const fl = Math.floor(S * a.x + 1e-9);
            const want = { S0: S === 0 || S * UNIT >= 0.5, on: S > 0, n: fl, part: S > 0 && S * a.x - fl > 1e-9, units: S * UNIT, ref: rn.get(a.date) };
            const have = { S0: true, on: on(a.date), n: a.n, part: a.part, units: ub(a.date), ref: a.n };
            if (JSON.stringify(want) !== JSON.stringify(have)) bad.push([later, q0, how, qb, a.date, want, have]);
          }
        }
      }
      // whole shares only (셀트리온 100주 and sales of whole shares, no split): S is the plain sum
      const plain = [];
      let pn = 0;
      const dc = dataB(ev(CEL, CEL_X), [CEL_B]);
      for (const [q, s] of [[100, 0], [100, 37], [7, 7], [250, 1]]) {
        const v = v1(deckOf(CEL, [buy(CEL, '2016-03-02', q, 100000, 'a'), buy(CEL, '2020-03-02', 3, 100000, 'b')], s ? [sell(CEL, '2018-03-02', s, 100000, 's')] : []), dc);
        for (const a of Sd.sdivAdds(v, CEL, HH)) {
          pn++;
          let x = 0;
          for (const r of v.purchases) if (r.date < a.date) x += r.qty;
          for (const r of v.sales) if (r.date < a.date) x -= r.qty;
          for (const e of H.unitEvents(v, CEL)) if (e.kind === 3 && e.date < a.date) x += e.r.qty;
          if (a.held !== x) plain.push([q, s, a.date, a.held, x]);
        }
      }
      out = { n, held, parts, bad, plain, pn };
    """)
    assert got["bad"] == [] and got["n"] > 100 and 0 < got["held"] < got["n"] and got["parts"] > 0
    assert got["plain"] == [] and got["pn"] >= 20


def test_a_part_a_merge_left_counts_in_full():
    """#282 리뷰 1회차의 BLOCKER (첫 판의 퇴보): 2016-03-02 q0주 → 1:3 병합 (2016-05-23) → 2021-08-02 무상증자 r 또는 주식배당 x. 가진 것은 q0/3 주 그대로라
    10주 × 0.3 = 1주 (첫 판은 3.3333주로 반올림해 0주 · rec.bonusPart). 기대값은 정확한 분수 floor(q0/3 × x) 그대로이고 main 과 같아요:
    ×1.3: 10 → 1 · ×2.5: 4 → 2, 10 → 5 · ×1.6: 10 → 2 · ×4: 1 → 1, 4 → 4 · ×1.5: 10 → 1 (몫 있음) · 주식배당 x 0.3 · 0.6 · 0.03: 10 → 1 · 10 → 2 · 100 → 1 ·
    1:7 병합 뒤 주식배당 x 0.07: 100 → 1. 몫이 없는 것은 rec.bonus · 주식 수는 그 1:3 몫 (3.3333 …) 에 새 온주를 더한 것."""
    got = run("""
      const res = [];
      const one = (data, q0, m, x, bonus) => {
        const v = v1(deckOf(T, [buy(T, '2016-03-02', q0, 1000, 'a')]), data);
        const a = add(v, '2021-08-02', bonus);
        res.push({ m, x, q0, bonus, n: a.n, part: a.part, S: a.S, held: (H.heldUnits(v).get(T) || 0) / UNIT, on: L.heldOn(v, T)('2021-08-02'),
          bon: L.bonusFor(v, T).map((e) => [e.date, e.part]), sd: L.sdivsFor(v, T).map((e) => [e.date, e.n]) });
      };
      for (const [r, q0] of [[1.3, 10], [2.5, 4], [2.5, 10], [1.6, 10], [4, 1], [4, 4], [1.5, 10]]) one(dataB([], [{ t: T, date: '2021-08-02', r }], [M13]), q0, 3, r - 1, true);
      for (const [x, q0] of [[0.3, 10], [0.6, 10], [0.03, 100]]) one(dataB([{ t: T, date: '2021-08-02', x }], [], [M13]), q0, 3, x, false);
      one(dataB([{ t: T, date: '2021-08-02', x: 0.07 }], [], [{ t: T, date: '2016-05-23', r: 1 / 7 }]), 100, 7, 0.07, false);
      out = res;
    """)
    want = {(3, 0.3, 10): 1, (3, 1.5, 4): 2, (3, 1.5, 10): 5, (3, 0.6, 10): 2, (3, 3, 1): 1, (3, 3, 4): 4, (3, 0.5, 10): 1, (3, 0.03, 100): 1, (7, 0.07, 100): 1}
    assert len(got) == 11
    for g in got:
        m, q0 = g["m"], g["q0"]
        x = round(g["x"], 9)
        n = want[(m, x, q0)]
        assert g["n"] == n and g["on"] is True and abs(g["S"] - q0 / m) < 1e-9, g
        assert g["part"] is (x == 0.5), g
        assert g["held"] == round(int(q0 / m * 10000 + 0.5) / 10000 + n, 4), g
        if g["bonus"]:
            assert g["bon"] == [["2021-08-02", x == 0.5]] and g["sd"] == []
        else:
            assert g["sd"] == [["2021-08-02", n]] and g["bon"] == []


def test_a_portfolio_saved_on_main_still_opens():
    """#282 리뷰 1회차 p3: main 에서 저장한 포트폴리오 (2016-03-02 100주 → 1:3 병합 → 2021-08-02 주식배당 3% (저장된 sdivs) → 2022-03-02 팔았어요의 다 팔기
    34.3333주 (main 의 수량 그대로)) 를 열면: 가게의 점검 (store.deckProblem) 이 null · 0 아래 아님 · 주식 수 0 · 새 온주 1 (main 과 같아요; 첫 판은 0 이라
    판매가 가진 것보다 많다고 따로 두었어요)."""
    saved = {"id": "d1", "name": "p", "createdAt": "2016-01-04", "holdings": [{"t": T, "nk": T, "target": 1}],
             "purchases": [{"id": "rec0000p", "t": T, "date": "2016-03-02", "qty": 100, "price": 1000, "ccy": "KRW"}],
             "sales": [{"id": "rec0001s", "t": T, "date": "2022-03-02", "qty": 34.3333, "price": 1000, "ccy": "KRW"}],
             "splits": [{"t": T, "date": "2016-05-23", "r": 1 / 3}], "sdivs": [{"t": T, "date": "2021-08-02", "x": 0.03}]}
    got = run_st("""
      const saved = %s;
      const data = dataB([{ t: T, date: '2021-08-02', x: 0.03 }], [], [M13]);
      const v = v1(JSON.parse(JSON.stringify(saved)), data);
      out = { prob: St.deckProblem(JSON.parse(JSON.stringify(saved)), TODAY), bz: H.belowZero(v), held: (H.heldUnits(v).get(T) || 0) / UNIT, ev3: ev3(v), ok: H.fracSalesOk(v, T) };
    """ % json.dumps(saved))
    assert got["prob"] is None and got["bz"] is None and got["ok"] is True
    assert got["held"] == 0 and got["ev3"] == [["2021-08-02", 1]]
