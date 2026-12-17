# -*- coding: utf-8 -*-
"""US industry groups dropped for size get a mark (Jack's 12-16 answers, H: "Pipeline mark for the 9 dropped US groups: yes").

The daily run drops an industry group that has fewer than 5 companies in its market, even after merging it into its parent group
(fetch_data.assign_industries). Until now the app could not tell such a company from one with no industry at all, so row 48's line
'같은 업종 회사가 5곳이 안 돼 업종 안 순위는 매기지 않았어요.' never showed for it. Now:
- the pipeline marks each company of a dropped group with data.json indSmall (the group's id), and logs the count per market;
- #266 review B1 (Jack 12-16: "Use each one only where it is true"): only when the dropped group's whole family is under 5, i.e. no
  group under it was kept in that market. DOW (화학 1, merged into 화학·소재 and dropped, while 정밀화학·소재 has 12) gets no mark;
  such companies are counted in the run log instead;
- three Yahoo industries and one company the table did not map now have a group where they belong (BHP · RIO → 철강·금속,
  NXST → 엔터·콘텐츠 beside the other broadcasters (#266 review S1), RKT → 기타 금융, SN → 가전 by company);
- the app shows row 48's line (co.fit.indFew, same key, no new words) in the 8-card sheet for a marked company, in the same place
  as for a Korean company in a small group, and the map line (co.map.few, #261) where the map is left out for it. Never for a
  company with no industry at all (no mark: FISV), a 우선주, or a mark the data contradicts.
Fixture data only (no stock or day of real data is needed).
"""
import collections
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402

NODE = shutil.which("node")
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
IND_FEW = "같은 업종 회사가 5곳이 안 돼 업종 안 순위는 매기지 않았어요."      # row 48 (Jack, 2026-12-13), verbatim
MAP_FEW = "같은 업종에 비교할 회사가 5곳이 안 돼 지도를 그리지 않았어요."      # 9 b (Jack, 2026-12-15), verbatim
TABLES = F.load_industry_tables()


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def us(t, yind=None, **kw):
    s = {"t": t, "cls": "us", "etf": False, **kw}
    if yind is not None:
        s["_yind"] = yind
    return s


# ── the pipeline mark ──
def test_a_group_dropped_for_size_marks_its_companies_and_nothing_else():
    stocks = [us(f"C{i}", "Building Materials") for i in range(3)]               # 시멘트·유리·건자재 3: dropped (no parent)
    stocks += [us(f"B{i}", "Biotechnology") for i in range(5)]                    # 바이오 5: a group
    stocks += [us("NEW", "Something New"), us("NOIND"), us("SPY", "Building Materials", etf=True),
               us("FND", "Building Materials", fund=True)]
    cnt = F.assign_industries(stocks, TABLES, {}, min_members=5)
    by = {s["t"]: s for s in stocks}
    assert [by[f"C{i}"].get("indSmall") for i in range(3)] == ["cement"] * 3
    assert all("ind" not in by[f"C{i}"] and "indName" not in by[f"C{i}"] for i in range(3))
    assert all(by[f"B{i}"]["ind"] == "bio" and "indSmall" not in by[f"B{i}"] for i in range(5))
    for t in ("NEW", "NOIND", "SPY", "FND"):                                     # no industry, an unknown one, an ETF, a fund: no mark
        assert "indSmall" not in by[t] and "ind" not in by[t], t
    assert cnt["us cement 인원 부족 → 그룹 없음"] == 3 and cnt["us 없음:Something New"] == 1
    assert all("_yind" not in s for s in stocks)


def test_a_small_group_merged_into_its_parent_and_still_dropped_carries_the_parent():
    # 게임 2 + 인터넷 1 → 상위 '소프트웨어·인터넷' (3, no parent) → dropped, and no group of that family is kept: the mark is the
    # group as it was dropped (the whole family has fewer than 5 companies, so the line is true)
    stocks = [us(f"G{i}", "Electronic Gaming & Multimedia") for i in range(2)] + [us("I0", "Internet Content & Information")]
    stocks += [us(f"B{i}", "Biotechnology") for i in range(6)]                    # another family: no bearing on this one
    held = {}
    cnt = F.assign_industries(stocks, TABLES, {}, min_members=5, held=held)
    by = {s["t"]: s for s in stocks}
    assert [by[t].get("indSmall") for t in ("G0", "G1", "I0")] == ["softnet"] * 3 and "ind" not in by["G0"]
    assert all(by[f"B{i}"]["ind"] == "bio" and "indSmall" not in by[f"B{i}"] for i in range(6))
    assert cnt["us game→softnet"] == 2 and cnt["us softnet 인원 부족 → 그룹 없음"] == 3 and held == {}


