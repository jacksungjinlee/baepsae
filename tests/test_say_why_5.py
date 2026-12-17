# -*- coding: utf-8 -*-
"""say-why, batch C (Jack, 2026-12-13, his answers § 4, say-why audit rows 26 to 40) — run in Node.

- 26: 홈's portfolio card without "오늘 {amount} ({pct})" says why in its place (home.js dayWhy): a holding with no change today or
  added by name with an amount '오늘 등락률이 없는 종목이 있어 오늘 변화는 계산하지 않았어요.'. #248 review B2: Jack's dollar line ('어제 환율
  자료가 없어 …') was not true then (macro.json fxHist has yesterday's rate), so it was not shipped. The 12-15 update's question 14 works
  out 오늘 for a dollar-priced holding from fxHist and shows that line only when the previous close's rate is missing
  (tests/test_v2_fxday.py); a ctx made without the rates (the hand-made ones here) keeps main's answer: no 오늘, no line. Any other
  reason (records that cannot be placed): no line. NIT 1: a built portfolio reads the data's currency (379800, a won-priced listing
  filed as "us", no longer blanks 오늘).
- 27: a 가진 종목 portfolio without 원금 · 수익 because a holding has no 평균 단가: '평균 단가를 넣지 않은 종목이 있어 원금과 수익률은
  계산하지 않았어요.' in that line's place (포트폴리오 · pfview.jsx ImportedDeck).
- 28: 포트폴리오 만들기 4단계 (준비 중): '공개매수·합병 같은 일은 아직 자동으로 확인하지 못해 비중에 반영하지 않아요.'
- 31: a held row put in by amount shows '넣은 금액은 그날 종가 기준 주식 수로 바꿔 두었어요.' in its quantity's place.
- 32 (and the 'notChecked' count, #248 review): a rule whose reason shows is not counted again in '자동으로 확인할 자료가 아직 없는
  규칙이 {n}개 있어요' (pfview.notCheckedN). An unknown 한 종목 · 한 업종 · 내 기준 rule says why (pf.js pfState why): '오늘 가격이 없는 종목이 있어 확인하지 못했어요' ·
  '업종 정보가 없어 확인하지 못했어요' · '기준 점수를 매길 종목이 없어 확인하지 못했어요' (포트폴리오 · 점검: in the tile, in place of
  '확인하지 못했어요'; 홈: once per reason under the tiles). Not the price reason on an older close.
- 33: under the 2022 line (매수 계획 · 점검) '일부 종목(비중 {pct}%)은 베타가 없거나 오차가 너무 커요. 위험 수치는 나머지 종목으로
  계산했어요.' for Korean or US stocks (not ETFs or funds) with no beta or a beta error missing or above 0.5; #248 review B1: an ETF or
  fund with no 2022 figure (SPY has a good beta but no 2022 figure) keeps the line it had, with its own share; under the yearly swing the
  volatility line stays.
- 35: 점검: '자료가 없는 칸은 –로 표시했어요.' once under each section that shows a "–" no line of that section explains (전체 ·
  종목별 · 비중을 바꿔 보면; #242's rule for 23), with the company page's copy key (co.fit.dash: one line for 23, 35 and 52).
- 36: 내 포트폴리오 · 코스피 cannot be shown because KOSPI's record does not cover the dates (track.indexSince noIndex · end ·
  start): '같은 기간 코스피 기록이 없어 비교하지 못했어요.'; never for another reason.
- 38: no value because a held stock in today's data has no price today: '{names}의 오늘 가격이 없어 평가 금액을 계산하지 못했어요.'
  (홈 card kept, 포트폴리오 both kinds); a stock missing from the data keeps its own line; not on an older close.
- 40: today.stale '데이터가 {n}일째 갱신되지 않아 오늘은 점검도, 금액 계산도 하지 않았어요' where the amounts are hidden; #248 review
  S1: not on 연말에 확인할 숫자 (it still shows its amounts), which uses the date line's stale words (staleText) from n = 2 on stale
  data too; n <= 1 there keeps main's line (round 2 NIT 1).
- Row 30 is not built (say-why inventory 2026-12-14: Jack's 11-20 decision kept the US non-carry sentence; for Jack).
"""
import json
import math
import os
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")
MODS = {"CP": "src/copy/v2.js", "P": "src/v2/pf.js", "TR": "src/v2/track.js", "HM": "src/v2/home.js", "PV": "src/v2/pfview.jsx",
        "TK": "src/v2/tracking.jsx", "RP": "src/v2/report.jsx", "F": "src/v2/format.js", "Y": "src/v2/y2022.js", "E": "src/v2/engine.js",
        "H2": "src/v2/home2.jsx", "DJ": "src/data.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
# Jack, 2026-12-13 (§ 4 approved lines), verbatim
DAY_USD = "어제 환율 자료가 없어 오늘 변화는 계산하지 않았어요."
DAY_D1 = "오늘 등락률이 없는 종목이 있어 오늘 변화는 계산하지 않았어요."
NO_AVG = "평균 단가를 넣지 않은 종목이 있어 원금과 수익률은 계산하지 않았어요."
EVENT = "공개매수·합병 같은 일은 아직 자동으로 확인하지 못해 비중에 반영하지 않아요."
BY_AMOUNT = "넣은 금액은 그날 종가 기준 주식 수로 바꿔 두었어요."
NO_PRICE_RULE = "오늘 가격이 없는 종목이 있어 확인하지 못했어요"
NO_IND = "업종 정보가 없어 확인하지 못했어요"
NO_SCORE = "기준 점수를 매길 종목이 없어 확인하지 못했어요"
BETA = "일부 종목(비중 {pct}%)은 베타가 없거나 오차가 너무 커요. 위험 수치는 나머지 종목으로 계산했어요."
DASH = "자료가 없는 칸은 –로 표시했어요."
VS_NO_IDX = "같은 기간 코스피 기록이 없어 비교하지 못했어요."
NO_PRICE = "{names}의 오늘 가격이 없어 평가 금액을 계산하지 못했어요."
STALE = "데이터가 {n}일째 갱신되지 않아 오늘은 점검도, 금액 계산도 하지 않았어요"
OLD_STALE = "데이터가 {n}일째 갱신되지 않아 오늘은 점검하지 않았어요"
OLD_EVENT = "공개매수·합병 같은 일이 걸린 종목은 어떤 방식을 골라도 적게 담아요."
UNKNOWN = "확인하지 못했어요"
NEW = {("home", "dayNoD1"): DAY_D1, ("deck", "noAvg"): NO_AVG, ("build", "s4", "eventNote"): EVENT,
       ("deck", "byAmount"): BY_AMOUNT, ("pfr", "noPrice"): NO_PRICE_RULE, ("pfr", "noInd"): NO_IND, ("pfr", "noScore"): NO_SCORE,
       ("plan", "riskPartialBeta"): BETA, ("co", "fit", "dash"): DASH, ("deck", "vsNoIdx"): VS_NO_IDX, ("deck", "noPrice"): NO_PRICE,
       ("today", "stale"): STALE}
_B = {}


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-saywhy5-")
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
    "import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
    "import fs from 'fs';\n"
    "const { CP, P, TR, HM, PV, TK, RP, F, Y, E, H2, DJ } = B; const C2 = CP.C;\n"
    "console.warn = () => {}; console.info = () => {};\n"
    "const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#x27;/g, \"'\").replace(/&amp;/g, '&');\n"
    "const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\\n'));\n"
    "const count = (html, s) => text(html).split(s).length - 1;\n"
    # the text of every element carrying data-ui-v2="name" (and its data-why / data-sec), in order
    "const tagged = (html, name) => { const out = []; const re = new RegExp('<(\\\\w+)[^>]*data-ui-v2=\"' + name + '\"[^>]*>', 'g'); let m;"
    " while ((m = re.exec(html))) { const tag = m[1]; const from = m.index + m[0].length; let depth = 1, i = from;"
    " const open = new RegExp('<' + tag + '[\\\\s>]', 'g'), close = new RegExp('</' + tag + '>', 'g');"
    " while (depth > 0) { open.lastIndex = i; close.lastIndex = i; const o = open.exec(html), c = close.exec(html); if (!c) break;"
    " if (o && o.index < c.index) { depth++; i = o.index + 1; } else { depth--; i = c.index + 1; if (!depth) { const why = (m[0].match(/data-why=\"([^\"]*)\"/) || [])[1] || null;"
    " const sec = (m[0].match(/data-sec=\"([^\"]*)\"/) || [])[1] || null; out.push({ text: text(html.slice(from, c.index)).replace(/\\n/g, '').trim(), why, sec }); } } } }"
    " return out; };\n"
    f"const DATA = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'data.json'))}, 'utf8'));\n"
    f"const CORP = JSON.parse(fs.readFileSync({json.dumps(os.path.join(FIX, 'corp.json'))}, 'utf8'));\n"
    "const clone = (x) => JSON.parse(JSON.stringify(x));\n"
    "const mkLoad = (d) => ({ status: 'ok', data: d, corp: CORP, macro: null, fresh: { md: null, days: 0, stale: false }, r2022: Y.R2022,"
    " byT: new Map(d.stocks.map((s) => [s.t, s])), coByT: new Map(CORP.companies.map((x) => [x.t, x])), preview: false });\n"
    "const ctxOf = (L) => ({ state: { ok: true }, byT: L.byT, coByT: L.coByT, fx: L.data.fx, pxDate: L.data.pxDate, aged: new Map() });\n"
    "const PXD = DATA.pxDate;\n"
    "const nkOf = (t) => DATA.stocks.find((s) => s.t === t).nk;\n"
    # an imported portfolio (store.js kind imported) like smoke_v2.e_imported: rows [t, qty | ['amount', won], avg | null]; [null, nk, won]: by name
    "const deckOf = (rows, points = { value: 3, div: 2 }) => { const imp = [], hold = [];"
    " for (const r of rows) { if (r[0] === null) { imp.push({ t: null, nk: r[1], amountWon: r[2], date: PXD }); continue; }"
    " const [t, q, avg] = r; const s = DATA.stocks.find((x) => x.t === t); const x = { t, nk: s.nk, ccy: s.ccy === 'USD' ? 'USD' : 'KRW' };"
    " if (Array.isArray(q)) Object.assign(x, { amountWon: q[1], close: s.price, date: PXD }); else x.qty = q; if (avg != null) x.avg = avg; imp.push(x);"
    " hold.push({ t, nk: s.nk, cls: s.cls, ind: s.ind || null }); }"
    " return { id: 'd1', name: '포트폴리오', createdAt: PXD, pxDate: PXD, kind: 'imported', settings: { points, strict: 'normal' }, holdings: hold, purchases: [], imported: imp }; };\n"
    "const card = (deck, L, extra = {}) => { const ctx = ctxOf(L); const st = P.pfState(deck, ctx, L.data.stocks);"
    " const de = { ok: true, imported: true, id: deck.id }; const m = TR.deckMoney(deck, de, ctx);"
    " return renderToStaticMarkup(h(PV.ImportedDeck, { deck, st, m, byT: L.byT, pxDate: PXD, ...extra })); };\n"
)


