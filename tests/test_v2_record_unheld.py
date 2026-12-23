# -*- coding: utf-8 -*-
"""기록 시트: 주식이 없던 날의 무상증자 줄은 없어요 (#276 리뷰 S1 의 뒤 · 새 시험 파일) — src/v2/lots.js · reccompact.js 를 Node 로 돌려봐요.

#276 의 리뷰가 찾은 것: 주식을 다 팔고 나중에 다시 산 종목의 기록 시트가, 기록에 주식이 0주였던 날의 무상증자에도 「{date} 무상증자로 1주당 {x}주를 더
받았어요. …」 줄을 보여 줬어요 (받지 않은 주식을 받았다고 해요). 주식 수는 이미 맞았어요 (그날 더한 주식 0). 이제 무상증자 줄은 그 권리락 날 바로 전에 기록이
주식을 가졌던 날에만 나와요 — 주식 수가 읽는 것과 같은 S (sdiv.js sdivAdds) 로 판단해서, 줄과 주식 수가 서로 다른 말을 할 수 없어요. 주식배당 줄
(lots.sdivsFor) 은 처음부터 이 규칙이었어요. 새 문구는 없어요 (줄이 빠질 뿐이에요).
여기서 보는 것 (모두 이 파일의 고정 값 · data 브랜치를 읽지 않아요):
 1. 셀트리온 100주 (2016) 를 2025-01-10 에 다 팔고 10주를 다시 산 종목: 주식배당 여덟 줄만 · 2025-06-09 무상증자 줄 없음 · 주식 수 10 · 짧은 꼴은
    예전처럼 하지 않아요 (why 'unheld')
 2. 무상증자만 있는 종목: 두 무상증자 사이에 다 팔면 앞의 줄만 · 리뷰의 S2 모양 (2018 · 2020 · 2022 중 가운데 날에 0주) 은 2018 · 2022 줄만
 3. 빼낸 종목 (history): 그날 아직 포트폴리오에 있고 주식을 가졌으면 줄이 남고, 그 전에 뺐으면 없어요 (주식배당 줄과 같은 규칙)
 4. × r 로 읽는 무상증자 (#269 의 예외): 같은 규칙 (주식이 있던 날만 rec.bonus 줄)
 5. 분할 · 병합 줄은 그대로: 회사 주식에 일어난 일과 그 전 기록을 읽는 법을 말해서, 주식이 없던 날에도 맞아요
 6. 줄과 주식 수가 모든 날에 같은 말: 산 날 · 판 날 · 다 팔기 · 반 팔기 · 다시 사기를 섞은 포트폴리오마다, 무상증자 날의 줄 ⇔ 그날 S > 0 ⇔ (늘어난 온주가
    있으면) 줄이 있어요 · 주식배당 줄도 같아요
"""
import json
import os
import shutil
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_v2_record_compact as Cx  # noqa: E402  (같은 꾸러미 · 도우미: dataB · v1 · sheet · full · buy · sell · deckOf · 셀트리온의 x)

pytestmark = Cx.pytestmark
W = Cx.W
OLD = "{date} 무상증자로 1주당 {x}주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요."
PART = "{date} 전에 갖고 있던 주식은 무상증자로 1주당 {x}주를 더 받았어요. 1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는 넣지 않았어요."
SPLIT = "{date}에 주식 1주가 {r}주로 나뉘었어요. 그 전 기록은 나뉜 기준으로 맞춰 계산했어요."


# 꾸러미는 Cx 의 것을 같이 써요 (test_kr_bonus_whole 과 같은 까닭으로 이 파일이 끝나면 Cx._B 에서 빼고 지워요: 다음 파일이 새로 만들어요)
@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    p = Cx._B.pop("p", None)
    if p:
        shutil.rmtree(p, ignore_errors=True)


def run(body, data=None):
    return Cx.run(body, data)


def f(tpl, **kw):
    for k, v in kw.items():
        tpl = tpl.replace("{" + k + "}", str(v))
    return tpl


ymd = Cx.ymd


