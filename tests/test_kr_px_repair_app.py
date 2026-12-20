# -*- coding: utf-8 -*-
"""과거 주가 병합 보정 (#182 켜는 PR, 2026-12-08) — 앱 쪽: src/repair.js pxAdj · pxAdjEvents · pxAdjFields · pxAdjShows · pxAdjLines ·
src/v2/fix.js pxAdjFor · pxAdjShownFor · src/v2/fixnote.jsx pxAdjTexts · PxAdjNote · src/v2/company.jsx 머리 · src/v2/compare.jsx compareCells ·
src/copy/v2.js co.pxAdj · 예전 뱁새 src/fixnote.jsx PxAdjLine · src/corp.jsx 기업분석 · 기업 비교 · src/data.js mergeStocks (Node 로 직접).

- 파이프라인(fetch_data.py mark_px_adj)이 고친 시계열로 숫자를 만든 한국 종목에 pxAdj ([[날짜, 종류]…]) · pxAdjF (계산 창에 고친 봉이 드는 칸) 를
  data.json · corp.json 에 달아요. 그 칸 중 하나라도 보이는 화면마다 그 까닭을 한 번 (사건 종류마다 한 줄 · 날짜 순): 주식 수 사건 (병합 · 감자 ·
  분할) "{date}에 주식 수가 바뀌어 그 전 주가는 지금 1주 기준으로 다시 계산했어요." · 무상증자 "{date}에 무상증자가 있어 그 전 주가는 지금
  1주 기준으로 다시 계산했어요." (두 줄 모두 Jack 승인 2026-12-13 · tests/test_kr_px_repair.py 가 승인 기록을 봐요).
- 같은 종류의 사건이 둘이면 (012170: 병합 두 번) 늦은 날짜로 한 줄. {date} 는 앱의 날짜 모양 (올해면 "8월 28일", 지난해 이전이면 "2025년 3월 6일").
- 표시가 없는 종목 · 미국 종목 · 영어 화면에는 없어요. 고친 칸이 모두 다른 까닭(pxBad)으로 비었으면 줄도 없어요 (가리킬 숫자가 없어요).
여기 종목 코드는 시험 데이터(tests/fixtures/v2)에 심은 가상의 표시예요 (실제 데이터와 상관없어요)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import validate_data as V  # noqa: E402

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node 가 없어요")
MODS = {"R": "src/repair.js", "FX": "src/v2/fix.js", "FN": "src/v2/fixnote.jsx", "CO": "src/v2/company.jsx", "CP": "src/copy/v2.js",
        "Cm": "src/v2/compare.jsx", "OF": "src/fixnote.jsx", "OLD": "src/corp.jsx", "D": "src/data.js", "E": "src/v2/engine.js",
        "LD": "src/v2/load.js", "RK": "src/v2/ranks.js", "CJ": "src/v2/company.js", "DT": "src/detail.jsx", "SH": "src/shell.jsx"}
SHARE = "{date}에 주식 수가 바뀌어 그 전 주가는 지금 1주 기준으로 다시 계산했어요."
BONUS = "{date}에 무상증자가 있어 그 전 주가는 지금 1주 기준으로 다시 계산했어요."
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
ALL = list(V.PX_BAD_DATA)
ALWAYS = [k for k in V.PX_BAD_DATA if k in V.PX_BAD_ALWAYS]
YF = [k for k in V.PX_BAD_DATA if k in V.PX_BAD_ALWAYS or k in V.PX_BAD_WIN["y"]]
TWO_T = "009150"          # 병합 두 번 (012170 처럼) — 한 줄, 늦은 날짜
MIX_T = "034730"          # 분할 + 무상증자 — 두 줄, 날짜 순
OLD_T = "006400"          # 오래된 분할: 시계열 전체 칸만 고친 칸 (52주는 고친 봉 밖)
BOTH_T = "055550"         # 고친 종목인데 다른 움직임으로 시계열 전체 칸이 비었어요 (pxBad · 52주는 보여요) — 52주가 고친 시계열이라 줄이 있어요
GONE_T = "105560"         # 고친 칸이 모두 비었어요 (pxBad 52주까지) — 가리킬 숫자가 없어 줄 없음
MARKS = {TWO_T: ([["2025-03-06", "merge"], ["2025-08-28", "merge"]], ALL),
         MIX_T: ([["2024-04-17", "split"], ["2025-01-02", "bonus"]], ALL),
         OLD_T: ([["2023-10-20", "split"]], ALWAYS),
         BOTH_T: ([["2025-10-01", "merge"]], YF),
         GONE_T: ([["2025-10-01", "merge"]], YF)}
PXBAD = {BOTH_T: ("2024-01-19", ALWAYS), GONE_T: ("2026-10-20", ALL)}
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp()
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            for k, v in MODS.items():
                f.write(f"export * as {k} from {json.dumps(os.path.join(ROOT, v))};\n")
        exe = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
        r = subprocess.run([exe, entry, "--bundle", "--format=esm", "--platform=node", "--jsx=automatic", "--loader:.js=jsx",
                            "--charset=utf8", f"--outfile={tmp}/b.mjs", "--log-level=error",
                            "--external:react", "--external:react-dom"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        os.symlink(os.path.join(ROOT, "node_modules"), os.path.join(tmp, "node_modules"))
        _B["p"] = tmp
    return _B["p"]


def fixture():
    """2.0 시험 데이터에 파이프라인처럼 표시를 심어요 (data.json 과 corp.json 같게 · pxBad 는 그 칸을 비워요 · 미국 AAPL 에도 표시를 심어 봐요)."""
    with open(os.path.join(FIX, "data.json"), encoding="utf-8") as f:
        data = json.load(f)
    with open(os.path.join(FIX, "corp.json"), encoding="utf-8") as f:
        corp = json.load(f)
    for t, (ev, fl) in MARKS.items():
        s = next(x for x in data["stocks"] if x["t"] == t)
        c = next(x for x in corp["companies"] if x["t"] == t)
        assert s.get("vol") is not None and s.get("beta") is not None and s.get("lo") is not None and not s.get("pxBad")
        s["pxAdj"], s["pxAdjF"] = ev, list(fl)
        c["pxAdj"], c["pxAdjF"] = ev, list(fl)
    for t, (d, fl) in PXBAD.items():
        s = next(x for x in data["stocks"] if x["t"] == t)
        c = next(x for x in corp["companies"] if x["t"] == t)
        for k in fl:
            s.pop(k, None)
        s["pxBad"], s["pxBadF"] = d, list(fl)
        c.update({k: None for k in V.PX_BAD_CORP if k in fl}, pxBad=d, pxBadF=list(fl))
    aapl = next(x for x in data["stocks"] if x["t"] == "AAPL")
    aapl["pxAdj"], aapl["pxAdjF"] = [["2020-08-31", "split"]], ALL
    return data, corp


def run(body, **data):
    decl = "".join(f"const {k} = {json.dumps(v, ensure_ascii=False)};\n" for k, v in data.items())
    code = ("import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "import fs from 'fs';\n"
            "const { R, FX, FN, CO, CP, Cm, OF, OLD, D, E, LD, RK, CJ, DT, SH } = B; const C2 = CP.C;\n"
            "const warns = []; console.warn = (m) => warns.push(String(m)); console.info = () => {};\n"
            "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
            "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\\n'));\n"
            "const count = (html, s) => text(html).split(s).length - 1;\n"
            "const has = (x, id) => new RegExp('data-ui-v2=\"' + id + '\"').test(x);\n"
            f"const DATA = JSON.parse(fs.readFileSync({json.dumps(_B['data'])}, 'utf8')); const CORP = JSON.parse(fs.readFileSync({json.dumps(_B['corp'])}, 'utf8'));\n"
            "const mk = (d, c) => ({ status: 'ok', data: d, corp: c, fresh: { md: null, days: 0, stale: false }, byT: new Map(d.stocks.map((s) => [s.t, s])),"
            " coByT: new Map(c.companies.map((x) => [x.t, x])), preview: false });\n"
            "const LOAD = mk(DATA, CORP);\n"
            "const STORE = { data: { decks: [], notes: {}, assume: {} }, writable: false };\n"
            f"const SHARE = {json.dumps(SHARE, ensure_ascii=False)}; const BONUS = {json.dumps(BONUS, ensure_ascii=False)};\n"
            "const g = (t) => [LOAD.byT.get(t), LOAD.coByT.get(t) || null];\n"
            + decl + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=bundle_dir(), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(autouse=True, scope="module")
def files():
    tmp = tempfile.mkdtemp()
    d, c = fixture()
    for name, obj in (("data", d), ("corp", c)):
        p = os.path.join(tmp, f"{name}.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)
        _B[name] = p
    yield
    shutil.rmtree(tmp, ignore_errors=True)
    if "p" in _B:
        shutil.rmtree(_B.pop("p"), ignore_errors=True)


def L(tpl, date):
    return tpl.replace("{date}", date)


# ── 순수 함수 · 문구 ──
def test_events_fields_and_one_line_per_kind():
    got = run("""
      out = {
        ev: R.pxAdjEvents({ pxAdj: [['2026-08-28', 'merge'], ['2025-03-06', 'merge'], ['2025-13', 'merge'], ['2024-01-02', 'other'], 'x', ['2024-01-02']] }),
        none: [R.pxAdj(null), R.pxAdj({}), R.pxAdj({ pxAdj: [] }), R.pxAdj({ pxAdj: [['x', 'merge']] }), R.pxAdj({ pxAdj: 'merge' })],
        fields: [R.pxAdjFields({ pxAdj: [['2024-01-02', 'split']] }).length, R.pxAdjFields({ pxAdj: [['2024-01-02', 'split']], pxAdjF: 'x' }).length,
          R.pxAdjFields({ pxAdj: [['2024-01-02', 'split']], pxAdjF: ['vol'] }), R.pxAdjFields({ pxAdjF: ['vol'] })],
        shows: [R.pxAdjShows({ pxAdj: [['2024-01-02', 'split']], pxAdjF: ['vol'], vol: 30 }), R.pxAdjShows({ pxAdj: [['2024-01-02', 'split']], pxAdjF: ['vol'], vol: null, hi: 5 }),
          R.pxAdjShows({ pxAdj: [['2024-01-02', 'split']], pxAdjF: ['vol', 'hi'], vol: 30, hi: 5 }, ['hi']), R.pxAdjShows({ pxAdj: [['2024-01-02', 'split']], pxAdjF: ['vol'], vol: 30, hi: 5 }, ['hi']),
          R.pxAdjShows({ pxAdj: [['2024-01-02', 'split']], pxAdjF: ['vol'], vol: NaN })],
        two: R.pxAdjLines({ pxAdj: [['2026-08-28', 'merge'], ['2025-03-06', 'merge']] }),
        mix: R.pxAdjLines({ pxAdj: [['2025-01-02', 'bonus'], ['2024-04-17', 'split'], ['2023-05-02', 'merge']] }),
        same: [C2.co.pxAdj.share, OF.FIX_PX_ADJ_SHARE, C2.co.pxAdj.bonus, OF.FIX_PX_ADJ_BONUS, C2.app.ymd, OF.FIX_YMD],
      };""")
    assert got["ev"] == [{"d": "2025-03-06", "k": "merge"}, {"d": "2026-08-28", "k": "merge"}]          # 읽을 수 없는 사건은 빼요 · 날짜 순
    assert got["none"] == [False, False, False, False, False]
    assert got["fields"] == [16, 16, ["vol"], []]                                  # 칸 목록을 읽을 수 없으면 모든 칸 (고치지 않았다고 보지 않아요)
    assert got["shows"] == [True, False, True, False, False]            # 그 자리가 보이는 칸 중 고친 칸에 숫자가 있을 때만
    assert got["two"] == [{"kind": "share", "date": "2026-08-28"}]                   # 같은 종류 두 번: 늦은 날짜로 한 줄
    assert got["mix"] == [{"kind": "share", "date": "2024-04-17"}, {"kind": "bonus", "date": "2025-01-02"}]
    assert got["same"] == [SHARE, SHARE, BONUS, BONUS, "{y}년 {m}월 {d}일", "{y}년 {m}월 {d}일"]     # 두 앱이 같은 글자


def test_the_date_follows_the_apps_date_form_in_both_apps():
    got = run("""
      const s = { t: 'X', cls: 'kr', vol: 30, pxAdj: [['2026-08-28', 'merge'], ['2025-03-06', 'merge']], pxAdjF: ['vol'] };
      const b = { t: 'Y', cls: 'kr', vol: 30, pxAdj: [['2024-01-25', 'bonus']], pxAdjF: ['vol'] };
      out = { thisYear: FN.pxAdjTexts(s, null, undefined, '2026-12-08').map((x) => x.text), nextYear: FN.pxAdjTexts(s, null, undefined, '2027-01-04').map((x) => x.text),
        bonus: FN.pxAdjTexts(b, null, undefined, '2026-12-08').map((x) => x.text),
        old: [OF.pxAdjLineTexts(s, undefined, '2026-12-08').map((x) => x.text), OF.pxAdjLineTexts(s, undefined, '2027-01-04').map((x) => x.text),
          OF.pxAdjLineTexts(b, undefined, '2026-12-08').map((x) => x.text)],
        dates: [OF.pxAdjDate('2026-08-28', '2026-12-08'), OF.pxAdjDate('2025-03-06', '2026-12-08'), OF.pxAdjDate('x', '2026-12-08')] };""")
    assert got["thisYear"] == [L(SHARE, "8월 28일")] and got["nextYear"] == [L(SHARE, "2026년 8월 28일")]
    assert got["bonus"] == [L(BONUS, "2024년 1월 25일")]
    assert got["old"] == [got["thisYear"], got["nextYear"], got["bonus"]]            # 예전 뱁새도 같은 줄
    assert got["dates"] == ["8월 28일", "2025년 3월 6일", None]


def test_who_gets_the_line_and_who_never_does():
    got = run("""
      const T = (t, keys) => FN.pxAdjTexts(...g(t), keys).map((x) => x.kind + ':' + x.date);
      const aapl = g('AAPL'), sam = g('005930');
      out = { two: T(TWO_T), mix: T(MIX_T), old: T(OLD_T), oldRange: T(OLD_T, ['hi', 'lo']), both: T(BOTH_T), bothRisk: T(BOTH_T, ['vol', 'beta']), gone: T(GONE_T),
        sam: T('005930'), aapl: T('AAPL'), forUs: FX.pxAdjFor(...aapl), fund: FX.pxAdjFor({ ...g(TWO_T)[0], fund: true }, null),
        coOnly: FN.pxAdjTexts({ ...g(TWO_T)[0], pxAdj: undefined, pxAdjF: undefined }, g(TWO_T)[1]).length,
        noWords: (() => { const k = C2.co.pxAdj; C2.co.pxAdj = { share: null, bonus: BONUS }; const r = T(TWO_T); C2.co.pxAdj = k; return r; })() };""",
        TWO_T=TWO_T, MIX_T=MIX_T, OLD_T=OLD_T, BOTH_T=BOTH_T, GONE_T=GONE_T)
    assert got["two"] == ["share:2025-08-28"] and got["mix"] == ["share:2024-04-17", "bonus:2025-01-02"]
    assert got["old"] == ["share:2023-10-20"] and got["oldRange"] == []           # 52주는 고친 봉 밖: 52주만 보이는 자리에는 줄이 없어요
    assert got["both"] == ["share:2025-10-01"] and got["bothRisk"] == []          # 출렁임 · 베타는 다른 까닭으로 비었고 52주가 고친 시계열이에요
    assert got["gone"] == []                                                      # 고친 칸이 모두 비었어요
    assert got["sam"] == [] and got["aapl"] == [] and got["forUs"] is False and got["fund"] is True   # 표시된 한국 펀드도 줄 (고친 숫자는 늘 까닭을 말해요)
    assert got["coOnly"] == 1                                                     # 두 파일 중 하나의 표시면 돼요
    assert got["noWords"] == []                                                   # 문구가 없으면 줄도 없어요 (빈 자리 없이)


# ── 2.0 회사 페이지: 머리에 한 번 (모든 탭) ──
COMPANY = """
  const page = (code, ctab = null) => renderToStaticMarkup(h(CO.Company, { load: LOAD, store: STORE, setStoreData() {}, pad: 0, code, ctab,
    disc: { status: 'none' }, nav: { setTab() {}, more() {}, back() {}, onWhy() {} } }));
  const tabs = [null, 'earn', 'value', 'div'];
  const look = (code) => tabs.map((t) => { const x = page(code, t);
    return { n: (x.match(/data-ui-v2="px-adj"/g) || []).length, kinds: [...x.matchAll(/data-ui-v2="px-adj" data-kind="(\\w+)"/g)].map((m) => m[1]),
      at: [x.indexOf('data-ui-v2="co-price"'), x.indexOf('data-ui-v2="px-adj"'), x.indexOf('data-ui-v2="co-tabs"')] }; });
