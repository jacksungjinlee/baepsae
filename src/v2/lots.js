// ================= Lots: 평균 단가, gains, dividends and the exchange-rate split (v19.6a, Part A.4–A.6) =================
// Pure functions, no React and no Korean text (screens turn the results into copy from src/copy/v2.js).
// Spec: docs/tasks/v19.6-records-alerts-dark.md A.4 (gains), A.5 (내 수익, KOSPI comparison, 미국 종목 수익 어디서 왔나), A.6
// (splits). Unit tests: tests/test_v2_lots.py (run through Node).
//
// Moving average (이동평균, the 평균 단가 most Korean brokerage apps show). Each purchase is a lot with its won cost (its saved
// rate, else the portfolio's planFx, as track.purchaseWon does); each imported row (가진 종목 넣기) is a lot with its typed
// 평균 단가. A sale reduces EVERY open lot by the same fraction (sold ÷ held before the sale): quantity and cost carry
// forward. Quantities are in 1/10,000-share units (held.js) at today's share basis (splits, held.js): a record dated
// before a split is read as quantity x r, price / r, the same money, counted in the whole units held.js counts it for (one
// count for the share count and the lots, Track 2 audit 1.1: a sale of every share held leaves exactly 0 here too).
//   realized gain (won) = sale qty x price x sale rate − the won cost the sale removed (Korea: rate 1)
//   a lot whose cost is known only in dollars (an imported US row: a 평균 단가 and no rate of its own, "dollar-only"):
//     its share of a sale gains (dollar proceeds − dollar cost removed) x the sale-date rate; held, it counts at today's
//     rate (dollar 평균 단가 x quantity x today's rate, [Q11]), so its won return equals its dollar return
//   a lot with no cost (an imported row without 평균 단가): no gain for a sale that touches it, never a guess
//   a USD purchase without any rate (records from before Part C): no won cost (the existing noFx line)
// No money here is rounded: the screens round once, and the rows they add up (내 수익) are rounded before they are added.
import { UNIT, importedUnits, splitsOf, splitDateOf, VIEW_SPLITS, okSplit, sameSplit, heldUnits, unitEvents, belowZeroEach, okUnits, toUnits,
  splitFactor } from "./held.js";
import { VIEW_SDIVS, sdivList, sdivAdds, sameSdiv, isSdivSplit, sdivReceipts, sdivsToStore, bonusReceipts, bonusSplits, bonusX } from "./sdiv.js";
import { deckProblem, problemText } from "./store.js";
import { spStocks } from "./spheld.js";

const isNum = (x) => typeof x === "number" && Number.isFinite(x);
const pos = (x) => isNum(x) && x > 0;
const DATE = /^\d{4}-\d{2}-\d{2}$/;
const EPS_U = 1e-6;                                         // units: a float sum this close to 0 is 0

// The won-per-dollar rate a USD purchase was saved with: its own fx, else the portfolio's planFx (Part C: the same data.json
// rate, saved at the same moment, by 샀어요 before Part E saved a rate on each purchase). null: none. v19.6a: a record
// marked noFx (saved on purpose without a rate: dated before 2016) never takes planFx, which is another day's rate.
export const purchaseRate = (p, planFx) => (p && p.ccy === "USD" ? (pos(p.fx) ? p.fx : p.noFx !== true && pos(planFx) ? planFx : null) : 1);

// ---------------- data.json splits (A.6) ----------------
// Does a split of stock t fall after `date` and on or before today (a record dated `date` is read at another share basis
// than today's close)? Then today's close is never that record's default price: the price must be typed (round-3 review:
// a sale dated before AMD's 1:2 took today's post-split close for pre-split shares, "산 가격보다 +217.9%"). splits: the
// splits as the screens apply them ([{ t, date, r }]: a portfolio's stored ones and data.json's).
export function splitSince(splits, t, date, today = null) {
  return typeof date === "string" && !!date && (splits || []).some((s) => s && s.t === t && typeof s.date === "string" && s.date > date && (!today || s.date <= today));
}

// data.json `splits`: [[code, date, ratio], ...] (every US split since 2016-01-01, data.json splitsFrom; a row once published
// is carried forward for good; ratio = new shares per old share; the date is the first US trading day on the new count, so a
// record dated that day is already at the new count). Malformed entries are left out (counted, so the screens' console says
// so). A split an "out" row of splitsInfo.fixed names is left out too (the pipeline already drops it; this is the backstop).
// -> { list: [{ t, date, r }], bad, out }
export function dataSplits(data) {
  const raw = data && Array.isArray(data.splits) ? data.splits : [];
  const outs = outSplits(data);
  const list = [];
  let bad = 0, out = 0;
  for (const x of raw) {
    const s = Array.isArray(x) && x.length === 3 ? { t: x[0], date: x[1], r: x[2] } : null;
    if (!(s && okSplit(s))) { bad++; continue; }
    if (outs.some((o) => o.t === s.t && o.date === s.date)) { out++; continue; }
    list.push(s);
  }
  return { list, bad, out };
}
// data.json splitsInfo.fixed (#117): the pipeline's override rows [code, date, ratio | null, source]. A row with ratio null
// ("out") says that split was wrong: never apply it, and take it out of a portfolio that stored it (withoutOutSplits).
// -> [{ t, date }] (rows that are not [code, date, null, …] are not "out" rows and are ignored here)
const DAY = /^\d{4}-\d{2}-\d{2}$/;
export function outSplits(data) {
  const info = data && data.splitsInfo && typeof data.splitsInfo === "object" && !Array.isArray(data.splitsInfo) ? data.splitsInfo : null;
  const rows = info && Array.isArray(info.fixed) ? info.fixed : [];
  return rows.filter((x) => Array.isArray(x) && x.length >= 3 && typeof x[0] === "string" && x[0] && typeof x[1] === "string" && DAY.test(x[1]) && x[2] === null)
    .map((x) => ({ t: x[0], date: x[1] }));
}
// The store with every stored split an "out" row names taken out or moved, one split at a time (round-2 review A2: each
// stored split on its own, never all or nothing per portfolio). An "out" row names a wrong split by stock and date (#117
// RUNBOOK: a wrong date gets an "out" row for that date plus a row for the right one, at any distance), so only that exact
// stored split is touched. For each one, in this order:
//   removed  the records read back without it (store.deckProblem: no sale below 0) — taken out;
//   moved    they do not, but they do with data.json's split of the same stock and ratio stored in its place (the
//            corrected date: the nearest such row, A1) — the stored split moves there. That reads every record exactly
//            as data.json does: the moved split is one the screens already apply from data.json, so it is never counted
//            twice (held.sameSplit, and the stored one wins);
//   kept     neither (a record between the two dates needs the old one) — the stored split stays and, within the
//            pipeline's same-event window (held.SAME_SPLIT_DAYS), data.json's row for it is not applied on top
//            (sameSplit: the stored one wins). Said loudly; a same-ratio row further away is named in `also`, as it may be
//            the same event counted twice (a known limit, logged).
// No record is ever lost or refused. dataList: data.json's splits as read (dataSplits(data).list). A share count a removal
// or a move changes is reported (`held`: { t, before, after } in units, as the screens count them), for the console.
// -> { data (the same object when nothing changes), removed, moved, kept }: removed / kept = [{ id, t, date, r, why?, also? }],
//    moved = [{ id, t, date, r, to }]; removed and moved also carry held.
export function withoutOutSplits(data, outs, today = null, dataList = []) {
  const removed = [], moved = [], kept = [];
  if (!data || !Array.isArray(data.decks) || !outs || !outs.length) return { data, removed, moved, kept };
  let changed = false;
  const decks = data.decks.map((d) => {
    if (!d || !Array.isArray(d.splits) || !d.splits.length) return d;
    const hits = d.splits.filter((s) => s && outs.some((o) => o.t === s.t && o.date === s.date));
    if (!hits.length) return d;
    const { [VIEW_SPLITS]: _v, ...plain } = d;
    let next = plain;
    const withSplits = (deck, list) => { const out = { ...deck, splits: list }; if (!list.length) delete out.splits; return out; };
    // the share count the screens show: the stored splits with data.json's on top (withDataSplits)
    const view = (dataList || []).filter((x) => x && (!today || x.date <= today));
    const heldOf = (deck, t) => heldUnits({ ...deck, [VIEW_SPLITS]: view.filter((x) => x.t === t) }).get(t) || 0;
    for (const s of hits) {
      const rest = next.splits.filter((x) => x !== s);
      const trial = withSplits(next, rest);
      const before = heldOf(next, s.t);
      if (!deckProblem(trial, today)) {
        removed.push({ id: d.id, t: s.t, date: s.date, r: s.r, held: { t: s.t, before, after: heldOf(trial, s.t) } });
        next = trial;
        continue;
      }
      // the corrected date: data.json's splits of the same stock and ratio (never one an "out" row names, never after today),
      // nearest first, that the records read back with
      const day = (x) => Date.parse(x + "T00:00:00Z") / 86400000;
      const cands = (dataList || []).filter((x) => x && x.t === s.t && Math.abs(x.r - s.r) < 1e-9 && x.date !== s.date && (!today || x.date <= today)
        && !outs.some((o) => o.t === x.t && o.date === x.date) && !rest.some((y) => y && y.t === x.t && y.date === x.date))
        .sort((a, b) => Math.abs(day(a.date) - day(s.date)) - Math.abs(day(b.date) - day(s.date)) || (a.date < b.date ? -1 : 1));
      let done = false;
      for (const c of cands) {
        const t2 = withSplits(next, [...rest, { t: c.t, date: c.date, r: c.r }]);
        if (deckProblem(t2, today)) continue;
        moved.push({ id: d.id, t: s.t, date: s.date, r: s.r, to: c.date, held: { t: s.t, before, after: heldOf(t2, s.t) } });
        next = t2;
        done = true;
        break;
      }
      if (done) continue;
      const also = cands.filter((c) => !sameSplit(c, s)).map((c) => c.date);
      kept.push({ id: d.id, t: s.t, date: s.date, r: s.r, why: problemText(trial, deckProblem(trial, today)), ...(also.length ? { also } : {}) });
    }
    if (next === plain) return d;
    changed = true;
    return d[VIEW_SPLITS] ? { ...next, [VIEW_SPLITS]: d[VIEW_SPLITS] } : next;
  });
  return { data: changed ? { ...data, decks } : data, removed, moved, kept };
}