def run(body):
    code = HARNESS + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=bundle_dir(), capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout)


def test_the_lines_are_jacks_words_and_recorded():
    got = run("out = { keys: " + json.dumps([list(k) for k in NEW]) + ".map((k) => k.reduce((a, x) => (a ? a[x] : undefined), C2)),"
              " risk: C2.plan.riskPartial, stale: F.todayStaleText(3), late: F.todayStaleText(1) };")
    assert got["keys"] == list(NEW.values()), got["keys"]
    # the yearly swing keeps its own line (v17.5); n ≤ 1 keeps Jack's 11-07 line
    assert got["risk"] == "일부 종목(비중 {pct}%)은 베타·변동성 자료가 없어요. 위험 수치는 나머지 종목으로 계산했어요."
    assert got["stale"] == STALE.replace("{n}", "3") and got["late"] == "데이터 갱신이 늦어지고 있어 오늘은 점검하지 않았어요."
    doc = read("docs/tasks/v18.3-approved-in-chat.md")
    for s in NEW.values():
        line = next((x for x in doc.splitlines() if s in x), None)
        assert line is not None and "Jack, 2026-12-13" in line, s
    assert "–" in DASH and "\u2013" in DASH                             # the en dash the cells show (report.jsx "–")
    # 23, 35 and 52 are one approved line: 점검 reads the company page's key, so the words exist once
    assert "C.co.fit.dash" in read("src/v2/report.jsx") and "C.rpt.dash" not in read("src/v2/report.jsx")
    assert "dash" not in run("out = Object.keys(C2.rpt);")
    assert '"–"' in read("src/v2/report.jsx") and "–</span>" in read("src/v2/report.jsx")


