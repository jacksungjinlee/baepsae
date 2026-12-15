// ================= 2.0: US companies whose statements are not in dollars (Jack, 2026-11-12) =================
// data.json fcur (fetch_data.py apply_us_info): the ISO code of Yahoo's financialCurrency for a US-listed company whose
// financial statements are not in dollars (TSMC "TWD", Kaspi.kz "KZT", Ericsson "SEK" ...). Yahoo's PBR and PER for such a
// company can divide the dollar price by a home-currency amount (Kaspi.kz PBR 0.01, Ericsson 0.35, TSMC 78.88 on
// 2026-11-12), so the pipeline blanks every number that may do so: per, pbr, dy (FCUR_FIELDS), and the 가치 score vz built
// from pbr. Every 2.0 reader already treats a blank as missing (never 0, never ranked: engine.cardRaw · percentileScores ·
// screen). This module only says which stocks lost numbers this way and gives the currency's Korean name for the reason
// line "주가는 달러, 재무제표는 {currency} 기준이라 이 숫자는 계산하지 않았어요." (src/copy/v2.js co.fcur; the names are
// co.curName, the one map from ISO code to Korean name). Pure, no React, no Korean. Unit tests: tests/test_us_fcur_app.py.
// A code with no Korean name (not in the map, or its name still waits for Jack): no line at all, never the raw code; the
// numbers stay blank, and the console names the code once.
import { num } from "./engine.js";
import { FUND_BOOK, fundRow } from "../repair.js";

export const FCUR_FIELDS = ["per", "pbr", "dy"];
// The 기준 cards that read a blanked number (engine.js CARDS): 가치 (vz, from pbr) and 배당 (US: dy).
export const FCUR_CARDS = ["value", "div"];
const ISO = /^[A-Z]{3}$/;

// The statement currency of a US company whose statements are not in dollars, else null. Korean stocks and funds never
// (their figures do not come from Yahoo; Korean statements not in won are corp.json stmtCur, src/v2/fix.js).
export function fcurOf(s) {
  if (!s || s.cls !== "us") return null;
  const c = s.fcur;
  return typeof c === "string" && ISO.test(c) && c !== "USD" ? c : null;
}

// ---------------- #181 switch-on (Jack, 2026-11-27: "#181: yes"; the pipeline's switch validate_data.US_FCUR_TOT_ON) ----------------
// data.json fcurTot (fetch_data.us_fcur_totals_step): the numbers of FCUR_FIELDS the pipeline put back for this company, computed from
// whole-company totals (PER = market value ÷ the last four quarters' net income, PBR = market value ÷ the latest quarter's equity,
// both converted at the exchange rate of the US close; the yield is Yahoo's, checked against the dividends actually paid), checked
// by the gate against data.json usFcurTot (validate_data.us_fcur_tot_ok). Only a number that is there counts (never 0 or below).
// The PER and PBR are converted numbers: wherever one shows, the line co.fcurTot ("재무제표가 {currency} 기준이라 {md} 환율을 적용해
// 미국 달러로 바꿔 계산했어요.", Jack 2026-12-03, answer 6) sits under it once per section, in the places of the #114 line. The yield is
// dollars ÷ dollars and Yahoo's own figure, so it takes no line. While co.fcurTot is missing the app never sees these numbers at all
// (src/repair.js fcurTotStrip, from src/v2/load.js): no converted number without its line.
export const FCUR_TOT_CONV = ["per", "pbr"];
export function fcurTotOf(s) {
  if (!fcurOf(s) || !Array.isArray(s.fcurTot)) return [];
  return FCUR_FIELDS.filter((k) => s.fcurTot.includes(k) && num(s[k]) != null && num(s[k]) > 0);
}
// data.json fcurNi (Jack, 2026-11-27, the Sony case): the PER was left blank because the company's two net-income figures disagree
// (Sony: the four quarters include the Sony Financial spin-off's discontinued operations, Yahoo's other figure and PER do not).
// The PER shows "–" with Jack's line co.fcurNi ("자료의 숫자가 회사 전체 재무제표와 맞지 않아서 비워 두었어요.") instead of the
// currency line, in the same places.
export const fcurNiOf = (s) => !!fcurOf(s) && s.fcurNi === true && num(s.per) == null;

