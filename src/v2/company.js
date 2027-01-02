// ================= 2.0 company page (v19.1a, docs/tasks/v19.1-company-page.md Parts A-F) =================
// Pure functions, no React and no Korean text: the screens (src/v2/company.jsx, cotabs.jsx) turn the codes returned
// here into copy from src/copy/v2.js. Unit tests: tests/test_v2_company.py (run through Node).
//
// Every tile phrase is chosen by a fixed rule from the same numbers the tile shows (Part B), never by free text:
//   rule "na" = an input is missing ("판단할 자료가 없어요"), never a guess.
// "업종" is the `ind` group (hasGroup: never "other" / "etc" / missing) inside the same market, as 왜 움직였나 uses.
// Units: corp.json op / ni / rev are 억원; KR prices are 원; US prices are $ (data.json units).
import { num, hasGroup, universe, inUniverse, companyCount, isStockLike, CARDS, NA, cardRaw, percentileScores, growthBasis, dividendStreak, dpsAgrees, okDy,
  krDivYield, DY_MAX, KR_DIV_TREND, SPLIT_GUARD, splitGuarded, krYieldToday, exactData, krDivHistory, krDivState, divStOf, betaBand,
  divShareChanged, divNcYear, divTwoYears, isPreferred, noTradeOf, BETA_SE_MAX, isFin, usDebtRule, krDivYear } from "./engine.js";
import { noStmtFor, stmtNotWonFor, unitHeldFor } from "./fix.js";
import { fcurBlankOf, pbrZeroOf, fgnBlank } from "./fcur.js";
import { STALE_DAYS, samePublish } from "../data.js";
import { GROUP_MIN } from "./track.js";
import { DCF, reverseDcf } from "./dcf.js";
import { okCode } from "./routes.js";
import { epsBase, epsNiSeries, epsInOf, perShort, pxAdjFull, nioYear, nioNa, krPerEnds, krPeriods, samePeriods } from "../repair.js";
import { SMALL_YIELD } from "./smallcfg.js";

export { DCF, dcfPerShare, reverseDcf, okAssume } from "./dcf.js";

// ---------------- thresholds (Part B; the old app's where it says so) ----------------
export const EARN_US_BAND = 3;                 // US: g3 >= 3 -> up, <= -3 -> down, else flat
export const VALUE_CHEAP = 0.8, VALUE_DEAR = 1.25, VALUE_MIN = 5;   // PBR vs the industry median; at least 5 with a PBR
export const BETA_BIG = 1.15, BETA_SMALL = 0.85;                    // the old app's 출렁임 thresholds (corp.jsx volTxt)
export const DIV_SAME = 0.03;                  // a raise within 3% reads 비슷하게 (the old app's dpsTrend band)
export const GROWTH_SAME = 1;                  // 실적 tab: within 1%p of the industry median reads 비슷하게
export const DISC_DAYS = 90;                   // fetch_data.py DISC_DAYS: disc.json keeps 90 days of insider reports
export const MILLION = 1000000;
const EPS = 1e-9;

export const round = (v, d = 0) => { const k = Math.pow(10, d); return Math.round(v * k) / k; };
export function median(vals) {
  const a = vals.filter((v) => typeof v === "number" && Number.isFinite(v)).sort((x, y) => x - y);
  if (!a.length) return null;
  const m = Math.floor(a.length / 2);
  return a.length % 2 ? a[m] : (a[m - 1] + a[m]) / 2;
}

// The company of a route code: a Korean or US company share in today's data (funds are not companies). null = not found.
// #224 review B1 (2026-12-08): the company page says the repaired-history line (fixnote.jsx PxAdjNote, every tab), so it reads a stock
// whose price history 뱁새 repaired with its repaired numbers back (repair.js pxAdjFull; load.js took them out for every other screen).
export function findCompany(load, code) {
  if (!load || load.status !== "ok" || !okCode(code)) return null;
  const s = load.byT.get(code);
  return s && isStockLike(s) ? pxAdjFull(s) : null;
}

// The stock's industry group in its own market (the stocks that can be ranked), memoised per loaded stock list.
const groupMemo = new WeakMap();
export function groupOf(stocks, s) {
  if (!s || !hasGroup(s) || (s.cls !== "kr" && s.cls !== "us") || !Array.isArray(stocks)) return [];
  let m = groupMemo.get(stocks);
  if (!m) { m = new Map(); groupMemo.set(stocks, m); }
  const key = s.cls + "|" + s.ind;
  if (!m.has(key)) m.set(key, universe(stocks, s.cls).filter((x) => hasGroup(x) && x.ind === s.ind));
  return m.get(key);
}

// ---------------- 실적 tile ----------------
// KR: operating profit [this year, last year, two years ago] (corp.json op, 억원). A loss this year comes first (적자예요),
// then up twice / down twice, else mixed. Number: the 2-year change when the base year was a profit, else this year's
// amount (a % change from a loss, or into one, means nothing). Any year missing -> na.
export function earnKr(co) {
  const op = co && Array.isArray(co.op) ? [0, 1, 2].map((i) => num(co.op[i])) : [null, null, null];
  if (op.some((x) => x == null)) return { rule: "na", op };
  const [a, b, c] = op;
  const rule = a < 0 ? "loss" : a > b && b > c ? "up" : a < b && b < c ? "down" : "mixed";
  const pct = rule !== "loss" && c > 0 ? (a / c - 1) * 100 : null;
  return { rule, op, pct, amount: pct == null ? a : null, fy: num(co.fy) };
}

// say-why 47 (Jack, 2026-12-13): the 실적 tile shows the amount (opAmount) instead of the 2-year change because two years ago was
// an operating loss, while this year is not one (rule "loss" says so itself, and a zero two years ago is not a loss). r: earnKr.
export const opLossAgoOf = (r) => !!r && r.rule !== "na" && r.rule !== "loss" && r.pct == null && Array.isArray(r.op) && num(r.op[2]) != null && r.op[2] < 0;

// say-why 43 (Jack, 2026-12-13): the header's 52주 bar is not drawn because the record is too short: a price, but no 52-week low
// and high, or the two equal (a listing's first day). Not for a stock with no trade on the price date (engine.noTradeOf: its
// "거래 없음" line is there, and a year without trades leaves a flat range for another reason than a short record). A stock the
// pipeline marked (pxBad · spNo: fix.pxBadFor) never gets it either: company.jsx Header checks that (and shows the full line first).
export function rangeShortOf(s) {
  if (!s || typeof s.price !== "number" || !Number.isFinite(s.price)) return false;
  if (typeof s.lo === "number" && typeof s.hi === "number" && s.hi > s.lo) return false;
  return !noTradeOf(s);
}

// US until v19.2: g3 is Yahoo revenueGrowth (the latest quarter vs the same quarter a year ago, fetch_data.py
// apply_us_info). Shown only with the label that says so (co.tiles.usGrowth, Jack 2026-11-05; cofmt.usGrowthText).
// Never compared with a Korean figure.
export function earnUs(s) {
  const g = num(s && s.g3);
  if (g == null) return { rule: "na" };
  return { rule: g >= EARN_US_BAND ? "up" : g <= -EARN_US_BAND ? "down" : "flat", g };
}

// Jack's 12-17 answers, question 6: the US 실적 tab shows 영업이익률 and ROE from Yahoo (fetch_data.apply_us_info). A figure Yahoo sent
// no value for at all is listed by the daily run in data.json yNo (never one it dropped as out of range, nor a 0 % 영업이익률 with no
// revenue: those are blank for another reason, and get no line). -> the names to put in his line 「{names} 자료를 받지 못해 비워
// 두었어요.」, in the order ROE · 영업이익률 (US_YNO_SHOWN): a figure that is blank on the tab and listed in yNo. Never for a company whose
// statements are not in dollars (data.json fcur: its own line on the tabs that need it), never a ROE whose equity is below 0 (qeq: Yahoo
// sends no ROE then, so "받지 못해" would not be the reason), never an ETF or fund. 차입금 비율 is not on the tab, so it is never named.
// fields: the figures a screen shows (default the 실적 tab's two). 차입금 비율 (debt) keeps the same equity rule as ROE: a ratio over equity,
// which Yahoo leaves out when the equity is below 0, so "받지 못해" would not be the reason then either (usDebtNoOf).
export const US_YNO_SHOWN = ["roe", "opm"];
const OVER_EQUITY = ["roe", "debt"];
export function usYahooNoOf(s, fields = US_YNO_SHOWN) {
  if (!s || s.cls !== "us" || !isStockLike(s) || !Array.isArray(s.yNo) || s.fcur) return [];
  return fields.filter((k) => s.yNo.includes(k) && num(s[k]) == null && !(OVER_EQUITY.includes(k) && num(s.qeq) < 0));
}
// Jack's 12-23 answers, question 4: the same line 「{names} 자료를 받지 못해 비워 두었어요.」 (names: 차입금 비율) where the US debt figure
// (data.json debt, Yahoo debtToEquity) is blank because Yahoo sent no value for it: 포트폴리오 만들기's 후보 receipts (pick.jsx Receipts, in
// the 차입금 비율 row's place) and the 8-card sheet (company.jsx Fit, under its rows when its 재무 안정 row reads "–"). Only where that is the
// true reason (usYahooNoOf on "debt": listed in yNo, still blank; never with fcur, never with equity below 0) and never for a financial
// company (engine.isFin): its 재무 안정 is 해당 없음 whatever its debt figure, so a missing one is not why nothing is shown. A figure
// 뱁새 dropped itself (Yahoo's value at 0, 2,000 or more, or below 0: fetch_data.apply_us_info) is not in yNo, so it gets no line.
// 종목 순위's 재무 안정 list is not one of these places: a company without the figure is left off that list, so nothing on it is blank.
// #291 review: only on a file whose debt marks follow the 12-24 rule (data.json usYNoDebt, engine.usDebtRule): a file written before
// it may mark a company with no debt at all (Yahoo leaves the ratio out then), so there no company gets the line.
export const usDebtNoOf = (s) => !!s && usDebtRule() && !isFin(s) && usYahooNoOf(s, ["debt"]).length > 0;
// The 8-card sheet: its 재무 안정 row (company.cardRanks rows) is "–" because of this. A company outside the ranked list (the market's
// engine universe, the list cardRanks ranks in) reads "–" on every row for that other reason, so it gets no line. stocks: data.json stocks.
export const usDebtRowsBlank = (s, rows, stocks) => usDebtNoOf(s) && Array.isArray(stocks) && marketList(stocks, s.cls).some((x) => x.t === s.t)
  && (rows || []).some((r) => r && r.id === "stable" && r.blank === true);
// Jack, 2026-12-30 (his answer 1, line 10b: "so DVA never shows a bare –"): a US company share whose equity is below zero has its 차입금
// 비율 (data.json debt, Yahoo debtToEquity: debt ÷ equity) left blank by the daily run, with its ROE and PBR (fetch_data.us_neg_eq_blank,
// validate_data.US_NEG_EQ_ALSO). Decided from the data, by the daily run's own rule (validate_data.us_neg_eq_of): latest-quarter common
// equity (data.json qeq) a finite number below 0, and no Yahoo PBR above 0 (a PBR above 0 means Yahoo's newer book is positive: HPQ on
// 12-22, #289 review B1; that row is left alone). Only where the figure is blank (a file from before that run that still carries one shows
// it, with no line), never a financial company (engine.isFin: its 재무 안정 is 해당 없음 whatever its debt), never an ETF, a fund or a
// Korean stock. Never with the question-4 line: that one is never for equity below zero (usYahooNoOf). -> true when Jack's line 10b
// 「주주 몫의 순자산이 마이너스라 차입금 비율을 계산하지 않았어요.」 (co.tiles.debtNeg) is the reason for that blank.
export const usDebtNegEqOf = (s) => !!s && s.cls === "us" && isStockLike(s) && !isFin(s) && num(s.qeq) != null && num(s.qeq) < 0
  && !(num(s.pbr) > 0) && num(s.debt) == null;
