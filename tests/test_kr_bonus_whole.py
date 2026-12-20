# -*- coding: utf-8 -*-
"""한국 무상증자도 온주로만 세요 (Jack 2026-12-16 저녁 답 1 · 새 시험 파일) — src/v2/sdiv.js · held.js · lots.js · splitline.js 를 Node 로 돌려봐요.

Jack (그대로): "Every 무상증자 counts whole new shares, event by event, each portfolio on its own, as #256 does for 주식배당.
- Where a part of a share was dropped: 「{date} 전에 갖고 있던 주식은 무상증자로 1주당 {x}주를 더 받았어요. 1주가 안 되는 몫은 현금으로 주기 때문에
  주식 수에는 넣지 않았어요.」
- Where nothing was dropped, the existing 무상증자 line stays.
- Show in the PR that 셀트리온 100주 bought in 2016 reads 133주."
권리락 날 D 에 그 전 기록이 가진 주식 S 의 floor(S × (r − 1)) 주를 더하고 1주가 안 되는 몫은 세지 않아요 (주식배당과 같은 기계: sdiv.js sdivAdds).
주식배당과 무상증자는 날짜 순서로 한 사건씩 · 분할과 병합은 예전처럼 × r · 포트폴리오마다 따로 · 저장은 예전 그대로 (deck.splits 의 분할 · 표시 없음).
여기서 보는 것 (모두 이 파일의 고정 값 · data 브랜치를 읽지 않아요):
 1. 셀트리온: 2016 에 산 100주 → 주식배당 여덟 번 128 → 2025-06-09 무상증자 ×1.04 → 133 (5.12 의 0.12 는 빼요) · 줄 · 주식배당이 없으면 104 · 예전 줄
 2. HLB: 10주 → 10 · 100주 → 109
 3. 분할 · 병합과 섞여도 사건마다 (병합이 남긴 몫은 예전처럼 남아요)
 4. 두 포트폴리오 · 한 포트폴리오의 두 기록 · 사이의 판매
 5. 이미 저장한 분할 (deck.splits) 과 같은 사건은 한 번만 · 가게의 검사는 예전처럼 × r (화면보다 적게 세지 않아요) · 표시는 저장하지 않아요
 6. 온주로 읽으면 되읽히지 않는 기록 (0 아래로 가는 판매 · 온주에는 없는 몫의 판매: 예전에 몫까지 판 기록) 은 그 종목의 무상증자를 예전처럼 × r
    (#269 리뷰 B1 · S1) · 지금 받아 주는 판매 (병합이 남긴 몫 · 금액으로 넣은 종목을 다 팔기) 는 읽는 법을 바꾸지 않아요 · 넘치는 판매는 거절
 7. 확인 안 된 주식 수 날 (spheld heldOver): 두 번 세지도 · 빼먹지도 않아요
 8. 표시를 모르는 held.js (main 의 511fd6f) 와 함께면 무상증자는 예전처럼 × r 한 번만
 9. 병합 뒤 무상증자 (117670 처럼 · #269 리뷰 2차): 가게 (× r) 가 받지 않을 몫 판매는 팔았어요가 먼저 '날짜·수량·가격' 줄로 거절 (저장 줄이 아니에요)
10. 무상증자 없는 병합 종목에서도: 앞서 판 몫을 없애는 병합 전 날짜의 샀어요는 샀어요가 먼저 같은 줄로 거절 (main 에서는 저장 줄)
"""
import json
import os
import shutil
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_kr_sdiv_whole as W  # noqa: E402  (같은 Node 꾸러미: sdiv · held · lots · store · records · splitline · format · dayshare · spheld)

ROOT = W.ROOT
pytestmark = W.pytestmark


# 꾸러미는 W 의 것을 같이 써요. 이 파일이 끝나면 폴더를 지우고 W._B 에서도 빼요 (그래야 다음 파일 test_kr_sdiv_whole 이 새로 만들어요:
# W._cleanup 을 그대로 빌려 쓰면 폴더만 지워지고 경로가 남아 그 파일의 시험이 모두 실패해요)
@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    p = W._B.pop("p", None)
    if p:
        shutil.rmtree(p, ignore_errors=True)

PART = "{date} 전에 갖고 있던 주식은 무상증자로 1주당 {x}주를 더 받았어요. 1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는 넣지 않았어요."
OLD = "{date} 무상증자로 1주당 {x}주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요."
SDIV = W.LINE
CEL_BONUS = ("2025-06-09", 1.04)          # data branch 480c0b3f: ['068270', '2025-06-09', 1.04] · 영수증 bonus 20250528000411
HLB_BONUS = ("2023-08-02", 1.05)          # ['028300', '2023-08-02', 1.05] · 영수증 bonus 20230719000110

# data.json 의 모양: 주식배당 줄 (영수증 sdiv) · 무상증자 줄 (영수증 bonus) · 그 밖의 분할 줄 (영수증 없음)
BHELP = """
const sdRow = (e) => [e.t, e.date, Math.round((1 + e.x) * 1e9) / 1e9];
const sdRc = (e) => [e.t, e.date, Math.round((1 + e.x) * 1e9) / 1e9, 'sdiv', '20161201000001', 'seed', { rule: 'sdiv', dx: e.date, x: e.x }];
const bRc = (b) => [b.t, b.date, b.r, 'bonus', '20250528000411', 'dart', { rule: 'bonus', dx: b.date, x: Number((b.r - 1).toFixed(12)) }];
const dataB = (sd, bon, other = []) => ({ splits: [...sd.map(sdRow), ...bon.map((b) => [b.t, b.date, b.r]), ...other.map((s) => [s.t, s.date, s.r])],
  splitsKr: { rows: [...sd.map(sdRc), ...bon.map(bRc)] } });
// the sheet's lines as records.jsx lists them (a 무상증자 still read × r gets its line only where the records held shares before it: #276 리뷰 S1 의 뒤)
const lines = (v, t, data) => {
  const bonus = S.bonusRows(data);
  return [...L.splitsFor(v, t).filter((s) => !S.isBonus(bonus, t, s) || L.heldBeforeFor(v, t, s.date)).map((s) => [s.date, S.splitLine(s, t, bonus, TODAY)]),
    ...L.sdivsFor(v, t).map((e) => [e.date, S.sdivLine(e, TODAY)]),
    ...L.bonusFor(v, t).map((e) => [e.date, S.bonusWholeLine(e, TODAY)])].sort((a, b) => (a[0] < b[0] ? -1 : 1)).map((x) => x[1]);
};
const v1 = (deck, data) => appView({ v: 2, decks: [deck] }, data, TODAY).decks[0];
"""


