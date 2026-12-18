# -*- coding: utf-8 -*-
"""기록 시트: 주식 수가 0 으로 세는 날은 주식이 없던 날이에요 (#279 리뷰 S1 · #280 리뷰 · 새 시험 파일) — src/v2/lots.js · reccompact.js 를 Node 로 돌려봐요.

#279 의 리뷰가 찾은 것 (main 에도 있던 것): 기록 시트는 "그날 바로 전에 주식을 가졌다" 를 S > 1e-9 주로 판단했어요. 그런데 1:3 처럼 비율 × 10,000 이
정수가 아닌 병합 뒤에 팔았어요가 내미는 수량 (sellAllUnits) 으로 다 팔면, 정확한 합에 1만분의 1주보다 작은 나머지가 남을 수 있어요 (025620: 2016-03-02
10주 → 2016-05-23 1:3 병합 → 2018-03-02 3.3333주 다 팔기 → 0.0000333주). 주식 수는 그것을 0 으로 보여 주고 무상증자가 더하는 주식도 0 인데, 시트는
「2021년 8월 2일 전에 갖고 있던 주식은 무상증자로 1주당 0.2주를 더 받았어요. …」 를 보여 줬어요 (참이 아니에요). 짧은 꼴은 "+0주" 줄을 보여 줄 수
있었어요. #280 의 첫 판은 "그날 기준 S × UNIT ≥ 0.5" 였는데, 그날 뒤의 분할 · 병합이 있으면 주식 수와 달라요 (#280 리뷰: 뒤의 2:1 이면 주식 수는 1 단위
0.0001주를 가졌는데 줄이 빠지고, 뒤의 1:20 병합이면 주식 수는 0 인데 줄이 남아요).
이제 "가졌다" 는 주식 수 그 자체예요 (lots.heldOn): 그날 전에 센 사건들의 단위 (held.js unitEvents, 주식 수가 heldUnits 로 더하는 바로 그 단위) 를 더해
1 단위 이상이거나, 그날 주식 수가 새 온주를 더했으면 가진 날. 시트가 그것을 판단하는 곳 모두 (lots.heldBeforeFor · sdivsFor · bonusEvents 의 part ·
reccompact.compactWhy) 에 같이 써요. 주식 수는 바뀌지 않아요 (주식 수는 이 줄들을 읽지 않아요). 새 문구는 없어요 (줄이 빠지거나, 몫이 없으면
rec.bonusPart 대신 이미 있는 rec.bonus).
여기서 보는 것 (모두 이 파일의 고정 값 · data 브랜치를 읽지 않아요):
 1. heldOn = 주식 수: 여러 날의 답이 heldUnits (그 전날) ≥ 1 단위와 같아요 · 잘못된 입력은 false
 2. 025620 모양 · 무상증자: 줄이 없어요 · 주식 수 그대로 · 다 팔지 않았으면 줄이 그대로
 3. 025620 모양 · 무상증자 둘: 짧은 꼴은 하지 않아요 (why 'unheld') · 어디에도 "+0주" 가 없어요
 4. 025620 모양 · 주식배당: 그날 줄이 없고 짧은 꼴 줄도 없어요 · 주식 수 그대로 · 하나뿐이면 줄 없음
 5. 반 단위 (남은 1 단위 × 뒤의 병합 0.5): 주식 수가 1 단위로 올려 세니 가진 날 (줄 · 행이 있어요) · 0.49 단위는 0 으로 세니 없던 날
 6. 빼낸 종목 (history) 을 주식 수가 0 으로 세면: 그날 그 기록은 주식이 없던 것 (rec.bonus · 짧은 꼴의 'history' 아님)
 7. × r 로 읽는 무상증자 (#269 의 예외) 도 같은 규칙
 8. (#280 리뷰 a) 그날 뒤의 분할 2:1 · 5:1: 손으로 넣은 3.3333주 판매 뒤 주식 수가 1 · 2 단위를 가졌으니 줄이 있어요 (#279 처럼)
 9. (#280 리뷰 b) 그날 뒤의 병합: 025620 의 1:20 과 손으로 넣은 3.3324 ~ 3.3332주 · 반 단위 넘는 나머지와 뒤의 1:2 병합 · 1주 둘과
    0.6666주 판매: 주식 수가 0 이니 줄이 없어요
 10. (#280 리뷰 2회차에서 나온 것 · lots.partOn) 몫: 주식 수가 1 단위를 가졌는데 새 온주가 0 이면 rec.bonusPart (정확한 합이 0 아래여도) · 정확한 합에만 있는 몫
     (주식 수 5주 × 0.2 = 1주) 과 주식 수의 반올림에만 있는 몫 (5주 × 2 뒤의 1:3) 은 몫이 아니에요: rec.bonus · 짧은 꼴의 현금 줄도 없어요 (lots.partOn)
 판매는 모두 앱이 받아들이는 것이에요 (0 아래 아님 · 몫을 파는 판매는 몫이 있는 날: held.js fracSalesOk).
"""
import os
import shutil
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_v2_record_compact as Cx  # noqa: E402  (같은 꾸러미 · 도우미: dataB · v1 · sheet · full · buy · sell · deckOf)

