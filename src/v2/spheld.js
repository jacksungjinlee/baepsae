// ================= A holding bought before a Korean split no filing confirms (#186 follow-up; Jack, 2026-12-03, answer 9) =================
// Pure functions apart from the one list each load sets (setNofile), no React and no Korean text (the lines are src/copy/v2.js co.spNo,
// missing.spNo and, since 2026-12-15, co.spHeld · spSpin · spTwo: spWhy). Unit tests: tests/test_kr_split_holdings.py,
// tests/test_kr_split_old_holdings.py and tests/test_sp_why_lines.py (run through Node).
//
// #186: a Korean stock whose share count changed by a clean ratio with the matching base-price move, while no DART filing confirms it, is
// marked spNo (the first day on the new count) in data.json and corp.json, and its own numbers across that day are blanked with Jack's
// line. No splits row is published for it, so the records the screens read (held.js) are not moved to the new count: a holding that held
// shares over that day counts them at the old number, so its value and gain are off by the ratio. Jack's answer 9 of 2026-12-03 (to
// question 2 of PR #186): blank that holding's value and gain with his line ("주식 수가 크게 바뀌었는데 공시로 확인하지 못해서 이 숫자는 비워
// 두었어요.") and leave it out of the portfolio's totals with "주식 수가 크게 바뀌었는데 공시로 확인하지 못한 종목 {n}개({names})는 빼고
// 계산했어요." (placed and filled as the missing-stock line).
//
// Which holdings: those whose records held shares over the mark's day (heldOver). From that day on the count is on the old basis whatever
// was recorded later: a sale of the old count after the day leaves shares the records cannot see, so even a position that the records
// close and open again after the day is not right. A holding bought entirely on or after the day, or sold out before it, is right and
// stays. A mark whose date cannot be read counts every holding of the stock (the safe side, said in the console).
//
// #213 follow-up: every unconfirmed event, not only the mark. The pipeline marks a stock spNo only for an event inside its price series
// (fetch_data.py mark_split_nofile: nothing when the event is before the series' first bar), and only with the latest such day, so an older
// event, or a recent one once the series window has moved past it, has no mark. A holding over it is on the old count all the same. Every
// such event is listed in data.json splitsKr.nofile ([code, date, ratio, why(, price day)]), so a holding is checked against each day of
// that list too, and against the mark's day (spDays): records that held shares over ANY of them count, one day at a time (the latest day
// alone would miss a holding sold out between two events, the earliest one bought between them). An entry's day is the one
// mark_split_nofile gives the mark: its price day (the fifth field, a two-day event) when that is the later day, else its date. Everything
// after that (the blanking, the totals, the lines, the pause and the remove button) is #213's, unchanged: the screens only read spHeld,
// spSet and spSaleOver here. The list is the one of the load on screen, set once per load the way fix.js setEpsBasis is (setNofile).
//
// The hold list (the follow-up after #219): every other Korean share event the pipeline knows about but could not confirm (a split or merge waiting for its DART lookup, a
// 무상증자 waiting or held, an event whose share ratio is not clean, a 권리락 waiting for its listing, a stock not read yet, a spin-off a
// person checked, ...) is listed in data.json splitsKr.hold ([code, date, src]: the first day on the new count). Before, a holding bought
// before one counted at the old number of shares with no line (CLAUDE.md, disaster 1). Jack's rule (answer 9, extended in #219 to any
// unconfirmed Korean split) applies to them exactly as to nofile: the list's days join nofile's (readHold, setNofile), and everything after
// that is #213's. Only holdings: the stock's own numbers are blanked by the pipeline from nofile alone (fetch_data.py mark_split_nofile).
// A file without the list (published before it) reads nofile and the marks as before, quietly; a list that is not a list is said in the console.
//
// The share-count follow-up (Jack, jack_1213 section 5): a holding of a stock whose only unconfirmed day the records held shares over is one
// the user can be asked about (spAskDay: a clean-ratio split, merge or 무상증자 DART has not confirmed yet, spAskable) gets 포트폴리오's
// question (sharecount.jsx). The answer is a typed count (held.js counts), read like a split (held.js splitsOf: typed). A day a typed count
// stands for no longer leaves the holding out (spHeldDays), as long as that day can still be asked about: if the pipeline later reads the
// event as one the question does not fit (no filing at all, a person-checked spin-off, ...), the holding is left out again with the line it
// had, and the typed count stays stored (the store's check still reads it).
//
// Only the exports held.js has had since 511fd6f are imported here (tests/test_v2_split_round.py bundles today's pf.js and track.js with
// that held.js).
import { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf, VIEW_SPLITS, SAME_SPLIT_DAYS } from "./held.js";
import { VIEW_SDIVS, sdivAdds } from "./sdiv.js";
import { spNoDate } from "./fix.js";

