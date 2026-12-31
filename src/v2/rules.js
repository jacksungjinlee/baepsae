// ================= 2.0 daily rule check (v18.3 Part C) =================
// Pure functions, no React and no Korean text: screens turn the codes returned here into copy from src/copy/v2.js.
// Spec: docs/tasks/v18.3-2.0-beta.md "The rules that matter most here" + Part C; docs/REDESIGN.md sections 2 and 4.1.
// Unit tests: tests/test_v2_rules.py (run through Node).
//
// Each saved holding carries the rule book written at purchase (engine.js ruleBook): every rule is "checked" (with its
// purchase-time number and report year `since`) or "pending" (준비 중). Every day this module reads today's data rows
// and gives each held stock one status, in this order (REDESIGN 2.1):
//   1. a sell condition fired                       -> "broken"  (규칙 깨짐)
//   2. something needs the user's confirmation      -> "check"   (확인 필요: shown as 지켜봐요 with the reason)
//      a keep condition fails                       -> "watch"   (지켜봐요)
//   3. the weight is outside its band               -> "trim" (> 1.4x target) · "high" (> 1.25x) · "low" (< 0.75x)
//   4. none of these                                -> "none"    (할 일 없음)
// Weights compare like with like: the plan's targets are shares of the whole amount (which also holds the money left
// over and any planned stock that got 0 shares), so each held stock's target (ref) is rebased over the targets of the
// stocks actually held, and today's weight is its share of their value. Planned stocks never bought get no band.
// Whole shares: the plan's own weight (plannedQty x planPx at the plan's rate) already differs from ref by a gap g.
// The edges widen by that gap, on its side only (low 0.75 ref + min(0, g) · high 1.25 ref + max(0, g) · trim 1.4 ref +
// max(0, g)), so a deck bought as planned is never flagged on day 1 while later drift beyond the band is. Only the
// plan's numbers make the gap: what the user typed at 샀어요 (quantities, prices) and today's rate never do. 줄일 차례 needs selling one share to bring
// the weight closer to ref, 먼저 살 차례 needs buying one share to; 그만 살 차례 needs no such test.
// Principles kept here:
// - Price never triggers a rule. A daily move of 5% or more only sets `bigMove` (the 크게 움직인 종목 note). Prices
//   matter only through weights (portfolio arithmetic, REDESIGN 2.2).
// - A dividend drop is never 규칙 깨짐 on its own: it is "check" until the user says it was a real cut (then
//   "broken") or not a cut (cleared for that report). Answers live in the deck record (store.js), keyed by the report
//   year and both numbers, so a later, newer cut is asked about again. A confirmed cut stays 규칙 깨짐 whatever later
//   reports show (the sell condition fired; only the user's own answer can change it).
// - Korean dividend-trend switch off (engine.js KR_DIV_TREND, Jack 2026-11-05): a Korean dividend-cut rule is not checked
//   (준비 중, counted in "자동으로 확인할 자료가 아직 없는 규칙"), never passed, and today's history never fires it (no 확인 필요
//   for a drop): the per-share history cannot tell a stock split from a cut. A cut the user already confirmed
//   (실제로 줄였어요: they ruled out a split themselves) stays 규칙 깨짐, with both answers still open. US is not affected.
//   v19.1b: the switch governs only files published before v19.1b. Exact data (engine.exactData: data.json divCheck) has
//   the split-checked history on today's share basis (dps3a): the rule is checked on it whenever today's history is
//   comparable (engine.krDivHistory: divSt same · adj · zero). Not comparable today (nc · nd, or no dps3a) -> 준비 중 as
//   above (never a guessed cut), a confirmed cut still 규칙 깨짐; unless every pair of years the check reads can honestly be
//   compared (#241 follow-up, engine.divCutPairs: both years as reported and unchanged on today's share basis, or a cut to 0 on any basis). Answers
//   keep their key { t, fy, a, b }: for a stock with no share change (same) dps3a is dps3, so earlier answers still match;
//   after a split the numbers differ and a drop that is still there is asked about again (an answer about the old numbers
//   never clears new ones).
// - Only reports NEWER than the rule's `since` can fire an annual rule: a fall that happened before purchase never
//   counts. A report OLDER than at purchase (the pipeline fell back a year) is not used: the input counts as missing.
// - A rule input that existed at purchase and is blank today -> "check" (missing), never 괜찮아요. One exception (line 4c, option b of
//   question 4 of the 12-31 morning update, built on the 12-hour rule): a ROE or 영업이익 the pipeline blanked because one 사업보고서
//   covers under 12 months is not checked today (shortUnchecked below): no status, no to-do, still never 괜찮아요 (#318 review S2: unless
//   nothing else in the rule book was checked, then 확인 필요 with line 4c as its reason, evaluateHolding).
// - A held stock missing from today's data altogether (not in data.json any more, v19.0c, Jack's design): its own rules
//   read nothing (each input "missing" -> 확인 필요, as before) and its row stays; the other stocks keep their own checks.
//   Today's weights cannot be known without its value, so every other band is "paused" (no status from it, never a
//   guess): the screens say "빠진 종목이 다시 들어오거나 직접 뺄 때까지 비중은 점검하지 않아요", leave the weight bars and
//   추가로 넣을 돈 out, and count the totals without it ("오늘 데이터에 없는 종목 {n}개(…)는 빼고 계산했어요"). Nothing is
//   removed from the saved record unless the user taps 포트폴리오에서 빼기. A stock that IS in today's data but has no
//   price is different: its value is unknown, so every band of the portfolio is "missing" (확인 필요), as before.
// - Stale (data.json's staleAfter passed, v19.1c; or published more than 4 days ago, the v17.5 rule, kept as the fallback
//   and the backstop: data.js freshness) or failed data computes no status at all: the output says
//   why. A rule this version cannot read is treated as not checked (준비 중), never as passed; a rule book with no rule
//   that could be checked at all is 확인 필요, never 할 일 없음.
import { num, isFin, priceWon, fyOf, fellTwice, KR_DIV_TREND, exactData, krDivHistory, todayD1, valueD1, divNcVsLastYear, divCutPairs } from "./engine.js";
import { STALE_DAYS, daysSince, ownCloseDate, ownCarried, backstopFirst, samePublish, kstDate } from "../data.js";
import { lateDays, LATE_CHECK_DAYS, tradingDaysAfter, lateSay } from "./tradedays.js";
import { sameConfirm, planWLimit, planWOk, PLANW_MAX_X } from "./store.js";
import { heldQty as heldOf, heldUnits } from "./held.js";
import { unitHeld, nioNa, perShort } from "../repair.js";
import { spHeld } from "./spheld.js";
import { usdDay } from "./fxday.js";