"""


def test_company_page_says_it_once_under_the_52_week_bar_on_every_tab():
    got = run(COMPANY + """
      out = { two: look(TWO_T), mix: look(MIX_T), both: look(BOTH_T), gone: look(GONE_T), sam: look('005930'), aapl: look('AAPL') };
      const x = page(TWO_T), head = x.slice(0, x.indexOf('data-ui-v2="co-tabs"'));
      out.text = text(x).split('\\n').map((l) => l.trim()).filter((l) => l.includes('다시 계산했어요'));
      out.range = [head.indexOf('data-ui-v2="co-range"'), head.indexOf('data-ui-v2="px-adj"')];
      out.mascot = /baepi/i.test(head);""", TWO_T=TWO_T, MIX_T=MIX_T, BOTH_T=BOTH_T, GONE_T=GONE_T)
    for t in got["two"]:
        assert t["n"] == 1 and t["kinds"] == ["share"] and t["at"][0] < t["at"][1] < t["at"][2], t
    assert all(t["n"] == 2 and t["kinds"] == ["share", "bonus"] for t in got["mix"]), got["mix"]
    assert all(t["n"] == 1 for t in got["both"]) and all(t["n"] == 0 for t in got["gone"]), (got["both"], got["gone"])
    assert all(t["n"] == 0 for t in got["sam"] + got["aapl"])
    assert got["text"] == [L(SHARE, "2025년 8월 28일")]
    assert 0 <= got["range"][0] < got["range"][1]                                 # 52주 막대 밑
    assert got["mascot"] is False                                                 # 뱁이는 숫자 곁에 없어요


# ── 2.0 두 종목 비교: 그 종목 칸의 주가 변동 밑 ──
def test_compare_cell_carries_the_line_once_in_that_stocks_column():
    got = run("""
      out = { exact: E.setDataShape({ ...DATA, divCheck: {} }) };                // a file of the exact shape (load.js resolveLoad): the β band shows
      const ctx = { stocks: DATA.stocks, points: null, names: null, load: LOAD, groups: null, row: null };
      const c = (t) => { const x = Cm.compareCells(...g(t), ctx); return { vol: [x.vol.note, x.vol.data.adj || null], beta: [x.beta.note, x.beta.data.adj || null] }; };
      out = { ...out, two: c(TWO_T), mix: c(MIX_T), both: c(BOTH_T), sam: c('005930'),
        noVol: (() => { const [s, co] = g(TWO_T); const band = { betaSE: 0.05, betaN: 700 };     // the test data has no β error band; a real file does
          const x = Cm.compareCells({ ...s, vol: null, ...band }, co, ctx), y = Cm.compareCells({ ...s, ...band }, co, ctx);
          return [x.vol.note, x.beta.note, y.vol.note, y.beta.note]; })() };""",
        TWO_T=TWO_T, MIX_T=MIX_T, BOTH_T=BOTH_T)
    assert got["exact"] is True
    assert got["two"] == {"vol": [L(SHARE, "2025년 8월 28일"), "1"], "beta": [None, None]}
    assert got["mix"]["vol"][0] == L(SHARE, "2024년 4월 17일") + " " + L(BONUS, "2025년 1월 2일") and got["mix"]["beta"][0] is None
    assert got["both"]["vol"][1] is None and got["both"]["beta"][1] is None      # 두 숫자 모두 다른 까닭으로 비었어요 (그 줄이 말해요)
    assert got["sam"] == {"vol": [None, None], "beta": [None, None]}
    assert got["noVol"] == [None, L(SHARE, "2025년 8월 28일"), L(SHARE, "2025년 8월 28일"), None]   # 주가 변동이 없으면 코스피 1% → 칸 밑에 (한 칸에만)


# ── 예전 뱁새 ──
OLDVIEW = """
  const view = (t) => renderToStaticMarkup(h(OLD.CompanyView, { data: CORP, t, heldInfo: null, onBack() {}, onOpen() {}, onCompare() {}, setExplain() {} }));
  const cmp = (t) => renderToStaticMarkup(h(OLD.CompareView, { data: CORP, baseT: t, onOpen() {}, onBack() {}, setExplain() {} }));
  const n = (x) => (x.match(/data-fix="px-adj"/g) || []).length;
