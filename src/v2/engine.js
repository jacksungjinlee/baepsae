// ================= 2.0 deck engine (v18.3 Part B) =================
// Pure functions, no React and no Korean text: screens turn the codes returned here into copy from src/copy/v2.js.
// Spec: docs/tasks/v18.3-2.0-beta.md Part B; sizing docs/REDESIGN.md section 4.3; rules section 4.2 + Part C table.
// Unit tests: tests/test_v2_engine.py (run through Node).
//
// Principles kept here:
// - Rank within each market (KR and US separately). Never rank by a blank: a stock blank on any card that has points
//   is left out and counted. "Not applicable" (financial companies on the stability card) is not a blank.
// - A missing industry group is never treated as one group (no shared cap, no "max 2" between ungrouped stocks).
// - Limits are never relaxed silently: settings that cannot all hold return { ok: false, clash: [...] }.
// - No estimates for missing inputs: features whose data is missing are switched off by the screens.

import { R2022 } from "./y2022.js";

export const NA = "na";                                        // card does not apply to this stock (not a blank)
// Financial companies (stability card "해당 없음", no debt-ratio rules). The data contract (v17.5.1) fixes this set;
// "fin" is the umbrella group 금융 that small financial groups merge into. Change it here only.
export const FINANCIAL_INDS = ["bank", "insurance", "securities", "finance", "fin"];
export const HOLDING_IND = "holding";
export const LIQ_FLOOR_EOK = 5;          // 5억원 of 20-day average trading value (KR val20; US val is a 3-month average)
export const LIQ_SHARE = 0.1;            // a position may be at most 10% of one day's average trading value
export const IND_CAP = 1 / 3;            // one industry group at most 1/3 of the deck
export const MAX_PER_IND = 2;            // at most 2 stocks per industry group
export const TILT = [0.6, 1.4];          // tilts stay within 0.6-1.4x of an equal weight
export const BANDS = [0.75, 1.25, 1.4];  // weight bands (REDESIGN 4.1)
export const MIN_PER_STOCK_MAN = 20;     // step 4: warn when the amount gives less than 20만원 per stock
// Debt ratio rules apply to Korean company shares only: KR debt = liabilities / equity (DART), while US debt is
// debt / equity (Yahoo), a different ratio. The US label waits for Jack's wording (pending strings).
export const DEBT_CAUTION = 100;         // 주의할 점: debt ratio above 100% (KR, not financials)
export const DEBT_EXCLUDE = 200;         // 빼기 switch: debt ratio above 200% (KR, not financials)
export const hasKrDebt = (s) => s.cls === "kr" && !isFin(s) && num(s.debt) != null;
export const CUSHION_ASSETS = [{ t: "114260", share: 0.5 }, { t: "132030", share: 0.5 }]; // KODEX KTB 3Y, KODEX gold futures (H)
export const PINNED_MAX = 3;
export const COUNT_RANGE = [5, 30];
const EPS = 1e-9;

// Catch-all ids are never an industry group (no peer comparison, no shared cap, no "max 2").
export const NOT_GROUPS = ["etc", "other"];

export const num = (v) => (typeof v === "number" && Number.isFinite(v) ? v : null);
// v19.1c (Jack, 2026-11-07): today's change (d1, % between the last two official closes) of a stock priced at today's close.
// A US stock priced at an earlier close (and, 2026-11-19, a Korean stock at its last confirmed close when today's could not be
// confirmed by two sources) carries pxd (its own price date, data.json) and no d1: any d1 it did carry would be
// about another day, so it is never read (no change shown, no 큰 움직임, no peer dot). Keyed off pxd being there, never
// off the market (379800 is cls "us" with a KRX price). Every d1 reader in 2.0 goes through this.
export const todayD1 = (s) => (s && s.pxd == null ? num(s.d1) : null);
// 2026-11-14 (Jack, design chat 2026-11-08 · dart-gaps §9): a Korean listing that did not trade on the price date (data.json noTrade:
// that day's KRX listing row has volume 0, open 0 and trading value 0; a halt, or a KONEX day without trades). Its d1 is blank, never
// 0.00%, and the screens say "{md} 거래 없음 (거래정지일 수 있어요)" where its change would be (fixnote.jsx DayNote).
export const noTradeOf = (s) => !!s && s.cls === "kr" && s.noTrade === true && s.pxd == null;
// A Korean stock whose d1 is blank for another reason (data.json d1Why range · new · prev: beyond ±30%, no row the day before, no
// usable file the day before; files before 2026-11-14 carry no reason): "오늘 등락률은 받지 못했어요." in the same places. Never a US
// stock (a blank d1 there comes with pxd, the stock's own close date, which its own line names).
export const d1MissingOf = (s) => !!s && s.cls === "kr" && s.pxd == null && num(s.d1) == null && s.noTrade !== true;
// The change a holding's value made today, for a portfolio's 오늘 only: d1, or for a stock with no trade its reference price's change
// (data.json ntD1: the official close moved without a trade, 0 for a halt; never shown as a change). null: unknown.
export const valueD1 = (s) => {
  const d = todayD1(s);
  return d != null ? d : noTradeOf(s) ? num(s.ntD1) : null;
};
export const hasGroup = (s) => typeof s.ind === "string" && s.ind.length > 0 && !NOT_GROUPS.includes(s.ind);
export const isFin = (s) => hasGroup(s) && FINANCIAL_INDS.includes(s.ind);
export const isPreferred = (s) => s.cls === "kr" && typeof s.t === "string" && !s.t.endsWith("0");  // KRX: common shares end in 0
// The common share of a Korean preferred share (say-why 22, Jack 2026-12-13): the same code with its last character 0, the pair the
// pipeline uses (fetch_data.py is_preferred · kr_ind_pref_copy: t[:5] + "0"), when that listing is in today's data and has a company
// page (stocklist.isCompany's rule: a Korean or US listing that is not an ETF or fund). byT: data.json stocks by code. -> the row, or null.
export const prefCommonOf = (s, byT) => {
  if (!s || !isPreferred(s) || s.t.length !== 6 || !byT || typeof byT.get !== "function") return null;
  const c = byT.get(s.t.slice(0, 5) + "0");
  return c && (c.cls === "kr" || c.cls === "us") && c.etf !== true && !c.fund ? c : null;
};
export const isStockLike = (s) => (s.cls === "kr" || s.cls === "us") && !s.fund && s.etf !== true;
export const inUniverse = (s) => isStockLike(s) && !isPreferred(s) && num(s.price) > 0;

// US preferred and depositary shares come in through the NASDAQ list looking like companies (STRC, a variable-rate
// preferred filed under software with a 12% yield; GOOGM·GOOGN, depositary shares of Alphabet preferred stock). The daily
// run leaves them out (fetch_data.py us_preferred_reason); this is the same rule on the names and tickers the app has, so
// data published before that rule behaves the same. They are recognised by name or ticker only, never by a missing
// market cap (Jack, 2026-11-03): a real company whose market cap is missing for a day stays in, as a blank.
// The patterns are character-for-character the same as fetch_data.py's (a test checks). No lookbehind: older iPhones
// can't parse it, and one unparseable pattern would stop the whole app.
// Worked out once per loaded stock list (the data is loaded once), so the console line names them once, not on every
// settings change.
export const US_PREF_NAME = /preferred (stock|share|securit)|\bpfd\b|variable rate|fixed[- ]to[- ]floating|[\d.]+%\s*series\b|\bnotes? due\b/i;
export const US_DEPOSITARY = /depositary shar| - deposit/i;
export const US_ADR = /american deposit/i;
export const US_PREF_TICKER = /-P[A-Z]?$|^[A-Z]{4}[MNOP]$/;
export function usPreferredReason(s) {
  for (const n of [s.nk, s.ne]) {
    if (typeof n !== "string" || !n) continue;
    const m = n.match(US_PREF_NAME);
    if (m) return `name '${m[0]}'`;
    if (US_DEPOSITARY.test(n) && !US_ADR.test(n)) return "name 'Depositary Shares'";
  }
  if (typeof s.t === "string" && US_PREF_TICKER.test(s.t)) return "ticker";
  return null;
}
const usPrefMemo = new WeakMap();
export function usPreferredLike(stocks) {
  if (usPrefMemo.has(stocks)) return usPrefMemo.get(stocks);
  const found = stocks.filter((s) => s.cls === "us" && isStockLike(s)).map((s) => [s.t, usPreferredReason(s)]).filter(([, why]) => why);
  const out = new Set(found.map(([t]) => t));
  if (out.size) console.warn(`[v2] left out as US preferred or depositary shares (by name or ticker): ${out.size} · ${found.map(([t, why]) => `${t} (${why})`).join(", ")}`);
  usPrefMemo.set(stocks, out);
  return out;
}

// The stocks of one market that can be ranked.
export function universe(stocks, mk) {
  const out = mk === "us" ? usPreferredLike(stocks) : null;
  return stocks.filter((s) => s.cls === mk && inUniverse(s) && !(out && out.has(s.t)));
}

// ---------------- one company, two listings (Jack, 2026-11-08: "one company = one") ----------------
// A count that says 회사 counts companies, not listings. The US list carries some companies twice, once per share class
// (GOOG · GOOGL, FOX · FOXA, NWS · NWSA on 2026-11-08). data.json has no company id for a US stock (the pipeline keeps
// Yahoo's short name and market cap; no CIK, no class field), so two US listings are one company when both hold:
//   1. the same name (nk: Yahoo's short name, compared without case and extra spaces), and
//   2. the same total share count: Yahoo gives every class the market cap of the whole company at that class's own price,
//      so cap ÷ price is the company's share count for each of them (within SAME_CO_SHARES; cap is rounded to 0.001조원).
// Both, because names alone can collide (Yahoo cuts short names at 31 characters) and share counts alone collide by chance
// (HON and HONA, a 1:1 spin-off, 2026-11-08). A pair with the same name and a different share count, or with no cap, stays
// two companies (logged once per stock list: shareClassNote). Korean listings are never merged: in the universe a Korean
// company is its common share (preferred shares are left out, isPreferred). Stock-level counts (종목) are not changed.
export const SAME_CO_SHARES = 0.005;
const coName = (s) => (s && s.cls === "us" && typeof s.nk === "string" ? s.nk.trim().replace(/\s+/g, " ").toLowerCase() : "");
const coShares = (s) => { const c = num(s.cap), p = num(s.price); return c > 0 && p > 0 ? c / p : null; };
export function sameCompany(a, b) {
  if (!a || !b) return false;
  if (a === b || a.t === b.t) return true;
  const n = coName(a);
  if (!n || n !== coName(b)) return false;
  const x = coShares(a), y = coShares(b);
  return x != null && y != null && Math.abs(x - y) <= SAME_CO_SHARES * Math.max(x, y);
}
// How many companies a list of stocks is: listings of one company (sameCompany) count once.
export function companyCount(stocks) {
  const byName = new Map();
  let n = 0;
  for (const s of stocks || []) {
    if (!s) continue;
    const name = coName(s);
    if (!name) { n += 1; continue; }
    const seen = byName.get(name);
    if (seen && seen.some((x) => sameCompany(x, s))) continue;
    n += 1;
    if (seen) seen.push(s); else byName.set(name, [s]);
  }
  return n;
}
// The share classes in a stock list, named once per list in the console (no silent merging): the pairs counted as one
// company, and the same-name pairs kept apart (a different share count, or no cap). -> { one: [[t, t]], apart: [[t, t]] }
const classMemo = new WeakMap();
export function shareClassNote(stocks) {
  if (!Array.isArray(stocks)) return { one: [], apart: [] };
  if (classMemo.has(stocks)) return classMemo.get(stocks);
  const byName = new Map();
  for (const s of universe(stocks, "us")) {
    const name = coName(s);
    if (name) byName.set(name, [...(byName.get(name) || []), s]);
  }
  const one = [], apart = [];
  for (const list of byName.values()) {
    for (let i = 0; i < list.length; i++) {
      for (let j = i + 1; j < list.length; j++) (sameCompany(list[i], list[j]) ? one : apart).push([list[i].t, list[j].t]);
    }
  }
  const out = { one, apart };
  classMemo.set(stocks, out);
  if (one.length) console.warn(`[v2] one company, two listings (every count of companies counts it once; counts of stocks unchanged): ${one.map((p) => p.join(" = ")).join(", ")}`);
  if (apart.length) console.warn(`[v2] same name but not the same share count (or no market cap), so counted as separate companies: ${apart.map((p) => p.join(" · ")).join(", ")}`);
  return out;
}

