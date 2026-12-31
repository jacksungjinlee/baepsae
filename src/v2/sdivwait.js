// ================= A 주식배당 the price already shows, waiting for its new shares (Jack, 2026-12-30, answer 18) =================
// Pure functions apart from the one list each load sets (setSdivWait), no React and no Korean text (the line is src/copy/v2.js
// rec.sdivWait, filled by splitline.js sdivWaitLine). Unit tests: tests/test_v2_sdiv_wait.py (run through Node).
//
// The wait (wrong number 9 of 2026-12-30): from a 주식배당's 배당락 day D the price is on the new count, but the pipeline publishes the event
// (a data.json splits row with its sdiv receipt, which sdiv.js counts in whole new shares) only once the new shares are listed, after the
// shareholders' meeting: until then the decided event waits in data.json splitsKr.sdiv.dec (fetch_data.py _kr_sdiv_fields). Meanwhile a
// holding bought before D counts its old shares at the lowered price, as the brokerage account does, so its value, weight and return read
// up to x / (1 + x) low (and on D itself 오늘 and 평가금액 disagree), with nothing saying why.
// Jack, 2026-12-30 (answer 18, verbatim): "Option b, line below, on holdings bought before the 배당락, until the new shares are counted."
//
// A holding gets the line for an event (sdivWaitFor) only where each part of it is true:
//   - the event: an entry of splitsKr.sdiv.dec ([code, D, receipt, 배당기준일, x, …]: fetch_data.py kr_prev_sdiv's shape) with a code, a
//     readable D and 0 < x <= SDIV_X_MAX, in a file whose two switches (sdiv.on: rows are published; sdiv.exact: a ratio that is not a clean
//     fraction is published too) are both on, so the row does publish once the shares are listed ("상장되면 주식 수에 넣을게요"); with either
//     off, no line (said in the console);
//   - the stock: Korean, in today's data, priced on D or later (its own last confirmed close pxd when it carries one, else data.json pxDate):
//     "{date}부터 주가에는 … 미리 반영됐어요" is about the price shown;
//   - not counted yet: this very event is not in the portfolio's records (stored, or data.json's on the screens' copy) — neither as the same
//     주식배당 (sdiv.js sameSdiv: the same x, within SAME_DAYS days; once its row is published, rec.sdiv takes over) nor as a split of ratio
//     1 + x that held.js would read as the same event (sdiv.js isSdivSplit: a stored split within SAME_DAYS days, a data.json row on the
//     same day; its × r already holds the new shares). Another split, 무상증자 or 주식배당 of the stock near D does not count it (review of
//     #314, S3): the line stays, and its n counts on the basis they give;
//   - it will be counted: no other data.json row of the stock is dated on D (with another ratio or kind) or after it. The daily run holds the
//     row back then (fetch_data.py _kr_sdiv_fields 'dup', 'near': a row of the stock between D and the listing), so the new shares would
//     never be added and "상장되면 주식 수에 넣을게요" would not be true: no line (review of #314, N2);
//   - not left out: a holding over a split no filing confirms (spheld.js spHeld) has no value at all, and co.spNo says why;
//   - the portfolio's own records held shares before D and get at least one whole new share: n = floor(S × x) >= 1 by sdiv.js sdivAdds on a
//     copy of the records with the event added (the very count the published row will give). A holding whose part comes to less than one
//     share (10 shares × 0.05) gets no new share (the part is paid in cash and the count will not change), so "새 주식은 … 주식 수에 넣을게요"
//     would not be true there: no line (a fact for Jack, 2026-12-31). A purchase on or after D gets none either (it did not hold the shares).
//
// 무상증자, Jack's second line (wrong number 11 of 2026-12-31; rec.bonusWait, splitline.js bonusWaitLine): "If 무상증자 has the same wait in
// 2.0, use the second version there." A small 무상증자 (up to about 0.12 new shares per share, with a DART decision: fetch_data.py
// kr_bonus_scan) waits the same way: from its 권리락 day A the price is on the new count, but its splits row (with its bonus receipt, which
// sdiv.js counts in whole new shares, bonusSplits) is published only once the new shares are listed; until then the decision waits in
// data.json splitsKr.bonus.small.dec ([code, receipt, 신주배정기준일, 상장예정일]). Since 2026-12-31 the daily run writes, beside it,
// splitsKr.bonus.small.ex ([code, receipt, x, A]: x = the filing's new shares per share held, for a 우선주 the filing's 기타주식 ratio, A = the
// 권리락 day by kr_bonus_small_day on the holiday table; [code, receipt, null, A, why] when the daily run wrote no ratio). A decision gets the line
// only through its ex entry: with no ex, or x or A null, there is no line (never guessed; said in the console). The daily run writes no ratio
// when the filing's own numbers already tell that the row will not publish by itself once listed (treasury share out of range: 'tau', or the
// numbers disagree: 'diff'; review of #316, B1), and it keeps the entry of a listed event only while the event waits for its DART check
// unjudged (an event held for a person or refused keeps its pend row but loses its entry): data.json alone cannot tell (bonus.held and out
// keep 30 rows). The rules are the 주식배당's above, read for a 무상증자:
//   - the event: a dec entry with an ex entry of the same code and receipt, 0 < x <= SDIV_X_MAX and a readable A, in a file whose bonus.on
//     (the daily run publishes 무상증자 rows) is on; the row's ratio is r = 1 + x to 7 decimals, as the daily run writes it (parse_kr_bonus);
//   - the stock: Korean, priced on A or later;
//   - not counted yet: no stored split of the stock with ratio r within SAME_DAYS days of A, no data.json row of ratio r marked 무상증자 within
//     SAME_DAYS days (its bonus receipt) or unmarked on A itself (held.js reads it × r);
//   - it will be counted: no other data.json row of the stock on A or after it, no published 주식배당 of it on A or after, and A not inside a
//     published 주식배당's window (its 배당락 < A <= its listing: fetch_data.py kr_sdiv_in_window holds the row back, 'sdiv');
//   - not left out (spHeld: a 무상증자 whose base price fell more than 10% is on the hold list until its listing, co.spNo says why);
//   - n = floor(S × (r − 1)) >= 1 whole new shares by sdiv.js sdivAdds on a trial copy with the row added, marked 무상증자 (the very count the
//     published row will give, #256's whole shares, the exception included: a stock whose 무상증자 stay × r for these records gets no line).
// A 주식배당 and a 무상증자 waiting on one stock with the 배당락 D on or before the 권리락 A (review of #316, S1 and round 2 S2): one of the two
// rows may be held back by the daily run, and the data cannot tell which: if the 무상증자 lists first, the 주식배당 row is held 'near' (a row of
// the stock after D, up to the 주식배당's listing); if the 주식배당 lists first, the 무상증자 row is held 'sdiv' ('dup' when D = A). Then one of
// the two lines would not be true, so neither shows for that stock (said in the console; a fact for Jack). This can also hide a line that
// would have been true: neither row is held when the 권리락 comes after the 주식배당's listing (unknown while it waits), or when the 무상증자
// row will not publish by itself (its entry has no ratio, or bonus.on is off). With A < D both rows publish and both lines stay. Every
// waiting 무상증자 counts here, with or without its ratio, its ex entry or its A (round 2, S1): a decision in dec by its 신주배정기준일 dr
// (D < dr; A is a trading day before dr, so D <= A gives D < dr, and only D on a trading day between A and a dr that is a holiday is
// hidden too, the safe side) and also by A when its entry has one (D <= A); a listed event in pend by its A (D <= A).
import { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf } from "./held.js";
import { VIEW_SDIVS, VIEW_SPLITS, SAME_DAYS, SDIV_X_MAX, sdivAdds, sdivList, sameSdiv, isSdivSplit, bonusSplits, bonusX } from "./sdiv.js";
import { spHeld } from "./spheld.js";

