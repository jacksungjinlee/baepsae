# -*- coding: utf-8 -*-
"""Question 5's lines (Jack, 2026-12-30 evening: his answers to the 12-30 evening update, lines 5-1 to 5-5, verbatim).

Jack: "By pasting this file Jack approves the answers and the Korean lines in it. If a line isn't true for a case, don't show it there:
send back the fact." Question 5: "lines below. You can also use 10b in the 종목별로 보면 cell for DVA's 재무 안정."
- 5-1, the old app's 부채비율 tile, equity below zero: 「주주 몫의 순자산이 마이너스라 부채비율을 계산하지 않았어요.」 (fixnote.jsx NegEqDebtLine):
  종목 고르기, an opened US company with the negEq mark (data.js mergeStocks) whose 부채비율 tile reads "–", once under its tiles, Korean
  screen only, not in 간단 mode; never a Korean company, a fund, HPQ's shape, a figure that is there or one the user typed in.
- 5-2, 2.0 점검 · 종목별로 보면, the 재무 안정 cell: line 10b unchanged (co.tiles.debtNeg), once under the legend when a holding's 재무 안정
  cell reads "–" because its equity is below zero (company.js usDebtNegEqOf); those cells then do not count for the dash line.
- 5-3, 2.0 포트폴리오 만들기, replaces 「자료가 없어 빠진 종목 {n}개」: 「자료가 없거나 계산할 수 없어 빠진 종목 {n}개」 (build.s1.blanks).
- 5-4, 종목 순위 · 기준별 · 재무 안정: 「금융회사이거나 부채비율을 계산할 수 없는 회사 {n}곳은 이 순위에서 뺐어요.」 (Korean list) and
  「금융회사이거나 차입금 비율을 계산할 수 없는 회사 {n}곳은 이 순위에서 뺐어요.」 (US list), a second line under the list's line when it
  shows rows; {n}: the companies of the base it leaves out as financial or with a blank debt figure (ranks.stableOutCount), the listings
  of one company once, and (answer 12 of 12-30) "Leave the second share classes out of {n}, since those companies are ranked."
- 5-5, the old app's portfolio averages: 「이 지표를 계산할 수 없는 종목 {n}개({종목명})는 평균에서 뺐어요.」 under each average that leaves out
  a holding 뱁새 cannot calculate it for (fixnote.jsx avgOut: 가중 PER · 팩터 성향 가치 · 퀄리티), and his rule: "If 5-5 would appear under
  several averages for the same stocks, show it once below them, with 「이 지표를」 removed, and only if the same stocks are missing from
  all of them."
Fixture data only: the 2.0 scenes pick their companies by rule; the old app's rows are made up here.
"""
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
import test_us_neg_eq as T  # noqa: E402  (its fixture-data Node harness)
from copytrace import chat_approved  # noqa: E402

L51 = "주주 몫의 순자산이 마이너스라 부채비율을 계산하지 않았어요."                       # line 5-1, verbatim
L10B = "주주 몫의 순자산이 마이너스라 차입금 비율을 계산하지 않았어요."                    # line 5-2 = 10b, verbatim
L53 = "자료가 없거나 계산할 수 없어 빠진 종목 {n}개"                                      # line 5-3, verbatim
OLD53 = "자료가 없어 빠진 종목 {n}개"                                                    # the line 5-3 replaces
L54KR = "금융회사이거나 부채비율을 계산할 수 없는 회사 {n}곳은 이 순위에서 뺐어요."          # line 5-4, Korean list, verbatim
L54US = "금융회사이거나 차입금 비율을 계산할 수 없는 회사 {n}곳은 이 순위에서 뺐어요."       # line 5-4, US list, verbatim
L55 = "이 지표를 계산할 수 없는 종목 {n}개({종목명})는 평균에서 뺐어요."                   # line 5-5, verbatim
L55ALL = "계산할 수 없는 종목 {n}개({종목명})는 평균에서 뺐어요."                          # 5-5 with 「이 지표를」 removed (his rule)
DASH = "자료가 없는 칸은 –로 표시했어요."                                                 # co.fit.dash (say-why 35)
read, node = T.read, T.node


def fill(s, **kw):
    for k, v in kw.items():
        s = s.replace("{" + k + "}", str(v))
    return s


MODS = {**T.MODS, "FX": "src/v2/fixnote.jsx", "RS": "src/v2/ranks.js", "RK": "src/v2/rank.jsx", "RP": "src/v2/report.jsx",
        "D": "src/data.js", "OF": "src/fixnote.jsx", "DT": "src/detail.jsx"}
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-q5lines-")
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