// The store with data.json's splits put on an in-memory copy of every portfolio that has records of a split stock (held.js
// VIEW_SPLITS: a Symbol key, never written). Portfolios without one are the same objects. A split dated after today is not
// applied (a pipeline that lists one early must not move anyone's shares).
export function withDataSplits(data, splits, today = null) {
  if (!data || !Array.isArray(data.decks)) return data;
  const byT = new Map();
  for (const s of splits || []) {
    if (today && s.date > today) continue;
    if (!byT.has(s.t)) byT.set(s.t, []);
    byT.get(s.t).push(s);
  }
  let changed = false;
  const decks = data.decks.map((d) => {
    if (!d || typeof d !== "object") return d;
    const mine = stocksOf(d).flatMap((t) => byT.get(t) || []);
    if (!mine.length) {
      // an earlier copy's splits (the data changed since): taken off, never carried on
      if (!d[VIEW_SPLITS]) return d;
      changed = true;
      const { [VIEW_SPLITS]: _v, ...rest } = d;
      return rest;
    }
    changed = true;
    return { ...d, [VIEW_SPLITS]: mine };
  });
  return changed ? { ...data, decks } : data;
}
// Every stock code a portfolio has a record or holding of (its history included).
export function stocksOf(d) {
  const out = new Set();
  for (const h of (d && d.holdings) || []) if (h && typeof h.t === "string") out.add(h.t);
  for (const k of ["purchases", "sales", "divs", "imported"]) for (const r of (d && d[k]) || []) if (r && typeof r.t === "string") out.add(r.t);
  for (const e of (d && d.history) || []) if (e && typeof e.t === "string") out.add(e.t);
  return [...out];
}
// The splits the store keeps for stock t (store.js splits): a split of data.json that the screens apply to t is stored as
// soon as a saved record of t is dated before it (a purchase, an imported row or a sale; a dividend too while the stock is
// held). Round-2 review: a buy-and-hold user keeps the split even if data.json later stops listing it (it lists 3 years);
// the store's own check then reads the records exactly as the screens do. A record dated on the split day is already at
// the new basis and needs nothing. The same split stored a few days apart is one split (held.sameSplit).
// deck: the portfolio as it is (with a new record, when one is being saved). -> the full list to store, or null.
export function splitsToStore(deck, t) {
  const have = Array.isArray(deck && deck.splits) ? deck.splits : [];
  const sd = sdivList(deck);
  const view = (deck && Array.isArray(deck[VIEW_SPLITS]) ? deck[VIEW_SPLITS] : [])
    .filter((s) => s.t === t && !isSdivSplit(sd, s, 0) && !have.some((y) => y && ((y.t === s.t && y.date === s.date) || sameSplit(y, s))));
  if (!view.length) return null;
  const dates = recordDates(deck, t, true);
  const need = view.filter((s) => dates.some((d) => d && d < s.date));
  return need.length ? [...have, ...need.map((s) => ({ t: s.t, date: s.date, r: s.r }))] : null;
}
// The dates of stock t's saved records in this portfolio and its history (an undated imported row: the day the portfolio was
// made). divs: also its dividends while the stock is held.
function recordDates(deck, t, divs = false) {
  const dates = [];
  const add = (list) => { for (const r of Array.isArray(list) ? list : list ? [list] : []) if (r && r.t === t) dates.push(splitDateOf(r, deck)); };
  for (const k of ["imported", "purchases", "sales"]) add(deck && deck[k]);
  for (const e of (deck && deck.history) || []) if (e && e.t === t) { add(e.imported); add(e.purchases); add(e.sales); }
  if (divs && deck && (heldUnits(deck).get(t) || 0) > 0) add(deck.divs);
  return dates;
}
// The store with every split its records need stored (splitsToStore for each stock with a data.json split), or the same
// object when nothing is missing. The app saves it once when data.json brings a split (round-2 review: without waiting for
// a new record). -> { data, added: [{ id, t, date, r }] }
export function withStoredSplits(data) {
  if (!data || !Array.isArray(data.decks)) return { data, added: [] };
  const added = [];
  let changed = false;
  const decks = data.decks.map((d) => {
    if (!d || !Array.isArray(d[VIEW_SPLITS]) || !d[VIEW_SPLITS].length) return d;
    let next = d;
    for (const t of [...new Set(d[VIEW_SPLITS].map((s) => s.t))]) {
      const sp = splitsToStore(next, t);
      if (!sp) continue;
      for (const s of sp.slice((next.splits || []).length)) added.push({ id: d.id, t: s.t, date: s.date, r: s.r });
      next = { ...next, splits: sp };
    }
    if (next !== d) changed = true;
    return next;
  });
  return { data: changed ? { ...data, decks } : data, added };
}
// The store with the splits its records need stored (as withStoredSplits), stock by stock (#184 review round 1): a stock's
// splits are stored only when its portfolio then reads back (store.deckProblem) and main's own count (held.belowZeroEach, on
// the portfolio and each history entry, with the stored splits only, as main's store check reads them) stays at or above 0
// too, so an older tab, or main's code after a revert, never sets the portfolio aside. A stock whose splits fail keeps its
// records as they are (the screens still apply data.json's split) and never holds back another stock of the portfolio.
// skip(x) -> true: a split not to try (refused earlier). -> { data, added: [{ id, t, date, r }], refused: [{ id, t, date, r,
// why }] }
export function withStoredSplitsChecked(data, today, skip = () => false) {
  const added = [], refused = [];
  if (!data || !Array.isArray(data.decks)) return { data, added, refused };
  let changed = false;
  const decks = data.decks.map((d) => {
    if (!d || !Array.isArray(d[VIEW_SPLITS]) || !d[VIEW_SPLITS].length) return d;
    let next = d;
    for (const t of [...new Set(d[VIEW_SPLITS].map((s) => s.t))]) {
      const sp = splitsToStore(next, t);
      if (!sp) continue;
      const mine = sp.slice((next.splits || []).length).map((s) => ({ id: d.id, t: s.t, date: s.date, r: s.r }));
      if (!mine.length || mine.some(skip)) continue;
      const trial = { ...next, splits: sp };
      const p = deckProblem(trial, today);
      const old = p ? null : mainCountProblem(trial, t);
      if (p || old) { refused.push(...mine.map((x) => ({ ...x, why: p ? problemText(trial, p) : old }))); continue; }
      next = trial;
      added.push(...mine);
    }
    if (next !== d) changed = true;
    return next;
  });
  return { data: changed ? { ...data, decks } : data, added, refused };
}
// Main's own count of stock t on a portfolio and each history entry (stored splits only; another stock main cannot read is
// not this split's doing, #184 round 2 N2). -> a reason for the console, or null
function mainCountProblem(d, t) {
  const sets = [{ imported: d.imported || [], purchases: d.purchases || [], sales: d.sales || [], splits: d.splits, createdAt: d.createdAt }];
  for (const e of Array.isArray(d.history) ? d.history : []) {
    if (e) sets.push({ imported: e.imported ? [e.imported] : [], purchases: e.purchases || [], sales: e.sales || [], splits: d.splits, createdAt: d.createdAt });
  }
  for (const x of sets) {
    const low = belowZeroEach(x, t);
    if (low) return `portfolio "${d.name}" (${d.id}): ${low.t}: main's count (an older tab, or main after a revert) would read it as sold more than held (${low.date || "undated"})`;
  }
  return null;
}
// The stored splits data.json does not list: said loudly once each (round-1 review). data.json lists every split since 2016
// and carries a published row forward for good (#117), so a stored split it does not list is one the pipeline took out (an
// "out" row: withoutOutSplits removes it where the records allow), or one stored from an older file. 12c (#256 review N4): or a
// 주식배당 that an older tab stored as a split (sdivs: data.json's 주식배당, dataSdivs; the portfolio's own deck.sdivs count too):
// held.js splitsOf never applies that one (sdiv.js isSdivSplit), so it is marked sdiv and said as such. -> [{ id, t, date, r, sdiv }]
export function storedNotInData(data, splits, sdivs = []) {
  const out = [];
  for (const d of (data && data.decks) || []) for (const s of Array.isArray(d && d.splits) ? d.splits : []) {
    if (s && !(splits || []).some((x) => (x.t === s.t && x.date === s.date && x.r === s.r) || sameSplit(x, s))) {
      const sdiv = isSdivSplit(sdivList({ sdivs: [...(Array.isArray(d.sdivs) ? d.sdivs : []), ...(sdivs || [])] }), s);
      out.push(sdiv ? { id: d.id, t: s.t, date: s.date, r: s.r, sdiv } : { id: d.id, t: s.t, date: s.date, r: s.r });   // sdiv only when true (the shape stays main's)
    }
  }
  return out;
}
// The splits that changed a record of stock t in this portfolio (a record dated before the split), oldest first:
// [{ date, r }] (the record sheet's lines, Appendix 1). A split after every record, or before every record, changed nothing.
export function splitsFor(deck, t) {
  const dates = [];
  const add = (list) => { for (const r of Array.isArray(list) ? list : list ? [list] : []) if (r && r.t === t) dates.push(splitDateOf(r, deck)); };
  for (const k of ["imported", "purchases", "sales"]) add(deck && deck[k]);
  for (const e of (deck && deck.history) || []) if (e && e.t === t) { add(e.imported); add(e.purchases); add(e.sales); }
  return (splitsOf(deck).get(t) || []).filter((s) => dates.some((d) => d && d < s.date));
}

