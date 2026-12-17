# -*- coding: utf-8 -*-
"""공시로 확인하지 못한 분할 '모두' 전에 산 보유 종목 (#213 후속) — Node 로 직접 돌려봐요.

#213 은 종목의 spNo 표시 (새 주식 수의 첫날) 로 보유 종목을 골랐어요. 그런데 파이프라인 (fetch_data.py mark_split_nofile) 은 사건이 그 종목의
가격 시계열 안에 있을 때만, 그것도 가장 늦은 날 하나로 spNo 를 달아요 (시계열의 첫 봉보다 앞이면 아무것도 달지 않아요). 그런 사건은 모두
data.json splitsKr.nofile [코드, 날짜, 배율, 까닭(, 기준가의 날)] 에 있어요. 표시가 없는 옛 사건 전에 산 기록도 splits 줄이 없어서 옛 주식 수로
세어져요 (#213 과 같은 틀린 숫자, 줄도 없이). 이제 (src/v2/spheld.js):
- 보유 종목은 표시의 날과 nofile 의 모든 날 하나하나에 견줘요 (어느 날이든 그날을 넘겨 가졌으면 #213 과 똑같이: 비우고 · 합계에서 빼고 · 두 줄)
- nofile 줄의 날은 mark_split_nofile 이 표시에 주는 날 (기준가의 날이 더 늦으면 그날, 아니면 날짜)
- 목록은 화면의 데이터 한 번 읽을 때마다 (load.js resolveLoad · keepGlobals, fix.js setEpsBasis 처럼)
- 목록이 없거나 모양이 틀리면: 표시(spNo)로만 견주고 console 에 말해요 (어느 종목인지 모르니 비울 수 없어요) · 코드는 읽히는데 날을 읽을 수
  없는 줄은 그 종목의 보유를 모두 빼요 (#213 의 '날짜를 읽을 수 없는 표시' 와 같아요)
새 문구는 없어요 (#213 의 두 줄 co.spNo · missing.spNo 그대로). 회사 · 숫자는 시험용으로 지어냈어요. 마지막 시험만 저장소의 data.json 을 읽어요
(종목 이름 없이 목록의 줄마다).
"""
import json
import os
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None or not os.path.exists(os.path.join(ROOT, "node_modules", ".bin", "esbuild")), reason="node · esbuild 가 없어요")
MODS = {"S": "src/v2/spheld.js", "R": "src/v2/rules.js", "T": "src/v2/track.js", "P": "src/v2/pf.js", "H": "src/v2/home.js", "L": "src/v2/lots.js",
        "W": "src/v2/weekly.js", "WV": "src/v2/weekly.jsx", "TR": "src/v2/tracking.jsx", "E": "src/v2/engine.js", "CP": "src/copy/v2.js",
        "LD": "src/v2/load.js"}
HELD = "주식 수가 크게 바뀌었는데 공시로 확인하지 못해서 이 숫자는 비워 두었어요."
LEFT = "주식 수가 크게 바뀌었는데 공시로 확인하지 못한 종목 {n}개({names})는 빼고 계산했어요."
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-spold-")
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
        shutil.rmtree(_B.pop("p"), ignore_errors=True)   # pop: a later borrower (tests/test_kr_split_nofile_keep.py) re-bundles