export const BIG_MOVE = 5;                                       // |d1| >= 5% -> 크게 움직인 종목 (never a status)
// 홈's calm line "크게 움직인 종목은 없어요" (today.jsx Hero) speaks for every held stock, so each one's move today must be known and
// under BIG_MOVE: its change (d1), or for a stock that did not trade its reference price's change (dv, data.json ntD1: 0 for a halt).
// 2026-11-14 (review S3): a halted holding keeps the line, as when its no-trade day read 0.0%; a stock with neither (a US stock at an
// earlier close, a blank d1 for another reason) leaves the line out, as before. xs: the daily check's held stocks.
export const movesKnown = (xs) => (xs || []).every((x) => x.d1 != null || (num(x.dv) != null && Math.abs(x.dv) < BIG_MOVE));
export const STATUS_ORDER = ["broken", "check", "watch", "trim", "high", "low", "none"];
const LEVEL = Object.fromEntries(STATUS_ORDER.map((s, i) => [s, i]));
const EPS = 1e-9;                                                // a weight exactly on an edge is inside the band
// Statuses that take no new money (포트폴리오 · 추가로 넣을 돈 skips them, Part E). trim and high are above 1.25x target.
export const NO_NEW_MONEY = ["broken", "check", "watch", "trim", "high"];
// The data field each checked rule reads (the {항목} of "{항목} 자료를 받지 못해 확인이 필요해요")
export const RULE_INPUT = { divCut: "dps", debtCeiling: "debt", roeFloor: "roe", opDecline: "op", band: "price" };
// 공시 단위 확인 (Jack, 2026-11-13; src/repair.js unitHeld): the rule inputs the pipeline blanks for a company whose statements were
// read in the wrong unit. Such a rule is "missing" (확인 필요), never kept or broken; its reason says why with the approved line
// (co.unitChk) instead of "{item} 자료를 받지 못해 확인이 필요해요", once per holding.
export const UNIT_INPUTS = ["debt", "roe", "op"];
// Line 4c (option b of question 4 of the 12-31 morning update; built on the 12-hour rule): a ROE or 영업이익 rule whose input the pipeline
// blanked because one 사업보고서 covers under 12 months (repair.js perShort; evalRoe · evalOp short) is not checked today: 확인하지 못했어요
// with line 4c as the reason, never 확인 필요. Its reason (reasonsOf) gives the holding no status, so no to-do on 홈 and no skip in 추가로
// 넣을 돈 (NO_NEW_MONEY), and it counts with the rules that have no data to check yet (notCheckedRule). Only this path: a rule the unit
// check holds (unit, UNIT_INPUTS) and every other missing input stay 확인 필요 as before. r: a rule result · unit: the holding's x.unit.
export const shortUnchecked = (r, unit = false) => !!r && r.result === "missing" && r.short === true && !(unit && UNIT_INPUTS.includes(r.input));
// A rule counted in "자동으로 확인할 자료가 아직 없는 규칙이 {n}개 있어요" (evaluateDeck notChecked · why.jsx): 준비 중, or not checked as above.
export const notCheckedRule = (r, unit = false) => !!r && (r.result === "pending" || shortUnchecked(r, unit));

// ---------------- can the check run today? ----------------
// load: the state from load.js (status, fresh, data, corp, preview). -> { ok: true } | { ok: false, why, days }
//   why: "loading" · "fail" (a file did not load or was refused) · "stale" (days = days since publication) ·
//        "undated" (a publication time that cannot be read: we cannot tell whether the data is fresh)
// corp.json is checked too: the annual rules read it. The preview page (fictional data with a fixed date) skips it.
export function dayState(load, now) {
  if (!load || load.status === "loading") return { ok: false, why: "loading" };
  if (load.status !== "ok") return { ok: false, why: "fail" };
  if (load.preview) return { ok: true };
  const f = load.fresh || {};
  const corpDays = daysSince(load.corp && load.corp.publishedAt, now);
  if (f.days == null || corpDays == null) return { ok: false, why: "undated" };
  // v19.1c (Jack, 2026-11-07): data.json late past its staleAfter with a due date (nextPub): n counts from the morning the
  // publish was due (data.js freshness, fresh.due), so the band says the same n as the date line. Otherwise as before.
  // The count never goes down: when corp.json is itself past the 4-day rule and that warning was already showing before
  // staleAfter passed (data.js backstopFirst: a corp.json older than data.json, or a long holiday gap), the band keeps the
  // larger of the two counts. When staleAfter came first, the band says the due-day n of the date line.
  if (f.stale && f.due) {
    const keep = corpDays > STALE_DAYS && backstopFirst(load.corp.publishedAt, load.data && load.data.staleAfter);
    return { ok: false, why: "stale", days: keep ? Math.max(f.days, corpDays) : f.days };
  }
  const days = Math.max(f.days, corpDays);
  if (f.stale || days > STALE_DAYS) return { ok: false, why: "stale", days };
  return { ok: true };
}

// ---------------- the late check (Jack, 2026-11-19) ----------------
// "When data is late, still run the portfolio check on the last official close, with its date ("11월 16일 종가로
// 점검했어요."), for up to 5 trading days. Skip it only after that." Stale by dayState, the check still runs while the
// closes are at most LATE_CHECK_DAYS trading days behind (tradedays.lateDays: KRX days after pxDate and NYSE days after
// usPxDate, the larger; a day counts from 00:00 KST) and data.json and corp.json are one publish (the annual rules read
// corp.json). -> dayState's answer, or { ok: true, late: { days, n } } (days: the stale count n of the date line and the
// band, as dayState gave it; n: the trading days behind). Anything that cannot be read -> dayState's answer (no check).
// The screens then say the close's date beside the result and keep the date line's stale words (two-disasters rule: a
// check on an old close never looks like today's), and show nothing labelled 오늘 (review, 2026-11-19).
// A fallback to "no check" for a reason other than the 5-day rule is said once in the console (CLAUDE.md: no silent fallback).
const lateSaid = new Set();
const lateWarn = (m) => { if (!lateSaid.has(m)) { lateSaid.add(m); console.warn(m); } };
export function checkState(load, now) {
  const s = dayState(load, now);
  if (s.ok || s.why !== "stale") return s;
  const d = load.data, c = load.corp;
  if (!d || !c || !samePublish(d.publishedAt, c.publishedAt)) {
    lateWarn(`[v2] late check: not run (data.json published ${d && d.publishedAt}, corp.json ${c && c.publishedAt}: not one publish); the stale data is not checked`);
    return s;
  }
  const t = now == null ? Date.now() : now;
  const late = lateDays(d, kstDate(t));
  if (!late) {
    lateWarn(`[v2] late check: not run (pxDate ${JSON.stringify(d.pxDate)} or usPxDate ${JSON.stringify(d.usPxDate)} cannot be read as a date, so the trading days behind cannot be counted); the stale data is not checked`);
    return s;
  }
  if (late.n > LATE_CHECK_DAYS) return s;
  return { ok: true, late: { days: s.days, n: late.n } };
}

// 2026-11-20 (Jack, f: "cap the late-data portfolio check (#144) so it never runs on a close more than 5 KRX trading days old in
// total (carried close age counts), instead of up to 10") and 2026-11-21 (Jack, answer 4, verbatim: "Not all-or-nothing. Leave that
// one stock out with the approved line ("며칠째 종가를 확인하지 못해서 이 종목은 잠시 빼 두었어요.") and check the rest."):
// on late data (checkState: the closes at most LATE_CHECK_DAYS behind), a Korean stock priced at its last confirmed close (data.json
// pxd) whose own close is more than LATE_CHECK_DAYS KRX trading days before today (KST, the same count as lateDays; a pxd that is
// not a countable date too, the stricter side) is left out of that day's check: the check reads it as not in today's data (v19.0c:
// its row stays, the totals and the weights leave it out, as for a stock the pipeline left out) and its row shows the approved line
// (ctx.aged, ui.jsx KrAgedLine). Every other stock and portfolio is checked as before; the state stays the late one.
// 2026-11-20 (Jack: "US stocks carry like Korean ones"): a US stock carried at its last confirmed close because Yahoo had no close
// (data.json pxc: true) is treated the same, in NYSE trading days (tradedays.js CLOSED.US) after that close, against usPxDate. A US
// pxd without pxc (Yahoo's own last bar: halted) is not touched, as before. -> Map t -> { nk, pxd, n } (empty when not late).
export function lateLeftOut(state, data, today) {
  const out = new Map();
  if (!state || !state.ok || !state.late || !data) return out;
  for (const s of data.stocks || []) {
    if (!s || !ownCarried(s)) continue;
    const us = s.cls === "us", mkDate = us ? data.usPxDate : data.pxDate;
    if (s.pxd === mkDate) continue;
    const pxd = ownCloseDate(s, mkDate);
    const n = pxd ? tradingDaysAfter(pxd, today, us ? "US" : "KR") : null;
    if (n == null || n > LATE_CHECK_DAYS) out.set(s.t, { nk: typeof s.nk === "string" ? s.nk : s.t, pxd: s.pxd, n });
  }
  return out;
}