// ---------------- data.json 주식배당 (12c; Jack, 2026-12-15, answer 20: whole shares only) ----------------
// A Korean 주식배당 is published as a row of data.json splits ([code, 배당락 day, 1 + x]) with a receipt of kind "sdiv" in splitsKr.rows (the
// same stock, date and ratio). Such a row is never a split for the screens: it is a 주식배당 (sdiv.js), counted in whole new shares.
// list: dataSplits(data).list (the rows as read; an "out" row's split is already left out). -> { sdivs: [{ t, date, x }] (x: the
// filing's, sdiv.js sdivReceipts), splits: the other rows, the ones the screens apply as splits }
// 무상증자 (Jack, 2026-12-16 evening, answer 1: whole new shares, as a 주식배당): a row a receipt of kind "bonus" names (the same stock, date
// and ratio, splitline.js isBonus's match) stays in splits, marked { t, date, r, bonus: true }. It is stored as a split, as before (the
// mark is never stored: splitsToStore keeps t, date and r), and the screens count it in whole new shares (sdiv.js bonusSplits).
export function dataSdivs(data, list = null) {
  const rows = list || dataSplits(data).list;
  const rc = sdivReceipts(data);
  const bon = bonusReceipts(data);
  const sdivs = [], splits = [];
  for (const s of rows) {
    const m = rc.find((b) => b.t === s.t && b.date === s.date && Math.abs(b.r - s.r) < 1e-9 * Math.max(1, b.r));
    if (m) { sdivs.push({ t: s.t, date: s.date, x: m.x }); continue; }
    const b = bon.some((x) => x.t === s.t && x.date === s.date && Math.abs(x.r - s.r) < 1e-9 * Math.max(1, x.r));
    splits.push(b ? { t: s.t, date: s.date, r: s.r, bonus: true } : s);
  }
  return { sdivs, splits };
}
// The store with data.json's 주식배당 put on an in-memory copy of every portfolio that has records of the stock (VIEW_SDIVS, never
// written), as withDataSplits does for splits. One dated after today is not applied.
export function withDataSdivs(data, sdivs, today = null) {
  if (!data || !Array.isArray(data.decks)) return data;
  const byT = new Map();
  for (const s of sdivs || []) {
    if (today && s.date > today) continue;
    if (!byT.has(s.t)) byT.set(s.t, []);
    byT.get(s.t).push(s);
  }
  let changed = false;
  const decks = data.decks.map((d) => {
    if (!d || typeof d !== "object") return d;
    const mine = stocksOf(d).flatMap((t) => byT.get(t) || []);
    if (!mine.length) {
      if (!d[VIEW_SDIVS]) return d;
      changed = true;
      const { [VIEW_SDIVS]: _v, ...rest } = d;
      return rest;
    }
    changed = true;
    return { ...d, [VIEW_SDIVS]: mine };
  });
  return changed ? { ...data, decks } : data;
}
// The store with the 주식배당 its records need stored (sdivsToStore), stock by stock, when the portfolio then reads back
// (store.deckProblem); as withStoredSplitsChecked, without main's count: main's code (an older tab, or main after a revert) does not
// read sdivs and counts the records as it did before (a sale of a 주식배당's new shares, saved with this app, is what main would read
// as sold more than held: RUNBOOK '주식배당', the revert note). skip(x) -> true: one not to try (refused earlier).
// -> { data, added: [{ id, t, date, x }], refused: [{ id, t, date, x, why }] }
export function withStoredSdivsChecked(data, today, skip = () => false) {
  const added = [], refused = [];
  if (!data || !Array.isArray(data.decks)) return { data, added, refused };
  let changed = false;
  const decks = data.decks.map((d) => {
    if (!d || !Array.isArray(d[VIEW_SDIVS]) || !d[VIEW_SDIVS].length) return d;
    let next = d;
    for (const t of [...new Set(d[VIEW_SDIVS].map((s) => s.t))]) {
      const sd = sdivsToStore(next, t, splitDateOf);
      if (!sd) continue;
      const mine = sd.slice((next.sdivs || []).length).map((s) => ({ id: d.id, t: s.t, date: s.date, x: s.x }));
      if (!mine.length || mine.some(skip)) continue;
      const trial = { ...next, sdivs: sd };
      const p = deckProblem(trial, today);
      if (p) { refused.push(...mine.map((x) => ({ ...x, why: problemText(trial, p) }))); continue; }
      next = trial;
      added.push(...mine);
    }
    if (next !== d) changed = true;
    return next;
  });
  return { data: changed ? { ...data, decks } : data, added, refused };
}
// The store with every stored 주식배당 an "out" row names (data.json splitsInfo.fixed: the pipeline took that row back) taken out, one
// at a time, when the records read back without it (store.deckProblem); else it stays, said loudly (kept: a sale rests on its new
// shares). As withoutOutSplits, without a move (a 주식배당 taken back has no corrected date to move to: a corrected row is a new one,
// stored again when the records need it). -> { data (the same object when nothing changes), removed, kept }: removed = [{ id, t, date,
// x, held: { t, before, after } }] (units, as the screens count them), kept = [{ id, t, date, x, why }]
export function withoutOutSdivs(data, outs, today = null) {
  const removed = [], kept = [];
  if (!data || !Array.isArray(data.decks) || !outs || !outs.length) return { data, removed, kept };
  let changed = false;
  const decks = data.decks.map((d) => {
    if (!d || !Array.isArray(d.sdivs) || !d.sdivs.length) return d;
    const hits = d.sdivs.filter((s) => s && outs.some((o) => o.t === s.t && o.date === s.date));
    if (!hits.length) return d;
    const { [VIEW_SDIVS]: _v, ...plain } = d;
    let next = plain;
    const heldOf = (deck, t) => heldUnits(deck).get(t) || 0;
    for (const s of hits) {
      const rest = next.sdivs.filter((x) => x !== s);
      const trial = { ...next, sdivs: rest };
      if (!rest.length) delete trial.sdivs;
      const p = deckProblem(trial, today);
      if (p) { kept.push({ id: d.id, t: s.t, date: s.date, x: s.x, why: problemText(trial, p) }); continue; }
      removed.push({ id: d.id, t: s.t, date: s.date, x: s.x, held: { t: s.t, before: heldOf(next, s.t), after: heldOf(trial, s.t) } });
      next = trial;
    }
    if (next === plain) return d;
    changed = true;
    return d[VIEW_SDIVS] ? { ...next, [VIEW_SDIVS]: d[VIEW_SDIVS] } : next;
  });
  return { data: changed ? { ...data, decks } : data, removed, kept };
}
// The stored 주식배당 data.json does not list (as storedNotInData): said loudly once each. -> [{ id, t, date, x }]
export function storedSdivsNotInData(data, sdivs) {
  const out = [];
  for (const d of (data && data.decks) || []) for (const s of Array.isArray(d && d.sdivs) ? d.sdivs : []) {
    if (s && !(sdivs || []).some((x) => (x.t === s.t && x.date === s.date) || sameSdiv(x, s))) out.push({ id: d.id, t: s.t, date: s.date, x: s.x });
  }
  return out;
}
// Did a record set hold shares just before a 주식배당's or 무상증자's day? The record sheet's lines and compact rows ask this (sdivsFor,
// heldBeforeFor, bonusEvents' part, reccompact.js compactWhy), and the share count answers it: heldOn(recs, t) -> (date) => true when the
// whole units the count gives the set's events dated before `date` add up to at least one unit (held.js unitEvents: today's share basis,
// rounded position by position, the units heldUnits adds up for the count shown), or when the count added whole new shares on `date` itself
// (a 주식배당 or 무상증자 of that day). "Dated before": the day the event counts from is earlier than `date` (a record's split date, held.js
// splitDateOf, the day sdiv.js sdivAdds reads it from; a 주식배당's or 무상증자's own day). So a line says shares were held exactly where
// the count held some, with one exception: an imported row with no date counts from the day the portfolio was made (splitDateOf, as
// sdivAdds reads it), so a portfolio made on or after `date` did not hold it before `date`, though heldUnits counts such a row every day.
// Not the exact sum of the records, which the count can disagree with: "more than 0" counted a leftover under one unit that a sale of
// every share after a 병합 whose factor × 10,000 is not whole (1:3, 1:6, 1:7) can leave (025620: 10 shares before its 1:3, 3.3333 sold,
// 0.0000333 left) and the count rounds to 0 (#279 review S1); "at least half a unit on the event day's share basis" missed a unit the count
// holds after a later split (a 2:1 after the day: 0.0001주 shown) and counted half a unit a later 병합 rounds away (#280 review).
// Display only: the count does not read these lines. Where the count held under one unit before a day, that day's floor(S × x) adds no
// new share (otherwise the second test above holds), so no line about new shares is dropped.
const countReader = (recs, t) => {
  const evs = recs && typeof recs === "object" && typeof t === "string" ? unitEvents(recs, t) : [];
  // -> { u: the count's units before `date`, added: whether the count added whole new shares on `date` }
  const before = (date) => {
    let u = 0, added = false;
    for (const e of evs) {
      if (e.kind === 3 && e.date === date) { if (e.u > 0) added = true; continue; }
      const d = e.kind === 3 ? e.date : splitDateOf(e.r, recs);
      if (d && d < date) u += e.u;
    }
    return { u, added };
  };
  return { evs, before };
};
export function heldOn(recs, t) {
  const { before } = countReader(recs, t);
  return (date) => {
    if (typeof date !== "string" || !date) return false;
    const b = before(date);
    return b.u >= 1 || b.added;
  };
}
// Was a part below one share of a 주식배당's or 무상증자's new shares left out for a record set that held shares before its day (heldOn)?
// The record sheet's rec.bonusPart (bonusEvents' part) and the compact form's cash line (reccompact.js compactWhy) say so; rec.bonus says
// nothing was. partOn(recs, t) -> (a) => boolean, a: that set's sdiv.js sdivAdds entry for the event ({ date, bonus, x, n, held }). True when
//   - the count added no new share for it (its own units for the event: 0): what the shares held were owed came to less than one share
//     (#280 review round 2: 0.0001주 held, × 0.2; sdivAdds' exact sum was below 0, so its part was false and the sheet said rec.bonus), or
//   - both readings show the new shares short of the shares held × x: the records on the event day's own share basis, in whole units
//     (sdivAdds' held S, rounded to the unit: S' × x − n), and the share count (the units it held before the day × x − the units it
//     added for the event); "short" as sdiv.js wholeShares tells a part (more than 1e-9 share).
// Each reading alone can show a part that was not there, from its own rounding: the exact sum keeps a leftover under one unit (025620:
// 10 shares, its 1:3, 3.3333 sold, 5 bought: 5.0000333 × 0.2 looks short of 1 by 0.0000067, though the count holds 5 and gets 1),
// and the count rounds each position on today's share basis (5 shares, ×2, a later 1:3: it holds 1.6667 and adds 1.6666, though 5 × 1
// left nothing out). A part both show is said, however small: a filing's ratio of 0.2000004 leaves 0.000002 of a share on 5 shares
// (003850, 2021-07-16), true on both readings.
export function partOn(recs, t) {
  const { evs, before } = countReader(recs, t);
  return (a) => {
    if (!a || typeof a.date !== "string" || !a.date || !isNum(a.x) || !isNum(a.held)) return false;
    const b = before(a.date);
    if (!(b.u >= 1 || b.added)) return false;
    const got = evs.reduce((s, e) => (e.kind === 3 && e.date === a.date && !!(e.r && e.r.bonus) === !!a.bonus ? s + e.u : s), 0);
    if (!(got > 0)) return true;
    return (Math.round(a.held * UNIT) / UNIT) * a.x - a.n > 1e-9 && (b.u * a.x - got) / UNIT > 1e-9;
  };
}
// The 주식배당 that gave stock t's records in this portfolio new shares, or would have (the record sheet's lines, rec.sdiv): one per event
// a record set of t (the portfolio's own records, or a history entry while the stock was still in the portfolio: dated on or before the
// day it was taken out) held shares before (heldOn), oldest first: [{ date, x, n (the new shares the portfolio's own records got that day;
// null when only a history entry held shares then) }]. A record set that held some shares but got no whole share (10 shares × 0.0429778)
// still gets the line: it says why the count did not change. One that held none before the 배당락 day (a purchase on or after it, every
// share sold before it, or a leftover the count rounds to 0) gets nothing: the line would not be true.
export function sdivsFor(deck, t) {
  if (!deck || typeof t !== "string") return [];
  const H = { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf };
  const sets = [[deck, null]];
  for (const e of Array.isArray(deck.history) ? deck.history : []) {
    if (e && e.t === t) sets.push([{ imported: e.imported ? [e.imported] : [], purchases: e.purchases || [], sales: e.sales || [],
      splits: deck.splits, [VIEW_SPLITS]: deck[VIEW_SPLITS], sdivs: deck.sdivs, [VIEW_SDIVS]: deck[VIEW_SDIVS], createdAt: deck.createdAt },
      typeof e.out === "string" ? e.out : ""]);
  }
  const out = new Map();
  sets.forEach(([recs, until], i) => {
    const on = heldOn(recs, t);
    for (const a of sdivAdds(recs, t, H)) {
      if (a.bonus || (until != null && !(a.date <= until)) || !on(a.date)) continue;   // a 무상증자's line: bonusFor
      const k = a.date;
      const had = out.get(k);
      if (!had) out.set(k, { date: a.date, x: a.x, n: i === 0 ? a.n : null });
      else if (i === 0) had.n = a.n;
    }
  });
  return [...out.values()].sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
}