def run(body, data=None):
    # one block: a body's own const data shadows the runner's
    return W.run("{\n" + BHELP + body + "\n}", data)


def part(date, x):
    return PART.replace("{date}", date).replace("{x}", x)


def old(date, x):
    return OLD.replace("{date}", date).replace("{x}", x)


def test_the_line_is_jacks_words_in_the_copy():
    """rec.bonusPart 는 Jack 의 줄 그대로 (src/copy/v2.js) · rec.bonus (예전 줄) 는 그대로예요."""
    src = open(os.path.join(ROOT, "src", "copy", "v2.js"), encoding="utf-8").read()
    assert f'bonusPart: "{PART}",' in src
    assert f'bonus: "{OLD}",' in src


def test_celltrion_100_shares_from_2016_read_133_with_the_stock_dividends_and_104_without():
    """셀트리온 100주 (2016-03-02): 주식배당 여덟 번 (#263 을 켠 첫 발행) 뒤 128 → 무상증자 ×1.04 의 5.12 → 5 → 133주 · 넣은 돈 그대로.
    줄: 주식배당 여덟 줄 + 무상증자 줄 (몫을 뺐으니 Jack 의 새 줄 · {x} 0.04). 주식배당 줄이 없는 지금 데이터 (#263 꺼짐): 100 × 0.04 = 4 (뺀 몫 없음) → 104 · 예전 줄."""
    got = run("""
      const sd = ev(CEL, CEL_X), bon = [{ t: CEL, date: '2025-06-09', r: 1.04 }];
      const dk = deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)]);
      const on = v1(dk, dataB(sd, bon)), off = v1(dk, dataB([], bon));
      out = { on: q(on, CEL), off: q(off, CEL), wonOn: L.ledger(on, CEL).putIn.won, wonOff: L.ledger(off, CEL).putIn.won,
              linesOn: lines(on, CEL, dataB(sd, bon)), linesOff: lines(off, CEL, dataB([], bon)),
              half: q(v1(deckOf(CEL, [buy(CEL, '2016-03-02', 50, 100000)]), dataB(sd, bon)), CEL) };
    """)
    assert got["on"] == 133 and got["off"] == 104
    assert got["half"] == 65                        # 50 → 52 · 53 · 54 · 56 · 57 · 58 · 60 · 63 (주식배당) → 63 × 0.04 = 2.52 → 2 → 65
    assert got["wonOn"] == got["wonOff"] == 10000000
    assert got["linesOn"][-1] == part("2025년 6월 9일", "0.04") and len(got["linesOn"]) == 9
    assert all("주식배당으로" in s for s in got["linesOn"][:8])
    assert got["linesOff"] == [old("2025년 6월 9일", "0.04")]


def test_hlb_10_shares_stay_10_and_100_read_109():
    """HLB 028300 (2022-06-02 매수): 주식배당 2022-12-28 (x 0.0429778) → 무상증자 2023-08-02 ×1.05. 10주 → 10 (0.43 · 0.5 둘 다 1주 안 돼요) ·
    100주 → 104 → 104 × 0.05 = 5.2 → 109. 주식배당이 없으면 10 → 10 (Jack 의 새 줄) · 100 → 105 (예전 줄)."""
    got = run("""
      const sd = ev(HLB, HLB_X), bon = [{ t: HLB, date: '2023-08-02', r: 1.05 }];
      const one = (n, s) => { const v = v1(deckOf(HLB, [buy(HLB, '2022-06-02', n, 50000)]), dataB(s, bon)); return { n: q(v, HLB), lines: lines(v, HLB, dataB(s, bon)) }; };
      out = { ten: one(10, sd), hundred: one(100, sd), tenOff: one(10, []), hundredOff: one(100, []) };
    """)
    assert got["ten"]["n"] == 10 and got["hundred"]["n"] == 109
    assert got["tenOff"]["n"] == 10 and got["hundredOff"]["n"] == 105
    assert got["ten"]["lines"][-1] == part("2023년 8월 2일", "0.05") == got["hundred"]["lines"][-1]
    assert got["tenOff"]["lines"] == [part("2023년 8월 2일", "0.05")]
    assert got["hundredOff"]["lines"] == [old("2023년 8월 2일", "0.05")]


