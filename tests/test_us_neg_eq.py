# -*- coding: utf-8 -*-
"""US companies whose equity is below zero: ROE and PBR left blank, with Jack's lines (2026-12-23).

Jack, 12-23, verbatim: "If equity is below 0, ROE should be blank with a reason, the same as the US case in question 8."
On the 12-22 publish six US companies whose latest-quarter common equity (data.json qeq) is below 0 showed a ROE (COKE 90.0, DVA 96.8,
FDXF 69.1, HALO 216.4, IT 365.8, LVS 207.1) and one a PBR (HPQ 53.59). Now:
- the daily run blanks roe and pbr (and a pbrZero mark) on a US company share whose qeq is a finite number below 0, at the end of the
  run right after the US size step (which attaches qeq), logs the count and the tickers, writes data.json usNegEq and, when it blanked
  anything, ranks the US factor scores again (no stale 퀄리티 or 가치 score is left on a blanked row); qeq stays;
- the gate has one warning-only row for any ROE or PBR left on such a row (never fails the publish);
- the 2.0 app shows the 12-16 line 「주주 몫의 순자산이 마이너스라 ROE와 PBR을 계산하지 않았어요.」 where both are blank (요약 가치 tile,
  실적 tab, 가치 tab, 가치 자세히, 후보 고르기's receipt, 비교's PBR cell), once per place and never with pbrNeg; pbrNeg
  「순자산이 마이너스라 PBR을 계산하지 않았어요.」 stays where only the PBR is blank (a file from before this run); the daily check's ROE
  rule shows Jack's question-8 line 「자기자본이 마이너스라 ROE를 계산하지 못했어요. 확인이 필요해요.」 instead of 「ROE 자료를 받지 못해 …」
  only where qeq is below 0.
Fixture data only (no stock or day of real data is needed: the scenes pick a US company by rule).
"""
import copy
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402

NODE = shutil.which("node")
node = pytest.mark.skipif(NODE is None, reason="node is not installed")
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
FIX_US = os.path.join(ROOT, "tests", "fixtures", "factor_pool_us_1124.json")
BOTH = "주주 몫의 순자산이 마이너스라 ROE와 PBR을 계산하지 않았어요."           # Jack, 2026-12-16 (answer H), verbatim
PBR_NEG = "순자산이 마이너스라 PBR을 계산하지 않았어요."                       # Jack, 2026-12-15 (answers 18c and 19)
Q8 = "자기자본이 마이너스라 ROE를 계산하지 못했어요. 확인이 필요해요."           # Jack, 2026-12-23 (question 8), verbatim


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def co(t, qeq, **kw):
    return {"t": t, "cls": "us", "etf": False, "qeq": qeq, **kw}


# ── 1. the pipeline: us_neg_eq_blank ─────────────────────────────────────────────────────────
def test_blank_clears_roe_pbr_and_the_pbr0_mark_only_on_us_companies_below_zero():
    rows = [co("NEG", -5e8, roe=90.0, pbr=None, yNo=None, qrev=1e9),
            co("NEGP", -1.0, pbr=53.59),
            co("NEG0", -2e8, pbr=None, pbrZero=True, roe=12.0),
            co("BARE", -3e8, yNo=["roe"]),                                     # Yahoo sent nothing: already blank, not counted as blanked
            co("ZERO", 0, roe=10.0, pbr=2.0), co("POS", 5e8, roe=10.0, pbr=2.0), co("NONE", None, roe=10.0, pbr=2.0),
            co("NOQ", None, roe=10.0), co("NAN", float("nan"), roe=10.0, pbr=2.0), co("INF", float("-inf"), roe=10.0, pbr=2.0),
            co("BOOL", True, roe=10.0), co("STR", "-5", roe=10.0, pbr=2.0),
            {"t": "SPY", "cls": "us", "etf": True, "qeq": -1.0, "roe": 10.0, "pbr": 2.0},      # a fund: never
            {"t": "379800", "cls": "us", "fund": True, "qeq": -1.0, "roe": 10.0},
            {"t": "005930", "cls": "kr", "etf": False, "qeq": -1.0, "roe": 10.0, "pbr": 1.4}]   # Korean: never
    del rows[7]["qeq"]
    keep = copy.deepcopy(rows)
    rec = F.us_neg_eq_blank(rows)
    assert rec == {"v": 1, "n": 4, "roe": ["NEG", "NEG0"], "pbr": ["NEGP"], "pbr0": ["NEG0"]}
    assert rows[0] == {"t": "NEG", "cls": "us", "etf": False, "qeq": -5e8, "pbr": None, "yNo": None, "qrev": 1e9}   # qeq and the rest stay
    assert rows[1] == {"t": "NEGP", "cls": "us", "etf": False, "qeq": -1.0}
    assert rows[2] == {"t": "NEG0", "cls": "us", "etf": False, "qeq": -2e8, "pbr": None}
    assert rows[3] == keep[3]                                                   # yNo stays (Yahoo did send nothing)
    for i in range(4, len(rows)):
        if i == 8:
            assert math.isnan(rows[i]["qeq"]) and {k: v for k, v in rows[i].items() if k != "qeq"} == {k: v for k, v in keep[i].items() if k != "qeq"}
        else:
            assert rows[i] == keep[i], (i, rows[i])
    assert F.us_neg_eq_blank(rows) == {"v": 1, "n": 4, "roe": [], "pbr": [], "pbr0": []}   # a second pass finds nothing left
    assert F.us_neg_eq_blank([]) == {"v": 1, "n": 0, "roe": [], "pbr": [], "pbr0": []}


