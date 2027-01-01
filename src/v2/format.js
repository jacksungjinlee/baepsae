// Number and date formatting for app.html. Every word comes from src/copy/v2.js.
import { C, fill } from "../copy/v2.js";
import { staleWordsLate } from "../data.js";

export { C, fill };

export const nf = (v, d = 0) => Number(v).toLocaleString("ko-KR", { minimumFractionDigits: d, maximumFractionDigits: d });
const MINUS = "−";
export const signed = (s, neg) => (neg ? MINUS : "") + s;

export function mdText(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || ""));
  return m ? fill(C.app.md, { m: Number(m[2]), d: Number(m[3]) }) : null;
}

// Won amounts: 만원 style; below 1만원 in 원.
export function wonText(won) {
  const a = Math.abs(won);
  if (a >= 10000) return signed(fill(C.app.man, { n: nf(Math.round(a / 10000)) }), won < 0 && Math.round(a / 10000) > 0);
  return signed(fill(C.app.won, { n: nf(Math.round(a)) }), won < 0 && Math.round(a) > 0);
}

export const manText = (man) => fill(C.app.man, { n: nf(man) });

// 2026-12-31 (Jack, 12-30, line 6d): a full-year yield's sharp-cut line, with the record's latest and previous dividend per share
// (engine.krDivYear year.cut, data.json dvCut) in 원 like the 1주당 배당 figures (nf), or null (no cut, or no copy).
export const divCutText = (year) => (year && Array.isArray(year.cut) && C.co && C.co.div && C.co.div.periodCut
  ? fill(C.co.div.periodCut, { latest: nf(year.cut[0]), prev: nf(year.cut[1]) }) : null);

// v19.6a: an exact won amount (rounded to 1원): a whole 만 as "143만원", else "18만 8,000원" (app.manWon, Jack 2026-11-13).
// Below 1만원: "8,000원".
export function exactWon(won) {
  const r = Math.round(Math.abs(won));
  const neg = won < 0 && r > 0;
  if (r >= 10000 && r % 10000 === 0) return signed(fill(C.app.man, { n: nf(r / 10000) }), neg);
  if (r >= 10000) return signed(fill(C.app.manWon, { a: nf(Math.floor(r / 10000)), b: nf(r % 10000) }), neg);
  return signed(fill(C.app.won, { n: nf(r) }), neg);
}
// A won amount rounded to `unit` (10000: 만원 style, 1: exact), as lots.roundRows chose for a set of rows that must add up.
export const unitWon = (won, unit) => (unit >= 10000 && Math.round(Math.abs(won) / 10000) > 0 ? signed(fill(C.app.man, { n: nf(Math.round(Math.abs(won) / 10000)) }), won < 0 && Math.round(Math.abs(won) / 10000) > 0) : exactWon(won));
// "+" in front of a positive amount (the true minus sign comes from signed()).
export const plus = (text, v) => (v > 0 ? "+" + text : text);
// A record's date: "11월 6일" in this year (CSV 4), "2025년 3월 6일" in another (app.ymd, Jack 2026-11-13).
export function recDate(iso, today) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso || ""));
  if (!m) return null;
  if (today && String(today).slice(0, 4) === m[1]) return mdText(iso);
  return fill(C.app.ymd, { y: m[1], m: Number(m[2]), d: Number(m[3]) });
}

