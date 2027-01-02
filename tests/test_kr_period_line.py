# -*- coding: utf-8 -*-
"""줄 5: PER · EPS, ROE, PBR 이 각각 어느 기간의 숫자인지 (Jack, 2026-12-30, 답 5a) — run in Node.

Jack: "Line 5 must be true for each stock. If a company's latest quarter differs, show its own quarter." · "If a line isn't true for a
case, don't show it there: send back the fact." 한국 회사만, src/repair.js krPeriods 가 그 회사에 맞다고 할 때만 (12월 결산을
data.json divCheck.per.ends 로 확인 · EPS 는 최근 4개 분기 · PBR 은 그 분기 말 자본 · ROE 는 사업보고서 · 원화 재무제표).

- 2.0: 후보 고르기 근거의 PBR · ROE 옆에 짧은 꼴 (그 종목의 기간), 가치 자세히의 업종 지도 두 축 끝에 짧은 꼴 (점이 모두 같은 기간일 때만)
- 예전 앱: 기업분석 투자지표 칸 밑에 줄 5 (부제의 ' · 최근 4개분기 합산(…)' 대신), 기업 비교의 그 회사 칸, 조건 검색 표 밑 (보이는 회사가
  모두 같은 기간일 때), 시장 지도 04 의 두 축 끝, 종목 고르기에서 펼친 종목 (stockPeriodOf)
- 미국 종목 · 12월 결산이 아닌 회사 · 다른 분기의 회사가 섞인 표와 지도 · 숫자가 빈 칸 · 다른 발행의 두 파일에는 없어요
- DART 에 더 새 분기 보고서가 있는데 쓰지 못한 회사 (corp.json bqLag, #311 · #308 리뷰 S1) 에도 없고, 그런 회사가 있는 표와 지도에도 없어요

시험 데이터는 tests/fixtures/v2 에 2026-12-29 발행본의 모양 (epsIn · bpsIn 의 p "ttm", divCheck.per) 을 넣은 것이에요.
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
MODS = {"OLD": "src/corp.jsx", "D": "src/data.js", "FX": "src/fixnote.jsx", "RP": "src/repair.js", "E": "src/v2/engine.js",
        "K": "src/v2/company.js", "CT": "src/v2/cotabs.jsx", "PK": "src/v2/pick.jsx", "CP": "src/copy/v2.js", "DT": "src/detail.jsx"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
LINE5 = "PER과 EPS는 최근 4개 분기 이익, ROE는 {fy}년 사업보고서, PBR은 {y}년 {q}분기 말 순자산으로 계산했어요."   # Jack, 2026-12-30 (답 5a)
YEAR, QUARTER = "{fy}년", "{y}년 {q}분기 말"                                                                       # 줄 5 짧은 꼴
L5 = lambda fy, y, q: LINE5.replace("{fy}", str(fy)).replace("{y}", str(y)).replace("{q}", str(q))
OLD_SUFFIX = "최근 4개분기 합산"
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-line5-")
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


# WORLD: the fixture with the 2026-12-29 shape. Every Korean company with a 사업보고서 year and a quarter reads its EPS and PBR from the
# latest four quarters (epsIn · bpsIn p "ttm") and has a December 사업보고서 in divCheck.per.ends. opts.bq: one quarter for every company
# with a 사업보고서 year (so a map or a table can be all one period), opts.ends: extra ends { code: ["2025.06"] }, opts.edit: { code: fields } on both files.
PRE = r"""
import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';
import fs from 'fs';
const { OLD, D, FX, RP, E, K, CT, PK, CP, DT } = B; const C2 = CP.C;
const WARN = []; console.warn = (...a) => WARN.push(a.join(' ')); console.info = () => {};
const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&amp;/g, '&');
const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\n'));
const lines = (html) => [...html.matchAll(/data-period-line="5"[^>]*>([^<]*)</g)].map((m) => ent(m[1]));
const span = (html, id) => { const m = new RegExp('data-ui-v2="' + id + '"[^>]*>(.*?)</span>').exec(html); return m ? text(m[1]).replace(/\n/g, '') : null; };
const RAW_D = fs.readFileSync(__FIXD__, 'utf8'), RAW_C = fs.readFileSync(__FIXC__, 'utf8');
function world(opts = {}) {
  const DATA = JSON.parse(RAW_D), CORP = JSON.parse(RAW_C);
  const ends = {};
  for (const c of CORP.companies) {
    if (opts.bq !== undefined && Number.isInteger(c.fy)) c.bq = opts.bq;
    if (Number.isInteger(c.fy) && c.bq) {
      c.epsIn = { ni: 1, b: 'o', p: 'ttm', sh: 1 }; c.bpsIn = { eq: 1, b: 'o', sh: 1, p: 'ttm' };
      (ends[c.fy + '.12'] = ends[c.fy + '.12'] || []).push(c.t);
    }
  }
  for (const [t, es] of Object.entries(opts.ends || {})) for (const e of es) (ends[e] = ends[e] || []).push(t);
  for (const [t, f] of Object.entries(opts.edit || {})) {
    const c = CORP.companies.find((x) => x.t === t), s = DATA.stocks.find((x) => x.t === t);
    for (const o of [c, s]) if (o) for (const [k, v] of Object.entries(f)) { if (v === undefined) delete o[k]; else o[k] = v; }
  }
  DATA.divCheck = { v: 1, per: { v: 1, on: true, ready: true, since: '2025-08-31', ends } };
  if (opts.noRecord) delete DATA.divCheck.per;
  if (opts.notReady) DATA.divCheck.per.ready = false;
  if (opts.corpAt) CORP.publishedAt = opts.corpAt;
  E.setDataShape(DATA);
  const LOAD = { status: 'ok', data: DATA, corp: CORP, fresh: { md: null, days: 0, stale: false }, byT: new Map(DATA.stocks.map((s) => [s.t, s])),
    coByT: new Map(CORP.companies.map((x) => [x.t, x])), preview: false };
  return { DATA, CORP, LOAD, ENDS: RP.krPerEnds(DATA).map };
}
const STORE = { data: { decks: [], notes: {}, assume: {} }, writable: false };
const receipt = (W, t) => renderToStaticMarkup(h(PK.Receipts, { s: W.LOAD.byT.get(t), co: W.LOAD.coByT.get(t) || null, c: { total: null, scores: {} },
  st: { points: {} }, load: W.LOAD }));