// The 8-card sheet, as usDebtRowsBlank: its 재무 안정 row is "–" because of this (and the company is in the market's ranked list).
export const usDebtNegEqRowsBlank = (s, rows, stocks) => usDebtNegEqOf(s) && Array.isArray(stocks) && marketList(stocks, s.cls).some((x) => x.t === s.t)
  && (rows || []).some((r) => r && r.id === "stable" && r.blank === true);

// ---------------- 가치 tile ----------------
// PBR vs the median PBR of the industry group (same market). The median is rounded to 2 decimals, the way it is shown,
// so the two numbers on the tile always give the phrase. Fewer than 5 with a PBR (or no group) -> few.
export function valueTile(s, group) {
  const pbr = num(s && s.pbr);
  if (!(pbr > 0)) return { rule: "na" };
  const vals = (group || []).map((x) => num(x.pbr)).filter((v) => v != null && v > 0);
  if (vals.length < VALUE_MIN) return { rule: "few", pbr, n: vals.length };
  const med = round(median(vals), 2);
  const r = pbr / med;
  return { rule: r <= VALUE_CHEAP + EPS ? "cheap" : r >= VALUE_DEAR - EPS ? "dear" : "similar", pbr, med, n: vals.length };
}
// Jack's 12-23 answers, question 5: why the 가치 tile reads 「업종 비교 자료가 부족해요」 (and the 가치 tab 「업종과 비교할 자료가 부족해요」),
// with the line for the true reason. -> null (no line) or
//   { why: "fewCos", n }: the company has no industry group because the daily run dropped the group it would be in for size (data.json
//     indSmall, smallGroupOf, read only where the data agrees and only when that list holds the company), and that group has only n
//     companies of its market, the company itself included, n ≥ 2. n counts companies, not listings (engine.companyCount: two share
//     classes of one company are one; Jack 2026-11-08, "one company = one"). n ≤ 1 (the one company is the company itself, DOW on 12-23):
//     no line, by rule (Jack's 12-23 brief). Not for a US fine group under 5 (data.json indFine, fineGroupOf: APP · OMC · TTD · NTES ·
//     TTWO on 12-23): their wider industry has more companies (#266 review B1, why their 가치 tab says 「세부 업종이 …」), so whether
//     「같은 업종으로 묶을 회사가 …」 is true there waits for Jack (#291 review S2); they keep today's screen;
//   { why: "fewData" }: the company has an industry group of at least VALUE_MIN companies, but fewer than VALUE_MIN of them have a PBR
//     above 0 (the others' figures are missing, e.g. a peer whose equity is below 0).
// Anything else (no group and no mark, a group of fewer than VALUE_MIN ranked companies, a 우선주): null. stocks: data.json stocks.
// US companies only: Jack's question was about US pages (the 12-23 update); a Korean company keeps today's screen until he says so
// (none reads "few" on 12-23).
export function valueFewWhyOf(stocks, s) {
  if (!s || s.cls !== "us" || isPreferred(s) || !Array.isArray(stocks)) return null;
  const group = groupOf(stocks, s);
  if (valueTile(s, group).rule !== "few") return null;
  if (hasGroup(s)) return group.length >= VALUE_MIN ? { why: "fewData" } : null;
  const list = smallGroupOf(stocks, s);
  if (!list || !list.some((x) => x.t === s.t)) return null;
  const n = companyCount(list);
  return n >= 2 ? { why: "fewCos", n } : null;
}

// ---------------- 배당 tile ----------------
// The Korean dividend trend (늘렸어요 · 줄였어요 · 비슷하게 · N년 연속, and the 3-year bars) is OFF (Jack, 2026-11-05) until the
// pipeline gives a split-adjusted per-share history: after a split the per-share dividend drops with no real cut, and the
// data has no per-report share count to tell the two apart. This one switch turns it back on; both states are tested.
// The switch is engine.js KR_DIV_TREND (re-exported here): the same one turns off the 배당 감소 caution and the
// dividend-cut rule of 후보 고르기 · 포트폴리오 · 홈. It lives in engine.js because engine.js and rules.js need it too and
// importing this file from them would make an import cycle.
//   off: dps > 0 -> pays (배당을 줘요) · dps 0 -> none (배당이 없어요) · missing or contradictory (dps 0 with a yield, or a
//        payer whose report says 0%) -> na (자료가 없어요, and no number is shown with it).
//   on:  the trend rules below; a yield with no earlier year to compare -> noPrev (작년과 비교할 기록이 없어요).
// v19.1b: that history now exists (dps3a, PR #50). With such a file (engine.exactData) divKr reads it: the trend is on for
// every comparable stock (engine.krDivHistory: divSt same · adj · zero) and off (pays · none · na, as above) for nc · nd,
// whatever the switch says (one exception since 2026-12-16, #249: engine.divTwoYears, divKrExact below). The switch stays for
// files published before v19.1b.
export { KR_DIV_TREND };

// KR yield on today's price and the interim split guard (Jack, 2026-11-05): engine.js krYieldToday · splitGuarded ·
// SPLIT_GUARD, re-exported here. They live in engine.js because the portfolio's expected dividend (engine.annualDividend)
// uses the same guard (Jack, 2026-11-05), and importing this file from engine.js would make an import cycle.
export { SPLIT_GUARD, splitGuarded, krYieldToday };
// The guard's count for the console (no silent hiding): Korean payers with a report year whose dps passes the 1/3x-3x
// check and the 30% cap but which the 1.8x guard hides. -> { hidden, of, examples: [{ t, ratio }] } (largest first, 5).
// of = Korean payers with a report year that pass the 1/3x-3x check and the cap (the ones that would show a yield).
export function splitGuardCount(stocks, coByT) {
  const hit = [];
  let of = 0;
  if (exactData()) return { hidden: 0, of: 0, examples: [] };      // exact data: no guard (divCheckCount says what was hidden)
  for (const s of stocks || []) {
    if (!s || s.cls !== "kr" || !(num(s.dps) > 0) || !dpsAgrees(s)) continue;
    const co = coByT ? coByT.get(s.t) : null;
    if ((num(s.fy) ?? (co ? num(co.fy) : null)) == null) continue;
    const y = krDivYield(s);
    if (y == null || y > DY_MAX) continue;
    of += 1;
    const dy = num(s.dy);
    if (splitGuarded(s)) hit.push({ t: s.t, ratio: dy > 0 ? Math.round((y / dy) * 100) / 100 : null });
  }
  hit.sort((a, b) => (b.ratio ?? 0) - (a.ratio ?? 0));
  return { hidden: hit.length, of, examples: hit.slice(0, 5) };
}
const d3Of = (s, co) => (s && Array.isArray(s.dps3) ? s.dps3 : co && Array.isArray(co.dps3) ? co.dps3 : null);

// Exact data (v19.1b): the console line for the split check (no silent hiding). Korean payers (dps > 0) with a report year:
// how many show a yield (dyt verified) and how many do not, and the divSt counts of all Korean stocks with one.
// -> { payers, shown, hidden, st: { same, adj, nc, nd, zero }, examples: [codes without a yield, 5] } or null (older files).
export function divCheckCount(stocks, coByT) {
  if (!exactData()) return null;
  const st = { same: 0, adj: 0, nc: 0, nd: 0, zero: 0 };
  let payers = 0, shown = 0;
  const miss = [];
  for (const s of stocks || []) {
    if (!s || s.cls !== "kr") continue;
    const co = coByT ? coByT.get(s.t) : null;
    const k = divStOf(s, co);
    if (k in st) st[k] += 1;
    if (!(num(s.dps) > 0) || (num(s.fy) ?? (co ? num(co.fy) : null)) == null) continue;
    payers += 1;
    if (krYieldToday(s) != null) shown += 1; else miss.push(s.t);
  }
  return { payers, shown, hidden: payers - shown, st, examples: miss.slice(0, 5) };
}

// trend on: dps 0 -> none · a cut (latest < last year) -> cut · 2+ raises in a row -> streak · a raise of more than 3% ->
// raised · else steady. dps missing or disagreeing with dy -> na; no earlier year on record -> noPrev when a yield is
// shown, else na; a record that disagrees with dps (dps3[0] !== dps) -> na with no yield (자료가 없어요 never beside a number).
export function divKr(s, co, trend = KR_DIV_TREND) {
  if (exactData()) return divKrExact(s, co);
  const dps = num(s && s.dps), dy = num(s && s.dy);
  const fy = num(s && s.fy) ?? (co ? num(co.fy) : null);
  const ok = dpsAgrees(s);
  const yieldPct = ok && fy != null ? krYieldToday(s) : null;      // dps 0 with no price -> null (nothing was computed)
  if (dps == null) return { rule: "na", dps: null, yieldPct: null, fy, dpsOk: false };
  if (!ok) {
    // the per-share figure and the report's yield disagree: no yield, no per-share figure. With the trend off a payer
    // (dps > 0, the report's yield not 0) still reads 배당을 줘요; a contradiction (dps 0 with a yield, or the reverse) is na.
    const pays = !trend && dps > 0 && (dy == null || dy > 0);
    return { rule: pays ? "pays" : "na", dps, yieldPct: null, fy, dpsOk: false };
  }
  if (dps === 0) return { rule: "none", dps: 0, yieldPct, fy, dpsOk: true };
  if (!trend) return { rule: "pays", dps, yieldPct, fy, dpsOk: true };
  const d3 = d3Of(s, co);
  const cur = d3 ? num(d3[0]) : null, prev = d3 ? num(d3[1]) : null;
  if (cur != null && cur !== dps) return { rule: "na", dps, yieldPct: null, fy, dpsOk: true };
  if (cur == null || prev == null) return { rule: yieldPct != null ? "noPrev" : "na", dps, yieldPct, fy, dpsOk: true };
  const base = { dps, yieldPct, fy, dpsOk: true, d3: [0, 1, 2].map((i) => num(d3[i])) };
  if (cur < prev) return { rule: "cut", ...base };
  const n = dividendStreak(d3);
  if (n >= 2) return { rule: "streak", n, ...base };
  if (cur > prev * (1 + DIV_SAME) + EPS) return { rule: "raised", ...base };
  return { rule: "steady", ...base };
}

