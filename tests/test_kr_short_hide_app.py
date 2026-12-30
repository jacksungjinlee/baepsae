# -*- coding: utf-8 -*-
"""짧은 회계기간 종목의 화면 (Jack, 2026-12-30 답 4 · 옵션 a · 줄 4a) — run in Node.

파이프라인 (tests/test_kr_short_hide.py) 이 PER · EPS · ROE · 매출 (corp.json rev) · 매출 증가율 (g3) · 수익성 점수 (qz) 를 비우고 perShort 1 을
단 회사: 그 숫자가 "–" 로 보일 곳에서 화면마다 줄 4a 한 번 (이미 있는 이유 줄 자리 · 칸마다가 아니에요), '고치는 중' 줄은 없어요. 수익성 ·
매출 순위에는 다른 빈 칸처럼 들어가지 않아요 (0 으로 매기지 않아요). 예전 앱은 기업분석 투자지표 · 기업 비교 표 밑 · 조건 검색 · 기업 찾기 목록
밑에 같은 줄 하나. 시험 데이터는 tests/fixtures/v2 의 삼성전자 줄을 파이프라인이 쓰는 모양으로 바꾼 것이에요 (실제 종목에 기대지 않아요).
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
LINE_4A = "보고서 하나에 담긴 기간이 1년보다 짧은데 1년 치로 계산하고 있었어요. 고치는 동안 매출과 PER, EPS, ROE를 비워 두었어요."   # Jack, 2026-12-30 (답 4 · 줄 4a), 글자 그대로
SHAPE = """
const SHORT = (s) => { for (const k of ['per', 'eps', 'roe', 'g3', 'qz']) delete s[k]; s.perShort = 1; };
const SHORTC = (o) => { for (const k of ['per', 'eps', 'roe', 'g3', 'qz']) o[k] = null; o.rev = [null, null, null]; o.perShort = 1;
  o.epsInHeld = { ni: o.ni[0], b: 'o', p: 'fy', sh: Math.round(o.shm * 1e6) }; delete o.epsIn; delete o.roeIn; };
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
    assert got == {"v2": LINE_4A, "old": LINE_4A}


def test_2_0_company_page_says_line_4a_once_per_screen_where_the_figures_are_blank():
    got = run("""
      const L = LOAD('005930', SHORT, SHORTC); const s = L.byT.get('005930'), co = L.coByT.get('005930');
      const T = tabs(L, '005930'), vmore = page(L, '005930', 'value-more');
      out = { kind: FX.epsLineKind(s), forS: FX.perShortFor(s), base: RP.epsBase(co, 0).basis,
        n: Object.fromEntries(Object.entries({ ...T, vmore }).map(([k, v]) => [k, count(v, L4)])),
        ui: ui(all(T) + vmore, 'per-short'), perBlank: (T.value.match(/data-blank="perShort"/g) || []).length,
        fixing: count(all(T) + vmore, C2.fix.eps.split('{date}')[0]), total: count(all(T) + vmore, C2.fix.total),
        na: count(all(T) + vmore, C2.fix.nioNa), dash: count(all(T) + vmore, C2.co.fit.dash),
        report: count(T.earn, C2.co.decomp.noReport), perRow: count(vmore, '주당순이익'), revDash: (T.more.match(/>–</g) || []).length };""")
    assert got["kind"] == "short" and got["forS"] is True and got["base"] == "o", got      # 영수증은 epsInHeld 로 그대로 (같은 기준)
    # 가치 탭 PER "–" 밑 · 실적 탭 (주가 분해 자리) · 실적 자세히 (매출 "–" 밑) · 가치 자세히: 각 한 번. 요약 · 배당 탭에는 비운 숫자가 없어요
    assert got["n"] == {"summary": 0, "earn": 1, "more": 1, "value": 1, "div": 0, "vmore": 1}, got
    assert got["ui"] == 3 and got["perBlank"] == 1, got          # EpsFixNote 셋 (가치 · 가치 자세히 · 실적 자세히) · 실적 탭은 주가 분해의 이유 자리
    assert got["fixing"] == 0 and got["total"] == 0 and got["na"] == 0 and got["dash"] == 0, got
    assert got["report"] == 0 and got["perRow"] == 0 and got["revDash"] >= 3, got          # '자료가 모자라' 가 아니에요 · PER 계산 줄 없음


