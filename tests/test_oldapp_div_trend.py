# -*- coding: utf-8 -*-
"""예전 뱁새 기업분석 배당수익률 칸의 3년 막대와 증가 · 감소 · 유지 (2026-12-16) — run in Node.

예전에는 사업보고서의 주당 배당(corp.json dps3)을 그대로 견줘서(dps3[0] < dps3[1] × 0.97 → 감소), 분할 · 무상증자로 1주당 숫자만 작아진
회사에도 '감소'를 붙였어요. 2026-12-16 발행에서 11곳: 리노공업 058470 3,000 → 800원 (5:1 분할, 지금 1주 기준 600 → 800원) 등.
이제 막대와 이름표는 2.0 회사 화면의 배당(src/v2/company.js divKr · cotabs.jsx DivTab)과 같은 규칙이에요 (src/data.js krDivBars):
- 2.0 이 해마다 견주는 회사(divSt same · adj · zero, 이번 해 배당 > 0, 작년 숫자 있음)만 막대와 이름표, 둘 다 지금 1주 기준(dps3a, 원 단위).
  이름표의 기준은 예전 그대로 ±3%. 앞 해 막대를 다시 계산했으면 2.0 과 같은 줄.
- 2.0 이 견주지 않는 회사(이번 해 0, nc, nd, 이번 해를 지금 1주 기준으로 못 바꾼 회사)는 막대도 이름표도 없고, 2.0 이 그 줄을 보이는
  곳에만 2.0 의 줄 (주식 수가 바뀐 해가 있어 … · 작년과 비교할 기록이 없어요). 0 으로 줄인 해도 2.0 회사 화면처럼 '감소'가 없어요.
- 줄은 src/copy/v2.js 의 승인된 문장과 글자 하나까지 같아요.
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
MODS = {"OLD": "src/corp.jsx", "D": "src/data.js", "E": "src/v2/engine.js", "K": "src/v2/company.js", "CT": "src/v2/cotabs.jsx",
        "CP": "src/copy/v2.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
# 2.0 의 승인된 문장 (src/copy/v2.js), 글자 그대로
BARS_ADJ = "주식 수가 달라지기 전인 {years}년 배당은 지금 1주 기준으로 다시 계산했어요."     # C.co.div.barsAdjNote (chat 2026-11-07)
YEARS_NC = "주식 수가 바뀐 해가 있어 해마다 배당을 비교하지 않았어요."                       # C.co.div.yearsNc (chat 2026-12-13)
NO_PREV = "작년과 비교할 기록이 없어요"                                                    # C.co.tiles.div.noPrev (chat 2026-11-05)
NO_DATA = "3년 추이 데이터 없음"                                                           # 예전 뱁새 그대로 (배당 기록이 없을 때)

# 2026-12-16 발행의 배당 칸 (fy 2025): (이름, dps, dps3, dps3a, dpsF, divSt, dyt)
ELEVEN = {
    "058470": ("리노공업", 800.0, [800.0, 3000.0, 3000.0], [800.0, 600.0, 600.0], [1.0, 5.0, 5.0], "adj", 1.53),
    "082920": ("비츠로셀", 260.0, [260.0, 460.0, 250.0], [260.0, 230.0, 125.0], [1.0, 2.0, 2.0], "adj", 1.08),
    "000670": ("영풍", 5.0, [5.0, 50.0, 10000.0], [5.0, 5.0, 1000.0], [1.0, 10.0, 10.0], "adj", 0.02),
    "194370": ("제이에스코퍼레이션", 600.0, [600.0, 1000.0, 900.0], [600.0, 500.0, 450.0], [1.0, 2.0, 2.0], "adj", 5.14),
    "000860": ("강남제비스코", 250.0, [250.0, 500.0, 500.0], [250.0, 250.0, 250.0], [1.0, 2.0, 2.0], "adj", 1.89),
    "336680": ("탑런토탈솔루션", 75.0, [75.0, 100.0, 350.0], [75.0, 50.0, None], [1.0, 2.0, None], "nc", 3.15),
    "460940": ("피앤에스로보틱스", 40.0, [40.0, 50.0, 0.0], [40.0, 25.0, 0.0], [1.0, 2.0, None], "adj", 0.66),
    "217190": ("제너셈", 50.0, [50.0, 75.0, 0.0], [50.0, 50.0, 0.0], [1.0, 1.5, None], "adj", 0.98),
    "072990": ("에이치시티", 45.0, [45.0, 90.0, 0.0], [45.0, 45.0, 0.0], [1.0, 2.0, None], "adj", 1.57),
    "419120": ("산돌", 100.0, [100.0, 180.0, 180.0], [100.0, 90.0, 90.0], [1.0, 2.0, 2.0], "adj", 3.82),
    "415380": ("스튜디오삼익", 100.0, [100.0, 250.0, 0.0], [100.0, 83.33, 0.0], [1.0, 3.0, None], "adj", 4.55),
}
# 지금 1주 기준으로 견준 이름표 · 막대 · 줄 (2.0 회사 화면: 리노공업 '작년보다 배당을 늘렸어요' 600 · 600 · 800)
ELEVEN_AFTER = {
    "058470": ("증가", [600, 600, 800], "2023·2024"), "082920": ("증가", [125, 230, 260], "2023·2024"),
    "000670": ("유지", [1000, 5, 5], "2023·2024"), "194370": ("증가", [450, 500, 600], "2023·2024"),
    "000860": ("유지", [250, 250, 250], "2023·2024"), "336680": (None, None, None),
    "460940": ("증가", [0, 25, 40], "2024"), "217190": ("유지", [0, 50, 50], "2024"), "072990": ("유지", [0, 45, 45], "2024"),
    "419120": ("증가", [90, 90, 100], "2023·2024"), "415380": ("증가", [0, 83, 100], "2024"),
}
# 그 밖의 길 (가상 회사, 코드 9xxxxx): (설명, 덮어쓸 칸, data.json 만의 칸)
PATHS = {
    "900001": ("same · 늘림 (삼성전자)", dict(dps=1668.0, dps3=[1668.0, 1446.0, 1444.0], dps3a=[1668.0, 1446.0, 1444.0], dpsF=[1.0, 1.0, 1.0], divSt="same", dyt=0.97), {}),
    "900002": ("same · 진짜 감소", dict(dps=500.0, dps3=[500.0, 1000.0, 1000.0], dps3a=[500.0, 1000.0, 1000.0], dpsF=[1.0, 1.0, 1.0], divSt="same", dyt=1.0), {}),
    "900003": ("adj · 무상증자 뒤에도 감소 (헥토파이낸셜)", dict(dps=220.0, dps3=[220.0, 350.0, 350.0], dps3a=[220.0, 233.33, 233.33], dpsF=[1.0, 1.5, 1.5], divSt="adj", dyt=0.87), {}),
    "900004": ("nc · 주식 수가 바뀐 해 (한화에어로스페이스)", dict(dps=7000.0, dps3=[7000.0, 3500.0, 1800.0], dps3a=[7000.0, None, 1800.0], dpsF=[1.0, None, 1.0], divSt="nc", dyt=1.04), {}),
    "900005": ("nc · 표시 2 (주주배정)", dict(dps=300.0, dps3=[300.0, 500.0, 300.0], dps3a=[300.0, None, None], dpsF=[1.0, None, None], divSt="nc", dyt=2.0), {"dvLine": 2}),
    "900006": ("nc · 표시 3 (배당 표가 맞지 않음)", dict(dps=300.0, dps3=[300.0, 500.0, 300.0], dps3a=[300.0, None, None], dpsF=[1.0, None, None], divSt="nc", dyt=2.0), {"dvLine": 3}),
    "900007": ("nc · 확인을 끝내지 못함 (proof.failT)", dict(dps=300.0, dps3=[300.0, 500.0, 300.0], dps3a=[300.0, None, None], dpsF=[1.0, None, None], divSt="nc", dyt=2.0), {}),
    "900008": ("nc · 배당 표 어긋남 (raw.contra)", dict(dps=300.0, dps3=[300.0, 500.0, 300.0], dps3a=[300.0, None, None], dpsF=[1.0, None, None], divSt="nc", dyt=2.0), {}),
    "900009": ("nc · 확인된 수익률 없음", dict(dps=300.0, dps3=[300.0, 500.0, 300.0], dps3a=[None, None, None], dpsF=[None, None, None], divSt="nc", dyt=None), {}),
    "900010": ("nd · 배율을 알 수 없음", dict(dps=135.0, dps3=[135.0, 158.0, 157.0], dps3a=[135.0, None, None], dpsF=[1.0, None, None], divSt="nd", dyt=4.0), {}),
    "900011": ("same · 0 으로 줄임 (메리츠금융지주)", dict(dps=0.0, dps3=[0.0, 1350.0, 2360.0], dps3a=[0.0, 1350.0, 2360.0], dpsF=[1.0, 1.0, 1.0], divSt="same", dyt=0.0), {}),
    "900012": ("zero · 세 해 모두 0", dict(dps=0.0, dps3=[0.0, 0.0, 0.0], dps3a=[0.0, 0.0, 0.0], dpsF=[1.0, 1.0, 1.0], divSt="zero", dyt=0.0), {}),
    "900013": ("adj · 작년 숫자 없음 (대교)", dict(dps=60.0, dps3=[60.0, None, None], dps3a=[120.0, None, None], dpsF=[0.5, None, None], divSt="adj", dyt=8.43), {}),
    "900014": ("same · 작년 숫자 없음 · 확인된 수익률 없음", dict(dps=60.0, dps3=[60.0, None, 50.0], dps3a=[60.0, None, 50.0], dpsF=[1.0, None, 1.0], divSt="same", dyt=None), {}),
    "900015": ("same · 늘림 · 확인된 수익률 없음 (막대 없이 이름표만)", dict(dps=500.0, dps3=[500.0, 400.0, 300.0], dps3a=[500.0, 400.0, 300.0], dpsF=[1.0, 1.0, 1.0], divSt="same", dyt=None), {}),
    "900016": ("배당 기록 없음", dict(dps=None, dps3=[None, None, None], dps3a=[None, None, None], dpsF=[None, None, None], divSt="nd", dyt=None), {}),
    "900017": ("nc · 표시 1 (공시로 설명 못 한 변화)", dict(dps=300.0, dps3=[300.0, 500.0, 300.0], dps3a=[300.0, None, None], dpsF=[1.0, None, None], divSt="nc", dyt=2.0), {"dvLine": 1}),
    "900018": ("adj · 이번 해만 다시 계산 (병합 뒤)", dict(dps=60.0, dps3=[60.0, 50.0, 40.0], dps3a=[120.0, 100.0, 80.0], dpsF=[0.5, 0.5, 0.5], divSt="adj", dyt=8.43), {}),
    "900019": ("same · 1% 줄임 (2.0 줄였어요, 예전 ±3% 유지)", dict(dps=990.0, dps3=[990.0, 1000.0, 1000.0], dps3a=[990.0, 1000.0, 1000.0], dpsF=[1.0, 1.0, 1.0], divSt="same", dyt=1.0), {}),
    "900020": ("adj · 첫해 숫자를 지금 1주 기준으로 못 바꿈", dict(dps=300.0, dps3=[300.0, 200.0, 100.0], dps3a=[None, 100.0, 50.0], dpsF=[None, 2.0, 2.0], divSt="adj", dyt=None), {}),
}
# divCheck: 2.0 engine divUnsureOf 가 읽는 여섯 곳 (예전 뱁새 data.js divMarksOf 도 같은 여섯 곳)
DIV_CHECK = {"v": 1, "proof": {"failT": ["900007"], "dataT": ["900021"]}, "why": {"failT": ["900022"]},
             "raw": {"contra": {"900008": {"y": 2025}}, "prefOnly": {"900023": 1}, "dpsBad": {"900024": 1}}}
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
    """{code: (corp.json 칸, data.json 만의 칸)} — 열한 곳과 그 밖의 길."""
    out = {}
    for t, (nk, dps, dps3, dps3a, dpsF, st, dyt) in ELEVEN.items():
        out[t] = (dict(nk=nk, dps=dps, dps3=dps3, dps3a=dps3a, dpsF=dpsF, divSt=st, dyt=dyt), {})
    for t, (nk, fields, extra) in PATHS.items():
        out[t] = (dict(fields, nk=nk), extra)
    return out


def run(body):
    """시험 데이터의 삼성전자 줄을 바탕으로 가상 회사를 넣은 data.json · corp.json (exact data, divCheck 있음), 2.0 은 그 모양으로 읽어요.
    VIEW(t, marks): 예전 CompanyView 의 배당수익률 칸 · TAB(t): 2.0 DivTab 의 막대 · 줄."""
    code = ("import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "import fs from 'fs';\n"
            "const { OLD, D, E, K, CT, CP } = B; const C2 = CP.C;\n"
            "const warns = []; console.warn = (m) => warns.push(String(m)); console.info = () => {};\n"
            "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
            "const lines = (html) => ent(html.replace(/<!--.*?-->/g, '')).replace(/<[^>]+>/g, '\\n').split('\\n').map((x) => x.trim()).filter(Boolean);\n"
            f"const DATA = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
            f"const CORP = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
            f"const CASES = {json.dumps(cases(), ensure_ascii=False)};\n"
            f"DATA.divCheck = {json.dumps(DIV_CHECK)};\n"
            "const S0 = DATA.stocks.find((x) => x.t === '005930'), C0 = CORP.companies.find((x) => x.t === '005930');\n"
            # 시험 데이터에 같은 코드의 회사가 있으면(058470 등) 빼고 넣어요
            "for (const t of Object.keys(CASES)) { DATA.stocks = DATA.stocks.filter((x) => x.t !== t); CORP.companies = CORP.companies.filter((x) => x.t !== t); }\n"
            "for (const [t, [f, extra]] of Object.entries(CASES)) {\n"
            "  const row = { ...f, t, fy: 2025 }; if (row.dyt == null) delete row.dyt; if (row.dps == null) delete row.dps;\n"
            "  DATA.stocks.push({ ...S0, ...row, ...extra, dy: null }); CORP.companies.push({ ...C0, ...row });\n"
            "  if (row.dyt == null) { delete DATA.stocks[DATA.stocks.length - 1].dyt; delete CORP.companies[CORP.companies.length - 1].dyt; }\n"
            "}\n"
            "E.setDataShape(DATA);\n"
            "const MARKS = D.divMarksOf(DATA);\n"
            "const LOAD = { status: 'ok', data: DATA, corp: CORP, fresh: { md: null, days: 0, stale: false }, byT: new Map(DATA.stocks.map((s) => [s.t, s])),"
            " coByT: new Map(CORP.companies.map((x) => [x.t, x])), preview: false };\n"
            "const S = (t) => LOAD.byT.get(t), O = (t) => LOAD.coByT.get(t);\n"
            # 예전 기업분석의 배당수익률 칸: 이름표 · 막대 (지금 1주 기준 숫자) · 줄 · 칸 전체의 글자
            "const tileOf = (html) => { const i = html.indexOf('>배당수익률<'); const e = html.indexOf('싼 값이', i); return i < 0 || e < 0 ? '' : html.slice(i, e); };\n"
            "const attr = (html, a) => { const m = new RegExp(a + '=\"([^\"]*)\"').exec(html); return m ? ent(m[1]) : null; };\n"
            "const VIEW = (t, marks = MARKS) => { const html = renderToStaticMarkup(h(OLD.CompanyView, { data: CORP, t, heldInfo: null, onBack() {}, onOpen() {},"
            " onCompare() {}, setExplain() {}, divMarks: marks })); const tile = tileOf(html); const lineM = /data-div-line=\"([^\"]+)\"[^>]*>([^<]*)</.exec(tile);"
            " return { trend: attr(tile, 'data-div-trend'), bars: attr(tile, 'data-div-bars'), line: lineM ? lineM[1] : null, lineText: lineM ? ent(lineM[2]) : null,"
            " text: lines(tile), barDivs: (tile.match(/width:14px/g) || []).length }; };\n"
            # 2.0 배당 탭: 규칙 · 막대(data-v) · 줄
            "const TAB = (t) => { const html = renderToStaticMarkup(h(CT.DivTab, { load: LOAD, s: S(t) })); const r = K.divKr(S(t), O(t));"
            " const b0 = html.indexOf('data-ui-v2=\"bars\"'), b1 = b0 < 0 ? -1 : html.indexOf('data-ui-v2=', b0 + 10);"
            " const bars = b0 < 0 ? null : [...html.slice(b0, b1 > 0 ? b1 : undefined).matchAll(/data-year=\"(\\d+)\" data-v=\"([^\"]+)\"/g)].map((m) => Number(m[2]));"
            " const note = (ui) => { const m = new RegExp('data-ui-v2=\"' + ui + '\"[^>]*>([^<]*)<').exec(html); return m ? ent(m[1]) : null; };"
            " return { rule: r.rule, bars, barsAdj: note('co-bars-adj'), yearsNc: note('co-div-years-nc'),"
            " noPrev: r.rule === 'noPrev' && lines(html).includes(C2.co.tiles.div.noPrev) ? C2.co.tiles.div.noPrev : null }; };\n"
            "let out;\n" + body + "\nconsole.log(JSON.stringify(out));")
    tmp = bundle_dir()
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=tmp)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=tmp, capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_lines_are_2_0s_approved_strings_byte_for_byte():
    got = run("out = { old: D.OLD_DIV_LINES, v2: { barsAdj: C2.co.div.barsAdjNote, yearsNc: C2.co.div.yearsNc, noPrev: C2.co.tiles.div.noPrev } };")
    assert got["old"] == got["v2"]
    assert got["old"] == {"barsAdj": BARS_ADJ, "yearsNc": YEARS_NC, "noPrev": NO_PREV}


def test_the_eleven_share_count_pages_lose_their_cut():
    """2026-12-16: 사업보고서 숫자로는 줄었지만 지금 1주 기준으로는 늘었거나 같은 11곳 — 예전 규칙이면 모두 '감소' (아래 raw), 이제 없어요."""
    got = run("out = Object.fromEntries(Object.keys(CASES).filter((t) => !t.startsWith('9')).map((t) => {"
              " const c = O(t); const raw = c.dps3[0] < c.dps3[1] * 0.97; return [t, { raw, view: VIEW(t), fn: D.krDivBars(c, MARKS) }]; }));")
    assert set(got) == set(ELEVEN)
    for t, (label, bars, years) in ELEVEN_AFTER.items():
        g = got[t]
        assert g["raw"], t                                                # 예전 규칙이면 감소였어요
        assert "감소" not in g["view"]["text"], (t, g["view"])
        assert g["view"]["trend"] == (label or ""), (t, g["view"])
        assert g["view"]["bars"] == (",".join(str(b) for b in bars) if bars else ""), (t, g["view"])
        if years:
            assert g["view"]["line"] == "barsAdj" and g["view"]["lineText"] == BARS_ADJ.format(years=years), (t, g["view"])
            assert g["view"]["barDivs"] == 3, t
        else:                                                             # 탑런토탈솔루션: nc — 견주지 않고 2.0 의 줄
            assert g["view"]["line"] == "yearsNc" and g["view"]["lineText"] == YEARS_NC and g["view"]["barDivs"] == 0, (t, g["view"])
    assert got["058470"]["fn"]["bars"] == [{"year": 2023, "v": 600}, {"year": 2024, "v": 600}, {"year": 2025, "v": 800}]


def test_each_path():
    got = run("out = Object.fromEntries(Object.keys(CASES).filter((t) => t.startsWith('9')).map((t) => [t, VIEW(t)]));"
              " out.none = VIEW('900004', null); out.noneFn = D.krDivBars(O('900004'), null);")
    v = lambda t: (got[t]["trend"], got[t]["bars"], got[t]["line"], got[t]["lineText"])   # noqa: E731
    assert v("900001") == ("증가", "1444,1446,1668", None, None)                   # same: 사업보고서 숫자 그대로, 줄 없음
    assert v("900002") == ("감소", "1000,1000,500", None, None)                     # 진짜 감소는 그대로 감소
    assert v("900003") == ("감소", "233,233,220", "barsAdj", BARS_ADJ.format(years="2023·2024"))   # 무상증자를 빼고도 줄었어요
    assert v("900004") == ("", "", "yearsNc", YEARS_NC)                             # nc: 이름표 · 막대 없이 2.0 의 줄
    assert v("900005") == ("", "", "yearsNc", YEARS_NC) and v("900017") == ("", "", "yearsNc", YEARS_NC)   # 표시 2 · 1 도 주식 수 변화
    for t in ("900006", "900007", "900008", "900009", "900010"):                 # 표시 3 · 확인 못 끝냄 · 표 어긋남 · 수익률 없음 · nd
        assert got[t]["trend"] is None and got[t]["line"] is None and got[t]["barDivs"] == 0, (t, got[t])
        assert NO_DATA not in got[t]["text"] and YEARS_NC not in got[t]["text"], t
    for t in ("900011", "900012"):                                                 # 0 으로 줄임 · 세 해 0: 2.0 처럼 '배당이 없어요' 쪽, 감소 없음
        assert got[t]["trend"] is None and got[t]["line"] is None and got[t]["barDivs"] == 0, (t, got[t])
        assert "감소" not in got[t]["text"] and "유지" not in got[t]["text"], t
    assert v("900013") == ("", "", "noPrev", NO_PREV)                               # 작년 숫자 없음 · 수익률 있음
    assert got["900014"]["trend"] is None and got["900014"]["line"] is None       # 작년 숫자 없음 · 수익률 없음 (2.0: 자료가 없어요)
    assert v("900015") == ("증가", "", None, None) and got["900015"]["barDivs"] == 0   # 2.0 처럼 막대 없이 이름표만
    assert NO_DATA in got["900016"]["text"] and got["900016"]["trend"] is None    # 배당 기록 없음: 예전 그대로
    assert v("900018") == ("증가", "80,100,120", "barsAdj", BARS_ADJ.format(years="2023·2024"))
    assert v("900019") == ("유지", "1000,1000,990", None, None)                     # 예전 ±3% 그대로
    assert got["900020"]["trend"] is None and got["900020"]["line"] is None
    # data.json 표시를 아직 못 받았으면(받는 중 · 다른 발행 · 실패) 그 줄만 빠지고 이름표 · 막대도 없어요
    assert got["none"]["trend"] is None and got["none"]["line"] is None and got["none"]["barDivs"] == 0 and got["noneFn"]["needMarks"] is True


def test_the_old_app_compares_exactly_where_2_0_does():
    """같은 데이터에서: 이름표가 있으면 2.0 도 견주고(줄였어요 · 늘렸어요 · 비슷하게 · N년 연속), 막대는 2.0 배당 탭의 막대와 같은 숫자,
    줄은 2.0 이 그 줄을 보이는 곳에만 같은 글자로. 예전 이름표는 2.0 과 방향이 어긋나지 않아요 (감소는 2.0 도 줄였어요)."""
    got = run("out = Object.keys(CASES).map((t) => ({ t, old: VIEW(t), v2: TAB(t), fn: D.krDivBars(O(t), MARKS) }));")
    trend = ("cut", "streak", "raised", "steady")
    for g in got:
        t, old, v2 = g["t"], g["old"], g["v2"]
        if old["trend"] is None and old["bars"] is None and NO_DATA in old["text"]:
            assert v2["rule"] in ("na", "pays", "none"), (t, v2)
            continue
        assert bool(old["trend"]) == (v2["rule"] in trend), (t, old, v2)
        assert (old["bars"] or "") == (",".join(str(int(b)) for b in v2["bars"]) if v2["bars"] else ""), (t, old, v2)
        want = ("barsAdj", v2["barsAdj"]) if v2["barsAdj"] else ("yearsNc", v2["yearsNc"]) if v2["yearsNc"] else ("noPrev", v2["noPrev"]) if v2["noPrev"] else (None, None)
        assert (old["line"], old["lineText"]) == want, (t, old, v2)
        if old["trend"] == "감소":
            assert v2["rule"] == "cut", t
        if old["trend"] == "증가":
            assert v2["rule"] in ("raised", "streak"), t


def test_the_marks_are_2_0s_unsure_set():
    """divMarksOf 는 2.0 engine.divShareChanged 와 같은 종목을 '주식 수가 바뀐 회사'로 읽어요 (여섯 곳의 목록 · dvLine)."""
    got = run("const nc = DATA.stocks.filter((s) => s.cls === 'kr');"
              " const old = (s) => { const ln = MARKS.line.has(s.t) ? MARKS.line.get(s.t) : null;"
              " return s.divSt === 'nc' && (ln == null || ln === 1 || ln === 2) && !MARKS.unsure.has(s.t); };"
              " out = { diff: nc.filter((s) => old(s) !== E.divShareChanged(s, O(s.t))).map((s) => s.t), unsure: [...MARKS.unsure].sort(),"
              " noCheck: D.divMarksOf({ stocks: DATA.stocks }), lines: [...MARKS.line.entries()].sort() };")
    assert got["diff"] == []
    assert got["unsure"] == ["900007", "900008", "900021", "900022", "900023", "900024"]
    assert got["noCheck"] is None                                                   # divCheck 가 없는 파일: 2.0 도 말하지 않아요
    assert ["900005", 2] in got["lines"] and ["900006", 3] in got["lines"] and ["900017", 1] in got["lines"]


def test_the_page_gets_the_marks_only_from_the_same_publish():
    src = open(os.path.join(ROOT, "src", "corp.jsx"), encoding="utf-8").read()
    assert "divMarks={pub && samePublish(d.publishedAt, pub.publishedAt) ? pub.divNc : null}" in src
    assert "krDivBars(c, divMarks)" in src
    assert "c.dps3[0] < " not in src and "cur < prv * 0.97" not in src               # 사업보고서 숫자끼리 견주던 줄은 없어요
    got = run("const j = { publishedAt: '2026-12-16T06:33:40+09:00', divCheck: DATA.divCheck, stocks: DATA.stocks };"
              " D.rememberDataPublish(j); const p = await D.loadDataPublishFor(j.publishedAt);"
              " out = { has: !!p.divNc, unsure: [...p.divNc.unsure].length, line: p.divNc.line.get('900005') };")
    assert got == {"has": True, "unsure": 6, "line": 2}
