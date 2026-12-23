// ================= 기록: 샀어요 · 팔았어요 · 배당 받았어요 on an existing portfolio (v19.6a, Part A.1–A.3) =================
// Pure functions, no React and no Korean text (records.jsx turns the results into copy from src/copy/v2.js).
// Spec: docs/tasks/v19.6-records-alerts-dark.md A.1 (store rules), A.2 (screens), A.3 (taking a stock out), Part I.1 (the
// exchange rate of a record's date). Unit tests: tests/test_v2_records.py (run through Node).
//
// Every edit returns the whole store (the caller saves it with store.writeStore, which checks it again) or a refusal
// { ok: false, why } the screen turns into an approved line. Nothing is saved that the store's own check would refuse.
import { recordId, deckProblem, problemText } from "./store.js";
import { belowZero, heldUnits, UNIT, okUnits, byAmount, VIEW_SPLITS, sellAllUnits, fracHeld, fracSalesOk, splitDateOf, bonusKept, splitsOf } from "./held.js";
import { ledger, splitsToStore, purchaseRate, splitSince } from "./lots.js";
import { VIEW_SDIVS, sdivsToStore, BONUS_KEEP } from "./sdiv.js";
import { validRows } from "./track.js";

const isNum = (x) => typeof x === "number" && Number.isFinite(x);
const pos = (x) => isNum(x) && x > 0;
const DATE = /^\d{4}-\d{2}-\d{2}$/;
const realDate = (x) => typeof x === "string" && DATE.test(x) && new Date(x + "T00:00:00Z").toISOString().slice(0, 10) === x;

