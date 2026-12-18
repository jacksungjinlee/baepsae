# -*- coding: utf-8 -*-
"""기록 시트: 1만분의 1주의 반도 안 남은 날은 주식이 없던 날이에요 (#279 리뷰 S1 · 새 시험 파일) — src/v2/lots.js · reccompact.js 를 Node 로 돌려봐요.

#279 의 리뷰가 찾은 것 (main 에도 있던 것): 기록 시트는 "그날 바로 전에 주식을 가졌다" 를 S > 1e-9 주로 판단했어요. 그런데 1:3 처럼 비율 × 10,000 이
정수가 아닌 병합 뒤에 팔았어요가 내미는 수량 (sellAllUnits) 으로 다 팔면, 정확한 합에 1만분의 1주보다 작은 나머지가 남을 수 있어요 (025620: 2016-03-02
10주 → 2016-05-23 1:3 병합 → 2018-03-02 3.3333주 다 팔기 → 0.0000333주). 주식 수는 그것을 0 으로 보여 주고 무상증자가 더하는 주식도 0 인데, 시트는
「2021년 8월 2일 전에 갖고 있던 주식은 무상증자로 1주당 0.2주를 더 받았어요. …」 를 보여 줬어요 (참이 아니에요). 짧은 꼴은 "+0주" 줄을 보여 줄 수
있었어요. 이제 "가졌다" 는 그날 기준 S × UNIT ≥ 0.5 (반 단위 이상: 주식 수가 단위를 반올림하는 규칙, held.js fracHeld 의 x >= 0.5 와 같아요,
lots.someHeld) 이고, 시트가 그것을 판단하는 곳 모두 (lots.heldBeforeFor · sdivsFor · bonusEvents 의 part · reccompact.compactWhy) 에 같이 써요.
주식 수는 바뀌지 않아요 (그런 날 floor(S × x) 는 0). 새 문구는 없어요 (줄이 빠지거나, 몫이 없으면 rec.bonusPart 대신 이미 있는 rec.bonus).
여기서 보는 것 (모두 이 파일의 고정 값 · data 브랜치를 읽지 않아요):
 1. someHeld 의 경계: 반 단위 이상만
 2. 025620 모양 · 무상증자: 줄이 없어요 · 주식 수 그대로 · 다 팔지 않았으면 줄이 그대로
 3. 025620 모양 · 무상증자 둘: 짧은 꼴은 하지 않아요 (why 'unheld') · 어디에도 "+0주" 가 없어요
 4. 025620 모양 · 주식배당: 그날 줄이 없고 짧은 꼴 줄도 없어요 · 주식 수 그대로 · 하나뿐이면 줄 없음
 5. 정확히 반 단위 (병합 1:2 뒤 1 단위): 가진 날 (줄 · 행이 있어요) · 0.49 단위는 없던 날 · 주식 수의 반올림과 같은 말
 6. 빼낸 종목 (history) 에 반 단위도 안 남았으면: 그날 그 기록은 주식이 없던 것 (rec.bonus · 짧은 꼴의 'history' 아님)
 7. × r 로 읽는 무상증자 (#269 의 예외) 도 같은 규칙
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
// the S × UNIT a record set held just before D (sdiv.js sdivAdds, the reader the count floors) for the whole-share event of that day
const su = (v, D, bonus) => { const a = Sd.sdivAdds(v, T, HH).find((x) => x.date === D && !!x.bonus === bonus); return a ? a.held * UNIT : null; };
// 팔았어요's quantity for every share held on `date` (held.js sellAllUnits), as a sale record
const sellAll = (data, ps, date, id) => sell(T, date, H.sellAllUnits(v1(deckOf(T, ps), data), T, date) / UNIT, 1000, id);
const ev3 = (v) => H.unitEvents(v, T).filter((e) => e.kind === 3).map((e) => [e.date, e.r.qty]);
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


def test_held_means_at_least_half_a_unit():
    """lots.someHeld(S): S (그날 기준 주식 수) × H.UNIT ≥ 0.5. 0 · 음수 · NaN · 반 단위 밑은 없던 것, 반 단위 · 1 단위 · 1주는 가진 것."""
    got = run("""
      out = [0.5 / UNIT, 1 / UNIT, 1, 0.49999 / UNIT, 1 / 3 / UNIT, 1e-9, 0, -1, NaN, null, undefined, '1'].map((s) => L.someHeld(s));
    """)
    assert got == [True, True, True, False, False, False, False, False, False, False, False, False]


def test_025620_sold_out_after_its_1_to_3_merge_gets_no_bonus_line():
    """025620 모양 (data 브랜치의 세 줄 그대로): 2016-03-02 10주 → 2016-05-23 1:3 병합 (3.3333…주) → 2018-03-02 팔았어요의 다 팔기 3.3333주 (그날 기준
    0.0000333주가 남아요: 반 단위의 2/3) → 2021-08-02 무상증자 ×1.2 → 2022-03-02 5주 → 2022-12-19 1:20 병합 (0.25주).
    무상증자 줄 없음 (예전: 「2021년 8월 2일 전에 갖고 있던 주식은 무상증자로 1주당 0.2주를 더 받았어요. …」) · bonusUnheldFor 에 그날 · 병합 줄 둘은 그대로 ·
    주식 수 0.25 (무상증자가 더한 주식 0, 날마다 예전과 같아요). 다 팔지 않았으면 (3.3333주 × 0.2 = 0.67: 온주 0 · 몫 있음) rec.bonusPart 줄이 그대로."""
    got = run("""
      const data = dataB([], [B21], [M13, M22]);
      const ps = [buy(T, '2016-03-02', 10, 1000, 'a')];
      const sl = [sellAll(data, ps, '2018-03-02', 's')];
      const v = v1(deckOf(T, [...ps, buy(T, '2022-03-02', 5, 1000, 'b')], sl), data);
      const kept = v1(deckOf(T, [...ps, buy(T, '2022-03-02', 5, 1000, 'b')]), data);
      const at = (x, d) => (H.heldUnits(x, d).get(T) || 0) / UNIT;
      out = { qty: sl[0].qty, s: sheet(v, T, data), su: su(v, B21.date, true), on: L.heldBeforeFor(v, T, B21.date), bon: L.bonusFor(v, T), unheld: L.bonusUnheldFor(v, T),
              ev3: ev3(v), counts: ['2018-03-01', '2018-03-02', '2021-08-02', '2022-03-02', '2022-12-19'].map((d) => at(v, d)),
              kept: sheet(kept, T, data), keptBon: L.bonusFor(kept, T), keptSu: su(kept, B21.date, true) };
    """)
    s = got["s"]
    assert got["qty"] == 3.3333 and 0 < got["su"] < 0.5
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
    """위 모양 + 시험용 2023-06-01 무상증자 ×1.5 (2022-03-02 의 5주 → 2.5 → +2 · 몫 있음) · 1:20 병합 없이. 무상증자가 둘이지만 2021-08-02 는 반 단위도
    없던 날 → 짧은 꼴은 하지 않아요 (why 'unheld', 예전: 「무상증자로 2주가 늘었어요.」 와 「2021년 8월 2일 · 무상증자 · 1주당 0.2주 · +0주」) ·
    줄은 병합 줄과 2023-06-01 의 rec.bonusPart 뿐 · 주식 수 7 (늘어난 온주는 2023-06-01 의 2주뿐, 예전과 같아요)."""
    got = run("""
      const B23 = { t: T, date: '2023-06-01', r: 1.5 };
      const data = dataB([], [B21, B23], [M13]);
      const ps = [buy(T, '2016-03-02', 10, 1000, 'a')];
      const v = v1(deckOf(T, [...ps, buy(T, '2022-03-02', 5, 1000, 'b')], [sellAll(data, ps, '2018-03-02', 's')]), data);
      out = { s: sheet(v, T, data), unheld: L.bonusUnheldFor(v, T).map((e) => e.date), ev3: ev3(v), su: [su(v, B21.date, true), su(v, B23.date, true)] };
    """)
    s = got["s"]
    assert 0 < got["su"][0] < 0.5 and got["su"][1] > 50000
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
      out = { s: sheet(v, T, data), sd: L.sdivsFor(v, T).map((e) => e.date), su: su(v, S18.date, false), ev3: ev3(v),
              one: sheet(w, T, one), oneSd: L.sdivsFor(w, T), oneEv3: ev3(w) };
    """)
    s = got["s"]
    assert 0 < got["su"] < 0.5 and got["sd"] == ["2020-12-29"]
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