SCENE = (
    "const { FX, RS, RK, RP, D, OF, DT } = B;\n"
    "console.log = ((log) => (...a) => { if (!(typeof a[0] === 'string' && a[0].startsWith('[v2]'))) log(...a); })(console.log);\n"
    # DU: the first US company share (by ticker) over the trading-value floor, with a group, not a financial company, with a debt ratio
    "const DU = DATA0.stocks.filter((s) => s.cls === 'us' && RS.rankBase(DATA0.stocks, 'us').includes(s) && E.hasGroup(s) && !E.isFin(s)"
    " && s.debt != null && s.roe != null && s.pbr > 0).map((s) => s.t).sort()[0];\n"
    "const KR = DATA0.stocks.filter((s) => s.cls === 'kr' && RS.rankBase(DATA0.stocks, 'kr').includes(s) && E.hasGroup(s) && !E.isFin(s)"
    " && s.debt != null).map((s) => s.t).sort()[0];\n"
    "const at = (t, f) => { const d = clone(DATA0), c = clone(CORP0); if (t) f(d.stocks.find((x) => x.t === t)); const L = mk(d, c);"
    " E.setDataShape(L.data); return L; };\n"
    "const NEGD = (s) => { s.qeq = -5e8; s.roe = null; s.pbr = null; s.bps = null; s.debt = null; delete s.qz; delete s.vz; };\n"
    f"const L10B = {json.dumps(L10B, ensure_ascii=False)}, DASH = {json.dumps(DASH, ensure_ascii=False)};\n"
)


def run(body, pick=None):
    pre = ""
    if pick:                                                                      # the rank card's remembered choice (ranks.readPick)
        pre = ("globalThis.localStorage = { getItem: () => " + json.dumps(json.dumps(pick)) + ", setItem() {}, removeItem() {} };\n")
    code = pre + T.HARNESS + SCENE + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    try:
        r = subprocess.run([T.NODE, path], cwd=bundle_dir(), capture_output=True, text=True, timeout=300)
    finally:
        os.unlink(path)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


# ── 0. the words, where they live and where they are recorded ─────────────────────────────────
@node
def test_the_lines_are_jacks_word_for_word():
    got = run("out = { b: C2.build.s1.blanks, kr: C2.rank.line.stableOut, us: C2.rank.line.stableOutUs, ten: C2.co.tiles.debtNeg,"
              " d: OF.FIX_NEG_EQ_DEBT, a: OF.FIX_AVG_OUT, all: OF.FIX_AVG_OUT_ALL, du: typeof DU, kru: typeof KR };")
    assert got == {"b": L53, "kr": L54KR, "us": L54US, "ten": L10B, "d": L51, "a": L55, "all": L55ALL, "du": "string", "kru": "string"}
    assert L55.replace("이 지표를 ", "", 1) == L55ALL                                # his rule: the same line with 「이 지표를」 removed
    ok = chat_approved()
    assert ok["build.s1.blanks"] == L53 and ok["rank.line.stableOut"] == L54KR and ok["rank.line.stableOutUs"] == L54US
    doc = read("docs/tasks/v18.3-approved-in-chat.md")
    for key in ("build.s1.blanks", "rank.line.stableOut", "rank.line.stableOutUs"):
        row = [x for x in doc.splitlines() if x.startswith(f"| `{key}` |")]
        assert len(row) == 1 and row[0].split("|")[3].strip().startswith("Jack, 2026-12-30"), key
    for line in (L51, L55, L55ALL):                                                # the old app's lines: rows without a key
        rows = [x for x in doc.splitlines() if x.startswith("| Old app (`baepsae.html`, `src/fixnote.jsx`)") and f"| {line} |" in x]
        assert len(rows) == 1 and rows[0].split("|")[3].strip().startswith("Jack, 2026-12-30"), line
    src = read("src/copy/v2.js")
    for line in (L53, L54KR, L54US):
        assert src.count(json.dumps(line, ensure_ascii=False)) == 1, line
    assert json.dumps(OLD53, ensure_ascii=False) not in src                        # 5-3 replaces it
    old = read("src/fixnote.jsx")
    for line in (L51, L55, L55ALL):
        assert old.count(json.dumps(line, ensure_ascii=False)) == 1, line
    assert "자료가 없어 빠진" not in read("app.html") and "자료가 없어 빠진" not in read("app-preview.html")


@pytest.mark.parametrize("built", ["app.html", "app-preview.html"])
def test_the_built_2_0_pages_carry_the_new_lines_once(built):
    html = read(built)
    for line in (L53, L54KR, L54US):
        assert html.count(line) == 1, (built, line)
    assert "rpt-debt-negeq" in html


def test_the_built_old_app_carries_its_lines_once():
    html = read("baepsae.html")
    assert html.count(L51) == 1 and html.count(L55) == 1
    assert html.count(L55ALL) == 2                                                 # once on its own, once inside 5-5
    assert '"neg-eq-debt"' in html and '"avg-out"' in html


# ── 1. 5-3: 포트폴리오 만들기's count ─────────────────────────────────────────────────────────
@node
def test_the_build_count_takes_in_a_number_baepsae_does_not_calculate():
    # the count (engine.screen blanks) the line fills: a stock whose 재무 안정 figure the daily run blanked (equity below zero) is one
    got = run("""
      const base = { ...E.defaultSettings(), mix: 'us', strict: 'loose', points: { stable: 3 } };
      const n = (L) => E.screen(L.data.stocks, base).blanks;
      out = { plain: n(at(null)), neg: n(at(DU, NEGD)) };""")
    assert got["neg"] == got["plain"] + 1, got
    assert read("src/v2/build.jsx").count("fill(C.build.s1.blanks, { n: nf(ds.res.blanks) })") == 1