// ---------------- settings ----------------
export const CARDS = [
  { id: "value", field: { kr: "vz", us: "vz" }, dir: 1 },
  { id: "div", field: { kr: "divYield", us: "dy" }, dir: 1 },
  { id: "divGrowth", pending: true },
  { id: "growth", field: { kr: "g3", us: "g3" }, dir: 1 },
  { id: "profit", field: { kr: "roe", us: "roe" }, dir: 1 },
  { id: "stable", field: { kr: "debt", us: "debt" }, dir: -1, finNA: true },
  { id: "lowVol", field: { kr: "lz", us: "lz" }, dir: 1 },
  { id: "trend", field: { kr: "mz", us: "mz" }, dir: 1 },
  { id: "payout", pending: true },
  { id: "large", field: { kr: "cap", us: "cap" }, dir: 1 },
];
export const POINTS_TOTAL = 10;
export const POINTS_MAX = 5;

// Starting decks: points from Jack's mockup (spec table). hidden = not shown in the beta.
export const DECKS = [
  { id: "steadyDiv", points: { div: 4, divGrowth: 3, stable: 2, lowVol: 1 }, hidden: true },   // needs 배당 성장
  { id: "deepValue", points: { value: 5, stable: 3, profit: 2 } },
  { id: "garp", points: { growth: 4, value: 3, profit: 3 } },
  { id: "quality", points: { profit: 4, stable: 3, large: 3 } },
  { id: "cheapQuality", points: { profit: 5, value: 5 }, hidden: true },                     // until 가치 includes PER
  { id: "strict", points: { profit: 4, value: 3, stable: 3 }, strict: "strict" },
  { id: "lowVol", points: { lowVol: 4, stable: 3, div: 3 } },
  { id: "trend", points: { trend: 5, growth: 3, profit: 2 } },
  { id: "payout", points: { payout: 4, value: 3, div: 3 }, hidden: true },
  { id: "theme", points: { growth: 3, trend: 3, profit: 2, stable: 2 }, hidden: true },     // needs themes
  { id: "krUs", points: { profit: 3, value: 2, div: 2, stable: 2, lowVol: 1 }, mix: "k55" },
  { id: "income", points: { div: 5, stable: 3, lowVol: 2 } },
  { id: "divGrowth", points: { divGrowth: 5, profit: 3, stable: 2 }, hidden: true },
];
export const STRICT = [{ id: "loose", top: null }, { id: "normal", top: 50 }, { id: "strict", top: 30 }, { id: "very", top: 10 }];
export const MIX = [{ id: "kr", kr: 1 }, { id: "k73", kr: 0.7 }, { id: "k55", kr: 0.5 }, { id: "k37", kr: 0.3 }, { id: "us", kr: 0 }];
export const METHODS = ["calm", "even", "conviction"];
export const MAX_PCTS = [10, 15, 20, 25];
export const CUSHIONS = [0, 10, 20, 30];
export const EXCLUDE_LIVE = ["loss", "debt", "noDiv", "holding"];
export const EXCLUDE_PENDING = ["warned", "young", "china", "sin"];

export const strictTop = (id) => (STRICT.find((x) => x.id === id) || STRICT[1]).top;
export const mixKr = (id) => (MIX.find((x) => x.id === id) || MIX[1]).kr;

export function defaultSettings() {
  return { deck: null, points: {}, strict: "normal", exclude: { loss: false, debt: false, noDiv: false, holding: false },
    amountMan: 0, mix: "k73", count: 6, method: "even", maxPct: 20, cushion: 0, name: "", pinned: [] };
}

export function applyDeck(settings, deckId) {
  const d = DECKS.find((x) => x.id === deckId);
  const base = { ...settings, deck: deckId || null, points: {}, strict: "normal", mix: settings.mix };
  if (!d) return base;
  return { ...base, points: { ...d.points }, strict: d.strict || "normal", mix: d.mix || settings.mix };
}

export const pointsUsed = (points) => CARDS.reduce((a, c) => a + (c.pending ? 0 : points[c.id] || 0), 0);
export const activeCards = (points) => CARDS.filter((c) => !c.pending && (points[c.id] || 0) > 0);

// ---------------- features ----------------
// A field counts as live when at least one relevant record carries it. Until then the feature that needs it is hidden.
export function detectFeatures(data, corp, macro) {
  const stocks = (data && data.stocks) || [];
  const kr = stocks.filter((s) => s.cls === "kr");
  const comps = (corp && corp.companies) || [];
  return {
    etf: stocks.some((s) => Object.prototype.hasOwnProperty.call(s, "etf")),
    ind: kr.some((s) => hasGroup(s)),
    val20: kr.some((s) => num(s.val20) != null),
    d1: kr.some((s) => num(s.d1) != null),
    fy: comps.some((c) => num(c.fy) != null),
    dps0: kr.some((s) => s.dps === 0),
    idxHist: !!(macro && macro.idxHist && typeof macro.idxHist === "object"),
  };
}
export const BUILD_NEEDS = ["ind", "dps0", "val20", "fy", "etf"];
export const missingForBuild = (f) => BUILD_NEEDS.filter((k) => !f[k]);

// ---------------- the data's shape: v19.1b (PR #50) ----------------
// From the first v19.1b publish on, data.json carries a top-level divCheck (the split check's counts). Its presence means
// the file has the exact fields: Korean stocks dps3a (the 3 report years' dividend per share on today's share basis),
// dpsF, divSt (same · adj · nc not comparable · nd not derivable · zero) and dyt (today's-close yield, dps3a[0] ÷ price,
// blank when it could not be verified), and every stock with a beta has betaSE and betaN. Files published before that
// have none of these: then the app keeps its earlier behaviour exactly (the 1/3x-3x cross-check and the 1.8x split guard
// below, no Korean dividend trend, no beta number). Never a mix: one file is read one way.
// Set once per load by load.js resolveLoad (setDataShape); tests set it themselves. Read it through exactData().
let EXACT_DATA = false;
// say-why (#241 review, 2026-12-14): the Korean stocks whose dividend check the pipeline could not finish or found its dividend table
// off (data.json divCheck: proof.failT a lookup that failed, proof.dataT the table disagrees with the share counts or lacks a piece,
// why.failT the reason lookup failed, raw.contra · prefOnly · dpsBad a year it blanked because the table contradicted itself). Their
// divSt "nc" may come from the table, not from a share count that changed: divShareChanged leaves them out. Set with the shape.
let DIV_UNSURE = new Set();
const tickers = (x) => (Array.isArray(x) ? x.filter((t) => typeof t === "string")
  : x && typeof x === "object" ? Object.keys(x) : []);
function divUnsureOf(d) {
  const c = hasDivCheck(d) ? d.divCheck : null;
  if (!c) return new Set();
  const o = (k) => (c[k] && typeof c[k] === "object" && !Array.isArray(c[k]) ? c[k] : {});
  return new Set([...tickers(o("proof").failT), ...tickers(o("proof").dataT), ...tickers(o("why").failT),
    ...tickers(o("raw").contra), ...tickers(o("raw").prefOnly), ...tickers(o("raw").dpsBad)]);
}
// #291 review (2026-12-24): data.json usYNoDebt ({v, zero, unknown}, fetch_data.us_debt_rec) marks a file whose US debt marks (yNo
// "debt") follow the 12-24 rule: none for a company Yahoo reports no debt for (total debt 0), none where the reason is not known yet
// (Yahoo details saved before total debt was asked for). A file written before it may mark a company that has no debt at all, so the
// US debt line (co.earn.usNo, named for 차입금 비율) shows only on a file with the record (company.js usDebtNoOf). Set with the shape.
let US_DEBT_RULE = false;
export const usDebtRuleOf = (d) => {
  const r = d && typeof d === "object" && !Array.isArray(d) ? d.usYNoDebt : null;
  return !!(r && typeof r === "object" && !Array.isArray(r) && Number.isInteger(r.v) && r.v >= 1);
};
export const usDebtRule = () => US_DEBT_RULE;
export const hasDivCheck = (d) => !!(d && typeof d === "object" && !Array.isArray(d) && d.divCheck && typeof d.divCheck === "object"
  && !Array.isArray(d.divCheck));
export function setDataShape(data) { EXACT_DATA = hasDivCheck(data); DIV_UNSURE = divUnsureOf(data); US_DEBT_RULE = usDebtRuleOf(data); return EXACT_DATA; }
export const exactData = () => EXACT_DATA;
// fn() with the engine reading `data` its own way, then the shape it had before, even if fn throws (hold.js: a check run
// on fetched data that is not on screen yet, 2026-11-08). -> what fn returns.
export function withDataShape(data, fn) {
  const prev = EXACT_DATA, prevUnsure = DIV_UNSURE, prevDebt = US_DEBT_RULE;
  EXACT_DATA = hasDivCheck(data);
  DIV_UNSURE = divUnsureOf(data);
  US_DEBT_RULE = usDebtRuleOf(data);
  try { return fn(); } finally { EXACT_DATA = prev; DIV_UNSURE = prevUnsure; US_DEBT_RULE = prevDebt; }
}