def test_copy_lines_used_here_are_the_existing_ones():
    """이 파일이 기대하는 줄은 src/copy/v2.js 의 그대로예요 (이 변경은 문구를 바꾸지 않아요)."""
    got = run("out = { bonus: Fm.C.rec.bonus, part: Fm.C.rec.bonusPart, sdiv: Fm.C.rec.sdiv, split: Fm.C.rec.split };")
    assert got == {"bonus": OLD, "part": PART, "sdiv": W.LINE, "split": SPLIT}


def test_sold_out_before_the_bonus_issue_and_bought_back_gets_no_bonus_line():
    """셀트리온 100주 (2016-03-02) → 주식배당 여덟 번 128주 → 2025-01-10 에 128주 다 팔기 → 2025-06-09 무상증자 ×1.04 (그날 0주) → 2025-07-01 에 10주.
    줄: 주식배당 여덟 줄만 (그날들엔 주식이 있었어요) · 무상증자 줄 없음 (예전: 「2025년 6월 9일 무상증자로 1주당 0.04주를 더 받았어요. …」) · 주식 수 10
    (무상증자가 더한 주식 0, 예전과 같아요) · 짧은 꼴은 예전처럼 하지 않아요 (why 'unheld'). 팔지 않았으면 (133주) 무상증자 줄이 그대로 있어요."""
    got = run("""
      const data = dataB(ev(CEL, CEL_X), [CEL_B]);
      const v = v1(deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000), buy(CEL, '2025-07-01', 10, 170000)], [sell(CEL, '2025-01-10', 128, 150000)]), data);
      const kept = v1(deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)]), data);
      out = { s: sheet(v, CEL, data), bon: L.bonusFor(v, CEL), unheld: L.bonusUnheldFor(v, CEL), on: L.heldBeforeFor(v, CEL, CEL_B.date),
              add: H.unitEvents(v, CEL).filter((e) => e.kind === 3 && e.date === CEL_B.date).length,
              keptFull: full(kept, CEL, data), keptBon: L.bonusFor(kept, CEL), keptUnheld: L.bonusUnheldFor(kept, CEL) };
    """)
    s = got["s"]
    assert s["held"] == 10 and got["add"] == 0 and got["on"] is False
    assert s["full"] == [f(W.LINE, date=ymd(d), x=str(x)) for d, x in W.CEL_X]
    assert not any("무상증자" in x for x in s["full"])
    assert got["bon"] == [] and got["unheld"] == [{"date": "2025-06-09", "r": 1.04, "x": 0.04}]
    assert s["cp"] is None and s["why"] == "unheld" and s["text"] is None
    # 다 팔지 않은 포트폴리오: 무상증자 줄 (128 × 0.04 = 5.12 → 5 · 몫을 뺐으니 rec.bonusPart) 그대로
    assert got["keptBon"] == [{"date": "2025-06-09", "r": 1.04, "x": 0.04, "part": True}] and got["keptUnheld"] == []
    assert got["keptFull"][-1] == f(PART, date="2025년 6월 9일", x="0.04")


def test_bonus_only_stock_sold_out_between_two_bonus_issues_keeps_the_first_line_only():
    """HLB 100주 (2023-01-02) → 2023-08-02 ×1.05 → 105 → 2024-01-02 에 105주 다 팔기 → 시험용 2024-08-01 ×1.1 (그날 0주) → 2024-09-02 에 10주.
    줄은 2023-08-02 의 rec.bonus 하나 (100 × 0.05 = 5: 뺀 몫 없음) · 2024-08-01 줄 없음 · 주식 수 10 · why 'unheld' (짧은 꼴 없음)."""
    got = run("""
      const data = dataB([], [HLB_B, { t: HLB, date: '2024-08-01', r: 1.1 }]);
      const v = v1(deckOf(HLB, [buy(HLB, '2023-01-02', 100, 50000), buy(HLB, '2024-09-02', 10, 60000)], [sell(HLB, '2024-01-02', 105, 60000)]), data);
      out = { s: sheet(v, HLB, data), unheld: L.bonusUnheldFor(v, HLB).map((e) => e.date), keep: [...H.bonusKept(v)] };
    """)
    s = got["s"]
    assert got["keep"] == [] and s["held"] == 10
    assert s["full"] == [f(OLD, date="2023년 8월 2일", x="0.05")]
    assert got["unheld"] == ["2024-08-01"] and s["listed"] == ["2023-08-02"]
    assert s["cp"] is None and s["why"] == "unheld"