// ---------------- the exchange rate of a record's date (A.1, Part I.1) ----------------
// A record's date is the US trading date of the purchase, sale or dividend, as the user typed it (#117 RUNBOOK: "which date a
// record uses"). A new USD record saves the won-per-dollar rate of that date: today's from data.json fx (as 샀어요 always
// did), a past date's from macro.json fxHist ({ asOf, final, rows: [[date, rate], ...] }, since 2016; under the default
// source ecos_close row D is the Seoul close on Korean business day D): that date's row, or the last row before it (a
// weekend or a Korean holiday). Contract (#117): the rows speak only for dates on or before asOf. Never another day's rate:
//   - a date before 2016-01-01 is saved without a rate and marked noFx (Part I.1: left out of won totals, the existing noFx
//     line says so; never costed at the portfolio's planFx: lots.purchaseRate);
//   - today: data.json fx, only while the data is fresh (stale data's fx is an older day's);
//   - a past date after fxHist's last close: not saved yet (round-2 review, spec A.1: only a today-dated record takes
//     data.json fx; the next publish's fxHist will have that day). Its own reason, "notYet" (Jack, 2026-11-13: its own
//     line, "이 날짜의 환율이 아직 없어요. …"), when the history itself can be read;
//   - no fxHist, one that cannot be read, or a date from 2016 on that it does not reach (under ECOS, 2016-01-01 to 01-03 come
//     before the first row 2016-01-04: no row on or before them): not saved yet;
//   - final not true (yahoo_next at the 06:40 publish says false: its last row is the run's live rate, not the day's; a
//     missing or odd flag counts as not final, round-2 review): a date whose rate would be that last row is not saved yet
//     either; the next publish has it final.
// The US trade date of now (audit 2.1, 2026-11-24): a dollar record made during the US session after Korean midnight (23:30–06:00
// KST in winter, 22:30–05:00 in summer) is dated New York's date, the Korean date's day before, as the form's hint asks ("미국
// 주식은 미국 현지 날짜로 적어 주세요."); the date rolls over at 20:00 New York, when the overnight session starts booking the next
// trading day (format.usTradeDay, env.usDay).
// A temporary rate (Jack, 2026-11-27: "not at today's rate. Save it right away at the latest available rate, marked temporary,
// and replace it with that date's official rate automatically when the morning data arrives"): with the screens' env (usDay
// given), a dollar record dated "today" — the US trade date of now or Korea's today — whose date the history does not have yet
// is saved at the latest rate the app has (data.json fx) and marked temporary ({ temp: true } here, rateTemp on the record);
// withOfficialRates puts that date's rate in its place once loaded data has it. Never while the data is stale (the today line,
// rec.noTodayRate, as before). A date the history has takes its row, as before (the morning after: the US trade date of the
// night). Any other date after the history keeps "notYet" (rec.rateNotYet). Without usDay (tests of main's rule, weekly.js),
// main's answers: Korea's today takes data.json fx unmarked.
// env: { today, usDay?, fx, fxDate, fxHist, stale } (usDay: format.usTradeDay, only from the screens that save dollar records).
// -> { ok: true, fx, temp? } | { ok: true, fx: null, before: true } | { ok: false, why: "today" (today's rate: the approved
//    past-date line does not fit) | "notYet" (a past date after the history's last day) | "past" (any other past date:
//    "환율 정보를 불러오지 못해 … 지난 날짜의 …") | "date" }
export const FX_FROM = "2016-01-01";
export function rateFor(date, env) {
  const e = env || {};
  if (typeof e.usDay !== "string" || !realDate(date) || (date !== e.today && date !== e.usDay)) return histRate(date, e);
  const h = histRate(date, { ...e, today: null });
  return h.ok ? h : pos(e.fx) && !e.stale ? { ok: true, fx: e.fx, temp: true } : { ok: false, why: "today" };
}
const todayRate = (e) => (pos(e.fx) && !e.stale ? { ok: true, fx: e.fx } : { ok: false, why: "today" });
function histRate(date, e) {
  if (!realDate(date)) return { ok: false, why: "date" };
  if (date < FX_FROM) return { ok: true, fx: null, before: true };
  if (date === e.today) return todayRate(e);
  const rows = validRows(e.fxHist);
  if (!rows || typeof e.fxHist.asOf !== "string" || e.fxHist.asOf !== rows[rows.length - 1][0]) return { ok: false, why: "past" };
  if (date < rows[0][0]) return { ok: false, why: "past" };
  if (date > rows[rows.length - 1][0]) return { ok: false, why: "notYet" };
  let lo = 0, hi = rows.length - 1, hit = null;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (rows[mid][0] <= date) { hit = rows[mid]; lo = mid + 1; } else hi = mid - 1;
  }
  if (hit && e.fxHist.final !== true && hit === rows[rows.length - 1]) return { ok: false, why: "past" };   // final only when it says so
  return hit ? { ok: true, fx: hit[1] } : { ok: false, why: "past" };
}
// The line a refused rate gets (records.jsx's forms and 매수 계획's 샀어요, plan.jsx): "today" (rec.noTodayRate), "notYet"
// (rec.rateNotYet, Jack 2026-11-13), else "past" (rec.noPastRate).
export const rateRefusal = (why) => (why === "today" || why === "notYet" ? why : "past");
// The rate part of a new USD record: { fx } (with rateTemp: true when it is the temporary rate, rateFor's temp), or, before
// 2016, { noFx: true } (store.js: never costed at planFx). plan.jsx's 샀어요 builds the same part.
export const ratePart = (r) => (pos(r.fx) ? { fx: r.fx, ...(r.temp === true ? { rateTemp: true } : {}) } : r.before ? { noFx: true } : {});