# 시험 종목 (가격 날짜 2026-10-30):
#   가나전자 099990 · 표시 없음 · nofile 2019-05-07 (시계열보다 앞이라 표시가 없는 옛 사건)
#   다라화학 099980 · 아무 사건 없음
#   사아바이오 099960 · spNo 2026-10-20 (nofile 에도 그날) + 더 옛 nofile 2018-05-04 (둘 다)
#   자차기계 099950 · 표시 없음 · nofile 두 개 2017-01-11 · 2021-01-15
#   타파소재 099940 · 표시 없음 · 두 날로 짝지은 사건 nofile 2025-07-22 (기준가의 날 2025-07-25)
#   USX (미국) · nofile 에 코드가 있어도 한국 종목이 아니라 해당 없음
HELP = r"""
const { S, R, T, P, H, L, W, WV, TR, E, CP, LD } = B; const C = CP.C;
const warns = []; console.warn = (m) => warns.push(String(m)); console.info = () => {}; console.log = () => {};
globalThis.localStorage = { getItem: () => null, setItem: () => {}, removeItem: () => {}, get length() { return 0; }, key: () => null };
const PX = '2026-10-30', PUB = '2026-10-31T06:45:00+09:00', NOW = Date.parse('2026-10-31T09:00:00+09:00');
const kr = (t, nk, price, more = {}) => ({ t, nk, cls: 'kr', ccy: 'KRW', price, ind: 'semi', d1: 1.0, ...more });
const GA = kr('099990', '가나전자', 5000, { ind: 'elec_parts' });
const DA = kr('099980', '다라화학', 100000, { ind: 'chem' });
const SA = kr('099960', '사아바이오', 8000, { spNo: '2026-10-20', spNoF: ['r1y'], ind: 'bio' });
const JA = kr('099950', '자차기계', 3000, { ind: 'mach' });
const TA = kr('099940', '타파소재', 4000, { ind: 'mat' });
const USX = { t: 'USX', nk: 'USX Inc.', cls: 'us', ccy: 'USD', price: 100, ind: 'elec', d1: 1.0 };
const STOCKS = [GA, DA, SA, JA, TA, USX];
const NOFILE = [['099940', '2025-07-22', 0.2, 'cr', '2025-07-25'], ['099990', '2019-05-07', 5.0, 'gone'], ['099960', '2026-10-20', 2.0, 'nodoc'],
  ['099960', '2018-05-04', 5.0, 'gone'], ['099950', '2021-01-15', 0.3333333333333333, 'cr'], ['099950', '2017-01-11', 0.2, 'unread'], ['USX', '2019-01-02', 4.0, 'nodoc']];
// splitsKr null: a file without it (an old file, or a day the split step could not even carry the last record)
const dataOf = (splitsKr = { v: 2, nofile: NOFILE }, stocks = STOCKS) => ({ pxDate: PX, usPxDate: PX, publishedAt: PUB, fx: 1300, stocks,
  ...(splitsKr === null ? {} : { splitsKr }) });
// the app's own path: resolveLoad reads data.json (src/v2/load.js) and sets the list for every screen (spheld.setNofile)
const loadOf = (data, preview = false) => LD.resolveLoad({ data: { ok: true, data }, corp: { ok: true, data: { pxDate: PX, publishedAt: PUB, companies: [] } },
  macro: { ok: false, error: 'test' } }, NOW, { preview });
const ctxOf = (stocks = STOCKS, corps = []) => ({ state: { ok: true }, byT: new Map(stocks.map((s) => [s.t, s])),
  coByT: new Map(corps.map((c) => [c.t, c])), fx: 1300, pxDate: PX });
const buy = (t, qty, price, date, more = {}) => ({ t, date, qty, price, ccy: t === 'USX' ? 'USD' : 'KRW', ...(t === 'USX' ? { fx: 1300 } : {}), ...more });
const sell = (t, qty, price, date) => ({ t, date, qty, price, ccy: 'KRW' });
const recs = (purchases, sales = [], more = {}) => ({ createdAt: '2026-09-01', purchases, sales, ...more });
const held = (s, purchases, sales = [], co = null) => S.spHeld(recs(purchases, sales), s.t, s, co);
const built = (rows, purchases, sales = [], more = {}) => ({ id: 'b1', name: '만든 포트폴리오', createdAt: '2026-09-01', settings: { points: {}, strict: 'normal' },
  holdings: rows.map((s) => ({ t: s.t, nk: s.nk, cls: s.cls, kind: 'core', target: 1 / rows.length, plannedQty: 1,
    rules: E.ruleBook(s, null, {}, 1 / rows.length) })), purchases, sales, ...more });
const imported = (rows, createdAt = '2026-09-01', more = {}) => ({ id: 'i1', name: '넣은 포트폴리오', kind: 'imported', createdAt, settings: { points: {}, strict: 'normal' },
  holdings: rows.map((r) => ({ t: r.t, nk: r.nk, cls: 'kr' })), purchases: [], sales: [],
  imported: rows.map((r) => ({ t: r.t, nk: r.nk, ccy: 'KRW', qty: r.qty, ...(r.avg ? { avg: r.avg } : {}), ...(r.date ? { date: r.date } : {}) })), ...more });
"""