const warned = new Set();
const warnOnce = (msg) => { if (!warned.has(msg)) { warned.add(msg); console.warn(msg); } };
const SP_DAY = /^\d{4}-\d{2}-\d{2}$/;

// ---------------- data.json splitsKr.nofile (#213 follow-up) ----------------
// -> { by: Map(code -> [day]) (a day that cannot be read is "": every holding of that stock counts, as for an unreadable mark), why: null |
//   "none" (no splitsKr) | "noList" (splitsKr without nofile) | "notList" (nofile is not a list), bad: entries with no code (no stock to
//   tie them to: skipped), unread: [codes with an entry whose day cannot be read] }. Never throws.
export function readNofile(data) {
  const by = new Map(), unread = [];
  const info = data && typeof data === "object" && !Array.isArray(data) ? data.splitsKr : undefined;
  if (!info || typeof info !== "object" || Array.isArray(info)) return { by, why: "none", bad: 0, unread };
  if (!("nofile" in info)) return { by, why: "noList", bad: 0, unread };
  if (!Array.isArray(info.nofile)) return { by, why: "notList", bad: 0, unread };
  let bad = 0;
  for (const x of info.nofile) {
    const t = Array.isArray(x) && typeof x[0] === "string" && x[0].trim() !== "" ? x[0] : null;
    if (t == null) { bad += 1; continue; }
    const d = typeof x[1] === "string" && SP_DAY.test(x[1]) ? x[1] : null;
    const day = d == null ? "" : typeof x[4] === "string" && SP_DAY.test(x[4]) && x[4] > d ? x[4] : d;
    if (day === "" && !unread.includes(t)) unread.push(t);
    const list = by.get(t) || [];
    if (!list.includes(day)) list.push(day);
    by.set(t, list);
  }
  return { by, why: null, bad, unread };
}

// ---------------- data.json splitsKr.hold (the hold list) ----------------
// -> { by: Map(code -> [day]) (a day that cannot be read is "", as in readNofile), src: [{ t, day, kind }] (the third field, the pipeline's
//   source list fetch_data.py KR_HOLD_SRC: what the share-count question reads, spAskable; "" when it is not a short name), why: null | "none"
//   (no splitsKr, or no hold: a file published before the list, read quietly) | "notList" (hold is not a list), bad: entries with no code
//   (skipped), unread: [codes with a day that cannot be read] }. Never throws.
export function readHold(data) {
  const by = new Map(), unread = [], src = [];
  const info = data && typeof data === "object" && !Array.isArray(data) ? data.splitsKr : undefined;
  if (!info || typeof info !== "object" || Array.isArray(info) || !("hold" in info)) return { by, src, why: "none", bad: 0, unread };
  if (!Array.isArray(info.hold)) return { by, src, why: "notList", bad: 0, unread };
  let bad = 0;
  for (const x of info.hold) {
    const t = Array.isArray(x) && typeof x[0] === "string" && x[0].trim() !== "" ? x[0] : null;
    if (t == null) { bad += 1; continue; }
    const day = typeof x[1] === "string" && SP_DAY.test(x[1]) ? x[1] : "";
    if (day === "" && !unread.includes(t)) unread.push(t);
    const list = by.get(t) || [];
    if (!list.includes(day)) list.push(day);
    by.set(t, list);
    src.push({ t, day, kind: typeof x[2] === "string" && x[2].length <= 20 ? x[2] : "" });
  }
  return { by, src, why: null, bad, unread };
}