// Exact data (v19.1b): the same rules on the split-checked history, and one rule for what is known (engine.krDivState,
// shared with the 배당 card, 후보 고르기, the plan's 연 배당금, 100만원어치 and 배당성향): the report's own yield (dy) is
// never used. dps = the latest report's dividend per TODAY's share (dps3a[0]: the report's figure divided by the exact
// split factor since, so it matches today's price and the yield shown) and yieldPct = dyt, both only when verified
// (dpsOk), the yield with a report year as before.
//   dps missing -> na · dps 0 -> none · a payer: not comparable (divSt nc · nd, or no dps3a) -> pays (배당을 줘요), never
//   a trend · comparable -> the trend rules on whole won (cut · streak · raised · steady), noPrev when last year is blank
//   and a yield is shown (else na). One exception to "never a trend" (Jack, 2026-12-16 evening, #249): an nc payer whose only
//   unreadable year is the year two back (engine.divTwoYears) gets the trend rules on its last two years, with leftOut = that year.
function divKrExact(s, co) {
  const fy = num(s && s.fy) ?? (co ? num(co.fy) : null);
  const st = krDivState(s, co);
  // no dps: nothing known (na), except a payer whose report's per-share cell was not a per-share figure (divBlankKind "pays",
  // dvLine 3): 배당을 줘요 with no yield and no amount, and its reason line where the tile and tab put it
  if (!st) return { rule: divBlankKind(s, co) === "pays" ? "pays" : "na", dps: null, yieldPct: null, fy, dpsOk: false };
  // 2026-12-24 (Jack, 2026-12-23, A3 · line 1b): a short-period payer's full-year yield (engine.krDivYear) — 배당을 줘요 with that yield
  // and year { n, sum } (line 1b, co.div.periodYear, says how it was made), never a report year (it is not the 사업보고서's dividend),
  // never a per-share figure on today's share basis, bars or a trend
  if (st.year) return { rule: "pays", dps: null, yieldPct: st.y, fy, dpsOk: false, year: { n: st.year.n, sum: st.year.sum, ...(st.year.cut ? { cut: st.year.cut } : {}) } };
  const yieldPct = fy != null ? st.y : null;
  if (st.zero) return { rule: "none", dps: 0, yieldPct, fy, dpsOk: true };
  // adjFrom (Jack, PR #68 B3): the report's own figure (won) when the per-share figure shown was recalculated for a share
  // count change (dpsF[0], the latest year's factor, is not 1: a split, a bonus issue or a consolidation), so the 배당 tab
  // can say what the report says. Only under the figure it describes: a stock whose latest year is unadjusted gets none,
  // even when an earlier bar is.
  const f0 = num(((s && Array.isArray(s.dpsF) ? s.dpsF : co && Array.isArray(co.dpsF) ? co.dpsF : null) || [])[0]);
  const raw = num(s && s.dps);
  const adjFrom = st.now != null && f0 != null && f0 !== 1 && raw > 0 ? raw : null;
  const view = { dps: st.now, yieldPct, fy, dpsOk: st.now != null, ...(adjFrom != null ? { adjFrom } : {}) };
  // adjYears (Jack, PR #68 2022/bars): the earlier report years (not the latest) whose bar was recalculated for a share count
  // change (that year's dpsF is not 1), oldest first, for the note under the bars. Only years that have a bar.
  const F = (s && Array.isArray(s.dpsF) ? s.dpsF : co && Array.isArray(co.dpsF) ? co.dpsF : null) || [];
  const adjYearsOf = (d3) => (fy == null ? [] : [2, 1].filter((i) => d3[i] != null && num(F[i]) != null && num(F[i]) !== 1).map((i) => fy - i));
  // Jack's decision of 2026-12-16 evening (#249): a payer whose share count changed, where only the year two back could not be put
  // on today's share count (engine.divTwoYears), is compared on its last two years like any other stock, with a shown yield and
  // amount and a report year only (the 배당 tab draws them as two bars with co.div.twoYears, which names leftOut, the year left out).
  const hist = krDivHistory(s, co);                        // whole won
  const two = !hist && fy != null && yieldPct != null && st.now != null ? divTwoYears(s, co) : null;
  const d3 = hist || two;
  if (!d3 || !(d3[0] > 0)) return { rule: "pays", ...view };
  const cur = d3[0], prev = d3[1];
  if (prev == null) return { rule: yieldPct != null ? "noPrev" : "na", ...view, ...(yieldPct != null ? {} : { dps: null, dpsOk: false }) };
  const base = { ...view, d3, adjYears: adjYearsOf(d3), ...(two ? { leftOut: fy - 2 } : {}) };
  if (cur < prev) return { rule: "cut", ...base };
  const n = dividendStreak(d3);
  if (n >= 2) return { rule: "streak", n, ...base };
  if (cur > prev * (1 + DIV_SAME) + EPS) return { rule: "raised", ...base };
  return { rule: "steady", ...base };
}

// Exact data (v19.1i, Jack's line of 2026-11-08): a Korean payer whose yield is hidden because its share count changed and no
// filing at all explains how — only where the line is true (reviews 2026-11-15). The pipeline's proof stage decides that in one
// place and marks the stock dvLine = 1 (data.json; it also carries dvWhy nc-unexplained, and the gate checks both agree). A
// stock hidden for any other reason, including #98's nc-unexplained on a spin-off, stock dividend, merger, exchange or
// cancellation case, has no dvLine and gets no line. true only while no yield is shown (krDivState y null): the line
// co.div.shareHidden goes in the 배당 tile's number place and under the 배당 tab's 배당을 줘요.
export function divShareHidden(s, co = null) {
  return divHiddenLine(s, co) === "shareHidden";
}

// v19.1j (Jack, 2026-11-15, answers 11 and 13): the reason line for a hidden Korean yield, by the one mark the pipeline's proof stage
// sets (data.json dvLine, checked by the gate against divCheck.proofSub): 1 -> co.div.shareHidden (Jack's line of 11-08), 2 ->
// co.div.rightsHidden (a 주주배정 rights issue past its 권리락 put today's price on a new basis), 3 -> co.div.dataHidden (the company's
// own dividend table disagrees with its share counts), 4 -> co.div.missingHidden (Jack, 2026-11-19: the company's filings lack a
// piece the calculation needs, e.g. no dividend total or no year-end share table), 5 -> co.div.periodHidden (Jack, 2026-12-23, A 1a:
// a fiscal period shorter than 12 months, so the report's dividend is one period's, not a year's; the pipeline picks these by rule from
// every company's 사업보고서 list, fetch_data.kr_per_step, and the gate takes 5 only on stocks its record divCheck.per hid). The copy
// key, or null: no mark, an unknown mark, a yield shown, a zero dividend, a US stock or an older file. One line at most: the mark is
// a single value.
// 2026-12-24 (Jack, 2026-12-23, A4 · line 1c): 5 with data.json dvPer 3 -> co.div.periodShort (the company listed less than 12 months
// ago, so there is no full year to add; the pipeline's divCheck.per.yr.short, checked by the gate's warning row).
// 2026-12-31 (Jack, 12-30, 6c · line 6c): 5 with data.json dvPer 1 and dvWait 1 -> co.div.periodWait (the year's dividends can't be added
// up yet because a dividend decision of the 12 months isn't filed yet: the pipeline's divCheck.per.yr.no reason "wait", by rule each run), in
// line 1a's places instead of line 1a.
const DIV_HIDDEN_LINE = { 1: "shareHidden", 2: "rightsHidden", 3: "dataHidden", 4: "missingHidden", 5: "periodHidden" };
// The line's data-ui-v2 mark where it stands in the number's place: the 요약 배당 tile (company.jsx), 관심 종목's card (watch.jsx)
// and 두 종목 비교's 배당수익률 cell (compare.jsx data-blank) share these (say-why N-01 · N-02, 2026-11-22). The 배당 tab keeps its
// own co- marks (cotabs.jsx HID_UI).
export const DIV_HIDDEN_UI = { shareHidden: "div-share-hidden", rightsHidden: "div-rights-hidden", dataHidden: "div-data-hidden",
  missingHidden: "div-missing-hidden", periodHidden: "div-period-hidden", periodShort: "div-period-short", periodWait: "div-period-wait",
  shareChanged: "div-nc-hidden" };
// say-why 10 (Jack, 2026-12-13): the 요약 배당 tile's short form of a hidden-yield line, where Jack gave one (company.jsx tileViews).
// Every other place uses the long line, co.div[key]: the 배당 tab, 후보 고르기 근거 수치, 관심 종목 (watch.jsx) and 두 종목 비교
// (compare.jsx). -> the copy key under C.co.div.
const DIV_TILE_LINE = { shareChanged: "shareChangedTile" };
export const divTileKey = (key) => (key && DIV_TILE_LINE[key]) || key;
// say-why 10 · 12 (Jack, 2026-12-13): a Korean payer whose yield is hidden with no pipeline mark (no dvLine) because this report's
// dividend could not be put on today's share basis after its share count changed (engine.divNcYear 0: divSt "nc", the pipeline's own
// word for a rights issue, merger or spin-off sized change, and nothing says the "nc" came from a failed check or an off dividend
// table; #241 review) -> "shareChanged" (co.div.shareChanged; the 요약 tile has its short form, co.div.shareChangedTile: divTileKey).
// divSt "nd" (the factor could not be derived, e.g. missing capital or par value) gets no line (say-why inventory 2026-12-13:
// spec ≠ code, for Jack). A pipeline mark always wins (divHiddenLine).
export const divNcHidden = (s, co = null) => {
  if (!divNcYear(s, co, 0)) return false;
  const st = krDivState(s, co);
  return !!st && !st.zero && st.y == null;
};
// say-why 11 (Jack, 2026-12-13): a Korean payer whose yield shows but whose years are not compared (no bars, no trend: divKr rule
// "pays") because its share count changed in one of the report's years (engine.divShareChanged, as above). Not for nd.
export const divYearsNc = (s, co, r) => !!r && r.rule === "pays" && r.yieldPct != null && divShareChanged(s, co);
// 2026-12-24 (Jack, 2026-12-23, A3 · line 1b): a short-period payer's full-year yield (engine.krDivYear: { y, n, sum }), or null. The
// places that show the yield put line 1b (co.div.periodYear, {n} = n) under it: the 요약 배당 tile (company.jsx), the 배당 tab
// (cotabs.jsx), 후보 고르기's 근거 수치 (pick.jsx), 관심 종목's card (watch.jsx) and 두 종목 비교's 배당수익률 cell (compare.jsx).
export const divYearOf = (s) => (exactData() ? krDivYear(s) : null);
export function divHiddenLine(s, co = null) {
  if (!exactData() || !s || s.cls !== "kr") return null;
  if (typeof s.dvLine !== "number") return divNcHidden(s, co) ? "shareChanged" : null;
  const key = s.dvLine === 5 && s.dvPer === 3 ? "periodShort" : s.dvLine === 5 && s.dvPer === 1 && s.dvWait === 1 ? "periodWait" : DIV_HIDDEN_LINE[s.dvLine];
  if (!key) return null;
  const st = krDivState(s, co);
  if (!st) return divBlankKind(s, co) ? key : null;          // 2026-11-23: no dps, but the pipeline said why (divBlankKind)
  return !st.zero && st.y == null ? key : null;
}

// 2026-11-23 (DART 배당 표 안의 어긋남): a Korean stock whose report's per-share dividend the pipeline left blank (data.json dps
// missing; fetch_data.div_raw_guard) while the same table shows a cash dividend total, with the pipeline's reason mark (dvLine,
// checked by the gate against divCheck.proofSub):
//   dvLine 4 (proofSub.data nodps): the common per-share cell was 0 or "-" next to a total above 0, so whether the common shares
//     were paid is not known -> "unknown": the tile and tab keep 자료가 없어요 (never 배당을 줘요) and add line 4 under it.
//   dvLine 3 (proofSub.data div): the cell held a figure that is not a per-share amount (와이엔텍: the total itself, so the total ÷
//     the per-share figure disagrees with the share count) -> "pays" only while the company's own total for that year is above 0
//     (corp.json cash3[0]; review #179: the app says 배당을 줘요 only on a number it can see), so 배당을 줘요 with line 3 and the
//     배당성향 from the totals, as before the figure was blanked; without that total (no corp row, or 0) -> "unknown" (자료가 없어요
//     with line 3).
// Any other mark, a dps on file, an older file or a US stock -> null (nothing changes: krDivState and divHiddenLine as before).
export function divBlankKind(s, co = null) {
  if (!exactData() || !s || s.cls !== "kr" || num(s.dps) != null || typeof s.dvLine !== "number") return null;
  if (s.dvLine === 4) return "unknown";
  if (s.dvLine !== 3) return null;
  const cash = co && Array.isArray(co.cash3) ? num(co.cash3[0]) : null;
  return cash != null && cash > 0 ? "pays" : "unknown";
}

