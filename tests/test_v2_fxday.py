# -*- coding: utf-8 -*-
"""원/달러의 하루 변화와 달러 종목의 '오늘' (12-15 업데이트 질문 14) — Node 로 돌려봐요.

12월 초부터 macro.json fxHist 에 원/달러 하루 종가(ECOS 15:30)가 날마다 있어요. 이제 (src/v2/fxday.js):
- 시장 · 홈의 시장 한눈에: 원/달러 칸이 지수 칸처럼 하루 변화를 보여요 — data.json fx(fxDate) ÷ 그 전 한국 영업일 줄 − 1.
  data.json fx 가 이력의 마지막 줄(같은 날짜 · 같은 값 · final)일 때만. 이력이 없거나, 그 전 영업일 줄이 없거나, fx 가 야후 값 ·
  남겨 둔 이력 · 아직 끝나지 않은 줄이면 수준만, 변화 자리에 '하루 변화 자료는 없어요.' (say-why 53 의 승인 문구, 국고채 3년과 같아요).
- 홈의 '오늘': 달러 종목도 원화 변화로 세요 — 주식 수 × (오늘 $ 종가 × 오늘 환율 − 그 전 $ 종가 × 그 종가 날짜의 환율).
  오늘 $ 종가는 usPxDate 의 종가, 그 전 $ 종가는 그 전 미국 거래일(d1 이 견주는 봉, fetch_data.us_d1)의 종가(값 ÷ (1 + d1)).
  환율은 앱의 규칙대로 그 날짜의 fxHist 줄, 사이에 한국 휴장일만 있으면 그 전 줄 (records.rateFor · weekly.weekRate). 오늘 환율은
  data.json fx 그 자체여야 해요 (평가 금액의 환율 — 그래서 오늘 = 지금 평가 금액 − 그 전 종가의 평가 금액).
  두 환율이 다 없으면 예전처럼 '오늘'을 빼요. 그 전 종가의 환율이 없을 때만 '어제 환율 자료가 없어 오늘 변화는 계산하지 않았어요.'
  (Jack 의 say-why 26 첫 줄). 오늘 환율이 공식 종가가 아니거나 다른 날의 것이면(미국 휴장 다음 날 아침) 줄 없이 빼고 콘솔에 남겨요.
- 원화 종목만 있는 포트폴리오는 예전과 똑같은 계산이에요 (반올림 경계도 그대로).
"""
import json
import os
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node 가 없어요")
_B = {}

NO_DAY = "하루 변화 자료는 없어요."                                    # Jack, 2026-12-13 (say-why 53)
DAY_USD = "어제 환율 자료가 없어 오늘 변화는 계산하지 않았어요."         # Jack, 2026-12-13 (say-why 26, first line)
DAY_NO_D1 = "오늘 등락률이 없는 종목이 있어 오늘 변화는 계산하지 않았어요."  # Jack, 2026-12-13 (say-why 26, second line)

# 12-11 발행본(데이터 브랜치)의 마지막 여섯 줄 그대로
ROWS = [["2026-12-04", 1322.7], ["2026-12-07", 1314.4], ["2026-12-08", 1320.2], ["2026-12-09", 1319.9], ["2026-12-10", 1321.2], ["2026-12-11", 1327.7]]
PX = "2026-12-11"


def hist(rows=None, final=True):
    rows = ROWS if rows is None else rows
    return {"asOf": rows[-1][0], "final": final, "rows": rows}


