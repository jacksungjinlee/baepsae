// ================= 2.0: the two lines until the DART re-read (src/repair.js says why) =================
// The PER/EPS line depends on corp.json: its top-level epsBasis and, per company, epsIn.b (repair.js epsFixNeeded). The
// whole app reads that one way: load.js resolveLoad calls setEpsBasis(corp) once per load (the way engine.setDataShape
// works), so a screen that only has a held stock (daily.jsx) knows it too. Until a file is loaded the line is on (a fix is
// never assumed). Pure; no Korean (src/copy/v2.js C.fix).
import { EPS_FIX_DATE, epsBasisLive, epsInFixed, epsTotalNci, epsChk, nioNa, perShort, epsTotalSide, isForeignIssuer, icrOff, warnEpsFixLate, epsNoticeOn, stmtCurOf, stmtNotWon, warnStmtCur, unitHeld, pxBad, pxBadFull, pxBadHides, spNo, spNoFull, spNoHides, pxAdj, pxAdjShows, pxAdjLines, PX_BAD_ALL } from "../repair.js";
import { kstDate } from "../data.js";
import { C } from "../copy/v2.js";

export { EPS_FIX_DATE, icrOff };

let live = false;
let fixed = new Set();        // codes whose epsIn.b is "o" or "s" (only read when live)
let notWon = new Set();       // codes whose statements are not in won (repair.js stmtNotWon): never the PER/EPS line
let units = new Set();        // codes whose numbers are blanked by the unit check (repair.js unitHeld, corp.json unitChk): never the PER/EPS line
let total = new Set();        // codes on total profit with minority shareholders (epsIn.b "t" · how total · nci true; only read when live)
let side = new Set();         // codes on total profit ("t") of any kind (only read when live; foreign issuers by their code)
let chk = new Set();          // codes on total profit because the owners' profit check blanked this year (epsIn.how "chk"; only read when live)
let na = new Set();           // codes whose PER · EPS · ROE that check blanked (corp.json nioMin.ok false, repair.js nioNa; only read when live)
let short = new Set();        // codes whose 사업보고서 covers under 12 months (corp.json perShort 1, repair.js perShort; only read when live)
let hidden = false;           // the example page (app-preview.html, fictional data): neither line (PR #89 review)
// corp: the loaded corp.json (null when it failed). now: ms (tests). preview: the example page (no lines, no warning).
export function setEpsBasis(corp, { now, preview = false } = {}) {
  hidden = !!preview;
  live = epsBasisLive(corp);
  fixed = new Set(live && Array.isArray(corp.companies) ? corp.companies.filter(epsInFixed).map((c) => c.t) : []);
  notWon = new Set(corp && Array.isArray(corp.companies) ? corp.companies.filter(stmtNotWon).map((c) => c.t) : []);
  units = new Set(corp && Array.isArray(corp.companies) ? corp.companies.filter(unitHeld).map((c) => c.t) : []);
  total = new Set(live && Array.isArray(corp.companies) ? corp.companies.filter(epsTotalNci).map((c) => c.t) : []);
  side = new Set(live && Array.isArray(corp.companies) ? corp.companies.filter(epsTotalSide).map((c) => c.t) : []);
  chk = new Set(live && Array.isArray(corp.companies) ? corp.companies.filter(epsChk).map((c) => c.t) : []);
  na = new Set(live && Array.isArray(corp.companies) ? corp.companies.filter(nioNa).map((c) => c.t) : []);
  short = new Set(live && Array.isArray(corp.companies) ? corp.companies.filter(perShort).map((c) => c.t) : []);
  if (!preview && corp) warnEpsFixLate(corp, kstDate(now == null ? Date.now() : now), "v2");
  return live;
}
export const epsBasisIsLive = () => live;
export const fixNotesHidden = () => hidden;
// The 이자보상배율 line for this corp.json row (repair.js icrOff), never on the example page.
export const icrOffShown = (co) => !hidden && icrOff(co);

