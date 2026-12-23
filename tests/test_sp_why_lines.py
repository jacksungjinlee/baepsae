# -*- coding: utf-8 -*-
"""합계에서 뺀 한국 보유 종목의 줄 (Jack, 2026-12-15: 12-14 질문 5 · 7 의 답) — Node 로 직접 돌려봐요.

공시로 확인하지 못한 주식 수 변화 전에 산 한국 보유 종목은 합계에서 빠지고, 비운 숫자 "–" 밑에 #213 의 줄(co.spNo)이 있어요. Jack 의
12-15 줄은 모든 말이 맞는 곳에서만 그 자리에 들어가요 (src/v2/spheld.js spWhy · fixnote.jsx spHeldText), 첫 번째로 맞는 것 하나:
  two   기록이 넘겨 가진 날이 둘 이상 (reset 만 있는 날은 세지 않아요) -> co.spTwo (확인될 때까지) / co.spTwoShort
  spin  하루, 같은 회사의 다른 종류 주식에 manual · odd 줄이나 nodoc · unread · gone · cr 이유가 10일 안에 (자기 줄은 manual · odd 가
        아님: 한화 규칙) -> co.spSpinShort (그 이유 줄은 매일 실행이 다시 확인하지 않아요)
  held  하루, 그날의 줄이 모두 held · bheld -> co.spNoRatio (2026-12-16 답 C: 다시 확인하는 사람도 매주 보는 목록도 없어요. 12-15 에는 co.spHeld)
  check 하루, 넘겨 가진 모든 날의 줄이 매일 실행이 DART 에 다시 묻는 것 (wait · late · fail · pend · bwait · blate · bfail · bpend) -> co.spHeld
        (2026-12-16 답 C: 「아직 확인하는 중」은 정말 다시 확인하는 사건에만. dq 는 아니에요: 그 날은 사건의 날이 아니라 가격 날짜)
  그 밖 -> co.spNo 그대로 (자기 manual · odd 줄 하나, dq · out · bout · nofile 하나: 세션 리드 2026-12-15 결정 A · C · D)
긴 꼴(확인될 때까지)은 그 뒤의 모든 줄이 매일 실행이 스스로 다시 확인하는 종류일 때만: wait · late · fail · pend · bwait · blate · bfail ·
bpend · dq. 회사 · 날짜 · 숫자는 시험용으로 지어냈어요 (실제 종목이나 그날의 데이터에 기대지 않아요).
"""
import json
import os
import re
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None or not os.path.exists(os.path.join(ROOT, "node_modules", ".bin", "esbuild")), reason="node · esbuild 가 없어요")
MODS = {"S": "src/v2/spheld.js", "H": "src/v2/held.js", "FN": "src/v2/fixnote.jsx", "CP": "src/copy/v2.js", "P": "src/v2/pf.js", "HM": "src/v2/home.js",
        "WK": "src/v2/weekly.jsx", "PV": "src/v2/pfview.jsx"}
_B = {}

SPEC = {   # Jack, 2026-12-15 (design chat, 12-14 질문 5 · 7 의 답) · 2026-12-16 (답 C), 그대로
    "spHeld": "{date}에 주식 수가 바뀌었는데 아직 확인하는 중이라 이 종목은 합계에서 뺐어요.",
    "spNoRatio": "{date}에 주식 수가 바뀌었는데 바뀐 비율을 확인하지 못해 이 종목은 합계에서 뺐어요.",
    "spSpin": "{date}에 회사 분할이나 감자가 있었을 수 있어 확인될 때까지 이 종목은 합계에서 뺐어요.",
    "spSpinShort": "{date}에 회사 분할이나 감자가 있었을 수 있어 이 종목은 합계에서 뺐어요.",
    "spTwo": "주식 수가 바뀐 날이 두 번 이상이라 확인될 때까지 이 종목은 합계에서 뺐어요.",
    "spTwoShort": "주식 수가 바뀐 날이 두 번 이상이라 이 종목은 합계에서 뺐어요.",
}
SP_NO = "주식 수가 크게 바뀌었는데 공시로 확인하지 못해서 이 숫자는 비워 두었어요."   # #213 (Jack, 2026-12-03 답 9), 그대로 남는 줄


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-spwhy-")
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


# 시험 종목 (가격 날짜 2026-12-11): 코드 0999x0 은 보통주, 0999x5 는 같은 회사의 다른 종류 (앞 다섯 자리가 같아요).
# 모두 2023-01-02 에 10주 샀어요 (그 뒤의 모든 날을 넘겨 가졌어요).
HELP = r"""
const { S, H, FN, CP, P, HM, WK, PV } = B; const C = CP.C;
console.warn = () => {}; console.info = () => {}; console.log = () => {};
const PX = '2026-12-11', TODAY = '2026-12-13';
const kr = (t, more = {}) => ({ t, nk: '시험' + t, cls: 'kr', ccy: 'KRW', price: 10000, ind: 'semi', d1: 1.0, ...more });
const buy = (t, date = '2023-01-02', qty = 10) => ({ t, date, qty, price: 10000, ccy: 'KRW' });
const deckOf = (ts, more = {}) => ({ id: 'b1', name: '만든 포트폴리오', createdAt: '2024-12-01',
  holdings: ts.map((t) => ({ t, nk: t, target: 0.5, plannedQty: 1 })), purchases: ts.map((t) => buy(t)), ...more });
// one case: its own hold list (and reasons), one holding of t -> spWhy
const why = (t, splitsKr, { stock = kr(t), deck = deckOf([t]) } = {}) => {
  S.setNofile({ pxDate: PX, stocks: [stock], splitsKr: { v: 2, nofile: [], out: [], ...splitsKr } }, { quiet: true });
  return S.spWhy(deck, t, stock, null);
};
"""