// Does this stock carry one of the blanked numbers anyway? (The pipeline and the gate make sure it does not; a stock that
// did would show it, so the screens never put the reason line next to a number.) A 0% yield is not one: it means "no
// dividend" in any currency (the pipeline keeps it only when its switch US_FCUR_KEEP_ZERO_DY says so, and the gate agrees).
// Nor is a number the pipeline put back from whole-company totals (fcurTot, above).
export const fcurLeftover = (s) => !!fcurOf(s) && FCUR_FIELDS.some((k) => num(s[k]) != null && !(k === "dy" && s[k] === 0) && !fcurTotOf(s).includes(k));
// Each number on its own (2026-11-27): was this one blanked because the statements are not in dollars (#114)? Then it shows as "–"
// under its label with the currency line under it. Not when it is there (put back or 0%), and not the Sony case's PER (fcurNiOf).
export const fcurBlankOf = (s, k) => !!fcurOf(s) && !fcurLeftover(s) && num(s[k]) == null && !(k === "per" && fcurNiOf(s));
// The screens' one question (#114 review: keyed on the data, never on whether the reason line has words): were this stock's
// PER and PBR blanked because its statements are not in dollars? Then its PBR · PER show as "–" under their labels, with no
// date line or 자세히 link for them, and the reason line right under them when the currency has a Korean name. (#114's shape: both
// of them. With the switch on, one can be back while the other is not: the screens then ask fcurBlankOf for each.)
export const fcurBlank = (s) => fcurBlankOf(s, "pbr") && fcurBlankOf(s, "per");
// The same for the dividend yield: blanked (no 0% kept), so 배당수익률 shows "–" with the line under it.
export const fcurDyBlank = (s) => fcurBlankOf(s, "dy");

const warned = new Set();
// The Korean name of an ISO code from names (the copy's co.curName), else null with one console warning per code.
export function curNameOf(code, names) {
  if (typeof code !== "string" || !code) return null;
  const n = names && typeof names === "object" && Object.prototype.hasOwnProperty.call(names, code) ? names[code] : null;
  if (typeof n === "string" && n.trim()) return n;
  if (!warned.has(code)) {
    warned.add(code);
    console.warn(`[v2] statement currency ${code}: no Korean name in src/copy/v2.js co.curName (missing or waiting for approval), `
      + "so the reason line is left out; PER, PBR and the dividend yield stay blank");
  }
  return null;
}

// The reason line for this stock, or null: line = the copy's co.fcur ("…{currency}…"), names = co.curName.
// Never beside a number: a stock that still carries one of FCUR_FIELDS gets no line (and a console warning).
const leftWarned = new Set();
export function fcurText(s, line, names) {
  const code = fcurOf(s);
  if (!code || typeof line !== "string" || !line.includes("{currency}")) return null;
  if (fcurLeftover(s)) {
    if (!leftWarned.has(s.t)) {
      leftWarned.add(s.t);
      console.warn(`[v2] ${s.t}: statements in ${code} but the data still has ${FCUR_FIELDS.filter((k) => num(s[k]) != null).join(", ")}; no reason line`);
    }
    return null;
  }
  const name = curNameOf(code, names);
  return name ? line.split("{currency}").join(name) : null;
}

// A section of 내 기준과 맞는 정도 shows the line when one of its rows is blank because of this (a 가치 or 배당 row, no rank).
// rows: company.cardRanks(...).rows (or the ones on screen). 2026-11-27: the 가치 row's number is the PBR, the 배당 row's the yield,
// each blanked this way (fcurBlankOf) — a row ranked by a number put back is not blank.
export const fcurRowsBlank = (s, rows) => !!fcurOf(s) && (rows || []).some((r) => r && FCUR_CARDS.includes(r.id) && r.blank
  && fcurBlankOf(s, r.id === "value" ? "pbr" : "dy"));

// The converted-number line (#181 switch-on) for this stock, or null: line = the copy's co.fcurTot ("…{currency}…{md}…", Jack
// 2026-12-03; null before), names = co.curName, md = the US close date the price and the rate are from ("11월 20일"), fields = the numbers this
// section shows (default PER and PBR). Only when one of them is a converted number (fcurTotOf ∩ FCUR_TOT_CONV); never without the
// currency's Korean name or the date (no line with an empty slot or a raw code).
export function fcurTotText(s, line, names, md, fields = FCUR_TOT_CONV) {
  const code = fcurOf(s);
  if (!code || typeof line !== "string" || !line.includes("{currency}") || !line.includes("{md}") || typeof md !== "string" || !md) return null;
  if (!fcurTotOf(s).some((k) => FCUR_TOT_CONV.includes(k) && (fields || FCUR_TOT_CONV).includes(k))) return null;
  const name = curNameOf(code, names);
  return name ? line.split("{currency}").join(name).split("{md}").join(md) : null;
}
// 내 기준과 맞는 정도: its 가치 row is ranked by a converted PBR (the pipeline's vz from it) -> the converted line once under the rows.
export const fcurTotRowsShown = (s, rows) => fcurTotOf(s).includes("pbr") && (rows || []).some((r) => r && r.id === "value" && !r.blank);