// 2026-11-23 (Jack, 2026-11-19 Q6 "labelled as the 소액주주 rate"): a 차등배당 company's 소액주주 yield, where the screens would otherwise
// say why the yield is hidden (company.jsx tile · cotabs.jsx DivTab · compare.jsx). The pipeline (fetch_data.small_holder_div) puts
// data.json dpsSmall (the 사업보고서's dividend per share, which the report's own note says the small shareholders get) and dytSmall
// (dpsSmall ÷ today's close, %) only on a payer its proof hid for a dividend table that disagrees with the share counts (dvLine 3),
// when today's share count is on that year-end's basis. -> { y, dps } or null: the switch off (smallcfg.js), an older file, a US stock,
// a yield that shows (dyt, krDivState y), no or a zero dividend, a mark other than 3, or numbers that do not agree (dytSmall must be
// dpsSmall ÷ price rounded to 0.01%p, at least 0.01 and at most DY_MAX). The ranking and plans keep dyt; 관심 종목's 배당수익률
// condition reads this where its all-holder yield is blank (watch.js watchSmall; Jack 2026-11-27, answer 14).
export function divSmallView(s, co = null, on = SMALL_YIELD.on) {
  if (!on || !exactData() || !s || s.cls !== "kr") return null;
  const y = num(s.dytSmall), d = num(s.dpsSmall), p = num(s.price);
  if (y == null || d == null || !(y >= 0.01) || y > DY_MAX || !(d > 0) || !(p > 0)) return null;
  if (Math.abs(round((d / p) * 100, 2) - y) > 0.006) return null;
  if (s.dvLine != null && s.dvLine !== 3) return null;
  const st = krDivState(s, co);
  return st && !st.zero && st.y == null ? { y, dps: d } : null;
}
// #210 follow-up (Jack 2026-12-07, answer 8; #210 review S2): 내 기준과 맞는 정도 ranks 배당 by the yield every shareholder gets (dyt,
// engine.cardRaw), so a 차등배당 company whose page shows its 소액주주 yield instead has no rank there. A section of that card (the card or
// its 8-card sheet) shows the line co.fit.smallDiv once under its rows when its 배당 row is blank for this reason: a Korean stock the
// ranking counts (engine.inUniverse; a 우선주 has its own line, never this one), its 배당 row blank (never beside a rank) and divSmallView
// giving its 소액주주 yield (so the switch, exact data, dvLine 3 and numbers that agree; then dyt is blank, which is why the row is).
// Data-based: any company the data marks (dytSmall · dpsSmall), never a stock code or name. rows: cardRanks(...).rows (or the ones on screen).
export const smallRowsBlank = (s, co, rows) => !!s && s.cls === "kr" && inUniverse(s)
  && (rows || []).some((r) => r && r.id === "div" && r.blank === true) && divSmallView(s, co) != null;

// US until v19.2: data.json has no US dividend per share, only Yahoo's yield. Missing is not "no dividend".
export function divUs(s) {
  const dy = okDy(s);
  if (dy == null) return { rule: "na", yieldPct: null };
  return { rule: dy === 0 ? "none" : "pays", yieldPct: dy };
}

// 100만원어치 가지고 있으면 (US until v19.2): 1,000,000 x yield / 100, rounded to the nearest 1,000원 (before tax).
// null = no yield.
export function perMillion(yieldPct) {
  const y = num(yieldPct);
  if (y == null || y < 0) return null;
  return Math.round((MILLION * y) / 100 / 1000) * 1000;
}
// What the 100만원 line shows: null (no yield, or no dividend) · { under: true } (a payer whose amount is below
// 1,000원: never "약 0원") · { won } (rounded to 1,000원).
export function perMillionView(yieldPct) {
  const y = num(yieldPct);
  if (y == null || !(y > 0)) return null;
  return millionView((MILLION * y) / 100);
}
const millionView = (raw) => (raw < 1000 ? { under: true, raw } : { won: Math.round(raw / 1000) * 1000, raw });

// 100만원어치 for a Korean stock (Jack, 2026-11-05): 1,000,000 ÷ today's close (data.json price, the pxDate close) × the
// latest 사업보고서's dividend per share (dps), rounded to 1,000원, before tax. null (the line is hidden) when dps or the
// price is missing, the price is not above 0, or dps is 0 (that is 배당이 없어요: divKr "none"). The dps must be the one the
// card trusts: it agrees with the same report's yield (engine.krDivYield / dpsAgrees), so a split after the report or a
// total filed in the per-share row (와이엔텍) never turns into an absurd amount; above 30% a year is not believed (DY_MAX).
// Exact data (v19.1b): the dividend per today's share (dps3a[0], data.json else corp.json) ÷ today's close, only for a
// verified payer (engine.krDivState), so the line, the yield and the per-share figure on the tab always agree.
export function perMillionKr(s, co = null) {
  if (exactData()) {
    const st = krDivState(s, co);
    // 2026-12-24 (#293 review N2): a short-period payer's full-year yield (engine.krDivYear): the 12 months' dividends per today's
    // share (year.sum, dpsY; engine.krDivState says why it is on today's share basis), as the plan's 연 배당금 uses it
    if (st && st.year && st.y > 0 && num(s.price) > 0) return millionView((MILLION * st.year.sum) / s.price);
    return st && !st.zero && st.now != null && st.y > 0 && num(s.price) > 0 ? millionView((MILLION * st.now) / s.price) : null;
  }
  const y = krYieldToday(s);                      // null without dps, a price above 0, agreement with the report's yield, <= 30%
  if (y == null || !(y > 0)) return null;
  return millionView((MILLION * s.dps) / s.price);
}

// 배당성향 (KR), on one basis: the report's dividend per share x shares over the same report's net income (corp.json ni[0],
// 억원), so both sides are that 사업보고서 (fy). Needs dps that agrees with dy, a profit and the share count. A result
// outside 0-100% is not shown (out: the value, for the console).
// Exact data (v19.1b): the report's own totals, 현금배당금총액 over 당기순이익 (corp.json cash3[0] / ni[0], both 억원, the
// same 사업보고서), for a payer (engine.krDivState: dps above 0). No share count and no per-share figure, so no split can
// enter it, and no guess (no cross-check, no split guard). The same 0-100% rule.
// Design chat item 3 (Jack, 2026-12-17: 오디텍): a payer (this year's cash dividends above 0, payoutIn's rule) whose 배당성향 card
// is gone because the owners' profit check blanked this year's owners' profit (repair.js nioNa: #262's check, or #268's known-wrong
// list, which takes the same path) -> true: his line goes where the card would be. Not on a page that already says why (ownLine: no
// statements, 우선주, statements not in won, the unit check), not on a file before exact data, not for a company that pays nothing.
// The whole company's profit never stands in (payout): 배당성향 stays blank, and the line says so.
export function payoutNioOf(s, co) {
  if (!s || s.cls !== "kr" || !co || !exactData() || ownLine(s, co) || !nioNa(co)) return false;
  const { cash, fy0, pays } = payoutIn(s, co);
  return !!pays && cash > 0 && fy0 != null;
}
// 2026-12-30 (Jack's answer 4, option b, line 4c): a payer (the same rule as payoutNioOf) whose 배당성향 is left out because its
// 사업보고서 covers under 12 months (repair.js perShort: the profit of that one period is blanked) -> true: line 4c goes where the card
// would be (cotabs DivTab, with fix.js perShortFor for the line). Never the whole company's profit or a ratio in its place.
export function payoutShortOf(s, co) {
  if (!s || s.cls !== "kr" || !co || !exactData() || ownLine(s, co) || !(perShort(co) || perShort(s))) return false;
  const { cash, fy0, pays } = payoutIn(s, co);
  return !!pays && cash > 0 && fy0 != null;
}

// 2026-11-08 (data review of the DART re-read): for a group company the payout ratio is dividends ÷ the OWNERS' net income.
// After the re-read (corp.json epsIn, nio3 in 억원): epsIn.b "o" -> cash3[0] / nio3[0] (basis "o"; no nio3[0] -> no ratio,
// as for any ratio that cannot be computed). "s" (separate statements: total = owners') and files before the re-read (no
// epsIn) -> cash3[0] / ni[0] exactly as before (basis "s"; no basis field before the re-read). "t" or an unknown b -> still
// cash3[0] / ni[0], basis "total": the screen keeps the PER/EPS line under it (cotabs DivTab).
export function payout(s, co) {
  if (!s || s.cls !== "kr" || !co) return null;
  // #262 review S1: PER · EPS · ROE blanked by the owners' profit check (repair.js nioNa) -> no payout either: never the whole
  // company's profit in the owners' place (a payer says why in the card's place: payoutNioOf, Jack's line of 2026-12-17)
  if (nioNa(co)) return null;
  // line 4c (Jack, 2026-12-30): one 사업보고서 covers under 12 months, so its profit is blanked: no payout (payoutShortOf says why)
  if (perShort(co) || perShort(s)) return null;
  if (exactData()) {
    const { e, basis, cash, ni0, fy0, pays } = payoutIn(s, co);
    if (!pays || !(cash > 0) || !(ni0 > 0) || fy0 == null) return null;
    const p = (cash / ni0) * 100;
    const b = e ? { basis } : {};                  // files before the re-read: the same result as before, nothing added
    return p > 0 && p <= 100 ? { pct: p, fy: fy0, ...b } : { out: p, fy: fy0, ...b };
  }
  if (!dpsAgrees(s)) return null;
  if (splitGuarded(s)) return null;               // split guard: today's share count may be after a split (older files)
  const d = num(s.dps), ni = Array.isArray(co.ni) ? num(co.ni[0]) : null;
  const sh = num(s.shr) || (num(co.shm) ? co.shm * 1e6 : null);
  const fy = num(co.fy) ?? num(s.fy);
  if (d == null || !(d > 0) || !(ni > 0) || !(sh > 0) || fy == null) return null;
  const pct = ((d * sh) / (ni * 1e8)) * 100;
  return pct > 0 && pct <= 100 ? { pct, fy } : { out: pct, fy };
}

// payout's inputs on exact data (shared with payoutWhyOf, so the reason line reads the very numbers the ratio would).
function payoutIn(s, co) {
  const st = krDivState(s, co);
  const ei = epsInOf(co);
  const e = ei && typeof ei === "object" ? ei : null;
  const basis = !e ? "today" : e.b === "o" || e.b === "s" ? e.b : "total";
  const cash = Array.isArray(co.cash3) ? num(co.cash3[0]) : null;
  const src = basis === "o" || basis === "s" ? epsNiSeries(co, e) : co.ni;    // repair.js: "s" with hybrid payouts reads nio3 too
  const ni0 = Array.isArray(src) ? num(src[0]) : null;
  const fy0 = num(co.fy) ?? num(s.fy);
  // 2026-11-23: a payer whose per-share cell was not a per-share figure (divBlankKind "pays") keeps its 배당성향 — it uses the totals only
  const pays = st ? !st.zero : divBlankKind(s, co) === "pays";
  return { e, basis, cash, ni0, fy0, pays };
}

// ---------------- 출렁임 tile ----------------
// Beta against the stock's own market (Korea: 코스피, US: S&P 500). CLAUDE.md: beta is shown with its band, never bare.
// Exact data (v19.1b, Part O.1 of docs/tasks/v19.3-portfolio-pictures-accounts.md): band = beta -/+ 2 x betaSE
// (engine.betaBand), each end rounded to 0.1 (lo, hi; one = both ends the same after rounding). No betaSE, or betaSE above
// 0.5 (a broken price history) -> na (자료가 없어요): no phrase, no range, no bare beta.
// Older files (no betaSE in the data): the phrase only, as before, and no number.
export const round1 = (v) => { const r = Math.round(v * 10) / 10; return r === 0 ? 0 : r; };     // never −0
export function riskTile(s) {
  const b = num(s && s.beta);
  if (b == null) return { rule: "na" };
  const rule = b > BETA_BIG ? "big" : b < BETA_SMALL ? "small" : "similar";
  if (!exactData()) return { rule, beta: b };
  const band = betaBand(s);
  if (!band) return { rule: "na", beta: b, noBand: true };
  const lo = round1(band.lo), hi = round1(band.hi);
  return { rule, beta: b, band: { lo, hi, one: lo === hi, se: band.se } };
}