def test_exactly_half_a_unit_is_held_and_just_below_is_not():
    """시험용 병합 r (2019-06-03) 앞에 1주를 사고 (2019-01-02) 0.9999주를 팔면 (2019-03-04) 그날 기준 1 단위 × r 이 남아요: r = 0.5 이면 정확히 반 단위,
    0.49 면 반 단위 밑, 0.51 이면 위. 주식배당 2020-12-29 x 0.02 · 무상증자 2021-08-02 ×1.2 · 2022-03-02 10주 · 무상증자 2023-06-01 ×1.5 (+5).
    반 단위 이상 (0.5 · 0.51): 그 두 날도 가진 날 → 주식배당 줄 · 무상증자 줄 (rec.bonusPart) 이 있고 짧은 꼴의 행도 있어요 (줄과 행이 같은 말).
    0.49: 두 날 모두 줄이 없고 짧은 꼴은 하지 않아요 (why 'unheld'). 주식 수의 반올림과 같은 말: 남은 1 단위 × r 을 주식 수는 0.5 이상이면 1 단위 (15.0001주),
    밑이면 0 (15주) 으로 세요. 늘어난 온주는 셋 모두 2023-06-01 의 5주뿐."""
    got = run("""
      const res = {};
      for (const r of [0.49, 0.5, 0.51]) {
        const data = dataB([{ t: T, date: '2020-12-29', x: 0.02 }], [B21, { t: T, date: '2023-06-01', r: 1.5 }], [{ t: T, date: '2019-06-03', r }]);
        const v = v1(deckOf(T, [buy(T, '2019-01-02', 1, 1000, 'a'), buy(T, '2022-03-02', 10, 1000, 'b')], [sell(T, '2019-03-04', 0.9999, 1000, 's')]), data);
        const sh = sheet(v, T, data);
        res[String(r)] = { su: [su(v, '2020-12-29', false), su(v, B21.date, true)], on: L.heldBeforeFor(v, T, B21.date), sd: L.sdivsFor(v, T).map((e) => e.date),
          bon: L.bonusFor(v, T).map((e) => [e.date, e.part]), held: sh.held, why: sh.why, rows: sh.cp ? sh.cp.rows.map((x) => [x.date, x.n]) : null,
          n: sh.full.length, ev3: ev3(v), bonusLine: sh.full.filter((x) => x.includes('2021년 8월 2일')) };
      }
      out = res;
    """)
    lo, half, hi = got["0.49"], got["0.5"], got["0.51"]
    assert all(0 < x < 0.5 for x in lo["su"]) and half["su"] == [0.5, 0.5] and all(x > 0.5 for x in hi["su"])
    for g in (half, hi):
        assert g["on"] is True and g["sd"] == ["2020-12-29"] and g["bon"] == [["2021-08-02", True], ["2023-06-01", True]]
        assert g["bonusLine"] == [f(PART, date="2021년 8월 2일", x="0.2")]
        assert g["why"] is None and g["rows"] == [["2020-12-29", 0], ["2021-08-02", 0], ["2023-06-01", 5]]
        assert g["held"] == 15.0001 and g["ev3"] == [["2023-06-01", 5]]
    assert lo["on"] is False and lo["sd"] == [] and lo["bon"] == [["2023-06-01", True]] and lo["bonusLine"] == []
    assert lo["why"] == "unheld" and lo["rows"] is None and lo["n"] == 2
    assert lo["held"] == 15 and lo["ev3"] == [["2023-06-01", 5]]