def test_event_by_event_with_a_merge_and_a_split_in_between():
    """무상증자 ×1.5 (2020) → 병합 1:5 (×0.2, 2021) → 무상증자 ×1.3 (2022) → 분할 ×2 (2023). 9주: 9 + 4 = 13 → 2.6 (병합의 몫은 예전처럼 남아요) →
    2.6 × 0.3 = 0.78 → 0 → 2.6 → 5.2. 7주: 7 + 3 = 10 → 2 → 2 × 0.3 = 0.6 → 0 → 2 → 4. main 은 9 × 1.5 × 0.2 × 1.3 × 2 = 7.02."""
    got = run("""
      const t = '111111';
      const bon = [{ t, date: '2020-06-01', r: 1.5 }, { t, date: '2022-06-01', r: 1.3 }];
      const other = [{ t, date: '2021-06-01', r: 0.2 }, { t, date: '2023-06-01', r: 2 }];
      const data = dataB([], bon, other);
      const one = (n) => { const v = v1(deckOf(t, [buy(t, '2019-06-03', n, 10000)]), data); return { n: q(v, t), lines: lines(v, t, data) }; };
      out = { nine: one(9), seven: one(7), after: one(4) };
    """)
    assert got["nine"]["n"] == 5.2 and got["seven"]["n"] == 4
    assert got["nine"]["lines"] == [part("2020년 6월 1일", "0.5"), "2021년 6월 1일에 주식 5주가 1주로 합쳐졌어요. 그 전 기록은 합친 기준으로 맞춰 계산했어요.",
                                    part("2022년 6월 1일", "0.3"), "2023년 6월 1일에 주식 1주가 2주로 나뉘었어요. 그 전 기록은 나뉜 기준으로 맞춰 계산했어요."]
    # 4주: 4 + 2 = 6 (몫 없음 · 예전 줄) → 1.2 → 1.2 × 0.3 = 0.36 → 0 (몫 · 새 줄) → 1.2 → 2.4
    assert got["after"]["n"] == 2.4
    assert got["after"]["lines"][0] == old("2020년 6월 1일", "0.5") and got["after"]["lines"][2] == part("2022년 6월 1일", "0.3")


def test_each_portfolio_on_its_own_and_sales_in_between():
    """한 포트폴리오의 두 기록은 계좌 전체로 (13 + 13 = 26 주 × 0.04 = 1.04 → 1 → 27) · 두 포트폴리오는 따로 (13 × 0.04 = 0.52 → 0 · 13 + 13).
    무상증자 전 판매는 S 에서 빠지고 (30 − 5 = 25 → 26) · 그 뒤 판매는 새 수에서 (26 − 26 = 0) · 날 당일 산 것은 받지 않아요."""
    got = run("""
      const bon = [{ t: CEL, date: '2025-06-09', r: 1.04 }];
      const data = dataB([], bon);
      const two = v1(deckOf(CEL, [buy(CEL, '2024-01-02', 13, 1), buy(CEL, '2024-02-01', 13, 1)]), data);
      const st = appView({ v: 2, decks: [deckOf(CEL, [buy(CEL, '2024-01-02', 13, 1)], [], { id: 'a' }), deckOf(CEL, [buy(CEL, '2024-01-02', 13, 1)], [], { id: 'b' })] }, data, TODAY);
      const sold = v1(deckOf(CEL, [buy(CEL, '2024-01-02', 30, 1)], [sell(CEL, '2025-03-02', 5, 1)]), data);
      const all = v1(deckOf(CEL, [buy(CEL, '2024-01-02', 25, 1)], [sell(CEL, '2025-07-01', 26, 1)]), data);
      const onDay = v1(deckOf(CEL, [buy(CEL, '2025-06-09', 100, 1)]), data);
      out = { two: q(two, CEL), a: q(st.decks[0], CEL), b: q(st.decks[1], CEL), sold: q(sold, CEL), all: q(all, CEL), allBelow: H.belowZero(all),
              onDay: q(onDay, CEL), onDayLines: lines(onDay, CEL, data) };
    """)
    assert got["two"] == 27 and got["a"] == 13 and got["b"] == 13
    assert got["sold"] == 26 and got["all"] == 0 and got["allBelow"] is None
    assert got["onDay"] == 100 and got["onDayLines"] == []


def test_a_stored_split_counts_once_the_store_reads_it_as_before_and_the_mark_is_never_stored():
    """이미 저장된 무상증자 분할 (deck.splits · 표시 없음 · data.json 과 같은 사건, 며칠 다른 날짜도) 은 한 번만 (온주로) · 가게의 검사 (저장된 것만 읽어요) 는
    예전처럼 × r (104.52) 이라 화면의 104 를 다 파는 기록을 막지 않아요 · splitsToStore 는 { t, date, r } 만 저장해요 (bonus 표시 없음)."""
    got = run("""
      const bon = [{ t: CEL, date: '2025-06-09', r: 1.04 }];
      const data = dataB([], bon);
      const dk = deckOf(CEL, [buy(CEL, '2016-03-02', 100, 1), buy(CEL, '2020-01-02', 1, 1)], [], { splits: [{ t: CEL, date: '2025-06-09', r: 1.04 }] });
      const dk2 = deckOf(CEL, [buy(CEL, '2016-03-02', 101, 1)], [], { splits: [{ t: CEL, date: '2025-06-05', r: 1.04 }] });
      const v = v1(dk, data), v2 = v1(dk2, data);
      const plain = deckOf(CEL, [buy(CEL, '2016-03-02', 101, 1)]);
      const pv = v1(plain, data);
      const stored = L.splitsToStore(pv, CEL);
      const sellAll = { ...dk, sales: [sell(CEL, '2025-07-01', 105, 1)] };
      out = { v: q(v, CEL), v2: q(v2, CEL), store: q(dk, CEL), stored, storeProblem: St.deckProblem(sellAll, TODAY), screen: q(v1(sellAll, data), CEL),
              lines: lines(v2, CEL, data) };
    """)
    assert got["v"] == 105 and got["v2"] == 105                                    # 101 + floor(4.04) · 저장된 날짜 (06-05) 가 이겨요
    assert got["store"] == 105.04                                                  # 저장된 분할만: × 1.04
    assert got["stored"] == [{"t": "068270", "date": "2025-06-09", "r": 1.04}]
    assert got["storeProblem"] is None and got["screen"] == 0
    assert got["lines"] == [part("2025년 6월 5일", "0.04")]


