// Data loading for app.html. Same-origin files only, through src/data.js (loadJson: no-store fetch, NaN repair).
// v19.1a: disc.json too, but only when a company page opens or (v19.3e) 홈 opens with a Korean stock held (loadDisc).
// 2026-11-08: a page brought back into view with stale data fetches the files once more (refetchNewer, returnWatch).
// Only the v17.5 format is accepted: data.json and corp.json must carry pxDate and publishedAt, macro.json publishedAt
// (macro.json has no price date in the v17.5 format). Anything else is a load failure, never example data.
// The preview page (app-preview.html) does not fetch anything: it passes its embedded fictional files to resolveLoad.
import { loadJson, freshness, staleAfterTime, ownCloseReport, ownAgedOf, setOwnCarryWide, usCarryCounts, STALE_DAYS, daysSince, nextFreshChange, kstDate, FRESH_RECHECK_MAX_MS } from "../data.js";
import { lateDays } from "./tradedays.js";
import { detectFeatures, missingForBuild, CUSHION_ASSETS, setDataShape } from "./engine.js";
import { R2022 } from "./y2022.js";
import { setEpsBasis } from "./fix.js";
import { setNofile } from "./spheld.js";
import { setSdivWait } from "./sdivwait.js";
import { C, mdText } from "./format.js";
import { fcurTotStrip, pxAdjHold, pxAdjMarked, pxAdjReadable, pxAdjLines, perShortHold } from "../repair.js";
import { fundBookOff } from "./fcur.js";

// publishedAt must be a time we can read: without it we cannot tell whether the data is fresh, so the file is refused
// like any other format problem (the load-failure message), never treated as fresh.
export const isV175 = (d) => !!(d && typeof d === "object" && !Array.isArray(d) && d.pxDate && d.publishedAt
  && typeof d.publishedAt === "string" && Number.isFinite(Date.parse(d.publishedAt)));

export const CHECKS = {
  data: (d) => isV175(d) && Array.isArray(d.stocks) && d.stocks.length > 0,
  corp: (d) => isV175(d) && Array.isArray(d.companies),
  macro: (d) => !!(d && typeof d === "object" && d.publishedAt),
  // v19.1a: disc.json (the 공시 tab): the v17.5 file with its two lists and its content date (asOf, YYYY-MM-DD)
  disc: (d) => !!(d && typeof d === "object" && !Array.isArray(d) && Array.isArray(d.insider) && Array.isArray(d.nps)
    && typeof d.asOf === "string" && /^\d{4}-\d{2}-\d{2}$/.test(d.asOf) && typeof d.publishedAt === "string" && Number.isFinite(Date.parse(d.publishedAt))),
};

// opts.signal: stops the requests (loadFirst's time limit; refetchNewer's, when a page whose first load failed comes back into view).
export async function loadAll(now, opts) {
  const o = opts && opts.signal ? { signal: opts.signal } : undefined;
  const [data, corp, macro] = await Promise.all([
    loadJson("./data.json", CHECKS.data, o),
    loadJson("./corp.json", CHECKS.corp, o),
    loadJson("./macro.json", CHECKS.macro, o),
  ]);
  return resolveLoad({ data, corp, macro }, now);
}

// The live page's first load (main.jsx): loadAll with a time limit, FIRST_LOAD_TIMEOUT_MS (60 s, the same limit as disc.json's
// and a return's fetch). PR #201 review, 2026-11-28: before it, a connection that never answered and never failed kept every
// screen on the loading state (titles only, no cards and no message) for as long as the browser kept the request open.
// One budget for the whole load, as refetchNewer's: once it passes, every request still out is stopped (AbortController),
// so its answer can never arrive later. A stopped data.json or corp.json is a plain load failure (resolveLoad: the
// load-failure message on every screen, the reason "not finished in 60 s" in the console: no answer yet, or one still
// arriving; one more try on a return to view: returnWatch, and app.jsx gives a return made during the load its one fetch),
// exactly as a network error; a stopped macro.json alone goes on without it, as when it fails to load.
// A load that finishes inside the limit is unchanged (the timer is cleared). opts.timeoutMs: for tests. Without
// AbortController there is no limit, as loadWithin (every browser that runs app.html has it).
export async function loadFirst(now, opts = {}) {
  const ms = opts.timeoutMs == null ? FIRST_LOAD_TIMEOUT_MS : opts.timeoutMs;
  const ctrl = typeof AbortController === "function" ? new AbortController() : null;
  if (!ctrl) return loadAll(now);
  const timer = setTimeout(() => ctrl.abort(new Error("not finished in " + Math.round(ms / 1000) + " s")), ms);
  try {
    return await loadAll(now, { signal: ctrl.signal });
  } finally {
    clearTimeout(timer);
  }
}