def test_a_history_entry_left_with_less_than_half_a_unit_held_no_shares():
    """빼낸 종목 (history): 2016-03-02 10주 → 1:3 병합 → 2018-03-02 다 팔기 (0.0000333주 남음) → 2024-01-02 에 뺐어요. 포트폴리오의 기록은 2017-01-02 의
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
      out = { s: sheet(v, T, data), bon: L.bonusFor(v, T), hsu: [su(hset, B21.date, true), su(hset, B23.date, true)] };
    """)
    s = got["s"]
    assert all(0 < x < 0.5 for x in got["hsu"])
    assert got["bon"] == [{"date": "2021-08-02", "r": 1.2, "x": 0.2, "part": False}, {"date": "2023-06-01", "r": 1.5, "x": 0.5, "part": False}]
    assert s["full"] == s["splitLines"] + [f(OLD, date="2021년 8월 2일", x="0.2"), f(OLD, date="2023년 6월 1일", x="0.5")]
    assert s["why"] is None and s["cp"]["kind"] == "bonus" and s["cp"]["k"] == 80 and s["cp"]["part"] is False
    assert s["text"]["head"] == "무상증자로 80주가 늘었어요." and s["text"]["cash"] is None
    assert [r["n"] for r in s["cp"]["rows"]] == [20, 60] and s["held"] == 180


def test_a_bonus_issue_still_read_times_r_follows_the_same_rule():
    """× r 로 읽는 무상증자 (#269 의 예외): 2016-03-02 2주 → 1:3 병합 (0.6667주) → 2019-06-03 ×1.1 (× r: 0.7333…주) → 2020-01-02 0.7333주 팔기 (온주로 읽으면
    0.6667주뿐이라 0 아래: 그래서 × r) → 시험용 2021-08-02 ×1.05 (그날 0.0000333주: 반 단위 밑) → 2022-03-02 10주. 2021-08-02 의 rec.bonus 줄은 없어요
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