// ---------------- PBR that rounds to 0.00 (Jack, 2026-11-13) ----------------
// data.json pbrZero (fetch_data.py us_info_cuts): Yahoo's PBR for a US stock rounds to 0.00 (BRK-B 0.0011: share classes, not a
// currency), so the pipeline blanks it and the 가치 score. Never for a currency stock (its own line already says why). The screens
// show PBR "–" with the line "자료상 PBR이 0에 가깝게 나와서 확인하는 동안 비워 두었어요." (copy co.pbrZero) right under it, the same
// places as the currency line; PER and the yield are untouched.
export const pbrZeroOf = (s) => !!s && s.cls === "us" && s.pbrZero === true && !fcurOf(s) && num(s.pbr) == null;
export const pbrZeroRowsBlank = (s, rows) => pbrZeroOf(s) && (rows || []).some((r) => r && r.id === "value" && r.blank);

// ---------------- foreign companies' numbers that do not match the company's own totals (Jack, 2026-11-14) ----------------
// data.json fgnCut (fetch_data.py us_foreign_check): {per | pbr | dy: "mismatch" | "currency"} on a US-listed foreign company
// (ADR or foreign ordinary share) whose Yahoo PER, PBR or dividend yield did not agree with market cap ÷ net income, that × ROE,
// or the dividends actually paid (mismatch: BP's PBR 7.62 counts one ADR as one of its 6 ordinary shares), or whose statement
// currency Yahoo did not confirm (currency). The pipeline blanked those numbers (and the 가치 score with PBR). The screens show
// each blanked one as "–" under its label with the line "자료의 숫자가 회사 전체 재무제표와 맞지 않아서 비워 두었어요." (copy
// co.fgnCut, both reasons: the currency line needs a currency name) right under it, the same places as the currency line.
// Never for a currency stock (its own line says why) and never beside a number: a field still carrying a value is not listed.
export const FGN_FIELDS = ["per", "pbr", "dy"];
// data.json splCut (2026-11-24, fetch_data.py us_split_check): the same comparison, kinds and lines on a US company within 30 days of a
// stock split (SNDK's PER 0.1 after its 8:1 split: Yahoo's trailing EPS read 923.7, about 54 times the company's own figure). Its own
// field because the gate's foreign-company row accepts fgnCut on foreign companies only; the screens read both marks alike (fgnCut first
// where a stock carried both).
const markOk = (m) => !!m && typeof m === "object" && !Array.isArray(m);
function fgnMarks(s) {
  const a = markOk(s.fgnCut) ? s.fgnCut : null, b = markOk(s.splCut) ? s.splCut : null;
  return a && b ? { ...b, ...a } : a || b;
}
// A split company's kinds where nothing was compared (#188 review 1, N1): "currency" (statements not confirmed in dollars) and "norecord"
// (no dividend record or price for the yield) take the approved can't-compare line co.fgnNoCmp, not co.fgnCut ("…맞지 않아서" would be
// untrue). A foreign company's fgnCut keeps its approved lines as they are.
const SPL_NOCMP = ["currency", "norecord"];
// The kind whose line shows under field k (undefined when none).
export const fgnKindOf = (s, k) => {
  if (!s) return undefined;
  const a = markOk(s.fgnCut) ? s.fgnCut[k] : undefined;
  if (a) return a;
  const b = markOk(s.splCut) ? s.splCut[k] : undefined;
  return SPL_NOCMP.includes(b) ? FGN_OWN : b;
};
export function fgnCutOf(s) {
  if (!s || s.cls !== "us" || fcurOf(s)) return [];
  const m = fgnMarks(s);
  if (!m) return [];
  return FGN_FIELDS.filter((k) => typeof m[k] === "string" && m[k] && num(s[k]) == null);
}
export const fgnBlank = (s, k) => fgnCutOf(s).includes(k);
// The kind of each blanked number (2026-11-14 Q5 review): "mismatch" (compared, did not agree), "currency" (statements not confirmed in
// dollars), "norecord" (the yield, when the dividend record or the price could not be read), "nocompare" (a PER or PBR the company's own
// figures cannot check: a loss, no ROE) — all take the approved line co.fgnCut today. "nocompare-own" is written only when the pipeline's
// switch (validate_data.US_FGN_NOCMP) is "own": those take the design chat's own line co.fgnNoCmp, and no line while that copy is missing
// (a plain "–"; a test asks for the copy whenever the switch is "own"). The app follows the kind in the data, not the switch itself.
export const FGN_OWN = "nocompare-own";
export const fgnOwnOf = (s, fields) => fgnCutOf(s).filter((k) => (!fields || fields.includes(k)) && fgnKindOf(s, k) === FGN_OWN);
// "stopped" (Jack, 2026-11-15): the pipeline's check stopped that day, so the number was blanked unchecked — co.fgnStopped.
export const FGN_STOPPED = "stopped";
// The copy key of the line under each kind; the order is the order the lines stand in when one section has several kinds.
export const FGN_LINE_KEYS = [["fgnCut", (k) => k !== FGN_OWN && k !== FGN_STOPPED], ["fgnNoCmp", (k) => k === FGN_OWN],
  ["fgnStopped", (k) => k === FGN_STOPPED]];
