# -*- coding: utf-8 -*-
"""짧은 회계기간 배당 회사의 화면 (Jack, 2026-12-23 A 1a) — run in Node.

파이프라인이 dvLine 5 · dvPer 1 을 단 회사 (tests/test_kr_period_div.py): 2.0 은 다른 숨긴 배당수익률 줄과 같은 자리에 줄 1a
(co.div.periodHidden) 를 하나만 보이고, 막대 · 추세 · 1주당 배당 · 배당 감소 쌍이 없어요. 이미 다른 줄 (dvLine 2 · 4) 로 숨긴 회사는 그 줄
그대로예요 (한 자리에 줄 하나). 예전 앱은 기업분석 배당수익률 칸 밑에 같은 줄 하나 (corp.json dvPer · DART 배당수익률 dy 가 빈 칸일 때만).
배당이 0 인 회사 (이엠티) 는 줄이 없어요. 시험 데이터는 tests/fixtures/v2 의 삼성전자 줄에 2026-12-23 발행본의 배당 칸을 넣은 회사들이에요.
"""
import json
import os
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")
MODS = {"OLD": "src/corp.jsx", "D": "src/data.js", "TK": "src/tokens.js", "E": "src/v2/engine.js", "K": "src/v2/company.js",
        "CT": "src/v2/cotabs.jsx", "CP": "src/copy/v2.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
LINE_1A = "한 해에 여러 번 주는 배당을 한 번만 세고 있어, 고치는 동안 배당수익률을 비워 두었어요."   # Jack, 2026-12-23 (A 1a), 글자 그대로
RIGHTS = "유상증자로 주가 기준이 바뀌어서, 배당수익률은 다시 계산하는 동안 비워 두었어요."
CASES = {   # 2026-12-23 발행본의 배당 칸 (fy 2025) 을 파이프라인이 숨긴 모양으로
    "293940": dict(nk="신한알파리츠", dps=173.0, dps3=[173.0, 175.0, 642.0], dps3a=[None, None, None], dpsF=[None, None, None], divSt="nd",
                   dvLine=5, dvPer=1, price=5630.0),
    "330590": dict(nk="롯데리츠", dps=117.0, dps3=[117.0, 112.0, 103.0], dps3a=[None, None, None], dpsF=[None, None, None], divSt="nd",
                   dvLine=5, dvPer=1, price=3240.0),
    "448730": dict(nk="삼성FN리츠", dps=73.0, dps3=[73.0, 66.0, 65.0], dps3a=[None, None, None], dpsF=[None, None, None], divSt="nc",
                   dvLine=2, dvPer=1, price=4600.0),
    "232530": dict(nk="이엠티", dps=0.0, dps3=[0.0, 0.0, 0.0], dps3a=[0.0, 0.0, 0.0], dpsF=[None, None, None], divSt="zero", dyt=0.0, dy=0.0,
                   price=1000.0),
    "900001": dict(nk="롯데리츠 (오늘까지의 모양)", dps=117.0, dps3=[117.0, 112.0, 103.0], dps3a=[117.0, 112.0, 103.0], dpsF=[1.0, 1.0, 1.0],
                   divSt="same", dyt=3.61, dy=3.0, price=3240.0),
}
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-perdiv-")
        with open(os.path.join(tmp, "entry.js"), "w", encoding="utf-8") as f:
            f.write("".join(f"export * as {k} from {json.dumps(os.path.join(ROOT, v))};\n" for k, v in MODS.items()))
        exe = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
        r = subprocess.run([exe, os.path.join(tmp, "entry.js"), "--bundle", "--format=esm", "--platform=node", "--jsx=automatic",
                            "--loader:.js=jsx", "--charset=utf8", "--external:react", "--external:react-dom", f"--outfile={tmp}/b.mjs",
                            "--log-level=error"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        os.symlink(os.path.join(ROOT, "node_modules"), os.path.join(tmp, "node_modules"))
        _B["p"] = tmp
    return _B["p"]


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B.pop("p"), ignore_errors=True)


def run(body):
    code = ("import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "import fs from 'fs';\n"
            "const { OLD, D, TK, E, K, CT, CP } = B; const C2 = CP.C;\n"
            "console.warn = () => {}; console.info = () => {};\n"
            "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
            f"const DATA = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
            f"const CORP = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
            f"const CASES = {json.dumps(CASES, ensure_ascii=False)};\n"
            "const S0 = DATA.stocks.find((x) => x.t === '005930'), C0 = CORP.companies.find((x) => x.t === '005930');\n"
            "for (const t of Object.keys(CASES)) { DATA.stocks = DATA.stocks.filter((x) => x.t !== t); CORP.companies = CORP.companies.filter((x) => x.t !== t); }\n"
            "for (const [t, f] of Object.entries(CASES)) {\n"
            "  const row = { ...f, t, fy: 2025 }; const s = { ...S0, ...row }, c = { ...C0, ...row };\n"
            "  delete c.dvLine;                                   // dvLine 은 data.json 만 (파이프라인 그대로)\n"
            "  for (const o of [s, c]) { for (const k of ['dyt', 'dz', 'dy', 'dvPer', 'dvLine']) if (row[k] == null) delete o[k]; }\n"
            "  DATA.stocks.push(s); CORP.companies.push(c);\n"
            "}\n"
            "DATA.divCheck = { v: 1 };\n"
            "E.setDataShape(DATA);\n"
            "const LOAD = { status: 'ok', data: DATA, corp: CORP, fresh: { md: null, days: 0, stale: false }, byT: new Map(DATA.stocks.map((s) => [s.t, s])),"
            " coByT: new Map(CORP.companies.map((x) => [x.t, x])), preview: false };\n"
            "const S = (t) => LOAD.byT.get(t), O = (t) => LOAD.coByT.get(t);\n"
            "const tileOf = (html) => { const i = html.indexOf('>배당수익률<'); const e = html.indexOf('싼 값이', i); return i < 0 || e < 0 ? '' : html.slice(i, e); };\n"
            "const VIEW = (t) => { const tile = tileOf(renderToStaticMarkup(h(OLD.CompanyView, { data: CORP, t, heldInfo: null, onBack() {}, onOpen() {},"
            " onCompare() {}, setExplain() {} }))); const m = /data-div-line=\"perHidden\"[^>]*>([^<]*)</.exec(tile);"
            " return { line: m ? ent(m[1]) : null, payout: tile.includes('배당성향'), lines: (tile.match(/data-div-line=/g) || []).length,"
            " barsHidden: tile.includes('data-div-bars=\"perHidden\"'), trend: /증가|감소|유지/.test(tile), noData: tile.includes('3년 추이 데이터 없음') }; };\n"
            "const TAB = (t) => { const html = renderToStaticMarkup(h(CT.DivTab, { load: LOAD, s: S(t) })); const r = K.divKr(S(t), O(t));"
            " const notes = [...html.matchAll(/data-ui-v2=\"(co-div-[a-z-]+-hidden)\"[^>]*>([^<]*)</g)].map((m) => [m[1], ent(m[2])]);"
            " return { rule: r.rule, yieldPct: r.yieldPct, dps: r.dps, bars: html.includes('data-ui-v2=\"bars\"'), notes }; };\n"
            "let out;\n" + body + "\nconsole.log(JSON.stringify(out));")
    tmp = bundle_dir()
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=tmp)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=tmp, capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_line_is_jacks_line_in_both_apps():
    got = run("out = { v2: C2.co.div.periodHidden, old: D.OLD_DIV_PER_HIDDEN, ui: K.DIV_HIDDEN_UI.periodHidden };")
    assert got == {"v2": LINE_1A, "old": LINE_1A, "ui": "div-period-hidden"}


def test_2_0_shows_line_1a_once_where_the_yield_was_and_nothing_counted_per_period():
    got = run("out = {}; for (const t of ['293940', '330590']) out[t] = { key: K.divHiddenLine(S(t), O(t)), st: E.krDivState(S(t), O(t)),"
              " pairs: E.divCutPairs(S(t), O(t)), hist: E.krDivHistory(S(t), O(t)), tab: TAB(t),"
              " plan: E.annualDividend([{ s: S(t), shares: 10 }], 1400, LOAD.coByT) };")
    for t, g in got.items():
        assert g["key"] == "periodHidden"
        assert g["st"] == {"zero": False, "y": None, "now": None}
        assert g["pairs"] is None and g["hist"] is None                      # 배당 감소 쌍 · 막대 · 추세 없음
        assert g["tab"]["rule"] == "pays" and g["tab"]["yieldPct"] is None and g["tab"]["dps"] is None and not g["tab"]["bars"]
        assert g["tab"]["notes"] == [["co-div-period-hidden", LINE_1A]]      # 한 자리에 줄 하나
        # 매수 계획의 연 배당금: 빼고 계산하고 예전 줄 plan.divUnchecked 가 이름을 말해요 (nc 가 아니라 '주식 수가 바뀌어' 줄은 아니에요)
        assert g["plan"] == {"won": 0, "unknown": 0, "unchecked": [{"t": t, "nk": CASES[t]["nk"]}]}


def test_an_already_hidden_reit_keeps_its_own_line_in_2_0_and_the_old_app_says_line_1a():
    got = run("out = { key: K.divHiddenLine(S('448730'), O('448730')), tab: TAB('448730'), old: VIEW('448730') };")
    assert got["key"] == "rightsHidden" and got["tab"]["notes"] == [["co-div-rights-hidden", RIGHTS]]
    assert got["old"]["line"] == LINE_1A and got["old"]["lines"] == 1


def test_the_old_app_tile_says_line_1a_instead_of_a_one_period_payout():
    got = run("out = { a: VIEW('293940'), was: VIEW('900001'), zero: VIEW('232530') };")
    assert got["a"]["line"] == LINE_1A and got["a"]["lines"] == 1 and not got["a"]["payout"]
    # #287 review S2: no per-period bars, no 증가·감소·유지 and no untrue "데이터 없음" above line 1a
    assert got["a"]["barsHidden"] and not got["a"]["trend"] and not got["a"]["noData"]
    assert not got["was"]["barsHidden"]
    assert got["was"]["line"] is None and got["was"]["payout"]               # dvPer 없는 회사는 예전 그대로
    assert got["zero"]["line"] is None


def test_a_zero_dividend_company_keeps_its_zero_and_no_line():
    got = run("out = { key: K.divHiddenLine(S('232530'), O('232530')), st: E.krDivState(S('232530'), O('232530')), tab: TAB('232530') };")
    assert got["key"] is None and got["st"] == {"zero": True, "y": 0} and got["tab"]["notes"] == []
