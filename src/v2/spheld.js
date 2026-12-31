// ================= A holding bought before a Korean split no filing confirms (#186 follow-up; Jack, 2026-12-03, answer 9) =================
// Pure functions apart from the one list each load sets (setNofile), no React and no Korean text (the two lines are src/copy/v2.js co.spNo
// and missing.spNo). Unit tests: tests/test_kr_split_holdings.py and tests/test_kr_split_old_holdings.py (run through Node).
//
// #186: a Korean stock whose share count changed by a clean ratio with the matching base-price move, while no DART filing confirms it, is
// marked spNo (the first day on the new count) in data.json and corp.json, and its own numbers across that day are blanked with Jack's
// line. No splits row is published for it, so the records the screens read (held.js) are not moved to the new count: a holding that held
// shares over that day counts them at the old number, so its value and gain are off by the ratio. Jack's answer 9 of 2026-12-03 (to
// question 2 of PR #186): blank that holding's value and gain with his line ("주식 수가 크게 바뀌었는데 공시로 확인하지 못해서 이 숫자는 비워
// 두었어요.") and leave it out of the portfolio's totals with "주식 수가 크게 바뀌었는데 공시로 확인하지 못한 종목 {n}개({names})는 빼고
// 계산했어요." (placed and filled as the missing-stock line).
//
// Which holdings: those whose records held shares over the mark's day (heldOver). From that day on the count is on the old basis whatever
// was recorded later: a sale of the old count after the day leaves shares the records cannot see, so even a position that the records
// close and open again after the day is not right. A holding bought entirely on or after the day, or sold out before it, is right and
// stays. A mark whose date cannot be read counts every holding of the stock (the safe side, said in the console).
//
// #213 follow-up: every unconfirmed event, not only the mark. The pipeline marks a stock spNo only for an event inside its price series
// (fetch_data.py mark_split_nofile: nothing when the event is before the series' first bar), and only with the latest such day, so an older
// event, or a recent one once the series window has moved past it, has no mark. A holding over it is on the old count all the same. Every
// such event is listed in data.json splitsKr.nofile ([code, date, ratio, why(, price day)]), so a holding is checked against each day of
// that list too, and against the mark's day (spDays): records that held shares over ANY of them count, one day at a time (the latest day
// alone would miss a holding sold out between two events, the earliest one bought between them). An entry's day is the one
// mark_split_nofile gives the mark: its price day (the fifth field, a two-day event) when that is the later day, else its date. Everything
// after that (the blanking, the totals, the lines, the pause and the remove button) is #213's, unchanged: the screens only read spHeld,
// spSet and spSaleOver here. The list is the one of the load on screen, set once per load the way fix.js setEpsBasis is (setNofile).
//
// The hold list (the follow-up after #219): every other Korean share event the pipeline knows about but could not confirm (a split or merge waiting for its DART lookup, a
// 무상증자 waiting or held, an event whose share ratio is not clean, a 권리락 waiting for its listing, a stock not read yet, a spin-off a
// person checked, ...) is listed in data.json splitsKr.hold ([code, date, src]: the first day on the new count). Before, a holding bought
// before one counted at the old number of shares with no line (CLAUDE.md, disaster 1). Jack's rule (answer 9, extended in #219 to any
// unconfirmed Korean split) applies to them exactly as to nofile: the list's days join nofile's (readHold, setNofile), and everything after
// that is #213's. Only holdings: the stock's own numbers are blanked by the pipeline from nofile alone (fetch_data.py mark_split_nofile).
// A file without the list (published before it) reads nofile and the marks as before, quietly; a list that is not a list is said in the console.
//
// An unconfirmed 주식배당 on the hold list (source sdiv_filing, Jack, 2026-12-31, answer 3a: its filing read, its price not confirmed) is a
// day like any other: a holding over it is left out. Answer 3b (verbatim: "Leave out only holdings that would gain at least one share."):
// for a row also in data.json splitsKr.holdWhole ([code, 배당락 day, x]; today all 11 rows), a holding over the day is left out only
// when its records would gain at least one whole new share from it (sdiv.js wholeGain: #256's count, per record set), or when that cannot
// be read. A holding that gains none has the right number of shares and stays. Never a count change: the records stay as typed.
//
// Only the exports held.js has had since 511fd6f are imported here (tests/test_v2_split_round.py bundles today's pf.js and track.js with
// that held.js).
import { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf, VIEW_SPLITS } from "./held.js";
import { VIEW_SDIVS, SDIV_X_MAX, sdivAdds, wholeGain } from "./sdiv.js";
import { spNoDate } from "./fix.js";