// ---------------- temporary rates replaced by their dates' rates (Jack, 2026-11-27) ----------------
// Every dollar record marked rateTemp (in a portfolio's lists and in its history entries) whose date the history now covers
// gets that date's rate: the history's row of its date, the rate a record of that date typed now saves (rateFor without a
// today: fxHist only). Its own row once it exists; a date that never gets one (a weekend, a Korean holiday: ECOS has no Seoul
// close then) is covered once the history has a later row (rows come in date order, so its own row will never come), and
// then takes the last row before it, as every record of such a date does (#117 RUNBOOK). Never before: while the history
// ends before the date (or ends on it with a last row not marked final) the record stays temporary. A sale of a holding put
// in by amount (판 금액 in won) keeps its won amount: its dollar price moves with the rate (price × old / new), so qty × price
// × fx stays what was typed. Idempotent (nothing marked: the same object). -> { data, fixed: [{ id, t, date, kind, from, to }],
// waiting: [{ id, t, date, kind }] }
const TEMP_LISTS = [["purchases", "buy"], ["sales", "sell"], ["divs", "div"]];
export function withOfficialRates(data, fxHist) {
  const fixed = [], waiting = [];
  if (!data || !Array.isArray(data.decks)) return { data, fixed, waiting };
  const env = { today: null, fxHist };
  const fixList = (deckId, list, kind, wonSale) => {
    if (!Array.isArray(list) || !list.some((r) => r && r.rateTemp === true)) return list;
    return list.map((r) => {
      if (!r || r.rateTemp !== true || r.ccy !== "USD") return r;
      const x = rateFor(r.date, env);
      if (!(x.ok && pos(x.fx))) { waiting.push({ id: deckId, t: r.t, date: r.date, kind }); return r; }
      const { rateTemp: _t, ...rest } = r;
      const out = { ...rest, fx: x.fx };
      if (kind === "sell" && wonSale(r.t) && pos(r.fx) && pos(r.price)) out.price = (r.price * r.fx) / x.fx;
      fixed.push({ id: deckId, t: r.t, date: r.date, kind, from: r.fx, to: x.fx });
      return out;
    });
  };
  const byAmt = (rows) => (t) => (rows || []).some((r) => r && r.t === t && byAmount(r));
  let changed = false;
  const decks = data.decks.map((d) => {
    if (!d || typeof d !== "object") return d;
    let next = d;
    for (const [k, kind] of TEMP_LISTS) {
      const l = fixList(d.id, d[k], kind, byAmt(d.imported));
      if (l !== d[k]) next = { ...next, [k]: l };
    }
    if (Array.isArray(d.history) && d.history.some((e) => e && TEMP_LISTS.some(([k]) => Array.isArray(e[k]) && e[k].some((r) => r && r.rateTemp === true)))) {
      next = { ...next, history: d.history.map((e) => {
        if (!e || typeof e !== "object") return e;
        let ne = e;
        for (const [k, kind] of TEMP_LISTS) {
          const l = fixList(d.id, e[k], kind, byAmt(e.imported ? [e.imported] : []));
          if (l !== e[k]) ne = { ...ne, [k]: l };
        }
        return ne;
      }) };
    }
    if (next !== d) changed = true;
    return next;
  });
  return { data: changed && fixed.length ? { ...data, decks } : data, fixed, waiting };
}
// Does any record of stock t (or of every stock, t null) in this portfolio, its history included, carry a temporary rate?
// (the record sheet, 내 수익: the approved line rec.rateTemp)
export function hasTempRate(deck, t = null) {
  const any = (list) => Array.isArray(list) && list.some((r) => r && r.rateTemp === true && (t == null || r.t === t));
  if (!deck) return false;
  return TEMP_LISTS.some(([k]) => any(deck[k])) || (deck.history || []).some((e) => e && TEMP_LISTS.some(([k]) => any(e[k])));
}
// The env rateFor reads, from the app's load state (data.json, macro.json) and today's date (KST); usDay: the US trade date of
// now (format.usTradeDay), given by the screens that save dollar records (records.jsx, plan.jsx), left out elsewhere.
export function rateEnv(load, today, usDay = null) {
  const ok = load && load.status === "ok";
  return { today, fx: ok ? load.data.fx : null, fxDate: ok ? load.data.fxDate || null : null, fxHist: ok && load.macro ? load.macro.fxHist || null : null,
    stale: !!(ok && load.fresh && load.fresh.stale), ...(usDay ? { usDay } : {}) };
}
// The date a record made now gets (the forms open with it; a blank date takes it): a dollar record's is the US trade date of now
// (env.usDay, when given; audit 2.1: the US trading date the form's hint asks for), any other record's Korea's, as before.
// The latest date a record can carry stays Korea's today for both (badDate): the US trade date is never later.
export const recordToday = (env, usd) => (usd && typeof env.usDay === "string" ? env.usDay : env.today);