def test_built_once_into_the_app_and_old_words_gone():
    for page in ("app.html", "app-preview.html"):
        html = read(page)
        for s in NEW.values():
            assert html.count(json.dumps(s, ensure_ascii=False)) == 1, (page, s)
        assert OLD_STALE not in html and OLD_EVENT not in html, page
        # #248 review B2 held Jack's dollar line back (not true then); the 12-15 update's question 14 makes it true when the previous
        # close's rate is missing (tests/test_v2_fxday.py): built in once
        assert html.count(json.dumps(DAY_USD, ensure_ascii=False)) == 1, page


def test_today_is_said_in_its_place_on_the_home_card():
    got = run(r"""
const L = mkLoad(DATA);
const ctx = ctxOf(L);
const de = { ok: true, imported: true, id: 'd1' };
const m = (rows) => HM.homeMoney(deckOf(rows), de, ctx);
const kr = m([['005930', 10, 200000], ['000660', 3, null]]);
const us = m([['005930', 10, 200000], ['AAPL', 2, 300]]);
const byName = m([['005930', 10, 200000], [null, '비상장 회사', 1000000]]);
const nod = clone(DATA); nod.stocks.find((s) => s.t === '000660').d1 = null;
const L2 = mkLoad(nod);
const noD1 = HM.homeMoney(deckOf([['005930', 10, 200000], ['000660', 3, null]]), de, ctxOf(L2));
out = { kr: [kr.day != null, 'dayWhy' in kr], us: [us.day, us.dayWhy], byName: [byName.day, byName.dayWhy], noD1: [noD1.day, noD1.dayWhy],
  unit: [HM.dayWhy([]), HM.dayWhy([{ s: L.byT.get('005930'), d1: 1.2 }]), HM.dayWhy([{ s: L.byT.get('005930'), d1: null }]),
         HM.dayWhy([{ s: L.byT.get('005930'), d1: -100 }]), HM.dayWhy([{ s: null, d1: null, frozen: true }]),
         HM.dayWhy([{ s: L.byT.get('005930'), d1: null }, { s: L.byT.get('AAPL'), d1: 1 }]), HM.dayWhy([{ s: L.byT.get('AAPL'), d1: 1 }])],
  copy: C2.home.dayUsd };
""")
    assert got["kr"] == [True, False], got                             # 오늘 shows: no reason key (main's shape)
    # #248 review B2: a dollar-priced holding keeps 오늘 out with no line, as on main (Jack's dollar line is not true: fxHist has it)
    assert got["us"] == [None, None] and got["byName"] == [None, "d1"] and got["noD1"] == [None, "d1"], got
    assert got["unit"] == [None, None, "d1", "d1", "d1", None, None], got["unit"]
    assert got["copy"] == DAY_USD                                      # 12-15 update, question 14 (tests/test_v2_fxday.py)
    src = read("src/v2/home2.jsx")
    # in its place: right after the value row, only while 오늘 is left out, never on an older close
    assert '{money.ok && !money.day && money.dayWhy === "d1" && !late && H.dayNoD1 && (' in src
    assert '{money.ok && !money.day && money.dayWhy === "fx" && !late && H.dayUsd && (' in src
    assert src.index('data-ui-v2="home-day-why"') > src.index('data-ui-v2="home-day"') and src.index('data-ui-v2="home-day-why"') < src.index('data-ui-v2="home-gain"')


