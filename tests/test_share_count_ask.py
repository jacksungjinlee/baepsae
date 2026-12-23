# -*- coding: utf-8 -*-
"""지금 가진 주식 수를 알려 주세요 (Jack 의 12-07 아이디어, jack_1213 5절) — Node 로 직접 돌려봐요.

공시로 확인하지 못한 주식 수 변화 전에 산 한국 보유 종목은 합계에서 빠져요 (src/v2/spheld.js). 그 변화가 이 질문이 맞는 것이고
(spAskable: DART 를 기다리는 분할 · 병합 · 무상증자, 공시는 있는데 숫자가 시세와 다른 것) 기록이 넘겨 가진 그런 날이 하나뿐이면, 포트폴리오가
증권사 앱의 지금 주식 수를 물어요 (src/v2/sharecount.js · sharecount.jsx). 적어 주신 수는 기록과 함께 저장돼요 (store.js counts,
held.js) — held.js 가 그것을 분할처럼 읽어요: 원금은 그대로, 평균 단가는 원금 ÷ 새 주식 수. 공시로 확인되면 같은 수일 때 공시의 비율로
바뀌고 (lots.withoutAgreedCounts), 다르면 두 줄을 보이고 적어 주신 수를 그대로 써요.
식: 브로커 앱은 지금 가진 것 전체를 보여 주니까 n × 10,000 = A × r + B (A: 그날 전 기록의 단위, B: 그날부터의 기록의 단위, 모두 적은 날의
주식 기준) → r = (n × 10,000 − B) ÷ A.
회사 · 숫자는 시험용으로 지어냈어요. 예전 앱 (main c5f29b6e: tests/fixtures/old_client_c5f29b6e) 이 적은 수가 있는 기록을 어떻게 읽는지도 봐요
(되돌릴 때의 비용).
"""
import atexit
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
MODS = {"H": "src/v2/held.js", "S": "src/v2/spheld.js", "St": "src/v2/store.js", "L": "src/v2/lots.js", "Q": "src/v2/sharecount.js",
        "QV": "src/v2/sharecount.jsx", "P": "src/v2/pf.js", "T": "src/v2/track.js", "R": "src/v2/rules.js",
        "E": "src/v2/engine.js", "CP": "src/copy/v2.js", "Ed": "src/v2/edit.js", "R2": "src/v2/records.js", "SD": "src/v2/sdiv.js"}
OLD = os.path.join(ROOT, "tests", "fixtures", "old_client_c5f29b6e")
_B = {}

SPEC = {   # jack_1213 5절, 그대로
    "askTitle": "지금 가진 주식 수를 알려 주세요",
    "askBody": "{date}에 주식 수가 바뀌었는데 바뀐 비율을 아직 확인하지 못했어요. 증권사 앱에 보이는 지금 주식 수를 적어 주시면 그 수로 계산할게요.",
    "askLabel": "지금 주식 수",
    "askPlaceholder": "증권사 앱에 보이는 수량",
    "askSave": "이 수로 계산하기",
    "askLater": "나중에 할게요",
    "askErr": "주식 수는 1주 이상으로 적어 주세요.",
    "after": "적어 주신 주식 수({n}주)로 계산했어요. 원금은 그대로 두고 1주당 평균 단가를 다시 계산했어요.",
    "differ": "공시로 확인한 주식 수({n}주)와 적어 주신 수({m}주)가 달라요. 증권사 앱에서 한 번 더 확인해 주세요.",
    "askErrDec": "주식 수는 소수점 없이 적어 주세요.",      # Jack, 2026-12-16 (답 G), 그대로
    "askReopen": "주식 수 알려 주기",                       # Jack, 2026-12-16 (답 G), 그대로
    "askErrAfter": "이 주식 수는 적어 두신 매매 기록과 맞지 않아요. 증권사 앱에서 지금 주식 수를 다시 확인해 주세요.",   # Jack, 2026-12-17 (답 5), 그대로
}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-share-")
        atexit.register(shutil.rmtree, tmp, True)       # also when the module is run outside pytest (no _cleanup fixture then)
        old = os.path.join(tmp, "old")
        os.makedirs(old)
        for f in ("store.js", "held.js", "dcf.js"):
            shutil.copy(os.path.join(OLD, f), os.path.join(old, f))
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            for k, v in MODS.items():
                f.write(f"export * as {k} from {json.dumps(os.path.join(ROOT, v))};\n")
            f.write(f"export * as Old from {json.dumps(os.path.join(old, 'store.js'))};\n")
            f.write(f"export * as OldH from {json.dumps(os.path.join(old, 'held.js'))};\n")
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


# 시험 종목 (가격 날짜 2026-12-11, 오늘 2026-12-13):
#   가나전자 099990 · 2026-03-02 분할 · 병합 후보 (wait)          다라화학 099980 · 아무 사건 없음
#   마바산업 099970 · 두 날 (2025-05-02 bwait · 2026-04-01 wait)   사아바이오 099960 · 2026-06-01 manual (사람이 확인: 인적분할일 수 있어요)
HELP = r"""
const { H, S, St, L, Q, QV, P, T, R, E, CP, Ed, R2, SD, Old, OldH } = B; const C = CP.C;
const warns = []; console.warn = (m) => warns.push(String(m)); console.info = () => {}; console.log = () => {};
const mem = new Map();
globalThis.localStorage = { getItem: (k) => (mem.has(k) ? mem.get(k) : null), setItem: (k, v) => mem.set(k, String(v)), removeItem: (k) => mem.delete(k),
  get length() { return mem.size; }, key: (i) => [...mem.keys()][i] ?? null };
const PX = '2026-12-11', TODAY = '2026-12-13';
const kr = (t, nk, price, more = {}) => ({ t, nk, cls: 'kr', ccy: 'KRW', price, ind: 'semi', d1: 1.0, ...more });
const GA = kr('099990', '가나전자', 5000), DA = kr('099980', '다라화학', 100000), MA = kr('099970', '마바산업', 3000), SA = kr('099960', '사아바이오', 8000);
const STOCKS = [GA, DA, MA, SA];
const HOLD = [['099990', '2026-03-02', 'wait'], ['099970', '2025-05-02', 'bwait'], ['099970', '2026-04-01', 'wait'], ['099960', '2026-06-01', 'manual']];
const dataOf = (splitsKr = { v: 2, nofile: [], hold: HOLD, out: [] }, stocks = STOCKS) => ({ pxDate: PX, stocks, splitsKr });
const ctxOf = (stocks = STOCKS) => ({ byT: new Map(stocks.map((s) => [s.t, s])), coByT: new Map(), pxDate: PX });
const set = (splitsKr) => S.setNofile(dataOf(splitsKr), { quiet: true });
const buy = (t, qty, price, date, more = {}) => ({ t, date, qty, price, ccy: 'KRW', ...more });
const sell = (t, qty, price, date) => ({ t, date, qty, price, ccy: 'KRW' });
const deckOf = (purchases, sales = [], more = {}) => ({ id: 'b1', name: '만든 포트폴리오', createdAt: '2025-12-01',
  holdings: [...new Set(purchases.map((p) => p.t))].map((t) => ({ t, nk: t, target: 0.5, plannedQty: 1 })), purchases, ...(sales.length ? { sales } : {}), ...more });
const storeOf = (decks) => ({ v: St.versionFor({ decks }), decks });
const withView = (d, splits) => ({ ...d, [H.VIEW_SPLITS]: splits });
"""


