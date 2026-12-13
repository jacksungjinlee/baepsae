# -*- coding: utf-8 -*-
"""보유 종목 빼기 목록 (data.json splitsKr.hold) 을 2.0 이 nofile 과 똑같이 읽는지 — Node 로 직접 돌려봐요.

#213 · #219 는 공시로 확인하지 못한 분할 (종목의 spNo 표시 · splitsKr.nofile) 전에 산 보유 종목을 모든 합계에서 빼고 Jack 의 두 줄 (co.spNo ·
missing.spNo) 을 보여요. 그 밖의 확인하지 못한 주식 수 사건 (DART 확인을 기다리는 분할 · 병합 후보, 무상증자 후보 · 보류, 주식 수의 비가 깨끗하지
않은 사건, 상장을 기다리는 권리락, 사람이 확인한 인적분할 …) 은 목록이 없어서, 그 전에 산 보유 종목이 옛 주식 수로 줄도 없이 세어졌어요. 이제 파이프라인이
그 사건을 모두 splitsKr.hold [코드, 날짜, 출처] 에 싣고, 2.0 (src/v2/spheld.js readHold · setNofile) 은 그 날을 nofile 의 날과 똑같이 봐요:
- 그날을 넘겨 가진 보유 종목은 빼요 (같은 줄 · 같은 빼기 버튼 · 같은 이번 주 줄) · 그날이나 그 뒤에만 산 것은 그대로
- 날짜 없이 넣은 포트폴리오의 줄은 만든 날로 (nofile 과 같아요)
- 목록이 없는 파일 (이 PR 전) 은 조용히 예전처럼 · 목록이 아니면 console 에 · 날을 읽을 수 없는 줄은 그 종목의 보유를 모두 빼요
- 종목 자체의 숫자는 건드리지 않아요 (표시 spNo 는 nofile 에서만 · 파이프라인)
새 문구는 없어요 (#213 의 두 줄 그대로). 시험 종목은 tests/test_kr_split_old_holdings.py 의 지어낸 종목 그대로 · 감사 예 (2026-12-08) 는 코드와 날짜만 진짜예요
(이름 · 가격은 지어냈어요).
"""
import json
import os
import shutil
import subprocess
import tempfile

import pytest

import test_kr_split_old_holdings as O

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None or not os.path.exists(os.path.join(ROOT, "node_modules", ".bin", "esbuild")), reason="node · esbuild 가 없어요")
HELD, LEFT = O.HELD, O.LEFT
_B = {}


def bundle_dir():
    """tests/test_kr_split_old_holdings.py 와 같은 묶음 (같은 모듈) — 따로 만들어요 (그 파일의 정리가 이 파일의 묶음을 지우지 않게)."""
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-sphold-")
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            for k, v in O.MODS.items():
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
        shutil.rmtree(_B.pop("p"), ignore_errors=True)


def run(body, **data):
    fd, dpath = tempfile.mkstemp(prefix="baepsae-sphold-data-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False)
    decl = ("import { readFileSync as __rf } from 'fs';\n"
            f"const __D = JSON.parse(__rf({json.dumps(dpath)}, 'utf8'));\n"
            + "".join(f"const {k} = __D[{json.dumps(k)}];\n" for k in data))
    code = ("import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
            "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, ''));\n"
            + O.HELP + decl + "let out;\n" + body + "\nprocess.stdout.write(JSON.stringify(out));")
    try:
        r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=bundle_dir(), capture_output=True, text=True, timeout=180)
    finally:
        os.remove(dpath)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# 가나전자 099990 의 2019-05-07 사건이 nofile 이 아니라 hold 에만 (DART 확인을 기다리는 분할 후보 · wait) · 자차기계 099950 은 nofile 2017-01-11 + hold
# 2021-01-15 (출처가 다른 두 사건) · USX 는 hold 에 있어도 한국 종목이 아니라 해당 없음
HOLD_ONLY = """
const HOLD = [['099990', '2019-05-07', 'wait'], ['099950', '2021-01-15', 'bwait'], ['USX', '2019-01-02', 'manual']];
const holdData = (hold = HOLD, nofile = [['099950', '2017-01-11', 0.2, 'unread']]) => dataOf({ v: 2, nofile, hold });
"""