// ---------------- the currency of a stock's records ----------------
// One source for the form's label and the record it saves (review: a 원 form must never save dollars): the stock's own
// records in this portfolio (its records, its imported row, then its history entries), else today's data row.
export function recordCcy(deck, t, s) {
  const own = (list) => (Array.isArray(list) ? list : list ? [list] : []).find((r) => r && r.t === t && (r.ccy === "KRW" || r.ccy === "USD"));
  for (const k of ["purchases", "imported", "sales", "divs"]) { const r = own(deck && deck[k]); if (r) return r.ccy; }
  for (const e of (deck && deck.history) || []) {
    if (!e || e.t !== t) continue;
    for (const k of ["purchases", "imported", "sales", "divs"]) { const r = own(e[k]); if (r) return r.ccy; }
  }
  if (s && (s.cls === "kr" || s.cls === "us")) return s.ccy === "USD" ? "USD" : "KRW";
  return null;
}

// ---------------- what a portfolio holds of one stock ----------------
// -> { held (units now, splits applied), byAmount (its imported row was put in by amount: only a full sale, by 판 금액),
//      first (the first dated record of the stock, or null), avg ({ avg, ccy } | null), ccy, inHoldings, inHistory }
export function stockState(deck, t) {
  const units = heldUnits(deck).get(t) || 0;
  const imp = (deck.imported || []).find((r) => r && r.t === t) || null;
  const dates = [];
  for (const k of ["purchases", "sales"]) for (const r of deck[k] || []) if (r && r.t === t && realDate(r.date)) dates.push(r.date);
  for (const r of deck.imported || []) if (r && r.t === t && realDate(r.date)) dates.push(r.date);
  dates.sort();
  const L = ledger(deck, t);
  const ccy = L.ccy || (imp && imp.ccy) || null;
  return { held: units, qty: units / UNIT, byAmount: !!imp && byAmount(imp), first: dates[0] || null,
    avg: L.avgOwn != null && L.avgOwn > 0 ? { avg: L.avgOwn, ccy } : null, ccy, ledger: L,
    inHoldings: (deck.holdings || []).some((h) => h && h.t === t), inHistory: (deck.history || []).some((e) => e && e.t === t) };
}

// The portfolios a 기록 for stock t can go to (the company page): a holding (held, sold out, or planned) or a stock taken out
// of it (history: 배당 받았어요 only). -> [deck]
export const decksFor = (data, t) => ((data && data.decks) || []).filter((d) => d && ((d.holdings || []).some((h) => h && h.t === t)
  || (d.history || []).some((e) => e && e.t === t)));

// ---------------- checks before saving ----------------
// Parse a typed number ("1,234.5" -> 1234.5); "" -> null; anything else NaN.
export function typed(v) {
  const s = String(v == null ? "" : v).replace(/,/g, "").trim();
  if (s === "") return null;
  return /^\d+(\.\d+)?$/.test(s) ? Number(s) : NaN;
}
const decimals = (x, d) => Math.abs(x * 10 ** d - Math.round(x * 10 ** d)) < 1e-6;
// Round-2 review: a date before 2000 (a typo'd year) and an absurd quantity are refused at the form, field marked, before
// the store would refuse them with the storage line.
export const DATE_FROM = "2000-01-01";
export const QTY_MAX = 1e9;
const badDate = (date, today) => !realDate(date) || date < DATE_FROM || date > today;

// Is today's close the default price of a record of t dated `date`? Not when a split (stored, or data.json's on the view copy)
// falls between that date and today: its share basis differs (round-3 review). Then the price is required.
// 12c: a 주식배당 (stored, or data.json's on the view copy) too: the 배당락 day's price is on another basis than the day before.
export const closeIsDefault = (deck, t, date, today) =>
  !splitSince([...((deck && deck.splits) || []), ...((deck && deck[VIEW_SPLITS]) || []), ...((deck && deck.sdivs) || []), ...((deck && deck[VIEW_SDIVS]) || [])],
    t, date || today, today);
// 12c (Jack, 2026-12-16, answer F2): is a 주식배당 of t (stored, or data.json's on the view copy) dated after `date` and on or before today? Then
// a record of that date left without a price is refused (closeIsDefault is false) and the sheet asks for the price with his line (rec.sdivPrice),
// in place of the 날짜·수량·가격 line. A split alone keeps that line (records.jsx, plan.jsx).
export const sdivSince = (deck, t, date, today) =>
  splitSince([...((deck && deck.sdivs) || []), ...((deck && deck[VIEW_SDIVS]) || [])], t, date || today, today);

