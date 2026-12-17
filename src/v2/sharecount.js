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
import { countsState, typedRatio, heldUnits, splitAfter, COUNT_MAX } from "./held.js";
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

// Does another portfolio of the store (decks) hold any of t now?
const heldElsewhere = (deck, t, decks) => Array.isArray(decks) && decks.some((d) => d && d.id !== deck.id && (heldUnits(d).get(t) || 0) >= 0.5);
// What a holding of t in this portfolio shows (deck: as the screens read it, with data.json's splits; ctx: rules.js todayCtx; decks: every
// portfolio of the store, as the screens read them):
//   { kind: "ask", day }                      the question (the day {date} names), when no typed count stands for that day yet
//   { kind: "entered", day, n, locked? }      a typed count is in use and the holding counts with it: the after-entry line
//   { kind: "differ", day, n, dartN, locked? } the same, and DART has since confirmed the change with another whole share count
//                                             (dartN: held.js decide's dartShown): the mismatch line too
//                                             locked: the card to change the count is not offered (the lines stay), for the same
//                                             reasons the question is not asked (below): "other" another portfolio holds the stock now
//                                             (the broker app's total would hold those shares too) · "split" a split of the stock is
//                                             dated more than SAME_SPLIT_DAYS days after the day (held.typedRatio would refuse every
//                                             count: round-2 review)
//   null                                      none of these (a US stock, a stock not in today's data, or a holding left out for a
//                                             day the question does not fit: it keeps today's line)
// The question is not asked (the holding keeps today's line) when:
//   - a history entry of the stock (its records moved there by 빼기) held shares over the day without a typed count for it: it keeps
//     the stock out of 내 수익 and the 코스피 comparison whatever is typed here (track.spOut);
//   - the holding is sold out (round-1 review S6: the true answer, 0, is not a count the question takes);
//   - another portfolio holds the stock now (round-1 review S5, a choice for Jack: the broker app shows one total for every portfolio,
//     so the count typed here would hold the other portfolio's shares too);
//   - a split of the stock is dated more than SAME_SPLIT_DAYS days after the day (held.splitAfter: the count would hold that second
//     event too).
// decks null (홈 and the company page, which show the lines only): the question is never asked.
export function countView(deck, t, ctx, decks = null) {
  const s = deck && ctx && ctx.byT ? ctx.byT.get(t) : null;
  if (!s || s.cls !== "kr" || typeof t !== "string") return null;
  const co = ctx.coByT ? ctx.coByT.get(t) || null : null;
  const left = spHeldDays(deck, t, s, co);
  if (!left.length) {
    if (!Array.isArray(deck.counts) || !deck.counts.some((c) => c && c.t === t)) return null;
    const mine = countsState(deck).filter((x) => x.use && x.c.t === t);
    if (!mine.length) return null;
    const differ = mine.find((x) => x.dart && x.dartN != null && x.typedN != null && x.dartN !== x.typedN);
    const e = differ || mine[mine.length - 1];
    const v = differ ? { kind: "differ", day: e.c.date, n: e.c.n, dartN: e.dartShown } : { kind: "entered", day: e.c.date, n: e.c.n };
    const locked = heldElsewhere(deck, t, decks) ? "other" : splitAfter(deck, t, e.c.date) ? "split" : null;
    return locked ? { ...v, locked } : v;
  }
  if (!Array.isArray(decks)) return null;
  const day = spAskDay(deck, t, s, co, ctx.pxDate);
  if (!day) return null;
  if (!((heldUnits(deck).get(t) || 0) >= 0.5)) return null;
  if (heldElsewhere(deck, t, decks)) return null;
  if (splitAfter(deck, t, day)) return null;
  if (recordSets(deck).some((set) => set.history && set.t === t && spSet(set, ctx))) return null;
  return { kind: "ask", day };
}