// ---------------- 재무 경고 신호 (KR): src/v2/warn.js (v19.3d: shared with the portfolio rule) ----------------
export { WARN_CHECKS, FIN_SUB_SECTORS, FIN_SUB_INDS, warnings } from "./warn.js";

// ---------------- 재무 경고 chips (v19.3e, v19.3 Part I) ----------------
// One chip per check that ran and passed (in corp.json flRan, no flag), in the board's order (CoSummary2): 3년 연속 적자
// 아님 · 유동비율 100% 이상 · 자본잠식 없음 · 이자보상배율 1배 이상. A check that did not run (or does not apply, flNa)
// gets no chip: never a ✓ for something not checked. w: warn.warnings(s, co).
// A company that paid no interest (w.int0, corp.json flSrc.int0): no 이자보상배율 chip either. "이자보상배율 1배 이상" would be
// false (there is no ratio without interest); the other chips stay.
export const CHIP_ORDER = ["l3", "cr", "imp", "icr"];
export function warnChips(w) {
  if (!w || !Array.isArray(w.ran)) return [];
  const fired = new Set((w.flags || []).map((f) => f.code));
  return CHIP_ORDER.filter((c) => w.ran.includes(c) && !fired.has(c) && !(c === "icr" && w.int0));
}

// ---------------- 재무 경고: which state a screen shows (Jack, 2026-11-14) ----------------
// One rule for the company page (company.jsx Warnings) and 종목 바꾸기's 담기 sheet (editor.jsx AddSheet). w: warn.warnings(s, co).
//   "flags"     a check fired: "재무 경고 신호 {n}개" (never hidden, whatever else ran)
//   "none"      every check ran or does not apply: "재무 경고 신호는 없어요"
//   "partial"   PR #68: 이자보상배율 alone did not run for want of an interest line: "확인한 …" + that reason
//   "some"      some checks ran and found nothing, the others had no input: "확인한 …" with the ✓ chips of the checks that ran —
//               only when there is at least one chip to show (review nit: e.g. only 이자보상배율 ran and the company paid no
//               interest (int0) would leave the headline with nothing under it)
//   "unchecked" no check could run (corp.json flRan []): "재무 경고 · 확인하지 못했어요"; not for funds (nothing to check)
//   null        nothing can be said (no corp row, a file without flRan, a fund, or "some" with no chip)
// The company page checks the unit-check line and the 이자보상배율-off line (flWhy.icr "off") before using this.
// How many of the four checks could not run, for "4가지 중 {k}가지는 필요한 자료가 없어서 확인하지 못했어요." (Jack, 2026-11-14), or 0
// when that line does not go: no check could run ("unchecked": its own card and line), PR #68's 이자보상배율 line already explains
// the one missing check (warn.js icrIe), or the only missing check is 이자보상배율 switched off (off: flWhy.icr "off", the
// fix.icr line says why). w: warn.warnings(s, co).
export function uncheckedCount(w, off = false) {
  const u = w && Array.isArray(w.unchecked) ? w.unchecked : [];
  if (!u.length || w.noneRan || w.icrIe) return 0;
  if (off && u.every((c) => c === "icr")) return 0;
  return u.length;
}

export function warnKind(s, w) {
  if (!w) return null;
  if (w.flags && w.flags.length) return "flags";
  if (w.allRan) return "none";
  if (w.partial) return "partial";
  if (w.noneRan) return s && (s.etf === true || s.fund) ? null : "unchecked";
  return Array.isArray(w.ran) && w.ran.length > 0 && warnChips(w).length > 0 ? "some" : null;
}

// ---------------- 내 기준과 맞는 정도 (the 8 live criteria cards) ----------------
export const RANK_CARDS = CARDS.filter((c) => !c.pending).map((c) => c.id);
// The cards the user picked: the latest saved portfolio's cards with points (CARDS order); none -> the first two.
export function myCards(decks) {
  const ds = Array.isArray(decks) ? decks : [];
  for (let i = ds.length - 1; i >= 0; i--) {
    const p = ds[i] && ds[i].settings && ds[i].settings.points;
    if (!p || typeof p !== "object") continue;
    const ids = RANK_CARDS.filter((id) => num(p[id]) > 0);
    if (ids.length) return { ids, picked: true };
  }
  return { ids: RANK_CARDS.slice(0, 2), picked: false };
}

// Rank of one stock on each card, within its market ("market") or its industry group ("ind"). Percentiles as
// engine.percentileScores (higher = better on that card, ties share a rank). top <= 50 -> { side: "top", pct } (상위),
// else { side: "bottom", pct } (하위). Financial companies on 재무 안정 -> na; a blank -> blank. Never ranks by a blank.
const rankMemo = new WeakMap();
function scoresFor(list, cardId) {
  let m = rankMemo.get(list);
  if (!m) { m = new Map(); rankMemo.set(list, m); }
  if (!m.has(cardId)) m.set(cardId, percentileScores(list, CARDS.find((c) => c.id === cardId)));
  return m.get(cardId);
}
export function cardRanks(s, stocks, scope = "market") {
  if (!s || (s.cls !== "kr" && s.cls !== "us")) return { n: 0, rows: [] };
  const list0 = scope === "ind" ? groupOf(stocks, s) : marketList(stocks, s.cls);
  // #224 review B1: on its company page (the line is said there) a repaired stock is ranked with its repaired numbers among the others as
  // every list reads them (repair.js pxAdjFull: the page's own row replaces the list's blanked one). Other stocks: the list as it is.
  const list = s.pxAdjV && list0.some((x) => x.t === s.t && x !== s) ? list0.map((x) => (x.t === s.t ? s : x)) : list0;
  if (scope === "ind" && list.length < GROUP_MIN) return { n: list.length, rows: [], few: true };
  const inList = list.some((x) => x.t === s.t);
  const rows = RANK_CARDS.map((id) => {
    const card = CARDS.find((c) => c.id === id);
    const raw = cardRaw(s, card);
    if (raw === NA) return { id, na: true };
    if (!inList || raw == null) return { id, blank: true };
    const sc = scoresFor(list, id);
    const v = sc.get(s.t), n = sc.size;
    if (v == null || !n) return { id, blank: true };
    const top = Math.ceil(100 - v + 100 / n - EPS);
    return top <= 50 ? { id, side: "top", pct: Math.max(1, top) } : { id, side: "bottom", pct: Math.max(1, Math.ceil(v - EPS)) };
  });
  return { n: list.length, rows };
}
const marketMemo = new WeakMap();
function marketList(stocks, cls) {
  let m = marketMemo.get(stocks);
  if (!m) { m = {}; marketMemo.set(stocks, m); }
  if (!m[cls]) m[cls] = universe(stocks, cls);
  return m[cls];
}

// ---------------- 실적 tab ----------------
// KR revenue growth vs the industry: only peers whose g3 has the same basis (engine.growthBasis: y2 = the 2-year average,
// y1 = the 1-year change; unclear rows are left out), same market. At least 5 such peers, else null.
export function growthVsInd(s, co, stocks, coByT) {
  if (!s || s.cls !== "kr") return null;
  const basis = growthBasis(s, co);
  const g = num(s.g3);
  if (!basis || g == null) return null;
  const vals = groupOf(stocks, s).filter((x) => num(x.g3) != null && growthBasis(x, coByT ? coByT.get(x.t) : null) === basis).map((x) => x.g3);
  if (vals.length < GROUP_MIN) return null;
  const med = round(median(vals), 1), mine = round(g, 1);
  return { basis, mine, med, n: vals.length, rule: mine > med + GROWTH_SAME ? "faster" : mine < med - GROWTH_SAME ? "slower" : "similar" };
}
// say-why 44 (Jack, 2026-12-13): the comparison above is left out only because fewer than GROUP_MIN peers' growth stands on the
// company's own basis (the company has its growth, its basis and an industry group; not a 우선주, whose page shows no figures).
// -> true then (co.earn.vsFew where the card would be). No group, no growth or no basis of its own: false (not this reason).
export function growthVsIndFew(s, co, stocks, coByT) {
  if (!s || s.cls !== "kr" || isPreferred(s) || !hasGroup(s) || !growthBasis(s, co) || num(s.g3) == null) return false;
  return !growthVsInd(s, co, stocks, coByT);
}

// Annual figures oldest first for the bars and the table: [{ year, rev, op, ni }] (억원), null when any year is missing.
export function annualRows(co) {
  const fy = num(co && co.fy);
  if (!co || fy == null) return null;
  const pick = (k) => (Array.isArray(co[k]) ? [2, 1, 0].map((i) => num(co[k][i])) : [null, null, null]);
  const rev = pick("rev"), op = pick("op"), ni = pick("ni");
  return [0, 1, 2].map((i) => ({ year: fy - 2 + i, rev: rev[i], op: op[i], ni: ni[i] }));
}
// Change of the latest year vs the year before, only from a profit (or positive revenue).
export const yoy = (cur, prev) => (num(cur) != null && num(prev) != null && prev > 0 ? (cur / prev - 1) * 100 : null);

// 주가는 무엇으로 움직였나 (the old DecompCard maths, src/corp.jsx decomposeReturn): 3-year price = earnings x 눈높이 (PER),
// as multipliers (3.20배 = 9.73배 x 0.33배: a true equation). EPS then = net income two reports back / shares; EPS now is
// data.json eps (its own basis: the latest four quarters when corp.json bq is set); the rest of the price change is the
// change in PER. why: "missing" (an input is not in the data) · "loss" (a loss at either end) · "basis" (2026-11-08: the
// two ends cannot stand on one basis, src/repair.js epsBase: no numbers, the PER/EPS line instead). head: up/down x which
// part was bigger (in log terms).
// The 'then' end shares EPS now's basis: a file before the DART re-read has eps = total profit ÷ common shares, so ni[2] ÷
// shm as always; after it eps = owners' profit ÷ (common + listed preferred), so nio3[2] (or ni[2] for separate statements)
// ÷ epsIn.sh. Mixing them made 현대차's 이익 part about 25% too low and its 눈높이 part about 33% too high (data review).
export function decompose(co) {
  if (!co || num(co.r36) == null) return { why: "missing" };
  const base = epsBase(co, 2);
  if (base.bad) return { why: "basis" };
  if (!base.sharesM) return { why: "missing" };
  const epsNow = num(co.eps);
  const niThen = base.ni;
  if (epsNow == null || niThen == null) return { why: "missing" };
  if (epsNow <= 0 || niThen <= 0) return { why: "loss" };              // a real loss at one end: no split into two parts
  const epsThen = (niThen * 100) / base.sharesM;
  const priceRatio = 1 + co.r36 / 100;
  if (priceRatio <= 0) return { why: "missing" };
  const eF = epsNow / epsThen;
  const mF = priceRatio / eF;
  const up = priceRatio >= 1;
  const eDom = Math.abs(Math.log(eF)) >= Math.abs(Math.log(mF));
  const price = num(co.price);
  return { eF, mF, priceRatio, epsThen, epsNow, head: (up ? "up" : "down") + (eDom ? "E" : "M"),
    priceNow: price, priceThen: price != null ? price / priceRatio : null,
    perNow: price != null ? price / epsNow : null, perThen: price != null ? price / priceRatio / epsThen : null,
    fyThen: num(co.fy) != null ? co.fy - 2 : null };
}