def test_no_mark_when_another_group_of_the_same_family_is_kept():
    # #266 review B1, the DOW case: 화학 1 → 상위 '화학·소재' (1) → dropped, but 정밀화학·소재 6 (the same parent) is kept: 12 US
    # chemical companies share that family on the 12-15 data, so '같은 업종 회사가 5곳이 안 돼' would be false. No mark, counted.
    stocks = [us("DOW", "Chemicals")] + [us(f"P{i}", "Specialty Chemicals") for i in range(6)]
    # the same for 게임 2 beside 소프트웨어 6 (NTES · TTWO), and for a family whose own parent group keeps direct members
    stocks += [us(f"G{i}", "Electronic Gaming & Multimedia") for i in range(2)] + [us(f"S{i}", "Software - Application") for i in range(6)]
    held = {}
    cnt = F.assign_industries(stocks, TABLES, {}, min_members=5, held=held)
    by = {s["t"]: s for s in stocks}
    for t in ("DOW", "G0", "G1"):
        assert "indSmall" not in by[t] and "ind" not in by[t], t
    assert all(by[f"P{i}"]["ind"] == "spchem" for i in range(6)) and all(by[f"S{i}"]["ind"] == "software" for i in range(6))
    assert held == {("us", "chems"): ["DOW"], ("us", "softnet"): ["G0", "G1"]}
    assert cnt["us chems 인원 부족 → 그룹 없음"] == 1 and cnt["us chems 인원 부족 · 아래 그룹이 남아 표시 안 함"] == 1
    assert cnt["us softnet 인원 부족 · 아래 그룹이 남아 표시 안 함"] == 2
    # a kept group two levels down counts too: with a test table where 기계 sits under a made-up top group, 기계 1 merges up and is
    # dropped while 정밀기기·광학 6 (under 기계) is kept: no mark
    t3 = dict(TABLES, groups=dict(TABLES["groups"]))
    t3["groups"]["machinery"] = dict(TABLES["groups"]["machinery"], parent="top3")
    t3["groups"]["top3"] = {"group": "top3", "name": "시험 상위", "parent": "", "financial": "", "note": ""}
    deep = [us("M0", "Specialty Industrial Machinery")] + [us(f"X{i}", "Scientific & Technical Instruments") for i in range(6)]
    h3 = {}
    F.assign_industries(deep, t3, {}, min_members=5, held=h3)
    assert "indSmall" not in deep[0] and "ind" not in deep[0] and all(d["ind"] == "precision" for d in deep[1:])
    assert h3 == {("us", "top3"): ["M0"]}


def test_held_is_cleared_on_every_call():
    held = {("us", "old"): ["X"]}
    F.assign_industries([us(f"B{i}", "Biotechnology") for i in range(5)], TABLES, {}, min_members=5, held=held)
    assert held == {}


def test_a_group_that_merges_up_to_five_gets_a_group_and_no_mark():
    stocks = [us(f"M{i}", "Gold") for i in range(3)] + [us(f"S{i}", "Steel") for i in range(2)]
    F.assign_industries(stocks, TABLES, {}, min_members=5)
    assert all(s["ind"] == "metals" and "indSmall" not in s for s in stocks)


def test_the_mark_is_per_market_and_never_on_a_preferred_share():
    stocks = [{"t": f"9{i:04d}0", "nk": "x", "cls": "kr", "etf": False} for i in range(3)]
    stocks.append({"t": "900005", "nk": "x우", "cls": "kr", "etf": False})          # 900000 의 우선주
    stocks += [us(f"C{i}", "Building Materials") for i in range(3)]
    ksic = {f"9{i:04d}0": "23" for i in range(3)}                                    # KSIC 23 → 시멘트·유리·건자재 (국내 3)
    F.assign_industries(stocks, TABLES, ksic, min_members=5)
    by = {s["t"]: s for s in stocks}
    assert [by[f"9{i:04d}0"].get("indSmall") for i in range(3)] == ["cement"] * 3      # each market counts its own companies
    assert "indSmall" not in by["900005"] and "ind" not in by["900005"]               # 우선주: no mark (never ranked)
    assert [by[f"C{i}"].get("indSmall") for i in range(3)] == ["cement"] * 3


