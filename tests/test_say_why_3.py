# -*- coding: utf-8 -*-
"""say-why, third round (Jack, 2026-12-13, his answers § 4, say-why audit rows 8 to 13) — run in Node.

- 8: the count of rules not checked (daily.notChecked) reads '자동으로 확인할 자료가 아직 없는 규칙이 {n}개 있어요'.
- 9: a rule that is never checked says why under its name, in place of the generic '아직 자동으로 확인할 수 없어요':
  감사의견 · 횡령·배임 · 인수·합병 (공시) '이 공시는 아직 자동으로 읽지 못해요.', CET1 · K-ICS (비율) '이 비율은 아직 데이터에 없어요.',
  배당 삭감 when today's history is not comparable because the share count changed unevenly (data.json divSt nc)
  '주식 수가 바뀌어 작년 배당과 비교할 수 없어요.' (포트폴리오 · 다시 볼 조건 · 왜 움직였나: daily.jsx; 매수 계획: plan.jsx).
- 10 · 12: a Korean payer whose yield is hidden with no pipeline mark (no dvLine) and divSt nc: the 요약 tile, and the screens
  that reuse the tile's line (관심 종목 · 두 종목 비교), '주식 수가 바뀌어 수익률은 확인하지 못했어요'; the 배당 tab and 후보 고르기
  근거 수치 '주식 수가 바뀌어 1주당 배당을 확인하지 못해 배당수익률은 빼 두었어요.' A pipeline mark (dvLine 1 to 4) always wins.
- 11: a payer whose yield shows but whose years are not compared (no bars) because of divSt nc:
  '주식 수가 바뀐 해가 있어 해마다 배당을 비교하지 않았어요.' under 배당을 줘요.
- 13: 연 배당금 (매수 계획 · 점검): the nc payers left out get
  '주식 수가 바뀌어 배당을 확인하지 못한 종목 {n}개({names})는 빼고 계산했어요.', the others keep plan.divUnchecked.
- divSt nd (the factor could not be derived: the share count may not have changed) gets none of these lines
  (say-why inventory 2026-12-13: spec ≠ code, for Jack). US stocks, non-payers and files before exact data neither.
- #241 review (2026-12-14): "the share count changed" is one rule, engine.divShareChanged: divSt nc with no pipeline mark or mark
  1 · 2, and not a stock whose check failed or whose dividend table was off (divCheck proof.failT · proof.dataT · why.failT ·
  raw.contra · prefOnly · dpsBad). Marks 3 and 4 keep their own lines and never count as a share change. Row 9 only when this
  report's year or last year is the unreadable one (engine.divNcVsLastYear): an nc stock whose last two years are on today's
  basis (HMM, 효성, OCI on the 12-11 data) keeps the generic line.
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
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")
MODS = {"E": "src/v2/engine.js", "K": "src/v2/company.js", "CO": "src/v2/company.jsx", "CT": "src/v2/cotabs.jsx", "CP": "src/copy/v2.js",
        "R": "src/v2/rules.js", "DY": "src/v2/daily.jsx", "UI": "src/v2/ui.jsx", "PK": "src/v2/pick.jsx"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
# Jack, 2026-12-13 (§ 4 approved lines), verbatim
NOT_CHECKED = "자동으로 확인할 자료가 아직 없는 규칙이 {n}개 있어요"
WHY_DISC = "이 공시는 아직 자동으로 읽지 못해요."
WHY_RATIO = "이 비율은 아직 데이터에 없어요."
WHY_DIV_NC = "주식 수가 바뀌어 작년 배당과 비교할 수 없어요."
TILE = "주식 수가 바뀌어 수익률은 확인하지 못했어요"
TAB = "주식 수가 바뀌어 1주당 배당을 확인하지 못해 배당수익률은 빼 두었어요."
YEARS = "주식 수가 바뀐 해가 있어 해마다 배당을 비교하지 않았어요."
UNCHECKED_NC = "주식 수가 바뀌어 배당을 확인하지 못한 종목 {n}개({names})는 빼고 계산했어요."
UNCHECKED = "배당을 확인하지 못한 종목 {n}개({names})는 빼고 계산했어요."
GENERIC = "아직 자동으로 확인할 수 없어요"
RIGHTS = "유상증자로 주가 기준이 바뀌어서, 배당수익률은 다시 계산하는 동안 비워 두었어요."
DATA_LINE = "회사가 공시한 배당 자료와 주식 수가 서로 맞지 않아서 배당수익률은 비워 두었어요."
_B = {}


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-saywhy3-")
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            f.write("".join(f"export * as {k} from {json.dumps(os.path.join(ROOT, v))};\n" for k, v in MODS.items()))
        exe = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
        r = subprocess.run([exe, entry, "--bundle", "--format=esm", "--platform=node", "--jsx=automatic", "--loader:.js=jsx",
                            "--charset=utf8", f"--outfile={tmp}/b.mjs", "--log-level=error",
                            "--external:react", "--external:react-dom"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        os.symlink(os.path.join(ROOT, "node_modules"), os.path.join(tmp, "node_modules"))
        _B["p"] = tmp
    return _B["p"]


@pytest.fixture(autouse=True, scope="module")
def cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B.pop("p"), ignore_errors=True)


# Fixture stocks (tests/fixtures/v2), made exact data as the pipeline would:
#   055550 신한지주  yield hidden, divSt nc, no mark          -> the new hidden-yield lines (rows 10 · 12)
#   105560 KB금융    yield hidden, divSt nd, no mark          -> no line (nd)
#   005380 현대차    yield hidden, divSt nc, mark 2           -> the mark's line (rightsHidden), never the new one
#   000660 SK하이닉스 yield shown, divSt nc                   -> row 11 (years not compared)
#   035420 NAVER     yield shown, divSt nd                    -> no line (nd)
#   005930 삼성전자   yield shown, divSt same                  -> nothing new
#   009150 삼성전기   pays nothing, divSt nc                   -> nothing (no yield to explain)
#   AAPL            US, divSt nc set by hand                -> nothing
def run(body):
    code = ("import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "import fs from 'fs';\n"
            "const { E, K, CO, CT, CP, R, DY, UI, PK } = B; const C2 = CP.C;\n"
            "console.warn = () => {}; console.info = () => {};\n"
            "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
            "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\\n'));\n"
            "const count = (html, s) => text(html).split(s).length - 1;\n"
            f"const DATA = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
            f"const CORP = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
            "const hide = (s) => { s.dps3a = s.dps3.map((d) => (d > 0 ? null : d)); s.dpsF = [null, null, null]; delete s.dyt; delete s.dz; };\n"
            "const st = (t) => DATA.stocks.find((x) => x.t === t);\n"
            "DATA.divCheck = { v: 1 };\n"
            "for (const s of DATA.stocks) if (s.cls === 'kr' && Array.isArray(s.dps3)) { s.dps3a = s.dps3.slice(); s.dpsF = [1, 1, 1]; s.divSt = 'same';"
            " if (s.price > 0 && s.dps3[0] != null) s.dyt = Math.round(s.dps3[0] / s.price * 10000) / 100; }\n"
            "hide(st('055550')); st('055550').divSt = 'nc';\n"
            "hide(st('105560')); st('105560').divSt = 'nd';\n"
            "hide(st('005380')); st('005380').divSt = 'nc'; st('005380').dvLine = 2;\n"
            "st('000660').divSt = 'nc'; st('000660').dps3a = [3000, null, null];\n"
            "st('035420').divSt = 'nd'; st('035420').dps3a = [2630, null, null];\n"
            "{ const z = st('009150'); z.dps = 0; z.dps3 = [0, 0, 0]; z.dps3a = [0, 0, 0]; z.divSt = 'nc'; delete z.dyt; }\n"
            "st('AAPL').divSt = 'nc';\n"
            "E.setDataShape(DATA);\n"
            "const mk = (d, c) => ({ status: 'ok', data: d, corp: c, fresh: { md: null, days: 0, stale: false }, byT: new Map(d.stocks.map((s) => [s.t, s])),"
            " coByT: new Map(c.companies.map((x) => [x.t, x])), preview: false });\n"
            "const LOAD = mk(DATA, CORP);\n"
            "const S = (t) => LOAD.byT.get(t), O = (t) => LOAD.coByT.get(t) || null;\n"
            "const STORE = { data: { decks: [], notes: {}, assume: {} }, writable: false };\n"
            "const page = (code, ctab = null) => renderToStaticMarkup(h(CO.Company, { load: LOAD, store: STORE, setStoreData() {}, pad: 0, code, ctab,"
            " disc: { status: 'none' }, nav: { setTab() {}, more() {}, back() {}, onWhy() {} } }));\n"
            "let out;\n" + body + "\nconsole.log(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=bundle_dir(), capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


CODES = ["055550", "105560", "005380", "000660", "035420", "005930", "009150", "AAPL"]


def test_the_copy_is_jacks_lines_verbatim():
    got = run("out = [C2.daily.notChecked, C2.plan.rules.whyDisc, C2.plan.rules.whyRatio, C2.plan.rules.whyDivNc, C2.co.div.shareChangedTile,"
              " C2.co.div.shareChanged, C2.co.div.yearsNc, C2.plan.divUncheckedNc, C2.plan.divUnchecked, C2.app.notChecked];")
    assert got == [NOT_CHECKED, WHY_DISC, WHY_RATIO, WHY_DIV_NC, TILE, TAB, YEARS, UNCHECKED_NC, UNCHECKED, GENERIC]


def test_the_hidden_yield_line_is_for_nc_with_no_mark_only():
    got = run("""
      out = { key: CODES.map((t) => K.divHiddenLine(S(t), O(t))), nc: CODES.map((t) => K.divNcHidden(S(t), O(t))),
              ui: K.DIV_HIDDEN_UI.shareChanged };
      E.setDataShape({});
      out.old = CODES.map((t) => K.divHiddenLine(S(t), O(t)));
      E.setDataShape(DATA);""".replace("CODES", json.dumps(CODES)))
    assert got["key"] == ["shareChanged", None, "rightsHidden", None, None, None, None, None]   # nd · a mark · a shown yield · 0원 · US: not this line
    assert got["nc"] == [True, False, True, False, False, False, False, False]                   # 현대차 is nc too, but its mark wins
    assert got["old"] == [None] * 8 and got["ui"] == "div-nc-hidden"                         # files before exact data: no line


def test_the_tile_has_the_short_line_and_the_tab_the_long_one_once_each():
    got = run("""
      const tile = (t) => { const v = CO.tileViews(LOAD, S(t)).find((x) => x.topic === 'div'); return v ? [v.phrase, v.number ?? null, v.note ?? null, v.noteUi ?? null] : null; };
      out = { tile: CODES.map(tile),
        page: CODES.map((t) => [page(t), page(t, 'div')].map((html) => [count(html, TILE_), count(html, TAB_), count(html, YEARS_)])),
        rights: count(page('005380'), RIGHTS_) + count(page('005380', 'div'), RIGHTS_),
        ui: [/data-ui-v2="co-div-nc-hidden"/.test(page('055550', 'div')), /data-ui-v2="co-div-years-nc"/.test(page('000660', 'div'))],
        style: [page('055550', 'div'), page('000660', 'div')].map((html) => (html.match(/data-ui-v2="co-div-(?:nc-hidden|years-nc)" style="([^"]*)"/) || [])[1] || '') };"""
              .replace("CODES", json.dumps(CODES)).replace("TILE_", json.dumps(TILE, ensure_ascii=False))
              .replace("TAB_", json.dumps(TAB, ensure_ascii=False)).replace("YEARS_", json.dumps(YEARS, ensure_ascii=False))
              .replace("RIGHTS_", json.dumps(RIGHTS, ensure_ascii=False)))
    t = got["tile"]
    assert t[0] == ["배당을 줘요", None, TILE, "div-nc-hidden"]                                     # the number's place: the short line
    assert t[2][2:] == [RIGHTS, "div-rights-hidden"] and got["rights"] == 2                           # a mark wins, in both places
    assert all(t[i][2] is None for i in (1, 3, 4, 5, 6))                                              # nd · shown yields · 0원: no note
    assert t[3][1] and t[4][1] and t[5][1]                                                            # a shown yield stays a number
    want = {0: [[1, 0, 0], [0, 1, 0]], 3: [[0, 0, 0], [0, 0, 1]]}                                     # [요약, 배당 탭] x [tile, tab, years]
    for i, code in enumerate(CODES):
        assert got["page"][i] == want.get(i, [[0, 0, 0], [0, 0, 0]]), (code, got["page"][i])
    assert got["ui"] == [True, True]
    for css in got["style"]:
        size = re.search(r"font-size:(\d+)px", css)
        assert size and int(size.group(1)) >= 12 and "var(--" in css, css                               # 12px 밑 없음 · 테마 토큰


def test_the_years_line_needs_a_shown_yield_no_bars_and_nc():
    got = run("""
      const r = (t) => K.divKr(S(t), O(t));
      out = CODES.map((t) => K.divYearsNc(S(t), O(t), r(t)));
      out.push(K.divYearsNc(S('000660'), O('000660'), null));
      E.setDataShape({}); out.push(K.divYearsNc(S('000660'), O('000660'), r('000660'))); E.setDataShape(DATA);""".replace("CODES", json.dumps(CODES)))
    assert got == [False, False, False, True, False, False, False, False, False, False]
    tab = read("src/v2/cotabs.jsx")
    assert '{!us && !bars && divYearsNc(s, co, r) && Dv.yearsNc && <Note data-ui-v2="co-div-years-nc">{Dv.yearsNc}</Note>}' in tab
    assert tab.index("{bars && <Bars") < tab.index('data-ui-v2="co-div-years-nc"') < tab.index("{showDps && <Src>{yearText(fy)}</Src>}")


def test_the_pick_receipts_say_why_the_yield_row_is_missing():
    got = run("""
      const rec = (t) => renderToStaticMarkup(h(PK.Receipts, { s: S(t), co: O(t), c: { total: null, scores: {} }, st: { points: {} }, load: LOAD }));
      out = CODES.map((t) => { const html = rec(t); return [count(html, TAB_), count(html, RIGHTS_), (html.match(/data-ui-v2="receipt-div-hidden" data-key="([^"]+)"/) || [])[1] || null,
        /배당수익률/.test(text(html).split(TAB_).join('').split(RIGHTS_).join('')) ? 1 : 0]; });
      out.push((rec('055550').match(/data-ui-v2="receipt-div-hidden" data-key="[^"]+" style="([^"]*)"/) || [])[1] || '');"""
              .replace("CODES", json.dumps(CODES)).replace("TAB_", json.dumps(TAB, ensure_ascii=False))
              .replace("RIGHTS_", json.dumps(RIGHTS, ensure_ascii=False)))
    css = got.pop()
    assert got[0] == [1, 0, "shareChanged", 0]           # the row's place: why, and no 배당수익률 row
    assert got[1] == [0, 0, None, 0]                     # nd: as before (row left out, no line)
    assert got[2] == [0, 1, "rightsHidden", 0]           # the pipeline's mark: its own line, the same as the company page
    assert got[3][:3] == [0, 0, None] and got[3][3] == 1  # a shown yield: the row, no line
    assert all(x[:3] == [0, 0, None] for x in got[4:])
    size = re.search(r"font-size:(\d+)px", css)
    assert size and int(size.group(1)) >= 12 and "var(--" in css, css


def test_the_annual_dividend_names_the_nc_ones_on_their_own_line():
    got = run("""
      const rows = ['055550', '105560', '005380', '000660', '009150', '005930'].map((t) => ({ s: S(t), shares: 10, cost: 10 * S(t).price }));
      const d = E.annualDividend(rows, 1400, LOAD.coByT);
      out = { un: d.unchecked, lines: E.uncheckedLines(d.unchecked),
              one: E.uncheckedLines([{ t: 'X', nk: 'A' }]), none: E.uncheckedLines([]), bad: E.uncheckedLines(null),
              code: E.uncheckedLines([{ t: '123456', nc: true }]) };
      E.setDataShape({}); out.old = E.annualDividend(rows, 1400, LOAD.coByT).unchecked.filter((x) => x.nc).length; E.setDataShape(DATA);""")
    assert got["un"] == [{"t": "055550", "nk": "신한지주", "nc": True}, {"t": "105560", "nk": "KB금융"}, {"t": "005380", "nk": "현대차", "nc": True}]
    assert got["lines"] == [{"key": "divUncheckedNc", "n": 2, "names": "신한지주, 현대차"}, {"key": "divUnchecked", "n": 1, "names": "KB금융"}]
    assert got["one"] == [{"key": "divUnchecked", "n": 1, "names": "A"}] and got["none"] == [] and got["bad"] == []
    assert got["code"] == [{"key": "divUncheckedNc", "n": 1, "names": "123456"}] and got["old"] == 0


def test_the_plan_and_the_report_show_both_lines_in_order():
    plan, rep = read("src/v2/plan.jsx"), read("src/v2/report.jsx")
    for src, ui in ((plan, '"div-unchecked-nc" : "div-unchecked"'), (rep, '"report-div-unchecked-nc" : "report-div-unchecked"')):
        assert src.count("uncheckedLines(") == 1 and ui in src and "fill(C.plan[x.key], { n: x.n, names: x.names })" in src
        assert "C.plan.divUnchecked," not in src                                       # no second copy of the old line
    rd = rep.split("function Dividends(", 1)[1].split("\n}\n", 1)[0]
    assert rd.index("uncheckedLines(d.unchecked)") > rd.index("C.rpt.divUsGone")       # where the old line was


def test_the_dividend_cut_rule_says_nc_only_for_nc():
    got = run("""
      const rule = (t) => ({ id: 'divCut', kind: 'sell', check: 'checked', input: 'dps', since: 2024, fy: 2025 });
      const ev = (t, deck = { confirms: [] }) => R.evalRule(rule(t), { t, cls: S(t).cls }, S(t), O(t), deck, null);
      out = { nc: ev('055550'), nd: ev('105560'), same: ev('005930').result,
              cut: ev('055550', { confirms: [{ t: '055550', rule: 'divCut', fy: 2025, a: 2160, b: 2000, answer: 'cut' }] }).result };
      E.setDataShape({}); out.old = ev('055550'); E.setDataShape(DATA);""")
    assert got["nc"] == {"id": "divCut", "kind": "sell", "check": "pending", "result": "pending", "nc": True}
    assert got["nd"] == {"id": "divCut", "kind": "sell", "check": "pending", "result": "pending"}
    assert got["same"] != "pending" and got["cut"] == "broken"                         # a confirmed cut still breaks the rule
    assert "nc" not in got["old"]                                                       # files before exact data: the generic line


def test_each_pending_rule_says_why_in_the_holding_rules():
    got = run("""
      const x = { t: '055550', unit: false, rules: [
        { id: 'divCut', kind: 'sell', check: 'pending', result: 'pending', nc: true }, { id: 'audit', kind: 'sell', check: 'pending' },
        { id: 'embezzle', kind: 'sell', check: 'pending' }, { id: 'acquisition', kind: 'sell', check: 'pending' },
        { id: 'cet1', kind: 'keep', check: 'pending' }, { id: 'kics', kind: 'keep', check: 'pending' },
        { id: 'debtCeiling', kind: 'keep', check: 'pending' }] };
      const html = renderToStaticMarkup(h(DY.HoldingRules, { x, names: {} }));
      const y = { ...x, rules: [{ id: 'divCut', kind: 'sell', check: 'pending', result: 'pending' }] };
      const html2 = renderToStaticMarkup(h(DY.HoldingRules, { x: y, names: {} }));
      out = { a: [WHY_DIV_NC_, WHY_DISC_, WHY_RATIO_, GENERIC_].map((l) => count(html, l)), b: [WHY_DIV_NC_, GENERIC_].map((l) => count(html2, l)),
              ui: (html.match(/data-ui-v2="rule-why"/g) || []).length,
              css: (html.match(/data-ui-v2="rule-why" style="([^"]*)"/) || [])[1] || '' };"""
              .replace("WHY_DIV_NC_", json.dumps(WHY_DIV_NC, ensure_ascii=False)).replace("WHY_DISC_", json.dumps(WHY_DISC, ensure_ascii=False))
              .replace("WHY_RATIO_", json.dumps(WHY_RATIO, ensure_ascii=False)).replace("GENERIC_", json.dumps(GENERIC, ensure_ascii=False)))
    assert got["a"] == [1, 3, 2, 1]          # 배당 삭감 (nc) · 감사의견 · 횡령·배임 · 인수·합병 · CET1 · K-ICS; 부채비율 준비 중 keeps the generic line
    assert got["b"] == [0, 1]                # not nc: the generic line as before
    assert got["ui"] == 6
    size = re.search(r"font-size:(\d+)px", got["css"])
    assert size and int(size.group(1)) >= 12 and "var(--" in got["css"]


def test_the_plan_rule_list_wires_the_same_reasons():
    plan = read("src/v2/plan.jsx")
    rl = plan.split("function RuleList(", 1)[1].split("\n}\n", 1)[0]
    assert rl.startswith("{ rules, name, s, co = null }")
    assert 'pending why={x.comparable === false && exactData() && divNcVsLastYear(s, co) ? R.whyDivNc : undefined} />' in rl
    for rid in ("audit", "acquisition"):
        assert f'case "{rid}": return <RuleLine key={{x.id}} name={{R.{rid}}} pending why={{R.whyDisc}} />;' in rl
    assert "<RuleLine key={x.id} name={R.embezzle} pending why={R.whyDisc} />" in rl
    for rid in ("cet1", "kics"):
        assert f'case "{rid}": return <RuleLine key={{x.id}} name={{R.{rid}}} pending why={{R.whyRatio}} />;' in rl
    assert "<RuleList rules={rulesFor(load, x, st, ds)} name={x.s.nk} s={x.s} co={(load.coByT && load.coByT.get(x.t)) || null} />" in plan
    ui = read("src/v2/ui.jsx")
    assert '{why || C.app.notChecked}' in ui and ui.count("C.app.notChecked") == 1


def test_a_share_change_is_one_rule_that_leaves_out_marks_3_4_and_unsure_checks():
    """BLOCKER 1 and SHOULD of the #241 review: nc with mark 3 (the table disagrees with the share counts: 엘앤씨바이오, 인터로조,
    블랙야크아이앤씨 on the 12-11 data) or 4, or whose check failed or whose table was off, is not a share change anywhere."""
    got = run("""
      const nc = (t, line) => { hide(st(t)); st(t).divSt = 'nc'; if (line != null) st(t).dvLine = line; };
      nc('000270', 3);   // 기아: mark 3, like 인터로조
      nc('028260', 4);   // 삼성물산: mark 4
      nc('012330');      // 현대모비스: no mark, the proof found the dividend table off (proof.dataT, a case with no line)
      nc('017670');      // SK텔레콤: no mark, the proof's lookup failed (proof.failT)
      st('010130').divSt = 'nc'; st('010130').dps3a = [20000, null, null];   // 고려아연: yield shown, proof.failT
      st('005490').divSt = 'nc'; st('005490').dps3a = [10000, null, null];   // POSCO홀딩스: yield shown, a year the table contradicted
      DATA.divCheck = { v: 1, proof: { failT: ['017670', '010130'], dataT: ['012330'] }, why: { failT: [] }, raw: { contra: { '005490': [2] } } };
      E.setDataShape(DATA);
      const T = ['055550', '005380', '000660', '000270', '028260', '012330', '017670', '010130', '005490'];
      const rule = { id: 'divCut', kind: 'sell', check: 'checked', input: 'dps', since: 2024, fy: 2025 };
      const ev = (t) => R.evalRule(rule, { t, cls: 'kr' }, S(t), O(t), { confirms: [] }, null);
      const rows = T.map((t) => ({ s: S(t), shares: 10, cost: 10 * S(t).price }));
      out = { changed: T.map((t) => E.divShareChanged(S(t), O(t))), line: T.map((t) => K.divHiddenLine(S(t), O(t))),
              un: E.annualDividend(rows, 1400, LOAD.coByT).unchecked, nc: T.map((t) => !!ev(t).nc),
              years: T.map((t) => K.divYearsNc(S(t), O(t), K.divKr(S(t), O(t)))),
              pages: ['000270', '012330', '017670'].map((t) => [page(t), page(t, 'div')].map((html) => [TILE_, TAB_, DATA_].map((l) => count(html, l)))) };
      E.setDataShape({ divCheck: { why: { failT: ['055550'] } } }); out.whyFail = E.divShareChanged(S('055550'), O('055550'));
      E.setDataShape({ divCheck: { proof: { dataT: { bad: 1 }, failT: 'x' }, raw: [] } }); out.junk = E.divShareChanged(S('055550'), O('055550'));
      out.after = E.withDataShape({ divCheck: { proof: { failT: ['055550'] } } }, () => E.divShareChanged(S('055550'), O('055550')))
        + ',' + E.divShareChanged(S('055550'), O('055550'));
      E.setDataShape(DATA);""".replace("TILE_", json.dumps(TILE, ensure_ascii=False)).replace("TAB_", json.dumps(TAB, ensure_ascii=False))
              .replace("DATA_", json.dumps(DATA_LINE, ensure_ascii=False)))
    #                     신한   현대차 하이닉스 기아(3) 물산(4) 모비스  SKT   고려아연 POSCO
    assert got["changed"] == [True, True, True, False, False, False, False, False, False]
    assert got["line"] == ["shareChanged", "rightsHidden", None, "dataHidden", "missingHidden", None, None, None, None]
    assert got["un"] == [{"t": "055550", "nk": "신한지주", "nc": True}, {"t": "005380", "nk": "현대차", "nc": True},
                         {"t": "000270", "nk": "기아"}, {"t": "028260", "nk": "삼성물산"}, {"t": "012330", "nk": "현대모비스"},
                         {"t": "017670", "nk": "SK텔레콤"}]
    assert got["nc"] == [True, True, True, False, False, False, False, False, False]
    assert got["years"] == [False, False, True, False, False, False, False, False, False]
    assert got["pages"][0] == [[0, 0, 1], [0, 0, 1]]           # mark 3: its own line, never "주식 수가 바뀌어"
    assert got["pages"][1] == [[0, 0, 0], [0, 0, 0]] and got["pages"][2] == [[0, 0, 0], [0, 0, 0]]   # unsure: no line (as before)
    assert got["whyFail"] is False and got["junk"] is True    # why.failT counts; a list that is not a list of codes is ignored
    assert got["after"] == "false,true"                       # withDataShape puts the lists back


def test_the_cut_rule_says_nc_only_when_this_or_last_year_is_unreadable():
    """BLOCKER 2 of the #241 review: an nc stock whose last two years are on today's basis (the change was two years back:
    HMM 600 → 700, 효성 3,000 → 5,000, OCI 2,200 → 0 on the 12-11 data) never gets "작년 배당과 비교할 수 없어요".
    #241 follow-up (claude/v2-div-cut-zero): those two years are now compared (HMM: no cut; OCI-like: a cut to 0, 확인 필요), and so
    is a cut to 0 whose last year is not on today's basis (삼성SDI-like); tests/test_div_cut_pairs.py has the rest."""
    got = run("""
      const set = (t, dps, a) => { const x = st(t); x.divSt = 'nc'; x.dps = dps; x.dps3 = a.map((v) => (v == null ? 1 : v)); x.dps3a = a;
        if (dps > 0 && x.price > 0) x.dyt = Math.round(a[0] / x.price * 10000) / 100; else if (dps === 0) x.dyt = 0; };
      set('011200', 700, [700, 600, null]);        // HMM: this year and last on today's basis
      O('011200').cash3 = [6602.68, 5286.24, 4823.28];   // its 12-16 totals (억원): 943M · 881M shares paid, within the 15% band
      set('004800', 0, [0, 3000, null]);           // OCI-like: a cut to 0 on the same basis
      set('005490', 0, [0, null, null]);           // 삼성SDI-like: last year unreadable (the follow-up: a cut to 0 is a cut anyway)
      E.setDataShape(DATA);
      const T = ['011200', '004800', '005490', '055550'];
      const rule = { id: 'divCut', kind: 'sell', check: 'checked', input: 'dps', since: 2024, fy: 2025 };
      const ev = (t) => R.evalRule(rule, { t, cls: 'kr' }, S(t), O(t), { confirms: [] }, null);
      const x = { t: '011200', unit: false, rules: [ev('011200')] };
      const y = { t: '004800', unit: false, rules: [ev('004800')] };
      const html = (z) => renderToStaticMarkup(h(DY.HoldingRules, { x: z, names: {} }));
      out = { vs: T.map((t) => E.divNcVsLastYear(S(t), O(t))), y: T.map((t) => [0, 1, 2].map((i) => E.divNcYear(S(t), O(t), i))),
              ev: T.map((t) => { const r = ev(t); return [r.result, !!r.nc, (r.drops || []).length]; }),
              hmm: [WHY_DIV_NC_, GENERIC_].map((l) => count(html(x), l)), oci: [WHY_DIV_NC_, GENERIC_].map((l) => count(html(y), l)),
              years: K.divYearsNc(S('011200'), O('011200'), K.divKr(S('011200'), O('011200'))),
              two: [K.divKr(S('011200'), O('011200')).leftOut ?? null, K.divKr(S('011200'), O('011200')).rule] };"""
              .replace("WHY_DIV_NC_", json.dumps(WHY_DIV_NC, ensure_ascii=False)).replace("GENERIC_", json.dumps(GENERIC, ensure_ascii=False)))
    assert got["vs"] == [False, False, True, True]
    assert got["y"][0] == [False, False, True] and got["y"][1] == [False, False, True] and got["y"][2] == [False, True, True]
    assert got["ev"][0] == ["ok", False, 0] and got["ev"][1] == ["check", False, 1]           # compared now (#241 follow-up)
    assert got["ev"][2] == ["check", False, 1] and got["ev"][3] == ["pending", True, 0]       # a cut to 0 is a cut on any basis
    assert got["hmm"] == [0, 0] and got["oci"] == [0, 0]                                     # a checked rule: neither pending line
    # Jack's decision of 2026-12-16 evening (#249): its last two years are compared on the 배당 tab too, with his line naming the year
    # left out (2023, the one not on today's share count; tests/test_div_two_years.py), so the years line no longer shows there
    assert got["years"] is False and got["two"] == [2023, "raised"]


def test_each_new_line_is_built_once_into_the_app():
    app = read("app.html")
    for line in (WHY_DISC, WHY_RATIO, WHY_DIV_NC, TILE, TAB, YEARS):
        assert app.count(line) == 1, line
    for tpl in (NOT_CHECKED, UNCHECKED_NC):
        assert app.count(tpl.split("{n}")[0]) == 1, tpl
    assert "아직 자동으로 확인하지 못하는 규칙이" not in app                                   # row 8: the old count line is gone