// ---------------- 가치 tab ----------------
// The industry PBR strip: every group member with a PBR as a dot on a 0..cap scale (cap: the 90th percentile, at least
// twice the median, so a few very high PBRs do not squash the rest; dots above it sit at the right edge).
// co (Jack, 2026-11-08: one company = one): the companies behind the dots, for the lines that say "업종 {n}개 회사": two
// share classes of one US company (engine.companyCount) are one company there. The dots and the median stay one per listing.
export function pbrStrip(s, group) {
  const used = (group || []).filter((x) => num(x.pbr) > 0);
  const pts = used.map((x) => ({ t: x.t, v: num(x.pbr) }));
  if (!pts.some((p) => p.t === s.t) && num(s.pbr) > 0) { pts.push({ t: s.t, v: s.pbr }); used.push(s); }
  if (pts.length < VALUE_MIN) return null;
  const sorted = pts.map((p) => p.v).sort((a, b) => a - b);
  const med = round(median(sorted), 2);
  const p90 = sorted[Math.min(sorted.length - 1, Math.floor(0.9 * (sorted.length - 1)))];
  const cap = Math.max(p90, 2 * med, num(s.pbr) || 0) * 1.05;
  const at = (v) => Math.min(1, v / cap);
  return { n: pts.length, co: companyCount(used), med, cap, dots: pts.map((p) => ({ t: p.t, x: at(p.v), mine: p.t === s.t, over: p.v > cap })),
    mine: at(s.pbr), medX: at(med) };
}

// Industry medians of PER, EV/EBITDA and P/영업현금흐름 (KR: corp.json evE · pcf), same group. null below 5 values.
// co: the companies behind the values (two share classes of one company count once: engine.companyCount).
export function indMedian(group, get) {
  const used = (group || []).filter((x) => { const v = get(x); return v != null && v > 0; });
  const vals = used.map(get);
  return vals.length >= VALUE_MIN ? { med: median(vals), n: vals.length, co: companyCount(used) } : null;
}

// Line 5 short (Jack, 2026-12-30, answer 5a): which period a Korean company's PER · EPS, ROE and PBR come from (src/repair.js
// krPeriods), read against this load's data.json record of 사업보고서 period ends (divCheck.per.ends). The record is only used when
// data.json and corp.json are one publish (their publishedAt): a day's record against another day's fy · bq could be wrong. Read once
// per load; the console says once why the short forms show nowhere when the record cannot be used, and how many Korean companies have
// known periods (by reason for the rest).
const PER_ENDS = new WeakMap();
const PER_WHY = { none: "data.json has no divCheck.per record", notReady: "data.json divCheck.per is not ready",
  shape: "data.json divCheck.per.ends cannot be read", publish: "data.json and corp.json are from different publishes" };
function perEndsOf(load) {
  const d = load && load.data;
  if (!d || typeof d !== "object") return null;
  if (PER_ENDS.has(d)) return PER_ENDS.get(d);
  const c = load.corp;
  const r = c && samePublish(d.publishedAt, c.publishedAt) ? krPerEnds(d) : { map: null, why: "publish" };
  PER_ENDS.set(d, r.map);
  if (!load.preview && c && Array.isArray(c.companies)) {
    if (!r.map) console.warn(`[v2] line 5 short (the periods of ROE and PBR) shows nowhere: ${PER_WHY[r.why] || r.why}`);
    else {
      const why = {};
      let ok = 0;
      for (const co of c.companies) { const p = krPeriods(co, r.map); if (p.why) why[p.why] = (why[p.why] || 0) + 1; else ok++; }
      console.info(`[v2] line 5: periods known for ${ok} of ${c.companies.length} Korean companies; the rest, by reason: `
        + (Object.entries(why).map(([k, n]) => `${k} ${n}`).join(" · ") || "none"));
    }
  }
  return r.map;
}
// The record itself (a Map code -> its 사업보고서 period ends, or null when it cannot be used), for the quarter labels (repair.js notDecEnd)
export function perEndsFor(load) {
  return perEndsOf(load);
}
// s: a data.json row. -> { fy, y, q } | { why } ("us" for anything but a Korean stock).
export function krPeriodOf(load, s) {
  if (!s || s.cls !== "kr") return { why: "us" };
  return krPeriods(load && load.coByT ? load.coByT.get(s.t) || null : null, perEndsOf(load));
}
// The one period of every point on the 업종 지도 (roePbrMap's pts: each has its ROE and a PBR above 0), Korean groups only: the axes'
// short forms show only then (a point of another quarter, a June year end, a PBR on the 사업보고서's equity: no short form on that axis,
// since it would not be true for that point). -> { fy, y, q } | null
export function mapPeriods(load, m) {
  if (!m || !Array.isArray(m.pts) || !load || !load.byT) return null;
  return samePeriods(m.pts.map((p) => krPeriodOf(load, load.byT.get(p.t))));
}

// 업종 지도 (ROE x PBR): this group's companies, with a least-squares line PBR = a + b x ROE fitted on the OTHER members
// only (at least 5 with both numbers, |ROE| <= 100%), so the company itself never bends the line it is compared with.
// pos: above / below / near (within 10% of the line) — only when the company's ROE lies inside the peers' ROE range;
// outside it the line would be stretched past its data, so pos is "out" (no sentence).
export function roePbrMap(s, group) {
  const ok = (p) => p.x != null && p.y != null && p.y > 0 && Math.abs(p.x) <= 100;
  const used = (group || []).filter((x) => x.t !== s.t && ok({ x: num(x.roe), y: num(x.pbr) }));
  const peers = used.map((x) => ({ t: x.t, x: num(x.roe), y: num(x.pbr) }));
  const me = { t: s.t, x: num(s.roe), y: num(s.pbr) };
  if (peers.length < VALUE_MIN || me.x == null || !(me.y > 0)) return null;
  const n = peers.length, mx = peers.reduce((a, p) => a + p.x, 0) / n, my = peers.reduce((a, p) => a + p.y, 0) / n;
  const sxx = peers.reduce((a, p) => a + (p.x - mx) * (p.x - mx), 0);
  if (!(sxx > 0)) return null;
  const b = peers.reduce((a, p) => a + (p.x - mx) * (p.y - my), 0) / sxx, a = my - b * mx;
  const lo = Math.min(...peers.map((p) => p.x)), hi = Math.max(...peers.map((p) => p.x));
  const fit = a + b * me.x;
  const pos = me.x < lo || me.x > hi ? "out" : fit > 0 && Math.abs(me.y - fit) <= 0.1 * fit ? "near" : me.y > fit ? "above" : "below";
  // co: the companies on the map for "{ind} {n}개 회사의 ROE와 PBR" (this company's other share class is the same company)
  return { pts: [...peers.map((p) => ({ ...p, mine: false })), { ...me, mine: true }], a, b, pos, n: n + 1, co: companyCount([...used, s]), range: [lo, hi] };
}
// say-why 46 (Jack, 2026-12-15, answer 9b): the map above is left out because fewer than VALUE_MIN OTHER companies of the group have
// both numbers (ROE and a PBR above 0), while the company has its own ROE and PBR (without them the map is left out for another
// reason). No |ROE| cap here (#261 review B1): a peer the map leaves out only for its scale (|ROE| above 100%) is still a company with
// both numbers, so where 5 or more have them the line would not be true (the map is then out with no line, as before; its wording waits
// for Jack). The map's peers are a subset of these, so the line never shows with a map. Fewer listings means fewer companies too (two
// share classes of one company are two listings), so "비교할 회사가 5곳이 안 돼" holds. Only for a Korean or US company in an industry
// group, never a 우선주 (no figures on its page). -> true then (co.map.few where the map would be).
export function roePbrMapFew(s, group) {
  if (!s || (s.cls !== "kr" && s.cls !== "us") || !hasGroup(s) || isPreferred(s)) return false;
  if (num(s.roe) == null || !(num(s.pbr) > 0)) return false;
  const ok = (x) => x.t !== s.t && num(x.roe) != null && num(x.pbr) > 0;
  return (group || []).filter(ok).length < VALUE_MIN;
}
// 12-16 (Jack, answer H): the map above is left out only because exactly ONE other company of the group with both numbers (ROE and a PBR
// above 0) has a ROE beyond −100% to 100% (the map's scale cut): the other VALUE_MIN − 1 are inside it, so that one company alone is
// why the map has fewer than VALUE_MIN peers. The company has its own ROE and PBR; a Korean or US company in an industry group, not a
// 우선주. Where two or more are beyond it (the US hardware group on the 12-15 data: AAPL, SNDK, STX, WDC), "한 곳" would not be true, and
// where fewer would remain the map is out for too few companies (roePbrMapFew): no line from here. -> true then (co.map.oneFar).
export function roePbrMapOneFar(s, group) {
  if (!s || (s.cls !== "kr" && s.cls !== "us") || !hasGroup(s) || isPreferred(s)) return false;
  if (num(s.roe) == null || !(num(s.pbr) > 0) || roePbrMap(s, group)) return false;
  const both = (group || []).filter((x) => x.t !== s.t && num(x.roe) != null && num(x.pbr) > 0);
  const far = both.filter((x) => Math.abs(num(x.roe)) > 100);
  return far.length === 1 && both.length - far.length === VALUE_MIN - 1;
}

// 2026-12-16 (Jack's 12-16 answers, H: "Pipeline mark for the 9 dropped US groups: yes"): a company whose industry group the daily run
// dropped because fewer than 5 companies of its market are in it (data.json indSmall = that group's id, fetch_data.assign_industries;
// CRH · MLM · VMC on the 12-15 data). It has no group (hasGroup false), so every screen treats it as before; only row 48's line
// (co.fit.indFew) and the map line (co.map.few) become true for it. A company with no industry at all (FISV: no Yahoo industry) has no
// mark and gets neither. -> the listings of that dropped group in the market (engine.universe), when the data agrees with the mark: the
// company has no group of its own, no listing of the market keeps that group as its own (it really was dropped), and fewer than
// GROUP_MIN listings carry the mark. Else null (no line). Never a 우선주.
// #266 review B1: the pipeline marks a company only when no group under the dropped one was kept in that market either (the whole
// family has fewer than 5 companies: DOW, whose 정밀화학·소재 siblings were kept, gets no mark). The app has no table of parent groups,
// so it trusts the pipeline on that; what it can check is above. #266 review N1: when the data contradicts the mark, a console
// warning (once per group and data load) says so; the screen shows no line, as before.
const smallMemo = new WeakMap();
export function smallGroupOf(stocks, s) {
  if (!s || (s.cls !== "kr" && s.cls !== "us") || hasGroup(s) || isPreferred(s) || !Array.isArray(stocks)) return null;
  const g = s.indSmall;
  if (typeof g !== "string" || !hasGroup({ ind: g })) return null;
  let m = smallMemo.get(stocks);
  if (!m) { m = new Map(); smallMemo.set(stocks, m); }
  const key = s.cls + "|" + g;
  if (!m.has(key)) {
    const kept = stocks.some((x) => x && x.cls === s.cls && hasGroup(x) && x.ind === g);
    const list = universe(stocks, s.cls).filter((x) => !hasGroup(x) && x.indSmall === g);
    const bad = kept || list.length >= GROUP_MIN;
    if (bad) {
      console.warn(`[v2] ${s.t}: data.json indSmall ${JSON.stringify(g)} (${s.cls}) is not read: `
        + (kept ? "a listing of the market still has that group as its own" : `${list.length} listings carry it (${GROUP_MIN} or more)`)
        + "; no too-few line for its companies");
    }
    m.set(key, bad ? null : list);
  }
  return m.get(key);
}
// Design chat item 2 (Jack, 2026-12-17: APP · OMC · TTD · NTES · TTWO · DOW): a US company whose own fine industry group (the group the
// table first gave it, before merging up: 미디어·광고 media · 게임 game · 화학 chem) has fewer than 5 US companies, while the wider group it
// merged into was dropped although a group under it was kept (so co.fit.indFew / co.map.few would not be true: #266 review B1). The daily
// run marks it (data.json indFine = that fine group's id, fetch_data.assign_industries; computed every run, so a company whose group later
// reaches 5 loses it). -> the US listings carrying the same mark, when the data agrees with it: a US company with no group of its own,
// no indSmall, no US listing keeps that fine group as its own, and fewer than GROUP_MIN listings carry the mark. Else null (no line; a
// console warning when the data contradicts it). Never a 우선주, never a Korean company (the lines say "미국 회사"), never by ticker.
const fineMemo = new WeakMap();
export function fineGroupOf(stocks, s) {
  if (!s || s.cls !== "us" || hasGroup(s) || isPreferred(s) || s.indSmall != null || !Array.isArray(stocks)) return null;
  const g = s.indFine;
  if (typeof g !== "string" || !hasGroup({ ind: g })) return null;
  let m = fineMemo.get(stocks);
  if (!m) { m = new Map(); fineMemo.set(stocks, m); }
  if (!m.has(g)) {
    const kept = stocks.some((x) => x && x.cls === "us" && hasGroup(x) && x.ind === g);
    const list = universe(stocks, "us").filter((x) => !hasGroup(x) && x.indFine === g);
    const bad = kept || list.length >= GROUP_MIN;
    if (bad) {
      console.warn(`[v2] ${s.t}: data.json indFine ${JSON.stringify(g)} is not read: `
        + (kept ? "a US listing still has that group as its own" : `${list.length} listings carry it (${GROUP_MIN} or more)`)
        + "; no fine-group line for its companies");
    }
    m.set(g, bad ? null : list);
  }
  return m.get(g);
}
// The map line (co.map.fine) for such a company: its own ROE and a PBR above 0 (else the map is missing for lack of its own numbers,
// as before: no line). It has no group, so no map can be drawn for it.
export function roePbrMapFine(s, fine) {
  if (!s || !Array.isArray(fine) || hasGroup(s) || isPreferred(s)) return false;
  return num(s.roe) != null && num(s.pbr) > 0;
}
// The map line (co.map.few) for such a company: the same test as roePbrMapFew, on its dropped group (smallGroupOf's list): its own ROE
// and a PBR above 0, and fewer than VALUE_MIN other listings of that group with both. Always true then (the group has fewer than
// GROUP_MIN listings), never without the company's own numbers.
export function roePbrMapFewSmall(s, small) {
  if (!s || !Array.isArray(small) || hasGroup(s) || isPreferred(s)) return false;
  if (num(s.roe) == null || !(num(s.pbr) > 0)) return false;
  const ok = (x) => x.t !== s.t && num(x.roe) != null && num(x.pbr) > 0;
  return small.filter(ok).length < VALUE_MIN;
}

