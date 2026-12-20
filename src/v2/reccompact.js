// ================= The 기록 sheet's compact 주식배당 · 무상증자 lines (Jack, 2026-12-17) =================
// Jack's yes of 2026-12-17 (his answers to the 12-17 midday update, "For the design chat: the lines", item 1, relayed by Jack, verbatim):
// "As a follow-up (Jack's yes; it changes what the sheet shows): when a holding has two or more 주식배당 or 무상증자 lines, show them
// compactly. One line on top, with {k} = the whole shares added in total … One short row per event … Once under the rows, only if a part
// of a share was dropped anywhere … With one event only, today's full line stays. 셀트리온 100주 would read 「주식배당과 무상증자로 33주가
// 늘었어요.」, nine short rows, and the reason once."
// Display only: which events the sheet lists is what it listed before (lots.js sdivsFor · bonusFor · splitsFor, records.jsx), and each
// row's +n is the whole new shares that event gave the portfolio's own records, from the reader the share count itself uses (sdiv.js
// sdivAdds with held.js's readers, as lots.js and held.js call it). Nothing here changes a count, a record or what is stored.
// Since #276 review S1's follow-up, the sheet lists no 무상증자 line for a day the records held no shares (lots.js bonusFor, as sdivsFor
// already did for 주식배당); compactWhy still reads those days (lots.js bonusUnheldFor), so such a holding keeps falling back to the full
// lines ("unheld" below), now without the untrue line: building the compact form from the remaining rows is a separate decision.
// Pure, no React and no Korean (the words are in src/copy/v2.js). Unit tests: tests/test_v2_record_compact.py (through Node).
import { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf, unitEvents, VIEW_SPLITS } from "./held.js";
import { sdivAdds, VIEW_SDIVS } from "./sdiv.js";
import { isBonus, sdivText } from "./splitline.js";
import { C, fill, nf, recDate } from "./format.js";
import { bonusUnheldFor, heldOn } from "./lots.js";

const H = { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf };

// The history entries of stock t as record sets, each with the day it was taken out (lots.js sdivsFor's and bonusFor's sets).
function historySets(deck, t) {
  const sets = [];
  for (const e of Array.isArray(deck.history) ? deck.history : []) {
    if (e && e.t === t) sets.push([{ imported: e.imported ? [e.imported] : [], purchases: e.purchases || [], sales: e.sales || [],
      splits: deck.splits, [VIEW_SPLITS]: deck[VIEW_SPLITS], sdivs: deck.sdivs, [VIEW_SDIVS]: deck[VIEW_SDIVS], createdAt: deck.createdAt },
      typeof e.out === "string" ? e.out : ""]);
  }
  return sets;
}