def test_the_rule_tiles_say_why_they_could_not_be_checked():
    got = run(r"""
const L = mkLoad(DATA);
const ctx = ctxOf(L);
const rules = (deck, c = ctx, stocks = L.data.stocks) => Object.fromEntries(P.pfState(deck, c, stocks).rules.map((r) => [r.id, r.state + ':' + (r.why || '')]));
const ok = rules(deckOf([['005930', 10, null], ['005380', 5, null], ['105560', 5, null]]));
const nopx = clone(DATA); nopx.stocks.find((s) => s.t === '000660').price = null;
const Lp = mkLoad(nopx);
const price = rules(deckOf([['005930', 10, null], ['000660', 3, null]]), ctxOf(Lp), Lp.data.stocks);
const gone = clone(DATA); gone.stocks = gone.stocks.filter((s) => s.t !== '000660');
const Lg = mkLoad(gone);
const absent = rules(deckOf([['005930', 10, null], ['000660', 3, null]]), ctxOf(Lg), Lg.data.stocks);
const noInd = rules(deckOf([['086790', 10, null], ['015760', 10, null]]));
const noCards = rules(deckOf([['005930', 10, null]], {}));
const nov = clone(DATA); for (const t of ['005930', '000660']) nov.stocks.find((s) => s.t === t).vz = null;
const Lv = mkLoad(nov);
const noScore = rules(deckOf([['005930', 10, null], ['000660', 3, null]], { value: 3 }), ctxOf(Lv), Lv.data.stocks);
const tile = (r, late) => tagged(renderToStaticMarkup(h(PV.RuleTile, { r, late })), 'pf-rule-unknown');
const st = P.pfState(deckOf([['005930', 10, null], ['000660', 3, null]]), ctxOf(Lp), Lp.data.stocks);
const head = renderToStaticMarkup(h(PV.RulesHead, { st, pxDate: PXD }));
const headLate = renderToStaticMarkup(h(PV.RulesHead, { st, pxDate: PXD, late: true }));
out = { ok, price, absent, noInd, noCards, noScore,
  keys: P.pfState(deckOf([['005930', 10, null]]), ctx, L.data.stocks).rules.map((r) => 'why' in r),
  tiles: [tile({ id: 'stock', state: 'unknown', why: 'noPrice' }), tile({ id: 'stock', state: 'unknown', why: 'noPrice' }, true),
          tile({ id: 'ind', state: 'unknown', why: 'noInd' }, true), tile({ id: 'fit', state: 'unknown', why: 'noScore' }),
          tile({ id: 'fit', state: 'unknown' }), tile({ id: 'warn', state: 'unknown' })],
  head: tagged(head, 'pf-rule-unknown'), headLate: tagged(headLate, 'pf-rule-unknown'), headNoUnknown: count(head, 'pf-rule-unknown'),
  hero: [PV.unknownWhy({ state: 'unknown', why: 'noPrice' }, false), PV.unknownWhy({ state: 'unknown', why: 'noPrice' }, true),
         PV.unknownWhy({ state: 'ok', why: 'noPrice' }), PV.unknownWhy({ state: 'unknown', why: 'other' })] };
""")
    assert all(v.endswith(":") and not v.startswith("unknown") for k, v in got["ok"].items() if k != "warn"), got["ok"]
    assert got["keys"] == [False, False, False, False], got["keys"]    # nothing unknown for these reasons: main's shape
    assert [got["price"][k] for k in ("stock", "ind", "fit", "warn")] == ["unknown:noPrice"] * 3 + ["unknown:"], got["price"]
    assert [got["absent"][k] for k in ("stock", "ind", "fit")] == ["unknown:noPrice"] * 3, got["absent"]
    assert got["noInd"]["ind"] == "unknown:noInd" and got["noInd"]["stock"] in ("ok:", "broken:"), got["noInd"]
    assert got["noCards"]["fit"] == "unknown:", got["noCards"]         # no chosen 기준: no reason line (neither of his lines is true)
    assert got["noScore"]["fit"] == "unknown:noScore", got["noScore"]
    t = got["tiles"]
    assert t[0] == [{"text": NO_PRICE_RULE, "why": "noPrice", "sec": None}], t[0]
    assert t[1] == [{"text": UNKNOWN, "why": None, "sec": None}], t[1]          # older close: not the price reason
    assert t[2] == [{"text": NO_IND, "why": "noInd", "sec": None}] and t[3] == [{"text": NO_SCORE, "why": "noScore", "sec": None}], t
    assert t[4] == [{"text": UNKNOWN, "why": None, "sec": None}] and t[5] == [{"text": UNKNOWN, "why": None, "sec": None}], t
    assert [x["text"] for x in got["head"]] == [NO_PRICE_RULE] * 3 + [UNKNOWN], got["head"]
    assert [x["text"] for x in got["headLate"]] == [UNKNOWN] * 4, got["headLate"]
    assert got["hero"] == [NO_PRICE_RULE, None, None, None], got["hero"]
    src = read("src/v2/home2.jsx")
    assert 'const whys = [...new Set(st.rules.map((r) => unknownWhy(r, late)).filter(Boolean))];' in src
    assert '{b.st && <RulesHero block={b} many={many} narrow={narrow} late={!!lateMd} />}' in src


def test_the_imported_card_says_what_it_left_out():
    got = run(r"""
const L = mkLoad(DATA);
const all = card(deckOf([['005930', 10, 200000], ['005380', 5, 250000]]), L);
const noAvg = card(deckOf([['005930', 10, 200000], ['000660', 3, null]]), L);
const byName = card(deckOf([['005930', 10, 200000], [null, '비상장 회사', 1000000]]), L);
const amount = card(deckOf([['005930', 10, 200000], ['005380', ['amount', 5000000], null]]), L);
const nopx = clone(DATA); nopx.stocks.find((s) => s.t === '000660').price = null;
const Lp = mkLoad(nopx);
const price = card(deckOf([['005930', 10, 200000], ['000660', 3, null]]), Lp);
const priceLate = card(deckOf([['005930', 10, 200000], ['000660', 3, null]]), Lp, { late: true });
const gone = clone(DATA); gone.stocks = gone.stocks.filter((s) => s.t !== '000660');
const absent = card(deckOf([['005930', 10, 200000], ['000660', 3, null]]), mkLoad(gone));
const rowSub = (html, key) => { const i = html.indexOf('data-pf-holding="' + key + '"'); const j = html.indexOf('data-pf-holding=', i + 1); return html.slice(i, j < 0 ? undefined : j); };
out = {
  all: [tagged(all, 'deck-money').length, tagged(all, 'deck-no-avg').length, tagged(all, 'pf-by-amount').length, tagged(all, 'deck-no-price').length],
  noAvg: [tagged(noAvg, 'deck-money').length, tagged(noAvg, 'deck-no-avg')],
  byName: tagged(byName, 'deck-no-avg'), byNameAmount: tagged(byName, 'pf-by-amount'),
  amount: [tagged(amount, 'pf-by-amount'), tagged(rowSub(amount, '005380'), 'pf-by-amount').length, tagged(rowSub(amount, '005930'), 'pf-by-amount').length],
  price: [tagged(price, 'deck-no-price'), tagged(price, 'deck-no-avg').length, tagged(price, 'deck-money').length],
  priceLate: tagged(priceLate, 'deck-no-price').length,
  absent: [tagged(absent, 'deck-no-price').length, tagged(absent, 'missing-line').length],
  name: nkOf('000660') };
""")
    assert got["all"] == [1, 0, 0, 0], got["all"]                      # every holding has a 평균 단가: 원금 · 수익, no line
    assert got["noAvg"] == [0, [{"text": NO_AVG, "why": None, "sec": None}]], got["noAvg"]
    assert [x["text"] for x in got["byName"]] == [NO_AVG] and got["byNameAmount"] == [], got   # a row by name only: no shares made
    a = got["amount"]
    assert [x["text"] for x in a[0]] == [BY_AMOUNT] and a[1] == 1 and a[2] == 0, a           # under that row only
    p = got["price"]
    assert p[0] == [{"text": NO_PRICE.replace("{names}", got["name"]), "why": None, "sec": None}] and p[1] == 0 and p[2] == 0, p
    assert got["priceLate"] == 0, got                                   # older close: his line speaks of today's price
    assert got["absent"] == [0, 1], got["absent"]                       # missing from the data: its own line, not this one


