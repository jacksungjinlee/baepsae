// ================= Held quantity: one rule for every screen (v19.3d; docs/tasks/v19.6-records-alerts-dark.md A.1) =================
// Pure functions, no React and no Korean text. Unit tests: tests/test_v2_store_v2.py (run through Node).
//
// Held quantity of a stock on a date = imported quantity (가진 종목 넣기, v19.3 Part F) + purchases (샀어요) dated on or
// before it − sales (팔았어요, v19.6a) dated on or before it. An imported holding without a date counts as held before
// every dated record; a dated one (금액으로 넣기: the close it was valued at) counts from its date. On the same date
// purchases come before sales. Quantities are compared in whole units of 1/10,000 share (Korea is whole shares anyway),
// never as floating sums, so a valid full sale of 0.1 + 0.2 shares is never refused. After a split whose ratio does not give
// whole units, every screen, the ledger (lots.js) and the store's check count them one way (count() below, Track 2 audit 1.1).
// The daily check (rules.js heldQty), the portfolio values (pf.js, track.js) and the store's own check that no sale takes
// a holding below 0 (store.js) all read this module; the account server (v19.4) is meant to reuse it.

import { sdivList, sdivAdds, isSdivSplit, SAME_DAYS as SDIV_SAME_DAYS, VIEW_SPLITS, VIEW_SDIVS, bonusSplits, wholeList, setBonusKeep, BONUS_ALL,
  BONUS_KEEP } from "./sdiv.js";

export const UNIT = 10000;                                     // 1 unit = 1/10,000 share
const isNum = (x) => typeof x === "number" && Number.isFinite(x);

// Units are whole numbers up to Number.MAX_SAFE_INTEGER (about 900 billion shares): a crafted file with a bigger or
// non-finite quantity or amount counts nothing (null), so no sum ever becomes Infinity or loses whole units.
const okU = (u) => Number.isSafeInteger(u);
// A quantity in units (rounded to the nearest unit), or null.
export const toUnits = (q) => { const u = isNum(q) ? Math.round(q * UNIT) : null; return u != null && okU(u) ? u : null; };
// A positive quantity with at most 4 decimals (a whole number of units).
export const okUnits = (q) => isNum(q) && q > 0 && okU(Math.round(q * UNIT)) && Math.abs(q * UNIT - Math.round(q * UNIT)) < 1e-6 && Math.round(q * UNIT) >= 1;

// The units one imported row stands for: its quantity, or (금액으로 넣기) the amount in won divided by that day's close
// (US at that day's rate), rounded to the nearest unit. A row added by name only (no stock code, not in the data) has no
// share count: null.
export function importedUnits(r) {
  if (!r || typeof r !== "object") return null;
  if (r.qty != null) return okUnits(r.qty) ? toUnits(r.qty) : null;
  if (r.amountWon != null && typeof r.t === "string") {
    const px = isNum(r.close) && r.close > 0 ? r.close * (r.ccy === "USD" ? (isNum(r.fx) && r.fx > 0 ? r.fx : NaN) : 1) : NaN;
    const u = isNum(r.amountWon) && r.amountWon > 0 && px > 0 ? Math.round((r.amountWon / px) * UNIT) : null;
    return u != null && okU(u) && u >= 1 ? u : null;
  }
  return null;
}
// An imported row valued by amount (금액으로 넣기): its share count is derived, so it can only be sold all at once (v19.6 A.2).
export const byAmount = (r) => !!r && r.qty == null && r.amountWon != null;

// ---------------- stock splits (v19.6a, docs/tasks/v19.6-records-alerts-dark.md A.6) ----------------
// A split { t, date, r }: from `date` on, one old share of t is r new shares (4 for a 4:1 split, 0.1 for a 10:1 주식병합).
// Records stay as typed; a record dated before the split is read at the new basis (quantity x r, price / r; its money is
// the same). Two sources:
//   recs.splits          the splits a portfolio stored with its records (store.js validates the store with these only, so a
//                        sale of the new share count is never refused: the app stores the split with the record that needs it);
//   recs[VIEW_SPLITS]    data.json's splits for that portfolio's stocks, put on an in-memory copy of the portfolio for the
//                        screens (lots.js withDataSplits). A Symbol key: JSON.stringify and the store's checks never see it,
//                        so it is never written.
// The same split in both counts once: the same stock and ratio within SAME_SPLIT_DAYS days is one split (round-2 review:
// a stored split and data.json's dated a few days apart, e.g. the decision day and the effective day, must never apply
// twice: 101 shares instead of 11). SAME_SPLIT_DAYS is the pipeline's same-event window (fetch_data.py
// SPLIT_SAME_EVENT_DAYS, #117: 10 days), round-2 review A1. The first one met wins (the stored one). An imported row without a date counts as typed on the day the portfolio was made
// (recs.createdAt): a split after that day applies to it, one before it does not (the user typed the new share count).
// (the symbol is sdiv.js's since the 무상증자 change, Jack's answer 1 of 2026-12-16 evening: re-exported here, the same object)
export { VIEW_SPLITS };
const SPLIT_DATE = /^\d{4}-\d{2}-\d{2}$/;
export const SAME_SPLIT_DAYS = 10;
const dayNo = (d) => Date.parse(d + "T00:00:00Z") / 86400000;
// Are a and b the same split (the same stock and ratio, dated at most SAME_SPLIT_DAYS days apart)?
export const sameSplit = (a, b) => !!a && !!b && a.t === b.t && Math.abs(a.r - b.r) < 1e-9 && Math.abs(dayNo(a.date) - dayNo(b.date)) <= SAME_SPLIT_DAYS;
export const okSplit = (s) => !!s && typeof s === "object" && typeof s.t === "string" && s.t.length > 0 && typeof s.date === "string" && SPLIT_DATE.test(s.date)
  && isNum(s.r) && s.r > 0 && s.r !== 1 && s.r <= 1000 && s.r >= 0.001;