pytestmark = Cx.pytestmark
W = Cx.W
OLD = "{date} 무상증자로 1주당 {x}주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요."
PART = "{date} 전에 갖고 있던 주식은 무상증자로 1주당 {x}주를 더 받았어요. 1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는 넣지 않았어요."
T = "025620"
# 025620 의 data 브랜치 줄 (12-18): ['025620', '2016-05-23', 1/3] (reduce · 영수증 없음: 병합) · ['025620', '2021-08-02', 1.2] (bonus) · ['025620', '2022-12-19', 0.05]
JS = """
const T = '025620';
const M13 = { t: T, date: '2016-05-23', r: 1 / 3 }, B21 = { t: T, date: '2021-08-02', r: 1.2 }, M22 = { t: T, date: '2022-12-19', r: 0.05 };
// the exact S × UNIT a record set held just before D on D's share basis (sdiv.js sdivAdds' held), to show where it and the count disagree
const su = (v, D, bonus) => { const a = Sd.sdivAdds(v, T, HH).find((x) => x.date === D && !!x.bonus === bonus); return a ? a.held * UNIT : null; };
// 팔았어요's quantity for every share held on `date` (held.js sellAllUnits), as a sale record
const sellAll = (data, ps, date, id) => sell(T, date, H.sellAllUnits(v1(deckOf(T, ps), data), T, date) / UNIT, 1000, id);
const ev3 = (v) => H.unitEvents(v, T).filter((e) => e.kind === 3).map((e) => [e.date, e.r.qty]);
// the share count's units of stock T the day before D (heldUnits with D − 1 day: records dated before D)
const before = (v, D) => { const d = new Date(Date.parse(D + 'T00:00:00Z') - 86400000).toISOString().slice(0, 10); return H.heldUnits(v, d).get(T) || 0; };
// the share count's own new units for the 무상증자 or 주식배당 of day D (kind-3 events)
const got = (v, D) => H.unitEvents(v, T).filter((e) => e.kind === 3 && e.date === D).reduce((s, e) => s + e.u, 0);
"""


# 꾸러미는 Cx 의 것을 같이 써요 (test_v2_record_unheld 와 같은 까닭으로 이 파일이 끝나면 Cx._B 에서 빼고 지워요: 다음 파일이 새로 만들어요)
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


ymd = Cx.ymd


def test_copy_lines_used_here_are_the_existing_ones():
    """이 파일이 기대하는 줄은 src/copy/v2.js 의 그대로예요 (이 변경은 문구를 바꾸지 않아요)."""
    got = run("out = { bonus: Fm.C.rec.bonus, part: Fm.C.rec.bonusPart };")
    assert got == {"bonus": OLD, "part": PART}


def test_held_is_the_share_counts_own_units_before_the_day():
    """lots.heldOn(recs, t)(D): 그날 전에 주식 수가 1 단위 이상을 가졌는지. 몇 가지 포트폴리오 (025620 의 1:3 뒤 다 팔기 · 손으로 넣은 판매 · 그날 뒤의
    2:1 · 1:20) 와 여러 날에서 heldUnits (그 전날) ≥ 1 과 같아요. 사는 날 · 파는 날 · 병합 날 그 자체도 (그날의 기록은 '그 전' 이 아니에요).
    잘못된 입력 (기록 없음 · 날 없음 · 숫자 날 · 다른 종목) 은 false."""
    got = run("""
      const days = ['2016-03-02', '2016-03-03', '2016-05-23', '2018-03-02', '2018-03-03', '2021-08-02', '2022-03-02', '2022-03-03', '2022-12-19', '2022-12-20', '2026-12-17'];
      const decks = [];
      for (const later of [null, { t: T, date: '2022-12-19', r: 2 }, M22]) {
        const data = dataB([], [B21], later ? [M13, later] : [M13]);
        const ps = [buy(T, '2016-03-02', 10, 1000, 'a')];
        for (const q of [3.3333, 3.3332, 3.3324, 3, 1]) {
          const v = v1(deckOf(T, [...ps, buy(T, '2022-03-02', 5, 1000, 'b')], [sell(T, '2018-03-02', q, 1000, 's')]), data);
          if (H.belowZero(v) || !H.fracSalesOk(v, T)) continue;
          decks.push(v);
        }
      }
      const bad = [];
      let n = 0, yes = 0;
      for (const v of decks) {
        const on = L.heldOn(v, T);
        for (const D of days) { n++; const want = before(v, D) >= 1; if (want) yes++; if (on(D) !== want) bad.push([D, on(D), before(v, D)]); }
      }
      const v = decks[0];
      out = { decks: decks.length, n, yes, bad, junk: [L.heldOn(null, T)('2021-08-02'), L.heldOn(v, T)(''), L.heldOn(v, T)(null), L.heldOn(v, T)(20210802),
        L.heldOn(v, '005930')('2021-08-02'), L.heldOn(v, null)('2021-08-02'), L.heldOn(v, T)('2021-08-02')] };
    """)
    assert got["decks"] == 15 and got["bad"] == [] and 0 < got["yes"] < got["n"]
    assert got["junk"] == [False, False, False, False, False, False, False]


