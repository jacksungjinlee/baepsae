// ================= 주식배당: whole new shares only, like a broker (12c; Jack, 2026-12-15, answer 20) =================
// Pure functions, no React, no Korean text and no imports. held.js reads this module, and so do modules that the tests bundle with main's
// held.js of 511fd6f (store.js and spheld.js: tests/test_v2_split_round.py), so the readers it needs from held.js come in as an argument
// (h: { UNIT, importedUnits, okUnits, toUnits, splitsOf, splitFactor, splitDateOf }, all exports main's held.js has too).
// Unit tests: tests/test_kr_sdiv_whole.py (run through Node).
//
// Jack, 2026-12-15 (answer 20 to the 12-15 update's question 20, verbatim): "Yes. Count whole shares only, and keep it off until it's built."
// A Korean 주식배당 is published as a row of data.json splits ([code, 배당락 day, 1 + x]) and told apart by its receipt in splitsKr.rows
// (kind "sdiv"; lots.js dataSdivs). 2.0 never reads it as a split (records × r, the 1/10,000-share count of held.js). Instead, from the
// 배당락 day D on, a record set (a portfolio's own records of the stock, or one history entry, with the portfolio's stored and data.json's
// 주식배당) holds n = floor(S × x) more whole shares, S = the shares its records held before D (every record dated before D, on D's share
// basis), the way a brokerage account credits them: the part below one share is paid in cash and is not counted. Event by event, oldest
// first, so a later 주식배당 counts the shares an earlier one added (셀트리온, 100 shares bought in 2016: 105, 107, 109, 114, 116, 118, 122,
// 128). Records stay as typed and are never rescaled for it; a purchase or a sale dated on or after D is on the new count (a purchase
// from D on does not get the new shares; a sale from D on did: the shares were held on the record date). The new shares cost nothing
// (lots.js ledger: a lot with no money), so the money put in stays and the 평균 단가 falls, as it does for a 무상증자 (whose records are
// read × r: the same money over more shares).
//
// Where the events come from (held.js sdivList): the ones a portfolio stored (deck.sdivs: [{ t, date, x }], store.js; the app stores one
// with the records that need it, as it stores a split, so the store's own check counts the new shares and a sale of them is never
// refused) and data.json's (VIEW_SDIVS: a Symbol key on an in-memory copy of the portfolio, never written; app.jsx). The same event in
// both counts once (sameSdiv: the stored one wins). A split row of the same event (the same stock, ratio 1 + x, within SAME_DAYS days) is
// never also applied as a split (held.js splitsOf drops it: isSdivSplit), so a 주식배당 can never count twice: a stored split (an older
// tab stored the row as a split, or main's code after a revert did) within SAME_DAYS days, a data.json row on the same day only (#256
// review N2: data.json's rows are told apart by their receipts, lots.js dataSdivs, so a real split near a 주식배당 still applies).
export const VIEW_SDIVS = Symbol("data.json stock dividends for the screens");
// held.js VIEW_SPLITS (data.json's splits on an in-memory copy of a portfolio; held.js re-exports it): defined here since the 무상증자 change
// below (Jack, 2026-12-16 evening, answer 1), so this module reads the 무상증자 marks on those splits without importing held.js. A held.js
// of its own (main's of 511fd6f, which tests/test_v2_split_round.py bundles beside this module) has its own symbol: this module then sees no
// mark, and that held.js reads every 무상증자 × r as it always did.
export const VIEW_SPLITS = Symbol("data.json splits for the screens");
const DAY = /^\d{4}-\d{2}-\d{2}$/;
const isNum = (x) => typeof x === "number" && Number.isFinite(x);
export const SDIV_X_MAX = 1;                 // the gate's KR_SDIV_RC_X_MAX bounds x well below this; 1 is "one new share per share held"
export const SAME_DAYS = 10;                 // held.js SAME_SPLIT_DAYS (the pipeline's same-event window, fetch_data.py SPLIT_SAME_EVENT_DAYS)
const dayNo = (d) => Date.parse(d + "T00:00:00Z") / 86400000;