const H = { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf };
const DAY = /^\d{4}-\d{2}-\d{2}$/;
const dayNo = (d) => Date.parse(d + "T00:00:00Z") / 86400000;
const okDay = (d) => typeof d === "string" && DAY.test(d) && Number.isFinite(dayNo(d));
const isNum = (x) => typeof x === "number" && Number.isFinite(x);

// data.json splitsKr.sdiv -> { list: [{ t, date, x }] (one per stock and day, oldest first), why: null | "none" (no splitsKr.sdiv, or no
// dec: a file published before it, read quietly) | "off" (a switch is off: no list) | "notList" (dec is not a list), off: [the switches
// that are off], waiting: the entries the switches hold back, bad: entries that cannot be read (skipped) }. Never throws.
export function readSdivWait(data) {
  const out = { list: [], why: null, off: [], waiting: 0, bad: 0 };
  const kr = data && typeof data === "object" && !Array.isArray(data) ? data.splitsKr : undefined;
  const sd = kr && typeof kr === "object" && !Array.isArray(kr) ? kr.sdiv : undefined;
  if (!sd || typeof sd !== "object" || Array.isArray(sd) || !("dec" in sd)) return { ...out, why: "none" };
  if (!Array.isArray(sd.dec)) return { ...out, why: "notList" };
  const seen = new Set();
  const list = [];
  for (const e of sd.dec) {
    const t = Array.isArray(e) && typeof e[0] === "string" && e[0].trim() !== "" ? e[0] : null;
    if (t == null || !okDay(e[1]) || !isNum(e[4]) || !(e[4] > 0) || e[4] > SDIV_X_MAX) { out.bad += 1; continue; }
    const k = t + "|" + e[1];
    if (seen.has(k)) continue;
    seen.add(k);
    list.push({ t, date: e[1], x: e[4] });
  }
  const off = ["on", "exact"].filter((k) => sd[k] !== true);
  if (off.length) return { ...out, why: "off", off, waiting: list.length };
  list.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : a.t < b.t ? -1 : a.t > b.t ? 1 : 0));
  return { ...out, list };
}