def test_the_review_s2_shape_keeps_the_lines_of_the_days_with_shares():
    """#276 리뷰 S2 모양: 100주 (2017-03-02) → 2018-06-01 ×1.1 (110) → 2019-03-04 에 110주 다 팔기 → 2020-06-01 ×1.1 (0주) → 2021-03-02 에 40주 →
    2022-06-01 ×1.1 (44). 뺀 몫이 없는 무상증자 셋: 2018 · 2022 의 rec.bonus 줄만 · 2020 줄 없음 · 44주 · why 'unheld'."""
    got = run("""
      const T = '000660';
      const data = dataB([], ['2018-06-01', '2020-06-01', '2022-06-01'].map((date) => ({ t: T, date, r: 1.1 })));
      const v = v1(deckOf(T, [buy(T, '2017-03-02', 100, 1), buy(T, '2021-03-02', 40, 1)], [sell(T, '2019-03-04', 110, 1)]), data);
      out = { s: sheet(v, T, data), unheld: L.bonusUnheldFor(v, T).map((e) => e.date) };
    """)
    s = got["s"]
    assert s["held"] == 44
    assert s["full"] == [f(OLD, date="2018년 6월 1일", x="0.1"), f(OLD, date="2022년 6월 1일", x="0.1")]
    assert got["unheld"] == ["2020-06-01"] and s["why"] == "unheld" and s["cp"] is None


def test_a_history_entry_counts_only_while_it_was_still_in_the_portfolio():
    """빼낸 종목 (history) 의 기록은 그날 아직 포트폴리오에 있었을 때만 (주식배당 줄과 같은 규칙: lots.sdivsFor):
    (a) history 가 2023-08-02 무상증자 날 100주를 가졌고 (2023-09-01 에 105주 다 팔고 09-05 에 뺐어요) 포트폴리오의 기록 (2024-09-02 에 10주) 은 그날
        0주 → 2023-08-02 줄은 남아요 (그 기록이 받았어요) · 2024-08-01 (history 도 0주) 은 없어요 · why 'history'.
    (b) history 가 주식을 가진 채 2023-07-01 에 빠졌으면 (판 기록 없음) 2023-08-02 에는 이 포트폴리오에 없었어요 → 그 줄은 없어요 · 2023-09-01 에 산 10주는
        2024-08-01 에 1주를 받아요 (10 × 0.1) → 그 줄만."""
    got = run("""
      const data = dataB([], [HLB_B, { t: HLB, date: '2024-08-01', r: 1.1 }]);
      const ha = [{ t: HLB, out: '2023-09-05', purchases: [buy(HLB, '2023-01-02', 100, 50000)], sales: [sell(HLB, '2023-09-01', 105, 60000)] }];
      const a = v1(deckOf(HLB, [buy(HLB, '2024-09-02', 10, 60000)], [], { history: ha }), data);
      const hb = [{ t: HLB, out: '2023-07-01', purchases: [buy(HLB, '2023-01-02', 100, 50000)], sales: [] }];
      const b = v1(deckOf(HLB, [buy(HLB, '2023-09-01', 10, 60000)], [], { history: hb }), data);
      out = { a: sheet(a, HLB, data), b: sheet(b, HLB, data), aOn: [L.heldBeforeFor(a, HLB, '2023-08-02'), L.heldBeforeFor(a, HLB, '2024-08-01')],
              bOn: [L.heldBeforeFor(b, HLB, '2023-08-02'), L.heldBeforeFor(b, HLB, '2024-08-01')] };
    """)
    a, b = got["a"], got["b"]
    assert got["aOn"] == [True, False] and a["full"] == [f(OLD, date="2023년 8월 2일", x="0.05")] and a["why"] == "history" and a["held"] == 10
    assert got["bOn"] == [False, True] and b["full"] == [f(OLD, date="2024년 8월 1일", x="0.1")] and b["held"] == 11


