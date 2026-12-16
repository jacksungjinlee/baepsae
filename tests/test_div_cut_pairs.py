# -*- coding: utf-8 -*-
"""배당 삭감, the #241 follow-up (branch claude/v2-div-cut-zero) — run in Node through the app's own modules.

The cut check (rules.js evalDiv) compares this report with last year, and last year with the year before when last year is after
the purchase report too. A Korean stock whose history is not comparable as a whole (data.json divSt nc · nd) used to stay 준비 중
even when the years the check reads could be compared. Now (engine.divCutPairs) a pair of years is compared when:
- (b) both years are on today's share basis (dps3a[i] and dps3a[i + 1] present) as the report gave them (that year's dpsF exactly
  1, or the year paid 0): HMM 600 → 700, OCI 2,200 → 0 on the 12-11 data. A year recalculated for a split or bonus issue (dpsF not
  1: 탑런토탈솔루션's 100 → 50 after a 1:1 무상증자) is never compared, because the rule has no line saying a figure was recalculated
  (#249 review, SHOULD 2): that pair stays 준비 중 as before. Two paying years must also have been paid on about the same number
  of shares by the report's own totals (engine.divPaidShares: corp.json cash3 ÷ dps3 within 15%; #249, 2026-12-16 evening): a
  rights issue between them (the REIT shape) gives no verdict, with say-why 9's line on an "nc" stock. Inside that band, a drop
  that the rise in shares paid can explain (the total paid did not fall: a 주식배당 of up to 15%, then 100 → 95) gives no verdict
  either (#249 review S2), with say-why 9's line on an "nc" stock and the generic line otherwise;
- (a) the later year paid nothing (dps3 and dps3a both 0) after a year that paid more than 0 as reported (dps3[i + 1] > 0): a cut to
  0 is a cut on any share basis (삼성SDI 1,000 → 0). The earlier year is shown as the report gave it. Its report total (cash3) must
  be blank or above 0 (#249 review S1: 국전's 10원 a share with a total of 0 contradicts itself, so it is not compared).
Every pair the check needs must compare, on a report from the purchase year or later; otherwise 준비 중 exactly as before (with
"주식 수가 바뀌어 작년 배당과 비교할 수 없어요." where #241 put it). Never compared: a stock the pipeline doubts (dvLine 3 · 4,
divCheck proof.failT · proof.dataT · why.failT · raw.contra · prefOnly · dpsBad), a 우선주, a US stock, files before exact data.
The rule book (engine.ruleBook, what 매수 계획 shows) and 후보 고르기's 배당 감소 caution (engine.cautions) read the same pair.
Same · adj · zero histories are untouched (a blank year there is still "자료를 받지 못해").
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
MODS = {"E": "src/v2/engine.js", "R": "src/v2/rules.js", "DY": "src/v2/daily.jsx", "CP": "src/copy/v2.js"}
# approved lines (src/copy/v2.js), verbatim
WHY_DIV_NC = "주식 수가 바뀌어 작년 배당과 비교할 수 없어요."
GENERIC = "아직 자동으로 확인할 수 없어요"
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-divcut-")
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


HELPERS = """
const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&amp;/g, '&');
const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\\n'));
const count = (html, s) => text(html).split(s).length - 1;
const EXACT = { divCheck: { v: 1 } };
E.setDataShape(EXACT);
const rule = (since) => ({ id: 'divCut', kind: 'sell', check: 'checked', input: 'dps', since, fy: since });
// corp.json's report totals (cash3, 억원) for a fixture: every year paid on the same 100만 shares (dps × 0.01), so the shares-paid
// test (engine.divPaidShares) passes and each case is decided by what it is about; the narrowing has its own test below
const coOf = (s) => (s && Array.isArray(s.dps3) ? { t: s.t, cash3: s.dps3.map((d) => (d == null ? null : d * 0.01)) } : null);
const pairsOf = (s) => E.divCutPairs(s, coOf(s));
const ev = (s, since = 2024, confirms = [], co = coOf(s)) => R.evalRule(rule(since), { t: s.t, cls: s.cls }, s, co, { confirms }, null);
const brief = (r) => [r.result, !!r.nc, r.now ? [r.now.a, r.now.b] : null, (r.drops || []).map((d) => [d.fy, d.a, d.b, d.answer])];
const rulesHtml = (s, r) => renderToStaticMarkup(h(DY.HoldingRules, { x: { t: s.t, unit: false, rules: [r] }, names: {} }));
const ctxOf = (stocks) => ({ state: { ok: true }, byT: new Map(stocks.map((s) => [s.t, s])), coByT: new Map(), fx: 1400, pxDate: '2026-12-11' });
"""


def run(body, **data):
    decl = "".join(f"const {k} = {json.dumps(v, ensure_ascii=False)};\n" for k, v in data.items())
    code = ("import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "const { E, R, DY, CP } = B; const C = CP.C;\n"
            "console.warn = () => {}; console.info = () => {};\n" + decl + HELPERS + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=bundle_dir(), capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def kr(t, **kw):
    s = {"t": t, "nk": "K" + t, "cls": "kr", "price": 10000.0, "etf": False, "val20": 100.0, "vol": 30.0, "beta": 1.0, "cap": 5.0,
         "roe": 10.0, "debt": 80.0, "pbr": 1.0, "ind": "machine", "indName": "기계", "fy": 2025, "d1": 0.5}
    s.update(kw)
    return {k: v for k, v in s.items() if v is not None}


# 12-11 data shapes (data.json rows as published, the fields the rule reads)
SDI = kr("006400", nk="삼성SDI", dps=0.0, dy=0.0, dps3=[0.0, 1000.0, 1000.0], dps3a=[0.0, None, None], dpsF=[None, None, None], divSt="nc", dyt=0.0)
SKI = kr("096770", nk="SK이노베이션", dps=0.0, dy=0.0, dps3=[0.0, 2000.0, 0.0], dps3a=[0.0, None, 0.0], dpsF=[None, None, None], divSt="nc", dyt=0.0)
AK = kr("006840", nk="AK홀딩스", dps=0.0, dy=0.0, dps3=[0.0, 400.0, 200.0], dps3a=[0.0, None, None], dpsF=[None, None, None], divSt="nd", dyt=0.0)
HMM = kr("011200", nk="HMM", dps=700.0, dy=3.4, dps3=[700.0, 600.0, 700.0], dps3a=[700.0, 600.0, None], dpsF=[1.0, 1.0, None], divSt="nc", dyt=2.94)
OCI = kr("456040", nk="OCI", dps=0.0, dy=0.0, dps3=[0.0, 2200.0, 2000.0], dps3a=[0.0, 2200.0, None], dpsF=[None, 1.0, None], divSt="nc", dyt=0.0)
WOOJIN = kr("457550", nk="우진엔텍", dps=150.0, dy=1.0, dps3=[150.0, 200.0, 330.0], dps3a=[150.0, 200.0, None], dpsF=[1.0, 1.0, None],
            divSt="nc", dyt=1.1)
TOPRUN = kr("336680", nk="탑런토탈솔루션", dps=75.0, dy=0.5, dps3=[75.0, 100.0, 350.0], dps3a=[75.0, 50.0, None], dpsF=[1.0, 2.0, None],
            divSt="nc", dyt=0.6)                    # 2025 1-for-1 무상증자: last year 100 per old share = 50 per today's share (recalculated)
SFA = kr("056190", nk="SFA", dps=950.0, dy=3.0, dps3=[950.0, 270.0, 870.0], dps3a=[950.0, 270.0, None], dpsF=[1.0, 1.0, None], divSt="nd", dyt=3.2)
HANWHA = kr("012450", nk="한화에어로스페이스", dps=7000.0, dy=0.7, dps3=[7000.0, 3500.0, 1800.0], dps3a=[7000.0, None, 1800.0],
            dpsF=[1.0, None, 1.0], divSt="nc", dyt=1.03)  # this year paid, last year not on today's basis: not comparable
SAME = kr("126700", nk="하이비젼시스템", dps=80.0, dy=0.8, dps3=[80.0, 400.0, 500.0], dps3a=[80.0, 400.0, 500.0], dpsF=[1.0, 1.0, 1.0],
          divSt="same", dyt=0.89)
OTHER = kr("000200", dps=0.0, dps3=[0.0, 0.0, 0.0], dps3a=[0.0, 0.0, 0.0], divSt="zero", dyt=0.0)


def test_a_cut_to_zero_is_a_cut_on_any_share_basis():
    got = run("""
