# -*- coding: utf-8 -*-
"""US companies with no debt: 차입금 비율 0% (the #291 follow-up Jack was told about on 12-24: "I plan to show their 차입금 비율 as 0% in a
small follow-up, since Yahoo says their total debt is 0. No new wording.").

Yahoo leaves debtToEquity out when a company's total debt is 0 (12-24: ANET, GTLB, IMVT, ISRG, SLAB, SYRE, UTHR; their latest SEC 10-Qs, checked
on 12-28, show no borrowings either). Since #291 the daily run does not list those blanks in data.json yNo (fetch_data.us_debt_zero). Now, at
the end of main, once the size step has put each company's equity on its row (qeq, the field the app reads for "equity below 0"),
fetch_data.us_debt_zero_fill writes debt = 0.0 for those companies, and only where it means something:
- a US company share (not an ETF or fund) whose debt is still blank and that fetch_us counted as zero debt (meta _usDebtZero: ratio missing,
  totalDebt a finite 0, the cache entry carries the totalDebt marker);
- not a financial company (industry group in FL_FIN_INDS: the app's 재무 안정 reads 해당 없음 for them anyway);
- equity known and above 0 (a ratio over equity at or below 0 means nothing): equity at or below 0, or unknown, stays blank and is counted.
It logs one line with counts and names (loud when an equity is unknown or the previous publish had a debt figure for one of them) and adds
zeroPct to data.json usYNoDebt. apply_us_info itself is unchanged (still blank there; tests/test_us_saywhy_45.py pins that).

The app shows the 0 like any other figure (no new wording): 후보 receipts 「0%」, 종목 순위 재무 안정 「차입금비율 0.0%」 (top of the list),
the 8-card rows ranked (not "–"), no 「차입금 비율 자료를 받지 못해 비워 두었어요.」; the old app keeps "–" for a US 0 (#300 review S2: its
label there is 부채비율, total liabilities ÷ equity, which is never 0 for these companies), and a Korean 0 stays 0.
Fixture data only: the app scene is picked by rule (tests/test_us_saywhy_45.py SCENE), no stock or day of real data is needed.
"""
import datetime as dt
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
sys.path.insert(0, os.path.join(ROOT, "tests"))
import fetch_data as F  # noqa: E402
import test_us_saywhy_45 as W  # noqa: E402  (its fixture scene: DEBT_A, RC, edit, the record RULE)
import test_us_small_groups as T  # noqa: E402  (the Node harness)

node = T.node
DEBT_LINE = "차입금 비율 자료를 받지 못해 비워 두었어요."


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def _row(t, **kw):
    return {"t": t, "cls": "us", "etf": False, "price": 10.0, "ind": "software", "qeq": 1e9, **kw}


# ── the pipeline step ──
def test_zero_debt_companies_get_0_percent_only_where_equity_is_above_0():
    rows = [_row("A"), _row("B", qeq=0), _row("C", qeq=-5e8), _row("D", qeq=None), _row("E", qeq=float("nan")), _row("F", qeq=float("inf")),
            _row("G", ind="bank"), _row("G2", ind="fin", qeq=-1.0), _row("H", etf=True), _row("I", fund=True), _row("J", debt=12.0),
            _row("K"), _row("L", cls="kr"), _row("N", qeq=1)]
    del rows[3]["qeq"]
    before = [json.dumps(r, sort_keys=True) for r in rows]                                  # NaN-safe snapshot
    res = F.us_debt_zero_fill(rows, ["N", "A", "B", "C", "D", "E", "F", "G", "G2", "H", "I", "J", "L", "M"])
    assert res == {"n": 9, "shown": ["A", "N"], "eqNotAbove0": ["B", "C"], "eqUnknown": ["D", "E", "F"], "nonUsd": [], "fin": ["G", "G2"], "had": [],
                   "capped": 0}, res
    by = {r["t"]: r for r in rows}
    for t in ("A", "N"):
        v = by[t]["debt"]
        assert type(v) is float and v == 0.0 and math.copysign(1.0, v) == 1.0, (t, v)    # +0.0: the app would print -0 as "-0.0"
    for i, r in enumerate(rows):                                                            # every other row exactly as it was
        if r["t"] not in ("A", "N"):
            assert json.dumps(r, sort_keys=True) == before[i], r["t"]
    assert by["J"]["debt"] == 12.0 and "debt" not in by["K"]                               # a figure there is never touched · not a candidate
    json.dumps(rows[:1], allow_nan=False)