def test_a_reit_shaped_company_says_line_4a_once_and_never_inside_the_cards_built_on_the_hidden_profit():
    # #307 review B1: a REIT as the next publish has it (owners' profit nio3 and cash3 kept, dcfReady, a payout), so the reverse DCF
    # (지금 가격이 가정하는 것), 직접 계산해 보기 and 배당성향 cards draw. Line 4a stays once per screen where PER · EPS · ROE · 매출 read
    # "–" (가치 · 가치 자세히), never a second time inside those cards, and not at all on the 배당 tab (no figure there reads "–").
    got = run("""
      const REIT = (o) => { SHORTC(o); o.nio3 = o.ni.slice(); o.cash3 = o.ni.slice(); o.dcfReady = true; };
      const L = LOAD('005930', SHORT, REIT); const s = L.byT.get('005930');
      const T = tabs(L, '005930'), vmore = page(L, '005930', 'value-more');
      const card = (html, tag) => { const i = html.indexOf('data-ui-v2="' + tag + '"'); if (i < 0) return null;   // the whole card (#307 round 2 S-A)
        const j = html.indexOf('</section>', i); return html.slice(i, j < 0 ? undefined : j); };
      const dcf = card(T.value, 'co-dcf'), calc = card(vmore, 'co-calc'), pay = card(T.div, 'co-payout');
      out = { fix: FX.epsFixFor(s), forS: FX.perShortFor(s), value: count(T.value, L4), vmore: count(vmore, L4), div: count(T.div, L4),
        drawn: [dcf != null, calc != null, pay != null], inside: [dcf, calc, pay].map((x) => x == null ? null : count(x, L4)) };""")
    assert got["fix"] is False and got["forS"] is True, got
    assert got["drawn"] == [True, True, True], got                    # the stand-in really draws the three cards (the blind spot B1 found)
    assert got["value"] == 1 and got["vmore"] == 1 and got["div"] == 0, got
    assert got["inside"] == [0, 0, 0], got


def test_the_same_company_without_the_mark_is_as_before():
    got = run("""
      const L = LOAD('005930', () => {}, PLAIN); const s = L.byT.get('005930');
      const T = tabs(L, '005930'), vmore = page(L, '005930', 'value-more');
      out = { kind: FX.epsLineKind(s), forS: FX.perShortFor(s), n: count(all(T) + vmore, L4), per: count(vmore, '주당순이익') };""")
    assert got == {"kind": "eps", "forS": False, "n": 0, "per": 1}, got


def test_the_fit_card_and_its_sheet_say_line_4a_for_a_blank_profit_or_growth_row():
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
    assert got["mine"] == 1 and got["dashMine"] == 0 and got["other"] == 0, got           # 내 기준 카드 밑에 한 번 · 일반 '–' 줄은 없어요
    assert got["said"] is True and got["notSaid"] is False and got["dashShown"] is False, got


def test_pick_receipts_compare_cell_and_the_roe_rule_say_line_4a():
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
    assert got["profit"] == {"text": "–", "note": LINE_4A, "blank": "perShort"}, got
    assert got["value"]["text"] != "–" and got["value"]["note"] is None, got                # 가치만 고른 점수는 그대로 매겨요
    assert got["reasons"] == [["missing", "roeFloor", True, False]] and got["views"] == [LINE_4A], got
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


def test_the_old_app_company_page_says_line_4a_once_without_the_no_data_captions():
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
# 표 (PER · ROE) 가 '–' 인 짧은 회계기간 종목이면 그 밑 줄 자리 (EpsFixLineLoaded, corp.json 을 받은 뒤) 에 줄 4a 한 번이에요.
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


def test_the_old_portfolio_line_state_says_line_4a_first_and_only_where_asked():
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


def test_the_old_portfolio_stock_row_passes_line_4a_to_its_one_line_place():
    """StockRow 는 펼친 종목의 줄 자리 하나 (EpsFixLineLoaded) 에 줄 4a 를 넘겨요: 이 종목이 비운 종목이거나, 같은 업종 표 (자세히 모드 · 두 곳 이상)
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
    assert row.count("FIX_PER_SHORT") == 1 and detail.count("FIX_PER_SHORT") == 2, "줄 4a 는 이 자리 하나 (가져오는 줄 하나)"
    # 같은 업종 표는 자세히 모드 · 두 곳 이상일 때만 그려요 (줄의 조건과 같아요)
    assert "{mode !== \"simple\" && peers.length > 1 && (" in row