// Everything the evaluation reads from today's data. On late data the stocks lateLeftOut names are not in byT · coByT (left out
// of the day's check) and are in aged with the stocks the pipeline left out (load.aged: pxSrc.own.aged), for the line on their rows.
// usdDay (the 12-15 update, question 14): the two rates a dollar holding's 오늘 needs on 홈 (fxday.usdDay, from data.json and macro.json
// fxHist), or why they are not there. A ctx made without it (older callers, hand-made tests) leaves 오늘 out with a dollar holding and
// says nothing, as before (home.js, track.deckDayMove).
export function todayCtx(load, now) {
  const ok = load && load.status === "ok";
  const state = checkState(load, now);
  const today = kstDate(now == null ? Date.now() : now);
  const out = ok ? lateLeftOut(state, load.data, today) : new Map();
  const without = (m) => {
    if (!out.size) return m;
    const c = new Map(m);
    for (const t of out.keys()) c.delete(t);
    return c;
  };
  if (out.size) lateSay(`left out of the check, shown with the aged line: ${[...out].map(([t, v]) => `${t} (last confirmed close ${JSON.stringify(v.pxd)}, `
    + `${v.n == null ? "not a date whose age can be counted" : v.n + ((load.byT.get(t) || {}).cls === "us" ? " NYSE" : " KRX") + " trading days"} before today ${today})`).join(", ")}; more than ${LATE_CHECK_DAYS} in total; every other stock is checked`);
  const aged = new Map(ok && load.aged ? load.aged : []);
  for (const [t, v] of out) if (!aged.has(t)) aged.set(t, { nk: v.nk, pxd: v.pxd });
  return { state, byT: ok ? without(load.byT) : new Map(), coByT: ok ? without(load.coByT) : new Map(),
    fx: ok ? load.data.fx : null, pxDate: ok ? load.data.pxDate : null, usPxDate: ok ? load.data.usPxDate || null : null,
    usdDay: ok ? usdDay(load.data, load.macro || null) : null, today, aged, lateOut: out };
}

// ---------------- one deck ----------------
// Shares held per stock, more than 0 (v19.3d: the shared rule of held.js, imported + purchases − sales; before it, the
// purchases alone, which it still is for a portfolio with nothing else). Holdings planned but never bought are not checked.
export const heldQty = (deck) => heldOf(deck || {});

// A holding's band rule when it can be used (a target and three edges), else null.
export function bandRuleOf(h) {
  const r = h && Array.isArray(h.rules) ? h.rules.find((x) => x && x.id === "band" && x.check === "checked") : null;
  if (!r || !(num(r.target) > 0) || !Array.isArray(r.bands) || r.bands.length !== 3 || r.bands.some((x) => num(x) == null)) return null;
  return r;
}

// Today's weight of each held stock among the held stocks that have a band rule, at today's official close (US in won
// at today's rate: a currency move changes weights like a price move). targets: Map t -> the plan's target (a share of
// the whole amount); targetSum is their sum, used to rebase each target over what is actually held. If any of them has
// no price today, the value is unknown, so no weight is computed (every band is unchecked today). Without targets
// every held stock counts.
export function deckWeights(held, ctx, targets) {
  const vals = new Map(), pxs = new Map(), missing = [];
  let targetSum = 0;
  for (const [t, q] of held) {
    if (targets && !targets.has(t)) continue;
    if (targets) targetSum += targets.get(t);
    const s = ctx.byT.get(t);
    const px = s ? priceWon(s, ctx.fx) : null;
    if (!(px > 0)) { missing.push(t); continue; }
    vals.set(t, q * px);
    pxs.set(t, px);
  }
  const total = [...vals.values()].reduce((a, b) => a + b, 0);
  if (missing.length || !(total > 0)) return { ok: false, missing };
  return { ok: true, total, targetSum: targets ? targetSum : null, value: vals, px: pxs, w: new Map([...vals].map(([t, v]) => [t, v / total])) };
}

// Held stocks missing from today's data (v19.0c): no weight is computed (paused), but the value of every held stock that
// is in the data and has a price is kept (value), so the screens can count the totals without the missing ones.
// missing names the absent stocks (their own band reads "missing" price); absent says the same for the screens.
// spl (#186 follow-up; Jack, 2026-12-03, answer 9): held stocks bought before a split no filing confirms (spheld.js). Their value is not
// known either (the records count the old number of shares), so the weights wait the same way; their price is today's, so their own band
// waits like the others (no "missing" price), and they have no value here (the screens blank it with Jack's line).
function pausedWeights(held, ctx, absent, spl = []) {
  const value = new Map(), px = new Map();
  for (const [t, q] of held) {
    const s = ctx.byT.get(t);
    const p = s ? priceWon(s, ctx.fx) : null;
    if (p > 0) { if (!spl.includes(t)) value.set(t, q * p); px.set(t, p); }
  }
  return { ok: false, paused: true, missing: absent, absent, ...(spl.length ? { spl } : {}), value, px };
}