def test_a_part_sold_before_this_change_keeps_that_bonus_times_r():
    """2.0 이 무상증자를 × r 로 읽던 때 저장한 기록: 몫 판매 (10.5 중 0.5: 온주 10 에는 몫이 없어요) 나 팔고 빼기 (10.5: 온주로는 −0.5) 는 온주로
    되읽히지 않으니 그 무상증자는 예전처럼 × r (10 · 0) · 줄은 예전 줄. 10 을 판 기록은 온주로도 0 이라 온주 그대로 · 새 줄."""
    got = run("""
      const bon = [{ t: HLB, date: '2023-08-02', r: 1.05 }];
      const data = dataB([], bon);
      const p = [buy(HLB, '2023-01-02', 10, 1)];
      const frac = v1(deckOf(HLB, p, [sell(HLB, '2023-09-01', 0.5, 1)]), data);
      const all = v1(deckOf(HLB, p, [sell(HLB, '2023-09-01', 10.5, 1)]), data);
      const whole = v1(deckOf(HLB, p, [sell(HLB, '2023-09-01', 10, 1)]), data);
      out = { frac: q(frac, HLB), all: q(all, HLB), whole: q(whole, HLB), below: [H.belowZero(frac), H.belowZero(all), H.belowZero(whole)],
              fracLines: lines(frac, HLB, data), wholeLines: lines(whole, HLB, data) };
    """)
    assert got["frac"] == 10 and got["all"] == 0 and got["whole"] == 0
    assert got["below"] == [None, None, None]
    assert got["fracLines"] == [old("2023년 8월 2일", "0.05")]
    assert got["wholeLines"] == [part("2023년 8월 2일", "0.05")]


def test_unconfirmed_share_count_days_count_whole_shares_once():
    """확인 안 된 주식 수 날 (spheld heldOver): 무상증자의 온주는 그 날 전이면 들어가고 (두 번 세지 않아요: 1주 × 1.05 의 0.05 는 없음) · 1주를 사서
    무상증자 (1 → 1) 뒤에 1주를 다 팔면 그 뒤 날에는 가진 것이 없어요 (예전: 0.05주가 남아 빼고 계산) · 20주면 21주가 그 날을 넘어요."""
    got = run("""
      const bon = [{ t: HLB, date: '2023-08-02', r: 1.05 }];
      const data = dataB([], bon);
      const one = v1(deckOf(HLB, [buy(HLB, '2023-01-02', 1, 1)], [sell(HLB, '2023-09-01', 1, 1)]), data);
      const twenty = v1(deckOf(HLB, [buy(HLB, '2023-01-02', 20, 1)]), data);
      out = { one: Sp.heldOver(one, HLB, '2024-01-02'), oneQ: q(one, HLB), before: Sp.heldOver(one, HLB, '2023-08-01'),
              twenty: Sp.heldOver(twenty, HLB, '2024-01-02'), twentyQ: q(twenty, HLB) };
    """)
    assert got["one"] is False and got["oneQ"] == 0 and got["before"] is True
    assert got["twenty"] is True and got["twentyQ"] == 21


def test_a_held_js_that_does_not_read_the_mark_counts_the_bonus_once_times_r():
    """sdiv.js sdivAdds 는 h.splitsOf 가 이미 × r 로 쓰는 무상증자에는 아무것도 더하지 않아요 (main 의 held.js 511fd6f 와 함께 묶여도 두 번 세지 않아요).
    그 held.js 의 VIEW_SPLITS 는 다른 Symbol 이라 표시도 보이지 않아요."""
    got = run("""
      const bon = [{ t: HLB, date: '2023-08-02', r: 1.05 }];
      const data = dataB([], bon);
      const v = v1(deckOf(HLB, [buy(HLB, '2023-01-02', 100, 1)]), data);
      const oldH = { ...HH, splitsOf: () => new Map([[HLB, [{ date: '2023-08-02', r: 1.05 }]]]) };
      out = { mine: Sd.sdivAdds(v, HLB, HH).map((a) => [a.date, a.n, a.part, a.bonus]), oldH: Sd.sdivAdds(v, HLB, oldH).length,
              same: H.VIEW_SPLITS === Sd.VIEW_SPLITS, marks: L.dataSdivs(data).splits };
    """)
    assert got["mine"] == [["2023-08-02", 5, False, True]] and got["oldH"] == 0 and got["same"] is True
    assert got["marks"] == [{"t": "028300", "date": "2023-08-02", "r": 1.05, "bonus": True}]


def test_only_a_row_with_its_own_bonus_receipt_is_marked():
    """표시는 영수증 bonus 의 같은 종목 · 날짜 · 배율에만 (splitline.isBonus 와 같은 짝): 다른 날 · 다른 배율 · 분할 영수증 · 영수증 없음은 예전처럼 × r 와 분할 줄."""
    got = run("""
      const data = { splits: [['000001', '2024-06-03', 1.5], ['000002', '2024-06-03', 1.5], ['000003', '2024-06-03', 1.5], ['000004', '2024-06-03', 1.5]],
        splitsKr: { rows: [['000001', '2024-06-03', 1.5, 'bonus'], ['000002', '2024-06-04', 1.5, 'bonus'], ['000003', '2024-06-03', 1.4, 'bonus'],
          ['000004', '2024-06-03', 1.5, 'split']] } };
      const qs = ['000001', '000002', '000003', '000004'].map((t) => q(v1(deckOf(t, [buy(t, '2024-01-02', 3, 1)]), data), t));
      out = { qs, marked: L.dataSdivs(data).splits.filter((s) => s.bonus).map((s) => s.t), rows: S.bonusRows(data).length };
    """)
    assert got["qs"] == [4, 4.5, 4.5, 4.5] and got["marked"] == ["000001"] and got["rows"] == 3