# ── 2. 5-4: the 재무 안정 ranking ──────────────────────────────────────────────────────────────
@node
def test_the_left_out_count_follows_the_list_and_counts_a_company_once():
    got = run("""
      const S0 = DATA0.stocks;
      const n = (stocks, mk) => RS.stableOutCount(stocks, mk);
      // independent count: the base minus what the list ranks, the listings of one company once, a ranked company never
      const want = (stocks, mk) => { const base = RS.rankBase(stocks, mk);
        const ranked = base.filter((s) => E.num(s.debt) != null && !E.isFin(s));
        const out = base.filter((s) => !ranked.includes(s) && !(mk === 'us' && ranked.some((x) => E.sameCompany(x, s))));
        return E.companyCount(out); };
      const us = S0.filter((s) => s.cls === 'us');
      const goog = us.filter((s) => s.nk === 'Alphabet Inc.').map((s) => s.t).sort();
      const plus = (rows) => [...clone(S0), ...rows];
      const du = S0.find((s) => s.t === DU);
      // a second listing of a ranked company, its debt figure blank: the company is ranked, so not counted (answer 12)
      const twin = { ...clone(du), t: 'ZZTW', debt: null };
      // two listings of one company, both blank: once
      const pairA = { ...clone(du), t: 'ZZPA', nk: 'Zz Pair Co', debt: null }, pairB = { ...pairA, t: 'ZZPB' };
      // a financial company with a debt figure (해당 없음), and one with a blank figure under the trading-value floor (not in the base)
      const finT = S0.find((s) => s.cls === 'us' && E.isFin(s) && E.num(s.debt) != null && RS.rankBase(S0, 'us').includes(s));
      const fin2 = { ...clone(finT), t: 'ZZFN', nk: 'Zz Fin Co' };
      const low = { ...clone(du), t: 'ZZLO', nk: 'Zz Low Co', debt: null, val: 1 };
      const krFin = S0.find((s) => s.cls === 'kr' && E.isFin(s) && E.num(s.debt) != null && RS.rankBase(S0, 'kr').includes(s));
      const krNew = { ...clone(S0.find((s) => s.t === KR)), t: '999990', nk: '시험새회사', debt: null };
      const kr2 = { ...clone(krFin), t: '999980', nk: '시험금융' };
      const N0 = n(S0, 'us'), K0 = n(S0, 'kr');
      out = { kr: [K0, want(S0, 'kr')], us: [N0, want(S0, 'us')], goog, fin: !!finT, krFin: !!krFin,
        twin: n(plus([twin]), 'us') - N0, pair: n(plus([pairA, pairB]), 'us') - N0, fin2: n(plus([fin2]), 'us') - N0, low: n(plus([low]), 'us') - N0,
        krAdd: n(plus([krNew, kr2]), 'kr') - K0, krSame: n(plus([krNew]), 'us') - N0,
        twinRanked: RS.critList(plus([twin]), 'us', 'stable').some((r) => r.s.t === DU),
        none: [RS.stableOutCount(null, 'us'), RS.stableOutCount([], 'kr')] };""")
    assert got["kr"][0] == got["kr"][1] and got["kr"][0] > 0, got["kr"]          # the fixture's Korean financial companies at least
    assert got["us"][0] == got["us"][1] and got["us"][0] > 0, got["us"]
    assert got["goog"] == ["GOOG", "GOOGL"] and got["fin"] and got["krFin"]
    assert got["twinRanked"] is True and got["twin"] == 0                          # ranked through its other listing: not counted
    assert got["pair"] == 1 and got["fin2"] == 1 and got["low"] == 0              # one company once · financial · under the floor
    assert got["krAdd"] == 2 and got["krSame"] == 0                               # each market counts its own list
    assert got["none"] == [0, 0]


def _rank(pick, body):
    return run("""
      const L = at(null);
      const html = renderToStaticMarkup(h(UI.ModeContext.Provider, { value: { preview: false } }, h(RK.RankCard, { load: L, store: null })));
      const box = html.indexOf('data-ui-v2="rank-line"');
      const lines = box < 0 ? [] : [...html.slice(box).split('</div>')[0].matchAll(/<p[^>]*>([^<]*)<\\/p>/g)].map((m) => ent(m[1]));
      """ + body, pick=pick)


@node
@pytest.mark.parametrize("mk", ["kr", "us"])
def test_the_stable_list_says_how_many_it_leaves_out(mk):
    got = _rank({"mk": mk, "chip": "crit", "crit": "stable"},
                "out = { lines, n: RS.stableOutCount(L.data.stocks, '" + mk + "'), state: RS.critState(L.data.stocks, '" + mk + "', 'stable'),"
                " chip: (html.match(/data-crit=\"([a-zA-Z]+)\"/) || [])[1], nan: /NaN/.test(html) };")
    assert got["chip"] == "stable" and got["state"] == "rows" and got["n"] > 0 and not got["nan"], got
    line = L54US if mk == "us" else L54KR
    assert len(got["lines"]) == 2 and got["lines"][1] == fill(line, n=f"{got['n']:,}"), got["lines"]
    other = L54KR if mk == "us" else L54US
    assert not any(x.startswith(other.split("{n}")[0]) for x in got["lines"])     # the other market's words never
    assert sum(1 for x in got["lines"] if x.startswith("금융회사이거나")) == 1       # once