// ---------------- what DART said about an event (the share-count question, spAskable) ----------------
// The reason codes of the events DART could not confirm: data.json splitsKr.out ([code, date, why]: a split or merge, fetch_data.py
// KR_SPLIT_OUT_WHY), splitsKr.bonus.out ([code, date, why, listing day]: a 무상증자, KR_BONUS_OUT_WHY) and splitsKr.nofile ([code, date, ratio,
// why(, price day)]: a clean-ratio event no filing confirms; its day as readNofile gives it). -> [{ t, day, from: "split" | "bonus", why }]; an
// entry that cannot be read is skipped (the question then has less to go on, so it asks less: spAskable needs a reason for out and bout).
// Never throws.
export function readWhy(data) {
  const out = [];
  const info = data && typeof data === "object" && !Array.isArray(data) ? data.splitsKr : undefined;
  if (!info || typeof info !== "object" || Array.isArray(info)) return out;
  const take = (list, from, dayOf) => {
    for (const x of Array.isArray(list) ? list : []) {
      if (!Array.isArray(x) || typeof x[0] !== "string" || x[0].trim() === "") continue;
      const day = dayOf(x);
      if (day) out.push({ t: x[0], day, from, why: typeof x[from === "nofile" ? 3 : 2] === "string" ? x[from === "nofile" ? 3 : 2] : "" });
    }
  };
  const d1 = (x) => (typeof x[1] === "string" && SP_DAY.test(x[1]) ? x[1] : null);
  take(info.out, "split", d1);
  take(info.bonus && typeof info.bonus === "object" && !Array.isArray(info.bonus) ? info.bonus.out : null, "bonus", d1);
  take(info.nofile, "nofile", (x) => { const d = d1(x); return d == null ? null : typeof x[4] === "string" && SP_DAY.test(x[4]) && x[4] > d ? x[4] : d; });
  return out.map((x) => (x.from === "nofile" ? { ...x, from: "split" } : x));
}

let nofileBy = new Map();
let askSrc = [];                 // readHold src, then readWhy's reasons (kind "why:split" / "why:bonus"): the load on screen's (setNofile)
// The list of the load on screen (load.js resolveLoad and keepGlobals, as fix.js setEpsBasis): data = data.json (null: no load, as before
// any load). Without a readable list the holdings are checked against the stocks' own marks only (#213), said in the console: no list
// means no stock to tie a blank to, and leaving every Korean holding out would put Jack's line on stocks that had no such event. Said for
// each load read (resolveLoad, like its own "fields not live yet" line about the file), so every load of the same file logs the same
// lines (tests/test_load_limit.py); not when keepGlobals sets the on-screen load's list again (quiet: it was said when that load was
// read), nor on the example page (preview). -> what readNofile read.
// The hold list: the days of splitsKr.hold join each stock's list (readHold): a holding over one of them is left out the same way.
export function setNofile(data, { preview = false, quiet = false } = {}) {
  const r = readNofile(data);
  const h = readHold(data);
  const by = new Map([...r.by].map(([t, ds]) => [t, [...ds]]));
  for (const [t, ds] of h.by) {
    const list = by.get(t) || [];
    for (const d of ds) if (!list.includes(d)) list.push(d);
    by.set(t, list);
  }
  nofileBy = by;
  askSrc = [...h.src, ...readWhy(data).map((x) => ({ t: x.t, day: x.day, kind: "why:" + x.from, why: x.why }))];
  if (data && !preview && !quiet) {
    if (r.why) {
      console.warn(`[v2] data.json ${r.why === "none" ? "has no splitsKr" : r.why === "noList" ? "has no splitsKr.nofile" : "has a splitsKr.nofile that is not a list"}: `
        + "holdings are checked only against the stocks' own marks (spNo)" + (h.why ? "" : " and splitsKr.hold")
        + "; one bought before an older split no filing confirms counts at the old number of shares");
    }
    if (r.bad) console.warn(`[v2] data.json splitsKr.nofile: ${r.bad} entr${r.bad === 1 ? "y" : "ies"} with no stock code, skipped (no stock to leave out)`);
    if (r.unread.length) {
      console.warn(`[v2] data.json splitsKr.nofile: a day that cannot be read for ${r.unread.join(", ")}: any holding of ${r.unread.length === 1 ? "it" : "them"} is left out of the totals`);
    }
    if (h.why === "notList") {
      console.warn("[v2] data.json has a splitsKr.hold that is not a list: holdings are checked against splitsKr.nofile and the marks only; one bought before "
        + "another share event the pipeline could not confirm counts at the old number of shares");
    }
    if (h.bad) console.warn(`[v2] data.json splitsKr.hold: ${h.bad} entr${h.bad === 1 ? "y" : "ies"} with no stock code, skipped (no stock to leave out)`);
    if (h.unread.length) {
      console.warn(`[v2] data.json splitsKr.hold: a day that cannot be read for ${h.unread.join(", ")}: any holding of ${h.unread.length === 1 ? "it" : "them"} is left out of the totals`);
    }
  }
  return r;
}