"""


def test_old_app_company_view_says_it_once_under_the_beta_line():
    got = run(OLDVIEW + """
      const x = view(TWO_T);
      out = { two: n(x), mix: n(view(MIX_T)), gone: n(view(GONE_T)), sam: n(view('005930')),
        at: [text(x).indexOf('연 변동성'), text(x).indexOf('다시 계산했어요'), text(x).indexOf('투자지표')],
        line: text(x).split('\\n').map((l) => l.trim()).filter((l) => l.includes('다시 계산했어요')) };""", TWO_T=TWO_T, MIX_T=MIX_T, GONE_T=GONE_T)
    assert got["two"] == 1 and got["mix"] == 2 and got["gone"] == 0 and got["sam"] == 0
    assert got["at"][0] < got["at"][1] < got["at"][2], got["at"]
    assert got["line"] == [L(SHARE, "2025년 8월 28일")]


def test_old_app_compare_says_it_in_that_companys_column_only():
    got = run(OLDVIEW + """
      const peers = (t) => { const s = CORP.companies.find((c) => c.t === t).s; return CORP.companies.filter((c) => c.s === s).map((c) => c.t); };
      const x = cmp(TWO_T), y = cmp('005930');
      out = { two: n(x), row: /<tr data-px="adj">/.test(x), afterBeta: x.indexOf('<tr data-px="adj">') > x.lastIndexOf('베타 (시장 대비 출렁임)'),
        mob: x.indexOf('data-fix="px-adj"') > x.indexOf('베타 (시장 대비 출렁임)') && x.indexOf('data-fix="px-adj"') < x.indexOf('deskOnly'),
        sam: n(y), samRow: /<tr data-px="adj">/.test(y), both: n(cmp(BOTH_T)) };""", TWO_T=TWO_T, BOTH_T=BOTH_T)
    # 휴대폰 카드(그 회사 카드 끝)와 넓은 화면 표(베타 줄 밑 줄)에 한 번씩 — 화면에는 둘 중 하나만 보여요 (smoke 가 봐요)
    assert got["two"] == 2 and got["row"] and got["afterBeta"] and got["mob"]
    assert got["sam"] == 0 and not got["samRow"] and got["both"] == 0           # 베타가 다른 까닭으로 비면 그 칸에는 없어요


def test_old_app_merge_keeps_the_marks_and_english_shows_none():
    """#224 리뷰 B1: 합친 줄은 고친 칸을 pxBad 처럼 비워요 (목록 · 위험 계산 · 영어 화면) — 줄은 고친 값을 다시 넣은 펼친 종목 (pxAdjRowFull) 에만."""
    got = run("""
      const L1 = { t: 'Z1', nk: '가', cls: 'kr', price: 1000, beta: 1.1, vol: 30, lo: 800, hi: 1200, pxAdj: [['2025-03-06', 'merge']], pxAdjF: ['vol', 'beta'] };
      const a = D.mergeStocks([], [L1])[0], b = D.mergeStocks([{ t: 'Z1', nk: '가', ne: 'Ga', s: 'etc', cls: 'kr', price: 900, beta: 1, vol: 20, x: {} }], [L1])[0];
      const c = D.mergeStocks([], [{ ...L1, pxAdj: undefined, pxAdjF: undefined }])[0];
      const r = (row, lang) => renderToStaticMarkup(h(OF.PxAdjLine, { c: row, lang, today: '2026-12-08' }));
      const fa = D.pxAdjRowFull(a);
      out = { a: [a.pxAdj, a.pxAdjF], b: [b.pxAdj, b.pxAdjF], c: 'pxAdj' in c, ko: text(r(fa, 'ko')).trim(), en: r(fa, 'en'), list: r(a, 'ko'),
        size: /font-size:12px/.test(r(fa, 'ko')), blank: [a.beta, a.vol, a.noRisk, a.live, b.beta, b.vol, b.noRisk, b.live, a.x.lo, a.x.hi],
        kept: [a.pxAdjV, b.pxAdjV], full: [fa.beta, fa.vol, fa.x.lo, D.pxAdjRowFull(a) === fa, D.pxAdjRowFull(c) === c] };""")
    assert got["a"] == [[["2025-03-06", "merge"]], ["vol", "beta"]] and got["b"] == got["a"] and got["c"] is False
    assert got["ko"] == L(SHARE, "2025년 3월 6일") and got["en"] == ""             # 영어 화면: 승인된 영어 글이 없어 줄 없이
    assert got["list"] == ""                                                      # 비운 줄 (목록이 읽는 그대로): 가리킬 숫자가 없어 줄 없이
    assert got["size"]                                                            # 12px (2.0 의 바닥과 같게)
    # 고친 베타 · 변동성은 '–' · 위험 계산에서 빠져요 (noRisk) · 내장 값(1 · 20)도 쓰지 않아요 · 실시간 아님이 아니에요 · 52주는 고친 칸이 아니라 그대로
    assert got["blank"] == [None, None, True, True, None, None, True, True, 800, 1200]
    assert got["kept"] == [{"beta": 1.1, "vol": 30}] * 2
    assert got["full"] == [1.1, 30, 800, True, True]


