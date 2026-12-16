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
 6. 예전에 몫까지 판 기록 (몫 판매 · 팔고 빼기) 은 그 무상증자를 예전처럼 × r 로 읽어요 (0 아래로 가지 않아요)
 7. 확인 안 된 주식 수 날 (spheld heldOver): 두 번 세지도 · 빼먹지도 않아요
 8. 표시를 모르는 held.js (main 의 511fd6f) 와 함께면 무상증자는 예전처럼 × r 한 번만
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
const lines = (v, t, data) => {
  const bonus = S.bonusRows(data);
  return [...L.splitsFor(v, t).map((s) => [s.date, S.splitLine(s, t, bonus, TODAY)]), ...L.sdivsFor(v, t).map((e) => [e.date, S.sdivLine(e, TODAY)]),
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
    """2.0 이 무상증자를 × r 로 읽던 때 저장한 기록: 몫 판매 (10.5 중 0.5) 나 팔고 빼기 (10.5) 가 무상증자 뒤에 있으면 그 무상증자는 예전처럼 × r (10 · 0) ·
    줄은 예전 줄. 무상증자 전의 몫 판매는 상관없어요 (온주로: 10 → 10)."""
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