const one = (s) => { const r = ev(s); const html = rulesHtml(s, r); return { r: brief(r), why: [WHY, GEN, '주당 ' + s.dps3[1].toLocaleString('en-US') + '원 → 0원'].map((l) => count(html, l)) }; };
out = { sdi: one(SDI), ski: one(SKI), ak: one(AK),
  cut: brief(ev(SDI, 2024, [{ t: SDI.t, rule: 'divCut', fy: 2025, a: 1000, b: 0, answer: 'cut' }])),
  notCut: brief(ev(SDI, 2024, [{ t: SDI.t, rule: 'divCut', fy: 2025, a: 1000, b: 0, answer: 'notCut' }])),
  pairs: [SDI, SKI, AK].map((s) => pairsOf(s)) };
// the whole flow: the deck's status and the 확인 필요 pair with its answer buttons (daily.jsx DividendAnswers)
const deck = { id: 'd1', name: 'deck', createdAt: '2025-06-01', holdings: [SDI, OTHER].map((s) => ({ t: s.t, nk: s.nk, cls: s.cls, kind: 'core',
  target: 0.5, rules: [rule(2024)] })), purchases: [SDI, OTHER].map((s) => ({ t: s.t, date: '2025-06-01', qty: 100, price: s.price, ccy: 'KRW' })) };
const x = R.evaluateDeck(deck, ctxOf([SDI, OTHER])).holdings[0];
const html = renderToStaticMarkup(h(DY.StatusLines, { x, names: new Map(), onConfirm() {} }));
out.deck = { status: x.status, codes: x.reasons.map((r) => r.code), drop: count(html, '삼성SDI 배당이 줄었어요 · 주당 1,000원 → 0원'),
  body: count(html, C.pick.caution.divDropBodyExact), cutBtn: count(html, C.daily.confirmCut), notBtn: count(html, C.daily.confirmNotCut) };