def test_running_again_leaves_no_old_mark():
    stocks = [us(f"C{i}", "Building Materials") for i in range(3)]
    F.assign_industries(stocks, TABLES, {}, min_members=5)
    assert all(s.get("indSmall") == "cement" for s in stocks)
    for i in range(2):                                                              # the group reaches 5 the next time
        stocks.append(us(f"D{i}", "Building Materials"))
    for s in stocks:
        s["_yind"] = "Building Materials"
    F.assign_industries(stocks, TABLES, {}, min_members=5)
    assert all(s.get("ind") == "cement" and "indSmall" not in s for s in stocks)
    gone = [us("X", "Something New", indSmall="cement")]                             # a mark from an earlier call, no group now
    F.assign_industries(gone, TABLES, {}, min_members=5)
    assert "indSmall" not in gone[0]


def test_the_log_counts_each_market_even_at_zero():
    stocks = [us(f"C{i}", "Building Materials") for i in range(3)] + [us("G0", "Electronic Gaming & Multimedia")]
    stocks += [us(f"S{i}", "Software - Application") for i in range(5)]
    held = {}
    F.assign_industries(stocks, TABLES, {}, min_members=5, held=held)
    lines = F.ind_small_lines(stocks, TABLES["groups"], held)
    assert len(lines) == 4
    assert lines[0].startswith("· 업종 회사가 5곳이 안 되는 미국 회사: 3 (")
    assert "시멘트·유리·건자재 cement 3: C0·C1·C2" in lines[0] and "G0" not in lines[0]      # 게임 1 beside 소프트웨어 5: no mark
    assert lines[1] == "· 업종 회사가 5곳이 안 되는 국내 회사: 0"
    # the companies left unmarked because a group of the same family was kept are logged too, with that group (#266 review B1)
    assert lines[2].startswith("· 그룹이 빠졌지만 아래 그룹이 남아 표시하지 않은 미국 회사: 1 (")
    assert "소프트웨어·인터넷 softnet 1: G0 ← 남은 그룹 소프트웨어 software 5" in lines[2]
    assert lines[3] == "· 그룹이 빠졌지만 아래 그룹이 남아 표시하지 않은 국내 회사: 0"
    assert F.ind_small_lines([], TABLES["groups"]) == ["· 업종 회사가 5곳이 안 되는 미국 회사: 0", "· 업종 회사가 5곳이 안 되는 국내 회사: 0"]
    assert F.ind_small_lines([], TABLES["groups"], {}) == ["· 업종 회사가 5곳이 안 되는 미국 회사: 0", "· 업종 회사가 5곳이 안 되는 국내 회사: 0",
                                                         "· 그룹이 빠졌지만 아래 그룹이 남아 표시하지 않은 미국 회사: 0",
                                                         "· 그룹이 빠졌지만 아래 그룹이 남아 표시하지 않은 국내 회사: 0"]


def test_the_daily_run_logs_the_count_right_after_assigning_groups():
    src = read("fetch_data.py")
    main = src[src.index("ind_held = {}"):]
    assert main.index("icnt = assign_industries(kr + us, tables, ksic, products=kmeta.get(\"_prod\"), held=ind_held)") \
        < main.index("for line in ind_small_lines(kr + us, tables[\"groups\"], ind_held):") < main.index("miss = {k: v for k, v in icnt.items()")


def test_the_mark_reaches_data_json_as_plain_text():
    stocks = [us(f"C{i}", "Building Materials", price=1.0) for i in range(3)]
    F.assign_industries(stocks, TABLES, {}, min_members=5)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "data.json")
        F.write_json(p, {"stocks": stocks})
        with open(p, encoding="utf-8") as f:
            back = json.load(f)
    assert [s["indSmall"] for s in back["stocks"]] == ["cement"] * 3