def test_a_financial_company_with_no_industry_group_is_left_out_by_its_sector():
    rows = [_row("VY", ind=None, s="bank"), _row("BR", ind=None, s="broker"), _row("IN", ind=None, s="insure"), _row("OK", ind=None, s="elec")]
    res = F.us_debt_zero_fill(rows, ["VY", "BR", "IN", "OK"])                       # #300 review N1: the app's isFin needs a group; the sector catches the rest
    assert res["fin"] == ["BR", "IN", "VY"] and res["shown"] == ["OK"], res
    assert [("debt" in r) for r in rows] == [False, False, False, True]
    assert F.FL_FIN_SECS == {"bank", "insure", "broker"}


def test_no_candidates_no_change():
    rows = [_row("A"), _row("B", qeq=None)]
    for zero in (None, [], ()):
        res = F.us_debt_zero_fill(rows, zero)
        assert res == {"n": 0, "shown": [], "eqNotAbove0": [], "eqUnknown": [], "nonUsd": [], "fin": [], "had": [], "capped": 0}
    assert all("debt" not in r for r in rows)
    assert F.us_debt_zero_fill([], ["A"])["n"] == 0 and F.us_debt_zero_fill(None, ["A"])["n"] == 0


def test_a_debt_figure_in_the_previous_publish_is_not_written_and_named_loudly():
    prev = {"stocks": [{"t": "A", "cls": "us", "debt": 45.3}, {"t": "B", "cls": "us", "debt": None}, {"t": "C", "cls": "us", "debt": 0.0},
                       {"t": "D", "cls": "kr", "debt": 80.0}, {"t": "K", "cls": "us", "debt": 30.0}, "junk"]}
    rows = [_row(t) for t in ("A", "B", "C", "D", "K")]
    res = F.us_debt_zero_fill(rows, ["A", "B", "C", "D"], prev)
    assert res["shown"] == ["B", "C", "D"] and res["had"] == [("A", 45.3)]                     # #300 review S1: not written that day, and named
    assert "debt" not in rows[0] and rows[1]["debt"] == 0.0                                    # A stays blank (the screen before #300)
    line = F.us_debt_zero_fill_line(res)
    assert line.startswith("  !! ") and line.endswith(" · 지난 발행본에는 0 보다 큰 차입금 비율이 있던 회사 1 (A 45.3%) — 야후가 빚을 0 으로 잘못 보낸 것일 수 있어"
                                                      " 오늘은 적지 않았어요")
    nxt = F.us_debt_zero_fill([_row("A")], ["A"], {"stocks": [{"t": "A", "cls": "us", "debt": None}]})   # the next run: nothing above 0 before
    assert nxt["shown"] == ["A"] and nxt["had"] == []
    for p in (None, {}, {"stocks": None}, [], "x"):
        assert F.us_debt_zero_fill([_row("A")], ["A"], p)["had"] == []