// A stored or data.json 주식배당 { t, date, x }: a stock code, the 배당락 day, x = the filing's new shares per share held (0 < x ≤ 1).
export const okSdiv = (s) => !!s && typeof s === "object" && !Array.isArray(s) && typeof s.t === "string" && s.t.length > 0
  && typeof s.date === "string" && DAY.test(s.date) && Number.isFinite(dayNo(s.date)) && isNum(s.x) && s.x > 0 && s.x <= SDIV_X_MAX;
// Are a and b the same 주식배당 (the same stock and x, dated at most SAME_DAYS days apart)?
export const sameSdiv = (a, b) => !!a && !!b && a.t === b.t && Math.abs(a.x - b.x) < 1e-12 && Math.abs(dayNo(a.date) - dayNo(b.date)) <= SAME_DAYS;
// Is split s ({ t, date, r }) the same event as one of these 주식배당 (the same stock, r = 1 + x, dated at most `days` days apart: SAME_DAYS
// for a stored split, 0 for a data.json row)?
export const isSdivSplit = (list, s, days = SAME_DAYS) => !!s && isNum(s.r) && typeof s.date === "string" && (list || []).some((e) => e && e.t === s.t
  && Math.abs(1 + e.x - s.r) <= 1e-9 * Math.max(1, s.r) && Math.abs(dayNo(e.date) - dayNo(s.date)) <= days);

// ---------------- 무상증자 in whole new shares (Jack, 2026-12-16 evening, answer 1) ----------------
// Jack (verbatim): "Every 무상증자 counts whole new shares, event by event, each portfolio on its own, as #256 does for 주식배당."
// A Korean 무상증자 is published as a row of data.json splits ([code, 권리락 day, r], r = 1 + the new shares per share held) with a receipt
// of kind "bonus" in splitsKr.rows (#205); lots.js dataSdivs marks such a row { bonus: true } where it puts it on VIEW_SPLITS. A portfolio
// stores it as a split, as before (deck.splits [{ t, date, r }], never marked: storage is unchanged, so main's code, an older tab or a
// revert reads it × r exactly as before, and the store's own check, which reads stored splits only, counts at least as many shares as the
// screens). For the screens, the split of a record set that is the same event as a marked one (the stored copy, or data.json's) is not
// applied × r (held.js splitsOf drops it); it adds floor(S × (r − 1)) whole new shares from its 권리락 day instead, the same way as a
// 주식배당 (sdivAdds, event by event in date order with the 주식배당, on the share basis of the real splits and 병합, which keep × r).
// One exception, per record set and stock (#269 review B1 and S1): when the record set's own records of the stock do not read back with
// its 무상증자 in whole new shares, every 무상증자 of that stock stays × r for that record set, with the 무상증자 line it always had. A record
// set reads back when no sale takes the stock below 0 and every part-share sale dated on or after its first 무상증자 sells a part the
// whole count has on that date (held.js bonusKeep decides, through setBonusKeep below). Records saved while 2.0 read every 무상증자 × r
// can fail that (HLB's 10.5 sold, a 0.5 part sold, 11 of 한미약품's 11.487 sold); records 팔았어요 accepts now never do (records.js
// checkSale and withoutRecord check a change against the reading the records had before it, BONUS_KEEP), so a sale made now never
// changes how a 무상증자 is read.
// okSp and sameSp are held.js okSplit and sameSplit (the same tests), so bonusSplits keeps exactly the splits held.js splitsOf keeps.
const okSp = (s) => !!s && typeof s === "object" && typeof s.t === "string" && s.t.length > 0 && typeof s.date === "string" && DAY.test(s.date)
  && isNum(s.r) && s.r > 0 && s.r !== 1 && s.r <= 1000 && s.r >= 0.001;