const H = { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf };

const warned = new Set();
const warnOnce = (msg) => { if (!warned.has(msg)) { warned.add(msg); console.warn(msg); } };
const SP_DAY = /^\d{4}-\d{2}-\d{2}$/;

// ---------------- data.json splitsKr.nofile (#213 follow-up) ----------------
// -> { by: Map(code -> [day]) (a day that cannot be read is "": every holding of that stock counts, as for an unreadable mark), why: null |
//   "none" (no splitsKr) | "noList" (splitsKr without nofile) | "notList" (nofile is not a list), bad: entries with no code (no stock to
//   tie them to: skipped), unread: [codes with an entry whose day cannot be read] }. Never throws.
export function readNofile(data) {
  const by = new Map(), unread = [];
  const info = data && typeof data === "object" && !Array.isArray(data) ? data.splitsKr : undefined;
  if (!info || typeof info !== "object" || Array.isArray(info)) return { by, why: "none", bad: 0, unread };
  if (!("nofile" in info)) return { by, why: "noList", bad: 0, unread };
  if (!Array.isArray(info.nofile)) return { by, why: "notList", bad: 0, unread };
  let bad = 0;
  for (const x of info.nofile) {
    const t = Array.isArray(x) && typeof x[0] === "string" && x[0].trim() !== "" ? x[0] : null;
    if (t == null) { bad += 1; continue; }
    const d = typeof x[1] === "string" && SP_DAY.test(x[1]) ? x[1] : null;
    const day = d == null ? "" : typeof x[4] === "string" && SP_DAY.test(x[4]) && x[4] > d ? x[4] : d;
    if (day === "" && !unread.includes(t)) unread.push(t);
    const list = by.get(t) || [];
    if (!list.includes(day)) list.push(day);
    by.set(t, list);
  }
  return { by, why: null, bad, unread };
}

// ---------------- data.json splitsKr.hold (the hold list) ----------------
// -> { by: Map(code -> [day]) (a day that cannot be read is "", as in readNofile), why: null | "none" (no splitsKr, or no hold: a file published
//   before the list, read quietly) | "notList" (hold is not a list), bad: entries with no code (skipped), unread: [codes with a day that cannot be
//   read] }. The third field (the source list) is the pipeline's; the app does not need it. Never throws.
export function readHold(data) {
  const by = new Map(), unread = [];
  const info = data && typeof data === "object" && !Array.isArray(data) ? data.splitsKr : undefined;
  if (!info || typeof info !== "object" || Array.isArray(info) || !("hold" in info)) return { by, why: "none", bad: 0, unread };
  if (!Array.isArray(info.hold)) return { by, why: "notList", bad: 0, unread };
  let bad = 0;
  for (const x of info.hold) {
    const t = Array.isArray(x) && typeof x[0] === "string" && x[0].trim() !== "" ? x[0] : null;
    if (t == null) { bad += 1; continue; }
    const day = typeof x[1] === "string" && SP_DAY.test(x[1]) ? x[1] : "";
    if (day === "" && !unread.includes(t)) unread.push(t);
    const list = by.get(t) || [];
    if (!list.includes(day)) list.push(day);
    by.set(t, list);
  }
  return { by, why: null, bad, unread };
}