def test_the_two_lines_are_jacks_and_are_built_once_per_page():
    """두 줄은 Jack 이 2026-12-13 에 그의 글자로 승인했어요: 승인 문서에 'Jack, 2026-12-13' 으로 그대로 있고, pending 문서의 표에는 없어요.
    처음 초안 두 줄은 소스에도 빌드한 페이지에도 남지 않아요. 빌드한 두 페이지에 글은 한 곳에만 있어요 (다시 빌드했어요)."""
    old = ("{date}에 주식 수가 바뀌어서 그 전 주가는 지금 1주 기준으로 다시 계산했어요.",
           "{date}에 무상증자로 주가 기준이 바뀌어서 그 전 주가는 지금 기준으로 다시 계산했어요.")
    def read(*parts):
        with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
            return fh.read()
    appr = read("docs", "tasks", "v18.3-approved-in-chat.md")
    assert f"| `co.pxAdj.share` | {SHARE} | Jack, 2026-12-13 " in appr and f"| `co.pxAdj.bonus` | {BONUS} | Jack, 2026-12-13 " in appr
    pend = read("docs", "tasks", "v18.3-new-strings-pending.md")
    assert "| `co.pxAdj.share` |" not in pend and "| `co.pxAdj.bonus` |" not in pend
    for f in ("app.html", "baepsae.html"):
        html = read(f)
        assert html.count(SHARE) == 1 and html.count(BONUS) == 1, f
        assert not any(o in html for o in old), f
    for f in (("src", "copy", "v2.js"), ("src", "fixnote.jsx")):
        src = read(*f)
        assert not any(o in src for o in old), f
    lines = [ln for ln in read("src", "copy", "v2.js").splitlines() if SHARE in ln or BONUS in ln]
    assert len(lines) == 2 and all("chat (Jack, 2026-12-13)" in ln and "승인 대기" not in ln for ln in lines), lines