def test_025620_sold_out_after_its_1_to_3_merge_gets_no_bonus_line():
    """025620 모양 (data 브랜치의 세 줄 그대로): 2016-03-02 10주 → 2016-05-23 1:3 병합 (3.3333…주) → 2018-03-02 팔았어요의 다 팔기 3.3333주 (그날 기준
    0.0000333주가 남아요: 주식 수는 0) → 2021-08-02 무상증자 ×1.2 → 2022-03-02 5주 → 2022-12-19 1:20 병합 (0.25주).
    무상증자 줄 없음 (예전: 「2021년 8월 2일 전에 갖고 있던 주식은 무상증자로 1주당 0.2주를 더 받았어요. …」) · bonusUnheldFor 에 그날 · 병합 줄 둘은 그대로 ·
    주식 수 0.25 (무상증자가 더한 주식 0, 날마다 예전과 같아요). 다 팔지 않았으면 (3.3333주 × 0.2 = 0.67: 온주 0 · 몫 있음) rec.bonusPart 줄이 그대로."""
    got = run("""
      const data = dataB([], [B21], [M13, M22]);
      const ps = [buy(T, '2016-03-02', 10, 1000, 'a')];
      const sl = [sellAll(data, ps, '2018-03-02', 's')];
      const v = v1(deckOf(T, [...ps, buy(T, '2022-03-02', 5, 1000, 'b')], sl), data);
      const kept = v1(deckOf(T, [...ps, buy(T, '2022-03-02', 5, 1000, 'b')]), data);
      const at = (x, d) => (H.heldUnits(x, d).get(T) || 0) / UNIT;
      out = { qty: sl[0].qty, s: sheet(v, T, data), su: su(v, B21.date, true), before: before(v, B21.date), on: L.heldBeforeFor(v, T, B21.date), bon: L.bonusFor(v, T), unheld: L.bonusUnheldFor(v, T),
              ev3: ev3(v), counts: ['2018-03-01', '2018-03-02', '2021-08-02', '2022-03-02', '2022-12-19'].map((d) => at(v, d)),
              kept: sheet(kept, T, data), keptBon: L.bonusFor(kept, T), keptSu: su(kept, B21.date, true) };
    """)
    s = got["s"]
    assert got["qty"] == 3.3333 and got["su"] > 0 and got["before"] == 0
    assert got["on"] is False and got["bon"] == [] and got["unheld"] == [{"date": "2021-08-02", "r": 1.2, "x": 0.2}]
    assert len(s["splitLines"]) == 2 and s["full"] == s["splitLines"] and not any("무상증자" in x for x in s["full"])
    # 날마다의 주식 수 (오늘 기준: 1:3 과 1:20 을 지난 수) — 2018-03-01 10주 = 0.1667 · 다 판 뒤 0 · 무상증자 날 0 · 5주 = 0.25
    assert s["held"] == 0.25 and got["ev3"] == [] and got["counts"] == [0.1667, 0, 0, 0.25, 0.25]
    assert s["cp"] is None
    # 다 팔지 않은 포트폴리오: 그날 3.3333…주 → 줄이 그대로 (몫이 있으니 rec.bonusPart)
    k = got["kept"]
    assert got["keptSu"] > 30000 and got["keptBon"] == [{"date": "2021-08-02", "r": 1.2, "x": 0.2, "part": True}]
    assert f(PART, date="2021년 8월 2일", x="0.2") in k["full"]


def test_025620_shape_with_a_second_bonus_issue_never_shows_plus_zero():
    """위 모양 + 시험용 2023-06-01 무상증자 ×1.5 (2022-03-02 의 5주 → 2.5 → +2 · 몫 있음) · 1:20 병합 없이. 무상증자가 둘이지만 2021-08-02 는 주식 수가
    0 이던 날 → 짧은 꼴은 하지 않아요 (why 'unheld', 예전: 「무상증자로 2주가 늘었어요.」 와 「2021년 8월 2일 · 무상증자 · 1주당 0.2주 · +0주」) ·
    줄은 병합 줄과 2023-06-01 의 rec.bonusPart 뿐 · 주식 수 7 (늘어난 온주는 2023-06-01 의 2주뿐, 예전과 같아요)."""
    got = run("""
      const B23 = { t: T, date: '2023-06-01', r: 1.5 };
      const data = dataB([], [B21, B23], [M13]);
      const ps = [buy(T, '2016-03-02', 10, 1000, 'a')];
      const v = v1(deckOf(T, [...ps, buy(T, '2022-03-02', 5, 1000, 'b')], [sellAll(data, ps, '2018-03-02', 's')]), data);
      out = { s: sheet(v, T, data), unheld: L.bonusUnheldFor(v, T).map((e) => e.date), ev3: ev3(v), su: [su(v, B21.date, true), su(v, B23.date, true)],
              before: [before(v, B21.date), before(v, B23.date)] };
    """)
    s = got["s"]
    assert got["su"][0] > 0 and got["before"] == [0, 50000]
    assert s["why"] == "unheld" and s["cp"] is None and s["text"] is None
    assert got["unheld"] == ["2021-08-02"] and s["listed"] == ["2023-06-01"]
    assert s["full"] == s["splitLines"] + [f(PART, date="2023년 6월 1일", x="0.5")]
    assert s["held"] == 7 and got["ev3"] == [["2023-06-01", 2]]
    assert not any("+0주" in x for x in s["full"])