// The record sets of stock t that the sheet's 무상증자 lines read (sdivsFor's sets): the portfolio's own records (until null), then each
// history entry of t (taken out of the portfolio) with the day it was taken out (until: "" when it has none, so it counts on no day).
const LINE_H = { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf };
function lineSets(deck, t) {
  const sets = [[deck, null]];
  for (const e of Array.isArray(deck.history) ? deck.history : []) {
    if (e && e.t === t) sets.push([{ imported: e.imported ? [e.imported] : [], purchases: e.purchases || [], sales: e.sales || [],
      splits: deck.splits, [VIEW_SPLITS]: deck[VIEW_SPLITS], sdivs: deck.sdivs, [VIEW_SDIVS]: deck[VIEW_SDIVS], createdAt: deck.createdAt },
      typeof e.out === "string" ? e.out : ""]);
  }
  return sets;
}
// Did stock t's records in this portfolio hold shares just before `date` (a 무상증자's 권리락 day)? True when the portfolio's own records,
// or a history entry of t that was still in the portfolio that day (taken out on or after it), held shares then as the share count counts
// them (heldOn). The sheet lists a 무상증자 line only then (bonusFor; records.jsx for a 무상증자 still read × r): with no shares held,
// 「…무상증자로 1주당 {x}주를 더 받았어요.」 is not true (#276 review S1's follow-up), nor where the count holds 0 but a leftover below one unit
// stays in the exact sum (#279 review S1, #280 review).
export function heldBeforeFor(deck, t, date) {
  if (!deck || typeof t !== "string" || typeof date !== "string" || !date) return false;
  return lineSets(deck, t).some(([recs, until]) => (until == null || date <= until) && heldOn(recs, t)(date));
}
// The 무상증자 of stock t that this portfolio counts in whole new shares (sdiv.js bonusSplits of its own records: held.js splitsOf no longer
// lists them, so splitsFor does not either) and that changed a record (a record of t, its history included, dated before it: splitsFor's
// rule), oldest first, each with held: whether the records held shares before its 권리락 day (heldBeforeFor) — [{ date, r, x (r − 1),
// part, held }]. part (Jack, 2026-12-16 evening, answer 1): true when a record set (the portfolio's own records, or a history entry while
// the stock was still in it) held shares before the 권리락 day (heldOn, as heldBeforeFor) and a part below one share of its new shares was
// left out (partOn; records.jsx: rec.bonusPart); false: rec.bonus, the existing line (nothing was left out).
function bonusEvents(deck, t) {
  if (!deck || typeof t !== "string") return [];
  const list = bonusSplits(deck).filter((s) => s.t === t);
  if (!list.length) return [];
  const dates = recordDates(deck, t);
  const shown = list.filter((s) => dates.some((d) => d && d < s.date));
  if (!shown.length) return [];
  const part = new Set();
  const sets = lineSets(deck, t).map(([recs, until]) => [recs, until, heldOn(recs, t), partOn(recs, t)]);
  for (const [recs, until, , cut] of sets) {
    for (const a of sdivAdds(recs, t, LINE_H)) if (a.bonus && (until == null || a.date <= until) && cut(a)) part.add(a.date);
  }
  // held: heldBeforeFor's answer, from the same sets
  const held = (date) => sets.some(([, until, on]) => (until == null || date <= until) && on(date));
  return shown.map((s) => ({ date: s.date, r: s.r, x: bonusX(s.r), part: part.has(s.date), held: held(s.date) }));
}
// The 무상증자 lines of stock t on the record sheet (rec.bonusPart or rec.bonus, records.jsx), oldest first: [{ date, r, x, part }]. Only
// for a 권리락 day the records held shares before (sdivsFor's rule for 주식배당): a 무상증자 the records held no shares on (every share
// sold before it and bought back later, or sold out for good; a leftover the count rounds to 0 is none: heldOn) gets no line, since
// none of its new shares came to these records (the count adds nothing then). Before this fix such a day still got 「…무상증자로 1주당
// {x}주를 더 받았어요. …」 (found by #276's review, S1).
export const bonusFor = (deck, t) => bonusEvents(deck, t).filter((e) => e.held).map(({ held, ...e }) => e);
// The 무상증자 of stock t that bonusFor leaves out because the records held no shares that day (a record dated before it, none held, or
// a leftover the count rounds to 0: heldOn): [{ date, r, x }], oldest first. Not a line: reccompact.js reads it so the compact form still falls
// back to the full lines for such a holding (compactWhy's "unheld"), as it did before these days were left out.
export const bonusUnheldFor = (deck, t) => bonusEvents(deck, t).filter((e) => !e.held).map(({ date, r, x }) => ({ date, r, x }));