const sameSp = (a, b) => !!a && !!b && a.t === b.t && Math.abs(a.r - b.r) < 1e-9 && Math.abs(dayNo(a.date) - dayNo(b.date)) <= SAME_DAYS;
// The exception's reader. sdiv.js may not import held.js (tests/test_v2_split_round.py bundles this module beside main's held.js of
// 511fd6f), so held.js hands its check over when it loads: keepOf(recs, list) -> Set of the stocks whose 무상증자 stay × r. Without it
// (main's held.js, which never reads the marks anyway) there is no exception.
let keepOf = null;
export const setBonusKeep = (fn) => { keepOf = typeof fn === "function" ? fn : null; };
// On a copy of a record set (Symbol keys: never stored, never in JSON):
//   BONUS_ALL   every marked 무상증자 in whole new shares, no exception (held.js reads the records this way to decide the exception);
//   BONUS_KEEP  a Set of stocks whose 무상증자 stay × r, decided on the records before a change (records.js: a sale or a deletion is
//               checked against the reading the portfolio had, so it can never switch that reading to make itself fit).
export const BONUS_ALL = Symbol("every bonus issue in whole new shares");
export const BONUS_KEEP = Symbol("the stocks whose bonus issues stay times r");
// The 무상증자 of a record set that count in whole new shares: its splits (the stored ones, then data.json's: held.js splitsOf's order and
// its one-per-event rule) that are the same event as a data.json split marked bonus, with r > 1, except a stock's that stay × r (above).
// -> [{ t, date, r }] (the split objects themselves)
export function bonusSplits(recs) {
  const view = recs && Array.isArray(recs[VIEW_SPLITS]) ? recs[VIEW_SPLITS] : [];
  const marks = view.filter((s) => okSp(s) && s.bonus === true && s.r > 1);
  if (!marks.length) return [];
  const stored = Array.isArray(recs.splits) ? recs.splits : [];
  const sd = sdivList(recs);
  const kept = [], out = [];
  for (const s of [...stored, ...view]) {
    if (!okSp(s) || kept.some((k) => (k.t === s.t && k.date === s.date) || sameSp(k, s)) || isSdivSplit(sd, s, stored.includes(s) ? SAME_DAYS : 0)) continue;
    kept.push(s);
    if (s.r > 1 && marks.some((b) => b === s || sameSp(b, s))) out.push(s);
  }
  if (!out.length || recs[BONUS_ALL]) return out;
  const keep = recs[BONUS_KEEP] instanceof Set ? recs[BONUS_KEEP] : keepOf ? keepOf(recs, out) : null;
  return keep && keep.size ? out.filter((s) => !keep.has(s.t)) : out;
}
// A 무상증자's new shares per share held: r − 1 without float noise (12 decimals: 0.04 for ×1.04, 0.0644504 for ×1.0644504).
export const bonusX = (r) => Number((r - 1).toFixed(12));
// The whole-share events of a record set, oldest first: its 주식배당 (sdivList) and its 무상증자 (bonusSplits), each { t, date, x, bonus }
// (bonus true for a 무상증자; on one day a 주식배당 first, though the pipeline never publishes both for one stock on one day).
export function wholeList(recs) {
  const out = [...sdivList(recs).map((e) => ({ ...e, bonus: false })),
    ...bonusSplits(recs).map((s) => ({ t: s.t, date: s.date, x: bonusX(s.r), bonus: true }))];
  return out.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : (a.bonus ? 1 : 0) - (b.bonus ? 1 : 0)));
}

// Every 주식배당 of a record set: the stored ones (recs.sdivs), then data.json's (recs[VIEW_SDIVS]) that are not the same event, one per
// stock and date, oldest first. -> [{ t, date, x }]
export function sdivList(recs) {
  const kept = [];
  for (const s of [...(recs && Array.isArray(recs.sdivs) ? recs.sdivs : []), ...(recs && Array.isArray(recs[VIEW_SDIVS]) ? recs[VIEW_SDIVS] : [])]) {
    if (!okSdiv(s) || kept.some((k) => (k.t === s.t && k.date === s.date) || sameSdiv(k, s))) continue;
    kept.push({ t: s.t, date: s.date, x: s.x });
  }
  return kept.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
}

// floor(S × x) whole shares, exactly: S (shares on the 배당락 day's basis) times the filing's x (up to 12 decimals), in integers when S is a
// whole number of 1/10,000 shares (always, unless a later split's factor is not whole), so 100 × 0.05 is 5, never 4.
// -> [n, part]: part true when S × x is not a whole number (a part below one share is left out: the 무상증자 line says so).
const X_SCALE = 1e12;
function wholeShares(S, x, unit) {
  if (!(S > 0) || !(x > 0)) return [0, false];
  const X = Math.round(x * X_SCALE);
  const su = Math.round(S * unit);
  if (Math.abs(S * unit - su) < 1e-6 && Number.isSafeInteger(su) && Number.isSafeInteger(X)) {
    const num = BigInt(su) * BigInt(X), den = BigInt(unit) * BigInt(X_SCALE);
    return [Number(num / den), num % den !== 0n];
  }
  const n = Math.max(0, Math.floor(S * x + 1e-9));
  return [n, S * x - n > 1e-9];
}