// The ratio of the 무상증자 row the daily run will publish for a decision of x new shares per share (fetch_data.py parse_kr_bonus: round(1 + x, 7)).
const bonusR = (x) => Number((1 + x).toFixed(7));
const RCPT = /^\d{14}$/;
// One splitsKr.bonus.small.ex entry as the daily run writes it (fetch_data.py kr_bonus_small_ex_ok): [code, receipt, x | null, day | null], or
// [code, receipt, null, day | null, why] (why: fetch_data.py KR_BONUS_SMALL_X_WHY; "tau" and "diff": the row will not publish by itself), or
// [code, receipt, x, day | null, src] (src: fetch_data.py KR_BONUS_SMALL_X_SRC; "doc": x was read from the filing itself because DART's table
// lacked the decision, kr_bonus_small_doc_fill — read like a four-cell entry).
const EX_WHY = ["nodoc", "tau", "diff", "unread", "docno", "docdate"];
const EX_SRC = ["doc"];
const okBonusEx = (e) => Array.isArray(e) && (e.length === 4 || (e.length === 5 && (e[2] === null ? EX_WHY : EX_SRC).includes(e[4]))) && typeof e[0] === "string"
  && e[0].trim() !== "" && typeof e[1] === "string" && RCPT.test(e[1])
  && (e[2] === null || (isNum(e[2]) && e[2] > 0 && e[2] <= SDIV_X_MAX)) && (e[3] === null || okDay(e[3]));