def run(body):
    code = ("import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
            "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, ''));\n"
            + HELP + "let out;\n" + body + "\nprocess.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=bundle_dir(), capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# ---------------- held.js: the formula and its edge cases ----------------

def test_ratio_from_the_broker_count_and_every_edge_case():
    out = run("""
    const D = '2026-03-02';
    const r = (purchases, sales, n, at = TODAY) => H.typedRatio({ purchases, sales }, '099990', D, n, at);
    out = {
      plain: r([buy('099990', 10, 50000, '2026-01-05')], [], 50),                                         // 10 before, broker 50: r = 5
      reBuy: r([buy('099990', 10, 50000, '2026-01-05'), buy('099990', 5, 10000, '2026-05-02')], [sell('099990', 10, 12000, '2026-04-01')], 45),
      afterOnly: r([buy('099990', 10, 10000, '2026-04-01')], [], 20),                                      // everything bought after the day
      soldBefore: r([buy('099990', 10, 50000, '2026-01-05')], [sell('099990', 10, 50000, '2026-02-01')], 20),
      below: r([buy('099990', 10, 50000, '2026-01-05'), buy('099990', 20, 10000, '2026-04-01')], [], 20),  // typed = the shares bought after
      zero: r([buy('099990', 10, 50000, '2026-01-05')], [], 0),
      dec: r([buy('099990', 10, 50000, '2026-01-05')], [], 1.5),
      same: r([buy('099990', 10, 50000, '2026-01-05')], [], 10),                                            // r = 1 (records already match)
      big: r([buy('099990', 1, 50000, '2026-01-05')], [], 2000000),                                         // r = 2,000,000: out of range
      sold: r([buy('099990', 10, 50000, '2026-01-05'), buy('099990', 30, 10000, '2026-05-01')], [sell('099990', 30, 10000, '2026-04-01')], 10),
      merge: r([buy('099990', 15, 5000, '2026-01-05')], [], 1),                                             // 15 through a 1:15: r = 1/15
      atBefore: H.typedRatio({ purchases: [buy('099990', 10, 50000, '2026-01-05')] }, '099990', D, 50, '2026-03-01'),
      parse: ['1,250', ' 12 ', '0', '1.5', '-3', 'abc', '', '1234567890123', '999999999999'].map(Q.parseCount),
    };
    """)
    assert out["plain"]["r"] == 5 and out["plain"]["agree"] is False and out["plain"]["entry"] == {"t": "099990", "date": "2026-03-02", "n": 50, "r": 5, "at": "2026-12-13", "sd": []}
    assert out["reBuy"]["r"] == 5                                    # (45 − (−10 + 5)) ÷ 10
    assert out["afterOnly"] == {"why": "none"} and out["soldBefore"] == {"why": "none"}
    assert out["below"] == {"why": "below"}
    assert out["zero"] == {"why": "n"} and out["dec"] == {"why": "n"}
    assert out["same"]["r"] == 1
    assert out["big"] == {"why": "range"}
    assert out["sold"] == {"why": "sold"}                            # 10 → sold 30 after the day → below 0 on the way
    assert abs(out["merge"]["r"] - 1 / 15) < 1e-15
    assert out["atBefore"] == {"why": "date"}
    assert out["parse"] == [1250, 12, 0, None, None, None, None, None, 999999999999]


def test_typed_count_reads_like_a_split_cost_stays_and_the_average_is_cost_over_n():
    out = run("""
    const P0 = [buy('099990', 10, 50000, '2026-01-05'), buy('099990', 5, 10000, '2026-05-02')];
    const S0 = [sell('099990', 10, 12000, '2026-04-01')];
    const plain = deckOf(P0, S0);
    const e = H.typedRatio(plain, '099990', '2026-03-02', 45, TODAY).entry;
    const d = { ...plain, counts: [{ ...e, ts: 1 }] };
    const L0 = L.ledger(plain, '099990'), L1 = L.ledger(d, '099990');
    const cost = (x) => x.lots.reduce((a, l) => a + l.won, 0);
    out = {
      before: H.heldQty(plain).get('099990'), after: H.heldQty(d).get('099990'),
      splits: [...H.splitsOf(d).get('099990')],
      putIn: [L0.putIn.won, L1.putIn.won], removed: [L0.removedWon, L1.removedWon],
      open: cost(L1), avg: P.avgOf(d, '099990'), sheet: L.splitsFor(d, '099990'),
      sales: L1.sales.map((s) => [s.u, Math.round(s.removedWon)]),
    };
    """)
    assert out["before"] == 5 and out["after"] == 45                 # 10 → (sold 10) → +5 = 5 at the old count; 45 typed
    assert out["splits"] == [{"date": "2026-03-02", "r": 5, "typed": True, "n": 45, "at": "2026-12-13", "sd": []}]   # sd: no 주식배당 read (#244 round 3)
    assert out["putIn"][0] == out["putIn"][1] == 550000              # 원금 (money put in) unchanged: 10 × 50,000 + 5 × 10,000
    # the sale after the day is now 10 of 50 shares (a fifth of the first lot's cost), not all 10 of 10
    assert out["sales"] == [[100000, 100000]] and out["removed"] == [500000, 100000]
    assert out["open"] == 450000 and out["avg"]["avg"] == 10000      # 평균 단가 = 원금 left ÷ the typed count: 450,000 ÷ 45
    assert out["sheet"] == []                                        # the record sheet lists no typed count as a split


def test_dart_agreeing_takes_over_and_disagreeing_keeps_the_typed_count():
    out = run("""
    const d0 = deckOf([buy('099990', 10, 50000, '2026-01-05')]);
    const e = H.typedRatio(d0, '099990', '2026-03-02', 50, TODAY).entry;
    const d = { ...d0, counts: [{ ...e, ts: 1 }] };
    const agree = withView(d, [{ t: '099990', date: '2026-03-04', r: 5 }]);
    const differ = withView(d, [{ t: '099990', date: '2026-03-04', r: 4 }]);
    const stored = { ...d, splits: [{ t: '099990', date: '2026-03-02', r: 4 }] };
    // a merge's part: 15 shares through 1:10 are 1.5; the broker shows 1 (the part is paid in cash) -> agrees, DART's row (with the part)
    const m0 = deckOf([buy('099990', 15, 5000, '2026-01-05')]);
    const me = H.typedRatio(m0, '099990', '2026-03-02', 1, TODAY).entry;
    const merge = withView({ ...m0, counts: [me] }, [{ t: '099990', date: '2026-03-02', r: 0.1 }]);
    const st = (x) => H.countsState(x).map((s) => ({ use: s.use, dart: s.dart, dartN: s.dartN }));
    out = {
      agree: [st(agree), H.heldQty(agree).get('099990'), [...H.splitsOf(agree).get('099990')]],
      differ: [st(differ), H.heldQty(differ).get('099990'), [...H.splitsOf(differ).get('099990')]],
      stored: [st(stored), H.heldQty(stored).get('099990')],
      merge: [st(merge), H.heldQty(merge).get('099990')],
      typedAgain: H.typedRatio(differ, '099990', '2026-03-02', 40, TODAY),     // typing DART's count: agree, nothing to keep
      toStore: [L.splitsToStore(differ, '099990'), L.splitsToStore(agree, '099990')],
      clean: (() => { const r = L.withoutAgreedCounts(storeOf([agree, differ].map((x, i) => ({ ...x, id: 'd' + i }))), TODAY);
        return { removed: r.removed, kept: r.kept, counts: r.data.decks.map((x) => x.counts || null) }; })(),
    };
    """)
    assert out["agree"][0] == [{"use": False, "dart": True, "dartN": 50}]
    assert out["agree"][1] == 50 and out["agree"][2] == [{"date": "2026-03-04", "r": 5}]
    assert out["differ"][0] == [{"use": True, "dart": True, "dartN": 40}]
    assert out["differ"][1] == 50 and out["differ"][2] == [{"date": "2026-03-02", "r": 5, "typed": True, "n": 50, "at": "2026-12-13", "sd": []}]
    assert out["stored"] == [[{"use": True, "dart": True, "dartN": 40}], 50]      # a stored split of the same event: the typed one stands
    assert out["merge"] == [[{"use": False, "dart": True, "dartN": 1}], 1.5]
    assert out["typedAgain"]["agree"] is True
    assert out["toStore"][0] is None                                               # DART's split is not stored over a typed count in use
    assert out["toStore"][1] == [{"t": "099990", "date": "2026-03-04", "r": 5}]    # agreeing: stored as any data.json split
    assert out["clean"]["removed"] == [{"id": "d0", "t": "099990", "date": "2026-03-02", "n": 50}] and out["clean"]["kept"] == []
    assert out["clean"]["counts"][0] is None and len(out["clean"]["counts"][1]) == 1


# ---------------- spheld.js: which holdings get the question ----------------

def test_which_events_get_the_question():
    out = run("""
    const P0 = [buy('099990', 10, 50000, '2026-01-05')];
    const ask = (splitsKr, t = '099990') => { set(splitsKr); return S.spAskable(t, '2026-03-02'); };
    const hold = (src, extra = {}) => ({ v: 2, nofile: [], hold: [['099990', '2026-03-02', src]], out: [], ...extra });
    out = {
      kinds: Object.fromEntries(['wait', 'fail', 'held', 'bwait', 'bfail', 'bheld', 'manual', 'odd', 'dq', 'reset', 'late', 'blate', 'pend', 'bpend', 'out', 'bout', 'new']
        .map((k) => [k, ask(hold(k))])),
      outWhy: Object.fromEntries(['diff', 'shr', 'px', 'rc', 'nodoc', 'unread', 'gone', 'cr', 'nocorp', 'pages', 'err']
        .map((w) => [w, ask(hold('out', { out: [['099990', '2026-03-02', w]] }))])),
      boutWhy: Object.fromEntries(['diff', 'px', 'shr', 'nodoc', 'unread'].map((w) => [w, ask(hold('bout', { bonus: { out: [['099990', '2026-03-02', w, '2026-03-20']] } }))])),
      waitNodocNear: ask(hold('wait', { out: [['099990', '2026-02-27', 'nodoc']] })),       // a verdict 3 days away is the same event
      waitNodocFar: ask(hold('wait', { out: [['099990', '2026-02-10', 'nodoc']] })),
      nofile: Object.fromEntries(['nodoc', 'unread', 'gone', 'cr', 'diff'].map((w) => [w, ask({ v: 2, nofile: [['099990', '2026-03-02', 5.0, w]], hold: [], out: [] })])),
      markOnly: ask({ v: 2, nofile: [], hold: [], out: [] }),
      unreadDay: ask(hold('wait', { hold: [['099990', '2026-03-02', 'wait'], ['099990', 'x', 'wait']] })),
      // 한화 000880 and 00088K: another share class of the company with a person-checked event (odd) or a nodoc verdict within 10 days
      classOdd: (set({ v: 2, nofile: [], out: [], hold: [['000880', '2026-08-25', 'wait'], ['00088K', '2026-08-25', 'odd']] }), S.spAskable('000880', '2026-08-25')),
      classNodoc: (set({ v: 2, nofile: [['00088K', '2026-08-20', 2.0, 'nodoc']], out: [], hold: [['000880', '2026-08-25', 'wait']] }), S.spAskable('000880', '2026-08-25')),
      classFar: (set({ v: 2, nofile: [], out: [], hold: [['000880', '2026-08-25', 'wait'], ['00088K', '2026-09-10', 'odd']] }), S.spAskable('000880', '2026-08-25')),
      classWait: (set({ v: 2, nofile: [], out: [], hold: [['000880', '2026-08-25', 'wait'], ['00088K', '2026-08-25', 'wait']] }), S.spAskable('000880', '2026-08-25')),
      oldFile: (S.setNofile({ pxDate: PX, stocks: STOCKS }, { quiet: true }), S.spAskable('099990', '2026-03-02')),
    };
    """)
    k = out["kinds"]
    assert {x for x, v in k.items() if v} == {"wait", "fail", "held", "bwait", "bfail", "bheld"}, k
    assert {x for x, v in out["outWhy"].items() if v} == {"diff", "shr", "px", "rc"}, out["outWhy"]
    assert {x for x, v in out["boutWhy"].items() if v} == {"diff", "px", "shr"}, out["boutWhy"]
    assert out["waitNodocNear"] is False and out["waitNodocFar"] is True
    assert {x for x, v in out["nofile"].items() if v} == {"diff"}, out["nofile"]
    assert out["markOnly"] is False and out["unreadDay"] is False
    assert out["classOdd"] is False and out["classNodoc"] is False and out["classFar"] is True and out["classWait"] is True
    assert out["oldFile"] is False


def test_the_question_day_one_day_only_not_after_the_price_date_and_the_typed_count_covering_it():
    out = run("""
    set(undefined);
    const ctx = ctxOf();
    const d = deckOf([buy('099990', 10, 50000, '2026-01-05'), buy('099970', 10, 3000, '2025-01-05'), buy('099960', 10, 8000, '2026-01-05'),
      buy('099980', 1, 100000, '2026-01-05')]);
    const day = (x, t) => S.spAskDay(x, t, ctx.byT.get(t), null, PX);
    const e = H.typedRatio(d, '099990', '2026-03-02', 50, TODAY).entry;
    const typed = { ...d, counts: [{ ...e, ts: 1 }] };
    const view = (x) => Q.countView(x, '099990', ctx, [x]);
    // the pipeline later reads the event as one the question does not fit (no filing at all): left out again
    const later = () => { set({ v: 2, nofile: [], hold: [['099990', '2026-03-02', 'out']], out: [['099990', '2026-03-02', 'nodoc']] }); const r = [S.spHeld(typed, '099990', GA, null), view(typed)]; set(undefined); return r; };
    out = {
      one: day(d, '099990'), two: day(d, '099970'), manual: day(d, '099960'), none: day(d, '099980'),
      future: S.spAskDay(d, '099990', GA, null, '2026-03-01'),
      us: S.spAskDay(d, '099990', { ...GA, cls: 'us' }, null, PX),
      heldBefore: S.spHeld(d, '099990', GA, null), heldAfter: S.spHeld(typed, '099990', GA, null),
      raw: S.spHeldRaw(typed, '099990', GA, null),
      views: [view(d), view(typed), view(withView(typed, [{ t: '099990', date: '2026-03-03', r: 4 }])),
        // DART confirms it (a splits row; the event leaves the hold list) with the same count: data.json's row, no line
        (() => { set({ v: 2, nofile: [], hold: HOLD.filter((x) => x[0] !== '099990'), out: [] }); const r = [view(withView(typed, [{ t: '099990', date: '2026-03-03', r: 5 }])),
          view(withView(typed, [{ t: '099990', date: '2026-03-03', r: 4 }]))]; set(undefined); return r; })()],
      later: later(),
      outOfTotals: [...T.spOut(d, ctx)].sort(), outOfTotalsTyped: [...T.spOut(typed, ctx)].sort(),
      // a history entry of the stock that held shares over the day keeps it out whatever is typed: no question
      history: view({ ...d, history: [{ t: '099990', nk: '가나전자', out: '2026-06-01', purchases: [buy('099990', 3, 50000, '2026-01-05')], sales: [sell('099990', 3, 9000, '2026-06-01')], divs: [] }] }),
      noDecks: Q.countView(d, '099990', ctx),
    };
    """)
    assert out["one"] == "2026-03-02" and out["two"] is None and out["manual"] is None and out["none"] is None
    assert out["future"] is None and out["us"] is None
    assert out["heldBefore"] is True and out["heldAfter"] is False and out["raw"] == ["2026-03-02"]
    assert out["views"][0] == {"kind": "ask", "day": "2026-03-02"}
    assert out["views"][1] == {"kind": "entered", "day": "2026-03-02", "n": 50}
    assert out["views"][2] == {"kind": "differ", "day": "2026-03-02", "n": 50, "dartN": 40}
    assert out["views"][3] == [None, {"kind": "differ", "day": "2026-03-02", "n": 50, "dartN": 40}]   # agreeing: DART's row, no line
    assert out["later"] == [True, None]                              # back out with today's line; the typed count stays stored
    assert out["outOfTotals"] == ["099960", "099970", "099990"] and out["outOfTotalsTyped"] == ["099960", "099970"]
    assert out["history"] is None
    assert out["noDecks"] is None                                    # 홈 and the company page (no store passed): never the question


def test_saving_from_the_screen_and_later():
    out = run("""
    set(undefined);
    const ctx = ctxOf();
    const d = deckOf([buy('099990', 10, 50000, '2026-01-05')], [], { id: 'b1' });
    const data = storeOf([d]);
    const save = (text, x = data) => Q.countSave(x, 'b1', '099990', '2026-03-02', text, TODAY, 1700000000000);
    const ok = save('50');
    const deck = ok.next.decks[0];
    const differ = storeOf([withView(deck, [{ t: '099990', date: '2026-03-03', r: 4 }])]);
    const fix = save('40', differ);
    out = {
      errs: ['', '0', '1.5', 'abc', '9999999999999'].map((x) => save(x).err || null),
      // 2026-12-16 (Jack, answer G): below 1 "min" (주식 수는 1주 이상으로 적어 주세요.), a decimal point in 1 or more "dec" (소수점 없이)
      errs2: ['0.5', '.5', '-3', '-1.5', '2.0', '1.', '12.75', '1,200.5', '1.2.3'].map((x) => Q.countErr(x)),
      fine: ['1', '50', '1,200', ' 3 4 ', '99999999999'].map((x) => Q.countErr(x)),
      kept: ['12a3', '-5', '5-', '1234567890123456', '1,234.5', '한글'].map((x) => Q.countInput(x)),
      fit: Q.countSave(storeOf([deckOf([buy('099990', 10, 50000, '2026-01-05'), buy('099990', 20, 5000, '2026-04-01')], [], { id: 'b1' })]),
        'b1', '099990', '2026-03-02', '20', TODAY, 1).err,
      counts: deck.counts, valid: St.validStore(ok.next, TODAY), v: St.versionFor(ok.next),
      fix: { agree: fix.agree, counts: fix.next.decks[0].counts || null },
      apply: St.validStore(Q.countApply(data, 'b1', '099990', '2026-03-02', ok, TODAY, 5), TODAY),
      later: [Q.readLater('k'), Q.writeLater('k', Q.askKey('b1', '099990', '2026-03-02'), TODAY), Q.readLater('k'), mem.get('k.later')],
    };
    """)
    assert out["errs"] == ["min", "min", "dec", "min", "min"]            # 13 digits is not a number the field takes
    assert out["errs2"] == ["min", "min", "min", "min", "dec", "dec", "dec", "dec", "min"]
    assert out["fine"] == [None] * 5
    # the field keeps digits (11 at most: 99,999,999,999 is under COUNT_MAX), commas, spaces, a decimal point and a leading minus
    assert out["kept"] == ["123", "-5", "5", "12345678901", "1,234.5", ""]
    assert out["fit"] == "fit"                                            # no more than the 20 shares bought after the day
    assert out["counts"] == [{"t": "099990", "date": "2026-03-02", "n": 50, "r": 5, "at": "2026-12-13", "sd": [], "ts": 1700000000000}]
    assert out["valid"] is True and out["v"] == 1                     # not a version-2 part: a v1 store stays v1
    assert out["fix"] == {"agree": True, "counts": None}              # typing DART's count takes the entry out
    assert out["apply"] is True
    assert out["later"][0] == {} and out["later"][1] is True and out["later"][2] == {"b1|099990|2026-03-02": "2026-12-13"}


# ---------------- store.js: checks, merge, file round trip, the earlier app ----------------

def test_store_checks_each_entry_and_refuses_a_file_with_a_bad_one():
    out = run("""
    const d = deckOf([buy('099990', 10, 50000, '2026-01-05')], [sell('099990', 30, 9000, '2026-06-01')]);
    const good = { t: '099990', date: '2026-03-02', n: 50, r: 5, at: '2026-12-10', ts: 1700000000000 };
    const p = (counts, x = d) => { const q = St.deckProblem({ ...x, counts }, TODAY); return q ? q.part + ':' + q.why : null; };
    const file = (counts) => St.parseImport(St.exportText(storeOf([{ ...d, counts }])), TODAY, false);
    const bad = {
      notList: {}, extraKey: [{ ...good, x: 1 }], noTs: [{ ...good, ts: undefined }], zero: [{ ...good, n: 0 }], dec: [{ ...good, n: 1.5 }],
      big: [{ ...good, n: 1e12 }], r0: [{ ...good, r: 0 }], rHuge: [{ ...good, r: 1001 }], rNaN: [{ ...good, r: 'x' }],
      atBefore: [{ ...good, at: '2026-03-01' }], atFuture: [{ ...good, at: '2026-12-14' }], badDate: [{ ...good, date: '2026-02-30' }],
      badTs: [{ ...good, ts: -1 }], code: [{ ...good, t: '' }], twoNear: [good, { ...good, date: '2026-03-09', ts: 2 }],
      // #244 round 3: sd, the 주식배당 dates read when it was typed (optional): a list of real days, none after `at`, at most 1,000
      sdNotList: [{ ...good, sd: '2026-06-30' }], sdBadDay: [{ ...good, sd: ['2026-02-30'] }], sdAfter: [{ ...good, sd: ['2026-12-11'] }],
      sdLong: [{ ...good, sd: Array.from({ length: 1001 }, () => '2026-06-30') }], sdNum: [{ ...good, sd: [20260630] }],
    };
    out = {
      good: p([good]), sdOk: p([{ ...good, sd: [] }, { ...good, date: '2026-05-04', sd: ['2026-03-30', '2026-12-10'] }]), r1: p([{ ...good, r: 1, n: 10 }], deckOf([buy('099990', 10, 50000, '2026-01-05')])), twoFar: p([good, { ...good, date: '2026-04-01' }]),
      without: p(undefined), withoutSaleOk: (() => { const q = St.deckProblem(d, TODAY); return q && q.why; })(),
      bad: Object.fromEntries(Object.entries(bad).map(([k, v]) => [k, p(k === 'noTs' ? [{ t: good.t, date: good.date, n: good.n, r: good.r, at: good.at }] : v)])),
      fileGood: !!file([good]), fileBad: file([{ ...good, n: 0 }]), why: St.importProblem(St.exportText(storeOf([{ ...d, counts: [{ ...good, n: 0 }] }])), TODAY, false),
      issues: St.importIssues(St.exportText(storeOf([{ ...d, counts: [{ ...good, n: 0 }] }])), TODAY),
    };
    // held.js okCount and the store's copy, entry by entry (no other key, no ts, at not after today: what only the store checks)
    const one = deckOf([buy('099990', 10, 50000, '2026-01-05')]);
    const cases = [];
    for (const n of [1, 10, 50, 0, -1, 1.5, 9e11, 9e11 + 1, 1e12, '5', null, NaN])
      for (const r of [5, 1, 0.001, 0.0009, 1000, 1000.5, 0, -2, Infinity, NaN, '5', null])
        cases.push({ t: '099990', date: '2026-03-02', n, r, at: '2026-12-10' });
    for (const [date, at] of [['2026-03-02', '2026-03-02'], ['2026-03-02', '2026-03-01'], ['2026-02-30', '2026-12-10'], ['2026-3-2', '2026-12-10'],
      ['2026-03-02', '2026-13-01'], [20260302, '2026-12-10'], ['2024-02-29', '2024-02-29'], ['2023-02-29', '2024-03-01'], ['', '2026-12-10']])
      cases.push({ t: '099990', date, n: 50, r: 5, at });
    cases.push({ t: '', date: '2026-03-02', n: 50, r: 5, at: '2026-12-10' }, { t: 99990, date: '2026-03-02', n: 50, r: 5, at: '2026-12-10' }, null, [], 'x');
    for (const sd of [[], ['2026-06-30'], ['2026-12-10'], ['2026-12-11'], ['2026-02-30'], ['2026-6-30'], '2026-06-30', [20260630], [null], {}, null,
      Array.from({ length: 1000 }, () => '2026-01-02'), Array.from({ length: 1001 }, () => '2026-01-02')])
      cases.push({ t: '099990', date: '2026-03-02', n: 50, r: 5, at: '2026-12-10', sd });
    out.agree = cases.filter((c) => {
      const held = H.okCount(c) && c.t === '099990';
      const store = St.deckProblem({ ...one, counts: [c] }, TODAY) == null;
      return held !== store;
    }).map((c) => JSON.stringify(c));
    """)
    assert out["good"] is None and out["sdOk"] is None and out["r1"] is None and out["twoFar"] is None
    assert out["without"] == "sales:sold more than held (2026-06-01)"   # the sale of 30 needs the typed count (50)
    assert out["withoutSaleOk"] == "sold more than held (2026-06-01)"
    assert out["bad"].pop("noTs") is None                               # ts is optional
    for k, v in out["bad"].items():
        assert v and v.startswith("counts:"), (k, v)
    assert out["bad"]["twoNear"] == "counts:two share counts for one event"
    # the store's own copy of the entry check (store.js: it is read with an older held.js) says what held.js okCount says
    assert out["agree"] == [], out["agree"]
    assert out["fileGood"] is True and out["fileBad"] is None and out["why"] and any("counts" in x for x in out["issues"]), out


def test_old_stores_load_unchanged_and_a_file_round_trips():
    out = run("""
    const d0 = deckOf([buy('099990', 10, 50000, '2026-01-05')]);
    const old = storeOf([d0]);
    const chk = St.checkStore(JSON.parse(JSON.stringify(old)), TODAY);
    const good = { t: '099990', date: '2026-03-02', n: 50, r: 5, at: '2026-12-10', ts: 1700000000000 };
    const withC = storeOf([{ ...d0, counts: [good] }]);
    const file = St.exportText(withC);
    const back = St.parseImport(file, TODAY, false);
    out = {
      oldSame: JSON.stringify(chk.data) === JSON.stringify(old) && chk.problems.length === 0,
      roundTrip: back && JSON.stringify(back.decks[0].counts) === JSON.stringify([good]),
      v: [St.versionFor(withC), St.versionFor(storeOf([{ ...d0, counts: [good], splits: [{ t: '099990', date: '2026-03-02', r: 5 }] }]))],
    };
    """)
    assert out == {"oldSame": True, "roundTrip": True, "v": [1, 2]}


def test_two_tabs_keep_the_later_count_and_removal_drops_it():
    out = run("""
    const d0 = deckOf([buy('099990', 10, 50000, '2026-01-05'), buy('099980', 1, 100000, '2026-01-05')], [], { id: 'b1' });
    const a = { t: '099990', date: '2026-03-02', n: 50, r: 5, at: '2026-12-10', ts: 1000 }, b = { ...a, n: 40, r: 4, ts: 2000 }, c = { ...a, date: '2026-03-04', n: 60, r: 6, ts: 500 };
    // two tabs (store.mergeTabs: unionDeck); a records file instead replaces the portfolio with the file's (mergeStores), counts included
    const m = (x, y) => St.mergeTabs(storeOf([{ ...d0, counts: [y] }]), storeOf([{ ...d0, counts: [x] }]), TODAY).decks[0].counts;
    const gone = St.withoutHolding(storeOf([{ ...d0, counts: [a] }]), 'b1', '099990', TODAY, 4000);
    const merged = St.mergeTabs(storeOf([{ ...d0, counts: [a] }]), gone, TODAY);
    out = {
      later: [m(a, b), m(b, a)], near: m(a, c),
      removed: gone.decks[0].counts, mergedAfterRemove: merged.decks[0].counts || null, valid: St.validStore(merged, TODAY),
      withCount: [St.withCount(storeOf([{ ...d0, counts: [a] }]), 'b1', '099990', '2026-03-05', { ...b }, TODAY, 7).decks[0].counts,
        St.withCount(storeOf([{ ...d0, counts: [a] }]), 'b1', '099990', '2026-03-05', null, TODAY, 7).decks[0].counts || null,
        St.withCount(storeOf([d0]), 'b1', '099970', '2026-03-05', { ...b, t: '099970' }, TODAY, 7)],
    };
    """)
    b = {"t": "099990", "date": "2026-03-02", "n": 40, "r": 4, "at": "2026-12-10", "ts": 2000}
    assert out["later"][0] == [b] and out["later"][1] == [b]
    assert len(out["near"]) == 1 and out["near"][0]["ts"] == 1000                 # one per event (dates 2 days apart), the later save
    assert out["removed"] == [] and out["mergedAfterRemove"] is None and out["valid"] is True
    assert out["withCount"][0] == [{**b, "ts": 7}] and out["withCount"][1] is None and out["withCount"][2] is None


def test_the_earlier_app_reads_a_store_with_typed_counts():
    """Revert cost: main c5f29b6e ignores counts. A portfolio whose records only the typed count makes valid (a later sale of the new count)
    is set aside by that app (kept, nothing lost); every other portfolio reads as before, the holding left out with today's line."""
    out = run("""
    const good = { t: '099990', date: '2026-03-02', n: 50, r: 5, at: '2026-12-10', ts: 1700000000000 };
    const quiet = { ...deckOf([buy('099990', 10, 50000, '2026-01-05')], [], { id: 'q' }), counts: [good] };
    const sold = { ...deckOf([buy('099990', 10, 50000, '2026-01-05')], [sell('099990', 30, 9000, '2026-06-01')], { id: 's' }), counts: [good] };
    const now = St.checkStore(storeOf([quiet, sold]), TODAY), then = Old.checkStore(storeOf([quiet, sold]), TODAY);
    out = { now: [now.data.decks.map((d) => d.id), now.problems.length], then: [then.data.decks.map((d) => d.id), then.problems],
      keeps: JSON.stringify(then.data.decks[0].counts) === JSON.stringify([good]), heldThen: OldH.heldQty(quiet).get('099990') };
    """)
    assert out["now"] == [["q", "s"], 0]
    assert out["then"][0] == ["q"] and len(out["then"][1]) == 1 and "sold more than held" in out["then"][1][0]
    assert out["keeps"] is True and out["heldThen"] == 10


# ---------------- round-1 review (#244): B2 · B3 · S4 · S5 · S6 · the event window ----------------

def test_a_sale_at_the_typed_count_then_remove_sell_and_remove_and_two_tabs():
    """B2: 빼기 · 팔고 빼기 · two tabs after a sale at the typed count. The history entry carries the stock's typed counts."""
    out = run("""
    set(undefined);
    const ctx = ctxOf();
    const e = { t: '099990', date: '2026-03-02', n: 50, r: 5, at: '2026-12-10', ts: 1000 };
    const two = (sales, more = {}) => ({ ...deckOf([buy('099990', 10, 50000, '2026-01-05'), buy('099980', 1, 100000, '2026-01-05')], sales, { id: 'b1' }),
      counts: [e], ...more });
    const all50 = storeOf([two([sell('099990', 50, 9000, '2026-12-11')])]);
    const part20 = storeOf([two([sell('099990', 20, 9000, '2026-12-11')])]);
    const out1 = St.withoutHolding(all50, 'b1', '099990', TODAY, 5000);
    const out2 = St.withoutHolding(part20, 'b1', '099990', TODAY, 5000);
    const load = { data: { fx: 1400 }, byT: ctx.byT };
    const sr = Ed.sellAndRemove(all50, 'b1', '099990', { reason: 'thesis', raise: 100, load, today: TODAY, ts: 6000 });
    // two tabs: one sold 20 at the typed count, the other took the stock out before any sale (a removal mark, no history entry)
    const sold = storeOf([two([sell('099990', 20, 9000, '2026-12-11')])]);
    const gone = St.withoutHolding(storeOf([two([])]), 'b1', '099990', TODAY, 9000);
    const mAB = St.mergeTabs(sold, gone, TODAY), mBA = St.mergeTabs(gone, sold, TODAY);
    // one tab sold 50 and took it out (history with counts), the other still holds it with the typed count
    const mCD = St.mergeTabs(storeOf([two([])]), out1, TODAY), mDC = St.mergeTabs(out1, storeOf([two([])]), TODAY);
    const hist = (s) => (s.decks[0].history || []).map((h) => ({ t: h.t, sales: (h.sales || []).length, counts: h.counts || null }));
    // a dividend deleted from such a history entry (records.withoutRecord) reads the entry with its counts
    const withDiv = { ...out1.decks[0], history: [{ ...out1.decks[0].history[0], divs: [{ t: '099990', amount: 1000, ccy: 'KRW', date: '2026-12-12' }] }] };
    const del = R2.withoutRecord(storeOf([withDiv]), 'b1', { list: 'divs', entry: 0, index: 0, rec: withDiv.history[0].divs[0] }, TODAY);
    // what the earlier rule did: the history entry without its counts is refused
    const bare = { ...out1.decks[0], history: out1.decks[0].history.map(({ counts, ...h }) => h) };
    const bad = (h) => { const q = St.deckProblem({ ...out1.decks[0], history: [h] }, TODAY); return q ? q.part + ':' + q.why : null; };
    const h0 = out1.decks[0].history[0];
    out = {
      out1: [St.validStore(out1, TODAY), hist(out1), out1.decks[0].counts || null],
      out2: [St.validStore(out2, TODAY), hist(out2)],
      sr: [sr.ok, sr.ok && St.validStore(sr.data, TODAY), sr.ok && hist(sr.data)],
      mAB: [St.validStore(mAB, TODAY), hist(mAB), mAB.decks[0].counts || null, mAB.decks[0].holdings.map((h) => h.t)],
      mBA: [St.validStore(mBA, TODAY), hist(mBA)],
      mCD: [St.validStore(mCD, TODAY), hist(mCD), mCD.decks[0].counts || null], mDC: [St.validStore(mDC, TODAY), hist(mDC)],
      del: del.ok && St.validStore(del.data, TODAY),
      bare: (() => { const q = St.deckProblem(bare, TODAY); return q && q.why; })(),
      otherStock: bad({ ...h0, counts: [{ ...e, t: '099980' }] }), badCount: bad({ ...h0, counts: [{ ...e, n: 0 }] }),
      // 내 수익 and the 코스피 comparison read the history entry with its typed count: the stock is not left out after 빼기
      spOut: [...T.spOut(out1.decks[0], ctx)],
      file: !!St.parseImport(St.exportText(out1), TODAY, false),
      // revert cost: the earlier app (main c5f29b6e) reads the entry without its counts and sets that portfolio aside (kept), as for a
      // portfolio's own sale at the typed count (test_the_earlier_app_reads_a_store_with_typed_counts)
      old: (() => { const r = Old.checkStore(JSON.parse(JSON.stringify(out1)), TODAY); return [r.data.decks.length, r.problems.length]; })(),
    };
    """)
    one = {"t": "099990", "sales": 1, "counts": [{"t": "099990", "date": "2026-03-02", "n": 50, "r": 5, "at": "2026-12-10", "ts": 1000}]}
    assert out["out1"] == [True, [one], []]                               # the portfolio keeps none of it (an empty list, as before)
    assert out["out2"] == [True, [one]]
    assert out["sr"] == [True, True, [one]]
    assert out["mAB"] == [True, [one], None, ["099980"]]                   # the merge's history entry takes the typed count with the sale
    assert out["mBA"] == [True, [one]]
    assert out["mCD"] == [True, [one], None] and out["mDC"] == [True, [one]]
    assert out["del"] is True
    assert out["bare"] == "sold more than held (2026-12-11)"              # without its counts the entry reads 10 shares sold as 50
    assert out["otherStock"] == "history:a share count of another stock"
    assert out["badCount"] and out["badCount"].startswith("history[1].counts:")
    assert out["spOut"] == [] and out["file"] is True
    assert out["old"] == [0, 1]


def test_typing_the_dart_count_after_a_sale_keeps_the_entry_the_records_need():
    """B3: typed 50, sold 30, DART x4 (40) -> the broker shows 10; typing 10 agrees with DART but the stored records need the entry."""
    out = run("""
    set({ v: 2, nofile: [], hold: HOLD.filter((x) => x[0] !== '099990'), out: [] });   // DART confirmed: the event left the hold list
    const ctx = ctxOf();
    const e = { t: '099990', date: '2026-03-02', n: 50, r: 5, at: '2026-11-01', ts: 1000 };
    const stored = { ...deckOf([buy('099990', 10, 50000, '2026-01-05')], [sell('099990', 30, 9000, '2026-12-11')], { id: 'b1' }), counts: [e] };
    const dart = [{ t: '099990', date: '2026-03-02', r: 4 }];
    const view = storeOf([withView(stored, dart)]);
    const before = Q.countView(view.decks[0], '099990', ctx, view.decks);
    const r = Q.countSave(view, 'b1', '099990', '2026-03-02', '10', TODAY, 7000);
    const applied = Q.countApply(storeOf([stored]), 'b1', '099990', '2026-03-02', r, TODAY, 7000);
    const after = withView(applied.decks[0], dart);
    // the app then stores data.json's split (the entry agrees: not in use) and takes the entry out
    const sp = L.withStoredSplitsChecked(storeOf([after]), TODAY);
    const clean = L.withoutAgreedCounts(sp.data, TODAY);
    out = {
      before, err: r.err || null, agree: r.agree, kept: r.kept, valid: St.validStore(r.next, TODAY),
      applied: [St.validStore(applied, TODAY), applied.decks[0].counts.map((c) => [c.n, c.r])],
      screen: [H.heldQty(after).get('099990'), Q.countView(after, '099990', ctx, [after])],
      stored: sp.added.map((x) => [x.t, x.date, x.r]), cleaned: [clean.removed.length, clean.data.decks[0].counts || null, St.validStore(clean.data, TODAY),
        H.heldQty(clean.data.decks[0]).get('099990')],
      warned: warns.filter((w) => w.includes('share count not saved')),
    };
    set(undefined);
    """)
    assert out["before"] == {"kind": "differ", "day": "2026-03-02", "n": 50, "dartN": 40}
    assert out["err"] is None and out["agree"] is True and out["kept"] is True and out["valid"] is True
    assert out["applied"] == [True, [[10, 4]]]                            # (10 + 30) / 10: the same ratio as DART's
    assert out["screen"] == [10, None]                                    # DART's split reads 10 shares: no line
    assert out["stored"] == [["099990", "2026-03-02", 4]] and out["cleaned"] == [1, None, True, 10]
    assert out["warned"] == []                                            # the first try without the entry is quiet


def test_a_record_added_later_before_the_typing_day_is_no_mismatch_by_itself():
    """S4: DART's count and the typed ratio's are read on the same records."""
    out = run("""
    set({ v: 2, nofile: [], hold: HOLD.filter((x) => x[0] !== '099990'), out: [] });
    const ctx = ctxOf();
    const e = { t: '099990', date: '2026-03-02', n: 50, r: 5, at: '2026-11-01', ts: 1000 };
    // 3 shares bought on 2026-05-04 (after the day, before the typing day), recorded only after the count was typed
    const d = { ...deckOf([buy('099990', 10, 50000, '2026-01-05'), buy('099990', 3, 10000, '2026-05-04')], [], { id: 'b1' }), counts: [e] };
    const st = (x) => H.countsState(x).map((s) => [s.use, s.dartN, s.typedN, s.dartShown]);
    const x5 = withView(d, [{ t: '099990', date: '2026-03-02', r: 5 }]), x4 = withView(d, [{ t: '099990', date: '2026-03-02', r: 4 }]);
    out = { x5: [st(x5), Q.countView(x5, '099990', ctx, [x5]), H.heldQty(x5).get('099990')],
      x4: [st(x4), Q.countView(x4, '099990', ctx, [x4]), H.heldQty(x4).get('099990')] };
    set(undefined);
    """)
    assert out["x5"] == [[[False, 53, 53, 50]], None, 53]                 # both x5: DART's row, no line (it said 53 vs 50 before)
    assert out["x4"][0] == [[True, 43, 53, 40]] and out["x4"][2] == 53     # x4: the typed count stays
    assert out["x4"][1] == {"kind": "differ", "day": "2026-03-02", "n": 50, "dartN": 40}   # 40 vs the typed 50, the same records


def test_no_question_when_another_portfolio_holds_it_or_it_is_sold_out_or_a_later_split():
    """S5 (a choice for Jack) · S6 · the event window: when the question is not asked."""
    out = run("""
    set(undefined);
    const ctx = ctxOf();
    const mine = deckOf([buy('099990', 10, 50000, '2026-01-05')], [], { id: 'b1' });
    const other = (purchases, sales = []) => deckOf(purchases, sales, { id: 'b2' });
    const v = (d, decks) => Q.countView(d, '099990', ctx, decks);
    const soldOut = deckOf([buy('099990', 10, 50000, '2026-01-05')], [sell('099990', 10, 9000, '2026-06-01')], { id: 'b1' });
    const later = (date) => withView(mine, [{ t: '099990', date, r: 2 }]);
    out = {
      alone: v(mine, [mine]),
      otherOver: v(mine, [mine, other([buy('099990', 5, 50000, '2026-01-05')])]),
      otherAfter: v(mine, [mine, other([buy('099990', 5, 10000, '2026-05-04')])]),         // bought after the day: the broker total holds it too
      otherSold: v(mine, [mine, other([buy('099990', 5, 50000, '2026-01-05')], [sell('099990', 5, 9000, '2026-05-04')])]),
      otherStock: v(mine, [mine, other([buy('099980', 1, 100000, '2026-01-05')])]),
      soldOut: v(soldOut, [soldOut]),
      // a split of the stock 11 days or more after the day: the count would hold that one too
      splitNear: v(later('2026-03-12'), [later('2026-03-12')]), splitFar: v(later('2026-03-13'), [later('2026-03-13')]),
      ratioSplit: H.typedRatio(later('2026-03-13'), '099990', '2026-03-02', 100, TODAY),
      ratioSplitAfterTyping: H.typedRatio(later('2026-12-12'), '099990', '2026-03-02', 50, '2026-12-11').r,
      // a typed count already in use: its lines stay, and the card to change it is not offered while another portfolio holds the stock
      typed: (() => { const e = H.typedRatio(mine, '099990', '2026-03-02', 50, TODAY).entry; const d = { ...mine, counts: [e] };
        return [v(d, [d]), v(d, [d, other([buy('099990', 5, 10000, '2026-05-04')])])]; })(),
    };
    """)
    assert out["alone"] == {"kind": "ask", "day": "2026-03-02"}
    assert out["otherOver"] is None and out["otherAfter"] is None
    assert out["otherSold"] == {"kind": "ask", "day": "2026-03-02"} and out["otherStock"] == {"kind": "ask", "day": "2026-03-02"}
    assert out["soldOut"] is None
    assert out["splitFar"] is None and out["ratioSplit"] == {"why": "split"}
    assert out["ratioSplitAfterTyping"] == 5                            # a split after the day typed is a later event: not refused
    assert out["typed"] == [{"kind": "entered", "day": "2026-03-02", "n": 50}, {"kind": "entered", "day": "2026-03-02", "n": 50, "locked": "other"}]


def test_a_dart_row_dated_after_the_event_window_never_stacks_on_the_typed_ratio():
    """The event window (round-1 nit): a typed entry stands for every split of its stock up to the day it was typed. Round 2: only a
    row within 10 days of the day (the pipeline's same-event window) confirms it; a row dated further on, before the typing day, may be
    another event's (published after the count was typed): never read on top of the typed ratio, never DART's count for this day."""
    out = run("""
    const e = { t: '099990', date: '2026-03-02', n: 50, r: 5, at: '2026-11-01', ts: 1000 };
    const d = { ...deckOf([buy('099990', 10, 50000, '2026-01-05')], [], { id: 'b1' }), counts: [e] };
    const at = (date, r) => withView(d, [{ t: '099990', date, r }]);
    const q = (x) => [H.heldQty(x).get('099990'), H.countsState(x).map((s) => [s.use, s.dart])];
    const both = (r) => withView(d, [{ t: '099990', date: '2026-03-04', r }, { t: '099990', date: '2026-04-20', r: 2 }]);
    const st = (x) => H.countsState(x).map((s) => [s.use, s.dart, s.dartN, s.typedN]);
    out = {
      late5: q(at('2026-04-20', 5)),      // a row 49 days after the day, before the typing day: not DART's count for this day
      late4: q(at('2026-04-20', 4)),      // the same: the typed count, never 50 x 4
      edge: [q(at('2026-03-12', 4)), q(at('2026-03-13', 4))],   // 10 days after the day confirms it; 11 days does not
      after: q(at('2026-11-20', 2)),      // a split after the typing day: a later event, read on top (50 x 2)
      store: [L.splitsToStore(at('2026-04-20', 4), '099990'), L.splitsToStore(at('2026-11-20', 2), '099990')],
      // DART's row for the day and another event's row before the typing day: the typed ratio covers both, DART's count reads both
      // (x5: 10 x 5 x 2 = 100, a mismatch with the typed 50 · x2.5: 50, they agree)
      both: [st(both(5)), H.heldQty(both(5)).get('099990'), st(both(2.5)), H.heldQty(both(2.5)).get('099990')],
    };
    """)
    assert out["late5"] == [50, [[True, False]]]
    assert out["late4"] == [50, [[True, False]]]
    assert out["edge"] == [[50, [[True, True]]], [50, [[True, False]]]]
    assert out["after"] == [100, [[True, False]]]
    assert out["store"][0] is None and out["store"][1] == [{"t": "099990", "date": "2026-11-20", "r": 2}]
    assert out["both"][0] == [[True, True, 100, 50]] and out["both"][1] == 50
    assert out["both"][2] == [[False, True, 50, 50]] and out["both"][3] == 50


def test_no_change_card_while_a_later_split_would_refuse_every_count():
    """Round-2 review (S): a typed count in use, DART later confirms another count, and a split of the stock is dated more than 10 days
    after the day: every save would be refused (held.typedRatio "split"), so the change card is not offered (as the question is not);
    the after-entry and mismatch lines stay."""
    out = run("""
    set({ v: 2, nofile: [], hold: HOLD.filter((x) => x[0] !== '099990'), out: [] });
    const ctx = ctxOf();
    const e = { t: '099990', date: '2026-03-02', n: 50, r: 5, at: '2026-06-01', ts: 1000 };
    const d0 = { ...deckOf([buy('099990', 10, 50000, '2026-01-05')], [], { id: 'b1' }), counts: [e] };
    const x = withView(d0, [{ t: '099990', date: '2026-03-02', r: 4 }, { t: '099990', date: '2026-09-01', r: 2 }]);
    const only = withView(d0, [{ t: '099990', date: '2026-03-02', r: 4 }]);
    const ask = { isOpen: () => true, focusOn: () => false, open: () => {}, close: () => {}, later: () => {} };
    const row = (deck) => QV.countRow({ deck, t: '099990', ctx, can: true, ask, data: storeOf([deck]), setStoreData: () => {} });
    const rx = row(x), ro = row(only);
    out = {
      view: Q.countView(x, '099990', ctx, [x]), qty: H.heldQty(x).get('099990'),
      row: [rx.card === null, rx.button === null, text(renderToStaticMarkup(h('div', null, rx.note)))],
      only: [ro.cv, ro.card !== null],
      saves: ['80', '100', '40'].map((s) => Q.countSave(storeOf([x]), 'b1', '099990', '2026-03-02', s, TODAY, 1).err || null),
      ratio: H.typedRatio(x, '099990', '2026-03-02', 80, TODAY),
    };
    set(undefined);
    """)
    assert out["view"] == {"kind": "differ", "day": "2026-03-02", "n": 50, "dartN": 40, "locked": "split"}
    assert out["qty"] == 100                                           # 50 typed, then the later 1:2
    assert out["row"][0] is True and out["row"][1] is True            # no card, no change button
    assert SPEC["after"].replace("{n}", "50") in out["row"][2]
    assert SPEC["differ"].replace("{n}", "40").replace("{m}", "50") in out["row"][2]
    assert out["only"] == [{"kind": "differ", "day": "2026-03-02", "n": 50, "dartN": 40}, True]   # without the later split: it opens
    assert out["saves"] == ["fit", "fit", "fit"] and out["ratio"] == {"why": "split"}   # what the hidden card would have said


def test_a_count_the_records_cannot_take_gets_jacks_line_and_nothing_else_does():
    """Jack, 2026-12-17 (answer 5): a whole number of 1 or more the records cannot take is "fit" (share.askErrAfter): no more than the
    shares recorded on or after the day, a ratio out of range, a later sale then below 0, nothing held over the day, a later split. Below 1
    stays "min", a decimal "dec" (his lines of 12-16). A portfolio that is gone or a day that cannot be read is "gone": no line (the card
    never offers either)."""
    out = run("""
    const D = '2026-03-02';
    const one = (purchases, sales, text, { view = null, day = D, id = 'b1' } = {}) => {
      let d = deckOf(purchases, sales, { id: 'b1' });
      if (view) d = withView(d, view);
      return Q.countSave(storeOf([d]), id, '099990', day, text, TODAY, 1).err || null;
    };
    const B0 = [buy('099990', 10, 50000, '2026-01-05')];
    out = {
      below: one([...B0, buy('099990', 20, 10000, '2026-04-01')], [], '20'),
      range: one([buy('099990', 1, 50000, '2026-01-05')], [], '2000000'),
      sold: one([...B0, buy('099990', 30, 10000, '2026-05-01')], [sell('099990', 30, 10000, '2026-04-01')], '10'),
      none: one([buy('099990', 10, 10000, '2026-04-01')], [], '20'),
      split: one(B0, [], '80', { view: [{ t: '099990', date: '2026-09-01', r: 2 }] }),
      min: one(B0, [], '0'), dec: one(B0, [], '2.5'), ok: one(B0, [], '50'),
      gone: one(B0, [], '50', { id: 'nope' }), date: one(B0, [], '50', { day: '2026-02-30' }),
      lines: C.share,
    };
    """)
    for k in ("below", "range", "sold", "none", "split"):
        assert out[k] == "fit", (k, out[k])
    assert out["min"] == "min" and out["dec"] == "dec" and out["ok"] is None
    assert out["gone"] == "gone" and out["date"] == "gone"
    assert out["lines"]["askErrAfter"] == SPEC["askErrAfter"]
    jsx = open(os.path.join(ROOT, "src/v2/sharecount.jsx"), encoding="utf-8").read()
    assert 'const ERR_LINE = { min: "askErr", dec: "askErrDec", fit: "askErrAfter" };' in jsx   # "gone": no line, the field unmarked


def test_a_typed_count_stands_for_a_bonus_issue_counted_in_whole_shares():
    """#269 counts a 무상증자 (a data.json split marked bonus) in whole new shares. A typed count for its event stands for it (sdiv.js
    sdivAdds typedCovers): its new shares are not added on top of the typed ratio, so the ratio, the count and DART's count are read once."""
    out = run("""
    const v = (d) => withView(d, [{ t: '099990', date: '2026-03-04', r: 1.5, bonus: true }]);
    const recs = () => deckOf([buy('099990', 10, 50000, '2026-01-05')]);
    const d0 = v(recs());
    const e16 = H.typedRatio(d0, '099990', '2026-03-02', 16, TODAY), e15 = H.typedRatio(d0, '099990', '2026-03-02', 15, TODAY);
    const d16 = v({ ...recs(), counts: [e16.entry] }), d15 = v({ ...recs(), counts: [e15.entry] });
    out = { plain: H.heldQty(d0).get('099990'), r16: e16.r, agree15: e15.agree,
      q16: H.heldQty(d16).get('099990'), st16: H.countsState(d16).map((s) => [s.use, s.dartN, s.typedN, s.dartShown]),
      q15: H.heldQty(d15).get('099990'), st15: H.countsState(d15).map((s) => [s.use, s.dartN, s.typedN]),
      sp16: [...H.splitsOf(d16).get('099990')] };
    """)
    assert out["plain"] == 15                                        # 10 + 5 whole new shares (#269)
    assert out["r16"] == 1.6 and out["q16"] == 16                     # 16 typed: 10 x 1.6, the 무상증자's 5 not added on top
    assert out["st16"] == [[True, 15, 16, 15]]                        # DART's count 15 differs: the typed count stays, the line says 15
    assert out["sp16"] == [{"date": "2026-03-02", "r": 1.6, "typed": True, "n": 16, "at": "2026-12-13", "sd": []}]
    assert out["agree15"] is True and out["q15"] == 15 and out["st15"] == [[False, 15, 15]]


# 094170-like (bheld 2018-06-12, then 10% 주식배당 three times) and 072990-like (bwait 2019-03-22, then seven small 주식배당): #263's seed x
SD_094170 = ("2018-06-12", [("2018-12-27", 0.1), ("2020-12-29", 0.1), ("2024-12-27", 0.1)])
SD_072990 = ("2019-03-22", [("2019-12-27", 0.0084969), ("2020-12-29", 0.0100477), ("2021-12-29", 0.0109637), ("2022-12-28", 0.0144287),
                            ("2023-12-27", 0.0167772), ("2024-12-27", 0.0107001), ("2025-12-29", 0.0063861)])
SD_HELP = r"""
const TS = '099990';
// A shares bought 2016-06-01; the stored 주식배당 rows sd ([date, x]); typed counts
const sdDeck = (A, sd, more = {}) => deckOf([buy(TS, A, 1000, '2016-06-01')], [], { sdivs: sd.map(([date, x]) => ({ t: TS, date, x })), ...more });
// what the broker app shows: the event's whole shares (floor), then each 주식배당's whole new shares (floor) on the shares held then
const broker = (A, rt, sd) => { let n = Math.floor(A * rt + 1e-9); for (const [, x] of sd) n += Math.floor(n * x + 1e-9); return n; };
const save = (A, day, sd, n) => { const x = H.typedRatio(sdDeck(A, sd), TS, day, n, TODAY);
  return x.entry ? { r: x.r, q: H.heldQty(sdDeck(A, sd, { counts: [x.entry] })).get(TS), entry: x.entry } : { why: x.why }; };
"""


def test_the_reviewers_three_counts_are_taken_and_saved_as_typed():
    """#244 round C (B2): three true broker counts that the earlier solve refused with 「이 주식 수는 적어 두신 매매 기록과 맞지 않아요…」.
    Each is accepted and the holding counts exactly the typed number."""
    out = run(SD_HELP + """
    out = {
      merge: save(99, '2026-03-02', [['2026-06-01', 0.1]], 9),                                   // 10:1 병합, then 10%: floor(9 x 1.1) = 9
      c094170: save(17, '2018-06-12', [['2018-12-27', 0.1], ['2020-12-29', 0.1], ['2024-12-27', 0.1]], 22),   // 17 x 1.1 = 18 → 19 → 20 → 22
      three: save(13, '2026-03-02', [['2026-05-01', 0.05], ['2026-08-03', 0.1]], 44),            // 13 x 3 = 39 → 40 → 44
    };
    """)
    for k, n in (("merge", 9), ("c094170", 22), ("three", 44)):
        assert out[k].get("q") == n and out[k]["entry"]["n"] == n, (k, out[k])


@pytest.mark.parametrize("shape", ["094170", "072990"])
def test_every_count_some_ratio_gives_is_taken_and_no_other(shape):
    """#244 round C (B2): over a 094170 and a 072990 shape, every broker count (the event's whole shares, then each 주식배당's; on a grid of
    ratios and at random ones) is accepted and saved as typed (0 refusals); an accepted count always comes back as itself, exactly (0
    accepted counts that no ratio gives). #244 round 3 (NIT 1 · NIT 2, Jack's Q9 of 12-23): a count the app's own reading only rounds down
    to at a random ratio (553.44 shares read as 553) is no broker count; the solve now takes a count only when the saved ratio gives it
    exactly, so such a count may be refused, and when taken it comes back as itself."""
    day, sd = SD_094170 if shape == "094170" else SD_072990
    out = run(SD_HELP + f"""
    const day = {json.dumps(day)}, sd = {json.dumps(sd)};
    let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    let tried = 0, refused = [], wrong = [], acc = 0;
    for (const rt of [0.1, 1 / 3, 0.5, 1.1, 1.2, 1.5, 2, 3, 5, 10]) for (let A = 1; A <= 160; A += 3) {{
      const n = broker(A, rt, sd);
      if (n < 1) continue;
      tried++;
      const x = save(A, day, sd, n);
      if (x.why) refused.push([A, rt, n, x.why]); else if (x.q !== n) wrong.push([A, rt, n, x.q]);
    }}
    for (let i = 0; i < 300; i++) {{                                             // a ratio drawn at random: the broker count it gives
      const A = 1 + Math.floor(rnd() * 400), rt = 0.05 + rnd() * 20;
      const n = broker(A, rt, sd);
      if (!(n >= 1)) continue;
      tried++;
      const x = save(A, day, sd, n);
      if (x.why) refused.push([A, rt, n, x.why]); else if (x.q !== n) wrong.push([A, rt, n, x.q]);
    }}
    let own = 0, ownTaken = 0;
    for (let i = 0; i < 300; i++) {{                                             // the app's own reading at a random ratio: if taken, exact
      const A = 1 + Math.floor(rnd() * 400), r = 0.05 + rnd() * 20;
      const e = {{ t: TS, date: day, n: 1, r, at: TODAY }};
      const n = Math.floor(H.heldQty(sdDeck(A, sd, {{ counts: [e] }})).get(TS) + 1e-6);
      if (!(n >= 1)) continue;
      own++;
      const x = save(A, day, sd, n);
      if (!x.why) {{ ownTaken++; if (x.q !== n) wrong.push([A, r, n, x.q]); }}
    }}
    for (let i = 0; i < 300; i++) {{                                             // any count: if taken, it comes back as itself
      const A = 1 + Math.floor(rnd() * 400), n = 1 + Math.floor(rnd() * 3000);
      const x = save(A, day, sd, n);
      if (!x.why) {{ acc++; if (x.q !== n) wrong.push([A, null, n, x.q]); }}
    }}
    out = {{ tried, refused: refused.slice(0, 10), nRefused: refused.length, wrong: wrong.slice(0, 10), nWrong: wrong.length, acc, own, ownTaken }};
    """)
    assert out["tried"] > 600 and out["acc"] > 100 and out["own"] > 250 and out["ownTaken"] > 100, out
    assert out["nRefused"] == 0, out
    assert out["nWrong"] == 0, out


SD3_HELP = r"""
const SDV = (t, rows) => rows.map(([date, x, dl]) => ({ t, date, x, ...(dl ? { dl } : {}) }));
// A shares of t bought 2016-06-01 at 1,000원 (more buys and sales [date, qty]); data.json's 주식배당 rows [date, x, dl?] on the view
const vDeck = (t, buys, rows, sales = [], more = {}) => ({ ...deckOf(buys.map(([date, qty]) => buy(t, qty, 1000, date)), sales.map(([date, qty]) => sell(t, qty, 1500, date)),
  { createdAt: '2010-01-01', ...more }), [SD.VIEW_SDIVS]: SDV(t, rows) });
const qOn = (d, t, day) => (H.heldUnits(d, day).get(t) || 0) / H.UNIT;
const money = (d, t) => { const x = L.ledger(d, t); return { held: x.held / H.UNIT, won: Math.round(x.lots.reduce((a, l) => a + (l.won || 0), 0)),
  avg: Math.round(x.avgOwn * 10) / 10, gains: x.sales.map((v) => Math.round(v.gain)) }; };
"""


def test_a_stock_dividend_read_when_the_count_was_typed_adds_its_shares_as_before():
    """#244 round 3 (round-2 review BLOCKER 1, Jack's Q9 of 12-23): round C's cover of every 주식배당 dated on or before the day a count was
    typed is undone. A 주식배당 the records were read with when the count was typed (typedRatio: the entry's sd) adds its whole new shares on
    its own day, as before round C, so the ratio is the event's alone and 원금, 평균 단가, sale gains and dated counts stay exact:
    (b) 094170's shape with a sale between, (c) every share sold (the 주식배당's too) and bought back, (d) dated counts, (e) the 기록 sheet."""
    out = run(SD3_HELP + """
    const T2 = '094170', D2 = '2018-06-12', AT = TODAY;
    const post = [['2018-12-27', 0.1], ['2020-12-29', 0.1], ['2024-12-27', 0.1]], pre = [['2017-12-27', 0.1]];
    const typed = (d, t, day, n) => { const r = H.typedRatio(d, t, day, n, AT); return r.entry ? { r: r.r, sd: r.entry.sd, d: { ...d, counts: [r.entry] } } : { why: r.why }; };
    // (b) 17 bought, true x2 on the day, three 10% 주식배당, 10 sold in 2022: broker 33 (34 → 37 → 40, 30 → 33)
    const b0 = vDeck(T2, [['2016-06-01', 17]], post, [['2022-06-02', 10]]), b = typed(b0, T2, D2, 33);
    // (c) 100 bought, +10 (2017-12-27), all 110 sold, 50 bought back, then the event x2: broker 100
    const c0 = vDeck(T2, [['2016-06-01', 100], ['2018-04-02', 50]], pre, [['2018-03-02', 110]]), c = typed(c0, T2, D2, 100);
    // (d) 100 bought, +10, 55 sold, the event x2: broker 110; and 060250's shape: 100 → 107 → 117 → 122 → 130 before its event, x1.5: 195
    const d0 = vDeck(T2, [['2016-06-01', 100]], pre, [['2018-03-02', 55]]), d = typed(d0, T2, D2, 110);
    const k = [['2016-12-28', 0.07], ['2017-12-27', 0.1], ['2018-12-27', 0.05], ['2020-12-29', 0.07]];
    const k0 = vDeck('060250', [['2016-06-01', 100]], k), kt = typed(k0, '060250', '2021-11-25', 195);
    out = {
      b: { r: b.r, sd: b.sd, m: money(b.d, T2) }, c: { r: c.r, q: H.heldQty(c.d).get(T2) },
      d: { r: d.r, m: money(d.d, T2), on: qOn(d.d, T2, '2018-01-02') },
      k: { r: kt.r, sd: kt.sd, on: qOn(kt.d, '060250', '2019-01-02'), now: H.heldQty(kt.d).get('060250'),
        lines: [L.sdivsFor(k0, '060250').map((x) => x.date), L.sdivsFor(kt.d, '060250').map((x) => x.date)] },
    };
    """)
    assert out["b"]["r"] == 2 and out["b"]["sd"] == ["2018-12-27", "2020-12-29", "2024-12-27"]
    assert out["b"]["m"] == {"held": 33, "won": 12750, "avg": 386.4, "gains": [10750]}   # 17,000 x (1 - 10/40); 10 x 1,500 - 4,250
    assert out["c"] == {"r": 2, "q": 100}                                                # round C refused 100 with askErrAfter
    assert out["d"]["r"] == 2 and out["d"]["m"] == {"held": 110, "won": 50000, "avg": 454.5, "gains": [32500]}
    assert out["d"]["on"] == 220                                                          # 110 old shares before the sale, x2 (round C: 244.44)
    assert out["k"]["r"] == 1.5 and out["k"]["on"] == 183 and out["k"]["now"] == 195     # 122 x 1.5 before the 2020 주식배당 (round C: 195)
    assert out["k"]["sd"] == ["2016-12-28", "2017-12-27", "2018-12-27", "2020-12-29"]
    assert out["k"]["lines"][0] == out["k"]["lines"][1] == ["2016-12-28", "2017-12-27", "2018-12-27", "2020-12-29"]   # round C: none


def test_a_stock_dividend_published_after_the_count_was_typed():
    """#244 round 3 (round C's S2, kept by the review's fix 2; Jack's Q9 of 12-23): a 주식배당 whose row is published after the count was
    typed (not in the entry's sd) adds no shares when its new shares were listed on or before the day typed (data.json's receipt "dl": the
    broker app's count held them), and adds them as usual when they were listed later (a count typed between the 배당락 day and the
    listing: the broker did not hold them yet; the round-2 review's case (a)). The store keeps only the rows the screens read on top, so
    its own check reads the records as the screens do. One with no listing day: the count may or may not hold it, so the holding is not
    confirmed again: left out with today's lines, and the question is asked again (the new count reads that row with the records)."""
    out = run(SD3_HELP + """
    // the 072990 shape (bwait 2019-03-22, seven small 주식배당), 1,000 shares, true x1.1: the broker's count after the seven
    const T7 = '072990', D7 = '2019-03-22';
    const seven = [['2019-12-27', 0.0084969], ['2020-12-29', 0.0100477], ['2021-12-29', 0.0109637], ['2022-12-28', 0.0144287], ['2023-12-27', 0.0167772],
      ['2024-12-27', 0.0107001], ['2025-12-29', 0.0063861]];
    let h7 = Math.floor(1000 * 1.1); for (const [, x] of seven) h7 += Math.floor(h7 * x + 1e-9);
    const late = (dl) => [...seven, ['2026-12-29', 0.01, dl]];
    const lateCase = (at, dl, n) => { const d = vDeck(T7, [['2016-06-01', 1000]], seven); const r = H.typedRatio(d, T7, D7, n, at);
      const x = { ...d, counts: [r.entry], [SD.VIEW_SDIVS]: SDV(T7, late(dl)) };
      return { r: r.r, sd: r.entry.sd.length, q: qOn(x, T7, '2027-05-01'), unsure: H.countsState(x).map((s) => s.unsure) }; };
    // S2's case: 094170, 17 shares, 22 typed before any 주식배당 row was published; the rows come later with their listing days, or none
    const T4 = '094170';
    const rows = [['2017-12-27', 0.1, '2018-02-01'], ['2018-12-27', 0.1, '2019-02-01'], ['2020-12-29', 0.1, '2021-02-01'], ['2024-12-27', 0.1, '2025-02-01']];
    const e4 = H.typedRatio(vDeck(T4, [['2016-06-01', 17]], []), T4, '2018-06-12', 22, TODAY).entry;
    const s2 = (rs) => { const x = { ...vDeck(T4, [['2016-06-01', 17]], rs), counts: [e4] }; return { q: H.heldQty(x).get(T4), unsure: H.countsState(x).map((s) => s.unsure),
      lines: L.sdivsFor(x, T4).map((v) => v.date), store: L.withStoredSdivsChecked(storeOf([x]), TODAY).added.map((v) => v.date) }; };
    // the question and the lines (가나전자 099990, its 2026-03-02 change waits for DART): 10 shares, 50 typed in July, a 10% 주식배당 of 06-30
    set(undefined);
    const ctx = ctxOf();
    const ga0 = deckOf([buy('099990', 10, 50000, '2026-01-05')]);
    const eGa = H.typedRatio(ga0, '099990', '2026-03-02', 50, '2026-07-15').entry;
    const ga = (dl) => { const x = { ...ga0, counts: [eGa], [SD.VIEW_SDIVS]: SDV('099990', [['2026-06-30', 0.1, dl]]) };
      // what the store keeps, and the count its own check reads back from it (stored records only, no data.json rows)
      const kept = L.withStoredSdivsChecked(storeOf([x]), TODAY).data.decks[0];
      const back = St.checkStore(JSON.parse(JSON.stringify(storeOf([kept]))), TODAY).data.decks[0];
      return { q: H.heldQty(x).get('099990'), days: S.spHeldDays(x, '099990', GA, null), view: Q.countView(x, '099990', ctx, [x]),
        why: S.spWhy(x, '099990', GA, null), out: [...T.spOut(x, ctx)].includes('099990'),
        stored: (kept.sdivs || []).map((v) => v.date), storeQ: H.heldQty(back).get('099990'),
        again: (() => { const r = Q.countSave(storeOf([x]), x.id, '099990', '2026-03-02', '55', TODAY, 9); if (!r.next) return r;
          const y = { ...r.next.decks[0], [SD.VIEW_SDIVS]: x[SD.VIEW_SDIVS] };
          return { sd: r.entry.sd, q: H.heldQty(y).get('099990'), view: Q.countView(y, '099990', ctx, [y]) }; })() }; };
    // the listing day comes from the receipt (dataSdivs → sdivList), a stored row takes its data.json twin's; never stored
    const rc = { pxDate: PX, stocks: STOCKS, splits: [['099990', '2026-06-30', 1.1]], splitsKr: { v: 2, nofile: [], hold: HOLD, out: [],
      rows: [['099990', '2026-06-30', 1.1, 'sdiv', '20260610000001', 'doc', { dl: '2026-08-01', x: 0.1 }]] } };
    const fromData = L.dataSdivs(rc).sdivs;
    const stored = { ...ga0, sdivs: [{ t: '099990', date: '2026-06-30', x: 0.1 }], [SD.VIEW_SDIVS]: fromData };
    out = {
      a: lateCase('2027-01-15', '2027-04-10', h7), a2: lateCase('2027-04-20', '2027-04-10', h7 + Math.floor(h7 * 0.01 + 1e-9)), a3: lateCase('2027-01-15', null, h7),
      h: h7, s2: [s2(rows), s2(rows.map(([a, b]) => [a, b])), (() => { const x = { ...vDeck(T4, [['2016-06-01', 17]], [...rows, ['2026-12-29', 0.1, '2027-02-01']]), counts: [e4] };
        return qOn(x, T4, '2027-03-01'); })()],
      ga: { listed: ga('2026-07-10'), later: ga(null), after: ga('2026-07-20'), before: S.spWhy(ga0, '099990', GA, null) },
      dl: { fromData, list: SD.sdivList(stored), back: St.deckProblem(stored, TODAY) },
    };
    set(undefined);
    """)
    h = out["h"]
    # (a) typed 2027-01-15 between the 배당락 day (2026-12-29) and the listing (2027-04-10): the late row adds its shares (round C: never)
    assert out["a"] == {"r": 1.1, "sd": 7, "q": h + h // 100, "unsure": [False]}
    # listed before the count was typed, its row published after: the broker's count held them, nothing added
    assert out["a2"]["q"] == h + h // 100 and out["a2"]["unsure"] == [False]
    # no listing day: not added, and the entry is marked unsure (the holding is not confirmed: below)
    assert out["a3"]["q"] == h and out["a3"]["unsure"] == [True]
    # S2: the rows arrive with listing days before the day typed: 22 stays (pre-round-C: 28); none of them is stored, and no 기록 line
    assert out["s2"][0] == {"q": 22, "unsure": [False], "lines": [], "store": []}
    assert out["s2"][1]["q"] == 22 and out["s2"][1]["unsure"] == [True] and out["s2"][1]["store"] == []
    assert out["s2"][2] == 24                                                    # a 주식배당 after the day typed adds floor(22 x 0.1)
    g = out["ga"]
    assert g["listed"]["q"] == 50 and g["listed"]["days"] == [] and g["listed"]["view"] == {"kind": "entered", "day": "2026-03-02", "n": 50}
    assert g["listed"]["out"] is False and g["listed"]["stored"] == [] and g["listed"]["storeQ"] == 50
    # no listing day: the holding is left out again with today's line and asked again; the new count reads the row with the records
    assert g["later"]["q"] == 50 and g["later"]["days"] == ["2026-03-02"] and g["later"]["view"] == {"kind": "ask", "day": "2026-03-02"}
    assert g["later"]["why"] == g["before"] == {"k": "check", "day": "2026-03-02"} and g["later"]["out"] is True   # co.spHeld, as before typing
    assert g["later"]["stored"] == [] and g["later"]["storeQ"] == 50
    assert g["later"]["again"]["sd"] == ["2026-06-30"] and g["later"]["again"]["q"] == 55
    assert g["later"]["again"]["view"] == {"kind": "entered", "day": "2026-03-02", "n": 55}
    # listed after the day typed (07-15): its 5 new shares are added; the holding stays in
    assert g["after"]["q"] == 55 and g["after"]["days"] == [] and g["after"]["view"] == {"kind": "entered", "day": "2026-03-02", "n": 50}
    assert g["after"]["stored"] == ["2026-06-30"] and g["after"]["storeQ"] == 55     # stored, so the store's check counts its shares too
    assert out["dl"]["fromData"] == [{"t": "099990", "date": "2026-06-30", "x": 0.1, "dl": "2026-08-01"}]
    assert out["dl"]["list"] == [{"t": "099990", "date": "2026-06-30", "x": 0.1, "dl": "2026-08-01", "stored": True}]
    assert out["dl"]["back"] is None                                             # the stored row has no dl: the store reads it


# ---------------- the screen ----------------

def test_card_and_lines_render_the_approved_words():
    out = run("""
    const cv = { kind: 'ask', day: '2026-03-02' };
    const card = text(renderToStaticMarkup(h(QV.CountAsk, { cv, t: '099990', onSave: () => null, onLater: () => {} })));
    const old = text(renderToStaticMarkup(h(QV.CountAsk, { cv: { kind: 'ask', day: '2025-03-06' }, t: '099990', onSave: () => null, onLater: () => {} })));
    const ch = renderToStaticMarkup(h(QV.CountAsk, { cv: { kind: 'differ', day: '2026-03-02', n: 1250, dartN: 1000 }, t: '099990', onSave: () => null, onLater: () => {} }));
    const after = text(renderToStaticMarkup(h(QV.CountNote, { cv: { kind: 'entered', day: '2026-03-02', n: 1250 }, t: '099990' })));
    const both = text(renderToStaticMarkup(h(QV.CountNote, { cv: { kind: 'differ', day: '2026-03-02', n: 1250, dartN: 1000 }, t: '099990' })));
    const hidden = text(renderToStaticMarkup(h(QV.CountNote, { cv: { kind: 'differ', day: '2026-03-02', n: 1250, dartN: 1000 }, t: '099990', hideDiffer: true })));
    const btn = text(renderToStaticMarkup(h(QV.CountButton, { onClick: () => {} })));
    out = { card, old, ch: text(ch), value: /value="1250"/.test(ch), after, both, hidden, btn, share: C.share };
    """)
    s = out["share"]
    for k, v in SPEC.items():
        assert s[k] == v, k
    body = SPEC["askBody"].replace("{date}", "3월 2일")
    assert SPEC["askTitle"] in out["card"] and body in out["card"] and SPEC["askLabel"] in out["card"]
    assert SPEC["askSave"] in out["card"] and SPEC["askLater"] in out["card"]
    assert SPEC["askBody"].replace("{date}", "2025년 3월 6일") in out["old"]
    differ = SPEC["differ"].replace("{n}", "1,000").replace("{m}", "1,250")
    assert differ in out["ch"] and "바뀐 비율을 아직" not in out["ch"] and out["value"]
    after = SPEC["after"].replace("{n}", "1,250")
    assert out["after"] == after and out["both"] == after + differ and out["hidden"] == after
    assert out["btn"] == SPEC["askReopen"]


def test_no_iso_date_literal_in_the_new_code():
    for f in ("src/v2/held.js", "src/v2/sharecount.js", "src/v2/sharecount.jsx"):
        code = open(os.path.join(ROOT, f), encoding="utf-8").read()
        code = "\n".join(line.split("//", 1)[0] for line in code.splitlines())
        assert not re.search(r"""["'`]\d{4}-\d{2}-\d{2}""", code), f