// The PER/EPS line for a section showing one Korean stock's PER, EPS or a number from the same net income (ROE, the reverse
// DCF, 배당성향, 주가는 무엇으로 움직였나). s: the data.json row (or anything with t and cls). US and funds: never. After the
// re-read: only for companies still on total profit (epsIn.b "t" or no epsIn). Never for a company whose statements are not
// in won (stmtCur): its numbers are blanked and the currency line says why (repair.js epsFixNeeded, the old app's rule).
// After the re-read (Jack, 2026-11-08; repair.js epsFixNeeded): companies on total profit ("t") and foreign issuers lose the
// being-fixed line; those with no owners' line and minority shareholders (repair.js epsTotalNeeded) get the total-profit line in
// the same places instead. So this stays the one question each section asks ("does this stock get a line here?"), and
// epsLineKind(s) says which line.
const tSide = (t) => side.has(t) || isForeignIssuer(t);
// (2026-12-15, #262; repair.js epsChk) A company whose this-year owners' profit the pipeline's check blanked gets C.fix.nioChk in the
// total-profit line's places (Jack, 2026-12-16 E1). Should that text be missing, chkOn is false and the company is like any
// other "t" company (no line, the cards with no basis left out). Read at the time of asking, so the copy alone decides.
const chkOn = (t) => chk.has(t) && !!(C.fix && C.fix.nioChk);
// (2026-12-16, Jack E1) PER · EPS · ROE blanked by that check (repair.js nioNa): C.fix.nioNa in the same places, and where the three
// would show (cotabs ValueTab, pick receipts).
const naOn = (t) => na.has(t) && !!(C.fix && C.fix.nioNa);
// (2026-12-30, Jack's answer 4, line 4a; repair.js perShort) PER · EPS · ROE · 매출 · 매출 growth blanked because one 사업보고서 covers
// under 12 months: C.fix.perShort where they would show (once per screen, from perShortFor), never the being-fixed line.
const shortOn = (t) => short.has(t) && !!(C.fix && C.fix.perShort);
const hasLine = (t) => total.has(t) || chkOn(t) || naOn(t) || shortOn(t);
// (2026-12-30, #307 review B1) epsFixFor is false for a perShort company, so the EpsFixNote under a card built on the hidden profit (the
// reverse DCF, 직접 계산해 보기, 배당성향) doesn't say line 4a a second time; line 4a comes once per screen from perShortFor's places.
// Not covered (round 2 S-C, no stock today): if a marked company's kept receipt (epsInHeld) were on total profit or had no share count,
// the DCF and 계산 cards' no-numbers version (cotabs.jsx, why "basis", <EpsFixNote show />) would still say it twice. The line 4c follow-up
// hides those cards on these stocks.
export const epsFixFor = (s) => !hidden && !!s && s.cls === "kr" && !notWon.has(s.t) && !units.has(s.t) && !unitHeld(s)
  && !(live && (fixed.has(s.t) || (tSide(s.t) && !hasLine(s.t)))) && !(live && (short.has(s.t) || perShort(s)));
// "eps" (the being-fixed line) | "total" (after the marker, for that company) | "chk" (after the marker, the owners' profit check's
// line, only while C.fix.nioChk has text) | "na" (that check blanked PER · EPS · ROE: C.fix.nioNa) — which words EpsFixNote shows.
// "short": a perShort company (C.fix.perShort, line 4a), ahead of the others (its PER and EPS are blank, so no line about how they are made).
export const epsLineKind = (s) => (live && !!s && (shortOn(s.t) || (perShort(s) && !!(C.fix && C.fix.perShort))) ? "short" : live && !!s && total.has(s.t) ? "total" : live && !!s && chkOn(s.t) ? "chk"
  : live && !!s && naOn(s.t) ? "na" : "eps");
// A Korean stock whose PER · EPS · ROE the owners' profit check blanked, with its line to show (not on the example page).
export const nioNaFor = (s) => !hidden && live && !!s && s.cls === "kr" && naOn(s.t) && !notWon.has(s.t) && !units.has(s.t) && !unitHeld(s);
// A Korean stock whose 사업보고서 covers under 12 months, with line 4a to show (Jack, 2026-12-30, answer 4): corp.json perShort (read once
// per load, setEpsBasis) or its data.json row's. Not for statements not in won or the unit check (their own line says why), and not on
// the example page (fictional data never carries the mark; EpsFixNote, which shows the line, is off there).
export const perShortFor = (s) => !hidden && live && !!s && s.cls === "kr" && (short.has(s.t) || perShort(s)) && !!(C.fix && C.fix.perShort)
  && !notWon.has(s.t) && !units.has(s.t) && !unitHeld(s);
// The 기준 cards whose numbers it blanks (engine.js CARDS: 수익성 roe · 성장 g3).
export const PER_SHORT_CARDS = ["profit", "growth"];
// A section of 내 기준과 맞는 정도 shows line 4a when one of its rows is blank because of this. rows: company.cardRanks(...).rows.
export const perShortRowsBlank = (s, rows) => perShortFor(s) && (rows || []).some((r) => r && PER_SHORT_CARDS.includes(r.id) && r.blank);
// A card whose numbers are left out for lack of one basis (repair.js epsBase bad): after the marker, a "t" company without
// the total-profit line (or a foreign issuer) has no line to put in their place, so the card is left out (not a bare title).
export const epsBasisCardGone = (s) => live && !!s && tSide(s.t) && !hasLine(s.t);
// Same, for a section where several stocks show such numbers (any one that needs it is enough).
export const epsFixForAny = (rows) => Array.isArray(rows) && rows.some(epsFixFor);