// The new shares the record set recs gets for stock t from each of its 주식배당 and 무상증자 (wholeList), oldest first (h: held.js's readers,
// above). A 무상증자 that h.splitsOf still applies × r (a held.js that does not read the marks: main's of 511fd6f in the tests) adds nothing
// here, so it never counts twice.
// -> [{ t, date, x, bonus (true: a 무상증자), held (S: the shares held before date, on date's share basis; 0 or less when none), n (whole
//      new shares on date's basis), part (true: S × x was not whole, the part below one share left out), u (n in units at today's share
//      basis: n × UNIT × the splits after date) }]
// A record counts before the 배당락 day when the date it counts from for splits (held.splitDateOf: its own, or an undated imported row's
// portfolio's createdAt) is before it; a record with no such date counts as typed on today's count (held.splitFactor's rule). The shares
// an earlier event added count (dated before this one: on one day each counts only what was held before the day).
export function sdivAdds(recs, t, h) {
  if (!recs) return [];
  const all = wholeList(recs).filter((e) => e.t === t);
  if (!all.length) return [];
  const sp = h.splitsOf(recs);
  const applied = (e) => (sp.get(t) || []).some((s) => s.date === e.date && Math.abs(s.r - (1 + e.x)) <= 1e-9 * Math.max(1, s.r));
  // A share count the user typed (held.js `counts`, a typed entry of sp) stands for its event: a 무상증자 inside it (held.js inCountEvent:
  // from SAME_DAYS days before its date to the later of its `at` and SAME_DAYS days after its date) adds no whole new shares, since the
  // broker app's count already holds them (the typed ratio does). A 주식배당 dated on or before the day the count was typed (`at`) adds none
  // either (#244 round C S2): the broker app's count on `at` already holds its new shares, whether its row was published before the count
  // was typed (typedRatio then reads it inside the ratio) or after (#263's rows publish after the listing day: read on top, it would count
  // twice). One dated after `at` adds its shares as usual.
  const typedCovers = (e) => (sp.get(t) || []).some((s) => s.typed && typeof s.at === "string" && DAY.test(s.at)
    && (e.bonus ? dayNo(e.date) >= dayNo(s.date) - SAME_DAYS && dayNo(e.date) <= Math.max(dayNo(s.date) + SAME_DAYS, dayNo(s.at))
      : dayNo(e.date) <= dayNo(s.at)));
  const list = all.filter((e) => !(e.bonus ? applied(e) || typedCovers(e) : typedCovers(e)));
  if (!list.length) return [];
  const recsT = [];
  const add = (l, sign, units) => {
    for (const r of Array.isArray(l) ? l : []) {
      if (!r || r.t !== t) continue;
      const u = units(r);
      if (u == null) continue;
      const d = h.splitDateOf(r, recs);
      recsT.push([d, sign * u * h.splitFactor(sp, t, d)]);
    }
  };
  add(recs.imported, 1, h.importedUnits);
  add(recs.purchases, 1, (p) => (Number.isInteger(p.qty) && p.qty > 0 && Number.isSafeInteger(p.qty * h.UNIT) ? p.qty * h.UNIT : null));
  add(recs.sales, -1, (s) => (h.okUnits(s.qty) ? h.toUnits(s.qty) : null));
  const out = [];
  for (const e of list) {
    let held = 0;
    for (const [d, x] of recsT) if (d && d < e.date) held += x;
    for (const a of out) if (a.date < e.date) held += a.u;               // the shares an earlier 주식배당 or 무상증자 added
    const f = h.splitFactor(sp, t, e.date);
    const S = Number.isFinite(held) ? held / h.UNIT / f : 0;
    const [n, part] = wholeShares(S, e.x, h.UNIT);
    out.push({ t, date: e.date, x: e.x, bonus: e.bonus, held: S, n, part, u: n * h.UNIT * f });
  }
  return out;
}

