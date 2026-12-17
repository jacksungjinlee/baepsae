# -*- coding: utf-8 -*-
"""US companies whose own fine industry has fewer than 5 US companies (Jack's 12-17 answers, design chat item 2).

APP · OMC · TTD (미디어·광고 3), NTES · TTWO (게임 2) and DOW (화학 1) have no industry group: their own group has fewer than 5 US
companies, and the wider group it merges into (미디어·엔터 · 소프트웨어·인터넷 · 화학·소재) is dropped too, while a group under that
wider group (엔터·콘텐츠 · 소프트웨어 · 정밀화학·소재) has 5 or more and is kept on its own. #266 left them without a mark on purpose
(review B1: '같은 업종 회사가 5곳이 안 돼' would not be true, since the family has more than 5). Now:
- the pipeline marks each such US company with data.json indFine (its own fine group's id, the group the table first gave it), but only
  when fewer than 5 US companies have that fine group; never a Korean company (the lines say '미국 회사'), never with indSmall, never on a
  company with a group, an ETF or a fund; every run clears the old mark, so a company whose group later reaches 5 loses it; the run log
  counts them;
- the app shows Jack's three lines for a marked company, where the data agrees with the mark (company.js fineGroupOf): in the 8-card
  sheet in the switch's place, in the 가치 자세히 map card (title kept) when the company has its own ROE and a PBR, and on the 가치 tab
  under the headline '업종과 비교할 자료가 부족해요'. Never by ticker.
Fixture data only (no stock or day of real data is needed).
"""
import json
import os
import shutil
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402
import test_us_small_groups as T  # noqa: E402  (its fixture-data Node harness: bundle, page renderer, the scene's picks)

FIT = "세부 업종이 같은 미국 회사가 5곳이 안 돼 업종 안 순위는 매기지 않았어요."      # Jack, 2026-12-17 (design chat item 2), verbatim
MAP = "세부 업종이 같은 미국 회사가 5곳이 안 돼 지도를 그리지 않았어요."             # Jack, 2026-12-17 (design chat item 2), verbatim
VAL = "세부 업종이 같은 미국 회사가 5곳이 안 돼 업종과 비교하지 않았어요."           # Jack, 2026-12-17 (design chat item 2), verbatim
TABLES = F.load_industry_tables()
us, read, run, node = T.us, T.read, T.run, T.node


@pytest.fixture(autouse=True, scope="module")
def cleanup():
    yield
    if "p" in T._B:
        shutil.rmtree(T._B.pop("p"), ignore_errors=True)


def six():
    """The six companies' shapes on the 12-16 data, smaller: 광고 3 beside 엔터 6, 게임 2 beside 소프트웨어 6, 화학 1 beside 정밀화학 6."""
    s = [us(f"A{i}", "Advertising Agencies") for i in range(3)] + [us(f"E{i}", "Entertainment") for i in range(6)]
    s += [us(f"G{i}", "Electronic Gaming & Multimedia") for i in range(2)] + [us(f"S{i}", "Software - Application") for i in range(6)]
    s += [us("DOW", "Chemicals")] + [us(f"P{i}", "Specialty Chemicals") for i in range(6)]
    return s


# ── the pipeline mark ──
def test_the_six_shapes_get_their_own_fine_group_and_nothing_else():
    stocks = six()
    held = {}
    cnt = F.assign_industries(stocks, TABLES, {}, min_members=5, held=held)
    by = {s["t"]: s for s in stocks}
    assert [by[f"A{i}"].get("indFine") for i in range(3)] == ["media"] * 3
    assert [by[f"G{i}"].get("indFine") for i in range(2)] == ["game"] * 2
    assert by["DOW"].get("indFine") == "chem"
    for t in ("A0", "A1", "A2", "G0", "G1", "DOW"):                     # no group and no indSmall (#266 review B1 stays)
        assert "ind" not in by[t] and "indName" not in by[t] and "indSmall" not in by[t], t
    for t in [f"E{i}" for i in range(6)] + [f"S{i}" for i in range(6)] + [f"P{i}" for i in range(6)]:
        assert by[t]["ind"] in ("entertainment", "software", "spchem") and "indFine" not in by[t], t
    assert held == {("us", "mediaent"): ["A0", "A1", "A2"], ("us", "softnet"): ["G0", "G1"], ("us", "chems"): ["DOW"]}
    assert cnt["us media 세부 업종 인원 부족 → indFine"] == 3 and cnt["us game 세부 업종 인원 부족 → indFine"] == 2
    assert cnt["us chem 세부 업종 인원 부족 → indFine"] == 1
    assert all("_yind" not in s for s in stocks)