// ---------------- data.json splitsKr.holdWhole (Jack, 2026-12-31, answer 3b) ----------------
// [code, 배당락 day, x]: a hold-list day of source sdiv_filing on which only the holdings that gain a whole new share are left out (above).
// A row counts only when splitsKr.hold has [code, day, "sdiv_filing"] and no other row for that code and day, and splitsKr.nofile has no
// entry on that day (its date or its price day) for the code; x is the filing's new shares per share held (0 < x <= SDIV_X_MAX). Any other
// row is skipped, and its day stays a plain hold-list day (every holding over it left out: the safe side).
// -> { by: Map(code -> Map(day -> x)), skipped: rows not used }. Never throws.
export function readHoldWhole(data) {
  const by = new Map();
  const info = data && typeof data === "object" && !Array.isArray(data) ? data.splitsKr : undefined;
  if (!info || typeof info !== "object" || Array.isArray(info) || !("holdWhole" in info)) return { by, skipped: 0 };
  if (!Array.isArray(info.holdWhole) || !Array.isArray(info.hold)) return { by, skipped: Array.isArray(info.holdWhole) ? info.holdWhole.length : 1 };
  const key = (t, d) => `${t}|${d}`;
  const sd = new Set(), other = new Set(), nf = new Set();
  for (const x of info.hold) {
    if (!Array.isArray(x) || typeof x[0] !== "string" || typeof x[1] !== "string") continue;
    (x[2] === "sdiv_filing" && x.length === 3 ? sd : other).add(key(x[0], x[1]));
  }
  for (const x of Array.isArray(info.nofile) ? info.nofile : []) {
    if (!Array.isArray(x) || typeof x[0] !== "string") continue;
    if (typeof x[1] === "string") nf.add(key(x[0], x[1]));
    if (typeof x[4] === "string") nf.add(key(x[0], x[4]));
  }
  let skipped = 0;
  for (const x of info.holdWhole) {
    const ok = Array.isArray(x) && x.length === 3 && typeof x[0] === "string" && x[0].trim() !== "" && typeof x[1] === "string" && SP_DAY.test(x[1])
      && typeof x[2] === "number" && Number.isFinite(x[2]) && x[2] > 0 && x[2] <= SDIV_X_MAX;
    const k = ok ? key(x[0], x[1]) : null;
    if (!ok || !sd.has(k) || other.has(k) || nf.has(k) || (by.get(x[0]) && by.get(x[0]).has(x[1]))) { skipped += 1; continue; }
    const m = by.get(x[0]) || new Map();
    m.set(x[1], x[2]);
    by.set(x[0], m);
  }
  return { by, skipped };
}