// Every day a holding of t is checked against: its mark's day (fix.js spNoDate; "" when it cannot be read) and each day of the lists (nofile and,
// since the hold list, hold).
// A Korean stock only, as the mark (fix.js spNoFor). s: today's data.json row · co: its corp.json row. -> [day] ([] for none).
export function spDays(t, s, co) {
  if (!s || s.cls !== "kr") return [];
  const out = [];
  const d = spNoDate(s, co);
  if (d != null) out.push(d);
  for (const x of nofileBy.get(t) || []) if (!out.includes(x)) out.push(x);
  return out;
}

// ---------------- can the user be asked for the share count (Jack, jack_1213 section 5)? ----------------
// The question fits a clean-ratio split, merge or 무상증자 that DART has not confirmed yet: the broker app's count then gives the ratio, and
// 원금 stays the same. It does not fit an event where the holder got something besides a new share count (a spin-off's new company, a
// 유상감자's cash) or where today's price is not on the new count yet, and the app sees only the pipeline's list:
//   asked     wait, fail, held (a split or merge with a filing to read or read but not published) · bwait, bfail, bheld (a 무상증자)
//   asked     out and bout only when DART's reason is that the filing's numbers differ from the market's (KR_SPLIT_OUT_WHY diff, shr, px, rc ·
//             KR_BONUS_OUT_WHY diff, px, shr): a filing for that event exists
//   not asked any other kind (manual and odd: person-checked events that include 인적분할 and 유상감자 · dq: the day is the price date, not the
//             event's · reset: the holder's count has not changed yet · late, blate: today's price is on the old count · pend, bpend: not in
//             today's list), and any event with another reason (nodoc: no filing at all, which can be a 인적분할 such as 207940 on 2025-11-24 ·
//             unread, gone, cr, nocorp, pages, err) or none
// A day is asked about when every entry of the stock within SAME_SPLIT_DAYS days of it is asked (the hold list, its reasons and nofile), and
// no other share class of the company (a code with the same first five characters, e.g. 000880 and 00088K) has a manual or odd entry, or a
// nodoc, unread, gone or cr reason, within those days: 한화 000880 on 2026-08-25 (nofile, unread) was the day its preferred share 00088K
// went through a person-checked spin-off. A day no entry names (a mark alone) is not asked about.
const ASK_KIND = new Set(["wait", "fail", "held", "bwait", "bfail", "bheld"]);
const ASK_WHY = { split: new Set(["diff", "shr", "px", "rc"]), bonus: new Set(["diff", "px", "shr"]) };
const NEEDS_WHY = { out: "split", bout: "bonus" };
const CLASS_NO = new Set(["manual", "odd"]);
const CLASS_NO_WHY = new Set(["nodoc", "unread", "gone", "cr"]);
const nearDay = (a, b) => Math.abs(Date.parse(a + "T00:00:00Z") - Date.parse(b + "T00:00:00Z")) / 86400000 <= SAME_SPLIT_DAYS;
export function spAskable(t, day) {
  if (typeof t !== "string" || typeof day !== "string" || !SP_DAY.test(day)) return false;
  const mine = askSrc.filter((x) => x.t === t && x.day !== "" && nearDay(x.day, day));
  if (!mine.length || askSrc.some((x) => x.t === t && x.day === "")) return false;
  const ok = (x) => {
    if (x.kind.startsWith("why:")) return ASK_WHY[x.kind.slice(4)].has(x.why);
    if (ASK_KIND.has(x.kind)) return true;
    const from = NEEDS_WHY[x.kind];
    return !!from && mine.some((y) => y.kind === "why:" + from);
  };
  if (!mine.every(ok)) return false;
  const cls = t.slice(0, 5);
  return !askSrc.some((x) => x.t !== t && x.t.length === t.length && x.t.slice(0, 5) === cls && x.day !== "" && nearDay(x.day, day)
    && (CLASS_NO.has(x.kind) || (x.kind.startsWith("why:") && CLASS_NO_WHY.has(x.why))));
}