// The stored and data.json splits of the record set, one per (stock, date) and event: [{ t, date, r }] in the order met.
// 12c (Jack, 2026-12-15, answer 20): a split that is the same event as one of the record set's 주식배당 (sdiv.js isSdivSplit: the stock,
// ratio 1 + x and date of a stored or data.json 주식배당) is never applied as a split: the 주식배당 adds whole shares instead (events below).
// A stored split within SAME_DAYS days of it (an older tab stored the row as a split); a data.json row (VIEW_SPLITS) only on its very day
// (#256 review N2: data.json's 주식배당 rows never reach VIEW_SPLITS, lots.js dataSdivs, so a real split a few days off still applies).
// 무상증자 (Jack, 2026-12-16 evening, answer 1: "Every 무상증자 counts whole new shares, event by event, each portfolio on its own"): a
// split that sdiv.js bonusSplits names (the same event as a data.json row marked bonus by lots.js dataSdivs, stored or not) is kept for the
// one-per-event rule but not applied × r: it adds whole new shares instead (sdiv.js sdivAdds, events below). Stored splits are never marked,
// so the store's own check (stored splits only) still reads it × r. baseSplits keeps it (the one-per-event rule, a typed count's event and
// splitAfter see every split); toMap leaves it out of the splits applied × r (bon).
function baseSplits(recs) {
  const kept = [];
  const sd = sdivList(recs);
  const stored = recs && Array.isArray(recs.splits) ? recs.splits : [];
  for (const s of [...stored, ...(recs && Array.isArray(recs[VIEW_SPLITS]) ? recs[VIEW_SPLITS] : [])]) {
    if (!okSplit(s) || kept.some((k) => (k.t === s.t && k.date === s.date) || sameSplit(k, s)) || isSdivSplit(sd, s, stored.includes(s) ? SDIV_SAME_DAYS : 0)) continue;
    kept.push(s);
  }
  return kept;
}
// bon: the 무상증자 counted in whole new shares (sdiv.js bonusSplits: the split objects themselves), not applied × r.
const toMap = (list, bon = []) => {
  const m = new Map();
  for (const s of list) {
    if (bon.includes(s)) continue;
    if (!m.has(s.t)) m.set(s.t, []);
    m.get(s.t).push(s.typed ? { date: s.date, r: s.r, typed: true, n: s.n, at: s.at } : { date: s.date, r: s.r });
  }
  for (const l of m.values()) l.sort((a, b) => (a.date < b.date ? -1 : 1));
  return m;
};
// Every split of the record set, one per (stock, date), oldest first. Map t -> [{ date, r }], and (a share count the user typed,
// below) [{ date, r, typed: true, n, at }].
// A typed count in use (countsState) stands for its event: a stored or data.json split of that stock it stands for (inCountEvent)
// is not applied, so the event never counts twice. r may be 1 (the records already matched the broker app): factor 1. A 무상증자 it
// stands for adds no whole new shares either (typedCovers, events below).
export function splitsOf(recs) {
  const st = decide(recs);
  return toMap(st.used.length ? withTyped(st.base, st.used) : st.base, st.bon);
}

// ---------------- share counts the user typed (Jack's share-count follow-up, 2026-12-13: jack_1213 section 5) ----------------
// A holding bought before a Korean share-count change DART has not confirmed is left out of the totals (spheld.js). 포트폴리오 asks
// for the share count the user's broker app shows now (sharecount.jsx), and the answer is kept with the portfolio's records (store.js
// `counts`, one entry per stock and event):
//   { t, date, n, r, at, ts? }
//     t     the stock code
//     date  the event's day (the first day on the new count, as spheld.js lists it)
//     n     the whole shares the user typed (what the broker app showed on `at`)
//     r     new shares per old share the records are read with from `date` on, worked out once from n when it was typed
//           (typedRatio below): splitsOf reads the entry like a split, so a record dated before `date` is read x r and its money is
//           unchanged (원금 stays the same; 평균 단가 = 원금 / the new count)
//     at    the day it was typed (KST), on or after `date`
//     ts    when it was saved (ms), so two tabs' copies merge by the later one
// The entry is used only until DART confirms the event (splitsOf: data.json's split row then wins when it gives the same whole share
// count on `at` as the typed ratio does, both on today's records; otherwise the typed count stays in use and the screens say the two
// differ). An entry stands for every split of its stock from SAME_SPLIT_DAYS days before `date` to `at` or SAME_SPLIT_DAYS days after
// `date`, whichever is later (inCountEvent): the broker app's count on `at` already holds any split dated in between, so a split row that
// appears there later is never read on top of the typed ratio (typedRatio refuses a count while a split of the stock is dated more than
// SAME_SPLIT_DAYS days after `date`: then it would be a second event). Only a row within SAME_SPLIT_DAYS days of `date` (the pipeline's
// same-event window) confirms the event (round-2 review: a row dated further on, published after the count was typed, may be another
// event's; it is set aside, never read as DART's count for this one, and the typed count stays in use).
// A history entry (store.js history: the records 빼기 moved there) carries its stock's entries with it, read the same way.
// store.js checks the stored entries with its own copy of okCount (tests/test_v2_split_round.py bundles store.js with an older held.js
// that has none of this; tests/test_share_count_ask.py checks the two agree).
export const COUNT_MAX = 9e11;                 // whole shares (the units counted here stay safe integers: 9e11 x 10,000 < 2^53)
export const COUNT_R_MIN = 0.001;              // the range okSplit allows a split's ratio
export const COUNT_R_MAX = 1000;
export const COUNT_KEYS = ["t", "date", "n", "r", "at", "ts"];
export const realDay = (x) => typeof x === "string" && SPLIT_DATE.test(x) && !Number.isNaN(Date.parse(x + "T00:00:00Z"))
  && new Date(x + "T00:00:00Z").toISOString().slice(0, 10) === x;
