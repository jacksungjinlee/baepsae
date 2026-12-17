# -*- coding: utf-8 -*-
"""지배주주 순이익 검사 (2026-12-15 · fetch_data.py nio_guard) 가 비운 숫자를 앱이 어떻게 보여 주는지 고정해요 (Jack 2026-12-16 E1 · E2 의 줄).
파이프라인이 corp.json 에 쓰는 모양 그대로 (어긋난 해의 nio3 가 빈 칸 · nioChk = 비운 해 · 올해를 비웠으면 nioMin = 소수주주 몫 ·
작으면 epsIn.b "t" · how "chk", 아니면 epsIn 없이 EPS · PER · ROE 빈 칸).

- 올해를 비우고 소수주주 몫이 작은 회사 (블랙야크아이앤씨 꼴: 지배주주 0.9억 · 회사 전체 −56.4억 · 비지배지분 1.6%):
  「공시된 지배주주 순이익이 … 회사 전체 순이익으로 계산했어요.」 가 PER 자리와, 같은 기준이 없는 카드(지금 가격이 가정하는 것 · 직접 계산해
  보기 · 주가는 무엇으로 움직였나)의 숫자 자리에 나와요. '따로 공시하지 않아' 줄 · '고치는 중' 줄은 나오지 않아요.
  배당성향: 「순이익이 없거나 적자라 배당성향을 계산하지 않았어요.」 (회사 전체 순이익이 적자 — 참이에요)
- 올해를 비웠는데 소수주주 몫이 작다고 할 수 없는 회사 (nioMin.ok false): 「… PER·EPS·ROE를 비워 두었어요.」 가 PER 의 "–" 와 같은
  자리에 · 회사 전체 순이익으로 대신 계산한 숫자는 어디에도 없어요.
- 2년 전 해만 비운 회사 (HEM파마 · 아진전자부품 꼴): 주가는 무엇으로 움직였나와 '지난 2년' 막대 자리에 「{year}년 지배주주 순이익은 공시된
  숫자끼리 맞지 않아 비워 두었어요.」 (예전의 「사업보고서 자료가 모자라 …」 대신 — 그 해는 자료가 모자란 게 아니라 검사가 비웠어요).
- 예전 뱁새: 한 회사 칸에서 같은 줄 (한국어 화면만 · 여러 회사 칸에는 없어요 — 총 순이익 줄 규칙 그대로)."""
import json
import os
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")
MODS = {"E": "src/v2/engine.js", "K": "src/v2/company.js", "CO": "src/v2/company.jsx", "CP": "src/copy/v2.js", "UI": "src/v2/ui.jsx",
        "Y": "src/v2/y2022.js", "FX": "src/v2/fix.js", "RP": "src/repair.js", "OF": "src/fixnote.jsx",
        "CM": "src/v2/compare.jsx", "PK": "src/v2/pick.jsx", "RU": "src/v2/rules.js", "DY": "src/v2/daily.jsx", "OLD": "src/corp.jsx"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
TOTAL = "이 회사는 지배주주 몫 순이익을 따로 공시하지 않아, PER과 EPS를 회사 전체 순이익으로 계산했어요."
PAY_LOSS = "순이익이 없거나 적자라 배당성향을 계산하지 않았어요."
DEC_REPORT = "사업보고서 자료가 모자라 나눠 볼 수 없어요."
DEC_LOSS = "적자인 해가 있어서 이익과 눈높이로 나눌 수 없어요."
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-nioapp-")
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


HARNESS = (
    "const B = await import('./b.mjs'); const { renderToStaticMarkup } = await import('react-dom/server'); const { createElement: h } = await import('react');\n"
    "const fs = await import('fs');\n"
    "const { E, K, CO, CP, UI, Y, FX, RP, OF, CM, PK, RU, DY, OLD } = B; const C2 = CP.C;\n"
    "console.warn = () => {}; console.info = () => {}; globalThis.fetch = async () => { throw new Error('offline'); };\n"
    "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
    "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\\n'));\n"
    "const count = (html, s) => text(html).split(s).length - 1;\n"
    "const ui = (html, name) => (html.match(new RegExp('data-ui-v2=\"' + name + '\"', 'g')) || []).length;\n"
    f"const DATA0 = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
    f"const CORP0 = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
    f"const MACRO = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'macro.json'))}, 'utf8'));\n"
    "const clone = (x) => JSON.parse(JSON.stringify(x));\n"
    # exact data, as the pipeline writes it (test_say_why_7's way)
    "DATA0.divCheck = { v: 1 };\n"
    "for (const s of DATA0.stocks) if (s.cls === 'kr' && Array.isArray(s.dps3)) { s.dps3a = s.dps3.slice(); s.dpsF = [1, 1, 1]; s.divSt = 'same';"
    " if (s.price > 0 && s.dps3[0] != null) s.dyt = Math.round(s.dps3[0] / s.price * 10000) / 100; }\n"
    "for (const s of DATA0.stocks) if (s.beta != null) s.betaSE = 0.1;\n"
    "E.setDataShape(DATA0);\n"
    "const mk = (d, c) => ({ status: 'ok', data: d, corp: c, macro: MACRO, missing: [], fresh: { md: null, days: 0, stale: false },"
    " r2022: Y.R2022, byT: new Map(d.stocks.map((s) => [s.t, s])), coByT: new Map(c.companies.map((x) => [x.t, x])), preview: false });\n"
    # after the DART re-read (corp.json epsBasis "owners"), every other company on the owners' basis; one company changed
    "const LOAD = (t, fs_ = () => {}, fc = () => {}) => { const d = clone(DATA0), c = clone(CORP0); c.epsBasis = 'owners';"
    " for (const o of c.companies) if (!o.epsIn && o.eps != null && /^[0-9]/.test(o.t)) o.epsIn = { ni: 1, b: 'o', p: 'fy', sh: 1000000 };"
    " const s = d.stocks.find((x) => x.t === t); const o = c.companies.find((x) => x.t === t); fs_(s); if (o) fc(o); FX.setEpsBasis(c); return mk(d, c); };\n"
    "const STORE = { data: { decks: [], notes: {}, assume: {} }, writable: false };\n"
    "const NAV = { setTab() {}, more() {}, back() {}, onWhy() {} };\n"
    "const page = (L, code, ctab = null, disc = { status: 'none' }) => renderToStaticMarkup(h(UI.ModeContext.Provider, { value: { preview: false } },"
    " h(CO.Company, { load: L, store: STORE, setStoreData() {}, pad: 0, code, ctab, disc, nav: NAV })));\n"
    "const tabs = (L, code) => ({ summary: page(L, code), earn: page(L, code, 'earn'), more: page(L, code, 'earn-more'),"
    " value: page(L, code, 'value'), div: page(L, code, 'div') });\n"
    "const all = (T) => Object.values(T).join('');\n"
)


def run(body):
    code = HARNESS + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=bundle_dir(), capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_lines_this_test_reads_are_the_approved_ones():
    got = run("out = [C2.fix.total, C2.co.div.payoutLoss, C2.co.decomp.noReport, C2.co.decomp.none];")
    assert got == [TOTAL, PAY_LOSS, DEC_REPORT, DEC_LOSS]


def test_this_years_figure_blanked_shows_only_true_lines():
    """(Jack, 2026-12-16 E1 · E3) 올해를 비우고 소수주주 몫이 작아 회사 전체 순이익으로 계산한 회사 (how chk): 그 줄 「공시된 지배주주 순이익이
    …회사 전체 순이익으로 계산했어요.」 이 '따로 공시하지 않아' 줄 · '고치는 중' 줄 대신 나오고, 같은 기준이 없는 세 카드는 숫자 대신 그 줄로
    남아요 (카드가 사라지지 않아요)."""
    got = run("""
      // 블랙야크아이앤씨 꼴: 올해 · 지난해 · 2년 전 지배주주 순이익을 비움 · 회사 전체 순이익은 적자 · EPS 는 회사 전체 TTM (how chk)
      const shape = (how) => (o) => { o.nio3 = [null, null, null]; o.nioChk = [2023, 2024, 2025]; o.ni = [-56.4, 69.8, 62.1]; o.r36 = 12.5;
        o.epsIn = { ni: 99.4, b: 't', p: 'ttm', sh: 25830298, how }; o.eps = 385; o.per = 8.7; o.cash3 = [28.32, 20.93, 0]; o.roeIn = undefined;
        if (how === 'chk') o.nioMin = { ok: true, nci: 0.9, base: 56.4, pct: 1.6, why: 'small' };
        if (how === 'total') o.epsIn.nci = true; };
      const one = (how) => { const L = LOAD('005930', (s) => { s.eps = 385; s.per = 8.7; }, shape(how)); const T = tabs(L, '005930');
        const more = page(L, '005930', 'value-more');
        const co = L.coByT.get('005930'), corp = L.corp, s = L.byT.get('005930');
        return { total: count(all(T) + more, C2.fix.total), fixing: count(all(T) + more, C2.fix.eps.split('{date}')[0]),
          chk: count(all(T) + more, C2.fix.nioChk), chkUi: ui(all(T) + more, 'eps-chk'), na: count(all(T) + more, C2.fix.nioNa),
          payLoss: count(T.div, C2.co.div.payoutLoss), payWhy: K.payoutWhyOf(s, co), kind: FX.epsLineKind(s),
          dcf: (T.value.match(/data-ui-v2="co-dcf" data-edge="([a-z]+)"/) || [])[1] || null,
          calc: (more.match(/data-ui-v2="co-calc"[^>]*data-edge="([a-z]+)"/) || [])[1] || null,
          decomp: (T.earn.match(/data-ui-v2="co-decomp" data-head="([a-z]+)"/) || [])[1] || null,
          inDcf: count(T.value.split('data-ui-v2="co-dcf"')[1] || '', C2.fix.nioChk) > 0,
          inCalc: count(more.split('data-ui-v2="co-calc"')[1] || '', C2.fix.nioChk) > 0,
          inDecomp: count(T.earn.split('data-ui-v2="co-decomp"')[1] || '', C2.fix.nioChk) > 0,
          gone: FX.epsBasisCardGone(s), base: RP.epsBase(co, 0), fixFor: FX.epsFixFor(s),
          old: [RP.epsTotalNeeded(corp, co), RP.epsFixNeeded(corp, co), OF.epsLineKind({ corp, cos: [co], force: true }),
            OF.epsLineKind({ corp, cos: [co] }), OF.epsLineKind({ corp, cos: [co], many: true }),
            text(renderToStaticMarkup(h(OF.EpsFixLine, { corp, cos: [co], force: true }))).trim(),
            text(renderToStaticMarkup(h(OF.EpsFixLine, { corp, cos: [co], force: true, lang: 'en' }))).trim()],
          oldState: OF.corpFixState(corp).chk.has('005930'), need: RP.epsChkNeeded(corp, co) }; };
      out = { chk: one('chk'), total: one('total') };""")
    c = got["chk"]
    assert c["total"] == 0 and c["fixing"] == 0 and c["na"] == 0, c                  # 참이 아닌 줄은 없어요
    assert c["payLoss"] == 1 and c["payWhy"] == "loss", c                            # 회사 전체 순이익이 적자: 참이에요
    assert c["kind"] == "chk" and c["gone"] is False and c["fixFor"] is True and c["base"] == {"bad": True}, c
    # 세 카드가 숫자 대신 Jack 의 줄로 남아요 · PER 자리에도 (줄마다 eps-chk)
    assert c["dcf"] == "basis" and c["calc"] == "basis" and c["decomp"] == "basis", c
    assert c["inDcf"] and c["inCalc"] and c["inDecomp"] and c["chk"] >= 4 and c["chkUi"] == c["chk"], c
    # 예전 뱁새: 한 회사 칸에서만 그 줄 (여러 회사 칸 · 영어 화면은 없어요)
    assert c["old"][:5] == [False, False, "chk", "chk", None] and c["old"][5] == C_CHK and c["old"][6] == "", c
    assert c["oldState"] is True and c["need"] is True
    # 대조: 지배주주 줄이 없는 회사 (how total · 소수주주 있음) 는 승인된 '따로 공시하지 않아' 줄이 나와요 — chk 와 갈리는 곳
    t = got["total"]
    assert t["total"] >= 1 and t["old"][0] is True and t["old"][3] == "total" and t["chk"] == 0, t


def test_older_year_blanked_says_that_year_was_blanked():
    """(Jack, 2026-12-16 E2) 2년 전 해만 검사가 비운 회사 (HEM파마 꼴): 주가는 무엇으로 움직였나가 「2023년 지배주주 순이익은 공시된 숫자끼리
    맞지 않아 비워 두었어요.」 (예전에는 참이 아닌 「사업보고서 자료가 모자라 …」). 검사가 비우지 않은 빈 칸은 예전 줄 그대로예요."""
    got = run("""
      const shape = (n2, chk) => (o) => { o.nio3 = [-238.4, -76.5, n2]; o.ni = [-237.2, -76.5, -116.7]; o.r36 = 58.5;
        o.epsIn = { ni: -134.9, b: 'o', p: 'ttm', sh: 7253247, how: 'code' }; o.eps = -1860; o.per = null; if (chk) o.nioChk = [2023]; };
      const one = (n2, chk) => { const L = LOAD('005930', (s) => { s.eps = -1860; s.per = null; }, shape(n2, chk)); const html = page(L, '005930', 'earn');
        return { why: (html.match(/data-ui-v2="co-decomp-why" data-why="([a-z]+)"/) || [])[1] || null, report: count(html, C2.co.decomp.noReport),
          year: count(html, C2.fix.nioYear.replace('{year}', '2023')), loss: count(html, C2.co.decomp.none), d: K.decompose(L.coByT.get('005930')).why,
          y: RP.nioYear(L.coByT.get('005930'), 2) }; };
      out = { after: one(null, true), blankNoChk: one(null, false), before: one(0.0, false) };""")
    assert got["after"] == {"why": "nio", "report": 0, "year": 1, "loss": 0, "d": "missing", "y": 2023}, got
    assert got["blankNoChk"] == {"why": "report", "report": 1, "year": 0, "loss": 0, "d": "missing", "y": None}, got
    assert got["before"] == {"why": None, "report": 0, "year": 0, "loss": 1, "d": "loss", "y": None}, got


def test_older_year_blanked_says_so_where_the_past_two_years_bar_was():
    """(Jack, 2026-12-16 E2) 지금 가격이 가정하는 것의 '지난 2년' 막대가 2년 전 지배주주 순이익을 검사가 비워 빠질 때 (아진전자부품 꼴: 회사 전체
    순이익은 이익이라 예전에는 줄이 없었어요 · HEM파마 꼴은 「2년 전 순이익이 없거나 적자라 …」 대신): 그 해를 말하는 줄."""
    got = run("""
      // 2년 전 지배주주 순이익만 비움 (지금 가격이 가정하는 것은 계산돼요: 올해 지배주주 순이익 440,000억 · 그 회사의 주가와 주식 수)
      const shape = (w2, chk) => (o) => { o.nio3 = [440000, 400000, null]; o.ni = [440000, 400000, w2];
        o.epsIn = { ni: 440000, b: 'o', p: 'ttm', sh: 5969782550, how: 'code' }; if (chk) o.nioChk = [2023]; };
      const one = (w2, chk) => { const L = LOAD('005930', () => {}, shape(w2, chk)); const html = page(L, '005930', 'value');
        const co = L.coByT.get('005930');
        return { nio: (html.match(/data-ui-v2="co-dcf-no-past" data-why="([a-z]+)"/) || [])[1] || null,
          year: count(html, C2.fix.nioYear.replace('{year}', '2023')), noPast: count(html, C2.co.dcf.noPast), past: ui(html, 'co-dcf-past') }; };
      out = { profit: one(2.3, true), loss: one(-116.7, true), lossNoChk: one(-116.7, false) };""")
    assert got["profit"] == {"nio": "nio", "year": 1, "noPast": 0, "past": 0}, got
    assert got["loss"] == {"nio": "nio", "year": 1, "noPast": 0, "past": 0}, got
    assert got["lossNoChk"] == {"nio": None, "year": 0, "noPast": 1, "past": 0}, got


def test_jacks_lines_are_in_both_apps():
    got = run("out = [C2.fix.nioChk, OF.FIX_NIO_CHK, C2.fix.nioNa, OF.FIX_NIO_NA, C2.fix.nioYear];")
    assert got == [C_CHK, C_CHK, C_NA, C_NA, C_YEAR]


def test_minority_not_small_blanks_per_eps_roe_with_its_line():
    """(Jack, 2026-12-16 E1) 올해를 비웠는데 소수주주 몫이 작다고 할 수 없는 회사 (corp.json nioMin.ok false · 파이프라인이 EPS · PER · ROE 를 비우고
    epsIn 을 쓰지 않아요): 「…PER·EPS·ROE를 비워 두었어요.」 가 가치 탭의 PER 자리 · 같은 기준이 없는 카드에 나오고, 회사 전체 순이익 ÷ 주식 수로
    대신 계산한 숫자(예전 파일 규칙)는 어디에도 없어요. '고치는 중' · '따로 공시하지 않아' · E1 의 계산 줄은 없어요."""
    got = run("""
      const shape = (o) => { o.nio3 = [null, 10, 12]; o.nioChk = [2025]; o.ni = [80.0, 70, 60]; o.r36 = 12.5; o.shm = 10;
        o.nioMin = { ok: false, nci: 30.0, base: 80.0, pct: 37.5, why: 'big' }; delete o.epsIn; o.eps = null; o.per = null; o.roe = null; o.roeIn = undefined; };
      const L = LOAD('005930', (s) => { s.eps = null; s.per = null; s.roe = null; }, shape); const s = L.byT.get('005930');
      const co = L.coByT.get('005930'), corp = L.corp;
      const T = tabs(L, '005930'), more = page(L, '005930', 'value-more');
      out = { kind: FX.epsLineKind(s), naFor: FX.nioNaFor(s), base: RP.epsBase(co, 0), base2: RP.epsBase(co, 2), na: count(all(T) + more, C2.fix.nioNa),
        naUi: ui(all(T) + more, 'eps-na'), perBlank: (T.value.match(/data-blank="nioNa"/g) || []).length,
        fixing: count(all(T) + more, C2.fix.eps.split('{date}')[0]), total: count(all(T) + more, C2.fix.total), chk: count(all(T) + more, C2.fix.nioChk),
        dcf: (T.value.match(/data-ui-v2="co-dcf" data-edge="([a-z]+)"/) || [])[1] || null,
        decomp: (T.earn.match(/data-ui-v2="co-decomp" data-head="([a-z]+)"/) || [])[1] || null,
        inDcf: count(T.value.split('data-ui-v2="co-dcf"')[1] || '', C2.fix.nioNa) > 0,
        old: [RP.epsFixNeeded(corp, co), RP.nioNaNeeded(corp, co), OF.epsLineKind({ corp, cos: [co], force: true }), OF.epsLineKind({ corp, cos: [co] }),
          OF.epsLineKind({ corp, cos: [co], many: true }), text(renderToStaticMarkup(h(OF.EpsFixLine, { corp, cos: [co] }))).trim(),
          OF.corpFixState(corp).na.has('005930')] };""")
    assert got["kind"] == "na" and got["naFor"] is True and got["base"] == {"bad": True} and got["base2"] == {"bad": True}, got
    assert got["perBlank"] == 1 and got["na"] >= 3 and got["naUi"] == got["na"], got
    assert got["fixing"] == 0 and got["total"] == 0 and got["chk"] == 0, got
    assert got["dcf"] == "basis" and got["decomp"] == "basis" and got["inDcf"], got
    assert got["old"] == [False, True, "na", "na", None, C_NA, True], got



def test_two_stock_compare_growth_cell_says_which_line():
    """두 종목 비교의 '지금 가격이 가정하는 것' 칸 (compare.jsx compareCells growth): 같은 기준이 없어 "–" 일 때, 올해를 비운 회사의 줄이
    나와요 — 회사 전체 순이익으로 계산한 회사는 E1 계산 줄, PER·EPS·ROE 를 비운 회사는 비운 줄. '고치는 중' 줄은 어느 쪽에도 없어요."""
    got = run("""
      const chk = (o) => { o.nio3 = [null, null, null]; o.nioChk = [2023, 2024, 2025]; o.ni = [-56.4, 69.8, 62.1];
        o.epsIn = { ni: 99.4, b: 't', p: 'ttm', sh: 25830298, how: 'chk' }; o.eps = 385; o.per = 8.7;
        o.nioMin = { ok: true, nci: 0.9, base: 56.4, pct: 1.6, why: 'small' }; };
      const na = (o) => { o.nio3 = [null, 10, 12]; o.nioChk = [2025]; o.ni = [80.0, 70, 60]; o.shm = 10;
        o.nioMin = { ok: false, nci: 30.0, base: 80.0, pct: 37.5, why: 'big' }; delete o.epsIn; o.eps = null; o.per = null; o.roe = null; };
      const cellOf = (fs_, fc) => { const L = LOAD('005930', fs_, fc); const s = L.byT.get('005930');
        const g = CM.compareCells(s, L.coByT.get('005930'), { stocks: L.data.stocks, points: null, names: null, load: L, groups: null, row: null }).growth;
        return { text: g.text, note: g.note, edge: g.data && g.data.edge }; };
      out = { chk: cellOf((s) => { s.eps = 385; s.per = 8.7; }, chk), na: cellOf((s) => { s.eps = null; s.per = null; s.roe = null; }, na) };""")
    assert got["chk"] == {"text": "–", "note": C_CHK, "edge": "basis"}, got
    assert got["na"] == {"text": "–", "note": C_NA, "edge": "basis"}, got


NA_SHAPE = """
      const naShape = (o) => { o.nio3 = [null, 10, 12]; o.nioChk = [2025]; o.ni = [80.0, 70, 60]; o.r36 = 12.5; o.shm = 10; o.cash3 = [20, 18, 15];
        o.nioMin = { ok: false, nci: 30.0, base: 80.0, pct: 37.5, why: 'big' }; delete o.epsIn; o.eps = null; o.per = null; o.roe = null; o.roeIn = undefined; };
      const naData = (s) => { s.eps = null; s.per = null; s.roe = null; };
"""


def test_blanked_case_has_no_payout_on_the_whole_profit_and_no_basis_line_beside_the_blank_per():
    """(리뷰 S1 · N3) PER·EPS·ROE 를 비운 회사: 배당성향도 회사 전체 순이익으로 계산하지 않아요 (숫자도 '적자라' 줄도 없어요 — 카드 자리의
    줄은 Jack 의 2026-12-17 줄 「…배당성향을 비워 두었어요.」 이고 tests/test_v2_payout_nio.py 가 봐요). 가치 탭의 'PER은 … 이익 …' 기준
    줄도 PER "–" 옆에 없어요. 대조: 같은 회사가 비우지 않은 꼴이면 배당성향이 있어요."""
    got = run(NA_SHAPE + """
      const one = (na) => { const L = LOAD('005930', na ? naData : () => {}, (o) => { naShape(o); if (!na) { delete o.nioMin; delete o.nioChk; o.nio3 = [80.0, 70, 60]; } });
        const s = L.byT.get('005930'), co = L.coByT.get('005930');
        const more = page(L, '005930', 'value-more');
        return { po: K.payout(s, co), why: K.payoutWhyOf(s, co), basis: ui(page(L, '005930', 'value'), 'co-value-basis'),
          moreBasis: count(more, 'PER은 '),
          loss: count(page(L, '005930', 'div'), C2.co.div.payoutLoss) }; };
      out = { na: one(true), plain: one(false) };""")
    assert got["na"] == {"po": None, "why": None, "basis": 0, "moreBasis": 0, "loss": 0}, got
    assert got["plain"]["po"] is not None and got["plain"]["moreBasis"] == 1, got


def test_blanked_roe_rule_says_why_not_that_the_data_did_not_arrive():
    """(리뷰 S2) 보유 종목의 ROE 규칙: 검사가 ROE 를 비운 회사는 「ROE 자료를 받지 못해 …」 대신 Jack 의 줄 (공시 단위 확인과 같은 방식).
    다른 까닭으로 ROE 가 없는 회사는 예전 줄 그대로예요."""
    got = run(NA_SHAPE + """
      const one = (na) => { const L = LOAD('005930', naData, (o) => { naShape(o); if (!na) delete o.nioMin; });
        const s = L.byT.get('005930'), co = L.coByT.get('005930');
        const r = RU.evalRule({ id: 'roeFloor', check: 'checked', floor: 5, since: 2024 }, { t: '005930', cls: 'kr' }, s, co, null, null);
        const reason = { level: 'check', code: 'missing', rule: 'roeFloor', input: 'roe', fy: r.fy, ...(r.na ? { na: true } : {}) };
        const x = { t: '005930', cls: 'kr', rules: [{ ...r, kind: 'keep' }], reasons: [reason], unit: false, divDrops: [] };
        const html = renderToStaticMarkup(h(DY.HoldingRules, { x, names: new Map() })) + renderToStaticMarkup(h(DY.StatusLines, { x, names: new Map(), onConfirm() {} }));
        return { na: !!r.na, result: r.result, line: count(html, C2.fix.nioNa), missing: count(html, C2.daily.missing.split('{item}')[0] || 'zz') + count(html, '받지 못해') }; };
      out = { na: one(true), other: one(false) };""")
    assert got["na"] == {"na": True, "result": "missing", "line": 2, "missing": 0}, got
    assert got["other"]["na"] is False and got["other"]["line"] == 0 and got["other"]["missing"] >= 1, got


def test_blanked_case_with_a_whole_company_loss_has_no_payout_reason_line():
    """(리뷰 S-C 1) PER·EPS·ROE 를 비운 회사인데 회사 전체 순이익이 적자인 꼴 (블랙야크아이앤씨 478560 의 숫자: 회사 전체 −56.4억):
    payoutWhyOf 의 nioNa 막음이 없으면 「순이익이 없거나 적자라 배당성향을 계산하지 않았어요.」 가 나와요 (회사 전체 순이익을 지배주주 몫
    자리에 쓰는 셈). 지금은 배당성향도 그 이유 줄도 없어요. 대조: 같은 숫자에서 nioMin 만 뺀 꼴(비운 회사가 아님)은 그 줄이 나와요."""
    got = run(NA_SHAPE + """
      const lossShape = (o) => { naShape(o); o.ni = [-56.4, 69.8, 62.1]; };
      const one = (na) => { const L = LOAD('005930', naData, (o) => { lossShape(o); if (!na) delete o.nioMin; });
        const s = L.byT.get('005930'), co = L.coByT.get('005930');
        return { naCo: RP.nioNa(co), po: K.payout(s, co), why: K.payoutWhyOf(s, co), loss: count(page(L, '005930', 'div'), C2.co.div.payoutLoss) }; };
      out = { na: one(true), other: one(false) };""")
    assert got["na"] == {"naCo": True, "po": None, "why": None, "loss": 0}, got
    assert got["other"]["naCo"] is False and got["other"]["why"] == "loss" and got["other"]["loss"] == 1, got


def test_blanked_roe_reason_comes_through_the_daily_check_itself():
    """(리뷰 S-C 2) 보유 종목 매일 점검(rules.js evaluateHolding → reasonsOf)이 만든 이유를 그대로 화면에 넘겨요 (손으로 만든 이유가
    아니에요): 검사가 ROE 를 비운 회사의 이유에 na 가 실려 오고, HoldingRules · StatusLines · reasonView 가 Jack 의 줄을 보여 줘요 —
    「ROE 자료를 받지 못해 …」 가 아니에요. 대조: 다른 까닭으로 ROE 가 없는 회사는 예전 줄 그대로예요."""
    got = run(NA_SHAPE + """
      const rules = [{ id: 'roeFloor', kind: 'keep', check: 'checked', input: 'roe', since: 2024, floor: 5 }];
      const one = (na) => { const L = LOAD('005930', naData, (o) => { naShape(o); if (!na) delete o.nioMin; });
        const ctx = { byT: L.byT, coByT: L.coByT, pxDate: L.data.pxDate, usPxDate: L.data.usPxDate };
        const x = RU.evaluateHolding({ t: '005930', nk: '삼성전자', cls: 'kr', rules }, { holdings: [] }, ctx, { ok: false, missing: [] }, 10);
        const names = new Map();
        const html = renderToStaticMarkup(h(DY.HoldingRules, { x, names })) + renderToStaticMarkup(h(DY.StatusLines, { x, names, onConfirm() {} }));
        return { status: x.status, reasons: x.reasons.map((r) => [r.code, r.rule, !!r.na]),
          views: x.reasons.map((r) => DY.reasonView(r, x, names)).filter(Boolean).map((v) => v.pieces.join(' ')),
          line: count(html, C2.fix.nioNa), missing: count(html, '받지 못해') }; };
      out = { na: one(true), other: one(false) };""")
    assert got["na"] == {"status": "check", "reasons": [["missing", "roeFloor", True]], "views": [C_NA], "line": 2, "missing": 0}, got
    o = got["other"]
    assert o["reasons"] == [["missing", "roeFloor", False]] and o["line"] == 0 and o["missing"] >= 1, got
    assert len(o["views"]) == 1 and "받지 못해" in o["views"][0], got


def test_old_app_and_pick_receipts_show_the_blank_line():
    """(리뷰 S4) 예전 뱁새 기업분석의 투자지표: 비운 회사는 PER · ROE · 배당 칸 아래 '데이터가 없어요' 류 대신 그 줄 한 번. 종목 고르기의
    근거(Receipts): ROE 줄이 없어도 그 줄. 주가 분해 · DcfCard 는 숫자 대신 그 줄 (2.0 과 같아요). 대조: 비우지 않은 꼴(nioMin 없음)은 그 줄이 없고 예전 칸 글이 있어요."""
    got = run(NA_SHAPE + """
      const one = (na) => { const L = LOAD('005930', naData, (o) => { naShape(o); if (!na) delete o.nioMin; });
        const s = L.byT.get('005930'), co = L.coByT.get('005930');
        const old = renderToStaticMarkup(h(OLD.CompanyView, { data: L.corp, t: '005930', heldInfo: null, onBack() {}, onOpen() {}, onCompare() {}, setExplain() {} }));
        const rec = renderToStaticMarkup(h(PK.Receipts, { s, co, c: { total: null, scores: {} }, st: { points: {} }, load: L }));
        return { old: count(old, OF.FIX_NIO_NA), capLoss: count(old, '적자이거나 데이터가 없어요'), capDiv: count(old, '배당이 없거나 이익 데이터가 없어요'),
          rec: count(rec, C2.fix.nioNa) }; };
      out = { na: one(true), other: one(false) };""")
    assert got["na"] == {"old": 3, "capLoss": 0, "capDiv": 0, "rec": 1}, got     # 투자지표 · 주가 분해 · DcfCard 의 숫자 자리 (각 한 번)
    assert got["other"]["old"] == 0 and got["other"]["capLoss"] == 1 and got["other"]["rec"] == 0, got


def test_the_year_line_needs_eps_on_the_owners_basis():
    """(리뷰 S4) nioYear: 그 해를 검사가 비웠고 nio3 가 빈 칸이어도 EPS 가 지배주주 기준(epsIn.b "o")이 아니면 null."""
    got = run("""
      const co = (b) => ({ t: '005930', fy: 2025, nioChk: [2023], nio3: [10, 9, null], epsIn: { b, sh: 1000000, ni: 10 } });
      out = [RP.nioYear(co('o'), 2), RP.nioYear(co('t'), 2), RP.nioYear(co('s'), 2), RP.nioYear({ ...co('o'), nio3: [10, 9, 8] }, 2), RP.nioYear(co('o'), 1)];""")
    assert got == [2023, None, None, None, None], got


C_CHK = "공시된 지배주주 순이익이 다른 재무 숫자와 맞지 않아 PER·EPS·ROE는 회사 전체 순이익으로 계산했어요."
C_NA = "공시된 지배주주 순이익이 다른 재무 숫자와 맞지 않아 PER·EPS·ROE를 비워 두었어요."
C_YEAR = "{year}년 지배주주 순이익은 공시된 숫자끼리 맞지 않아 비워 두었어요."