""".replace("WHY", json.dumps(WHY_DIV_NC, ensure_ascii=False)).replace("GEN", json.dumps(GENERIC, ensure_ascii=False)),
              SDI=SDI, SKI=SKI, AK=AK, OTHER=OTHER)
    for k, a in (("sdi", 1000), ("ski", 2000), ("ak", 400)):        # nc, nc and nd: the same answer
        assert got[k]["r"] == ["check", False, [a, 0], [[2025, a, 0, None]]], (k, got[k])
        assert got[k]["why"] == [0, 0, 1], (k, got[k])              # the numbers, never a pending line
    assert got["pairs"][0] == [{"a": 1000, "b": 0, "raw": True}, None]
    assert got["pairs"][1] == [{"a": 2000, "b": 0, "raw": True}, None]   # last year (raw) vs two years ago (today's basis): never mixed
    assert got["cut"][0] == "broken" and got["notCut"] == ["ok", False, [1000, 0], [[2025, 1000, 0, "notCut"]]]
    assert got["deck"] == {"status": "check", "codes": ["divDrop"], "drop": 1, "body": 1, "cutBtn": 1, "notBtn": 1}


def test_two_years_on_todays_basis_are_compared():
    got = run("""
out = Object.fromEntries(Object.entries({ HMM, OCI, WOOJIN, TOPRUN, SFA }).map(([k, s]) => [k, brief(ev(s))]));
out.split = brief(ev({ ...HMM, dps3: [333, 333.33, 700], dps3a: [333, 333.33, null] }));   // whole won, as for same · adj: no 333.33 → 333 drop
out.htmlHmm = ((r) => [WHY, GEN, '주당 600원 → 700원'].map((l) => count(rulesHtml(HMM, r), l)))(ev(HMM));
""".replace("WHY", json.dumps(WHY_DIV_NC, ensure_ascii=False)).replace("GEN", json.dumps(GENERIC, ensure_ascii=False)),
              HMM=HMM, OCI=OCI, WOOJIN=WOOJIN, TOPRUN=TOPRUN, SFA=SFA)
    assert got["HMM"] == ["ok", False, [600, 700], []]
    assert got["OCI"] == ["check", False, [2200, 0], [[2025, 2200, 0, None]]]
    assert got["WOOJIN"] == ["check", False, [200, 150], [[2025, 200, 150, None]]]
    assert got["TOPRUN"] == ["pending", False, None, []]          # last year was recalculated (dpsF 2): not compared, as on main
    assert got["SFA"] == ["ok", False, [270, 950], []]            # nd too
    assert got["split"] == ["ok", False, [333, 333], []]
    assert got["htmlHmm"] == [0, 0, 1]


def test_every_pair_the_check_needs_must_compare_on_a_current_report():
    got = run("""
const nd3 = { ...HMM, divSt: 'nd', dps3: [700, 600, 650], dps3a: [700, 600, 650], dpsF: [1, 1, 1] };
out = {
  sdiTwoBack: brief(ev(SDI, 2023)),            // 2024 vs 2023 is needed too and cannot be compared: 준비 중, with #241's line
  skiTwoBack: brief(ev(SKI, 2023)),            // 2,000 (raw) → 0 compares, but 0 → 2,000 two years back is not read: 준비 중
  hmmTwoBack: brief(ev(HMM, 2023)),            // two years ago is not on today's basis: 준비 중 (the generic line)
  both: brief(ev(nd3, 2023)),                  // both pairs on today's basis: both compared (650 → 600 in 2024)
  sdiNow: brief(ev(SDI, 2025)),                // bought on this report: nothing newer to compare, the numbers shown
  older: brief(ev(SDI, 2026)),                 // today's report is older than the purchase one: 준비 중 (never "자료를 받지 못해")
  noFy: brief(ev({ ...SDI, fy: undefined })),
};""", SDI=SDI, SKI=SKI, HMM=HMM)
    assert got["sdiTwoBack"] == ["pending", True, None, []]
    assert got["skiTwoBack"] == ["pending", True, None, []]
    assert got["hmmTwoBack"] == ["pending", False, None, []]
    assert got["both"] == ["check", False, [600, 700], [[2024, 650, 600, None]]]
    assert got["sdiNow"] == ["ok", False, [1000, 0], []]
    assert got["older"] == ["pending", True, None, []] and got["noFy"] == ["pending", True, None, []]


def test_blank_years_and_a_paid_year_are_never_read_as_a_cut():
    got = run("""