// A sale of stock t (in the stock's currency; Korea whole shares unless imported by amount, or part of a share when a split left the
// holding with one on the sale date: fracSaleOk).
// input: { qty, price, date, amountWon (by amount only) } as typed; s: the stock's data row (its close is the default price,
// unless a split falls between the sale date and today: closeIsDefault).
// -> { ok: true, rec } | { ok: false, why: "input" | "tooMany" | "tooEarly" | "rate" | "noPrice", field?, rate? }
//   field: the field to mark ("qty" · "price" · "date" · "amount"); rate: rateFor's why ("today" · "notYet" · "past") for the line
export function checkSale(deck, t, input, s, env) {
  const st = stockState(deck, t);
  const usd = recordCcy(deck, t, s) === "USD";
  const ccy = usd ? "USD" : "KRW";
  const date = input.date || recordToday(env, usd);
  if (badDate(date, env.today)) return { ok: false, why: "input", field: "date" };
  if (st.first && date < st.first) return { ok: false, why: "tooEarly", field: "date" };
  let qty, price;
  const r = usd ? rateFor(date, env) : { ok: true, fx: null };
  if (st.byAmount) {
    // a holding put in by amount has no real share count: it is sold all at once, by 판 금액 (won)
    const amt = typed(input.amountWon);
    if (!(pos(amt) && Number.isInteger(amt))) return { ok: false, why: "input", field: "amount" };
    if (!(st.held > 0)) return { ok: false, why: "tooMany", field: "amount" };
    // the won amount becomes a dollar price at the sale date's rate: without one (also before 2016) it cannot be saved
    if (!r.ok || (usd && !pos(r.fx))) return { ok: false, why: "rate", field: "date", rate: r.ok ? "past" : r.why };
    // every share held, on the sale date's share basis (Track 2 audit 1.4: a sale dated before a split is read x r, so
    // today's count saved as is was scaled twice, a 1:10 reverse split selling a tenth); with no split in between, that is
    // the count held now. When no quantity on that basis sells exactly every share (a 4:1 after the sale date), today's
    // count, as before: the check below refuses it (tooMany).
    const u = sellAllUnits(deck, t, date);
    qty = (u != null ? u : st.held) / UNIT;
    price = usd ? amt / r.fx / qty : amt / qty;
  } else {
    const q = typed(input.qty);
    if (!(pos(q) && q <= QTY_MAX && (usd || fracSaleOk(deck, t, date) ? okUnits(q) : Number.isInteger(q)))) return { ok: false, why: "input", field: "qty" };
    const p = typed(input.price);
    if (Number.isNaN(p) || (p != null && !pos(p)) || (usd && p != null && !decimals(p, 4))) return { ok: false, why: "input", field: "price" };
    price = p == null ? (s && pos(s.price) && closeIsDefault(deck, t, date, env.today) ? s.price : null) : p;
    if (!pos(price)) return { ok: false, why: "noPrice", field: "price" };
    qty = q;
    if (!r.ok) return { ok: false, why: "rate", field: "date", rate: r.why };
  }
  const rec = { id: recordId(), t, qty, price, date, ccy, ...(usd ? ratePart(r) : {}) };
  // 무상증자 (#269 review B1): the new sale is checked the way the portfolio's records are read now (held.bonusKept pinned), so it never
  // fits only by switching a 무상증자 between whole new shares and × r (2.52 of 203400's 2.4 shown is refused)
  const next = { ...deck, sales: [...(deck.sales || []), rec], [BONUS_KEEP]: bonusKept(deck) };
  // review #186 round 1 (Fable): a Korean part-share sale dated before an existing one may not take the part that one sold (the store would
  // refuse the portfolio): refused here with the same check and the quantity line, as a part on a whole holding is
  if (!usd && !fracSalesOk({ ...next, splits: splitsToStore(next, t) || deck.splits }, t)) return { ok: false, why: "input", field: "qty" };
  if (belowZero({ ...next, splits: splitsToStore(next, t) || deck.splits })) return { ok: false, why: "tooMany", field: "qty" };
  // #269 round 2: the store's own check, on the portfolio exactly as withRecord would save it (never the storage line for a sale the form took)
  const no = storeRefusal(deck, "sales", rec, env.today, st.byAmount ? "amount" : "qty");
  if (no) return no;
  return { ok: true, rec };
}