// ---------------- one stock's ledger ----------------
// The record set as held.js reads it (a history entry's imported row is one object; its splits, data.json's and createdAt
// come from ctx, its portfolio's), and stock t's events with the units held.js counts them for.
function unitsOf(recs, t, ctx) {
  const c = ctx || {};
  return unitEvents({ imported: Array.isArray(recs.imported) ? recs.imported : recs.imported ? [recs.imported] : [], purchases: recs.purchases,
    sales: recs.sales, splits: c.splits != null ? c.splits : recs.splits, [VIEW_SPLITS]: c.view != null ? c.view : recs[VIEW_SPLITS],
    sdivs: c.sdivs != null ? c.sdivs : recs.sdivs, [VIEW_SDIVS]: c.sview != null ? c.sview : recs[VIEW_SDIVS],
    createdAt: c.createdAt != null ? c.createdAt : recs.createdAt }, t);
}
// recs: a record set ({ imported?, purchases?, sales?, divs?, splits?, createdAt? }: a portfolio or one history entry; a
// history entry's imported row is one object, its splits and createdAt come from its portfolio: pass ctx).
// -> { t, ccy, lots: [open lots], sales: [per sale], divs: [per dividend], putIn: { won, own, unknown, usdOnlyOwn },
//      removedWon (won cost taken out by sales, null when any was unknown), held (units now), avgOwn }
// lot: { kind: "imp" | "buy" | "sdiv", u (units, may be fractional after a sale), own (cost in the stock's currency, null = unknown),
//        won (won cost at the lot's rate, null = unknown), rate (won per unit of currency; 1 for KRW; null), usdOnly, date }
// 12c (Jack, 2026-12-15, answer 20): a 주식배당's whole new shares (held.js event kind 3) are a lot of their own that cost nothing (own 0,
// won 0): the money put in stays, the 평균 단가 (money ÷ shares) falls, and a later sale takes its share of them like any lot's. The
// same as a 무상증자 (records read × r: the same money over more shares). The part below one share, paid in cash, is not counted.
// sale: { rec, u, proceedsOwn, rate, proceedsWon, removedWon, gain, why: null | "noCost" | "noRate", usdOnly, over }
export function ledger(recs, t, ctx = {}) {
  const planFx = ctx.planFx != null ? ctx.planFx : recs.planFx;
  // the units held.js counts each record for (one count for the share count and the lots, Track 2 audit 1.1): a record
  // dated before a split is read x r and rounded the way held.js rounds it, so a sale of every share held leaves exactly 0
  const ev = unitsOf(recs, t, ctx).map((e) => ({ kind: e.kind, date: e.date, r: e.r, u: e.kind === 2 ? 0 - e.u : e.u, x: e.kind === 2 ? 0 - e.x : e.x }));
  let ccy = null;
  const lots = [], sales = [];
  const putIn = { won: 0, own: 0, unknown: false, noRate: false, usdOnlyOwn: 0 };
  let removedWon = 0, removedUsdOwn = 0, removedKnown = true;
  for (const e of ev) {
    const r = e.r;
    ccy = ccy || r.ccy;
    if (e.kind === 0) {
      // the typed 평균 단가 is per share as typed: the money is qty-as-typed x avg (a split does not change it)
      const qtyTyped = importedUnits(r) / UNIT;
      const own = pos(r.avg) ? qtyTyped * r.avg : null;
      const usd = r.ccy === "USD";
      const lot = { kind: "imp", u: e.u, own, won: own != null && !usd ? own : null, rate: usd ? null : 1, usdOnly: usd && own != null, date: r.date || null };
      lots.push(lot);
      if (own == null) putIn.unknown = true;
      else if (usd) putIn.usdOnlyOwn += own;
      else { putIn.won += own; putIn.own += own; }
      continue;
    }
    if (e.kind === 1) {
      const own = r.qty * r.price;
      const rate = purchaseRate(r, planFx);
      const lot = { kind: "buy", u: e.u, own, won: rate ? own * rate : null, rate, usdOnly: false, date: r.date || null };
      lots.push(lot);
      if (lot.won == null) { putIn.unknown = true; putIn.noRate = true; } else { putIn.won += lot.won; putIn.own += own; }
      continue;
    }
    if (e.kind === 3) {
      // a 주식배당's whole new shares: no money (rate 1: a Korean stock's own currency is won)
      lots.push({ kind: "sdiv", u: e.u, own: 0, won: 0, rate: 1, usdOnly: false, date: r.date || null });
      continue;
    }
    // a sale: every open lot shrinks by the same fraction
    const held = lots.reduce((a, l) => a + l.u, 0);
    const out = { rec: r, u: e.u, proceedsOwn: r.qty * r.price, rate: r.ccy === "USD" ? (pos(r.fx) ? r.fx : null) : 1,
      proceedsWon: null, removedWon: 0, removedUsdOwn: 0, removedOwn: 0, gain: null, why: null, usdOnly: false, over: false };
    out.proceedsWon = out.rate ? out.proceedsOwn * out.rate : null;
    if (!(held > EPS_U)) {
      // a sale the count reads as 0 units right after a sale that took every lot and its cost (#184 round 2: 3 old DD shares
      // sold as 2.9999 and 0.0001): its gain is its money; nothing is left to take
      if (e.u === 0) { out.why = out.proceedsWon == null ? "noRate" : null; out.gain = out.why ? null : out.proceedsWon; sales.push(out); continue; }
      out.over = true; out.why = "noCost"; sales.push(out); removedKnown = false; continue;
    }
    const frac = Math.min(1, e.u / held);
    if (e.u > held + 0.5) out.over = true;                 // more than held (the store refuses it; never counted)
    // a sale the count reads as 0 units (0.0001 old share before a 1:3 is 1/3 of a unit) takes no shares, but takes the cost
    // of the exact units it sold (review round 1, N4): its gain is its money less that cost, never its whole money
    const fc = e.u > 0 ? frac : Math.min(1, e.x / held);
    let gain = 0, why = null, lost = false;
    for (const l of lots) {
      if (!(l.u > EPS_U)) continue;
      // this lot's part of the sale (a 0-unit sale shares its money by the lots' sizes: never 0 / 0)
      const du = l.u * frac, share = e.u > 0 ? du / e.u : l.u / held;
      const dOwn = l.own != null ? l.own * fc : null, dWon = l.won != null ? l.won * fc : null;
      if (l.own == null) { why = why || "noCost"; lost = true; }
      else if (l.usdOnly) {
        out.usdOnly = true;
        out.removedUsdOwn += dOwn;
        if (out.rate == null) why = why || "noRate";
        else gain += (out.proceedsOwn * share - dOwn) * out.rate;
      } else if (dWon == null) { why = why || "noRate"; lost = true; }
      else {
        out.removedWon += dWon;
        if (out.proceedsWon == null) why = why || "noRate";
        else gain += out.proceedsWon * share - dWon;
      }
      if (dOwn != null && out.removedOwn != null) out.removedOwn += dOwn; else out.removedOwn = null;
      l.u -= du;
      if (l.own != null) l.own -= dOwn;
      if (l.won != null) l.won -= dWon;
    }
    if (out.over) why = why || "noCost";
    out.why = why;
    out.gain = why ? null : gain;
    if (lost) { out.removedWon = null; removedKnown = false; } else { removedWon += out.removedWon; removedUsdOwn += out.removedUsdOwn; }
    sales.push(out);
  }
  for (const l of lots) if (Math.abs(l.u) <= EPS_U) { l.u = 0; if (l.own != null) l.own = 0; if (l.won != null) l.won = 0; }
  const divs = [];
  for (const x of Array.isArray(recs.divs) ? recs.divs : []) {
    if (!x || x.t !== t || !pos(x.amount)) continue;
    ccy = ccy || x.ccy;
    const rate = x.ccy === "USD" ? (pos(x.fx) ? x.fx : null) : 1;
    divs.push({ rec: x, won: rate ? x.amount * rate : null });
  }
  const open = lots.filter((l) => l.u > 0);
  const heldU = open.reduce((a, l) => a + l.u, 0);
  const avgOwn = heldU > 0 && open.every((l) => l.own != null) ? open.reduce((a, l) => a + l.own, 0) / (heldU / UNIT) : null;
  return { t, ccy, lots: open, sales, divs, putIn, removedWon: removedKnown ? removedWon : null, removedUsdOwn, held: heldU, avgOwn };
}

