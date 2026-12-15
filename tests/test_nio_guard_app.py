# -*- coding: utf-8 -*-
"""지배주주 순이익 검사 (2026-12-15 · fetch_data.py nio_guard) 가 비운 숫자를 앱이 어떻게 보여 주는지 고정해요. 앱은 바꾸지 않았어요:
파이프라인이 corp.json 에 쓰는 모양 그대로 (어긋난 해의 nio3 가 빈 칸 · nioChk = 비운 해 · 올해를 비웠으면 epsIn.b "t" · how "chk").

- 올해를 비운 회사 (블랙야크아이앤씨 꼴: 지배주주 0.9억 · 회사 전체 −56.4억): 승인된 문구 중 참인 것만 나와요.
  · '이 회사는 지배주주 몫 순이익을 따로 공시하지 않아 …' 줄은 나오지 않아요 (how total 에만 — 이 회사는 공시했는데 다른 숫자와 맞지 않았어요)
  · '고치는 중' 줄도 나오지 않아요 (다시 읽은 뒤의 총 순이익 회사)
  · 배당성향: 「순이익이 없거나 적자라 배당성향을 계산하지 않았어요.」 (회사 전체 순이익이 적자 — 참이에요)
  · 지금 가격이 가정하는 것 · 주가는 무엇으로 움직였나: 같은 기준이 없어 카드가 없어요 (지금 앱의 총 순이익 회사 규칙 그대로 · 줄 없음 —
    Jack 에게 물을 줄 초안은 PR 설명에)
- 지난해 전 해(2년 전)만 비운 회사 (HEM파마 꼴): 주가는 무엇으로 움직였나가 「사업보고서 자료가 모자라 나눠 볼 수 없어요.」 (say-why 18 —
  2년 전 순이익이 빈 칸일 때의 줄). 예전 값 0.0 이었을 때는 「적자인 해가 있어서 …」 였어요.
- 예전 뱁새: 같은 회사에 줄이 없어요 (repair.js · fixnote.jsx 의 총 순이익 규칙 그대로)."""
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
        "Y": "src/v2/y2022.js", "FX": "src/v2/fix.js", "RP": "src/repair.js", "OF": "src/fixnote.jsx"}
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
    "const { E, K, CO, CP, UI, Y, FX, RP, OF } = B; const C2 = CP.C;\n"
    "console.warn = () => {}; console.info = () => {};\n"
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
    got = run("""
      // 블랙야크아이앤씨 꼴: 올해 · 지난해 · 2년 전 지배주주 순이익을 비움 · 회사 전체 순이익은 적자 · EPS 는 회사 전체 TTM (how chk)
      const shape = (how) => (o) => { o.nio3 = [null, null, null]; o.nioChk = [2023, 2024, 2025]; o.ni = [-56.4, 69.8, 62.1];
        o.epsIn = { ni: 99.4, b: 't', p: 'ttm', sh: 25830298, how }; o.eps = 385; o.per = 8.7; o.cash3 = [28.32, 20.93, 0]; o.roeIn = undefined;
        if (how === 'total') o.epsIn.nci = true; };
      const one = (how) => { const L = LOAD('005930', (s) => { s.eps = 385; s.per = 8.7; }, shape(how)); const T = tabs(L, '005930');
        const co = L.coByT.get('005930'), corp = L.corp;
        return { total: count(all(T), C2.fix.total), fixing: count(all(T), C2.fix.eps.split('{date}')[0]), payLoss: count(T.div, C2.co.div.payoutLoss),
          payWhy: K.payoutWhyOf(L.byT.get('005930'), co), dcf: ui(T.value, 'co-dcf'), decomp: ui(T.earn, 'co-decomp'),
          gone: FX.epsBasisCardGone(L.byT.get('005930')), base: RP.epsBase(co, 0), fixFor: FX.epsFixFor(L.byT.get('005930')),
          old: [RP.epsTotalNeeded(corp, co), RP.epsFixNeeded(corp, co), OF.epsLineKind({ corp, cos: [co], force: true }),
            OF.epsLineKind({ corp, cos: [co] })] }; };
      out = { chk: one('chk'), total: one('total') };""")
    c = got["chk"]
    assert c["total"] == 0 and c["fixing"] == 0 and c["fixFor"] is False, c          # 참이 아닌 두 줄은 없어요
    assert c["payLoss"] == 1 and c["payWhy"] == "loss", c                            # 회사 전체 순이익이 적자: 참이에요
    assert c["dcf"] == 0 and c["decomp"] == 0 and c["gone"] is True and c["base"] == {"bad": True}, c   # 카드가 없어요 (줄 없음 · 지금 규칙)
    assert c["old"] == [False, False, None, None], c                                 # 예전 뱁새도 줄이 없어요
    # 대조: 지배주주 줄이 없는 회사 (how total · 소수주주 있음) 는 승인된 '따로 공시하지 않아' 줄이 나와요 — chk 와 갈리는 곳
    t = got["total"]
    assert t["total"] >= 1 and t["old"][0] is True and t["old"][3] == "total", t


def test_older_year_blanked_says_the_report_data_is_short():
    got = run("""
      // HEM파마 꼴: 2023 (2년 전) 지배주주 순이익만 비움 · 올해는 지배주주 (b o) · 지금 EPS 는 적자
      const shape = (n2) => (o) => { o.nio3 = [-238.4, -76.5, n2]; o.ni = [-237.2, -76.5, -116.7]; o.r36 = 58.5;
        o.epsIn = { ni: -134.9, b: 'o', p: 'ttm', sh: 7253247, how: 'code' }; o.eps = -1860; o.per = null; if (n2 === null) o.nioChk = [2023]; };
      const one = (n2) => { const L = LOAD('005930', (s) => { s.eps = -1860; s.per = null; }, shape(n2)); const html = page(L, '005930', 'earn');
        return { why: (html.match(/data-ui-v2="co-decomp-why" data-why="([a-z]+)"/) || [])[1] || null, report: count(html, C2.co.decomp.noReport),
          loss: count(html, C2.co.decomp.none), d: K.decompose(L.coByT.get('005930')).why }; };
      out = { after: one(null), before: one(0.0) };""")
    assert got["after"] == {"why": "report", "report": 1, "loss": 0, "d": "missing"}, got
    assert got["before"] == {"why": None, "report": 0, "loss": 1, "d": "loss"}, got