const countDayNo = (d) => Date.parse(d + "T00:00:00Z") / 86400000;
// A readable entry (the shape above; ts optional). The store adds its own checks (no other key, not after today, a time).
export const okCount = (c) => !!c && typeof c === "object" && !Array.isArray(c) && typeof c.t === "string" && c.t.length > 0
  && realDay(c.date) && realDay(c.at) && c.at >= c.date && Number.isInteger(c.n) && c.n >= 1 && c.n <= COUNT_MAX
  && typeof c.r === "number" && Number.isFinite(c.r) && c.r >= COUNT_R_MIN && c.r <= COUNT_R_MAX;
const nearDay = (a, b) => Math.abs(countDayNo(a) - countDayNo(b)) <= SAME_SPLIT_DAYS;
// Does typed entry c stand for a split of its stock dated `day` (see above: from SAME_SPLIT_DAYS days before its date to the later of
// its `at` and SAME_SPLIT_DAYS days after its date)?
export const inCountEvent = (c, day) => {
  if (!c || !realDay(day)) return false;
  const x = countDayNo(day), d = countDayNo(c.date);
  return x >= d - SAME_SPLIT_DAYS && x <= Math.max(d + SAME_SPLIT_DAYS, countDayNo(c.at));
};
// Is a split of t (a stored or data.json one, not typed) dated more than SAME_SPLIT_DAYS days after `date`, and not after `at` (null: any
// day)? Then a count typed for `date` would also hold that second event: typedRatio refuses one, and 포트폴리오 does not ask (sharecount.js).
export const splitAfter = (recs, t, date, at = null) => realDay(date) && baseSplits(recs).some((s) => s.t === t && realDay(s.date)
  && countDayNo(s.date) > countDayNo(date) + SAME_SPLIT_DAYS && (at == null || s.date <= at));
// The valid entries of recs.counts, the first per stock and event (two of one stock within SAME_SPLIT_DAYS days are one event),
// oldest first. A portfolio's own records carry them, and a history entry its stock's (store.js withoutHolding: lots.js recordSets).
export function countsOf(recs) {
  const out = [];
  for (const c of recs && Array.isArray(recs.counts) ? recs.counts : []) {
    if (!okCount(c) || out.some((k) => k.t === c.t && nearDay(k.date, c.date))) continue;
    out.push(c);
  }
  return out.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
}
// The base splits with these typed entries standing for their events (inCountEvent).
const withTyped = (base, used) => [...base.filter((s) => !used.some((c) => c.t === s.t && inCountEvent(c, s.date))),
  ...used.map((c) => ({ t: c.t, date: c.date, r: c.r, typed: true, n: c.n, at: c.at }))];
// Whole shares of t held on `day` (records dated on or before it; an undated imported row too), read with the splits sp and
// brought back to that day's share basis, rounded down (a merge's part of a share is paid in cash: a broker app never shows it).
function countOn(recs, t, day, sp) {
  let x = 0;
  for (const e of events(recs, t, sp)) if (!e.date || e.date <= day) x += e.x;
  const sh = x / splitFactor(sp, t, day) / UNIT;
  return Number.isFinite(sh) ? Math.floor(sh + 1e-6) : null;
}
// Which typed entries are in use, oldest first. An entry is set aside only when DART has confirmed its event (a stored or data.json
// split of the stock within SAME_SPLIT_DAYS days of its date; see above) and that split gives the same whole share count on the day it
// was typed as the typed ratio does, both read on the same records as they are now (rounded down; round-1 review S4: a record added
// later and dated before that day counts in both, never a mismatch by itself) -> data.json's split applies and the entry can go
// (lots.js withoutAgreedCounts).
// Disagreeing, the typed count stays in use until the user types one that agrees (jack_1213 5).
// -> { base, bon (sdiv.js bonusSplits: the 무상증자 counted in whole new shares, toMap), used: [entry], state: [{ c, use, dart (a split
//   confirms the event; a 무상증자 row too), dartN (its whole share count on c.at, or null),
//   typedN (the typed ratio's on the same records), dartShown (DART's count for the mismatch line, on the typed count's footing:
//   c.n + dartN - typedN, never below 0; dartN itself while no record dated on or before c.at has changed since) }] }
function decide(recs) {
  const base = baseSplits(recs);
  const bon = bonusSplits(recs);
  const cs = countsOf(recs);
  const used = [], state = [];
  for (const c of cs) {
    const dart = base.some((s) => s.t === c.t && nearDay(s.date, c.date));
    const dartN = dart ? countOn(recs, c.t, c.at, toMap(withTyped(base, used), bon)) : null;
    const typedN = dart ? countOn(recs, c.t, c.at, toMap(withTyped(base, [...used, c]), bon)) : null;
    const use = !(dart && dartN != null && dartN === typedN);
    if (use) used.push(c);
    const dartShown = dart && dartN != null && typedN != null ? Math.max(0, c.n + dartN - typedN) : null;
    state.push({ c, use, dart, dartN, typedN, dartShown });
  }
  return { base, used, state, bon };
}
// The typed entries of the record set and what is done with each (decide above), for the screens (sharecount.js).
export const countsState = (recs) => decide(recs).state;

