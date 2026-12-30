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