// Exact data only. A Korean history is comparable year to year when the split check put every paying year on today's
// share basis: divSt same (no change), adj (a split or bonus issue, adjusted by its exact factor) or zero (no dividend
// in any of the 3 years). nc (an uneven share change: rights issue, merger, spin-off) and nd (the factor could not be
// derived) are not comparable: no trend, no 배당 감소, no cut check, never a guessed one.
export const DIV_COMPARABLE = ["same", "adj", "zero"];
const three = (a) => (Array.isArray(a) ? [0, 1, 2].map((i) => num(a[i])) : null);
export const divStOf = (s, co) => (s && typeof s.divSt === "string" ? s.divSt : co && typeof co.divSt === "string" ? co.divSt : null);
// dps3a [this report, last year, two years ago] in won per today's share (data.json, else corp.json's copy). null = absent.
export const dps3aOf = (s, co) => three(s && Array.isArray(s.dps3a) ? s.dps3a : co && Array.isArray(co.dps3a) ? co.dps3a : null);
// The comparable history (exact data, Korean stocks, divSt same · adj · zero), else null. Each year rounded to whole won
// (dps3a carries 2 decimals after an uneven factor, e.g. 333.33): every comparison (the trend, 배당 감소, the daily cut
// check) and every number shown from it are whole won, so a split never reads as "주당 100원 → 100원".
export function krDivHistory(s, co) {
  if (!EXACT_DATA || !s || s.cls !== "kr" || !DIV_COMPARABLE.includes(divStOf(s, co))) return null;
  const a = dps3aOf(s, co);
  return a ? a.map((x) => (x == null ? null : Math.round(x))) : null;
}
// say-why 9 to 13 (Jack, 2026-12-13; #241 review 2026-12-14): THE rule for "this Korean stock's share count changed", the only case
// the screens say "주식 수가 바뀌어 …" / "주식 수가 바뀐 …". Exact data, divSt "nc" (the split check found an uneven change: a rights
// issue, merger or spin-off sized one), and nothing says the "nc" came from the dividend table instead: no pipeline mark other than
// 1 (Jack's 11-08 line: the count changed and no filing gives the ratio) or 2 (a 주주배정 rights issue), so not 3 (the table disagrees
// with the share counts) or 4 (the filings lack a piece), and not a stock whose check failed or whose table was off (DIV_UNSURE).
// divSt "nd" (the factor could not be derived) never: the count may not have changed (spec ≠ code, for Jack).
export function divShareChanged(s, co = null) {
  if (!EXACT_DATA || !s || s.cls !== "kr" || divStOf(s, co) !== "nc") return false;
  const ln = typeof s.dvLine === "number" ? s.dvLine : null;
  if (ln != null && ln !== 1 && ln !== 2) return false;
  return !DIV_UNSURE.has(s.t);
}
// ... and year i of the report (0 this report, 1 last year, 2 two years ago) could not be put on today's share basis
// (dps3a[i] blank): the year the change makes unreadable. A year on today's basis is never "changed", even for an "nc" stock
// whose change came in another year (HMM, 효성, OCI: the last two years compare, the change was two years back).
export const divNcYear = (s, co, i) => divShareChanged(s, co) && (dps3aOf(s, co) || [null, null, null])[i] == null;
// The shares each year's dividend was paid on, by the report's own figures (#249; Jack's rule, 2026-12-16 evening: a cut verdict
// that may exist only because the share count changed is a wrong verdict, and a wrong verdict is worse than none): corp.json cash3
// (현금배당금총액, 억원) ÷ dps3 (won per share as the report gave it). Two paying years are on one share basis only when those
// counts are within DIV_SHARES_DRIFT (fetch_data.py DRIFT_TOL: how far the count may move in a year through 자기주식 매입·소각).
// Further apart, a share count change sits between them even when the pipeline put both on today's basis with factor 1 (a
// 주주배정 rights issue: 신한알파리츠 97.5M -> 130.5M, +34%, and 디앤디플랫폼리츠 +37% between 2024 and 2025 on the 12-16 data), and
// a rights issue below the market price lowers what each share is worth, so a smaller dividend per share need not be a cut.
// -> "same" (both within the band, or one of the two years paid 0: nothing to count, unless the other year's total is 0 or less),
//    "apart" (both totals known, further apart than the band), or null (a year without its report figure, or a paying year
//    without its total: cannot tell, so not compared).
export const DIV_SHARES_DRIFT = 0.15;      // fetch_data.py DRIFT_TOL
const rawDps3Of = (s, co) => three(s && Array.isArray(s.dps3) ? s.dps3 : co && Array.isArray(co.dps3) ? co.dps3 : null);
const cash3Of = (co) => three(co && Array.isArray(co.cash3) ? co.cash3 : null) || [null, null, null];
// The shares paid in year i (later) and year i + 1 (earlier), in 억 ÷ 원 units (the same on both sides, so only their ratio is
// read), or null when either year did not pay more than 0 or has no total above 0.
function paidCounts(s, co, i) {
  const r = rawDps3Of(s, co), cash = cash3Of(co);
  if (!r) return null;
  const paid = (j) => (r[j] != null && r[j] > 0 && cash[j] != null && cash[j] > 0 ? cash[j] / r[j] : null);
  const later = paid(i), earlier = paid(i + 1);
  return later == null || earlier == null ? null : { later, earlier };
}
export function divPaidShares(s, co, i) {
  const r = rawDps3Of(s, co);
  if (!r || r[i] == null || r[i + 1] == null) return null;
  if (r[i] === 0 || r[i + 1] === 0) {
    // #249 review round 2 (S-a): nothing to count, unless the paying year's own total is 0 or less, which contradicts its figure
    // per share (국전's table shape): not compared, so case (b) cannot read it as a cut to 0 either (a blank total stays "same")
    const cash = cash3Of(co);
    const contra = (j) => r[j] > 0 && cash[j] != null && cash[j] <= 0;
    return contra(i) || contra(i + 1) ? null : "same";
  }
  const n = paidCounts(s, co, i);
  if (!n) return null;
  return Math.abs(n.later / n.earlier - 1) <= DIV_SHARES_DRIFT ? "same" : "apart";
}
// #249 review S2: inside the band, a smaller dividend per share that the rise in shares paid can explain. The later year (b) is
// below the earlier one (a), in whole won as the cut check compares them, and b >= a x N_earlier / N_later, i.e. the total paid
// did not fall (a 주식배당 inside the band: 10% more shares, then 100 -> 95). Never a cut: the cut check gives no verdict there.
// Shares paid that stayed level or fell can never meet this (b would have to be at least a).
function divDropWithinShareRise(s, co, i) {
  const d = dps3aOf(s, co), n = paidCounts(s, co, i);
  if (!d || !n || d[i] == null || d[i + 1] == null) return false;
  const a = Math.round(d[i + 1]), b = Math.round(d[i]);
  return b < a && b >= a * n.earlier / n.later;
}
// Years i and i + 1 both on today's share basis as the report gave them (dps3a present, and that year's factor dpsF exactly 1 or
// the year paid 0): never a recalculated figure (#249 review, SHOULD 2). divCutPairs case (b) needs this.
function asReportedPair(s, co, i) {
  const a = dps3aOf(s, co), r = rawDps3Of(s, co);
  if (!a || !r) return false;
  const F = three(s && Array.isArray(s.dpsF) ? s.dpsF : co && Array.isArray(co.dpsF) ? co.dpsF : null) || [null, null, null];
  const ok = (j) => a[j] != null && ((a[j] === 0 && r[j] === 0) || F[j] === 1);
  return ok(i) && ok(i + 1);
}
// say-why 9: the 배당 삭감 rule compares this report with last year, so "주식 수가 바뀌어 작년 배당과 비교할 수 없어요." only when one
// of those two years is the unreadable one. Both on today's basis (the change was two years back): not this reason (#241 review),
// unless both are as the report gave them and were paid on clearly different numbers of shares (divPaidShares "apart", #249:
// the share count changed between them, which is the only reason the cut check leaves them out; the two REITs on the 12-16
// data), or were paid on more shares by at least the drop (divDropWithinShareRise, #249 review S2: the cut check gives no verdict
// there because the share count changed). A recalculated year (탑런토탈솔루션) keeps the generic line as before; a divSt "nd"
// stock never gets this line (divShareChanged is "nc" only), so an "nd" stock in the S2 case keeps the generic 준비 중 line.
export const divNcVsLastYear = (s, co) => divNcYear(s, co, 0) || divNcYear(s, co, 1)
  || (divShareChanged(s, co) && asReportedPair(s, co, 0)
    && (divPaidShares(s, co, 0) === "apart" || divDropWithinShareRise(s, co, 0)));
// #249 review B1 (2026-12-16): stocks whose share count changed after the earlier kept year's dividend record date, where the
// published data cannot show it yet (data.json splitsKr.sdiv.held lists only the newest 30 of its 280 rows, and the 주식배당
// switch is off). Code -> Y: the last year whose cash dividend was paid on fewer shares than today (the stock's newest 주식배당
// in data/kr_sdiv_seed.csv has its record date on 31 December of Y, and its new shares did not get Y's cash dividend). Years up
// to Y are "held": they are not on today's share count, even where the pipeline's band let it put them there with factor 1.
// divCutPairs leaves out every pair that includes a held year (the earlier year fy - i - 1 is Y or older), so the cut check
// (후보 고르기, 매수 계획, both daily checks) never sets a pre-주식배당 figure beside a post-주식배당 one with nothing saying so, and the
// 배당 tab never shows Jack's line (co.div.twoYears) where it would not be true: Jack's rule for this case (2026-12-16 evening) is
// to leave the page as it was. These stocks therefore show exactly what main shows (준비 중 with its line, the years line, no
// bars) until a report moves past Y. The source rows in data/kr_sdiv_seed.csv (code, 배당락, record date, new shares per share,
// rcept_no):
//   094170 동운아나텍  2024-12-27 · 2024-12-31 · 0.1  · 20241226900323
//   083550 케이엠      2024-12-27 · 2024-12-31 · 0.05 · 20241220900251, and 2025-12-29 · 2025-12-31 · 0.05 · 20251219900369
// The other 22 pages the two years showed on the 12-16 data have no share count event in any of the repo's lists (the 주식배당,
// 무상증자, split and hold seeds, data.json splits and splitsKr) after their 2024 record date. #263 (the 주식배당 switch-on)
// replaces this list with a data rule. tests/test_div_two_years.py checks every row against the seed, so the list cannot drift.
export const DIV_TWO_YEARS_HOLD = new Map([["094170", 2024], ["083550", 2025]]);
// 배당 삭감, the #241 follow-up: the cut check reads two years at a time, so a Korean stock whose history is not
// comparable as a whole (divSt nc · nd) still gets a real result for a pair of years that can honestly be compared:
//   (b) both years on today's share basis (dps3a[i] and dps3a[i + 1] present) AND both as the report gave them: that year's factor
//       (dpsF) exactly 1, or the year paid 0. The uneven change was in another year (HMM 600 → 700, 효성 3,000 → 5,000, OCI 2,200 → 0
//       on the 12-11 data). A year recalculated for a split or bonus issue (dpsF not 1, e.g. 탑런토탈솔루션's 100 → 50 after a 1:1
//       무상증자) is never compared here: the 배당 삭감 rule has no line saying a figure was recalculated (#249 review, SHOULD 2), so
//       that pair stays 준비 중 as before. AND (#249, 2026-12-16 evening) the two years were paid on about the same number of
//       shares by the report's own figures (divPaidShares "same"; a year that paid 0 needs no count; a paying year without its
//       total is not compared): 신한알파리츠 175 → 173 and
//       디앤디플랫폼리츠 139 → 126 straddle a rights issue, so they stay 준비 중 (with say-why 9's line: divNcVsLastYear);
//       AND (#249 review S2) a drop the rise in shares paid can explain is no verdict (divDropWithinShareRise: the total paid
//       did not fall, so the smaller figure per share may come only from more shares; 준비 중, with say-why 9's line for an "nc"
//       stock, divNcVsLastYear, and the generic line otherwise);
//   (a) the later year paid nothing (dps3 and dps3a both 0: the 사업보고서's table says "-") after a year that paid more than 0 as
//       reported (dps3[i + 1] > 0): a cut to 0 is a cut on any share basis (삼성SDI 1,000 → 0). The earlier year is the report's own
//       figure (won per share of that year), never converted; raw: true marks it. Its 현금배당금총액 (corp.json cash3) must be
//       blank or above 0 (#249 review S1): a paying year whose total is 0 contradicts its own figure per share (국전 on the 12-16
//       data: 10원 a share in 2024 with a total of 0), so that pair is not compared, as divPaidShares refuses such a year (in
//       case b too, since review round 2: a year on today's basis whose total is 0 is never read as a cut to 0 there either).
// Never a pair that includes a held year (DIV_TWO_YEARS_HOLD, above: a 주식배당 the data cannot show yet), in either case.
// Never for a stock whose dividend table the pipeline itself doubts: a mark other than 1 · 2 (dvLine 3: the table disagrees with
// the share counts, which is how a 차등배당 company's 소액주주 figure shows; 4: the filings lack a piece) or DIV_UNSURE (a check that
// failed, a table that was off, a year blanked as contradictory), as divShareChanged. Never a 우선주 (no dividend history) or a US
// stock. A company that has not filed this year's report yet is not a 0: its report year (fy) is still last year's, and a blank
// (dps3 null: no row in the table) is never read as 0.
// -> [this report vs last year, last year vs two years ago], each { a: the earlier year, b: the later year } in whole won or null
//    (that pair cannot be compared); null when this does not apply (not exact data, not Korean, a comparable history: krDivHistory).
export function divCutPairs(s, co = null) {
  if (!EXACT_DATA || !s || s.cls !== "kr" || isPreferred(s)) return null;
  const st = divStOf(s, co);
  if (st !== "nc" && st !== "nd") return null;
  const ln = typeof s.dvLine === "number" ? s.dvLine : null;
  if ((ln != null && ln !== 1 && ln !== 2) || DIV_UNSURE.has(s.t)) return null;
  // 2026-12-24: never a stock whose fiscal period is shorter than 12 months (data.json dvPer: line 1a · 1b · 1c): its years are
  // periods, not years, so the daily 배당 삭감 check keeps its 준비 중 line for it (Jack, 2026-12-23: out of scope for now)
  if (typeof s.dvPer === "number") return null;
  const a = dps3aOf(s, co);
  const r = three(s && Array.isArray(s.dps3) ? s.dps3 : co && Array.isArray(co.dps3) ? co.dps3 : null);
  if (!a || !r) return null;
  const cash = cash3Of(co);
  const held = DIV_TWO_YEARS_HOLD.get(s.t), fy = fyOf(s, co);
  return [0, 1].map((i) => {
    if (held != null && (fy == null || fy - i - 1 <= held)) return null;
    if (asReportedPair(s, co, i) && divPaidShares(s, co, i) === "same")
      return divDropWithinShareRise(s, co, i) ? null : { a: Math.round(a[i + 1]), b: Math.round(a[i]) };
    if (a[i] === 0 && r[i] === 0 && r[i + 1] != null && r[i + 1] > 0 && (cash[i + 1] == null || cash[i + 1] > 0))
      return { a: Math.round(r[i + 1]), b: 0, raw: true };
    return null;
  });
}
// The 배당 tab's two years (Jack's decision of 2026-12-16 evening, #249): a Korean payer whose share count changed
// (divShareChanged: divSt "nc" with no pipeline mark other than 1 · 2, not unsure) where only the oldest year could not be put on
// today's share count: this report and last year are the cut check's first pair as the report gave them (divCutPairs case b:
// dps3a present, that year's factor exactly 1 or a year that paid 0, and both paid on about the same number of shares by the
// report's own figures, divPaidShares), and the year two back has a report figure (dps3 > 0) but no figure on today's share count
// (dps3a blank). The company page then compares those two years like any other stock, with Jack's line naming the year left out
// (co.div.twoYears). A payer only (this report above 0, so never divCutPairs' cut to 0, case a).
// Never: divSt "nd" (the factor could not be derived, so the share count may not have changed: divShareChanged), a recalculated
// year, a blank year, a year two back that is on today's share count, a 우선주 or a US stock (divCutPairs leaves both out), and
// never two years paid on clearly different numbers of shares or without the report's totals (divCutPairs gives no pair: a
// share count change sits between them too: 신한알파리츠 and 디앤디플랫폼리츠 keep #241's years line), and never a stock on
// DIV_TWO_YEARS_HOLD while its last year is a held year (divCutPairs gives no first pair then).
// -> [this report, last year, null] in whole won, or null.
export function divTwoYears(s, co = null) {
  if (!divShareChanged(s, co)) return null;
  const p = (divCutPairs(s, co) || [])[0];
  const a = dps3aOf(s, co);
  const r = rawDps3Of(s, co);
  if (!p || !(p.b > 0) || !a || a[2] != null || !r || !(r[2] > 0)) return null;
  return [p.b, p.a, null];
}
// Today's-close yield from the exact check (%): dyt when it is a number from 0 to 30 (DY_MAX), else null (not verified).
export function dytOf(s) {
  const y = num(s && s.dyt);
  return y != null && y >= 0 && y <= DY_MAX ? y : null;
}
// 2026-12-24 (Jack, 2026-12-23, A3 · A5 · line 1b): a Korean payer whose 사업보고서 periods are shorter than 12 months (리츠 대부분)
// and whose full-year yield the pipeline computed by Jack's rule (fetch_data.kr_per_year_step): the per-share cash dividends whose
// record date (배당기준일) falls in the 12 months up to the price date, added (dpsY, won per share), over today's close -> dyt, with
// dvYn the number added (2 or more) and dvPer 2, and no dvLine (the gate takes that dyt only on the stocks its record divCheck.per.yr
// names). -> { y, n, sum } or null (not that case, an older file, or the three fields do not agree with the price). The screens show
// it with line 1b, co.div.periodYear ({n}).
// 2026-12-31 (Jack, 12-30, line 6d): with year.cut = [latest, previous] (won per share, data.json dvCut, from the pipeline's record) when the
// latest dividend added is under half of the one before it: the screens put line 6d (co.div.periodCut) next to that yield. Only two positive
// finite numbers with latest × 2 < previous; else no cut (and the yield shows as before).
const DIV_YEAR_TOL = 0.011;          // validate_data.DIV_TOL: dyt is rounded to 2 decimals
export function krDivYear(s) {
  if (!EXACT_DATA || !s || s.cls !== "kr" || s.dvPer !== 2 || typeof s.dvLine === "number") return null;
  const y = dytOf(s), sum = num(s.dpsY), p = num(s.price), n = s.dvYn;
  if (y == null || !(sum > 0) || !(p > 0) || !Number.isInteger(n) || n < 2) return null;
  if (Math.abs((sum / p) * 100 - y) > DIV_YEAR_TOL) return null;
  const c = Array.isArray(s.dvCut) && s.dvCut.length === 2 ? s.dvCut.map(num) : null;
  return c && c[0] > 0 && c[1] > 0 && c[0] * 2 < c[1] ? { y, n, sum, cut: c } : { y, n, sum };
}
// Exact data: THE rule for "this Korean stock's dividend is checked", used by every reader (the company page's 배당 tile and
// tab, the 배당 card's rank, 후보 고르기's receipts, the plan's 연 배당금, 100만원어치, 배당성향 needs a payer). The split
// check alone decides (dyt, dps3a), never the report's own yield (dy): a report yield that disagrees is not a reason to
// hide or to zero anything. -> null (no dps in the data: nothing known) or
//   { zero: true, y }          the latest report paid nothing (dps 0): y = dyt (0, or null without a price)
//   { zero: false, y, now }    a payer: y = dyt and now = dps3a[0] (won per today's share) when both are verified, else
//                              both null (not verified: no yield, no amount, never ranked or summed as 0)
//   { zero: false, y, now: null, year }   2026-12-24 (Jack, 2026-12-23, A3 · line 1b): a payer whose fiscal period is shorter than
//                              12 months and whose full-year yield the pipeline computed (krDivYear): y = that dyt, year = { y, n, sum }.
//                              year.sum (dpsY) is won per today's share: the pipeline shows it only with no share-count event inside the
//                              window and each decision's 배당금총액 ÷ 1주당 배당금 within 0.9-1.1x today's listed shares (#293 review S1). So
//                              the plan's 연 배당금 (annualDividend) and 100만원어치 (company.js perMillionKr) use year.sum. now stays null: it
//                              is one 사업보고서's dividend (the 1주당 배당 figure with its report year and the bars read it), and the daily
//                              cut check skips every short-period stock (divCutPairs).
export function krDivState(s, co = null) {
  const dps = num(s && s.dps);
  if (!s || s.cls !== "kr" || dps == null) return null;
  const y = dytOf(s);
  if (dps === 0) return { zero: true, y };
  const year = krDivYear(s);
  if (year) return { zero: false, y: year.y, now: null, year };
  const a = (dps3aOf(s, co) || [null])[0];
  return y != null && a != null && a > 0 ? { zero: false, y, now: a } : { zero: false, y: null, now: null };
}