// data.json splitsKr.bonus -> { list: [{ t, date (the 권리락 day), x, r }] (one per stock and day, oldest first), why: null | "none" (no
// splitsKr.bonus.small or no dec: read quietly) | "off" (bonus.on is not on: no list) | "notList" (dec is not a list), waiting: the entries the
// switch holds back, bad: entries that cannot be read (skipped), noX: [codes of decisions with no ratio], self: [codes whose filing tells the
// row will not publish by itself ("tau", "diff")], noDay: [codes with no 권리락 day] (no line for any of them), days: [{ t, date, before }]
// every waiting event, ratio or not, whatever the switch, for setSdivWait's 주식배당 check (review of #316 S1): a decision by its 신주배정기준일
// (before: true, a 배당락 strictly before it counts) and by its entry's 권리락 day when there is one, a listed event by its 권리락 day (before:
// false, a 배당락 on or before it counts) }. The events: the decisions in dec, and the listed ones that wait in splitsKr.bonus.pend for their DART check (a
// candidate row of ten cells whose tenth is the decision's receipt, fetch_data.py kr_bonus_row_of: the line stays until the row is
// published), each with its ex entry; a pending one only when its row's 권리락 day is the entry's. Never throws.
export function readBonusWait(data) {
  const out = { list: [], why: null, waiting: 0, bad: 0, noX: [], self: [], noDay: [], days: [] };
  const kr = data && typeof data === "object" && !Array.isArray(data) ? data.splitsKr : undefined;
  const b = kr && typeof kr === "object" && !Array.isArray(kr) ? kr.bonus : undefined;
  const sm = b && typeof b === "object" && !Array.isArray(b) ? b.small : undefined;
  if (!sm || typeof sm !== "object" || Array.isArray(sm) || !("dec" in sm)) return { ...out, why: "none" };
  if (!Array.isArray(sm.dec)) return { ...out, why: "notList" };
  const exBy = new Map();
  if ("ex" in sm && !Array.isArray(sm.ex)) out.bad += 1;
  for (const e of Array.isArray(sm.ex) ? sm.ex : []) {
    if (okBonusEx(e)) exBy.set(e[0] + "|" + e[1], e);
    else out.bad += 1;
  }
  const seen = new Set();
  const list = [];
  const pend = (Array.isArray(b.pend) ? b.pend : []).filter((x) => Array.isArray(x) && x.length === 10 && typeof x[0] === "string" && okDay(x[1])
    && typeof x[9] === "string" && RCPT.test(x[9]) && !sm.dec.some((d) => Array.isArray(d) && d[0] === x[0] && d[1] === x[9]))
    .map((x) => [x[0], x[9], x[1]]);
  const addDay = (t, date, before) => {
    if (!out.days.some((y) => y.t === t && y.date === date && y.before === before)) out.days.push({ t, date, before });
  };
  for (const d of [...sm.dec, ...pend]) {
    if (!Array.isArray(d) || typeof d[0] !== "string" || d[0].trim() === "" || typeof d[1] !== "string") { out.bad += 1; continue; }
    const e = exBy.get(d[0] + "|" + d[1]);
    const listed = d.length === 3;                       // a pending candidate [code, receipt, its 권리락 day]
    if (listed && !(e && e[3] === d[2])) continue;       // no entry for it (found before 2026-12-31, judged, or another event): quietly none
    if (!listed && okDay(d[2])) addDay(d[0], d[2], true);           // a decision: its 신주배정기준일, with or without an entry (round 2, S1)
    if (e && okDay(e[3])) addDay(d[0], e[3], false);
    if (e && !isNum(e[2]) && e.length === 5 && (e[4] === "tau" || e[4] === "diff")) { out.self.push(d[0]); continue; }
    if (!e || !isNum(e[2])) { out.noX.push(d[0]); continue; }
    if (!okDay(e[3])) { out.noDay.push(d[0]); continue; }
    const k = d[0] + "|" + e[3];
    if (seen.has(k)) continue;
    seen.add(k);
    list.push({ t: d[0], date: e[3], x: e[2], r: bonusR(e[2]) });
  }
  if (b.on !== true) return { ...out, why: "off", waiting: list.length };
  list.sort((a, c) => (a.date < c.date ? -1 : a.date > c.date ? 1 : a.t < c.t ? -1 : a.t > c.t ? 1 : 0));
  return { ...out, list };
}

