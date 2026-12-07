// ================= A holding bought before a Korean split no filing confirms (#186 follow-up; Jack, 2026-12-03, answer 9) =================
// Pure functions, no React and no Korean text (the two lines are src/copy/v2.js co.spNo and missing.spNo). Unit tests:
// tests/test_kr_split_holdings.py (run through Node).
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
// Only the exports held.js has had since 511fd6f are imported here (tests/test_v2_split_round.py bundles today's pf.js and track.js with
// that held.js).
import { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf, VIEW_SPLITS } from "./held.js";
import { spNoDate } from "./fix.js";

const warned = new Set();
const warnOnce = (msg) => { if (!warned.has(msg)) { warned.add(msg); console.warn(msg); } };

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
  return Number.isFinite(x) && x >= 0.5;
}

// Is this holding of t one whose value and gain are blanked (and left out of the totals)? recs: the records (a portfolio, or one history
// entry with the portfolio's createdAt and splits: lots.js recordSets) · s: today's data.json row · co: its corp.json row.
export function spHeld(recs, t, s, co) {
  const d = spNoDate(s, co);
  if (d == null) return false;
  if (d === "") {
    warnOnce(`[v2] ${t}: marked as split without a filing (spNo) with a date that cannot be read (${JSON.stringify((s && s.spNo) || (co && co.spNo))}): every holding of it is left out of the totals`);
    return true;
  }
  return heldOver(recs, t, d);
}

// The records of one lots.js recordSets entry as held.js reads them (a history entry with the portfolio's createdAt and splits).
export const setRecs = (set) => (set && set.history && set.ctx
  ? { ...set.recs, splits: set.ctx.splits, createdAt: set.ctx.createdAt, ...(set.ctx.view ? { [VIEW_SPLITS]: set.ctx.view } : {}) } : set ? set.recs : null);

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