// Beta with its estimation-error band (exact data only; Part O.1 of docs/tasks/v19.3-portfolio-pictures-accounts.md).
// low = beta - 2 x betaSE, high = beta + 2 x betaSE. A betaSE above 0.5 is a broken price history (PR #50's gate treats
// it so): no band, and the beta is not used. Without betaSE there is no band either. -> { beta, se, lo, hi } or null.
export const BETA_SE_MAX = 0.5;
export function betaBand(s) {
  if (!EXACT_DATA) return null;
  const b = num(s && s.beta), se = num(s && s.betaSE);
  if (b == null || se == null || se < 0 || se > BETA_SE_MAX) return null;
  return { beta: b, se, lo: b - 2 * se, hi: b + 2 * se };
}

// ---------------- values ----------------
// v19.1a review: a Korean dividend per share (DART 주당 현금배당금) is not always per today's share. A split after the
// report, or a filing that put the total dividend in the per-share row, makes dps / today's close absurd (와이엔텍
// 28,593,458%, 미원화학 40.2% with a reported 4.76%). The same report's own cash-dividend yield (dy, checked by the
// publication gate) is the cross-check: dps / close must sit within 1/3x-3x of dy (dy is at that year's price, so price
// moves since then are allowed), and 0 means 0 on both. With no dy to check against, dps / close is used as before.
export const DPS_AGREE = [1 / 3, 3];
// A yield above 30% is not believed (fetch_data.py applies the same limit to Yahoo's US yields): such a dy is unknown.
export const DY_MAX = 30;
export const okDy = (s) => { const y = num(s && s.dy); return y != null && y >= 0 && y <= DY_MAX ? y : null; };
export function dpsAgrees(s) {
  const d = num(s && s.dps), y = num(s && s.dy), p = num(s && s.price);
  if (d == null) return false;
  if (d === 0) return y == null || y === 0;
  if (y == null) return true;
  if (!(y > 0) || y > DY_MAX || !(p > 0)) return false;
  const r = ((d / p) * 100) / y;
  return r >= DPS_AGREE[0] && r <= DPS_AGREE[1];
}
// The Korean dividend-trend switch (Jack, 2026-11-05: never say a dividend was cut because of a stock split). The Korean
// per-share history (dps3, from the latest 사업보고서) is not split-adjusted and the data has no per-report share count,
// so a split reads exactly like a cut. While this is false, nothing turns that history into a trend, a cut or a raise:
// the company page's 배당 tile (company.js divKr, which re-exports this), the 후보 고르기 caution (cautions: no 배당 감소,
// and 배당 is not named among the checks that ran), the dividend-cut rule on 매수 계획 (plan.jsx shows it as 준비 중) and
// the daily check (rules.js evalDiv: 준비 중, counted in "자동으로 확인할 자료가 아직 없는 규칙"; a cut the user already
// confirmed stays 규칙 깨짐). The rule book saved at 샀어요 (ruleBook) is the same in both states, with its purchase-time
// baseline, so a deck bought while this is off is checked once it is on. US is not affected (it has no per-share history).
// Defined here, the module every other one imports, so there is one switch and no import cycle. Both states are tested.
// v19.1b: the pipeline now gives the split-adjusted history (dps3a, PR #50). With such a file (exactData) the trend is on
// from dps3a for every comparable stock (krDivHistory) and this switch is not read; it governs only files published
// before v19.1b, whose raw dps3 mixes share bases across splits, and stays off for them.
export const KR_DIV_TREND = false;

// dps / today's close (%) for Korean stocks, only when dps agrees with the report's yield (dpsAgrees). null otherwise.
// Exact data (v19.1b): the pipeline's today's-close yield dyt instead (dps3a[0] ÷ price, blank when not verified). It is
// what the 배당 card ranks on (cardRaw): a blank is never ranked, never read as 0.
export function krDivYield(s) {
  if (EXACT_DATA) { const st = krDivState(s); return st ? st.y : null; }
  const d = num(s && s.dps), p = num(s && s.price);
  return d == null || !(p > 0) || !dpsAgrees(s) ? null : (d / p) * 100;
}
// KR yield on today's price (the company page, Jack 2026-11-05; defined here and re-exported by company.js): the latest
// 사업보고서's dividend per share ÷ today's close (data.json price, the pxDate close), the same inputs as the 100만원 line,
// so the two always agree. Only a dps the card trusts: it agrees with that report's own yield (dpsAgrees, 1/3x-3x: a
// split after the report or a total filed in the per-share row fails it) and gives at most 30% a year (DY_MAX). A payer
// whose report gives no yield can't be cross-checked, so no yield either (review: a split after such a report would go
// unseen). Otherwise null: the yield is hidden, never the report-year yield instead. dps 0 with a price -> 0.
// Interim split guard (Jack, 2026-11-05), until the pipeline brings split-adjusted dividends: today's yield at 1.8x the
// report's own yield or more is hidden too. A 2:1 split after the report doubles dps ÷ close, which the 1/3x-3x check lets
// through; the data has no report-year share count to tell a split from a price fall (fetch_data.py eps is today's).
export const SPLIT_GUARD = 1.8;
// The one predicate (the company page's yield, 100만원 line, 배당성향 and console count; the plan's expected dividend): a
// payer whose dividend per share may predate a split. true when dps > 0 and the report gives no yield to check against,
// or today's yield / the report's >= 1.8.
// Exact data (v19.1b): no guard. The split check itself decides, and dyt is blank where it could not verify the basis.
export function splitGuarded(s) {
  if (EXACT_DATA) return false;
  const d = num(s && s.dps), dy = num(s && s.dy), y = krDivYield(s);
  if (!(d > 0)) return false;
  if (dy == null) return true;
  return dy > 0 && y != null && y / dy >= SPLIT_GUARD - EPS;
}
// Exact data (v19.1b): krDivState's yield (dyt, 0-30%), else null. Older files: as above.
export function krYieldToday(s) {
  if (EXACT_DATA) { const st = krDivState(s); return st ? st.y : null; }
  if (splitGuarded(s)) return null;
  const y = krDivYield(s);
  return y != null && y <= DY_MAX ? y : null;
}

export function cardRaw(s, card) {
  if (card.finNA && isFin(s)) return NA;
  const f = card.field[s.cls === "us" ? "us" : "kr"];
  if (f === "divYield") return krDivYield(s);
  return num(s[f]);
}

// KR: 20-day average (val20); US: the 3-month average (val). Both 억원. null = unknown.
export const liquidity = (s) => (s.cls === "kr" ? num(s.val20) : num(s.val));

// A price in won: a dollar price times fx. Dollars by the row's currency (ccy "USD", the rule pf.js usdOf and the old app
// use), never by cls alone (round-2 review, Z1): 379800 KODEX 미국S&P500 is cls "us" but priced in won on KRX. Every row of
// data.json gives a US price its ccy; a row with no currency at all (a hand-made or older file) falls back to its market,
// except a KRX code (six digits), which is always won. On today's data this changes 379800 only.
const KRX_CODE = /^\d{6}$/;
export const isUsdPrice = (s) => !!s && (s.ccy != null ? s.ccy === "USD" : s.cls === "us" && !KRX_CODE.test(String(s.t || "")));
export function priceWon(s, fx) {
  const p = num(s.price);
  if (p == null) return null;
  if (isUsdPrice(s)) return num(fx) != null ? p * fx : null;
  return p;
}

// Percentile score 0-100 within the list (ties share the average rank); higher = better on that card.
export function percentileScores(list, card) {
  const vals = [];
  for (const s of list) {
    const v = cardRaw(s, card);
    if (typeof v === "number") vals.push([s.t, v * card.dir]);
  }
  vals.sort((a, b) => a[1] - b[1]);
  const n = vals.length, out = new Map();
  let i = 0;
  while (i < n) {
    let j = i;
    while (j + 1 < n && vals[j + 1][1] === vals[i][1]) j++;
    const rank = (i + j) / 2 + 1;
    for (let k = i; k <= j; k++) out.set(vals[k][0], (100 * rank) / n);
    i = j + 1;
  }
  return out;
}