def test_025620_shape_with_stock_dividends_drops_the_line_and_the_row():
    """025620 모양에 주식배당: 2016-03-02 10주 → 1:3 병합 → 2018-03-02 다 팔기 (0.0000333주) → 시험용 주식배당 2018-12-27 x 0.05 → 2019-03-04 50주 →
    주식배당 2020-12-29 x 0.02 (+1) → 무상증자 2021-08-02 ×1.2 (51 × 0.2 = 10.2 → +10 · 몫 있음).
    2018-12-27 의 주식배당 줄이 없어요 (예전: 「2018년 12월 27일 전에 갖고 있던 주식은 주식배당으로 …」) · 짧은 꼴의 행도 없어요 (예전: 「… · +0주」) ·
    짧은 꼴은 「주식배당과 무상증자로 11주가 늘었어요.」 와 두 행 (+1 · +10) · 현금 줄 한 번 · 주식 수 61 (예전과 같아요).
    주식배당이 2018-12-27 하나뿐이면: 줄 없음 · 병합 줄만."""
    got = run("""
      const S18 = { t: T, date: '2018-12-27', x: 0.05 }, S20 = { t: T, date: '2020-12-29', x: 0.02 };
      const data = dataB([S18, S20], [B21], [M13]);
      const ps = [buy(T, '2016-03-02', 10, 1000, 'a')];
      const v = v1(deckOf(T, [...ps, buy(T, '2019-03-04', 50, 1000, 'b')], [sellAll(data, ps, '2018-03-02', 's')]), data);
      const one = dataB([S18], [], [M13]);
      const w = v1(deckOf(T, [...ps, buy(T, '2019-03-04', 50, 1000, 'b')], [sellAll(one, ps, '2018-03-02', 's')]), one);
      out = { s: sheet(v, T, data), sd: L.sdivsFor(v, T).map((e) => e.date), su: su(v, S18.date, false), before: before(v, S18.date), ev3: ev3(v),
              one: sheet(w, T, one), oneSd: L.sdivsFor(w, T), oneEv3: ev3(w) };
    """)
    s = got["s"]
    assert got["su"] > 0 and got["before"] == 0 and got["sd"] == ["2020-12-29"]
    assert not any("2018년 12월 27일" in x for x in s["full"]) and len(s["full"]) == 3
    cp, text = s["cp"], s["text"]
    assert s["why"] is None and cp["kind"] == "both" and cp["k"] == 11 and cp["part"] is True
    assert [(r["date"], r["n"]) for r in cp["rows"]] == [("2020-12-29", 1), ("2021-08-02", 10)]
    assert text["head"] == "주식배당과 무상증자로 11주가 늘었어요."
    assert text["rows"] == ["2020년 12월 29일 · 주식배당 · 1주당 0.02주 · +1주", "2021년 8월 2일 · 무상증자 · 1주당 0.2주 · +10주"]
    assert not any("+0주" in x for x in text["rows"])
    assert s["held"] == 61 and got["ev3"] == [["2020-12-29", 1], ["2021-08-02", 10]]
    one = got["one"]
    assert got["oneSd"] == [] and one["full"] == one["splitLines"] and len(one["full"]) == 1 and one["held"] == 50 and got["oneEv3"] == []


def test_half_a_unit_the_count_rounds_up_is_held_and_below_it_is_not():
    """시험용 1:2 병합 (2019-06-03) 앞에 1주를 사고 (2019-01-02, 병합 뒤 0.5주) 0.4999주를 팔면 (2019-07-01, 몫이 있는 날이라 받아들여요) 1 단위가
    남고, 시험용 병합 r (2020-06-01) 뒤에는 1 단위 × r: r = 0.5 이면 정확히 반 단위, 0.49 면 반 단위 밑, 0.51 이면 위. 주식배당 2020-12-29 x 0.02 ·
    무상증자 2021-08-02 ×1.2 · 2022-03-02 10주 · 무상증자 2023-06-01 ×1.5 (+5).
    주식 수는 그 남은 몫을 반올림해요: 0.5 · 0.51 이면 1 단위 (15.0001주), 0.49 면 0 (15주). 그래서 0.5 · 0.51: 그 두 날도 가진 날 → 주식배당 줄 ·
    무상증자 줄 (rec.bonusPart) 이 있고 짧은 꼴의 행도 있어요 (줄과 행이 같은 말). 0.49: 두 날 모두 줄이 없고 짧은 꼴은 하지 않아요 (why 'unheld').
    늘어난 온주는 셋 모두 2023-06-01 의 5주뿐. 그날의 몫 (lots.partOn): 0.5 · 0.51 은 주식 수 10.0001주 × 0.5 에서 반 단위를 남겼으니 rec.bonusPart,
    0.49 는 주식 수 10주 × 0.5 = 5주라 남긴 몫이 없어요 (정확한 합의 0.000049주는 주식 수에 없어요) → rec.bonus."""
    got = run("""
      const res = {};
      for (const r of [0.49, 0.5, 0.51]) {
        const data = dataB([{ t: T, date: '2020-12-29', x: 0.02 }], [B21, { t: T, date: '2023-06-01', r: 1.5 }],
          [{ t: T, date: '2019-06-03', r: 0.5 }, { t: T, date: '2020-06-01', r }]);
        const v = v1(deckOf(T, [buy(T, '2019-01-02', 1, 1000, 'a'), buy(T, '2022-03-02', 10, 1000, 'b')], [sell(T, '2019-07-01', 0.4999, 1000, 's')]), data);
        const sh = sheet(v, T, data);
        res[String(r)] = { ok: H.fracSalesOk(v, T) && !H.belowZero(v), su: [su(v, '2020-12-29', false), su(v, B21.date, true)], before: [before(v, '2020-12-29'), before(v, B21.date)],
          on: L.heldBeforeFor(v, T, B21.date), sd: L.sdivsFor(v, T).map((e) => e.date),
          bon: L.bonusFor(v, T).map((e) => [e.date, e.part]), held: sh.held, why: sh.why, rows: sh.cp ? sh.cp.rows.map((x) => [x.date, x.n]) : null,
          n: sh.full.length, ev3: ev3(v), bonusLine: sh.full.filter((x) => x.includes('2021년 8월 2일')) };
      }
      out = res;
    """)
    lo, half, hi = got["0.49"], got["0.5"], got["0.51"]
    assert all(0 < x < 0.5 for x in lo["su"]) and half["su"] == [0.5, 0.5] and all(x > 0.5 for x in hi["su"])
    assert lo["before"] == [0, 0] and half["before"] == [1, 1] and hi["before"] == [1, 1] and lo["ok"] and half["ok"] and hi["ok"]
    for g in (half, hi):
        assert g["on"] is True and g["sd"] == ["2020-12-29"] and g["bon"] == [["2021-08-02", True], ["2023-06-01", True]]
        assert g["bonusLine"] == [f(PART, date="2021년 8월 2일", x="0.2")]
        assert g["why"] is None and g["rows"] == [["2020-12-29", 0], ["2021-08-02", 0], ["2023-06-01", 5]]
        assert g["held"] == 15.0001 and g["ev3"] == [["2023-06-01", 5]]
    assert lo["on"] is False and lo["sd"] == [] and lo["bon"] == [["2023-06-01", False]] and lo["bonusLine"] == []
    assert lo["why"] == "unheld" and lo["rows"] is None and lo["n"] == 3
    assert lo["held"] == 15 and lo["ev3"] == [["2023-06-01", 5]]