// The plan's own weights among the held stocks with a band (the only source of the gap g = planW - ref):
//   plannedQty x planPx (the price the plan used, own currency), US at the plan's rate deck.planFx, as saved at 샀어요
//   (deckcalc.deckRecord). The quantities the user typed and today's rate never enter.
// Legacy path (decks saved before planPx existed, the launch night until this merge): when any of these holdings has
//   no planPx, every price is the holding's average recorded purchase price instead. plannedQty is still the plan's,
//   so buying more than planned is still flagged; only a price typo on such a deck can widen g.
// US and no plan rate (legacy decks never have one): g = 0 for the whole deck (null), the strict direction, because the
//   rate at plan time is unknown. A holding without plannedQty (a hand-made file): g = 0 for that holding (planW =
//   its ref); the others share what is left in proportion to their planned values.
// v19.7a (Jack, 2026-11-13): a plan weight stored next to each holding (holding.planW) comes first. 종목 바꾸기 writes it on
//   every holding when it saves a target set (edit.withPlanW): a holding whose target was not touched keeps its number, and
//   the ones that changed share between them what they had, so the stored weights always add up to the same total. That
//   total is what the plan is measured against here (it used to be the planned values added up again, which the
//   whole-share rounding of somebody else's new plannedQty changed: round-1 review B3, an untouched band moved).
//   The weight the plan really buys (final review S2: the whole-share allowance stays) is still each holding's own whole
//   planned shares at its plan price, plannedQty x planPx, now over the stored weights' total: a stock whose single share
//   is large against the plan keeps a band wide enough for that share. A holding whose target a save changed reads its
//   stored planV instead (verification S-b, edit.withPlanV): at that save it is exactly the weight a brand-new plan with the
//   same targets, prices and amount gives it, times the total, so it reads as that plan does (both ways: never calmer, never
//   stricter), and later saves that leave it alone do not move it. A holding without a usable plannedQty and planPx is read
//   at its stored weight (no allowance of its own). The first save writes the plan's own values as the weights, so for a
//   holding nobody changed every number below is the one it was before.
//   Used only when every one of these holdings has a usable planW (store.planWOk: a number, 0 or more, at most twice the
//   plan's total; 0 is a real weight), they do not all add up to 0, the total fits the plan (no plan weight above
//   PLANW_MAX_X: a total of next to nothing under real planned values would widen every band without end), and no holding
//   with planned shares reads below a quarter of its target (its 먼저 사요 edge would go below 0). Otherwise the plan is read
//   from plannedQty exactly as before (a portfolio saved before this, or by an earlier app, has none), and whenever a
//   stored planW was there and could not be used, the console says which and why, once. The Map returned for the stored
//   reading says so (stored: true): evalBand takes the held targets' sum to 12 decimals for such a portfolio.
const planWarned = new Set();
const planWarn = (key, msg) => { if (!planWarned.has(key)) { planWarned.add(key); console.warn(msg); } };
const planWProblem = (h, limit) => `${h.t}: ${h.planW == null ? "none" : typeof h.planW !== "number" || !Number.isFinite(h.planW) ? "not a number" : h.planW < 0 ? "negative" : h.planW > limit ? "too large" : "ok"}`;
export function planWeights(deck, targets) {
  const targetSum = [...targets.values()].reduce((a, b) => a + b, 0);
  const hs = [];
  for (const h of (deck && deck.holdings) || []) if (h && targets.has(h.t) && !hs.some((x) => x.t === h.t)) hs.push(h);
  if (!hs.length || !(targetSum > 0)) return null;
  const buys = ((deck && deck.purchases) || []).filter((p) => p && p.qty > 0 && num(p.price) > 0);
  const usd = (h) => h.cls === "us" || buys.some((p) => p.t === h.t && p.ccy === "USD");
  const fx = num(deck.planFx);
  const limit = planWLimit(deck);
  const bad = hs.filter((h) => !planWOk(h.planW, limit));
  let why = "";
  if (!bad.length) {
    const sum = hs.reduce((a, h) => a + h.planW, 0);
    const planned = (h) => {
      const q = h.plannedQty, px = num(h.planPx), rate = usd(h) ? fx : 1;
      return Number.isInteger(q) && q >= 0 && px > 0 && rate > 0 ? q * px * rate : null;
    };
    // verification S-b: a holding whose target a save changed carries planV, the value that makes it read exactly as a
    // brand-new plan would (edit.withPlanW); one that cannot be used is left out (its own planned value instead)
    const badV = hs.filter((h) => h.planV != null && !planWOk(h.planV, limit)).map((h) => h.t);
    const own = (h) => (h.planV != null && !badV.includes(h.t) ? h.planV : planned(h) ?? h.planW);
    const vals = sum > 0 ? hs.map((h) => own(h) / sum) : null;
    // verification N2: never a band edge below 0 because of a stored weight. A holding the plan gave shares to reads at
    // least a quarter of its target (whole-share rounding keeps a plan's own reading at a third of it or more: 1 share is
    // at least 2/3 of its money, and no planned value is above twice its target's), so a stored set that would read one
    // lower (a weight far too large) is not used.
    const low = vals ? hs.find((h, i) => planned(h) > 0 && vals[i] < (0.25 * targets.get(h.t)) / targetSum - 1e-12) : null;
    if (vals && !low && vals.every((v) => Number.isFinite(v) && v <= PLANW_MAX_X)) {
      if (badV.length) planWarn(`${deck.id}|planV|${badV.join(",")}`, `[v2] ${deck.id}: stored plan values (planV) not used for ${badV.join(", ")} (not a usable number); `
        + "those stocks read their planned share counts against the stored plan weights");
      const out = new Map(hs.map((h, i) => [h.t, vals[i]]));
      out.stored = true;
      return out;
    }
    why = !(sum > 0) ? " and they add up to 0" : low ? ` and ${low.t} would read below a quarter of its target (a stored weight far too large)`
      : " and their total is far too small for the plan's own values";
  } else {
    const shown = bad.slice(0, 5).map((h) => planWProblem(h, limit)).join(", ") + (bad.length > 5 ? ", …" : "");
    why = ` (${shown})`;
  }
  if (hs.some((h) => h.planW != null)) {
    planWarn(`${deck.id}|${hs.length - bad.length}/${hs.length}${why}`, `[v2] ${deck.id}: stored plan weights (planW) not used: ${hs.length - bad.length} of ${hs.length} held stocks have a usable one${why}`
      + "; the weight bands read the planned share counts (plannedQty) instead");
  }
  const legacy = hs.some((h) => !(num(h.planPx) > 0));
  if (hs.some(usd) && (legacy || !(fx > 0))) return null;
  const avgPaid = (t) => {
    const ps = buys.filter((p) => p.t === t);
    const q = ps.reduce((a, p) => a + p.qty, 0);
    return q > 0 ? ps.reduce((a, p) => a + p.qty * p.price, 0) / q : null;
  };
  const known = new Map();
  let unknownRef = 0;
  for (const h of hs) {
    const q = h.plannedQty, px = legacy ? avgPaid(h.t) : num(h.planPx);
    if (!Number.isInteger(q) || q < 0 || !(px > 0)) { unknownRef += targets.get(h.t) / targetSum; continue; }
    known.set(h.t, q * px * (usd(h) ? fx : 1));
  }
  const sumKnown = [...known.values()].reduce((a, b) => a + b, 0);
  if (!(sumKnown > 0)) return null;
  const out = new Map();
  for (const h of hs) out.set(h.t, known.has(h.t) ? (known.get(h.t) / sumKnown) * (1 - unknownRef) : targets.get(h.t) / targetSum);
  return out;
}

const pendingOf = (r) => ({ id: r && typeof r.id === "string" ? r.id : null, kind: r && r.kind, check: "pending", result: "pending" });
const isYear = (y) => Number.isInteger(y);

// Dividend cut (sell). Today's report gives [fy, fy-1, fy-2]; each year after the purchase report is compared with the
// year before it, inside the same report (a split restated by the company stays comparable). drops lists every drop
// after purchase with the user's answer (null = not answered yet), newest first, including cuts the user confirmed
// earlier that today's report no longer shows (they stay: the sell condition fired).
// trend off (KR_DIV_TREND): a dividend-cut rule not on a US holding (only Korean holdings ever get a checked one) reads
// nothing from today's history, which may hide a split: not checked (준비 중), unless the user already confirmed a cut
// after purchase (then 규칙 깨짐 as always: the sell condition fired on their own answer).
// Exact data (v19.1b): today's comparable history (dps3a) instead; not comparable today -> as with the switch off.
// #241 follow-up: a history not comparable as a whole (divSt nc · nd) is still checked when every pair of years
// the check reads can honestly be compared (engine.divCutPairs: both years as reported and unchanged on today's share basis
// (never a recalculated year), or a cut to 0, which is a
// cut on any share basis): this report against last year always (the shown 주당 {a}원 -> {b}원), and last year against the
// year before when last year is after the purchase report too. Only on a report from the purchase year or later; anything
// else stays 준비 중 as before (never a guessed cut, and never "자료를 받지 못해": the data came, it just cannot be compared).
function evalDiv(r, h, s, co, deck, trend) {
  if (!isYear(r.since)) return pendingOf(r);
  const out = { id: "divCut", kind: "sell", check: "checked", input: "dps", since: r.since };
  const confirms = ((deck && deck.confirms) || []).filter((c) => c && c.t === h.t && c.rule === "divCut" && isYear(c.fy) && c.fy > r.since);
  const drops = confirms.filter((c) => c.answer === "cut").map((c) => ({ t: h.t, rule: "divCut", fy: c.fy, a: c.a, b: c.b, answer: "cut" }));
  const kr = (h.cls || (s && s.cls)) !== "us";
  const exact = kr && exactData();
  // exact: the stock is in today's data but its history is not comparable (a held stock missing from the data reads
  // nothing and is "missing" below, as with the switch on)
  const hist = exact && s ? krDivHistory(s, co) : null;
  const fyNow = s ? fyOf(s, co) : null;
  const pairs = exact && s && !hist ? divCutPairs(s, co) : null;
  const byPairs = !!pairs && fyNow != null && fyNow >= r.since && !!pairs[0] && (fyNow - 1 <= r.since || !!pairs[1]);
  if ((exact && s && !hist && !byPairs) || (!exact && !trend && kr)) {
    // say-why 9 (Jack, 2026-12-13): not comparable today because the share count changed in this report's year or last year
    // (engine.divNcVsLastYear) -> nc, so the screen says so (daily.jsx: plan.rules.whyDivNc); any other reason keeps the
    // generic 준비 중 line
    if (!drops.length) return { ...pendingOf(r), ...(exact && s && divNcVsLastYear(s, co) ? { nc: true } : {}) };
    drops.sort((x, y) => y.fy - x.fy);
    const fy = s ? fyOf(s, co) : null;
    return { ...out, result: "broken", missing: false, fy, now: null, newer: fy != null && fy > r.since, drops };
  }
  const fy = fyNow;
  const d3 = exact ? hist : s && Array.isArray(s.dps3) ? s.dps3 : co && Array.isArray(co.dps3) ? co.dps3 : null;
  const v = d3 ? [0, 1, 2].map((i) => num(d3[i])) : [null, null, null];
  // the two pairs the check reads, { a: the earlier year, b: the later one }: from one history, or pair by pair (byPairs)
  const P = byPairs ? pairs : [0, 1].map((i) => (v[i] != null && v[i + 1] != null ? { a: v[i + 1], b: v[i] } : null));
  let missing = fy == null || fy < r.since || !P[0];
  const now = missing ? null : { a: P[0].a, b: P[0].b };         // 주당 {a}원 -> {b}원 (last year -> this report)
  for (let i = 0; !missing && i < 2; i++) {
    const y = fy - i;
    if (y <= r.since) break;                                     // before purchase: never counts
    if (!P[i]) { missing = true; break; }
    const { a, b } = P[i];
    if (b < a) {
      const item = { t: h.t, rule: "divCut", fy: y, a, b };
      if (drops.some((x) => sameConfirm(x, item))) continue;     // already a confirmed cut
      const c = confirms.find((x) => sameConfirm(x, item));
      drops.push({ ...item, answer: c ? c.answer : null });
    }
  }
  drops.sort((x, y) => y.fy - x.fy);
  const result = drops.some((d) => d.answer === "cut") ? "broken" : missing ? "missing" : drops.some((d) => !d.answer) ? "check" : "ok";
  return { ...out, result, missing, fy, now, newer: fy != null && fy > r.since, drops };
}