def test_a_holding_bought_before_an_event_on_the_hold_list_is_left_out_exactly_like_nofile():
    """가나전자: nofile 에 없고 hold 에만 있는 2019-05-07 사건. tests/test_kr_split_old_holdings.py 의 nofile 시험과 같은 값 (rules.js de.spl · 비중은 기다림 ·
    deckMoney · 홈 · 오늘 · 가진 종목 넣기 · 내 수익 · Jack 의 줄 그대로). 그날 뒤에만 산 기록 · 날짜 없이 그 뒤에 만든 넣은 포트폴리오는 예전처럼."""
    got = run(HOLD_ONLY + """
      const ld = loadOf(holdData());
      const ctx = ctxOf();
      const one = (deck) => { const de = R.evaluateDeck(deck, ctx); const m = T.deckMoney(deck, de, ctx); const hm = H.homeMoney(deck, de, ctx);
        const r = L.returnsOf(deck, { pxOf: (t) => (ctx.byT.get(t) || {}).price || null, fx: 1300, absent: new Set(), spl: (set) => S.spSet(set, ctx) });
        return { spl: de.spl ?? null, paused: !!de.weights.paused, flags: de.holdings.map((x) => [x.t, !!x.spl, x.value ?? null]),
          m: { ok: m.ok, value: m.value ?? null, cost: m.cost ?? null, spl: m.spl ?? null }, home: { value: hm.value ?? null, spl: hm.spl ?? null },
          rows: H.holdingRows(deck, de, ctx).rows.map((r) => [r.t, !!r.spl, r.w]),
          ret: { spl: r.spl ?? null, n: r.n, held: r.held }, without: (T.withoutAbsent(deck, de).purchases || []).map((p) => p.t),
          line: m.spl ? text(renderToStaticMarkup(h(TR.SpNote, { spl: m.spl, deckId: deck.id }))) : null }; };
      const imp = (createdAt) => { const d = imported([{ t: DA.t, nk: DA.nk, qty: 1, avg: 90000 }, { t: GA.t, nk: GA.nk, qty: 10, avg: 6000 }], createdAt);
        const v = P.pfRows(d, ctx); return { rows: v.rows.map((r) => [r.t, !!r.spl, r.value]), ok: v.ok, spl: v.spl ?? null }; };
      out = {
        status: ld.status, warns: warns.filter((w) => w.includes('splitsKr')),
        before: one(built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 6000, '2019-05-06')])),
        after: one(built([DA, GA], [buy(DA.t, 1, 90000, '2026-10-01'), buy(GA.t, 10, 4800, '2019-05-07')])),
        impOld: imp('2019-01-02'), impNew: imp('2026-09-01'),
        plain: held(DA, [buy(DA.t, 1, 90000, '2015-01-02')]), us: held(USX, [buy('USX', 1, 90, '2015-01-02')]),
        mark: [GA.spNo ?? null, (ld.data.stocks.find((s) => s.t === GA.t) || {}).spNo ?? null],
      };""")
    assert got["status"] == "ok" and got["warns"] == []                                            # 목록이 있으면 console 에 말하지 않아요
    b = got["before"]
    assert b["spl"] == ["099990"] and b["paused"] is True
    assert b["flags"] == [["099980", False, 100000], ["099990", True, None]], b["flags"]
    assert b["m"] == {"ok": True, "value": 100000, "cost": 90000, "spl": [{"t": "099990", "nk": "가나전자", "cls": "kr", "cost": 60000}]}, b["m"]
    assert b["home"] == {"value": 100000, "spl": b["m"]["spl"]}
    assert sorted(b["rows"]) == [["099980", False, None], ["099990", True, None]] and b["without"] == ["099980"]   # 같은 빼기 버튼의 몫
    assert b["ret"] == {"spl": ["099990"], "n": 1, "held": 10000}
    assert b["line"] == LEFT.replace("{n}", "1").replace("{names}", "가나전자 6만원")                    # #213 의 줄 그대로
    a = got["after"]
    assert a["spl"] is None and a["paused"] is False and a["m"]["spl"] is None and a["m"]["value"] == 100000 + 10 * 5000 and a["line"] is None
    assert got["impOld"] == {"rows": [["099980", False, 100000], ["099990", True, None]], "ok": False, "spl": ["099990"]}
    assert got["impNew"] == {"rows": [["099980", False, 100000], ["099990", False, 50000]], "ok": True, "spl": None}
    assert got["plain"] is False and got["us"] is False
    assert got["mark"] == [None, None]                                                             # 종목 자체의 표시는 그대로 (숫자를 비우지 않아요)