@node
@pytest.mark.parametrize("pick", [{"mk": "kr", "chip": "crit", "crit": "value"}, {"mk": "us", "chip": "crit", "crit": "profit"},
                                  {"mk": "kr", "chip": "cap", "crit": "stable"}])
def test_no_other_list_says_it(pick):
    got = _rank(pick, "out = { lines };")
    assert got["lines"] and not any("이 순위에서 뺐어요" in x for x in got["lines"]), got


def test_the_rank_card_wires_the_line_once_and_only_on_a_list_with_rows():
    src = read("src/v2/rank.jsx")
    assert src.count('chip === "crit" && crit === "stable" && state === "rows" && !opened ? stableOutCount(load.data.stocks, mk) : 0') == 1
    assert src.count('fill(mk === "us" ? C.rank.line.stableOutUs : C.rank.line.stableOut, { n: nf(outN) })') == 1


# ── 3. 5-2: 점검 · 종목별로 보면 ───────────────────────────────────────────────────────────────
REPORT = """
  const deckOf = (L, ts, points) => { const PXD = L.data.pxDate, imp = [], hold = [];
    for (const t of ts) { const s = L.data.stocks.find((x) => x.t === t); imp.push({ t, nk: s.nk, ccy: s.ccy === 'USD' ? 'USD' : 'KRW', qty: 10 });
      hold.push({ t, nk: s.nk, cls: s.cls, ind: s.ind || null }); }
    return { id: 'd1', name: '포트폴리오', createdAt: PXD, pxDate: PXD, kind: 'imported', settings: { points, strict: 'normal' }, holdings: hold, purchases: [], imported: imp }; };
  const rep = (L, ts, points) => { const html = renderToStaticMarkup(h(UI.ModeContext.Provider, { value: { preview: false } }, h(RP.Report, { load: L, deck: deckOf(L, ts, points) })));
    const i = html.indexOf('data-ui-v2="report-bystock"'), j = html.indexOf('data-ui-v2="report-', i + 1), sec = html.slice(i, j < 0 ? undefined : j);
    return { ten: [ui(sec, 'rpt-debt-negeq'), count(sec, L10B), count(html, L10B)], dash: ui(sec, 'rpt-dash'),
      blank: (sec.match(/data-dot="blank"/g) || []).length, cell: (sec.match(new RegExp('data-report-row="' + DU + '"[\\\\s\\\\S]*?data-cell="stable"[^>]*>(<span[^>]*>)')) || [])[1] || '',
      order: sec.indexOf('data-ui-v2="dot-legend"') < sec.indexOf('data-ui-v2="rpt-debt-negeq"'), nan: /NaN/.test(html),
      hidden: /data-ui-v2="rpt-debt-negeq" aria-hidden="true"/.test(sec) }; };
"""


@node
def test_the_by_stock_table_says_10b_once_under_its_legend():
    got = run(REPORT + """
      const L = at(DU, NEGD);
      const two = at(DU, (s) => { NEGD(s); }); const kr = two.data.stocks.find((x) => x.t === KR); kr.debt = null;   // another "–" (no data)
      const fin = DATA0.stocks.filter((s) => s.cls === 'us' && E.isFin(s) && RS.rankBase(DATA0.stocks, 'us').includes(s)).map((s) => s.t).sort()[0];
      out = { neg: rep(L, [DU, KR], { stable: 3, lowVol: 2 }), noStable: rep(L, [DU, KR], { lowVol: 3, trend: 2 }),
        other: rep(two, [DU, KR], { stable: 3 }), plain: rep(at(null), [DU, KR], { stable: 3 }),
        pos: rep(at(DU, (s) => { NEGD(s); s.qeq = 5e8; }), [DU, KR], { stable: 3 }),
        hpq: rep(at(DU, (s) => { s.qeq = -9.2e7; s.debt = null; s.roe = null; }), [DU, KR], { stable: 3 }),
        fin: rep(at(fin, NEGD), [fin, KR], { stable: 3 }),
        twice: (() => { const d = at(DU, NEGD); const u2 = d.data.stocks.filter((s) => s.cls === 'us' && E.hasGroup(s) && !E.isFin(s) && s.t !== DU
          && RS.rankBase(DATA0.stocks, 'us').some((x) => x.t === s.t)).map((s) => s.t).sort()[0]; NEGD(d.data.stocks.find((s) => s.t === u2));
          E.setDataShape(d.data); return rep(d, [DU, u2, KR], { stable: 3 }); })() };""")
    n = got["neg"]
    assert n["ten"] == [1, 1, 1] and n["blank"] == 1 and n["dash"] == 0 and n["order"] and not n["nan"], n   # its one "–" is said by 10b
    assert 'data-dot="blank"' in n["cell"] and f'aria-label="{L10B}"' in n["cell"], n["cell"]   # the cell reads the reason aloud
    assert n["hidden"], n                    # #313 review N1: so the note under the legend is hidden from screen readers (not heard twice)
    assert got["twice"]["ten"] == [1, 1, 1] and got["twice"]["blank"] == 2 and got["twice"]["dash"] == 0, got["twice"]   # once for both
    o = got["other"]
    assert o["ten"] == [1, 1, 1] and o["blank"] == 2 and o["dash"] == 1, o        # a "–" with no data still gets the dash line
    assert got["noStable"]["ten"] == [0, 0, 0]                                     # 재무 안정 not chosen: no cell, no line
    for k in ("plain", "pos", "hpq", "fin"):
        assert got[k]["ten"] == [0, 0, 0], (k, got[k])                           # a figure · not below zero · HPQ's shape · 해당 없음
    assert got["pos"]["dash"] == 1 and got["hpq"]["dash"] == 1                     # blank for another reason: the dash line, as before
    assert 'aria-label="데이터 없음"' in got["pos"]["cell"], got["pos"]["cell"]        # and the cell's label, as before (rpt.noData)