// v19.1a: disc.json, only when a company page opens or (v19.3e) 홈 opens with a Korean stock held (the live page; app.jsx
// asks once per visit). -> { ok, data, error }
// #90 review follow-up (2026-11-08): it gives up after REFETCH_TIMEOUT_MS, the data refetch's limit. A hung connection
// would otherwise keep 홈's 오늘 볼 것 and the 공시 tab waiting for good: a timeout is a plain failure (the load-failure
// message there), with the reason in the console (app.jsx).
export function loadDisc() {
  return loadWithin("./disc.json", CHECKS.disc, REFETCH_TIMEOUT_MS);
}
// loadJson with a time limit (ms): the request is stopped then and the answer is { ok: false, error: "no answer in N s" }.
export async function loadWithin(path, check, ms) {
  const ctrl = typeof AbortController === "function" ? new AbortController() : null;
  if (!ctrl) return loadJson(path, check);
  const timer = setTimeout(() => ctrl.abort(new Error("no answer in " + Math.round(ms / 1000) + " s")), ms);
  try {
    return await loadJson(path, check, { signal: ctrl.signal });
  } finally {
    clearTimeout(timer);
  }
}

// v19.3a: company logos are our own files on this site (the logos branch, copied in by Deploy; never another site).
// The index is asked for once, by the live page only (main.jsx hands this to logo.jsx); the preview never asks.
export const LOGO_DIR = "./logos/";
export const logoIndexOk = (d) => !!(d && typeof d === "object" && !Array.isArray(d) && d.version === 1
  && d.logos && typeof d.logos === "object" && !Array.isArray(d.logos));
export function loadLogoIndex() {
  return loadJson("./logos/index.json", logoIndexOk);
}

// v19.1c: console warnings at load about the dates the screens use (never silent): the fallback to the 4-day rule when the
// file has no staleAfter or one that cannot be read, the day count from publishedAt when nextPub is missing, and the US stocks priced at an earlier close (pxd), with counts. A pxd
// that cannot be read is its own warning: that stock shows its price with no date and no change. A readable staleAfter says
// nothing (console.warn only: nothing here writes to stdout, which the Node tests read).
export function logDates(d) {
  const sa = d.staleAfter;
  if (sa == null) console.warn("[v2] data.json staleAfter is missing or null: stale after " + STALE_DAYS + " days from publishedAt");
  else if (staleAfterTime(sa) == null) console.warn("[v2] data.json staleAfter cannot be read (" + JSON.stringify(sa) + "): stale after " + STALE_DAYS + " days from publishedAt");
  // A readable staleAfter without a readable nextPub: the warning still shows when staleAfter passes, but its day count n
  // counts from publishedAt, not from the morning the publish was due (data.js freshness).
  else if (!(typeof d.nextPub === "string" && /^\d{4}-\d{2}-\d{2}$/.test(d.nextPub))) {
    console.warn("[v2] data.json nextPub is " + (d.nextPub == null ? "missing or null" : "not a YYYY-MM-DD date (" + JSON.stringify(d.nextPub) + ")")
      + ": once staleAfter passes, the day count of the warning counts from publishedAt, not from the due day");
  }
  // 2026-11-19 (Jack): US stocks are read against usPxDate as before; Korean stocks at their last confirmed close (pxd, pxSrc.own)
  // against pxDate, said in a line of their own
  const r = ownCloseReport(d.stocks.filter((s) => !(s && s.cls === "kr")), d.usPxDate);
  const k = ownCloseReport(d.stocks.filter((s) => s && s.cls === "kr"), d.pxDate);
  if (k.own.length) {
    console.warn(`[v2] ${k.own.length} Korean stocks at their last confirmed close before ${d.pxDate} (pxd: today's close not confirmed by two sources; `
      + "no daily change; each screen shows Jack's line): " + k.own.slice(0, 30).map(([t, x]) => `${t} ${x}`).join(", ") + (k.own.length > 30 ? ` and ${k.own.length - 30} more` : ""));
  }
  if (k.same.length || k.bad.length) console.warn(`[v2] Korean stocks with a pxd equal to pxDate (${k.same.length}) or that cannot be read (${k.bad.length}) (not expected; the gate refuses both): ${[...k.same, ...k.bad].slice(0, 30).join(", ")}`);
  const us = d.stocks.filter((s) => s && s.cls === "us").length;
  if (r.own.length) {
    console.warn(`[v2] ${r.own.length} of ${us} US stocks at an earlier close than ${d.usPxDate} (pxd, no daily change): `
      + r.own.slice(0, 30).map(([t, x]) => `${t} ${x}`).join(", ") + (r.own.length > 30 ? ` and ${r.own.length - 30} more` : ""));
    // 2026-11-20 (Jack): of those, the ones carried at their last confirmed close because Yahoo had no close (pxc; Jack's line)
    const pc = new Set(d.stocks.filter((s) => s && s.cls === "us" && s.pxc === true).map((s) => String(s.t)));
    const c = r.own.filter(([t]) => pc.has(t));
    if (c.length) console.warn(`[v2] ${c.length} of them carried at their last confirmed close (pxc: Yahoo had no close for ${d.usPxDate}; each screen shows Jack's line): `
      + c.slice(0, 30).map(([t, x]) => `${t} ${x}`).join(", ") + (c.length > 30 ? ` and ${c.length - 30} more` : ""));
  }
  // pxd equal to usPxDate: the pipeline never writes it (the field is left out then) and the publication gate refuses it. If it
  // ever comes, the price is at the US date anyway, so the stock is shown like any other (its d1 is still not read).
  if (r.same.length) console.warn(`[v2] ${r.same.length} US stocks carry pxd equal to usPxDate (not expected; shown at the US date, no daily change): ${r.same.slice(0, 30).join(", ")}`);
  if (r.bad.length) console.warn(`[v2] ${r.bad.length} US stocks with a pxd that cannot be read (price shown with no date and no daily change): ${r.bad.slice(0, 30).join(", ")}`);
  return r;
}