// ---------------- today's value of the open lots ----------------
// px: today's price in the stock's own currency · fx: today's won-per-dollar rate (the same data.json rate the values use).
// -> { value, cost, gain, unknown: null | "noCost" | "noRate", usdOnly } — cost/gain null when any open lot's cost is
// unknown. value null without a price (or a USD stock without today's rate).
export function openValue(L, px, fx) {
  const usd = L.ccy === "USD";
  const rate = usd ? (pos(fx) ? fx : null) : 1;
  const qty = L.held / UNIT;
  const value = pos(px) && rate ? qty * px * rate : (qty === 0 ? 0 : null);
  let cost = 0, unknown = null, usdOnly = false;
  for (const l of L.lots) {
    if (l.own == null) { unknown = unknown || "noCost"; continue; }
    if (l.usdOnly) { usdOnly = true; if (rate) cost += l.own * rate; else unknown = unknown || "noRate"; continue; }
    if (l.won == null) { unknown = unknown || "noRate"; continue; }
    cost += l.won;
  }
  if (unknown) return { value, cost: null, gain: null, unknown, usdOnly };
  return { value, cost, gain: value != null ? value - cost : null, unknown: null, usdOnly };
}

// 미국 종목 수익, 어디서 왔나 (A.5): over the open lots that carry a rate (a purchase's own), 주가 = (today's price − the lot's
// price) x quantity x lot rate; 환율 = today's price x quantity x (today's rate − lot rate). They add up exactly to those
// lots' won gain. Dollar-only lots (no rate of their own) are left out and counted. -> { price, rate, gain, value, cost,
// own (remaining dollar cost of the counted lots), lotRate (one rate) | null, avgRate (weighted by remaining dollar cost),
// rates (distinct rates), leftOut: count of stocks with dollar-only lots, noRate: stocks with a lot without any rate }
export function fxSplit(ledgers, pxOf, fx) {
  const out = { price: 0, rate: 0, value: 0, cost: 0, own: 0, n: 0, rates: [], leftOut: [], noRate: [] };
  if (!pos(fx)) return null;
  for (const L of ledgers) {
    if (L.ccy !== "USD" || !(L.held > 0)) continue;
    const px = pxOf(L.t);
    if (!pos(px)) continue;
    // round-2 review: a stock with any lot that has no rate at all (a purchase saved before Part C without one, or marked
    // noFx) is left out whole, as 내 수익's three rows leave it out (the noFx line names it): never half of it here
    if (L.lots.some((l) => !l.usdOnly && (!pos(l.rate) || l.own == null || l.won == null))) { out.noRate.push(L.t); continue; }
    let counted = false;
    for (const l of L.lots) {
      if (l.usdOnly) { if (!out.leftOut.includes(L.t)) out.leftOut.push(L.t); continue; }
      const q = l.u / UNIT, lotPx = l.own / q;
      out.price += (px - lotPx) * q * l.rate;
      out.rate += px * q * (fx - l.rate);
      out.value += px * q * fx;
      out.cost += l.won;
      out.own += l.own;
      if (!out.rates.some((r) => Math.abs(r - l.rate) < 1e-9)) out.rates.push(l.rate);
      counted = true;
    }
    if (counted) out.n += 1;
  }
  if (!out.n) return { ...out, empty: true };
  out.gain = out.value - out.cost;
  out.avgRate = out.own > 0 ? out.cost / out.own : null;
  out.lotRate = out.rates.length === 1 ? out.rates[0] : null;
  return out;
}