// Part of a Korean share in 팔았어요 (Jack, 2026-11-27, answer 11: "팔았어요 accepts fractions (same unit as the spec, 1/10,000 share)"): when a
// split (stored, or data.json's on the view copy) left the holding of t with part of a share on the sale date (held.js fracHeld: a 주식병합
// or a 5:2 split; the company pays that part out in cash), the quantity may have up to 4 decimals (1/10,000 share, A.1), as a US sale;
// otherwise a Korean sale is whole shares, as before. The store checks the same with the split it saves with the record (store.js).
export const fracSaleOk = (deck, t, date) => fracHeld(deck, t, date || "");

// One more purchase (샀어요 on an existing portfolio): whole shares (required), price blank -> the latest close (unless a split
// falls between the purchase date and today: then the price is required, closeIsDefault).
export function checkPurchase(deck, t, input, s, env) {
  const usd = recordCcy(deck, t, s) === "USD";
  const date = input.date || recordToday(env, usd);
  if (badDate(date, env.today)) return { ok: false, why: "input", field: "date" };
  const q = typed(input.qty);
  if (!(pos(q) && q <= QTY_MAX && Number.isInteger(q))) return { ok: false, why: "input", field: "qty" };
  const p = typed(input.price);
  if (Number.isNaN(p) || (p != null && !pos(p))) return { ok: false, why: "input", field: "price" };
  const price = p == null ? (s && pos(s.price) && closeIsDefault(deck, t, date, env.today) ? s.price : null) : p;
  if (!pos(price)) return { ok: false, why: "noPrice", field: "price" };
  const r = usd ? rateFor(date, env) : { ok: true, fx: null };
  if (!r.ok) return { ok: false, why: "rate", field: "date", rate: r.why };
  const rec = { id: recordId(), t, date, qty: q, price, ccy: usd ? "USD" : "KRW", ...(usd ? ratePart(r) : {}) };
  // #269 round 2: the store's own check, as for a sale (a purchase can leave an earlier part-share sale with no part on its date)
  const no = storeRefusal(deck, "purchases", rec, env.today, "qty");
  if (no) return no;
  return { ok: true, rec };
}

// A dividend received (after tax, as the brokerage deposit shows it): Korea whole won, US dollars with up to 2 decimals.
// Its currency is the stock's own records' (recordCcy: the same source as the form's label), also for a stock taken out.
export function checkDiv(deck, t, input, s, env) {
  const usd = recordCcy(deck, t, s) === "USD";
  const date = input.date || recordToday(env, usd);
  const a = typed(input.amount);
  if (!(pos(a) && (usd ? decimals(a, 2) : Number.isInteger(a)))) return { ok: false, why: "input", field: "amount" };
  if (badDate(date, env.today)) return { ok: false, why: "input", field: "date" };
  const r = usd ? rateFor(date, env) : { ok: true, fx: null };
  if (!r.ok) return { ok: false, why: "rate", field: "date", rate: r.why };
  return { ok: true, rec: { id: recordId(), t, amount: a, ccy: usd ? "USD" : "KRW", date, ...(usd ? ratePart(r) : {}) } };
}