def test_a_bonus_issue_still_read_times_r_gets_its_line_only_where_shares_were_held():
    """× r 로 읽는 무상증자 (#269 의 예외: 2.0 이 몫까지 세던 때의 기록, HLB 10주 → ×1.05 → 10.5주 다 팔기): 그 종목의 무상증자는 모두 × r 이고 줄은
    rec.bonus (splitsFor · splitLine). 2023-08-02 (10주) 줄은 남고, 시험용 2024-08-01 ×1.1 (그날 0주: 10 × 1.05 − 10.5) 줄은 없어요 (records.jsx 가 같은
    규칙으로 빼요: lots.heldBeforeFor). 2024-09-02 에 산 10주 → 10. why 'xr' 는 그대로 (짧은 꼴 없음)."""
    got = run("""
      const data = dataB([], [HLB_B, { t: HLB, date: '2024-08-01', r: 1.1 }]);
      const v = v1(deckOf(HLB, [buy(HLB, '2023-01-02', 10, 50000), buy(HLB, '2024-09-02', 10, 60000)], [sell(HLB, '2023-09-01', 10.5, 60000)]), data);
      out = { s: sheet(v, HLB, data), keep: [...H.bonusKept(v)], splits: L.splitsFor(v, HLB).map((s) => s.date), bon: L.bonusFor(v, HLB),
              on: [L.heldBeforeFor(v, HLB, '2023-08-02'), L.heldBeforeFor(v, HLB, '2024-08-01')] };
    """)
    s = got["s"]
    assert got["keep"] == [W.HLB] and got["bon"] == [] and got["splits"] == ["2023-08-02", "2024-08-01"]
    assert got["on"] == [True, False] and s["held"] == 10
    assert s["full"] == [f(OLD, date="2023년 8월 2일", x="0.05")]
    assert s["cp"] is None and s["why"] == "xr"


def test_split_and_merge_lines_stay_on_a_day_with_no_shares():
    """분할 · 병합 줄은 그대로예요: 「{date}에 주식 1주가 {r}주로 나뉘었어요. 그 전 기록은 나뉜 기준으로 맞춰 계산했어요.」 는 회사 주식에 일어난 일과 그 전
    기록을 읽는 법이라 주식이 없던 날에도 맞아요. 10주 (2019-01-02) → 2019-06-03 에 다 팔기 → 시험용 2:1 분할 2020-01-02 → 2021-01-04 에 5주."""
    got = run("""
      const T = '000660';
      const data = dataB([], [], [{ t: T, date: '2020-01-02', r: 2 }]);
      const v = v1(deckOf(T, [buy(T, '2019-01-02', 10, 1), buy(T, '2021-01-04', 5, 1)], [sell(T, '2019-06-03', 10, 1)]), data);
      out = { s: sheet(v, T, data), on: L.heldBeforeFor(v, T, '2020-01-02') };
    """)
    s = got["s"]
    assert got["on"] is False and s["held"] == 5
    assert s["full"] == [f(SPLIT, date="2020년 1월 2일", r="2")] and s["splitLines"] == s["full"]