// ---------------- KOSPI over the same money, with sales (A.5 [Q4]) ----------------
// Each lot's money buys KOSPI at the last close before its purchase date (as before); a sale sells the same fraction of
// that stock's KOSPI units at the last close before the sale date. Mine = (value now + sale money) / money put in − 1;
// KOSPI = (units still held x today's close + money from units sold) / the same money − 1. Dividends stay out of both.
// Stocks taken out (history entries) count with what was sold before they left: their unsold shares leave with their
// cost (A.3), so with their KOSPI units.
// sets: [{ recs, ctx, t, history }] · valueOf(t): today's won value of t's held shares (null: unknown).
// withFlows (track.indexSince; Jack 12-03, answer 10): the result also carries flows, how many times money went in or out after
// the comparison's start: every sale, and every purchase of a stock still in the portfolio dated after the first such purchase (a
// stock taken out without a sale adds nothing to either side). flows 0: the KOSPI side is exactly KOSPI's plain change from the
// close before that first purchase. Without withFlows the result is unchanged (no flows key), and no number depends on it.
// -> { ok: true, mine (null when a held stock's value is unknown), kospi, start, end, putIn[, flows] } | { ok: false, why }
export function kospiMirror(sets, rows, end, valueOf, closeBefore, withFlows = false) {
  let putIn = 0, now = 0, kNow = 0, kSold = 0, start = null, mineKnown = true;
  let sold = 0;                                             // sales counted (flows)
  const buyDates = [];                                      // purchase dates of the stocks still in the portfolio (flows)
  for (const { recs, ctx, t, history } of sets) {
    const L = ledgerWithEvents(recs, t, ctx);
    if (!L) continue;
    let units = 0;                                          // this stock's KOSPI units
    let held = 0;                                           // this stock's share units (to take fractions)
    let put = 0, soldMoney = 0;
    for (const e of L.events) {
      if (e.kind === 0) return { ok: false, why: "imported" };
      // a 주식배당's new shares: no money in and no KOSPI units (KOSPI pays no such shares); they count in this stock's share units, so a
      // later sale takes the same fraction of its KOSPI units as of its shares
      if (e.kind === 3) { held += e.u; continue; }
      if (e.kind === 1) {
        const won = e.won;
        if (won == null) return { ok: false, why: "cost" };
        if (!DATE.test(e.date)) return { ok: false, why: "date" };
        const s = closeBefore(rows, e.date);
        if (!s) return { ok: false, why: "start" };
        units += won / s[1];
        held += e.u;
        put += won;
        if (start == null || e.date < start) start = e.date;
        if (!history) buyDates.push(e.date);
        continue;
      }
      // a sale the count reads as 0 units after every share was sold (#184 round 2): its money, no KOSPI units
      if (!(held > EPS_U) && e.u === 0 && e.proceedsWon != null) { soldMoney += e.proceedsWon; sold += 1; continue; }
      if (!(held > EPS_U)) return { ok: false, why: "sale" };
      if (e.proceedsWon == null) return { ok: false, why: "cost" };
      if (!DATE.test(e.date)) return { ok: false, why: "date" };
      const s = closeBefore(rows, e.date);
      if (!s) return { ok: false, why: "start" };
      const frac = Math.min(1, e.u / held);
      const du = units * frac;
      kSold += du * s[1];
      units -= du;
      held -= e.u;
      soldMoney += e.proceedsWon;
      sold += 1;
    }
    if (history) {
      // what was not sold left with its cost: only the sold part's money stays in
      put = L.removedWon;
      if (put == null) return { ok: false, why: "cost" };
      if (L.removedUsdOwn > 0) return { ok: false, why: "imported" };
      units = 0;
    } else {
      const v = held > EPS_U ? valueOf(t) : 0;
      if (v == null) mineKnown = false; else now += v;
    }
    putIn += put;
    now += soldMoney;
    kNow += units * end[1];
  }
  if (!(putIn > 0)) return { ok: false, why: "cost" };
  const out = { ok: true, mine: mineKnown ? now / putIn - 1 : null, kospi: (kNow + kSold) / putIn - 1, start, end: end[0], putIn };
  if (withFlows) {
    const first = buyDates.length ? buyDates.reduce((a, d) => (d < a ? d : a)) : null;
    out.flows = sold + (first == null ? 0 : buyDates.filter((d) => d > first).length);
  }
  return out;
}
// The ledger with its events in order (purchases with their won cost, sales with their won proceeds) for kospiMirror.
function ledgerWithEvents(recs, t, ctx) {
  const L = ledger(recs, t, ctx);
  const planFx = ctx && ctx.planFx != null ? ctx.planFx : recs.planFx;
  const events = [];
  const imp = Array.isArray(recs.imported) ? recs.imported : recs.imported ? [recs.imported] : [];
  for (const r of imp) if (r && r.t === t) events.push({ kind: 0, date: r.date || "" });
  // purchases and sales with the units held.js counts them for (the ledger's own, Track 2 audit 1.1)
  for (const e of unitsOf(recs, t, ctx)) {
    const r = e.r;
    if (e.kind === 1) {
      const rate = purchaseRate(r, planFx);
      events.push({ kind: 1, date: r.date || "", u: e.u, won: rate ? r.qty * r.price * rate : null });
    } else if (e.kind === 2) {
      const rate = r.ccy === "USD" ? (pos(r.fx) ? r.fx : null) : 1;
      events.push({ kind: 2, date: r.date || "", u: 0 - e.u, proceedsWon: rate ? r.qty * r.price * rate : null });
    } else if (e.kind === 3) {
      events.push({ kind: 3, date: r.date || "", u: e.u });
    }
  }
  // a 주식배당 first on its day (it counts what was held before the day: held.js)
  const rank = (k) => (k === 3 ? -1 : k);
  events.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : rank(a.kind) - rank(b.kind)));
  return { ...L, events };
}

// ---------------- one portfolio: every stock, its history included ----------------
// The record sets of a portfolio: its own records per stock, then each history entry (A.3), with the portfolio's splits,
// createdAt and planFx. -> [{ recs, ctx, t, history: bool, entry }]
export function recordSets(deck) {
  const out = [];
  if (!deck) return out;
  const ctx = { splits: deck.splits || null, view: deck[VIEW_SPLITS] || null, sdivs: deck.sdivs || null, sview: deck[VIEW_SDIVS] || null,
    createdAt: deck.createdAt || null, planFx: deck.planFx || null };
  const own = new Set();
  for (const k of ["imported", "purchases", "sales", "divs"]) for (const r of deck[k] || []) if (r && typeof r.t === "string") own.add(r.t);
  for (const h of deck.holdings || []) if (h && typeof h.t === "string") own.add(h.t);
  for (const t of own) out.push({ recs: deck, ctx, t, history: false });
  (deck.history || []).forEach((e, i) => {
    if (!e || typeof e.t !== "string") return;
    out.push({ recs: { imported: e.imported ? [e.imported] : [], purchases: e.purchases || [], sales: e.sales || [], divs: e.divs || [] }, ctx, t: e.t, history: true, entry: i });
  });
  return out;
}