# ── #224 리뷰 1차 B1 (2026-12-08): 그 줄을 말하지 않는 화면은 고친 칸을 pxBad 였을 때처럼 읽어요 ──
# 2.0 은 받을 때 한 번 (load.js resolveLoad → repair.js pxAdjHold) 고친 칸을 빼 두고, 줄을 말하는 회사 페이지 (company.js findCompany) 와 두 종목
# 비교 (compare.jsx) 만 다시 넣어 읽어요 (pxAdjFull). 예전 뱁새는 합칠 때 (data.js mergeStocks) 와 corp.json 을 받을 때 (corpPxAdjHold).
RESOLVE = """
  const fresh = () => ({ d: JSON.parse(JSON.stringify(DATA)), c: JSON.parse(JSON.stringify(CORP)) });
  const resolve = (d, c, now = Date.parse(d.publishedAt) + 3600000) => LD.resolveLoad({ data: { ok: true, data: d }, corp: { ok: true, data: c },
    macro: { ok: false, error: 'test' } }, now);
  const KEYS = ['hi', 'lo', 'vol', 'beta', 'betaSE', 'betaN', 'al', 'r1', 'r3', 'r36', 'mom', 'sh', 'mdd', 'hit', 'mz', 'lz'];
  const nums = (row) => KEYS.filter((k) => typeof (row || {})[k] === 'number');
"""


def test_2_0_lists_read_a_repaired_stock_as_before_its_line_screens_keep_it():
    got = run(RESOLVE + """
      const { d, c } = fresh();
      const raw = JSON.parse(JSON.stringify(DATA));
      const before = { low: RK.critList(raw.stocks, 'kr', 'lowVol').map((r) => r.s.t), trend: RK.critList(raw.stocks, 'kr', 'trend').map((r) => r.s.t) };
      const L = resolve(d, c);
      const s = L.byT.get(TWO_T), o = L.byT.get(OLD_T), co = L.coByT.get(TWO_T);
      const after = { low: RK.critList(L.data.stocks, 'kr', 'lowVol').map((r) => r.s.t), trend: RK.critList(L.data.stocks, 'kr', 'trend').map((r) => r.s.t) };
      const card = (id) => E.CARDS.find((x) => x.id === id);
      const full = CJ.findCompany(L, TWO_T);
      const rawTwo = raw.stocks.find((x) => x.t === TWO_T);
      out = { list: nums(s), old: nums(o), kept: Object.keys(s.pxAdjV || {}).sort(), want: KEYS.filter((k) => rawTwo[k] != null).sort(), corp: nums(co).length,
        before: [before.low.includes(TWO_T), before.trend.includes(TWO_T)], after: [after.low.includes(TWO_T), after.trend.includes(TWO_T)],
        others: after.low.filter((t) => t !== TWO_T).length === before.low.filter((t) => ![TWO_T, MIX_T, OLD_T, BOTH_T, GONE_T].includes(t)).length,
        raw: [E.cardRaw(s, card('lowVol')), E.cardRaw(s, card('trend'))],
        page: [nums(full).join() === nums(raw.stocks.find((x) => x.t === TWO_T)).join(), full === CJ.findCompany(L, TWO_T), full.vol === raw.stocks.find((x) => x.t === TWO_T).vol],
        sam: CJ.findCompany(L, '005930') === L.byT.get('005930'),
        warn: warns.filter((w) => w.includes('repaired')).length };""", TWO_T=TWO_T, MIX_T=MIX_T, OLD_T=OLD_T, BOTH_T=BOTH_T, GONE_T=GONE_T)
    assert got["list"] == [] and got["old"] == ["hi", "lo", "r1", "r3", "mom", "mz"]   # 목록이 읽는 줄: 고친 칸은 없어요 (오래된 분할: 52주 쪽은 그대로)
    # 줄을 말할 화면이 다시 읽을 값: 시험 데이터의 그 종목에 있던 고친 칸 모두 (하나도 없으면 실패 · #224 리뷰 2차)
    assert len(got["want"]) >= 8 and set(got["want"]) <= set(ALL) and got["kept"] == got["want"], (got["kept"], got["want"])
    assert got["corp"] > 0                                                           # corp.json 은 회사 페이지만 읽어요 (그대로)
    assert got["before"] == [True, True] and got["after"] == [False, False]          # 낮은 변동성 · 추세 목록에서 빠져요 (pxBad 였을 때처럼)
    assert got["others"]                                                             # 다른 종목은 그대로
    assert got["raw"] == [None, None]                                                # 만들기의 추세 · 저변동 기준 (engine.cardRaw) 도 빈 칸
    assert got["page"] == [True, True, True]                                         # 회사 페이지는 고친 숫자를 다시 읽어요 (모두 · 같은 객체)
    assert got["sam"] is True and got["warn"] == 1                                   # 표시 없는 종목은 그대로 · 콘솔에 한 줄