# ── 4. the old app (예전 뱁새) ─────────────────────────────────────────────────────────────────
LIVE = [
    {"t": "ZNEG", "nk": "ZNEG", "ne": "ZNEG", "cls": "us", "ccy": "USD", "fxu": True, "s": "elec", "etf": False, "price": 100.0, "beta": 1.0,
     "vol": 30, "per": 20.0, "pbr": None, "roe": None, "debt": None, "dy": 1.0, "qeq": -5e8, "mz": 50, "pz": 40},
    {"t": "ZBEF", "nk": "ZBEF", "ne": "ZBEF", "cls": "us", "ccy": "USD", "fxu": True, "s": "elec", "etf": False, "price": 100.0, "beta": 1.0,
     "vol": 30, "per": 20.0, "pbr": None, "roe": None, "debt": 1189.6, "dy": 1.0, "qeq": -5e8},                     # a file from before: debt there
    {"t": "ZHPQ", "nk": "ZHPQ", "ne": "ZHPQ", "cls": "us", "ccy": "USD", "fxu": True, "s": "elec", "etf": False, "price": 100.0, "beta": 1.0,
     "vol": 30, "per": 20.0, "pbr": 55.11, "roe": None, "debt": None, "dy": 1.0, "qeq": -9.2e7},                    # a PBR above 0
    {"t": "ZPOS", "nk": "ZPOS", "ne": "ZPOS", "cls": "us", "ccy": "USD", "fxu": True, "s": "elec", "etf": False, "price": 100.0, "beta": 1.0,
     "vol": 30, "per": 20.0, "pbr": None, "roe": None, "debt": None, "dy": 1.0, "qeq": 5e8},
    {"t": "ZETF", "nk": "ZETF", "ne": "ZETF", "cls": "us", "ccy": "USD", "fxu": True, "s": "index", "etf": True, "price": 100.0, "beta": 1.0,
     "vol": 15, "per": 20.0, "pbr": None, "roe": None, "debt": None, "dy": 1.0, "qeq": -1.0},
    {"t": "999990", "nk": "999990", "ne": "999990", "cls": "kr", "s": "semi", "etf": False, "price": 9000, "beta": 1.0, "vol": 30, "per": 9.0,
     "pbr": None, "roe": None, "debt": None, "dy": 1.0, "qeq": -1.0},
]
OLD = (f"const LIVE = {json.dumps(LIVE, ensure_ascii=False)};\n"
       f"const L51 = {json.dumps(L51, ensure_ascii=False)};\n"
       "const M = D.mergeStocks(DT.BASE_STOCKS, LIVE); const by = Object.fromEntries(M.map((s) => [s.t, s]));\n"
       "const row = (t, lang = 'ko', mode = 'pro', edits = {}) => renderToStaticMarkup(h(DT.StockRow, { s: { ...by[t], ...edits }, lang, t: (k) => k, mode,"
       " settings: DT.DEFAULT_SETTINGS, loaded: false, onAdd() {}, open: true, onToggle() {}, peers: [], updateStock() {} }));\n"
       "const tile = (html, k) => { const m = text(html).match(new RegExp(k + '\\\\n+([^\\\\n]+)')); return m ? m[1].trim() : null; };\n"
       "const view = (t, ...a) => { const html = row(t, ...a); return { n: count(html, L51), ui: (html.match(/data-fix=\"neg-eq-debt\"/g) || []).length,"
       " debt: tile(html, 'debt'), both: (html.match(/data-fix=\"neg-eq\"/g) || []).length, order: html.indexOf('\"neg-eq\"') < html.indexOf('\"neg-eq-debt\"'),"
       " px12: /data-fix=\"neg-eq-debt\" style=\"font-size:12px/.test(html), nan: /NaN/.test(html) }; };\n")