// v19.1c: the stale check again, without fetching or changing any data: an app opened in the morning and left open must
// show the warning once staleAfter passes (16:47 on the due day), and the day count n moves at midnight-of-publish. App
// (app.jsx) calls this when the page is shown again (visibilitychange, focus) and from a timer (nextFreshCheck).
// -> the same load object when nothing a screen reads changed (no re-render), else a copy with the new fresh and checkedAt
// (todayCtx / rules.js dayState then run again: the 홈 stale band and the daily check follow, including corp.json's 4-day rule).
export function refreshFresh(load, now) {
  if (!load || load.status !== "ok" || load.preview) return load;
  const t = now == null ? Date.now() : now;
  const d = load.data;
  const f = freshness(d.pxDate, d.publishedAt, "ko", t, d.staleAfter, d.nextPub);
  const o = load.fresh || {};
  const corpPub = load.corp && load.corp.publishedAt;
  const sameCorp = daysSince(corpPub, load.checkedAt) === daysSince(corpPub, t);
  // the late check (rules.js checkState, Jack 2026-11-19): on stale data the trading days behind move at 00:00 KST, and the
  // check stops once they pass 5, so a page left open must not keep showing it (fresh data: the count does not matter)
  const lateN = (at) => { const x = at == null ? null : lateDays(d, kstDate(at)); return x ? x.n : null; };
  const sameLate = !(f.stale || o.stale) || lateN(load.checkedAt) === lateN(t);
  if (f.stale === o.stale && f.days === o.days && f.md === o.md && !!f.due === !!o.due && sameCorp && sameLate) return load;
  return { ...load, fresh: f, checkedAt: t };
}
// ms until the stale check can give another answer (data.js nextFreshChange: staleAfter, the next day of either publish
// time, at most an hour), or null (preview, loading, failed: nothing to re-check).
export function nextFreshCheck(load, now) {
  if (!load || load.status !== "ok" || load.preview) return null;
  const base = nextFreshChange(now, [load.data.publishedAt, load.corp && load.corp.publishedAt], load.data.staleAfter);
  // and the next 00:00 KST, when the late check's trading days move (refreshFresh) — also for a file without staleAfter
  const t = now == null ? Date.now() : now;
  const midnight = Date.parse(kstDate(t) + "T00:00:00+09:00") + 86400000 + 1000 - t;
  return Math.max(1000, Math.min(base == null ? FRESH_RECHECK_MAX_MS : base, midnight));
}

// ---- An old page brought back into view fetches the files once (Jack, 2026-11-08, Q9) ----
// "Old page brought back into view: yes, fetch once. If that fails, show the existing stale or failed message."
// Before this, a page left open (a home-screen app resumed days later) never fetched again: it said "N일째 갱신이 멈췄어요"
// until a reload, even when a newer publish was already on the site. A page whose first load failed also tries once more.

