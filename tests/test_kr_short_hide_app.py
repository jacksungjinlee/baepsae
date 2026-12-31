# -*- coding: utf-8 -*-
"""짧은 회계기간 종목의 화면 (Jack, 2026-12-30 답 4 · 옵션 a 줄 4a → 옵션 b 줄 4c) — run in Node.

파이프라인 (tests/test_kr_short_hide.py) 이 PER · EPS · ROE · 매출 증가율 (g3) · 수익성 점수 (qz) 와 corp.json 매출 · 영업이익 · 순이익 (rev · op ·
ni) · 지배주주 순이익 · EV 배수 · P/CF · DCF 시작값을 비우고 perShort 1 을 단 회사: 그 숫자가 "–" 로 보이거나 그 숫자로 만든 칸이 빠지는 곳에서 화면마다
줄 4c 한 번 (이미 있는 이유 줄 자리 · 칸마다가 아니에요), '고치는 중' 줄은 없어요. 수익성 · 매출 순위에는 다른 빈 칸처럼 들어가지 않아요 (0 으로
매기지 않아요). 예전 앱은 기업분석 투자지표 · 기업 비교 표 밑 · 조건 검색 · 기업 찾기 목록 밑에 같은 줄 하나. 시험 데이터는 tests/fixtures/v2 의
삼성전자 줄을 파이프라인이 쓰는 모양으로 바꾼 것이에요 (실제 종목에 기대지 않아요).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_nio_guard_app as NG  # noqa: E402  (the same harness: tests/fixtures/v2 · corp.json epsBasis "owners")

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")
LINE_4C = "보고서 하나에 담긴 기간이 1년보다 짧은데 1년 치로 계산하고 있었어요. 고치는 동안 매출과 이익, 그리고 이 숫자로 계산하는 지표를 비워 두었어요."   # Jack, 2026-12-30 (답 4 · 안 b · 줄 4c), 글자 그대로
SHAPE = """
const SHORT = (s) => { for (const k of ['per', 'eps', 'roe', 'g3', 'qz']) delete s[k]; s.perShort = 1; };
const SHORTC = (o) => { for (const k of ['per', 'eps', 'roe', 'g3', 'qz']) o[k] = null; o.rev = [null, null, null]; o.op = [null, null, null];
  o.ni = [null, null, null]; o.perShort = 1; o.dcfReady = false; for (const k of ['epsIn', 'roeIn', ...RP.PER_SHORT_CORP]) delete o[k];
  if (o.fl && o.fl.l3) delete o.fl.l3; if (Array.isArray(o.flRan)) o.flRan = o.flRan.filter((x) => x !== 'l3'); };   // l3: fired or not (#310 review S4)
// line 4a's file (#307: profit, the owners' profit, EV/CF multiples, the DCF start and the EPS receipt kept aside): the screens read it by the mark
const SHORT4A = (o) => { const ni = o.ni.slice(); for (const k of ['per', 'eps', 'roe', 'g3', 'qz']) o[k] = null; o.rev = [null, null, null];
  o.perShort = 1; o.epsInHeld = { ni: ni[0], b: 'o', p: 'fy', sh: Math.round(o.shm * 1e6) }; delete o.epsIn; delete o.roeIn;
  o.nio3 = ni.slice(); o.cash3 = ni.slice(); o.dcfReady = true; o.evE = 9.9; o.evR = 2.2; o.pcf = 8.8; };
const PLAIN = (o) => { o.epsIn = { ni: o.ni[0], b: 'o', p: 'fy', sh: Math.round(o.shm * 1e6) }; };
const L4 = C2.fix.perShort;
const PICKED = (ids) => ({ data: { decks: [{ settings: { points: Object.fromEntries(ids.map((id) => [id, 3])) } }], notes: {}, assume: {} }, writable: false });
const pageWith = (L, code, store, ctab = null) => renderToStaticMarkup(h(UI.ModeContext.Provider, { value: { preview: false } },
  h(CO.Company, { load: L, store, setStoreData() {}, pad: 0, code, ctab, disc: { status: 'none' }, nav: NAV })));