@node
def test_the_old_app_debt_tile_says_why_once_where_it_is_true():
    got = run(OLD + """out = { neg: view('ZNEG'), en: view('ZNEG', 'en'), simple: view('ZNEG', 'ko', 'simple'),
      typed: view('ZNEG', 'ko', 'pro', { x: { ...by.ZNEG.x, debt: 50 } }), before: view('ZBEF'), hpq: view('ZHPQ'), pos: view('ZPOS'),
      etf: view('ZETF'), kr: view('999990'), rows: M.filter((s) => OF.negEqDebtRow(s)).map((s) => s.t).sort() };""")
    n = got["neg"]
    assert n == {"n": 1, "ui": 1, "debt": "–", "both": 1, "order": True, "px12": True, "nan": False}, n
    assert got["en"]["n"] == 0 and got["en"]["debt"] == "–"                       # 영어 화면: no approved English line
    assert got["simple"]["n"] == 0 and got["simple"]["debt"] is None               # 간단 모드 has no tiles
    assert got["typed"]["n"] == 0 and got["typed"]["debt"] == "50%"               # never beside a figure the user typed in
    assert got["before"]["n"] == 0 and got["before"]["debt"] == "1190%"           # the figure is there: the line would not be true
    for k in ("hpq", "pos", "etf", "kr"):
        assert got[k]["n"] == 0 and got[k]["ui"] == 0, (k, got[k])
    assert got["rows"] == ["ZNEG"], got["rows"]


STK = """
  const st = (t, o) => ({ t, nk: t + '사', ne: t, cls: 'us', s: 'elec', price: 100, beta: 1, vol: 30, per: 20, dy: 1, pz: 50, vz: 60, mz: 55, qz: 70, x: {}, ...o });
  const vNEG = st('NEG', { negEq: true, vz: undefined, qz: undefined, pbr: null }), vSHORT = st('SHORT', { cls: 'kr', perShort: 1, per: null, qz: undefined });
  const vPLAIN = st('PLAIN', {}), vLOSS = st('LOSS', { per: null, qz: undefined });
  const tilt = (rows, lang = 'ko') => { const html = renderToStaticMarkup(h(DT.FactorTiltCard, { lang, t: (k) => k,
    metrics: { empty: false, rows: rows.map(([s, w]) => ({ t: s.t, mw: w * 100, wInv: w, stock: s })) } }));
    const lines = [...html.matchAll(/<div data-fix="avg-out" data-k="([^"]*)"( data-all="1")?[^>]*>([^<]*)<\\/div>/g)].map((m) => [m[1], !!m[2], ent(m[3])]);
    const bars = ['규모', '가치', '모멘텀', '퀄리티'].filter((x) => text(html).split('\\n').map((y) => y.trim()).includes(x));
    // bar: the bar whose label comes last before each line (a line inside that bar's block, under its track)
    const at = [...html.matchAll(/data-fix="avg-out"/g)].map((m) => m.index);
    const lab = ['규모', '가치', '모멘텀', '퀄리티'].map((x) => [x, html.indexOf('>' + x + '</span>')]).filter(([, i]) => i >= 0);
    const barOf = (i) => { const b = lab.filter(([, j]) => j < i); return b.length ? b[b.length - 1][0] : null; };
    return { lines, bars, n: at.length, nan: /NaN/.test(html), barsOf: at.map(barOf),
      under: lines.length ? html.indexOf('data-fix="avg-out"') > html.lastIndexOf('position:absolute') : null,
      afterBars: lines.length ? at[0] > html.lastIndexOf('position:absolute') && /<\\/div><\\/div><\\/div>/.test(html.slice(html.lastIndexOf('position:absolute'), at[0])) : null }; };
  const met = (hs, lang = 'ko', mode = 'pro') => { const m = DT.computeMetrics(hs.map(([s, mw]) => ({ t: s.t, mw, won: mw * 10000, stock: s })), 0, DT.DEFAULT_SETTINGS);
    const html = renderToStaticMarkup(h(DT.MetricsPanel, { lang, t: (k) => k, metrics: m, profile: { ready: false }, setExplain() {}, mode }));
    return { lines: [...html.matchAll(/<div data-fix="avg-out" data-k="([^"]*)"[^>]*>([^<]*)<\\/div>/g)].map((x) => [x[1], ent(x[2])]), per: m.per, nan: /NaN/.test(html),
      afterGrid: html.indexOf('data-fix="avg-out"') > html.lastIndexOf('mPer') }; };
"""