// ---------------- the store with one record more ----------------
// kind: "purchases" | "sales" | "divs". A dividend of a stock the portfolio no longer holds goes into its latest history
// entry (store.js: "a later dividend of that stock goes into its entry"). The portfolio keeps the splits the screens applied
// to that stock (lots.splitsToStore), so the stored records read back exactly as they were shown and checked.
// -> the new store, or null when the result would not pass store.js (nothing to save; the console says why).
export function withRecord(data, deckId, kind, rec, today) {
  const deck = data && Array.isArray(data.decks) ? data.decks.find((d) => d && d.id === deckId) : null;
  const next = deckWith(deck, kind, rec);
  if (!next) return null;
  const p = deckProblem(stripView(next), today);
  if (p) { console.warn("[v2] record not saved: " + problemText(next, p)); return null; }
  return { ...data, decks: data.decks.map((d) => (d && d.id === deckId ? next : d)) };
}
// The portfolio with one record more, as withRecord saves it (before the store's check). -> the deck, or null (nothing to add it to)
function deckWith(deck, kind, rec) {
  if (!deck || !rec || !["purchases", "sales", "divs"].includes(kind)) return null;
  const t = rec.t;
  const holds = (deck.holdings || []).some((h) => h && h.t === t);
  let next;
  if (holds) next = { ...deck, [kind]: [...(deck[kind] || []), rec] };
  else if (kind === "divs") {
    const i = (deck.history || []).map((e, j) => (e && e.t === t ? j : -1)).filter((j) => j >= 0).pop();
    if (i == null) return null;
    next = { ...deck, history: deck.history.map((e, j) => (j === i ? { ...e, divs: [...(e.divs || []), rec] } : e)) };
  } else return null;
  // only a split this stock's records now need (records on both sides of it: lots.splitsToStore), never with every record
  const sp = splitsToStore(next, t);
  if (sp) next.splits = sp;
  // 12c: likewise a 주식배당 a record of this stock now lies before (sdiv.js sdivsToStore), so the store counts its new shares
  const sd = sdivsToStore(next, t, splitDateOf, splitsOf);
  if (sd) next.sdivs = sd;
  return next;
}
// #269 round 2 (the 117670 case): the store's own check of a new sale or purchase, run by the form's check before 저장, so a record the
// form takes is never refused afterwards with the storage line (C.store.unavailable: the wrong reason). The store reads every 무상증자 x r
// (its stored split) while the screens may count it in whole new shares (sdiv.js bonusSplits), so after a 병합 then a 무상증자 the screen's
// count can have part of a share where the store's has none (2.5 against 3): a part-share sale dated after the 무상증자 is refused by the
// store. Never loosened here: the form refuses it itself, with the line already true for that case: the store's part-share refusal of this
// stock ("a Korean sale is whole shares", store.js saleProblem) becomes why "input" on the quantity (amount for a holding put in by
// amount), the line the form already gives a part on a whole holding (fracSalesOk above). Anything else, or a portfolio the store refuses
// already (never one the app loaded), is left as before (null: withRecord refuses it and the sheet keeps its store line); the store finds
// more sold than held only where the screen's own count says otherwise, so the 가진 수량 line would not be true there.
// -> { ok: false, why: "input", field } | null
const STORE_PART = "a Korean sale is whole shares";
function storeRefusal(deck, kind, rec, today, field) {
  const next = deckWith(deck, kind, rec);
  if (!next || deckProblem(stripView(deck), today)) return null;
  const p = deckProblem(stripView(next), today);
  return p && p.t === rec.t && /(^|\.)sales$/.test(p.part) && p.why === STORE_PART ? { ok: false, why: "input", field } : null;
}
const stripView = (d) => { if (!d || (!d[VIEW_SPLITS] && !d[VIEW_SDIVS])) return d; const { [VIEW_SPLITS]: _v, [VIEW_SDIVS]: _s, ...rest } = d; return rest; };

// ---------------- the records of one stock in one portfolio (the record sheet's list) ----------------
// -> [{ key, kind: "imp" | "buy" | "sell" | "div", rec, list, entry (history index or null), index, date, ccy, qty, amount }]
//   newest first; an undated imported row last. Imported rows (가진 종목) are listed but not deleted here (가진 종목 넣기
//   edits them).
export function recordsOf(deck, t) {
  const out = [];
  const add = (list, kind, entry, arr) => (arr || []).forEach((r, i) => {
    if (!r || r.t !== t) return;
    out.push({ key: `${entry == null ? "d" : "h" + entry}.${list}.${i}`, kind, rec: r, list, entry, index: i, date: realDate(r.date) ? r.date : null, ccy: r.ccy,
      qty: kind === "div" ? null : r.qty != null ? r.qty : null, amount: kind === "div" ? r.amount : kind === "imp" && r.amountWon != null ? r.amountWon : null });
  });
  add("imported", "imp", null, deck.imported);
  add("purchases", "buy", null, deck.purchases);
  add("sales", "sell", null, deck.sales);
  add("divs", "div", null, deck.divs);
  (deck.history || []).forEach((e, i) => {
    if (!e || e.t !== t) return;
    add("imported", "imp", i, e.imported ? [e.imported] : []);
    add("purchases", "buy", i, e.purchases);
    add("sales", "sell", i, e.sales);
    add("divs", "div", i, e.divs);
  });
  const ORDER = { imp: 0, buy: 1, sell: 2, div: 3 };
  return out.sort((a, b) => (a.date === b.date ? ORDER[b.kind] - ORDER[a.kind] : a.date == null ? 1 : b.date == null ? -1 : a.date < b.date ? 1 : -1));
}