def test_the_log_line_counts_and_names_every_group():
    res = F.us_debt_zero_fill([_row("ANET"), _row("ISRG"), _row("NEG", qeq=-1e8), _row("BNK", ind="insurance")], ["ISRG", "ANET", "NEG", "BNK"])
    assert F.us_debt_zero_fill_line(res) == (
        "· 미국 차입금 비율 0% (빚이 0 · 야후 totalDebt 0 · 자본 qeq 가 0 보다 큼 → data.json debt 0.0): 2 / 후보 4 (ANET, ISRG)"
        " · 자본이 0 이하라 비워 둠 1 (NEG) · 자본을 몰라 비워 둠 0 · 재무제표가 달러가 아니라 비워 둠 0 · 금융회사라 적지 않음 1 (BNK)")
    unk = F.us_debt_zero_fill_line(F.us_debt_zero_fill([_row("X", qeq=None)], ["X"]))
    assert unk == ("  !! 미국 차입금 비율 0% (빚이 0 · 야후 totalDebt 0 · 자본 qeq 가 0 보다 큼 → data.json debt 0.0): 0 / 후보 1"
                   " · 자본이 0 이하라 비워 둠 0 · 자본을 몰라 비워 둠 1 (X) · 재무제표가 달러가 아니라 비워 둠 0 · 금융회사라 적지 않음 0")   # unknown: loud
    assert F.us_debt_zero_fill_line(F.us_debt_zero_fill([], [])).endswith(
        ": 0 / 후보 0 · 자본이 0 이하라 비워 둠 0 · 자본을 몰라 비워 둠 0 · 재무제표가 달러가 아니라 비워 둠 0 · 금융회사라 적지 않음 0")
    nonusd = F.us_debt_zero_fill([_row("TWX", qeq=None, fcur="TWD")], ["TWX"])                   # #300 review N2: counted, not loud
    nl = F.us_debt_zero_fill_line(nonusd)
    assert nonusd["nonUsd"] == ["TWX"] and nonusd["eqUnknown"] == [] and nl.startswith("· ") and "재무제표가 달러가 아니라 비워 둠 1 (TWX)" in nl
    n = F.US_DEBT_ZERO_MAX
    assert n == 20
    ok = F.us_debt_zero_fill([_row(f"T{i:02d}") for i in range(n)], [f"T{i:02d}" for i in range(n)])
    assert len(ok["shown"]) == n and ok["capped"] == 0                                          # exactly the cap: written
    rows = [_row(f"T{i:02d}") for i in range(45)]
    many = F.us_debt_zero_fill(rows, [f"T{i:02d}" for i in range(45)])                          # #300 review S1: too many → none written
    ml = F.us_debt_zero_fill_line(many)
    assert many["shown"] == [] and many["capped"] == 45 and all("debt" not in r for r in rows), many
    assert ml.startswith("  !! ") and ": 0 / 후보 45 · " in ml
    assert ml.endswith(" · 적을 회사가 45곳으로 20곳보다 많아 하나도 적지 않았어요 (야후가 totalDebt 를 0 으로 잘못 보낸 날일 수 있어요)"), ml


def test_a_stopped_size_step_leaves_every_candidate_blank_and_says_so_loudly(monkeypatch):
    lines = []
    monkeypatch.setattr(F, "log", lines.append)
    rows = [_row("A"), _row("B", qeq=-1.0)]
    F.us_size_stopped(rows, ValueError("x"))                                            # takes every qeq off (the size step stopped)
    res = F.us_debt_zero_fill(rows, ["A", "B"])
    assert res["shown"] == [] and res["eqUnknown"] == ["A", "B"] and all("debt" not in r for r in rows)
    assert F.us_debt_zero_fill_line(res).startswith("  !! ") and lines and lines[0].startswith("  !! ")


def test_the_file_carries_a_plain_zero(tmp_path):
    rows = [_row("A")]
    F.us_debt_zero_fill(rows, ["A"])
    p = str(tmp_path / "d.json")
    F.write_json(p, {"stocks": rows})
    txt = open(p, encoding="utf-8").read()
    assert '"debt": 0.0' in txt or '"debt":0.0' in txt, txt
    v = json.loads(txt)["stocks"][0]["debt"]
    assert v == 0 and math.copysign(1.0, v) == 1.0


def test_apply_us_info_is_unchanged_the_zero_waits_for_the_equity():
    r = {"t": "EX", "cls": "us", "price": 10.0, "etf": False}
    assert F.apply_us_info(r, W._info(debtToEquity=..., totalDebt=0), 10.0, 1400.0)
    assert "debt" not in r and "yNo" not in r                       # still blank here (the size step has not run yet)