// Did the records of t hold shares over `date` (YYYY-MM-DD, the first day on the new count)? The records whose split date (held.js
// splitDateOf: their own date; an undated imported row, the day the portfolio was made) is before that day, each at today's share basis
// of the splits the records are read with (held.js splitFactor), summed exactly: at least half a unit (1/20,000 share) left -> true.
export function heldOver(recs, t, date) {
  if (!recs || typeof recs !== "object" || typeof t !== "string" || typeof date !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(date)) return false;
  const sp = splitsOf(recs);
  let x = 0;
  const add = (list, sign, units) => {
    for (const r of Array.isArray(list) ? list : []) {
      if (!r || r.t !== t || !(splitDateOf(r, recs) < date)) continue;
      const u = units(r);
      if (u != null) x += sign * u * splitFactor(sp, t, splitDateOf(r, recs));
    }
  };
  add(recs.imported, 1, importedUnits);
  add(recs.purchases, 1, (p) => (Number.isInteger(p.qty) && p.qty > 0 && Number.isSafeInteger(p.qty * UNIT) ? p.qty * UNIT : null));
  add(recs.sales, -1, (s) => (okUnits(s.qty) ? toUnits(s.qty) : null));
  // 12c (sdiv.js): the whole new shares of a 주식배당 before that day are shares held over it too (100 bought, 5 from a 주식배당, 100 sold:
  // 5 held)
  for (const a of sdivAdds(recs, t, { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf })) if (a.n > 0 && a.date < date) x += a.u;
  return Number.isFinite(x) && x >= 0.5;
}

// The days of spDays the records of t held shares over (heldOver, one day at a time): [""] when a day cannot be read (every holding of
// the stock, said in the console), [] when none. recs: the records (a portfolio, or one history entry with the portfolio's createdAt and
// splits: lots.js recordSets) · s: today's data.json row · co: its corp.json row.
// The share-count question: a day a typed count stands for (held.js splitsOf: a typed entry within SAME_SPLIT_DAYS days) no longer counts
// while it can be asked about (spAskable); spHeldRaw gives the days before that. #244 round 3: not a typed entry marked unsure (held.js
// decide: a data.json 주식배당 published after the count was typed, with no listing day, so whether the count holds its shares is not
// known): the day still counts, so the holding stays left out with today's lines and the question is asked again (spAskDay).
export function spHeldRaw(recs, t, s, co) {
  const ds = spDays(t, s, co);
  if (ds.includes("")) {
    if (spNoDate(s, co) === "") {
      warnOnce(`[v2] ${t}: marked as split without a filing (spNo) with a date that cannot be read (${JSON.stringify((s && s.spNo) || (co && co.spNo))}): every holding of it is left out of the totals`);
    } else {
      warnOnce(`[v2] ${t}: a split without a filing (data.json splitsKr.nofile or splitsKr.hold) with a day that cannot be read: every holding of it is left out of the totals`);
    }
    return [""];
  }
  return ds.filter((d) => heldOver(recs, t, d));
}
export function spHeldDays(recs, t, s, co) {
  const raw = spHeldRaw(recs, t, s, co);
  if (!raw.length || raw[0] === "") return raw;
  const typed = (splitsOf(recs).get(t) || []).filter((x) => x && x.typed && !x.unsure);
  return typed.length ? raw.filter((d) => !(typed.some((x) => nearDay(x.date, d)) && spAskable(t, d))) : raw;
}
// The day the user can be asked about for this record set of t: the only day it holds shares over that no typed count stands for, when that
// day can be asked about (spAskable) and is not after today's price date (pxDate: data.json's; the price must be on the new count). null:
// none (no such day, two or more, one that cannot be read, or one the question does not fit: the holding stays left out with its line).
export function spAskDay(recs, t, s, co, pxDate) {
  if (!s || s.cls !== "kr") return null;
  const left = spHeldDays(recs, t, s, co);
  if (left.length !== 1 || left[0] === "" || !spAskable(t, left[0])) return null;
  return typeof pxDate === "string" && SP_DAY.test(pxDate) && left[0] <= pxDate ? left[0] : null;
}