// The ratio a typed count n of stock t gives the event on `date` (typed on `at`): the broker app shows the whole holding, so
// n x UNIT = A x r + B, where A is the units of the records dated before `date` (held.js splitDateOf) and B those dated on or
// after it, up to `at`, both on `at`'s share basis, read with every other split and typed count (this event's own taken off).
// -> { r, entry: { t, date, n, r, at }, agree (DART's split gives n: no entry is needed) } or { why }:
//   "n" not a whole number from 1 to COUNT_MAX · "date" · "none" nothing held over the day · "after" a record dated after `at` ·
//   "below" n is not more than the shares recorded from `date` on · "range" r outside COUNT_R_MIN..COUNT_R_MAX (or the count does
//   not come back as n) · "sold" a sale recorded after `date` then takes the holding below 0 · "split" a split of t is dated more than
//   SAME_SPLIT_DAYS days after `date` and not after `at` (splitAfter: the count would hold that second event too)
export function typedRatio(recs, t, date, n, at) {
  if (!Number.isInteger(n) || n < 1 || n > COUNT_MAX) return { why: "n" };
  if (typeof t !== "string" || !realDay(date) || !realDay(at) || at < date) return { why: "date" };
  if (splitAfter(recs, t, date, at)) return { why: "split" };
  const others = (recs && Array.isArray(recs.counts) ? recs.counts : []).filter((c) => !(c && c.t === t && typeof c.date === "string" && realDay(c.date) && nearDay(c.date, date)));
  const rest = { ...recs, counts: others };
  const st = decide(rest);
  // this event's own splits taken off; a 무상증자 of it adds no whole new shares either (sdiv.js sdivAdds: a typed entry stands for it, here
  // one with r 1, which changes no factor)
  const sp = toMap(withTyped(st.base, [...st.used, { t, date, r: 1, n, at }]), st.bon);
  let A = 0, B = 0, after = false;
  for (const e of events(rest, t, sp)) {
    if (e.date && e.date > at) { after = true; continue; }
    if (splitDateOf(e.r, rest) < date) A += e.x; else B += e.x;
  }
  if (after) return { why: "after" };
  const f = splitFactor(sp, t, at);
  A /= f; B /= f;
  if (!(A >= 0.5)) return { why: "none" };
  // The count the records give on `at` with this event read at ratio r (countOn, as the check below reads it), and the units of the
  // records dated on or after `date` there (b: what does not move with r, the whole new shares of a 무상증자 or 주식배당 included).
  const read = (r) => {
    const e = { t, date, n, r, at };
    const trial = { ...rest, counts: [...others, e] };
    const spR = toMap(withTyped(st.base.filter((s) => !(s.t === t && nearDay(s.date, date))), [...st.used, e]), st.bon);
    let b = 0;
    for (const x of events(trial, t, spR)) if (!(x.date && x.date > at) && !(splitDateOf(x.r, trial) < date)) b += x.x;
    return { count: countOn(trial, t, at, spR), b: b / splitFactor(spR, t, at) };
  };
  // n is not more than the shares recorded from `date` on, at the smallest ratio: the records before it would count for nothing
  const low = read(COUNT_R_MIN);
  if (!(n * UNIT - low.b >= 0.5)) return { why: "below" };
  // The count never falls as r grows (the records before `date` are read x r, and whole new shares are a floor of the shares held then),
  // so the smallest r whose count reaches n is found by halving [COUNT_R_MIN, COUNT_R_MAX] (#244 round C B2: a fixed point could swing
  // around a step and refuse a true count). Accepted only when that count is n; then snapped to the exact r of its step,
  // (n x UNIT - b) / A, which is the plain formula whenever nothing moves with r.
  if (low.count == null) return { why: "range" };
  let lo = COUNT_R_MIN, hi = COUNT_R_MIN;
  if (low.count < n) {
    const top = read(COUNT_R_MAX);
    if (top.count == null || top.count < n) return { why: "range" };
    hi = COUNT_R_MAX;
    for (let i = 0; i < 200; i++) {
      const mid = lo + (hi - lo) / 2;
      if (!(mid > lo && mid < hi)) break;
      const c = read(mid).count;
      if (c != null && c >= n) hi = mid; else lo = mid;
    }
  }
  const atHi = read(hi);
  let r = (n * UNIT - atHi.b) / A;
  if (!(Number.isFinite(r) && r >= COUNT_R_MIN && r <= COUNT_R_MAX && read(r).count === n)) r = atHi.count === n ? hi : NaN;
  if (!(Number.isFinite(r) && r >= COUNT_R_MIN && r <= COUNT_R_MAX)) return { why: "range" };
  const entry = { t, date, n, r, at };
  const trial = { ...rest, counts: [...others, entry] };
  const withIt = toMap(withTyped(st.base.filter((s) => !(s.t === t && nearDay(s.date, date))), [...st.used, entry]), st.bon);
  if (countOn(trial, t, at, withIt) !== n) return { why: "range" };
  if (belowZero(trial)) return { why: "sold" };
  const mine = decide(trial).state.find((x) => x.c === entry);
  return { r, entry, agree: !!mine && !mine.use };
}
// The factor a record of stock t dated `date` is read with: the product of r over its splits dated after it (1: none).
// Dates on both sides are US trading dates (#117 RUNBOOK): a split's date is the first US trading day on the new count, and a
// record's is the trading date the user typed, so a record dated on the split day is already at the new count (factor 1).
export function splitFactor(splits, t, date) {
  const l = splits && splits.get(t);
  if (!l || !date) return 1;
  let f = 1;
  for (const s of l) if (date < s.date) f *= s.r;
  return f;
}
// The date a record counts from for splits: its own, or (an undated imported row) the day the portfolio was made.
export const splitDateOf = (r, recs) => (r && typeof r.date === "string" && r.date ? r.date
  : recs && typeof recs.createdAt === "string" ? recs.createdAt : "");