def run(body, **data):
    # the data goes through a file, not the command line (review N1: the repository's whole data.json can pass the argument limit)
    fd, dpath = tempfile.mkstemp(prefix="baepsae-spold-data-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False)
    decl = ("import { readFileSync as __rf } from 'fs';\n"
            f"const __D = JSON.parse(__rf({json.dumps(dpath)}, 'utf8'));\n"
            + "".join(f"const {k} = __D[{json.dumps(k)}];\n" for k in data))
    code = ("import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
            "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, ''));\n"
            + HELP + decl + "let out;\n" + body + "\nprocess.stdout.write(JSON.stringify(out));")
    try:
        r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=bundle_dir(), capture_output=True, text=True, timeout=180)
    finally:
        os.remove(dpath)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_a_holding_bought_before_an_old_event_without_a_mark_is_left_out_of_every_total_with_jacks_lines():
    """가나전자: spNo 가 없고 nofile 의 2019-05-07 사건만 있어요. 그 전에 산 기록은 #213 의 spNo 보유와 똑같이 (rules.js de.spl · 비중은 기다림 ·
    deckMoney · 홈 · 오늘 · 가진 종목 넣기 · 내 수익 · 이번 주 · 판 기록의 산 가격보다), 그날 뒤에만 산 기록은 예전처럼 세요. main 은 표시만 봐서
    앞의 것도 옛 주식 수로 세었어요 (줄도 없이)."""
    got = run("""
      const ld = loadOf(dataOf());
      const ctx = ctxOf();
      const one = (deck) => { const de = R.evaluateDeck(deck, ctx); const m = T.deckMoney(deck, de, ctx); const hm = H.homeMoney(deck, de, ctx);
        const r = L.returnsOf(deck, { pxOf: (t) => (ctx.byT.get(t) || {}).price || null, fx: 1300, absent: new Set(), spl: (set) => S.spSet(set, ctx) });
        return { spl: de.spl ?? null, paused: !!de.weights.paused, flags: de.holdings.map((x) => [x.t, !!x.spl, x.value ?? null]),
          m: { ok: m.ok, value: m.value ?? null, cost: m.cost ?? null, spl: m.spl ?? null }, home: { value: hm.value ?? null, spl: hm.spl ?? null },
          day: T.deckDayMove(de, deck, PX), rows: H.holdingRows(deck, de, ctx).rows.map((r) => [r.t, !!r.spl, r.w]),
          ret: { spl: r.spl ?? null, n: r.n, held: r.held }, without: (T.withoutAbsent(deck, de).purchases || []).map((p) => p.t),
          line: m.spl ? text(renderToStaticMarkup(h(TR.SpNote, { spl: m.spl, deckId: deck.id }))) : null }; };
      const imp = (createdAt) => { const d = imported([{ t: DA.t, nk: DA.nk, qty: 1, avg: 90000 }, { t: GA.t, nk: GA.nk, qty: 10, avg: 6000 }], createdAt);
        const v = P.pfRows(d, ctx); return { rows: v.rows.map((r) => [r.t, !!r.spl, r.value]), ok: v.ok, spl: v.spl ?? null }; };
      out = {
        status: ld.status,
        before: one(built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 6000, '2019-05-06')])),
        after: one(built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 4800, '2019-05-07')])),
        impOld: imp('2019-01-02'), impNew: imp('2026-09-01'),
        plain: held(DA, [buy(DA.t, 1, 90000, '2015-01-02')]), us: held(USX, [buy('USX', 1, 90, '2015-01-02')]),
      };""")
    assert got["status"] == "ok"
    b = got["before"]
    assert b["spl"] == ["099990"] and b["paused"] is True                                          # 비중은 빠진 종목 때처럼 기다려요
    assert b["flags"] == [["099980", False, 100000], ["099990", True, None]], b["flags"]           # 그 종목의 평가금액은 비워요
    assert b["m"] == {"ok": True, "value": 100000, "cost": 90000, "spl": [{"t": "099990", "nk": "가나전자", "cls": "kr", "cost": 60000}]}, b["m"]
    assert b["home"] == {"value": 100000, "spl": b["m"]["spl"]} and abs(b["day"]["pct"] - 1.0) < 1e-9
    assert sorted(b["rows"]) == [["099980", False, None], ["099990", True, None]] and b["without"] == ["099980"]
    assert b["ret"] == {"spl": ["099990"], "n": 1, "held": 10000}
    assert b["line"] == LEFT.replace("{n}", "1").replace("{names}", "가나전자 6만원")                # #213 의 줄 그대로
    a = got["after"]                                                                               # 그날 산 것은 이미 새 주식 수
    assert a["spl"] is None and a["paused"] is False and a["m"]["spl"] is None and a["m"]["value"] == 100000 + 10 * 5000
    assert a["ret"]["spl"] is None and a["ret"]["n"] == 2 and a["line"] is None
    assert got["impOld"] == {"rows": [["099980", False, 100000], ["099990", True, None]], "ok": False, "spl": ["099990"]}
    assert got["impNew"] == {"rows": [["099980", False, 100000], ["099990", False, 50000]], "ok": True, "spl": None}   # 날짜 없는 줄은 만든 날
    assert got["plain"] is False and got["us"] is False