def test_the_ledger_and_the_kospi_comparison_keep_the_money():
    """새 주식은 돈이 들지 않은 묶음: 넣은 돈 그대로 · 평균 단가 = 넣은 돈 ÷ 133 · 다 팔면 남은 원가 0 · 판 돈의 수익은 넣은 돈 전부를 뺀 값."""
    got = run("""
      const sd = ev(CEL, CEL_X), bon = [{ t: CEL, date: '2025-06-09', r: 1.04 }];
      const data = dataB(sd, bon);
      const v = v1(deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)]), data);
      const Lg = L.ledger(v, CEL);
      const s = v1(deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)], [sell(CEL, '2025-07-01', 133, 200000)]), data);
      const Ls = L.ledger(s, CEL);
      out = { won: Lg.putIn.won, held: Lg.held / UNIT, lots: Lg.lots.map((l) => [l.kind, l.u / UNIT, l.won]), gain: Ls.sales[0].gain, left: q(s, CEL) };
    """)
    assert got["won"] == 10000000 and got["held"] == 133
    assert got["lots"][0] == ["buy", 100, 10000000] and got["lots"][-1] == ["sdiv", 5, 0] and len(got["lots"]) == 10   # 산 것 · 주식배당 8 · 무상증자 1
    assert got["gain"] == 133 * 200000 - 10000000 and got["left"] == 0


# ── #269 리뷰 (B1 · S1 · S2): 무상증자를 × r 로 두는 것은 기록이 온주로 되읽히지 않을 때만 · 지금의 판매는 읽는 법을 바꾸지 않아요 ──────────────────
SELL_PX = {"t": None, "cls": "kr", "price": 10000}


def sale_env(t):
    return json.dumps({**SELL_PX, "t": t})


def test_a_part_a_later_merge_leaves_sold_now_keeps_the_whole_count():
    """203400 처럼 (오늘 데이터의 줄 그대로 · 고정 값): 무상증자 ×1.8 (2025-12-01) → 병합 1:5 (×0.2, 2026-10-08) · 2025-06-02 에 7주 → 7 + 5 = 12 → 2.4주 ·
    새 줄. 병합이 남긴 0.4 를 팔면 2 (예전 코드: 2.12 · 줄이 예전 줄로) · 2.4 를 팔면 0 (예전: 0.12) · 2.52 는 거절 (가진 것보다 많아요) · 팔고 빼기의
    수량은 2.4 (예전: 없음)."""
    got = run("""
      const t = '203400';
      const data = dataB([], [{ t, date: '2025-12-01', r: 1.8 }], [{ t, date: '2026-10-08', r: 0.2 }]);
      const p = [buy(t, '2025-06-02', 7, 10000)];
      const base = v1(deckOf(t, p), data);
      const s = %s;
      const chk = (qty) => { const r = Rc.checkSale(base, t, { qty: String(qty), price: '10000', date: '2026-10-20' }, s, { today: TODAY });
        return r.ok ? { ok: true, qty: r.rec.qty } : { ok: false, why: r.why }; };
      const after = (qty) => v1(deckOf(t, p, [sell(t, '2026-10-20', qty, 10000)]), data);
      const bon = (v) => lines(v, t, data).filter((x) => x.includes('무상증자'));
      out = { base: q(base, t), baseLine: bon(base), c04: chk(0.4), c24: chk(2.4), c252: chk(2.52), c3: chk(3),
              a04: q(after(0.4), t), a04Line: bon(after(0.4)), a24: q(after(2.4), t), a24Below: H.belowZero(after(2.4)),
              all: H.sellAllUnits(base, t, '2026-10-20'), allAfter: H.sellAllUnits(after(0.4), t, '2026-10-21'), frac: Rc.fracSaleOk(base, t, '2026-10-20') };
    """ % sale_env("203400"))
    new = part("2025년 12월 1일", "0.8")
    assert got["base"] == 2.4 and got["baseLine"] == [new] and got["frac"] is True
    assert got["c04"] == {"ok": True, "qty": 0.4} and got["c24"] == {"ok": True, "qty": 2.4}
    assert got["c252"] == {"ok": False, "why": "tooMany"} and got["c3"] == {"ok": False, "why": "tooMany"}
    assert got["a04"] == 2 and got["a04Line"] == [new]
    assert got["a24"] == 0 and got["a24Below"] is None
    assert got["all"] == 24000 and got["allAfter"] == 20000


def test_the_other_bonus_then_merge_cases_keep_the_whole_count_after_a_part_sale():
    """304840 처럼: ×1.2 (2023-10-23) → 1:2 병합 (2026-11-20) · 3주 → 3 + 0 = 3 → 1.5 · 0.5 를 팔면 1 (예전 코드: 1.3).
    062970 처럼: ×1.5 (2026-03-24) → 1:2 병합 (2026-08-07) · 1주 → 1 → 0.5 · 0.5 를 팔면 0 (예전: 0.25)."""
    got = run("""
      const a = '304840', b = '062970';
      const da = dataB([], [{ t: a, date: '2023-10-23', r: 1.2 }], [{ t: a, date: '2026-11-20', r: 0.5 }]);
      const db = dataB([], [{ t: b, date: '2026-03-24', r: 1.5 }], [{ t: b, date: '2026-08-07', r: 0.5 }]);
      const pa = [buy(a, '2023-06-01', 3, 10000)], pb = [buy(b, '2026-01-05', 1, 10000)];
      const va = v1(deckOf(a, pa), da), vb = v1(deckOf(b, pb), db);
      const ok = (v, t, qty, date) => Rc.checkSale(v, t, { qty: String(qty), price: '10000', date }, { t, cls: 'kr', price: 10000 }, { today: TODAY }).ok;
      out = { a: q(va, a), aOk: ok(va, a, 0.5, '2026-11-25'), aAfter: q(v1(deckOf(a, pa, [sell(a, '2026-11-25', 0.5, 10000)]), da), a),
              b: q(vb, b), bOk: ok(vb, b, 0.5, '2026-08-10'), bAfter: q(v1(deckOf(b, pb, [sell(b, '2026-08-10', 0.5, 10000)]), db), b) };
    """)
    assert got["a"] == 1.5 and got["aOk"] is True and got["aAfter"] == 1
    assert got["b"] == 0.5 and got["bOk"] is True and got["bAfter"] == 0