// ---------------- 내 수익 (A.5) for one portfolio ----------------
// Two owner decisions (round-1 review B, C), each one switch; Jack chose on 2026-11-13:
//   RETURNS_PARTIAL false (all or nothing per stock, with the name line ret.noAvg): a stock counts in all three rows and in
//     the money put in, or not at all (one basis for the rows and 수익률, "평균 단가를 넣은 종목 기준"). true (not chosen):
//     every part that is known counts (dividends always, every computable sale gain, the unrealized part when its cost is
//     known); 수익률 then only when no stock was counted in part (partial: true says so, the screen leaves 수익률 out).
//   RETURNS_EXACT true (exact amounts always, "18만 8,000원": app.manWon, as on the board), so the receipt and the headline
//     agree. false (not chosen; the 만원 rule, roundRows): rows in 만원 when every non-zero row is at least 1만원, else 원.
export const RETURNS_PARTIAL = false;
export const RETURNS_EXACT = true;
// q: { pxOf(t) -> today's price in the stock's currency | null, fx: today's rate, absent: Set of codes missing from today's
// data }. opts: { partial } (tests: both states of RETURNS_PARTIAL). Every stock left out (in full or in part) is named,
// never counted as 0:
//   noAvg   a lot has no 평균 단가 (an imported row without one), or a sale's gain could not be computed for that reason
//   noFx    a USD record has no rate (a purchase from before Part C, or a record dated before 2016: the existing noFx line,
//           which also says 원금 and 수익률 were not computed, so cost is null then)
//   absent  a held stock missing from today's data; noPrice a held stock in the data without a price today: both left out
//           and named on screen with the approved missing-stock line (round-1 review: never console only)
//   spl     (#186 follow-up; Jack, 2026-12-03, answer 9; only when there is one: otherwise the result is main's, key for key) a stock
//           with records that held shares over a split no filing confirms (q.spl(set) -> true for one of its record sets: spheld.js,
//           given by the screen): from that day on they count the old number of shares, so the whole stock leaves, every set of its
//           records (all or nothing per stock in either RETURNS_PARTIAL state: its sales after that day are off too, and a position
//           bought again after the day once the old one was taken out leaves with it, so the line that names it is true: #213 review),
//           named with his line (missing.spNo)
// Rows: held (가진 종목, unrealized), sold (판 종목, realized; a stock taken out keeps them, A.3), divs (받은 배당, after tax).
// cost (산 금액 전체): the won cost of every lot of the counted stocks, shares sold later included; a stock taken out counts
// with the cost its sales removed (its unsold shares left with their cost, A.3); dollar-only lots at today's rate ([Q11]).
// soldOut: sales whose gain could not be computed (the approved "수익을 계산하지 못한 판 기록 {n}건" line).
// usdOnly: a held dollar-only lot was counted at today's rate (the approved usdToday line); usdOnlySold: a counted sale took
// its gain from a dollar-only lot at the sale date's rate (the approved rec.usdOnly line).
export function returnsOf(deck, q, opts = {}) {
  const partial = typeof opts.partial === "boolean" ? opts.partial : RETURNS_PARTIAL;
  const out = { held: 0, sold: 0, divs: 0, cost: 0, n: 0, noAvg: [], noFx: [], absent: [], noPrice: [], soldOut: 0,
    heldAny: false, soldAny: false, divAny: false, usdOnly: false, usdOnlySold: false, partial: false, ledgers: [] };
  const name = (k, t) => { if (!out[k].includes(t)) out[k].push(t); };
  const sets = recordSets(deck);
  // the stocks one of whose record sets held shares over a split no filing confirms: every set of them leaves (per stock, not per set;
  // spheld.spStocks, the rule 포트폴리오's 내 포트폴리오 · 코스피 reads too)
  const splT = typeof q.spl === "function" ? spStocks(sets, q.spl) : null;
  for (const set of sets) {
    const L = ledger(set.recs, set.t, set.ctx);
    if (!set.history) out.ledgers.push(L);
    if (!L.lots.length && !L.sales.length && !L.divs.length && !L.putIn.unknown && !(L.putIn.won > 0)) continue;   // planned, never bought
    if (splT && splT.has(set.t)) { if (!out.spl) out.spl = []; name("spl", set.t); continue; }   // held over an unconfirmed split: left out, named
    const usdRate = L.ccy === "USD" ? (pos(q.fx) ? q.fx : null) : 1;
    for (const s of L.sales) if (s.gain == null) out.soldOut += 1;
    // what is known of this stock, part by part
    const lost = [];                                       // why a part is unknown: "noFx" · "noAvg" · "absent" · "noPrice"
    if (L.putIn.noRate || L.sales.some((s) => s.why === "noRate") || L.divs.some((d) => d.won == null)) lost.push("noFx");
    if (L.putIn.unknown && !L.putIn.noRate) lost.push("noAvg");
    if (L.sales.some((s) => s.gain == null && s.why !== "noRate")) lost.push("noAvg");
    let held = null, heldUsdOnly = false;
    if (!set.history && L.held > 0) {
      if (q.absent && q.absent.has(set.t)) lost.push("absent");
      else {
        const v = openValue(L, q.pxOf(set.t), q.fx);
        if (v.value == null) lost.push(L.ccy === "USD" && !pos(q.fx) ? "noFx" : "noPrice");
        else if (v.gain == null) lost.push(v.unknown === "noRate" ? "noFx" : "noAvg");
        else { held = v.gain; heldUsdOnly = v.usdOnly; }
      }
    }
    let cost = null;
    if (set.history) cost = L.removedWon == null ? null : L.removedWon + (L.removedUsdOwn > 0 ? (usdRate ? L.removedUsdOwn * usdRate : NaN) : 0);
    else cost = L.putIn.unknown ? null : L.putIn.won + (L.putIn.usdOnlyOwn > 0 ? (usdRate ? L.putIn.usdOnlyOwn * usdRate : NaN) : 0);
    if (cost != null && !isNum(cost)) { lost.push("noFx"); cost = null; }
    if (cost == null && !lost.length) lost.push("noAvg");
    for (const k of lost) name(k, set.t);
    if (lost.length && !partial) continue;                // all or nothing: the whole stock leaves (named above)
    if (lost.length) out.partial = true;
    // partial (or nothing lost): every known part counts
    if (cost != null && !lost.length) { out.cost += cost; out.n += 1; }
    if (held != null && !set.history && L.held > 0) { out.held += held; out.heldAny = true; if (heldUsdOnly) out.usdOnly = true; }
    for (const s of L.sales) if (s.gain != null) { out.sold += s.gain; out.soldAny = true; if (s.usdOnly) out.usdOnlySold = true; }
    for (const d of L.divs) if (d.won != null) { out.divs += d.won; out.divAny = true; }
  }
  if (out.noFx.length || out.partial) out.cost = null;     // 수익률 only on one basis
  return out;
}

// ---------------- rounding rows so they add up on screen (A.5) ----------------
// Round each row to the unit the screen shows (RETURNS_EXACT or opts.exact, what ships: always 원; off: 만원 when every
// non-zero row is at least 1만원, else 원), then the total is the sum of the rounded rows: the screen adds up exactly. 수익률 is never taken
// from these rounded rows (15,000원 x 3 shows as 2만원 x 3; the return is 45,000 / cost, not 60,000 / cost).
// -> { unit, rows: [rounded], total }
export function roundRows(values, opts = {}) {
  const exact = typeof opts.exact === "boolean" ? opts.exact : RETURNS_EXACT;
  const nz = values.filter((v) => isNum(v) && Math.round(v) !== 0);
  const unit = !exact && nz.length && nz.every((v) => Math.abs(v) >= 10000) ? 10000 : 1;
  // half rounds away from zero on both sides (Math.round would take −15,000 to −1만 but +15,000 to +2만)
  const rnd = (x) => Math.sign(x) * Math.round(Math.abs(x));
  const rows = values.map((v) => (isNum(v) ? rnd(v / unit) * unit : null));
  const total = rows.reduce((a, v) => a + (v || 0), 0);
  return { unit, rows: rows.map((v) => (v === 0 ? 0 : v)), total: total === 0 ? 0 : total };
}
// 수익률 of 내 수익 from the exact sums (never the rounded rows), in %, or null without the money put in.
export const returnsPct = (r) => (r && r.cost != null && r.cost > 0 ? ((r.held + r.sold + r.divs) / r.cost) * 100 : null);