export function exclusionsHit(s) {
  const hit = [];
  const opm = num(s.opm), debt = num(s.debt);
  if (opm != null && opm < 0) hit.push("loss");
  if (hasKrDebt(s) && debt > DEBT_EXCLUDE) hit.push("debt");
  if (s.cls === "kr" && s.dps === 0) hit.push("noDiv");
  if (s.ind === HOLDING_IND) hit.push("holding");
  return hit;
}

export function marketsOf(settings) {
  const k = mixKr(settings.mix);
  return [...(k > 0 ? ["kr"] : []), ...(k < 1 ? ["us"] : [])];
}

// ---------------- screening ----------------
// Universe -> liquidity floor -> 빼기 switches -> blanks left out -> strictness cut-off -> score order.
// pool (v19.3c Part D): the stocks still in after the steps before any 기준 (universe -> trading-value floor -> 빼기, in
// the markets of the Korea:US mix), the number 포트폴리오 만들기 shows while no card has points. 꼭 담을 종목 are left
// out of it as they are of survivors (they join the list on their own), so pool >= survivors always holds.
export function screen(stocks, settings) {
  const active = activeCards(settings.points);
  const top = strictTop(settings.strict);
  const pinned = new Set(settings.pinned || []);
  const res = { markets: {}, blanks: 0, survivors: 0, pool: 0, poolCo: 0, liqOut: 0, excludeCounts: { loss: 0, debt: 0, noDiv: 0, holding: 0 }, active: active.map((c) => c.id) };
  shareClassNote(stocks);
  for (const mk of marketsOf(settings)) {
    const uni = universe(stocks, mk);
    const pct = Object.fromEntries(active.map((c) => [c.id, percentileScores(uni, c)]));
    const surv = [], inPool = [];
    let blanks = 0, pool = 0;
    for (const s of uni) {
      const liq = liquidity(s);
      if (liq == null) { blanks++; continue; }
      if (liq < LIQ_FLOOR_EOK) { res.liqOut++; continue; }
      const ex = exclusionsHit(s);
      for (const k of ex) res.excludeCounts[k]++;
      if (ex.some((k) => settings.exclude[k])) continue;
      if (pinned.has(s.t)) continue;
      pool++;
      inPool.push(s);
      if (!active.length) continue;
      let blank = false, cut = false, wsum = 0, psum = 0;
      const scores = {};
      for (const c of active) {
        const raw = cardRaw(s, c);
        if (raw === NA) { scores[c.id] = NA; continue; }
        if (raw == null) { blank = true; break; }
        const sc = pct[c.id].get(s.t);
        scores[c.id] = sc;
        if (top != null && !(sc > 100 - top + EPS)) cut = true;
        wsum += settings.points[c.id] * sc;
        psum += settings.points[c.id];
      }
      if (blank) { blanks++; continue; }
      if (psum === 0 || cut) continue;
      surv.push({ t: s.t, s, scores, total: wsum / psum });
    }
    surv.sort((a, b) => b.total - a.total || (a.t < b.t ? -1 : 1));
    const poolCo = companyCount(inPool);
    res.markets[mk] = { survivors: surv, blanks, universe: uni.length, pool, poolCo };
    res.blanks += blanks;
    res.survivors += surv.length;
    res.pool += pool;
    res.poolCo += poolCo;
  }
  return res;
}

// The pool before any 기준 for these settings (the points are ignored): screen()'s own steps, so it can never disagree
// with the list the next steps use.
export const poolCount = (stocks, settings) => screen(stocks, { ...settings, points: {} }).pool;

// What 포트폴리오 만들기's 내 점수 meter counts (v19.3c Part D): with points, the length of screen()'s result list (every
// market's survivors); with none, the pool. Never an estimate. res: a screen() result for the same settings.
export function meterCount(res) {
  if (!res.active.length) return { pool: true, n: res.pool };
  return { pool: false, n: Object.values(res.markets).reduce((a, m) => a + m.survivors.length, 0) };
}
// The same list counted by company (Jack, 2026-11-08: "one company = one"): the 내 점수 meter's "지금 기준이면 회사 {n}개가
// 남아요", its struck-through count before the points (res.poolCo) and the guide's "회사가 {n}개로 줄었어요" say 회사. Two
// share classes of one company (companyCount) count once; the markets never share a company. The bottom bar's "조건에 맞는
// 종목 {n}개" counts stocks and stays meterCount.
export function meterCompanies(res) {
  if (!res.active.length) return { pool: true, n: res.poolCo };
  return { pool: false, n: Object.values(res.markets).reduce((a, m) => a + companyCount(m.survivors.map((x) => x.s)), 0) };
}

export function topOverall(res, n) {
  return Object.values(res.markets).flatMap((m) => m.survivors).sort((a, b) => b.total - a.total || (a.t < b.t ? -1 : 1)).slice(0, n);
}

// The card that adds the most to a stock's score (for the one-line reason "배당 95점").
export function bestCard(item, points) {
  let best = null;
  for (const [id, sc] of Object.entries(item.scores)) {
    if (sc === NA) continue;
    const v = (points[id] || 0) * sc;
    if (!best || v > best.v) best = { id, score: sc, v };
  }
  return best;
}

// How many core stocks per market: closest to the mix that the max-per-stock limit can hold.
export function splitCounts(settings) {
  const N = settings.count, P = (settings.pinned || []).length, coreN = Math.max(0, N - P);
  const k = mixKr(settings.mix);
  if (k >= 1) return { kr: coreN, us: 0 };
  if (k <= 0) return { kr: 0, us: coreN };
  if (coreN < 2) return { kr: coreN, us: 0 };
  const coreW = (1 - settings.cushion / 100) * (coreN / N), maxW = settings.maxPct / 100, ideal = coreN * k;
  let best = null;
  for (let n = 1; n <= coreN - 1; n++) {
    const ok = n * maxW >= coreW * k - EPS && (coreN - n) * maxW >= coreW * (1 - k) - EPS;
    const d = Math.abs(n - ideal);
    if (ok && (!best || d < best.d - EPS)) best = { n, d };
  }
  const n = best ? best.n : Math.min(coreN - 1, Math.max(1, Math.round(ideal)));
  return { kr: n, us: coreN - n };
}

// Per market that needs stocks, with that market's own count:
//   zero  = nothing passed (block) · short = fewer than the stocks it must fill (block: 후보 고르기 could not be filled)
//   few   = fewer than 2x the stocks needed (warning only)
export function survivorCheck(res, counts) {
  const markets = [];
  for (const mk of Object.keys(res.markets)) {
    const need = counts[mk] || 0, have = res.markets[mk].survivors.length;
    if (need <= 0) continue;
    if (have === 0) markets.push({ mk, have, need, state: "zero" });
    else if (have < need) markets.push({ mk, have, need, state: "short" });
    else if (have < 2 * need) markets.push({ mk, have, need, state: "few" });
  }
  const block = markets.some((x) => x.state === "zero" || x.state === "short");
  return { zero: markets.some((x) => x.state === "zero"), block, few: markets.some((x) => x.state === "few"), markets };
}

// 후보 고르기: top 2 x n per market (pinned excluded). If the industry limits (max 2 per group, group <= 1/3 at
// equal weights) would leave fewer than n pickable names among them, further pickable survivors are added.
export function candidates(res, counts, pinnedStocks = [], settings = null) {
  const out = {};
  const picked = [];
  for (const mk of Object.keys(res.markets)) {
    const need = counts[mk] || 0, list = [];
    let got = 0;
    for (const c of res.markets[mk].survivors) {
      if (list.length >= 2 * need && got >= need) break;
      const pickable = got < need && !canAdd(c.s, picked, pinnedStocks, counts, settings);
      if (list.length < 2 * need || pickable) list.push(c);
      if (pickable) { got++; picked.push(c.s); }
    }
    out[mk] = list;
  }
  return out;
}

export function indCounts(list) {
  const m = new Map();
  for (const s of list) if (hasGroup(s)) m.set(s.ind, (m.get(s.ind) || 0) + 1);
  return m;
}

// Pre-select n per market in score order, keeping every industry limit (see canAdd). Returns the picked codes and,
// when a market cannot be filled, which limits stopped it (blocked: [{ code: "industry" | "indCap", ind, indName }]).
export function preselect(cands, counts, pinnedStocks, settings = null) {
  const picked = [], stopped = [];
  for (const mk of Object.keys(cands)) {
    let n = 0;
    for (const c of cands[mk]) {
      if (n >= (counts[mk] || 0)) break;
      const why = canAdd(c.s, picked.map((x) => x.s), pinnedStocks, counts, settings);
      if (why === "industry" || why === "indCap") { stopped.push({ code: why, ind: c.s.ind, indName: c.s.indName }); continue; }
      if (why) continue;
      picked.push(c);
      n++;
    }
  }
  const short = Object.keys(cands).some((mk) => picked.filter((x) => x.s.cls === mk).length < (counts[mk] || 0));
  const seen = new Set();
  const blocked = short ? stopped.filter((x) => { const k = x.code + x.ind; if (seen.has(k)) return false; seen.add(k); return true; }) : [];
  return Object.assign(picked.map((x) => x.t), { short, blocked });
}

// Can this stock be added? -> null, "market" (that market is full), "industry" (2 already in its group, pinned
// included) or "indCap" (sizing could not keep its group at 1/3 or less: checked with size() itself, the open slots
// of each market filled with neutral ungrouped stand-ins, so the answer matches what 매수 계획 will do).
export function canAdd(stock, pickedStocks, pinnedStocks, counts, settings = null) {
  const inMk = pickedStocks.filter((s) => s.cls === stock.cls).length;
  if (inMk >= (counts[stock.cls] || 0)) return "market";
  if (!hasGroup(stock)) return null;
  const same = [...pickedStocks, ...pinnedStocks].filter((s) => hasGroup(s) && s.ind === stock.ind);
  if (same.length >= MAX_PER_IND) return "industry";
  if (settings && !industryFits([...pickedStocks, stock], pinnedStocks, counts, settings)) return "indCap";
  return null;
}

export function industryFits(stocks, pinnedStocks, counts, settings) {
  const picks = stocks.map((s) => ({ t: s.t, s, total: 50 }));
  for (const mk of ["kr", "us"]) {
    const open = (counts[mk] || 0) - stocks.filter((s) => s.cls === mk).length;
    for (let i = 0; i < open; i++) picks.push({ t: `__open_${mk}_${i}`, s: { t: `__open_${mk}_${i}`, cls: mk }, total: 50 });
  }
  // 안전자산(채권·금) 비중도 실제 sizing 처럼 넣어요 — 빼면 업종 비중이 실제보다 커 보여 담을 수 있는 조합을 막았어요 (리뷰 3차)
  const cushion = settings.cushion > 0 ? [{ s: { t: "__cushion", cls: "bond", etf: true }, share: 1 }] : [];
  const r = size({ picks, pinned: pinnedStocks, cushion, settings, amountWon: 0 });
  return r.ok || !r.clash.some((p) => p.code === "ind" || p.code === "indCount");
}

// Can this stock be pinned (꼭 담을 종목)? -> null | "full" | "industry" (a third stock in one group)
export function canPin(stock, pinnedStocks) {
  if (pinnedStocks.length >= PINNED_MAX) return "full";
  if (hasGroup(stock) && pinnedStocks.filter((s) => hasGroup(s) && s.ind === stock.ind).length >= MAX_PER_IND) return "industry";
  return null;
}

// ---------------- sizing (REDESIGN 4.3) ----------------
// Weights w_i = min(cap_i, k * base_i) with sum = total; k found by bisection. Returns null if the caps cannot hold total.
export function cappedFill(base, caps, total) {
  if (total <= EPS) return base.map(() => 0);
  const capSum = caps.reduce((a, b) => a + b, 0);
  if (capSum < total - 1e-7) return null;
  if (capSum <= total + 1e-12) return caps.slice();
  const at = (k) => base.map((b, i) => Math.min(caps[i], k * b));
  const sum = (w) => w.reduce((a, b) => a + b, 0);
  let lo = 0, hi = 1;
  while (sum(at(hi)) < total && hi < 1e15) hi *= 2;
  for (let it = 0; it < 200; it++) {
    const mid = (lo + hi) / 2;
    if (sum(at(mid)) < total) lo = mid; else hi = mid;
  }
  return at(hi);
}