// The store without one record (지우기 + confirm). Refused when it would leave a later sale bigger than the shares held
// (the approved "이 기록을 지우면 판 주식이 산 주식보다 많아져요 …" line): { ok: false, why: "below" }. Imported rows are not
// deleted here. -> { ok: true, data } | { ok: false, why }
export function withoutRecord(data, deckId, item, today) {
  const deck = data && Array.isArray(data.decks) ? data.decks.find((d) => d && d.id === deckId) : null;
  if (!deck || !item || !["purchases", "sales", "divs"].includes(item.list)) return { ok: false, why: "gone" };
  const drop = (arr) => {
    if (!Array.isArray(arr) || !arr[item.index] || arr[item.index] !== item.rec) return null;
    return arr.filter((_, i) => i !== item.index);
  };
  let next;
  if (item.entry == null) {
    const l = drop(deck[item.list]);
    if (!l) return { ok: false, why: "gone" };
    next = { ...deck, [item.list]: l };
    // 무상증자 (#269 review B1): checked the way the records were read before the deletion (held.bonusKept pinned)
    if (belowZero({ ...next, [BONUS_KEEP]: bonusKept(deck) })) return { ok: false, why: "below" };
  } else {
    const e = (deck.history || [])[item.entry];
    const l = e ? drop(e[item.list]) : null;
    if (!l) return { ok: false, why: "gone" };
    const ne = { ...e, [item.list]: l };
    const setOf = (x) => ({ imported: x.imported ? [x.imported] : [], purchases: x.purchases || [], sales: x.sales || [], splits: deck.splits,
      [VIEW_SPLITS]: deck[VIEW_SPLITS], sdivs: deck.sdivs, [VIEW_SDIVS]: deck[VIEW_SDIVS], ...(Array.isArray(x.counts) ? { counts: x.counts } : {}),
      createdAt: deck.createdAt });
    if (belowZero({ ...setOf(ne), [BONUS_KEEP]: bonusKept(setOf(e)) })) return { ok: false, why: "below" };
    next = { ...deck, history: deck.history.map((x, j) => (j === item.entry ? ne : x)) };
  }
  const p = deckProblem(stripView(next), today);
  if (p) { console.warn("[v2] record not deleted: " + problemText(next, p)); return { ok: false, why: "store" }; }
  return { ok: true, data: { ...data, decks: data.decks.map((d) => (d && d.id === deckId ? next : d)) } };
}

// The won amounts of a sale for the result card: 판 금액 and 산 가격보다 (moving average, lots.js), before it is saved.
// -> { proceedsOwn, proceedsWon (null: no rate), gain (null: noCost / noRate), why, usdOnly, removedWon, pct }
export function salePreview(deck, rec) {
  const L = ledger({ ...deck, sales: [...(deck.sales || []), rec] }, rec.t);
  const s = L.sales.find((x) => x.rec === rec);
  if (!s) return null;
  const base = s.removedWon != null ? s.removedWon + (s.removedUsdOwn > 0 && pos(s.rate) ? s.removedUsdOwn * s.rate : 0) : null;
  return { proceedsOwn: s.proceedsOwn, proceedsWon: s.proceedsWon, gain: s.gain, why: s.why, usdOnly: s.usdOnly,
    pct: s.gain != null && base > 0 ? (s.gain / base) * 100 : null };
}

// Does stock t have no shares left in this portfolio after the records (a full sale: 포트폴리오에서도 뺄까요?)
export const soldOutNow = (deck, t) => (deck.holdings || []).some((h) => h && h.t === t) && !((heldUnits(deck).get(t) || 0) > 0)
  && (deck.sales || []).some((s) => s && s.t === t);

export { purchaseRate };
