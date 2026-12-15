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
const X_SCALE = 1e12;
function wholeShares(S, x, unit) {
  if (!(S > 0) || !(x > 0)) return 0;
  const X = Math.round(x * X_SCALE);
  const su = Math.round(S * unit);
  if (Math.abs(S * unit - su) < 1e-6 && Number.isSafeInteger(su) && Number.isSafeInteger(X)) {
    return Number((BigInt(su) * BigInt(X)) / (BigInt(unit) * BigInt(X_SCALE)));
  }
  return Math.max(0, Math.floor(S * x + 1e-9));
}

// The new shares the record set recs gets for stock t from each of its 주식배당, oldest first (h: held.js's readers, above).
// -> [{ t, date, x, held (S: the shares held before date, on date's share basis; 0 or less when none), n (whole new shares on date's basis),
//      u (n in units at today's share basis: n × UNIT × the splits after date) }]
// A record counts before the 배당락 day when the date it counts from for splits (held.splitDateOf: its own, or an undated imported row's
// portfolio's createdAt) is before it; a record with no such date counts as typed on today's count (held.splitFactor's rule).
export function sdivAdds(recs, t, h) {
  const list = sdivList(recs).filter((e) => e.t === t);
  if (!list.length || !recs) return [];
  const sp = h.splitsOf(recs);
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
    for (const a of out) held += a.u;                                    // the shares an earlier 주식배당 added (all dated before this one)
    const f = h.splitFactor(sp, t, e.date);
    const S = Number.isFinite(held) ? held / h.UNIT / f : 0;
    const n = wholeShares(S, e.x, h.UNIT);
    out.push({ t, date: e.date, x: e.x, held: S, n, u: n * h.UNIT * f });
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