// Multipliers with mean 1, each within [lo, hi]: m_i = clip(r_i + c) with r = raw / mean(raw), c found by bisection.
export function boundedTilts(raw, lo = TILT[0], hi = TILT[1]) {
  const n = raw.length;
  if (!n) return [];
  const mean = raw.reduce((a, b) => a + b, 0) / n;
  const r = raw.map((x) => (mean > 0 && Number.isFinite(x) ? x / mean : 1));
  const g = (c) => r.reduce((acc, x) => acc + Math.min(hi, Math.max(lo, x + c)), 0) / n - 1;
  let a = lo - Math.max(...r), b = hi - Math.min(...r);
  for (let it = 0; it < 200; it++) {
    const c = (a + b) / 2;
    if (g(c) < 0) a = c; else b = c;
  }
  const c = (a + b) / 2;
  return r.map((x) => Math.min(hi, Math.max(lo, x + c)));
}

function steadiness(stocks) {
  const inv = stocks.map((s) => { const v = num(s.vol); return v != null && v > 0 ? 1 / v : null; });
  const ok = inv.filter((x) => x != null);
  const mean = ok.length ? ok.reduce((a, b) => a + b, 0) / ok.length : null;
  // extremes pulled to the average: halfway between the stock's own figure and the group's mean (no vol -> neutral 1)
  return inv.map((x) => (x == null || !mean ? 1 : 0.5 * (x / mean) + 0.5));
}

function rawTilts(items, method) {
  const sc = items.map((x) => Math.max(1, x.total || 0));
  const mean = sc.reduce((a, b) => a + b, 0) / (sc.length || 1);
  const fit = sc.map((x) => x / mean);
  const st = steadiness(items.map((x) => x.s));
  if (method === "calm") return { raw: st, st };
  if (method === "conviction") return { raw: fit, st };
  return { raw: fit.map((f, i) => 0.5 * f + 0.5 * st[i]), st };
}

// picks: [{ t, s, total }] (core picks, any market); pinned: [stock]; cushion: [{ s, share }] (all cushion assets).
export function size({ picks, pinned = [], cushion = [], settings, amountWon }) {
  const N = picks.length + pinned.length;
  const maxW = settings.maxPct / 100, cushW = settings.cushion / 100, stockW = 1 - cushW;
  const k = mixKr(settings.mix);
  const clashOut = (parts) => ({ ok: false, clash: dedupe(parts) });
  if (N === 0) return clashOut([{ code: "count", n: 0 }]);
  if (cushW > 0 && !cushion.length) return clashOut([{ code: "cushion", pct: settings.cushion }]);   // the safety funds are not in the data
  const counts = indCounts([...picks.map((p) => p.s), ...pinned]);
  const over = [...counts.entries()].filter(([, n]) => n > MAX_PER_IND);
  if (over.length) {
    const named = (g) => [...picks.map((p) => p.s), ...pinned].find((s) => s.ind === g);
    return clashOut(over.map(([g]) => ({ code: "indCount", ind: g, indName: named(g).indName })));
  }
  const liqCap = (s) => {
    if (!(amountWon > 0)) return Infinity;
    const l = liquidity(s);
    return l == null ? 0 : (LIQ_SHARE * l * 1e8) / amountWon;
  };
  const eDeck = stockW / N;
  const items = [];
  // pinned: an equal share of the stock part, still capped
  let pinnedSum = 0;
  for (const s of pinned) {
    const cap = Math.min(maxW, liqCap(s));
    const w = Math.min(eDeck, cap);
    pinnedSum += w;
    items.push({ t: s.t, s, kind: "pinned", w, cap, why: w < eDeck - EPS ? (cap === maxW ? "max" : "liq") : null });
  }
  const core = stockW - pinnedSum;
  const groups = [];
  for (const mk of ["kr", "us"]) {
    const share = mk === "kr" ? k : 1 - k;
    const members = picks.filter((p) => p.s.cls === mk);
    const T = core * share;
    if (T > EPS && !members.length) return clashOut([{ code: "mix" }]);
    if (!members.length) continue;
    const e = T / members.length;
    const { raw, st } = rawTilts(members, settings.method);
    const m = boundedTilts(raw);
    const g = { mk, T, e, share, members: members.map((p, i) => ({ ...p, m: m[i], st: st[i], base: e * m[i],
      capMax: maxW, capLiq: liqCap(p.s), capTilt: TILT[1] * e })) };
    groups.push(g);
  }
  const frozen = new Map();          // t -> weight fixed by the industry cap
  const indFrozen = new Set();
  let weights = new Map();
  for (let iter = 0; iter < 40; iter++) {
    weights = new Map();
    for (const g of groups) {
      const fixedSum = g.members.reduce((a, x) => a + (frozen.has(x.t) ? frozen.get(x.t) : 0), 0);
      const free = g.members.filter((x) => !frozen.has(x.t));
      const rem = g.T - fixedSum;
      for (const x of g.members) if (frozen.has(x.t)) weights.set(x.t, frozen.get(x.t));
      if (!free.length) {
        if (Math.abs(rem) > 1e-7) return clashOut(groupClash(g, free, indFrozen, N, settings));
        continue;
      }
      const caps = free.map((x) => Math.min(x.capMax, x.capLiq, x.capTilt));
      const w = cappedFill(free.map((x) => x.base), caps, rem);
      if (!w) return clashOut(groupClash(g, free, indFrozen, N, settings));
      free.forEach((x, i) => weights.set(x.t, w[i]));
    }
    // industry cap over every stock (pinned + core); ungrouped stocks never share a cap
    const sums = new Map();
    const all = [...items.map((x) => ({ t: x.t, s: x.s, w: x.w, pinned: true })),
      ...groups.flatMap((g) => g.members.map((x) => ({ t: x.t, s: x.s, w: weights.get(x.t) || 0, pinned: false })))];
    for (const x of all) if (hasGroup(x.s)) sums.set(x.s.ind, (sums.get(x.s.ind) || 0) + x.w);
    const viol = [...sums.entries()].filter(([, v]) => v > IND_CAP + 1e-7);
    if (!viol.length) break;
    for (const [ind] of viol) {
      const mem = all.filter((x) => x.s.ind === ind);
      const pin = mem.filter((x) => x.pinned).reduce((a, x) => a + x.w, 0);
      const coreMem = mem.filter((x) => !x.pinned);
      const coreSum = coreMem.reduce((a, x) => a + x.w, 0);
      const room = IND_CAP - pin;
      if (room < -1e-9 || coreSum <= EPS) {
        return clashOut([{ code: "count", n: N }, ...cappedInds(indFrozen, all), { code: "ind", ind, indName: mem[0].s.indName }]);
      }
      const scale = room / coreSum;
      for (const x of coreMem) { frozen.set(x.t, x.w * scale); indFrozen.add(x.t); }
    }
    if (iter === 39) return clashOut(viol.map(([ind]) => ({ code: "ind", ind, indName: (all.find((x) => x.s.ind === ind) || { s: {} }).s.indName })));
  }
  for (const g of groups) {
    for (const x of g.members) {
      const w = weights.get(x.t) || 0;
      items.push({ t: x.t, s: x.s, kind: "core", w, total: x.total, m: x.m, st: x.st, mk: g.mk, share: g.share,
        cap: Math.min(x.capMax, x.capLiq), capMax: x.capMax, capLiq: x.capLiq,
        why: indFrozen.has(x.t) ? "ind" : w >= x.capMax - 1e-7 ? "max" : w >= x.capLiq - 1e-7 ? "liq" : null });
    }
  }
  if (cushW > 0) for (const c of cushion) items.push({ t: c.s.t, s: c.s, kind: "cushion", w: cushW * c.share, cap: cushW * c.share, why: null });
  const two = k > 0 && k < 1;
  const coreItems = items.filter((x) => x.kind === "core").sort((a, b) => b.total - a.total || (a.t < b.t ? -1 : 1));
  coreItems.forEach((x, i) => { x.rank = i + 1; });
  for (const x of items) x.reasons = reasonsFor(x, settings, two);
  return { ok: true, items };
}

function dedupe(parts) {
  const seen = new Set();
  return parts.filter((p) => { const key = p.code + (p.ind || ""); if (seen.has(key)) return false; seen.add(key); return true; });
}

// Every group that was held at 1/3 (each named once)
function cappedInds(indFrozen, members) {
  const out = [], seen = new Set();
  for (const x of members) {
    if (!indFrozen.has(x.t) || seen.has(x.s.ind)) continue;
    seen.add(x.s.ind);
    out.push({ code: "ind", ind: x.s.ind, indName: x.s.indName });
  }
  return out;
}

// The limits that clash when a market's share cannot be filled: stock count, max per stock (when it binds), every
// industry group held at 1/3, the liquidity cap, and the Korea:US split.
function groupClash(g, free, indFrozen, N, settings) {
  const parts = [];
  const bind = free.map((x) => Math.min(x.capMax, x.capLiq, x.capTilt));
  const usedMax = free.some((x, i) => Math.abs(bind[i] - x.capMax) < 1e-9 && x.capMax <= x.capLiq);
  const usedLiq = free.some((x, i) => x.capLiq < x.capMax && Math.abs(bind[i] - x.capLiq) < 1e-9);
  parts.push({ code: "count", n: N });
  if (usedMax) parts.push({ code: "max", pct: settings.maxPct });         // not when only the industry cap holds them
  parts.push(...cappedInds(indFrozen, g.members));
  if (usedLiq) parts.push({ code: "liq" });
  if (g.share < 1) parts.push({ code: "mix" });
  return parts;
}

function reasonsFor(x, settings, two) {
  if (x.kind === "cushion") return [{ code: "cushion", pct: settings.cushion }];
  const out = [];
  if (x.kind === "pinned") out.push({ code: "pinned" });
  else {
    const steady = x.st > 1.02 ? "more" : x.st < 0.98 ? "less" : null;
    const mkt = (more) => ({ code: more ? "mktSteady" : "mktVolatile", mk: x.mk, pct: Math.round(x.share * 100) });
    if (settings.method === "conviction") out.push({ code: "rank", rank: x.rank });
    else if (settings.method === "calm") out.push(two && steady ? mkt(steady === "more") : { code: steady === "more" ? "steadyMore" : steady === "less" ? "steadyLess" : "core" });
    else {
      out.push({ code: "rank", rank: x.rank });
      if (steady) out.push(two ? mkt(steady === "more") : { code: steady === "more" ? "steadyMore" : "steadyLess" });
    }
  }
  if (x.why === "max") out.push({ code: "maxCap", pct: settings.maxPct });
  if (x.why === "ind") out.push({ code: "indCap", ind: x.s.ind, indName: x.s.indName });
  if (x.why === "liq") out.push({ code: "liqCap" });
  return out;
}

// ---------------- plan: whole shares ----------------
// Round down to whole shares, then add one share at a time to the name furthest below its target (nearest-share
// rounding), never past the money, the stock's cap or the industry cap.
export function planShares(items, amountWon, fx) {
  const rows = items.map((it) => {
    const px = priceWon(it.s, fx);
    const target = it.w * amountWon;
    const shares = px > 0 ? Math.floor(target / px + 1e-9) : 0;
    return { t: it.t, s: it.s, kind: it.kind, px, target, targetW: it.w, shares, capWon: (it.kind === "cushion" ? it.w : it.cap) * amountWon, reasons: it.reasons };
  });
  let spent = rows.reduce((a, r) => a + (r.px > 0 ? r.shares * r.px : 0), 0);
  const indCost = () => {
    const m = new Map();
    for (const r of rows) if (r.kind !== "cushion" && hasGroup(r.s)) m.set(r.s.ind, (m.get(r.s.ind) || 0) + r.shares * r.px);
    return m;
  };
  for (let guard = 0; guard < 10000; guard++) {
    const ic = indCost();
    let best = null;
    for (const r of rows) {
      if (!(r.px > 0)) continue;
      const cost = r.shares * r.px, short = r.target - cost;
      if (short < r.px / 2 - 1e-6) continue;
      if (spent + r.px > amountWon + 1e-6) continue;
      if (cost + r.px > r.capWon + 1e-6) continue;
      if (r.kind !== "cushion" && hasGroup(r.s) && (ic.get(r.s.ind) || 0) + r.px > IND_CAP * amountWon + 1e-6) continue;
      if (!best || short > best.short) best = { r, short };
    }
    if (!best) break;
    best.r.shares += 1;
    spent += best.r.px;
  }
  for (const r of rows) { r.cost = r.px > 0 ? r.shares * r.px : 0; r.w = amountWon > 0 ? r.cost / amountWon : 0; }
  const cheapest = rows.reduce((a, r) => (r.px > 0 && (a == null || r.px < a) ? r.px : a), null);
  const oneEach = rows.reduce((a, r) => a + (r.px > 0 ? r.px : 0), 0);
  return { rows, spent, left: amountWon - spent, cheapest, tooSmall: amountWon > 0 && amountWon < oneEach };
}