def test_the_sale_result_card_reads_every_day():
    """팔았어요의 결과 카드 (records.jsx: spheld.spSaleOver): 기록이 그날을 넘겨 가졌고 판 날이 그날이나 그 뒤면 산 가격보다는 "–" 와 #213 의 줄.
    표시가 없는 옛 사건도, 표시와 옛 사건이 둘 다 있는 종목의 옛 사건도."""
    got = run("""
      loadOf(dataOf());
      const f = (s, p, date) => S.spSaleOver(recs(p), s.t, s, null, date);
      out = { after: f(GA, [buy(GA.t, 10, 6000, '2019-05-06')], '2026-10-25'), onTheDay: f(GA, [buy(GA.t, 10, 6000, '2019-05-06')], '2019-05-07'),
        before: f(GA, [buy(GA.t, 10, 6000, '2019-05-02')], '2019-05-03'), notHeld: f(GA, [buy(GA.t, 10, 6000, '2020-01-02')], '2026-10-25'),
        // 사아바이오: 2018 사건을 넘겨 가진 기록의 2020 판매 (표시 2026-10-20 전): 옛 사건 뒤라 "–" · 2020 에 산 기록의 2021 판매: 표시 전이라 예전처럼
        saOld: f(SA, [buy(SA.t, 10, 8000, '2017-06-01')], '2020-06-01'), saMarkBefore: f(SA, [buy(SA.t, 10, 8000, '2020-06-01')], '2021-06-01'),
        saMarkAfter: f(SA, [buy(SA.t, 10, 8000, '2020-06-01')], '2026-10-21'), noDate: f(GA, [buy(GA.t, 10, 6000, '2019-05-06')], null) };""")
    assert got == {"after": True, "onTheDay": True, "before": False, "notHeld": False, "saOld": True, "saMarkBefore": False, "saMarkAfter": True,
                   "noDate": True}, got
    rec = open(os.path.join(ROOT, "src", "v2", "records.jsx"), encoding="utf-8").read()
    assert "const spSale = !!prev && !!s && spSaleOver(deck, t, s, load.coByT ? load.coByT.get(t) || null : null, check.rec.date);" in rec
    assert "sp={spSale}" in rec and "spNoDate" not in rec


def test_several_events_count_one_day_at_a_time():
    """자차기계: 2017-01-11 · 2021-01-15 두 사건. 어느 날이든 그날을 넘겨 가졌으면 빼요. 가장 늦은 날 하나로만 보면 (spNo 가 그래요) 두 사건 사이에
    다 판 기록을 놓치고, 가장 이른 날 하나로만 보면 두 사건 사이에 산 기록을 놓쳐요."""
    got = run("""
      loadOf(dataOf());
      const f = (p, s = []) => held(JA, p, s);
      out = {
        overOldOnly: f([buy(JA.t, 10, 3000, '2016-06-01')], [sell(JA.t, 10, 3000, '2019-03-05')]),
        between: f([buy(JA.t, 10, 3000, '2018-06-01')]),
        both: f([buy(JA.t, 10, 3000, '2016-06-01')]),
        afterAll: f([buy(JA.t, 10, 3000, '2021-01-15')]),
        soldBeforeAll: f([buy(JA.t, 10, 3000, '2016-06-01')], [sell(JA.t, 10, 3000, '2016-12-01')]),
      };""")
    assert got == {"overOldOnly": True, "between": True, "both": True, "afterAll": False, "soldBeforeAll": False}, got


def test_the_days_a_stock_is_checked_against():
    """spheld.spDays: 표시의 날과 목록의 날 (같은 날은 한 번) · 기준가의 날이 더 늦은 두 날 사건은 그날 · 한국 종목만. spHeldDays: 그중 기록이 넘겨 가진 날."""
    got = run("""
      loadOf(dataOf());
      out = { ja: S.spDays(JA.t, JA, null).sort(), sa: S.spDays(SA.t, SA, null).sort(), ta: S.spDays(TA.t, TA, null), da: S.spDays(DA.t, DA, null),
        us: S.spDays('USX', USX, null), none: S.spDays(GA.t, null, null),
        corp: S.spDays(DA.t, DA, { t: DA.t, spNo: '2026-10-05' }),
        heldJa: S.spHeldDays(recs([buy(JA.t, 10, 3000, '2018-06-01')]), JA.t, JA, null),
        heldSa: S.spHeldDays(recs([buy(SA.t, 10, 3000, '2016-06-01')]), SA.t, SA, null).sort() };""")
    assert got == {"ja": ["2017-01-11", "2021-01-15"], "sa": ["2018-05-04", "2026-10-20"], "ta": ["2025-07-25"], "da": [], "us": [], "none": [],
                   "corp": ["2026-10-05"], "heldJa": ["2021-01-15"], "heldSa": ["2018-05-04", "2026-10-20"]}, got