def test_a_holding_put_in_by_amount_sold_in_full_after_a_bonus_leaves_nothing():
    """HLB 를 금액으로 넣기: 517,280원 ÷ 2023-01-02 종가 50,000원 = 10.3456주 · ×1.05 (2023-08-02) → 10.3456 × 0.05 = 0.51728 → 0 → 10.3456 · 새 줄.
    판 금액으로 다 팔면 (팔았어요 · 금액) 수량 10.3456 · 남는 것 0 (예전 코드: 0.5173주가 남았어요)."""
    got = run("""
      const imp = [{ t: HLB, amountWon: 517280, close: 50000, date: '2023-01-02', ccy: 'KRW' }];
      const data = dataB([], [{ t: HLB, date: '2023-08-02', r: 1.05 }]);
      const v = v1(deckOf(HLB, [], [], { imported: imp }), data);
      const r = Rc.checkSale(v, HLB, { amountWon: '600000', date: '2026-12-01' }, { t: HLB, cls: 'kr', price: 58000 }, { today: TODAY });
      const sold = v1(deckOf(HLB, [], [sell(HLB, '2026-12-01', r.ok ? r.rec.qty : 0, 58000)], { imported: imp }), data);
      out = { n: q(v, HLB), line: lines(v, HLB, data), ok: r.ok, qty: r.ok ? r.rec.qty : null, left: q(sold, HLB), below: H.belowZero(sold),
              soldLine: lines(sold, HLB, data) };
    """)
    assert got["n"] == 10.3456 and got["line"] == [part("2023년 8월 2일", "0.05")]
    assert got["ok"] is True and got["qty"] == 10.3456 and got["left"] == 0 and got["below"] is None
    assert got["soldLine"] == [part("2023년 8월 2일", "0.05")]


def test_records_that_do_not_read_back_whole_keep_times_r_and_never_block_other_stocks():
    """한미약품 128940 처럼 (#269 리뷰 S1): ×1.02 무상증자 일곱 번 (2017–2023) · 2016 에 10주 → 2.0 이 × r 로 읽던 때 11.487주 중 11주를 판 기록.
    온주로는 10 − 11 = −1 이라 되읽히지 않으니 그 종목은 예전처럼 × r: 0.4869주 (−1주가 아니에요) · 0 아래로 가는 종목 없음 · 같은 포트폴리오의
    005930 1주 판매는 받아요 ('가진 것보다 많아요' 아님) · 005930 기록 하나를 지워도 '지우면 판 주식이 …' 로 막지 않아요. 예전 HLB 의 몫 판매
    (10.5 중 0.5 · × r 로 10) 뒤에 10주를 파는 것도 받아요 (10.5 는 몫이 없어 받지 않아요)."""
    got = run("""
      const t = '128940', u = '005930';
      const days = ['2017-03-02', '2018-03-02', '2019-03-04', '2020-03-02', '2021-03-02', '2022-03-02', '2023-03-02'];
      const data = dataB([], days.map((date) => ({ t, date, r: 1.02 })));
      const dk = { id: 'dh', name: 'p', createdAt: '2016-01-04', holdings: [{ t, nk: t, target: 0.5 }, { t: u, nk: u, target: 0.5 }],
        purchases: [buy(t, '2016-03-02', 10, 100000), buy(u, '2024-01-02', 5, 70000), buy(u, '2024-02-01', 1, 70000)],
        sales: [sell(t, '2024-01-02', 11, 300000)], splits: days.map((date) => ({ t, date, r: 1.02 })) };
      const v = v1(dk, data);
      const c = Rc.checkSale(v, u, { qty: '1', price: '70000', date: '2026-12-01' }, { t: u, cls: 'kr', price: 70000 }, { today: TODAY });
      const del = Rc.withoutRecord({ v: 2, decks: [v] }, 'dh', { list: 'purchases', index: 2, rec: v.purchases[2], entry: null }, TODAY);
      const hb = dataB([], [{ t: HLB, date: '2023-08-02', r: 1.05 }]);
      const hv = v1(deckOf(HLB, [buy(HLB, '2023-01-02', 10, 1)], [sell(HLB, '2023-09-01', 0.5, 1)]), hb);
      const hs = (qty) => Rc.checkSale(hv, HLB, { qty, price: '1', date: '2026-12-01' }, { t: HLB, cls: 'kr', price: 1 }, { today: TODAY });
      out = { n: q(v, t), below: H.belowZero(v), keep: [...H.bonusKept(v)], sale: c.ok ? 'ok' : c.why, del: del.ok ? 'ok' : del.why,
              hq: q(hv, HLB), h10: hs('10').ok, h105: hs('10.5').ok ? 'ok' : hs('10.5').why, hAll: H.sellAllUnits(hv, HLB, '2026-12-01') };
    """)
    assert abs(got["n"] - 0.4869) < 1e-9 and got["below"] is None and got["keep"] == ["128940"]
    assert got["sale"] == "ok" and got["del"] == "ok"
    assert got["hq"] == 10 and got["h10"] is True and got["h105"] == "input" and got["hAll"] == 100000


def test_pond_group_through_the_app_path_reads_12_and_refuses_the_part():
    """#269 리뷰 S2: 폰드그룹 472850 (×1.780175 · 권리락 2026-01-02) · 2025-12-30 에 7주 → 앱의 길 (lots.dataSdivs 가 표시한 줄) 로는 7 + floor(5.461225) =
    12주 · 새 줄 · 넣은 돈 14만원 그대로 · 12.4612 판매는 받지 않아요 (몫이 없어요) · 12 는 받아요 · 13 은 가진 것보다 많아요.
    (tests/test_kr_bonus_on.py 의 끝에서 끝까지 시험은 표시 없는 줄의 길: 12.4612 · 그 시험은 그대로 두었어요)"""
    got = run("""
      const t = '472850';
      const data = dataB([], [{ t, date: '2026-01-02', r: 1.780175 }]);
      const v = v1(deckOf(t, [buy(t, '2025-12-30', 7, 20000)]), data);
      const c = (qty) => { const r = Rc.checkSale(v, t, { qty, price: '11000', date: '2026-12-02' }, { t, cls: 'kr', price: 11000 }, { today: TODAY });
        return r.ok ? { ok: true, qty: r.rec.qty } : { ok: false, why: r.why }; };
      out = { n: q(v, t), won: Math.round(L.ledger(v, t).putIn.won), line: lines(v, t, data), frac: Rc.fracSaleOk(v, t, '2026-12-02'),
              part: c('12.4612'), more: c('12.4613'), all: c('12'), over: c('13') };
    """)
    assert got["n"] == 12 and got["won"] == 140000 and got["frac"] is False
    assert got["line"] == [part("1월 2일", "0.780175")]
    assert got["part"] == {"ok": False, "why": "input"} and got["more"] == {"ok": False, "why": "input"}
    assert got["all"] == {"ok": True, "qty": 12} and got["over"] == {"ok": False, "why": "tooMany"}