def test_the_daily_run_wires_the_step_after_the_size_step_and_before_the_rewrite():
    src = read("fetch_data.py")
    a = src.index("    debt_rec = us_debt_rec(applied, debt_infos, debt_unseen)")
    b = src.index("    debt_zero = us_debt_zero_counts(applied, debt_infos, debt_unseen)[0]")
    c = src.index('            "_usDebtZero": debt_zero,')
    assert a < b < c and src.count("debt_zero = us_debt_zero_counts(") == 1 and src.count('"_usDebtZero": debt_zero,') == 1
    m = src.index("def main():")
    size = src.index('        payload["usSize"] = us_size_stopped(us, e)', m)
    call = src.index('        zres = us_debt_zero_fill(payload["stocks"], umeta.get("_usDebtZero"), prev)\n    except Exception as e:\n        zres = None\n'
                     '        log(f"  !! 미국 차입금 비율 0% (us_debt_zero_fill) 이 오류로 멈췄어요 ({pub_raw(e)})', m)   # a stop is loud, rows untouched
    rec = src.index('payload[US_YNO_DEBT_REC] = {**payload[US_YNO_DEBT_REC], "zeroPct": len(zres["shown"])}', m)
    again = src.index('        write_json(OUT, payload)\n        log(f"✓ {OUT} 다시 저장 (미국 회사 크기 칸)', m)
    assert size < call < rec < again
    assert src.count("us_debt_zero_fill(payload[") == 1 and src.count("log(us_debt_zero_fill_line(zres))") == 1
    assert "zeroPct" in F.UNITS["usYNoDebt"] and "yNo 에 debt 를 적지 않은" in F.UNITS["usYNoDebt"]
    assert "us_debt_zero_fill" in F.apply_us_info.__doc__ and "us_debt_zero_fill" in F.us_debt_zero.__doc__
    assert F.FL_FIN_INDS == {"bank", "insurance", "securities", "finance", "fin"}
    eng = read("src/v2/engine.js")
    assert 'export const FINANCIAL_INDS = ["bank", "insurance", "securities", "finance", "fin"];' in eng   # the app's 해당 없음 groups


def test_from_a_fake_yahoo_run_to_the_zero(tmp_path, monkeypatch):
    import test_us_fcur as FC                                                           # its fake Yahoo (no network) and info set
    today = dt.date(2026, 11, 12)
    syms = ["ANET", "SUPN", "OLDZ", "NEGQ"]
    infos = {t: {k: v for k, v in FC.info("USD", shortName=f"{t} Inc.").items() if k != "debtToEquity"} for t in syms}
    infos["ANET"]["totalDebt"], infos["SUPN"]["totalDebt"], infos["OLDZ"]["totalDebt"], infos["NEGQ"]["totalDebt"] = 0, 501e6, 0, 0
    calls = []
    monkeypatch.setitem(sys.modules, "yfinance", FC._fake_yf(syms, infos, calls, today - dt.timedelta(days=500), today))
    monkeypatch.setattr(F, "us_tickers", lambda names: list(syms))
    monkeypatch.setattr(F, "us_last_complete_day", lambda now=None: today - dt.timedelta(days=1))
    monkeypatch.setattr(F.time, "sleep", lambda s: None)
    path = str(tmp_path / "us-info.json.gz")
    monkeypatch.setattr(F, "US_INFO_PATH", path)
    # OLDZ: yesterday's entry, fetched before totalDebt was asked for (no marker): the reason for its blank ratio is not known yet
    F.save_us_info({"OLDZ": {"at": "2026-11-11", "px": 100.0, "k": F.US_INFO_SCHEMA,
                             "info": {k: v for k, v in infos["OLDZ"].items() if k != "totalDebt"}}}, path)
    lines = []
    monkeypatch.setattr(F, "log", lines.append)
    us, *_, meta = F.fetch_us(today - dt.timedelta(days=500), today, 0.03)
    assert meta["_usDebtZero"] == ["ANET", "NEGQ"] and meta["usYNoDebt"] == {"v": 1, "zero": 2, "unknown": 1}
    assert not any("debt" in r for r in us)                                             # nothing written before the size step
    for r in us:                                                                        # what us_size_step would attach
        r["qeq"] = -2e8 if r["t"] == "NEGQ" else 3e9
    res = F.us_debt_zero_fill(us, meta["_usDebtZero"])
    by = {r["t"]: r for r in us}
    assert res["shown"] == ["ANET"] and res["eqNotAbove0"] == ["NEGQ"] and res["n"] == 2
    assert by["ANET"]["debt"] == 0.0 and "yNo" not in by["ANET"]
    assert "debt" not in by["SUPN"] and by["SUPN"]["yNo"] == ["debt"]                    # Yahoo reports debt: the say-why line, as before
    assert "debt" not in by["OLDZ"] and "debt" not in by["NEGQ"]                          # reason unknown · equity below 0: blank
    json.dumps(us, allow_nan=False)