def test_a_stock_with_its_mark_and_an_older_event_counts_both():
    """사아바이오: spNo 2026-10-20 (#213) 과 그보다 옛 nofile 2018-05-04. 옛 사건을 넘겨 가지고 표시 전에 다 판 기록도 빠져요 (main: 셈).
    표시 뒤에만 산 기록은 그대로 · 두 사건 사이에 사서 표시를 넘겨 가진 기록은 #213 그대로 빠져요. 판 기록이 그날 뒤면 남은 원금은 몰라요 (이름만)."""
    got = run("""
      loadOf(dataOf());
      const ctx = ctxOf();
      const f = (p, s = []) => held(SA, p, s);
      const cost = (purchases, sales) => { const d = built([DA, SA], [buy(DA.t, 1, 90000, '2026-10-01'), ...purchases], sales);
        const m = T.deckMoney(d, R.evaluateDeck(d, ctx), ctx); return m.spl ? m.spl[0].cost : 'none'; };
      out = {
        oldOnly: f([buy(SA.t, 10, 8000, '2017-06-01')], [sell(SA.t, 10, 8000, '2020-06-01')]),
        markOnly: f([buy(SA.t, 10, 8000, '2020-06-01')]),
        afterMark: f([buy(SA.t, 10, 8000, '2026-10-20')]),
        // 옛 사건만 넘겨 가진 기록: 2018 뒤의 판매가 있으면 남은 원금을 몰라요 (이름만) · 표시를 넘겨 가진 기록의 2018 뒤 · 표시 전 판매는 #213 처럼 남은 원금
        costOld: cost([buy(SA.t, 10, 8000, '2017-06-01')], [sell(SA.t, 4, 8000, '2020-06-01')]),
        costMark: cost([buy(SA.t, 10, 8000, '2020-06-01')], [sell(SA.t, 4, 8000, '2021-06-01')]),
        costMarkLate: cost([buy(SA.t, 10, 8000, '2020-06-01')], [sell(SA.t, 4, 8000, '2026-10-21')]),
      };""")
    assert got["oldOnly"] is True and got["markOnly"] is True and got["afterMark"] is False
    assert got["costOld"] is None and got["costMark"] == 48000 and got["costMarkLate"] is None, got


def test_a_two_day_event_uses_the_price_day_as_the_mark_does():
    """타파소재: 두 날로 짝지은 사건 (주식 수의 날 2025-07-22 · 기준가의 날 2025-07-25). mark_split_nofile 이 spNo 에 주는 날 (늦은 날) 로 봐요."""
    got = run("""
      loadOf(dataOf());
      out = { between: held(TA, [buy(TA.t, 10, 4000, '2025-07-23')]),
        onPriceDay: held(TA, [buy(TA.t, 10, 4000, '2025-07-25')]), before: held(TA, [buy(TA.t, 10, 4000, '2025-07-21')]) };""")
    assert got == {"between": True, "onPriceDay": False, "before": True}, got


def test_a_missing_or_malformed_list_never_crashes_and_says_so():
    """목록이 없거나 (옛 파일 · splitsKr 없음 · nofile 칸 없음) 목록이 아니면: 표시(spNo)로만 견주고 (#213 그대로) console 에 말해요. 어느 종목인지
    모르니 비울 수 없어요 (모든 한국 보유를 빼면 그런 사건이 없던 종목에 Jack 의 줄이 붙어요). 코드가 없는 줄은 건너뛰고 수를 말해요. 코드는 읽히는데
    날을 읽을 수 없는 줄은 #213 의 '날짜를 읽을 수 없는 표시' 처럼 그 종목의 보유를 모두 빼요 (오늘 산 것도) · console 에 그 코드. 예시 페이지는 말하지 않아요."""
    got = run("""
      const old = buy(GA.t, 10, 6000, '2015-01-02'), oldSa = buy(SA.t, 10, 8000, '2020-06-01'), oldJa = buy(JA.t, 1, 3000, '2015-01-02');
      const look = (data, preview = false) => { warns.length = 0; const st = loadOf(data, preview).status;
        return { st, ga: held(GA, [old]), sa: held(SA, [oldSa]), ja: held(JA, [oldJa]), w: warns.filter((w) => w.includes('splitsKr')).slice() }; };
      const MA = kr('099970', '마바테크', 20000);
      const unread = (() => { warns.length = 0; loadOf(dataOf({ nofile: [['099970', '어느 날', 2, 'nodoc'], [null, '2019-01-02', 2, 'gone'], 'junk', ['', '2019-01-02', 2, 'gone'],
        ['099990', '2019-05-07', 5.0, 'gone']] }, [...STOCKS, MA]));
        return { today: held(MA, [buy(MA.t, 1, 20000, '2026-10-30')]), ga: held(GA, [old]),
          w: warns.filter((w) => w.includes('splitsKr')).slice(), wHeld: warns.filter((w) => w.includes('099970: a split without a filing') && w.includes('cannot be read')).length }; })();
      out = { ok: look(dataOf()), none: look(dataOf(null)), noList: look(dataOf({ v: 2 })), notList: look(dataOf({ nofile: 'x' })),
        preview: look(dataOf(null), true), unread };""")
    ok = got["ok"]
    assert ok == {"st": "ok", "ga": True, "sa": True, "ja": True, "w": []}, ok
    for k, why in (("none", "has no splitsKr"), ("noList", "has no splitsKr.nofile"), ("notList", "not a list")):
        x = got[k]
        assert x["st"] == "ok" and x["ga"] is False and x["ja"] is False and x["sa"] is True, (k, x)   # 표시가 있는 종목은 #213 그대로
        assert len(x["w"]) == 1 and why in x["w"][0] and "spNo" in x["w"][0], (k, x)
    assert got["preview"]["w"] == [] and got["preview"]["ga"] is False
    u = got["unread"]
    assert u["today"] is True and u["ga"] is True and u["wHeld"] == 1, u
    assert any("3 entries with no stock code" in w for w in u["w"]) and any("cannot be read for 099970" in w for w in u["w"]), u["w"]