def test_2_0_company_page_and_compare_keep_the_numbers_with_the_line_after_load():
    got = run(RESOLVE + COMPANY.replace("load: LOAD", "load: L2") + """
      const { d, c } = fresh();
      const L2 = resolve(d, c);
      const x = page(TWO_T);
      const fit = CJ.cardRanks(CJ.findCompany(L2, TWO_T), L2.data.stocks, 'market').rows.filter((r) => ['lowVol', 'trend'].includes(r.id));
      const plain = CJ.cardRanks(L2.byT.get(TWO_T), L2.data.stocks, 'market').rows.filter((r) => ['lowVol', 'trend'].includes(r.id));
      const ctx = { stocks: L2.data.stocks, points: null, names: null, load: L2, groups: null, row: null };
      const cells = (row) => { const y = Cm.compareCells(row, L2.coByT.get(TWO_T), ctx); return [y.vol.text, y.vol.note]; };
      out = { line: (x.match(/data-ui-v2="px-adj"/g) || []).length, range: /data-ui-v2="co-range"/.test(x), fit: fit.map((r) => !!r.blank),
        plain: plain.map((r) => !!r.blank), full: cells(R.pxAdjFull(L2.byT.get(TWO_T))), list: cells(L2.byT.get(TWO_T)) };""", TWO_T=TWO_T)
    assert got["line"] == 1 and got["range"]                                         # 52주 막대와 그 밑 줄 (받은 뒤에도)
    assert got["fit"] == [False, False]                                              # 회사 페이지: 고친 숫자로 매긴 순위 (그 페이지에 줄이 있어요)
    assert got["plain"] == [True, True]                                              # 목록이 읽는 줄로는 순위 없음 (pxBad 였을 때처럼)
    assert got["full"][1] == L(SHARE, "2025년 8월 28일") and got["full"][0] != "–"    # 두 종목 비교 (pxAdjFull): 숫자와 그 줄
    assert got["list"][1] is None                                                    # 비운 줄 그대로면 줄 없이 '–' (그래서 화면은 pxAdjFull 로 읽어요)


def test_2_0_compare_screen_reads_the_repaired_numbers_back():
    got = run(RESOLVE + """
      const { d, c } = fresh();
      const L2 = resolve(d, c);
      const deck = { id: 'd1', name: 'x', settings: { points: { value: 3 } }, holdings: [{ t: '005930', nk: '삼성전자', cls: 'kr', w: 50 }, { t: '000660', nk: 'SK하이닉스', cls: 'kr', w: 50 }] };
      let html = '', err = null;
      try {
        html = renderToStaticMarkup(h(Cm.Compare, { deck, draft: { over: {}, adds: [], removed: [], maxPct: null, last: null, touched: false }, load: L2, pad: 0, candT: TWO_T, holdT: null, setHoldT() {}, xOf: () => null,
          onBack() {}, onAdd() {}, onSwap() {} }));
      } catch (e) { err = String(e && e.stack || e).slice(0, 400); }
      out = { err, n: count(html, '다시 계산했어요'), line: text(html).split('\\n').map((l) => l.trim()).filter((l) => l.includes('다시 계산했어요')) };""",
        TWO_T=TWO_T)
    assert got["err"] is None, got["err"]
    assert got["n"] == 1 and got["line"] == [L(SHARE, "2025년 8월 28일")]             # 후보 칸의 주가 변동 밑에 한 번


def test_a_mark_that_cannot_be_read_shows_its_numbers_nowhere():
    """읽을 수 없는 표시 (날짜 없는 사건) · 승인된 글이 없는 종류: 줄을 말할 수 없으니 고친 숫자는 어디에도 (회사 페이지에도) 없어요."""
    got = run(RESOLVE + """
      const { d, c } = fresh();
      for (const row of [d.stocks.find((x) => x.t === TWO_T), c.companies.find((x) => x.t === TWO_T)]) row.pxAdj = [['2025-03-06', 'merge'], ['x', 'merge']];
      const L2 = resolve(d, c);
      const k = C2.co.pxAdj; C2.co.pxAdj = { share: SHARE, bonus: null };
      const { d: d3, c: c3 } = fresh();
      const L3 = resolve(d3, c3);
      C2.co.pxAdj = k;
      out = { s: nums(L2.byT.get(TWO_T)), kept: 'pxAdjV' in L2.byT.get(TWO_T), co: nums(L2.coByT.get(TWO_T)), page: nums(CJ.findCompany(L2, TWO_T)),
        mixS: nums(CJ.findCompany(L3, MIX_T)), mixCo: nums(L3.coByT.get(MIX_T)),
        two: nums(CJ.findCompany(L3, TWO_T)).join() === nums(DATA.stocks.find((x) => x.t === TWO_T)).join(),
        warn: warns.filter((w) => w.includes("can't have the line said")).length };""", TWO_T=TWO_T, MIX_T=MIX_T)
    assert got["s"] == [] and got["kept"] is False and got["co"] == [] and got["page"] == []
    assert got["mixS"] == [] and got["mixCo"] == [] and got["two"] is True            # 무상증자 글이 없으면 그 종목만 (분할 · 병합 종목은 그대로)
    assert got["warn"] == 2