# ── the mapping (Jack 12-16 H: "map the 5 Yahoo industries", only where they belong) ──
def test_the_new_yahoo_industries_and_sharkninja_map_where_they_belong():
    um, over, g = TABLES["usmap"], TABLES["over"], TABLES["groups"]
    assert um["Other Industrial Metals & Mining"] == "metals"           # BHP · RIO: iron ore, copper, aluminium → 철강·금속 (umbrella)
    # NXST (TV stations): beside the broadcasters Yahoo files under Entertainment (FOX · FOXA · SKYD · DIS · SIRI), not with the
    # three advertising agencies (#266 review S1)
    assert um["Broadcasting"] == "entertainment" and um["Entertainment"] == "entertainment"
    assert um["Mortgage Finance"] == "finance"                           # RKT: a lender, not a bank: KSIC 649 기타 금융업 is finance
    assert TABLES["kmap"]["649"] == "finance" and g["finance"]["financial"] == "yes"
    assert over["SN"][0] == "appliance" and over["SN"][1]               # SharkNinja by company: KSIC 285 가정용 기기 is 가전
    assert TABLES["kmap"]["285"] == "appliance"
    assert "Furnishings, Fixtures & Appliances" not in um                # that Yahoo industry also holds furniture makers


def test_the_mapped_companies_join_their_groups():
    stocks = [us("BHP", "Other Industrial Metals & Mining"), us("RIO", "Other Industrial Metals & Mining")]
    stocks += [us(f"M{i}", "Gold") for i in range(3)] + [us(f"S{i}", "Steel") for i in range(2)]
    stocks += [us("RKT", "Mortgage Finance")] + [us(f"F{i}", "Credit Services") for i in range(5)]
    stocks += [us("SN", "Furnishings, Fixtures & Appliances"), us("WHO", "Furnishings, Fixtures & Appliances")]
    stocks += [us(f"H{i}", "Computer Hardware") for i in range(5)]
    stocks += [us("NXST", "Broadcasting")] + [us(f"A{i}", "Advertising Agencies") for i in range(3)]
    stocks += [us(f"E{i}", "Entertainment") for i in range(6)]
    held = {}
    cnt = F.assign_industries(stocks, TABLES, {}, min_members=5, held=held)
    by = {s["t"]: s for s in stocks}
    assert by["BHP"]["ind"] == by["RIO"]["ind"] == by["M0"]["ind"] == by["S0"]["ind"] == "metals"
    assert by["BHP"]["indName"] == "철강·금속"
    assert by["RKT"]["ind"] == "finance" and by["SN"]["ind"] == "hardware"         # 가전 alone merges into 전자·하드웨어
    assert "ind" not in by["WHO"] and "indSmall" not in by["WHO"]                  # the override is for SharkNinja only
    assert cnt["us 없음:Furnishings, Fixtures & Appliances"] == 1                   # and the next such company is logged
    # NXST joins 엔터·콘텐츠 (6 + 1); 미디어·광고 3 is dropped, but its family keeps 엔터·콘텐츠: no mark, counted (#266 review B1)
    assert by["NXST"]["ind"] == by["E0"]["ind"] == "entertainment" and "indSmall" not in by["NXST"]
    assert all("indSmall" not in by[t] and "ind" not in by[t] for t in ("A0", "A1", "A2"))
    assert held == {("us", "mediaent"): ["A0", "A1", "A2"]}
    assert all(n >= 5 for n in collections.Counter(s["ind"] for s in stocks if s.get("ind")).values())