def test_odd_inputs_never_throw():
    """spheld.readNofile · setNofile: 어떤 모양이 와도 멈추지 않아요 (목록 없음으로 읽어요)."""
    got = run("""
      const old = buy(GA.t, 10, 6000, '2015-01-02');
      const odd = [null, undefined, 5, 'x', [], { splitsKr: [] }, { splitsKr: { nofile: null } }, { splitsKr: { nofile: {} } }, { splitsKr: 'x' }, { splitsKr: null }];
      out = { odd: odd.map((d) => { const r = S.readNofile(d); return [r.why, r.by.size, r.bad]; }),
        oddSet: odd.map((d) => { S.setNofile(d); return held(GA, [old]); }),
        days: (() => { S.setNofile({ splitsKr: { nofile: [['099970', '어느 날', 2, 'nodoc']] } }); return S.spDays('099970', kr('099970', '마바테크', 1), null); })() };""")
    assert got["odd"] == [["none", 0, 0], ["none", 0, 0], ["none", 0, 0], ["none", 0, 0], ["none", 0, 0], ["none", 0, 0], ["notList", 0, 0], ["notList", 0, 0],
                          ["none", 0, 0], ["none", 0, 0]], got["odd"]
    assert got["oddSet"] == [False] * 10 and got["days"] == [""]


def test_each_load_reads_its_own_list_and_a_later_one_replaces_it():
    """목록은 화면의 데이터 것 (load.js: resolveLoad 가 정하고, 다시 받은 데이터가 화면에 들어올 때 adoptLoad, 들어오지 않으면 화면의 것 그대로).
    줄이 빠진 발행본이 들어오면 그 보유는 다시 세어요 (앱은 사라진 줄을 기억하지 않아요: RUNBOOK 'Holdings')."""
    got = run("""
      const old = [buy(GA.t, 10, 6000, '2015-01-02')];
      const a = loadOf(dataOf());
      const s1 = held(GA, old);
      const b = loadOf(dataOf({ v: 2, nofile: NOFILE.filter((x) => x[0] !== GA.t) }));
      const s2 = held(GA, old);
      LD.adoptLoad(a); const s3 = held(GA, old);
      LD.adoptLoad(b); const s4 = held(GA, old);
      LD.adoptLoad({ status: 'fail' }); const s5 = held(GA, old);
      out = [s1, s2, s3, s4, s5];""")
    assert got == [True, False, True, False, False], got


def test_the_console_line_is_said_for_each_load_read_and_not_again_when_it_goes_on_screen():
    """목록 없는 파일의 console 줄은 그 파일을 읽을 때마다 (resolveLoad: 같은 파일을 두 번 읽으면 두 번, 'fields not live yet' 줄처럼
    · tests/test_load_limit.py 는 두 번 읽은 console 이 같기를 봐요). 화면의 데이터로 다시 정할 때 (adoptLoad · keepGlobals) 는 말하지 않아요."""
    got = run("""
      const said = () => warns.filter((w) => w.includes('has no splitsKr')).length;
      warns.length = 0;
      const a = loadOf(dataOf(null)); const one = said();
      const b = loadOf(dataOf(null)); const two = said();
      LD.adoptLoad(a); LD.adoptLoad(b); LD.adoptLoad({ status: 'fail' }); const after = said();
      const c = loadOf(dataOf()); const withList = said();
      out = { one, two, after, withList };""")
    assert got == {"one": 1, "two": 2, "after": 2, "withList": 2}, got