// A record's units at today's basis, exactly (u x f, not rounded), or null when they are not a safe whole number once rounded.
const scaled = (u, f) => (u == null ? null : f === 1 ? u : (okU(Math.round(u * f)) ? u * f : null));

// ---------------- counting a split's odd units (Track 2 audit 1.1) ----------------
// A record dated before a split is read x f. When that gives whole units (no split, a 4:1, a 1:10 of whole shares), the
// record counts exactly that. When it does not (DD's 1:3, UL's 8:9, HON's 1:2 on a 0.0001-share sale, a 금액으로 넣기 row:
// one old DD share is 3,333.33… units), the units have to be rounded, and two counts are possible:
//   each     every record rounded on its own (the only count before 2026-11-24, what main showed): 1 + 1 old DD shares are
//            3,333 + 3,333, so a sale of the 2 old shares (6,667) went below 0 and was refused;
//   running  the running total of the exact units, rounded after each record (a record counts for the change it makes):
//            3,333 + 3,334, and that sale leaves exactly 0.
// The two are the same whenever every record gives whole units, so records without such a split count exactly as before.
// One count is used for all of a stock's records (every screen, the ledger and the store's check, so the share count,
// 평균 단가 and gains always agree), position by position (review round 1): a position closes at a sale that takes either
// count to exactly 0 while that count never went below 0 in it (the count that closed it is used for it; each-record when
// both do). Everything held was sold, so the next record starts a new position from 0 (no 0.0001주 carried into a later
// purchase). The open position uses each-record while it stays at or above 0 (what main showed), else the running count.
// When that reading goes below 0, the running count over the whole history (no restart) is used if it stays at or above 0
// (#184 round 2: 4 old DD shares sold as 3.9998 and 0.0002, exactly 0, where each-record closes early and leaves 2/3 of a
// unit for the second sale), else main's own count (each-record over the whole history), so records saved and checked by
// main read back exactly as main read them. The store refuses only records that go below 0 by all three.
// Korean stocks (every record in won, review #186 round 2): the open position uses the running count while it stays at or above 0, so
// the share count shown is the exact holding rounded once (three lots of 1 share through a 1:3 주식병합 are 1주, not 0.9999주) and is a
// quantity 팔았어요 and the store accept (a Korean sale is whole shares unless a split left a part: fracHeld counts the exact units too).
// main had no Korean split, so every Korean record there gives whole units and both counts are the same.
function count(list) {
  const kr = list.length > 0 && list.every((e) => e.r && e.r.ccy === "KRW");
  const main = list.map((e) => Math.round(e.x) || 0);        // || 0: never -0
  let m = 0, mainOk = true;
  for (const k of main) { m += k; if (m < 0) mainOk = false; }
  const out = new Array(list.length);
  let start = 0, x = 0, run = 0, each = 0, runOk = true, eachOk = true;
  const ru = [], eu = [];
  const take = (end, useEach) => { for (let i = start; i < end; i++) out[i] = useEach ? eu[i - start] : ru[i - start]; };
  for (let i = 0; i < list.length; i++) {
    x += list[i].x;
    const n = Math.round(x) || 0;
    ru.push(n - run);
    run = n;
    if (run < 0) runOk = false;
    eu.push(main[i]);
    each += main[i];
    if (each < 0) eachOk = false;
    if (list[i].kind === 2 && ((eachOk && each === 0) || (runOk && run === 0))) {
      take(i + 1, eachOk && each === 0);                       // a position closed: everything held was sold
      start = i + 1;
      x = 0; run = 0; each = 0; runOk = true; eachOk = true; ru.length = 0; eu.length = 0;
    }
  }
  let ok = true;
  if (start < list.length) { take(list.length, kr ? eachOk && !runOk : eachOk); if (!eachOk && !runOk) ok = false; }
  let use = out;
  if (!ok) {
    // the running count over the whole history, then main's
    const whole = [];
    let wx = 0, wr = 0, wholeOk = true;
    for (const e of list) { wx += e.x; const n = Math.round(wx) || 0; whole.push(n - wr); wr = n; if (wr < 0) wholeOk = false; }
    use = wholeOk ? whole : mainOk ? main : out;
  }
  list.forEach((e, i) => { e.u = use[i]; });
}