// KR only (US until v19.2), with the old DcfCard's own defaults (discount 10%, 5년 뒤 성장률 2%, the growth rate fading
// over the 5 years to it): g is the first year's growth. Start profit: the latest 사업보고서's net income (corp.json ni[0],
// fy). why: "us" · "notReady" (the old card's dcfReady, or no net income / shares) · "loss" · "basis" (2026-11-08: no
// basis shared with EPS, src/repair.js epsBase: no numbers, the PER/EPS line instead).
// Start profit and share count stand on EPS's basis: before the DART re-read total profit ni[0] ÷ common shares (as always);
// after it owners' profit nio3[0] (separate statements: ni[0]) ÷ epsIn.sh (common + listed preferred).
export function impliedGrowth(s, co, { disc = DCF.disc, term = DCF.term } = {}) {
  if (!s || s.cls !== "kr") return { why: "us" };
  // line 4c (Jack, 2026-12-30: "hide ... the reverse DCF"): one 사업보고서 covers under 12 months, so there is no start profit (repair.js
  // perShort). The 가치 tab's card and 직접 계산해 보기 are left out (the tab says line 4c once); 두 종목 비교's cell says it.
  if (perShort(co) || perShort(s)) return { why: "short" };
  if (!co || co.dcfReady !== true) return { why: "notReady" };
  const base = epsBase(co, 0);
  if (base.bad) return { why: "basis" };
  const ni0 = base.ni;
  const price = num(s.price);
  const sharesM = base.basis === "today" ? num(co.shm) || (num(s.cap) && price ? (s.cap * 1e12) / price / 1e6 : null) : base.sharesM;
  if (ni0 == null || !(sharesM > 0) || !(price > 0)) return { why: "notReady" };
  const inputs = { disc, term, ni0, sharesM, fy: num(co.fy), fade: DCF.fade };
  if (ni0 <= 0) return { why: "loss", ...inputs };
  const r = reverseDcf({ price, ni0, sharesM, fade: DCF.fade, disc, term });
  if (!r) return { why: "notReady" };
  return r.edge ? { edge: r.edge, ...inputs } : { g: r.g, ...inputs };
}

// 지금 가격이 가정하는 것 (v19.3e, v19.3 Part I "가치 fix"): impliedGrowth grows 순이익, so the comparison is the company's
// own past 순이익 growth, never revenue: the yearly average from the 사업보고서 two years back (corp.json ni[2]) to the
// latest (ni[0]), both above 0 (else null: the comparison is hidden, not the card). x in % a year, signed.
// 2026-11-08 (PR #89, data review of the DART re-read): on the same basis as the implied rate (src/repair.js epsBase): owners'
// profit nio3 for epsIn.b "o", ni for "s" and for files before the re-read (exactly as before); no shared basis ("t", no
// share count) -> null, and impliedGrowth is "basis" then, so the card shows the PER/EPS line instead of both bars.
export function pastNiGrowth(co) {
  const b0 = epsBase(co, 0), b2 = epsBase(co, 2);
  if (!b0 || b0.bad) return null;
  const a = b0.ni, b = b2.ni;
  if (!(a > 0) || !(b > 0)) return null;
  return { x: (Math.sqrt(a / b) - 1) * 100, fy: num(co.fy) };
}
// "…지난 2년보다 낮아요." / "…높아요." / "…지난 2년과 비슷해요.": on the numbers as shown (one decimal), 비슷 = within 3
// percentage points. g: the implied first-year rate · x: pastNiGrowth's x.
export const DCF_SIMILAR = 3;
export function dcfVs(g, x) {
  if (num(g) == null || num(x) == null) return null;
  const a = round(g, 1), b = round(x, 1);
  return Math.abs(a - b) <= DCF_SIMILAR + EPS ? "similar" : a < b ? "lower" : "higher";
}

// Receipts for 가치 자세히: price / BPS = PBR and price / EPS = PER, shown only when the arithmetic gives the number on
// screen (within the rounding of the data), never a receipt that disagrees with the ratio above it.
export function receipt(price, per, ratio, d) {
  const p = num(price), q = num(per), r = num(ratio);
  if (!(p > 0) || !(q > 0) || r == null) return null;
  const got = round(p / q, d);
  return Math.abs(got - r) <= Math.pow(10, -d) + EPS ? { price: p, per: q, value: r } : null;
}

// ---------------- say-why, batch E (Jack, 2026-12-13, his answers § 4: audit rows 14 to 21) ----------------
// Each returns whether (or which) one of Jack's lines is true for this page; the screens (company.jsx, cotabs.jsx) put the line where
// the number would be. A Korean page that already says why on its own says nothing more (ownLine): no statements at all
// (fix.noStmtFor), a 우선주 (its header line), statements not in won (fix.stmtNotWonFor) or held by the unit check (fix.unitHeldFor).
// The lines that say "사업보고서에서 … 찾지 못했어요" need a report year in the data (corp.json or data.json fy): a 사업보고서 was filed.
const ownLine = (s, co) => noStmtFor(s, co) || isPreferred(s) || stmtNotWonFor(s, co) || unitHeldFor(s, co);
const reportYear = (s, co) => (!!co && num(co.fy) != null) || num(s && s.fy) != null;

// 14 · the 출렁임 tile reads 자료가 없어요 (r: riskTile "na"). "short": no beta and no 1-year statistics at all (data.json mdd and vol
// blank): the pipeline makes beta, its error, the drawdown and the volatility only from 250 or more daily closes (fetch_data.py
// beta_fit · perf_stats · ann_vol, MIN_DAYS), so the price record is too short. "bigSe": a beta whose error is above BETA_SE_MAX
// (engine.betaBand). null otherwise: a beta blanked for another reason (a whole year halted: a drawdown of 0 with no beta; a beta past
// ±5), and a stock the pipeline marked (pxBad · spNo), which the screens send to its own line before asking.
export function riskWhyOf(s, r) {
  if (!s || !r || r.rule !== "na") return null;
  if (num(s.beta) == null) return num(s.mdd) == null && num(s.vol) == null ? "short" : null;
  return r.noBand && num(s.betaSE) != null && s.betaSE > BETA_SE_MAX ? "bigSe" : null;
}

// 15 (KR) · the 실적 tile reads 자료가 없어요 (r: earnKr "na") although a 사업보고서 was filed: every operating-profit year is blank (a
// KONEX or K-GAAP filer DART has no statements for), or a year is blank with an older one read. Not when only the oldest years are blank:
// a company younger than three reports (a spin-off, a new listing) — "찾지 못했어요" would blame a report that does not exist.
export function opMissingOf(s, co, r) {
  if (!s || s.cls !== "kr" || !co || !r || r.rule !== "na" || ownLine(s, co) || !reportYear(s, co)) return false;
  if (perShort(co) || perShort(s)) return false;     // line 4c (a 사업보고서 under 12 months): the pipeline blanked it, not "not found"
  const blank = [0, 1, 2].map((i) => !Array.isArray(r.op) || num(r.op[i]) == null);
  return blank.every(Boolean) || blank.some((b, i) => b && blank.slice(i + 1).some((x) => !x));
}

// 16 (KR) · the 가치 tile reads 자료가 없어요 (r: valueTile "na": no PBR) because the report data has no equity at all, so no BPS could be
// made. Not when the pipeline read an equity figure anywhere (eqReadOf): zero or below — 자본잠식 — or one it made no BPS from, from the
// 사업보고서 or the latest quarter's balance sheet (#252 review B1: 제일엠앤에스, whose quarterly equity is below its capital). "자료가
// 없어" would not be true there.
// eqReadOf: each field the pipeline writes only from an equity figure it read (fetch_data.py): corp.json eq (the 사업보고서's), data.json
// bps (an equity above 0, latest quarter first), the 자본잠식 check in flRan (equity and capital read, latest quarter first: imp), debt
// and roe (liabilities or net income over an equity above 0), bpsIn and roeIn (the DART re-read's equity).
const eqReadOf = (s, co) => num(co.eq) != null || num(s.bps) != null || (Array.isArray(co.flRan) && co.flRan.includes("imp"))
  || !!(co.fl && co.fl.imp) || num(co.debt) != null || num(s.debt) != null || num(co.roe) != null || num(s.roe) != null || !!co.bpsIn || !!co.roeIn;