def test_old_app_lists_read_it_blank_and_the_line_places_keep_it():
    got = run(RESOLVE + """
      const raw = JSON.parse(JSON.stringify(DATA)), rawC = JSON.parse(JSON.stringify(CORP));
      const st = D.mergeStocks([], raw.stocks), s = st.find((x) => x.t === TWO_T), sam = st.find((x) => x.t === '005930');
      const peers = st.filter((x) => x.s === s.s).slice(0, 4);
      const t = (k) => k;
      const row = (open, lang) => text(renderToStaticMarkup(h(DT.StockRow, { s, lang, t, mode: 'pro', settings: null, loaded: false, onAdd() {}, open,
        onToggle() {}, peers: peers.includes(s) ? peers : [s, ...peers], updateStock() {} })));
      const head = (x) => (x.match(/β [^·\\n]+ · σ [^·\\n]+/) || [''])[0].trim();
      const f = { sec: 'all', capMin: 0, vz: 0, qz: 0, mz: 0, pz: 0, lz: 1 };
      const inScreen = OLD.screenFilter(rawC.companies, f).some((x) => x.t === TWO_T);
      const held = D.corpPxAdjHold(rawC, 'test');
      const inScreen2 = OLD.screenFilter(rawC.companies, f).some((x) => x.t === TWO_T);
      const view = renderToStaticMarkup(h(OLD.CompanyView, { data: rawC, t: TWO_T, heldInfo: null, onBack() {}, onOpen() {}, onCompare() {}, setExplain() {} }));
      const cmp = renderToStaticMarkup(h(OLD.CompareView, { data: rawC, baseT: TWO_T, onOpen() {}, onBack() {}, setExplain() {} }));
      out = { closed: head(row(false, 'ko')), openKo: head(row(true, 'ko')), openEn: head(row(true, 'en')), lineKo: count(renderToStaticMarkup(h(DT.StockRow,
        { s, lang: 'ko', t, mode: 'pro', settings: null, loaded: false, onAdd() {}, open: true, onToggle() {}, peers: [s], updateStock() {} })), '다시 계산했어요'),
        lineEn: count(row(true, 'en'), '다시 계산했어요'), lineClosed: count(row(false, 'ko'), '다시 계산했어요'),
        risk: [s.beta, s.vol, s.noRisk, s.live, sam.noRisk === undefined], screen: [inScreen, inScreen2], held: held.includes(TWO_T),
        corp: nums(rawC.companies.find((x) => x.t === TWO_T)), view: count(view, '다시 계산했어요'), viewVol: /연 변동성/.test(view), cmp: count(cmp, '다시 계산했어요') };""",
        TWO_T=TWO_T)
    got_nums = got.pop("corp")
    assert got["closed"] == "β – · σ –"                                              # 접힌 줄: pxBad 였을 때처럼 '–'
    assert got["openKo"].startswith("β ") and "–" not in got["openKo"]               # 펼친 한국어 줄: 고친 숫자와 그 줄
    assert got["lineKo"] == 1 and got["lineClosed"] == 0
    assert got["openEn"] == "β – · σ –" and got["lineEn"] == 0                       # 영어 화면: 줄이 없으니 숫자도 '–' (pxBad 처럼)
    assert got["risk"] == [None, None, True, True, True]                             # 내 포트폴리오 진단: 위험 계산에서 빠져요 (noRisk)
    assert got["screen"] == [True, False] and got["held"]                            # 조건 검색 (저변동 팩터): 빠져요
    assert got_nums == []                                                            # 시장 지도 · 기업 찾기 · 첫 화면 카드가 읽는 줄
    assert got["view"] == 1 and got["viewVol"] and got["cmp"] == 2                   # 기업분석 · 기업 비교는 숫자와 그 줄 (다시 넣어 읽어요)


# ── #224 리뷰 2차 (2026-12-08) ──
def test_old_app_both_corp_json_loads_set_the_repaired_numbers_aside():
    """예전 뱁새가 corp.json 을 받는 두 길이 모두 고친 칸을 빼 두어요 (data.js corpPxAdjHold): 기업분석 (corp.jsx loadCorpView → 조건 검색 표) 과
    첫 화면 성적표 · 포트폴리오 (data.js loadCorpOnce → shell.jsx ScoreCard 의 '3개월'). 받은 그대로 그리면 숫자가 보여요 (대조). 진짜 받는 길로
    (fetch 만 바꿔서) 받아 그려요: 두 부름 중 하나를 지우면 이 시험이 실패해요."""
    got = run(RESOLVE + """
      const calls = [];
      globalThis.fetch = async (p) => { calls.push(String(p)); return { ok: true, status: 200, text: async () => JSON.stringify(CORP) }; };
      const rawRow = CORP.companies.find((x) => x.t === TWO_T), nk = rawRow.nk;
      const screener = (data) => renderToStaticMarkup(h(OLD.ScreenerView, { data, onOpen() {}, setExplain() {} }));
      const cells = (html) => { const tr = html.split('<tr').find((x) => x.includes('>' + nk + '<span'));
        return tr ? [...tr.matchAll(/<td[^>]*>([^<]*)<\\/td>/g)].map((m) => m[1]) : null; };
      const card = (c, corp) => text(renderToStaticMarkup(h(SH.ScoreCard, { c, sectors: corp.sectors, onOpenCorp() {}, onQuickDiag() {}, lang: 'ko', asOf: null, corp })));
      const r = await OLD.loadCorpView();
      const once = await D.loadCorpOnce();
      const vRow = r.data.companies.find((x) => x.t === TWO_T), oRow = once.companies.find((x) => x.t === TWO_T);
      const page = renderToStaticMarkup(h(OLD.CompanyView, { data: r.data, t: TWO_T, heldInfo: null, onBack() {}, onOpen() {}, onCompare() {}, setExplain() {} }));
      out = { calls, ok: r.ok, r3: rawRow.r3, raw: cells(screener(CORP)), view: cells(screener(r.data)), viewNums: nums(vRow), viewPrice: vRow.price === rawRow.price,
        page: count(page, '다시 계산했어요'),
        cardRaw: /3개월/.test(card(rawRow, CORP)), cardOnce: /3개월/.test(card(oRow, once)), onceNums: nums(oRow), oncePrice: oRow.price === rawRow.price,
        sam: nums(once.companies.find((x) => x.t === '005930')).join() === nums(CORP.companies.find((x) => x.t === '005930')).join(),
        warn: ['기업분석', '포트폴리오 · 첫 화면'].map((w) => warns.filter((x) => x.includes('corp.json pxAdj · ' + w)).length) };""", TWO_T=TWO_T)
    assert got["calls"] == ["./corp.json", "./corp.json"] and got["ok"]
    # 조건 검색 표 (기업분석 탭의 받는 길): 받은 그대로면 3개월 칸에 숫자, loadCorpView 로 받으면 '–' (pxBad 였을 때처럼)
    assert got["raw"] is not None and got["raw"][-1] == f"{got['r3']:.1f}", got["raw"]
    assert got["view"] is not None and got["view"][-1] == "–" and got["view"][:-1] == got["raw"][:-1], got["view"]
    assert got["viewNums"] == [] and got["viewPrice"]                              # 고친 칸만 비워요 (가격은 그대로)
    assert got["page"] == 1                                                         # 기업분석 회사 화면은 다시 넣어 읽어요 (숫자와 그 줄)
    # 첫 화면 성적표 (loadCorpOnce): 받은 그대로면 '3개월 +7.4%', 그 길로 받으면 없어요
    assert got["cardRaw"] is True and got["cardOnce"] is False
    assert got["onceNums"] == [] and got["oncePrice"] and got["sam"]
    assert got["warn"] == [1, 1]                                                    # 받는 길마다 콘솔에 한 줄