// data.json's published 주식배당 windows { t -> [[배당락, listing]] }: splitsKr.rows receipts of kind "sdiv" whose check cell holds dx < dl
// (fetch_data.py kr_sdiv_windows). A 무상증자 row dated inside one (배당락 < date <= listing) is held back by the daily run (kr_sdiv_in_window).
function sdivWindows(data) {
  const rows = data && data.splitsKr && typeof data.splitsKr === "object" && Array.isArray(data.splitsKr.rows) ? data.splitsKr.rows : [];
  const out = new Map();
  for (const x of rows) {
    const c = Array.isArray(x) && x.length === 7 && x[3] === "sdiv" && x[6] && typeof x[6] === "object" && !Array.isArray(x[6]) ? x[6] : null;
    if (!c || typeof x[0] !== "string" || !okDay(c.dx) || !okDay(c.dl) || !(c.dx < c.dl)) continue;
    out.set(x[0], [...(out.get(x[0]) || []), [c.dx, c.dl]]);
  }
  return out;
}

let waitBy = new Map();
let winBy = new Map();
let pxDay = null;
// The list of the load on screen (load.js resolveLoad and keepGlobals, as spheld.js setNofile), with data.json pxDate (the Korean price date
// a stock without its own pxd is priced on). data = data.json (null: no load, as before any load). Said in the console for each load read
// (resolveLoad: the same lines for every load of the same file), not when keepGlobals sets the on-screen load's list again (quiet), nor on the
// example page (preview). -> what readSdivWait read.
export function setSdivWait(data, { preview = false, quiet = false } = {}) {
  const r = readSdivWait(data);
  const b = readBonusWait(data);
  const by = new Map();
  for (const e of r.list) by.set(e.t, [...(by.get(e.t) || []), { kind: "sdiv", date: e.date, x: e.x }]);
  for (const e of b.list) by.set(e.t, [...(by.get(e.t) || []), { kind: "bonus", date: e.date, x: e.x, r: e.r }]);
  for (const l of by.values()) l.sort((a, c) => (a.date < c.date ? -1 : a.date > c.date ? 1 : (a.kind === "bonus" ? 1 : 0) - (c.kind === "bonus" ? 1 : 0)));
  // a 주식배당 and a 무상증자 waiting on one stock with D <= A, or D before a decision's 신주배정기준일 (review of #316, S1): one of the two rows
  // may be held back and the data cannot tell which, so neither line shows
  const clash = new Set(r.list.filter((e) => b.days.some((y) => y.t === e.t && (y.before ? e.date < y.date : e.date <= y.date))).map((e) => e.t));
  for (const t of clash) by.delete(t);
  waitBy = by;
  winBy = b.list.length ? sdivWindows(data) : new Map();
  pxDay = data && typeof data === "object" && okDay(data.pxDate) ? data.pxDate : null;
  if (data && !preview && !quiet) {
    if (r.why === "notList") console.warn("[v2] data.json has a splitsKr.sdiv.dec that is not a list: no holding gets the line for a stock dividend waiting for its new shares");
    if (r.why === "off" && r.waiting) {
      console.warn(`[v2] data.json splitsKr.sdiv: ${r.waiting} decided stock dividend${r.waiting === 1 ? "" : "s"} waiting for the new shares, but the switch`
        + `${r.off.length === 1 ? "" : "es"} ${r.off.join(" and ")} ${r.off.length === 1 ? "is" : "are"} off, so the row may not publish once listed: no waiting line`);
    }
    if (r.bad) console.warn(`[v2] data.json splitsKr.sdiv.dec: ${r.bad} entr${r.bad === 1 ? "y" : "ies"} that cannot be read (no code, day or ratio), skipped: no waiting line for them`);
    if (r.list.length) {
      console.info(`[v2] data.json splitsKr.sdiv: ${r.list.length} stock dividend${r.list.length === 1 ? "" : "s"} the prices show, waiting for the new shares `
        + `(a holding bought before gets the waiting line): ${r.list.slice(0, 30).map((e) => `${e.t} ${e.date} x${e.x}`).join(", ")}`);
    }
    // 무상증자 (wrong number 11): the same, from splitsKr.bonus.small (dec and its ex)
    if (b.why === "notList") console.warn("[v2] data.json has a splitsKr.bonus.small.dec that is not a list: no holding gets the line for a bonus issue waiting for its new shares");
    if (b.why === "off" && b.waiting) {
      console.warn(`[v2] data.json splitsKr.bonus: ${b.waiting} small bonus issue${b.waiting === 1 ? "" : "s"} waiting for the new shares, but the switch on is off, `
        + "so the row may not publish once listed: no waiting line");
    }
    if (b.self.length) {
      console.warn(`[v2] data.json splitsKr.bonus.small: ${b.self.length} small bonus issue${b.self.length === 1 ? "" : "s"} whose filing tells the row will `
        + `not publish by itself once listed (treasury share or the filing's numbers: ${b.self.slice(0, 30).join(", ")}): no waiting line for them`);
    }
    if (clash.size) {
      console.warn(`[v2] data.json: ${clash.size} stock${clash.size === 1 ? "" : "s"} with a stock dividend and a small bonus issue both waiting, the ex-dividend day `
        + `on or before the ex-rights day, or before the record date (${[...clash].slice(0, 30).join(", ")}): the daily run may hold one of the two rows back `
        + "and the data cannot tell which, so no waiting line for either");
    }
    if (b.noX.length || b.noDay.length) {
      console.warn(`[v2] data.json splitsKr.bonus.small: ${b.noX.length + b.noDay.length} small bonus issue${b.noX.length + b.noDay.length === 1 ? "" : "s"} waiting `
        + "for the new shares without " + [b.noX.length ? `the filing's ratio (${b.noX.slice(0, 30).join(", ")})` : "", b.noDay.length
          ? `an ex-rights day (${b.noDay.slice(0, 30).join(", ")})` : ""].filter(Boolean).join(" or ") + ": no waiting line for them");
    }
    if (b.bad) console.warn(`[v2] data.json splitsKr.bonus.small: ${b.bad} entr${b.bad === 1 ? "y" : "ies"} that cannot be read, skipped: no waiting line for them`);
    if (b.list.length) {
      console.info(`[v2] data.json splitsKr.bonus.small: ${b.list.length} small bonus issue${b.list.length === 1 ? "" : "s"} the prices show, waiting for the new `
        + `shares (a holding bought before gets the waiting line): ${b.list.slice(0, 30).map((e) => `${e.t} ${e.date} x${e.x}`).join(", ")}`);
    }
  }
  return { ...r, bonus: b };
}