def run(body, **data):
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-fxday-")
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            for name, mod in (("FD", "fxday.js"), ("Hm", "home.js"), ("T", "track.js"), ("R", "rules.js"), ("D", "dayshare.js"), ("L", "stocklist.js"),
                              ("MK", "market.jsx"), ("H2", "home2.jsx"), ("DC", "deckcalc.js"), ("F", "format.js"), ("E", "engine.js"), ("P", "pf.js")):
                f.write(f"export * as {name} from {json.dumps(os.path.join(ROOT, 'src', 'v2', mod))};\n")
            f.write(f"export {{ C }} from {json.dumps(os.path.join(ROOT, 'src', 'copy', 'v2.js'))};\n")
        exe = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
        r = subprocess.run([exe, entry, "--bundle", "--format=esm", "--platform=node", f"--outfile={tmp}/b.mjs", "--log-level=error",
                            "--loader:.js=jsx", "--loader:.jsx=jsx", "--jsx=automatic", "--charset=utf8", "--external:react", "--external:react-dom"],
                           cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        os.symlink(os.path.join(ROOT, "node_modules"), os.path.join(tmp, "node_modules"))
        _B["p"] = tmp
    pre = "".join(f"const {k} = {json.dumps(v, ensure_ascii=False)};\n" for k, v in data.items())
    code = ("import { FD, Hm, T, R, D, L, MK, H2, DC, F, E, P, C } from './b.mjs';\n"
            "import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';\n"
            "const warns = []; console.warn = (m) => warns.push(String(m)); console.info = () => {};\n"
            + pre + HELP + "let out;\n" + body + "\nprocess.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=_B["p"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B["p"], ignore_errors=True)


def kr(t, nk, price, d1, **kw):
    return {"t": t, "nk": nk, "ne": nk, "cls": "kr", "price": price, "val20": 50.0, "vz": 50, "debt": 50, "ind": "semi", "indName": "반도체",
            "beta": 1.0, "betaSE": 0.05, "fy": 2025, "d1": d1, **kw}


def us(t, nk, price, d1, **kw):
    s = {"t": t, "nk": nk, "ne": nk, "cls": "us", "ccy": "USD", "price": price, "val": 50.0, "vz": 40, "ind": "software", "indName": "소프트웨어",
         "beta": 1.0, "betaSE": 0.05, "dy": 1.0, **kw}
    if d1 is not None:
        s["d1"] = d1
    return s


# 12-11 발행본의 두 종목 그대로 (AAPL 338.65 · −0.81%, 삼성전자 175,900 · −5.89%)
STOCKS = [kr("005930", "삼성전자", 175900.0, -5.89), kr("000660", "SK하이닉스", 500000.0, 1.0),
          us("AAPL", "Apple Inc.", 338.65, -0.81), us("OLDP", "Old Close Inc.", 50.0, None, pxd="2026-12-10")]
DATA = {"pxDate": PX, "usPxDate": PX, "fx": 1327.7, "fxDate": PX, "stocks": STOCKS}

HELP = """
const isKr = (t) => /^[0-9]/.test(t);
const nkOf = (t) => (DATA.stocks.find((s) => s.t === t) || {}).nk || t;
const loadOf = (data, macro) => ({ status: 'ok', data, macro, missing: [], fresh: { md: null, days: 0, stale: false },
  byT: new Map(data.stocks.map((s) => [s.t, s])), coByT: new Map(), preview: false });
const NOW = Date.parse('2026-12-12T09:00:00+09:00');
// the real ctx (rules.todayCtx: usdDay from data.json and macro.json), on data taken as fresh (these files carry no publish times)
const ctxFor = (data, macro) => ({ ...R.todayCtx(loadOf(data, macro), NOW), state: { ok: true } });
const band = (target) => ({ id: 'band', kind: 'band', check: 'checked', target, bands: [0.75 * target, 1.25 * target, 1.4 * target] });
const imp = (rows, purchases = []) => {
  const ts = [...new Set([...rows.map((r) => r[0]), ...purchases.map((p) => p.t)])];
  return { id: 'dimp', name: 'p', kind: 'imported', createdAt: '2026-10-01', settings: { points: { value: 3 }, strict: 'normal' },
    holdings: ts.map((t) => ({ t, nk: nkOf(t), cls: isKr(t) ? 'kr' : 'us' })),
    imported: rows.map(([t, qty]) => ({ t, nk: nkOf(t), ccy: isKr(t) ? 'KRW' : 'USD', qty })), purchases };
};
const built = (ts, purchases) => ({ id: 'dbuilt', name: 'b', createdAt: '2026-10-01', planFx: 1300,
  holdings: ts.map((t) => ({ t, nk: nkOf(t), cls: isKr(t) ? 'kr' : 'us', target: 1 / ts.length, plannedQty: 1, rules: [band(1 / ts.length)] })), purchases });
const buy = (t, qty, price, date, fx) => ({ t, date, qty, price, ccy: isKr(t) ? 'KRW' : 'USD', ...(isKr(t) ? {} : fx === null ? {} : { fx: fx || 1300 }) });
const blockOf = (deck, ctx) => { const ev = R.evaluateAll([deck], ctx); return Hm.homeBlocks([deck], ev, ctx, ctx.byT ? [...ctx.byT.values()] : [])[0] || null; };
const moneyOf = (deck, ctx) => { const b = blockOf(deck, ctx); return b ? b.money : null; };
const card = (deck, ctx, late = false) => { const b = blockOf(deck, ctx); return renderToStaticMarkup(h(H2.MoneyCard, { block: b, pxDate: PX, late, load: loadOf(DATA, null) })); };
"""


# ── fxday: 원/달러 칸 ──
def test_tile_change_is_todays_rate_against_the_previous_business_day():
    got = run("""
const t = (data, macro) => FD.fxTile(data, macro);
const m = (h) => ({ fxHist: h });
out = {
  ok: t(DATA, m(HIST)),
  holiday: t({ ...DATA, fx: 1342.8, fxDate: '2026-10-09' }, m({ asOf: '2026-10-09', final: true, rows: [['2026-10-02', 1350.6], ['2026-10-05', 1344.0], ['2026-10-06', 1343.6], ['2026-10-08', 1338.5], ['2026-10-09', 1342.8]] })),
  afterKrHoliday: t({ ...DATA, fx: 1343.6, fxDate: '2026-10-06' }, m({ asOf: '2026-10-06', final: true, rows: [['2026-10-02', 1350.6], ['2026-10-06', 1343.6]] })),
  gap: t(DATA, m({ ...HIST, rows: HIST.rows.filter((r) => r[0] !== '2026-12-10') })),
  noHist: t(DATA, {}), noMacro: t(DATA, null), bad: t(DATA, m({ ...HIST, rows: [...HIST.rows].reverse() })), asOf: t(DATA, m({ ...HIST, asOf: '2026-12-10' })),
  live: t(DATA, m({ ...HIST, final: false })), yahoo: t({ ...DATA, fx: 1324.8 }, m(HIST)), oldHist: t({ ...DATA }, m({ ...HIST, asOf: '2026-12-10', rows: HIST.rows.slice(0, -1) })),
  noFxDate: t({ ...DATA, fxDate: undefined }, m(HIST)), one: t(DATA, m({ asOf: PX, final: true, rows: [[PX, 1327.7]] })),
};""", HIST=hist(), PX=PX, DATA=DATA)
    assert got["ok"]["why"] is None and got["ok"]["prev"] == "2026-12-10" and abs(got["ok"]["change"] - (1327.7 / 1321.2 - 1) * 100) < 1e-12, got["ok"]
    # an ECOS row on a KRX holiday (2026-10-09 한글날) is just the previous row; across a KRX holiday with no row (10-05) the row before it
    assert got["holiday"]["prev"] == "2026-10-08" and abs(got["holiday"]["change"] - (1342.8 / 1338.5 - 1) * 100) < 1e-12, got["holiday"]
    assert got["afterKrHoliday"]["prev"] == "2026-10-02", got["afterKrHoliday"]
    # a Korean business day without a row: no change, never across it
    assert got["gap"] == {"change": None, "prev": None, "why": "prev"}, got["gap"]
    for k in ("noHist", "noMacro", "bad", "asOf"):
        assert got[k] == {"change": None, "prev": None, "why": "hist"}, (k, got[k])
    # data.json fx is not the history's last final row: a live row, Yahoo's rate, a history kept from an earlier run, no fxDate
    for k in ("live", "yahoo", "oldHist", "noFxDate"):
        assert got[k] == {"change": None, "prev": None, "why": "today"}, (k, got[k])
    assert got["one"]["why"] == "prev" and got["one"]["change"] is None


def test_market_tiles_show_the_fx_change_or_say_there_is_none():
    got = run("""
const macro = (h) => ({ idxHist: { KOSPI: { asOf: PX, rows: [['2026-12-10', 4100], [PX, 4000]] }, SP500: { asOf: PX, rows: [['2026-12-10', 6800], [PX, 6850]] } },
  curve: { tenors: [1, 2, 3], now: [2.5, 2.6, 2.7], ago: [3, 3, 3], date: PX }, ...(h ? { fxHist: h } : {}) });
const tileOf = (html, id) => { const i = html.indexOf('data-id="' + id + '"'); const j = html.indexOf('data-ui-v2="market-tile"', i + 1); return html.slice(i, j < 0 ? undefined : j); };
const texts = (html, name) => [...html.matchAll(new RegExp('data-ui-v2="' + name + '"[^>]*>([^<]*)<', 'g'))].map((x) => x[1]);
const view = (data, m) => { const html = renderToStaticMarkup(h(MK.MarketTiles, { load: loadOf(data, m), cols: 2 })); const fx = tileOf(html, 'usdkrw');
  return { change: texts(fx, 'tile-change'), noDay: texts(fx, 'tile-no-day'), date: texts(fx, 'tile-date'), value: texts(fx, 'tile-value'),
    kr3y: texts(tileOf(html, 'kr3y'), 'tile-no-day'), colour: (fx.match(/data-ui-v2="tile-change" style="[^"]*color:([^;"]*)/) || [])[1] || null }; };
const tiles = L.marketTiles(loadOf(DATA, macro(HIST)));
out = { tile: tiles.find((x) => x.id === 'usdkrw'), ok: view(DATA, macro(HIST)), down: view({ ...DATA, fx: 1310.0 }, macro({ ...HIST, rows: [...HIST.rows.slice(0, -1), [PX, 1310.0]] })),
  none: view(DATA, macro(null)), gap: view(DATA, macro({ ...HIST, rows: HIST.rows.filter((r) => r[0] !== '2026-12-10') })), yahoo: view({ ...DATA, fx: 1324.8 }, macro(HIST)),
  noMacro: view(DATA, null), whys: [null, { fxHist: { ...HIST, rows: HIST.rows.filter((r) => r[0] !== '2026-12-10') } }, { fxHist: { ...HIST, final: false } }]
    .map((m) => L.marketTiles(loadOf(DATA, m ? macro(m.fxHist) : macro(null))).find((x) => x.id === 'usdkrw').why) };""", HIST=hist(), PX=PX, DATA=DATA)
    t = got["tile"]
    assert t["value"] == 1327.7 and t["date"] == PX and t["why"] is None and abs(t["change"] - (1327.7 / 1321.2 - 1) * 100) < 1e-12, t
    # the same format as the index tiles: signed %, one decimal, the price red/blue only for up/down
    assert got["ok"]["change"] == ["+0.5%"] and got["ok"]["noDay"] == [] and got["ok"]["value"] == ["1,327.7원"], got["ok"]
    assert got["down"]["change"] == ["−0.8%"] and got["down"]["noDay"] == [], got["down"]
    assert got["ok"]["colour"] != got["down"]["colour"] and got["ok"]["kr3y"] == [NO_DAY], got
    # no change worked out: the level, its date, and the approved row-53 line in the change's place (as 국고채 3년)
    for k in ("none", "gap", "yahoo", "noMacro"):
        assert got[k]["change"] == [] and got[k]["noDay"] == [NO_DAY] and got[k]["value"] == ["1,327.7원" if k != "yahoo" else "1,324.8원"], (k, got[k])
    # the reason, which the screen says in the console (market.jsx MarketTiles: "no change (why)")
    assert got["whys"] == ["hist", "prev", "today"], got["whys"]


# ── fxday: 달러 종목 '오늘'의 두 환율 ──
def test_the_two_rates_pair_each_close_with_its_own_date():
    got = run("""
const u = (data, h) => FD.usdDay(data, h === undefined ? { fxHist: HIST } : h === null ? null : { fxHist: h });
const ecos = { asOf: '2026-12-30', final: true, rows: [['2026-12-28', 1400.0], ['2026-12-29', 1401.0], ['2026-12-30', 1402.0]] };
out = {
  ok: u(DATA), wonD1: FD.wonD1(-0.81, u(DATA)), badD1: [FD.wonD1(null, u(DATA)), FD.wonD1(-100, u(DATA)), FD.wonD1(1, { ok: false })],
  // 2026-12-31: Korea closed, the US trades; ECOS has no 12-31 row: the US close of 12-31 takes 12-30's rate, the close before it (12-30) too
  krHoliday: u({ ...DATA, pxDate: '2026-12-30', usPxDate: '2026-12-31', fx: 1402.0, fxDate: '2026-12-30' }, ecos),
  // the morning after Thanksgiving (2026-11-26, US closed): US prices of 11-25, the rate of 11-26: not the same day, nothing worked out
  usHoliday: u({ ...DATA, pxDate: '2026-11-26', usPxDate: '2026-11-25', fx: 1460.0, fxDate: '2026-11-26' },
    { asOf: '2026-11-26', final: true, rows: [['2026-11-24', 1470.0], ['2026-11-25', 1465.0], ['2026-11-26', 1460.0]] }),
  // the Friday after it: the previous US trading day of 11-27 is 11-25
  afterUsHoliday: u({ ...DATA, pxDate: '2026-11-27', usPxDate: '2026-11-27', fx: 1455.0, fxDate: '2026-11-27' },
    { asOf: '2026-11-27', final: true, rows: [['2026-11-24', 1470.0], ['2026-11-25', 1465.0], ['2026-11-26', 1460.0], ['2026-11-27', 1455.0]] }),
  // Monday's close against Friday's
  monday: u({ ...DATA, pxDate: '2026-12-07', usPxDate: '2026-12-07', fx: 1314.4, fxDate: '2026-12-07' }, { ...HIST, asOf: '2026-12-07', rows: HIST.rows.slice(0, 2) }),
  prevGap: u(DATA, { ...HIST, rows: HIST.rows.filter((r) => r[0] !== '2026-12-10') }),
  noHist: u(DATA, null), noRows: u(DATA, {}), live: u(DATA, { ...HIST, final: false }), yahoo: u({ ...DATA, fx: 1324.8 }), kept: u(DATA, { ...HIST, asOf: '2026-12-10', rows: HIST.rows.slice(0, -1) }),
  usLater: u({ ...DATA, usPxDate: '2026-12-14' }), noUsDate: u({ ...DATA, usPxDate: null }),
  prevUs: [FD.prevUsDay('2026-12-14'), FD.prevUsDay('2026-11-27'), FD.prevUsDay('2027-01-04'), FD.prevUsDay('x')],
  sets: [...FD.NO_PREV_RATE].sort(),
};""", HIST=hist(), DATA=DATA)
    assert got["ok"] == {"ok": True, "r1": 1327.7, "r0": 1321.2, "date": PX, "prev": "2026-12-10", "r0Date": "2026-12-10"}, got["ok"]
    assert abs(got["wonD1"] - ((1 - 0.0081) * 1327.7 / 1321.2 - 1) * 100) < 1e-12 and got["badD1"] == [None, None, None], got
    assert got["krHoliday"] == {"ok": True, "r1": 1402.0, "r0": 1402.0, "date": "2026-12-31", "prev": "2026-12-30", "r0Date": "2026-12-30"}, got["krHoliday"]
    assert got["usHoliday"] == {"ok": False, "why": "date"}, got["usHoliday"]
    assert got["afterUsHoliday"]["ok"] and got["afterUsHoliday"]["prev"] == "2026-11-25" and got["afterUsHoliday"]["r0"] == 1465.0, got["afterUsHoliday"]
    assert got["monday"]["ok"] and got["monday"]["prev"] == "2026-12-04" and got["monday"]["r0"] == 1322.7, got["monday"]
    assert got["prevGap"] == {"ok": False, "why": "prev"}, got["prevGap"]
    assert got["noHist"] == {"ok": False, "why": "hist"} and got["noRows"] == {"ok": False, "why": "hist"}
    for k in ("live", "yahoo", "kept"):
        assert got[k] == {"ok": False, "why": "today"}, (k, got[k])
    # a US date after the rate with a Korean business day between (12-14 is a Monday): not today's rate
    assert got["usLater"] == {"ok": False, "why": "date"} and got["noUsDate"] == {"ok": False, "why": "date"}
    assert got["prevUs"] == ["2026-12-11", "2026-11-25", "2026-12-31", None], got["prevUs"]
    assert got["sets"] == ["hist", "prev"]


# ── 홈: 오늘 ──
def test_home_today_counts_a_dollar_holding_in_won_at_each_closes_rate():
    got = run("""
const ctx = ctxFor(DATA, { fxHist: HIST });
const d = imp([['AAPL', 10], ['005930', 10]]);
const b = built(['AAPL', '005930'], [buy('AAPL', 10, 300, '2026-11-02', 1400), buy('005930', 10, 150000, '2026-11-02')]);
out = { usd: ctx.usdDay, imp: moneyOf(d, ctx), built: moneyOf(b, ctx), usOnly: moneyOf(imp([['AAPL', 3]]), ctx),
  main: moneyOf(d, { ...ctx, usdDay: undefined }), warned: warns.filter((w) => w.includes('dollars')) };""", HIST=hist(), DATA=DATA)
    aapl_now, aapl_prev = 10 * 338.65 * 1327.7, 10 * 338.65 / (1 - 0.0081) * 1321.2
    s_now, s_prev = 10 * 175900.0, 10 * 175900.0 / (1 - 0.0589)
    amount = (aapl_now + s_now) - (aapl_prev + s_prev)
    for k in ("imp", "built"):
        m = got[k]
        assert m["ok"] and abs(m["value"] - (aapl_now + s_now)) < 1e-6, (k, m)
        assert abs(m["day"]["amount"] - amount) < 1e-6 and abs(m["day"]["pct"] - (amount / (aapl_prev + s_prev)) * 100) < 1e-9, (k, m["day"], amount)
        assert "dayWhy" not in m, m
    # the 12-11 numbers: −124,614원 (−1.95%): AAPL −14,525원 (the dollar fall −0.81% less the rate's rise +0.49%), 삼성전자 −110,089원
    assert round(got["imp"]["day"]["amount"]) == -124614 and round(got["imp"]["day"]["pct"], 2) == -1.95, got["imp"]["day"]
    assert round(aapl_now - aapl_prev) == -14525 and round(s_now - s_prev) == -110089
    u = got["usOnly"]["day"]
    assert abs(u["pct"] - ((1 - 0.0081) * 1327.7 / 1321.2 - 1) * 100) < 1e-9, u
    # a ctx made without the rates (older callers): as before, no 오늘 and no line
    assert got["main"]["day"] is None and "dayWhy" not in got["main"], got["main"]
    assert got["warned"] == [], got["warned"]


def test_records_on_the_us_price_date_count_from_their_own_won_cost():
    got = run("""
const ctx = ctxFor(DATA, { fxHist: HIST });
const v = 338.65 * 1327.7;
// bought on the US price date at $337 and 1,325원 (its saved rate): from its won cost to the close
const on = built(['AAPL'], [buy('AAPL', 4, 300, '2026-11-02', 1400), buy('AAPL', 2, 337, PX, 1325)]);
// bought after it (a record dated Saturday 12-12): in neither end
const after = built(['AAPL'], [buy('AAPL', 4, 300, '2026-11-02', 1400), buy('AAPL', 2, 337, '2026-12-12', 1325)]);
// all bought after it: 0원 (0.0%)
const allAfter = built(['AAPL'], [buy('AAPL', 2, 337, '2026-12-12', 1325)]);
// a 가진 종목 row and a 샀어요 record on the price date
const impOn = imp([['AAPL', 4]], [buy('AAPL', 2, 337, PX, 1325)]);
// a dollar purchase on the price date saved without any rate (and the portfolio's planFx gone): cannot be placed, 오늘 left out
const noRate = { ...built(['AAPL'], [buy('AAPL', 4, 300, '2026-11-02', 1400), { ...buy('AAPL', 2, 337, PX, null), noFx: true }]), planFx: undefined };
out = { v, on: moneyOf(on, ctx).day, after: moneyOf(after, ctx).day, allAfter: moneyOf(allAfter, ctx).day, impOn: moneyOf(impOn, ctx).day,
  noRate: [moneyOf(noRate, ctx).day, moneyOf(noRate, ctx).dayWhy || null], warned: warns.filter((w) => w.includes('rate')) };""", HIST=hist(), DATA=DATA, PX=PX)
    v = got["v"]
    prev_held = 4 * 338.65 / (1 - 0.0081) * 1321.2
    for k in ("on", "impOn"):
        now = 6 * v
        prev = prev_held + 2 * 337 * 1325
        assert abs(got[k]["amount"] - (now - prev)) < 1e-6 and abs(got[k]["pct"] - (now / prev - 1) * 100) < 1e-9, (k, got[k])
    assert abs(got["after"]["amount"] - (4 * v - prev_held)) < 1e-6 and abs(got["after"]["pct"] - (4 * v / prev_held - 1) * 100) < 1e-9, got["after"]
    assert got["allAfter"] == {"pct": 0, "amount": 0, "mixed": True} or got["allAfter"] == {"pct": 0, "amount": 0}, got["allAfter"]
    assert got["noRate"] == [None, None], got["noRate"]
    assert any("without a rate" in w and '"2026-12-11"' in w for w in got["warned"]), got["warned"]



def test_on_a_korean_holiday_records_are_placed_against_the_us_price_date():
    """#254 review S1: 2026-12-31, Korea closed and the US trading. pxDate (Korean close) 12-30, usPxDate 12-31, the rate 12-30's (ECOS has
    no 12-31 row; both US closes take it). A 샀어요 AAPL record dated 12-31 is on the US price date: it counts in 오늘 from its own won
    cost, on both paths (가진 종목: home.js dayStart; built: track.deckDayMove). Placed against the Korean pxDate instead, it would be a
    record after the price date and left out of both ends (a different amount). The Korean holding adds its own last move (12-30 vs 12-29,
    its d1), as main already does for a won-only portfolio on a Korean holiday."""
    got = run("""
const ecos = { asOf: '2026-12-30', final: true, rows: [['2026-12-28', 1400.0], ['2026-12-29', 1401.0], ['2026-12-30', 1402.0]] };
const data = { ...DATA, pxDate: '2026-12-30', usPxDate: '2026-12-31', fx: 1402.0, fxDate: '2026-12-30',
  stocks: DATA.stocks.map((s) => s.t === 'AAPL' ? { ...s, price: 340.0, d1: 1.0 } : s.t === '005930' ? { ...s, price: 180000.0, d1: 2.0 } : s) };
const ctx = { ...R.todayCtx(loadOf(data, { fxHist: ecos }), Date.parse('2027-01-01T09:00:00+09:00')), state: { ok: true } };
const rec = buy('AAPL', 2, 337, '2026-12-31', 1402);
const impD = imp([['AAPL', 4], ['005930', 10]], [rec]);
const builtD = built(['AAPL', '005930'], [buy('AAPL', 4, 300, '2026-11-02', 1400), buy('005930', 10, 150000, '2026-11-02'), rec]);
const day = (d) => { const m = moneyOf(d, ctx); return m ? [m.value, m.day, m.dayWhy || null] : null; };
out = { usd: ctx.usdDay, imp: day(impD), built: day(builtD), warned: warns.filter((w) => w.includes('left out')) };""", DATA=DATA)
    assert got["usd"] == {"ok": True, "r1": 1402.0, "r0": 1402.0, "date": "2026-12-31", "prev": "2026-12-30", "r0Date": "2026-12-30"}, got["usd"]
    now = 6 * 340.0 * 1402.0 + 10 * 180000.0
    prev = 4 * 340.0 / 1.01 * 1402.0 + 2 * 337 * 1402 + 10 * 180000.0 / 1.02
    for k in ("imp", "built"):
        value, day, why = got[k]
        assert abs(value - now) < 1e-6, (k, value, now)
        assert why is None and day is not None, (k, got[k])
        assert abs(day["amount"] - (now - prev)) < 1e-6 and abs(day["pct"] - (now / prev - 1) * 100) < 1e-9, (k, day, now - prev)
    # the record counted: placed against the Korean 12-30 it would be after the price date, in neither end
    wrong = (4 * 340.0 * 1402.0 + 10 * 180000.0) - (4 * 340.0 / 1.01 * 1402.0 + 10 * 180000.0 / 1.02)
    assert abs((now - prev) - wrong) > 1000, (now - prev, wrong)
    assert got["warned"] == [], got["warned"]

def test_without_the_rates_today_is_left_out_and_said_only_when_true():
    got = run("""
const d = imp([['AAPL', 10], ['005930', 10]]);
const at = (data, macro) => { const ctx = ctxFor(data, macro); const m = moneyOf(d, ctx); return [m.day, m.dayWhy || null, ctx.usdDay.why || null]; };
out = {
  noHist: at(DATA, null), prev: at(DATA, { fxHist: { ...HIST, rows: HIST.rows.filter((r) => r[0] !== '2026-12-10') } }),
  today: at({ ...DATA, fx: 1324.8 }, { fxHist: HIST }), live: at(DATA, { fxHist: { ...HIST, final: false } }),
  date: at({ ...DATA, usPxDate: '2026-12-10' }, { fxHist: HIST }),
  // a holding with no change today comes first: Jack's second row-26 line, whatever the rates
  noD1: (() => { const ctx = ctxFor(DATA, null); return [moneyOf(imp([['AAPL', 1], ['OLDP', 1]]), ctx).dayWhy, moneyOf(imp([['005930', 1], ['OLDP', 1]]), ctxFor(DATA, { fxHist: HIST })).dayWhy]; })(),
  krOnly: (() => { const ctx = ctxFor(DATA, null); const m = moneyOf(imp([['005930', 10]]), ctx); return [m.day != null, m.dayWhy || null]; })(),
  unit: [Hm.dayWhy([{ s: DATA.stocks[2], d1: 1 }], { ok: false, why: 'prev' }), Hm.dayWhy([{ s: DATA.stocks[2], d1: 1 }], { ok: false, why: 'today' }),
    Hm.dayWhy([{ s: DATA.stocks[2], d1: 1 }], { ok: true }), Hm.dayWhy([{ s: DATA.stocks[0], d1: 1 }], { ok: false, why: 'hist' }),
    Hm.dayWhy([{ s: DATA.stocks[2], d1: 1 }], undefined), Hm.dayWhy([{ s: DATA.stocks[0], d1: null }, { s: DATA.stocks[2], d1: 1 }], { ok: false, why: 'hist' })],
  warned: warns.filter((w) => w.includes('dollars')),
};""", HIST=hist(), DATA=DATA)
    # the previous close's rate is not in the data: 오늘 left out, Jack's first row-26 line
    assert got["noHist"] == [None, "fx", "hist"] and got["prev"] == [None, "fx", "prev"], got
    # today's rate is not an official close, or the US prices are another day's: left out with no line (no approved words), said in the console
    assert got["today"] == [None, None, "today"] and got["live"] == [None, None, "today"] and got["date"] == [None, None, "date"], got
    assert got["noD1"] == ["d1", "d1"], got["noD1"]
    assert got["krOnly"] == [True, None], got["krOnly"]                  # a won-only portfolio never needs the rates
    assert got["unit"] == ["fx", None, None, None, None, "d1"], got["unit"]
    # each reason said in the console, once per portfolio and reason (home.js fxSay)
    for part in ("no readable exchange-rate history", "the history has no rate for the previous US close's date", "data.json fx is not the history's last final row",
                 "the US price date's rate is not today's rate"):
        assert sum(1 for w in got["warned"] if "today's change left out: a holding priced in dollars and " + part in w) == 1, (part, got["warned"])
    assert len(got["warned"]) == len(set(got["warned"])), got["warned"]


def test_the_home_card_shows_the_amount_or_the_line_in_its_place():
    got = run("""
const d = imp([['AAPL', 10], ['005930', 10]]);
const texts = (html, name) => [...html.matchAll(new RegExp('data-ui-v2="' + name + '"[^>]*>([\\\\s\\\\S]*?)</', 'g'))].map((x) => x[1].replace(/<[^>]+>/g, ''));
const ok = card(d, ctxFor(DATA, { fxHist: HIST }));
const prev = card(d, ctxFor(DATA, null));
const today = card(d, ctxFor({ ...DATA, fx: 1324.8 }, { fxHist: HIST }));
const late = card(d, ctxFor(DATA, null), true);
out = { ok: [texts(ok, 'home-day'), texts(ok, 'home-day-why')], prev: [texts(prev, 'home-day'), texts(prev, 'home-day-why'), (prev.match(/data-why="([^"]*)"/) || [])[1]],
  today: [texts(today, 'home-day'), texts(today, 'home-day-why')], late: [texts(late, 'home-day'), texts(late, 'home-day-why')],
  sw: F.wonText(-124614.44064053614), pct: DC.signedPct(-1.9532440481879632) };""", HIST=hist(), DATA=DATA, PX=PX)
    assert len(got["ok"][0]) == 1 and got["ok"][1] == [], got["ok"]
    assert got["ok"][0][0].startswith("오늘 −") and got["ok"][0][0].endswith("(−2.0%)"), got["ok"]
    assert got["prev"] == [[], [DAY_USD], "fx"], got["prev"]
    assert got["today"] == [[], []], got["today"]
    assert got["late"] == [[], []], got["late"]                           # nothing labelled 오늘 on an older close


def test_won_only_portfolios_are_worked_out_exactly_as_before():
    got = run("""
const ctx = ctxFor(DATA, { fxHist: HIST });
const kr = { ...DATA, stocks: [...DATA.stocks, { ...DATA.stocks[0], t: '000080', nk: '휴스틸 같은', price: 2550, d1: -3.95 }] };
const k = ctxFor(kr, { fxHist: HIST });
const d = imp([['005930', 7], ['000660', 3], ['000080', 11]]);
const b = built(['005930', '000660'], [buy('005930', 7, 150000, '2026-11-02'), buy('000660', 3, 400000, PX)]);
const without = (c) => ({ ...c, usdDay: undefined });
out = { imp: [moneyOf(d, k).day, moneyOf(d, without(k)).day], built: [moneyOf(b, ctx).day, moneyOf(b, without(ctx)).day],
  de: (() => { const ev = R.evaluateAll([b], ctx).decks[0]; return [T.deckDayMove(ev, b, PX, ctx.byT, ctx.usdDay), T.deckDayMove(ev, b, PX, ctx.byT)]; })() };""",
              HIST=hist(), DATA=DATA, PX=PX)
    for k in ("imp", "built", "de"):
        assert got[k][0] == got[k][1] and got[k][0] is not None, (k, got[k])


def test_records_and_code_say_where_it_comes_from():
    def read(p):
        with open(os.path.join(ROOT, p), encoding="utf-8") as f:
            return f.read()
    got = run("out = { usd: C.home.dayUsd, noDay: C.market.noDay, d1: C.home.dayNoD1 };")
    assert got == {"usd": DAY_USD, "noDay": NO_DAY, "d1": DAY_NO_D1}, got
    doc = read("docs/tasks/v18.3-approved-in-chat.md")
    row = next(x for x in doc.splitlines() if x.startswith("| `home.dayUsd` |"))
    assert DAY_USD in row and "Jack, 2026-12-13" in row
    assert "it was to be `home.dayUsd`" not in doc                     # moved out of "Approved but not shipped"
    assert 'const NO_DAY = new Set(["kr3y", "usdkrw"]);' in read("src/v2/market.jsx")
    assert "usdDay: ok ? usdDay(load.data, load.macro || null) : null" in read("src/v2/rules.js")
    for page in ("app.html", "app-preview.html"):
        assert read(page).count(json.dumps(DAY_USD, ensure_ascii=False)) == 1, page