def test_a_history_entry_the_count_leaves_at_zero_held_no_shares():
    """빼낸 종목 (history): 2016-03-02 10주 → 1:3 병합 → 2018-03-02 다 팔기 (0.0000333주 남음 · 주식 수는 0) → 2024-01-02 에 뺐어요. 포트폴리오의 기록은 2017-01-02 의
    100주. 무상증자 2021-08-02 ×1.2 (+20) · 시험용 2023-06-01 ×1.5 (+60): 포트폴리오의 기록은 몫이 없어요.
    history 는 그날들에 주식이 없던 것 → 줄은 몫이 없는 rec.bonus (예전: history 의 0.0000333주 때문에 rec.bonusPart 「… 1주가 안 되는 몫은 현금으로 …」) ·
    짧은 꼴은 history 때문에 막히지 않아요 (예전 why 'history'): 「무상증자로 80주가 늘었어요.」 · 두 행 · 현금 줄 없음 · 주식 수 180."""
    got = run("""
      const B23 = { t: T, date: '2023-06-01', r: 1.5 };
      const data = dataB([], [B21, B23], [M13]);
      const hp = [buy(T, '2016-03-02', 10, 1, 'hp')];
      const hs = [sellAll(data, hp, '2018-03-02', 'hs')];
      const v = v1(deckOf(T, [buy(T, '2017-01-02', 100, 1000, 'a')], [], { history: [{ t: T, out: '2024-01-02', purchases: hp, sales: hs }] }), data);
      const hset = { purchases: hp, sales: hs, splits: v.splits, [H.VIEW_SPLITS]: v[H.VIEW_SPLITS], createdAt: v.createdAt };
      out = { s: sheet(v, T, data), bon: L.bonusFor(v, T), hsu: [su(hset, B21.date, true), su(hset, B23.date, true)], hb: [before(hset, B21.date), before(hset, B23.date)] };
    """)
    s = got["s"]
    assert all(x > 0 for x in got["hsu"]) and got["hb"] == [0, 0]
    assert got["bon"] == [{"date": "2021-08-02", "r": 1.2, "x": 0.2, "part": False}, {"date": "2023-06-01", "r": 1.5, "x": 0.5, "part": False}]
    assert s["full"] == s["splitLines"] + [f(OLD, date="2021년 8월 2일", x="0.2"), f(OLD, date="2023년 6월 1일", x="0.5")]
    assert s["why"] is None and s["cp"]["kind"] == "bonus" and s["cp"]["k"] == 80 and s["cp"]["part"] is False
    assert s["text"]["head"] == "무상증자로 80주가 늘었어요." and s["text"]["cash"] is None
    assert [r["n"] for r in s["cp"]["rows"]] == [20, 60] and s["held"] == 180