def test_the_gate_and_the_pipeline_share_one_definition():
    assert F.us_neg_eq_of is V.us_neg_eq_of and F.US_NEG_EQ_KEYS == V.US_NEG_EQ_KEYS == ("roe", "pbr")
    assert F.US_NEG_EQ_REC == V.US_NEG_EQ_REC == "usNegEq"


def test_the_log_line_counts_and_names_every_blanked_company_even_at_zero():
    rows = [co("COKE", -1.0, roe=90.0), co("DVA", -1.0, roe=96.8), co("HPQ", -1.0, pbr=53.59), co("BARE", -1.0), co("OK", 5.0, roe=1.0),
            co("NOQ", None, roe=1.0)]
    rec = F.us_neg_eq_blank(rows)
    line = F.us_neg_eq_line(rec, rows)
    assert line == ("· 미국 자기자본 마이너스 (최근 분기 qeq < 0 · 자본이 있는 회사 5곳 중 4곳): ROE 비움 2 (COKE, DVA) · PBR 비움 1 (HPQ)"
                    " · 이미 비어 있던 ROE 2 · PBR 3 — 앱은 qeq 로 까닭 줄을 보여요"), line
    z = F.us_neg_eq_line(F.us_neg_eq_blank([]), [])
    assert z.startswith("· 미국 자기자본 마이너스 (최근 분기 qeq < 0 · 자본이 있는 회사 0곳 중 0곳): ROE 비움 0 · PBR 비움 0 · "), z
    r0 = [co("Z", -1.0, pbrZero=True)]
    assert " · PBR 0 표시 비움 1 (Z) · " in F.us_neg_eq_line(F.us_neg_eq_blank(r0), r0)


# ── 2. the pipeline: us_neg_eq_step (re-rank) ────────────────────────────────────────────────
def us_1124():
    fx = json.load(open(FIX_US, encoding="utf-8"))
    keep = ("t", "etf", "cap", "pbr", "mom", "roe", "vol", "dyt")
    return [{k: r[k] for k in keep if k in r} | {"cls": "us"} for r in (dict(zip(fx["cols"], x)) for x in fx["rows"])]


def test_the_step_ranks_the_us_scores_again_and_leaves_no_stale_score(monkeypatch):
    monkeypatch.setattr(F, "log", lambda *a, **k: None)
    us = us_1124()
    F.add_percentiles(us)
    cos = sorted((s for s in us if not s.get("etf") and s.get("roe") is not None and s.get("pbr") is not None), key=lambda s: s["t"])
    a, b = cos[0], cos[1]
    a["qeq"], b["qeq"] = -5e8, -1.0
    b.pop("roe")                                                                # b: ROE already blank, PBR left
    for s in us:
        s.setdefault("qeq", 1e9)
    before = {s["t"]: {k: s.get(k) for k in F.FACTOR_KEYS} for s in us}
    rec = F.us_neg_eq_step(us)
    assert rec["roe"] == [a["t"]] and rec["pbr"] == sorted([a["t"], b["t"]]) and rec["n"] == 2
    assert "roe" not in a and "pbr" not in a and "qz" not in a and "vz" not in a and a["qeq"] == -5e8
    assert "pbr" not in b and "vz" not in b
    assert V.factor_score_diffs({"stocks": us}) == []                           # the gate's own re-rank agrees with every score
    moved = sum(1 for s in us for k in ("qz", "vz") if s.get(k) != before[s["t"]][k])
    assert moved >= 3                                                           # the blanked ones and some neighbours
    assert all(s.get(k) == before[s["t"]][k] for s in us for k in ("pz", "mz", "lz", "dz"))   # other scores do not move