def test_the_week_and_the_portfolio_screens_name_it_with_213s_lines():
    """이번 주 정리: 그 종목은 #213 처럼 '이번 주 움직임을 확인하지 못한 종목' 줄로 빠져요 · 넣은 포트폴리오의 홈 줄."""
    got = run("""
      const T0 = '2026-11-20', PUB2 = '2026-11-21T06:45:00+09:00', NOW2 = Date.parse('2026-11-21T09:00:00+09:00');
      const g = kr('099990', '가나전자', 5000, { c1w: 5100 }), dd = kr('099980', '다라화학', 110000, { c1w: 100000, ind: 'chem' });
      const data = { pxDate: T0, usPxDate: T0, publishedAt: PUB2, wkFrom: '2026-11-13', usWkFrom: '2026-11-13', fx: 1450, stocks: [g, dd],
        splitsKr: { v: 2, nofile: [['099990', '2019-05-07', 5.0, 'gone']] } };
      LD.resolveLoad({ data: { ok: true, data }, corp: { ok: true, data: { pxDate: T0, publishedAt: PUB2, companies: [] } }, macro: { ok: false, error: 'test' } }, NOW2);
      const macro = { idxHist: { KOSPI: { asOf: T0, rows: [['2026-11-13', 4000], ['2026-11-20', 4080]] } }, fxHist: { asOf: T0, final: true, rows: [['2026-11-13', 1400], ['2026-11-20', 1450]] } };
      const load = { status: 'ok', data, macro, byT: new Map(data.stocks.map((s) => [s.t, s])), coByT: new Map(), fresh: { stale: false, days: 0 } };
      const m = (deck) => { const x = W.weeklyModel({ deck, load, ctx: { byT: load.byT, fx: 1450 }, now: NOW2 }); const t = WV.weeklyView(x).notes || [];
        return { left: x.money.left, n: x.money.n, notes: t.map((n) => n.text) }; };
      out = { crossed: m(imported([{ t: '099980', nk: '다라화학', qty: 1 }, { t: '099990', nk: '가나전자', qty: 10 }], '2019-01-02')),
        after: m(imported([{ t: '099980', nk: '다라화학', qty: 1 }, { t: '099990', nk: '가나전자', qty: 10 }], '2019-05-07')) };""")
    c = got["crossed"]
    assert c["left"] == [{"t": "099990", "nk": "가나전자", "why": "spl"}] and c["n"] == 1
    assert c["notes"] == ["이번 주 움직임을 확인하지 못한 종목 1개(가나전자)는 빼고 계산했어요."]
    assert got["after"]["left"] == [] and got["after"]["n"] == 2 and got["after"]["notes"] == []


def test_no_new_wording_and_the_old_app_never_reads_the_list():
    """새 문구 없음: 2.0 은 #213 의 두 줄만 (한 번씩). 예전 뱁새 (baepsae.html) 는 splitsKr 을 읽지 않아요 (그 두 줄도 없어요)."""
    for f in ("app.html", "app-preview.html"):
        with open(os.path.join(ROOT, f), encoding="utf-8") as fh:
            t = fh.read()
        assert t.count(HELD) == 1 and t.count(LEFT) == 1, f
        assert "splitsKr.nofile" in t, f                                              # 2.0 은 목록을 읽어요 (console 줄)
    with open(os.path.join(ROOT, "baepsae.html"), encoding="utf-8") as fh:
        old = fh.read()
    assert HELD not in old and LEFT not in old and "nofile" not in old


def _days_of(data, comps):
    """{code: [day]} the way spheld.js reads them (Python, so the check does not lean on the code it checks): every nofile entry's day (its price
    day when that is a later day), every splitsKr.hold entry's day (readHold: [code, date, src], any src; the hold list's days join nofile's,
    #219 follow-up · #229 · #232) and the stock's own spNo (data.json, else corp.json). "" for a day that cannot be read."""
    import re
    day = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    out = {}
    info = data.get("splitsKr") if isinstance(data.get("splitsKr"), dict) else {}
    for x in info.get("nofile") if isinstance(info.get("nofile"), list) else []:
        if not (isinstance(x, list) and x and isinstance(x[0], str) and x[0].strip()):
            continue
        d = x[1] if len(x) > 1 and isinstance(x[1], str) and day.match(x[1]) else None
        v = "" if d is None else (x[4] if len(x) > 4 and isinstance(x[4], str) and day.match(x[4]) and x[4] > d else d)
        out.setdefault(x[0], set()).add(v)
    for x in info.get("hold") if isinstance(info.get("hold"), list) else []:
        if not (isinstance(x, list) and x and isinstance(x[0], str) and x[0].strip()):
            continue
        out.setdefault(x[0], set()).add(x[1] if len(x) > 1 and isinstance(x[1], str) and day.match(x[1]) else "")
    cby = {c.get("t"): c for c in comps}
    for s in data.get("stocks", []):
        if not (isinstance(s, dict) and s.get("cls") == "kr"):
            continue
        row = s if isinstance(s.get("spNo"), str) and s["spNo"] else cby.get(s.get("t"))
        m = row.get("spNo") if isinstance(row, dict) else None
        if isinstance(m, str) and m:
            out.setdefault(s["t"], set()).add(m if day.match(m) else "")
    return {k: sorted(v) for k, v in out.items()}