// ---------------- which line says why a holding is left out (Jack, 2026-12-15: answers 5 and 7 of the 12-14 update) ----------------
// The row line under the "–" of a holding left out (fixnote.jsx SpHeldNote) was always #213's co.spNo. Jack's three lines of 12-15 go in its
// place only where every word is true; everywhere else co.spNo stays (his words name these cases only). The card line (missing.spNo) and
// 팔았어요's sale card are unchanged. One line per holding, the first that fits:
//   "two"   the records held shares over two or more days (a day whose only entries are `reset`, a 권리락 waiting for its listing, is not
//           counted: the holder's count may not have changed; days within SAME_SPLIT_DAYS of each other count once, as one event the lists
//           date differently) -> co.spTwo / co.spTwoShort (his answer 7b; #244 asks nothing then). One event dated on two days: co.spNo
//   "spin"  one day, and another share class of the company has a manual or odd entry, or a nodoc, unread, gone or cr reason, within
//           SAME_SPLIT_DAYS days, while the stock's own entries are not manual or odd (spAskable's 한화 rule: 000880 on 2026-08-25, the day its
//           preferred share 00088K went through a person-checked spin-off) -> co.spSpin / co.spSpinShort (his answer 7a)
//           Not the stock's own manual or odd entry (session lead, 2026-12-15: #213's co.spNo stays there): the app sees only the source
//           "odd" / "manual", and some of those are not spin-offs or 감자 (the hold seed's 무상증자 and 주식배당 lines, KR_HOLD_MANUAL's plain
//           5:1 병합), so the line could give a wrong reason. A follow-up can publish each line's kind (docs/HANDOFF.md § 0, Next).
//   "held"  one day whose entries are all `held` / `bheld` (DART read and matched the filing; held for a person, e.g. the treasury share
//           above 5%) -> co.spNoRatio (Jack, 2026-12-16, answer C: nothing re-checks these by itself and no list a person works through
//           every week holds them yet, so not 「아직 확인하는 중」; his 12-15 co.spHeld went here until then)
//   "check" one day whose entries are all ones the daily run asks DART about again by itself (CHECKING: wait, late, fail, pend · bwait,
//           blate, bfail, bpend: the confirmation queue of splits, merges and 무상증자), and no other day held over (not even a reset-only
//           one) -> co.spHeld (Jack, 2026-12-16, answer C: 「아직
//           확인하는 중」 only for events that really get re-checked). Not dq (its day is the price date Daum's prices broke on, not the
//           event's, so {date} could name the wrong day). 점검 leaves such a holding out alone with pf.js pfRows' check (his answer A).
//   null    anything else: co.spNo
// until (two, spin): the long form "확인될 때까지" only when the daily run re-checks every entry behind the line by itself (Jack: "Keep
// 「확인될 때까지」 only if 뱁새 really re-checks these by itself"): wait, late, fail, pend (asked on DART as the budget allows, after the price
// date, again after an error, once listed again) · the same for 무상증자 · dq (Daum's prices read again). Not reset (it can end without a
// confirmation), held / bheld (DART's answer is kept), out / bout and the reasons (asked again only while young; the app cannot tell),
// manual, odd, or a day no entry names (a mark alone). For "spin" the entries behind it are the stock's own and the other class's that
// give the reason (manual, odd or a reason: none of them re-checked), so "spin" takes the short form.
// -> null | { k: "two" | "spin" | "held" | "check", day (spin, held, check: the day {date} names), until (two, spin) }. Never throws.
const RECHECKED = new Set(["wait", "late", "fail", "pend", "bwait", "blate", "bfail", "bpend", "dq"]);
const CHECKING = new Set(["wait", "late", "fail", "pend", "bwait", "blate", "bfail", "bpend"]);
const HELD_KIND = new Set(["held", "bheld"]);
const entriesNear = (t, day) => askSrc.filter((x) => x.t === t && x.day !== "" && nearDay(x.day, day));
// The other share classes' entries within SAME_SPLIT_DAYS of day that stop the question (spAskable's 한화 rule).
const siblingNo = (t, day) => {
  const cls = t.slice(0, 5);
  return askSrc.filter((x) => x.t !== t && x.t.length === t.length && x.t.slice(0, 5) === cls && x.day !== "" && nearDay(x.day, day)
    && (CLASS_NO.has(x.kind) || (x.kind.startsWith("why:") && CLASS_NO_WHY.has(x.why))));
};
export function spWhy(recs, t, s, co) {
  if (!s || s.cls !== "kr" || typeof t !== "string") return null;
  const days = spHeldDays(recs, t, s, co);
  if (!days.length || days.includes("")) return null;
  const of = new Map(days.map((d) => [d, entriesNear(t, d)]));
  const rechecked = (d) => of.get(d).length > 0 && of.get(d).every((x) => RECHECKED.has(x.kind));
  const counted = days.filter((d) => !(of.get(d).length > 0 && of.get(d).every((x) => x.kind === "reset"))).sort();
  // days within SAME_SPLIT_DAYS of each other are one event the lists date differently (a split and a 무상증자 candidate of one change)
  const events = counted.filter((d, i) => i === 0 || !nearDay(counted[i - 1], d)).length;
  if (events >= 2) return { k: "two", until: days.every(rechecked) };
  if (counted.length !== 1) return null;           // no counted day, or one event dated on two days (which day to name is not known)
  const day = counted[0], own = of.get(day);
  const sib = own.some((x) => CLASS_NO.has(x.kind)) ? [] : siblingNo(t, day);
  if (sib.length) return { k: "spin", day, until: days.every(rechecked) && sib.every((x) => RECHECKED.has(x.kind)) };
  if (own.length > 0 && own.every((x) => HELD_KIND.has(x.kind))) return { k: "held", day };
  // every day the records hold shares over (a reset-only one too: it can end without a confirmation) has only such entries
  if (days.every((d) => of.get(d).length > 0 && of.get(d).every((x) => CHECKING.has(x.kind)))) return { k: "check", day };
  return null;
}
// ---------------- which 점검 line, when 점검 leaves a holding out alone (Jack: 2026-12-16 answer A, 2026-12-17 answer 5) ----------------
// 점검 (pf.js pfRows check) leaves out alone a holding whose records held shares over one day only (as spWhy counts days: a reset-only day,
// where the count did not change, is not one) and names that day with one of his two lines (fixnote.jsx SpOutNote), each only where every
// word of it is true:
//   "check" spWhy "check" (every entry is one the daily run asks DART about again by itself, no other day held over) -> pfr.spOut
//           (「…아직 확인하는 중이라 이 종목은 점검에서 뺐어요.」)
//   "ratio" any other such day the share count changed on and 뱁새 has not confirmed the ratio of: held · bheld, out · bout, a nofile
//           (no filing), another share class's person-checked event (spWhy "spin"), or a mix of these with entries the daily run
//           re-checks -> pfr.spOutNoRatio (「…바뀐 비율을 확인하지 못해 이 종목은 점검에서 뺐어요.」)
// Neither (null: 점검 keeps the holding in its other checks as before, with no line; its row keeps its own line):
//   two or more days (spWhy "two": one {date} cannot name them), one event dated on two days within SAME_SPLIT_DAYS (which day is not known),
//   a day with a dq entry (its day is the price date Daum's prices broke on, not the event's), only reset days held over (the count did not
//   change), a day no entry names (a mark alone: its kind is not known), an odd or manual entry (#244 round C S1: a person classified that
//   day and its ratio can be known, e.g. 017650 2020-07-08 is a 5:1 병합 with its DART receipt, so 「바뀐 비율을 확인하지 못해」 is not
//   true there; such a holding stays in 점검 as on main), an entry of a kind RATIO_KIND does not list, or a day that cannot be read.
// -> null | { k: "check" | "ratio", day }. Never throws.
// The hold list's kinds (fetch_data.py KR_HOLD_SRC) of an event whose share count changed and whose ratio 뱁새 has not confirmed: every kind
// but dq, reset, odd and manual (above); a kind this list does not know is neither, until it is added here.
const RATIO_KIND = new Set([...CHECKING, ...HELD_KIND, "out", "bout"]);
export function spOutWhy(recs, t, s, co) {
  const w = spWhy(recs, t, s, co);
  if (w && w.k === "check") return { k: "check", day: w.day };
  if (!s || s.cls !== "kr" || typeof t !== "string") return null;
  const days = spHeldDays(recs, t, s, co);
  if (!days.length || days.includes("")) return null;
  const of = new Map(days.map((d) => [d, entriesNear(t, d)]));
  const counted = days.filter((d) => !(of.get(d).length > 0 && of.get(d).every((x) => x.kind === "reset")));
  if (counted.length !== 1) return null;
  const day = counted[0], own = of.get(day);
  if (!own.length || !own.every((x) => RATIO_KIND.has(x.kind) || x.kind.startsWith("why:"))) return null;
  return { k: "ratio", day };
}
// The same for a holding on screen: deck as the screens read it, ctx rules.js todayCtx (byT · coByT). null when t is not in today's data.
export function spWhyOf(recs, t, ctx) {
  const s = ctx && ctx.byT ? ctx.byT.get(t) : null;
  return s ? spWhy(recs, t, s, ctx.coByT ? ctx.coByT.get(t) || null : null) : null;
}