def test_a_bonus_issue_still_read_times_r_follows_the_same_rule():
    """× r 로 읽는 무상증자 (#269 의 예외): 2016-03-02 2주 → 1:3 병합 (0.6667주) → 2019-06-03 ×1.1 (× r: 0.7333…주) → 2020-01-02 0.7333주 팔기 (온주로 읽으면
    0.6667주뿐이라 0 아래: 그래서 × r) → 시험용 2021-08-02 ×1.05 (그날 0.0000333주 · 주식 수는 0) → 2022-03-02 10주. 2021-08-02 의 rec.bonus 줄은 없어요
    (records.jsx 의 splitShown = lots.heldBeforeFor) · 2019-06-03 줄은 그대로 · why 'xr' 그대로 · 주식 수 10."""
    got = run("""
      const data = dataB([], [{ t: T, date: '2019-06-03', r: 1.1 }, { t: T, date: '2021-08-02', r: 1.05 }], [M13]);
      const v = v1(deckOf(T, [buy(T, '2016-03-02', 2, 1000, 'a'), buy(T, '2022-03-02', 10, 1000, 'b')], [sell(T, '2020-01-02', 0.7333, 1000, 's')]), data);
      out = { s: sheet(v, T, data), keep: [...H.bonusKept(v)], splits: L.splitsFor(v, T).map((s) => s.date), on: [L.heldBeforeFor(v, T, '2019-06-03'), L.heldBeforeFor(v, T, '2021-08-02')],
              before: (H.heldUnits(v, '2021-07-30').get(T) || 0) / UNIT };
    """)
    s = got["s"]
    assert got["keep"] == [T] and got["splits"] == ["2016-05-23", "2019-06-03", "2021-08-02"]
    assert got["on"] == [True, False] and got["before"] == 0
    assert [x for x in s["full"] if "무상증자" in x] == [f(OLD, date="2019년 6월 3일", x="0.1")]
    assert s["why"] == "xr" and s["cp"] is None and s["held"] == 10


def test_a_split_after_the_day_keeps_the_line_where_the_count_holds_a_unit():
    """#280 리뷰 (a): 025620 의 1:3 (2016-05-23) 과 ×1.2 (2021-08-02) 뒤에 시험용 분할 2:1 · 5:1 (2022-12-19) · 무상증자 2023-06-01 ×1.5.
    2016-03-02 10주 → 2018-03-02 손으로 넣은 3.3333주 판매 (팔았어요의 다 팔기 수량은 없어요: sellAllUnits null · 받아들여요: fracHeld · 0 아래 아님).
    그날 기준 정확한 합은 반 단위 밑 (0.333 단위) 이지만, 주식 수는 분할 뒤 기준으로 1 · 2 단위 (0.0001 · 0.0002주) 를 가졌어요 → 2021-08-02 줄이
    있어요 (rec.bonusPart, #279 처럼) · bonusUnheldFor 없음 · 짧은 꼴은 그날 뒤의 분할 때문에 하지 않아요 (why 'split') · 주식 수 15.0001 · 37.0002."""
    got = run("""
      const res = {};
      for (const lr of [2, 5]) {
        const data = dataB([], [B21, { t: T, date: '2023-06-01', r: 1.5 }], [M13, { t: T, date: '2022-12-19', r: lr }]);
        const ps = [buy(T, '2016-03-02', 10, 1000, 'a')];
        const v0 = v1(deckOf(T, ps), data);
        const v = v1(deckOf(T, [...ps, buy(T, '2022-03-02', 5, 1000, 'b')], [sell(T, '2018-03-02', 3.3333, 1000, 's')]), data);
        const sh = sheet(v, T, data);
        res[String(lr)] = { sellAll: H.sellAllUnits(v0, T, '2018-03-02'), frac: H.fracHeld(v0, T, '2018-03-02'), bz: H.belowZero(v), ok: H.fracSalesOk(v, T),
          su: su(v, B21.date, true), before: before(v, B21.date), on: L.heldBeforeFor(v, T, B21.date), bon: L.bonusFor(v, T).map((e) => [e.date, e.part]),
          unheld: L.bonusUnheldFor(v, T), line: sh.full.filter((x) => x.includes('2021년 8월 2일')), why: sh.why, held: sh.held, ev3: ev3(v) };
      }
      out = res;
    """)
    for lr, units, held, add in (("2", 1, 15.0001, 5), ("5", 2, 37.0002, 12)):
        g = got[lr]
        assert g["sellAll"] is None and g["frac"] is True and g["bz"] is None and g["ok"] is True
        assert 0 < g["su"] < 0.5 and g["before"] == units
        assert g["on"] is True and g["bon"] == [["2021-08-02", True], ["2023-06-01", True]] and g["unheld"] == []
        assert g["line"] == [f(PART, date="2021년 8월 2일", x="0.2")]
        assert g["why"] == "split" and g["held"] == held and g["ev3"] == [["2023-06-01", add]]