// The events of one record set ({ imported, purchases, sales }: a portfolio or one history entry), oldest first:
// undated imported rows first, then by date; on one date imported, then purchases, then sales.
// v19.6a: units at today's share basis (splits above), counted as count() says. -> [{ t, date, kind (0 imported · 1
// purchase · 2 sale · 3 주식배당), x (exact units), u (the whole units it counts for; a sale below 0), r (the record) }]
// 12c (Jack, 2026-12-15, answer 20, sdiv.js): each 주식배당 of the record set (recs.sdivs, recs[VIEW_SDIVS]) that gives it at least one whole
// share is one more event, kind 3, on its 배당락 day and first on that day (it counts only what was held before the day): the whole new
// shares (sdiv.js sdivAdds), at today's share basis. Its r is not a record of the user's: { t, date, ccy, sdiv: x, qty: the new shares on
// the day's basis } (lots.js ledger: a lot with no money).
// 무상증자 (Jack, 2026-12-16 evening, answer 1): the same, kind 3 with r.bonus true, for each 무상증자 the record set counts in whole new shares
// (sdiv.js bonusSplits); its r is { t, date, ccy, sdiv: x (r − 1), qty, bonus: true }.
const SDIV_H = { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf };
const rank = (k) => (k === 3 ? -1 : k);
function events(recs, t, sp = splitsOf(recs)) {
  const out = [];
  const add = (list, kind, units) => {
    for (const r of Array.isArray(list) ? list : []) {
      if (!r || typeof r.t !== "string" || (t != null && r.t !== t)) continue;
      const u0 = units(r);
      if (u0 == null) continue;
      const x = scaled(u0, splitFactor(sp, r.t, splitDateOf(r, recs)));
      if (x == null) continue;
      out.push({ t: r.t, date: typeof r.date === "string" ? r.date : "", kind, x, u: 0, r });
    }
  };
  add(recs && recs.imported, 0, importedUnits);
  add(recs && recs.purchases, 1, (p) => (Number.isInteger(p.qty) && p.qty > 0 && okU(p.qty * UNIT) ? p.qty * UNIT : null));
  add(recs && recs.sales, 2, (s) => (okUnits(s.qty) ? -toUnits(s.qty) : null));
  const sd = wholeList(recs);
  const spH = sd.length ? { ...SDIV_H, splitsOf: () => sp } : SDIV_H;
  for (const st of [...new Set(sd.map((e) => e.t))]) {
    if (t != null && st !== t) continue;
    const first = out.find((e) => e.t === st);
    const ccy = first && first.r && typeof first.r.ccy === "string" ? first.r.ccy : "KRW";
    // the 주식배당 and 무상증자 read with the same splits as the records (sp: decide() and typedRatio read events with their own, and
    // splitsOf here would read the typed counts again, without end). A 무상증자 inside a typed count's event adds nothing (sdiv.js sdivAdds:
    // the typed count holds its new shares)
    for (const a of sdivAdds(recs, st, spH)) {
      if (!(a.n > 0) || !okU(Math.round(a.u))) continue;
      out.push({ t: st, date: a.date, kind: 3, x: a.u, u: 0, r: { t: st, date: a.date, ccy, sdiv: a.x, qty: a.n, ...(a.bonus ? { bonus: true } : {}) } });
    }
  }
  out.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : rank(a.kind) - rank(b.kind)));
  const byT = new Map();
  for (const e of out) { if (!byT.has(e.t)) byT.set(e.t, []); byT.get(e.t).push(e); }
  for (const l of byT.values()) count(l);
  return out;
}

// The events of stock t in a record set, as every count reads them (lots.js ledger: one count for the share count and the
// lots): [{ kind, date, u, x, r }] oldest first, u in whole units and x exact (a sale's below 0).
export const unitEvents = (recs, t) => events(recs, t).map(({ kind, date, u, x, r }) => ({ kind, date, u, x, r }));

// Units held per stock on `date` (inclusive; null = after every record). Map t -> units (0 included: a stock sold down to
// nothing is still listed, so a caller can tell "sold out" from "never held").
export function heldUnits(recs, date = null) {
  const m = new Map();
  for (const e of events(recs, null)) {
    if (date != null && e.date && e.date > date) continue;
    m.set(e.t, (m.get(e.t) || 0) + e.u);
  }
  return m;
}

