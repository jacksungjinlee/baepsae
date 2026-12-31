// ================= The 기록 sheet's split lines (v19.6a Appendix 1; 무상증자 since #205, Jack 2026-12-03 answer 8) =================
// One line per split that changed a record of the stock (lots.splitsFor), above the stock's records (records.jsx).
// data.json `splits` rows all have one shape, [code, date, ratio], so a Korean 무상증자 row (#205: [code, 권리락 day, r], r = 1 + the
// new shares per share held) looks like a split. It is told apart by its receipt in data.json splitsKr.rows (kind "bonus", the same
// stock, date and ratio) and gets rec.bonus, never rec.split: "…1주가 {r}주로 나뉘었어요" is not true for a 무상증자 (no share is
// split; the company issues new shares). Every other row keeps rec.split (r > 1) or rec.merge (r < 1), as before.
// 12c (2026-12-14, Jack 12-13 "12c yes, after b"; whole shares since Jack's answer 20 of 2026-12-15): a Korean 주식배당 row ([code, 배당락 day,
// 1 + x], x = the filing's new shares per share) is told apart the same way, by its receipt (kind "sdiv"). It is not a split the records are
// read with (sdiv.js: it adds whole shares), so it never gets rec.split or rec.bonus; its own line is rec.sdiv (sdivLine), with {x} the
// filing's 1주당 배당주식수 exactly as filed (sdivText, never rounded).
// Pure, no React and no Korean (the words are in src/copy/v2.js). Unit tests: tests/test_kr_bonus_on.py, tests/test_kr_sdiv.py (through Node).
import { C, fill, recDate } from "./format.js";
import { sdivReceipts, bonusReceipts } from "./sdiv.js";

// A ratio as the approved lines write it, exactly as the row holds it: "2", "1.5", "0.3", "1.025", "1.0644504", "0.0644504" (no
// trailing zeros, up to RATIO_PLACES decimals). The lines say "1주가 {r}주로", "{r}주가 1주로" and "1주당 {x}주", so the number has to be
// the row's own. Until 2026-12-14 it was cut to two decimals (three significant digits below 0.1, #240), which would have shown a
// split row of ×1.025 as "1.03" and a 무상증자 of ×1.0644504 as "0.0645". toFixed first takes off binary float noise, so a merge's
// 1 / r (1 / (1/49) is 49.00000000000001) reads "49" and a 무상증자's r − 1 (1.3 − 1 is 0.30000000000000004) reads "0.3". Every ratio
// published up to 2026-12-14 reads as before except four US merges whose old text was rounded: UL 1.13 → 1.125 (9 shares into 8),
// WTW 2.65 → 2.649, and TRI's two odd consolidations (1.1 → 1.1014428902, 1.04 → 1.037390672: 1 / 0.9079 and 1 / 0.963957 do not end,
// so they are cut at RATIO_PLACES decimals, the only rounding left) — tests/test_v2_ratio_text.py. A nonzero number that would
// read "0" at RATIO_PLACES (below 5e-11; no row can publish one) shows three significant digits instead, so no line says "1주당 0주".
const RATIO_PLACES = 10;
export const ratioText = (r) => {
  const n = Number(r);
  const s = Number(n.toFixed(RATIO_PLACES)).toLocaleString("ko-KR", { maximumFractionDigits: RATIO_PLACES });
  return (s === "0" || s === "-0") && n !== 0 && Number.isFinite(n) ? n.toLocaleString("ko-KR", { maximumSignificantDigits: 3 }) : s;
};

// data.json splitsKr.rows receipts of a 무상증자: [{ t, date, r }]. Rows of another kind, or not of the receipt's shape, are left out
// (such a row reads as a split or merge, as every row did before #205).
// (sdiv.js bonusReceipts, which lots.js dataSdivs reads too to mark the row: Jack's answer 1 of 2026-12-16 evening, whole new shares)
export const bonusRows = bonusReceipts;

// Is split s ({ date, r }) of stock t a 무상증자 row (a bonus receipt of the same stock, date and ratio)?
export const isBonus = (bonus, t, s) => !!s && (bonus || []).some((b) => b.t === t && b.date === s.date && Math.abs(b.r - s.r) < 1e-9 * Math.max(1, b.r));

// data.json splitsKr.rows receipts of a 주식배당 (12c): [{ t, date, r, x }], the shape of bonusRows (kind "sdiv") plus x, the filing's
// 1주당 배당주식수 (sdiv.js sdivReceipts, which lots.js dataSdivs reads too).
export const sdivRows = sdivReceipts;

