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
//   - not counted yet: no 주식배당 or 무상증자 (sdiv.js wholeList) and no split (held.js splitsOf) of the stock within SAME_DAYS days of D in this
//     portfolio's records (stored, or data.json's on the screens' copy). Once the row is published, rec.sdiv takes over;
//   - not left out: a holding over a split no filing confirms (spheld.js spHeld) has no value at all, and co.spNo says why;
//   - the portfolio's own records held shares before D and get at least one whole new share: n = floor(S × x) >= 1 by sdiv.js sdivAdds on a
//     copy of the records with the event added (the very count the published row will give). A holding whose part comes to less than one
//     share (10 shares × 0.05) gets no new share (the part is paid in cash and the count will not change), so "새 주식은 … 주식 수에 넣을게요"
//     would not be true there: no line (a fact for Jack, 2026-12-31). A purchase on or after D gets none either (it did not hold the shares).
// 무상증자 (Jack's second line) is not built: see the report of 2026-12-31 (a small 무상증자's decision in splitsKr.bonus.small.dec carries
// neither its ratio nor its 권리락 day, and a large one is on the hold list, left out with co.spNo).
import { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf } from "./held.js";
import { VIEW_SDIVS, SAME_DAYS, SDIV_X_MAX, sdivAdds, wholeList } from "./sdiv.js";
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

let waitBy = new Map();
let pxDay = null;
// The list of the load on screen (load.js resolveLoad and keepGlobals, as spheld.js setNofile), with data.json pxDate (the Korean price date
// a stock without its own pxd is priced on). data = data.json (null: no load, as before any load). Said in the console for each load read
// (resolveLoad: the same lines for every load of the same file), not when keepGlobals sets the on-screen load's list again (quiet), nor on the
// example page (preview). -> what readSdivWait read.
export function setSdivWait(data, { preview = false, quiet = false } = {}) {
  const r = readSdivWait(data);
  const by = new Map();
  for (const e of r.list) by.set(e.t, [...(by.get(e.t) || []), { date: e.date, x: e.x }]);
  waitBy = by;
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
  }
  return r;
}

// The day stock s is priced on: its own last confirmed close (pxd) when it carries one, else data.json pxDate. -> "YYYY-MM-DD" | null.
const pricedOn = (s) => (s && okDay(s.pxd) ? s.pxd : pxDay);

// The 주식배당 a holding of stock t waits for (the rules above), oldest first. recs: the portfolio as the screens read it (its records with
// data.json's splits and 주식배당 on the in-memory copy: app.jsx) · s: today's data.json row · co: its corp.json row (null: the row's own
// mark only; the screens also skip a row they already leave out). -> [{ date, x, n (the whole new shares the row will add) }]
export function sdivWaitFor(recs, t, s, co = null) {
  if (!recs || typeof recs !== "object" || typeof t !== "string" || !s || s.cls !== "kr" || s.t !== t) return [];
  const evs = waitBy.get(t);
  if (!evs || !evs.length) return [];
  const on = pricedOn(s);
  if (!on || spHeld(recs, t, s, co)) return [];
  const near = (d, e) => okDay(d) && Math.abs(dayNo(d) - dayNo(e.date)) <= SAME_DAYS;
  const counted = (e) => wholeList(recs).some((w) => w.t === t && near(w.date, e)) || (splitsOf(recs).get(t) || []).some((sp) => near(sp.date, e));
  const out = [];
  for (const e of evs) {
    if (!(e.date <= on) || counted(e)) continue;
    const trial = { ...recs, [VIEW_SDIVS]: [...(Array.isArray(recs[VIEW_SDIVS]) ? recs[VIEW_SDIVS] : []), { t, date: e.date, x: e.x }] };
    const a = sdivAdds(trial, t, H).find((y) => !y.bonus && y.date === e.date && Math.abs(y.x - e.x) < 1e-12);
    if (a && a.held > 0 && a.n >= 1) out.push({ date: e.date, x: e.x, n: a.n });
  }
  return out;
}