@node
def test_the_tilt_card_says_it_under_each_average_or_once_below_them():
    got = run(STK + """const vQ = st('VQ', { pz: undefined, mz: undefined }), vNEG2 = { ...vNEG, t: 'NEG2', nk: 'NEG2사', pz: undefined, mz: undefined };
    out = {
      same: tilt([[vNEG, 0.5], [vPLAIN, 0.5]]), short: tilt([[vSHORT, 0.5], [vPLAIN, 0.5]]), mixed: tilt([[vNEG, 0.3], [vSHORT, 0.3], [vPLAIN, 0.4]]),
      all: tilt([[vNEG2, 0.4], [vQ, 0.6]]), one: tilt([[{ ...vNEG2, qz: 40 }, 0.4], [{ ...vQ, qz: undefined }, 0.6]]),
      loss: tilt([[vLOSS, 0.5], [vPLAIN, 0.5]]), en: tilt([[vNEG, 0.5], [vPLAIN, 0.5]], 'en'), hidden: tilt([[vNEG, 0.8], [vPLAIN, 0.2]]),
      zero: tilt([[vNEG, 0], [vPLAIN, 1]]), kr: tilt([[st('KRN', { cls: 'kr', negEq: true, vz: undefined, qz: undefined }), 0.5], [vPLAIN, 0.5]]),
      typed: tilt([[{ ...vNEG, vz: 40, qz: 30 }, 0.5], [vPLAIN, 0.5]]) };""")
    s = got["same"]
    # #313 review B1: the stock is in the 규모 and 모멘텀 averages, so the combined line would not be true below all four bars.
    # Jack: "only if the same stocks are missing from all of them" — a line under 가치 and one under 퀄리티, none under 규모 or 모멘텀.
    assert s["bars"] == ["규모", "가치", "모멘텀", "퀄리티"] and not s["nan"], s
    assert s["lines"] == [["vz", False, fill(L55, n=1, 종목명="NEG사")], ["qz", False, fill(L55, n=1, 종목명="NEG사")]], s
    assert s["barsOf"] == ["가치", "퀄리티"], s
    a = got["all"]                                                               # every bar shown leaves out the same stock: once, below them
    assert a["bars"] == ["가치", "퀄리티"] and not a["nan"], a
    assert a["lines"] == [["vz,qz", True, fill(L55ALL, n=1, 종목명="NEG2사")]] and a["afterBars"], a
    assert got["one"]["bars"] == ["가치", "퀄리티"] and got["one"]["lines"] == [["vz", False, fill(L55, n=1, 종목명="NEG2사")]], got["one"]
    assert got["short"]["lines"] == [["qz", False, fill(L55, n=1, 종목명="SHORT사")]] and got["short"]["barsOf"] == ["퀄리티"], got["short"]
    assert got["mixed"]["lines"] == [["vz", False, fill(L55, n=1, 종목명="NEG사")], ["qz", False, fill(L55, n=2, 종목명="NEG사, SHORT사")]], got["mixed"]
    for k in ("loss", "en", "zero", "kr", "typed"):
        assert got[k]["n"] == 0, (k, got[k])                                     # out for another reason · English · no money · Korean · there
    h = got["hidden"]
    assert "가치" not in h["bars"] and "퀄리티" not in h["bars"] and h["n"] == 0, h  # an average not shown has no line


# The reviewer's case on fixture rows put through the old app's own merge (mergeStocks with its built-in list): a US company whose
# equity is below zero (DaVita-like: 규모 and 모멘텀 scores there, 가치 and 퀄리티 blanked) 40% and 삼성전자 60%.
TILT_LIVE = [
    {"t": "DVA", "nk": "DaVita Inc.", "ne": "DaVita Inc.", "cls": "us", "ccy": "USD", "fxu": True, "s": "health", "etf": False, "price": 150.0,
     "beta": 1.0, "vol": 30, "per": 12.0, "pbr": None, "roe": None, "debt": None, "dy": 0.0, "qeq": -5e8, "pz": 83, "mz": 86},
    {"t": "FDXF", "nk": "FedEx Freight Holding Company, ", "ne": "FedEx Freight Holding Company, ", "cls": "us", "ccy": "USD", "fxu": True,
     "s": "indu", "etf": False, "price": 90.0, "beta": 1.0, "vol": 30, "per": 15.0, "pbr": None, "roe": None, "debt": None, "dy": 0.0,
     "qeq": -2e8, "pz": 70},
    {"t": "IRM", "nk": "Iron Mountain Incorporated (Del", "ne": "Iron Mountain Incorporated (Del", "cls": "us", "ccy": "USD", "fxu": True,
     "s": "re", "etf": False, "price": 100.0, "beta": 1.0, "vol": 30, "per": 30.0, "pbr": None, "roe": None, "debt": None, "dy": 3.0,
     "qeq": -1e8, "pz": 75, "mz": 60},
    {"t": "005930", "cls": "kr", "s": "semi", "etf": False, "price": 70000, "beta": 1.0, "vol": 30, "per": 12.0, "pbr": 1.2, "roe": 9.0,
     "debt": 30.0, "dy": 2.0, "pz": 99, "vz": 45, "mz": 90, "qz": 80},
]
TILT = (STK + f"const TL = {json.dumps(TILT_LIVE, ensure_ascii=False)};\n"
        "const TM = D.mergeStocks(DT.BASE_STOCKS, TL); const tb = Object.fromEntries(TM.map((s) => [s.t, s]));\n")