// The compact form of stock t's 주식배당 and 무상증자 lines in this portfolio, or null for today's full lines.
// lines: what the sheet lists today: { splits: lots.splitsFor, sdivs: lots.sdivsFor, bonuses: lots.bonusFor, bonus: splitline.bonusRows(data) }
// (splits as splitsFor lists them, before records.jsx leaves out a 무상증자 still read × r that the records held no shares on). The 무상증자 the
// records held no shares on (lots.bonusUnheldFor, which the sheet does not list) are read here too, for "unheld".
// Coupling to know (#279 review nit): compactWhy calls lots.bonusUnheldFor(deck, t) itself, whatever lines.bonuses holds. It assumes
// lines.bonuses is lots.bonusFor(deck, t): a caller passing other 무상증자 lines still gets every unheld day of the deck added as a row (only
// a day already in lines.bonuses is skipped), so its result can fall back to the full lines ("unheld") for days it did not pass.
// Held, here as on the sheet's lines, is lots.heldOn: the shares held before the day, on that day's share basis, as a brokerage account
// holds them (#279 review S1, #280, #282), never the plain sum being "more than 0" (a sale of every share after a 1:3 병합 can leave
// 0.0000333 shares the count rounds to 0: "+0주"). It is the S each row's n and part come from (sdiv.js sdivAdds), so a row's held, +n
// and part read one number.
// -> null | { kind: "both" | "sdiv" | "bonus" (only kinds whose rows added a whole share), k, rows: [{ date, bonus, x, n }] (oldest first), part, why: null }
// Two or more such lines, and only where every part of the compact form is true; otherwise today's full lines stay (null) and, where the
// stock did have two or more lines, the reason goes to the console (compactWhy says which):
//   xr       a 무상증자 the portfolio still reads × r (sdiv.js bonusSplits' exception: its line is rec.bonus through splitLine): it adds
//            no whole shares, so no "+{n}주" row would be true
//   unheld   one of the listed days, or a 무상증자 day the records held no shares on (lots.bonusUnheldFor: the sheet lists no line for it),
//            found no shares in the portfolio's records (sold out before it and bought back later; a leftover the count rounds to 0
//            is none, heldOn): its row would read "+0주" with the cash line under it as a false reason, and the head would name a kind
//            that added nothing
//   history  a history entry of the stock (taken out of the portfolio) held shares before one of the days: the full line says so, the
//            rows count only the portfolio's own records
//   split    a 분할 or 병합 dated after the first event: the rows' shares are on an older share basis than the count's, so {k} would not
//            be their sum in today's shares
//   none     no whole share was added at all ({k} = 0: 「…0주가 늘었어요.」 is not true); the full lines say why for each event
//   count    the rows do not add up to what the share count added for these events (never expected)
export function compactWhy(deck, t, lines) {
  const { splits = [], sdivs = [], bonuses = [], bonus = [] } = lines || {};
  const xr = splits.filter((s) => isBonus(bonus, t, s));
  const unheld = deck && typeof t === "string" ? bonusUnheldFor(deck, t).filter((e) => !bonuses.some((b) => b.date === e.date)) : [];
  const listed = [...sdivs.map((e) => ({ date: e.date, x: e.x, bonus: false })), ...[...bonuses, ...unheld].map((e) => ({ date: e.date, x: e.x, bonus: true }))]
    .sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : (a.bonus ? 1 : 0) - (b.bonus ? 1 : 0)));
  if (!deck || typeof t !== "string" || listed.length + xr.length < 2) return { cp: null, why: null };
  if (xr.length) return { cp: null, why: "xr" };
  const own = sdivAdds(deck, t, H);
  const onOwn = heldOn(deck, t);
  const rows = [];
  for (const e of listed) {
    const a = own.find((x) => x.date === e.date && !!x.bonus === e.bonus);
    if (!a) return { cp: null, why: "count" };
    const held = onOwn(e.date);
    rows.push({ date: e.date, bonus: e.bonus, x: e.x, n: a.n, part: !!a.part && held, held });
  }
  const days = new Set(rows.map((r) => r.date));
  for (const [recs, until] of historySets(deck, t)) {
    const on = heldOn(recs, t);
    if (sdivAdds(recs, t, H).some((a) => days.has(a.date) && a.date <= until && on(a.date))) return { cp: null, why: "history" };
  }
  if (rows.some((r) => !r.held)) return { cp: null, why: "unheld" };
  const first = rows[0].date;
  if ((splitsOf(deck).get(t) || []).some((s) => s.date > first)) return { cp: null, why: "split" };
  const k = rows.reduce((s, r) => s + r.n, 0);
  if (!(k > 0)) return { cp: null, why: "none" };
  const added = unitEvents(deck, t).filter((e) => e.kind === 3).reduce((s, e) => s + e.u, 0);
  if (added !== k * UNIT) return { cp: null, why: "count" };
  const hasS = rows.some((r) => !r.bonus && r.n > 0), hasB = rows.some((r) => r.bonus && r.n > 0);
  return { cp: { kind: hasS && hasB ? "both" : hasS ? "sdiv" : "bonus", k, rows: rows.map(({ part, held, ...r }) => r), part: rows.some((r) => r.part) }, why: null };
}
export const compactFor = (deck, t, lines) => compactWhy(deck, t, lines).cp;

// The words of a compact form cp (compactFor), Jack's lines of 2026-12-17 word for word:
//   head  rec.compactBoth 「주식배당과 무상증자로 {k}주가 늘었어요.」 · rec.compactSdiv 「주식배당으로 {k}주가 늘었어요.」 · rec.compactBonus
//         「무상증자로 {k}주가 늘었어요.」 ({k} = the rows' +n added up)
//   rows  rec.compactRowSdiv 「{date} · 주식배당 · 1주당 {x}주 · +{n}주」 · rec.compactRowBonus 「{date} · 무상증자 · 1주당 {x}주 · +{n}주」
//         ({date} = the 배당락 or 권리락 day, written as the full lines write it: recDate; {x} = the filing's ratio with no trailing zeros, as
//         rec.sdiv's {x}: sdivText; {n} = that event's whole new shares)
//   cash  rec.compactCash 「1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는 넣지 않았어요.」 once, only when cp.part (a part below one share
//         of some event's new shares was left out for these records); else null
export function compactText(cp, today) {
  if (!cp) return null;
  const head = fill(cp.kind === "both" ? C.rec.compactBoth : cp.kind === "sdiv" ? C.rec.compactSdiv : C.rec.compactBonus, { k: nf(cp.k) });
  const rows = cp.rows.map((r) => fill(r.bonus ? C.rec.compactRowBonus : C.rec.compactRowSdiv, { date: recDate(r.date, today), x: sdivText(r.x), n: nf(r.n) }));
  return { head, rows, cash: cp.part ? C.rec.compactCash : null };
}
