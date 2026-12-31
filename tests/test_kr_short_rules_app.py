# -*- coding: utf-8 -*-
"""짧은 회계기간 종목의 ROE · 영업이익 규칙 (12-31 아침 소식 질문 4 의 안 b · 12시간 규칙으로 만든 것, Jack 의 답을 기다려요) — run in Node.

줄 4c (Jack, 2026-12-30) 로 비운 ROE · 영업이익 규칙은 「확인하지 못했어요」: 확인 필요가 아니에요. 그 종목에 상태가 생기지 않아 홈에 할 일이 없고 추가로
넣을 돈에서 빠지지 않아요. 이유는 줄 4c 를 화면마다 한 번 (#310 과 같은 곳). 자동으로 확인할 자료가 아직 없는 규칙의 수에 들어가요. 바뀌는 것은 이 길
하나: 표시가 없는 종목의 빈 ROE · 영업이익, 공시 단위 확인이 막은 규칙은 예전처럼 확인 필요예요.
매수 계획: 표시가 있는 종목을 사면 두 규칙이 「아직 확인하지 못함」 (부채비율 규칙이 숫자 없이 들어가는 모양, check "pending") 으로 들어가고, 계획의 규칙
목록에는 줄 4c 가 이유로 한 번 나와요. 표시가 풀리면 영업이익 규칙은 산 해의 보고서부터 스스로 돌아요 (줄 4b). ROE 규칙의 기준선은 산 날의 ROE 의
절반인데 그 ROE 가 비어 있었으니 준비 중으로 남아요. 표시가 없는 종목 (음수 ROE · 다른 이유로 빈 영업이익) 은 예전처럼 규칙이 없어요.
시험 데이터는 tests/fixtures/v2 의 삼성전자 줄을 파이프라인이 쓰는 모양으로 바꾼 것이에요 (실제 종목에 기대지 않아요).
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
import test_kr_short_hide_app as SH  # noqa: E402  (the same shapes: SHORT · SHORTC · PLAIN · HELD)

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-shortrules-")
        entry = os.path.join(tmp, "entry.js")
        mods = {**NG.MODS, "W": "src/v2/why.jsx", "PL": "src/v2/plan.jsx", "TR": "src/v2/track.js"}
        with open(entry, "w", encoding="utf-8") as f:
            f.write("".join(f"export * as {k} from {json.dumps(os.path.join(NG.ROOT, v))};\n" for k, v in mods.items()))
        exe = os.path.join(NG.ROOT, "node_modules", ".bin", "esbuild")
        r = subprocess.run([exe, entry, "--bundle", "--format=esm", "--platform=node", "--jsx=automatic", "--loader:.js=jsx",
                            "--charset=utf8", f"--outfile={tmp}/b.mjs", "--log-level=error",
                            "--external:react", "--external:react-dom"], cwd=NG.ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        os.symlink(os.path.join(NG.ROOT, "node_modules"), os.path.join(tmp, "node_modules"))
        _B["p"] = tmp
    return _B["p"]


@pytest.fixture(autouse=True, scope="module")
def cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B.pop("p"), ignore_errors=True)


EXTRA = """
const { W, PL, TR } = B;
const UNK = C2.pfr.unknown;
const ctxOf = (L) => RU.todayCtx(fresh(L));
const SH_L = () => LOAD('005930', SHORT, SHORTC);
// 표시가 없는 같은 회사에서 ROE 나 영업이익만 빈 것 (다른 이유: 자료가 안 왔어요)
const NO_OP = () => LOAD('005930', () => {}, (o) => { PLAIN(o); o.op = [null, null, null]; });
const NO_ROE = () => LOAD('005930', (s) => { delete s.roe; }, PLAIN);
// 공시 단위 확인이 막은 짧은 회계기간 회사 (단위 줄이 먼저예요)
const UNIT_L = () => LOAD('005930', (s) => { SHORT(s); s.unitChk = ['roe']; }, (o) => { SHORTC(o); o.unitChk = ['op']; });
const view = (ev) => { const d = ev.decks[0]; const x = d.holdings[0];
  return { status: x.status, todo: d.todo, allTodo: ev.todo, notChecked: d.notChecked, ids: d.notCheckedIds.slice().sort(),
    levels: x.reasons.map((r) => [r.code, r.level, !!r.short, !!r.unit]),
    noNew: x.reasons.some((r) => RU.NO_NEW_MONEY.includes(r.level)) || x.noNewMoney, todoTs: [...TR.todayCounts([d]).todoTs],
    unk: x.rules.filter((r) => RU.shortUnchecked(r, x.unit)).map((r) => r.id),
    rules: x.rules.filter((r) => r.id === 'roeFloor' || r.id === 'opDecline').map((r) => [r.id, r.check, r.result, !!r.short]) }; };