def test_old_app_reads_corp_json_only_through_the_two_holding_loads():
    """위 시험이 그려 보는 두 길 말고 corp.json 을 받는 곳이 예전 뱁새에 생기면 실패해요 (새 길은 고친 칸을 빼 두지 않을 수 있어요).
    기업분석 탭 (CorpApp) 은 loadCorpView 로 받아요."""
    import re
    found = []
    for dirpath, _dirs, names in os.walk(os.path.join(ROOT, "src")):
        if os.path.relpath(dirpath, ROOT).replace(os.sep, "/").startswith("src/v2"):
            continue                                                                # 2.0 은 load.js resolveLoad 가 빼 두어요 (위 시험들)
        for n in names:
            if n.endswith((".js", ".jsx")):
                src = open(os.path.join(dirpath, n), encoding="utf-8").read()
                found += [(n, m.start()) for m in re.finditer(r'corp\.json["\']', src)
                          if not src[src.rfind("\n", 0, m.start()) + 1:m.start()].lstrip().startswith("//")]
    srcs = {n: open(os.path.join(ROOT, "src", n), encoding="utf-8").read() for n in ("corp.jsx", "data.js")}
    where = sorted((n, srcs[n][:p].rfind("function ")) for n, p in found)
    names = sorted(re.match(r"function (\w+)", srcs[n][i:]).group(1) for n, i in where)
    assert names == ["loadCorpOnce", "loadCorpView"], found
    app = srcs["corp.jsx"][srcs["corp.jsx"].index("export default function CorpApp("):]
    assert "await loadCorpView()" in app and "loadJson(" not in app.split("loadDisc")[0].split("store.get")[0], app[:200]


def test_old_app_data_edit_keeps_what_the_user_typed_on_an_opened_row():
    """예전 뱁새 종목 고르기의 '데이터 수정' 칸 (detail.jsx updateStock 이 그 줄에 값을 써요): 펼친 한국어 줄은 고친 값을 비어 있는 칸에만 다시 넣어요
    (data.js pxAdjRowFull) — 사용자가 넣은 베타 · 0 · 52주는 그대로."""
    got = run("""
      const L1 = { t: 'Z1', nk: '가', cls: 'kr', price: 1000, beta: 1.1, vol: 30, lo: 800, hi: 1200, pxAdj: [['2025-03-06', 'merge']], pxAdjF: ['vol', 'beta', 'lo', 'hi'] };
      const a = D.mergeStocks([], [L1])[0];
      const upd = (row, k, v) => ({ ...row, [k]: v });                               // detail.jsx updateStock 과 같은 모양
      const typed = D.pxAdjRowFull(upd(a, 'beta', 0.8)), zero = D.pxAdjRowFull(upd(a, 'vol', 0));
      const lo = D.pxAdjRowFull({ ...a, x: { ...a.x, lo: 5 } }), full = D.pxAdjRowFull(a);
      out = { held: [a.beta, a.vol, a.x.lo, a.x.hi], full: [full.beta, full.vol, full.x.lo, full.x.hi], typed: [typed.beta, typed.vol],
        zero: [zero.beta, zero.vol], lo: [lo.x.lo, lo.x.hi] };""")
    assert got["held"] == [None, None, None, None]
    assert got["full"] == [1.1, 30, 800, 1200]                                     # 아무것도 넣지 않았으면 고친 값 모두
    assert got["typed"] == [0.8, 30] and got["zero"] == [1.1, 0] and got["lo"] == [5, 1200]


def test_a_field_list_with_unknown_names_never_takes_a_price_out():
    """pxAdjF 에 고친 칸이 아닌 이름 (예: price) 이 있으면 읽을 수 없는 표시예요: 고칠 수 있는 칸 (PX_BAD_ALL) 만 모두 빼 두고 어디에도 다시 넣지 않아요.
    가격 같은 다른 칸은 그대로 (#224 리뷰 2차)."""
    got = run(RESOLVE + """
      const M = { pxAdj: [['2025-03-06', 'merge']] };
      const rows = [{ t: 'A', price: 1000, per: 9, vol: 30, beta: 1.1, ...M, pxAdjF: ['price', 'vol'] }, { t: 'B', price: 900, vol: 20, beta: 1, ...M, pxAdjF: ['vol'] }];
      const h1 = R.pxAdjHold(rows, (row, m) => R.pxAdjReadable(m));                 // 두 앱이 넘기는 keep 과 같아요
      const { d, c } = fresh();
      for (const row of [d.stocks.find((x) => x.t === TWO_T), c.companies.find((x) => x.t === TWO_T)]) row.pxAdjF = ['price', 'per', 'vol'];
      const L2 = resolve(d, c);
      const s2 = L2.byT.get(TWO_T), raw = DATA.stocks.find((x) => x.t === TWO_T);
      const old = D.mergeStocks([], [{ t: 'Z1', nk: '가', cls: 'kr', price: 1000, per: 9, beta: 1.1, vol: 30, ...M, pxAdjF: ['price', 'per'] }])[0];
      const oc = { companies: [{ t: 'Z2', cls: 'kr', price: 500, per: 7, r3: 4, ...M, pxAdjF: ['price'] }] }; D.corpPxAdjHold(oc, 'test');
      out = { held: [R.pxAdjHeld({ pxAdjF: ['price', 'vol'] }).join(), R.pxAdjHeld({ pxAdjF: ['vol', 'hi'] }).join()], all: KEYS.join(),
        readable: [R.pxAdjReadable({ ...M, pxAdjF: ['price', 'vol'] }), R.pxAdjReadable({ ...M, pxAdjF: ['vol'] }), R.pxAdjReadable({ ...M, pxAdjF: ['vol', 7] })],
        hold: h1, a: [rows[0].price, rows[0].per, rows[0].vol, rows[0].beta, 'pxAdjV' in rows[0]], b: [rows[1].price, rows[1].vol, rows[1].beta, rows[1].pxAdjV],
        v2: [s2.price === raw.price, s2.per === raw.per, nums(s2), 'pxAdjV' in s2, nums(CJ.findCompany(L2, TWO_T))],
        old: [old.price, old.per, old.beta, old.vol, 'pxAdjV' in old], corp: [oc.companies[0].price, oc.companies[0].per, oc.companies[0].r3, 'pxAdjV' in oc.companies[0]] };""",
        TWO_T=TWO_T)
    assert got["held"] == [got["all"], "vol,hi"]                                   # 모르는 이름이 있으면 고칠 수 있는 칸 모두 (price 없이)
    assert got["readable"] == [False, True, False]
    assert got["hold"] == {"held": ["A", "B"], "kept": ["B"]}
    assert got["a"] == [1000, 9, None, None, False]                                # 가격 · PER 그대로 · 고칠 수 있는 칸은 빼고 다시 넣지 않아요
    assert got["b"] == [900, None, 1, {"vol": 20}]                                  # 읽을 수 있는 표시는 그대로 (vol 만)
    assert got["v2"] == [True, True, [], False, []]                                # 2.0: 가격 · PER 그대로 · 고친 칸은 어디에도 없어요
    assert got["old"] == [1000, 9, None, None, False]                              # 예전 뱁새 합친 줄
    assert got["corp"] == [500, 7, None, False]                                    # 예전 뱁새 corp.json