let nofileBy = new Map();
let wholeBy = new Map();
// The list of the load on screen (load.js resolveLoad and keepGlobals, as fix.js setEpsBasis): data = data.json (null: no load, as before
// any load). Without a readable list the holdings are checked against the stocks' own marks only (#213), said in the console: no list
// means no stock to tie a blank to, and leaving every Korean holding out would put Jack's line on stocks that had no such event. Said for
// each load read (resolveLoad, like its own "fields not live yet" line about the file), so every load of the same file logs the same
// lines (tests/test_load_limit.py); not when keepGlobals sets the on-screen load's list again (quiet: it was said when that load was
// read), nor on the example page (preview). -> what readNofile read.
// The hold list: the days of splitsKr.hold join each stock's list (readHold): a holding over one of them is left out the same way.
export function setNofile(data, { preview = false, quiet = false } = {}) {
  const r = readNofile(data);
  const h = readHold(data);
  const by = new Map([...r.by].map(([t, ds]) => [t, [...ds]]));
  for (const [t, ds] of h.by) {
    const list = by.get(t) || [];
    for (const d of ds) if (!list.includes(d)) list.push(d);
    by.set(t, list);
  }
  nofileBy = by;
  const w = readHoldWhole(data);
  wholeBy = w.by;
  if (data && !preview && !quiet) {
    if (r.why) {
      console.warn(`[v2] data.json ${r.why === "none" ? "has no splitsKr" : r.why === "noList" ? "has no splitsKr.nofile" : "has a splitsKr.nofile that is not a list"}: `
        + "holdings are checked only against the stocks' own marks (spNo)" + (h.why ? "" : " and splitsKr.hold")
        + "; one bought before an older split no filing confirms counts at the old number of shares");
    }
    if (r.bad) console.warn(`[v2] data.json splitsKr.nofile: ${r.bad} entr${r.bad === 1 ? "y" : "ies"} with no stock code, skipped (no stock to leave out)`);
    if (r.unread.length) {
      console.warn(`[v2] data.json splitsKr.nofile: a day that cannot be read for ${r.unread.join(", ")}: any holding of ${r.unread.length === 1 ? "it" : "them"} is left out of the totals`);
    }
    if (h.why === "notList") {
      console.warn("[v2] data.json has a splitsKr.hold that is not a list: holdings are checked against splitsKr.nofile and the marks only; one bought before "
        + "another share event the pipeline could not confirm counts at the old number of shares");
    }
    if (h.bad) console.warn(`[v2] data.json splitsKr.hold: ${h.bad} entr${h.bad === 1 ? "y" : "ies"} with no stock code, skipped (no stock to leave out)`);
    if (h.unread.length) {
      console.warn(`[v2] data.json splitsKr.hold: a day that cannot be read for ${h.unread.join(", ")}: any holding of ${h.unread.length === 1 ? "it" : "them"} is left out of the totals`);
    }
    if (w.skipped) {
      console.warn(`[v2] data.json splitsKr.holdWhole: ${w.skipped} entr${w.skipped === 1 ? "y" : "ies"} not matching a hold-list stock dividend (sdiv_filing), skipped: `
        + "every holding over that day is left out of the totals");
    }
  }
  return r;
}

// Every day a holding of t is checked against: its mark's day (fix.js spNoDate; "" when it cannot be read) and each day of the lists (nofile and,
// since the hold list, hold).
// A Korean stock only, as the mark (fix.js spNoFor). s: today's data.json row · co: its corp.json row. -> [day] ([] for none).
export function spDays(t, s, co) {
  if (!s || s.cls !== "kr") return [];
  const out = [];
  const d = spNoDate(s, co);
  if (d != null) out.push(d);
  for (const x of nofileBy.get(t) || []) if (!out.includes(x)) out.push(x);
  return out;
}

// Did the records of t hold shares over `date` (YYYY-MM-DD, the first day on the new count)? The records whose split date (held.js
// splitDateOf: their own date; an undated imported row, the day the portfolio was made) is before that day, each at today's share basis
// of the splits the records are read with (held.js splitFactor), summed exactly: at least half a unit (1/20,000 share) left -> true.
export function heldOver(recs, t, date) {
  if (!recs || typeof recs !== "object" || typeof t !== "string" || typeof date !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(date)) return false;
  const sp = splitsOf(recs);
  let x = 0;
  const add = (list, sign, units) => {
    for (const r of Array.isArray(list) ? list : []) {
      if (!r || r.t !== t || !(splitDateOf(r, recs) < date)) continue;
      const u = units(r);
      if (u != null) x += sign * u * splitFactor(sp, t, splitDateOf(r, recs));
    }
  };
  add(recs.imported, 1, importedUnits);
  add(recs.purchases, 1, (p) => (Number.isInteger(p.qty) && p.qty > 0 && Number.isSafeInteger(p.qty * UNIT) ? p.qty * UNIT : null));
  add(recs.sales, -1, (s) => (okUnits(s.qty) ? toUnits(s.qty) : null));
  // 12c (sdiv.js): the whole new shares of a 주식배당 before that day are shares held over it too (100 bought, 5 from a 주식배당, 100 sold:
  // 5 held)
  for (const a of sdivAdds(recs, t, H)) if (a.n > 0 && a.date < date) x += a.u;
  return Number.isFinite(x) && x >= 0.5;
}