def test_the_built_card_names_the_stocks_without_a_price():
    got = run(r"""
const nopx = clone(DATA); nopx.stocks.find((s) => s.t === '000660').price = null;
const L = mkLoad(nopx);
const ctx = ctxOf(L);
const deck = { id: 'b1', name: '만든 포트폴리오', kind: 'built', holdings: [{ t: '005930', nk: nkOf('005930') }, { t: '000660', nk: nkOf('000660') }, { t: 'ZZZZ', nk: '없는 종목' }],
  purchases: [{ t: '005930', qty: 10, price: 200000, date: PXD }, { t: '000660', qty: 3, price: 1000000, date: PXD }] };
const hold = (t, qty) => ({ t, nk: (deck.holdings.find((x) => x.t === t) || {}).nk, cls: 'kr', qty });
const de = { ok: true, id: 'b1', holdings: [hold('005930', 10), hold('000660', 3), hold('ZZZZ', 1)], absent: ['ZZZZ'], spl: [], weights: { ok: false } };
const m = TR.deckMoney(deck, de, ctx);
const fine = TR.deckMoney(deck, { ...de, holdings: [hold('005930', 10)], absent: [], weights: { ok: true } }, ctxOf(mkLoad(DATA)));
out = { m: [m.ok, m.why, m.noPx, (m.absent || []).map((a) => a.t)], fine: [fine.ok, 'noPx' in fine],
  home: HM.homeMoney(deck, de, ctx).noPx };
""")
    assert got["m"] == [False, "price", ["SK하이닉스"], ["ZZZZ"]], got["m"]
    assert got["fine"] == [True, False] and got["home"] == ["SK하이닉스"], got
    src = read("src/v2/portfolio.jsx")
    assert '{!m.ok && !late && m.why === "price" && Array.isArray(m.noPx) && m.noPx.length > 0 && C.deck.noPrice && (' in src
    assert src.index('data-ui-v2="deck-no-price"') < src.index("<MissingNote absent={m.absent}")


def test_kospi_comparison_says_why_only_for_kospis_own_record():
    got = run(r"""
const L = mkLoad(DATA);
const deck = { id: 'b1', holdings: [], purchases: [], sales: [], divs: [], history: [] };
const m = { value: 1000000, cost: 900000, gain: 100000, ret: 1 / 9, noFx: [], per: {} };
const one = (vs, mm = m) => tagged(renderToStaticMarkup(h(TK.DeckSummary, { deck, de: { ok: true }, m: mm, load: L, vs })), 'vs-no-index');
out = Object.fromEntries(['noIndex', 'end', 'start', 'cost', 'date', 'sale', 'imported'].map((w) => [w, one({ ok: false, why: w })]));
out.noCost = one({ ok: false, why: 'noIndex' }, { ...m, cost: null, gain: null, ret: null });
out.shown = one({ ok: true, ret: 0.05, mine: 0.1, flows: 0 });
""")
    for w in ("noIndex", "end", "start"):
        assert got[w] == [{"text": VS_NO_IDX, "why": w, "sec": None}], (w, got[w])
    for w in ("cost", "date", "sale", "imported", "noCost", "shown"):
        assert got[w] == [], (w, got[w])


def test_the_report_marks_its_dashes_once_per_section():
    # #242's rule for say-why 23, here for 35: the line shows under a section's "–" only when no line of that section says why.
    # 포트폴리오 전체로 보면: the 내 기준 tile under its rows says why when it can (noScore, or noPrice while the weights wait for a
    # missing price); on an older close the price reason is not shown (late), so the rows are not explained and the line shows.
    got = run(r"""
const rep = (d, deck, fresh) => renderToStaticMarkup(h(RP.Report, { load: { ...mkLoad(d), ...(fresh ? { fresh } : {}) }, deck }));
const sec = (html, id) => { const i = html.indexOf('data-ui-v2="' + id + '"'); const j = html.indexOf('data-ui-v2="report-', i + 1); return html.slice(i, j < 0 ? undefined : j); };
const fitTile = (html) => tagged(sec(html, 'report-whole'), 'pf-rule-unknown');
const two = () => deckOf([['005930', 10, null], ['005380', 5, null]], { value: 3 });
const plain = rep(DATA, two());
const blank = clone(DATA); blank.stocks.find((s) => s.t === '005380').vz = null;
const one = rep(blank, two());
const none = clone(DATA); for (const t of ['005930', '005380']) none.stocks.find((s) => s.t === t).vz = null;
const all = rep(none, deckOf([['005930', 10, null], ['005380', 5, null]], { value: 3, div: 2 }));
const nopx = clone(DATA); nopx.stocks.find((s) => s.t === '005380').price = null;
const px = rep(nopx, two());
const STALE = { md: null, days: 2, stale: true };
const pxStale = rep(nopx, two(), STALE);
const allStale = rep(none, deckOf([['005930', 10, null], ['005380', 5, null]], { value: 3, div: 2 }), STALE);
out = { plain: tagged(plain, 'rpt-dash'), one: tagged(one, 'rpt-dash'), all: tagged(all, 'rpt-dash'), allFit: fitTile(all),
  px: tagged(px, 'rpt-dash'), pxFit: fitTile(px), pxWholeDash: count(sec(px, 'report-whole'), '–'),
  pxStale: tagged(pxStale, 'rpt-dash'), pxStaleFit: fitTile(pxStale), pxStaleTiles: tagged(pxStale, 'pf-rule-unknown'),
  allStale: tagged(allStale, 'rpt-dash'), allStaleFit: fitTile(allStale),
  fn: [RP.wholeDashShown(null), RP.wholeDashShown({ stats: { cards: [], avg: {} }, rules: [] })],
  dashes: [count(plain, '–'), count(one, '–') - count(one, 'rpt-dash'), count(all, '–')] };
""")
    assert got["plain"] == [], got["plain"]                             # no "–" anywhere: no line
    assert got["one"] == [{"text": DASH, "why": None, "sec": "bystock"}], got["one"]
    # every holding without a 가치 number: the 내 기준 tile says why under 포트폴리오 전체로 보면, so the line is only where nothing does
    assert got["allFit"] == [{"text": NO_SCORE, "why": "noScore", "sec": None}], got["allFit"]
    assert [(x["text"], x["sec"]) for x in got["all"]] == [(DASH, "bystock"), (DASH, "sandbox")], got["all"]
    # a holding without today's price: every 기준 reads "–" (no weights), and the tile's price reason says why
    assert got["pxWholeDash"] >= 1, got["pxWholeDash"]
    assert got["pxFit"] == [{"text": NO_PRICE_RULE, "why": "noPrice", "sec": None}], got["pxFit"]
    assert [x["sec"] for x in got["px"]] == [], got["px"]
    # the same on an older close: no 오늘 reason in any tile (say-why 32), so the "–" rows get the line
    assert got["pxStaleFit"] == [{"text": UNKNOWN, "why": None, "sec": None}], got["pxStaleFit"]
    assert all(x["text"] == UNKNOWN and x["why"] is None for x in got["pxStaleTiles"]) and len(got["pxStaleTiles"]) >= 3, got["pxStaleTiles"]
    assert [(x["text"], x["sec"]) for x in got["pxStale"]] == [(DASH, "whole")], got["pxStale"]
    # noScore is not about today: it still shows on an older close, and still explains the rows
    assert got["allStaleFit"] == [{"text": NO_SCORE, "why": "noScore", "sec": None}], got["allStaleFit"]
    assert [x["sec"] for x in got["allStale"]] == ["bystock", "sandbox"], got["allStale"]
    assert got["fn"] == [False, False], got["fn"]