// v19.1c (Jack, 2026-11-07, design chat): wherever a list or a total includes a US stock priced at an earlier close
// (data.json pxd), one short note names it: "AAPL, TSLA 가격은 11월 5일 종가예요. NVDA 가격은 11월 4일 종가예요." — one
// sentence per date, newest first, joined with a space; names = the tickers, all of them, ", ". groups: data.js
// ownCloseGroups (stocklist.js). null when there is nothing to say (or a date cannot be written: never a sentence without it).
// 2026-11-19 (Jack): a Korean stock priced at its last confirmed close (data.json pxd: today's close could not be confirmed by
// two sources; data.js ownCloseGroups gives it a group of its own, { kr: true, names }) is named by its Korean name. 2026-11-20
// (Jack, b): one line per date, "맵스리얼티, STX: 오늘 종가를 확인하지 못해서 11월 16일 종가를 보여 드려요." (app.krOwnCloseList), instead
// of the names sentence followed by his line. US groups read exactly as before.
// ownCloseParts: the same sentences, one per item (ui.jsx OwnCloseNote renders them as separate pieces of one note).
export const OWN_LIST_MAX = 5;     // 2026-11-21 (Jack, answer 8): names shown before "외 {n}종목"
export function ownCloseParts(groups) {
  const out = [];
  for (const g of groups || []) {
    const md = mdText(g && g.date);
    if (!md || !g.ts || !g.ts.length) return null;
    if (g.kr && g.usWide) {
      // 2026-11-21 (Jack, answer 6): more than half of the US stocks carried — the US side is one market-wide line
      if (!C.app.usOwnCloseAll) return null;
      out.push(fill(C.app.usOwnCloseAll, { date: md }));
    } else if (g.kr) {
      if (!C.app.krOwnCloseList) return null;
      const names = Array.isArray(g.names) && g.names.length === g.ts.length ? g.names : g.ts;
      // 2026-11-21 (Jack, answer 8): on a market-wide list (data.js ownCloseGroups opts.compact: g.cut) at most OWN_LIST_MAX names,
      // then "외 {n}종목"; a list of the user's own stocks names every one
      if (g.cut && names.length > OWN_LIST_MAX && C.app.krOwnCloseListMore) {
        out.push(fill(C.app.krOwnCloseListMore, { names: names.slice(0, OWN_LIST_MAX).join(", "), n: names.length - OWN_LIST_MAX, date: md }));
      } else out.push(fill(C.app.krOwnCloseList, { names: names.join(", "), date: md }));
    } else out.push(fill(C.app.ownClose, { names: g.ts.join(", "), md }));
  }
  return out.length ? out : null;
}
export function ownCloseText(groups) {
  const parts = ownCloseParts(groups);
  return parts ? parts.join(" ") : null;
}

// The stale part of a date line (Jack, 2026-11-07): n <= 1 (the due day: n counts from the morning the publish was due, data.js
// freshness) "갱신이 늦어지고 있어요", from n = 2 "{n}일째 갱신이 멈췄어요" as before. data.js staleWordsLate.
export const staleText = (n) => (staleWordsLate(n) ? C.app.staleLate : fill(C.app.stale, { n }));
// The same rule for the 홈 band (and 포트폴리오's line): n <= 1 "데이터 갱신이 늦어지고 있어 오늘은 점검하지 않았어요."
// (today.staleLate, Jack 2026-11-07), from n = 2 "데이터가 {n}일째 갱신되지 않아 오늘은 점검도, 금액 계산도 하지 않았어요" (today.stale;
// say-why 40, Jack 2026-12-13: every screen that shows it hides the amounts too).
export const todayStaleText = (n) => (staleWordsLate(n) ? C.today.staleLate : fill(C.today.stale, { n }));

// Percent with one decimal (no sign), e.g. "12.3"
export const p1 = (v) => nf(Math.round(v * 10) / 10, 1);
export const p0 = (v) => nf(Math.round(v));

export function priceText(s) {
  if (s.cls === "us") return "$" + nf(s.price, 2);
  return fill(C.app.won, { n: nf(Math.round(s.price)) });
}

// Today in one time zone (YYYY-MM-DD), whatever the device clock's zone.
function todayIn(zone, now) {
  const d = new Date(now == null ? Date.now() : now);
  const parts = new Intl.DateTimeFormat("en-CA", { timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(d);
  const g = (t) => parts.find((p) => p.type === t).value;
  return `${g("year")}-${g("month")}-${g("day")}`;
}
// Today in Korea (YYYY-MM-DD), whatever the device clock's zone.
export function todayKst(now) {
  return todayIn("Asia/Seoul", now);
}
// Today in New York (YYYY-MM-DD), daylight saving time included: the date of a US trade made now (a dollar record's date is the
// US trading date, #117 RUNBOOK) and the day US earnings and ex-dividend dates (data.json ed · xd, US local dates) are read
// against. Never later than todayKst: from Korean midnight until New York's (13:00 or 14:00 KST) it is the Korean date's day before.
export function todayNy(now) {
  return todayIn("America/New_York", now);
}
// The US trading date a dollar trade made now is booked on: New York's date 4 hours from now. A trade from 20:00 New York time
// (the overnight session, 주간거래: 10:00–14:00 KST in winter, 09:00–13:00 in summer) is booked on the next US trading day
// (round-1 review of #191), so a dollar record's date rolls over at 20:00 New York, not at midnight. A weekend or a US holiday
// is not skipped (the calendar date; no split is ever dated on one). Never later than todayKst (New York + 4 h is UTC or UTC−1).
export function usTradeDay(now) {
  return todayIn("America/New_York", new Date(now == null ? Date.now() : now).getTime() + 4 * 3600 * 1000);
}