def test_the_step_changes_no_score_when_nothing_is_blanked(monkeypatch):
    lines = []
    monkeypatch.setattr(F, "log", lambda m, *a, **k: lines.append(m))
    us = us_1124()
    F.add_percentiles(us)
    for s in us:
        s["qeq"] = 1e9
    us[0]["qz"] = -7                                                            # a marker: a re-rank would change it
    rec = F.us_neg_eq_step(us)
    assert rec == {"v": 1, "n": 0, "roe": [], "pbr": [], "pbr0": []} and us[0]["qz"] == -7
    assert len(lines) == 1 and lines[0].startswith("· 미국 자기자본 마이너스")


def test_the_daily_run_blanks_after_the_us_size_step_and_before_the_rewrite():
    src = read("fetch_data.py")
    m = src.index("\ndef main(")
    a = src.index('payload["usSize"] = ph.run("미국 회사 크기", us_size_step', m)
    b = src.index("payload[US_NEG_EQ_REC] = ph.run(\"미국 자기자본 마이너스\", us_neg_eq_step, us)", m)
    c = src.index("log(f\"✓ {OUT} 다시 저장 (미국 회사 크기 칸)", m)
    assert a < b < c and src.count("us_neg_eq_step, us)") == 1
    w = src.rindex("write_json(OUT, payload)", b, c)
    assert b < w < c
    assert US_NEG_IN_UNITS()


def US_NEG_IN_UNITS():
    return F.US_NEG_EQ_REC in F.UNITS and "자본(qeq)이 0 밑인 미국 회사의 ROE · PBR 을 비운 기록" in F.UNITS[F.US_NEG_EQ_REC]


def test_the_record_reaches_data_json_as_plain_numbers_and_text():
    rows = [co("COKE", -1.5e8, roe=90.0, pbr=None)]
    rec = F.us_neg_eq_blank(rows)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "data.json")
        F.write_json(p, {"stocks": rows, "usNegEq": rec})
        with open(p, encoding="utf-8") as f:
            got = json.load(f)
    assert got["usNegEq"] == {"v": 1, "n": 1, "roe": ["COKE"], "pbr": [], "pbr0": []}
    assert got["stocks"][0] == {"t": "COKE", "cls": "us", "etf": False, "qeq": -1.5e8, "pbr": None}


# ── 3. the gate: one warning-only row ────────────────────────────────────────────────────────
def gate(data):
    rep = V.Report()
    V.check_us_neg_eq(rep, data)
    rows = [r for r in rep.rows if r[0] == V.US_NEG_EQ_ROW]
    assert len(rows) == 1 and rep.failed == [] and len(rep.rows) == 1
    return rows[0][3], rows[0][1]


def test_the_gate_row_warns_for_what_is_left_and_never_fails():
    ok = {"stocks": [co("COKE", -1.0), co("AAPL", 1e9, roe=150.0, pbr=46.0), co("NOQ", None, roe=1.0)],
          "usNegEq": {"v": 1, "n": 1, "roe": ["COKE"], "pbr": [], "pbr0": []}}
    st, val = gate(ok)
    assert st == "PASS" and val.startswith("없음 (자본(qeq)이 있는 미국 회사 2곳 중 0 밑 1곳 · 이번 실행: 자본이 0 밑인 회사 1곳 · ROE 비움 1 (COKE)"), val
    left = {"stocks": [co("COKE", -1.0, roe=90.0), co("HPQ", -1.0, pbr=53.59), co("SPY", -1.0, roe=1.0, etf=True),
                       {"t": "005930", "cls": "kr", "qeq": -1.0, "roe": 9.0}]}
    st, val = gate(left)
    assert st == "WARN" and val.startswith("남은 칸 2 (2곳 · ") and val.endswith(": COKE.roe, HPQ.pbr"), val
    assert "기록 없음" in val
    st, val = gate({"stocks": [co("A", 1.0)]})                                  # a file from before usNegEq: no record, nothing left
    assert st == "PASS" and "기록 없음" in val
    st, val = gate({"stocks": [co("A", -1.0)], "usNegEq": {"v": 1, "n": "1", "roe": [], "pbr": [], "pbr0": []}})
    assert st == "WARN" and "기록 모양이 잘못됨" in val
    for bad in ({}, {"stocks": None}, None, {"stocks": "x"}):
        st, val = gate(bad)
        assert st == "WARN" and val.startswith("검사가 멈췄어요"), (bad, val)