# ── the app shows the 0 like any other figure ──
MODS = {**W.MODS, "RK": "src/v2/ranks.js", "FM": "src/v2/format.js", "D": "src/data.js", "DT": "src/detail.jsx"}
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-zerodebt-")
        with open(os.path.join(tmp, "entry.js"), "w", encoding="utf-8") as f:
            f.write("".join(f"export * as {k} from {json.dumps(os.path.join(ROOT, v))};\n" for k, v in MODS.items()))
        exe = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
        r = subprocess.run([exe, os.path.join(tmp, "entry.js"), "--bundle", "--format=esm", "--platform=node", "--jsx=automatic",
                            "--loader:.js=jsx", "--charset=utf8", f"--outfile={tmp}/b.mjs", "--log-level=error",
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


def run(body):
    code = T.HARNESS + W.SCENE + "const { RK, FM, D, DT } = B;\nlet out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    try:
        r = subprocess.run([T.NODE, path], cwd=bundle_dir(), capture_output=True, text=True, timeout=300)
    finally:
        os.unlink(path)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


# DEBT_A (the scene's first US non-financial company with a debt figure) as the daily run now writes a zero-debt company: debt 0, no yNo
# mark, on a file with the 12-24 record. Control: the same company blank (as before this change, no mark).
ZERO = (
    "const zero = (debt = 0) => { const L = edit((d, by) => { d.usYNoDebt = { v: 1, zero: 1, unknown: 0, zeroPct: debt === 0 ? 1 : 0 };\n"
    "  const s = by(DEBT_A); s.debt = debt; delete s.yNo; }); E.setDataShape(L.data); return L; };\n"
    "const stable = (L, sc = 'market') => K.cardRanks(S(L, DEBT_A), L.data.stocks, sc).rows.find((r) => r.id === 'stable');\n"
)


@node
def test_the_receipts_show_0_percent_in_the_debt_row():
    got = run(ZERO + """
      const one = (L) => { const html = RC(L, DEBT_A), m = text(html).match(/차입금 비율 \\(차입금 ÷ 자기자본\\)\\n+([^\\n]+)/);
        return [ui(html, 'debt-us'), ui(html, 'receipt-debt-us-yno'), m ? m[1].trim() : null, count(html, DEBT_LINE), /NaN/.test(html)]; };
      const DEBT_LINE = """ + json.dumps(DEBT_LINE, ensure_ascii=False) + """;
      out = { zero: one(zero(0)), blank: one(zero(null)), text: FX.usDebtNoText(S(zero(0), DEBT_A)) };""")
    assert got["zero"] == [1, 0, "0%", 0, False], got["zero"]                   # the row, 「0%」, no say-why line
    assert got["blank"] == [0, 0, None, 0, False], got["blank"]                 # blank, not marked: no row and no line (as before)
    assert got["text"] is None


@node
def test_the_8_card_rows_rank_a_zero_and_the_dash_line_does_not_count_it():
    got = run(ZERO + """
      const view = (L, sc) => { const r = stable(L, sc), s = S(L, DEBT_A);
        return r ? { side: r.side || null, blank: r.blank === true, pct: r.pct ?? null, said: FX.usDebtFitText(s, K.cardRanks(s, L.data.stocks, sc).rows, L.data.stocks),
          dash: CO.fitDashShown(s, L.coByT.get(DEBT_A) || null, [r]) } : null; };
      out = { zero: view(zero(0), 'market'), ind: view(zero(0), 'ind'), blank: view(zero(null), 'market') };""")
    z = got["zero"]
    assert z["side"] == "top" and z["blank"] is False and z["said"] is None and z["dash"] is False, z   # ranked among the lowest debt
    assert z["pct"] is not None and 1 <= z["pct"] <= 50
    if got["ind"] is not None:                                                  # the industry tab ranks it too (when the group is big enough)
        assert got["ind"]["blank"] is False
    b = got["blank"]
    assert b["blank"] is True and b["dash"] is True and b["said"] is None, b    # control: blank and unmarked → "–" with the general line


@node
def test_the_rank_list_puts_a_zero_first_and_prints_it_like_other_us_figures():
    got = run(ZERO + """
      const L = zero(0), rows = RK.critList(L.data.stocks, 'us', 'stable', L.coByT, L.data);
      const at = rows.findIndex((x) => x.s.t === DEBT_A);
      out = { at, v: at >= 0 ? rows[at].v : null, before: rows.slice(0, Math.max(at, 0)).every((x) => x.v === 0),
        state: RK.critState(L.data.stocks, 'us', 'stable', L.coByT, L.data), blankIn: RK.critList(zero(null).data.stocks, 'us', 'stable').some((x) => x.s.t === DEBT_A),
        num: FM.p1(0), label: C2.rank.num.debtUs };""")
    assert got["at"] >= 0 and got["v"] == 0 and got["before"] is True, got      # in the list, at the top (only other zeros before it)
    assert got["state"] == "rows" and got["blankIn"] is False                   # blank: left off the list, as before
    assert got["num"] == "0.0" and got["label"] == "차입금비율 {x}%"             # rank.jsx critNumber: labelled(N.debtUs, p1(s.debt)) → 「차입금비율 0.0%」
    assert "labelled(N.debtUs, p1(s.debt))" in read("src/v2/rank.jsx")


@node
def test_the_old_app_keeps_a_dash_for_a_us_zero_and_a_korean_zero_stays():
    live = [{"t": "AAPL", "nk": "애플", "cls": "us", "ccy": "USD", "fxu": True, "s": "elec", "etf": False, "price": 230.0, "beta": 1.1,
             "vol": 26, "per": 32.0, "pbr": 48.0, "roe": 150.0, "debt": 0.0, "opm": 30.0},
            {"t": "ZDBT", "nk": "Zero Debt Co", "cls": "us", "ccy": "USD", "fxu": True, "s": "elec", "etf": False, "price": 50.0, "beta": 1.0,
             "vol": 30, "per": 25.0, "pbr": 5.0, "roe": 12.0, "debt": 0.0},
            {"t": "ZKR001", "nk": "빚없는회사", "cls": "kr", "s": "elec", "etf": False, "price": 5000.0, "beta": 1.0,
             "vol": 30, "per": 25.0, "pbr": 1.0, "roe": 8.0, "debt": 0.0},
            {"t": "MSFT", "nk": "마이크로소프트", "cls": "us", "ccy": "USD", "fxu": True, "s": "platform", "etf": False, "price": 400.0,
             "beta": 1.0, "vol": 24, "per": 30.0, "pbr": 10.0, "roe": 35.0, "debt": 32.5}]
    got = run(f"const LIVE = {json.dumps(live, ensure_ascii=False)};\n" + """
      const M = D.mergeStocks(DT.BASE_STOCKS, LIVE), by = Object.fromEntries(M.map((s) => [s.t, s]));
      const row = (t) => text(renderToStaticMarkup(h(DT.StockRow, { s: by[t], lang: 'ko', t: (k) => k, mode: 'pro', settings: DT.DEFAULT_SETTINGS,
        loaded: false, onAdd() {}, open: true, onToggle() {}, peers: [], updateStock() {} })));
      const tile = (t) => { const m = row(t).match(/\\ndebt\\n+([^\\n]+)/); return m ? m[1].trim() : null; };
      const chips = (s, peers) => text(renderToStaticMarkup(h(DT.MiniCheck, { s, peers, lang: 'ko', t: (k) => k }))).split('\\n').map((x) => x.trim()).filter(Boolean);
      const peer = (i, debt) => ({ t: 'P' + i, per: 10, x: { roe: 10, debt } });
      out = { x: [by.AAPL.x.debt, by.ZDBT.x.debt, by.ZKR001.x.debt, by.MSFT.x.debt], tiles: [tile('AAPL'), tile('ZDBT'), tile('MSFT')],
        mine: chips({ t: 'Q', s: 'elec', per: 9, x: { roe: 10, debt: 0 } }, [peer(1, 40), peer(2, 60), peer(3, 80)]),
        med: DT.peerMedians([peer(1, 0), peer(2, 0), peer(3, 90)]).debtMed };""")
    assert got["x"] == [None, None, 0, 32.5], got                              # US 0 → blank (built-in and new rows) · Korean 0 kept · US above 0 kept
    assert got["tiles"] == ["–", "–", "33%"], got                              # the old app's 부채비율 tile: "–" as before #300, other US figures as before
    assert got["mine"][got["mine"].index("chkSafety") + 1] == "좋은 편", got["mine"]
    assert got["med"] == 0                                                      # a zero peer counts (median of 0, 0, 90)
