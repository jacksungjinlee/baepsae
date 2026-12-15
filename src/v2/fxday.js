// ================= 원/달러's day change (시장 tile) and the rates behind a dollar holding's 오늘 (홈) =================
// Pure functions, no React and no Korean text. Unit tests: tests/test_v2_fxday.py (run through Node).
// Since early December macro.json fxHist holds the daily 원/달러 close ({ asOf, final, rows: [[date, rate], ...] }, ECOS 15:30 close of
// each Korean business day under the default source), so both numbers come from it. data.json fx is the rate every won amount uses
// today (since 2026-11-24 fxHist's last row when the run read ECOS, else Yahoo's rate: data.json fxSrc says which); fxDate is its date.
// Neither number is worked out unless data.json fx IS fxHist's last row (same date, same value) and that row is final: a Yahoo rate,
// a history kept from an earlier run or a live last row is never put next to an official close (CLAUDE.md: never mix partial data into
// closing data; one source for both ends, as 이번 주 정리 does, weekly.js).
//
// fxTile (시장 · 홈's 시장 한눈에): today's rate (data.json fx at fxDate) against the history's previous row, as a % like the index tiles.
//   That row is the previous Korean business day's close: no Korean trading day may lie between the two rows (tradedays.js, KRX's
//   table; ECOS also writes rows on some KRX holidays, e.g. 2026-10-09, which are just earlier rows). Otherwise no change (why).
// usdDay (홈's 오늘 for a holding priced in dollars, home.js · track.deckDayMove): the two rates its won change needs.
//   A dollar holding's change today in won = shares × (today's $ close × r1 − the previous $ close × r0):
//   - today's $ close: the close of usPxDate (the US session the data's US prices are from); the previous $ close: the close of the
//     US trading day before it (prevUs), which is what d1 is measured against (fetch_data.us_d1: the last bar over the one before),
//     worked back from d1 as the app already does for every holding (value ÷ (1 + d1)).
//   - each close takes the rate of its own date, the app's rule for every dollar record (records.rateFor, Part I.1; #117 RUNBOOK):
//     fxHist's row of that date, or the last row before it when only Korean non-trading days lie between (ECOS has no row then,
//     e.g. 2026-12-31 when the US trades; weekly.weekRate's round-3 rule).
//   - r1 must be data.json fx itself (the rate 홈's value is in), so 오늘 is exactly the value now less the value at the previous
//     close: usPxDate's rate is fxHist's last row and that row is data.json fx. On a morning after a US holiday (usPxDate before
//     fxDate: the US prices are from the day before the rate) the two differ, so nothing is worked out ("date").
// -> { ok: true, r1, r0, date (usPxDate), prev (prevUs), r0Date (the row r0 came from) } | { ok: false, why }:
//   hist  no fxHist, or one that cannot be read (macro.json did not load, or a row out of order)    [yesterday's rate is not there]
//   prev  the history has no rate for the previous US close's date (a Korean business day missing)  [yesterday's rate is not there]
//   today data.json fx is not the history's last final row (Yahoo's rate, a kept history, a live last row, no fx or fxDate)
//   date  usPxDate is not a readable date, or its rate is not today's (before fxDate, or a Korean business day between)
// wonD1(d1, u): a dollar holding's change today in won, in %, from its change in dollars (d1, %) and usdDay's rates: the value at
// the previous close is value ÷ (1 + d1) × r0 / r1, so 홈's sums (dayshare.dayTotal) take it like any won holding.
import { num } from "./engine.js";
import { isDay, isTradingDay, tradingDaysAfter } from "./tradedays.js";

const pos = (x) => num(x) != null && x > 0;
const DAY = 86400000;
const shift = (iso, n) => new Date(Date.parse(iso + "T00:00:00Z") + n * DAY).toISOString().slice(0, 10);