// 부채비율 ceiling (keep, Korean company shares only; financial companies: not applicable).
function evalDebt(r, h, s, co) {
  if (!isYear(r.since) || num(r.limit) == null) return pendingOf(r);
  const out = { id: "debtCeiling", kind: "keep", check: "checked", input: "debt", since: r.since, limit: r.limit };
  if (s && isFin(s)) return { ...out, result: "na" };            // 금융회사는 해당 없음 (liabilities are its business)
  const fy = s ? fyOf(s, co) : null;
  const v = s ? num(s.debt) : null;
  if (v == null || fy == null || fy < r.since) return { ...out, result: "missing", fy };
  return { ...out, result: v > r.limit ? "fail" : "ok", fy, now: v, newer: fy > r.since };
}

// ROE floor (keep, from a 수익성 card). US ROE is Yahoo's trailing figure: it has no report year.
function evalRoe(r, h, s, co) {
  const us = (h.cls || (s && s.cls)) === "us";
  if (num(r.floor) == null || (!us && !isYear(r.since))) return pendingOf(r);
  const out = { id: "roeFloor", kind: "keep", check: "checked", input: "roe", since: us ? null : r.since, limit: r.floor };
  const fy = us || !s ? null : fyOf(s, co);
  const v = s ? num(s.roe) : null;
  // #262 review S2: ROE blanked on purpose by the owners' profit check (repair.js nioNa): its own line, never "자료를 받지 못해"
  if (v == null && !us && nioNa(co)) return { ...out, result: "missing", fy, na: true };
  // 2026-12-30 (Jack's answer 4, line 4c): ROE blanked because one 사업보고서 covers under 12 months (repair.js perShort): line 4c
  if (v == null && !us && (perShort(co) || perShort(s))) return { ...out, result: "missing", fy, short: true };
  // 2026-12-23 (Jack, question 8): a US ROE that is blank because the latest-quarter equity is below zero (data.json qeq; the daily run
  // blanks that ROE, fetch_data.us_neg_eq_blank): his line for it (negEq), never "자료를 받지 못해" (that stays for a ROE that did not arrive).
  // #289 review B1: not when Yahoo sends a PBR above 0 (its newer book is positive and qeq may be a quarter old, as HPQ's: the daily run
  // leaves that row alone, validate_data.us_neg_eq_of), so the old line stays there
  if (v == null && us && s && num(s.qeq) < 0 && !(num(s.pbr) > 0)) return { ...out, result: "missing", fy, negEq: true };
  if (v == null || (!us && (fy == null || fy < r.since))) return { ...out, result: "missing", fy };
  return { ...out, result: v < r.floor ? "fail" : "ok", fy, now: v, newer: us ? null : fy > r.since };
}

// Operating profit down 2 years running (keep, annual). corp.json op = [fy, fy-1, fy-2] in 억원 from the 사업보고서
// of year fy (DART fnlttSinglAcntAll, reprt_code 11011: thstrm, frmtrm, bfefrmtrm). A newer report than at purchase
// fails the rule when op[0] < op[1] < op[2] (any sign: a deeper loss is a fall too).
function evalOp(r, h, s, co) {
  if (!isYear(r.since)) return pendingOf(r);
  const out = { id: "opDecline", kind: "keep", check: "checked", input: "op", since: r.since };
  const fy = s ? fyOf(s, co) : co ? num(co.fy) : null;
  const op = co && Array.isArray(co.op) ? [0, 1, 2].map((i) => num(co.op[i])) : [null, null, null];
  // 2026-12-30 (Jack's answer 4, option b, line 4c): 영업이익 blanked because one 사업보고서 covers under 12 months (repair.js perShort):
  // line 4c, never "자료를 받지 못해" (the three short periods are not the three years this rule reads)
  if (op[0] == null && (perShort(co) || perShort(s))) return { ...out, result: "missing", fy, short: true };
  if (fy == null || fy < r.since || op[0] == null) return { ...out, result: "missing", fy };
  if (fy === r.since) return { ...out, result: "ok", fy, now: op, newer: false };   // the purchase report: nothing new
  if (op[1] == null || op[2] == null) return { ...out, result: "missing", fy, now: op };
  return { ...out, result: fellTwice(op) ? "fail" : "ok", fy, now: op, newer: true };
}

// Line 4c (option b of question 4 of the 12-31 morning update): a purchase of a stock carrying the short-period mark gets its ROE and
// 영업이익 rules as "not checked yet" (engine.ruleBook: check "pending" like the 부채비율 rule without its figure, perShort 1, since = the
// purchase report year), never left out. -> true for such a saved rule.
const shortSlot = (r) => !!r && typeof r === "object" && r.check === "pending" && r.perShort === 1 && (r.id === "roeFloor" || r.id === "opDecline")
  && isYear(r.since);
// While the stock still carries the mark: not checked, line 4c (the same result as a rule saved before the mark, evalRoe · evalOp short).
// After it: the 영업이익 rule reads only its purchase report year (since), so it runs as one saved with figures; the ROE rule's floor is half
// the ROE at purchase, which was blank, so it stays 준비 중 (slot: true, the rule book shows it). #318 review S4: on its first two reports
// after since, the 영업이익 rule's three years would still include the short period (as would a rule saved before the mark): the PR that lifts
// the mark (line 4b) handles that, and the ROE rule's 준비 중, before the mark can lift (docs/HANDOFF.md § 0).
function evalSlot(r, h, s, co) {
  if (r.id === "opDecline") return evalOp({ ...r, check: "checked" }, h, s, co);
  const us = (h.cls || (s && s.cls)) === "us";
  const v = s ? num(s.roe) : null;
  if (v == null && (perShort(co) || perShort(s))) {
    const out = { id: "roeFloor", kind: "keep", check: "checked", input: "roe", since: r.since, limit: null, result: "missing", fy: s ? fyOf(s, co) : null };
    // #318 review N2: the owners' profit check first (repair.js nioNa), in evalRoe's order, so a stock with both reads as a saved ROE rule does
    if (!us && nioNa(co)) return { ...out, na: true };
    return { ...out, short: true };
  }
  return { ...pendingOf(r), slot: true };
}