# ── the app (run in Node) ──
MODS = {"E": "src/v2/engine.js", "K": "src/v2/company.js", "CO": "src/v2/company.jsx", "CT": "src/v2/cotabs.jsx", "CP": "src/copy/v2.js",
        "UI": "src/v2/ui.jsx", "Y": "src/v2/y2022.js"}
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-ussmall-")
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
    "const { E, K, CO, CT, CP, UI, Y } = B; const C2 = CP.C;\n"
    "console.warn = () => {}; console.info = () => {};\n"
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
    # the scene, picked by rule from the fixture (no stock named): the largest US group's first listings with ROE and a PBR
    "const usCo = DATA0.stocks.filter((s) => s.cls === 'us' && E.inUniverse(s) && E.hasGroup(s));\n"
    "const sizes = new Map(); for (const s of usCo) sizes.set(s.ind, (sizes.get(s.ind) || 0) + 1);\n"
    "const big = [...sizes.entries()].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1))[0][0];\n"
    "const pick = usCo.filter((s) => s.ind === big && s.roe != null && s.pbr > 0).map((s) => s.t).sort();\n"
    "const SMALL = pick.slice(0, 3), BARE = pick[3], KEEP = pick[4];\n"
    # SMALL: a group the daily run dropped for size (indSmall 'cement', 3 companies) · BARE: no industry at all (no mark)
    "const scene = (f = () => {}) => { const d = clone(DATA0), c = clone(CORP0);\n"
    "  for (const s of d.stocks) { if (SMALL.includes(s.t)) { delete s.ind; delete s.indName; s.indSmall = 'cement'; }\n"
    "    if (s.t === BARE) { delete s.ind; delete s.indName; } }\n"
    "  f(d); return mk(d, c); };\n"
    "const S = (L, t) => L.data.stocks.find((x) => x.t === t);\n"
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


node = pytest.mark.skipif(NODE is None, reason="node is not installed")


@node
def test_the_lines_are_the_existing_keys():
    got = run("out = [C2.co.fit.indFew, C2.co.map.few, SMALL.length, !!BARE, !!KEEP];")
    assert got == [IND_FEW, MAP_FEW, 3, True, True]


@node
def test_small_group_of_reads_the_mark_only_where_the_data_agrees():
    got = run("""
      const L = scene(), st = L.data.stocks;
      const g = (t, L2 = L) => { const r = K.smallGroupOf(L2.data.stocks, S(L2, t)); return r ? r.map((x) => x.t).sort() : null; };
      out = { small: g(SMALL[0]), bare: g(BARE), keep: g(KEEP),
        // the mark names a group a listing of the market still has as its own: not dropped, no line
        kept: g(SMALL[0], scene((d) => { d.stocks.find((x) => x.t === KEEP).ind = 'cement'; })),
        // five listings carry it: not fewer than 5, no line
        five: g(SMALL[0], scene((d) => { for (const x of d.stocks.filter((x) => x.cls === 'us' && x.ind === big && E.inUniverse(x)).slice(0, 2)) { delete x.ind; x.indSmall = 'cement'; } })),
        // a Korean listing with the same mark is another market
        kr: g(SMALL[0], scene((d) => { const x = d.stocks.find((x) => x.cls === 'kr' && E.inUniverse(x)); x.indSmall = 'cement'; delete x.ind; })),
        // a company that has a group of its own, and a catch-all or blank mark, are never read
        own: K.smallGroupOf(st, { ...S(L, SMALL[0]), ind: big }), etc: K.smallGroupOf(st, { ...S(L, SMALL[0]), indSmall: 'etc' }),
        blank: K.smallGroupOf(st, { ...S(L, SMALL[0]), indSmall: '' }), pref: K.smallGroupOf(st, { ...S(L, SMALL[0]), cls: 'kr', t: '900005' }),
        fund: K.smallGroupOf(st, { ...S(L, SMALL[0]), cls: 'bond' }),
        mapFew: [K.roePbrMapFewSmall(S(L, SMALL[0]), K.smallGroupOf(st, S(L, SMALL[0]))), K.roePbrMapFewSmall(S(L, BARE), K.smallGroupOf(st, S(L, BARE))),
          K.roePbrMapFewSmall({ ...S(L, SMALL[0]), roe: null }, K.smallGroupOf(st, S(L, SMALL[0]))),
          K.roePbrMapFewSmall({ ...S(L, SMALL[0]), pbr: 0 }, K.smallGroupOf(st, S(L, SMALL[0])))] };
      out.SMALL = SMALL;""")
    assert got["small"] == sorted(got["SMALL"])
    assert got["bare"] is None and got["keep"] is None
    for k in ("kept", "five", "own", "etc", "blank", "pref", "fund"):
        assert got[k] is None, (k, got[k])
    assert got["kr"] == sorted(got["SMALL"])                           # the Korean listing does not count in the US group
    assert got["mapFew"] == [True, False, False, False]               # own ROE and PBR needed; never without the mark


