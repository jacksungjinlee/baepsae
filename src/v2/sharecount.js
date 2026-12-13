// ================= 지금 가진 주식 수를 알려 주세요 (Jack's share-count follow-up, jack_1213 section 5) =================
// What each holding shows for the question, and saving the answer. No React and no Korean text (src/copy/v2.js share.*; the screen is
// sharecount.jsx). Unit tests: tests/test_share_count_ask.py (run through Node).
//
// A holding of a Korean stock bought before a share-count change DART has not confirmed is left out of the totals with Jack's line
// (spheld.js). When the change is one the question fits (spheld.spAskable) and it is the only such day the holding's records hold shares
// over, 포트폴리오 asks for the count the user's broker app shows now. The answer is kept with the portfolio's records (store.js counts,
// held.js) and read like a split (held.js): 원금 stays the same, 평균 단가 becomes 원금 / the new count, and the holding is back in
// the value, 비중, 수익 and the 코스피 comparison. It is used only until DART confirms the change: then data.json's split applies when it
// gives the same whole share count (the entry is taken out, lots.js withoutAgreedCounts), and otherwise the holding says the two differ
// and keeps the typed count until the user types one that agrees.
import { countsState, typedRatio } from "./held.js";
import { spHeldDays, spAskDay, spSet } from "./spheld.js";
import { recordSets } from "./lots.js";
import { withCount } from "./store.js";

// The number typed in the field: digits only (commas and spaces a broker app shows are ignored), at most 12 (held.js COUNT_MAX has
// 12), else null. "0" is 0 (the screen's "1주 이상" line), never null.
export function parseCount(text) {
  if (typeof text !== "string") return null;
  const s = text.replace(/[,\s]/g, "");
  if (!/^\d+$/.test(s) || s.length > 12) return null;
  const n = Number(s);
  return Number.isSafeInteger(n) ? n : null;
}

// What a holding of t in this portfolio shows (deck: as the screens read it, with data.json's splits; ctx: rules.js todayCtx):
//   { kind: "ask", day }                      the question (the day {date} names), when no typed count stands for that day yet
//   { kind: "entered", day, n }               a typed count is in use and the holding counts with it: the after-entry line
//   { kind: "differ", day, n, dartN }         the same, and DART has since confirmed the change with another whole share count
//                                             (dartN): the mismatch line too
//   null                                      none of these (a US stock, a stock not in today's data, or a holding left out for a
//                                             day the question does not fit: it keeps today's line)
// A history entry of the stock (its records moved there by 빼기) that held shares over the day keeps the stock out of 내 수익 and the
// 코스피 comparison whatever is typed (track.spOut), so the question is not asked then.
export function countView(deck, t, ctx) {
  const s = deck && ctx && ctx.byT ? ctx.byT.get(t) : null;
  if (!s || s.cls !== "kr" || typeof t !== "string") return null;
  const co = ctx.coByT ? ctx.coByT.get(t) || null : null;
  const left = spHeldDays(deck, t, s, co);
  if (!left.length) {
    if (!Array.isArray(deck.counts) || !deck.counts.some((c) => c && c.t === t)) return null;
    const mine = countsState(deck).filter((x) => x.use && x.c.t === t);
    if (!mine.length) return null;
    const differ = mine.find((x) => x.dart && x.dartN != null && x.dartN !== x.c.n);
    const e = differ || mine[mine.length - 1];
    return differ ? { kind: "differ", day: e.c.date, n: e.c.n, dartN: e.dartN } : { kind: "entered", day: e.c.date, n: e.c.n };
  }
  const day = spAskDay(deck, t, s, co, ctx.pxDate);
  if (!day) return null;
  if (recordSets(deck).some((set) => set.history && set.t === t && spSet(set, ctx))) return null;
  return { kind: "ask", day };
}

// Saving what was typed: data the store as the screens read it, text the field's text, today the KST date, ts the time (ms).
// -> { next (the store to save), n, agree (DART's split already gives n: the entry is taken out, not saved), entry (what is saved, or
//   null) } or { err }:
//   "min" not a whole number of 1 or more (the spec's line: 주식 수는 1주 이상으로 적어 주세요.) ·
//   "fit" a number the records cannot take (held.js typedRatio: no more than the shares recorded on or after the day, a ratio out of
//   range, a later sale then below 0, ...) or a store that would not read back (store.withCount)
export function countSave(data, deckId, t, day, text, today, ts = null) {
  const n = parseCount(text);
  if (n == null || n < 1) return { err: "min" };
  const deck = data && Array.isArray(data.decks) ? data.decks.find((d) => d && d.id === deckId) : null;
  if (!deck) return { err: "fit" };
  const r = typedRatio(deck, t, day, n, today);
  if (r.why) {
    console.warn(`[v2] ${deckId}: share count of ${t} for ${day} not saved (${r.why === "n" ? "not a whole number from 1" : r.why === "below"
      ? "not more than the shares recorded on or after that day" : r.why === "range" ? "the ratio it gives is out of range" : r.why === "sold"
      ? "a later sale would then go below 0" : r.why === "none" ? "nothing held over that day" : r.why}): ${n}`);
    return { err: "fit" };
  }
  const next = withCount(data, deckId, t, day, r.agree ? null : r.entry, today, ts);
  if (!next) return { err: "fit" };
  return { next, n, agree: !!r.agree, entry: r.agree ? null : r.entry };
}
// The same answer put on the records as they are when the save applies (app.jsx setStoreData's function form: the stored records,
// without data.json's splits): the ratio stays the one worked out on the screen's reading (countSave, with data.json's splits of the
// stock's earlier events). null: nothing to save (said by store.withCount).
export const countApply = (cur, deckId, t, day, saved, today, ts = null) => withCount(cur, deckId, t, day, saved.entry, today, ts);

// 나중에 할게요: the question is not opened by itself again for that portfolio, stock and day on this device (it stays one tap away,
// sharecount.jsx). Kept beside the records (store key + ".later": { "deckId|t|day": date }), never in the records or a records file;
// a storage that cannot be read or written means one more showing (said in the console), never an error.
export const laterKey = (storeKey) => `${storeKey}.later`;
export const askKey = (deckId, t, day) => `${deckId}|${t}|${day}`;
export function readLater(storeKey) {
  try {
    const o = JSON.parse(localStorage.getItem(laterKey(storeKey)) || "{}");
    return o && typeof o === "object" && !Array.isArray(o) ? o : {};
  } catch (e) {
    console.warn("[v2] share-count question: what was put off with \"later\" on this device cannot be read: the questions show again");
    return {};
  }
}
export function writeLater(storeKey, key, today) {
  try {
    const o = readLater(storeKey);
    o[key] = today;
    localStorage.setItem(laterKey(storeKey), JSON.stringify(o));
    return true;
  } catch (e) {
    console.warn("[v2] share-count question: \"later\" not kept on this device (storage not available): the question shows again on the next visit");
    return false;
  }
}