def test_the_2022_line_names_beta_and_its_error():
    plan = read("src/v2/plan.jsx")
    rep = read("src/v2/report.jsx")
    # #248 review B1: his line for the stocks without a usable beta; an ETF or fund with no 2022 figure keeps the line it had
    assert "{!(yv && yv.wide) && partial(y2022.missingBeta, C.plan.riskPartialBeta)}" in plan
    assert "{!(yv && yv.wide) && partial(y2022.missingOther)}" in plan
    assert "{partial(vol.missing)}" in plan                              # the yearly swing keeps the volatility line
    assert "fill(C.plan.riskPartialBeta, { pct: missingPct(est.noBetaShare) })" in rep
    # 12-16 evening (Jack, problem 3): the line it had only for a listing that is neither a company share nor an ETF, fund or gold
    # (pf.noRecord2022 other); an ETF, fund or gold listing gets his line with its own share (tests/test_say_why_y2022_efg.py)
    assert "fill(C.plan.riskPartial, { pct: missingPct(nr.other) })" in rep
    assert rep.count("fill(C.plan.riskPartial, ") == 1
    build = read("src/v2/build.jsx")
    assert "C.build.s4.eventNote" in build or "s4.eventNote" in build


def test_the_2022_beta_line_is_for_stocks_not_for_etfs_with_a_good_beta():
    # #248 review B1: SPY (β 1.01, error 0.003) has no 2022 figure of its own (only 114260 and 132030 do) and was counted under Jack's
    # beta line. An ETF or fund with no 2022 figure keeps the line it had ("베타·변동성 자료가 없어요"), with its own share; his line only
    # for a Korean or US stock (not an ETF or fund) with no beta, or an error missing or above 0.5.
    # 12-16 evening (Jack, problem 3): an ETF (QQQ here) no longer gets "베타·변동성 자료가 없어요" (it has both): his line
    # 「2022년 가격 기록이 없는 ETF·펀드·금(비중 {pct}%)은 빼고 계산했어요.」 with its own share instead (tests/test_say_why_y2022_efg.py has the
    # funds, 금현물 and the cases without a 2022 figure).
    got = run(r"""
const d = clone(DATA);
const q = d.stocks.find((s) => s.t === 'QQQ'); q.beta = 1.01; q.betaSE = 0.003;          // an ETF with a good beta, like SPY
for (const t of ['005930', '005380']) d.stocks.find((s) => s.t === t).betaSE = 0.05;       // two stocks with a usable beta (the fixture has no error)
E.setDataShape(d);
const rep = (dd, deck) => renderToStaticMarkup(h(RP.Report, { load: mkLoad(dd), deck }));
const kinds = (html) => { const out = []; const re = /data-ui-v2="y2022-partial" data-kind="([a-z]+)"[^>]*>([^<]*)</g; let m; while ((m = re.exec(html))) out.push([m[1], ent(m[2])]); return out; };
const etf = rep(d, deckOf([['005930', 60, null], ['QQQ', 1, null]]));
const hi = clone(d); hi.stocks.find((s) => s.t === '005380').betaSE = 0.7;                   // a stock whose beta error is above 0.5
const stock = rep(hi, deckOf([['005930', 60, null], ['005380', 5, null]]));
const both = rep(hi, deckOf([['005930', 60, null], ['005380', 5, null], ['QQQ', 1, null]]));
const L = mkLoad(d), Lh = mkLoad(hi);
const r22 = (LL, rows) => P.range2022(P.pfRows(deckOf(rows), ctxOf(LL)));
const a = r22(L, [['005930', 60, null], ['QQQ', 1, null]]), b = r22(Lh, [['005930', 60, null], ['005380', 5, null]]);
const est = (LL, ts) => E.estimate2022(ts.map(([t, c]) => ({ shares: 1, cost: c, s: LL.byT.get(t) })), Y.R2022);
// 매수 계획 (engine.estimate2022): a stock with no beta (the error is read only on exact data, which the fixture is not)
const nb = clone(d); nb.stocks.find((s) => s.t === '005380').beta = null; const Ln = mkLoad(nb);
const ea = est(L, [['005930', 900], ['QQQ', 100]]), eb = est(Ln, [['005930', 900], ['005380', 100]]), ec = est(Ln, [['005930', 800], ['005380', 100], ['QQQ', 100]]);
out = { etf: kinds(etf), stock: kinds(stock), both: kinds(both),
  a: [a.noBeta, a.noFig, a.noBetaShare > 0, a.noFigShare > 0], b: [b.noBeta, b.noFig],
  ea: [ea.ok, ea.missingBeta, Math.round(ea.missingOther * 1000)], eb: [eb.ok, Math.round(eb.missingBeta * 1000), eb.missingOther],
  ec: [Math.round(ec.missingBeta * 1000), Math.round(ec.missingOther * 1000), Math.round(ec.missing * 1000)],
  nk: [nkOf('QQQ'), nkOf('005380')], beta: C2.plan.riskPartialBeta, old: C2.plan.riskPartial,
  efg: [etf, stock, both].map((html) => { const m = html.match(/data-ui-v2="y2022-efg"[^>]*>([^<]*)</g) || []; return m.map((x) => ent(x.replace(/^[^>]*>/, '').replace(/<$/, ''))); }),
  efgShare: [[['005930', 60, null], ['QQQ', 1, null]], [['005930', 60, null], ['005380', 5, null], ['QQQ', 1, null]]].map((rows, i) =>
    P.pfRows(deckOf(rows), ctxOf(i ? Lh : L)).rows.filter((r) => r.t === 'QQQ')[0].w * 100), efgLine: C2.rpt.y2022Efg };
E.setDataShape(DATA);
""")
    beta_head, old_head = got["beta"].split("{pct}")[0], got["old"].split("{pct}")[0]
    # the ETF with a good beta: never Jack's beta line; since 12-16 evening (Jack, problem 3) not the old line either, his ETF·펀드·금
    # line with the ETF's own share instead (deckcalc.js missingPct: whole %, one decimal under 1%)
    pct = [f"{math.floor(x + 0.5):,}" if x >= 1 else f"{max(x, 0.1):.1f}" for x in got["efgShare"]]
    assert got["etf"] == [] and got["efg"][0] == [got["efgLine"].replace("{pct}", pct[0])], (got["etf"], got["efg"], pct)
    assert [k for k, _ in got["stock"]] == ["beta"] and got["stock"][0][1].startswith(beta_head) and got["efg"][1] == [], got["stock"]
    assert [k for k, _ in got["both"]] == ["beta"] and got["efg"][2] == [got["efgLine"].replace("{pct}", pct[1])], got   # each kind its own line and share
    assert got["a"] == [[], [got["nk"][0]], False, True] and got["b"] == [[got["nk"][1]], []], got
    assert got["ea"] == [True, 0, 100] and got["eb"] == [True, 100, 0] and got["ec"] == [100, 100, 200], got
    plan = read("src/v2/plan.jsx")
    assert "{!(yv && yv.wide) && partial(y2022.missingBeta, C.plan.riskPartialBeta)}" in plan
    assert "{!(yv && yv.wide) && partial(y2022.missingOther)}" in plan


