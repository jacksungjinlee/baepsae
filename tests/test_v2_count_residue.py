# -*- coding: utf-8 -*-
"""주식 수: 주식배당 · 무상증자의 새 온주는 주식 수가 그날 가진 주식에서 세요 (#281 리뷰 · #TBD · 새 시험 파일) — src/v2/sdiv.js · held.js · lots.js 를 Node 로 돌려봐요.

#281 의 리뷰가 찾은 것 (main 의 틀린 주식 수): sdiv.js sdivAdds 는 n = floor(S × x) 의 S 를 기록의 정확한 합으로 셌어요. 그런데 1:3 처럼 비율 × 10,000 이
정수가 아닌 병합 뒤에 팔았어요의 다 팔기 수량 (sellAllUnits, 1 단위로 올려 센 수) 으로 다 팔고 다시 사면, 정확한 합이 그 몫만큼 작아요. 025620: 2016-03-02
2주 → 2016-05-23 1:3 병합 (0.6666…주) → 2018-03-02 0.6667주 다 팔기 → 2019-03-04 5주 → 정확한 합 4.9999667주 → 2021-08-02 무상증자 ×1.2 에서
floor(4.9999667 × 0.2) = 0 (main). 주식 수는 5주를 보여 주고 증권사는 1주를 줘요. 시트는 「… 1주가 안 되는 몫은 현금으로 …」 라고 했어요 (참이 아니에요).
이제 S 는 주식 수가 그날 가진 것이에요 (sdiv.js countOn · unitsBefore): 주식 수 (오늘 기준) 가 다 판 것으로 닫은 판매 앞의 기록은 0, 그 뒤의 기록과 앞선
사건의 새 온주를 주식 수의 규칙 (held.js 의 count, 이제 sdiv.js countUnits) 으로 그날의 주식 기준에서 세요. n · part · 시트의 "가졌다" (lots.heldOn) 가
모두 이 하나의 수를 읽어요. 새 문구는 없어요.
여기서 보는 것 (모두 이 파일의 고정 값 · data 브랜치를 읽지 않아요):
 1. 025620 의 세 줄 그대로: 다 팔고 다시 산 5 · 10 · 100주가 1 · 2 · 20주를 받아요 (main: 0 · 1 · 19) · 줄은 몫이 없는 rec.bonus · 7주면 몫이 있어요
 2. 1:20 병합이 없어도, 두 묶음 (1주 + 1주) 을 다 팔아도 같아요
 3. 1주가 남도록 손으로 넣은 판매 (1.6667주 중 0.6667주): 주식 수 1주 → ×2 무상증자 · 주식배당 x 1 에서 1주 (main: 0)
 4. 그날 뒤의 병합은 그날 가진 주식을 바꾸지 않아요 (#281 리뷰 SHOULD 1: 10주 · ×1.2000004 · 뒤의 1:3 → 2주)
 5. 주식배당 + 무상증자: 짧은 꼴의 행이 +1 · +1 (어디에도 +0주 없음) · 머리줄 2주
 6. 몫 (#281 의 partOn 이 하던 것): 주식 수가 1 단위를 가졌는데 새 온주 0 이면 rec.bonusPart · 정확한 합에만 있는 몫과 주식 수의 반올림에만 있는 몫은
    몫이 아니에요
 7. 하나의 수: 여러 포트폴리오와 사건에서 heldOn · n · part 가 sdivAdds 의 S 와 맞아요 · 온주로 산 기록뿐이면 S 는 정확한 합 그대로
"""
import os
import shutil
import sys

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


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    p = Cx._B.pop("p", None)
    if p:
        shutil.rmtree(p, ignore_errors=True)