// A 주식배당's {x} exactly as filed (Jack, 2026-12-15, answer 20: "{x} is the ratio from the filing (e.g. 0.05), with no trailing zeros"):
// every decimal up to 12, no trailing zeros, so float noise in r − 1 never shows ("0.05", "0.025", "0.0644504", "0.3"). Not ratioText
// (exact since #257, but cut at RATIO_PLACES = 10 decimals): a filed x can have more, e.g. 명문제약 2016's 0.03552017938, which ratioText
// would read "0.0355201794"; and the row's own r is rounded (1.035520179), so r − 1 is not the filed number either.
export const sdivText = (x) => Number(x).toLocaleString("ko-KR", { maximumFractionDigits: 12 });

// The line for split s of stock t, or null for none. bonus: bonusRows(data.json) · today: KST ("YYYY-MM-DD"), for the date's form
// (recDate). Only for a split the records are read with (lots.splitsFor): a 주식배당 row is never one (held.js splitsOf) and has its own
// line (sdivLine).
//   무상증자  rec.bonus: "{date} 무상증자로 1주당 {x}주를 더 받았어요. …" ({x} = r − 1: 0.3 for ×1.3, 1 for ×2, 0.025 for ×1.025)
//   split     rec.split ({r} = r: 1.025 for ×1.025) · merge rec.merge ({r} = 1 / r: 3 for ×1/3, 1.125 for ×8/9) — these three through ratioText
export function splitLine(s, t, bonus, today) {
  const date = recDate(s.date, today);
  if (isBonus(bonus, t, s)) return fill(C.rec.bonus, { date, x: ratioText(s.r - 1) });
  return s.r >= 1 ? fill(C.rec.split, { date, r: ratioText(s.r) }) : fill(C.rec.merge, { date, r: ratioText(1 / s.r) });
}

// The line for a 주식배당 e ({ date, x }) the records held shares before (lots.sdivsFor), Jack's line 1 of 2026-12-15 (answer 20):
// rec.sdiv "{date} 전에 갖고 있던 주식은 주식배당으로 1주당 {x}주를 더 받았어요. 1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는 넣지 않았어요."
// ({date} = the 배당락 day, written like the split lines' date; {x} = the filing's x, sdivText). Also when the records' part came to less
// than one share (10 shares × 0.0429778: no new share, the share count stays 10, and the line says why).
export const sdivLine = (e, today) => fill(C.rec.sdiv, { date: recDate(e.date, today), x: sdivText(e.x) });

// The line for a 무상증자 the portfolio counts in whole new shares (lots.bonusFor e: { date, r, x, part }; Jack, 2026-12-16 evening, answer 1):
//   part   rec.bonusPart "{date} 전에 갖고 있던 주식은 무상증자로 1주당 {x}주를 더 받았어요. 1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는
//          넣지 않았어요." ({date} = the 권리락 day, written like the split lines' date; {x} = r − 1, no trailing zeros, as the 주식배당 line:
//          sdivText) — a part below one share of the new shares was left out
//   else   rec.bonus, the existing line, exactly as splitLine writes it ("Where nothing was dropped, the existing 무상증자 line stays.")
export const bonusWholeLine = (e, today) => (e.part ? fill(C.rec.bonusPart, { date: recDate(e.date, today), x: sdivText(e.x) })
  : fill(C.rec.bonus, { date: recDate(e.date, today), x: ratioText(e.r - 1) }));

// The line for a 주식배당 e ({ date, x }) a holding still waits for (sdivwait.js sdivWaitFor; Jack, 2026-12-30, answer 18): rec.sdivWait
// "{date}부터 주가에는 주식배당(1주당 {x}주)이 미리 반영됐어요. 새 주식은 주주총회를 거쳐 상장되면 주식 수에 넣을게요." ({date} = the 배당락 day and {x} =
// the filing's x, written exactly as rec.sdiv's: recDate, sdivText). Null when the line is not in the copy file.
export const sdivWaitLine = (e, today) => (C.rec.sdivWait ? fill(C.rec.sdivWait, { date: recDate(e.date, today), x: sdivText(e.x) }) : null);
// The same for a small 무상증자 e ({ date, x }, sdivWaitFor's kind "bonus"; wrong number 11, Jack, 2026-12-30, answer 18: "If 무상증자 has the
// same wait in 2.0, use the second version there"): rec.bonusWait "{date}부터 주가에는 무상증자(1주당 {x}주)가 미리 반영됐어요. 새 주식은 상장되면 주식 수에
// 넣을게요." ({date} = the 권리락 day and {x} = the filing's new shares per share held, written as rec.sdivWait's: recDate, sdivText). Null when the
// line is not in the copy file.
export const bonusWaitLine = (e, today) => (C.rec.bonusWait ? fill(C.rec.bonusWait, { date: recDate(e.date, today), x: sdivText(e.x) }) : null);