def test_a_merge_then_a_bonus_refuses_the_part_sale_in_the_form_never_with_the_storage_line():
    """#269 리뷰 2차 (117670 처럼 · 고정 값만): 2025-01-02 에 15주 → 병합 ×0.1 (2025-07-09) 1.5 (몫 0.5 는 예전처럼 남아요) → 무상증자 ×2
    (2026-10-21) 1.5 + floor(1.5) = 2.5. 가게는 저장한 분할로 × r 이라 3 (몫 없음): 무상증자 뒤 날짜의 몫 판매 0.5 는 가게가 받지 않아요.
    그래서 팔았어요의 검사가 가게의 검사도 먼저 해서 '날짜·수량·가격을 다시 확인해 주세요' (why input · 수량 칸) 로 거절해요 ('이 기기에서는
    기록을 저장할 수 없어요' 가 아니에요). 같은 0.5 를 병합 날 (그리고 무상증자 전날) 에 판 것으로 적으면 저장돼요. 팔고 빼기 (2.5 · 무상증자 뒤)
    도 같은 줄로 거절 · 병합 날의 1.5 는 저장. 날짜 · 수량을 모두 돌려 봐도 검사가 받은 기록은 언제나 저장되고 (withRecord 가 null 이 아니에요)
    거절은 input · tooMany 뿐이에요. 샀어요와 지우기도 저장의 줄 (store-fail) 로 가는 길이 없어요."""
    got = run("""
      const t = '111111';
      const data = dataB([], [{ t, date: '2026-10-21', r: 2 }], [{ t, date: '2025-07-09', r: 0.1 }]);
      const s = { t, cls: 'kr', price: 20000 };
      const v = v1(deckOf(t, [buy(t, '2025-01-02', 15, 2000)]), data);
      const store = { v: 2, decks: [v] };
      const sale = (deck, qty, date) => {
        const st = { v: 2, decks: [deck] };
        const c = Rc.checkSale(deck, t, { qty: String(qty), price: '20000', date }, s, { today: TODAY });
        return c.ok ? { ok: true, saved: Rc.withRecord(st, deck.id, 'sales', c.rec, TODAY) != null } : { ok: false, why: c.why, field: c.field };
      };
      const sweep = [];
      for (const date of ['2025-07-09', '2025-07-10', '2026-10-20', '2026-10-21', '2026-12-01', TODAY])
        for (const qty of ['0.5', '1', '1.5', '2', '2.5', '3', '0.25']) sweep.push([date, qty, sale(v, qty, date)]);
      const all = (date) => { const u = H.sellAllUnits(v, t, date); return { qty: u == null ? null : u / UNIT, res: u == null ? null : sale(v, u / UNIT, date) }; };
      const b = Rc.checkPurchase(v, t, { qty: '1', price: '20000', date: '2026-12-01' }, s, { today: TODAY });
      const b2 = Rc.checkPurchase(v, t, { qty: '5', price: '2000', date: '2025-01-03' }, s, { today: TODAY });
      // a portfolio that sold the part on the 병합 day and bought more after the 무상증자, saved through the forms (the store keeps the
      // splits they need): every record deleted in turn
      const keep = (deck, list, c) => JSON.parse(JSON.stringify(Rc.withRecord({ v: 2, decks: [deck] }, deck.id, list, c.rec, TODAY).decks[0]));
      let d2 = keep(v, 'sales', Rc.checkSale(v, t, { qty: '0.5', price: '20000', date: '2025-07-09' }, s, { today: TODAY }));
      d2 = keep(v1(d2, data), 'purchases', Rc.checkPurchase(v1(d2, data), t, { qty: '1', price: '20000', date: '2026-12-01' }, s, { today: TODAY }));
      const v2 = v1(d2, data);
      const dels = ['purchases', 'sales'].flatMap((list) => v2[list].map((rec, index) => {
        const r = Rc.withoutRecord({ v: 2, decks: [v2] }, v2.id, { list, index, rec, entry: null }, TODAY);
        return [list, index, r.ok ? (St.deckProblem(r.data.decks[0], TODAY) ? 'unreadable' : 'ok') : r.why];
      }));
      out = { n: q(v, t), frac: Rc.fracSaleOk(v, t, '2026-12-01'), fracMerge: Rc.fracSaleOk(v, t, '2025-07-09'), sweep,
              allAfter: all('2026-12-01'), allMerge: all('2025-07-09'),
              buy: b.ok ? Rc.withRecord(store, v.id, 'purchases', b.rec, TODAY) != null : b.why,
              buyBefore: b2.ok ? Rc.withRecord(store, v.id, 'purchases', b2.rec, TODAY) != null : b2.why,
              n2: q(v2, t), stored: (d2.splits || []).map((x) => [x.date, x.r]), dels, line: lines(v, t, data) };
    """)
    assert got["n"] == 2.5 and got["frac"] is True and got["fracMerge"] is True
    assert got["line"][-1] == part("10월 21일", "1")          # 1.5 × 1 = 1.5 → 1 (0.5 는 빼요)
    res = {(d, qty): r for d, qty, r in got["sweep"]}
    # the part sale after the 무상증자: refused by the form, on the quantity, with the input line (never taken and then not saved)
    for d in ("2026-10-21", "2026-12-01", "2026-12-15"):
        assert res[(d, "0.5")] == {"ok": False, "why": "input", "field": "qty"}, (d, res[(d, "0.5")])
        assert res[(d, "2.5")] == {"ok": False, "why": "input", "field": "qty"}, (d, res[(d, "2.5")])
        assert res[(d, "2")] == {"ok": True, "saved": True} and res[(d, "1")] == {"ok": True, "saved": True}
        assert res[(d, "3")]["why"] == "tooMany"
    # the same part sale dated on the 병합 (or any day before the 무상증자): saved
    for d in ("2025-07-09", "2025-07-10", "2026-10-20"):
        assert res[(d, "0.5")] == {"ok": True, "saved": True}, (d, res[(d, "0.5")])
        assert res[(d, "1.5")] == {"ok": True, "saved": True} and res[(d, "2")]["why"] == "tooMany"
    # no path to the storage line: whatever the form takes is saved, and it refuses only with input or tooMany
    assert all(r["saved"] for r in res.values() if r["ok"]), got["sweep"]
    assert {r["why"] for r in res.values() if not r["ok"]} <= {"input", "tooMany"}, got["sweep"]
    # 팔고 빼기: every share held on the date. After the 무상증자 2.5 is refused like the part sale; on the 병합 day 1.5 is saved
    assert got["allAfter"] == {"qty": 2.5, "res": {"ok": False, "why": "input", "field": "qty"}}
    assert got["allMerge"] == {"qty": 1.5, "res": {"ok": True, "saved": True}}
    # 샀어요 after the 무상증자 and before the 병합: taken and saved
    assert got["buy"] is True and got["buyBefore"] is True
    # deleting: the purchase that holds the sold part is refused with the below line, the rest delete and read back
    assert got["n2"] == 3 and sorted(got["stored"]) == [["2025-07-09", 0.1], ["2026-10-21", 2]]   # 1.5 − 0.5 = 1 → 2 · + 1
    assert got["dels"] == [["purchases", 0, "below"], ["purchases", 1, "ok"], ["sales", 0, "ok"]], got["dels"]