def test_a_won_priced_listing_filed_as_us_keeps_todays_change():
    # #248 review NIT 1: a built portfolio's 오늘 read "US" from the listing's class; 379800 (KODEX 미국S&P500) is filed as "us" but priced
    # in won (no ccy in the data), so 오늘 was blank with no line. It now reads the data's currency (engine.isUsdPrice), as imports do.
    got = run(r"""
const hold = (t, cls, d1) => ({ t, nk: t, cls, qty: 10, value: 1000000, px: 100000, d1, dv: d1 });
const de = (hs) => ({ ok: true, id: 'b1', holdings: hs, absent: [], spl: [], weights: { ok: true }, pxDate: PXD });
const kodex = { t: '379800', cls: 'us', ccy: null, price: 20935, d1: -2.26 };
const byT = new Map([['379800', kodex], ['AAPL', DATA.stocks.find((s) => s.t === 'AAPL')]]);
const move = (hs, b = null) => { const m = TR.deckDayMove(de(hs), null, PXD, b); return m ? Math.round(m.pct * 1000) / 1000 : null; };
out = [move([hold('005930', 'kr', 1), hold('379800', 'us', -2.26)]), move([hold('005930', 'kr', 1), hold('379800', 'us', -2.26)], byT),
  move([hold('005930', 'kr', 1), hold('AAPL', 'us', 1.5)], byT), move([hold('005930', 'kr', 1), hold('AAPL', 'us', 1.5)]),
  Math.round(TR.deckDayChange(de([hold('379800', 'us', -2.26)]), null, PXD, byT) * 1000) / 1000];
""")
    v = 1e6                                                             # the won listing counts: over the values before the change
    before = v / 1.01 + v / (1 - 0.0226)
    assert got[0] is not None and got[0] == got[1] and abs(got[0] - round((2 * v / before - 1) * 100, 3)) < 0.002, got
    assert got[2] is None and got[3] is None, got                       # a dollar listing still leaves 오늘 out, as before
    assert got[4] == -2.26, got
    assert "deckDayMove(de, deck, ctx.pxDate, ctx.byT || null, usd || null)" in read("src/v2/home.js")   # 12-15 update, question 14: + the rates
    assert "deckDayChange(de, deck, ctx.pxDate, ctx.byT || null)" in read("src/v2/today.jsx")


def test_the_home_card_is_left_out_on_late_data_when_a_price_is_missing():
    # #248 review NIT 4: on an older close the say-why 38 line ("{names}의 오늘 가격이 없어 …") speaks of today, so the card without a
    # value is left out, as before; on today's data it stays with the line.
    got = run(r"""
const deck = deckOf([['005930', 10, 200000], ['000660', 3, null]]);
const money = { ok: false, why: 'price', noPx: [nkOf('000660')], absent: [] };
const L = mkLoad(DATA), list = { rows: [] };
const mcard = (late) => renderToStaticMarkup(h(H2.MoneyCard, { block: { deck, money, list, byT: L.byT }, pxDate: PXD, load: L, late }));
const none = renderToStaticMarkup(h(H2.MoneyCard, { block: { deck, money: { ok: false, why: 'price', absent: [] }, list, byT: L.byT }, pxDate: PXD, load: L, late: false }));
out = { fresh: tagged(mcard(false), 'home-no-price').map((x) => x.text), late: mcard(true), none };
""")
    assert got["fresh"] == [NO_PRICE.replace("{names}", "SK하이닉스")], got["fresh"]
    assert got["late"] == "" and got["none"] == "", got                 # late: left out; no names to give: left out, as before