const html = (x, shortSaid = false) => renderToStaticMarkup(h(DY.HoldingRules, { x, names: new Map(), shortSaid }));
const states = (s) => (s.match(/data-state="([a-z]+)"/g) || []).map((m) => m.slice(12, -1));
"""


def run(body):
    code = NG.HARNESS + SH.SHAPE + SH.HELD + EXTRA + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=bundle_dir(), capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_short_period_holding_is_not_checked_with_no_status_no_todo_and_no_skip():
    got = run("""
      const decks = [deckOf('d1')];
      out = { short: view(RU.evaluateAll(decks, ctxOf(SH_L()))), roeOnly: view(RU.evaluateAll([deckOf('d1', false, [ROE])], ctxOf(SH_L()))),
        opOnly: view(RU.evaluateAll([deckOf('d1', false, [OP])], ctxOf(SH_L()))) };""")
    s = got["short"]
    # 상태 없음 (할 일 없음) · 할 일 0 · 추가로 넣을 돈의 NO_NEW_MONEY 에 없음 (안 b 전: check · 1 · 확인 필요)
    assert s["status"] == "none" and s["todo"] == 0 and s["allTodo"] == 0 and s["todoTs"] == [] and s["noNew"] is False, got
    # 두 규칙의 이유는 하나 (줄 4c 한 번), level "none"
    assert [r for r in s["levels"] if r[2]] == [["missing", "none", True, False]], got
    assert s["unk"] == ["opDecline", "roeFloor"], got
    assert s["rules"] == [["opDecline", "checked", "missing", True], ["roeFloor", "checked", "missing", True]], got
    # 자동으로 확인할 자료가 아직 없는 규칙: 감사의견 (준비 중) + 확인하지 못한 두 규칙
    assert s["notChecked"] == 3 and s["ids"] == ["audit", "opDecline", "roeFloor"], got
    for k in ("roeOnly", "opOnly"):
        assert got[k]["status"] == "none" and got[k]["todo"] == 0 and got[k]["notChecked"] == 2, got


def test_every_other_missing_input_keeps_check_needed():
    got = run("""
      out = { noOp: view(RU.evaluateAll([deckOf('d1', false, [OP])], ctxOf(NO_OP()))),
        noRoe: view(RU.evaluateAll([deckOf('d1', false, [ROE])], ctxOf(NO_ROE()))),
        unit: view(RU.evaluateAll([deckOf('d1')], ctxOf(UNIT_L()))) };""")
    for k in ("noOp", "noRoe"):
        g = got[k]
        # 표시가 없는 회사에서 빈 영업이익 · ROE: 확인 필요 · 할 일 1 · 새 돈에서 빠짐 · 확인하지 못한 규칙이 아니에요
        assert g["status"] == "check" and g["todo"] == 1 and g["todoTs"] == ["005930"] and g["noNew"] is True, got
        assert g["unk"] == [] and g["notChecked"] == 1 and not any(r[2] for r in g["levels"]), got
    u = got["unit"]
    # 공시 단위 확인이 막은 규칙: 단위 줄의 확인 필요 그대로 (줄 4c 의 확인하지 못함이 아니에요)
    assert u["status"] == "check" and u["todo"] == 1 and u["noNew"] is True and u["unk"] == [], got
    assert [r for r in u["levels"] if r[3]] == [["missing", "check", False, True]] and not any(r[2] for r in u["levels"]), got


def test_add_money_buys_a_short_period_holding_and_skips_a_plain_missing_one():
    got = run("""
      const two = (L) => { const ev = RU.evaluateAll([deckOf('d1')], ctxOf(L)); const m = TR.addMoney(ev.decks[0], 5000000);
        return { ok: m.ok, skipped: m.skipped || [], eligible: m.eligible || [] }; };
      out = { short: two(SH_L()), plain: two(NO_OP()) };""")
    assert got["short"]["ok"] and not any(x["why"] in ("check", "broken") for x in got["short"]["skipped"]), got
    assert "005930" in got["short"]["eligible"], got
    assert got["plain"]["ok"] and {"t": "005930", "why": "check"} in got["plain"]["skipped"], got


def test_a_sold_out_kept_holding_does_not_fail_on_a_not_checked_rule():
    got = run("""
      const one = (L) => { const ctx = ctxOf(L); const deck = deckOf('d1', true);
        const x = RU.evaluateHolding(deck.holdings[0], deck, ctx, { ok: false, missing: [] }, 0);
        const ev = RU.evaluateAll([deck], ctx);
        return { qty: x.qty, fails: x.soldOutFails, listed: ev.decks[0].holdings.map((y) => y.t) }; };
      out = { short: one(SH_L()), plain: one(NO_OP()), unit: one(UNIT_L()) };""")
    # 다 판 종목 (0주): 확인하지 못한 규칙은 어긋난 규칙이 아니어서 "off" 처럼 읽어요 (줄 없음) · 표시가 없는 회사의 빈 영업이익은 예전처럼 어긋나요
    assert got["short"] == {"qty": 0, "fails": False, "listed": []}, got
    assert got["plain"]["qty"] == 0 and got["plain"]["fails"] is True and got["plain"]["listed"] == ["005930"], got
    # 공시 단위 확인이 막은 규칙은 다 판 종목에서도 예전처럼 어긋나요 (그 종목의 이유와 같은 읽기)
    assert got["unit"]["fails"] is True and got["unit"]["listed"] == ["005930"], got


def test_the_rule_rows_say_not_checked_with_line_4c_once():
    got = run("""
      const ev = RU.evaluateAll([deckOf('d1')], ctxOf(SH_L())); const x = ev.decks[0].holdings[0];
      const p = RU.evaluateAll([deckOf('d1', false, [OP])], ctxOf(NO_OP())).decks[0].holdings[0];
      const a = html(x), b = html(x, true), c = html(p);
      out = { a: { l4: count(a, L4), unk: count(a, UNK), st: states(a), chk: count(a, C2.daily.check), miss: count(a, '받지 못해') },
        b: { l4: count(b, L4), unk: count(b, UNK), st: states(b) },
        plain: { l4: count(c, L4), unk: count(c, UNK), st: states(c), miss: count(c, '받지 못해') },
        lines: count(renderToStaticMarkup(h(DY.StatusLines, { x, names: new Map() })), L4) };""")
    a, b, p = got["a"], got["b"], got["plain"]
    # 첫 줄은 줄 4c (확인하지 못했어요 자리), 둘째 줄은 확인하지 못했어요 · 두 줄 모두 "unknown" · 확인 필요 칩 · 받지 못해 줄 없음
    assert a["l4"] == 1 and a["unk"] == 1 and a["st"].count("unknown") == 2 and "watch" not in a["st"], got
    assert a["chk"] == 0 and a["miss"] == 0, got
    # 화면이 이미 말했으면 (상태 줄) 두 줄 다 확인하지 못했어요
    assert b["l4"] == 0 and b["unk"] == 2 and b["st"].count("unknown") == 2, got
    # 표시가 없는 회사의 빈 영업이익: 예전 그대로 (지켜봐요 아이콘 · 받지 못해 줄)
    assert p["l4"] == 0 and p["unk"] == 0 and "watch" in p["st"] and "unknown" not in p["st"] and p["miss"] == 1, got
    assert got["lines"] == 1, got


def test_why_it_moved_counts_the_not_checked_rules():
    got = run("""
      const one = (L) => { fresh(L); L.byT.get('005930').d1 = -6.2;
        const markup = renderToStaticMarkup(h(W.Why, { load: L, store: storeOf([deckOf('d1')]), setStoreData() {}, target: { deckId: 'd1', t: '005930' }, onBack() {}, pad: 0 }));
        const i = markup.indexOf('data-ui-v2="why-not-checked"');
        return { nc: i < 0 ? null : text(markup.slice(markup.indexOf('>', i) + 1, markup.indexOf('</span>', i))).trim(), check: count(markup, C2.daily.check) }; };
      out = { short: one(SH_L()), plain: one(LOAD('005930', () => {}, PLAIN)), n3: C2.daily.notChecked.replace('{n}', '3'), n1: C2.daily.notChecked.replace('{n}', '1') };""")
    assert got["short"]["nc"] == got["n3"], got           # 감사의견 + 확인하지 못한 두 규칙
    assert got["plain"]["nc"] == got["n1"], got           # 감사의견만 (예전 그대로)


def test_a_purchase_of_a_marked_stock_gets_both_rules_as_not_checked_yet():
    got = run("""
      const book = (L, points) => { const s = L.byT.get('005930'), co = L.coByT.get('005930');
        return E.ruleBook(s, co, points, 0.2).filter((r) => r.id === 'roeFloor' || r.id === 'opDecline' || r.id === 'debtCeiling'); };
      const P = { profit: 3, stable: 3 };
      const fy = (L) => E.fyOf(L.byT.get('005930'), L.coByT.get('005930'));
      const NEG = () => LOAD('005930', (s) => { s.roe = -4.2; }, PLAIN);
      out = { short: book(SH_L(), P), shortNoProfit: book(SH_L(), { stable: 3 }), plain: book(LOAD('005930', () => {}, PLAIN), P),
        noOp: book(NO_OP(), P), noRoe: book(NO_ROE(), P), neg: book(NEG(), P), fy: fy(SH_L()),
        debtPending: E.ruleBook({ ...SH_L().byT.get('005930'), debt: null }, SH_L().coByT.get('005930'), P, 0.2).find((r) => r.id === 'debtCeiling') };""")
    fy = got["fy"]
    assert isinstance(fy, int), got
    slots = {r["id"]: r for r in got["short"] if r["check"] == "pending" and r.get("perShort") == 1}
    # 부채비율 규칙이 숫자 없이 들어가는 모양 (check "pending") + perShort 1 · 산 보고서의 해 (since)
    assert got["debtPending"] == {"id": "debtCeiling", "kind": "keep", "check": "pending"}, got
    assert slots["roeFloor"] == {"id": "roeFloor", "kind": "keep", "check": "pending", "since": fy, "perShort": 1}, got
    assert slots["opDecline"] == {"id": "opDecline", "kind": "keep", "check": "pending", "since": fy, "perShort": 1}, got
    # 수익성 점수가 없으면 ROE 규칙은 원래도 없어요 (영업이익 규칙만)
    assert [r["id"] for r in got["shortNoProfit"] if r.get("perShort") == 1] == ["opDecline"], got
    # 표시가 없는 종목: 예전 그대로 — 숫자가 있으면 checked, 빈 영업이익 · 빈 ROE · 음수 ROE 는 규칙 없음 (자리도 없음)
    assert {r["id"]: r["check"] for r in got["plain"]} == {"debtCeiling": "checked", "roeFloor": "checked", "opDecline": "checked"}, got
    for k, gone in (("noOp", "opDecline"), ("noRoe", "roeFloor"), ("neg", "roeFloor")):
        assert gone not in [r["id"] for r in got[k]] and not any(r.get("perShort") for r in got[k]), (k, got)


def test_the_plan_rule_list_says_line_4c_once_for_the_two_not_checked_rules():
    got = run("""
      const list = (L) => { const s = L.byT.get('005930'), co = L.coByT.get('005930');
        const rules = E.ruleBook(s, co, { profit: 3, stable: 3 }, 0.2);
        const m = renderToStaticMarkup(h(PL.RuleList, { rules, name: '삼성전자', s, co }));
        const rows = m.split('data-ui-v2="rule-line"').slice(1);
        const row = (nm) => { const r = rows.find((x) => text(x).includes(nm)); return r ? { pending: r.includes('data-check="pending"'), l4: count(r, L4), chip: count(r, C2.app.pending), generic: count(r, C2.app.notChecked) } : null; };
        return { l4: count(m, L4), roe: row(C2.plan.rules.roe), op: row(C2.plan.rules.opProfit) }; };
      out = { short: list(SH_L()), plain: list(LOAD('005930', () => {}, PLAIN)), noOp: list(NO_OP()) };""")
    s = got["short"]
    assert s["l4"] == 1, got                                                   # 줄 4c 는 목록에 한 번
    assert s["roe"]["pending"] and s["op"]["pending"] and s["roe"]["chip"] == 1 and s["op"]["chip"] == 1, got
    assert s["roe"]["l4"] + s["op"]["l4"] == 1 and s["roe"]["generic"] + s["op"]["generic"] == 1, got
    p = got["plain"]
    assert p["l4"] == 0 and not p["roe"]["pending"] and not p["op"]["pending"], got
    assert got["noOp"]["l4"] == 0 and got["noOp"]["op"] is None, got         # 다른 이유로 빈 영업이익: 예전처럼 규칙 없음


def test_a_not_checked_rule_saved_at_purchase_works_once_the_mark_is_gone():
    got = run("""
      const fy = E.fyOf(SH_L().byT.get('005930'), SH_L().coByT.get('005930'));
      const SLOTS = [{ id: 'opDecline', kind: 'keep', check: 'pending', since: fy, perShort: 1 }, { id: 'roeFloor', kind: 'keep', check: 'pending', since: fy, perShort: 1 }];
      const one = (L) => { const ev = RU.evaluateAll([deckOf('d1', false, SLOTS)], ctxOf(L)); const d = ev.decks[0]; const x = d.holdings[0];
        const m = html(x);
        return { status: x.status, todo: d.todo, notChecked: d.notChecked, l4: count(m, L4), st: states(m),
          rules: x.rules.filter((r) => r.id === 'roeFloor' || r.id === 'opDecline').map((r) => [r.id, r.check, r.result, !!r.short, !!r.slot]) }; };
      // 표시가 풀리고 숫자가 돌아온 파일 (같은 해의 보고서 · 그다음 해의 보고서)
      const BACK = (later) => LOAD('005930', (s) => { if (later) s.fy = fy + 1; }, (o) => { PLAIN(o); if (later) { o.fy = fy + 1; o.op = [70, 80, 90]; } });
      out = { marked: one(SH_L()), back: one(BACK(false)), later: one(BACK(true)), plainOld: (() => {
        const ev = RU.evaluateAll([deckOf('d1', false, [{ id: 'opDecline', kind: 'keep', check: 'pending' }])], ctxOf(BACK(true)));
        return ev.decks[0].holdings[0].rules.filter((r) => r.id === 'opDecline').map((r) => [r.check, r.result]); })() };""")
    m = got["marked"]
    # 표시가 있는 동안: 표시 전에 저장된 규칙과 같아요 (확인하지 못했어요 · 줄 4c 한 번 · 상태 없음)
    assert m["status"] == "none" and m["todo"] == 0 and m["l4"] == 1 and m["st"].count("unknown") == 2, got
    assert m["rules"] == [["opDecline", "checked", "missing", True, False], ["roeFloor", "checked", "missing", True, False]], got
    b = got["back"]
    # 표시가 풀리면 영업이익 규칙은 산 해의 보고서부터 스스로 돌아요 (같은 해: 새로 비교할 것 없음 · ok)
    assert b["rules"][0] == ["opDecline", "checked", "ok", False, False], got
    # ROE 규칙은 기준선 (산 날 ROE 의 절반) 이 없어 준비 중으로 남아요 (규칙 목록에 준비 중 줄로 보여요)
    assert b["rules"][1] == ["roeFloor", "pending", "pending", False, True] and b["l4"] == 0, got
    lt = got["later"]
    # 그다음 해의 보고서에서 2년 연속 줄었으면 지켜봐요 (산 뒤 숫자가 있던 규칙과 같아요)
    assert lt["rules"][0] == ["opDecline", "checked", "fail", False, False] and lt["status"] == "watch", got
    # 표시 없이 저장된 다른 준비 중 규칙은 예전처럼 돌지 않아요 (perShort 1 인 자리만)
    assert got["plainOld"] == [["pending", "pending"]], got


def test_the_state_icon_and_note_colour_of_a_not_checked_row():
    ui = open(os.path.join(NG.ROOT, "src/v2/ui.jsx"), encoding="utf-8").read()
    assert 'unknown: { name: "dot", tone: "off", bg: COLOR.neutralBg }' in ui
    assert 'state === "unknown" ? COLOR.text2 : COLOR.watch' in ui
    got = run("""
      const ev = RU.evaluateAll([deckOf('d1')], ctxOf(SH_L())); const m = html(ev.decks[0].holdings[0]);
      const rows = m.split('data-ui-v2="rule-line"').slice(1).filter((r) => r.includes('data-state="unknown"'));
      out = { n: rows.length, icons: rows.map((r) => (r.match(/data-icon="([a-z]+)"/) || [])[1]), watchNote: rows.some((r) => r.includes('var(--bs-watch,')) };""")
    assert got["n"] == 2 and got["icons"] == ["dot", "dot"] and got["watchNote"] is False, got


# ── #318 리뷰 S1 (안 a): 다 판 종목 (0주) 을 비중 줄로 읽을 때 (다른 종목을 가졌을 때: rules.SOLD_OUT_BANDS "own") ──
# 확인하지 못한 두 규칙은 어긋난 규칙이 아니어서 비중 줄 (먼저 사요 · 추가로 넣을 돈) 은 안 b 그대로예요. 그래도 그 줄은 줄 4c 를 한 번 말하고, 두 규칙은
# 자동으로 확인할 자료가 아직 없는 규칙의 수에 들어가요 (가진 종목처럼). 표시가 없는 회사의 빈 영업이익 · 공시 단위 확인이 막은 규칙은 예전처럼 어긋나요.
SOLD_TWO = """
const B5 = { ...BAND, target: 0.5, bands: [0.375, 0.625, 0.7] };
const SOLD_TWO = { id: 'd2', name: 'p2', createdAt: '2026-10-01',
  holdings: [{ t: '005930', nk: '삼성전자', cls: 'kr', ind: null, kind: 'core', target: 0.5, plannedQty: 10, rules: [OP, ROE, { id: 'audit', kind: 'sell', check: 'pending' }, B5] },
             { t: '000660', nk: 'SK하이닉스', cls: 'kr', ind: null, kind: 'core', target: 0.5, plannedQty: 10, rules: [B5] }],
  purchases: [{ t: '005930', date: '2026-10-01', qty: 10, price: 1000, ccy: 'KRW' }, { t: '000660', date: '2026-10-01', qty: 10, price: 1000, ccy: 'KRW' }],
  sales: [{ t: '005930', date: '2026-10-02', qty: 10, price: 1000, ccy: 'KRW' }] };