// A sale of every share of t held now, dated `date`: its quantity in units on that date's share basis (a record dated before
// a split is read x r, so a sale before HON's 1:2 sells 2 old shares for today's 1), one that leaves exactly 0 by the
// count above (searched as below). null: nothing held, no date, or no such quantity (an odd ratio the other way:
// a 4:1 split cannot take 1 new share from a sale dated before it). edit.js 팔고 빼기 and records.js (a holding put in by
// amount, sold all at once) both use it.
export function sellAllUnits(recs, t, date) {
  if (!recs || typeof recs !== "object") return null;
  // 무상증자 (#269 review B1): every trial below is read the way these records are (bonusKept), so a trial sale can never switch a
  // 무상증자 between whole new shares and × r to leave 0
  recs = { ...recs, [BONUS_KEEP]: bonusKept(recs) };
  const evs = events(recs, t);
  // the count in use and the exact units of the open position (since the last sale that left exactly 0)
  let u = 0, open = 0;
  for (const e of evs) { u += e.u; open += e.x; if (e.kind === 2 && u === 0) open = 0; }
  if (!(u > 0) || typeof date !== "string" || !date) return null;
  const f = splitFactor(splitsOf(recs), t, date);
  const sales = Array.isArray(recs.sales) ? recs.sales : [];
  const tried = new Set();
  // the nearest to the count in use (what the screens show; main searched from it), and, for a date before a split, first
  // to the open position's exact units on that date's basis (3 old DD shares, not the 0.9999 new ones shown x 3); either
  // way the other one next (#184 review round 1, N1: the count in use can be more than 2 units from the exact one)
  // A quantity that leaves 0 but takes the holding below 0 on the way (a record after `date`) is the answer only when none
  // leaves 0 without that (#184 round 2, N1); the store's check refuses it then, as main's did.
  const near = [Math.round(u / f), Math.round(open / f)];
  // 12c (sdiv.js): what the records held on `date` itself, on its basis: a sale dated before a 주식배당 that sells all of it leaves the
  // 주식배당 nothing to add, so today's count (with its new shares) is not the quantity then
  const at = Math.round((heldUnits(recs, date).get(t) || 0) / f);
  let first = null;
  for (const q0 of [...(f === 1 ? near : near.reverse()), at]) {
    for (const d of [0, -1, 1, -2, 2]) {
      const q = q0 + d;
      if (!(q > 0) || tried.has(q)) continue;
      tried.add(q);
      const trial = { ...recs, sales: [...sales, { t, qty: q / UNIT, date }] };
      if ((heldUnits(trial).get(t) || 0) !== 0) continue;
      if (!belowZero(trial)) return q;
      if (first == null) first = q;
    }
  }
  return first;
}

// A holding of t left with part of a share by a split on `date` (Jack, 2026-11-27, answer 11: "팔았어요 accepts fractions (same unit as the
// spec, 1/10,000 share)"): the units held on that date (records dated on or before it), read on that date's share basis (today's basis ÷
// the splits after the date), are not a whole number of shares. A Korean 주식병합 or a 5:2 split leaves such a part (15 shares through a 1:10
// merge are 1.5); the company pays it out in cash, and the user records that as a sale of it. Korean records are whole shares otherwise.
// Review #186 round 1 (Opus S4): the exact units of each record on that date's basis are summed before any rounding (today's rounded
// count divided back by a 1:3 factor made 10 whole shares look like 9.9999 and let a part be sold before the merge).
export function fracHeld(recs, t, date) {
  if (!recs || typeof recs !== "object" || typeof t !== "string" || typeof date !== "string" || !date) return false;
  const sp = splitsOf(recs);
  const fd = splitFactor(sp, t, date);
  let x = 0;
  const add = (list, sign, units) => {
    for (const r of Array.isArray(list) ? list : []) {
      if (!r || r.t !== t || (typeof r.date === "string" && r.date && r.date > date)) continue;
      const u = units(r);
      if (u != null) x += sign * u * splitFactor(sp, t, splitDateOf(r, recs)) / fd;
    }
  };
  add(recs.imported, 1, importedUnits);
  add(recs.purchases, 1, (p) => (Number.isInteger(p.qty) && p.qty > 0 && okU(p.qty * UNIT) ? p.qty * UNIT : null));
  add(recs.sales, -1, (s) => (okUnits(s.qty) ? toUnits(s.qty) : null));
  // 12c (sdiv.js): the whole shares a 주식배당 on or before that date added (whole on their own day; a later split may part them)
  for (const a of sdivAdds(recs, t, SDIV_H)) if (a.n > 0 && a.date <= date) x += a.u / fd;
  if (!(x >= 0.5) || !Number.isFinite(x)) return false;
  return Math.abs(x - Math.round(x / UNIT) * UNIT) >= 0.5;            // at least half a unit away from whole shares
}
// Every Korean part-share sale of t still sold a part the holding had on its date (each read without itself, as the store checks it,
// store.js): a new part-share sale dated before an existing one must not take the part that one sold (review #186 round 1, Fable).
export function fracSalesOk(recs, t) {
  const imp = (recs && Array.isArray(recs.imported) ? recs.imported : []).some((r) => r && r.t === t && byAmount(r));
  if (imp) return true;
  const sales = recs && Array.isArray(recs.sales) ? recs.sales : [];
  return sales.every((s) => !s || s.t !== t || s.ccy !== "KRW" || Number.isInteger(s.qty)
    || fracHeld({ ...recs, sales: sales.filter((y) => y !== s) }, t, s.date));
}