// Is this holding of t one whose value and gain are blanked (and left out of the totals)? The records held shares over a day of spDays.
export const spHeld = (recs, t, s, co) => spHeldDays(recs, t, s, co).length > 0;

// Is a sale of t dated `date` set against the old number of shares (팔았어요's result card: records.jsx)? It is on or after a day the
// records (before the sale) held shares over, or a day cannot be read.
export const spSaleOver = (recs, t, s, co, date) => spHeldDays(recs, t, s, co).some((d) => d === "" || !(typeof date === "string" && date < d));

// The records of one lots.js recordSets entry as held.js reads them (a history entry with the portfolio's createdAt and splits).
export const setRecs = (set) => (set && set.history && set.ctx
  ? { ...set.recs, splits: set.ctx.splits, createdAt: set.ctx.createdAt, ...(set.ctx.view ? { [VIEW_SPLITS]: set.ctx.view } : {}),
    ...(set.ctx.sdivs ? { sdivs: set.ctx.sdivs } : {}), ...(set.ctx.sview ? { [VIEW_SDIVS]: set.ctx.sview } : {}) } : set ? set.recs : null);

// Did this record set (one lots.js recordSets entry: the portfolio's own records of a stock, or one history entry) hold shares over a split
// no filing confirms? ctx: the screen's todayCtx (byT: today's data.json rows · coByT: corp.json rows). A stock not in today's data is
// never one (it is the missing stock's case).
export function spSet(set, ctx) {
  const s = set && ctx && ctx.byT ? ctx.byT.get(set.t) : null;
  return !!s && spHeld(setRecs(set), set.t, s, ctx.coByT ? ctx.coByT.get(set.t) || null : null);
}
// The stocks left out whole for that, all or nothing per stock (#213 review): every stock one of whose record sets did (isSp: spSet with
// the screen's ctx). 내 수익 (lots.js returnsOf q.spl) and 포트폴리오's 내 포트폴리오 · 코스피 (track.js spOut · withoutAbsent) read this one
// rule, so the two screens agree on whether a stock is in, also once 포트폴리오에서 빼기 or 종목 바꾸기's 빼기 (store.js withoutHolding) has
// moved its sales into the portfolio's history. sets: lots.js recordSets(deck).
export const spStocks = (sets, isSp) => new Set((sets || []).filter((set) => isSp(set)).map((set) => set.t));