// Past-year dividend before tax. KR: dps x shares (0 = paid nothing). US and ETFs: dy x amount. Unknown counts as 0.
// KR (Jack, 2026-11-05): only a dividend per share the company page trusts, i.e. one it shows a yield for (company.js
// divKr: a known report year and krYieldToday: it agrees with the report's own yield 1/3x-3x, gives at most 30% a year and
// is not caught by the interim split guard). Any other Korean holding that has a dps is left out and named (unchecked:
// [{ t, nk }]), never silently: the plan says "배당을 확인하지 못한 종목 {n}개({names})는 빼고 계산했어요." under the total.
// No dps at all -> unknown (the v17.5 line). US and ETFs are not affected. coByT: corp.json rows (the report year).
// Exact data (v19.1b): krDivState decides (the same rule as the company page): dps 0 -> 0원, a verified payer -> the
// dividend per today's share (dps3a[0]) x shares, any other payer left out and named the same way.
export function annualDividend(rows, fx, coByT = null) {
  let won = 0, unknown = 0;
  const unchecked = [];
  for (const r of rows) {
    if (!(r.shares > 0)) continue;
    const s = r.s;
    if (s.cls === "kr") {
      const d = num(s.dps);
      const co = coByT ? coByT.get(s.t) || null : null;
      const fy = fyOf(s, co);
      const st = EXACT_DATA ? krDivState(s, co) : null;
      if (d == null) unknown++;
      else if (EXACT_DATA) {
        if (st.zero) { /* pays nothing (배당이 없어요 on the company page): 0원 */ }
        // 2026-12-24 (line 1b): a full-year yield the company page shows (krDivYear) -> the past 12 months' dividends per today's
        // share (dpsY; krDivState says why it is on today's share basis) x shares: the past-year dividend this total names
        else if (st.year) won += st.year.sum * r.shares;
        // the company page shows no yield either. nc (say-why 13, Jack 2026-12-13): this report's dividend could not be put on today's
        // share basis because the share count changed (divNcYear 0), the one case the screens name with "주식 수가 바뀌어 …"
        // (plan.divUncheckedNc); the rest keep plan.divUnchecked
        else if (fy == null || st.now == null) unchecked.push({ t: s.t, nk: s.nk, ...(fy != null && divNcYear(s, co, 0) ? { nc: true } : {}) });
        else won += st.now * r.shares;
      }
      else if (d === 0 && dpsAgrees(s)) { /* pays nothing (배당이 없어요 on the company page): 0원, whatever the report year */ }
      else if (fy == null || krYieldToday(s) == null) unchecked.push({ t: s.t, nk: s.nk });   // the company page hides its yield too
      else won += d * r.shares;
    } else {
      const dy = num(s.dy);
      if (dy == null) unknown++; else won += (dy / 100) * r.cost;
    }
  }
  return { won, unknown, unchecked };
}

// say-why (Jack, 2026-11-08): does annualDividend's total include a US stock's dividend? Its 연 배당금 is Yahoo's current
// dividend rate made into a year (dy x cost), not the past year, and 매수 계획 says so (rpt.divUs) only then: a bought
// (shares > 0) US company share (cls "us") whose dy is known. A US stock with no dy is counted by `unknown` instead (0원,
// its own line); bond and gold ETFs (cls bond · metal) are not US stocks.
// say-why 13 (Jack, 2026-12-13): annualDividend's unchecked list as the lines under 연 배당금, in this order: the stocks divNcYear(0) counts as a share
// count change (plan.divUncheckedNc), then the others (plan.divUnchecked). -> [{ key, n, names }] (0, 1 or 2 lines).
// names: company names (code when there is none), ", " between them, as before.
export function uncheckedLines(unchecked) {
  const xs = Array.isArray(unchecked) ? unchecked : [];
  const nameOf = (x) => x.nk || x.t;
  return [["divUncheckedNc", xs.filter((x) => x.nc)], ["divUnchecked", xs.filter((x) => !x.nc)]]
    .filter(([, g]) => g.length).map(([key, g]) => ({ key, n: g.length, names: g.map(nameOf).join(", ") }));
}

export const usDividendCounted = (rows) => rows.some((r) => r.s && r.s.cls === "us" && r.shares > 0 && num(r.s.dy) != null);

// "2022년처럼 떨어지면": market's 2022 won return x beta per stock; cushion ETFs their own 2022 return.
// Holdings without a figure (no beta) are assumed to move like the rest (the v17.5 rule of the current app): the rate
// comes from the holdings with data and applies to the whole amount bought. missing = their share of the money.
// None with data -> { ok: false, none: true }.
// Exact data (v19.1b, Part O.1): a range from the beta's error band. Per holding, its market's 2022 fall x beta low and x
// beta high (engine.betaBand); the cushion ETFs use their real 2022 result at both ends (no band). Each end is added up
// by weight. The falls are negative, so the high beta gives the bigger fall. A holding whose beta has no band (no betaSE,
// or betaSE above 0.5) has no figure: it is counted in `missing` like a holding without a beta. Returns, besides won
// (the point estimate on the same holdings), band: { small, big, base } in won: the smaller fall first (small >= big, as
// both are usually negative); base = the money they are counted on (every holding bought, as won). Older files: no band
// (the single number as before).
export function estimate2022(rows, R = R2022) {
  const exact = EXACT_DATA;
  let won = 0, known = 0, total = 0, wSmall = 0, wBig = 0, betaOut = 0;
  for (const r of rows) {
    if (!(r.shares > 0)) continue;
    const s = r.s;
    total += r.cost;
    let ret = null, ends = null;
    // say-why 33 (Jack, 2026-12-13; #248 review B1): a Korean or US stock (not an ETF or fund) left out because it has no beta, or
    // (exact data) no beta error or one above 0.5: its share (missingBeta) gets Jack's line; everything else left out (an ETF or fund
    // without its own 2022 figure, another kind of listing) keeps the line it had (missingOther)
    let noBeta = false;
    if (s.cls === "kr" || s.cls === "us") {
      const b = num(s.beta);
      const band = exact ? betaBand(s) : null;
      const m = s.cls === "kr" ? R.kr : R.usWon;
      if (b != null && !s.etf && !s.fund && (!exact || band)) {
        ret = m * b;
        if (band) ends = [m * band.lo, m * band.hi];
      } else if (R.etf && R.etf[s.t] != null) ret = R.etf[s.t];
      else if (!s.etf && !s.fund) noBeta = true;
    } else if (R.etf && R.etf[s.t] != null) ret = R.etf[s.t];
    if (ret == null || !Number.isFinite(ret)) { if (noBeta) betaOut += r.cost; continue; }
    if (!ends) ends = [ret, ret];
    if (!ends.every(Number.isFinite)) continue;
    won += ret * r.cost;
    wSmall += Math.max(ends[0], ends[1]) * r.cost;
    wBig += Math.min(ends[0], ends[1]) * r.cost;
    known += r.cost;
  }
  if (!(known > 0)) return { ok: false, none: true };
  const missing = total > 0 ? 1 - known / total : 0;
  if (overHalf(missing)) return { ok: false, half: true, missing };
  const scale = total / known;
  const missingBeta = total > 0 ? Math.min(missing, betaOut / total) : 0;
  return { ok: true, won: (won / known) * total, missing, missingBeta, missingOther: Math.max(0, missing - missingBeta),
    ...(exact ? { band: { small: wSmall * scale, big: wBig * scale, base: total } } : {}) };
}

// What the 2022 line shows with a band (Part O.1), in won and as rates of the whole amount. Each end rounded to a whole %:
// smaller end not a fall (0% or a gain) -> "wide" (오차가 너무 커서 추정하지 않았어요). Otherwise { small, big } in won and
// the rounded % of each (pctSmall <= pctBig). One number when both ends show the same amount is the screen's choice.
// est: estimate2022's result. null when there is no band (older files, or no estimate).
export function band2022(est) {
  const b = est && est.ok ? est.band : null;
  if (!b || !(b.base > 0)) return null;
  const pctSmall = Math.round((-b.small / b.base) * 100), pctBig = Math.round((-b.big / b.base) * 100);
  if (!(pctSmall > 0)) return { wide: true };
  return { small: b.small, big: b.big, pctSmall, pctBig };
}

// The current app's rule (v17.5, computeMetrics): when holdings without data are MORE than half of the money, no risk
// number is shown. Exactly half is still computed (the float tolerance keeps 300 + 100 + 200 at exactly half).
export const overHalf = (missing) => missing > 0.5 + 1e-9;

// Yearly volatility of the deck (fraction of the money bought), one factor per market with correlations from
// data.json settings. Used only when the 2022 line cannot be shown. -> { vol, missing } or null (no holding has data).
export function deckVol(rows, st, amountWon) {
  const F = { kr: num(st && st.mktVol), us: num(st && st.usVol), bond: num(st && st.bdVol), metal: num(st && st.mtVol) };
  const rho = { "kr|us": st && st.rhoKrUs, "kr|metal": st && st.rhoKrMt, "us|metal": st && st.rhoUsMt, "kr|bond": st && st.rhoKrBd,
    "us|bond": st && st.rhoUsBd, "metal|bond": st && st.rhoMtBd };
  const r = (a, b) => (a === b ? 1 : num(rho[`${a}|${b}`]) ?? num(rho[`${b}|${a}`]));
  if (!(amountWon > 0)) return null;
  const expo = { kr: 0, us: 0, bond: 0, metal: 0 };
  let idio = 0;
  // holdings without vol or beta are assumed to move like the rest: weights are taken within the holdings with data.
  // Exact data (v19.1b): a beta without its band (no betaSE, or betaSE above 0.5: a broken price history) is not used.
  const betaOk = (s) => num(s.beta) != null && (!EXACT_DATA || betaBand(s) != null);
  const usable = (x) => { const s = x.s, c = s.cls; return num(s.vol) != null && c in expo && F[c] != null && ((c !== "kr" && c !== "us") || betaOk(s)); };
  const known = rows.filter((x) => x.shares > 0 && usable(x)).reduce((a, x) => a + x.cost, 0);
  if (!(known > 0)) return null;
  for (const x of rows) {
    if (!(x.shares > 0) || !usable(x)) continue;
    const w = x.cost / known, s = x.s, v = num(s.vol), c = s.cls;
    if (c === "kr" || c === "us") {
      const b = num(s.beta);
      expo[c] += (w * b * F[c]) / 100;
      idio += w * w * Math.max(0, (v / 100) ** 2 - (b * F[c] / 100) ** 2);
    } else expo[c] += (w * v) / 100;
  }
  const keys = Object.keys(expo).filter((k) => expo[k] !== 0);
  let sys = 0;
  for (const a of keys) for (const b of keys) {
    const rr = r(a, b);
    if (rr == null) return null;
    sys += expo[a] * expo[b] * rr;
  }
  const v = Math.sqrt(Math.max(0, sys + idio));
  const total = rows.filter((x) => x.shares > 0).reduce((a, x) => a + x.cost, 0);
  const missing = total > 0 ? 1 - known / total : 0;
  if (overHalf(missing)) return { half: true, missing };
  return Number.isFinite(v) ? { vol: v, missing } : null;
}

// ---------------- 성장 (g3): how a Korean stock's number was made ----------------
// fetch_data.py (parse_dart_list) makes g3 from the 사업보고서 revenue, in this order: the 2-year average growth when this
// year's and two years ago's revenue are both positive, else the 1-year change when this year's is non-zero and last
// year's is positive. corp.json keeps that revenue rounded to 0.1억 ([fy, fy-1, fy-2]) and g3 is rounded to 0.1, so the
// check compares ranges, not points: each raw revenue lies within ±0.05억 of the rounded one, the published g3 within
// ±0.05. A rule can apply only when the pipeline's branch order allows it for some raw revenue behind the rounded
// numbers (both surely positive -> only the 2-year rule). The label is "y2" (최근 2년 연평균) when g3 fits the 2-year
// range and not the 1-year range, "y1" (최근 1년) the reverse, and none when both or neither fit: then we cannot tell
// how the number was made, and the growth row stays hidden. Never a guess. Korean stocks only.
export const REV_HALF = 0.05;      // corp.json rev: rounded to 0.1억
export const G3_HALF = 0.05;       // g3: rounded to 0.1 (%)
export function growthBasis(s, co) {
  const g = num(s && s.g3);
  if (!s || s.cls !== "kr" || g == null || !co || !Array.isArray(co.rev)) return null;
  const r = [0, 1, 2].map((i) => num(co.rev[i]));                  // null = not in the report (Python None: falsy)
  const has = (i) => r[i] != null;
  const lo = (i) => r[i] - REV_HALF, hi = (i) => r[i] + REV_HALF;
  const pos = (x) => Math.max(x, 1e-9);
  const sure2 = has(0) && has(2) && lo(0) > 0 && lo(2) > 0;         // the 2-year branch is certain
  const may2 = has(0) && has(2) && hi(0) > 0 && hi(2) > 0;          // the 2-year branch is possible
  const may1 = !sure2 && has(0) && has(1) && hi(1) > 0;             // this year may be non-zero, last year may be positive
  const range2 = may2 ? [(Math.sqrt(pos(lo(0)) / hi(2)) - 1) * 100, lo(2) > 0 ? (Math.sqrt(hi(0) / lo(2)) - 1) * 100 : Infinity] : null;
  let range1 = null;
  if (may1) {
    if (lo(1) > 0) {                                                // r0 / r1 - 1 is monotone in each: extremes at the corners
      const c = [lo(0), hi(0)].flatMap((a) => [lo(1), hi(1)].map((b) => (a / b - 1) * 100));
      range1 = [Math.min(...c), Math.max(...c)];
    } else range1 = [-Infinity, Infinity];                          // last year may be ~0: any value
  }
  const fits = (rg) => !!rg && rg[0] <= g + G3_HALF + 1e-9 && rg[1] >= g - G3_HALF - 1e-9;
  const in2 = fits(range2), in1 = fits(range1);
  return in2 && !in1 ? "y2" : in1 && !in2 ? "y1" : null;
}