"""


def run(body):
    code = NG.HARNESS + SHAPE + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=NG.bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=NG.bundle_dir(), capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


@pytest.fixture(autouse=True, scope="module")
def cleanup():
    yield
    if "p" in NG._B:
        shutil.rmtree(NG._B.pop("p"), ignore_errors=True)


def test_the_line_is_jacks_line_in_both_apps():
    got = run("out = { v2: C2.fix.perShort, old: OF.FIX_PER_SHORT };")
    assert got == {"v2": LINE_4C, "old": LINE_4C}


def test_2_0_company_page_says_line_4c_once_per_screen_where_the_figures_are_blank():
    got = run("""
      const L = LOAD('005930', SHORT, SHORTC); const s = L.byT.get('005930'), co = L.coByT.get('005930');
      const T = tabs(L, '005930'), vmore = page(L, '005930', 'value-more');
      out = { kind: FX.epsLineKind(s), forS: FX.perShortFor(s), base: RP.epsBase(co, 0).basis ?? null, bad: RP.epsBase(co, 0).bad === true,
        n: Object.fromEntries(Object.entries({ ...T, vmore }).map(([k, v]) => [k, count(v, L4)])),
        ui: ui(all(T) + vmore, 'per-short'), perBlank: (T.value.match(/data-blank="perShort"/g) || []).length,
        fixing: count(all(T) + vmore, C2.fix.eps.split('{date}')[0]), total: count(all(T) + vmore, C2.fix.total),
        na: count(all(T) + vmore, C2.fix.nioNa), dash: count(all(T) + vmore, C2.co.fit.dash),
        report: count(T.earn, C2.co.decomp.noReport), perRow: count(vmore, '주당순이익'), revDash: (T.more.match(/>–</g) || []).length };""")
    assert got["kind"] == "short" and got["forS"] is True and got["base"] is None and got["bad"] is True, got   # 줄 4c: 그 기간의 이익으로 세우는 기준이 없어요
    # 화면마다 한 번: 요약 (타일 앞 · 실적 타일 없음) · 실적 탭 (차트 자리) · 실적 자세히 (표 자리) · 가치 탭 PER "–" 밑 · 가치 자세히. 배당 탭은
    # 이 시험 데이터에 배당금 총액 (cash3) 이 없어 표시 없이도 배당성향 칸이 없어요 (배당하는 회사: 다음 시험)
    assert got["n"] == {"summary": 1, "earn": 1, "more": 1, "value": 1, "div": 0, "vmore": 1}, got
    assert got["ui"] == 5 and got["perBlank"] == 1, got          # 모두 EpsFixNote (per-short) 하나씩
    assert got["fixing"] == 0 and got["total"] == 0 and got["na"] == 0 and got["dash"] == 0, got
    assert got["report"] == 0 and got["perRow"] == 0 and got["revDash"] == 0, got          # '자료가 모자라' 가 아니에요 · PER 계산 줄 · '–' 만 든 표 없음


def test_a_reit_shaped_company_in_a_line_4a_file_says_line_4c_once_and_leaves_out_the_cards_built_on_the_hidden_profit():
    # #307 review B1: a REIT as line 4a's publish has it (owners' profit nio3 and cash3 kept, dcfReady, a payout). Line 4c (Jack, 2026-12-30:
    # "hide ... the reverse DCF, 배당성향"): the reverse DCF (지금 가격이 가정하는 것), 직접 계산해 보기 and 배당성향 cards are left out by the mark,
    # even in a file that still carries their inputs; line 4c once per screen (가치 · 가치 자세히 · 배당 tab where the 배당성향 card would be).
    got = run("""
      const REIT = (o) => { SHORT4A(o); };
      const L = LOAD('005930', SHORT, REIT); const s = L.byT.get('005930');
      const T = tabs(L, '005930'), vmore = page(L, '005930', 'value-more');
      const card = (html, tag) => { const i = html.indexOf('data-ui-v2="' + tag + '"'); if (i < 0) return null;   // the whole card (#307 round 2 S-A)
        const j = html.indexOf('</section>', i); return html.slice(i, j < 0 ? undefined : j); };
      const dcf = card(T.value, 'co-dcf'), calc = card(vmore, 'co-calc'), pay = card(T.div, 'co-payout');
      const payShort = card(T.div, 'co-payout-short');
      out = { fix: FX.epsFixFor(s), forS: FX.perShortFor(s), value: count(T.value, L4), vmore: count(vmore, L4), div: count(T.div, L4),
        drawn: [dcf != null, calc != null, pay != null], payShort: payShort == null ? null : count(payShort, L4),
        divRow: count(T.div, 'data-ui-v2="co-payout"') };""")
    assert got["fix"] is False and got["forS"] is True, got
    assert got["drawn"] == [False, False, False] and got["divRow"] == 0, got   # line 4c: none of the three cards (the plain company draws them: below)
    assert got["value"] == 1 and got["vmore"] == 1 and got["div"] == 1 and got["payShort"] == 1, got   # 배당성향 card's place: the line


def test_the_same_company_without_the_mark_is_as_before():
    got = run("""
      const L = LOAD('005930', () => {}, PLAIN); const s = L.byT.get('005930');
      const T = tabs(L, '005930'), vmore = page(L, '005930', 'value-more');
      out = { kind: FX.epsLineKind(s), forS: FX.perShortFor(s), n: count(all(T) + vmore, L4), per: count(vmore, '주당순이익') };""")
    assert got == {"kind": "eps", "forS": False, "n": 0, "per": 1}, got


def test_the_fit_card_and_its_sheet_say_line_4c_for_a_blank_profit_or_growth_row():
    got = run("""
      const L = LOAD('005930', SHORT, SHORTC); const s = L.byT.get('005930'), co = L.coByT.get('005930');
      const mine = pageWith(L, '005930', PICKED(['profit', 'growth'])), other = pageWith(L, '005930', PICKED(['value', 'div']));
      const rows = K.cardRanks(s, L.data.stocks, 'market').rows;
      const pick = (ids) => rows.filter((r) => ids.includes(r.id));
      out = { mine: count(mine, L4), other: count(other, L4), dashMine: count(mine, C2.co.fit.dash),
        blank: pick(['profit', 'growth']).map((r) => [r.id, r.blank === true]),
        said: FX.perShortRowsBlank(s, pick(['profit', 'growth'])), notSaid: FX.perShortRowsBlank(s, pick(['value', 'div'])),
        dashShown: CO.fitDashShown(s, co, pick(['profit', 'growth'])) };""")
    assert got["blank"] == [["growth", True], ["profit", True]] or got["blank"] == [["profit", True], ["growth", True]], got
    # 요약에 한 번: 줄 4c 가 타일 앞에서 수익성 · 성장의 '–' 도 말해요 (그래서 카드 밑에는 다시 없어요) · 일반 '–' 줄은 없어요
    assert got["mine"] == 1 and got["dashMine"] == 0 and got["other"] == 1, got
    assert got["said"] is True and got["notSaid"] is False and got["dashShown"] is False, got


def test_pick_receipts_compare_cell_and_the_roe_rule_say_line_4c():
    got = run("""
      const L = LOAD('005930', SHORT, SHORTC); const s = L.byT.get('005930'), co = L.coByT.get('005930');
      const rec = renderToStaticMarkup(h(PK.Receipts, { s, co, c: { total: null, scores: {} }, st: { points: {} }, load: L }));
      const cell = (points) => { const f = CM.compareCells(s, co, { stocks: L.data.stocks, points, names: null, load: L, groups: null, row: null }).fit;
        return { text: f.text, note: f.note, blank: (f.data && f.data.blank) || null }; };
      const rules = [{ id: 'roeFloor', kind: 'keep', check: 'checked', input: 'roe', since: 2024, floor: 5 }];
      const ctx = { byT: L.byT, coByT: L.coByT, pxDate: L.data.pxDate, usPxDate: L.data.usPxDate };
      const x = RU.evaluateHolding({ t: '005930', nk: '삼성전자', cls: 'kr', rules }, { holdings: [] }, ctx, { ok: false, missing: [] }, 10);
      const names = new Map();
      const html = renderToStaticMarkup(h(DY.HoldingRules, { x, names })) + renderToStaticMarkup(h(DY.StatusLines, { x, names, onConfirm() {} }));
      out = { rec: count(rec, L4), profit: cell({ profit: 3 }), value: cell({ value: 3 }),
        reasons: x.reasons.map((r) => [r.code, r.rule, !!r.short, !!r.na]), views: x.reasons.map((r) => DY.reasonView(r, x, names)).filter(Boolean).map((v) => v.pieces.join(' ')),
        line: count(html, L4), missing: count(html, '받지 못해') };""")
    assert got["rec"] == 1, got
    assert got["profit"] == {"text": "–", "note": LINE_4C, "blank": "perShort"}, got
    assert got["value"]["text"] != "–" and got["value"]["note"] is None, got                # 가치만 고른 점수는 그대로 매겨요
    assert got["reasons"] == [["missing", "roeFloor", True, False]] and got["views"] == [LINE_4C], got
    assert got["line"] == 2 and got["missing"] == 0, got                                     # 「ROE 자료를 받지 못해…」 가 아니에요


def test_a_blanked_stock_drops_out_of_profit_and_growth_lists_never_as_zero():
    got = run("""
      const L = LOAD('005930', SHORT, SHORTC), P = LOAD('005930', () => {}, PLAIN);
      const card = (id) => E.CARDS.find((c) => c.id === id);
      const has = (LL, id) => E.percentileScores(LL.data.stocks.filter((x) => x.cls === 'kr'), card(id)).has('005930');
      out = { profit: has(L, 'profit'), growth: has(L, 'growth'), plainProfit: has(P, 'profit'), plainGrowth: has(P, 'growth'),
        value: has(L, 'value'), raw: [E.cardRaw(L.byT.get('005930'), card('profit')), E.cardRaw(L.byT.get('005930'), card('growth'))] };""")
    assert got["profit"] is False and got["growth"] is False and got["raw"] == [None, None], got
    assert got["plainProfit"] is True and got["plainGrowth"] is True and got["value"] is True, got


def test_the_old_app_company_page_says_line_4c_once_without_the_no_data_captions():
    got = run("""
      const one = (short) => { const L = short ? LOAD('005930', SHORT, SHORTC) : LOAD('005930', () => {}, PLAIN); const co = L.coByT.get('005930');
        const old = renderToStaticMarkup(h(OLD.CompanyView, { data: L.corp, t: '005930', heldInfo: null, onBack() {}, onOpen() {}, onCompare() {}, setExplain() {} }));
        return { line: count(old, OF.FIX_PER_SHORT), capLoss: count(old, '적자이거나 데이터가 없어요'), capRoe: count(old, '데이터가 없어요'),
          capDiv: count(old, '배당이 없거나 이익 데이터가 없어요'), fixing: count(old, '고치는 중'), need: RP.perShortNeeded(L.corp, co),
          kinds: [OF.epsLineKind({ corp: L.corp, cos: [co], shortLine: OF.FIX_PER_SHORT }), OF.epsLineKind({ corp: L.corp, cos: [co], many: true, shortLine: OF.FIX_PER_SHORT }),
            OF.epsLineKind({ corp: L.corp, cos: [co] })] }; };
      out = { short: one(true), plain: one(false) };""")
    assert got["short"]["line"] == 1 and got["short"]["capLoss"] == 0 and got["short"]["capRoe"] == 0 and got["short"]["capDiv"] == 0, got
    assert got["short"]["fixing"] == 0 and got["short"]["need"] is True, got
    assert got["short"]["kinds"] == ["short", None, None], got                               # 여러 회사 칸 · 줄을 넘기지 않은 칸에는 없어요
    assert got["plain"]["line"] == 0 and got["plain"]["need"] is False, got


def test_the_old_app_list_line_shows_once_only_when_a_shown_row_is_blanked():
    got = run("""
      const L = LOAD('005930', SHORT, SHORTC), P = LOAD('005930', () => {}, PLAIN);
      const co = L.coByT.get('005930'), other = L.corp.companies.find((x) => x.t !== '005930' && x.per != null);
      const line = (corp, cos, show = true) => count(renderToStaticMarkup(h(OF.PerShortListLine, { corp, cos, show })), OF.FIX_PER_SHORT);
      const cmp = (LL, base) => count(renderToStaticMarkup(h(OLD.CompareView, { data: LL.corp, baseT: base, onOpen() {}, onBack() {}, setExplain() {} })), OF.FIX_PER_SHORT);
      out = { one: line(L.corp, [other, co]), two: line(L.corp, [co, co]), none: line(L.corp, [other]), off: line(L.corp, [co], false),
        plain: line(P.corp, [P.coByT.get('005930')]), cmp: cmp(L, '005930'), cmpPlain: cmp(P, '005930') };""")
    assert got == {"one": 1, "two": 1, "none": 0, "off": 0, "plain": 0, "cmp": 1, "cmpPlain": 0}, got


# ---- 예전 앱 포트폴리오의 펼친 종목 (src/detail.jsx StockRow): data.json 으로 그려요. 칸 (ROE · PER / PBR) · 간단 점검 (수익성 · 가치) · 같은 업종
# 표 (PER · ROE) 가 '–' 인 짧은 회계기간 종목이면 그 밑 줄 자리 (EpsFixLineLoaded, corp.json 을 받은 뒤) 에 줄 4c 한 번이에요.
OLD_MODS = {"OF": "src/fixnote.jsx", "D": "src/data.js", "RP": "src/repair.js"}
_OB = {}


def old_bundle_dir():
    if "p" not in _OB:
        tmp = tempfile.mkdtemp(prefix="baepsae-shortold-")
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            f.write("".join(f"export * as {k} from {json.dumps(os.path.join(NG.ROOT, v))};\n" for k, v in OLD_MODS.items()))
        exe = os.path.join(NG.ROOT, "node_modules", ".bin", "esbuild")
        r = subprocess.run([exe, entry, "--bundle", "--format=esm", "--platform=node", "--jsx=automatic", "--loader:.js=jsx",
                            "--charset=utf8", f"--outfile={tmp}/b.mjs", "--log-level=error",
                            "--external:react", "--external:react-dom"], cwd=NG.ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        os.symlink(os.path.join(NG.ROOT, "node_modules"), os.path.join(tmp, "node_modules"))
        _OB["p"] = tmp
    return _OB["p"]


def run_old(body):
    code = ("const B = await import('./b.mjs'); const { OF, D, RP } = B;\n"
            "console.warn = () => {}; console.info = () => {}; globalThis.fetch = async () => { throw new Error('offline'); };\n"
            "let out;\n" + body + "\nconsole.log(JSON.stringify(out));")
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=old_bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=old_bundle_dir(), capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


@pytest.fixture(autouse=True, scope="module")
def cleanup_old():
    yield
    if "p" in _OB:
        shutil.rmtree(_OB.pop("p"), ignore_errors=True)


def test_the_old_portfolio_keeps_the_mark_on_its_stock_rows():
    """data.js mergeStocks 는 정한 칸만 옮겨요: perShort 1 은 내장 목록에 있는 종목 · 없는 종목 모두 옮기고, 없는 종목에는 붙지 않아요."""
    got = run_old("""
      const L = (t, extra) => ({ t, nk: t, ne: t, cls: 'kr', s: 'realestate', price: 5000, beta: 0.5, vol: 20, cap: 1, ...extra });
      const base = [{ t: '100001', nk: 'a', ne: 'a', s: 'realestate', cls: 'kr', price: 4000, beta: 0.5, vol: 20, per: 9, x: { roe: 5 } }];
      const st = D.mergeStocks(base, [L('100001', { perShort: 1 }), L('100002', { perShort: 1 }), L('100003', { per: 12, roe: 3 }), L('100004', { perShort: true })]);
      const by = Object.fromEntries(st.map((s) => [s.t, s]));
      out = { known: by['100001'].perShort, knownPer: by['100001'].per, knownRoe: by['100001'].x.roe, auto: by['100002'].perShort,
        plain: '100003' in by && !('perShort' in by['100003']), notOne: !('perShort' in by['100004']),
        marked: ['100001', '100002', '100003', '100004'].map((t) => RP.perShort(by[t])) };""")
    assert got["known"] == 1 and got["auto"] == 1 and got["plain"] is True and got["notOne"] is True, got
    assert got["knownPer"] is None and got["knownRoe"] is None, got          # 내장 목록의 2025 값을 섞지 않아요 (빈 칸은 '–')
    assert got["marked"] == [True, True, False, False], got


def test_the_old_portfolio_line_state_says_line_4c_first_and_only_where_asked():
    got = run_old("""
      const co = (t, extra) => ({ t, nk: t, ni: [1, 1, 1], ...extra });
      const COS = [co('100001', { perShort: 1, epsInHeld: { ni: 1, b: 'o', p: 'fy', sh: 1 } }), co('100002', { epsIn: { ni: 1, b: 'o', p: 'fy', sh: 1 } }),
        co('100003', { perShort: 1, unitChk: ['pbr'] }), co('100004', { perShort: 1, stmtCur: 'USD' })];
      const live = OF.corpFixState({ epsBasis: 'owners', companies: COS }), off = OF.corpFixState({ companies: COS });
      const K = (st, o) => OF.epsLoadedKind(st, { codes: ['100001'], one: '100001', ...o });
      const L4 = OF.FIX_PER_SHORT;
      out = { set: [...live.short].sort(), offSet: [...off.short], fixed: live.fixed.has('100001'),
        need: [OF.perShortNeedLoaded(live, ['100002', '100001']), OF.perShortNeedLoaded(live, ['100002']), OF.perShortNeedLoaded(live, ['100003', '100004']),
          OF.perShortNeedLoaded(null, ['100001']), OF.perShortNeedLoaded(off, ['100001']), OF.perShortNeedLoaded(live, null)],
        kinds: { own: K(live, { shortLine: L4, shortCodes: ['100001'] }), peer: K(live, { codes: ['100002'], one: '100002', shortLine: L4, shortCodes: ['100002', '100001'] }),
          noLine: K(live, { shortCodes: ['100001'] }), noCodes: K(live, { shortLine: L4 }), hidden: K(live, { show: false, shortLine: L4, shortCodes: ['100001'] }),
          unknown: K(null, { shortLine: L4, shortCodes: ['100001'] }), notLive: K(off, { shortLine: L4, shortCodes: ['100001'] }),
          plain: K(live, { codes: ['100002'], one: '100002', shortLine: L4, shortCodes: ['100002'] }) } };""")
    assert got["set"] == ["100001"] and got["offSet"] == [] and got["fixed"] is True, got       # 단위 확인 · 원화 아닌 재무제표 회사는 그 줄이 먼저예요
    assert got["need"] == [True, False, False, False, False, False], got
    k = got["kinds"]
    assert k["own"] == "short" and k["peer"] == "short", k                     # 이 종목이든 같은 업종 표에 보이는 회사든
    assert k["noLine"] is None and k["noCodes"] is None and k["hidden"] is None and k["plain"] is None, k   # 줄을 넘긴 칸 · 그 회사가 보일 때만
    assert k["unknown"] == "eps" and k["notLive"] == "eps", k                  # corp.json 을 받기 전 · 표시 전에는 예전 그대로 '고치는 중' 줄


def test_the_old_portfolio_stock_row_passes_line_4c_to_its_one_line_place():
    """StockRow 는 펼친 종목의 줄 자리 하나 (EpsFixLineLoaded) 에 줄 4c 를 넘겨요: 이 종목이 비운 종목이거나, 같은 업종 표 (자세히 모드 · 두 곳 이상)
    에 비운 종목이 보일 때. 영어 화면은 줄 없이 (한국어 줄 · 다른 줄을 가리지 않게)."""
    import re
    detail = open(os.path.join(NG.ROOT, "src", "detail.jsx"), encoding="utf-8").read()
    i = detail.index("function StockRow(")
    j = detail.index("\nfunction ", i + 10)
    row = detail[i:j]
    uses = re.findall(r"<EpsFixLineLoaded\b.*?/>", row, flags=re.S)
    assert len(uses) == 1, uses
    u = " ".join(uses[0].split())
    assert "|| perShort(s) || (mode !== \"simple\" && peers.length > 1 && peers.some(perShort))" in u, u
    assert "shortLine={lang === \"en\" ? null : FIX_PER_SHORT}" in u, u
    assert "shortCodes={[s.t, ...(mode !== \"simple\" && peers.length > 1 ? peers.map((p) => p.t) : [])]}" in u, u
    assert "one={s.t} lang={lang}" in u, u
    assert row.count("FIX_PER_SHORT") == 1 and detail.count("FIX_PER_SHORT") == 2, "줄 4c 는 이 자리 하나 (가져오는 줄 하나)"
    # 같은 업종 표는 자세히 모드 · 두 곳 이상일 때만 그려요 (줄의 조건과 같아요)
    assert "{mode !== \"simple\" && peers.length > 1 && (" in row


# ── 줄 4c (Jack, 2026-12-30 답 4 · 안 b): 그 한 기간의 이익으로 만든 칸은 그리지 않고, 줄 4c 는 화면마다 한 번 ──
# REITLIKE: 같은 회사에 DCF · 배당성향 · EV 배수 · P/CF 의 재료를 모두 넣어요 — 표시가 없으면 그 칸들이 그려진다는 것을 같은 시험에서 보여요.
REIT_PLAIN = ("const REIT_PLAIN = (o) => { PLAIN(o); o.nio3 = o.ni.slice(); o.cash3 = o.ni.slice(); o.dcfReady = true; o.evE = 9.9; o.evR = 2.2; o.pcf = 8.8; };\n"
              "const raw = (html, s) => html.split(s).length - 1;   // in the markup (count reads the text)\n")


def test_2_0_summary_leaves_out_the_earn_tile_and_says_line_4c_before_the_tiles():
    got = run(REIT_PLAIN + """
      const one = (L) => { const html = page(L, '005930'); const i = html.indexOf(L4), j = html.indexOf('data-ui-v2="co-tile"');
        return { earn: raw(html, 'data-ui-v2="co-tile" data-topic="earn"'), tiles: raw(html, 'data-ui-v2="co-tile"'), line: count(html, L4),
          before: i >= 0 && j >= 0 && i < j }; };
      out = { short: one(LOAD('005930', SHORT, SHORTC)), old: one(LOAD('005930', SHORT, SHORT4A)), plain: one(LOAD('005930', () => {}, REIT_PLAIN)) };""")
    for k in ("short", "old"):
        g = got[k]
        assert g["earn"] == 0 and g["tiles"] >= 1 and g["line"] == 1 and g["before"] is True, (k, got)
    assert got["plain"]["earn"] == 1 and got["plain"]["line"] == 0, got
    assert got["plain"]["tiles"] == got["short"]["tiles"] + 1, got             # 실적 타일 하나만 빠져요


def test_2_0_earn_tab_and_earn_more_draw_no_figure_of_the_short_period():
    got = run(REIT_PLAIN + """
      const one = (L) => { const e = page(L, '005930', 'earn'), m = page(L, '005930', 'earn-more');
        return { big: raw(e, 'co-earn-big'), growth: raw(e, 'data-ui-v2="co-growth'), decomp: raw(e, 'data-ui-v2="co-decomp"'),
          more: raw(e, 'data-ui-v2="co-earn-more"'), table: raw(m, 'role="cell"'), line: count(e, L4), moreLine: count(m, L4),
          opMissing: raw(e + m, 'op-missing') }; };
      out = { short: one(LOAD('005930', SHORT, SHORTC)), old: one(LOAD('005930', SHORT, SHORT4A)), plain: one(LOAD('005930', () => {}, REIT_PLAIN)) };""")
    for k in ("short", "old"):
        assert got[k] == {"big": 0, "growth": 0, "decomp": 0, "more": 0, "table": 0, "line": 1, "moreLine": 1, "opMissing": 0}, (k, got)
    p = got["plain"]
    assert p["big"] == 1 and p["more"] == 1 and p["table"] >= 1 and p["line"] == 0 and p["moreLine"] == 0, got


def test_2_0_value_screens_leave_out_the_reverse_dcf_the_calc_and_the_ev_and_pcf_rows():
    got = run(REIT_PLAIN + """
      const one = (L) => { const v = page(L, '005930', 'value'), m = page(L, '005930', 'value-more'), d = page(L, '005930', 'div');
        return { dcf: raw(v, 'data-ui-v2="co-dcf"'), calc: raw(m, 'data-ui-v2="co-calc"'), ev: count(m, 'EV/EBITDA'), pcf: count(m, C2.co.valueMore.pcf),
          payout: raw(d, 'data-ui-v2="co-payout"'), payShort: raw(d, 'data-ui-v2="co-payout-short"'), v: count(v, L4), m: count(m, L4), d: count(d, L4) }; };
      out = { short: one(LOAD('005930', SHORT, (o) => { REIT_PLAIN(o); SHORTC(o); })), old: one(LOAD('005930', SHORT, SHORT4A)),
        plain: one(LOAD('005930', () => {}, REIT_PLAIN)), pcfLabel: !!C2.co.valueMore.pcf };""")
    assert got["pcfLabel"] is True, got
    assert got["plain"] == {"dcf": 1, "calc": 1, "ev": 1, "pcf": 1, "payout": 1, "payShort": 0, "v": 0, "m": 0, "d": 0}, got
    # 표시가 있으면 (줄 4c 파일이든 줄 4a 파일이든) 그 칸들은 없고 화면마다 줄 한 번
    for k in ("short", "old"):
        assert got[k] == {"dcf": 0, "calc": 0, "ev": 0, "pcf": 0, "payout": 0, "payShort": 1, "v": 1, "m": 1, "d": 1}, (k, got)


def test_2_0_industry_medians_leave_out_marked_peers():
    # 가치 자세히의 업종 중간값 (EV/EBITDA · P/CF) 은 짧은 회계기간 회사의 숫자를 섞지 않아요 (줄 4a 파일에 남은 숫자여도)
    got = run(REIT_PLAIN + """
      const L = LOAD('005930', () => {}, REIT_PLAIN); const s = L.byT.get('005930'), co = L.coByT.get('005930');
      const peers = K.groupOf(L.data.stocks, s).filter((x) => x.t !== '005930').map((x) => L.coByT.get(x.t)).filter(Boolean);
      const before = page(L, '005930', 'value-more');
      for (const p of peers) { p.evE = 777; p.pcf = 777; }
      const ctrl = page(L, '005930', 'value-more');          // the same peers without the mark: their figures make the medians
      for (const p of peers) p.perShort = 1;
      const after = page(L, '005930', 'value-more');
      out = { peers: peers.length, before: count(before, '777'), ctrl: count(ctrl, '777'), after: count(after, '777') };""")
    assert got["peers"] >= 1 and got["before"] == 0 and got["ctrl"] >= 1 and got["after"] == 0, got


def test_compare_growth_cell_is_a_dash_with_line_4c_once_per_table():
    got = run("""
      const L = LOAD('005930', SHORT, SHORTC); const s = L.byT.get('005930'), co = L.coByT.get('005930');
      const cells = (points) => CM.compareCells(s, co, { stocks: L.data.stocks, points, names: null, load: L, groups: null, row: null });
      const view = (f) => ({ text: f.text, note: f.note, blank: (f.data && f.data.blank) || null });
      const a = cells({}), b = cells({});
      const g0 = view(a.growth);
      CM.oneShortLine(a, b);
      const notes = [a, b].flatMap((x) => Object.values(x)).filter((f) => f && f.note === L4).length;
      const fitSaid = cells({ profit: 3 });
      out = { g0, notes, gA: view(a.growth), gB: view(b.growth), fitNote: fitSaid.fit.note === L4, fitGrowth: fitSaid.growth.note };""")
    assert got["g0"] == {"text": "–", "note": LINE_4C, "blank": "perShort"}, got
    assert got["notes"] == 1 and got["gA"]["note"] == LINE_4C and got["gB"]["note"] is None and got["gB"]["text"] == "–", got
    assert got["fitNote"] is True and got["fitGrowth"] is None, got           # 같은 열의 내 기준 칸이 이미 말하면 다시 말하지 않아요


def test_the_operating_profit_rule_says_line_4c_once_per_holding():
    got = run("""
      const one = (fc, rules) => { const L = LOAD('005930', fc === PLAIN ? () => {} : SHORT, fc);
        const ctx = { byT: L.byT, coByT: L.coByT, pxDate: L.data.pxDate, usPxDate: L.data.usPxDate };
        const x = RU.evaluateHolding({ t: '005930', nk: '삼성전자', cls: 'kr', rules }, { holdings: [] }, ctx, { ok: false, missing: [] }, 10);
        const names = new Map();
        const rulesHtml = renderToStaticMarkup(h(DY.HoldingRules, { x, names })), statusHtml = renderToStaticMarkup(h(DY.StatusLines, { x, names, onConfirm() {} }));
        return { results: x.rules.map((r) => [r.id, r.result, !!r.short]), reasons: x.reasons.filter((r) => r.short).length,
          rules: count(rulesHtml, L4), status: count(statusHtml, L4), missing: count(rulesHtml + statusHtml, '받지 못해') }; };
      const OP = [{ id: 'opDecline', kind: 'keep', check: 'checked', input: 'op', since: 2024 }];
      const BOTH = [...OP, { id: 'roeFloor', kind: 'keep', check: 'checked', input: 'roe', since: 2024, floor: 5 }];
      out = { op: one(SHORTC, OP), both: one(SHORTC, BOTH), plain: one(PLAIN, OP) };""")
    assert got["op"]["results"] == [["opDecline", "missing", True]] and got["op"]["reasons"] == 1, got
    assert got["op"]["rules"] == 1 and got["op"]["status"] == 1 and got["op"]["missing"] == 0, got
    assert got["both"]["results"] == [["opDecline", "missing", True], ["roeFloor", "missing", True]], got
    assert got["both"]["reasons"] == 1 and got["both"]["rules"] == 1 and got["both"]["status"] == 1 and got["both"]["missing"] == 0, got
    assert got["plain"]["results"][0][2] is False and got["plain"]["rules"] == 0, got


def test_the_old_app_company_page_leaves_out_the_cards_built_on_the_short_period():
    got = run(REIT_PLAIN + """
      const one = (fc, mark) => { const L = LOAD('005930', mark ? SHORT : () => {}, fc);
        const old = renderToStaticMarkup(h(OLD.CompanyView, { data: L.corp, t: '005930', heldInfo: null, onBack() {}, onOpen() {}, onCompare() {}, setExplain() {} }));
        return { flow: count(old, '3개년 실적 흐름'), decomp: count(old, '주가는 무엇으로 움직였나'), dcf: count(old, '가정으로 계산하는 가치'),
          sub: count(old, ' · 직전 사업보고서') + count(old, '최근 4개분기 합산('), capEv: count(old, '차입금·상각비 데이터 부족'),
          capPcf: count(old, '현금흐름 데이터가 없어요'), line: count(old, OF.FIX_PER_SHORT) }; };
      out = { short: one((o) => { REIT_PLAIN(o); SHORTC(o); }, true), old: one(SHORT4A, true), plain: one(REIT_PLAIN, false) };""")
    p = got["plain"]
    assert p["flow"] == 1 and p["decomp"] >= 1 and p["dcf"] == 1 and p["line"] == 0, got
    for k in ("short", "old"):
        assert got[k] == {"flow": 0, "decomp": 0, "dcf": 0, "sub": 0, "capEv": 0, "capPcf": 0, "line": 1}, (k, got)


def test_the_old_app_screener_line_covers_the_ev_and_pcf_columns():
    src = open(os.path.join(NG.ROOT, "src", "corp.jsx"), encoding="utf-8").read()
    assert 'const SHORT_COLS = ["per", "roe", "g3", "qz", "evE", "pcf"];' in src
    assert "<PerShortListLine corp={data} cos={rows.slice(0, 100)} show={cs.some((x) => SHORT_COLS.includes(x.k))} />" in src


def test_both_loaders_read_a_line_4a_corp_json_as_the_next_publish_writes_it():
    """2.0 (load.js resolveLoad) 와 예전 앱 (data.js loadCorpOnce · 기업분석) 은 받은 corp.json 을 repair.js perShortHold 로 한 번 비워 읽어요."""
    load = open(os.path.join(NG.ROOT, "src", "v2", "load.js"), encoding="utf-8").read()
    i = load.index("export function resolveLoad(")
    assert "const held = perShortHold(c.companies);" in load[i:]
    data = open(os.path.join(NG.ROOT, "src", "data.js"), encoding="utf-8").read()
    assert "export function corpPerShortHold(d, where)" in data and data.count("corpPerShortHold(") >= 2
    corp = open(os.path.join(NG.ROOT, "src", "corp.jsx"), encoding="utf-8").read()
    assert 'corpPerShortHold(r.data, "기업분석")' in corp
    got = run_old("""
      const d = { companies: [{ t: '1', perShort: 1, rev: [1, 2, 3], op: [1, 2, 3], ni: [1, 2, 3], evE: 3, pcf: 4, dcfReady: true, opm: 10 }, { t: '2', op: [1, 2, 3], evE: 3 }] };
      D.corpPerShortHold(d, 'test');
      out = d.companies;""")
    assert got[0] == {"t": "1", "perShort": 1, "rev": [None] * 3, "op": [None] * 3, "ni": [None] * 3, "dcfReady": False, "opm": 10}, got
    assert got[1] == {"t": "2", "op": [1, 2, 3], "evE": 3}, got


# ── #310 리뷰 S1: 줄 4c 는 화면마다 한 번 — 그 종목을 가진 사람의 회사 요약 · 왜 움직였나 · 포트폴리오 줄 (상태 줄 + 펼친 규칙) ──
# 요약: 타일 앞 (또는 내 기준 카드) 이 말하면 다시 볼 조건의 규칙 · 다 판 종목의 줄은 말하지 않아요. 그 둘이 말하지 않을 때만 첫 덩어리 하나가 말해요.
# 왜 움직였나: 판정 띠의 상태 줄이 말하면 내 규칙은 말하지 않아요. 포트폴리오 줄: 상태 줄이 말하니 펼친 규칙은 말하지 않아요 (펼친 화면은
# smoke_v2 scene_per_short_held). 규칙 줄 (영업이익 · ROE) 은 그대로 확인 못함으로 남아요.
HELD = """
const OP = { id: 'opDecline', kind: 'keep', check: 'checked', input: 'op', baseline: 100, since: 2024, op: [100, 90, 80], fy: 2024, fellBefore: false };
const ROE = { id: 'roeFloor', kind: 'keep', check: 'checked', input: 'roe', since: 2024, floor: 5 };
const BAND = { id: 'band', kind: 'band', check: 'checked', target: 1, bands: [0.75, 1.25, 1.4] };
const deckOf = (id, sold = false, keep = [OP, ROE]) => ({ id, name: '포트폴리오 ' + id, createdAt: '2026-10-01',
  holdings: [{ t: '005930', nk: '삼성전자', cls: 'kr', ind: null, kind: 'core', target: 1, plannedQty: 1,
    rules: [...keep, { id: 'audit', kind: 'sell', check: 'pending' }, BAND] }],
  purchases: [{ t: '005930', date: '2026-10-01', qty: 1, price: 1000, ccy: 'KRW' }],
  sales: sold ? [{ t: '005930', date: '2026-10-02', qty: 1, price: 1000, ccy: 'KRW' }] : [] });
