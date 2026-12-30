# -*- coding: utf-8 -*-
"""US companies whose equity is below zero: the 차입금 비율 too, and the old app's line (Jack, 2026-12-30, his answer 1).

Jack, 12-30, verbatim: "Yes to all of it, including DVA's debt ratio and the old app's 45 pages. Use line 10b below for the debt ratio,
so DVA never shows a bare "–"." Line 10b ("Debt ratio, equity below zero"): 「주주 몫의 순자산이 마이너스라 차입금 비율을 계산하지 않았어요.」
His general rule: "If a line isn't true for a case, don't show it there: send back the fact."

- The daily run (fetch_data.us_neg_eq_blank, inside us_neg_eq_step) blanks the US 차입금 비율 (data.json debt, Yahoo debtToEquity) on the
  rows whose ROE and PBR it blanks (validate_data.us_neg_eq_of: a US company share, qeq a finite number below 0, no Yahoo PBR above 0;
  HPQ's shape, a PBR above 0, is left alone). The record usNegEq gets "debt" (the tickers) only when it blanked one; the log line gets a
  「차입금 비율 비움 n (tickers)」 part then. The debt figure is not an input of the factor scores, so a debt-only blank ranks nothing again.
  A stop puts the debt back with the rest. The gate's warning-only row now also names a debt left on such a row (still never fails).
- The 2.0 app shows line 10b (co.tiles.debtNeg) where the US 차입금 비율 is blank and the equity is below zero by that rule
  (company.js usDebtNegEqOf): 포트폴리오 만들기's 후보 receipt, in the 차입금 비율 row's place, and the 8-card sheet, under its rows when its
  재무 안정 row reads "–" (that row then does not count for the sheet's general dash line). Never for a financial company (해당 없음), a
  Korean company, an ETF or fund, a figure that is there, or HPQ's shape; never with the question-4 line 「차입금 비율 자료를 받지 못해 비워
  두었어요.」 (that one is never for equity below zero). On 요약's 내 기준 card too, when a deck puts 재무 안정 on it (review round 3, S1);
  not on the company page's tabs.
- The old app (예전 뱁새, baepsae.html) shows the 12-16 line 「주주 몫의 순자산이 마이너스라 ROE와 PBR을 계산하지 않았어요.」 under the tiles of
  an opened US company in 종목 고르기 when its equity is below zero by the same rule and its ROE and PBR are both blank (data.js
  mergeStocks negEq, fixnote.jsx NegEqLine): once, Korean screen only, not in 간단 mode, never for a Korean company, a fund, HPQ's shape,
  a ROE that is there, or a PBR the user typed in.
Fixture data only: the 2.0 scenes pick their companies by rule; the old app's rows are made up here.
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import test_us_neg_eq as T  # noqa: E402  (its fixture-data Node harness and its pipeline fixtures)
from copytrace import chat_approved  # noqa: E402

LINE_10B = "주주 몫의 순자산이 마이너스라 차입금 비율을 계산하지 않았어요."     # Jack, 2026-12-30 (answer 1, line 10b), verbatim
BOTH = T.BOTH                                                                   # Jack, 2026-12-16 (answer H), verbatim
DEBT_Q4 = "차입금 비율 자료를 받지 못해 비워 두었어요."                          # Jack, 2026-12-23 (question 4), unchanged
read, node, co = T.read, T.node, T.co


# ── 1. the pipeline ───────────────────────────────────────────────────────────────────────────
def test_the_blank_clears_the_debt_ratio_on_the_same_rows_only():
    rows = [co("DVA", -5.91e8, roe=96.8, debt=1189.6, qeqD="2026-09-30"),          # 12-30: DVA's shape (ROE and the debt ratio shown)
            co("NODEBT", -3e8, yNo=["roe"]),                                     # Yahoo sent no ratio (the other 45 on 12-30): nothing to blank
            co("FIN", -2e8, ind="finance", debt=50.0),                           # the rule has no industry test (the app's 재무 안정 is 해당 없음)
            co("HPQ", -9.2e7, pbr=55.11, debt=1975.9),                           # #289 B1: a PBR above 0, qeq a quarter old: left alone
            co("POS", 5e8, debt=80.0), co("ZERO", 0, debt=10.0), co("NONE", None, debt=10.0), co("NAN", float("nan"), debt=10.0),
            {"t": "SPY", "cls": "us", "etf": True, "qeq": -1.0, "debt": 10.0},
            {"t": "379800", "cls": "us", "fund": True, "qeq": -1.0, "debt": 10.0},
            {"t": "005930", "cls": "kr", "etf": False, "qeq": -1.0, "debt": 25.0, "roe": 9.0}]
    keep = copy.deepcopy(rows)
    rec = F.us_neg_eq_blank(rows)
    assert rec == {"v": 1, "n": 3, "roe": ["DVA"], "pbr": [], "pbr0": [], "kept": ["HPQ"], "debt": ["DVA", "FIN"]}
    assert rows[0] == {"t": "DVA", "cls": "us", "etf": False, "qeq": -5.91e8, "qeqD": "2026-09-30"}       # qeq stays; no yNo mark added
    assert rows[1] == keep[1] and rows[2] == {k: v for k, v in keep[2].items() if k != "debt"}
    for i in range(3, len(rows)):
        if i == 7:
            assert rows[i]["debt"] == 10.0
        else:
            assert rows[i] == keep[i], (i, rows[i])
    again = F.us_neg_eq_blank(rows)
    assert "debt" not in again and again == {"v": 1, "n": 3, "roe": [], "pbr": [], "pbr0": [], "kept": ["HPQ"]}   # a second pass: nothing left


def test_the_record_has_no_debt_key_when_no_debt_was_blanked():
    for rows in ([], [co("A", -1.0, roe=5.0)], [co("HPQ", -1.0, pbr=2.0, debt=9.0)], [co("B", 1.0, debt=9.0)]):
        assert "debt" not in F.us_neg_eq_blank(rows), rows


def test_the_pipeline_and_the_gate_share_the_extra_field():
    assert F.US_NEG_EQ_ALSO is V.US_NEG_EQ_ALSO and V.US_NEG_EQ_ALSO == ("debt",)
    assert "debt" in F.US_NEG_EQ_TOUCH and all(k in F.US_NEG_EQ_TOUCH for k in ("roe", "pbr", "pbrZero", *F.FACTOR_KEYS))
    u = F.UNITS[F.US_NEG_EQ_REC]
    assert "차입금 비율 (debt) 도 비워요" in u and "지운 회사가 있을 때만 있는 칸" in u


def test_the_log_line_names_the_debt_part_only_when_one_was_blanked():
    rows = [co("COKE", -1.0, roe=90.0), co("DVA", -1.0, roe=96.8, debt=1189.6), co("Z0", -1.0, pbr=0.0), co("HPQ", -1.0, pbr=53.59, debt=1975.9)]
    line = F.us_neg_eq_line(F.us_neg_eq_blank(rows), rows)
    assert line == ("· 미국 자기자본 마이너스 (최근 분기 qeq < 0 · 자본이 있는 회사 4곳 중 3곳 · PBR 이 0 보다 커서 뺀 회사 1 (HPQ)): ROE 비움 2 "
                    "(COKE, DVA) · PBR 비움 1 (Z0) · 차입금 비율 비움 1 (DVA) · 이미 비어 있던 ROE 1 · PBR 2 — 앱은 qeq 로 까닭 줄을 보여요"), line
    r0 = [co("Z", -1.0, pbrZero=True, debt=5.0)]
    assert " · PBR 0 표시 비움 1 (Z) · 차입금 비율 비움 1 (Z) · " in F.us_neg_eq_line(F.us_neg_eq_blank(r0), r0)
    r1 = [co("N", -1.0, roe=5.0)]
    assert "차입금 비율" not in F.us_neg_eq_line(F.us_neg_eq_blank(r1), r1)


def _pool(monkeypatch, neg=None):
    """The 11-24 US pool with its scores; neg: a ticker whose ROE and PBR are blank before it is ranked (as a later run finds it)."""
    monkeypatch.setattr(F, "log", lambda *a, **k: None)
    us = T.us_1124()
    for s in us:
        s["qeq"] = 1e9
        s["debt"] = 40.0
        if s["t"] == neg:
            s["qeq"] = -1.0
            s.pop("roe", None)
            s.pop("pbr", None)
    F.add_percentiles(us)
    return us


def test_a_debt_only_blank_ranks_nothing_again(monkeypatch):
    t = sorted(s["t"] for s in T.us_1124() if not s.get("etf"))[0]
    us = _pool(monkeypatch, neg=t)                                              # as the run finds it: no ROE, no PBR, a debt ratio
    row = next(s for s in us if s["t"] == t)
    before = {s["t"]: {k: s.get(k) for k in F.FACTOR_KEYS} for s in us}
    calls = []
    monkeypatch.setattr(F, "add_percentiles", lambda rows: calls.append(len(rows)))
    rec = F.us_neg_eq_step(us)
    assert rec["debt"] == [t] and rec["roe"] == [] and rec["pbr"] == [] and calls == []          # not ranked again
    assert "debt" not in row and row["qeq"] == -1.0
    assert all({k: s.get(k) for k in F.FACTOR_KEYS} == before[s["t"]] for s in us)
    assert V.factor_score_diffs({"stocks": us}) == []                           # the gate's own re-rank agrees with every score


def test_a_step_that_stops_puts_the_debt_ratio_back(monkeypatch):
    lines = []
    us = _pool(monkeypatch)
    monkeypatch.setattr(F, "log", lambda m, *a, **k: lines.append(m))
    t = sorted(s["t"] for s in us if not s.get("etf") and s.get("roe") is not None)[0]
    row = next(s for s in us if s["t"] == t)
    row["qeq"], row["debt"] = -1.0, 1189.6
    row.pop("pbr", None)
    first = copy.deepcopy(us)

    def boom(rows):
        raise RuntimeError("add_percentiles stopped")
    monkeypatch.setattr(F, "add_percentiles", boom)
    with pytest.raises(RuntimeError):
        F.us_neg_eq_step(us)
    assert us == first and row["debt"] == 1189.6                                # the debt ratio, ROE and every score are back
    assert lines[-1].startswith("  !! 미국 자기자본 마이너스 단계가 멈춰서 (RuntimeError) 미국 행 ") and "차입금 비율" in lines[-1]


def test_the_zero_debt_step_after_it_never_writes_0_on_a_blanked_row():
    rows = [co("DVA", -5.9e8, roe=96.8, debt=1189.6, price=10.0, ind="health")]
    F.us_neg_eq_blank(rows)
    res = F.us_debt_zero_fill(rows, ["DVA"])                                    # even if Yahoo had said total debt 0
    assert "debt" not in rows[0] and res["shown"] == []


# ── 2. the gate: the same warning-only row ────────────────────────────────────────────────────
def gate(data):
    rep = V.Report()
    V.check_us_neg_eq(rep, data)
    rows = [r for r in rep.rows if r[0] == V.US_NEG_EQ_ROW]
    assert len(rows) == 1 and rep.failed == [] and len(rep.rows) == 1
    return rows[0][3], rows[0][1]


def test_the_gate_row_names_the_debt_ratio_and_still_only_warns():
    assert "차입금 비율" in V.US_NEG_EQ_ROW and V.US_NEG_EQ_ROW.endswith("(data.json · 경고만)")
    left = {"stocks": [co("DVA", -1.0, debt=1189.6), co("HPQ", -1.0, pbr=55.11, debt=1975.9), co("OK", 1.0, debt=30.0),
                       {"t": "005930", "cls": "kr", "qeq": -1.0, "debt": 25.0}, {"t": "SPY", "cls": "us", "etf": True, "qeq": -1.0, "debt": 1.0}]}
    st, val = gate(left)
    assert st == "WARN" and val.startswith("남은 칸 1 (1곳 · ") and val.endswith(": DVA.debt"), val          # HPQ's ratio is not left
    rec = {"v": 1, "n": 1, "roe": ["DVA"], "pbr": [], "pbr0": [], "kept": ["HPQ"], "debt": ["DVA"]}
    st, val = gate({"stocks": [co("DVA", -1.0), co("HPQ", -1.0, pbr=55.11, debt=1975.9)], "usNegEq": rec})
    assert st == "PASS" and "· ROE 비움 1 (DVA) · PBR 비움 0 · 차입금 비율 비움 1 (DVA) · PBR 이 0 보다 커서 뺀 회사 1 (HPQ)" in val, val
    for bad in ([], "DVA", [""], [1], None):
        st, val = gate({"stocks": [co("A", -1.0)], "usNegEq": {**rec, "debt": bad}})
        assert st == "WARN" and "기록 모양이 잘못됨" in val, (bad, val)
    st, val = gate({"stocks": [co("A", -1.0)], "usNegEq": {k: v for k, v in rec.items() if k != "debt"}})
    assert st == "PASS" and "차입금 비율 비움" not in val, val                    # no debt key: none blanked (the usual day)


# ── 3. the 2.0 app (run in Node, on the fixture data) ─────────────────────────────────────────
MODS = {**T.MODS, "FX": "src/v2/fixnote.jsx", "D": "src/data.js", "OF": "src/fixnote.jsx", "DT": "src/detail.jsx"}
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-negeqdebt-")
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


# DU: the first US company share (by ticker) in the ranked universe, with a group, not a financial company, with a debt ratio, a ROE and a
# PBR above 0. FINU: the first financial one with a debt ratio. NEGD: as the daily run now writes it (ROE, PBR and the debt ratio blanked,
# their scores gone, qeq kept). BEFORE: a file from before this change (ROE and PBR blank, the debt ratio still there: DVA on 12-30).
# HPQ: qeq below zero but a PBR above 0 (left alone by the rule), its ratio missing.
SCENE = (
    "const { FX, D, OF, DT } = B;\n"
    "const DU = DATA0.stocks.filter((s) => s.cls === 'us' && E.isStockLike(s) && E.inUniverse(s) && E.hasGroup(s) && !E.isFin(s)"
    " && s.debt != null && s.roe != null && s.pbr > 0).map((s) => s.t).sort()[0];\n"
    "const FINU = DATA0.stocks.filter((s) => s.cls === 'us' && E.isStockLike(s) && E.inUniverse(s) && E.isFin(s) && s.debt != null)"
    ".map((s) => s.t).sort()[0];\n"
    "const at = (t, f, g = () => {}) => { const d = clone(DATA0), c = clone(CORP0); f(d.stocks.find((x) => x.t === t)); g(d); const L = mk(d, c);"
    " E.setDataShape(L.data); return L; };\n"
    "const NEGD = (s) => { s.qeq = -5e8; s.roe = null; s.pbr = null; s.bps = null; s.debt = null; delete s.qz; delete s.vz; };\n"
    "const BEFORE = (s) => { s.qeq = -5e8; s.roe = null; s.pbr = null; s.bps = null; delete s.qz; delete s.vz; };\n"
    "const HPQ = (s) => { s.qeq = -9.2e7; s.roe = null; s.debt = null; };\n"
    "const RC = (L, t) => renderToStaticMarkup(h(PK.Receipts, { s: L.byT.get(t), co: L.coByT.get(t) || null, c: { total: null, scores: {} },"
    " st: { points: {} }, load: L }));\n"
    f"const TEN = {json.dumps(LINE_10B, ensure_ascii=False)}, Q4 = {json.dumps(DEBT_Q4, ensure_ascii=False)};\n"
)


def run(body):
    code = T.HARNESS + SCENE + "let out;\n" + body + "\nE.setDataShape(DATA0);\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    try:
        r = subprocess.run([T.NODE, path], cwd=bundle_dir(), capture_output=True, text=True, timeout=300)
    finally:
        os.unlink(path)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


@node
def test_the_line_is_jacks_and_recorded():
    got = run("out = [C2.co.tiles.debtNeg, typeof DU, typeof FINU];")
    assert got == [LINE_10B, "string", "string"]
    assert chat_approved()["co.tiles.debtNeg"] == LINE_10B
    doc = read("docs/tasks/v18.3-approved-in-chat.md")
    row = [x for x in doc.splitlines() if x.startswith("| `co.tiles.debtNeg` |")]
    assert len(row) == 1 and row[0].split("|")[3].strip().startswith("Jack, 2026-12-30") and "line 10b" in row[0]
    src = read("src/copy/v2.js")
    assert src.count(json.dumps(LINE_10B, ensure_ascii=False)) == 1
    line = next(x for x in src.splitlines() if json.dumps(LINE_10B, ensure_ascii=False) in x)
    assert line.rstrip().endswith("// chat (Jack, 2026-12-30, answer 10b)"), line


@node
def test_which_case_reads_from_the_data():
    got = run("""
      const f = (t, g, h2) => K.usDebtNegEqOf(at(t, g, h2).byT.get(t));
      out = { neg: f(DU, NEGD), before: f(DU, BEFORE), hpq: f(DU, HPQ), plain: f(DU, () => {}),
        pos: f(DU, (s) => { NEGD(s); s.qeq = 5e8; }), zero: f(DU, (s) => { NEGD(s); s.qeq = 0; }), noQ: f(DU, (s) => { NEGD(s); delete s.qeq; }),
        str: f(DU, (s) => { NEGD(s); s.qeq = '-5'; }), pbr0: f(DU, (s) => { NEGD(s); s.pbr = 0; }),
        fin: f(FINU, NEGD), etf: f(DU, (s) => { NEGD(s); s.etf = true; }), fund: f(DU, (s) => { NEGD(s); s.fund = true; }),
        kr: K.usDebtNegEqOf({ ...at(DU, NEGD).byT.get(DU), cls: 'kr' }), none: K.usDebtNegEqOf(null),
        yno: f(DU, (s) => { NEGD(s); s.yNo = ['debt']; }, (d) => { d.usYNoDebt = { v: 1, zero: 0, unknown: 0 }; }),
        q4: (() => { const L = at(DU, (s) => { NEGD(s); s.yNo = ['debt']; }, (d) => { d.usYNoDebt = { v: 1, zero: 0, unknown: 0 }; });
          return [K.usDebtNoOf(L.byT.get(DU)), FX.usDebtNoText(L.byT.get(DU)), FX.usDebtNegEqText(L.byT.get(DU))]; })() };""")
    assert got["neg"] is True and got["pbr0"] is True and got["yno"] is True
    for k in ("before", "hpq", "plain", "pos", "zero", "noQ", "str", "fin", "etf", "fund", "kr", "none"):
        assert got[k] is False, (k, got[k])
    assert got["q4"] == [False, None, LINE_10B]                                 # equity below zero: never the question-4 line, 10b instead


@node
def test_the_receipt_says_it_once_in_the_debt_rows_place():
    got = run("""
      const one = (L, t) => { const html = RC(L, t), x = text(html);
        return { ten: [ui(html, 'receipt-debt-us-negeq'), count(html, TEN)], row: ui(html, 'debt-us'), q4: [ui(html, 'receipt-debt-us-yno'), count(html, Q4)],
          both: [ui(html, 'receipt-negeq'), count(html, C2.co.tiles.roePbrNeg)], order: html.indexOf('receipt-negeq') < html.indexOf('receipt-debt-us-negeq'),
          nan: /NaN/.test(html) }; };
      const yno = (s) => { NEGD(s); s.yNo = ['debt']; }, rule = (d) => { d.usYNoDebt = { v: 1, zero: 0, unknown: 0 }; };
      out = { neg: one(at(DU, NEGD), DU), yno: one(at(DU, yno, rule), DU), before: one(at(DU, BEFORE), DU), hpq: one(at(DU, HPQ), DU),
        fin: one(at(FINU, NEGD), FINU), pos: one(at(DU, (s) => { NEGD(s); s.qeq = 5e8; }), DU), plain: one(at(DU, () => {}), DU) };""")
    for k in ("neg", "yno"):
        g = got[k]
        assert g["ten"] == [1, 1] and g["row"] == 0 and g["q4"] == [0, 0] and g["both"] == [1, 1] and g["order"] and not g["nan"], (k, g)
    b = got["before"]
    assert b["ten"] == [0, 0] and b["row"] == 1 and b["both"] == [1, 1], b      # the figure is there (DVA on 12-30): the row, no line
    for k in ("hpq", "fin", "pos", "plain"):
        assert got[k]["ten"] == [0, 0], (k, got[k])
    assert got["fin"]["row"] == 0 and got["pos"]["row"] == 0                    # blank and not below zero: no row and no line, as before


@node
def test_the_sheet_says_it_when_its_stable_row_is_blank_for_that_reason():
    got = run("""
      const one = (L, t, sc = 'market') => { const s = L.byT.get(t), st = L.data.stocks, rows = K.cardRanks(s, st, sc).rows;
        const fit = FX.usDebtFitText(s, rows, st), stable = rows.filter((r) => r.id === 'stable');
        const html = renderToStaticMarkup(h(FX.UsDebtFitNote, { s, rows, stocks: st }));
        return { fit, blank: stable.length === 1 && stable[0].blank === true, ui: [ui(html, 'co-fit-debt-negeq'), ui(html, 'co-fit-debt-yno'), count(html, TEN)],
          dashStable: CO.fitDashShown(s, L.coByT.get(t) || null, stable, fit ? new Set(['stable']) : null), dashBare: CO.fitDashShown(s, L.coByT.get(t) || null, stable) }; };
      const L = at(DU, NEGD);
      out = { neg: one(L, DU), ind: one(L, DU, 'ind'), before: one(at(DU, BEFORE), DU), hpq: one(at(DU, HPQ), DU), fin: one(at(FINU, NEGD), FINU),
        out: FX.usDebtFitText({ ...L.byT.get(DU), t: 'ZZZQ' }, K.cardRanks(L.byT.get(DU), L.data.stocks, 'market').rows, L.data.stocks),
        noStocks: FX.usDebtFitText(L.byT.get(DU), K.cardRanks(L.byT.get(DU), L.data.stocks, 'market').rows, null),
        yno: one(at(DU, (s) => { NEGD(s); s.yNo = ['debt']; }, (d) => { d.usYNoDebt = { v: 1, zero: 0, unknown: 0 }; }), DU) };""")
    for k in ("neg", "yno"):
        g = got[k]
        assert g["fit"] == LINE_10B and g["blank"] is True and g["ui"] == [1, 0, 1], (k, g)
        assert g["dashStable"] is False and g["dashBare"] is True, (k, g)      # the row counts as explained for the general dash line
    i = got["ind"]
    assert (i["fit"] == LINE_10B) == i["blank"] and i["fit"] in (LINE_10B, None)
    for k in ("before", "hpq", "fin"):
        assert got[k]["fit"] is None and got[k]["ui"] == [0, 0, 0], (k, got[k])
    assert got["before"]["blank"] is False and got["fin"]["blank"] is False     # the figure is there · 해당 없음, not "–"
    assert got["out"] is None and got["noStocks"] is None


def test_the_sheet_and_the_card_wire_it_once_each():
    fit = read("src/v2/company.jsx").split("function Fit(", 1)[1].split("\n}\n", 1)[0]
    card, sheet = fit.split("<BottomSheet", 1)
    assert sheet.count("<UsDebtFitNote s={s} rows={cur.rows} stocks={load.data.stocks} />") == 1
    assert sheet.count("usDebtFitText(s, cur.rows, load.data.stocks) ? new Set([\"stable\"]) : null") == 1
    # review round 3, S1 (Jack 12-30, answer 1: "so DVA never shows a bare –"): line 10b on the card too, for its 재무 안정 row only;
    # the question-4 line (UsDebtFitNote's other reason) stays on the sheet only, as before
    assert "UsDebtFitNote" not in card and card.count('data-ui-v2="co-fit-debt-negeq"') == 1
    assert card.count("usDebtNegEqRowsBlank(s, mk.rows.filter((r) => mine.ids.includes(r.id)), load.data.stocks) ? usDebtNegEqText(s) : null") == 1
    assert card.count('if (debtNegCard) ids.add("stable");') == 1
    assert card.index('data-ui-v2="co-fit-debt-negeq"') < card.index('data-ui-v2="co-fit-dash"')
    fx = read("src/v2/fixnote.jsx")
    assert 'data-ui-v2={k === "negeq" ? "co-fit-debt-negeq" : "co-fit-debt-yno"}' in fx
    pick = read("src/v2/pick.jsx")
    assert pick.count('data-ui-v2="receipt-debt-us-negeq"') == 1
    assert pick.index('data-ui-v2="receipt-debt-us-yno"') < pick.index('data-ui-v2="receipt-debt-us-negeq"') < pick.index('<Row id="growth"')


@node
def test_the_company_page_tabs_and_a_korean_page_never_show_it():
    got = run("""
      const T = tabs(at(U, NEGD), U);
      const kr = at('005930', (s) => { s.qeq = -5e8; s.debt = null; s.pbr = null; s.roe = null; });
      const ks = kr.byT.get('005930');
      out = { tabs: Object.fromEntries(Object.entries(T).map(([k, v]) => [k, [count(v, TEN), ui(v, 'co-fit-debt-negeq') + ui(v, 'receipt-debt-us-negeq')]])),
        summaryBoth: count(T.summary, C2.co.tiles.roePbrNeg),
        kr: [K.usDebtNegEqOf(ks), FX.usDebtNegEqText(ks), count(RC(kr, '005930'), TEN), FX.usDebtFitText(ks, K.cardRanks(ks, kr.data.stocks, 'market').rows, kr.data.stocks)] };""")
    for k, v in got["tabs"].items():
        assert v == [0, 0], (k, v)                                              # no deck: the card shows 가치 · 배당, so no 10b anywhere
    assert got["summaryBoth"] == 1                                              # the 12-16 line stays once on the 가치 tile
    assert got["kr"] == [False, None, 0, None]


@node
def test_the_summary_card_says_it_when_its_stable_row_is_blank_for_that_reason():
    # review round 3, S1 (Jack 12-30, answer 1): a deck that picks 재무 안정 puts that row on the 요약 card; for a company whose debt
    # ratio is blank because its equity is below zero, line 10b shows once there, and the general dash line no longer counts that row
    got = run("""
      const st = (points) => ({ data: { decks: [{ settings: { points } }], notes: {}, assume: {} }, writable: false });
      const sum = (L, t, store) => renderToStaticMarkup(h(UI.ModeContext.Provider, { value: { preview: false } },
        h(CO.Company, { load: L, store, setStoreData() {}, pad: 0, code: t, ctab: null, disc: { status: 'none' }, nav: NAV })));
      const one = (L, t, points) => { const html = sum(L, t, st(points)), f = html.indexOf('data-ui-v2="co-fit"');
        return { ten: [ui(html, 'co-fit-debt-negeq'), count(html, TEN)], dash: ui(html, 'co-fit-dash'), q4: [ui(html, 'co-fit-debt-yno'), count(html, Q4)],
          inCard: f >= 0 && html.indexOf('data-ui-v2="co-fit-debt-negeq"') > f, nan: /NaN/.test(html) }; };
      const L = at(DU, NEGD);
      out = { stable: one(L, DU, { stable: 1 }), both: one(L, DU, { stable: 1, profit: 1 }), other: one(L, DU, { value: 1, div: 1 }),
        before: one(at(DU, BEFORE), DU, { stable: 1 }), hpq: one(at(DU, HPQ), DU, { stable: 1 }), fin: one(at(FINU, NEGD), FINU, { stable: 1 }),
        yno: one(at(DU, (s) => { NEGD(s); s.qeq = 5e8; s.yNo = ['debt']; }, (d) => { d.usYNoDebt = { v: 1, zero: 0, unknown: 0 }; }), DU, { stable: 1 }) };""")
    for k in ("stable", "both"):
        g = got[k]
        assert g["ten"] == [1, 1] and g["inCard"] and g["q4"] == [0, 0] and not g["nan"], (k, g)
    assert got["stable"]["dash"] == 0, got["stable"]                            # its only "–" row is explained by 10b
    o = got["other"]
    assert o["ten"] == [0, 0] and not o["nan"], o                               # 재무 안정 not on the card: no 10b
    for k in ("before", "hpq", "fin"):
        assert got[k]["ten"] == [0, 0], (k, got[k])                             # the figure is there, left alone, or 해당 없음
    y = got["yno"]
    assert y["ten"] == [0, 0] and y["q4"][0] == 0, y                            # question 4's line stays on the sheet only


@pytest.mark.parametrize("built", ["app.html", "app-preview.html"])
def test_the_built_app_has_the_line_once(built):
    html = read(built)
    assert html.count(LINE_10B) == 1 and html.count(BOTH) == 1, built
    assert "receipt-debt-us-negeq" in html and "co-fit-debt-negeq" in html


# ── 4. the old app (예전 뱁새): 종목 고르기's opened company ───────────────────────────────────
LIVE = [
    {"t": "ZNEG", "nk": "ZNEG", "ne": "ZNEG", "cls": "us", "ccy": "USD", "fxu": True, "s": "elec", "etf": False, "price": 100.0, "beta": 1.0,
     "vol": 30, "per": 20.0, "pbr": None, "roe": None, "debt": None, "dy": 1.0, "qeq": -5e8, "mz": 50},
    {"t": "ZOLD", "nk": "ZOLD", "ne": "ZOLD", "cls": "us", "ccy": "USD", "fxu": True, "s": "elec", "etf": False, "price": 100.0, "beta": 1.0,
     "vol": 30, "per": 20.0, "pbr": None, "roe": 90.0, "debt": None, "dy": 1.0, "qeq": -5e8},                       # a ROE still there
    {"t": "ZHPQ", "nk": "ZHPQ", "ne": "ZHPQ", "cls": "us", "ccy": "USD", "fxu": True, "s": "elec", "etf": False, "price": 100.0, "beta": 1.0,
     "vol": 30, "per": 20.0, "pbr": 55.11, "roe": None, "debt": 1975.9, "dy": 1.0, "qeq": -9.2e7},                  # a PBR above 0
    {"t": "ZPOS", "nk": "ZPOS", "ne": "ZPOS", "cls": "us", "ccy": "USD", "fxu": True, "s": "elec", "etf": False, "price": 100.0, "beta": 1.0,
     "vol": 30, "per": 20.0, "pbr": None, "roe": None, "dy": 1.0, "qeq": 5e8},
    {"t": "ZNOQ", "nk": "ZNOQ", "ne": "ZNOQ", "cls": "us", "ccy": "USD", "fxu": True, "s": "elec", "etf": False, "price": 100.0, "beta": 1.0,
     "vol": 30, "per": 20.0, "pbr": None, "roe": None, "dy": 1.0},
    {"t": "ZETF", "nk": "ZETF", "ne": "ZETF", "cls": "us", "ccy": "USD", "fxu": True, "s": "index", "etf": True, "price": 100.0, "beta": 1.0,
     "vol": 15, "per": 20.0, "pbr": None, "roe": None, "dy": 1.0, "qeq": -1.0},
    {"t": "999990", "nk": "999990", "ne": "999990", "cls": "kr", "s": "semi", "etf": False, "price": 9000, "beta": 1.0, "vol": 30, "per": 9.0,
     "pbr": None, "roe": None, "dy": 1.0, "qeq": -1.0},
]
OLD = (f"const LIVE = {json.dumps(LIVE, ensure_ascii=False)};\n"
       "const BASE_US = DT.BASE_STOCKS.filter((s) => s.cls === 'us' && !s.etf && !s.fund && s.s !== 'index').map((s) => s.t).sort()[0];\n"
       "const base = { ...DT.BASE_STOCKS.find((s) => s.t === BASE_US), price: 100.0, beta: 1.0, vol: 30, per: 20.0, pbr: null, roe: null, debt: null, qeq: -5e8 };\n"
       "const M = D.mergeStocks(DT.BASE_STOCKS, [...LIVE, base]); const by = Object.fromEntries(M.map((s) => [s.t, s]));\n"
       "const row = (t, lang = 'ko', mode = 'pro', edits = {}) => renderToStaticMarkup(h(DT.StockRow, { s: { ...by[t], ...edits }, lang, t: (k) => k, mode,"
       " settings: DT.DEFAULT_SETTINGS, loaded: false, onAdd() {}, open: true, onToggle() {}, peers: [], updateStock() {} }));\n"
       "const tile = (html, k) => { const m = text(html).match(new RegExp(k + '\\\\n+([^\\\\n]+)')); return m ? m[1].trim() : null; };\n"
       "const view = (t, ...a) => { const html = row(t, ...a); return { n: count(html, OF.FIX_NEG_EQ), ui: (html.match(/data-fix=\"neg-eq\"/g) || []).length,"
       " roe: tile(html, 'roe'), pb: tile(html, 'PER \\\\/ PBR'), px12: /data-fix=\"neg-eq\" style=\"font-size:12px/.test(html), nan: /NaN/.test(html) }; };\n")


@node
def test_the_old_app_line_is_the_same_words_as_2_0():
    got = run("out = [OF.FIX_NEG_EQ, C2.co.tiles.roePbrNeg];")
    assert got == [BOTH, BOTH]
    src = read("src/fixnote.jsx")
    assert src.count(json.dumps(BOTH, ensure_ascii=False)) == 1 and "Jack 승인 2026-12-16" in next(x for x in src.splitlines() if BOTH in x and "FIX_NEG_EQ" in x)


@node
def test_the_old_app_merge_marks_only_the_rows_the_daily_run_blanks():
    got = run(OLD + """const name = (t) => (t === BASE_US ? 'BASE' : t);
      out = { mark: Object.fromEntries([...LIVE.map((x) => x.t), BASE_US].map((t) => [name(t), by[t].negEq === true])),
        line: Object.fromEntries([...LIVE.map((x) => x.t), BASE_US].map((t) => [name(t), OF.negEqRow(by[t])])),
        qeq: M.some((s) => 'qeq' in s), base: typeof BASE_US, others: M.filter((s) => s.negEq).map((s) => name(s.t)).sort() };""")
    assert got["base"] == "string" and got["qeq"] is False                     # only the mark is carried, never qeq itself
    assert got["mark"] == {"ZNEG": True, "ZOLD": True, "ZHPQ": False, "ZPOS": False, "ZNOQ": False, "ZETF": False, "999990": False, "BASE": True}
    assert got["line"] == {"ZNEG": True, "ZOLD": False, "ZHPQ": False, "ZPOS": False, "ZNOQ": False, "ZETF": False, "999990": False, "BASE": True}
    assert got["others"] == ["BASE", "ZNEG", "ZOLD"]                           # no built-in example row is marked


@node
def test_the_old_app_row_shows_the_line_once_under_its_tiles():
    got = run(OLD + """out = { neg: view('ZNEG'), base: view(BASE_US), en: view('ZNEG', 'en'), simple: view('ZNEG', 'ko', 'simple'),
      typed: view('ZNEG', 'ko', 'pro', { pbr: 2.5 }), old: view('ZOLD'), hpq: view('ZHPQ'), pos: view('ZPOS'), noq: view('ZNOQ'),
      etf: view('ZETF'), kr: view('999990') };""")
    n = got["neg"]
    assert n == {"n": 1, "ui": 1, "roe": "–", "pb": "20 / –", "px12": True, "nan": False}, n
    assert got["base"]["n"] == 1 and got["base"]["roe"] == "–" and got["base"]["pb"].endswith("/ –"), got["base"]
    assert got["en"]["n"] == 0 and got["en"]["pb"] == "20 / –"                 # 영어 화면: no approved English line, "–" only
    assert got["simple"]["n"] == 0 and got["simple"]["pb"] is None              # 간단 모드 has no tiles
    assert got["typed"]["n"] == 0 and got["typed"]["pb"] == "20 / 2.5"          # never beside a PBR the user typed in
    assert got["old"]["n"] == 0 and got["old"]["roe"] == "90.0%"               # a ROE there: the line would not be true
    for k in ("hpq", "pos", "noq", "etf", "kr"):
        assert got[k]["n"] == 0 and got[k]["ui"] == 0, (k, got[k])


def test_the_old_app_built_page_has_the_line_once():
    html = read("baepsae.html")
    assert html.count(BOTH) == 1 and '"neg-eq"' in html