def test_no_fine_mark_where_the_whole_family_is_small_or_on_rows_that_are_not_us_companies():
    # the whole family under 5: indSmall as before (#266), never indFine with it
    stocks = [us(f"C{i}", "Building Materials") for i in range(3)]
    stocks += [us(f"G{i}", "Electronic Gaming & Multimedia") for i in range(2)] + [us("I0", "Internet Content & Information")]
    # ETF and fund rows, a company with no industry and one with an unknown industry, in the six's industries
    stocks += [us("SPY", "Advertising Agencies", etf=True), us("FND", "Chemicals", fund=True), us("NOIND"), us("NEW", "Something New")]
    stocks += [us(f"E{i}", "Entertainment") for i in range(6)]
    F.assign_industries(stocks, TABLES, {}, min_members=5)
    by = {s["t"]: s for s in stocks}
    assert [by[f"C{i}"].get("indSmall") for i in range(3)] == ["cement"] * 3
    assert [by[t].get("indSmall") for t in ("G0", "G1", "I0")] == ["softnet"] * 3
    assert all("indFine" not in s for s in stocks), [s["t"] for s in stocks if "indFine" in s]


def test_never_a_korean_company():
    # the same shape in Korea (화학 1 beside 정밀화학 6 by KSIC): no mark, the line says '미국 회사'
    kr = [{"t": f"9{i:04d}0", "nk": "x", "cls": "kr", "etf": False} for i in range(7)]
    ksic = {kr[0]["t"]: "201"} | {s["t"]: "203" for s in kr[1:]}
    held = {}
    F.assign_industries(kr, TABLES, ksic, min_members=5, held=held)
    assert held == {("kr", "chems"): [kr[0]["t"]]}
    assert "ind" not in kr[0] and "indFine" not in kr[0] and "indSmall" not in kr[0]
    assert all(s["ind"] == "spchem" and "indFine" not in s for s in kr[1:])


def test_never_on_a_company_whose_own_group_is_above_a_kept_group():
    # #273 review N1: 비철금속 reaches 5 on its own and is kept; 철강·금속 (BHP · RIO directly, plus 철강 NUE · STLD) is dropped.
    # BHP · RIO's own group is 철강·금속 itself, the umbrella over the kept 비철금속: no mark (only a lowest-level group, like the six).
    # NUE · STLD's own group 철강 is a lowest-level group with 2 US companies: the six's shape, so they keep the mark.
    stocks = [us(f"M{i}", ("Gold", "Copper", "Aluminum")[i % 3]) for i in range(5)]
    stocks += [us("BHP", "Other Industrial Metals & Mining"), us("RIO", "Other Industrial Metals & Mining")]
    stocks += [us("NUE", "Steel"), us("STLD", "Steel")]
    held = {}
    cnt = F.assign_industries(stocks, TABLES, {}, min_members=5, held=held)
    by = {s["t"]: s for s in stocks}
    assert all(by[f"M{i}"]["ind"] == "metal" and "indFine" not in by[f"M{i}"] for i in range(5))
    for t in ("BHP", "RIO"):
        assert "indFine" not in by[t] and "indSmall" not in by[t] and "ind" not in by[t], by[t]
    assert [by[t].get("indFine") for t in ("NUE", "STLD")] == ["steel", "steel"]
    assert held == {("us", "metals"): ["BHP", "RIO", "NUE", "STLD"]}                # all four stay on #266's held log line
    assert cnt["us steel 세부 업종 인원 부족 → indFine"] == 2 and "us metals 세부 업종 인원 부족 → indFine" not in cnt
    assert F.ind_fine_lines(stocks, TABLES["groups"]).startswith("· 세부 업종이 5곳이 안 되는 미국 회사: 2 (철강 steel 2: NUE·STLD) — ")


def test_running_again_clears_the_mark_and_a_group_that_reaches_five_loses_it():
    stocks = six()
    F.assign_industries(stocks, TABLES, {}, min_members=5)
    assert sum(1 for s in stocks if "indFine" in s) == 6
    stocks += [us(f"A{i}", "Advertising Agencies") for i in range(3, 5)]           # 광고 reaches 5: a group of its own
    for s in stocks:
        s["_yind"] = {"A": "Advertising Agencies", "E": "Entertainment", "G": "Electronic Gaming & Multimedia",
                      "S": "Software - Application", "D": "Chemicals", "P": "Specialty Chemicals"}[s["t"][0]]
    F.assign_industries(stocks, TABLES, {}, min_members=5)
    by = {s["t"]: s for s in stocks}
    assert all(by[f"A{i}"]["ind"] == "media" and "indFine" not in by[f"A{i}"] for i in range(5))
    assert [by[t].get("indFine") for t in ("G0", "G1", "DOW")] == ["game", "game", "chem"]
    gone = [us("X", "Something New", indFine="media")]                             # a mark from an earlier call, no group now
    F.assign_industries(gone, TABLES, {}, min_members=5)
    assert "indFine" not in gone[0]