def run(body):
    code = ("import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
            "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, ''));\n"
            + HELP + "let out;\n" + body + "\nprocess.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=bundle_dir(), capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_copy_is_jacks_lines_verbatim_and_spno_is_unchanged():
    out = run("out = { co: C.co };")
    for k, v in SPEC.items():
        assert out["co"][k] == v, k
    assert out["co"]["spNo"] == SP_NO


def test_held_line_only_where_every_entry_of_the_one_day_is_held():
    out = run("""
    const one = (k) => why('099910', { hold: [['099910', '2026-03-02', k]] });
    out = {
      late: one('late'), fail: one('fail'), pend: one('pend'), blate: one('blate'), bfail: one('bfail'), bpend: one('bpend'),
      waitFail: why('099910', { hold: [['099910', '2026-03-02', 'wait'], ['099910', '2026-03-05', 'bfail']] }),   // one event, both re-asked
      // a re-asked day and a day whose only entry is reset (it can end without a confirmation): no line of its own
      waitReset: why('099910', { hold: [['099910', '2026-03-02', 'wait'], ['099910', '2026-06-01', 'reset']] }),
      bheld: why('099910', { hold: [['099910', '2024-04-16', 'bheld']] }),
      held: why('099910', { hold: [['099910', '2026-03-02', 'held']] }),
      mixed: why('099910', { hold: [['099910', '2024-04-16', 'bheld'], ['099910', '2024-04-20', 'bwait']] }),   // same event (10 days)
      wait: why('099910', { hold: [['099910', '2026-03-02', 'wait']] }),
      bwait: why('099910', { hold: [['099910', '2026-03-02', 'bwait']] }),
      dq: why('099910', { hold: [['099910', '2026-03-02', 'dq']] }),
      out: why('099910', { hold: [['099910', '2026-03-02', 'out']], out: [['099910', '2026-03-02', 'diff']] }),
      bout: why('099910', { hold: [['099910', '2026-03-02', 'bout']], bonus: { out: [['099910', '2026-03-02', 'shr', '2026-03-20']] } }),
      nofile: why('099910', { nofile: [['099910', '2026-03-02', 2, 'nodoc']], hold: [] }),
      odd: why('099910', { hold: [['099910', '2026-03-02', 'odd']] }),
      manual: why('099910', { hold: [['099910', '2026-03-02', 'manual']] }),
      mark: why('099910', { hold: [] }, { stock: kr('099910', { spNo: '2026-03-02' }) }),
      reset: why('099910', { hold: [['099910', '2026-03-02', 'reset']] }),
      // the same day also has an entry the held line can't speak for (review 12-15 S2): every entry must be held
      heldWait: why('099910', { hold: [['099910', '2024-04-16', 'bheld'], ['099910', '2024-04-16', 'wait']] }),
    };
    """)
    assert out["bheld"] == {"k": "held", "day": "2024-04-16"}
    assert out["held"] == {"k": "held", "day": "2026-03-02"}
    # 2026-12-16 (Jack, answer C): a day the daily run asks DART about again by itself, every entry of it, and no other day held over
    for k in ("wait", "bwait", "late", "fail", "pend", "blate", "bfail", "bpend"):
        assert out[k] == {"k": "check", "day": "2026-03-02"}, (k, out[k])
    assert out["waitFail"] is None                                   # one event dated on two days: which day to name is not known
    # anything else on one day keeps #213's co.spNo (decisions A, C, D of the session lead, 2026-12-15; dq: its day is the price date)
    for k in ("mixed", "dq", "out", "bout", "nofile", "odd", "manual", "mark", "reset", "heldWait", "waitReset"):
        assert out[k] is None, (k, out[k])


def test_two_days_long_form_only_when_the_daily_run_rechecks_every_entry():
    out = run("""
    const two = (a, b, more = {}) => why('099920', { hold: [['099920', '2025-05-02', a], ['099920', '2026-04-01', b]], ...more });
    out = {
      waitWait: two('wait', 'wait'), waitBwait: two('wait', 'bwait'), lateFail: two('late', 'fail'), pend: two('pend', 'bpend'),
      blateBfail: two('blate', 'bfail'), dq: two('wait', 'dq'),
      odd: two('wait', 'odd'), manual: two('bwait', 'manual'), bheld: two('bheld', 'bwait'), held: two('held', 'bheld'),
      out: two('wait', 'out', { out: [['099920', '2026-04-01', 'diff']] }),
      bout: two('bwait', 'bout', { bonus: { out: [['099920', '2026-04-01', 'px', '2026-04-20']] } }),
      // a day with a re-checked and a not re-checked entry (one event, two lists): short
      sameDay: why('099920', { hold: [['099920', '2025-05-02', 'wait'], ['099920', '2026-04-01', 'bwait'], ['099920', '2026-04-03', 'odd']] }),
      // the stock's own mark on a day no list names (a mark alone): short
      mark: why('099920', { hold: [['099920', '2025-05-02', 'wait']] }, { stock: kr('099920', { spNo: '2026-04-01' }) }),
      nofile: why('099920', { hold: [['099920', '2025-05-02', 'wait']], nofile: [['099920', '2026-04-01', 2, 'unread']] }),
      three: why('099920', { hold: [['099920', '2024-05-02', 'bwait'], ['099920', '2025-05-02', 'wait'], ['099920', '2026-04-01', 'wait']] }),
    };
    """)
    for k in ("waitWait", "waitBwait", "lateFail", "pend", "blateBfail", "dq", "three"):
        assert out[k] == {"k": "two", "until": True}, (k, out[k])
    for k in ("odd", "manual", "bheld", "held", "out", "bout", "sameDay", "mark", "nofile"):
        assert out[k] == {"k": "two", "until": False}, (k, out[k])


def test_days_within_ten_days_are_one_event_not_two():
    out = run("""
    const h2 = (a, b) => why('099925', { hold: [['099925', a[0], a[1]], ['099925', b[0], b[1]]] });
    out = {
      near: h2(['2025-01-24', 'wait'], ['2025-01-31', 'bwait']),           // one change on the split list and the 무상증자 list
      nearHeld: h2(['2025-01-24', 'held'], ['2025-01-31', 'bheld']),       // one event dated on two days: which day to name is not known
      edge: h2(['2025-01-24', 'wait'], ['2025-02-03', 'wait']),            // 10 days: one event
      apart: h2(['2025-01-24', 'wait'], ['2025-02-04', 'wait']),           // 11 days: two
      chain: why('099925', { hold: [['099925', '2025-01-24', 'wait'], ['099925', '2025-02-02', 'bwait'], ['099925', '2025-02-11', 'wait']] }),
      chainAndOne: why('099925', { hold: [['099925', '2025-01-24', 'wait'], ['099925', '2025-02-02', 'bwait'], ['099925', '2026-02-11', 'wait']] }),
    };
    """)
    assert out["near"] is None and out["nearHeld"] is None and out["edge"] is None and out["chain"] is None
    assert out["apart"] == {"k": "two", "until": True}
    assert out["chainAndOne"] == {"k": "two", "until": True}


def test_a_reset_only_day_is_not_counted_and_takes_the_long_form_away():
    out = run("""
    out = {
      waitReset: why('099930', { hold: [['099930', '2025-05-02', 'wait'], ['099930', '2026-04-01', 'reset']] }),
      bheldReset: why('099930', { hold: [['099930', '2025-05-02', 'reset'], ['099930', '2026-04-01', 'bheld']] }),
      resetReset: why('099930', { hold: [['099930', '2025-05-02', 'reset'], ['099930', '2026-04-01', 'reset']] }),
      twoAndReset: why('099930', { hold: [['099930', '2024-05-02', 'wait'], ['099930', '2025-05-02', 'wait'], ['099930', '2026-04-01', 'reset']] }),
      resetAndBwait: why('099930', { hold: [['099930', '2026-04-01', 'reset'], ['099930', '2026-04-05', 'bwait']] }),   // one event
      // a reset day that also has a wait (one event) still counts; with a later wait that is two days (review 12-15 N2)
      resetWaitAndWait: why('099930', { hold: [['099930', '2025-05-02', 'reset'], ['099930', '2025-05-05', 'wait'], ['099930', '2026-04-01', 'wait']] }),
    };
    """)
    assert out["waitReset"] is None                                  # one counted day of kind wait, and a reset-only day: co.spNo
    assert out["bheldReset"] == {"k": "held", "day": "2026-04-01"}
    assert out["resetReset"] is None
    assert out["twoAndReset"] == {"k": "two", "until": False}        # reset can end without a confirmation
    assert out["resetAndBwait"] is None                              # the day has a bwait too: counted, one day of kind bwait
    assert out["resetWaitAndWait"] == {"k": "two", "until": False}  # counted; the reset in the first event makes it short


def test_other_share_class_spin_off_line_is_short_and_own_odd_or_manual_keeps_spno():
    out = run("""
    const sib = (ownKind, sibEntry, more = {}) => why('099940', { hold: [...(ownKind ? [['099940', '2026-08-25', ownKind]] : []), sibEntry], ...more });
    out = {
      unread: sib(null, ['099945', '2026-08-25', 'odd'], { nofile: [['099940', '2026-08-25', 2, 'unread']] }),   // the 한화 case
      wait: sib('wait', ['099945', '2026-08-20', 'manual']),
      bheld: sib('bheld', ['099945', '2026-08-25', 'odd']),                     // spin before held
      reason: sib('bwait', ['099946', '2026-08-25', 'bwait'], { nofile: [['099946', '2026-08-30', 2, 'nodoc']] }),
      far: sib('wait', ['099945', '2026-09-10', 'odd']),                        // 16 days apart: not the same event
      sibWait: sib('wait', ['099945', '2026-08-25', 'wait']),                   // a waiting other class: no reason to say 분할
      sibDiff: sib('wait', ['099945', '2026-08-25', 'out'], { out: [['099945', '2026-08-25', 'diff']] }),
      ownOdd: sib('odd', ['099945', '2026-08-25', 'odd']),
      ownManual: sib('manual', ['099945', '2026-08-25', 'manual']),
      otherCompany: sib('wait', ['099955', '2026-08-25', 'odd']),
    };
    """)
    assert out["unread"] == {"k": "spin", "day": "2026-08-25", "until": False}
    assert out["wait"] == {"k": "spin", "day": "2026-08-25", "until": False}   # the other class's manual entry is not re-checked
    assert out["bheld"] == {"k": "spin", "day": "2026-08-25", "until": False}
    assert out["reason"] == {"k": "spin", "day": "2026-08-25", "until": False}
    # not the 한화 case: the stock's own wait is the line's (2026-12-16, answer C: co.spHeld)
    for k in ("far", "sibWait", "sibDiff", "otherCompany"):
        assert out[k] == {"k": "check", "day": "2026-08-25"}, (k, out[k])
    for k in ("ownOdd", "ownManual"):
        assert out[k] is None, (k, out[k])


def test_two_days_comes_before_spin_and_held():
    out = run("""
    out = why('099940', { hold: [['099940', '2025-05-02', 'bheld'], ['099940', '2026-08-25', 'bheld'], ['099945', '2026-08-25', 'odd']] });
    """)
    assert out == {"k": "two", "until": False}


def test_only_days_the_holding_is_still_left_out_over_count():
    out = run("""
    const sp = { hold: [['099950', '2025-05-02', 'wait'], ['099950', '2026-04-01', 'bheld']] };
    const late = deckOf([]); late.holdings = [{ t: '099950', nk: '099950', target: 0.5, plannedQty: 1 }];
    late.purchases = [buy('099950', '2025-06-01')];                                   // bought after the first day
    const after = deckOf([]); after.holdings = late.holdings; after.purchases = [buy('099950', '2026-05-01')];
    // a count typed for the first day (it was the only day then): that day is counted again, the second is left
    const d0 = deckOf(['099950']);
    S.setNofile({ pxDate: PX, stocks: [kr('099950')], splitsKr: { v: 2, nofile: [], out: [], hold: [['099950', '2025-05-02', 'wait']] } }, { quiet: true });
    const e = H.typedRatio(d0, '099950', '2025-05-02', 20, TODAY).entry;
    const typed = { ...d0, counts: [{ ...e, ts: 1 }] };
    out = {
      both: why('099950', sp),
      late: why('099950', sp, { deck: late }),
      after: why('099950', sp, { deck: after }),
      typed: why('099950', sp, { deck: typed }),
      unreadable: why('099950', { hold: [['099950', '2025-05-02', 'wait'], ['099950', '2026-04-xx', 'bheld']] }),
      us: why('AAPL', { hold: [['AAPL', '2026-04-01', 'bheld']] }, { stock: { t: 'AAPL', nk: 'Apple', cls: 'us', ccy: 'USD', price: 200 } }),
      noStock: S.spWhy(deckOf(['099950']), '099950', null, null),
      of: (() => { S.setNofile({ pxDate: PX, stocks: [kr('099950')], splitsKr: { v: 2, nofile: [], out: [], ...sp } }, { quiet: true });
        const ctx = { byT: new Map([['099950', kr('099950')]]), coByT: new Map() };
        return [S.spWhyOf(deckOf(['099950']), '099950', ctx), S.spWhyOf(deckOf(['099950']), '099960', ctx), S.spWhyOf(deckOf(['099950']), '099950', null)]; })(),
    };
    """)
    assert out["both"] == {"k": "two", "until": False}
    assert out["late"] == {"k": "held", "day": "2026-04-01"}         # bought after the first day: one day left, all bheld
    assert out["after"] is None                                      # bought after both: counted, no line
    assert out["typed"] == {"k": "held", "day": "2026-04-01"}
    assert out["unreadable"] is None                                 # a day that cannot be read: co.spNo (no date to name)
    assert out["us"] is None and out["noStock"] is None
    assert out["of"] == [{"k": "two", "until": False}, None, None]


def test_line_text_for_each_kind_with_its_date_and_spno_otherwise():
    out = run("""
    const t = (w, today = TODAY) => FN.spHeldText(w, today);
    out = {
      held: t({ k: 'held', day: '2026-08-25' }), heldOld: t({ k: 'held', day: '2025-09-18' }),
      check: t({ k: 'check', day: '2026-08-25' }), checkOld: t({ k: 'check', day: '2025-09-18' }), checkNoDay: t({ k: 'check', day: '' }),
      spin: t({ k: 'spin', day: '2026-08-25', until: true }), spinShort: t({ k: 'spin', day: '2026-08-25', until: false }),
      two: t({ k: 'two', until: true }), twoShort: t({ k: 'two', until: false }),
      none: t(null), noDay: t({ k: 'held', day: '' }), odd: t({ k: 'other' }),
      nextYear: t({ k: 'held', day: '2026-08-25' }, '2027-01-04'),
    };
    """)
    assert out["held"] == "8월 25일에 주식 수가 바뀌었는데 바뀐 비율을 확인하지 못해 이 종목은 합계에서 뺐어요."
    assert out["heldOld"] == "2025년 9월 18일에 주식 수가 바뀌었는데 바뀐 비율을 확인하지 못해 이 종목은 합계에서 뺐어요."
    assert out["nextYear"] == "2026년 8월 25일에 주식 수가 바뀌었는데 바뀐 비율을 확인하지 못해 이 종목은 합계에서 뺐어요."
    assert out["check"] == "8월 25일에 주식 수가 바뀌었는데 아직 확인하는 중이라 이 종목은 합계에서 뺐어요."
    assert out["checkOld"] == "2025년 9월 18일에 주식 수가 바뀌었는데 아직 확인하는 중이라 이 종목은 합계에서 뺐어요."
    assert out["checkNoDay"] == SP_NO
    assert out["spin"] == "8월 25일에 회사 분할이나 감자가 있었을 수 있어 확인될 때까지 이 종목은 합계에서 뺐어요."
    assert out["spinShort"] == "8월 25일에 회사 분할이나 감자가 있었을 수 있어 이 종목은 합계에서 뺐어요."
    assert out["two"] == SPEC["spTwo"] and out["twoShort"] == SPEC["spTwoShort"]
    assert out["none"] == out["noDay"] == out["odd"] == SP_NO


def test_note_renders_the_line_with_its_kind_and_spno_without_one():
    out = run("""
    const r = (p) => renderToStaticMarkup(h(FN.SpHeldNote, p));
    out = {
      two: r({ t: '099920', why: { k: 'two', until: false } }),
      inline: r({ t: '099920', block: false, why: { k: 'held', day: '2025-09-18' } }),
      plain: r({ t: '099920' }), hidden: r({ show: false, t: '099920', why: { k: 'two', until: true } }),
    };
    """)
    assert text(out["two"]) == SPEC["spTwoShort"] and 'data-ui-v2="sp-no-held"' in out["two"] and 'data-why="two"' in out["two"]
    assert text(out["inline"]) == "2025년 9월 18일에 주식 수가 바뀌었는데 바뀐 비율을 확인하지 못해 이 종목은 합계에서 뺐어요."
    assert 'data-why="held"' in out["inline"] and out["inline"].startswith("<span")
    assert text(out["plain"]) == SP_NO and "data-why" not in out["plain"]
    assert out["hidden"] == ""


def text(html):
    return re.sub(r"<[^>]+>", "", html).replace("&#x27;", "'").replace("&quot;", '"').replace("&amp;", "&")


def test_every_row_line_on_the_three_screens_passes_the_reason():
    """포트폴리오 (built rows · 가진 종목 rows) · 홈 · 회사 페이지: every SpHeldNote passes why; 팔았어요's sale card keeps co.spNo."""
    for f, n in (("src/v2/portfolio.jsx", 1), ("src/v2/pfview.jsx", 1), ("src/v2/home2.jsx", 1), ("src/v2/company.jsx", 1)):
        src = open(os.path.join(ROOT, f), encoding="utf-8").read()
        uses = re.findall(r"<SpHeldNote\b.*?/>", src, flags=re.S)
        assert len(uses) == n and all("why={" in u and "spWhyOf(" in u for u in uses), (f, uses)
    rec = open(os.path.join(ROOT, "src/v2/records.jsx"), encoding="utf-8").read()
    assert all("why=" not in u for u in re.findall(r"<SpHeldNote\b.*?/>", rec, flags=re.S))


# ---------------- 점검 (Jack, 2026-12-16 answer A; 2026-12-17 answer 5) ----------------
SP_OUT = "{date}에 주식 수가 바뀌었는데 아직 확인하는 중이라 이 종목은 점검에서 뺐어요."   # Jack, 2026-12-16 (답 A), 그대로
SP_OUT_NO_RATIO = "{date}에 주식 수가 바뀌었는데 바뀐 비율을 확인하지 못해 이 종목은 점검에서 뺐어요."   # Jack, 2026-12-17 (답 5), 그대로


def test_which_point_line_fits_each_held_over_day():
    """spheld.js spOutWhy: "check" (pfr.spOut) where spWhy is "check"; "ratio" (pfr.spOutNoRatio) for any other single day the share count
    changed on whose ratio is not confirmed; null (neither line is true: no line, 점검 keeps the holding in as before) for two or more
    days, one event dated on two days, a dq day (the price date, not the event's), reset only (the count did not change), a mark alone, an
    odd or manual entry (#244 round C S1: a person classified that day and its ratio can be known), or a kind the list does not know."""
    out = run("""
    const T = '099940';
    const ow = (splitsKr, { stock = kr(T), deck = deckOf([T]) } = {}) => {
      S.setNofile({ pxDate: PX, stocks: [stock], splitsKr: { v: 2, nofile: [], out: [], ...splitsKr } }, { quiet: true });
      return S.spOutWhy(deck, T, stock, null);
    };
    const one = (kind, more = {}) => ow({ hold: [[T, '2026-03-02', kind]], ...more });
    out = {
      wait: one('wait'), late: one('late'), pend: one('pend'), bwait: one('bwait'), bfail: one('bfail'),
      held: one('held'), bheld: one('bheld'), odd: one('odd'), manual: one('manual'),
      out: one('out', { out: [[T, '2026-03-02', 'nodoc']] }), bout: one('bout', { bonus: { out: [[T, '2026-03-02', 'diff', '2026-03-10']] } }),
      nofile: ow({ nofile: [[T, '2026-03-02', 0.5, 'unread']] }),
      mix: ow({ hold: [[T, '2026-03-02', 'wait'], [T, '2026-03-02', 'out']], out: [[T, '2026-03-02', 'diff']] }),
      spin: ow({ hold: [[T, '2026-08-25', 'wait'], ['099945', '2026-08-25', 'manual']] }),
      waitReset: ow({ hold: [[T, '2026-03-02', 'wait'], [T, '2025-06-02', 'reset']] }),
      dq: one('dq'), reset: one('reset'), unknown: one('zzz'), blank: one(''),
      two: ow({ hold: [[T, '2025-05-02', 'bheld'], [T, '2026-03-02', 'held']] }),
      twoDates: ow({ hold: [[T, '2026-03-02', 'wait'], [T, '2026-03-05', 'bwait']] }),
      oddWait: ow({ hold: [[T, '2026-03-02', 'wait'], [T, '2026-03-02', 'odd']] }), manualHeld: ow({ hold: [[T, '2026-03-02', 'held'], [T, '2026-03-02', 'manual']] }),
      waitDq: ow({ hold: [[T, '2026-03-02', 'wait'], [T, '2026-03-02', 'dq']] }),
      resetMix: ow({ hold: [[T, '2026-03-02', 'held'], [T, '2026-03-02', 'reset']] }),
      mark: ow({ hold: [] }, { stock: kr(T, { spNo: '2026-03-02' }) }),
      unread: ow({ hold: [[T, 'x', 'wait']] }),
      after: ow({ hold: [[T, '2026-03-02', 'held']] }, { deck: { ...deckOf([T]), purchases: [buy(T, '2026-04-01')] } }),
      notKr: ow({ hold: [[T, '2026-03-02', 'held']] }, { stock: kr(T, { cls: 'us' }) }),
    };
    """)
    for k in ("wait", "late", "pend", "bwait", "bfail"):
        assert out[k] == {"k": "check", "day": "2026-03-02"}, (k, out[k])
    for k in ("held", "bheld", "out", "bout", "nofile", "mix", "waitReset"):
        assert out[k] == {"k": "ratio", "day": "2026-03-02"}, (k, out[k])
    assert out["spin"] == {"k": "ratio", "day": "2026-08-25"}
    for k in ("odd", "manual", "oddWait", "manualHeld",
              "dq", "reset", "unknown", "blank", "two", "twoDates", "waitDq", "resetMix", "mark", "unread", "after", "notKr"):
        assert out[k] is None, (k, out[k])


def test_point_leaves_out_alone_and_never_weighs_the_rest_as_the_whole():
    """점검 (pf.js pfState) leaves out alone a holding one of Jack's two lines fits (left, with its kind). Its value is unknown, so no row
    has a weight while it is held: the weight rules are unknown (never 「…100%예요」 on the rest), as on main. 재무 경고 reads every
    holding, the left-out one included, as on main (Jack, 2026-12-23, answer 10). A holding neither line fits stays in, as on main, with
    no 점검 line. 홈 and the company page read main's weights."""
    out = run("""
    const A = '099910', B2 = '099920', D = '099930';
    const stocks = [kr(A), kr(B2, { price: 30000 }), kr(D)];
    const ctx = { state: { ok: true }, byT: new Map(stocks.map((s) => [s.t, s])), coByT: new Map(), pxDate: PX, fx: 1400 };
    const imp = (ts) => ({ id: 'i1', name: '가진 종목', kind: 'imported', createdAt: '2024-12-01', settings: { points: {}, strict: 'normal' },
      holdings: ts.map((t) => ({ t, nk: '시험' + t, cls: 'kr' })), imported: [], purchases: ts.map((t) => buy(t)) });
    const set = (hold) => S.setNofile({ pxDate: PX, stocks, splitsKr: { v: 2, nofile: [], out: [], hold } }, { quiet: true });
    const rule = (st, id) => st.rules.find((r) => r.id === id);
    const pick = (st) => ({ left: st.left || null, view: st.view.rows.map((r) => [r.t, r.w]), all: (st.rowsAll || st.view.rows).map((r) => [r.t, r.w, !!r.spl, !!r.out]),
      ok: st.view.ok, total: st.view.total, stock: rule(st, 'stock').state, max: rule(st, 'stock').max || null, ind: rule(st, 'ind').state,
      indTop: rule(st, 'ind').top || null, fit: rule(st, 'fit').state, warn: rule(st, 'warn').unknown });
    set([]);
    const none = pick(P.pfState(imp([A, D]), ctx, []));
    set([[A, '2026-03-02', 'wait']]);
    const equal = pick(P.pfState(imp([A, D]), ctx, []));              // two equal holdings, one left out
    const wait = pick(P.pfState(imp([A, B2]), ctx, []));
    const plain = P.pfRows(imp([A, B2]), ctx);                          // without check
    const homeRows = HM.holdingRows(imp([A, B2]), null, ctx).rows.map((r) => [r.t, r.w, !!r.spl]);
    const only = pick(P.pfState(imp([A]), ctx, []));
    set([[A, '2026-03-02', 'bheld']]);
    const bheld = pick(P.pfState(imp([A, B2]), ctx, []));
    set([[A, '2026-03-02', 'wait'], [D, '2026-03-02', 'bheld']]);
    const mixed = pick(P.pfState(imp([A, B2, D]), ctx, []));
    set([[A, '2026-03-02', 'wait'], [D, '2025-06-02', 'bwait']]);
    const twoCheck = pick(P.pfState(imp([A, B2, D]), ctx, []));
    set([[A, '2026-03-02', 'dq']]);
    const dq = pick(P.pfState(imp([A, B2]), ctx, []));
    set([[A, '2026-03-02', 'wait'], [D, '2025-06-02', 'held'], [D, '2026-03-02', 'held']]);
    const withTwo = pick(P.pfState(imp([A, B2, D]), ctx, []));
    out = { none, equal, wait, plain: [plain.ok, plain.out || null, plain.rows.map((r) => r.w)], homeRows, only, bheld, mixed, twoCheck, dq, withTwo };
    """)
    n = out["none"]                                                     # nothing left out: main's rules, both ran
    assert n["left"] is None and n["ok"] is True and n["stock"] == "broken" and n["max"]["w"] == 0.5
    e = out["equal"]
    assert e["left"] == [{"t": "099910", "nk": "시험099910", "day": "2026-03-02", "k": "check"}]
    assert e["view"] == [["099930", None]] and e["ok"] is False and e["total"] is None
    for k in ("stock", "ind", "fit"):                                   # not judged on the rest (it would read 100%): unknown, as on main
        assert e[k] == "unknown", (k, e)
    assert e["max"] is None and e["indTop"] is None
    assert e["warn"] == ["시험099910", "시험099930"]                     # 재무 경고 over every holding (Jack's answer 10 of 12-23)
    w = out["wait"]
    assert w["left"] == [{"t": "099910", "nk": "시험099910", "day": "2026-03-02", "k": "check"}]
    assert w["all"] == [["099910", None, True, True], ["099920", None, False, False]] and w["stock"] == "unknown"
    assert out["plain"] == [False, None, [None, None]]                  # pfRows without check: main's
    assert sorted(out["homeRows"]) == [["099910", None, True], ["099920", None, False]]   # 홈: no weight while one is left out
    assert out["only"]["left"] == [{"t": "099910", "nk": "시험099910", "day": "2026-03-02", "k": "check"}] and out["only"]["stock"] == "unknown"
    assert out["bheld"]["left"] == [{"t": "099910", "nk": "시험099910", "day": "2026-03-02", "k": "ratio"}]
    assert out["mixed"]["left"] == [{"t": "099910", "nk": "시험099910", "day": "2026-03-02", "k": "check"},
                                    {"t": "099930", "nk": "시험099930", "day": "2026-03-02", "k": "ratio"}]
    assert out["twoCheck"]["left"] == [{"t": "099910", "nk": "시험099910", "day": "2026-03-02", "k": "check"},
                                       {"t": "099930", "nk": "시험099930", "day": "2025-06-02", "k": "check"}]
    assert out["dq"]["left"] is None and out["dq"]["view"] == [["099910", None], ["099920", None]]   # neither line: in, as on main
    assert out["withTwo"]["left"] == [{"t": "099910", "nk": "시험099910", "day": "2026-03-02", "k": "check"}]   # D (two days) stays in
    assert [r[0] for r in out["withTwo"]["view"]] == ["099920", "099930"]
    for k in ("wait", "only", "bheld", "mixed", "twoCheck", "dq", "withTwo"):
        x = out[k]
        assert x["ok"] is False and all(r[1] is None for r in x["all"]), (k, x)
        assert x["stock"] == x["ind"] == x["fit"] == "unknown" and x["max"] is None, (k, x)


# 재무 경고 (corp.json): every check ran and none flagged, or 유동비율 flagged
WARN_HELP = r"""
const A = '099910', D = '099930', U = 'AAPL';
const clean = { fy: 2025, flRan: ['cr', 'icr', 'l3', 'imp'] }, flag = { fy: 2025, flRan: ['cr', 'icr', 'l3', 'imp'], fl: { cr: 80 } };
const stocks = [kr(A), kr(D), { t: U, nk: '애플', cls: 'us', ccy: 'USD', price: 200, ind: 'tech', d1: 1.0 }];
const ctxOf = (cos) => ({ state: { ok: true }, byT: new Map(stocks.map((s) => [s.t, s])), coByT: new Map(Object.entries(cos).map(([t, c]) => [t, { t, ...c }])),
  pxDate: PX, fx: 1400 });
const imp = (ts) => ({ id: 'i1', name: '가진 종목', kind: 'imported', createdAt: '2024-12-01', settings: { points: {}, strict: 'normal' },
  holdings: ts.map((t) => ({ t, nk: '시험' + t, cls: t === U ? 'us' : 'kr' })), imported: [],
  purchases: ts.map((t) => (t === U ? { t, date: '2023-01-02', qty: 1, price: 150, ccy: 'USD', fx: 1300 } : buy(t))) });
const set = (hold) => S.setNofile({ pxDate: PX, stocks, splitsKr: { v: 2, nofile: [], out: [], hold } }, { quiet: true });
const warnOf = (st) => { const w = st.rules.find((r) => r.id === 'warn');
  return { state: w.state, flagged: w.flagged, unknown: w.unknown, usEtfOnly: w.usEtfOnly, kept: st.kept, checked: st.checked,
    left: (st.left || []).map((x) => x.t) }; };
"""


def test_a_left_out_holding_still_counts_in_the_warn_rule_as_on_main():
    """Jack, 2026-12-23 (answer 10): "keep counting 재무 경고 for a stock left out of 점검. Same as today's site." While 점검 leaves a holding
    out, 재무 경고 reads every holding, the left-out one included, exactly as main does: its flag shows and counts, a clean one counts as
    clean, and the count in 「자동으로 확인할 자료가 아직 없는 규칙이 {n}개 있어요」 (pfview notCheckedN) is main's (round-2 review BLOCKER 2:
    round C counted 재무 경고 there too, 4 for main's 3). A kept Korean holding with no data still counts, as on main. (This replaces round
    C's B1 test, which kept 재무 경고 off ✓ while a holding was left out.)"""
    out = run(WARN_HELP + """
    const all = (st) => ({ ...warnOf(st), nc: PV.notCheckedN(st), states: st.rules.map((r) => r.id + '=' + r.state).join(' ') });
    set([]);
    const base = all(P.pfState(imp([A, D]), ctxOf({ [A]: clean, [D]: clean }), []));
    const baseFlag = all(P.pfState(imp([A, D]), ctxOf({ [A]: flag, [D]: clean }), []));
    set([[A, '2026-03-02', 'wait']]);
    const alone = all(P.pfState(imp([A]), ctxOf({ [A]: clean }), []));
    const outFlagged = all(P.pfState(imp([A, D]), ctxOf({ [A]: flag, [D]: clean }), []));
    const outClean = all(P.pfState(imp([A, D]), ctxOf({ [A]: clean, [D]: clean }), []));
    const restFlagged = all(P.pfState(imp([A, D]), ctxOf({ [A]: clean, [D]: flag }), []));
    const withUs = all(P.pfState(imp([A, U]), ctxOf({ [A]: clean }), []));
    const keptNoData = all(P.pfState(imp([A, D]), ctxOf({ [A]: clean }), []));          // D has no corp.json row: no data
    set([[A, '2026-03-02', 'wait'], [D, '2026-03-02', 'bheld']]);
    const both = all(P.pfState(imp([A, D]), ctxOf({ [A]: clean, [D]: clean }), []));
    out = { base, baseFlag, alone, outFlagged, outClean, restFlagged, withUs, keptNoData, both };
    """)
    assert out["base"]["state"] == "ok" and out["base"]["left"] == []                       # nothing left out: main's rule
    assert out["baseFlag"]["state"] == "broken" and out["baseFlag"]["flagged"] == ["시험099910"]
    weights = "stock=unknown ind=unknown fit=unknown"                                       # no weights while one is held (as on main)
    for k, state, flagged in (("alone", "ok", []), ("outClean", "ok", []), ("both", "ok", []), ("outFlagged", "broken", ["시험099910"]),
                              ("restFlagged", "broken", ["시험099930"])):
        x = out[k]
        assert x["states"] == f"{weights} warn={state}" and x["flagged"] == flagged, (k, x)
        assert x["checked"] == 1 and x["kept"] == (1 if state == "ok" else 0) and x["nc"] == 3, (k, x)   # main's 3: the weight rules
    assert out["alone"]["left"] == ["099910"] and out["both"]["left"] == ["099910", "099930"]
    assert out["outFlagged"]["left"] == ["099910"]                                          # its own flag shows and counts (main)
    u = out["withUs"]                                                                       # the US line says why: not counted (main)
    assert u["state"] == "unknown" and u["unknown"] == ["애플"] and u["usEtfOnly"] is True and u["checked"] == 0 and u["nc"] == 3
    n = out["keptNoData"]                                                                   # a kept Korean holding with no data counts
    assert n["state"] == "unknown" and n["unknown"] == ["시험099930"] and n["usEtfOnly"] is False and n["nc"] == 4 and n["left"] == ["099910"]


def test_the_weekly_card_shows_the_left_out_line_under_its_count():
    """#244 round C (B1): 홈's 이번 주 정리 card says 「내 규칙 {n}개 중 {k}개를 지키고 있어요」; while 점검 leaves a holding out, Jack's line
    for it sits under that count (SpOutNote, dark), as in 홈's 점검 hero. With every rule unknown there is no count and no line.
    Jack's answer 10 of 12-23: 재무 경고 reads the left-out holding too, so with every holding clean the count is main's 「1개 중 1개」."""
    out = run(WARN_HELP + """
    const card = (st) => renderToStaticMarkup(h(WK.WeeklyCard, { block: { deck: imp([A, D]), st }, m: { week: { mon: '2026-12-07', first: '2026-12-07', to: '2026-12-11' }, nv: 'out' },
      v: { tiles: [], notes: [], mover: null, kospiFlow: null }, many: false, onClose: () => {}, nvSet: 'out' }));
    set([[A, '2026-03-02', 'wait']]);
    const left = card(P.pfState(imp([A, D]), ctxOf({ [A]: clean, [D]: flag }), []));
    const alone = card(P.pfState(imp([A, D]), ctxOf({ [A]: clean, [D]: clean }), []));
    const unknown = card(P.pfState(imp([A, D]), ctxOf({ [A]: clean }), []));
    set([]);
    const none = card(P.pfState(imp([A, D]), ctxOf({ [A]: clean, [D]: flag }), []));
    out = { left, alone, unknown, none, kept: C.pfr.kept };
    """)
    line = "3월 2일에 주식 수가 바뀌었는데 아직 확인하는 중이라 이 종목은 점검에서 뺐어요."
    kept = out["kept"].replace("{n}", "1").replace("{k}", "0")
    t = text(out["left"])
    assert 'data-ui-v2="weekly-kept"' in out["left"] and kept in t
    assert 'data-ui-v2="sp-out-row"' in out["left"] and 'data-t="099910"' in out["left"] and line in t and t.index(kept) < t.index(line)
    a = text(out["alone"])                                                                   # every holding clean: main's 1 of 1
    assert 'data-ui-v2="weekly-kept"' in out["alone"] and out["kept"].replace("{n}", "1").replace("{k}", "1") in a
    assert 'data-ui-v2="weekly-kept"' not in out["unknown"] and "sp-out" not in out["unknown"]   # every rule unknown: no count, no line
    assert 'data-ui-v2="weekly-kept"' in out["none"] and "sp-out" not in out["none"]             # nothing left out: main's card


def test_point_line_names_the_holding_in_the_check_block():
    out = run("""
    const r = (p) => renderToStaticMarkup(h(FN.SpOutNote, p));
    out = {
      one: r({ left: [{ t: '099910', nk: '시험전자', day: '2026-03-02', k: 'check' }] }),
      dark: r({ left: [{ t: '099910', nk: '시험전자', day: '2025-09-18', k: 'check' }], dark: true }),
      ratio: r({ left: [{ t: '099910', nk: '시험전자', day: '2026-03-02', k: 'check' }, { t: '099930', nk: '시험화학', day: '2025-09-18', k: 'ratio' }] }),
      none: r({ left: undefined }), empty: r({ left: [] }), noDay: r({ left: [{ t: '099910', nk: '시험전자', day: '', k: 'ratio' }] }),
      odd: r({ left: [{ t: '099910', nk: '시험전자', day: '2026-03-02', k: 'two' }] }),
      copy: [C.pfr.spOut, C.pfr.spOutNoRatio],
      text: [FN.spOutText('2026-03-02', TODAY), FN.spOutText('2026-03-02', TODAY, 'check'), FN.spOutText('2026-03-02', TODAY, 'ratio')],
    };
    """)
    assert out["copy"] == [SP_OUT, SP_OUT_NO_RATIO]
    check = "3월 2일에 주식 수가 바뀌었는데 아직 확인하는 중이라 이 종목은 점검에서 뺐어요."
    ratio = "3월 2일에 주식 수가 바뀌었는데 바뀐 비율을 확인하지 못해 이 종목은 점검에서 뺐어요."
    assert out["text"] == [check, check, ratio]
    assert 'data-ui-v2="sp-out-row"' in out["one"] and 'data-t="099910"' in out["one"] and 'data-why="check"' in out["one"]
    assert "시험전자" in text(out["one"]) and text(out["one"]).endswith(check)
    assert "2025년 9월 18일에 주식 수가 바뀌었는데 아직 확인하는 중이라 이 종목은 점검에서 뺐어요." in text(out["dark"])
    t = text(out["ratio"])
    assert check in t and "2025년 9월 18일에 주식 수가 바뀌었는데 바뀐 비율을 확인하지 못해 이 종목은 점검에서 뺐어요." in t
    assert 'data-why="ratio"' in out["ratio"] and "시험화학" in t
    assert out["none"] == out["empty"] == out["noDay"] == out["odd"] == ""


def test_every_check_block_shows_the_left_out_line():
    """포트폴리오 · old 홈 (pfview.jsx RulesHead), new 홈 (home2.jsx RulesHero) and 가진 종목 넣기's 점검 step (report.jsx) each show
    SpOutNote with pfState's left; ImportedDeck lists every row (rowsAll), the left-out one with its "–"."""
    for f in ("src/v2/pfview.jsx", "src/v2/home2.jsx", "src/v2/report.jsx"):
        src = open(os.path.join(ROOT, f), encoding="utf-8").read()
        uses = re.findall(r"<SpOutNote\b.*?/>", src, flags=re.S)
        assert len(uses) == 1 and "left={st.left}" in uses[0], (f, uses)
    pv = open(os.path.join(ROOT, "src/v2/pfview.jsx"), encoding="utf-8").read()
    assert "st.rowsAll || st.view.rows" in pv