def test_a_back_dated_purchase_that_would_take_a_sold_part_away_is_refused_in_the_form_on_a_merge_deck():
    """#269 리뷰 2차 S2 (고정 값만 · 무상증자 없는 병합만의 종목): 2025-01-02 에 15주 → 병합 ×0.1 (2025-07-09) 1.5 → 2025-08-01 에 몫 0.5 판매 (저장) → 1.
    그 뒤 병합 전 날짜 (2025-01-03) 의 샀어요 5주는 가게가 받지 않아요 (20 → 2.0: 앞서 판 0.5 의 몫이 그날 없어요). main 에서는 샀어요가 받은 뒤
    '이 기기에서는 기록을 저장할 수 없어요' 였고, 이제는 샀어요가 먼저 '날짜·수량·가격을 다시 확인해 주세요' (why input · 수량 칸) 로 거절해요.
    10주 (25 → 2.5) 와 병합 뒤 날짜의 1주는 저장돼요. 1–12주를 모두 넣어 봐도 받은 것은 언제나 저장되고 거절은 input 뿐이에요."""
    got = run("""
      const t = '111111';
      const data = dataB([], [], [{ t, date: '2025-07-09', r: 0.1 }]);
      const s = { t, cls: 'kr', price: 40000 };
      const v0 = v1(deckOf(t, [buy(t, '2025-01-02', 15, 4000)]), data);
      const c0 = Rc.checkSale(v0, t, { qty: '0.5', price: '40000', date: '2025-08-01' }, s, { today: TODAY });
      const s0 = c0.ok ? Rc.withRecord({ v: 2, decks: [v0] }, v0.id, 'sales', c0.rec, TODAY) : null;
      const v = v1(JSON.parse(JSON.stringify(s0.decks[0])), data);
      const b = (qty, date) => { const c = Rc.checkPurchase(v, t, { qty: String(qty), price: '4000', date }, s, { today: TODAY });
        return c.ok ? { ok: true, saved: Rc.withRecord({ v: 2, decks: [v] }, v.id, 'purchases', c.rec, TODAY) != null } : { ok: false, why: c.why, field: c.field }; };
      const sweep = [];
      for (let n = 1; n <= 12; n++) for (const date of ['2025-01-03', '2025-07-09', '2025-08-02']) sweep.push([n, date, b(n, date)]);
      out = { before: q(v0, t), sold: c0.ok && s0 != null, after: q(v, t), five: b(5, '2025-01-03'), ten: b(10, '2025-01-03'), late: b(1, '2025-08-02'), sweep };
    """)
    assert got["before"] == 1.5 and got["sold"] is True and got["after"] == 1
    assert got["five"] == {"ok": False, "why": "input", "field": "qty"}
    assert got["ten"] == {"ok": True, "saved": True} and got["late"] == {"ok": True, "saved": True}
    res = [r for _, _, r in got["sweep"]]
    assert all(r["saved"] for r in res if r["ok"]), got["sweep"]                 # 받은 것은 언제나 저장 (저장 줄로 가는 길이 없어요)
    assert {r["why"] for r in res if not r["ok"]} == {"input"}, got["sweep"]
    # 병합 전 날짜에 n 주를 더하면 15 + n 의 1/10 · 몫이 있어야 (15 + n 이 10 의 배수가 아니어야) 앞서 판 0.5 가 읽혀요
    for n, date, r in got["sweep"]:
        if date == "2025-01-03":
            assert r["ok"] is ((15 + n) % 10 != 0), (n, r)
        else:
            assert r == {"ok": True, "saved": True}, (n, date, r)