def test_the_check_line_is_off_while_its_text_is_null_and_takes_the_cards_place_once_set():
    """(리뷰 #262 S1 준비) 올해를 비운 회사의 줄은 글자 하나가 정해요: 2.0 C.fix.nioChk · 예전 뱁새 FIX_NIO_CHK. Jack 의 문구 전에는 둘 다
    null 이라 줄이 없고 카드가 빠져요 (위 시험 그대로). 글자가 생기면 지금 가격이 가정하는 것 · 직접 계산해 보기 · 주가 분해 카드가 숫자 대신
    그 줄을 보여 주고 (총 순이익 줄처럼), PER 자리에도 그 줄이 나와요. 여기서는 시험용 글자를 넣어 봐요 (화면에 나가는 문구가 아니에요)."""
    got = run("""
      const LINE = 'NIOCHK-TEST-LINE';
      const shape = (o) => { o.nio3 = [null, null, null]; o.nioChk = [2023, 2024, 2025]; o.ni = [-56.4, 69.8, 62.1]; o.r36 = 12.5;
        o.epsIn = { ni: 99.4, b: 't', p: 'ttm', sh: 25830298, how: 'chk' }; o.eps = 385; o.per = 8.7; o.roeIn = undefined; };
      const one = () => { const L = LOAD('005930', (s) => { s.eps = 385; s.per = 8.7; }, shape); const s = L.byT.get('005930');
        const co = L.coByT.get('005930'), corp = L.corp;
        const value = page(L, '005930', 'value'), more = page(L, '005930', 'value-more'), earn = page(L, '005930', 'earn');
        const T = tabs(L, '005930');
        return { kind: FX.epsLineKind(s), gone: FX.epsBasisCardGone(s), fixFor: FX.epsFixFor(s),
          dcf: (value.match(/data-ui-v2="co-dcf" data-edge="([a-z]+)"/) || [])[1] || null, calc: (more.match(/data-ui-v2="co-calc"[^>]*data-edge="([a-z]+)"/) || [])[1] || null,
          decomp: (earn.match(/data-ui-v2="co-decomp" data-head="([a-z]+)"/) || [])[1] || null,
          line: count(all(T) + more, LINE), chkUi: ui(all(T) + more, 'eps-chk'), total: count(all(T) + more, C2.fix.total),
          inDcf: count(value.split('data-ui-v2="co-dcf"')[1] || '', LINE) > 0, inCalc: count(more.split('data-ui-v2="co-calc"')[1] || '', LINE) > 0,
          inDecomp: count(earn.split('data-ui-v2="co-decomp"')[1] || '', LINE) > 0,
          old: [OF.epsLineKind({ corp, cos: [co], force: true }), OF.epsLineKind({ corp, cos: [co] }),
            OF.epsLineKind({ corp, cos: [co], force: true, chkLine: LINE }), OF.epsLineKind({ corp, cos: [co], chkLine: LINE }),
            OF.epsLineKind({ corp, cos: [co], many: true, chkLine: LINE }),
            text(renderToStaticMarkup(h(OF.EpsFixLine, { corp, cos: [co], force: true }))).trim(),
            text(renderToStaticMarkup(h(OF.EpsFixLine, { corp, cos: [co], force: true, chkLine: LINE }))).trim(),
            text(renderToStaticMarkup(h(OF.EpsFixLine, { corp, cos: [co], force: true, chkLine: LINE, lang: 'en' }))).trim()],
          oldState: OF.corpFixState(corp).chk.has('005930'), need: RP.epsChkNeeded(corp, co) }; };
      const off = one();
      const nulls = [C2.fix.nioChk, OF.FIX_NIO_CHK];
      C2.fix.nioChk = LINE;
      const on = one();
      C2.fix.nioChk = null;
      out = { off, on, nulls };""")
    assert got["nulls"] == [None, None]                                     # Jack 의 문구 전: 두 앱 모두 null
    off, on = got["off"], got["on"]
    assert off["kind"] == "eps" and off["gone"] is True and off["fixFor"] is False, off
    assert off["dcf"] is None and off["calc"] is None and off["decomp"] is None and off["line"] == 0 and off["chkUi"] == 0, off
    assert off["old"][:2] == [None, None] and off["old"][5] == "" and off["total"] == 0, off
    # 글자가 생기면: 세 카드가 숫자 대신 그 줄 (총 순이익 줄은 여전히 없어요) · PER 자리에도
    assert on["kind"] == "chk" and on["gone"] is False and on["fixFor"] is True, on
    assert on["dcf"] == "basis" and on["calc"] == "basis" and on["decomp"] == "basis", on
    assert on["inDcf"] and on["inCalc"] and on["inDecomp"] and on["line"] >= 4 and on["chkUi"] == on["line"] and on["total"] == 0, on
    # 예전 뱁새: 한 회사 칸에서만 (여러 회사 칸 · 영어 화면은 없어요)
    assert on["old"][2:5] == ["chk", "chk", None] and on["old"][6] == "NIOCHK-TEST-LINE" and on["old"][7] == "", on
    assert on["oldState"] is True and on["need"] is True