// Is the data on screen stale by the rule at this moment: data.json's (staleAfter passed, or the 4-day backstop; data.js
// freshness) or corp.json's 4-day rule (rules.js dayState reads it too). Never for the preview, a load in progress or a
// failed load (nothing loaded to be stale).
export function staleNow(load, now) {
  if (!load || load.status !== "ok" || load.preview) return false;
  const t = now == null ? Date.now() : now;
  const d = load.data;
  if (freshness(d.pxDate, d.publishedAt, "ko", t, d.staleAfter, d.nextPub).stale) return true;
  const corpDays = daysSince(load.corp && load.corp.publishedAt, t);
  return corpDays != null && corpDays > STALE_DAYS;
}

// Should a return to view fetch: the data on screen is stale (staleNow), or the first load failed (the load-failure
// message is on screen). Never on the preview page, never while the first load is still under way.
export const dueOnReturn = (load, now) => !!load && !load.preview && (load.status === "fail" || staleNow(load, now));

const pubMs = (j) => Date.parse((j && j.publishedAt) || "");
const nOf = (a) => (Array.isArray(a) ? a.length : 0);
const errText = (e) => String((e && e.message) || e);
// A fetch made when a page comes back into view gives up after this long: one budget for the whole fetch (every file it
// asks for, data.json first and then the others), not per request. A hung connection would otherwise keep every later
// return from fetching. The first load has the same limit (FIRST_LOAD_TIMEOUT_MS, loadFirst; since 2026-11-28).
export const REFETCH_TIMEOUT_MS = 60000;
// The first load's limit (loadFirst): the same 60 s. Its own name so a test build can set it alone (tests/smoke_v2.py
// load_limit_app); the shipped value is REFETCH_TIMEOUT_MS (tests/test_load_limit.py).
export const FIRST_LOAD_TIMEOUT_MS = REFETCH_TIMEOUT_MS;
// After a return's fetch that put nothing on screen (it failed, found no later publish, or found files from different
// publishes), the next return does not fetch for this long: GitHub Pages lets data.json be cached for 10 minutes
// (max-age=600), so a sooner fetch almost always gets the same copy.
export const REFETCH_GAP_MS = 10 * 60000;

// The files fetched again, the way loadAll fetches them (loadJson: no-store, NaN repair, the same CHECKS), all of them
// stopped once REFETCH_TIMEOUT_MS has passed since the fetch began (opts.timeoutMs for tests). now: for the new state's
// fresh (default: when the files arrived; app.jsx works it out again when the state goes on screen).
// cur: the load state on screen. discNow: the disc.json data on screen (the 공시 tab already loaded it), else null.
// - cur failed (the load-failure message): data.json, corp.json and macro.json through loadAll, with all its checks (macro.json
//   may fail, as on a first load). -> { ok: true, load, disc: null } when it loads, else { ok: false, why } and the failure
//   message stays.
// - cur loaded (stale): data.json first; when it fails or is not a later publish, nothing else is fetched (a site that
//   stopped publishing costs one file per return, not four). Otherwise corp.json and macro.json, and disc.json when discNow.
//   All of them or none: every file must load, pass its check and carry the same publishedAt (the pipeline writes one value
//   into all four and the publication gate checks it), later than the publish on screen. Stricter than a first load on
//   purpose: a macro.json that fails here keeps the data on screen (a first load would go on without it). Then
//   -> { ok: true, load, disc } (disc: the new disc.json data or null); anything else -> { ok: false, why } and the data on
//   screen stays as it is, with its stale line (a file that cannot be read never replaces readable data with the
//   load-failure message).
// The new state goes on screen through adoptLoad. Logged either way, with the counts or the reason.
export async function refetchNewer(cur, discNow, now, opts = {}) {
  const ms = opts.timeoutMs == null ? REFETCH_TIMEOUT_MS : opts.timeoutMs;
  const ctrl = typeof AbortController === "function" ? new AbortController() : null;
  const timer = ctrl ? setTimeout(() => ctrl.abort(new Error("no answer in " + Math.round(ms / 1000) + " s")), ms) : null;
  const o = ctrl ? { signal: ctrl.signal } : undefined;
  try {
    return cur && cur.status === "ok" ? await laterPublish(cur, discNow, now, o) : await retryFailed(cur, now, o);
  } finally {
    if (timer != null) clearTimeout(timer);
  }
}