// The history's rows when every one is [a real date, a rate above 0] in date order (track.validRows' rule; not imported from
// track.js, which imports rules.js, which imports this file), and its asOf is its last row's date.
function histRows(h) {
  const rows = h && Array.isArray(h.rows) ? h.rows : null;
  if (!rows || !rows.length || typeof h.asOf !== "string") return null;
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i];
    if (!Array.isArray(r) || r.length !== 2 || !isDay(r[0]) || !pos(r[1])) return null;
    if (i && !(rows[i - 1][0] < r[0])) return null;
  }
  return h.asOf === rows[rows.length - 1][0] ? rows : null;
}

// No Korean trading day d with a < d < b.
const noKrDayBetween = (a, b) => b <= a || tradingDaysAfter(a, shift(b, -1), "KR") === 0;

// The row giving date's rate: the row of that date, or the last one before it with only Korean non-trading days after it up to
// date. null when there is none.
function rowFor(rows, date) {
  let hit = null;
  for (const r of rows) { if (r[0] <= date) hit = r; else break; }
  return hit && noKrDayBetween(hit[0], shift(date, 1)) ? hit : null;
}

// data.json fx when it is the history's last row, final; else null.
function todayRow(data, h, rows) {
  const fx = data ? num(data.fx) : null;
  const last = rows ? rows[rows.length - 1] : null;
  if (!last || h.final !== true || !(fx > 0) || data.fxDate !== last[0] || Math.abs(fx - last[1]) >= 0.005) return null;
  return last;
}

// The US trading day before date (US table in tradedays.js; outside it every weekday counts).
export function prevUsDay(date) {
  if (!isDay(date)) return null;
  let d = shift(date, -1);
  for (let i = 0; i < 14 && !isTradingDay(d, "US"); i++) d = shift(d, -1);
  return isTradingDay(d, "US") ? d : null;
}

// 시장's 원/달러 change. data: data.json · macro: macro.json (either may be null). -> { change (%) | null, prev (date) | null, why }
export function fxTile(data, macro) {
  const h = macro ? macro.fxHist : null;
  const rows = histRows(h);
  if (!rows) return { change: null, prev: null, why: "hist" };
  const last = todayRow(data, h, rows);
  if (!last) return { change: null, prev: null, why: "today" };
  if (rows.length < 2) return { change: null, prev: null, why: "prev" };
  const prev = rows[rows.length - 2];
  if (!noKrDayBetween(prev[0], last[0])) return { change: null, prev: null, why: "prev" };
  return { change: (data.fx / prev[1] - 1) * 100, prev: prev[0], why: null };
}

// The rates of a dollar holding's 오늘 (see above). data: data.json · macro: macro.json (either may be null).
export function usdDay(data, macro) {
  const h = macro ? macro.fxHist : null;
  const rows = histRows(h);
  if (!rows) return { ok: false, why: "hist" };
  const last = todayRow(data, h, rows);
  if (!last) return { ok: false, why: "today" };
  const date = data.usPxDate;
  if (!isDay(date)) return { ok: false, why: "date" };
  if (rowFor(rows, date) !== last) return { ok: false, why: "date" };
  const prev = prevUsDay(date);
  const r0 = prev ? rowFor(rows, prev) : null;
  if (!r0) return { ok: false, why: "prev" };
  return { ok: true, r1: data.fx, r0: r0[1], date, prev, r0Date: r0[0] };
}

// Which usdDay reasons Jack's line "어제 환율 자료가 없어 오늘 변화는 계산하지 않았어요." is true for (home.js dayWhy "fx"): the rate of the
// previous close is not in the data. Not "today" or "date": yesterday's rate is there, today's is not an official close or is
// another day's (no approved line yet; said in the console).
export const NO_PREV_RATE = new Set(["hist", "prev"]);

// A dollar holding's d1 (%) in won with usdDay's rates (u.ok), else null.
export const wonD1 = (d1, u) => (num(d1) != null && d1 > -100 && u && u.ok && pos(u.r1) && pos(u.r0) ? ((1 + d1 / 100) * u.r1 / u.r0 - 1) * 100 : null);