@node
def test_the_tilt_card_with_davita_and_samsung_says_it_under_value_and_quality_only():
    got = run(TILT + """out = { dva: tilt([[tb.DVA, 0.4], [tb['005930'], 0.6]]), neg: !!tb.DVA.negEq, ss: tb['005930'].nk,
      fdxf: tilt([[tb.FDXF, 0.5], [tb['005930'], 0.5]]), two: tilt([[tb.IRM, 0.2], [tb.DVA, 0.2], [tb['005930'], 0.6]]) };""")
    assert got["neg"] and got["ss"] == "삼성전자", got
    d = got["dva"]
    assert d["bars"] == ["규모", "가치", "모멘텀", "퀄리티"] and not d["nan"], d
    assert d["lines"] == [["vz", False, fill(L55, n=1, 종목명="DaVita Inc.")], ["qz", False, fill(L55, n=1, 종목명="DaVita Inc.")]], d
    assert d["barsOf"] == ["가치", "퀄리티"], d                                     # none under 규모 or 모멘텀 (DaVita is in those averages)
    f = got["fdxf"]                                                              # #313 review S1: Yahoo's cut-off tail is trimmed
    assert f["lines"] == [["vz", False, fill(L55, n=1, 종목명="FedEx Freight Holding Company")],
                          ["qz", False, fill(L55, n=1, 종목명="FedEx Freight Holding Company")]], f
    t = got["two"]
    assert t["lines"][0] == ["vz", False, fill(L55, n=2, 종목명="Iron Mountain Incorporated, DaVita Inc.")], t


@node
def test_the_names_in_the_line_lose_yahoos_cut_off_tail_only():
    got = run(STK + """const nm = (nk, t = 'TCK') => OF.avgOutName({ t, nk });
    out = { fdxf: nm('FedEx Freight Holding Company, '), irm: nm('Iron Mountain Incorporated (Del'), clx: nm('Clorox Company (The)'),
      br: nm('Broadridge Financial Solutions,'), apo: nm('Apollo Global Management, Inc. '), el: nm('Estee Lauder Companies, Inc. (T'),
      ss: nm('삼성전자'), dva: nm('DaVita Inc.'), cytk: nm('Cytokinetics, Incorporated'), open: nm('('), none: OF.avgOutName({ t: 'TCK' }),
      blank: nm('  '), num: OF.avgOutName({ t: 5930, nk: undefined }),
      line: OF.avgOutText([{ t: 'FDXF', nk: 'FedEx Freight Holding Company, ' }, { t: 'IRM', nk: 'Iron Mountain Incorporated (Del' }]) };""")
    assert got["fdxf"] == "FedEx Freight Holding Company" and got["irm"] == "Iron Mountain Incorporated", got
    assert got["br"] == "Broadridge Financial Solutions" and got["apo"] == "Apollo Global Management, Inc.", got
    assert got["el"] == "Estee Lauder Companies, Inc.", got
    for k, want in (("clx", "Clorox Company (The)"), ("ss", "삼성전자"), ("dva", "DaVita Inc."), ("cytk", "Cytokinetics, Incorporated")):
        assert got[k] == want, (k, got[k])                                       # a whole name is never changed
    assert got["open"] == "TCK" and got["none"] == "TCK" and got["blank"] == "TCK" and got["num"] == "5930", got   # nothing left: the code
    assert got["line"] == fill(L55, n=2, 종목명="FedEx Freight Holding Company, Iron Mountain Incorporated"), got["line"]
    assert "(" not in got["line"].split("(", 1)[1].rsplit(")", 1)[0], got["line"]   # no bracket left open inside the line's own brackets


@node
def test_the_weighted_per_says_it_under_its_tile():
    got = run(STK + """out = { short: met([[vSHORT, 300], [vPLAIN, 300]]), two: met([[vSHORT, 300], [{ ...vSHORT, t: 'S2', nk: 'S2사' }, 100], [vPLAIN, 300]]),
      loss: met([[vLOSS, 300], [vPLAIN, 300]]), neg: met([[vNEG, 300], [vPLAIN, 300]]), simple: met([[vSHORT, 300], [vPLAIN, 300]], 'ko', 'simple'),
      en: met([[vSHORT, 300], [vPLAIN, 300]], 'en'), typed: met([[{ ...vSHORT, per: 15 }, 300], [vPLAIN, 300]]), zero: met([[vSHORT, 0], [vPLAIN, 300]]) };""")
    s = got["short"]
    assert s["lines"] == [["per", fill(L55, n=1, 종목명="SHORT사")]] and s["per"] == 20 and s["afterGrid"] and not s["nan"], s
    assert got["two"]["lines"] == [["per", fill(L55, n=2, 종목명="SHORT사, S2사")]], got["two"]
    for k in ("loss", "neg", "simple", "en", "typed", "zero"):
        assert got[k]["lines"] == [], (k, got[k])                                # a loss maker · a PER that is there · no PER tile · English


def test_the_old_app_wires_each_line_once():
    src = read("src/detail.jsx")
    assert src.count("<NegEqDebtLine c={s} lang={lang} style={{ marginTop: 6 }} />") == 1
    assert src.index("<NegEqLine c={s} lang={lang}") < src.index("<NegEqDebtLine c={s} lang={lang}")
    assert src.count('<AvgOutLine k="per"') == 1 and src.count("<AvgOutLine k={f.k}") == 1 and src.count('<AvgOutLine k={outKs.join(",")}') == 1