// 공시 단위 확인 (Jack, 2026-11-13; repair.js unitHeld): a Korean stock whose statement numbers the pipeline blanked (data.json or
// corp.json unitChk). Decides where the line "공시 자료의 단위를 확인하고 있어서 이 숫자를 잠시 비워 두었어요." goes and which parts
// with no numbers are left out. s: the data.json row · co: its corp.json row (either may be missing). US stocks and funds: never.
export const unitHeldFor = (s, co) => !!s && s.cls === "kr" && (unitHeld(s) || unitHeld(co));
// The 기준 cards whose numbers the unit check blanks (engine.js CARDS: 가치 vz · 수익성 roe · 안정성 debt · 성장 g3).
export const UNIT_CARDS = ["value", "profit", "stable", "growth"];
// A section of 내 기준과 맞는 정도 shows the line when one of its rows is blank because of this. rows: company.cardRanks(...).rows.
export const unitRowsBlank = (s, co, rows) => unitHeldFor(s, co) && (rows || []).some((r) => r && UNIT_CARDS.includes(r.id) && r.blank);

// 과거 주가 기록 오류 (Jack, 2026-11-14; repair.js pxBad): a Korean stock whose price-history numbers the pipeline blanked
// (data.json or corp.json pxBad: 52주 최고 · 최저, 변동성, 베타, 수익률, 낙폭 and the 추세 · 저변동 scores). Decides where the line
// "과거 주가 기록 일부에 오류가 있어서 52주 범위와 출렁임·위험 숫자는 비워 두었어요." goes (once per screen: the company page header,
// where the 52주 bar would be) and which parts with no numbers are left out or held at "–" (the 출렁임 tile and card, 주가는
// 무엇으로 움직였나). s: the data.json row · co: its corp.json row (either may be missing). US stocks and funds: never.
// 2026-11-27 (Jack, answer 11): a stock whose numbers were blanked for a split no DART filing confirms (repair.js spNo) counts here too:
// the same numbers, the same places, with Jack's line for it (fixnote.jsx picks the line: spNoFor and its helpers below).
const pxOwnFor = (s, co) => !!s && s.cls === "kr" && (pxBad(s) || pxBad(co));
export const pxBadFor = (s, co) => pxOwnFor(s, co) || spNoFor(s, co);
// 2026-11-14 evening (Jack): which numbers were blanked (data.json pxBadF, else corp.json's): only those whose calculation window holds
// the bad day. Full = the 52주 range too (the full line in the header); otherwise each blanked number gets the short line in its place.
const pxRow = (s, co) => (pxBad(s) ? s : co);
export const pxBadFullFor = (s, co) => (pxOwnFor(s, co) && pxBadFull(pxRow(s, co))) || spNoFullFor(s, co);
export const pxBadPartFor = (s, co) => pxBadFor(s, co) && !pxBadFullFor(s, co);
export const pxBadHidesFor = (s, co, k) => (pxOwnFor(s, co) && pxBadHides(pxRow(s, co), k)) || spNoHidesFor(s, co, k);
// 공시로 확인하지 못한 분할 (Jack, 2026-11-27, answer 11; repair.js spNo): data.json spNo · spNoF, else corp.json's. Where a number is blanked for
// it, its line takes the place of the pxBad line (a stock with both marks: the split is the newer, more specific reason).
const spRow = (s, co) => (spNo(s) ? s : co);
export const spNoFor = (s, co) => !!s && s.cls === "kr" && (spNo(s) || spNo(co));
export const spNoFullFor = (s, co) => spNoFor(s, co) && spNoFull(spRow(s, co));
export const spNoHidesFor = (s, co, k) => spNoFor(s, co) && spNoHides(spRow(s, co), k);
// The mark's date (#186 follow-up; Jack, 2026-12-03, answer 9: a holding bought before it): the first day on the new count, "YYYY-MM-DD";
// "" when the stock is marked but the date cannot be read (spheld.js then counts every holding of it as bought before: the safe side);
// null when it is not marked.
const SP_DAY = /^\d{4}-\d{2}-\d{2}$/;
export const spNoDate = (s, co) => (spNoFor(s, co) ? (SP_DAY.test(spRow(s, co).spNo) ? spRow(s, co).spNo : "") : null);
// 내 기준과 맞는 정도: a 낮은 변동성 (lz) or 추세 (mz) row left blank by the mark, on a stock whose 52주 range shows (the short line under the
// rows). rows: company.cardRanks(...).rows.
export const PX_CARD_FIELD = { lowVol: "lz", trend: "mz" };
export const pxBadRowsBlank = (s, co, rows) => pxBadPartFor(s, co)
  && (rows || []).some((r) => r && r.blank && PX_CARD_FIELD[r.id] && pxBadHidesFor(s, co, PX_CARD_FIELD[r.id]));