def test_the_gate_runs_the_row_once_and_has_no_row_that_can_fail():
    src = read("validate_data.py")
    i = src.index("    check_us_neg_eq(rep, data)")
    assert src.count("    check_us_neg_eq(rep, data)") == 1 and src.count("def check_us_neg_eq(rep, data)") == 1
    assert src.index("    check_fund_book(rep, data, corp)") < i
    body = src[src.index("def check_us_neg_eq("):src.index("\ndef coverage(")]
    assert body.count("rep.add(") == 3 and body.count("rep.add(US_NEG_EQ_ROW, True,") == 3          # ok=True on every path


# ── 4. the app (run in Node, on the fixture data) ────────────────────────────────────────────
MODS = {"E": "src/v2/engine.js", "K": "src/v2/company.js", "CO": "src/v2/company.jsx", "CP": "src/copy/v2.js", "UI": "src/v2/ui.jsx",
        "Y": "src/v2/y2022.js", "CM": "src/v2/compare.jsx", "PK": "src/v2/pick.jsx", "RU": "src/v2/rules.js", "DY": "src/v2/daily.jsx"}
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-usnegeq-")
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
    "const { E, K, CO, CP, UI, Y, CM, PK, RU, DY } = B; const C2 = CP.C;\n"
    "console.warn = () => {}; console.info = () => {}; globalThis.fetch = async () => { throw new Error('offline'); };\n"
    "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
    "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\\n'));\n"
    "const count = (html, s) => text(html).split(s).length - 1;\n"
    "const ui = (html, name) => (html.match(new RegExp('data-ui-v2=\"' + name + '\"', 'g')) || []).length;\n"
    f"const DATA0 = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
    f"const CORP0 = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
    f"const MACRO = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'macro.json'))}, 'utf8'));\n"
    "const clone = (x) => JSON.parse(JSON.stringify(x));\n"
    "E.setDataShape(DATA0);\n"
    "const mk = (d, c) => ({ status: 'ok', data: d, corp: c, macro: MACRO, missing: [], fresh: { md: null, days: 0, stale: false },"
    " r2022: Y.R2022, byT: new Map(d.stocks.map((s) => [s.t, s])), coByT: new Map(c.companies.map((x) => [x.t, x])), preview: false });\n"
    "const STORE = { data: { decks: [], notes: {}, assume: {} }, writable: false };\n"
    "const NAV = { setTab() {}, more() {}, back() {}, onWhy() {} };\n"
    "const page = (L, code, ctab = null) => renderToStaticMarkup(h(UI.ModeContext.Provider, { value: { preview: false } },"
    " h(CO.Company, { load: L, store: STORE, setStoreData() {}, pad: 0, code, ctab, disc: { status: 'none' }, nav: NAV })));\n"
    "const tabs = (L, t) => ({ summary: page(L, t), earn: page(L, t, 'earn'), value: page(L, t, 'value'), more: page(L, t, 'value-more'),"
    " div: page(L, t, 'div') });\n"
    # the scene, picked by rule (no stock named): the first US company share by ticker with a ROE, a PBR, a 영업이익률 and a group
    "const U = DATA0.stocks.filter((s) => s.cls === 'us' && E.isStockLike(s) && E.hasGroup(s) && s.roe != null && s.pbr > 0 && s.opm != null)"
    ".map((s) => s.t).sort()[0];\n"
    "const scene = (f) => { const d = clone(DATA0), c = clone(CORP0); f(d.stocks.find((x) => x.t === U)); return mk(d, c); };\n"
    # as the daily run now writes it: ROE and PBR blanked, their scores gone, qeq kept
    "const NEG = (s) => { s.qeq = -5e8; s.roe = null; s.pbr = null; s.bps = null; delete s.qz; delete s.vz; };\n"
    # a file from before this run: PBR blank (Yahoo sends none), ROE still there
    "const OLD = (s) => { s.qeq = -5e8; s.pbr = null; s.bps = null; delete s.vz; };\n"
    "const S = (L) => L.byT.get(U);\n"
)


