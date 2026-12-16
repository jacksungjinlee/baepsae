# -*- coding: utf-8 -*-
"""예전 뱁새 기업분석 배당수익률 칸: 분할 · 무상증자로 다시 계산한 회사의 3년 막대와 증가 · 감소 · 유지 (2026-12-16) — run in Node.

예전에는 사업보고서의 주당 배당(corp.json dps3)을 그대로 견줘서(dps3[0] < dps3[1] × 0.97 → 감소), 분할 · 무상증자로 1주당 숫자만 작아진
회사에도 '감소'를 붙였어요. 2026-12-16 발행에서 리노공업 058470 3,000 → 800원 (5:1 분할, 지금 1주 기준 600 → 800원) 등.
이제 2.0 이 지금 1주 기준으로 다시 계산하는 회사(divSt "adj")만, 2.0 배당 탭이 막대를 그리는 때에 2.0 과 같은 지금 1주 기준 숫자
(dps3a, 원 단위)로 막대와 이름표(예전 그대로 ±3%)를 정하고, 2.0 이 그 줄을 보이는 곳에만 2.0 의 줄(barsAdjNote)을 글자 그대로
보여요 (src/data.js krDivAdjBars). 그 밖의 회사(same · zero · nc · nd · 없음, 배당 0, 작년 숫자 없음, 확인된 배당수익률 없음)는
main 과 똑같이 그려요: MAIN_BAND 는 main(79411c33)의 막대 · 이름표 JSX 를 그대로 옮겨 둔 것이고, 그 글자가 칸에 그대로 있는지 봐요.
시험 데이터는 tests/fixtures/v2 (data.json · corp.json) 의 삼성전자 줄에 2026-12-16 발행의 배당 칸을 넣은 가상 회사들이에요: 그날의
발행을 읽지 않아요. 두 앱의 실제 컴포넌트(예전 CompanyView · 2.0 DivTab)를 react-dom/server 로 그려서 견줘요.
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
BARS_ADJ = "주식 수가 달라지기 전인 {years}년 배당은 지금 1주 기준으로 다시 계산했어요."     # 2.0 C.co.div.barsAdjNote (chat 2026-11-07), 글자 그대로
NO_DATA = "3년 추이 데이터 없음"                                                           # 예전 뱁새 그대로 (배당 기록이 없을 때)

# 2026-12-16 발행의 배당 칸 (fy 2025): 이름, dps, dps3, dps3a, dpsF, divSt, dyt
#  → main 의 이름표 (사업보고서 숫자), 이제 이름표, 이제 막대 (지금 1주 기준 원, 오래된 해 먼저), 줄의 해
CONVERTED = {
    "058470": ("리노공업", 800.0, [800.0, 3000.0, 3000.0], [800.0, 600.0, 600.0], [1.0, 5.0, 5.0], "adj", 1.53, "감소", "증가", [600, 600, 800], "2023·2024"),
    "082920": ("비츠로셀", 260.0, [260.0, 460.0, 250.0], [260.0, 230.0, 125.0], [1.0, 2.0, 2.0], "adj", 1.08, "감소", "증가", [125, 230, 260], "2023·2024"),
    "000670": ("영풍", 5.0, [5.0, 50.0, 10000.0], [5.0, 5.0, 1000.0], [1.0, 10.0, 10.0], "adj", 0.02, "감소", "유지", [1000, 5, 5], "2023·2024"),
    "194370": ("제이에스코퍼레이션", 600.0, [600.0, 1000.0, 900.0], [600.0, 500.0, 450.0], [1.0, 2.0, 2.0], "adj", 5.14, "감소", "증가", [450, 500, 600], "2023·2024"),
    "000860": ("강남제비스코", 250.0, [250.0, 500.0, 500.0], [250.0, 250.0, 250.0], [1.0, 2.0, 2.0], "adj", 1.89, "감소", "유지", [250, 250, 250], "2023·2024"),
    "460940": ("피앤에스로보틱스", 40.0, [40.0, 50.0, 0.0], [40.0, 25.0, 0.0], [1.0, 2.0, None], "adj", 0.66, "감소", "증가", [0, 25, 40], "2024"),
    "217190": ("제너셈", 50.0, [50.0, 75.0, 0.0], [50.0, 50.0, 0.0], [1.0, 1.5, None], "adj", 0.98, "감소", "유지", [0, 50, 50], "2024"),
    "072990": ("에이치시티", 45.0, [45.0, 90.0, 0.0], [45.0, 45.0, 0.0], [1.0, 2.0, None], "adj", 1.57, "감소", "유지", [0, 45, 45], "2024"),
    "419120": ("산돌", 100.0, [100.0, 180.0, 180.0], [100.0, 90.0, 90.0], [1.0, 2.0, 2.0], "adj", 3.82, "감소", "증가", [90, 90, 100], "2023·2024"),
    "415380": ("스튜디오삼익", 100.0, [100.0, 250.0, 0.0], [100.0, 83.33, 0.0], [1.0, 3.0, None], "adj", 4.55, "감소", "증가", [0, 83, 100], "2024"),
    "064960": ("SNT모티브", 1700.0, [1700.0, 1700.0, 1600.0], [1700.0, 850.0, 800.0], [1.0, 2.0, 2.0], "adj", 6.43, "유지", "증가", [800, 850, 1700], "2023·2024"),
    "212560": ("네오오토", 200.0, [200.0, 200.0, 150.0], [200.0, 133.33, 100.0], [1.0, 1.5, 1.5], "adj", 1.28, "유지", "증가", [100, 133, 200], "2023·2024"),
    "049520": ("유아이엘", 400.0, [400.0, 400.0, 0.0], [400.0, 266.67, 0.0], [1.0, 1.5, None], "adj", 10.81, "유지", "증가", [0, 267, 400], "2024"),
    "900003": ("adj · 무상증자를 빼고도 줄임 (헥토파이낸셜)", 220.0, [220.0, 350.0, 350.0], [220.0, 233.33, 233.33], [1.0, 1.5, 1.5], "adj", 0.87, "감소", "감소", [233, 233, 220], "2023·2024"),
}
# main 과 똑같이 그리는 회사: 이름, 칸
AS_BEFORE = {
    "336680": ("탑런토탈솔루션 (nc: 2.0 도 해마다 견주지 않아요)", dict(dps=75.0, dps3=[75.0, 100.0, 350.0], dps3a=[75.0, 50.0, None], dpsF=[1.0, 2.0, None], divSt="nc", dyt=3.15)),
    "900001": ("same · 늘림 (삼성전자)", dict(dps=1668.0, dps3=[1668.0, 1446.0, 1444.0], dps3a=[1668.0, 1446.0, 1444.0], dpsF=[1.0, 1.0, 1.0], divSt="same", dyt=0.97)),
    "900002": ("same · 진짜 감소", dict(dps=500.0, dps3=[500.0, 1000.0, 1000.0], dps3a=[500.0, 1000.0, 1000.0], dpsF=[1.0, 1.0, 1.0], divSt="same", dyt=1.0)),
    "900004": ("nc · 주식 수가 바뀐 해 (한화에어로스페이스)", dict(dps=7000.0, dps3=[7000.0, 3500.0, 1800.0], dps3a=[7000.0, None, 1800.0], dpsF=[1.0, None, 1.0], divSt="nc", dyt=1.04)),
    "900005": ("nc · 확인된 수익률 없음", dict(dps=300.0, dps3=[300.0, 500.0, 300.0], dps3a=[None, None, None], dpsF=[None, None, None], divSt="nc")),
    "900010": ("nd · 배율을 알 수 없음", dict(dps=135.0, dps3=[135.0, 158.0, 157.0], dps3a=[135.0, None, None], dpsF=[1.0, None, None], divSt="nd", dyt=4.0)),
    "900011": ("same · 0 으로 줄임 (메리츠금융지주)", dict(dps=0.0, dps3=[0.0, 1350.0, 2360.0], dps3a=[0.0, 1350.0, 2360.0], dpsF=[None, 1.0, 1.0], divSt="same", dyt=0.0)),
    "900012": ("zero · 세 해 모두 0", dict(dps=0.0, dps3=[0.0, 0.0, 0.0], dps3a=[0.0, 0.0, 0.0], dpsF=[1.0, 1.0, 1.0], divSt="zero", dyt=0.0)),
    "900013": ("adj · 작년 숫자 없음 (대교)", dict(dps=60.0, dps3=[60.0, None, None], dps3a=[120.0, None, None], dpsF=[0.5, None, None], divSt="adj", dyt=8.43)),
    "900014": ("same · 작년 숫자 없음 · 확인된 수익률 없음", dict(dps=60.0, dps3=[60.0, None, 50.0], dps3a=[60.0, None, 50.0], dpsF=[1.0, None, 1.0], divSt="same")),
    "900015": ("same · 늘림 · 확인된 수익률 없음", dict(dps=500.0, dps3=[500.0, 400.0, 300.0], dps3a=[500.0, 400.0, 300.0], dpsF=[1.0, 1.0, 1.0], divSt="same")),
    "900016": ("배당 기록 없음", dict(dps3=[None, None, None], dps3a=[None, None, None], dpsF=[None, None, None], divSt="nd")),
    "900019": ("same · 1% 줄임 (예전 ±3% 유지)", dict(dps=990.0, dps3=[990.0, 1000.0, 1000.0], dps3a=[990.0, 1000.0, 1000.0], dpsF=[1.0, 1.0, 1.0], divSt="same", dyt=1.0)),
    "900020": ("adj · 이번 해를 지금 1주 기준으로 못 바꿈", dict(dps=300.0, dps3=[300.0, 200.0, 100.0], dps3a=[None, 100.0, 50.0], dpsF=[None, 2.0, 2.0], divSt="adj", dyt=2.0)),
    "900021": ("adj · 확인된 수익률 없음 (2.0 배당 탭도 막대가 없어요)", dict(dps=300.0, dps3=[300.0, 600.0, 600.0], dps3a=[300.0, 300.0, 300.0], dpsF=[1.0, 2.0, 2.0], divSt="adj")),
    "900022": ("adj · 0 으로 줄임 (SK증권)", dict(dps=0.0, dps3=[0.0, 1.0, 2.0], dps3a=[0.0, 2.0, 4.0], dpsF=[None, 0.5, 0.5], divSt="adj", dyt=0.0)),
    "900023": ("adj · 배당수익률 30% 넘음 (믿지 않아요)", dict(dps=300.0, dps3=[300.0, 600.0, 600.0], dps3a=[300.0, 300.0, 300.0], dpsF=[1.0, 2.0, 2.0], divSt="adj", dyt=35.0)),
}
# 이번 해도 다시 계산한 adj (dpsF[0] ≠ 1: 마지막 사업보고서 뒤에 주식 수가 바뀜, 2026-12-16 발행에서 37곳): main 과 똑같이 그려요 (#265 리뷰 B1).
# 2.0 은 barsAdj 줄을 이번 해 숫자 밑의 adjNote 와 함께 보이는데, 예전 칸에는 그 숫자가 없어서 줄만 보이면 이번 해가 그대로인 것처럼 읽혀요.
AFTER_REPORT = {
    "010120": ("LS ELECTRIC (2026 5:1 분할, 세 해 같은 배율)", dict(dps=3000.0, dps3=[3000.0, 2900.0, 2800.0], dps3a=[600.0, 580.0, 560.0], dpsF=[5.0, 5.0, 5.0], divSt="adj", dyt=0.41)),
    "262840": ("아이퀘스트 (2026 병합, 2023 은 배율 1)", dict(dps=70.0, dps3=[70.0, 43.0, 100.0], dps3a=[140.0, 86.0, 100.0], dpsF=[0.5, 0.5, 1.0], divSt="adj", dyt=4.76)),
    "900018": ("adj · 결산 뒤 병합 (세 해 모두 다시 계산)", dict(dps=60.0, dps3=[60.0, 50.0, 40.0], dps3a=[120.0, 100.0, 80.0], dpsF=[0.5, 0.5, 0.5], divSt="adj", dyt=8.43)),
    "900024": ("adj · 이번 해만 다시 계산, 앞 해 0 (알테오젠)", dict(dps=371.0, dps3=[371.0, 0.0, 0.0], dps3a=[285.38, 0.0, 0.0], dpsF=[1.3, None, None], divSt="adj", dyt=0.16)),
}
AS_BEFORE.update(AFTER_REPORT)
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-olddiv-")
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


def cases():
    out = {}
    for t, (nk, dps, dps3, dps3a, dpsF, st, dyt, *_rest) in CONVERTED.items():
        out[t] = dict(nk=nk, dps=dps, dps3=dps3, dps3a=dps3a, dpsF=dpsF, divSt=st, dyt=dyt)
    for t, (nk, fields) in AS_BEFORE.items():
        out[t] = dict(fields, nk=nk)
    return out


def run(body):
    """시험 데이터의 삼성전자 줄을 바탕으로 가상 회사를 넣은 data.json · corp.json (exact data). VIEW(t): 예전 CompanyView 의 배당수익률 칸 ·
    MAIN_BAND(c): main 의 막대 · 이름표 (사업보고서 숫자 c.dps3) · TAB(t): 2.0 DivTab 의 규칙 · 막대 · 줄."""
    code = ("import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "import fs from 'fs';\n"
            "const { OLD, D, TK, E, K, CT, CP } = B; const C2 = CP.C, C = TK.C;\n"
            "console.warn = () => {}; console.info = () => {};\n"
            "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
            f"const DATA = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
            f"const CORP = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
            f"const CASES = {json.dumps(cases(), ensure_ascii=False)};\n"
            "const S0 = DATA.stocks.find((x) => x.t === '005930'), C0 = CORP.companies.find((x) => x.t === '005930');\n"
            # 시험 데이터에 같은 코드의 회사가 있으면(058470 등) 빼고 넣어요
            "for (const t of Object.keys(CASES)) { DATA.stocks = DATA.stocks.filter((x) => x.t !== t); CORP.companies = CORP.companies.filter((x) => x.t !== t); }\n"
            "for (const [t, f] of Object.entries(CASES)) {\n"
            "  const row = { ...f, t, fy: 2025 }; const s = { ...S0, ...row, dy: null }, c = { ...C0, ...row };\n"
            "  for (const o of [s, c]) { if (row.dyt == null) delete o.dyt; if (row.dps == null) delete o.dps; }\n"
            "  DATA.stocks.push(s); CORP.companies.push(c);\n"
            "}\n"
            "DATA.divCheck = { v: 1 };   // v19.1b 뒤의 발행처럼 (2.0 은 divCheck 가 있는 파일만 지금 1주 기준 숫자를 읽어요)\n"
            "E.setDataShape(DATA);\n"
            "const LOAD = { status: 'ok', data: DATA, corp: CORP, fresh: { md: null, days: 0, stale: false }, byT: new Map(DATA.stocks.map((s) => [s.t, s])),"
            " coByT: new Map(CORP.companies.map((x) => [x.t, x])), preview: false };\n"
            "const S = (t) => LOAD.byT.get(t), O = (t) => LOAD.coByT.get(t);\n"
            # main(79411c33) src/corp.jsx 의 dpsTrend 와 배당수익률 칸 band 를 그대로 옮겼어요 (사업보고서 숫자 c.dps3)
            "const MAIN_BAND = (c) => {\n"
            "  const dpsTrend = (() => { const d3 = c.dps3; if (!d3 || d3[0] == null) return null; const [cur, prv, lwf] = d3; if (prv == null) return null;\n"
            "    if (cur > prv * 1.03) return { w: '증가', col: C.teal }; if (cur < prv * 0.97) return { w: '감소', col: C.coral }; return { w: '유지', col: C.sub }; })();\n"
            "  return renderToStaticMarkup(c.dps3 && c.dps3[0] != null ? h('div', { style: { height: 20, display: 'flex', alignItems: 'flex-end', gap: 3 } },\n"
            "    [c.dps3[2], c.dps3[1], c.dps3[0]].map((v, i) => { const mx = Math.max(...c.dps3.filter((x) => x != null), 1);\n"
            "      return v == null ? null : h('div', { key: i, style: { width: 14, height: Math.max((v / mx) * 18, 2), borderRadius: 2, background: i === 2 ? C.ink : '#C7CEDB' } }); }),\n"
            "    dpsTrend && h('span', { style: { fontSize: 10, fontWeight: 800, color: dpsTrend.col, marginLeft: 5 } }, dpsTrend.w))\n"
            "    : h('div', { style: { height: 16, fontSize: 10.5, color: C.faint, display: 'flex', alignItems: 'center' } }, '3년 추이 데이터 없음'));\n"
            "};\n"
            "const LABEL = (band) => { const m = />(증가|감소|유지)<\\/span>/.exec(band); return m ? m[1] : null; };\n"
            "const tileOf = (html) => { const i = html.indexOf('>배당수익률<'); const e = html.indexOf('싼 값이', i); return i < 0 || e < 0 ? '' : html.slice(i, e); };\n"
            "const VIEW = (t) => { const tile = tileOf(renderToStaticMarkup(h(OLD.CompanyView, { data: CORP, t, heldInfo: null, onBack() {}, onOpen() {},"
            " onCompare() {}, setExplain() {} }))); const m = /data-div-line=\"([^\"]+)\"[^>]*>([^<]*)</.exec(tile);"
            " return { tile, label: LABEL(tile), line: m ? m[1] : null, lineText: m ? ent(m[2]) : null, lines: (tile.match(/data-div-line=/g) || []).length }; };\n"
            "const TAB = (t) => { const html = renderToStaticMarkup(h(CT.DivTab, { load: LOAD, s: S(t) })); const r = K.divKr(S(t), O(t));"
            " const b0 = html.indexOf('data-ui-v2=\"bars\"'), b1 = b0 < 0 ? -1 : html.indexOf('data-ui-v2=', b0 + 10);"
            " const bars = b0 < 0 ? null : [...html.slice(b0, b1 > 0 ? b1 : undefined).matchAll(/data-year=\"(\\d+)\" data-v=\"([^\"]+)\"/g)].map((m) => Number(m[2]));"
            " const note = (ui) => { const m = new RegExp('data-ui-v2=\"' + ui + '\"[^>]*>([^<]*)<').exec(html); return m ? ent(m[1]) : null; };"
            " return { rule: r.rule, bars, barsAdj: note('co-bars-adj'), dpsAdj: note('co-dps-adj') }; };\n"
            "let out;\n" + body + "\nconsole.log(JSON.stringify(out));")
    tmp = bundle_dir()
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=tmp)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=tmp, capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_line_is_2_0s_approved_string_byte_for_byte():
    got = run("out = { old: D.OLD_DIV_BARS_ADJ, v2: C2.co.div.barsAdjNote };")
    assert got["old"] == got["v2"] == BARS_ADJ


def test_split_pages_compare_on_todays_share():
    """분할 · 무상증자로 다시 계산한 회사: 막대와 이름표는 지금 1주 기준 숫자로 (main 의 사업보고서 숫자 막대는 없어요), 줄은 2.0 의 글자로.
    2026-12-16 발행의 10곳(감소 → 증가 · 유지)과 3곳(유지 → 증가), 무상증자를 빼고도 줄인 회사는 그대로 감소."""
    # 지금 1주 기준 막대(오래된 해 먼저)를 main 의 그리기에 넣으면 나오는 글자가 칸에 그대로 있어야 해요
    want = json.dumps({t: list(reversed(v[9])) for t, v in CONVERTED.items()})
    got = run(f"const WANT = {want};"
              " out = Object.fromEntries(Object.keys(WANT).map((t) => { const c = O(t); const v = VIEW(t);"
              " return [t, { label: v.label, line: v.line, lineText: v.lineText, lines: v.lines, mainLabel: LABEL(MAIN_BAND(c)),"
              " hasMain: v.tile.includes(MAIN_BAND(c)), hasConv: v.tile.includes(MAIN_BAND({ ...c, dps3: WANT[t] })), fn: D.krDivAdjBars(c) }]; }));")
    for t, (nk, _dps, _d3, _a, _f, _st, _dyt, before, after, bars, years) in CONVERTED.items():
        g = got[t]
        assert g["mainLabel"] == before, (t, nk, g)                       # main 은 사업보고서 숫자로 이 이름표였어요
        assert g["label"] == after, (t, nk, g)
        assert g["hasConv"] and not g["hasMain"], (t, nk, g)              # 막대 · 이름표는 지금 1주 기준 숫자로 (main 의 막대가 아니에요)
        assert g["fn"]["d3"] == list(reversed(bars)), (t, g["fn"])
        assert (g["line"], g["lineText"], g["lines"]) == ("barsAdj", BARS_ADJ.format(years=years), 1), (t, g)
    for t in ("058470", "082920", "000670", "194370", "000860", "460940", "217190", "072990", "419120", "415380"):
        assert got[t]["mainLabel"] == "감소" and got[t]["label"] != "감소", t
    assert got["900003"]["label"] == "감소"                               # 지금 1주 기준으로도 줄었으면 그대로 감소


def test_everything_else_renders_as_on_main():
    """same · zero · nc · nd · 배당 기록 없음 · 0 으로 줄임 · 작년 숫자 없음 · 확인된 수익률 없음 · 30% 넘는 수익률: main 의 막대 · 이름표가
    글자 하나까지 그대로 있고 줄이 없어요. 탑런토탈솔루션(nc)은 main 처럼 감소 (2.0 도 해마다 견주지 않는 회사: 이번에 고치지 않았어요)."""
    got = run("out = Object.fromEntries(Object.keys(CASES).map((t) => { const c = O(t); const v = VIEW(t); const mb = MAIN_BAND(c);"
              " return [t, { hasMain: v.tile.includes(mb), lines: v.lines, label: v.label, mainLabel: LABEL(mb), noData: mb.includes('3년 추이 데이터 없음'),"
              " fn: D.krDivAdjBars(c) }]; }));")
    for t, (nk, _f) in AS_BEFORE.items():
        g = got[t]
        assert g["hasMain"] and g["lines"] == 0 and g["label"] == g["mainLabel"] and g["fn"] is None, (t, nk, g)
    assert got["336680"]["label"] == "감소" and got["900002"]["label"] == "감소" and got["900011"]["label"] == "감소"   # nc · 진짜 감소 · 0 으로 줄임
    assert got["900022"]["label"] == "감소"                               # adj 라도 이번 해 0 이면 main 그대로 (2.0: 배당이 없어요)
    assert got["900016"]["noData"] and got["900016"]["label"] is None
    assert got["900019"]["label"] == "유지"
    assert got["262840"]["label"] == "증가" and got["010120"]["label"] == "증가"


def test_a_share_change_after_the_latest_report_renders_as_on_main():
    """dpsF[0] ≠ 1: 2.0 은 세 해를 모두 다시 계산하고 barsAdj 줄을 adjNote 와 함께 보여요. 예전 칸은 main 그대로 (사업보고서 숫자, 줄 없음).
    아이퀘스트는 main 처럼 2023 막대가 가장 높아요 (지금 1주 기준이면 2025): 이미 있던 차이로 Jack 에게 남겨요."""
    got = run("out = Object.fromEntries(" + json.dumps(list(AFTER_REPORT)) + ".map((t) => { const c = O(t); const v = VIEW(t); const w = TAB(t);"
              " return [t, { same: v.tile.includes(MAIN_BAND(c)), lines: v.lines, fn: D.krDivAdjBars(c), v2: w }]; }));")
    for t, (nk, _f) in AFTER_REPORT.items():
        g = got[t]
        assert g["same"] and g["lines"] == 0 and g["fn"] is None, (t, nk, g)
        if t != "900024":                                                 # 앞 해가 0 이면 2.0 도 barsAdj 줄이 없어요
            assert g["v2"]["barsAdj"] and g["v2"]["dpsAdj"], (t, g["v2"])   # 2.0 은 두 줄을 함께 보여요


def test_the_line_and_bars_match_2_0s_company_page():
    """같은 데이터에서: 줄은 2.0 배당 탭이 barsAdjNote 를 보이는 곳에만 같은 글자로 (2.0 이 이번 해 숫자 밑 adjNote 와 함께 보이는 곳은 빼고:
    위), 지금 1주 기준으로 그린 막대는 2.0 막대와 같은 숫자,
    이름표는 2.0 과 방향이 어긋나지 않아요 (감소면 2.0 도 줄였어요, 증가면 늘렸어요 · N년 연속)."""
    got = run("out = Object.keys(CASES).map((t) => ({ t, old: VIEW(t), v2: TAB(t), fn: D.krDivAdjBars(O(t)) }));")
    shown = 0
    for g in got:
        t, old, v2, fn = g["t"], g["old"], g["v2"], g["fn"]
        assert old["lineText"] == (None if v2["dpsAdj"] else v2["barsAdj"]), (t, old["lineText"], v2)
        shown += bool(old["lineText"])
        if fn is None:
            continue
        assert v2["bars"] is not None and [int(b) for b in v2["bars"]] == [x for x in reversed(fn["d3"]) if x is not None], (t, fn, v2)
        if old["label"] == "감소":
            assert v2["rule"] == "cut", (t, v2)
        if old["label"] == "증가":
            assert v2["rule"] in ("raised", "streak"), (t, v2)
    assert shown == len(CONVERTED)