def test_the_two_lists_join_one_day_at_a_time_and_the_sale_card_reads_both():
    """자차기계: nofile 2017-01-11 + hold 2021-01-15. 두 목록의 날을 하나하나 (#213 후속의 규칙 그대로): 두 사건 사이에 산 기록 · 옛 사건만 넘겨 가지고 판 기록
    모두 빠지고, 둘 다 뒤에 산 기록은 그대로. 같은 날이 두 목록에 있으면 한 번. 팔았어요의 결과 카드 (spSaleOver) 도 hold 의 날을 봐요."""
    got = run(HOLD_ONLY + """
      loadOf(holdData(HOLD.concat([['099950', '2017-01-11', 'out']])));
      const f = (p, s = []) => held(JA, p, s);
      out = { days: S.spDays(JA.t, JA, null).sort(), ga: S.spDays(GA.t, GA, null),
        between: f([buy(JA.t, 10, 3000, '2018-06-01')]), overOldOnly: f([buy(JA.t, 10, 3000, '2016-06-01')], [sell(JA.t, 10, 3000, '2019-03-05')]),
        afterAll: f([buy(JA.t, 10, 3000, '2021-01-15')]),
        sale: S.spSaleOver(recs([buy(GA.t, 10, 6000, '2019-05-06')]), GA.t, GA, null, '2026-10-25'),
        saleBefore: S.spSaleOver(recs([buy(GA.t, 10, 6000, '2019-05-02')]), GA.t, GA, null, '2019-05-03') };""")
    assert got == {"days": ["2017-01-11", "2021-01-15"], "ga": ["2019-05-07"], "between": True, "overOldOnly": True, "afterAll": False,
                   "sale": True, "saleBefore": False}, got


def test_a_file_without_the_list_reads_as_before_quietly_and_odd_lists_never_crash():
    """목록 칸이 없는 파일 (이 PR 전 발행본): nofile · 표시만으로 예전 그대로 · console 에 hold 를 말하지 않아요. 목록이 아니면 console 에 한 번 (nofile 은
    그대로 읽어요). 코드가 없는 줄은 건너뛰고 수를 말해요. 코드는 읽히는데 날을 읽을 수 없는 줄은 nofile 처럼 그 종목의 보유를 모두 빼요 (오늘 산 것도)."""
    got = run(HOLD_ONLY + """
      const old = buy(GA.t, 10, 6000, '2015-01-02'), oldJa = buy(JA.t, 1, 3000, '2015-01-02');
      const look = (data) => { warns.length = 0; const st = loadOf(data).status;
        return { st, ga: held(GA, [old]), ja: held(JA, [oldJa]), w: warns.filter((w) => w.includes('splitsKr')).slice() }; };
      const MA = kr('099970', '마바테크', 20000);
      const odd = [null, 5, 'x', [], {}, { splitsKr: { hold: null } }, { splitsKr: { hold: {} } }, { splitsKr: { hold: 'x' } }, { splitsKr: [] }];
      out = { noField: look(dataOf({ v: 2, nofile: NOFILE })), notList: look(holdData('x')),
        noNofile: look(dataOf({ v: 2, hold: HOLD })),
        unread: (() => { warns.length = 0; loadOf(dataOf({ v: 2, nofile: [], hold: [['099970', '어느 날', 'wait'], [null, '2019-01-02', 'wait'], 'junk', ['', '2019-01-02', 'out'],
          ['099990', '2019-05-07', 'wait']] }, [...STOCKS, MA]));
          return { today: held(MA, [buy(MA.t, 1, 20000, '2026-10-30')]), ga: held(GA, [old]), w: warns.filter((w) => w.includes('splitsKr')).slice() }; })(),
        odd: odd.map((d) => { const r = S.readHold(d); return [r.why, r.by.size, r.bad]; }),
        oddSet: odd.map((d) => { S.setNofile(d); return held(GA, [old]); }) };""")
    nf = got["noField"]
    assert nf["st"] == "ok" and nf["ga"] is True and nf["ja"] is True and nf["w"] == [], nf                 # nofile 로 (예전 그대로) · 조용히
    nl = got["notList"]
    assert nl["ga"] is False and nl["ja"] is True and len(nl["w"]) == 1 and "splitsKr.hold that is not a list" in nl["w"][0], nl
    nn = got["noNofile"]                                                                           # nofile 칸이 없어도 hold 는 읽어요 (console 은 nofile 이 없다고)
    assert nn["ga"] is True and nn["ja"] is True and len(nn["w"]) == 1 and "has no splitsKr.nofile" in nn["w"][0] and "spNo" in nn["w"][0], nn
    u = got["unread"]
    assert u["today"] is True and u["ga"] is True, u
    assert any("splitsKr.hold: 3 entries with no stock code" in w for w in u["w"]) and any("splitsKr.hold: a day that cannot be read for 099970" in w for w in u["w"])
    assert got["odd"] == [["none", 0, 0]] * 5 + [["notList", 0, 0]] * 3 + [["none", 0, 0]], got["odd"]
    assert got["oddSet"] == [False] * 9