def run(body):
    code = HARNESS + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    try:
        r = subprocess.run([NODE, path], cwd=bundle_dir(), capture_output=True, text=True, timeout=300)
    finally:
        os.unlink(path)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


@node
def test_the_lines_are_jacks():
    got = run("out = [C2.co.tiles.roePbrNeg, C2.co.tiles.pbrNeg, C2.daily.negEqRoe, typeof U];")
    assert got == [BOTH, PBR_NEG, Q8, "string"]


@node
def test_which_case_reads_from_the_data():
    got = run("""
      const f = (g) => K.usNegEqOf(S(scene(g)));
      out = { neg: f(NEG), old: f(OLD), plain: f(() => {}), zero: f((s) => { NEG(s); s.qeq = 0; }), pos: f((s) => { NEG(s); s.qeq = 5e8; }),
        noQ: f((s) => { NEG(s); delete s.qeq; }), pbrLeft: f((s) => { NEG(s); s.pbr = 2.0; }),
        pbr0: f((s) => { NEG(s); s.pbrZero = true; }), fcur: f((s) => { NEG(s); s.fcur = 'JPY'; s.per = null; s.dy = null; }),
        fgn: f((s) => { NEG(s); s.fgnCut = { pbr: 'nocompare' }; }), etf: f((s) => { NEG(s); s.etf = true; }),
        kr: K.usNegEqOf({ ...S(scene(NEG)), cls: 'kr' }), none: K.usNegEqOf(null) };""")
    assert got["neg"] == "both" and got["old"] == "pbr"
    for k in ("plain", "zero", "pos", "noQ", "pbrLeft", "pbr0", "fcur", "fgn", "etf", "kr", "none"):
        assert got[k] is None, (k, got[k])


@node
def test_the_company_page_says_it_once_in_each_place_and_never_with_pbr_neg():
    got = run("""
      const one = (g) => { const T = tabs(scene(g), U);
        const per = (h) => [count(h, C2.co.tiles.roePbrNeg), count(h, C2.co.tiles.pbrNeg)];
        return { summary: [ui(T.summary, 'tile-roe-pbr-neg'), ui(T.summary, 'tile-pbr-neg'), ...per(T.summary)],
          earn: [ui(T.earn, 'co-earn-us-negeq'), ...per(T.earn), count(T.earn, '받지 못해')],
          value: [ui(T.value, 'co-roe-pbr-neg'), ui(T.value, 'co-pbr-neg'), ...per(T.value)],
          more: [ui(T.more, 'co-value-more-negeq'), ui(T.more, 'co-ratios'), ...per(T.more)], div: per(T.div) }; };
      out = { neg: one(NEG), old: one(OLD), plain: one(() => {}), pos: one((s) => { NEG(s); s.qeq = 5e8; }),
        yno: one((s) => { NEG(s); s.yNo = ['roe']; }) };""")
    n = got["neg"]
    assert n["summary"] == [1, 0, 1, 0], n                                      # the 가치 tile, once
    assert n["earn"] == [1, 1, 0, 0], n                                         # in ROE's place, never "받지 못해"
    assert n["value"] == [1, 0, 1, 0], n
    assert n["more"] == [1, 1, 1, 0], n                                         # once in the ratios card
    assert n["div"] == [0, 0], n
    o = got["old"]                                                              # only the PBR blank: pbrNeg, as before
    assert o["summary"] == [0, 1, 0, 1] and o["value"] == [0, 1, 0, 1], o
    assert o["earn"][:3] == [0, 0, 0] and o["more"][0] == 0 and o["more"][2:] == [0, 0], o
    for k in ("plain", "pos"):
        g = got[k]
        assert g["summary"][:4] == [0, 0, 0, 0] and g["earn"][:3] == [0, 0, 0] and g["value"][:4] == [0, 0, 0, 0], (k, g)
        assert g["more"][0] == 0 and g["more"][2:] == [0, 0], (k, g)
    assert got["yno"]["earn"] == [1, 1, 0, 0], got["yno"]                       # Yahoo sent nothing too: still the equity line only


