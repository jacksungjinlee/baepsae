# -*- coding: utf-8 -*-
"""짧은 회계기간 배당 회사의 1년 치 배당수익률 화면 (Jack, 2026-12-23 A3 · A4 · 줄 1b · 1c) — run in Node.

파이프라인이 1년 치를 셈한 회사 (data.json dvPer 2 · dyt · dpsY · dvYn · dvLine 없음, tests/test_kr_period_div_year.py): 2.0 은 그 배당수익률을
줄 1a 가 서던 곳 (요약의 배당 칸 · 배당 탭 · 후보 고르기 근거 수치 · 관심 종목 카드 · 두 종목 비교 칸) 에 보이고, 그 밑에 줄 1b 하나. 사업보고서
연도 줄 (basisKr) 은 없어요 (한 사업보고서의 배당이 아니에요). 막대 · 추세 · 오늘 기준 1주 배당 · 배당 감소 쌍은 #287 그대로 없어요. 100만원어치 카드는 그 12달 배당 (dpsY) 으로 보이고 그 밑 줄은 줄 1b (#293 리뷰 N2).
매수 계획의 연 배당금은 그 12달 배당 (dpsY × 주식 수). 상장한 지 1년이 안 된 회사 (dvPer 3 · dvLine 5) 는 줄 1a 자리에 줄 1c. 예전 앱은 기업분석
배당수익률 칸에 같은 수익률과 줄 (막대 없음). 시험 데이터는 tests/fixtures/v2 의 삼성전자 줄에 2026-12-23 발행본의 칸을 넣은 회사들이에요.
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
        "CO": "src/v2/company.jsx", "CT": "src/v2/cotabs.jsx", "Cm": "src/v2/compare.jsx", "Wx": "src/v2/watch.jsx", "PK": "src/v2/pick.jsx",
        "Ed": "src/v2/edit.js", "R": "src/v2/rules.js", "CP": "src/copy/v2.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
LINE_1A = "한 해에 여러 번 주는 배당을 한 번만 세고 있어, 고치는 동안 배당수익률을 비워 두었어요."
LINE_1B2 = "최근 1년 배당 2번을 합쳐서 계산했어요."          # 2026-12-31: Jack 12-30 답 6a 의 새 줄 1b
LINE_1B4 = "최근 1년 배당 4번을 합쳐서 계산했어요."
LINE_1C = "배당을 주기 시작한 지 1년이 안 돼 1년 치를 합칠 수 없어 비워 두었어요."
HID = dict(dps3a=[None, None, None], dpsF=[None, None, None], divSt="nd")
CASES = {   # 2026-12-23 발행본의 칸을 파이프라인이 1년 치로 적은 모양 (12-24 에 읽은 배당결정)
    "293940": dict(nk="신한알파리츠", dps=173.0, dps3=[173.0, 175.0, 642.0], **HID, dvPer=2, dpsY=366.0, dvYn=2, dyt=6.43, dz=80, price=5690.0),
    "395400": dict(nk="SK리츠", dps=70.0, dps3=[70.0, 66.0, 66.0], **HID, dvPer=2, dpsY=274.0, dvYn=4, dyt=5.18, dz=70, price=5290.0),
    "330590": dict(nk="롯데리츠", dps=117.0, dps3=[117.0, 112.0, 103.0], **HID, dvLine=5, dvPer=1, price=3350.0),        # 줄 1a 그대로
    "900020": dict(nk="새 리츠", dps=120.0, dps3=[120.0, None, None], **HID, dvLine=5, dvPer=3, price=5000.0),            # 줄 1c
    "900030": dict(nk="어긋난 리츠", dps=120.0, dps3=[120.0, 110.0, 100.0], **HID, dvPer=2, dpsY=230.0, dvYn=2, dyt=9.99, dz=90,
                   price=5000.0),                                                                                     # 칸이 서로 맞지 않음
    "900010": dict(nk="롯데리츠 (오늘까지의 모양)", dps=117.0, dps3=[117.0, 112.0, 103.0], dps3a=[117.0, 112.0, 103.0], dpsF=[1.0, 1.0, 1.0],
                   divSt="same", dyt=3.49, dy=3.0, price=3350.0),
}
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-peryear-")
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
            "const { OLD, D, TK, E, K, CO, CT, Cm, Wx, PK, Ed, R, CP } = B; const C2 = CP.C;\n"
            "console.warn = () => {}; console.info = () => {};\n"
            "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
            "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\\n'));\n"
            f"const DATA = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
            f"const CORP = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
            f"const CASES = {json.dumps(CASES, ensure_ascii=False)};\n"
            "const S0 = DATA.stocks.find((x) => x.t === '005930'), C0 = CORP.companies.find((x) => x.t === '005930');\n"
            "for (const t of Object.keys(CASES)) { DATA.stocks = DATA.stocks.filter((x) => x.t !== t); CORP.companies = CORP.companies.filter((x) => x.t !== t); }\n"
            "for (const [t, f] of Object.entries(CASES)) {\n"
            "  const row = { ...f, t, fy: 2025 }; const s = { ...S0, ...row }, c = { ...C0, ...row };\n"
            "  delete c.dvLine;                                   // dvLine 은 data.json 만 (파이프라인 그대로)\n"
            "  for (const o of [s, c]) { for (const k of ['dyt', 'dz', 'dy', 'dvPer', 'dvLine', 'dpsY', 'dvYn']) if (row[k] == null) delete o[k]; }\n"
            "  DATA.stocks.push(s); CORP.companies.push(c);\n"
            "}\n"
            "DATA.divCheck = { v: 1 };\n"
            "E.setDataShape(DATA);\n"
            "const LOAD = { status: 'ok', data: DATA, corp: CORP, fresh: { md: null, days: 0, stale: false }, byT: new Map(DATA.stocks.map((s) => [s.t, s])),"
            " coByT: new Map(CORP.companies.map((x) => [x.t, x])), preview: false };\n"
            "const S = (t) => LOAD.byT.get(t), O = (t) => LOAD.coByT.get(t);\n"
            "const tile = (t) => { const v = CO.tileViews(LOAD, S(t)).find((x) => x.topic === 'div'); return v ? { phrase: v.phrase, number: v.number || null,"
            " note: v.note || null, ui: v.noteUi || null, basis: v.basis || null } : null; };\n"
            "const TAB = (t) => { const html = renderToStaticMarkup(h(CT.DivTab, { load: LOAD, s: S(t) }));"
            " const notes = [...html.matchAll(/data-ui-v2=\"(co-div-[a-z-]+-(?:hidden|short|year))\"[^>]*>([^<]*)</g)].map((m) => [m[1], ent(m[2])]);"
            " const yd = /data-ui-v2=\"co-dps-year\" data-dps=\"([^\"]*)\" data-n=\"([^\"]*)\"/.exec(html);"
            " return { notes, year: yd ? [Number(yd[1]), Number(yd[2])] : null, dps: html.includes('data-ui-v2=\"co-dps\"'), million: html.includes('co-million'),"
            " mwon: (/data-ui-v2=\"co-million\" data-won=\"([^\"]*)\"/.exec(html) || [null, null])[1],"
            " mtext: (() => { const i = html.indexOf('data-ui-v2=\"co-million\"'); return i < 0 ? '' : text(html.slice(i, html.indexOf('</section>', i) > 0 ? html.indexOf('</section>', i) : undefined)); })(),"
            " bars: html.includes('data-ui-v2=\"bars\"'), text: text(html) }; };\n"
            "const ctx = { stocks: DATA.stocks, points: { value: 3, div: 2 }, names: Ed.indNames(DATA.stocks), load: LOAD, groups: null, row: null };\n"
            "const cmp = (t) => { const c = Cm.compareCells(S(t), O(t), ctx).dy; return { text: c.text, note: c.note, blank: c.data.blank || null }; };\n"
            "const rec = (t) => text(renderToStaticMarkup(h(PK.Receipts, { s: S(t), co: O(t), c: { total: null, scores: {} }, st: { points: {} }, load: LOAD })));\n"
            "const watch = (t) => text(renderToStaticMarkup(h(Wx.WatchScreen, { load: LOAD, store: { data: { v: 1, decks: [],"
            " watch: { [t]: { at: '2026-11-01', ts: 1, conds: [{ k: 'dyAtLeast', v: 0.1 }] } } }, writable: true }, setStoreData() {}, pad: 0, onBack() {}, onAdd() {} })));\n"
            "const tileOf = (html) => { const i = html.indexOf('>배당수익률<'); const e = html.indexOf('싼 값이', i); return i < 0 || e < 0 ? '' : html.slice(i, e); };\n"
            "const VIEW = (t) => { const tile = tileOf(renderToStaticMarkup(h(OLD.CompanyView, { data: CORP, t, heldInfo: null, onBack() {}, onOpen() {},"
            " onCompare() {}, setExplain() {} }))); const m = /data-div-line=\"(per[A-Za-z]+)\"[^>]*>([^<]*)</.exec(tile);"
            " return { ui: m ? m[1] : null, line: m ? ent(m[2]) : null, lines: (tile.match(/data-div-line=/g) || []).length, val: (/(\\d+\\.\\d%|—)/.exec(text(tile)) || [null])[0],"
            " barsHidden: tile.includes('data-div-bars=\"perHidden\"'), trend: /증가|감소|유지/.test(tile), payout: tile.includes('배당성향') }; };\n"
            "let out;\n" + body + "\nconsole.log(JSON.stringify(out));")
    tmp = bundle_dir()
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=tmp)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=tmp, capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_lines_are_jacks_lines_in_both_apps():
    got = run("out = { y: C2.co.div.periodYear, s: C2.co.div.periodShort, oy: D.OLD_DIV_PER_YEAR, os: D.OLD_DIV_PER_SHORT,"
              " ui: K.DIV_HIDDEN_UI.periodShort };")
    assert got == {"y": "최근 1년 배당 {n}번을 합쳐서 계산했어요.", "s": LINE_1C, "oy": "최근 1년 배당 {n}번을 합쳐서 계산했어요.",
                   "os": LINE_1C, "ui": "div-period-short"}


def test_the_engine_reads_the_year_only_when_the_fields_agree():
    got = run("out = {}; for (const t of Object.keys(CASES)) out[t] = { yr: E.krDivYear(S(t)), st: E.krDivState(S(t), O(t)), y: E.krYieldToday(S(t)),"
              " card: E.krDivYield(S(t)), pairs: E.divCutPairs(S(t), O(t)), pm: K.perMillionKr(S(t), O(t)) };"
              " E.setDataShape({}); out.older = E.krDivYear(S('293940')); E.setDataShape(DATA);")
    assert got["293940"]["yr"] == {"y": 6.43, "n": 2, "sum": 366}
    assert got["293940"]["st"] == {"zero": False, "y": 6.43, "now": None, "year": {"y": 6.43, "n": 2, "sum": 366}}
    assert got["293940"]["y"] == 6.43 and got["293940"]["card"] == 6.43                    # 후보 고르기 · 배당 카드도 같은 1년 치
    assert got["395400"]["yr"]["n"] == 4
    for t in ("293940", "395400", "330590", "900020", "900030"):
        assert got[t]["pairs"] is None, t                                                   # 배당 감소 쌍은 #287 그대로 없음
    # 100만원어치 (#293 리뷰 N2): 1년 치 종목은 그 12달 배당 (dpsY · 오늘 1주 기준) 으로 — 1,000,000 × 366 ÷ 5,690 = 64,323 → 64,000원 (화면에는 「약 6.4만원」)
    assert got["293940"]["pm"] == {"won": 64000, "raw": 1e6 * 366 / 5690} and got["395400"]["pm"]["won"] == 52000
    for t in ("330590", "900020", "900030"):
        assert got[t]["pm"] is None, t
    for t in ("330590", "900020", "900030"):
        assert got[t]["yr"] is None and got[t]["y"] is None, t                              # 칸이 맞지 않으면 보이지 않아요
    assert got["900030"]["st"] == {"zero": False, "y": None, "now": None}
    assert got["older"] is None
    assert got["900010"]["yr"] is None and got["900010"]["y"] == 3.49


def test_the_summary_tile_shows_the_year_with_line_1b_and_no_report_year():
    got = run("out = {}; for (const t of ['293940', '395400', '330590', '900020', '900030', '900010']) out[t] = tile(t);")
    a = got["293940"]
    assert a["number"] == "배당수익률 6.4%" and a["note"] == LINE_1B2 and a["ui"] == "div-period-year" and a["basis"] is None
    assert got["395400"]["note"] == LINE_1B4
    assert got["330590"]["note"] == LINE_1A and got["330590"]["number"] is None
    assert got["900020"]["note"] == LINE_1C and got["900020"]["ui"] == "div-period-short" and got["900020"]["number"] is None
    assert got["900030"]["number"] is None and got["900030"]["note"] is None                # 맞지 않는 칸: 숫자도 줄도 없음 (지어낸 숫자 없이)
    assert got["900010"]["note"] is None and "사업보고서" in (got["900010"]["basis"] or "")


def test_the_div_tab_shows_the_twelve_months_per_share_with_line_1b_once():
    got = run("out = {}; for (const t of ['293940', '330590', '900020']) out[t] = TAB(t);")
    a = got["293940"]
    assert a["year"] == [366, 2] and a["notes"] == [["co-div-period-year", LINE_1B2]]
    assert "1주당 1년 배당" in a["text"] and "배당을 줘요" in a["text"] and "사업보고서" not in a["text"]
    assert not a["dps"] and not a["bars"]
    # 100만원어치 카드: 12달 배당으로 · 그 밑 줄은 사업보고서가 아니라 줄 1b (#293 리뷰 N2: 숫자가 사라지지 않고, 어떻게 셈했는지 말해요)
    assert a["million"] and a["mwon"] == "64000"
    assert LINE_1B2 in a["mtext"] and "앞으로도 같다는 약속은 아니에요." in a["mtext"] and "지난 1년 배당으로" in a["mtext"]
    assert not got["330590"]["million"] and not got["900020"]["million"]
    assert got["330590"]["notes"] == [["co-div-period-hidden", LINE_1A]] and got["330590"]["year"] is None
    assert got["900020"]["notes"] == [["co-div-period-short", LINE_1C]] and got["900020"]["year"] is None


def test_receipts_compare_and_watch_say_line_1b_under_the_year():
    got = run("out = { rec: rec('293940'), rec1a: rec('330590'), rec1c: rec('900020'), cmp: cmp('293940'), cmp1c: cmp('900020'),"
              " w: watch('293940'), w1c: watch('900020'), w0: watch('900010') };")
    assert "6.4%" in got["rec"] and got["rec"].count(LINE_1B2) == 1
    assert LINE_1A in got["rec1a"] and LINE_1B2 not in got["rec1a"]
    assert LINE_1C in got["rec1c"]
    assert got["cmp"] == {"text": "6.4%", "note": LINE_1B2, "blank": None}
    assert got["cmp1c"]["note"] == LINE_1C and got["cmp1c"]["blank"] == "div-period-short"
    assert got["w"].count(LINE_1B2) == 1 and LINE_1C in got["w1c"]
    assert "최근 1년 배당" not in got["w0"]


def test_the_plan_counts_the_twelve_months_and_still_leaves_out_line_1a():
    got = run("out = { y: E.annualDividend([{ s: S('293940'), shares: 10 }], 1400, LOAD.coByT),"
              " a: E.annualDividend([{ s: S('330590'), shares: 10 }], 1400, LOAD.coByT),"
              " c: E.annualDividend([{ s: S('900020'), shares: 10 }], 1400, LOAD.coByT) };")
    assert got["y"] == {"won": 3660, "unknown": 0, "unchecked": []}
    assert got["a"]["unchecked"] == [{"t": "330590", "nk": "롯데리츠"}] and got["c"]["unchecked"] == [{"t": "900020", "nk": "새 리츠"}]


def test_the_old_app_tile_shows_the_year_and_its_line_without_bars():
    got = run("out = {}; for (const t of ['293940', '330590', '900020', '900030', '900010']) out[t] = VIEW(t);")
    a = got["293940"]
    assert a["ui"] == "perYear" and a["line"] == LINE_1B2 and a["lines"] == 1 and a["val"] == "6.4%"
    assert a["barsHidden"] and not a["trend"] and not a["payout"]
    assert got["330590"]["ui"] == "perHidden" and got["330590"]["line"] == LINE_1A
    assert got["900020"]["ui"] == "perShort" and got["900020"]["line"] == LINE_1C and got["900020"]["val"] == "—"
    assert got["900030"]["line"] is None and got["900030"]["barsHidden"] and got["900030"]["val"] == "—"
    assert got["900010"]["line"] is None and not got["900010"]["barsHidden"]