async function retryFailed(cur, now, o) {
  const head = "[v2] back in view after a failed load";
  let next;
  try {
    next = await loadAll(now, o);
  } catch (e) {
    console.warn(head + ": the fetch of data.json, corp.json and macro.json stopped (" + errText(e) + "); the load-failure message stays");
    return { ok: false, why: errText(e) };
  } finally {
    keepGlobals(cur);                             // the failure on screen reads no data: the readings wait for adoptLoad
  }
  if (!next || next.status !== "ok") {
    console.warn(head + ": fetched data.json, corp.json and macro.json once and they still cannot be used (the reason is logged above); the load-failure message stays");
    return { ok: false, why: "the files still cannot be used" };
  }
  const d = next.data;
  console.info(head + ": fetched data.json, corp.json and macro.json once; the publish of " + d.publishedAt + " (prices of " + d.pxDate
    + ") replaces the load-failure message: " + nOf(d.stocks) + " stocks, " + nOf(next.corp.companies) + " companies"
    + (next.macro ? "" : ", no macro.json") + (next.fresh.stale ? " (stale by its own rule: the stale line shows)" : ""));
  return { ok: true, load: next, disc: null };
}

async function laterPublish(cur, discNow, now, o) {
  const head = "[v2] back in view with stale data (published " + cur.data.publishedAt + ")";
  const keep = (fetched, why) => {
    console.warn(head + ": fetched " + fetched.join(", ") + " once and kept the data on screen (its stale line stays): " + why);
    return { ok: false, why };
  };
  // The publish times on screen (normally one: a first load during a deploy can have mixed them). A publish is later when it
  // is later than the oldest of them and not older than any (never a step back for a file already newer).
  const shown = [cur.data, cur.corp, cur.macro, discNow].map(pubMs).filter(Number.isFinite);
  const data = await loadJson("./data.json", CHECKS.data, o);
  if (!data.ok) return keep(["data.json"], "data.json: " + data.error);
  const p0 = pubMs(data.data);
  if (!(p0 > Math.min(...shown) && p0 >= Math.max(...shown))) {
    return keep(["data.json"], "no later publish on the site (data.json published " + data.data.publishedAt + ")");
  }
  const rest = ["corp", "macro"].concat(discNow ? ["disc"] : []);
  const got = await Promise.all(rest.map((n) => loadJson("./" + n + ".json", CHECKS[n], o)));
  const res = { data };
  rest.forEach((n, i) => { res[n] = got[i]; });
  const names = ["data"].concat(rest);
  const files = names.map((n) => n + ".json");
  const bad = names.filter((n) => !res[n].ok);
  if (bad.length) {
    return keep(files, bad.map((n) => n + ".json: " + res[n].error).join(" / ") + " (" + (names.length - bad.length) + " / " + names.length
      + " files loaded; none is used)");
  }
  if (names.some((n) => pubMs(res[n].data) !== p0)) {
    return keep(files, "the files are from different publishes (" + names.map((n) => n + ".json " + res[n].data.publishedAt).join(", ") + "); none is used");
  }
  const t = now == null ? Date.now() : now;
  let next;
  try {
    next = resolveLoad({ data, corp: res.corp, macro: res.macro }, t);
  } catch (e) {
    return keep(files, "the new files could not be read (" + errText(e) + "); none is used");
  } finally {
    // resolveLoad set the engine's data shape from the new data.json (and, since #89, the PER/EPS line's basis from the new
    // corp.json: fix.js setEpsBasis): both stay those of the data on screen until the new state is put on screen
    // (adoptLoad), so nothing on screen is ever read the other files' way.
    keepGlobals(cur);
  }
  const d = next.data;
  console.info(head + ": fetched " + files.join(", ") + " once; a later publish, " + d.publishedAt + " (prices of " + d.pxDate
    + "), is ready for every screen: " + nOf(d.stocks) + " stocks, " + nOf(next.corp.companies) + " companies"
    + (res.disc ? ", " + nOf(res.disc.data.insider) + " insider and " + nOf(res.disc.data.nps) + " NPS disclosures" : "")
    + (next.fresh.stale ? " (stale by its own rule too: the stale line stays)" : ""));
  return { ok: true, load: next, disc: res.disc ? res.disc.data : null };
}