def test_the_week_screen_names_it_with_213s_line():
    """이번 주 정리: hold 의 사건 전에 넣은 포트폴리오는 #213 처럼 '이번 주 움직임을 확인하지 못한 종목' 줄로 그 종목을 빼요 · 그날 뒤에 만든 것은 그대로."""
    got = run("""
      const T0 = '2026-11-20', PUB2 = '2026-11-21T06:45:00+09:00', NOW2 = Date.parse('2026-11-21T09:00:00+09:00');
      const g = kr('099990', '가나전자', 5000, { c1w: 5100 }), dd = kr('099980', '다라화학', 110000, { c1w: 100000, ind: 'chem' });
      const data = { pxDate: T0, usPxDate: T0, publishedAt: PUB2, wkFrom: '2026-11-13', usWkFrom: '2026-11-13', fx: 1450, stocks: [g, dd],
        splitsKr: { v: 2, nofile: [], hold: [['099990', '2019-05-07', 'bheld']] } };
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


# 감사 (2026-12-08) 의 예 — 코드 · 날짜 · 출처는 진짜, 이름 · 가격은 지어냈어요: 056090 DART 확인을 기다리는 1:5 병합 (wait) · 036630 2:1 병합 + 유상소각
# (주주 ×0.46617 · 공시와 주식 수가 달라 out shr) · 017670 5:1 액면분할 + 인적분할 (어느 목록에도 없어 사람이 확인한 표 · manual) · 003690 무상증자 둘 (τ 가
# 커서 보류 · bheld) · 328130 무상증자 후보 (bwait)
AUDIT = [["056090", "2026-10-07", "wait"], ["036630", "2022-05-25", "out"], ["017670", "2021-11-29", "manual"], ["003690", "2023-11-20", "bheld"],
         ["003690", "2024-11-06", "bheld"], ["328130", "2026-05-04", "bwait"]]


def test_the_audit_examples_leave_out_a_holding_bought_the_day_before_and_keep_one_bought_on_the_day():
    """감사의 예마다: 그 사건 하루 전에 산 기록은 빠지고 (main 은 옛 주식 수로 줄도 없이 세었어요), 그날 산 기록은 세어요. 무상증자 둘 사이에 산 기록은 뒤의
    사건으로 빠져요."""
    got = run("""
      const codes = [...new Set(AUDIT.map((x) => x[0]))];
      const rows = codes.map((t, i) => kr(t, '종목' + i, 1000 * (i + 1)));
      LD.resolveLoad({ data: { ok: true, data: { pxDate: PX, usPxDate: PX, publishedAt: PUB, fx: 1300, stocks: rows, splitsKr: { v: 2, nofile: [], hold: AUDIT } } },
        corp: { ok: true, data: { pxDate: PX, publishedAt: PUB, companies: [] } }, macro: { ok: false, error: 'test' } }, NOW);
      const by = new Map(rows.map((s) => [s.t, s]));
      const dayBefore = (d) => new Date(Date.parse(d + 'T00:00:00Z') - 86400000).toISOString().slice(0, 10);
      out = { each: AUDIT.map(([t, d]) => [t, d, S.spHeld(recs([buy(t, 10, 1000, dayBefore(d))]), t, by.get(t), null),
          S.spHeld(recs([buy(t, 10, 1000, d)]), t, by.get(t), null)]),
        between: S.spHeld(recs([buy('003690', 10, 1000, '2024-01-02')]), '003690', by.get('003690'), null),
        afterBoth: S.spHeld(recs([buy('003690', 10, 1000, '2024-11-06')]), '003690', by.get('003690'), null) };""", AUDIT=AUDIT)
    want = [[t, d, True, d == "2023-11-20" and t == "003690"] for t, d, _s in AUDIT]   # 003690 의 첫 사건 날에 산 기록은 둘째 사건을 넘겨 가져요
    assert got["each"] == want, got["each"]
    assert got["between"] is True and got["afterBoth"] is False


def test_no_new_wording_and_the_old_app_never_reads_the_list():
    """새 문구 없음: 2.0 은 #213 의 두 줄만 (한 번씩) · 목록을 읽는 console 줄이 있어요. 예전 뱁새 (baepsae.html) 는 splitsKr 을 읽지 않아요."""
    for f in ("app.html", "app-preview.html"):
        with open(os.path.join(ROOT, f), encoding="utf-8") as fh:
            t = fh.read()
        assert t.count(HELD) == 1 and t.count(LEFT) == 1, f
        assert "splitsKr.hold" in t, f
    with open(os.path.join(ROOT, "baepsae.html"), encoding="utf-8") as fh:
        old = fh.read()
    assert "splitsKr" not in old