// ---------------- 주의할 점 (cautions) ----------------
// Context per market: each industry group's PBR 75th percentile (groups with 5+ members) and the market's 80th
// percentile of volatility.
export function cautionContext(stocks) {
  const ctx = { pbrP75: new Map(), volP80: {} };
  const q = (arr, p) => { const a = [...arr].sort((x, y) => x - y); const i = (a.length - 1) * p, lo = Math.floor(i); return a[lo] + (a[Math.ceil(i)] - a[lo]) * (i - lo); };
  for (const mk of ["kr", "us"]) {
    const uni = universe(stocks, mk);
    const groups = new Map();
    for (const s of uni) {
      if (!hasGroup(s) || num(s.pbr) == null || s.pbr <= 0) continue;
      if (!groups.has(s.ind)) groups.set(s.ind, []);
      groups.get(s.ind).push(s.pbr);
    }
    for (const [g, arr] of groups) if (arr.length >= 5) ctx.pbrP75.set(`${mk}|${g}`, q(arr, 0.75));
    const vols = uni.map((s) => num(s.vol)).filter((v) => v != null);
    if (vols.length >= 5) ctx.volP80[mk] = q(vols, 0.8);
  }
  return ctx;
}

// Returns { items: [{ code, ... }], ran: [codes of the checks that had data] }. co = corp.json company (KR) or null.
// trend: the Korean dividend-trend switch (KR_DIV_TREND; tests pass both states). Off: no 배당 감소 and no "div" in ran.
// It applies to files published before v19.1b only; exact data reads dps3a (krDivHistory) whatever it says.
export function cautions(s, co, ctx, trend = KR_DIV_TREND) {
  const items = [], ran = [];
  const pbr = num(s.pbr), p75 = hasGroup(s) ? ctx.pbrP75.get(`${s.cls}|${s.ind}`) : null;
  if (pbr != null && pbr > 0 && p75 != null) { ran.push("pbr"); if (pbr > p75) items.push({ code: "pbrHigh", pbr }); }
  if (hasKrDebt(s)) { ran.push("debt"); if (s.debt > DEBT_CAUTION) items.push({ code: "debtHigh", debt: s.debt }); }
  const rev = co && Array.isArray(co.rev) ? co.rev.map(num) : null;
  if (rev && rev.length >= 3 && rev.slice(0, 3).every((x) => x != null)) {
    ran.push("rev");
    if (rev[0] < rev[1] && rev[1] < rev[2]) items.push({ code: "revFall" });
  }
  // operating profit down 2 years running: the keep rule would already fail at purchase, so it is a caution instead.
  // op = [fy, fy-1, fy-2] in 억원. pct (vs last year) only when last year was a profit: a % change from a loss means nothing.
  if (opFell2(co)) {
    const op = co.op.slice(0, 3).map(num);
    ran.push("op");
    items.push({ code: "opFall", op, pct: op[1] > 0 ? (op[0] / op[1] - 1) * 100 : null });
  }
  else if (co && Array.isArray(co.op) && co.op.slice(0, 3).filter((x) => num(x) != null).length >= 3) ran.push("op");
  const vol = num(s.vol), p80 = ctx.volP80[s.cls];
  if (vol != null && p80 != null) { ran.push("vol"); if (vol > p80) items.push({ code: "volHigh", vol }); }
  // the Korean history may hide a split: with the switch off this check does not run (and is not named as run).
  // Exact data (v19.1b): the split-checked history on today's share basis (dps3a) when it is comparable (divSt same ·
  // adj · zero), whatever the switch says; not comparable (nc · nd) -> the check does not run, never a guessed drop,
  // unless this report and last year can still be compared (#241 follow-up, divCutPairs: the same pair the daily check
  // reads, so a fall before purchase shows here as the rule book's droppedBefore shows it on 매수 계획).
  const d3 = s.cls !== "kr" ? null : EXACT_DATA ? krDivHistory(s, co)
    : trend ? (Array.isArray(s.dps3) ? s.dps3 : co && Array.isArray(co.dps3) ? co.dps3 : null) : null;
  const pair = d3 && num(d3[0]) != null && num(d3[1]) != null ? { a: d3[1], b: d3[0] }
    : !d3 && s.cls === "kr" && EXACT_DATA ? (divCutPairs(s, co) || [null])[0] : null;
  if (pair) {
    ran.push("div");
    if (pair.b < pair.a) items.push({ code: "divDrop", a: pair.a, b: pair.b });   // never 규칙 깨짐 on its own: 확인 필요
  }
  return { items, ran };
}

// ---------------- 내 투자 규칙 (rule book) ----------------
// Each rule: { id, kind: "sell" | "keep" | "band", check: "checked" | "pending", ...inputs at purchase }.
// Statuses follow the v18.3 Part C table. The daily evaluation is src/v2/rules.js (Part C).
export const fyOf = (s, co) => num(s.fy) ?? (co ? num(co.fy) : null);

export function dividendStreak(d3) {
  if (!Array.isArray(d3)) return 0;
  let n = 0;
  for (let i = 0; i + 1 < d3.length; i++) {
    if (num(d3[i]) != null && num(d3[i + 1]) != null && d3[i] > d3[i + 1]) n++; else break;
  }
  return n;
}

export const debtLimitFor = (debt) => Math.max(100, Math.ceil((debt * 1.25) / 10) * 10);
// Operating profit [this year, last year, two years ago] fell twice in a row. The one definition used everywhere (the
// purchase-time caution, the rule's fellBefore, and the daily check in rules.js): any sign counts, so a profit that
// turns into a loss, or a loss that gets deeper, is a fall too.
export const fellTwice = (op) => Array.isArray(op) && op.length >= 3 && [0, 1, 2].every((i) => num(op[i]) != null)
  && op[0] < op[1] && op[1] < op[2];
export function opFell2(co) {
  return !!(co && Array.isArray(co.op) && fellTwice(co.op.slice(0, 3).map(num)));
}
export const roeFloorFor = (roe) => Math.max(0, Math.floor(roe / 2));

// The Korean dividend-cut rule is written the same whatever KR_DIV_TREND says (the record outlives the switch): with the
// switch off, 매수 계획 shows it as 준비 중 and the daily check does not run it (rules.js evalDiv). Exact data (v19.1b) has
// its own history (dps3a), so there the rule is shown and checked whenever that history is comparable.
export function ruleBook(s, co, points, targetW) {
  const rules = [];
  const fy = fyOf(s, co);
  // Korean annual inputs (DART) must carry their report year; without it the rule is not shown as checked.
  const dated = s.cls !== "kr" || fy != null;
  // Every rule is kept (checked or 준비 중). A checked rule stores its purchase-time baseline (value + report year
  // `since`): the daily check (Part C) compares only reports NEWER than `since` against it, so a fall that happened
  // before purchase never counts as broken, and the next cut is still caught. Such a fall shows at purchase as a
  // caution in 후보 고르기 instead (주의할 점: 배당 감소 = 확인 필요, 영업이익 2년 연속 감소).
  // 1. common sell conditions
  // Exact data (v19.1b): the numbers are the split-checked history on today's share basis (dps3a, basis "today"). A history
  // that is not comparable today (divSt nc · nd) still gets the rule, with its purchase report year (since) and the
  // report's own figures (basis "report"), marked comparable: false: 매수 계획 shows it as 준비 중, and the daily check
  // (rules.js evalDiv) runs it once a later file can compare (not comparable that day -> 준비 중). Older files: the report's
  // own per-share figures, as before. The daily check compares only years inside today's report, so every baseline reads
  // the same way.
  // #241 follow-up: an nc · nd history whose report year and last year are both on today's share basis as the report gave
  // them (divCutPairs (b): factor 1 or 0, the uneven change was two years back) is the "today" rule on those years (dps3a, whole won, a blank year stays blank),
  // shown and checked like a comparable one, because the daily check compares exactly these two years. A payer this year is
  // never case (a) (that needs this year at 0, and a stock paying nothing gets no rule).
  const raw = num(s.dps);
  const rawD3 = Array.isArray(s.dps3) ? s.dps3 : co && Array.isArray(co.dps3) ? co.dps3 : null;
  const whole = EXACT_DATA && s.cls === "kr" ? krDivHistory(s, co) : null;
  const pair0 = EXACT_DATA && s.cls === "kr" && !whole ? (divCutPairs(s, co) || [null])[0] : null;
  const hist = whole || (pair0 && !pair0.raw ? dps3aOf(s, co).map((x) => (x == null ? null : Math.round(x))) : null);
  const flat = EXACT_DATA && s.cls === "kr" && !hist;                  // exact data, history not comparable today
  const d3 = EXACT_DATA && hist ? hist : rawD3;
  const dps = EXACT_DATA && hist ? hist[0] : raw;
  const prev = d3 ? num(d3[1]) : null;
  if (s.cls === "kr" && raw === 0) { /* pays nothing: no dividend-cut rule */ }
  else if (s.cls === "kr" && flat && raw != null && raw > 0 && dated && prev != null) {
    rules.push({ id: "divCut", kind: "sell", check: "checked", input: "dps", baseline: raw, since: fy, dps: raw, prev, fy,
      basis: "report", comparable: false });
  } else if (s.cls === "kr" && dps != null && dps > 0 && dated && prev != null) {
    rules.push({ id: "divCut", kind: "sell", check: "checked", input: "dps", baseline: dps, since: fy, dps, prev, dps3: d3,
      streak: dividendStreak(d3), fy, droppedBefore: dps < prev, ...(EXACT_DATA ? { basis: "today" } : {}) });
  } else rules.push({ id: "divCut", kind: "sell", check: "pending" });
  rules.push({ id: "audit", kind: "sell", check: "pending" });
  rules.push({ id: "embezzle", kind: "sell", check: "pending" });
  rules.push({ id: "acquisition", kind: "sell", check: "pending" });
  // 2. keep conditions from the deck's cards and the industry
  if ((points.stable || 0) > 0 && s.cls === "kr" && !isFin(s)) {
    const debt = num(s.debt);
    rules.push(debt != null && dated ? { id: "debtCeiling", kind: "keep", check: "checked", input: "debt", baseline: debt, since: fy, debt, limit: debtLimitFor(debt), fy }
      : { id: "debtCeiling", kind: "keep", check: "pending" });
  }
  if ((points.profit || 0) > 0) {
    const roe = num(s.roe);
    if (roe != null && roe > 0 && dated) rules.push({ id: "roeFloor", kind: "keep", check: "checked", input: "roe", baseline: roe, since: s.cls === "kr" ? fy : null, roe, floor: roeFloorFor(roe), fy: s.cls === "kr" ? fy : null });
  }
  if (s.cls === "kr" && dated && co && Array.isArray(co.op) && num(co.op[0]) != null) {
    rules.push({ id: "opDecline", kind: "keep", check: "checked", input: "op", baseline: num(co.op[0]), since: fy, op: co.op.map(num), fy,
      fellBefore: opFell2(co) });
  }
  if (s.ind === "bank") rules.push({ id: "cet1", kind: "keep", check: "pending" });
  if (s.ind === "insurance") rules.push({ id: "kics", kind: "keep", check: "pending" });
  // 3. weight bands (portfolio arithmetic, not a price rule)
  if (targetW > 0) rules.push({ id: "band", kind: "band", check: "checked", target: targetW, bands: BANDS.map((b) => b * targetW) });
  return rules;
}