// The app-wide readings resolveLoad sets from the files of a load (engine.setDataShape and data.js setOwnCarryWide from
// data.json; fix.js setEpsBasis from corp.json, #89; spheld.js setNofile from data.json, #213 follow-up; sdivwait.js setSdivWait from
// data.json, 2026-12-31), set again for the load on screen (a failed load: as before any load).
function keepGlobals(load) {
  setDataShape(load && load.data);
  setEpsBasis(load && load.corp, { preview: !!(load && load.preview) });
  setOwnCarryWide(load && load.data);     // 2026-11-21: the market-wide US line follows the data on screen (data.js US_CARRY_WIDE)
  setNofile(load && load.data, { quiet: true });   // said in the console when that load was read (resolveLoad)
  setSdivWait(load && load.data, { quiet: true });   // Jack 2026-12-30 (answer 18): the 주식배당 waiting for their new shares (sdivwait.js)
}
// The state refetchNewer returned, as it goes on screen: the app reads the new files their own way from now on (the data
// shape and the PER/EPS line's basis, as resolveLoad sets them for a first load). -> the state to show.
export function adoptLoad(next) {
  keepGlobals(next);
  return next;
}

// A one-line description of a fetched state for the console: "the publish of <time> (<n> stocks, <m> companies)".
export const publishText = (l) => (l && l.status === "ok"
  ? "the publish of " + l.data.publishedAt + " (" + nOf(l.data.stocks) + " stocks, " + nOf(l.corp && l.corp.companies) + " companies)" : "no data");

// One fetch per return to view. A return is visibilitychange to visible after the page was hidden (a page that starts
// hidden counts as hidden), or pageshow from the back-forward cache (persisted; the pagehide before it marks the page
// hidden). The events of one return fetch at most once between them (the first clears the mark), never while an earlier
// fetch is still out, and only when the return is due (dueOnReturn: stale data, or a failed first load). No retries of
// its own; and a return within REFETCH_GAP_MS after a fetch that put nothing on screen does not fetch (logged). Nor does
// one while a later publish already fetched is held back (held(now): its description, or null; app.jsx holds it under a
// draft; a held publish that is stale itself by now is dropped there and the return goes on under the usual rules).
// app.jsx feeds the events in; the preview page never sets this up (it fetches nothing).
//   hidden: the page is hidden now · getLoad(): the load state on screen · getDisc(): the disc.json data on screen or null ·
//   refetch(load, disc): refetchNewer · apply(result, load): what to do with the result (the load it was fetched for) ·
//   now(): the time · held(): see above (optional) · onReturn(now): called once on every return to view, whether or not it
//   fetches (optional; app.jsx: the one more try of a disc.json that was older than the data on screen).
// -> { hide(), show() -> the fetch's promise or null when nothing was fetched, stop() }.
export function returnWatch({ hidden, getLoad, getDisc, refetch, apply, now, held, onReturn }) {
  let away = !!hidden, busy = false, off = false, emptyAt = null;
  return {
    hide() { away = true; },
    show() {
      if (!away) return null;
      away = false;
      if (off) return null;
      const t = now();
      if (onReturn) {
        try { onReturn(t); } catch (e) { console.warn("[v2] back in view: " + errText(e)); }
      }
      if (busy) return null;
      const cur = getLoad();
      if (!dueOnReturn(cur, t)) return null;
      const what = cur.status === "ok" ? "with stale data" : "after a failed load";
      const waiting = held ? held(t) : null;
      if (waiting) {
        console.info("[v2] back in view " + what + ": nothing fetched; " + waiting + " is already waiting to go on screen");
        return null;
      }
      if (emptyAt != null && t - emptyAt < REFETCH_GAP_MS) {
        console.info("[v2] back in view " + what + ": nothing fetched; the last fetch on a return, " + Math.round((t - emptyAt) / 1000)
          + " s ago, put nothing on screen (the site keeps data.json for up to " + REFETCH_GAP_MS / 60000 + " minutes)");
        return null;
      }
      busy = true;
      return Promise.resolve()
        .then(() => refetch(cur, getDisc()))
        .catch((e) => {
          console.warn("[v2] back in view " + what + ": the fetch stopped (" + errText(e) + "); kept what is on screen");
          return { ok: false, why: errText(e) };
        })
        .then((r) => {
          busy = false;
          if (!r || !r.ok) emptyAt = now();
          if (!off) {
            try { apply(r, cur); } catch (e) { console.warn("[v2] back in view: the fetched files were not applied (" + errText(e) + ")"); }
          }
          return r;
        });
    },
    stop() { off = true; },
  };
}