def run(body):
    return Cx.run(JS + body)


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
    """몫 (rec.bonusPart · 짧은 꼴의 현금 줄) 도 같은 S 에서 와요 (#281 의 lots.partOn 이 따로 하던 것):
    - E1 (#280 리뷰 2회차): 1:3 앞의 2주 다섯 묶음 (주식 수 3.3335주) → 3.3334주 판매 → 주식 수 1 단위 (정확한 합은 −0.67 단위) → 2021-08-02 의 새 온주 0 ·
      줄은 rec.bonusPart (main: rec.bonus, 늘어난 게 없는데) · 2023-06-01 의 S 는 10.0001주 → +5 · 주식 수 15.0001 (main: 정확한 합 9.99993주 → +4 ·
      14.0001, 여기서도 1주가 모자라요)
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
        full: sh.full.filter((x) => x.includes('무상증자')), cp: sh.cp, text: sh.text, held: sh.held, ev3: ev3(v) }; };
      out = { e1: one(e1, d1), crumb: one(crumb, d1), rnd: one(rnd, d3) };
    """)
    e1, crumb, rnd = got["e1"], got["crumb"], got["rnd"]
    assert e1["ok"] is True and e1["exact"] < 0 and e1["a"] == {"S": 0.0001, "n": 0, "part": True}
    assert e1["bon"] == [["2021-08-02", True], ["2023-06-01", True]] and e1["full"][0] == f(PART, date="2021년 8월 2일", x="0.2")
    assert e1["held"] == 15.0001 and e1["ev3"] == [["2023-06-01", 5]] and e1["a23"] == {"S": 10.0001, "n": 5, "part": True}
    assert crumb["ok"] is True and 5 < crumb["exact"] < 5.0001 and crumb["a"] == {"S": 5, "n": 1, "part": False}
    assert crumb["bon"] == [["2021-08-02", False], ["2023-06-01", False]]
    assert crumb["full"] == [f(OLD, date="2021년 8월 2일", x="0.2"), f(OLD, date="2023년 6월 1일", x="0.5")]
    assert crumb["cp"]["k"] == 4 and crumb["cp"]["part"] is False and [r["n"] for r in crumb["cp"]["rows"]] == [1, 3]
    assert crumb["text"]["head"] == "무상증자로 4주가 늘었어요." and crumb["text"]["cash"] is None and crumb["held"] == 9
    assert rnd["a"] == {"S": 5, "n": 5, "part": False} and rnd["bon"] == [["2021-08-02", False]]
    assert rnd["full"] == [f(OLD, date="2021년 8월 2일", x="1")] and rnd["held"] == 3.3333


def test_held_n_and_part_read_one_number():
    """여러 포트폴리오 (025620 모양: 1:3 앞 q0주 · 다 팔기나 손으로 넣은 판매 · 다시 산 qb주 · 뒤의 1:20 이 있거나 없거나 · 무상증자 ×1.2 와 시험용 주식배당
    2020-12-29 x 0.05) 의 모든 사건에서: lots.heldOn(그날) = (S ≥ 1 단위) · n = floor(S × x) · part = S × x 가 온주가 아님 (S 가 있을 때) · S 는
    unitsBefore(그날) / 10,000. 그리고 온주로 산 기록뿐인 포트폴리오 (분할 없음) 에서는 S 가 정확한 합 그대로예요 (주식 수가 바뀌지 않아요)."""
    got = run("""
      const bad = [];
      let n = 0, held = 0, parts = 0;
      for (const later of [false, true]) {
        const data = dataB([{ t: T, date: '2020-12-29', x: 0.05 }], [B21], later ? [M13, M22] : [M13]);
        for (const q0 of [1, 2, 4, 10]) for (const how of ['all', 'typed', 'none']) for (const qb of [0, 3, 20]) {
          const ps = [buy(T, '2016-03-02', q0, 1000, 'a')];
          const sl = how === 'all' ? [sellAll(data, ps, '2018-03-02', 's')] : how === 'typed' ? [sell(T, '2018-03-02', Math.floor(q0 / 3 * UNIT) / UNIT, 1000, 's')] : [];
          const v = v1(deckOf(T, [...ps, ...(qb ? [buy(T, '2019-03-04', qb, 1000, 'c')] : [])], sl), data);
          if (!ok(v)) continue;
          const on = L.heldOn(v, T), ub = Sd.unitsBefore(v, T, HH);
          for (const a of Sd.sdivAdds(v, T, HH)) {
            n++;
            const su = Math.round(a.held * UNIT);
            if (on(a.date)) held++;
            if (a.part) parts++;
            const want = { on: su >= 1, n: Math.floor(su * Math.round(a.x * 1e7) / 1e11 + 1e-9), part: su >= 1 && (su * Math.round(a.x * 1e7)) % 1e11 !== 0, units: su };
            const have = { on: on(a.date), n: a.n, part: a.part, units: ub(a.date) };
            if (JSON.stringify(want) !== JSON.stringify(have)) bad.push([later, q0, how, qb, a.date, want, have]);
          }
        }
      }
      // whole shares only (셀트리온 100주 and sales of whole shares, no split): S is the exact sum
      const plain = [];
      let pn = 0;
      const dc = dataB(ev(CEL, CEL_X), [CEL_B]);
      for (const [q, s] of [[100, 0], [100, 37], [7, 7], [250, 1]]) {
        const v = v1(deckOf(CEL, [buy(CEL, '2016-03-02', q, 100000, 'a'), buy(CEL, '2020-03-02', 3, 100000, 'b')], s ? [sell(CEL, '2018-03-02', s, 100000, 's')] : []), dc);
        const sp = H.splitsOf(v);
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
    assert got["bad"] == [] and got["n"] > 50 and 0 < got["held"] < got["n"] and got["parts"] > 0
    assert got["plain"] == [] and got["pn"] >= 20