def test_not_checked_counts_only_the_rules_no_line_explains():
    # #248 review (reviewer's screenshot: 홈 with SK하이닉스 missing today's price): the three tiles' price reason was shown and
    # "자동으로 확인할 자료가 아직 없는 규칙이 3개 있어요" too, which is not true there (the rules have their data). A rule whose own reason
    # shows (pfview.unknownWhy) is not counted; with every unknown rule explained the line is not shown (홈 and 포트폴리오).
    got = run(r"""
const nopx = clone(DATA); nopx.stocks.find((s) => s.t === '000660').price = null;
const Lp = mkLoad(nopx);
const st = (rows, L = Lp) => P.pfState(deckOf(rows), ctxOf(L), L.data.stocks);
const hero = (s, late = false) => renderToStaticMarkup(h(H2.RulesHero, { block: { st: s, deck: { id: 'd1', name: '포트폴리오' } }, many: false, narrow: false, late }));
const head = (s, late = false) => renderToStaticMarkup(h(PV.RulesHead, { st: s, pxDate: PXD, late }));
// 006400: 재무 경고 checked (flagged) in the fixture, so only the price keeps rules unknown; 005930: its 재무 경고 has no data in the fixture
const only = st([['006400', 10, null], ['000660', 3, null]]);
const more = st([['005930', 10, null], ['000660', 3, null]]);
const fine = st([['005930', 10, null], ['AAPL', 2, null]], mkLoad(DATA));
const r = (s) => s.rules.map((x) => x.id + ':' + x.state + ':' + (x.why || ''));
const pick = (html, a, b) => [tagged(html, a).map((x) => x.text), tagged(html, b).map((x) => x.text)];
out = { only: r(only), more: r(more), fine: r(fine),
  n: [PV.notCheckedN(only), PV.notCheckedN(only, true), PV.notCheckedN(more), PV.notCheckedN(more, true), PV.notCheckedN(fine), PV.notCheckedN(null)],
  heroOnly: pick(hero(only), 'home-rule-why', 'home-not-checked'), headOnly: pick(head(only), 'pf-rule-unknown', 'pf-not-checked'),
  heroMore: pick(hero(more), 'home-rule-why', 'home-not-checked'), headMore: pick(head(more), 'pf-rule-unknown', 'pf-not-checked'),
  heroLate: pick(hero(only, true), 'home-rule-why', 'home-not-checked'), headLate: pick(head(only, true), 'pf-rule-unknown', 'pf-not-checked'),
  heroFine: pick(hero(fine), 'home-rule-why', 'home-not-checked'), unchecked: [only.unchecked, more.unchecked] };
""")
    nc = lambda n: "자동으로 확인할 자료가 아직 없는 규칙이 {n}개 있어요".replace("{n}", str(n))
    price3 = ["stock:unknown:noPrice", "ind:unknown:noPrice", "fit:unknown:noPrice"]
    assert got["only"] == price3 + ["warn:broken:"], got["only"]
    assert got["more"] == price3 + ["warn:unknown:"], got["more"]
    assert got["unchecked"] == [3, 4], got["unchecked"]                 # pfState's own count is unchanged
    # one holding missing today's price and nothing else unknown: only the price line, no notChecked line (홈 and 포트폴리오)
    assert got["heroOnly"] == [[NO_PRICE_RULE], []], got["heroOnly"]
    assert got["headOnly"][1] == [] and got["headOnly"][0].count(NO_PRICE_RULE) == 3, got["headOnly"]
    # a rule that really has no data (재무 경고 without its inputs): still counted, with the right number
    assert got["heroMore"] == [[NO_PRICE_RULE], [nc(1)]] and got["headMore"][1] == [nc(1)], got
    assert got["fine"][3] == "warn:unknown:" and got["heroFine"] == [[], [nc(1)]], got
    # an older close hides the price reason (nothing labelled 오늘), so those rules count again
    assert got["n"] == [0, 3, 1, 4, 1, 0], got["n"]
    assert got["heroLate"] == [[], [nc(3)]] and got["headLate"][1] == [nc(3)] and NO_PRICE_RULE not in got["headLate"][0], got
    for src, ui in (("src/v2/home2.jsx", "home-not-checked"), ("src/v2/pfview.jsx", "pf-not-checked")):
        line = next(x for x in read(src).splitlines() if f'data-ui-v2="{ui}"' in x)
        assert "notCheckedN(st, late) > 0" in line and "st.unchecked" not in line, (src, line)


def test_the_tax_screen_keeps_the_date_line_stale_words():
    # #248 review S1: 연말에 확인할 숫자 still shows its 양도소득 and 배당 amounts on stale data, so today.stale ("…오늘은 점검도, 금액 계산도
    # 하지 않았어요") is not true there: from n = 2 its loss card says the date line's stale words (staleText), on late and stale data
    # alike. Round 2 NIT 1: n <= 1 (or no n) on stale data keeps main's line (today.staleLate, Jack did not change it); late data as on main.
    got = run("""const pick = (late, n) => (!late && DJ.staleWordsLate(n) ? F.todayStaleText(n) : F.staleText(n));
      out = { stale: [null, 0, 1, 2, 6].map((n) => pick(false, n)), late: [null, 1, 2].map((n) => pick(true, n)),
        main: [null, 0, 1].map((n) => F.todayStaleText(n)), mainLate: [null, 1, 2].map((n) => F.staleText(n)), today6: F.todayStaleText(6) };""")
    assert got["stale"][:3] == got["main"] == ["데이터 갱신이 늦어지고 있어 오늘은 점검하지 않았어요."] * 3, got   # as on main
    assert got["stale"][3:] == ["2일째 갱신이 멈췄어요", "6일째 갱신이 멈췄어요"], got                               # S1
    assert got["late"] == got["mainLate"], got                                                                      # as on main
    assert got["today6"] == STALE.replace("{n}", "6") and all(STALE.split("{n}")[1] not in x for x in got["stale"] + got["late"]), got
    tax = read("src/v2/tax.jsx")
    i = tax.index('data-ui-v2="tax-stale"')
    note = tax[i:tax.index("</Note>", i)]
    assert note.rstrip().endswith("{!stale.late && staleWordsLate(stale.days) ? todayStaleText(stale.days) : staleText(stale.days)}"), note
    assert "C.today.stale" not in tax and tax.count("todayStaleText(") == 1
    # the amounts the line must not deny are on that screen whatever the data's state (tax.jsx Tax: GainCard · DivCard)
    assert "{g && <GainCard g={g} win={win} />}" in tax and "{showDiv && <DivCard dv={dv} />}" in tax