// A section of 내 기준과 맞는 정도 shows the line when its 가치 row (from PBR) or 배당 row (US: the yield) is blank because of this.
export const fgnRowsBlank = (s, rows) => (rows || []).some((r) => r && r.blank
  && ((r.id === "value" && fgnBlank(s, "pbr")) || (r.id === "div" && fgnBlank(s, "dy"))));

// ---------------- ETF and fund PBR (Jack, 2026-11-27, answer 12: "Yes, hide them") ----------------
// A fund has no book value in the company sense: Yahoo's fund-level PBR (SPY 1.70 against a real P/B of about 5, SOXX 0.32) and the
// 가치 score vz made from it (SOXX · TLT 100) mislead. The pipeline blanks both on every fund row (fetch_data.fund_book_blank, record
// data.json fundPb; the gate warns if one is left: validate_data.check_fund_book), and the loader drops them too (fundBookOff, from
// load.js resolveLoad), so a file published before that change, still on the site until the next publish, shows none either. A fund
// is validate_data.factor_fund's row, the same as engine.isStockLike's "not a company": etf true, or fund (src/repair.js fundRow,
// shared with the old app).
export { FUND_BOOK, fundRow };
// The line "ETF는 회사가 아니어서 PBR과 가치 점수를 계산하지 않아요." (copy co.fundPbr) goes where such a PBR stood: US funds (cls "us",
// 379800 included), the ones Yahoo gives a PBR. Korean funds never had one (KRX and DART give them none), so their PBR keeps the display
// it had; the line would be untrue for the listed infrastructure funds and KRX 금현물, which are not ETFs. Never beside a number.
export const fundPbrOf = (s) => fundRow(s) && s.cls === "us" && num(s.pbr) == null;
// Jack, 2026-12-15 (answer 17): the listed infrastructure funds and KRX 금현물 are not companies, so they have no PER or PBR. Their only
// PER/PBR slot is 두 종목 비교's PBR cell (no company page, no PER row there): "–" with his line (copy co.infraPbr). Exactly these codes,
// kept equal by tests/test_say_why_g2.py to fetch_data.py: KR_LISTED_FUNDS whose name is an 인프라 fund (088980 맥쿼리인프라, 415640
// KB발해인프라) and GOLD_SPOT (04020000). Not 094800 맵스리얼티, a real-estate fund: the line would not be true; its cell stays as it was.
export const INFRA_GOLD = new Set(["088980", "415640", "04020000"]);
export const infraPbrOf = (s) => !!s && INFRA_GOLD.has(String(s.t)) && num(s.pbr) == null;
// Drops pbr and vz from every fund row of a stocks list, in place (the rows are data.json's own objects). -> the codes that had one
// (tests; load.js names them in the console).
export function fundBookOff(stocks) {
  const out = [];
  for (const s of Array.isArray(stocks) ? stocks : []) {
    if (!fundRow(s) || !FUND_BOOK.some((k) => s[k] != null)) continue;
    for (const k of FUND_BOOK) delete s[k];
    out.push(String(s.t));
  }
  return out;
}