const soldView = (L) => { const ev = RU.evaluateAll([SOLD_TWO], ctxOf(L)); const d = ev.decks[0]; const x = d.holdings.find((y) => y.t === '005930');
  const m = TR.addMoney(d, 100000000);
  const row = renderToStaticMarkup(h(DY.HoldingRow, { title: '삼성전자', x, names: new Map(), t: '005930' }));
  const opened = html(x, DY.shortLineIn(x));
  return { qty: x.qty, status: x.status, fails: !!x.soldOutFails, noNew: x.noNewMoney, zeroOwn: d.zeroOwn || [],
    levels: x.reasons.map((r) => [r.code, r.level, !!r.short, !!r.unit]), unk: x.rules.filter((r) => RU.shortUnchecked(r, x.unit)).map((r) => r.id),
    rowL4: count(row, L4), openedL4: count(opened, L4), openedUnk: count(opened, UNK), openedSt: states(opened),
    nc: d.notChecked, ids: d.notCheckedIds.slice().sort(), allNc: ev.notChecked, todo: d.todo,
    buys: m.buys.map((b) => [b.t, b.shares > 0]) }; };
"""


def test_a_sold_out_kept_holding_read_on_its_band_says_line_4c_once_and_counts_its_not_checked_rules():
    got = run(SOLD_TWO + """
      out = { short: soldView(SH_L()), plain: soldView(NO_OP()), unit: soldView(UNIT_L()) };""")
    s = got["short"]
    # 비중 줄은 안 b 그대로: 0주 · 그 비중으로 먼저 사요 · 새 돈에서 빠지지 않고 추가로 넣을 돈이 먼저 사요 (어긋난 규칙이 아니에요)
    assert s["qty"] == 0 and s["fails"] is False and s["status"] == "low" and s["noNew"] is False and s["zeroOwn"] == ["005930"], got
    assert s["buys"] and s["buys"][0] == ["005930", True], got
    # 그 줄의 이유: 비중 + 줄 4c 하나 (level "none": 상태를 바꾸지 않아요) · 할 일 0
    assert s["levels"] == [["band", "low", False, False], ["missing", "none", True, False]] and s["todo"] == 0, got
    assert s["unk"] == ["opDecline", "roeFloor"], got
    # 포트폴리오 줄에 줄 4c 한 번 (상태 줄) · 펼친 규칙의 두 줄은 확인하지 못했어요 (줄 4c 는 다시 말하지 않아요)
    assert s["rowL4"] == 1 and s["openedL4"] == 0 and s["openedUnk"] == 2 and s["openedSt"].count("unknown") == 2, got
    # 자동으로 확인할 자료가 아직 없는 규칙: 확인하지 못한 두 규칙 (다 판 종목의 준비 중 감사의견은 예전처럼 세지 않아요) · 홈의 수도 같아요
    assert s["nc"] == 2 and s["ids"] == ["opDecline", "roeFloor"] and s["allNc"] == 2, got
    # 표시가 없는 회사의 빈 영업이익 · 공시 단위 확인이 막은 규칙: 다 판 종목은 예전처럼 어긋나요 (비중을 읽지 않고 · 새 돈 없음 · 사지 않아요)
    for k in ("plain", "unit"):
        g = got[k]
        assert g["fails"] is True and g["status"] == "none" and g["noNew"] is True and g["unk"] == [] and g["nc"] == 0, (k, got)
        assert "005930" not in [b[0] for b in g["buys"]] and not any(r[2] and not r[3] for r in g["levels"]), (k, got)


# ── #318 리뷰 S2: 비중 규칙이 없는 규칙 모음 (손으로 만든 파일) 에서 확인한 규칙이 하나도 없으면 확인 필요 — 확인하지 못한 두 규칙도 확인한 게 아니에요 ──
def test_a_book_of_only_not_checked_rules_is_check_needed_never_nothing_to_do():
    got = run("""
      const BANDLESS = (keep) => ({ id: 'd9', name: 'p', createdAt: '2026-10-01',
        holdings: [{ t: '005930', nk: '삼성전자', cls: 'kr', ind: null, kind: 'core', target: 1, plannedQty: 1, rules: [...keep, { id: 'audit', kind: 'sell', check: 'pending' }] }],
        purchases: [{ t: '005930', date: '2026-10-01', qty: 1, price: 1000, ccy: 'KRW' }], sales: [] });
      const DEBT = { id: 'debtCeiling', kind: 'keep', check: 'checked', input: 'debt', since: 2024, limit: 1000 };
      const one = (keep) => { const ev = RU.evaluateAll([BANDLESS(keep)], ctxOf(SH_L())); const d = ev.decks[0]; const x = d.holdings[0];
        return { status: x.status, todo: d.todo, codes: x.reasons.map((r) => r.code + ':' + r.level + (r.short ? ':s' : '')),
          debt: (x.rules.find((r) => r.id === 'debtCeiling') || {}).result || null, noNew: x.noNewMoney, todoTs: [...TR.todayCounts([d]).todoTs],
          l4: count(renderToStaticMarkup(h(DY.StatusLines, { x, names: new Map() })), L4), nc: d.notChecked }; };
      out = { only: one([OP, ROE]), withDebt: one([OP, ROE, DEBT]), none: one([]) };""")
    # 확인하지 못한 두 규칙과 준비 중 규칙뿐: 아무것도 확인하지 않았으니 확인 필요 (할 일 1 · 새 돈 없음) — 할 일 없음이 아니에요 (리뷰 전: none · 0).
    # 이유는 줄 4c 하나 (안 b 전처럼 확인 필요의 이유) · 두 규칙은 여전히 확인하지 못한 규칙의 수에 들어가요 (감사의견 + 두 규칙)
    assert got["only"] == {"status": "check", "todo": 1, "codes": ["missing:check:s"], "debt": None, "noNew": True, "todoTs": ["005930"], "l4": 1, "nc": 3}, got
    # 규칙이 하나도 없으면 예전처럼 noRules
    assert got["none"]["status"] == "check" and got["none"]["codes"] == ["noRules:check"], got
    # 확인한 규칙 (부채비율) 이 하나라도 있으면 예전처럼: 상태 없음 · 할 일 0 · 줄 4c 이유 하나
    assert got["withDebt"]["debt"] == "ok" and got["withDebt"]["status"] == "none" and got["withDebt"]["todo"] == 0, got
    assert got["withDebt"]["codes"] == ["missing:none:s"] and got["withDebt"]["noNew"] is False and got["withDebt"]["todoTs"] == [], got


# #318 round 2 S-B: while the bands are paused (another held stock is missing from today's data), a held marked stock with no
# other rule that can be checked does not count its paused band as checked: 확인 필요 with line 4c, a to-do, never counted on 홈 as
# 이상 없어요. A plain holding on the same day, and a marked one with a rule that was checked (부채비율), read as before.
def test_a_paused_band_does_not_count_as_checked_for_a_holding_with_line_4c():
    got = run(SOLD_TWO + r"""
      const drop = (L, t) => { L.byT.delete(t); L.data.stocks = L.data.stocks.filter((s) => s.t !== t); return L; };
      const DEBT = { id: 'debtCeiling', kind: 'keep', check: 'checked', input: 'debt', since: 2024, limit: 1000 };
      const D = { ...SOLD_TWO, sales: [] };
      const one = (L, keep) => { const deck = { ...D, holdings: D.holdings.map((x) => x.t === '005930' ? { ...x, rules: [...keep, { id: 'audit', kind: 'sell', check: 'pending' }, B5] } : x) };
        const ev = RU.evaluateAll([deck], ctxOf(L)); const d = ev.decks[0]; const x = d.holdings.find((y) => y.t === '005930');
        const tc = TR.todayCounts([d]);
        return { status: x.status, band: (x.rules.find((r) => r.id === 'band') || {}).result, codes: x.reasons.map((r) => r.code + ':' + r.level + (r.short ? ':s' : '')),
          todoTs: [...tc.todoTs].sort(), restCalm: tc.restCalm, nc: d.notChecked, paused: !!d.weights.paused, noNew: x.noNewMoney,
          l4: count(renderToStaticMarkup(h(DY.StatusLines, { x, names: new Map() })), L4) }; };
      out = { marked: one(drop(SH_L(), '000660'), [OP, ROE]), withDebt: one(drop(SH_L(), '000660'), [OP, ROE, DEBT]),
              plain: one(drop(LOAD('005930', () => {}, PLAIN), '000660'), [OP, ROE]) };""")
    m = got["marked"]
    assert m["paused"] is True and m["band"] == "paused", got
    assert m["status"] == "check" and m["codes"] == ["missing:check:s"] and m["noNew"] is True and m["l4"] == 1, got
    assert m["todoTs"] == ["000660", "005930"] and m["restCalm"] is False and m["nc"] == 3, got
    w = got["withDebt"]
    assert w["status"] == "none" and w["codes"] == ["missing:none:s"] and "005930" not in w["todoTs"], got
    p = got["plain"]
    assert p["paused"] is True and p["band"] == "paused" and p["status"] == "none" and "005930" not in p["todoTs"], got


# ── #318 리뷰 N2: 줄 4c 로 저장한 ROE 자리도 소수주주 몫 확인 (repair.js nioNa) 을 먼저 읽어요 — 두 표시가 다 있는 회사는 저장한 ROE 규칙과 같아요 ──
def test_a_saved_roe_slot_reads_the_owners_profit_check_first_as_a_saved_roe_rule_does():
    got = run("""
      const fy = E.fyOf(SH_L().byT.get('005930'), SH_L().coByT.get('005930'));
      const SLOT = { id: 'roeFloor', kind: 'keep', check: 'pending', since: fy, perShort: 1 };
      const NA_L = () => LOAD('005930', SHORT, (o) => { SHORTC(o); o.nioChk = [fy]; o.nioMin = { ok: false, nci: 30.0, base: 80.0, pct: 37.5, why: 'big' }; });
      const one = (L, rule) => { const ev = RU.evaluateAll([deckOf('d1', false, [rule])], ctxOf(L)); const x = ev.decks[0].holdings[0];
        return { status: x.status, reasons: x.reasons.map((r) => [r.code, r.level, !!r.na, !!r.short]),
          rule: x.rules.filter((r) => r.id === 'roeFloor').map((r) => [r.check, r.result, !!r.na, !!r.short])[0],
          l4: count(renderToStaticMarkup(h(DY.StatusLines, { x, names: new Map() })), L4), na: count(renderToStaticMarkup(h(DY.StatusLines, { x, names: new Map() })), C2.fix.nioNa) }; };
      out = { slot: one(NA_L(), SLOT), saved: one(NA_L(), ROE), slotShort: one(SH_L(), SLOT) };""")
    # 두 표시가 다 있는 회사: 자리와 저장한 규칙이 똑같이 소수주주 몫의 줄 · 확인 필요 (줄 4c 가 아니에요)
    assert got["slot"] == got["saved"], got
    assert got["slot"]["rule"] == ["checked", "missing", True, False] and got["slot"]["status"] == "check", got
    assert got["slot"]["na"] == 1 and got["slot"]["l4"] == 0, got
    # 짧은 기간 표시만 있으면 예전처럼 확인하지 못했어요 (줄 4c · 상태 없음)
    assert got["slotShort"]["rule"] == ["checked", "missing", False, True] and got["slotShort"]["status"] == "none" and got["slotShort"]["l4"] == 1, got