const storeOf = (decks) => ({ data: { v: 1, decks, notes: {}, assume: {} }, writable: false });
const fresh = (L) => { L.corp.publishedAt = new Date().toISOString(); L.data.publishedAt = L.corp.publishedAt; return L; };
const sec = (html, tag) => { const i = html.indexOf('data-ui-v2="' + tag + '"'); return i < 0 ? '' : html.slice(i); };
const inMemo = (html) => count(sec(html, 'co-memo-rules'), L4);
"""


def test_2_0_summary_says_line_4c_once_for_a_holder():
    got = run(HELD + """
      const one = (L, decks) => { fresh(L); const ST = storeOf(decks); const ev = RU.evaluateAll(ST.data.decks, RU.todayCtx(L));
        const html = pageWith(L, '005930', ST);
        return { ok: ev.ok, status: ev.ok ? ev.decks.map((d) => d.holdings.map((x) => x.status + ':' + x.qty).join(',')).join('|') : null,
          line: count(html, L4), tiles: ui(html, 'per-short'), memo: inMemo(html), memoRules: raw(html, 'data-ui-v2="co-memo-rules"'),
          op: count(sec(html, 'co-memo-rules'), C2.plan.rules.opProfit), sold: raw(html, 'data-ui-v2="sold-out-fails"') }; };
      const raw = (html, s) => html.split(s).length - 1;
      const SH = () => LOAD('005930', SHORT, SHORTC);
      out = { one: one(SH(), [deckOf('d1')]), two: one(SH(), [deckOf('d1'), deckOf('d2')]), sold: one(SH(), [deckOf('d1', true), deckOf('d2')]),
        soldOnly: one(SH(), [deckOf('d1', true)]),
        cur: one(LOAD('005930', SHORT, (o) => { SHORTC(o); o.stmtCur = 'USD'; }), [deckOf('d1'), deckOf('d2')]),
        roe: one(SH(), [deckOf('d1', false, [ROE])]),                                   // #307 의 ROE 규칙만 (같은 길)
        roeCur: one(LOAD('005930', SHORT, (o) => { SHORTC(o); o.stmtCur = 'USD'; }), [deckOf('d1', false, [ROE]), deckOf('d2', false, [ROE])]),
        plain: one(LOAD('005930', () => {}, PLAIN), [deckOf('d1')]) };""")
    one, two, sold, so, cur, plain, roe, rc = (got[k] for k in ("one", "two", "sold", "soldOnly", "cur", "plain", "roe", "roeCur"))
    # 12-31 아침 소식 질문 4 의 안 b (12시간 규칙): 줄 4c 로 비운 ROE · 영업이익 규칙은 확인하지 못한 것 — 확인 필요가 아니라 상태가 없어요 (할 일 없음)
    assert one["ok"] and one["status"] == "none:1", got
    # 타일 앞에 한 번 · 다시 볼 조건의 규칙 (영업이익 줄은 그대로) 에는 없어요 (고치기 전: 2 · 두 포트폴리오면 3)
    assert one["line"] == 1 and one["tiles"] == 1 and one["memo"] == 0 and one["memoRules"] == 1 and one["op"] >= 1, got
    assert two["line"] == 1 and two["tiles"] == 1 and two["memo"] == 0 and two["op"] >= 2, got
    # 다 판 종목 (0주): 확인하지 못한 규칙은 어긋난 규칙이 아니어서 다 판 종목의 줄이 없어요 (안 b 전: 그 줄이 확인 필요로 나왔어요) · 줄 4c 는 타일 앞 한 번
    assert sold["status"] == "|none:1" and sold["sold"] == 0 and sold["line"] == 1 and sold["memo"] == 0, got
    assert so["status"] == "" and so["sold"] == 0 and so["line"] == 1 and so["tiles"] == 1, got
    # 타일 앞 · 내 기준 카드가 말하지 않는 회사 (재무제표가 원화가 아니에요: 그 줄이 먼저) — 첫 포트폴리오의 규칙 하나가 한 번 말해요 (빠지지 않아요)
    assert cur["tiles"] == 0 and cur["line"] == 1 and cur["memo"] == 1, got
    assert roe["status"] == "none:1" and roe["line"] == 1 and roe["memo"] == 0 and rc["tiles"] == 0 and rc["line"] == 1 and rc["memo"] == 1, got
    assert plain["line"] == 0, got


def test_the_holding_blocks_leave_line_4c_out_only_where_the_screen_says_it():
    got = run(HELD + """
      const L = fresh(LOAD('005930', SHORT, SHORTC)); const ST = storeOf([deckOf('d1')]);
      const ev = RU.evaluateAll(ST.data.decks, RU.todayCtx(L)); const x = ev.decks[0].holdings[0]; const names = new Map();
      const n = (el) => count(renderToStaticMarkup(el), L4);
      const P = fresh(LOAD('005930', () => {}, PLAIN)); const px = RU.evaluateAll(ST.data.decks, RU.todayCtx(P)).decks[0].holdings[0];
      out = { said: DY.shortLineIn(x), rule: (DY.shortRuleOf(x) || {}).id || null, plainSaid: DY.shortLineIn(px), plainRule: DY.shortRuleOf(px),
        rules: n(h(DY.HoldingRules, { x, names })), rulesSaid: n(h(DY.HoldingRules, { x, names, shortSaid: true })),
        lines: n(h(DY.StatusLines, { x, names })), linesSaid: n(h(DY.StatusLines, { x, names, shortSaid: true })),
        row: n(h(DY.HoldingRow, { title: '삼성전자', x, names, onConfirm() {} })),
        roeRules: (() => { const ev2 = RU.evaluateAll([deckOf('d1', false, [ROE])], RU.todayCtx(L)); const y = ev2.decks[0].holdings[0];
          return { said: DY.shortLineIn(y), rule: (DY.shortRuleOf(y) || {}).id || null, open: n(h(DY.HoldingRules, { x: y, names, shortSaid: DY.shortLineIn(y) })),
            alone: n(h(DY.HoldingRules, { x: y, names })) }; })(),
        rowsLeft: count(renderToStaticMarkup(h(DY.HoldingRules, { x, names, shortSaid: true })), C2.plan.rules.opProfit) };""")
    assert got["said"] is True and got["rule"] == "opDecline" and got["plainSaid"] is False and got["plainRule"] is None, got
    assert got["rules"] == 1 and got["rulesSaid"] == 0 and got["rowsLeft"] >= 1, got      # 줄은 빠져도 영업이익 규칙 줄은 남아요
    assert got["lines"] == 1 and got["linesSaid"] == 0, got
    assert got["row"] == 1, got                                                              # 닫힌 줄: 상태 줄의 한 번
    r = got["roeRules"]                                                                      # #307 의 ROE 규칙만: 같은 길
    assert r["said"] is True and r["rule"] == "roeFloor" and r["open"] == 0 and r["alone"] == 1, got


# 왜 움직였나 (why.jsx) 는 위 묶음에 없어서, 같은 모듈에 why.jsx 를 더한 묶음을 따로 만들어요.
_WB = {}


def why_bundle_dir():
    if "p" not in _WB:
        tmp = tempfile.mkdtemp(prefix="baepsae-shortwhy-")
        entry = os.path.join(tmp, "entry.js")
        mods = {**NG.MODS, "W": "src/v2/why.jsx"}
        with open(entry, "w", encoding="utf-8") as f:
            f.write("".join(f"export * as {k} from {json.dumps(os.path.join(NG.ROOT, v))};\n" for k, v in mods.items()))
        exe = os.path.join(NG.ROOT, "node_modules", ".bin", "esbuild")
        r = subprocess.run([exe, entry, "--bundle", "--format=esm", "--platform=node", "--jsx=automatic", "--loader:.js=jsx",
                            "--charset=utf8", f"--outfile={tmp}/b.mjs", "--log-level=error",
                            "--external:react", "--external:react-dom"], cwd=NG.ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        os.symlink(os.path.join(NG.ROOT, "node_modules"), os.path.join(tmp, "node_modules"))
        _WB["p"] = tmp
    return _WB["p"]


@pytest.fixture(autouse=True, scope="module")
def cleanup_why():
    yield
    if "p" in _WB:
        shutil.rmtree(_WB.pop("p"), ignore_errors=True)


def run_why(body):
    code = NG.HARNESS + "const { W } = B;\n" + SHAPE + HELD + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=why_bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=why_bundle_dir(), capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_why_it_moved_says_line_4c_once():
    got = run_why("""
      const one = (L, decks, deckId = 'd1') => { fresh(L); L.byT.get('005930').d1 = -6.2;
        const html = renderToStaticMarkup(h(W.Why, { load: L, store: storeOf(decks), setStoreData() {}, target: { deckId, t: '005930' }, onBack() {}, pad: 0 }));
        return { line: count(html, L4), verdict: count(sec(html, 'why-verdict').split('data-ui-v2="why-rules"')[0], L4), rules: count(sec(html, 'why-rules'), L4),
          op: count(sec(html, 'why-rules'), C2.plan.rules.opProfit), rendered: html.includes('data-ui-v2="why-verdict"') }; };
      out = { held: one(LOAD('005930', SHORT, SHORTC), [deckOf('d1')]), plain: one(LOAD('005930', () => {}, PLAIN), [deckOf('d1')]) };""")
    held, plain = got["held"], got["plain"]
    # 한 번 (고치기 전: 2). 12-31 아침 소식 질문 4 의 안 b: 할 일 없음이라 판정 띠에 상태 줄이 없고, 내 규칙의 첫 확인하지 못한 줄이 말해요
    # (안 b 전: 판정 띠 (확인 필요) 의 상태 줄)
    assert held["rendered"] and held["line"] == 1 and held["verdict"] == 0 and held["rules"] == 1 and held["op"] >= 1, got
    assert plain["rendered"] and plain["line"] == 0, got


# ── #310 리뷰 S4: 짧은 회계기간 회사의 3년 연속 순손실 검사는 켜졌든 꺼졌든 돌리지 않은 것 — 2.0 재무 경고에 「3년 연속 적자 아님」 칩이 없고
# 「4가지 중 1가지는 필요한 자료가 없어서 확인하지 못했어요.」 (다른 검사가 못 돌았을 때와 같은 줄) 가 나와요. 줄 4a 때의 파일은 읽을 때 같게 (perShortHold).
def test_the_warn_card_of_a_short_period_company_claims_no_three_year_check():
    got = run("""
      const RAN = (o) => { delete o.fl; o.flRan = ['cr', 'icr', 'l3', 'imp']; o.flSrc = { icr: 'is' }; };
      const one = (L) => { const html = page(L, '005930'); const w = sec0(html);
        return { l3chip: count(w, C2.co.warn.chips.l3), crChip: count(w, C2.co.warn.chips.cr), none: count(w, C2.co.warn.none),
          partial: count(w, C2.co.warn.nonePartial), cnt: count(w, C2.co.warn.uncheckedN.replace('{k}', '1')), dash: count(w, '–') }; };
      const sec0 = (html) => { const i = html.indexOf('data-ui-v2="co-warn"'); if (i < 0) return ''; const j = html.indexOf('data-ui-v2="co-fit"', i);
        return html.slice(i, j < 0 ? undefined : j); };
      const old = LOAD('005930', SHORT, (o) => { SHORT4A(o); RAN(o); }); const held = RP.perShortHold(old.corp.companies);
      out = { short: one(LOAD('005930', SHORT, (o) => { RAN(o); SHORTC(o); })), old: one(old), held,
        plain: one(LOAD('005930', () => {}, (o) => { PLAIN(o); RAN(o); })) };""")
    p = got["plain"]
    assert p["l3chip"] == 1 and p["none"] == 1 and p["partial"] == 0 and p["cnt"] == 0, got      # 표시가 없으면 네 검사가 다 돌았어요
    assert got["held"] == ["005930"], got
    for k in ("short", "old"):
        g = got[k]
        # 「3년 연속 적자 아님」 칩 없음 · '확인한 재무 경고 신호는 없어요' 와 다른 칩 · 못 돈 검사 한 가지를 그 줄로 · '–' 만 남은 칸 없음
        assert g["l3chip"] == 0 and g["partial"] == 1 and g["none"] == g["partial"] and g["crChip"] == 1 and g["cnt"] == 1 and g["dash"] == 0, (k, got)


# #310 리뷰 S4 의 다른 모양 (338100 NH프라임리츠: 이자 비용 줄이 없어 이자보상배율만 못 돌았던 회사): 예전에는 「…유동비율, 3년 연속 순손실, 자본잠식은
# 최근 공시로 확인했어요.」 (PR #68 의 줄) 가 3년 연속 순손실을 확인했다고 말했어요. 이제 그 줄 대신 유동비율 · 자본잠식 칩과 「4가지 중 2가지는…」.
def test_a_short_period_company_without_an_interest_line_never_says_the_three_year_check_ran():
    got = run("""
      const IE = (o) => { delete o.fl; o.flRan = ['cr', 'l3', 'imp']; o.flWhy = { icr: 'ie' }; delete o.flSrc; };
      const one = (L) => { const html = page(L, '005930'); const i = html.indexOf('data-ui-v2="co-warn"'); const j = html.indexOf('data-ui-v2="co-fit"', i);
        const w = i < 0 ? '' : html.slice(i, j < 0 ? undefined : j);
        return { card: i >= 0, noIcr: count(w, C2.co.warn.noneSubNoIcr), partial: count(w, C2.co.warn.nonePartial), l3chip: count(w, C2.co.warn.chips.l3),
          cr: count(w, C2.co.warn.chips.cr), imp: count(w, C2.co.warn.chips.imp), two: count(w, C2.co.warn.uncheckedN.replace('{k}', '2')) }; };
      const old = LOAD('005930', SHORT, (o) => { SHORT4A(o); IE(o); }); RP.perShortHold(old.corp.companies);
      out = { short: one(LOAD('005930', SHORT, (o) => { IE(o); SHORTC(o); })), old: one(old), plain: one(LOAD('005930', () => {}, (o) => { PLAIN(o); IE(o); })) };""")
    p = got["plain"]
    assert p["card"] and p["noIcr"] == 1 and p["partial"] == 1 and p["two"] == 0, got           # 표시가 없으면 PR #68 의 줄 그대로
    for k in ("short", "old"):
        g = got[k]
        assert g["card"] and g["noIcr"] == 0 and g["partial"] == 1 and g["l3chip"] == 0 and g["cr"] == 1 and g["imp"] == 1 and g["two"] == 1, (k, got)