def test_a_merge_after_the_day_drops_the_line_where_the_count_holds_none():
    """#280 리뷰 (b) (main 에도 있던 것): 주식 수가 그날 전에 0 이면 줄이 없어요, 그날 기준 정확한 합이 반 단위를 넘어도.
    - 025620 의 세 줄 그대로 (1:3 · ×1.2 · 1:20): 10주 → 2018-03-02 손으로 넣은 3.3324 ~ 3.3332주 판매 (그날 기준 1.3 ~ 9.3 단위 남음, 1:20 뒤 기준
      0.47 단위 밑: 주식 수 0) · 팔았어요의 다 팔기 수량은 3.3333주
    - 반 단위 넘는 나머지와 그날 뒤의 1:2 병합 (2022-06-01): 2주 (2019-01-02) → 시험용 1:3 (2019-06-03) → 0.6666주 판매 (2019-07-01) → 그날 기준
      0.667 단위 → 1:2 병합 뒤 주식 수 0 (그 1:2 가 없으면 주식 수 1 단위: 줄이 있어요)
    - 1:3 앞의 1주 둘 (2016-03-02 · 2016-03-03) → 2018-03-02 0.6666주 판매: 기록마다 센 주식 수가 0 으로 닫혀요 (정확한 합은 0.667 단위)
    모두: 2021-08-02 줄 없음 (#279 · main: 「2021년 8월 2일 전에 갖고 있던 주식은 무상증자로 …」) · bonusUnheldFor 에 그날 · 늘어난 온주 없음 ·
    2022-03-02 의 사기 뒤 주식 수가 예전과 같아요."""
    got = run("""
      const rep = (v, data) => { const sh = sheet(v, T, data); return { bz: H.belowZero(v), ok: H.fracSalesOk(v, T), su: su(v, B21.date, true), before: before(v, B21.date),
        on: L.heldBeforeFor(v, T, B21.date), bon: L.bonusFor(v, T), unheld: L.bonusUnheldFor(v, T).map((e) => e.date), bonusLines: sh.full.filter((x) => x.includes('무상증자')),
        held: sh.held, ev3: ev3(v) }; };
      const real = {};
      {
        const data = dataB([], [B21], [M13, M22]);
        const ps = [buy(T, '2016-03-02', 10, 1000, 'a')];
        real.sellAll = H.sellAllUnits(v1(deckOf(T, ps), data), T, '2018-03-02');
        real.rows = [];
        for (let q = 33324; q <= 33332; q++) {
          const v = v1(deckOf(T, [...ps, buy(T, '2022-03-02', 5, 1000, 'b')], [sell(T, '2018-03-02', q / UNIT, 1000, 's')]), data);
          real.rows.push([q, rep(v, data)]);
        }
      }
      const M19 = { t: T, date: '2019-06-03', r: 1 / 3 };
      const deck2 = deckOf(T, [buy(T, '2019-01-02', 2, 1000, 'a'), buy(T, '2022-03-02', 10, 1000, 'b')], [sell(T, '2019-07-01', 0.6666, 1000, 's')]);
      const data2 = dataB([], [B21], [M19, { t: T, date: '2022-06-01', r: 0.5 }]);
      const half = rep(v1(deck2, data2), data2);
      const noMerge = dataB([], [B21], [M19]);
      const half0 = rep(v1(deck2, noMerge), noMerge);
      const data3 = dataB([], [B21], [M13]);
      const ps3 = [buy(T, '2016-03-02', 1, 1000, 'a'), buy(T, '2016-03-03', 1, 1000, 'a2')];
      const two = rep(v1(deckOf(T, [...ps3, buy(T, '2022-03-02', 5, 1000, 'b')], [sell(T, '2018-03-02', 0.6666, 1000, 's')]), data3), data3);
      out = { real, half, half0, two };
    """)
    assert got["real"]["sellAll"] == 33333 and len(got["real"]["rows"]) == 9
    cases = [r for _, r in got["real"]["rows"]] + [got["half"], got["two"]]
    for g in cases:
        assert g["bz"] is None and g["ok"] is True and g["before"] == 0
        assert g["on"] is False and g["bon"] == [] and g["unheld"] == ["2021-08-02"] and g["bonusLines"] == [] and g["ev3"] == []
    sus = [r["su"] for _, r in got["real"]["rows"]]
    assert all(1 < x < 10 for x in sus) and sus == sorted(sus, reverse=True)
    assert all(r["held"] == 0.25 for _, r in got["real"]["rows"])
    assert 0.5 < got["half"]["su"] < 1 and got["half"]["held"] == 5
    h0 = got["half0"]
    assert h0["ok"] is True and h0["before"] == 1 and h0["on"] is True and h0["unheld"] == [] and h0["held"] == 10.0001
    assert h0["bonusLines"] == [f(PART, date="2021년 8월 2일", x="0.2")]
    assert 0.5 < got["two"]["su"] < 1 and got["two"]["held"] == 5