// What the field keeps of what is typed or pasted (Jack, 2026-12-16, answer G: his two lines cover a number below 1 and one with a decimal;
// nothing else may be turned down with a line he has not given): digits, the commas, spaces and decimal point a number can carry, and a
// minus sign at the start (each of those then gets his line: countErr); any other character is not taken, and digits stop at
// COUNT_DIGITS (99,999,999,999 is under held.js COUNT_MAX, so a count is never too big to save). The field shows what it kept.
export const COUNT_DIGITS = String(Math.floor(COUNT_MAX)).length - 1;
export function countInput(text) {
  let d = 0;
  return [...String(text == null ? "" : text)].filter((ch, i) => {
    if (/[0-9]/.test(ch)) { d += 1; return d <= COUNT_DIGITS; }
    return /[.,\s]/.test(ch) || (ch === "-" && i === 0);
  }).join("");
}
// The line under the field for what was typed, before the records are asked (Jack's lines): null (a whole number of 1 or more) ·
// "min" 주식 수는 1주 이상으로 적어 주세요. (empty, 0, below 1, a minus sign, anything that is not a number) · "dec" 주식 수는 소수점 없이
// 적어 주세요. (a decimal point in a number of 1 or more, 1.5 or 2.0; 0.5 is below 1 and gets "min").
export function countErr(text) {
  if (parseCount(text) >= 1) return null;
  const s = typeof text === "string" ? text.replace(/[,\s]/g, "") : "";
  return /^[0-9]*\.[0-9]*$/.test(s) && Number(s) >= 1 ? "dec" : "min";
}
// Saving what was typed: data the store as the screens read it, text the field's text, today the KST date, ts the time (ms).
// -> { next (the store to save), n, agree (DART's split already gives n), entry (held.js typedRatio's), kept (the entry is saved: always
//   when not agree; when agree, only if the store would not read back without it, round-1 review B3: a sale at the typed count the
//   stored records cannot read without it. The screens then read DART's split, which gives the same count, and lots.js
//   withoutAgreedCounts takes the entry out once data.json's split is stored) } or { err }:
//   "min" · "dec" what was typed is not a whole number of 1 or more (countErr: Jack's lines, share.askErr · askErrDec) ·
//   "fit" a whole number of 1 or more the records cannot take (held.js typedRatio: no more than the shares recorded on or after the day,
//   a ratio out of range, a later sale then below 0, nothing held over the day, a record dated after today, a later split of the stock)
//   or a store that would not read back with it (store.withCount): Jack's line share.askErrAfter (2026-12-17, answer 5) ·
//   "gone" the portfolio is no longer there or the day cannot be read (the card never offers either: said in the console, no line under
//   the field, since neither of Jack's lines is about it)
const FIT_WHY = { below: "not more than the shares recorded on or after that day", range: "the ratio it gives is out of range",
  sold: "a later sale would then go below 0", none: "nothing held over that day", after: "a record is dated after today",
  split: "a split of the stock is dated after that event" };
export function countSave(data, deckId, t, day, text, today, ts = null) {
  const e = countErr(text);
  if (e) return { err: e };
  const n = parseCount(text);
  const deck = data && Array.isArray(data.decks) ? data.decks.find((d) => d && d.id === deckId) : null;
  if (!deck) { console.warn(`[v2] ${deckId}: share count of ${t} for ${day} not saved (the portfolio is not in the records any more): ${n}`); return { err: "gone" }; }
  const r = typedRatio(deck, t, day, n, today);
  if (r.why) {
    console.warn(`[v2] ${deckId}: share count of ${t} for ${day} not saved (${FIT_WHY[r.why] || (r.why === "date" ? "the day cannot be read" : r.why)}): ${n}`);
    return { err: FIT_WHY[r.why] ? "fit" : "gone" };
  }
  const put = (cur) => {
    if (!r.agree) { const x = withCount(cur, deckId, t, day, r.entry, today, ts); return x ? { x, kept: true } : null; }
    const x = withCount(cur, deckId, t, day, null, today, ts, true);
    if (x) return { x, kept: false };
    const y = withCount(cur, deckId, t, day, r.entry, today, ts);
    return y ? { x: y, kept: true } : null;
  };
  const got = put(data);
  if (!got) return { err: "fit" };
  return { next: got.x, n, agree: !!r.agree, entry: r.entry, kept: got.kept };
}
// The same answer put on the records as they are when the save applies (app.jsx setStoreData's function form: the stored records,
// without data.json's splits): the ratio stays the one worked out on the screen's reading (countSave, with data.json's splits of the
// stock's earlier events). An answer that agrees with DART takes the entry out, or keeps it when the records would not read back without
// it (as countSave). null: nothing to save (said by store.withCount).
export function countApply(cur, deckId, t, day, saved, today, ts = null) {
  if (!saved.agree) return withCount(cur, deckId, t, day, saved.entry, today, ts);
  return withCount(cur, deckId, t, day, null, today, ts, true) || withCount(cur, deckId, t, day, saved.entry, today, ts);
}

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