const more = (W, t) => renderToStaticMarkup(h(CT.ValueMore, { load: W.LOAD, s: W.LOAD.byT.get(t), store: STORE, setStoreData() {}, pad: 0, onBack() {}, backLabel: '' }));
const mapPts = (W, t) => { const s = W.LOAD.byT.get(t); const m = K.roePbrMap(s, K.groupOf(W.DATA.stocks, s)); return m ? m.pts.map((p) => p.t) : []; };
const company = (W, t, perEnds) => renderToStaticMarkup(h(OLD.CompanyView, { data: W.CORP, t, heldInfo: null, onBack() {}, onOpen() {}, onCompare() {},
  setExplain() {}, perEnds }));
const subtitle = (html) => { const m = /밸류에이션 멀티플 · 업종 사분위 대비[^<]*/.exec(ent(html)); return m ? m[0] : null; };
let out;
"""


def run(body):
    code = (PRE.replace("__FIXD__", json.dumps(os.path.join(FIX, "data.json"))).replace("__FIXC__", json.dumps(os.path.join(FIX, "corp.json")))
            + body + "\nconsole.log(JSON.stringify(out));")
    tmp = bundle_dir()
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=tmp)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=tmp, capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def _own_quarter_code():
    corp = json.load(open(os.path.join(FIX, "corp.json"), encoding="utf-8"))
    data = json.load(open(os.path.join(FIX, "data.json"), encoding="utf-8"))
    by = {s["t"]: s for s in data["stocks"]}
    for c in corp["companies"]:
        s = by.get(c["t"])
        if c.get("fy") == 2025 and c.get("bq") == "2026.1Q" and s and s.get("cls") == "kr" and all(
                isinstance(c.get(k), (int, float)) for k in ("per", "pbr", "roe")) and all(c.get(k) == s.get(k) for k in ("per", "pbr", "roe")):
            return c["t"]
    raise AssertionError("the fixture has no 2026.1Q company with PER, PBR and ROE")


OWN = _own_quarter_code()     # a company whose latest quarterly report is 2026.1Q while 005930's is 2026.2Q


# ── 1. 글자 ─────────────────────────────────────────────────────────────────────────────────────
def test_the_words_are_jacks_in_both_apps_and_in_the_approved_table():
    got = run("out = { y: C2.co.period.year, q: C2.co.period.quarter, line: FX.FIX_PERIOD_LINE, oy: FX.FIX_PERIOD_YEAR, oq: FX.FIX_PERIOD_QUARTER,"
              " filled: FX.periodLineText({ fy: 2025, y: 2026, q: 3 }), fy: FX.periodYearText({ fy: 2025, y: 2026, q: 3 }),"
              " fq: FX.periodQuarterText({ fy: 2025, y: 2026, q: 3 }), none: [FX.periodLineText(null), FX.periodLineText({ why: 'eps' }),"
              " FX.periodLineText({ fy: 2025, y: null, q: 3 }), FX.periodYearText({ why: 'us' })] };")
    assert got["y"] == YEAR and got["q"] == QUARTER and got["oy"] == YEAR and got["oq"] == QUARTER and got["line"] == LINE5
    # Jack's own example, filled
    assert got["filled"] == "PER과 EPS는 최근 4개 분기 이익, ROE는 2025년 사업보고서, PBR은 2026년 3분기 말 순자산으로 계산했어요."
    assert got["fy"] == "2025년" and got["fq"] == "2026년 3분기 말"
    assert got["none"] == [None, None, None, None]                       # 모르는 기간 · 빈 자리가 있는 줄은 없어요
    doc = open(os.path.join(ROOT, "docs", "tasks", "v18.3-approved-in-chat.md"), encoding="utf-8").read()
    assert "| `co.period.year` | {fy}년 | Jack, 2026-12-30" in doc and "| `co.period.quarter` | {y}년 {q}분기 말 | Jack, 2026-12-30" in doc
    assert "| " + LINE5 + " | Jack, 2026-12-30" in doc


# ── 2. 규칙 (repair.js) ─────────────────────────────────────────────────────────────────────────
def test_kr_per_ends_reads_the_record_or_nothing():
    got = run("""
      const d = (per) => ({ divCheck: { v: 1, per } });
      const r = (x) => { const o = RP.krPerEnds(x); return { why: o.why, map: o.map ? Object.fromEntries(o.map) : null }; };
      out = { ok: r(d({ ready: true, ends: { '2025.12': ['005930', '000660'], '2025.06': ['001080'], '2024.12': ['005930'] } })),
        none: r({}), noDiv: r({ divCheck: { v: 1 } }), notReady: r(d({ ready: false, ends: { '2025.12': ['005930'] } })),
        badEnd: r(d({ ready: true, ends: { '2025.12': ['005930'], '2025-12': ['000660'] } })), badCodes: r(d({ ready: true, ends: { '2025.12': '005930' } })),
        badArr: r(d({ ready: true, ends: [] })), str: r(d('x')), nul: r(null) };""")
    assert got["ok"] == {"why": None, "map": {"005930": ["2025.12", "2024.12"], "000660": ["2025.12"], "001080": ["2025.06"]}}
    for k in ("none", "noDiv", "nul"):
        assert got[k] == {"why": "none", "map": None}, k
    assert got["notReady"] == {"why": "notReady", "map": None} and got["str"] == {"why": "notReady", "map": None}
    for k in ("badEnd", "badCodes", "badArr"):                            # 한 칸이라도 못 읽으면 기록 전체를 쓰지 않아요
        assert got[k] == {"why": "shape", "map": None}, k


def test_kr_periods_says_the_first_reason_it_is_not_true():
    got = run("""
      const ends = new Map([['A', ['2025.12', '2024.12']], ['J', ['2025.06']], ['M', ['2025.12', '2025.03']], ['P', ['2024.12']]]);
      const base = { t: 'A', fy: 2025, bq: '2026.3Q', epsIn: { p: 'ttm' }, bpsIn: { p: 'ttm' } };
      const c = (f) => ({ ...base, ...f });
      const cases = { ok: c({}), q2: c({ bq: '2026.2Q' }), q4: c({ bq: '2025.4Q' }), roeFy: c({ roeIn: { p: 'fy' } }), noCo: null,
        cur: c({ stmtCur: 'USD' }), nioNa: c({ nioMin: { ok: false }, nioChk: [] }), noFy: c({ fy: null }), noQ: c({ bq: null }), qOdd: c({ bq: '2025.3Q' }), qOld: c({ bq: '2027.1Q' }),
        epsFy: c({ epsIn: { p: 'fy' } }), epsNone: c({ epsIn: undefined }), epsQ: c({ epsIn: { p: '2026.3Q' } }), bpsFy: c({ bpsIn: { p: 'fy' } }),
        bpsNone: c({ bpsIn: undefined }), roeTtm: c({ roeIn: { p: 'ttm' } }), june: c({ t: 'J' }), march: c({ t: 'M' }), fy2024: c({ t: 'P' }),
        unknown: c({ t: 'Z' }) };
      out = Object.fromEntries(Object.entries(cases).map(([k, co]) => [k, RP.krPeriods(co, ends)]));
      out.noRecord = RP.krPeriods(base, null);
      out.unit = RP.krPeriods(c({ unitChk: ['pbr'] }), ends);
      out.shown = [RP.krPeriodsShown(base, ends, { per: 8.7, pbr: 2.27, roe: 10.4 }), RP.krPeriodsShown(base, ends, { per: null, pbr: 2.27, roe: 10.4 }),
        RP.krPeriodsShown(base, ends, { per: 8.7, pbr: 2.27, roe: NaN }), RP.krPeriodsShown(base, ends, null)];
      out.same = [RP.samePeriods([{ fy: 2025, y: 2026, q: 3 }, { fy: 2025, y: 2026, q: 3 }]), RP.samePeriods([{ fy: 2025, y: 2026, q: 3 }, { fy: 2025, y: 2026, q: 2 }]),
        RP.samePeriods([{ fy: 2025, y: 2026, q: 3 }, { why: 'eps' }]), RP.samePeriods([])];""")
    assert got["ok"] == {"fy": 2025, "y": 2026, "q": 3} and got["q2"] == {"fy": 2025, "y": 2026, "q": 2}
    assert got["q4"] == {"fy": 2025, "y": 2025, "q": 4} and got["roeFy"] == {"fy": 2025, "y": 2026, "q": 3}
    want = {"noCo": "noCo", "cur": "cur", "nioNa": "nioNa", "noFy": "noFy", "noQ": "noQ", "qOdd": "qOdd", "qOld": "qOdd", "epsFy": "eps",
            "epsNone": "eps", "epsQ": "eps", "bpsFy": "bps", "bpsNone": "bps", "roeTtm": "roe", "june": "notDec", "march": "notDec",
            "fy2024": "fyEnd", "unknown": "fyEnd", "noRecord": "noRecord", "unit": "unit"}
    for k, why in want.items():
        assert got[k] == {"why": why}, (k, got[k])
    assert got["shown"] == [{"fy": 2025, "y": 2026, "q": 3}, {"why": "shown"}, {"why": "shown"}, {"why": "shown"}]
    assert got["same"] == [{"fy": 2025, "y": 2026, "q": 3}, None, None, None]


# ── 3. 2.0 후보 고르기의 근거 ───────────────────────────────────────────────────────────────────
def test_2_0_receipt_puts_each_stocks_own_periods_beside_pbr_and_roe():
    got = run(f"""
      const W = world({{ ends: {{ '000660': ['2025.06'] }} }});
      const r = (W, t) => {{ const html = receipt(W, t); return {{ pbr: span(html, 'receipt-pbr-period'), roe: span(html, 'receipt-roe-period') }}; }};
      out = {{ sam: r(W, '005930'), own: r(W, '{OWN}'), june: r(W, '000660'), us: r(W, 'AAPL'),
        other: r(world({{ corpAt: '2026-11-02T02:26:39+09:00' }}), '005930'), none: r(world({{ noRecord: true }}), '005930'),
        notReady: r(world({{ notReady: true }}), '005930'), epsFy: r(world({{ edit: {{ '005930': {{ epsIn: {{ p: 'fy' }} }} }} }}), '005930') }};""")
    assert got["sam"] == {"pbr": " · 2026년 2분기 말", "roe": " · 2025년"}
    assert got["own"] == {"pbr": " · 2026년 1분기 말", "roe": " · 2025년"}            # 그 회사의 분기
    for k in ("june", "us", "other", "none", "notReady", "epsFy"):                    # 맞지 않거나 모르면 없어요
        assert got[k] == {"pbr": None, "roe": None}, (k, got[k])


def test_2_0_receipt_short_forms_are_12px_or_more():
    got = run("const W = world(); const html = receipt(W, '005930');"
              " out = [...html.matchAll(/data-ui-v2=\"receipt-(?:pbr|roe)-period\" style=\"([^\"]*)\"/g)].map((m) => m[1]);")
    assert len(got) == 2
    for st in got:
        m = re.search(r"font-size:\s*([\d.]+)px", st)
        assert m and float(m.group(1)) >= 12, st


# ── 4. 2.0 가치 자세히: 업종 지도의 두 축 ───────────────────────────────────────────────────────
def test_2_0_map_axes_say_the_periods_only_when_every_point_has_them():
    got = run("""
      const ax = (W, t) => { const html = more(W, t); return { x: span(html, 'co-map-x-period'), y: span(html, 'co-map-y-period'), map: html.includes(C2.co.map.x) }; };
      const W2 = world({ bq: '2026.2Q' }), W1 = world({ bq: '2026.1Q' });
      const pts = mapPts(W2, '005930');
      const one = pts.find((t) => t !== '005930');
      out = { n: pts.length, all2: ax(W2, '005930'), all1: ax(W1, '005930'),
        mixed: ax(world({ bq: '2026.2Q', edit: { [one]: { bq: '2026.1Q' } } }), '005930'),
        june: ax(world({ bq: '2026.2Q', ends: { [one]: ['2025.06'] } }), '005930'),
        eps: ax(world({ bq: '2026.2Q', edit: { [one]: { epsIn: { p: 'fy' } } } }), '005930'),
        none: ax(world({ bq: '2026.2Q', noRecord: true }), '005930'), other: ax(world({ bq: '2026.2Q', corpAt: '2026-11-02T02:26:39+09:00' }), '005930'),
        basisQ: text(more(W2, '005930')).includes('PER은 2026년 2분기까지 최근 4개 분기 이익') };""")
    assert got["n"] >= 5 and got["all2"]["map"]
    assert got["all2"] == {"x": " · 2025년", "y": " · 2026년 2분기 말", "map": True}
    assert got["all1"] == {"x": " · 2025년", "y": " · 2026년 1분기 말", "map": True}
    for k in ("mixed", "june", "eps", "none", "other"):                               # 한 점이라도 다르거나 모르면 축에 기간이 없어요
        assert got[k] == {"x": None, "y": None, "map": True}, (k, got[k])
    assert got["basisQ"]                                                              # PER · EPS 밑의 기존 줄 (co.value.basisQ) 은 그대로


def test_2_0_us_map_has_no_periods():
    got = run("const W = world(); const html = more(W, 'AAPL'); out = { x: span(html, 'co-map-x-period'), y: span(html, 'co-map-y-period') };")
    assert got == {"x": None, "y": None}


# ── 5. 예전 앱 기업분석 투자지표 ────────────────────────────────────────────────────────────────
def test_old_company_page_shows_line_5_under_the_tiles_and_the_old_suffix_is_gone():
    got = run(f"""
      const W = world({{ ends: {{ '000660': ['2025.06'] }} }});
      const v = (W, t, ends = W.ENDS) => {{ const html = company(W, t, ends); return {{ lines: lines(html), sub: subtitle(html), old: ent(html).includes('{OLD_SUFFIX}') }}; }};
      out = {{ sam: v(W, '005930'), own: v(W, '{OWN}'), june: v(W, '000660'), noEnds: v(W, '005930', null),
        loss: v(world({{ edit: {{ '005930': {{ per: null }} }} }}), '005930'), roeNone: v(world({{ edit: {{ '005930': {{ roe: null }} }} }}), '005930'),
        epsFy: v(world({{ edit: {{ '005930': {{ epsIn: {{ p: 'fy' }} }} }} }}), '005930'), bpsFy: v(world({{ edit: {{ '005930': {{ bpsIn: {{ p: 'fy' }} }} }} }}), '005930'),
        cur: v(world({{ edit: {{ '005930': {{ stmtCur: 'USD' }} }} }}), '005930') }};""")
    base = "밸류에이션 멀티플 · 업종 사분위 대비"
    assert got["sam"] == {"lines": [L5(2025, 2026, 2)], "sub": base, "old": False}
    assert got["own"] == {"lines": [L5(2025, 2026, 1)], "sub": base, "old": False}     # 그 회사의 분기
    for k in ("june", "noEnds", "loss", "roeNone", "bpsFy"):
        assert got[k]["lines"] == [] and not got[k]["old"], (k, got[k])
    assert got["epsFy"]["lines"] == [] and got["epsFy"]["sub"] == base + " · 직전 사업보고서"   # 그 이름표는 그대로
    assert got["cur"]["lines"] == []


# ── 6. 예전 앱 기업 비교 · 조건 검색 · 시장 지도 04 ──────────────────────────────────────────────
def test_old_compare_gives_each_company_its_own_line():
    got = run(f"""
      const W = world({{ ends: {{ '000660': ['2025.06'] }} }});
      const html = renderToStaticMarkup(h(OLD.CompareView, {{ data: W.CORP, baseT: '005930', onOpen() {{}}, onBack() {{}}, setExplain() {{}}, perEnds: W.ENDS }}));
      const none = renderToStaticMarkup(h(OLD.CompareView, {{ data: W.CORP, baseT: '005930', onOpen() {{}}, onBack() {{}}, setExplain() {{}} }}));
      out = {{ lines: lines(html), row: (html.match(/data-period="5"/g) || []).length, none: lines(none).length, noneRow: none.includes('data-period="5"') }};""")
    # 기본 비교 대상이 있으면 그 회사들의 줄도 그 회사의 기간으로만 (모바일 카드 + 넓은 화면 표에 한 번씩)
    assert got["lines"].count(L5(2025, 2026, 2)) >= 2 and got["row"] == 1
    assert all(l in (L5(2025, 2026, 2), L5(2025, 2026, 1)) for l in got["lines"])
    assert got["none"] == 0 and not got["noneRow"]


def test_old_compare_cells_follow_each_company():
    got = run(f"""
      const W = world({{ ends: {{ '000660': ['2025.06'] }} }});
      // 넓은 화면 표의 줄 5 칸: 첫 칸이 기준 회사, 그다음 비교 회사들 (data-period="5" 의 td 들, 이름 칸 · 업종 중간 칸 빼고)
      const cells = (t) => {{ const html = renderToStaticMarkup(h(OLD.CompareView, {{ data: W.CORP, baseT: t, onOpen() {{}}, onBack() {{}}, setExplain() {{}}, perEnds: W.ENDS }}));
        const m = /<tr data-period="5">(.*?)<\\/tr>/.exec(html); if (!m) return null;
        const tds = [...m[1].matchAll(/<td[^>]*>(.*?)<\\/td>|<td[^>]*\\/>/g)].map((x) => x[1] || '');
        return tds.slice(1, -1).map((x) => lines(x)[0] || null); }};
      out = {{ sam: cells('005930'), own: cells('{OWN}'), june: cells('000660') }};""")
    assert got["sam"] and got["sam"][0] == L5(2025, 2026, 2)
    assert got["own"] and got["own"][0] == L5(2025, 2026, 1)                       # 그 회사의 분기
    # 6월 결산 회사가 기준이면 그 칸에는 줄이 없어요 (표의 다른 칸이 맞으면 그 칸만)
    assert got["june"] is None or got["june"][0] is None, got["june"]
    for row in (got["sam"], got["own"], got["june"] or []):
        assert all(x in (None, L5(2025, 2026, 2), L5(2025, 2026, 1)) for x in row), row


def test_old_screener_shows_line_5_once_only_when_every_row_shares_the_periods():
    got = run("""
      const scr = (W) => { const html = renderToStaticMarkup(h(OLD.ScreenerView, { data: W.CORP, onOpen() {}, setExplain() {}, perEnds: W.ENDS })); return lines(html); };
      const W2 = world({ bq: '2026.2Q' });
      out = { all: scr(W2), mixed: scr(world()), none: lines(renderToStaticMarkup(h(OLD.ScreenerView, { data: W2.CORP, onOpen() {}, setExplain() {} }))) };""")
    # 기본 열에 PER · PBR · ROE 가 다 있고 보이는 회사가 모두 같은 기간이면 한 번 (빈 칸 '–' 이 있어도: 열의 기간은 같아요),
    # 섞이거나 모르면 없어요
    assert got["all"] == [L5(2025, 2026, 2)]
    assert got["mixed"] == [] and got["none"] == []


def test_old_market_map_04_axes_say_the_periods_only_when_every_point_has_them():
    got = run("""
      const mk = (W, ends = W.ENDS) => { const html = ent(renderToStaticMarkup(h(OLD.MarketView, { data: W.CORP, heldMap: {}, onOpen() {}, setExplain() {}, perEnds: ends })));
        return { x: /ROE \\(%\\) — 오른쪽일수록 자본을 잘 굴리는 회사( · [^<]*)?</.exec(html), y: /PBR \\(배\\) — 위일수록 장부가치 대비 비싼 회사( · [^<]*)?</.exec(html) }; };
      const pick = (r) => ({ x: r.x ? r.x[1] || '' : null, y: r.y ? r.y[1] || '' : null });
      const W2 = world({ bq: '2026.2Q' });
      out = { all: pick(mk(W2)), mixed: pick(mk(world())), none: pick(mk(W2, null)) };""")
    assert got["all"] == {"x": " · 2025년", "y": " · 2026년 2분기 말"}
    assert got["mixed"] == {"x": "", "y": ""} and got["none"] == {"x": "", "y": ""}


# ── 7. 예전 앱 종목 고르기의 펼친 종목 ─────────────────────────────────────────────────────────
def test_old_stock_row_period_only_for_corp_jsons_own_figures():
    got = run(f"""
      const W = world({{ ends: {{ '000660': ['2025.06'] }} }});
      const row = (t, f = {{}}) => {{ const s = W.DATA.stocks.find((x) => x.t === t); return {{ ...s, x: {{ roe: s.roe }}, ...f }}; }};
      const co = (t) => W.CORP.companies.find((x) => x.t === t);
      const P = (s, c) => DT.stockPeriodOf(s, c, W.ENDS);
      out = {{ sam: P(row('005930'), co('005930')), own: P(row('{OWN}'), co('{OWN}')), june: P(row('000660'), co('000660')),
        edited: P(row('005930', {{ per: 9.9 }}), co('005930')), custom: P(row('005930', {{ custom: true }}), co('005930')),
        wrong: P(row('005930'), co('000660')), us: P(row('AAPL'), co('AAPL') || null), noEnds: DT.stockPeriodOf(row('005930'), co('005930'), null),
        text: FX.periodLineText(P(row('005930'), co('005930'))) }};""")
    assert got["sam"] == {"fy": 2025, "y": 2026, "q": 2} and got["own"] == {"fy": 2025, "y": 2026, "q": 1}
    for k in ("june", "edited", "custom", "wrong", "us", "noEnds"):
        assert got[k] is None, (k, got[k])
    assert got["text"] == L5(2025, 2026, 2)


def test_the_line_is_not_on_english_screens():
    got = run("const W = world(); out = renderToStaticMarkup(h(FX.PeriodLine, { p: { fy: 2025, y: 2026, q: 2 }, lang: 'en' }));"
              " out = [out, renderToStaticMarkup(h(FX.PeriodLine, { p: { fy: 2025, y: 2026, q: 2 } }))];")
    assert got[0] == "" and L5(2025, 2026, 2) in got[1]
    assert re.search(r"font-size:\s*12px", got[1])


def test_unusable_record_warns_once_per_screen_with_the_reason():
    got = run("""
      const pub = (d) => ({ publishedAt: d.publishedAt, perEnds: RP.krPerEnds(d) });
      const W = world({ noRecord: true });
      const a = D.periodEndsFor(W.CORP.publishedAt, pub(W.DATA), '기업분석'), b = D.periodEndsFor(W.CORP.publishedAt, pub(W.DATA), '기업분석');
      const W2 = world();
      const c = D.periodEndsFor('2026-11-02T02:26:39+09:00', pub(W2.DATA), '기업분석');
      const ok = D.periodEndsFor(W2.CORP.publishedAt, pub(W2.DATA), '기업분석');
      out = { a, b, c, ok: ok ? ok.size : null, warn: WARN.filter((w) => w.includes('줄 5')) };""")
    assert got["a"] is None and got["b"] is None and got["c"] is None and got["ok"] > 0
    assert len(got["warn"]) == 2, got["warn"]                              # 까닭마다 한 번 (기록 없음 · 다른 발행)


# ── 8. 더 새 분기 보고서가 DART 에 있는데 쓰지 못한 회사 (corp.json bqLag, #311) ───────────────────────────
# #308 리뷰 S1 (2026-12-30, DART 로 확인): 그런 회사에는 '최근 4개 분기' 와 적힌 분기가 가장 최근이 아니라 줄 5 가 맞지 않아요 (틀린 숫자 10).
# #311 부터 corp.json bqLag (DART 에 있는 더 새 분기, 예: "2026.3Q") 가 그 회사를 표시해요. bqLag 가 있는 회사는 줄 5 도 짧은 꼴도 어디에도
# 없고, 표 · 지도에서는 '기간이 같지 않은 회사' 예요. 새 글은 없어요 (답 5b: 맞지 않는 곳에서는 이름표를 내려요).
LAG = r"""
const lag = (W, t, v = '2026.3Q') => { const c = W.CORP.companies.find((x) => x.t === t); c.bqLag = v; c.bqLagWhy = 'fs'; return W; };
"""


def test_bq_lag_company_has_no_periods_and_breaks_a_shared_ending():
    got = run(LAG + """
      const ends = new Map([['A', ['2025.12']]]);
      const base = { t: 'A', fy: 2025, bq: '2026.2Q', epsIn: { p: 'ttm' }, bpsIn: { p: 'ttm' } };
      const c = (f) => ({ ...base, ...f });
      out = { lag: RP.krPeriods(c({ bqLag: '2026.3Q' }), ends), lagQ3: RP.krPeriods(c({ bq: '2026.3Q', bqLag: '2026.4Q' }), ends),
        odd: RP.krPeriods(c({ bqLag: 'x' }), ends), why: RP.krPeriods(c({ bqLag: '2026.3Q', bqLagWhy: 'prev' }), ends),
        none: RP.krPeriods(c({}), ends), nul: RP.krPeriods(c({ bqLag: null }), ends), empty: RP.krPeriods(c({ bqLag: '' }), ends),
        whyOnly: RP.krPeriods(c({ bqLagWhy: 'fs' }), ends),
        shown: RP.krPeriodsShown(c({ bqLag: '2026.3Q' }), ends, { per: 8.7, pbr: 2.27, roe: 10.4 }),
        same: RP.samePeriods([RP.krPeriods(c({}), ends), RP.krPeriods(c({ bqLag: '2026.3Q' }), ends), RP.krPeriods(c({}), ends)]),
        sameOk: RP.samePeriods([RP.krPeriods(c({}), ends), RP.krPeriods(c({}), ends)]) };""")
    for k in ("lag", "lagQ3", "odd", "why", "shown"):
        assert got[k] == {"why": "bqLag"}, (k, got[k])
    for k in ("none", "nul", "empty", "whyOnly"):                                    # bqLag 가 없으면 그대로
        assert got[k] == {"fy": 2025, "y": 2026, "q": 2}, (k, got[k])
    assert got["same"] is None and got["sameOk"] == {"fy": 2025, "y": 2026, "q": 2}


def test_bq_lag_2_0_receipt_has_no_short_forms_and_others_keep_theirs():
    got = run(LAG + f"""
      const r = (W, t) => {{ const html = receipt(W, t); return {{ pbr: span(html, 'receipt-pbr-period'), roe: span(html, 'receipt-roe-period'),
        pbrRow: html.includes('>PBR<'), roeRow: html.includes('>ROE<') }}; }};
      const W = lag(world(), '{OWN}', '2026.2Q'), W2 = lag(world(), '005930');
      out = {{ own: r(W, '{OWN}'), sam: r(W, '005930'), sam2: r(W2, '005930'), own2: r(W2, '{OWN}') }};""")
    assert got["own"] == {"pbr": None, "roe": None, "pbrRow": True, "roeRow": True}    # 숫자는 그대로, 기간만 없어요
    assert got["sam2"] == {"pbr": None, "roe": None, "pbrRow": True, "roeRow": True}
    assert got["sam"] == {"pbr": " · 2026년 2분기 말", "roe": " · 2025년", "pbrRow": True, "roeRow": True}   # bqLag 가 없는 회사는 그대로
    assert got["own2"] == {"pbr": " · 2026년 1분기 말", "roe": " · 2025년", "pbrRow": True, "roeRow": True}


def test_bq_lag_2_0_map_axes_have_no_periods_if_any_point_or_the_company_has_it():
    got = run(LAG + """
      const ax = (W, t) => { const html = more(W, t); return { x: span(html, 'co-map-x-period'), y: span(html, 'co-map-y-period'), map: html.includes(C2.co.map.x) }; };
      const pts = mapPts(world({ bq: '2026.2Q' }), '005930');
      const one = pts.find((t) => t !== '005930');
      const far = world().CORP.companies.find((c) => !pts.includes(c.t) && Number.isInteger(c.fy)).t;    // 이 지도에 없는 한국 회사
      out = { n: pts.length, self: pts.includes('005930'), all: ax(world({ bq: '2026.2Q' }), '005930'),
        point: ax(lag(world({ bq: '2026.2Q' }), one), '005930'), own: ax(lag(world({ bq: '2026.2Q' }), '005930'), '005930'),
        outside: ax(lag(world({ bq: '2026.2Q' }), far), '005930') };""")
    assert got["n"] >= 5 and got["self"]
    assert got["all"] == {"x": " · 2025년", "y": " · 2026년 2분기 말", "map": True}
    for k in ("point", "own"):                                                       # 지도는 그대로, 축의 기간만 없어요
        assert got[k] == {"x": None, "y": None, "map": True}, (k, got[k])
    assert got["outside"] == got["all"]                                              # 지도에 없는 회사의 표시는 상관없어요


def test_bq_lag_old_company_page_has_no_line_5_and_no_old_suffix():
    got = run(LAG + f"""
      const v = (W, t) => {{ const html = company(W, t, W.ENDS); return {{ lines: lines(html), sub: subtitle(html), old: ent(html).includes('{OLD_SUFFIX}') }}; }};
      const W = lag(world(), '{OWN}', '2026.2Q');
      out = {{ own: v(W, '{OWN}'), sam: v(W, '005930'), sam2: v(lag(world(), '005930'), '005930') }};""")
    base = "밸류에이션 멀티플 · 업종 사분위 대비"
    assert got["own"] == {"lines": [], "sub": base, "old": False}                    # 새 글 없이 이름표만 내려요 (답 5b)
    assert got["sam2"] == {"lines": [], "sub": base, "old": False}
    assert got["sam"] == {"lines": [L5(2025, 2026, 2)], "sub": base, "old": False}   # bqLag 가 없는 회사는 그대로


def test_bq_lag_old_compare_drops_only_that_companys_line():
    got = run(LAG + f"""
      const view = (W, t) => renderToStaticMarkup(h(OLD.CompareView, {{ data: W.CORP, baseT: t, onOpen() {{}}, onBack() {{}}, setExplain() {{}}, perEnds: W.ENDS }}));
      const cells = (html) => {{ const m = /<tr data-period="5">(.*?)<\\/tr>/.exec(html); if (!m) return null;
        const tds = [...m[1].matchAll(/<td[^>]*>(.*?)<\\/td>|<td[^>]*\\/>/g)].map((x) => x[1] || '');
        return tds.slice(1, -1).map((x) => lines(x)[0] || null); }};
      const s = (W, t) => {{ const html = view(W, t); return {{ n: lines(html).length, cells: cells(html) }}; }};
      out = {{ sam0: s(world(), '005930'), sam1: s(lag(world(), '005930'), '005930'),
        own0: s(world(), '{OWN}'), own1: s(lag(world(), '{OWN}', '2026.2Q'), '{OWN}') }};""")
    for a, b in (("sam0", "sam1"), ("own0", "own1")):
        g0, g1 = got[a], got[b]
        assert g0["cells"] and g0["cells"][0] is not None, (a, g0)
        assert g0["n"] - g1["n"] == 2, (a, g0, g1)                                   # 그 회사의 카드 한 줄 + 넓은 표 한 칸만 빠져요
        if g1["cells"] is not None:                                                  # 다른 회사의 칸은 그대로
            assert g1["cells"][0] is None and g1["cells"][1:] == g0["cells"][1:], (b, g1, g0)
        else:
            assert all(x is None for x in g0["cells"][1:]), (a, g0)


def test_bq_lag_old_screener_and_market_04_lose_the_shared_ending():
    got = run(LAG + """
      const scr = (W) => lines(renderToStaticMarkup(h(OLD.ScreenerView, { data: W.CORP, onOpen() {}, setExplain() {}, perEnds: W.ENDS })));
      const mk = (W) => { const html = ent(renderToStaticMarkup(h(OLD.MarketView, { data: W.CORP, heldMap: {}, onOpen() {}, setExplain() {}, perEnds: W.ENDS })));
        const x = /ROE \\(%\\) — 오른쪽일수록 자본을 잘 굴리는 회사( · [^<]*)?</.exec(html), y = /PBR \\(배\\) — 위일수록 장부가치 대비 비싼 회사( · [^<]*)?</.exec(html);
        return { x: x ? x[1] || '' : null, y: y ? y[1] || '' : null }; };
      out = { scr0: scr(world({ bq: '2026.2Q' })), scr1: scr(lag(world({ bq: '2026.2Q' }), '005930')),
        mk0: mk(world({ bq: '2026.2Q' })), mk1: mk(lag(world({ bq: '2026.2Q' }), '005930')) };""")
    assert got["scr0"] == [L5(2025, 2026, 2)] and got["scr1"] == []                  # 보이는 회사 하나라도 bqLag 면 표 밑 줄이 없어요
    assert got["mk0"] == {"x": " · 2025년", "y": " · 2026년 2분기 말"}
    assert got["mk1"] == {"x": "", "y": ""}                                          # 그린 회사 하나라도 bqLag 면 축 끝 기간이 없어요


def test_bq_lag_old_stock_row_has_no_line():
    got = run(LAG + f"""
      const row = (W, t) => {{ const s = W.DATA.stocks.find((x) => x.t === t); return {{ ...s, x: {{ roe: s.roe }} }}; }};
      const co = (W, t) => W.CORP.companies.find((x) => x.t === t);
      const P = (W, t) => DT.stockPeriodOf(row(W, t), co(W, t), W.ENDS);
      const W = lag(world(), '{OWN}', '2026.2Q');
      out = {{ own: P(W, '{OWN}'), sam: P(W, '005930'), sam2: P(lag(world(), '005930'), '005930') }};""")
    assert got["own"] is None and got["sam2"] is None
    assert got["sam"] == {"fy": 2025, "y": 2026, "q": 2}                             # bqLag 가 없는 회사는 그대로


def test_bq_lag_is_counted_in_the_2_0_console_line():
    got = run(LAG + """
      const INFO = []; console.info = (...a) => INFO.push(a.join(' '));
      const W = lag(lag(world(), '005930'), '000660');
      const s = W.LOAD.byT.get('005930'); K.krPeriodOf(W.LOAD, s);
      out = INFO.filter((x) => x.includes('line 5:'));""")
    assert len(got) == 1 and "bqLag 2" in got[0], got                               # 말없이 빠지지 않아요: 까닭별 수에 bqLag 가 있어요


# ── 7. (2027-01-02) 기존 분기 이름표는 12월 결산인 회사에만 ──────────────────────────────────────────
# DART 는 12월 결산이 아닌 회사의 분기 보고서를 그 회사의 회계연도로 번호를 매겨요 (3월 결산의 "2026.2Q" 는 2026-09 까지의 반기,
# 6월 결산의 "2026.3Q" 는 2026-03 까지의 분기). 그래서 "{y}년 {q}분기까지" (co.value.basisQ · co.decomp.basisQ) 는 그 회사에 맞지 않아요:
# 그 회사에는 그 줄이 없어요 (틀린 줄 대신 · Jack 2026-12-30 답 5b "take it off where line 5 can't show"). 사업보고서 줄은 그대로.
def test_the_quarter_labels_are_left_off_a_company_whose_year_does_not_end_in_december():
    got = run("""
      // the 주가 분해 card needs a 3-year price change and the profit of 3 years ago (the fixture has none): the same for the three worlds
      const ED = { '005930': { epsIn: undefined, r36: 20, ni: [1000, 900, 800], shm: 100, eps: 1200 } };
      const Wd = world({ edit: ED }), Wm = world({ edit: ED, ends: { '005930': ['2025.03'] } }), Wn = world({ edit: ED, noRecord: true });
      const co = (W) => W.LOAD.coByT.get('005930');
      const tab = (W) => text(renderToStaticMarkup(h(CT.ValueTab, { load: W.LOAD, s: W.LOAD.byT.get('005930'), store: STORE, onMore() {} })));
      const earn = (W) => text(renderToStaticMarkup(h(CT.EarnTab, { load: W.LOAD, s: W.LOAD.byT.get('005930'), onMore() {} })));
      const V = C2.co.value, Dq = C2.co.decomp;
      const vq = RP.epsPeriod(co(Wd));
      const decQ = (W) => earn(W).includes(Dq.basisQ.split('{y}')[0]);
      const M = new Map([['005930', ['2025.03']]]), MX = new Map([['005930', ['2024.12', '2025.06']]]), DEC = new Map([['005930', ['2024.12', '2025.12']]]);
      const fyCo = { ...co(Wd), epsIn: { ni: 1, b: 'o', p: 'fy', sh: 1 }, bpsIn: { eq: 1, b: 'o', sh: 1, p: 'fy' } };
      const dq = K.decompose(co(Wd));
      out = { q: vq, dec: CT.valueBasis(co(Wd), Wd.ENDS), march: CT.valueBasis(co(Wd), M), mixed: CT.valueBasis(co(Wd), MX), decOnly: CT.valueBasis(co(Wd), DEC),
        noEnds: CT.valueBasis(co(Wd)), other: CT.valueBasis(co(Wd), new Map()), fyMarch: CT.valueBasis(fyCo, M), fyDec: CT.valueBasis(fyCo, DEC),
        nd: [RP.notDecEnd(co(Wd), M), RP.notDecEnd(co(Wd), MX), RP.notDecEnd(co(Wd), DEC), RP.notDecEnd(co(Wd), null), RP.notDecEnd(null, M),
             RP.notDecEnd(co(Wd), new Map([['005930', [null, 7]]])), RP.notDecEnd(co(Wd), {})],
        tabD: tab(Wd).includes(V.basisQ.split('{y}')[0]), tabM: tab(Wm).includes(V.basisQ.split('{y}')[0]), tabN: tab(Wn).includes(V.basisQ.split('{y}')[0]),
        moreD: text(more(Wd, '005930')).includes(V.basisQ.split('{y}')[0]), moreM: text(more(Wm, '005930')).includes(V.basisQ.split('{y}')[0]),
        earnD: decQ(Wd), earnM: decQ(Wm), earnN: decQ(Wn), head: !!dq.head };""")
    Q = "PER은 {y}년 {q}분기까지 최근 4개 분기 이익, PBR은 그 분기 자본 기준이에요.".replace("{y}", str(got["q"]["y"])).replace("{q}", str(got["q"]["q"]))
    assert got["dec"] == Q and got["decOnly"] == Q                                    # 12월 결산: 그대로
    assert got["march"] is None and got["mixed"] is None                              # 12월이 아닌 결산이 하나라도 있으면: 줄 없음
    assert got["noEnds"] == Q and got["other"] == Q                                   # 기록이 없거나 그 회사가 기록에 없으면: 예전 그대로
    assert got["fyMarch"] == got["fyDec"] == "PER · PBR은 2025년 사업보고서 기준이에요."   # 사업보고서 줄은 결산월과 상관없이 맞아요
    assert got["nd"] == [True, True, False, False, False, False, False], got["nd"]
    assert got["tabD"] and not got["tabM"] and got["tabN"], got                       # 가치 탭
    assert got["moreD"] and not got["moreM"], got                                     # 가치 자세히
    assert got["head"] and got["earnD"] and not got["earnM"] and got["earnN"], got    # 실적 탭 주가 분해


def test_the_quarter_labels_read_the_record_through_one_helper():
    src = open(os.path.join(ROOT, "src", "v2", "cotabs.jsx"), encoding="utf-8").read()
    assert src.count("valueBasis(co, perEndsFor(load))") == 4 and "valueBasis(co)" not in src
    assert "<Decomp co={co} s={s} ends={perEndsFor(load)} />" in src and src.count("<Decomp ") == 1
    assert "const q = pe && !pe.fy && !notDecEnd(co, ends) ? pe : null;" in src
