// ================= 홈's 오늘 by the open lots (2026-11-24; Track 2 audit 4.2, PR #177) =================
// Moved out of lots.js unchanged (PR #177, 2026-12-03), so lots.js keeps only what main's copy of it has: tests/test_v2_split_round.py
// bundles today's modules beside main's lots.js (fixture count_before_split_round_511fd6f), and track.js · home.js import these.
// The open lots come from lots.js ledger (L below); UNIT from held.js.
import { UNIT } from "./held.js";

const isNum = (x) => typeof x === "number" && Number.isFinite(x);
const pos = (x) => isNum(x) && x > 0;
const DATE = /^\d{4}-\d{2}-\d{2}$/;

// ---------------- today's change of the open lots (홈's 오늘, 2026-11-24; audit 4.2, PR #177) ----------------
// Which part of the open shares was held over the price date's change (the last two official closes, d1), counting each share
// only from when it was held. By the open lots above (a sale takes the same fraction of every lot, so the shares still held keep
// each lot's share of them):
//   held   a 가진 종목 row (imported), and a 샀어요 record dated before the price date: held at the previous close, the whole
//          change. A 가진 종목 row's date, when it has one (금액으로 넣기), is the close it was valued at, never a purchase: it
//          counts as held over the change, as before this (held.js counts such a row from its date; 이번 주 정리 leaves a row
//          dated in the week out of its week, weekly.js "imp")
//   on     a 샀어요 record dated on the price date: from its own price to the close (onCost: what those shares cost)
//   after  a 샀어요 record dated after it: in neither end (no close after it is in the data)
// Shares sold (on the price date or after it) are no longer held: not in the value, so not in 오늘 either; what they made is in
// 내 수익 (판 종목). Known limit: a buy and a sale of one stock on the same date (on or after the price date) carry no time of
// day, so the ledger's order decides (purchases before sales on one date: the sale takes its fraction of that day's buy too).
// Korean listings (L.ccy KRW) by default. usd (the 12-15 update, question 14): a holding priced in dollars (L.ccy USD), with pxDate
// its US price date (usPxDate: its records carry US dates) and d1 its change in won (fxday.wonD1); a lot bought on that date counts
// from its won cost at its own rate (the ledger's lot.won: the record's rate) to the close in won. Never a guess: a part that cannot
// be placed returns its reason (DAY_WHY) instead.
// L: ledger(recs, t) · px: the close on the price date (won) · d1: that day's change in % · pxDate: YYYY-MM-DD.
// -> { held, on, after, onCost } as parts of today's value of the open shares (held + on + after = 1; a holding with only lots
//    held at the previous close gets held exactly 1, so it takes the arithmetic of before: value ÷ (1 + d1)) | { why }
export const DAY_WHY = {
  lots: "no open lots in its records", ccy: "its records are not in won", px: "no price today", d1: "no change today",
  pxDate: "the price date is not a readable date", date: "a purchase record without a readable date",
  price: "a purchase record on the price date without a price", rate: "a dollar purchase record on the price date without a rate",
};
export function dayShare(L, px, d1, pxDate, usd = false) {
  const open = L && Array.isArray(L.lots) ? L.lots.filter((l) => l && l.u > 0) : [];
  if (!open.length) return { why: "lots" };
  if (L.ccy !== (usd ? "USD" : "KRW")) return { why: "ccy" };
  if (!pos(px)) return { why: "px" };
  if (!isNum(d1) || d1 <= -100) return { why: "d1" };
  if (typeof pxDate !== "string" || !DATE.test(pxDate)) return { why: "pxDate" };
  let u = 0, uHeld = 0, uOn = 0, uAfter = 0, onOwn = 0;
  for (const l of open) {
    if (l.kind === "imp" || l.kind === "sdiv") uHeld += l.u;
    else if (typeof l.date !== "string" || !DATE.test(l.date)) return { why: "date" };
    else if (l.date < pxDate) uHeld += l.u;
    else if (l.date > pxDate) uAfter += l.u;
    else {
      if (!pos(l.own)) return { why: "price" };             // its remaining cost (its own price x the shares left of it)
      if (usd && !pos(l.won)) return { why: "rate" };       // in won at its own rate (lots.purchaseRate)
      uOn += l.u;
      onOwn += usd ? l.won : l.own;
    }
    u += l.u;
  }
  // held is u / u = 1 exactly when every lot was held (the same additions in the same order)
  return { held: uHeld / u, on: uOn / u, after: uAfter / u, onCost: onOwn / ((u / UNIT) * px) };
}

// A holding worth v won today, split by dayShare's parts (won): { held, on, onCost, after }.
export const dayParts = (v, s) => ({ held: v * s.held, on: v * s.on, onCost: v * s.onCost, after: v * s.after });
// The day's change of a set of holdings from their parts: [{ d1, held, on, onCost, after }] (won) -> { pct, amount, mixed } | null.
//   amount = the held shares' whole change + (the value of the shares bought on the price date − what they cost)
//   pct    = amount ÷ (the held shares' value at the previous close + what the shares bought on the price date cost) (round-1
//            review S1: the shares bought after it are in neither, so they never dilute the %; held shares alone give their d1)
// Nothing held over and nothing bought on the price date (all of it bought after): 0원 (0.0%). Parts that are all held are added
// exactly as before this (now += value, prev += value ÷ (1 + d1), the same expressions in the same order: round-1 review S2, so an
// unchanged holding never moves a rounding tie such as −3.95% → "−4.0%"). mixed: some part was bought on or after the price date.
export function dayTotal(rows) {
  let now = 0, prev = 0, after = 0, mixed = false;
  for (const x of rows) {
    now += x.held;
    prev += x.held / (1 + x.d1 / 100);
    if (x.on > 0) { now += x.on; prev += x.onCost; mixed = true; }
    if (x.after > 0) { after += x.after; mixed = true; }
  }
  if (prev > 0) return { pct: (now / prev - 1) * 100, amount: now - prev, mixed };
  return now === 0 && after > 0 ? { pct: 0, amount: 0, mixed } : null;
}