@node
def test_the_fit_card_counts_both_rows_as_explained_by_the_tile():
    got = run("""
      const one = (g) => { const L = scene(g); return [...CO.pageSaidRows(L, S(L))].sort(); };
      out = { neg: one(NEG), old: one(OLD), plain: one(() => {}) };""")
    assert got["neg"] == ["profit", "value"], got
    assert got["old"] == ["value"] and got["plain"] == [], got


@node
def test_the_pick_receipt_and_compare_cell_say_it_once():
    got = run("""
      const rec = (g) => { const L = scene(g); const h = renderToStaticMarkup(h0(L)); return [ui(h, 'receipt-negeq'), count(h, C2.co.tiles.roePbrNeg),
        count(h, C2.co.tiles.pbrNeg)]; };
      const h0 = (L) => h(PK.Receipts, { s: S(L), co: null, c: { total: null, scores: {} }, st: { points: {} }, load: L });
      const cmp = (g) => { const L = scene(g); const ctx = { stocks: L.data.stocks, points: null, names: null, load: L, groups: null, row: null };
        const c = CM.compareCells(S(L), null, ctx).pbr; return [c.text, c.note, c.data && c.data.neg || null]; };
      out = { rec: { neg: rec(NEG), old: rec(OLD), plain: rec(() => {}), pos: rec((s) => { NEG(s); s.qeq = 5e8; }) },
        cmp: { neg: cmp(NEG), old: cmp(OLD), plain: cmp(() => {}), pos: cmp((s) => { NEG(s); s.qeq = 5e8; }) }, na: C2.co.tiles.na };""")
    assert got["rec"]["neg"] == [1, 1, 0], got
    for k in ("old", "plain", "pos"):
        assert got["rec"][k] == [0, 0, 0], (k, got["rec"][k])
    na = got["na"]
    assert got["cmp"]["neg"] == [na, BOTH, "both"] and got["cmp"]["old"] == [na, PBR_NEG, "pbr"], got["cmp"]
    assert got["cmp"]["pos"] == [na, None, None] and got["cmp"]["plain"][1] is None and got["cmp"]["plain"][0] != na, got["cmp"]


@node
def test_the_daily_check_says_jacks_line_only_where_the_equity_is_below_zero():
    got = run("""
      const rules = [{ id: 'roeFloor', kind: 'keep', check: 'checked', input: 'roe', floor: 5 }];
      const one = (g) => { const L = scene(g);
        const ctx = { byT: L.byT, coByT: L.coByT, pxDate: L.data.pxDate, usPxDate: L.data.usPxDate };
        const x = RU.evaluateHolding({ t: U, nk: U, cls: 'us', rules }, { holdings: [] }, ctx, { ok: false, missing: [] }, 10);
        const names = new Map();
        const html = renderToStaticMarkup(h(DY.HoldingRules, { x, names })) + renderToStaticMarkup(h(DY.StatusLines, { x, names, onConfirm() {} }));
        return { status: x.status, reasons: x.reasons.map((r) => [r.code, r.rule, !!r.negEq]),
          views: x.reasons.map((r) => DY.reasonView(r, x, names)).filter(Boolean).map((v) => v.pieces.join(' ')),
          line: count(html, C2.daily.negEqRoe), missing: count(html, '받지 못해') }; };
      out = { neg: one(NEG), noRoe: one((s) => { s.roe = null; s.qeq = 5e8; }), noQ: one((s) => { s.roe = null; delete s.qeq; }),
        ok: one((s) => { s.qeq = -5e8; s.roe = 12.0; }) };""")
    n = got["neg"]
    assert n["status"] == "check" and n["reasons"] == [["missing", "roeFloor", True]] and n["views"] == [Q8], n
    assert n["line"] >= 1 and n["missing"] == 0, n
    for k in ("noRoe", "noQ"):                                                  # a ROE that did not arrive: the old line, as before
        g = got[k]
        assert g["reasons"] == [["missing", "roeFloor", False]] and g["line"] == 0 and g["missing"] >= 1, (k, g)
        assert len(g["views"]) == 1 and "받지 못해" in g["views"][0], (k, g)
    assert got["ok"]["reasons"] == [] or all(not r[2] for r in got["ok"]["reasons"]), got["ok"]   # a ROE in the data: checked as usual


@pytest.mark.parametrize("built", ["app.html", "app-preview.html"])
def test_the_built_app_has_each_line_once(built):
    html = read(built)
    assert html.count(BOTH) == 1 and html.count(Q8) == 1 and html.count(PBR_NEG) == 1, built
