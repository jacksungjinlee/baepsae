// ================= The 기록 sheet's split lines (v19.6a Appendix 1; 무상증자 since #205, Jack 2026-12-03 answer 8) =================
// One line per split that changed a record of the stock (lots.splitsFor), above the stock's records (records.jsx).
// data.json `splits` rows all have one shape, [code, date, ratio], so a Korean 무상증자 row (#205: [code, 권리락 day, r], r = 1 + the
// new shares per share held) looks like a split. It is told apart by its receipt in data.json splitsKr.rows (kind "bonus", the same
// stock, date and ratio) and gets rec.bonus, never rec.split: "…1주가 {r}주로 나뉘었어요" is not true for a 무상증자 (no share is
// split; the company issues new shares). Every other row keeps rec.split (r > 1) or rec.merge (r < 1), as before.
// 12c (2026-12-14, Jack 12-13 "12c yes, after b"): a Korean 주식배당 row ([code, 배당락 day, 1 + x], x = the filing's new shares per share)
// is told apart the same way, by its receipt (kind "sdiv"), and never gets rec.split or rec.bonus (neither is true for a 주식배당). Its own
// line is rec.sdiv (asked as question 8a of the 12-14 update; it ships only after Jack's yes), with {x} the filing's 1주당 배당주식수
// exactly as filed (sdivText, never rounded).
// Pure, no React and no Korean (the words are in src/copy/v2.js). Unit tests: tests/test_kr_bonus_on.py, tests/test_kr_sdiv.py (through Node).
import { C, fill, recDate } from "./format.js";

const isNum = (x) => typeof x === "number" && Number.isFinite(x);
const DAY = /^\d{4}-\d{2}-\d{2}$/;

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
export function bonusRows(data) {
  const info = data && data.splitsKr && typeof data.splitsKr === "object" && !Array.isArray(data.splitsKr) ? data.splitsKr : null;
  const rows = info && Array.isArray(info.rows) ? info.rows : [];
  return rows.filter((x) => Array.isArray(x) && x.length >= 4 && x[3] === "bonus" && typeof x[0] === "string" && x[0] && typeof x[1] === "string"
    && DAY.test(x[1]) && isNum(x[2]) && x[2] > 1).map((x) => ({ t: x[0], date: x[1], r: x[2] }));
}

// Is split s ({ date, r }) of stock t a 무상증자 row (a bonus receipt of the same stock, date and ratio)?
export const isBonus = (bonus, t, s) => !!s && (bonus || []).some((b) => b.t === t && b.date === s.date && Math.abs(b.r - s.r) < 1e-9 * Math.max(1, b.r));

// data.json splitsKr.rows receipts of a 주식배당 (12c): [{ t, date, r, x }], the shape of bonusRows (kind "sdiv") plus x, the filing's
// 1주당 배당주식수 as the receipt carries it (its 7th cell's x, e.g. 0.0644504 or 0.03552017938, where r was rounded to 1.035520179) when it
// is the row's ratio (|1 + x − r| ≤ 1e-9 · r, the gate's own check, validate_data.kr_sdiv_receipt_ok); otherwise r − 1.
export function sdivRows(data) {
  const info = data && data.splitsKr && typeof data.splitsKr === "object" && !Array.isArray(data.splitsKr) ? data.splitsKr : null;
  const rows = info && Array.isArray(info.rows) ? info.rows : [];
  return rows.filter((x) => Array.isArray(x) && x.length >= 4 && x[3] === "sdiv" && typeof x[0] === "string" && x[0] && typeof x[1] === "string"
    && DAY.test(x[1]) && isNum(x[2]) && x[2] > 1).map((x) => {
    const c = x[6] && typeof x[6] === "object" && !Array.isArray(x[6]) ? x[6] : null;
    const filed = c && isNum(c.x) && c.x > 0 && c.x <= 1 && Math.abs(1 + c.x - x[2]) <= 1e-9 * x[2] ? c.x : null;
    return { t: x[0], date: x[1], r: x[2], x: filed != null ? filed : x[2] - 1 };
  });
}

// A 주식배당's {x} exactly as filed (12c, the line asked as question 8a says "1주당 {x}주", so it must be the filing's number, not a rounding
// of it): every decimal up to 12, no trailing zeros, so float noise in r − 1 never shows ("0.05", "0.025", "0.0644504", "0.3").
// Not ratioText (exact since #257, but cut at RATIO_PLACES = 10 decimals): a filed x can have more, e.g. 명문제약 2016's 0.03552017938, which
// ratioText would read "0.0355201794"; and the row's own r is rounded (1.035520179), so r − 1 is not the filed number either.
export const sdivText = (x) => Number(x).toLocaleString("ko-KR", { maximumFractionDigits: 12 });

// Is split s of stock t a 주식배당 row (an sdiv receipt of the same stock, date and ratio)? Same test as isBonus.
export const isSdiv = isBonus;

// The line for split s of stock t, or null for none. bonus: bonusRows(data.json) · today: KST ("YYYY-MM-DD"), for the date's form
// (recDate) · sdiv: sdivRows(data.json) (12c).
//   주식배당  rec.sdiv ({x} = the filing's x, sdivText); checked first, as a row can't be both (no line if rec.sdiv were ever null)
//   무상증자  rec.bonus: "{date} 무상증자로 1주당 {x}주를 더 받았어요. …" ({x} = r − 1: 0.3 for ×1.3, 1 for ×2, 0.025 for ×1.025)
//   split     rec.split ({r} = r: 1.025 for ×1.025) · merge rec.merge ({r} = 1 / r: 3 for ×1/3, 1.125 for ×8/9) — these three through ratioText
export function splitLine(s, t, bonus, today, sdiv) {
  const date = recDate(s.date, today);
  const sd = (sdiv || []).find((b) => isSdiv([b], t, s));
  if (sd) return C.rec.sdiv ? fill(C.rec.sdiv, { date, x: sdivText(sd.x) }) : null;
  if (isBonus(bonus, t, s)) return fill(C.rec.bonus, { date, x: ratioText(s.r - 1) });
  return s.r >= 1 ? fill(C.rec.split, { date, r: ratioText(s.r) }) : fill(C.rec.merge, { date, r: ratioText(1 / s.r) });
}