out = {
  lastBlank: brief(ev({ ...SDI, dps3: [0, null, 1000] })),                  // no row last year: not a payer as far as we know
  thisBlank: brief(ev({ ...SDI, dps: undefined, dps3: [null, 1000, 1000], dps3a: [null, null, null] })),
  zeroNotOnBasis: brief(ev({ ...SDI, dps3a: [null, null, null] })),          // the pipeline did not confirm this year's 0
  rawNotZero: brief(ev({ ...SDI, dps3: [5, 1000, 1000] })),                  // dps3 and dps3a disagree about this year: never a 0
  lastZero: brief(ev({ ...SDI, dps3: [0, 0, 1000], dps3a: [0, 0, null] })),   // 0 → 0: compared, no cut
  hanwha: brief(ev(HANWHA)),                                                // a payer whose last year is not on today's basis
  hanwhaPairs: pairsOf(HANWHA),
};""", SDI=SDI, HANWHA=HANWHA)
    assert got["lastBlank"] == ["pending", True, None, []]
    assert got["thisBlank"] == ["pending", True, None, []]
    assert got["zeroNotOnBasis"] == ["pending", True, None, []]
    assert got["rawNotZero"] == ["pending", True, None, []]
    assert got["lastZero"] == ["ok", False, [0, 0], []]
    assert got["hanwha"] == ["pending", True, None, []] and got["hanwhaPairs"] == [None, None]


def test_what_the_pipeline_doubts_is_never_compared():
    got = run("""
const lists = { failT: { proof: { failT: [SDI.t] } }, dataT: { proof: { dataT: [SDI.t] } }, whyFail: { why: { failT: [SDI.t] } },
  contra: { raw: { contra: { [SDI.t]: [2] } } }, prefOnly: { raw: { prefOnly: { [SDI.t]: [0] } } }, dpsBad: { raw: { dpsBad: { [SDI.t]: [1] } } } };
out = { unsure: {}, marks: {} };
for (const [k, c] of Object.entries(lists)) {
  E.setDataShape({ divCheck: { v: 1, ...c } });
  out.unsure[k] = [brief(ev(SDI)), brief(ev({ ...HMM, t: SDI.t })), pairsOf(SDI), E.cautions(SDI, coOf(SDI), E.cautionContext([])).ran.includes('div')];
}
E.setDataShape(EXACT);
for (const m of [1, 2, 3, 4]) out.marks[m] = [brief(ev({ ...SDI, dvLine: m }))[0], brief(ev({ ...HMM, dvLine: m }))[0]];
out.pref = [brief(ev({ ...SDI, t: '006405' })).filter((x, i) => i !== 1), pairsOf({ ...SDI, t: '006405' })];   // a 우선주 ticker
const US = { t: 'XYZ', nk: 'XYZ', cls: 'us', price: 100, dy: 2.0, divSt: 'nc' };     // US rows carry no per-share history
out.us = [pairsOf({ ...SDI, t: 'XYZ', cls: 'us' }), R.evalRule(rule(2024), { t: 'XYZ', cls: 'us' }, US, null, { confirms: [] }, null).result];
out.same = brief(ev({ ...SDI, divSt: 'same' }));                            // a comparable history: the old path ('자료를 받지 못해' for a blank year)
E.setDataShape({});                                                          // a file before exact data: the switch, as before
out.old = [brief(ev(SDI)), pairsOf(SDI), E.ruleBook(HMM, coOf(HMM), { stable: 0 }, 0.1)[0].basis ?? null];
E.setDataShape(EXACT);""", SDI=SDI, HMM=HMM)
    for k, v in got["unsure"].items():
        assert v[0] == ["pending", False, None, []] and v[1] == ["pending", False, None, []], (k, v)
        assert v[2] is None and v[3] is False, (k, v)
    assert got["marks"] == {"1": ["check", "ok"], "2": ["check", "ok"], "3": ["pending", "pending"], "4": ["pending", "pending"]}
    assert got["pref"] == [["pending", None, []], None]                          # (the pipeline gives a 우선주 no history at all)
    assert got["us"][0] is None and got["us"][1] == "missing"                  # US: never read pair by pair (unchanged)
    assert got["same"] == ["missing", False, None, []]
    assert got["old"] == [["pending", False, None, []], None, None]


def test_the_rule_book_and_the_caution_read_the_same_pair():
    got = run("""
const ctx = E.cautionContext([]);
const book = (s) => E.ruleBook(s, coOf(s), { stable: 0 }, 0.1).find((x) => x.id === 'divCut') || null;
const caut = (s) => { const c = E.cautions(s, coOf(s), ctx); return [c.ran.includes('div'), c.items.filter((x) => x.code === 'divDrop')]; };
out = { hmm: book(HMM), woojin: book(WOOJIN), toprun: book(TOPRUN), hanwha: book(HANWHA), sdi: book(SDI), oci: book(OCI), mark3: book({ ...HMM, dvLine: 3 }),
  same: book(SAME), caut: Object.fromEntries(Object.entries({ SDI, HMM, OCI, WOOJIN, HANWHA, TOPRUN, SAME, mark3: { ...SDI, dvLine: 3 } }).map(([k, s]) => [k, caut(s)])) };