def test_every_entry_of_the_repositorys_data_json():
    """저장소의 data.json (매일 발행본) 의 splitsKr.nofile · splitsKr.hold 줄마다 (종목 이름 없이 · hold 는 2026-12-15 발행본부터 270660 처럼
    nofile 날보다 늦은 날이 있어서, 앱처럼 그 날도 함께 읽어요): 그 종목이 오늘 데이터의 한국 종목이면, 그 종목의 날 (nofile · hold · 표시)
    하나하나마다 그 하루 전에 산 기록은 빠지고, 그날에 산 기록은 가장 늦은 날일 때만 세어요 (더 늦은 날을 넘겨 가졌으니 빠져요 · #260 검토 B1).
    날을 읽을 수 없는 줄이 있는 종목은 아주 이른 날과 표시의 날 (없으면 아주 늦은 날) 모두 빠져요. 목록이 없는 파일이면 검사할 줄이 없어요 (#213 그대로 · console). 2026-12-05 발행본 (가격 날짜 12-04): 15줄, 그중 13줄은 종목에 spNo 가
    없어요 (main 은 그 13개 종목의 옛 기록을 옛 주식 수로 세었어요)."""
    path = os.path.join(ROOT, "data.json")
    corp = os.path.join(ROOT, "corp.json")
    if not os.path.exists(path):
        pytest.skip("저장소에 data.json 이 없어요")
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    comps = []
    if os.path.exists(corp):
        with open(corp, encoding="utf-8") as fh:
            comps = [c for c in json.load(fh).get("companies", []) if isinstance(c, dict) and c.get("spNo")]
    info = data.get("splitsKr") if isinstance(data.get("splitsKr"), dict) else None
    days = _days_of(data, comps)
    nf_codes = set(_days_of({"splitsKr": info or {}, "stocks": []}, []))
    stocks = [s for s in data.get("stocks", []) if isinstance(s, dict) and s.get("cls") == "kr" and s.get("t") in days]
    import datetime as _dt
    cases = []
    for s in stocks:
        ds = days[s["t"]]
        if "" in ds:
            cases += [[s["t"], "2000-01-01", True], [s["t"], s.get("spNo") or "9999-12-31", True]]
            continue
        for i, d in enumerate(ds):             # #260 review B1: every day, not only the earliest and the latest
            try:
                early = (_dt.date.fromisoformat(d) - _dt.timedelta(days=1)).isoformat()
            except ValueError:                  # a day of the right shape but not a real date (review N1): any earlier day does
                early = "2000-01-01"
            cases.append([s["t"], early, True])                     # the day before every day: left out
            cases.append([s["t"], d, i < len(ds) - 1])              # on a day: left out unless it is the latest
    got = run("""
      LD.resolveLoad({ data: { ok: true, data: DATA }, corp: { ok: true, data: { pxDate: DATA.pxDate, publishedAt: DATA.publishedAt, companies: COMPS } },
        macro: { ok: false, error: 'test' } }, Date.parse(DATA.publishedAt));
      const by = new Map(DATA.stocks.map((s) => [s.t, s])), coBy = new Map(COMPS.map((c) => [c.t, c]));
      const r = (t, d) => S.spHeld({ createdAt: DATA.pxDate, purchases: [{ t, date: d, qty: 10, price: 1000, ccy: 'KRW' }], sales: [] }, t, by.get(t), coBy.get(t) || null);
      out = CASES.map(([t, a]) => [t, a, r(t, a)]);""",
              DATA={**{k: data[k] for k in ("pxDate", "publishedAt") if k in data}, "stocks": stocks, **({"splitsKr": info} if info is not None else {})},
              COMPS=[c for c in comps if c.get("t") in days], CASES=cases)
    want = [[c[0], c[1], c[2]] for c in cases]
    assert got == want, [(g, w) for g, w in zip(got, want) if g != w]
    # every entry whose stock is in today's data is checked (none is skipped for lack of a mark)
    assert {c[0] for c in cases} >= {t for t in nf_codes if any(s.get("t") == t and s.get("cls") == "kr" for s in data.get("stocks", []))}