def test_the_count_held_a_unit_and_added_no_share_so_a_part_was_left_out():
    """#280 리뷰 2회차의 E1: 1:3 앞의 2주 다섯 묶음 (2016-03-02 ~ 03-08 · 주식 수는 묶음마다 6,667 단위로 세어 3.3335주) → 2018-03-02 3.3334주 판매 (받아들여요:
    0 아래 아님 · 몫이 있는 날) → 2021-08-02 무상증자 ×1.2 → 2022-03-02 10주 → 시험용 2023-06-01 ×1.5. 주식 수는 그날 전에 1 단위 (0.0001주) 를 가졌고
    (정확한 합은 −0.67 단위) 새 온주는 0 → 줄은 rec.bonusPart 예요 (main, #280: rec.bonus 「… 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요.」, 늘어난 게 없는데) ·
    주식 수 14.0001 그대로."""
    got_ = run("""
      const B23 = { t: T, date: '2023-06-01', r: 1.5 };
      const data = dataB([], [B21, B23], [M13]);
      const ps = ['2016-03-02', '2016-03-03', '2016-03-04', '2016-03-07', '2016-03-08'].map((d, i) => buy(T, d, 2, 1000, 'p' + i));
      const v = v1(deckOf(T, [...ps, buy(T, '2022-03-02', 10, 1000, 'b')], [sell(T, '2018-03-02', 3.3334, 1000, 's')]), data);
      const sh = sheet(v, T, data);
      out = { bz: H.belowZero(v), ok: H.fracSalesOk(v, T), su: su(v, B21.date, true), before: before(v, B21.date), got: got(v, B21.date),
              bon: L.bonusFor(v, T).map((e) => [e.date, e.part]), line: sh.full.filter((x) => x.includes('2021년 8월 2일')), held: sh.held, ev3: ev3(v),
              cash: sh.text && sh.text.cash };
    """)
    g = got_
    assert g["bz"] is None and g["ok"] is True and g["su"] < 0 and g["before"] == 1 and g["got"] == 0
    assert g["bon"] == [["2021-08-02", True], ["2023-06-01", True]]
    assert g["line"] == [f(PART, date="2021년 8월 2일", x="0.2")]
    assert g["held"] == 14.0001 and g["ev3"] == [["2023-06-01", 4]]


def test_a_part_only_the_exact_sum_has_is_no_part_left_out():
    """025620 모양: 2016-03-02 10주 → 1:3 → 2018-03-02 다 팔기 3.3333주 (정확한 합에 0.0000333주, 주식 수는 0) → 2019-03-04 5주 → 무상증자 2021-08-02 ×1.2 ·
    시험용 2023-06-01 ×1.5. 주식 수는 5주 → +1 → 6주 → +3: 남긴 몫이 없어요 (5 × 0.2 = 1 · 6 × 0.5 = 3). 정확한 합은 5.0000333 × 0.2 처럼 몫이 있다고
    하지만 그 0.0000333주는 주식 수에 없어요 → 두 줄 모두 rec.bonus (main: rec.bonusPart 「… 1주가 안 되는 몫은 현금으로 …」) · 짧은 꼴
    「무상증자로 4주가 늘었어요.」 · +1 · +3 · 현금 줄 없음 · 주식 수 9."""
    g = run("""
      const B23 = { t: T, date: '2023-06-01', r: 1.5 };
      const data = dataB([], [B21, B23], [M13]);
      const ps = [buy(T, '2016-03-02', 10, 1000, 'a')];
      const v = v1(deckOf(T, [...ps, buy(T, '2019-03-04', 5, 1000, 'b')], [sellAll(data, ps, '2018-03-02', 's')]), data);
      const sh = sheet(v, T, data);
      out = { su: [su(v, B21.date, true), su(v, B23.date, true)], before: [before(v, B21.date), before(v, B23.date)], got: [got(v, B21.date), got(v, B23.date)],
              exactPart: Sd.sdivAdds(v, T, HH).map((a) => a.part), bon: L.bonusFor(v, T).map((e) => [e.date, e.part]), full: sh.full, cp: sh.cp, text: sh.text,
              held: sh.held };
    """)
    assert g["exactPart"] == [True, True] and all(x % 1 != 0 for x in g["su"])
    assert g["before"] == [50000, 60000] and g["got"] == [10000, 30000]
    assert g["bon"] == [["2021-08-02", False], ["2023-06-01", False]]
    assert g["full"][1:] == [f(OLD, date="2021년 8월 2일", x="0.2"), f(OLD, date="2023년 6월 1일", x="0.5")]
    assert g["cp"]["k"] == 4 and g["cp"]["part"] is False and [r["n"] for r in g["cp"]["rows"]] == [1, 3]
    assert g["text"]["head"] == "무상증자로 4주가 늘었어요." and g["text"]["cash"] is None and g["held"] == 9


def test_a_part_only_the_counts_rounding_has_is_no_part_left_out():
    """2019-03-04 5주 → 무상증자 2021-08-02 ×2 (5 × 1 = 5: 남긴 몫이 없어요) → 시험용 1:3 병합 2022-12-19. 주식 수는 오늘 기준으로 그날 전 1.6667주
    (16,667 단위) 를 가졌고 1.6666주 (16,666 단위) 를 더했어요: 위치마다 반올림한 것이지 남긴 몫이 아니에요 → rec.bonus 그대로 (주식 수만 읽으면
    rec.bonusPart 라고 잘못 말했을 거예요) · 주식 수 3.3333."""
    g = run("""
      const data = dataB([], [{ t: T, date: '2021-08-02', r: 2 }], [{ t: T, date: '2022-12-19', r: 1 / 3 }]);
      const v = v1(deckOf(T, [buy(T, '2019-03-04', 5, 1000, 'a')]), data);
      const sh = sheet(v, T, data);
      out = { su: su(v, '2021-08-02', true), before: before(v, '2021-08-02'), got: got(v, '2021-08-02'), bon: L.bonusFor(v, T).map((e) => [e.date, e.part]),
              line: sh.full.filter((x) => x.includes('2021년 8월 2일')), held: sh.held };
    """)
    assert g["su"] == 50000 and g["before"] == 16667 and g["got"] == 16666
    assert g["bon"] == [["2021-08-02", False]] and g["line"] == [f(OLD, date="2021년 8월 2일", x="1")]
    assert g["held"] == 3.3333