def test_the_log_line_counts_them_even_at_zero():
    stocks = six()
    F.assign_industries(stocks, TABLES, {}, min_members=5)
    line = F.ind_fine_lines(stocks, TABLES["groups"])
    assert line == ("· 세부 업종이 5곳이 안 되는 미국 회사: 6 (미디어·광고 media 3: A0·A1·A2 · 게임 game 2: G0·G1 · 화학 chem 1: DOW)"
                    " — data.json indFine (앱이 '세부 업종이 같은 미국 회사가 5곳이 안 돼 …' 줄을 붙여요)"), line
    assert F.ind_fine_lines([], TABLES["groups"]) == "· 세부 업종이 5곳이 안 되는 미국 회사: 0"
    # a Korean row carrying the field (never written by the run) is not counted
    assert F.ind_fine_lines([{"t": "900000", "cls": "kr", "indFine": "chem"}], TABLES["groups"]) == "· 세부 업종이 5곳이 안 되는 미국 회사: 0"


def test_the_daily_run_logs_it_right_after_the_small_group_lines():
    src = read("fetch_data.py")
    main = src[src.index("ind_held = {}"):]
    a = main.index("for line in ind_small_lines(kr + us, tables[\"groups\"], ind_held):")
    b = main.index("log(ind_fine_lines(kr + us, tables[\"groups\"]))")
    assert a < b < main.index("miss = {k: v for k, v in icnt.items()")


def test_the_mark_reaches_data_json_as_plain_text():
    stocks = [dict(s, price=1.0) for s in six()]
    F.assign_industries(stocks, TABLES, {}, min_members=5)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "data.json")
        F.write_json(p, {"stocks": stocks})
        with open(p, encoding="utf-8") as f:
            back = json.load(f)
    assert sorted((s["t"], s["indFine"]) for s in back["stocks"] if "indFine" in s) == [
        ("A0", "media"), ("A1", "media"), ("A2", "media"), ("DOW", "chem"), ("G0", "game"), ("G1", "game")]


# ── the app (run in Node, on the fixture data; the scene's companies are picked by rule in test_us_small_groups) ──
# FINE: three listings of the largest US group made into a fine group 'game' (no US listing of the fixture has it; Korean game
# companies do, and are another market) · BARE: no industry
# at all (no mark) · KEEP: still in its group of 5 or more · SMALL marks (indSmall) are made where a test needs them.
FINE_SCENE = (
    "const NOGAME = DATA0.stocks.every((s) => (s.cls !== 'us' || s.ind !== 'game') && s.indFine == null && s.indSmall == null);\n"
    "const fine = (f = () => {}) => { const d = clone(DATA0), c = clone(CORP0);\n"
    "  for (const s of d.stocks) { if (SMALL.includes(s.t)) { delete s.ind; delete s.indName; s.indFine = 'game'; }\n"
    "    if (s.t === BARE) { delete s.ind; delete s.indName; } }\n"
    "  f(d); return mk(d, c); };\n"
)


def frun(body):
    return run(FINE_SCENE + body)


@node
def test_the_lines_are_jacks():
    got = frun("out = [C2.co.fit.indFine, C2.co.map.fine, C2.co.value.fine, NOGAME, SMALL.length, !!BARE, !!KEEP];")
    assert got == [FIT, MAP, VAL, True, 3, True, True]