// Does the holding over `date` (a day of spDays it held shares over) count as left out? Yes, unless that day is a hold-list 주식배당 of
// splitsKr.holdWhole (readHoldWhole; not the stock's own mark day) that would add no whole new share to these records (sdiv.js wholeGain 0:
// the number of shares is right). A gain that cannot be read leaves the holding out (the safe side).
function overCounts(recs, t, date, mark) {
  const m = date !== mark ? wholeBy.get(t) : undefined;
  const x = m ? m.get(date) : undefined;
  if (x === undefined) return true;
  const n = wholeGain(recs, t, H, date, x);
  return n == null || n >= 1;
}

// The days of spDays the records of t held shares over (heldOver, one day at a time): [""] when a day cannot be read (every holding of
// the stock, said in the console), [] when none. recs: the records (a portfolio, or one history entry with the portfolio's createdAt and
// splits: lots.js recordSets) · s: today's data.json row · co: its corp.json row.
export function spHeldDays(recs, t, s, co) {
  const ds = spDays(t, s, co);
  if (ds.includes("")) {
    if (spNoDate(s, co) === "") {
      warnOnce(`[v2] ${t}: marked as split without a filing (spNo) with a date that cannot be read (${JSON.stringify((s && s.spNo) || (co && co.spNo))}): every holding of it is left out of the totals`);
    } else {
      warnOnce(`[v2] ${t}: a split without a filing (data.json splitsKr.nofile or splitsKr.hold) with a day that cannot be read: every holding of it is left out of the totals`);
    }
    return [""];
  }
  const mark = spNoDate(s, co);
  return ds.filter((d) => heldOver(recs, t, d) && overCounts(recs, t, d, mark));
}

// Is this holding of t one whose value and gain are blanked (and left out of the totals)? The records held shares over a day of spDays.
export const spHeld = (recs, t, s, co) => spHeldDays(recs, t, s, co).length > 0;

// Is a sale of t dated `date` set against the old number of shares (팔았어요's result card: records.jsx)? It is on or after a day the
// records (before the sale) held shares over, or a day cannot be read.
export const spSaleOver = (recs, t, s, co, date) => spHeldDays(recs, t, s, co).some((d) => d === "" || !(typeof date === "string" && date < d));

// The records of one lots.js recordSets entry as held.js reads them (a history entry with the portfolio's createdAt and splits).
export const setRecs = (set) => (set && set.history && set.ctx
  ? { ...set.recs, splits: set.ctx.splits, createdAt: set.ctx.createdAt, ...(set.ctx.view ? { [VIEW_SPLITS]: set.ctx.view } : {}),
    ...(set.ctx.sdivs ? { sdivs: set.ctx.sdivs } : {}), ...(set.ctx.sview ? { [VIEW_SDIVS]: set.ctx.sview } : {}) } : set ? set.recs : null);

// Did this record set (one lots.js recordSets entry: the portfolio's own records of a stock, or one history entry) hold shares over a split
// no filing confirms? ctx: the screen's todayCtx (byT: today's data.json rows · coByT: corp.json rows). A stock not in today's data is
// never one (it is the missing stock's case).
export function spSet(set, ctx) {
  const s = set && ctx && ctx.byT ? ctx.byT.get(set.t) : null;
  return !!s && spHeld(setRecs(set), set.t, s, ctx.coByT ? ctx.coByT.get(set.t) || null : null);
}
// The stocks left out whole for that, all or nothing per stock (#213 review): every stock one of whose record sets did (isSp: spSet with
// the screen's ctx). 내 수익 (lots.js returnsOf q.spl) and 포트폴리오's 내 포트폴리오 · 코스피 (track.js spOut · withoutAbsent) read this one
// rule, so the two screens agree on whether a stock is in, also once 포트폴리오에서 빼기 or 종목 바꾸기's 빼기 (store.js withoutHolding) has
// moved its sales into the portfolio's history. sets: lots.js recordSets(deck).
export const spStocks = (sets, isSp) => new Set((sets || []).filter((set) => isSp(set)).map((set) => set.t));