// Shares held now per stock with more than 0 shares (Map t -> quantity as a number, units / UNIT).
export function heldQty(recs, date = null) {
  const out = new Map();
  for (const [t, u] of heldUnits(recs, date)) if (u > 0) out.set(t, u / UNIT);
  return out;
}

// The first record at which main's own count (each record rounded on its own, over the whole history: held.js at 511fd6f)
// takes a holding below 0 (of stock t only, when given), or null. An older tab, or main's code after a revert, refuses a portfolio this finds below 0 and
// sets it aside: the app stores a data.json split with the records only when this stays null too (app.jsx, review round 1).
export function belowZeroEach(recs, t = null) {
  const m = new Map();
  for (const e of events(recs, t)) {
    const v = (m.get(e.t) || 0) + (Math.round(e.x) || 0);
    if (v < 0) return { t: e.t, date: e.date || null };
    m.set(e.t, v);
  }
  return null;
}

// ---------------- 무상증자 that stay × r (#269 review B1 and S1; sdiv.js bonusSplits, the exception) ----------------
// For each stock with a 무상증자 counted in whole new shares (list: sdiv.js bonusSplits before the exception), read the record set's own
// records with every such 무상증자 whole (BONUS_ALL). The stock's 무상증자 stay × r when that reading does not read back:
//   a sale takes the stock below 0 (HLB's 10.5 or 한미약품's 11 sold while 2.0 counted the parts: −0.5, −1 whole); or
//   a part-share sale dated on or after its first 무상증자 sells a part the whole count does not have on that date (each read without
//   itself, as fracSalesOk reads them: a 0.5 part of HLB's 10.5 sold then). A holding put in by amount (금액으로 넣기) sells parts by
//   nature, so only the first test applies to it.
// Decided by what the records do, never by the shape of one sale: a part a later 병합 leaves, sold now, reads back (the whole count has
// it), so it stays whole (203400: 2.4주 sells 0.4 → 2). -> Set of stocks. Remembered per record set while its lists are the same objects.
// The memo (#269 review round 2, S1) is keyed on the purchases list (the last 8 readings of each), with an empty list and a missing one
// alike, so the wrapper objects lots.unitsOf and the record sets build on every call still find it. It relies on record lists never being
// changed in place: every add, delete or import in src/v2 makes new arrays (a push onto a stored list would leave a stale answer here).
const KEEP_MEMO = new WeakMap();
const keepKey = (r) => [r.imported, r.purchases, r.sales, r.splits, r[VIEW_SPLITS], r.sdivs, r[VIEW_SDIVS], r.createdAt, r.counts].map((x) => (Array.isArray(x) && !x.length ? null : x == null ? null : x));
function bonusKeep(recs, list) {
  const key = keepKey(recs);
  const anchor = Array.isArray(recs.purchases) ? recs.purchases : Array.isArray(recs.sales) ? recs.sales : recs;
  const hits = KEEP_MEMO.get(anchor) || [];
  const hit = hits.find((h) => h.key.every((k, i) => k === key[i]));
  if (hit) return hit.keep;
  const all = { ...recs, [BONUS_ALL]: true };
  const sales = Array.isArray(recs.sales) ? recs.sales : [];
  const keep = new Set();
  for (const t of [...new Set(list.map((s) => s.t))]) {
    const from = list.filter((s) => s.t === t).map((s) => s.date).sort()[0];
    let v = 0, low = false;
    for (const e of events(all, t)) { v += e.u; if (v < 0) { low = true; break; } }
    const amt = (Array.isArray(recs.imported) ? recs.imported : []).some((r) => r && r.t === t && byAmount(r));
    // no currency test here (fracSalesOk above tests KRW sales only): a 무상증자 counted whole is a Korean stock's, so the two agree
    const part = !low && !amt && sales.some((x) => x && x.t === t && isNum(x.qty) && !Number.isInteger(x.qty) && typeof x.date === "string"
      && x.date >= from && !fracHeld({ ...all, sales: sales.filter((y) => y !== x) }, t, x.date));
    if (low || part) keep.add(t);
  }
  KEEP_MEMO.set(anchor, [...hits.slice(-7), { key, keep }]);
  return keep;
}
setBonusKeep(bonusKeep);
// The stocks of a record set whose 무상증자 stay × r (the exception above, or the one it carries: BONUS_KEEP; none with BONUS_ALL).
// records.js checks a new sale or a deletion with this pinned on (BONUS_KEEP), so a change is read the way the records were. -> Set
export function bonusKept(recs) {
  if (!recs || typeof recs !== "object" || recs[BONUS_ALL]) return new Set();
  if (recs[BONUS_KEEP] instanceof Set) return recs[BONUS_KEEP];
  const list = bonusSplits({ ...recs, [BONUS_ALL]: true });
  return list.length ? bonusKeep(recs, list) : new Set();
}

// The first record at which a sale takes a holding below 0 (walking the events in order), or null when none does.
// -> { t, date } | null
export function belowZero(recs) {
  const m = new Map();
  for (const e of events(recs, null)) {
    const v = (m.get(e.t) || 0) + e.u;
    if (v < 0) return { t: e.t, date: e.date || null };
    m.set(e.t, v);
  }
  return null;
}