// Weight band (portfolio arithmetic, not a price rule). The stored target and bands ([0.75, 1.25, 1.4] x target) are
// shares of the plan's whole amount; they are rebased over the targets of the held stocks (ref = planTarget /
// targetSum), so target, bands and now are all shares of the held value. bands are the edges used today: the rebased
// edges (refBands) widened by the plan's gap on its side (gap = planW - ref; 0 without plan weights).
function evalBand(r, h, weights) {
  const planTarget = num(r.target);
  const planBands = Array.isArray(r.bands) ? r.bands.map(num) : [];
  if (!(planTarget > 0) || planBands.length !== 3 || planBands.some((x) => x == null)) return pendingOf(r);
  const out = { id: "band", kind: "band", check: "checked", input: "price", planTarget, planBands };
  // a held stock is missing from today's data: the other bands wait (no status) — but only a stock whose own price is in
  // today's data; one without a price is "missing" (확인 필요) as always, and so is the missing stock itself
  if (weights.paused && !weights.absent.includes(h.t) && weights.px.has(h.t)) return { ...out, target: planTarget, bands: planBands, result: "paused" };
  if (weights.paused) return { ...out, target: planTarget, bands: planBands, result: "missing", missingPrice: weights.px.has(h.t) ? weights.missing : [...new Set([...weights.missing, h.t])] };
  if (!weights.ok || !weights.w.has(h.t)) return { ...out, target: planTarget, bands: planBands, result: "missing", missingPrice: weights.missing || [] };
  // the held targets' sum as added up (as it always was). With stored plan weights (v19.7a) it is taken to 12 decimals: adding
  // the same targets up again after other stocks' targets changed can differ in the float's last bit, which would move an
  // untouched band in its last digit. A portfolio without stored weights keeps the sum exactly as before.
  const k0 = weights.targetSum > 0 ? weights.targetSum : 1;
  const k = weights.planW && weights.planW.stored ? Math.round(k0 * 1e12) / 1e12 || k0 : k0;
  const ref = planTarget / k, refBands = planBands.map((b) => b / k);
  const planW = weights.planW ? weights.planW.get(h.t) : null;
  const gap = planW != null ? planW - ref : 0;
  const bands = [refBands[0] + Math.min(0, gap), refBands[1] + Math.max(0, gap), refBands[2] + Math.max(0, gap)];
  const v = weights.value.get(h.t), px = weights.px.get(h.t), T = weights.total, w = weights.w.get(h.t);
  // one share sold (the money leaves the stocks) or bought: is the weight then closer to ref?
  const dist = (x) => Math.abs(x - ref);
  const sellCloser = T - px > 0 && dist((v - px) / (T - px)) < dist(w) - EPS;
  const buyCloser = dist((v + px) / (T + px)) < dist(w) - EPS;
  const band = w > bands[2] + EPS && sellCloser ? "trim" : w > bands[1] + EPS ? "high" : w < bands[0] - EPS && buyCloser ? "low" : null;
  return { ...out, target: ref, refBands, bands, gap, planW, scale: k, result: band ? "band" : "ok", band, now: w };
}

// trend: the Korean dividend-trend switch (engine.js KR_DIV_TREND unless a test passes another state).
export function evalRule(r, h, s, co, deck, weights, trend = KR_DIV_TREND) {
  if (shortSlot(r)) return evalSlot(r, h, s, co);
  if (!r || typeof r !== "object" || r.check !== "checked") return pendingOf(r);
  switch (r.id) {
    case "divCut": return evalDiv(r, h, s, co, deck, trend);
    case "debtCeiling": return evalDebt(r, h, s, co);
    case "roeFloor": return evalRoe(r, h, s, co);
    case "opDecline": return evalOp(r, h, s, co);
    case "band": return evalBand(r, h, weights);
    default: return pendingOf(r);                                 // a rule this version cannot read is not checked
  }
}

// The reasons behind a holding's status, most serious first. Each one names its rule, its numbers and its report year.
// Dividend reasons carry `confirm` (the item to answer) and the current `answer`, so the screen can change it.
function reasonsOf(results, unit = false) {
  const out = [];
  let unitSaid = false, shortSaid = false;
  for (const x of results) {
    if ((x.result === "missing" || x.missing) && unit && UNIT_INPUTS.includes(x.input)) {
      // the unit check blanked this input: one reason for all of them (the line says why once), still 확인 필요
      if (!unitSaid) out.push({ level: "check", code: "missing", rule: x.id, input: x.input, fy: x.fy ?? null, unit: true });
      unitSaid = true;
    } else if ((x.result === "missing" || x.missing) && x.short) {
      // line 4c (a 사업보고서 under 12 months blanked ROE and 영업이익): one reason for both rules, the line once. Not checked, never 확인 필요
      // (shortUnchecked; option b of question 4 of the 12-31 morning update): level "none" gives the holding no status of its own
      if (!shortSaid) out.push({ level: "none", code: "missing", rule: x.id, input: x.input, fy: x.fy ?? null, short: true });
      shortSaid = true;
    } else if (x.result === "missing" || x.missing) {
      out.push({ level: "check", code: "missing", rule: x.id, input: x.input, fy: x.fy ?? null, ...(x.missingPrice ? { missingPrice: x.missingPrice } : {}),
        ...(x.na ? { na: true } : {}), ...(x.short ? { short: true } : {}), ...(x.negEq ? { negEq: true } : {}) });
    }
    if (x.id === "divCut" && x.drops) {
      for (const d of x.drops) {
        const confirm = { t: d.t, rule: "divCut", fy: d.fy, a: d.a, b: d.b };
        if (d.answer === "cut") out.push({ level: "broken", code: "divCut", rule: "divCut", fy: d.fy, a: d.a, b: d.b, confirm, answer: "cut" });
        else if (!d.answer) out.push({ level: "check", code: "divDrop", rule: "divCut", fy: d.fy, a: d.a, b: d.b, confirm, answer: null });
      }
    } else if (x.result === "fail") {
      if (x.id === "debtCeiling") out.push({ level: "watch", code: "debtOver", rule: x.id, now: x.now, limit: x.limit, fy: x.fy });
      if (x.id === "roeFloor") out.push({ level: "watch", code: "roeUnder", rule: x.id, now: x.now, limit: x.limit, fy: x.fy });
      if (x.id === "opDecline") out.push({ level: "watch", code: "opFell2", rule: x.id, op: x.now, fy: x.fy });
    } else if (x.result === "band") {
      out.push({ level: x.band, code: "band", rule: "band", band: x.band, now: x.now, target: x.target, bands: x.bands });
    }
  }
  return out.sort((a, b) => LEVEL[a.level] - LEVEL[b.level]);
}

// v19.6a: a holding sold down to 0 and kept (남겨 두기). Three ways to read it, one switch (final review S1; Jack chose "own" on 2026-11-13):
//   "off"   what was live before v19.6a (v19.3d2, Jack 2026-11-08): it is left out of the band rules ("다 팔고 목표 비중만 남아
//           있어요."), the other targets are rebased over what is held.
//   "spec"  spec v19.6 A.1 to the letter: it counts as held with 0 shares and every band is read over the whole plan. It can
//           show as below its band (먼저 사요) and 추가로 넣을 돈 buys it back — but in a small or concentrated portfolio the
//           OTHER holdings then read above their bands (three equal stocks, one sold out and kept: the two left sit at 50%
//           against an edge of 46.7% and read 일부 팔아요), the false sell instruction "off" was chosen to avoid.
//   "own"   (what ships, Jack 2026-11-13) the sold-out holding is read at 0 shares against its own band over the whole
//           plan, so it reads 먼저 사요 and 추가로 넣을 돈 buys it back first, while every other holding keeps the "off"
//           reading (rebased over what is held): the sale gives no other holding a new 일부 팔아요 or 더 안 사요.
// ctx.soldOutBands ("off" · "spec" · "own"): set only by tests, to check all three.
export const SOLD_OUT_BANDS = "own";
const SOLD_OUT_MODES = ["off", "spec", "own"];