// 과거 주가 병합 보정 (#182 switch-on, 2026-12-08; repair.js pxAdj): a Korean stock whose price history 뱁새 repaired for an old share-count
// event (data.json pxAdj · pxAdjF, else corp.json's). Its line goes once per screen that shows one of the repaired numbers (fixnote.jsx
// pxAdjTexts): the company page header on every tab, and the 두 종목 비교 column of that stock. keys: the fields that place shows (default:
// all of them, the company page). A number shown from either file counts (the page reads both). US stocks: never (the pipeline marks
// only Korean rows). Any marked Korean row gets it, a fund too: a repaired number always says why.
const adjRow = (s, co) => (pxAdj(s) ? s : co);
const pick = (row, keys) => Object.fromEntries(keys.map((k) => [k, row && typeof row === "object" ? row[k] : undefined]));
export const pxAdjFor = (s, co) => !!s && s.cls === "kr" && (pxAdj(s) || pxAdj(co));
export const pxAdjShownFor = (s, co, keys = PX_BAD_ALL) => pxAdjFor(s, co)
  && (pxAdjShows({ ...adjRow(s, co), ...pick(s, keys) }, keys) || pxAdjShows({ ...adjRow(s, co), ...pick(co, keys) }, keys));
// -> [{ kind, date }] the lines to say for it (repair.js pxAdjLines), or [] when it shows none of those numbers
export const pxAdjLinesFor = (s, co, keys = PX_BAD_ALL) => (pxAdjShownFor(s, co, keys) ? pxAdjLines(adjRow(s, co)) : []);

// The week's notice on 홈 and 포트폴리오 (repair.js epsNoticeOn): read from the load on screen (its corp.json), never on the
// example page. load: the load state · todayIso: today in KST.
export const epsNoticeShown = (load, todayIso) => !hidden && !!load && load.status === "ok" && !load.preview && epsNoticeOn(load.corp, todayIso);

// Statements not in won (repair.js stmtCurOf): the currency code for a Korean stock whose corp.json row carries stmtCur,
// else null (US stocks and funds never: their figures do not come from DART). s: the data.json row · co: its corp.json row.
// Statements not in won at all (repair.js stmtNotWon, readable code or not): what decides the hiding on the company page.
export const stmtNotWonFor = (s, co) => !!s && s.cls === "kr" && stmtNotWon(co);
export function stmtCurFor(s, co) {
  if (!s || s.cls !== "kr" || !co) return null;
  warnStmtCur(co, "v2");
  return stmtCurOf(co);
}

// A Korean company with no 사업보고서 at all in our data (Jack, 2026-11-14; say-why rows 15–17): its corp.json row has every
// 매출 · 영업이익 · 순이익 year blank AND no report year (corp.json fy and data.json fy both missing: new listings). Not a
// KONEX/K-GAAP filer with a report year (final review 2026-11-14: they did file a 사업보고서, DART just has no XBRL for it, and
// their tiles say "2024년 사업보고서 기준" — "공시된 재무제표가 아직 없어서" would be untrue there). Not 우선주 (DART lists only the common share;
// they get their own line in the 우선주 task), not foreign issuers (9xxxxx: statements in another currency), not statements not
// in won or the unit check (their own lines), not funds. Decides where "공시된 재무제표가 아직 없어서 계산할 수 없어요." goes.
const allBlank = (a) => !Array.isArray(a) || a.every((v) => v == null);
export function noStmtFor(s, co) {
  if (!s || s.cls !== "kr" || !co || s.etf === true || s.fund || typeof s.t !== "string" || !s.t.endsWith("0") || isForeignIssuer(s.t)) return false;
  if (stmtNotWon(co) || unitHeld(co) || unitHeld(s)) return false;
  if (co.fy != null || s.fy != null) return false;              // a report year: a 사업보고서 was filed
  return allBlank(co.rev) && allBlank(co.op) && allBlank(co.ni);
}