@node
def test_fine_group_of_reads_the_mark_only_where_the_data_agrees():
    got = frun("""
      const L = fine(), st = L.data.stocks;
      const g = (t, L2 = L) => { const r = K.fineGroupOf(L2.data.stocks, S(L2, t)); return r ? r.map((x) => x.t).sort() : null; };
      out = { fine: g(SMALL[0]), bare: g(BARE), keep: g(KEEP),
        // a US listing still has that group as its own: no line
        kept: g(SMALL[0], fine((d) => { d.stocks.find((x) => x.t === KEEP).ind = 'game'; })),
        // five listings carry it: not fewer than 5, no line
        five: g(SMALL[0], fine((d) => { for (const x of d.stocks.filter((x) => x.cls === 'us' && x.ind === big && E.inUniverse(x)).slice(0, 2)) { delete x.ind; x.indFine = 'game'; } })),
        // a Korean listing with the mark is never read, and does not count
        krOwn: K.fineGroupOf(st, { ...S(L, SMALL[0]), cls: 'kr', t: '900000' }),
        kr: g(SMALL[0], fine((d) => { const x = d.stocks.find((x) => x.cls === 'kr' && E.inUniverse(x)); x.indFine = 'game'; delete x.ind; })),
        // a company with a group of its own, one marked indSmall too, a catch-all or blank mark, a fund: never read
        own: K.fineGroupOf(st, { ...S(L, SMALL[0]), ind: big }), withSmall: K.fineGroupOf(st, { ...S(L, SMALL[0]), indSmall: 'cement' }),
        etc: K.fineGroupOf(st, { ...S(L, SMALL[0]), indFine: 'etc' }), blank: K.fineGroupOf(st, { ...S(L, SMALL[0]), indFine: '' }),
        fund: K.fineGroupOf(st, { ...S(L, SMALL[0]), cls: 'bond' }),
        map: [K.roePbrMapFine(S(L, SMALL[0]), K.fineGroupOf(st, S(L, SMALL[0]))), K.roePbrMapFine(S(L, BARE), K.fineGroupOf(st, S(L, BARE))),
          K.roePbrMapFine({ ...S(L, SMALL[0]), roe: null }, K.fineGroupOf(st, S(L, SMALL[0]))),
          K.roePbrMapFine({ ...S(L, SMALL[0]), pbr: 0 }, K.fineGroupOf(st, S(L, SMALL[0])))] };
      out.SMALL = SMALL;""")
    assert got["fine"] == sorted(got["SMALL"])
    assert got["bare"] is None and got["keep"] is None
    for k in ("kept", "five", "krOwn", "own", "withSmall", "etc", "blank", "fund"):
        assert got[k] is None, (k, got[k])
    assert got["kr"] == sorted(got["SMALL"])
    assert got["map"] == [True, False, False, False]                   # own ROE and PBR needed; never without the mark


@node
def test_a_mark_the_data_contradicts_is_said_in_the_console():
    got = frun("""
      const seen = []; console.warn = (...a) => seen.push(a.join(' '));
      const L = fine((d) => { d.stocks.find((x) => x.t === KEEP).ind = 'game'; });
      const r1 = K.fineGroupOf(L.data.stocks, S(L, SMALL[0])), r2 = K.fineGroupOf(L.data.stocks, S(L, SMALL[1]));
      const n1 = seen.length;
      const ok = fine(); const r3 = K.fineGroupOf(ok.data.stocks, S(ok, SMALL[0]));
      out = { r1, r2, r3: !!r3, n1, seen, first: SMALL[0] };""")
    assert got["r1"] is None and got["r2"] is None and got["r3"] is True
    assert got["n1"] == 1 and len(got["seen"]) == 1, got["seen"]
    assert got["first"] in got["seen"][0] and '"game"' in got["seen"][0] and "still has that group" in got["seen"][0]


@node
def test_the_map_card_says_why_for_a_marked_company_only():
    got = frun("""
      const one = (L, t) => { const html = page(L, t, 'value-more');
        return [ui(html, 'co-map-fine'), ui(html, 'co-map-fine-line'), count(html, C2.co.map.fine), ui(html, 'co-map'),
                count(html, C2.co.map.title), ui(html, 'co-map-few'), count(html, C2.co.map.few)]; };
      const L = fine();
      out = { fine: one(L, SMALL[0]), bare: one(L, BARE), keep: one(L, KEEP),
        noRoe: one(fine((d) => { d.stocks.find((x) => x.t === SMALL[0]).roe = null; }), SMALL[0]),
        noPbr: one(fine((d) => { d.stocks.find((x) => x.t === SMALL[0]).pbr = null; }), SMALL[0]),
        small: one(scene(), SMALL[0]), before: one(mk(clone(DATA0), clone(CORP0)), SMALL[0]) };""")
    assert got["fine"] == [1, 1, 1, 0, 1, 0, 0], got["fine"]           # the card's title with his line, no map, no other line
    assert got["bare"][:4] == [0, 0, 0, 0] and got["bare"][5:] == [0, 0], got["bare"]
    assert got["noRoe"][:4] == [0, 0, 0, 0] and got["noPbr"][:4] == [0, 0, 0, 0]
    assert got["small"][:3] == [0, 0, 0] and got["small"][5:] == [1, 1]   # indSmall: #266's line, not this one
    assert got["keep"][:4] == [0, 0, 0, 1] and got["before"][:4] == [0, 0, 0, 1]   # a group of 5 or more: the map as before