// One held stock. -> { t, nk, cls, kind, qty, status, reasons, rules, w, target, value, px, d1, dv, pxd, bigMove, noNewMoney }
//   dv (2026-11-14): the change of its value today, for the portfolio's 오늘 only (engine.valueD1: d1, or for a stock that did
//   not trade its reference price's change, data.json ntD1; d1 itself stays blank for it, never shown as a change)
//   px (v19.6a): today's won price of one share (for 추가로 넣을 돈 when 0 shares are held: SOLD_OUT_BANDS "spec" · "own")
//   pxd (v19.1c): the stock's own price date when it is priced at an earlier close than the US date (data.json pxd), else
//   null; its d1 is then null (engine.todayD1), so it is never a 큰 움직임 and the screens name it in their notes.
export function evaluateHolding(h, deck, ctx, weights, qty) {
  const s = ctx.byT.get(h.t) || null;
  const co = ctx.coByT.get(h.t) || null;
  // ctx.krDivTrend: set only by tests, to check both states of the switch; todayCtx leaves it out (the switch applies)
  const trend = typeof ctx.krDivTrend === "boolean" ? ctx.krDivTrend : KR_DIV_TREND;
  // v19.6a (verification B1, Jack 2026-11-14): a holding sold out and kept, read with 0 shares ("spec" · "own"). Its other
  // rules are read; passing rules are not shown (nor counted as 준비 중); failing ones show, without a status or action.
  // - None of them fails (규칙 깨짐, 지켜봐요, 확인 필요: NO_NEW_MONEY, what stops new money for a held stock): it is read on its
  //   weight band, 먼저 사요 or 할 일 없음.
  // - One fails (a dividend cut, 부채비율 over its ceiling, a figure missing today, a drop not answered yet): the band is not
  //   read, so no 먼저 사요 and no target (추가로 넣을 돈 skips it and buys what "off" buys); its rule rows and reasons are the
  //   failing rules in the wording a held stock gets for them (it must never look blank), and its status is "none": no
  //   action chip, nothing on 홈, no 규칙대로면 팔 때예요 for 0 shares. soldOutFails says so.
  // - None fails but line 4c leaves its ROE or 영업이익 rule not checked (#318 review S1): read on its band as above, with those rules beside it
  //   (unread below).
  const zero = qty === 0;
  const full = Array.isArray(h.rules) ? h.rules : [];
  // 공시 단위 확인: a Korean stock whose statement numbers the pipeline blanked (data.json or corp.json unitChk)
  const unit = !!s && s.cls === "kr" && (unitHeld(s) || unitHeld(co));
  // unit: a rule the unit check holds reads as it does in the holding's own reasons (its 확인 필요, never line 4c's not checked)
  const fails = (x) => reasonsOf([x], unit).some((y) => NO_NEW_MONEY.includes(y.level));
  const read = zero ? full.filter((r) => !(r && r.id === "band")).map((r) => evalRule(r, h, s, co, deck, weights, trend)) : [];
  const failing = read.filter(fails);
  const soldOutFails = failing.length > 0;
  // #318 review S1 (option a): one that fails nothing still carries the ROE and 영업이익 rules line 4c leaves not checked (shortUnchecked:
  // never one the unit check holds, which fails it above). They add no status (reasonsOf level "none": its band still reads 먼저 사요 or 할 일
  // 없음, and 추가로 넣을 돈 buys it back as before), but its row says line 4c once (its one short reason) and they count with the rules not
  // checked (evaluateDeck notChecked), as for a held stock. Its passing and 준비 중 rules stay out, as before.
  const unread = zero && !soldOutFails ? read.filter((x) => shortUnchecked(x, unit)) : [];
  const book = zero ? (soldOutFails ? [] : [bandRuleOf(h)].filter(Boolean)) : full;
  const rules = soldOutFails ? failing : [...book.map((r) => evalRule(r, h, s, co, deck, weights, trend)), ...unread];
  const reasons = reasonsOf(rules, unit);
  // No rule that could be checked at all (an empty or malformed book, only possible in a hand-made file): nothing was
  // checked, so never 할 일 없음. #318 review S2: a rule line 4c leaves not checked (shortUnchecked) was not checked either, so a book of
  // only those (and 준비 중 rules) is 확인 필요 too: then their one reason, line 4c, says why at level "check" (as it read before option b),
  // in place of the general noRules line. Round 2 S-B: while the bands are paused (another holding is missing from today's
  // data or has an unconfirmed split), a holding with such a rule does not count its paused band as checked either, so it
  // reads 확인 필요 with line 4c (as it does on main), never 이상 없어요 on 홈 with nothing checked. A plain holding is unchanged.
  const hasShort = rules.some((x) => shortUnchecked(x, unit));
  const counted = (x) => x.check === "checked" && !shortUnchecked(x, unit) && !(hasShort && x.id === "band" && x.result === "paused");
  if (!soldOutFails && !rules.some(counted)) {
    const short = reasons.find((y) => y.short && y.level === "none");
    if (short) { short.level = "check"; reasons.sort((p, q) => LEVEL[p.level] - LEVEL[q.level]); } else reasons.unshift({ level: "check", code: "noRules" });
  }
  const status = soldOutFails ? "none" : reasons.length ? reasons[0].level : "none";
  const d1 = todayD1(s);
  const pxd = ownCloseDate(s, s && s.cls === "kr" ? ctx.pxDate : ctx.usPxDate);   // 2026-11-19 (Jack): a Korean stock's own date is against pxDate
  // 2026-11-20 (review A): a US stock carried at its last confirmed close keeps its mark (pxc), so 홈 오늘 확인할 일 and 추가로 넣을 돈 group
  // it with Jack's line (data.js ownCarried), not the halted sentence
  const band = rules.find((x) => x.id === "band" && x.check === "checked");
  const div = rules.find((x) => x.id === "divCut" && x.drops);
  return {
    t: h.t, nk: h.nk, cls: h.cls || (s && s.cls) || null, kind: h.kind || null, qty, ...(zero ? { soldOutFails } : {}),
    status, reasons, rules, unit,
    // every dividend drop after purchase with its answer (null / "cut" / "notCut"): the screen keeps both answers open
    divDrops: div ? div.drops : [],
    // w and target are both shares of the held value (target rebased); planTarget is the plan's share of the amount
    w: weights.ok && weights.w.has(h.t) ? weights.w.get(h.t) : null,
    target: band && band.result !== "missing" && band.result !== "paused" ? band.target : null,
    planTarget: band ? band.planTarget : num(h.target),
    value: (weights.ok || weights.paused) && weights.value && weights.value.has(h.t) ? weights.value.get(h.t) : null,
    px: weights.px && weights.px.has(h.t) ? weights.px.get(h.t) : null,
    absent: !s,                                                   // not in today's data at all (v19.0c: the row stays)
    // a note only: never changes the status. Never on a 0-share holding (verification nit: not in 홈's 큰 움직임)
    d1, dv: valueD1(s), pxd, ...(pxd && s && s.cls === "us" && s.pxc === true ? { pxc: true } : {}), bigMove: qty !== 0 && d1 != null && Math.abs(d1) >= BIG_MOVE,
    noNewMoney: soldOutFails || NO_NEW_MONEY.includes(status),
  };
}

const zeroCounts = () => Object.fromEntries(STATUS_ORDER.map((s) => [s, 0]));