export function pbrMissingOf(s, co, r) {
  return !!s && s.cls === "kr" && !!co && !!r && r.rule === "na" && !ownLine(s, co) && !s.pbrZero && !eqReadOf(s, co);
}
// 18c · 19 (Jack, 2026-12-15, answers 18c and 19) · the 가치 tile reads 자료가 없어요 (r: valueTile "na": no PBR) because the company's
// equity is below zero: the pipeline makes a PBR only from an equity above 0 (fetch_data.py: KR a BPS only from equity above 0; US Yahoo's
// P/B kept only between 0 and 100). KR: the 사업보고서's equity (corp.json eq) is below 0 AND the latest 자본잠식 check (the latest quarter's
// equity first) found the equity below the capital (fl.imp), so a later quarter has not turned it positive (row 16's line is not true
// here: eqReadOf). US: Yahoo's latest-quarter common stock equity (data.json qeq, the book value behind the P/B) is below 0. Not where the
// page says why already: a Korean page's own line (ownLine; PBR 0.00), a US PBR blanked for its statements' currency, for rounding to 0.00
// or for a foreign company's figures (fcur · pbrZero · fgn: their tiles and lines come first). Partial 자본잠식 (equity still above 0)
// usually keeps its PBR (036420 · 284620: no PBR on the owners' basis, and no line here, since the equity is above 0).
// 2026-12-23 (Jack: "If equity is below 0, ROE should be blank with a reason"): a US company share whose latest-quarter common equity
// (data.json qeq) is below 0. The daily run blanks its ROE and PBR then (fetch_data.us_neg_eq_blank, data.json usNegEq) and keeps qeq.
// -> "both" when the ROE and the PBR are both blank (the 12-16 line co.tiles.roePbrNeg names both), "pbr" when only the PBR is (a file
// from before that run, whose ROE is still there: pbrNeg, as before), null otherwise: equity at or above 0 or unknown, a PBR in the
// data, a PBR the page already says why for (statements not in dollars, rounding to 0.00, a foreign company's figures: their own
// lines), an ETF or fund, a Korean stock. One line per place: never pbrNeg where this is "both". A PBR in the data (Yahoo's newer book is
// positive; qeq may be a quarter old, as HPQ's on 12-22, #289 review B1) is null too: the daily run leaves that row alone.
export function usNegEqOf(s) {
  if (!s || s.cls !== "us" || !isStockLike(s) || !(num(s.qeq) < 0) || num(s.pbr) != null) return null;
  if (fcurBlankOf(s, "pbr") || pbrZeroOf(s) || fgnBlank(s, "pbr")) return null;
  return num(s.roe) == null ? "both" : "pbr";
}
// The 12-16 line's places that hang on the 가치 tile's rule (r: valueTile; its "na" is "no PBR"): the tile and the 가치 tab.
export const roePbrNegOf = (s, r) => !!r && r.rule === "na" && usNegEqOf(s) === "both";
export function pbrNegOf(s, co, r) {
  if (!s || !r || r.rule !== "na" || num(s.pbr) > 0) return false;
  if (s.cls === "kr") return !!co && !ownLine(s, co) && !s.pbrZero && num(co.eq) != null && co.eq < 0 && !!(co.fl && co.fl.imp);
  if (s.cls === "us") return usNegEqOf(s) === "pbr";
  return false;
}

// 17 · the 배당 tile reads 자료가 없어요 (r: divKr "na") because the latest 사업보고서's dividend per share is blank (data.json dps and
// dps3a[0]) although the report was filed. Not where the pipeline marked the reason (divBlankKind · divHiddenLine: their own lines).
export function dpsMissingOf(s, co, r) {
  if (!s || s.cls !== "kr" || !r || r.rule !== "na" || ownLine(s, co) || !reportYear(s, co)) return false;
  if (divBlankKind(s, co) || divHiddenLine(s, co)) return false;
  return num(s.dps) == null && (!Array.isArray(s.dps3a) || num(s.dps3a[0]) == null);
}

// 18 · 주가는 무엇으로 움직였나 reads 자료가 없어요 (d: decompose "missing", on the same co the card used). "price": no 3-year price
// change (corp.json r36: the pipeline makes it only from more than 500 daily closes). "report": EPS now, the net income two years back
// or the share count is blank. null otherwise (a price ratio that cannot be read).
// "nio" (#262, Jack 2026-12-16 E2): the only missing input is the net income two years back, which the pipeline's owners' profit check
// blanked (repair.js nioYear: co.fy − 2 is in corp.json nioChk) — his line says that year was blanked, not that the report lacked data.
export function decompWhyOf(s, co, d) {
  if (!s || s.cls !== "kr" || !co || !d || d.why !== "missing" || ownLine(s, co)) return null;
  if (num(co.r36) == null) return "price";
  // 2026-12-30 (Jack's answer 4, line 4c): EPS (and so PER) blanked because one 사업보고서 covers under 12 months (repair.js perShort)
  if (perShort(co) && num(co.eps) == null) return "short";
  const b = epsBase(co, 2);
  if (b && !b.bad && b.sharesM && num(co.eps) != null && b.ni == null && nioYear(co, 2) != null) return "nio";
  return b && !b.bad && (!b.sharesM || num(co.eps) == null || b.ni == null) ? "report" : null;
}

// 19 · 지금 가격이 가정하는 것 cannot be computed (r: impliedGrowth "notReady") because the 사업보고서's net income was not found:
// corp.json ni[0] is blank (so dcfReady is false) and so is the start profit on EPS's basis (owners' nio3). Not for a missing share
// count or price, not without a report year. #252 round 2 (batch F), the guard rows 20 and 21 have: both figures must be blank. With
// only the owners' share blank, the 실적 tab still shows the whole company's 순이익 (ni[0]), so "순이익을 찾지 못해" would contradict it
// (no card then, as for any other missing input); with only ni[0] blank, the owners' share was found.
export function dcfNoNiOf(s, co, r) {
  if (!s || s.cls !== "kr" || !co || !r || r.why !== "notReady" || ownLine(s, co) || !reportYear(s, co)) return false;
  const b = epsBase(co, 0);
  if (!b || b.bad) return false;
  return wholeNi(co, 0) == null && b.ni == null;
}

// 20 · the 지난 2년 실제 이익 bar is left out (pastNiGrowth null) while the card shows its rate (r.g), because the net income two years
// back on the same basis is blank or a loss. Not for exactly 0 (neither). #252 review S1: the basis can be the owners' share (nio3)
// while the 실적 tab shows the whole company's 순이익 (corp.json ni), so the line also needs the whole company's figure two years back to
// be blank or a loss; where the two disagree (비츠로테크: owners −8.1억, whole 223.6억) there is no line.
const noneOrLoss = (v) => v == null || v < 0;
const wholeNi = (co, i) => (Array.isArray(co.ni) ? num(co.ni[i]) : null);
export function dcfNoPastOf(co, r) {
  if (!co || !r || r.g == null || pastNiGrowth(co) || dcfNoPastNioOf(co, r) != null) return false;
  const b = epsBase(co, 2);
  return !!b && !b.bad && noneOrLoss(b.ni) && noneOrLoss(wholeNi(co, 2));
}
// #262 (Jack, 2026-12-16 E2): the same bar is left out because the pipeline's owners' profit check blanked the net income two years
// back on EPS's basis (repair.js nioYear) -> that year (his line instead of the one above), else null.
export function dcfNoPastNioOf(co, r) {
  if (!co || !r || r.g == null || pastNiGrowth(co)) return null;
  const b = epsBase(co, 2);
  return b && !b.bad && b.ni == null ? nioYear(co, 2) : null;
}

// 21 · a Korean payer with no 배당성향 (payout's exact rule): "loss" its net income on that basis is blank or below 0, "over" the cash
// dividends are more than it (above 100%). null for exactly 0, no cash-dividend total, no report year, a file before exact data, or a
// page that already says why (ownLine: the unit check has its own card there).
// #252 review S1: the basis is the owners' share (nio3) for a group company, while the 실적 tab shows the whole company's 순이익
// (corp.json ni[0]). The line shows only where that figure tells the same story: "loss" needs it blank or a loss too (현대제철: owners
// −69.2억, whole 13.9억 — no line); "over" needs it above 0 and below the dividends too (신세계: dividends 455.9억, whole 646억 — no
// line; a whole-company loss is the other story — no line).
export function payoutWhyOf(s, co) {
  if (!s || s.cls !== "kr" || !co || !exactData() || ownLine(s, co) || nioNa(co)) return null;   // #262 S1: no reason line either
  if (perShort(co) || perShort(s)) return null;    // line 4c: its own line (payoutShortOf), never 「배당금이 순이익보다 많아…」
  const po = payout(s, co);
  if (po && po.pct != null) return null;
  const { cash, ni0, fy0, pays } = payoutIn(s, co);
  const w0 = wholeNi(co, 0);
  if (po && po.out != null) return po.out > 100 && w0 > 0 && cash > w0 ? "over" : null;
  if (!pays || !(cash > 0) || fy0 == null) return null;
  return noneOrLoss(ni0) && noneOrLoss(w0) ? "loss" : null;
}

// ---------------- 공시 tab (KR, disc.json) ----------------
// This company's 임원·주요주주 reports (90 days) and its 국민연금 5% filing, newest first. Amounts are estimates: shares x
// today's close (disc.json amt is the same estimate rounded to 0.1억원; it is not the trade price).
const ymd = (d) => (typeof d === "string" && /^\d{8}$/.test(d) ? `${d.slice(0, 4)}-${d.slice(4, 6)}-${d.slice(6, 8)}` : null);
export function discFor(disc, s) {
  if (!disc || !s || s.cls !== "kr") return null;
  const px = num(s.price);
  const rows = (Array.isArray(disc.insider) ? disc.insider : [])
    .filter((x) => x && x.t === s.t && Number.isInteger(x.q) && x.q !== 0 && ymd(x.d))
    .map((x) => ({ rc: x.rc, date: ymd(x.d), nm: typeof x.nm === "string" ? x.nm : "", pos: typeof x.pos === "string" && x.pos !== "-" ? x.pos : "",
      q: x.q, won: px > 0 ? Math.abs(x.q) * px : null }))
    .sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0));
  const side = (xs) => ({ n: xs.length, won: px > 0 ? xs.reduce((a, x) => a + x.won, 0) : null });
  const n0 = (Array.isArray(disc.nps) ? disc.nps : []).find((x) => x && x.t === s.t && num(x.rt) != null && ymd(x.d)) || null;
  return { rows, buys: side(rows.filter((x) => x.q > 0)), sells: side(rows.filter((x) => x.q < 0)),
    nps: n0 ? { rt: n0.rt, chg: num(n0.chg), date: ymd(n0.d) } : null, asOf: typeof disc.asOf === "string" ? disc.asOf : null };
}

// The 공시 tab's content date and freshness, as the old app's 공시·수급 shows it: the newest filing in the file (newest),
// not the run date (asOf); stale when the file was published more than STALE_DAYS ago. listOk false = today's filing list
// did not come in, so the rows stop at newest: stale, counted from newest (at least a day). now: ms (tests).
export function discDate(disc, now = Date.now()) {
  if (!disc) return null;
  const newest = typeof disc.newest === "string" && /^\d{4}-\d{2}-\d{2}$/.test(disc.newest) ? disc.newest : null;
  const DAY = 86400000;
  const pub = Date.parse(disc.publishedAt || "");
  const sincePub = Number.isFinite(pub) ? Math.floor((now - pub) / DAY) : null;
  const sinceNewest = newest ? Math.floor((now - Date.parse(newest + "T00:00:00+09:00")) / DAY) : null;
  if (disc.listOk === false) return { date: newest, stale: true, days: Math.max(1, sinceNewest ?? 1), listOk: false };
  const stale = sincePub == null || sincePub > STALE_DAYS;
  return { date: newest, stale, days: stale ? sincePub : 0, listOk: true };
}

// ---------------- holdings ----------------
// Every saved portfolio that holds this stock today (the daily check's evaluation): [{ deckId, name, x }].
export function holdingsOf(ev, decks, t) {
  if (!ev || !ev.ok) return [];
  const out = [];
  for (const de of ev.decks) {
    if (!de || !de.ok) continue;
    const x = de.holdings.find((h) => h.t === t);
    const deck = (decks || []).find((d) => d.id === de.id);
    if (x && deck) out.push({ deckId: de.id, name: deck.name, x, deck });
  }
  return out;
}

// ---------------- fallback logo mark (Part G) ----------------
// Ten fixed colours (white letters read at 4.5:1 or more on each; no apricot, no price red or blue, no status amber),
// one per code by a stable hash, so a company keeps its colour everywhere.
export const MARK_COLORS = ["#1C2B45", "#2F5D62", "#3D5A3C", "#5B4A8B", "#6B4E3D", "#46536B", "#7A3E5D", "#355C7D", "#5E5A2E", "#4B3F72"];
export function markColor(code) {
  let h = 2166136261;
  for (const ch of String(code || "")) { h ^= ch.codePointAt(0); h = Math.imul(h, 16777619) >>> 0; }
  return MARK_COLORS[h % MARK_COLORS.length];
}
export function markLetter(name, code) {
  const n = String(name || code || "").trim();
  const ch = n ? String.fromCodePoint(n.codePointAt(0)) : "";
  return /[a-z]/.test(ch) ? ch.toUpperCase() : ch;
}