def test_the_line_and_the_share_count_agree_on_every_day():
    """줄과 주식 수가 같은 말: 셀트리온의 주식배당 여덟 번 + 무상증자 둘 (2025-06-09 ×1.04 · 시험용 2025-11-03 ×1.5) 에 산 날 다섯 · 판 날 다섯 (다 팔기 ·
    반 팔기) · 다시 사기 셋을 섞은 포트폴리오마다 (0 아래로 가는 것 · × r 예외는 빼요), 날마다:
      무상증자 줄이 있다 ⇔ 그날 S (sdiv.js sdivAdds 의 held, 주식 수가 floor(S × x) 하는 바로 그 수) > 0 ⇔ lots.heldBeforeFor
      그날 늘어난 온주가 있으면 (held.js 의 kind 3) 줄이 있어요 · 줄이 없으면 늘어난 주식도 없어요
      기록이 그날 전에 있는 무상증자는 bonusFor 또는 bonusUnheldFor 의 하나에만 (예전 시트의 목록 = 둘을 합친 것)
      주식배당 줄 (sdivsFor) 도 ⇔ S > 0 (처음부터 같은 규칙)."""
    got = run("""
      const B2 = { t: CEL, date: '2025-11-03', r: 1.5 };
      const data = dataB(ev(CEL, CEL_X), [CEL_B, B2]);
      const buys = ['2016-03-02', '2019-06-03', '2025-06-09', '2025-07-01', '2025-11-03'];
      const sales = [null, '2017-06-01', '2025-01-10', '2025-06-09', '2025-08-01'];
      const bad = [], seen = { decks: 0, days: 0, listed: 0, unheld: 0, added: 0, sdivListed: 0, sdivUnheld: 0 };
      for (const b1 of buys) for (const sd of sales) for (const mode of ['all', 'half']) for (const b2 of [null, '2025-03-04', '2025-09-01']) {
        if (sd && sd <= b1) continue;
        if (!sd && mode === 'half') continue;
        const ps = [buy(CEL, b1, 100, 1, 'pa')];
        if (b2) ps.push(buy(CEL, b2, 7, 1, 'pb'));
        let sl = [];
        if (sd) {
          // every share held on the sale's day (its own day's 주식배당 · 무상증자 included: they count first that day; no split here, so on today's basis)
          const all = (H.heldUnits(v1(deckOf(CEL, ps), data), sd).get(CEL) || 0) / UNIT;
          const qty = mode === 'all' ? all : Math.floor(all / 2);
          if (!(qty > 0)) continue;
          sl = [sell(CEL, sd, qty, 1, 'sa')];
        }
        const v = v1(deckOf(CEL, ps, sl), data);
        if (H.belowZero(v) || H.bonusKept(v).size) continue;
        seen.decks += 1;
        const adds = Sd.sdivAdds(v, CEL, HH);
        const bon = L.bonusFor(v, CEL).map((e) => e.date), unh = L.bonusUnheldFor(v, CEL).map((e) => e.date);
        const ev3 = H.unitEvents(v, CEL).filter((e) => e.kind === 3);
        const firstRec = [...ps, ...sl].map((r) => r.date).sort()[0];
        for (const D of [CEL_B.date, B2.date]) {
          seen.days += 1;
          const a = adds.find((x) => x.bonus && x.date === D);
          const held = !!a && a.held > 1e-9;
          const listed = bon.includes(D), un = unh.includes(D), on = L.heldBeforeFor(v, CEL, D);
          const added = ev3.some((e) => e.date === D && e.r && e.r.bonus);
          if (listed) seen.listed += 1;
          if (un) seen.unheld += 1;
          if (added) seen.added += 1;
          if (listed !== held || on !== held || (added && !listed) || (listed && un) || ((listed || un) !== (firstRec < D)))
            bad.push({ b1, sd, mode, b2, D, held: a ? a.held : null, listed, un, on, added });
        }
        const sdl = L.sdivsFor(v, CEL).map((e) => e.date);
        for (const [D] of CEL_X) {
          const a = adds.find((x) => !x.bonus && x.date === D);
          const held = !!a && a.held > 1e-9;
          if (sdl.includes(D)) seen.sdivListed += 1; else if (firstRec < D) seen.sdivUnheld += 1;
          if (sdl.includes(D) !== held) bad.push({ b1, sd, mode, b2, D, sdiv: true, held: a ? a.held : null });
        }
      }
      out = { bad, seen };
    """)
    assert got["bad"] == [], got["bad"][:5]
    seen = got["seen"]
    # 두 쪽이 모두 많이 나와요 (줄이 있는 날 · 기록은 있지만 0주라 줄이 없는 날 · 온주가 늘어난 날 · 주식배당도)
    assert seen["decks"] >= 40 and seen["listed"] >= 30 and seen["unheld"] >= 10 and seen["added"] >= 20, seen
    assert seen["sdivListed"] >= 100 and seen["sdivUnheld"] >= 20, seen