// One saved deck. -> { ok: false, why, days } when the data cannot be used today (no status at all), else
// { ok: true, id, name, holdings, counts, todo, notChecked, notCheckedIds, bigMoves, weights: { ok, missing, paused },
//   absent, unheld, bandPlanned, bandHeld, rebased }   rebased: some planned stocks were never bought, so targets were rebased
//   absent: held stocks missing from today's data (v19.0c): their rows stay, the other bands are paused
//   spl: held stocks bought before a split no filing confirms (spheld.js; #186 follow-up): the same, their holding marked spl (only when
//   there is one: otherwise main's shape, key for key)
//   counts: holdings per status · todo: 규칙 깨짐 + 확인 필요 (오늘 확인할 일) · notChecked: 준비 중 rules of the held
//   stocks and those line 4c leaves not checked (notCheckedRule; the "자동으로 확인할 자료가 아직 없는 규칙이 {n}개 있어요" line),
//   notCheckedIds: which kinds of rule
export function evaluateDeck(deck, ctx) {
  if (!ctx.state.ok) return { ok: false, why: ctx.state.why, days: ctx.state.days ?? null, id: deck && deck.id };
  const held = heldQty(deck);
  // v19.3d (v19.3 F.1): a portfolio made with 가진 종목 넣기 has no per-stock rule book. Its held stocks (imported rows
  // and any later records, held.js) are read here but get no per-stock status: nothing in it is 확인 필요 or 할 일 없음.
  // Only the four portfolio rules run on it (pf.js pfState), and 홈 and 포트폴리오 show those instead.
  if (deck && deck.kind === "imported") {
    return { ok: true, id: deck.id, name: deck.name, pxDate: ctx.pxDate, imported: true, held: [...held.entries()], holdings: [], counts: zeroCounts(),
      todo: 0, notChecked: 0, notCheckedIds: [], bigMoves: [], weights: { ok: false, missing: [] }, absent: [], unheld: [], bandPlanned: 0, bandHeld: 0,
      rebased: false };
  }
  // v19.3d: a holding sold down to 0 shares (its records add up to 0, held.js) is sold out, never "planned, never bought":
  // it is not in unheld (v19.6 A.1). SOLD_OUT_BANDS "off": the other targets are rebased over what is held (kept in the
  // target sum at weight 0 instead, every stock still held would read as over its target and get a wrong 비중 줄이기
  // instruction), and the rebased note ("계획한 {n}종목 중 {m}종목만 샀어요") is not about it: v19.3d2 (Jack) shows "다 팔고 목표
  // 비중만 남아 있어요." for the sold-out holding instead (soldOut), so bandPlanned leaves it out.
  // "spec": a sold-out holding with a band rule and a price today is held with 0 shares for everyone's bands.
  // "own": the same holding gets its own reading over the whole plan (the "spec" weights), beside the "off" reading of the rest.
  // Either way it is read on its band only (evaluateHolding with 0 shares): 먼저 사요 or 할 일 없음.
  const units = heldUnits(deck);
  const soldOut = (deck.holdings || []).filter((h) => h && units.has(h.t) && units.get(h.t) <= 0).map((h) => h.t);
  const mode = SOLD_OUT_MODES.includes(ctx.soldOutBands) ? ctx.soldOutBands : SOLD_OUT_BANDS;
  const targetsOf = (set) => {
    const m = new Map();
    for (const h of deck.holdings || []) {
      const b = h && set.has(h.t) && !m.has(h.t) ? bandRuleOf(h) : null;
      if (b) m.set(h.t, num(b.target));
    }
    return m;
  };
  const absent = [...held.keys()].filter((t) => !ctx.byT.has(t));
  // #186 follow-up (Jack, 2026-12-03, answer 9): a held Korean stock marked spNo whose records held shares over that day (spheld.js): its
  // count is on the old basis, so its value is unknown. Left out of the totals like a missing stock (track.js, the approved line names it).
  const spl = [...held.keys()].filter((t) => ctx.byT.has(t) && spHeld(deck, t, ctx.byT.get(t), ctx.coByT ? ctx.coByT.get(t) || null : null));
  // With a held stock missing from today's data (or one of spl), the weights wait for all held stocks (with or without a band rule).
  const weightsOf = (set, tg) => {
    const w = absent.length || spl.length ? pausedWeights(set, ctx, absent, spl) : deckWeights(set, ctx, tg);
    if (w.ok) w.planW = planWeights(deck, tg);
    return w;
  };
  // only one with a price today: a 0-share holding without one must not stop the weights (or the money totals) of the rest
  const cand = mode === "off" ? [] : (deck.holdings || []).filter((h) => h && soldOut.includes(h.t) && bandRuleOf(h)
    && ctx.byT.has(h.t) && priceWon(ctx.byT.get(h.t), ctx.fx) > 0).map((h) => h.t);
  const candSet = new Map([...held, ...cand.map((t) => [t, 0])]);
  const candWeights = cand.length ? weightsOf(candSet, targetsOf(candSet)) : null;
  // v19.6a (verification S-a): read with 0 shares only when those weights can be read today (something is held, every price
  // is known, nothing is missing from the data). Otherwise — every holding sold out and kept among them — they read as
  // under "off" (no status, the approved sold-out line), never 확인 필요 for a weight nobody can have.
  const zeros = candWeights && candWeights.ok ? cand : [];
  const withZeros = zeros.length ? candSet : held;
  const banded = mode === "spec" ? withZeros : held;
  const targets = targetsOf(banded);
  const weights = weightsOf(banded, targets);
  const zeroOwn = mode === "own" ? zeros : [];
  const zeroWeights = zeroOwn.length ? candWeights : null;
  // Jack, 2026-11-14 (never blank), final review S2: a sold-out kept holding that is not read with 0 shares here (its weights
  // cannot be read today, or it has no price or no band) is still shown when it fails any of its own rules: its failing rule
  // rows, no status, no target, no new money, nothing on 홈 (evaluateHolding with 0 shares and no weights). One that fails
  // nothing reads as under "off" (no row).
  const failOnly = mode === "off" ? [] : soldOut.filter((t) => !zeros.includes(t));
  const bandPlanned = new Set((deck.holdings || []).filter((h) => h && bandRuleOf(h) && (mode === "spec" ? banded.has(h.t) || !soldOut.includes(h.t) : !soldOut.includes(h.t))).map((h) => h.t)).size;
  const holdings = [], unheld = [];
  const seen = new Set();
  for (const h of deck.holdings || []) {
    if (!h || seen.has(h.t)) continue;
    seen.add(h.t);
    if (banded.has(h.t)) holdings.push(evaluateHolding(h, deck, ctx, weights, banded.get(h.t)));
    else if (zeroOwn.includes(h.t)) holdings.push(evaluateHolding(h, deck, ctx, zeroWeights, 0));
    else if (failOnly.includes(h.t)) { const x = evaluateHolding(h, deck, ctx, { ok: false, missing: [] }, 0); if (x.soldOutFails) holdings.push(x); }
    else if (!soldOut.includes(h.t)) unheld.push(h.t);
  }
  for (const x of holdings) if (spl.includes(x.t)) x.spl = true;      // its value and weight are blank (the screens say why)
  const counts = zeroCounts();
  let notChecked = 0;
  const ids = new Set();
  for (const x of holdings) {
    counts[x.status]++;
    for (const r of x.rules) if (notCheckedRule(r, x.unit)) { notChecked++; if (r.id) ids.add(r.id); }
  }
  return { ok: true, id: deck.id, name: deck.name, pxDate: ctx.pxDate, holdings, counts, todo: counts.broken + counts.check,
    notChecked, notCheckedIds: [...ids], bigMoves: holdings.filter((x) => x.bigMove).map((x) => x.t),
    weights: { ok: weights.ok, missing: weights.ok ? [] : weights.missing, ...(weights.paused ? { paused: true } : {}) }, absent, ...(spl.length ? { spl } : {}), unheld, soldOut,
    // zeroOwn ("own"): the sold-out holdings read on their own, over the whole plan (their target is not a share of what is held)
    ...(zeroOwn.length ? { zeroOwn } : {}),
    bandPlanned, bandHeld: targets.size, rebased: targets.size > 0 && targets.size < bandPlanned };
}

// Every saved deck. Stale or failed data: { ok: false, why, days } and no deck is evaluated.
export function evaluateAll(decks, ctx) {
  if (!ctx.state.ok) return { ok: false, why: ctx.state.why, days: ctx.state.days ?? null, decks: [] };
  const out = (decks || []).map((d) => evaluateDeck(d, ctx));
  const counts = zeroCounts();
  for (const d of out) for (const k of STATUS_ORDER) counts[k] += d.counts[k];
  return { ok: true, decks: out, counts, todo: counts.broken + counts.check, notChecked: out.reduce((a, d) => a + d.notChecked, 0),
    bigMoves: out.flatMap((d) => d.bigMoves), ...(ctx.state.late ? { late: ctx.state.late } : {}) };
}