""", HMM=HMM, WOOJIN=WOOJIN, TOPRUN=TOPRUN, HANWHA=HANWHA, SDI=SDI, OCI=OCI, SAME=SAME)
    assert got["hmm"] == {"id": "divCut", "kind": "sell", "check": "checked", "input": "dps", "baseline": 700, "since": 2025, "dps": 700,
                          "prev": 600, "dps3": [700, 600, None], "streak": 1, "fy": 2025, "droppedBefore": False, "basis": "today"}
    assert got["woojin"]["droppedBefore"] is True and got["woojin"]["prev"] == 200 and got["woojin"]["dps"] == 150
    assert got["toprun"]["comparable"] is False and got["toprun"]["basis"] == "report"   # a recalculated year: 준비 중, as on main
    assert got["toprun"]["prev"] == 100 and got["toprun"]["dps"] == 75                     # (the report's own figures)
    # not comparable this year and last: kept as before (comparable: false → 매수 계획 준비 중 with #241's line)
    assert got["hanwha"]["comparable"] is False and got["hanwha"]["basis"] == "report"
    assert got["mark3"]["comparable"] is False
    assert got["sdi"] is None and got["oci"] is None                       # pays nothing this year: no dividend-cut rule (as before)
    assert got["same"]["basis"] == "today" and got["same"]["droppedBefore"] is True
    c = got["caut"]
    assert c["SDI"] == [True, [{"code": "divDrop", "a": 1000, "b": 0}]] and c["OCI"] == [True, [{"code": "divDrop", "a": 2200, "b": 0}]]
    assert c["WOOJIN"] == [True, [{"code": "divDrop", "a": 200, "b": 150}]] and c["HMM"] == [True, []]
    assert c["HANWHA"] == [False, []] and c["mark3"] == [False, []] and c["TOPRUN"] == [False, []]
    assert c["SAME"] == [True, [{"code": "divDrop", "a": 400, "b": 80}]]


def test_a_recalculated_year_is_never_compared_without_a_line():
    """#249 review, SHOULD 2: the 배당 삭감 rule shows "주당 {a}원 → {b}원" with no line saying a figure was recalculated for a share
    count change, so a pair of years is compared on today's basis only when both are as the report gave them (dpsF exactly 1, or a
    year that paid 0). Locked rule: every adjusted number says why; until a line exists, such a pair stays 준비 중 as on main."""
    got = run("""
const html = (s, r) => text(rulesHtml(s, r));
const cases = {
  toprun: TOPRUN,                                                                                // last year ×2 (a 1:1 무상증자)
  thisYear: { ...HMM, dps3: [300, 600, 700], dps3a: [600, 600, null], dpsF: [0.5, 1, null] },   // this year ×0.5 (a 2:1 병합)
  small: { ...HMM, dps3: [700, 624, 700], dps3a: [700, 600, null], dpsF: [1, 1.04, null] },     // a 4% 무상증자 is recalculated too
  noF: { ...HMM, dpsF: undefined },                                                              // no factors at all: never assumed 1
};
out = {};
for (const [k, s] of Object.entries(cases)) {
  const r = ev(s);
  const h0 = html(s, r);
  out[k] = [brief(r), pairsOf(s), (E.ruleBook(s, coOf(s), { stable: 0 }, 0.1).find((x) => x.id === 'divCut') || {}).basis ?? null,
    E.cautions(s, coOf(s), E.cautionContext([])).ran.includes('div'), count(h0, GEN), (h0.match(/주당 [0-9,]+원 → [0-9,]+원/g) || []).length];
}
// two years back recalculated: bought on last year's report only this report vs last year is read (compared); bought two reports
// back, last year vs the year before is needed too and is not compared
const twoBack = { ...HMM, dps3: [700, 600, 700], dps3a: [700, 600, 350], dpsF: [1, 1, 2] };
out.twoBack = [brief(ev(twoBack, 2024)), brief(ev(twoBack, 2023)), pairsOf(twoBack)];
// a cut to 0 after a recalculated year: case (a), shown as the report gave it (100 → 0), never the recalculated 50
const zeroAfter = { ...TOPRUN, dps: 0, dps3: [0, 100, 350], dps3a: [0, 50, null], dpsF: [null, 2, null] };
out.zeroAfter = [brief(ev(zeroAfter)), pairsOf(zeroAfter)];
""".replace("GEN", json.dumps(GENERIC, ensure_ascii=False)), TOPRUN=TOPRUN, HMM=HMM)
    for k in ("toprun", "thisYear", "small", "noF"):
        assert got[k] == [["pending", False, None, []], [None, None], "report", False, 1, 0], (k, got[k])
    assert got["twoBack"][0] == ["ok", False, [600, 700], []]
    assert got["twoBack"][1] == ["pending", False, None, []]
    assert got["twoBack"][2] == [{"a": 600, "b": 700}, None]
    assert got["zeroAfter"][0] == ["check", False, [100, 0], [[2025, 100, 0, None]]]
    assert got["zeroAfter"][1] == [{"a": 100, "b": 0, "raw": True}, None]


# #249, 2026-12-16 evening (the session lead's decision, Jack's rule: a cut verdict that may exist only because the share count changed is
# a wrong verdict, and a wrong verdict is worse than none). A REIT-like shape: both years on today's basis as reported (dpsF 1), but the
# report's own totals (corp.json cash3, 억원) show last year's dividend was paid on 97.5M shares and this year's on 130.5M (+34%: a
# 주주배정 rights issue between them), as 신한알파리츠 on the 12-16 data. Fixture-only: the ticker and figures are a shape, not a lookup.
REIT = kr("990010", nk="리츠", dps=173.0, dy=5.0, dps3=[173.0, 175.0, 642.0], dps3a=[173.0, 175.0, None], dpsF=[1.0, 1.0, None],
          divSt="nc", dyt=5.1)
REIT_CO = {"t": "990010", "cash3": [225.67, 170.70, 582.12]}


def test_two_years_paid_on_different_share_counts_get_no_cut_verdict():
    """The cut check (daily check, 매수 계획's rule book, 후보 고르기's caution) compares two paying years only when the report's own
    figures show they were paid on about the same number of shares (engine.divPaidShares: cash3 ÷ dps3 within DIV_SHARES_DRIFT, 15%,
    fetch_data.py DRIFT_TOL). Further apart: no verdict, 준비 중 with say-why 9's approved line where it is true ("nc": the share
    count changed between the two years), the generic line otherwise. A flat-share stock still gets its verdict."""
    got = run("""