// The day stock s is priced on: its own last confirmed close (pxd) when it carries one, else data.json pxDate. -> "YYYY-MM-DD" | null.
const pricedOn = (s) => (s && okDay(s.pxd) ? s.pxd : pxDay);

// The 주식배당 and 무상증자 a holding of stock t waits for (the rules above), oldest first. recs: the portfolio as the screens read it (its records with
// data.json's splits and 주식배당 on the in-memory copy: app.jsx) · s: today's data.json row · co: its corp.json row (null: the row's own
// mark only; the screens also skip a row they already leave out). Two waiting events of one stock (review of #314, N1) are read together:
// the later one's S counts the new shares the earlier one will add. -> [{ kind ("sdiv" | "bonus"), date, x, n (the whole new shares the row
// will add) }]
export function sdivWaitFor(recs, t, s, co = null) {
  if (!recs || typeof recs !== "object" || typeof t !== "string" || !s || s.cls !== "kr" || s.t !== t) return [];
  const evs = waitBy.get(t);
  if (!evs || !evs.length) return [];
  const on = pricedOn(s);
  if (!on || spHeld(recs, t, s, co)) return [];
  const stored = Array.isArray(recs.splits) ? recs.splits : [];
  const view = Array.isArray(recs[VIEW_SPLITS]) ? recs[VIEW_SPLITS] : [];
  const bon = bonusSplits(recs);
  const sds = sdivList(recs);
  const viewSd = Array.isArray(recs[VIEW_SDIVS]) ? recs[VIEW_SDIVS] : [];
  // this very event, counted already: the same 주식배당 stored or published, or a split held.js reads as it (r = 1 + x)
  const counted = (e) => {
    const me = { t, date: e.date, x: e.x };
    return sds.some((w) => sameSdiv(w, me))
      || stored.some((sp) => sp && sp.t === t && !bon.includes(sp) && isSdivSplit([me], sp, SAME_DAYS))
      || view.some((sp) => sp && sp.t === t && sp.bonus !== true && isSdivSplit([me], sp, 0));
  };
  // another data.json row of the stock on D (another ratio or kind) or after it: the daily run will hold this row back ('dup', 'near')
  const sameR = (r, e) => typeof r === "number" && Number.isFinite(r) && Math.abs(r - (1 + e.x)) <= 1e-9 * Math.max(1, r);
  const blocked = (e) => view.some((sp) => sp && sp.t === t && okDay(sp.date) && (sp.date > e.date || (sp.date === e.date && (sp.bonus === true || !sameR(sp.r, e)))))
    || viewSd.some((w) => w && w.t === t && okDay(w.date) && (w.date > e.date || (w.date === e.date && !(isNum(w.x) && Math.abs(w.x - e.x) < 1e-12))));
  // 무상증자 (wrong number 11): this very 무상증자 counted already — a stored split of ratio r within SAME_DAYS days of A (the store keeps a
  // 무상증자 as a split), a data.json row of ratio r marked 무상증자 within SAME_DAYS days, or unmarked on A itself (held.js reads it × r)
  const bonusSame = (r, e) => isNum(r) && Math.abs(r - e.r) <= 1e-6 * Math.max(1, r);
  const near = (d, e) => okDay(d) && Math.abs(dayNo(d) - dayNo(e.date)) <= SAME_DAYS;
  const bonusCounted = (e) => stored.some((sp) => sp && sp.t === t && bonusSame(sp.r, e) && near(sp.date, e))
    || view.some((sp) => sp && sp.t === t && bonusSame(sp.r, e) && (sp.bonus === true ? near(sp.date, e) : sp.date === e.date));
  // … and it will be counted: no other data.json row of the stock on A or after it, no published 주식배당 of it on A or after it, A not inside a
  // published 주식배당's window (the daily run holds the row back: 'dup', kr_sdiv_in_window 'sdiv')
  const bonusBlocked = (e) => view.some((sp) => sp && sp.t === t && okDay(sp.date) && sp.date >= e.date)
    || viewSd.some((w) => w && w.t === t && okDay(w.date) && w.date >= e.date)
    || (winBy.get(t) || []).some(([dx, dl]) => dx < e.date && e.date <= dl);
  const want = evs.filter((e) => e.date <= on && (e.kind === "bonus" ? !bonusCounted(e) && !bonusBlocked(e) : !counted(e) && !blocked(e)));
  if (!want.length) return [];
  const wantSd = want.filter((e) => e.kind !== "bonus");
  const wantBn = want.filter((e) => e.kind === "bonus");
  const trial = { ...recs, [VIEW_SDIVS]: [...viewSd, ...wantSd.map((e) => ({ t, date: e.date, x: e.x }))] };
  if (wantBn.length) trial[VIEW_SPLITS] = [...view, ...wantBn.map((e) => ({ t, date: e.date, r: e.r, bonus: true }))];
  const adds = sdivAdds(trial, t, H);
  const out = [];
  for (const e of want) {
    const a = e.kind === "bonus" ? adds.find((y) => y.bonus && y.date === e.date && Math.abs(y.x - bonusX(e.r)) < 1e-9)
      : adds.find((y) => !y.bonus && y.date === e.date && Math.abs(y.x - e.x) < 1e-12);
    if (a && a.held > 0 && a.n >= 1) out.push({ kind: e.kind === "bonus" ? "bonus" : "sdiv", date: e.date, x: e.x, n: a.n });
  }
  return out;
}