// The 주식배당 the store keeps for stock t (store.js sdivs): one of data.json's that the screens apply to t (deck[VIEW_SDIVS]) is stored as
// soon as a saved record of t (a purchase, an imported row or a sale, its history included) is dated before its 배당락 day: those records
// hold shares that day, so the count may rest on its new shares (a sale of them). Stored once: the same event stored a few days apart is
// one (sameSdiv). splitDateOf: held.js's (the date a record counts from; here, not imported, so records.js and lots.js can both call it
// whatever lots.js a test bundles with them). -> the full list to store, or null.
export function sdivsToStore(deck, t, splitDateOf) {
  const have = Array.isArray(deck && deck.sdivs) ? deck.sdivs : [];
  const view = (deck && Array.isArray(deck[VIEW_SDIVS]) ? deck[VIEW_SDIVS] : [])
    .filter((s) => s.t === t && !have.some((y) => y && ((y.t === s.t && y.date === s.date) || sameSdiv(y, s))));
  if (!view.length) return null;
  const dates = [];
  const add = (l) => { for (const r of Array.isArray(l) ? l : l ? [l] : []) if (r && r.t === t) dates.push(splitDateOf(r, deck)); };
  for (const k of ["imported", "purchases", "sales"]) add(deck[k]);
  for (const e of Array.isArray(deck.history) ? deck.history : []) if (e && e.t === t) { add(e.imported); add(e.purchases); add(e.sales); }
  const need = view.filter((s) => dates.some((d) => d && d < s.date));
  return need.length ? [...have, ...need.map((s) => ({ t: s.t, date: s.date, x: s.x }))] : null;
}

// ---------------- data.json ----------------
// data.json splitsKr.rows receipts of a 주식배당 (12c): [{ t, date, r, x }] (kind "sdiv", a Korean code, the 배당락 day, the row's ratio r > 1),
// x = the filing's 1주당 배당주식수 as the receipt carries it (its 7th cell's x, e.g. 0.0644504, or 0.03552017938 where r was rounded to
// 1.035520179) when it is the row's ratio (|1 + x − r| ≤ 1e-9 · r, the gate's own check, validate_data.kr_sdiv_receipt_ok); otherwise r − 1
// without float noise (12 decimals). Rows of another kind, or not of the receipt's shape, are left out. (splitline.js sdivRows is this.)
export function sdivReceipts(data) {
  const info = data && data.splitsKr && typeof data.splitsKr === "object" && !Array.isArray(data.splitsKr) ? data.splitsKr : null;
  const rows = info && Array.isArray(info.rows) ? info.rows : [];
  return rows.filter((x) => Array.isArray(x) && x.length >= 4 && x[3] === "sdiv" && typeof x[0] === "string" && x[0] && typeof x[1] === "string"
    && DAY.test(x[1]) && isNum(x[2]) && x[2] > 1).map((x) => {
    const c = x[6] && typeof x[6] === "object" && !Array.isArray(x[6]) ? x[6] : null;
    const filed = c && isNum(c.x) && c.x > 0 && c.x <= SDIV_X_MAX && Math.abs(1 + c.x - x[2]) <= 1e-9 * x[2] ? c.x : null;
    return { t: x[0], date: x[1], r: x[2], x: filed != null ? filed : Number((x[2] - 1).toFixed(12)) };
  });
}

// data.json splitsKr.rows receipts of a 무상증자 (#205): [{ t, date, r }] (kind "bonus", a code, the 권리락 day, r > 1). Rows of another kind,
// or not of the receipt's shape, are left out (such a row reads as a split or merge, as every row did before #205). splitline.js
// bonusRows is this; lots.js dataSdivs marks the matching rows of data.json splits with it.
export function bonusReceipts(data) {
  const info = data && data.splitsKr && typeof data.splitsKr === "object" && !Array.isArray(data.splitsKr) ? data.splitsKr : null;
  const rows = info && Array.isArray(info.rows) ? info.rows : [];
  return rows.filter((x) => Array.isArray(x) && x.length >= 4 && x[3] === "bonus" && typeof x[0] === "string" && x[0] && typeof x[1] === "string"
    && DAY.test(x[1]) && isNum(x[2]) && x[2] > 1).map((x) => ({ t: x[0], date: x[1], r: x[2] }));
}