const ctx = E.cautionContext([]);
const shares = (s, co) => (s.dps3 || []).map((d, i) => (co && co.cash3 && d > 0 && co.cash3[i] > 0 ? co.cash3[i] / d : null));
const look = (s, co) => {
  const A = ev(s, 2024, [], co), B = ev(s, 2025, [], co);
  const html = text(rulesHtml(s, A));
  const book = E.ruleBook(s, co, { stable: 0 }, 0.1).find((x) => x.id === 'divCut') || null;
  const c = E.cautions(s, co, ctx);
  return { A: brief(A), B: brief(B), pairs: E.divCutPairs(s, co), paid: E.divPaidShares(s, co, 0), whyPlan: !!book && book.comparable === false && E.divNcVsLastYear(s, co),
    book: book ? [book.check, book.comparable ?? null, book.basis ?? null, book.droppedBefore ?? null] : null,
    ran: c.ran.includes('div'), drop: c.items.filter((x) => x.code === 'divDrop').length,
    lines: [WHY, GEN].map((l) => count(html, l)), pair: (html.match(/주당 [0-9,]+원 → [0-9,]+원/g) || []).length };
};
const scale = (co, k) => ({ ...co, cash3: co.cash3.map((v, i) => (i === 0 ? v * k : v)) });   // this year's total only
const flatCo = (s) => ({ t: s.t, cash3: s.dps3.map((d) => (d == null ? null : d * 0.01)) });  // the same 100만 shares every year
const reitFlat = flatCo(REIT);
out = {
  reit: look(REIT, REIT_CO),
  reitShares: shares(REIT, REIT_CO).map((x) => (x == null ? null : Math.round(x * 1000) / 1000)),
  reitNd: look({ ...REIT, divSt: 'nd' }, REIT_CO),                   // the same gap on an "nd" stock: no verdict, generic line
  reitNoTotals: look(REIT, null),                                     // no report totals: cannot tell, so no verdict, generic line
  reitFlat: look(REIT, reitFlat),                                     // the same figures paid on one share count: 175 → 173 is a drop
  in14: look(REIT, scale(reitFlat, 0.86)),                            // −14% (shares paid fell): inside the band, compared
  out16: look(REIT, scale(reitFlat, 1.16)),                           // +16%: outside, not compared
  out16down: look(REIT, scale(reitFlat, 0.84)),                       // −16% (shares paid fell): outside too
  woojin: look(WOOJIN, flatCo(WOOJIN)),                               // a flat-share cut still gets its verdict
  ociNoTotals: look(OCI, null),                                       // a year that paid 0 needs no count: 2,200 → 0 is a cut
  toprunApart: look(TOPRUN, { t: TOPRUN.t, cash3: [75 * 2, 100, 350] }),   // a recalculated year whose shares doubled: as before (generic)
};
""".replace("WHY", json.dumps(WHY_DIV_NC, ensure_ascii=False)).replace("GEN", json.dumps(GENERIC, ensure_ascii=False)),
              REIT=REIT, REIT_CO=REIT_CO, WOOJIN=WOOJIN, OCI=OCI, TOPRUN=TOPRUN)
    r = got["reit"]
    assert got["reitShares"] == [1.304, 0.975, 0.907]                 # 1억 shares: 97.5M → 130.5M paid, +34%
    assert r["paid"] == "apart" and r["pairs"] == [None, None]
    # daily check, bought on last year's report and on this one: 준비 중 with the approved line, no "주당 175원 → 173원" anywhere
    assert r["A"] == ["pending", True, None, []] and r["B"] == ["pending", True, None, []]
    assert r["lines"] == [1, 0] and r["pair"] == 0
    # 매수 계획: the rule is saved as not comparable and plan.jsx shows it 준비 중 with the same line (test_say_why_3 pins that source line)
    assert r["book"] == ["checked", False, "report", None] and r["whyPlan"] is True
    # 후보 고르기: the 배당 check does not run, so no 배당 감소 caution and 배당 is not named among the checks that ran
    assert r["ran"] is False and r["drop"] == 0
    for k in ("reitNd", "reitNoTotals"):
        g = got[k]
        assert g["pairs"] == [None, None] and g["A"] == ["pending", False, None, []] and g["B"] == ["pending", False, None, []], (k, g)
        assert g["lines"] == [0, 1] and g["pair"] == 0 and g["whyPlan"] is False and g["ran"] is False and g["drop"] == 0, (k, g)
    assert got["reitNoTotals"]["paid"] is None and got["reitNd"]["paid"] == "apart"
    # the same figures on one share count, and drift inside the band: the verdict stays
    for k in ("reitFlat", "in14"):
        g = got[k]
        assert g["paid"] == "same" and g["pairs"] == [{"a": 175, "b": 173}, None], (k, g)
        assert g["A"] == ["check", False, [175, 173], [[2025, 175, 173, None]]] and g["ran"] is True and g["drop"] == 1, (k, g)
        assert g["book"] == ["checked", None, "today", True], (k, g)
    for k in ("out16", "out16down"):
        g = got[k]
        assert g["paid"] == "apart" and g["A"] == ["pending", True, None, []] and g["ran"] is False and g["drop"] == 0, (k, g)
    w = got["woojin"]
    assert w["A"] == ["check", False, [200, 150], [[2025, 200, 150, None]]] and w["drop"] == 1 and w["book"][3] is True
    assert got["ociNoTotals"]["A"] == ["check", False, [2200, 0], [[2025, 2200, 0, None]]] and got["ociNoTotals"]["paid"] == "same"
    t = got["toprunApart"]
    assert t["paid"] == "apart" and t["A"] == ["pending", False, None, []] and t["lines"] == [0, 1] and t["whyPlan"] is False


def test_a_drop_the_rise_in_shares_paid_explains_gets_no_verdict():
    """#249 review S2: inside the shares-paid band, a smaller dividend per share is no cut when the rise in shares paid can explain
    it (b ≥ a × N_earlier ÷ N_later: the total paid did not fall). No verdict on any screen (daily check, 매수 계획, 후보 고르기):
    준비 중 with say-why 9's line on an "nc" stock (the shares paid did change), the generic line on an "nd" stock. A drop larger
    than the rise, or with shares paid level or lower, keeps its verdict. Fixture-only."""
    got = run("""