@node
def test_the_value_tab_says_why_under_the_headline_for_a_marked_company_only():
    got = frun("""
      const one = (L, t) => { const html = page(L, t, 'value'), x = text(html);
        const h = x.indexOf(C2.co.value.head.few), l = x.indexOf(C2.co.value.fine);
        return [ui(html, 'co-value-fine'), count(html, C2.co.value.fine), count(html, C2.co.value.head.few), h >= 0 && l > h,
                (html.match(/data-ui-v2="co-value" data-rule="([a-z]+)"/) || [])[1]]; };
      const L = fine();
      out = { fine: SMALL.map((t) => one(L, t)), bare: one(L, BARE), keep: one(L, KEEP),
        noPbr: one(fine((d) => { d.stocks.find((x) => x.t === SMALL[0]).pbr = null; }), SMALL[0]),
        small: one(scene(), SMALL[0]), other: one(L, SMALL[0]) && [page(L, SMALL[0]), page(L, SMALL[0], 'earn'), page(L, SMALL[0], 'div')]
          .map((h) => count(h, C2.co.value.fine) + count(h, C2.co.map.fine) + count(h, C2.co.fit.indFine)) };""")
    assert got["fine"] == [[1, 1, 1, True, "few"]] * 3, got["fine"]   # once, under '업종과 비교할 자료가 부족해요'
    assert got["bare"][:2] == [0, 0] and got["bare"][4] == "few"       # no industry at all: the headline without the line, as before
    assert got["keep"][:3] == [0, 0, 0]
    assert got["noPbr"][:3] == [0, 0, 0] and got["noPbr"][4] == "na"   # no PBR: no headline, no line
    assert got["small"][:2] == [0, 0]                                  # indSmall: not this line
    assert got["other"] == [0, 0, 0]                                   # 요약 · 실적 · 배당 (the sheet is closed): none of the three


@node
def test_the_sheet_line_sits_where_the_switch_would_be_and_only_for_a_mark():
    src = read("src/v2/company.jsx")
    fit = src.split("function Fit(", 1)[1].split("\n}\n", 1)[0]
    kr = '{ind.few && hasGroup(s) && !pref && F.indFew && <Note data-ui-v2="co-fit-ind-few" style={{ marginTop: 0 }}>{F.indFew}</Note>}'
    sm = '{ind.few && !hasGroup(s) && small && !pref && F.indFew && <Note data-ui-v2="co-fit-ind-few" style={{ marginTop: 0 }}>{F.indFew}</Note>}'
    new = ('{ind.few && !hasGroup(s) && !small && fine && !pref && F.indFine && '
           '<Note data-ui-v2="co-fit-ind-fine" style={{ marginTop: 0 }}>{F.indFine}</Note>}')
    assert fit.count(new) == 1 and "const fine = useMemo(() => fineGroupOf(load.data.stocks, s), [load, s]);" in fit
    sheet = fit.split("<BottomSheet", 1)[1]
    assert sheet.index(kr) < sheet.index(sm) < sheet.index(new) < sheet.index("RANK_CARDS.map(")   # in the switch's place, above the rows
    assert fit.split("<BottomSheet", 1)[0].count("co-fit-ind-fine") == 0                          # the sheet only
    got = frun("""
      const L = fine();
      const cond = (t, L2 = L) => { const s = S(L2, t), ind = K.cardRanks(s, L2.data.stocks, 'ind');
        return [!!ind.few, E.hasGroup(s), !!K.smallGroupOf(L2.data.stocks, s), !!K.fineGroupOf(L2.data.stocks, s), E.isPreferred(s)]; };
      out = { fine: cond(SMALL[0]), bare: cond(BARE), keep: cond(KEEP), small: cond(SMALL[0], scene()) };""")
    assert got["fine"] == [True, False, False, True, False]
    assert got["bare"] == [True, False, False, False, False]
    assert got["keep"] == [False, True, False, False, False]
    assert got["small"] == [True, False, True, False, False]


@pytest.mark.parametrize("built", ["app.html", "app-preview.html"])
def test_the_built_app_has_each_line_once_and_reads_the_mark(built):
    html = read(built)
    assert html.count(FIT) == 1 and html.count(MAP) == 1 and html.count(VAL) == 1, built
    assert "indFine" in html, built