// opts.preview: the fictional example data of app-preview.html. It has a fixed publish date, so the stale check
// (publishedAt more than 4 days old) is switched off there and only there; the page says "예시 데이터" on every screen.
export function resolveLoad({ data, corp, macro }, now, opts = {}) {
  if (!data.ok || !corp.ok) {
    const why = [!data.ok && "data.json: " + data.error, !corp.ok && "corp.json: " + corp.error].filter(Boolean).join(" / ");
    console.warn("[v2] load failed: " + why);
    setDataShape(null);
    return { status: "fail" };
  }
  if (!macro.ok) console.warn("[v2] macro.json not loaded: " + macro.error + " (features that need it stay hidden)");
  const d = data.data, c = corp.data, m = macro.ok ? macro.data : null;
  // #181 (Jack, 2026-11-27): no converted number without its line. If co.fcurTot is null (it was until Jack's 2026-12-03 yes), a file that carries PER ·
  // PBR · 배당수익률 from whole-company totals (data.json fcurTot: the pipeline's switch on) is read as #114 left it ("–" with the
  // currency line): src/repair.js fcurTotStrip. Said once per load with the count.
  // Review round 1 nit (2026-11-28): the same when the line could not be said for a stock: its currency has no Korean name (MYR is
  // convertible but unnamed) or the file has no readable US close date ({md}).
  if (Array.isArray(d.stocks)) {
    const names = C.co.curName || {};
    const named = (s) => typeof s.fcur === "string" && Object.prototype.hasOwnProperty.call(names, s.fcur) && typeof names[s.fcur] === "string"
      && names[s.fcur].trim() !== "";
    const sayable = !!C.co.fcurTot && !!mdText(d.usPxDate);
    const cut = fcurTotStrip(d.stocks, (s) => sayable && named(s));
    if (cut.length) console.warn(`[v2] ${cut.length} US companies carry numbers from whole-company totals (data.json fcurTot) but the line `
      + `for converted numbers can't be said (co.fcurTot ${C.co.fcurTot ? "approved" : "not approved yet"}, US close date `
      + `${mdText(d.usPxDate) ? "read" : "unreadable"}, or no Korean name for the currency), so they show as before (PR 114: "–"): `
      + cut.slice(0, 30).join(", "));
  }
  // 2026-11-27 (Jack, answer 12): a fund's PBR and the 가치 score made from it are never shown (fcur.js fundBookOff). The pipeline
  // blanks them (data.json fundPb); a file published before that still carries them, so they are dropped here, named in the console.
  const fundOff = fundBookOff(d.stocks);
  if (fundOff.length && !opts.preview) {
    console.warn(`[v2] PBR and value score (vz) dropped from ${fundOff.length} fund rows (a fund has no book value; the pipeline blanks `
      + `them since the fundPb record, so this file was published before it): ${fundOff.slice(0, 30).join(", ")}${fundOff.length > 30 ? ` and ${fundOff.length - 30} more` : ""}`);
  }
  // #224 review round 1, B1 (2026-12-08): a Korean stock whose price history 뱁새 repaired for an old share-count event (data.json pxAdj,
  // else its corp.json mark, as the line reads it) shows its repaired numbers only where its line is said: its company page (company.js
  // findCompany) and 두 종목 비교 (compare.jsx). Every other screen reads it as it read it while it was marked pxBad: those fields blank,
  // out of the 추세 · 저변동 lists, the ranks and the risk sums (src/repair.js pxAdjHold). A stock whose line cannot be said (a mark that
  // cannot be read, or no approved words for its kind) keeps nothing aside, and its corp.json numbers go too: they show nowhere.
  if (Array.isArray(d.stocks) && Array.isArray(c.companies)) {
    const coT = new Map(c.companies.map((x) => [x && x.t, x]));
    const markOf = (s) => (pxAdjMarked(s) ? s : pxAdjMarked(coT.get(s.t)) ? coT.get(s.t) : null);
    const words = C.co.pxAdj || {};
    const say = (s, m) => s.cls === "kr" && pxAdjReadable(m)
      && pxAdjLines(m).every(({ kind }) => typeof words[kind] === "string" && words[kind].trim() !== "");
    const h = pxAdjHold(d.stocks, say, markOf);
    const kept = new Set(h.kept);
    const coHeld = pxAdjHold(c.companies.filter((x) => x && !kept.has(x.t))).held;
    const none = [...new Set([...h.held.filter((t) => !kept.has(t)), ...coHeld])];
    if ((h.held.length || none.length) && !opts.preview) {
      console.warn(`[v2] ${h.held.length} stocks rest on a price history the app repaired (data.json pxAdj · corp.json): their repaired numbers `
        + `show only on their company page and in the two-stock compare, with the line (${h.kept.length} of them); every other screen reads `
        + `them blank, as before the repair: ${h.held.slice(0, 30).join(", ")}`
        + (none.length ? `. ${none.length} of them can't have the line said (a mark that can't be read, or no approved words), so their `
          + `repaired numbers show nowhere: ${none.slice(0, 30).join(", ")}` : ""));
    }
  }
  // 2026-12-30 (Jack's answer 4, line 4c): a corp.json published before line 4c (line 4a's, #307) still carries, for a company whose
  // 사업보고서 covers under 12 months (perShort), the 영업이익 · 순이익 · EV/EBITDA · EV/매출 · P/CF · owners' profit and DCF start the next
  // publish blanks: read it as that publish will write it (repair.js perShortHold), named in the console.
  if (Array.isArray(c.companies)) {
    const held = perShortHold(c.companies);
    if (held.length && !opts.preview) {
      console.warn(`[v2] ${held.length} companies whose report covers under 12 months (corp.json perShort) still carry figures built on that `
        + `one period (a file published before line 4c): blanked as the next publish will: ${held.slice(0, 30).join(", ")}`);
    }
  }
  // v19.1b: data.json with divCheck carries the exact dividend fields and the beta error band (engine.setDataShape). The
  // whole app reads this one file one way; a file without it keeps the earlier behaviour. The console line with the
  // counts is company.jsx logSplitGuard (once per load, in the browser).
  const exact = setDataShape(d);
  // 2026-11-08 (Jack): the PER/EPS line shows until corp.json carries epsBasis "owners" (src/repair.js, src/v2/fix.js)
  setEpsBasis(c, { now, preview: !!opts.preview });
  // #213 follow-up: every split no filing confirms (data.json splitsKr.nofile), for the holdings bought before one (src/v2/spheld.js)
  setNofile(d, { preview: !!opts.preview });
  // Jack, 2026-12-30 (answer 18): the 주식배당 the prices show whose new shares are not listed yet (data.json splitsKr.sdiv.dec), for the
  // holdings bought before their 배당락 (src/v2/sdivwait.js)
  setSdivWait(d, { preview: !!opts.preview });
  const features = detectFeatures(d, c, m);
  const missing = missingForBuild(features);
  if (missing.length) console.warn("[v2] fields not live yet, deck builder hidden: " + missing.join(", "));
  // v19.1c (Jack, 2026-11-07): stale once data.json's staleAfter has passed (the time the next publish is due, weekends and
  // market holidays counted by the pipeline); a file without one, or with one that cannot be read, keeps the 4-day rule.
  // The 4-day rule also stays as a backstop (data.js freshness). The day count n of the warning counts from the morning the
  // publish was due (nextPub; fresh.due), else from the last publish as before.
  const fresh = opts.preview ? { md: null, days: 0, stale: false } : freshness(d.pxDate, d.publishedAt, "ko", now, d.staleAfter, d.nextPub);
  if (!opts.preview) logDates(d);
  const byT = new Map(d.stocks.map((s) => [s.t, s]));
  const coByT = new Map(c.companies.map((x) => [x.t, x]));
  // 2026-11-21 (Jack, answer 6): more than half of the US stocks carried → lists and totals name no US carried stock (data.js)
  if (setOwnCarryWide(d) && !opts.preview) {
    const c = usCarryCounts(d);
    console.warn(`[v2] ${c.carried} of ${c.total} US stocks at their last confirmed close (more than half): lists show the market-wide line instead of names`);
  }
  const aged = ownAgedOf(d);           // 2026-11-20 (Jack, a): Korean stocks left out past the age limit (pxSrc.own.aged) · US ones too (usSrc.own.aged)
  if (aged.size && !opts.preview) console.warn(`[v2] ${aged.size} stocks left out: their last confirmed close is past the age limit `
    + `(pxSrc.own.aged · usSrc.own.aged; their pages and rows say so): ${[...aged.keys()].slice(0, 30).join(", ")}${aged.size > 30 ? ` and ${aged.size - 30} more` : ""}`);
  return { status: "ok", data: d, corp: c, macro: m, features, missing, fresh, byT, coByT, aged, preview: !!opts.preview,
    cushion: opts.cushion || CUSHION_ASSETS, r2022: opts.r2022 || R2022, exact, checkedAt: now == null ? Date.now() : now };
}