const ctx = E.cautionContext([]);
const look = (s, co, since = 2024) => {
  const A = ev(s, since, [], co);
  const html = text(rulesHtml(s, A));
  const book = E.ruleBook(s, co, { stable: 0 }, 0.1).find((x) => x.id === 'divCut') || null;
  const c = E.cautions(s, co, ctx);
  return { A: brief(A), pairs: E.divCutPairs(s, co), paid: E.divPaidShares(s, co, 0), two: E.divTwoYears(s, co),
    whyPlan: !!book && book.comparable === false && E.divNcVsLastYear(s, co), comparable: book ? book.comparable ?? null : 'none',
    ran: c.ran.includes('div'), drop: c.items.filter((x) => x.code === 'divDrop').length,
    lines: [WHY, GEN].map((l) => count(html, l)), pair: (html.match(/주당 [0-9,]+원 → [0-9,]+원/g) || []).length };
};
// 100만 shares paid last year; this year's total is b × the shares paid this year (억원 = won × 백만 ÷ 1억 = won × 0.01)
const mk = (b, k, divSt = 'nc') => {
  const s = { ...BASE, divSt, dps: b, dps3: [b, 100, 300], dps3a: [b, 100, null], dpsF: [1, 1, null] };
  return [s, { t: s.t, cash3: [b * 0.01 * k, 1, 3] }];
};
out = {
  up10at95: look(...mk(95, 1.10)),            // +10% shares paid, 100 → 95: 95 ≥ 90.9, the total paid rose
  up10at91: look(...mk(91, 1.10)),            // 91 ≥ 90.9: still no verdict
  up10at90: look(...mk(90, 1.10)),            // 90 < 90.9: the total paid fell, a cut
  up10at95nd: look(...mk(95, 1.10, 'nd')),    // the same on an "nd" stock: no verdict, the generic line
  down10at95: look(...mk(95, 0.90)),          // shares paid fell 10%: 100 → 95 is a cut
  level95: look(...mk(95, 1)),                // level: a cut
};
// pair 1 (last year against the year before): bought two reports ago, the check needs both pairs, so 준비 중 with the generic line
const p1 = { ...BASE, divSt: 'nc', dps: 100, dps3: [100, 95, 100], dps3a: [100, 95, null], dpsF: [1, 1, null] };
out.pair1 = look(p1, { t: p1.t, cash3: [1.045, 1.045, 1] }, 2023);   // 95 paid on +10% shares: 95 ≥ 90.9
""".replace("WHY", json.dumps(WHY_DIV_NC, ensure_ascii=False)).replace("GEN", json.dumps(GENERIC, ensure_ascii=False)),
              BASE=kr("990020", nk="주식배당", dy=1.0, dyt=1.0))
    for k in ("up10at95", "up10at91"):
        g = got[k]
        assert g["paid"] == "same" and g["pairs"] == [None, None] and g["two"] is None, (k, g)     # inside the band, no pair
        assert g["A"] == ["pending", True, None, []] and g["lines"] == [1, 0] and g["pair"] == 0, (k, g)
        assert g["comparable"] is False and g["whyPlan"] is True and g["ran"] is False and g["drop"] == 0, (k, g)
    nd = got["up10at95nd"]
    assert nd["pairs"] == [None, None] and nd["A"] == ["pending", False, None, []] and nd["lines"] == [0, 1]
    assert nd["whyPlan"] is False and nd["ran"] is False and nd["drop"] == 0
    for k, b in (("up10at90", 90), ("down10at95", 95), ("level95", 95)):
        g = got[k]
        assert g["paid"] == "same" and g["pairs"][0] == {"a": 100, "b": b}, (k, g)
        assert g["A"] == ["check", False, [100, b], [[2025, 100, b, None]]] and g["ran"] is True and g["drop"] == 1, (k, g)
        assert g["two"] == [b, 100, None], (k, g)
    p1 = got["pair1"]
    assert p1["pairs"] == [{"a": 95, "b": 100}, None]
    assert p1["A"] == ["pending", False, None, []] and p1["lines"] == [0, 1]


GUKJEON = kr("307750", nk="국전", dps=0.0, dy=0.0, dps3=[0.0, 10.0, 10.0], dps3a=[0.0, None, None], dpsF=[None, None, None], divSt="nd",
             dyt=0.0)
EG = kr("037370", nk="EG", dps=0.0, dy=0.0, dps3=[0.0, 0.0, 50.0], dps3a=[0.0, 0.0, None], dpsF=[None, None, None], divSt="nd", dyt=0.0)


def test_a_paying_year_whose_total_is_zero_is_never_a_cut_to_zero():
    """#249 review S1: a cut to 0 (divCutPairs case a) needs the earlier year's report total (cash3) blank or above 0. 국전 on the
    12-16 data: 10원 a share in 2024 with a 현금배당금총액 of 0 contradicts itself, so 10 → 0 is not compared (as on main: 준비 중,
    the generic line, no 배당 감소 caution). A blank total, or one above 0, still gives the cut. EG's shape (two years back 50원
    with a total of 0) leaves pair 1 out the same way. Review round 2 (S-a): the same contradiction where last year is on today's
    basis (case b, OCI's shape: 2,200 → 0 with a 2024 total of 0) is not compared either (engine.divPaidShares gives null)."""
    got = run("""
const ctx = E.cautionContext([]);
const look = (s, co) => { const A = ev(s, 2024, [], co); const c = E.cautions(s, co, ctx);
  return { pairs: E.divCutPairs(s, co), A: brief(A), lines: [WHY, GEN].map((l) => count(text(rulesHtml(s, A)), l)), ran: c.ran.includes('div'),
    drop: c.items.filter((x) => x.code === 'divDrop').length }; };
out = {
  zero: look(GUKJEON, { t: GUKJEON.t, cash3: [0, 0, 4.9] }),
  blank: look(GUKJEON, { t: GUKJEON.t, cash3: [0, null, 4.9] }),
  noCo: look(GUKJEON, null),
  paid: look(GUKJEON, { t: GUKJEON.t, cash3: [0, 0.5, 4.9] }),
  eg: E.divCutPairs(EG, { t: EG.t, cash3: [0, 0, 0] }),
  egPaid: E.divCutPairs(EG, { t: EG.t, cash3: [0, 0, 2.5] }),
  // review round 2 (S-a): the same contradiction with last year on today's basis (case b): not a cut to 0 either
  ociZero: look(OCI, { t: OCI.t, cash3: [0, 0, 20] }),
  ociBlank: look(OCI, { t: OCI.t, cash3: [0, null, 20] }),
  ociZeroPaid: E.divPaidShares(OCI, { t: OCI.t, cash3: [0, 0, 20] }, 0),
};
""".replace("WHY", json.dumps(WHY_DIV_NC, ensure_ascii=False)).replace("GEN", json.dumps(GENERIC, ensure_ascii=False)),
              GUKJEON=GUKJEON, EG=EG, OCI=OCI)
    z = got["zero"]
    assert z["pairs"] == [None, None] and z["A"] == ["pending", False, None, []] and z["lines"] == [0, 1]
    assert z["ran"] is False and z["drop"] == 0
    for k in ("blank", "noCo", "paid"):
        g = got[k]
        assert g["pairs"] == [{"a": 10, "b": 0, "raw": True}, None], (k, g)
        assert g["A"] == ["check", False, [10, 0], [[2025, 10, 0, None]]] and g["ran"] is True and g["drop"] == 1, (k, g)
    assert got["eg"] == [{"a": 0, "b": 0}, None]                       # pair 0 (0 → 0) as before; pair 1 not compared
    assert got["egPaid"] == [{"a": 0, "b": 0}, {"a": 50, "b": 0, "raw": True}]
    oz = got["ociZero"]                      # OCI's shape (2,200 on today's basis, then 0) with a 2024 total of 0
    assert got["ociZeroPaid"] is None and oz["pairs"] == [None, None] and oz["A"] == ["pending", False, None, []]
    assert oz["lines"] == [0, 1] and oz["ran"] is False and oz["drop"] == 0
    ob = got["ociBlank"]                     # a blank total: the cut stays, as before
    assert ob["pairs"] == [{"a": 2200, "b": 0}, None] and ob["A"] == ["check", False, [2200, 0], [[2025, 2200, 0, None]]]
    assert ob["ran"] is True and ob["drop"] == 1