@node
def test_a_mark_the_data_contradicts_is_said_in_the_console():
    # #266 review N1: no line for it (as before), and one console warning per group and data load naming the stock and the mark
    got = run("""
      const seen = []; console.warn = (...a) => seen.push(a.join(' '));
      const L = scene((d) => { d.stocks.find((x) => x.t === KEEP).ind = 'cement'; });
      const r1 = K.smallGroupOf(L.data.stocks, S(L, SMALL[0])), r2 = K.smallGroupOf(L.data.stocks, S(L, SMALL[1]));
      const n1 = seen.length;
      const ok = scene(); const r3 = K.smallGroupOf(ok.data.stocks, S(ok, SMALL[0]));
      out = { r1, r2, r3: !!r3, n1, seen, first: SMALL[0] };""")
    assert got["r1"] is None and got["r2"] is None and got["r3"] is True
    assert got["n1"] == 1 and len(got["seen"]) == 1, got["seen"]
    assert got["first"] in got["seen"][0] and '"cement"' in got["seen"][0] and "still has that group" in got["seen"][0]


@node
def test_the_map_card_says_why_for_a_marked_company_and_not_for_one_with_no_industry():
    got = run("""
      const one = (L, t) => { const html = page(L, t, 'value-more');
        return [ui(html, 'co-map-few'), ui(html, 'co-map-few-line'), count(html, C2.co.map.few), ui(html, 'co-map'), count(html, C2.co.map.title)]; };
      const L = scene();
      out = { small: one(L, SMALL[0]), bare: one(L, BARE), keep: one(L, KEEP),
        noRoe: one(scene((d) => { d.stocks.find((x) => x.t === SMALL[0]).roe = null; }), SMALL[0]),
        before: one(mk(clone(DATA0), clone(CORP0)), SMALL[0]) };""")
    assert got["small"] == [1, 1, 1, 0, 1], got["small"]                # the card's title with the line, no map
    assert got["bare"][:4] == [0, 0, 0, 0], got["bare"]                 # no industry: no card, no line (as before)
    assert got["noRoe"][:4] == [0, 0, 0, 0], got["noRoe"]               # no own ROE: the map is out for that, no line
    assert got["keep"][:4] == [0, 0, 0, 1] and got["before"][:4] == [0, 0, 0, 1]   # a group of 5 or more: the map as before


@node
def test_the_sheet_line_is_wired_next_to_the_korean_one_and_only_for_a_mark():
    src = read("src/v2/company.jsx")
    fit = src.split("function Fit(", 1)[1].split("\n}\n", 1)[0]
    old = '{ind.few && hasGroup(s) && !pref && F.indFew && <Note data-ui-v2="co-fit-ind-few" style={{ marginTop: 0 }}>{F.indFew}</Note>}'
    new = '{ind.few && !hasGroup(s) && small && !pref && F.indFew && <Note data-ui-v2="co-fit-ind-few" style={{ marginTop: 0 }}>{F.indFew}</Note>}'
    assert fit.count(old) == 1 and fit.count(new) == 1
    assert "const small = useMemo(() => smallGroupOf(load.data.stocks, s), [load, s]);" in fit
    sheet = fit.split("<BottomSheet", 1)[1]
    assert sheet.index(old) < sheet.index(new) < sheet.index("RANK_CARDS.map(")       # right after the Korean one, above the rows
    assert fit.split("<BottomSheet", 1)[0].count("co-fit-ind-few") == 0              # the sheet only, as for Korean companies
    # the condition the sheet uses, on the scene: the marked company has no switch (few) and a dropped group; the bare one has none
    got = run("""
      const L = scene();
      const cond = (t) => { const s = S(L, t), ind = K.cardRanks(s, L.data.stocks, 'ind');
        return [!!ind.few, E.hasGroup(s), !!K.smallGroupOf(L.data.stocks, s), E.isPreferred(s)]; };
      out = { small: cond(SMALL[0]), bare: cond(BARE), keep: cond(KEEP) };""")
    assert got["small"] == [True, False, True, False]
    assert got["bare"] == [True, False, False, False]
    assert got["keep"] == [False, True, False, False]


@pytest.mark.parametrize("built", ["app.html", "app-preview.html"])
def test_no_new_words_in_the_built_app(built):
    html = read(built)
    assert html.count(IND_FEW) == 1 and html.count(MAP_FEW) == 1, built        # the same keys, once each (no new copy)
    assert "indSmall" in html, built                                            # the app reads the mark
