// ================= DART 다시 읽기 전까지의 두 안내 줄 (Jack, 2026-11-08) =================
// Shared by 뱁새 2.0 (src/v2/fix.js) and the old app (src/fixnote.jsx). Pure: no React, no Korean (the words live in
// src/copy/v2.js for 2.0 and in src/fixnote.jsx for the old app; tests/test_fix_notes.py and tests/test_reread_lines.py
// check they are the same). Items 3 and 4 (the week's notice, statements not in won) are at the end of this file.
//
// 1. PER · EPS: for many group companies the pipeline divides TOTAL net income (owners + minority interests) by the share
//    count instead of the owners' share (docs/design-chat/2026-11-08-dart-gaps.md §2: LG에너지솔루션 shows EPS 345 / PER
//    977 while owners' net income was a loss). ROE, 지금 가격이 가정하는 것 (reverse DCF), 배당성향 and the old app's
//    주가 분해 use the same net income. A full DART re-read fixes it. Until corp.json says the re-read is live
//    (top-level epsBasis === "owners"), every Korean screen section that shows one of these numbers carries the line
//    "PER과 EPS는 계산 방법을 고치는 중이라 {date}에 바뀔 수 있어요." with {date} = EPS_FIX_DATE as month-day ("11월 10일").
//    After the re-read the line goes per company (epsFixNeeded: only companies whose epsIn.b is "o" or "s" lose it).
//    US stocks never get it (their figures come from SEC / Yahoo, not DART).
// 2. 이자보상배율: switched off in the pipeline for every company until the same re-read (fetch_data.py ICR_OFF, corp.json
//    flWhy.icr "off"). Wherever 재무 경고 is shown for such a company the line "이자보상배율은 계산 방법을 고치는 중이라
//    지금은 확인하지 않아요." says so. It follows flWhy.icr alone: once the pipeline turns the check back on, the field changes
//    and the line goes by itself.

// The date the re-read is planned to go live. THE ONE PLACE TO CHANGE IT (both apps read this constant).
export const EPS_FIX_DATE = "2026-11-10";
// corp.json's top-level marker the re-read writes (the pipeline builder uses the same name).
export const EPS_BASIS_OWNERS = "owners";

// true once corp.json carries the re-read marker: no PER/EPS line anywhere then. Anything else (no file, a file that
// failed to load, a missing or different value) keeps the line: a fix is never assumed.
export function epsBasisLive(corp) {
  return !!corp && typeof corp === "object" && !Array.isArray(corp) && corp.epsBasis === EPS_BASIS_OWNERS;
}

// The planned date has passed (today in KST, YYYY-MM-DD, is after EPS_FIX_DATE) and the marker is still missing: the line
// stays, and the apps warn in the console so the date gets updated (never silent).
export function epsFixLate(corp, todayIso, date = EPS_FIX_DATE) {
  return !epsBasisLive(corp) && typeof todayIso === "string" && /^\d{4}-\d{2}-\d{2}$/.test(todayIso) && todayIso > date;
}

const warned = new Set();
// Warns once per page and place. -> true when it warned (tests).
export function warnEpsFixLate(corp, todayIso, where, date = EPS_FIX_DATE) {
  if (!epsFixLate(corp, todayIso, date) || warned.has(where)) return false;
  warned.add(where);
  console.warn(`[${where}] !! The PER/EPS line still says the DART re-read goes live on ${date}, but today (KST) is ${todayIso} `
    + `and corp.json has no epsBasis "${EPS_BASIS_OWNERS}". The line stays on every Korean PER/EPS: update EPS_FIX_DATE in src/repair.js.`);
  return true;
}

// Per company (2026-11-08, coordinator relaying the data review): the re-read writes receipts corp.json epsIn { ni, b, p, sh }
// per company, b = "o" (owners' profit) · "s" (separate statements: no minority interest) · "t" (total profit on a
// consolidated statement with no owners' line). A company is fixed only when the top-level marker is there AND its
// epsIn.b is "o" or "s"; companies still on total profit ("t", or no epsIn) keep the line after the re-read too.
export const EPS_IN_FIXED = ["o", "s"];
export function epsInFixed(co) {
  return !!co && typeof co === "object" && !!co.epsIn && typeof co.epsIn === "object" && EPS_IN_FIXED.includes(co.epsIn.b);
}
// corp: corp.json · co: that company's row in it. true = the PER/EPS line shows for this company.
// Never for a company whose statements are not in won (stmtNotWon, item 4 below; readable code or not): the re-read blanks its
// EPS and the rest, it has no epsIn, and the currency line says why; the line would otherwise stay forever with a past date.
// Once the marker is live (Jack, 2026-11-08) a company the re-read left on total profit ("t") no longer gets the being-fixed
// line: one with no owners' line but minority shareholders (epsIn.b "t", how "total", nci true: fetch_data.py eps_nci) gets
// "이 회사는 지배주주 몫 순이익을 따로 공시하지 않아, PER과 EPS를 회사 전체 순이익으로 계산했어요." in the same single-company
// places instead (epsTotalNeeded); other "t" companies (no minority shareholders, or how "hybrid") and foreign issuers
// (900xxx · 950xxx, statements in a foreign currency) show neither line. Companies with no epsIn, an unknown b or a malformed
// epsIn keep the line as before. Before the marker nothing changes.
export const isForeignIssuer = (t) => typeof t === "string" && t.length === 6 && t[0] === "9";
export function epsInTotal(co) {
  return !!co && typeof co === "object" && !!co.epsIn && typeof co.epsIn === "object" && co.epsIn.b === "t";
}
// (2026-12-16, #262; Jack E1) The owners' profit check blanked this year's owners' profit and could not show that the minority
// shareholders' part of the whole company's profit is small (corp.json nioMin.ok false, fetch_data.py nio_minority): the pipeline
// blanked PER, EPS and ROE instead of computing them from the whole company's profit (no epsIn). Its line (2.0 C.fix.nioNa, the old
// app FIX_NIO_NA) says so; cards that need EPS's basis show no numbers (epsBase bad), never a whole-profit fallback.
export function nioNa(co) {
  return !!co && typeof co === "object" && !!co.nioMin && typeof co.nioMin === "object" && co.nioMin.ok === false && Array.isArray(co.nioChk);
}
export function nioNaNeeded(corp, co) {
  return epsBasisLive(corp) && !stmtNotWon(co) && !unitHeld(co) && nioNa(co);
}
// (2026-12-30, Jack's answer 4: option a with line 4a, then option b with line 4c) A company whose 사업보고서 covers under 12 months
// (data.json · corp.json perShort 1: fetch_data.py kr_short_hide, the same rule as #287's divCheck.per, no hand list). The pipeline blanked
// every figure built on that one period: PER, EPS, ROE, 매출 growth (g3) and the 수익성 score (qz) in both files, and in corp.json 매출 ·
// 영업이익 · 순이익 (rev · op · ni), the owners' profit (nio3 · nio3Hyb), EV/EBITDA · EV/매출 · P/CF (evE · evR · pcf), the reverse DCF's
// start (dcfReady false) and the 3-years-of-losses check, fired or not (fl.l3 and flRan's l3: three short periods are about 18 months,
// not three years, so the check cannot say either way; #310 review S4: an unfired one would put a 3년 연속 적자 아님 chip on a company
// whose latest 12 months were a loss). Its line (2.0 C.fix.perShort, the old app FIX_PER_SHORT: line 4c) says so once per screen where
// they would show; the cards built on them (the reverse DCF, 직접 계산해 보기, 주가는 무엇으로 움직였나, 2.0's 배당성향) are left out.
// Ratios of two figures from the same period (영업이익률, 이자보상배율) and balance-sheet figures at one date (부채비율, PBR, BPS, 유동비율,
// 자본잠식) stay.
export const perShort = (row) => !!row && typeof row === "object" && row.perShort === 1;
// The receipt of line 4a's version (#307 kept the EPS receipt aside as epsInHeld): nothing reads it since line 4c, which leaves out every card
// that used it; perShortHold drops it from a file published before line 4c.
export function epsInOf(co) {
  if (!co || typeof co !== "object") return null;
  return co.epsIn != null ? co.epsIn : null;
}
// The corp.json fields line 4c leaves out of a perShort company (fetch_data.py KR_SHORT_CORP · validate_data.py SHORT_CORP; tests check
// the three agree); rev · op · ni are three nulls and dcfReady false.
export const PER_SHORT_CORP = ["nio3", "nio3Hyb", "evE", "evR", "pcf", "epsInHeld"];
// A corp.json published before line 4c (line 4a's, #307) still carries them for a perShort company: both apps drop them as the file is
// read (data.js · v2/load.js), so every screen reads the company as the next publish writes it, and say in the console which companies.
// companies: corp.json companies, changed in place. -> the codes changed.
export function perShortHold(companies) {
  const out = [];
  for (const co of Array.isArray(companies) ? companies : []) {
    if (!perShort(co)) continue;
    let changed = false;
    for (const k of ["rev", "op", "ni"]) {
      if (Array.isArray(co[k]) && co[k].some((v) => v != null)) { co[k] = co[k].map(() => null); changed = true; }
    }
    for (const k of PER_SHORT_CORP) if (k in co) { delete co[k]; changed = true; }
    if (co.dcfReady === true) { co.dcfReady = false; changed = true; }
    if (co.fl && typeof co.fl === "object" && co.fl.l3) {
      const { l3, ...rest } = co.fl;
      if (Object.keys(rest).length) co.fl = rest; else delete co.fl;
      changed = true;
    }
    if (Array.isArray(co.flRan) && co.flRan.includes("l3")) { co.flRan = co.flRan.filter((k) => k !== "l3"); changed = true; }
    if (changed) out.push(co.t);
  }
  return out;
}
export function perShortNeeded(corp, co) {
  return epsBasisLive(corp) && !stmtNotWon(co) && !unitHeld(co) && perShort(co);
}
// After the marker: neither line's place, except through epsTotalNeeded ("t" or a foreign issuer). A nioNa company has no basis either;
// a perShort company has no PER or EPS to put either line beside (its own line instead, never the being-fixed one).
export const epsTotalSide = (co) => epsInTotal(co) || nioNa(co) || perShort(co) || (!!co && typeof co === "object" && isForeignIssuer(co.t));
export function epsFixNeeded(corp, co) {
  return !stmtNotWon(co) && !unitHeld(co) && !(epsBasisLive(corp) && (epsInFixed(co) || epsTotalSide(co)));
}
// epsIn.b "t" from a statement with no owners' line (how "total") and with minority shareholders (nci true).
export function epsTotalNci(co) {
  return epsInTotal(co) && co.epsIn.how === "total" && co.epsIn.nci === true;
}
// true = the total-profit line shows for this company (corp: corp.json on screen · co: its row).
export function epsTotalNeeded(corp, co) {
  return epsBasisLive(corp) && !stmtNotWon(co) && !unitHeld(co) && epsTotalNci(co);
}
// (2026-12-15, #262) epsIn.b "t" because the pipeline's owners' profit check (fetch_data.py nio_guard) blanked this year's owners'
// profit (how "chk"): the company did report one, but it disagreed with the same report's other numbers, so the total-profit line
// above is not true for it. Its own line (2.0: src/copy/v2.js fix.nioChk · the old app: src/fixnote.jsx FIX_NIO_CHK) waits for
// Jack's wording. While that text is null the company is like any other "t" company: no line, and the cards that need one basis
// are left out (2.0 fix.js epsBasisCardGone). Once it is set, the line shows where the total-profit line would, the same way.
export function epsChk(co) {
  return epsInTotal(co) && co.epsIn.how === "chk";
}
export function epsChkNeeded(corp, co) {
  return epsBasisLive(corp) && !stmtNotWon(co) && !unitHeld(co) && epsChk(co);
}

// The net income (억원) and share count (백만주) on which this company's EPS stands, for the report year fy − i (corp.json
// ni / nio3 are [fy, fy−1, fy−2]): i = 2 is 주가는 무엇으로 움직였나's 'then' end, i = 0 the reverse DCF's start profit.
// Both ends of a calculation must share one basis with the EPS shown (corp.json eps):
//   no epsIn (files before the re-read): eps = total net income ÷ common shares, so ni[i] ÷ shm, exactly as before
//   epsIn.b "o": owners' net income nio3[i] ÷ epsIn.sh (common + listed preferred shares, a count)
//   epsIn.b "s": ni[i] ÷ epsIn.sh (separate statements: total and owners' profit are the same)
//   신종자본증권 (v19.1f review 3): when the annual reports have owners' hybrid-capital payouts, the re-read writes nio3 as
//   the owners' profit after them, with the payouts as the receipt nio3Hyb [fy, fy−1, fy−2]. "o" already reads nio3; "s"
//   reads nio3 too when that receipt is there (ni is before the payouts: a mixed basis), and a year nio3 lacks is then
//   missing (never ni). The receipt decides, not epsIn.hyb (that one can come from the latest four quarters alone, when
//   the pipeline writes no hybrid-net nio3: a leftover nio3 there is not on EPS's basis, e.g. 예림당 ni[2] 181.2 vs nio3[2]
//   90.1). Fresh-eyes review of the re-read lines, 2026-11-08.
//   A year missing on that basis (ni null) is just missing data: the cards say what they always say (자료가 없어요 · no
//   card), as for a file before the re-read (review of PR #89: 13 companies with a 3-year return miss ni[2] today).
//   epsIn.b "t", any other value, or no share count: { bad: true } — the card shows no numbers, only the PER/EPS line
//   (never a mixed basis, never a guess).
// -> { basis: "today" | "o" | "s", ni, sharesM } (ni null = that year is missing) | { bad: true } | null
const finite = (v) => (typeof v === "number" && Number.isFinite(v) ? v : null);
// The yearly profit series EPS stands on, after the re-read: "o", or "s" with the hybrid receipt nio3Hyb -> nio3; "s" -> ni.
// e: corp.json epsIn (b "o" or "s"). Shared by epsBase and 2.0's 배당성향 (company.js payout).
export function epsNiSeries(co, e) {
  return e.b === "o" || (e.b === "s" && Array.isArray(co.nio3Hyb)) ? co.nio3 : co.ni;
}
export function epsBase(co, i) {
  if (!co || typeof co !== "object") return null;
  if (nioNa(co)) return { bad: true };       // PER · EPS · ROE blanked by the owners' profit check: never ni ÷ shm in their place
  if (perShort(co)) return { bad: true };    // line 4c: one 사업보고서 covers under 12 months, so no profit of that period stands in
  const at = (arr) => (Array.isArray(arr) ? finite(arr[i]) : null);
  const e = epsInOf(co);
  if (e == null) return { basis: "today", ni: at(co.ni), sharesM: finite(co.shm) };
  if (typeof e !== "object" || !(finite(e.sh) > 0) || !EPS_IN_FIXED.includes(e.b)) return { bad: true };
  return { basis: e.b, ni: at(epsNiSeries(co, e)), sharesM: e.sh / 1e6 };
}

// (2026-12-16, #262; Jack E2) The report year fy − i whose owners' profit the owners' profit check blanked (corp.json nioChk), when
// EPS stands on the owners' profit (epsIn.b "o": its yearly series is nio3) and that year's nio3 is blank — the reason a card that
// needs that year shows no numbers. null otherwise (another reason, or EPS on another basis).
export function nioYear(co, i) {
  if (!co || typeof co !== "object" || !Array.isArray(co.nioChk) || finite(co.fy) == null) return null;
  const y = co.fy - i;
  const e = epsInOf(co);
  if (!co.nioChk.includes(y) || !e || typeof e !== "object" || e.b !== "o") return null;
  return Array.isArray(co.nio3) && finite(co.nio3[i]) == null ? y : null;
}

// The period behind a per-share figure, for its label ("최근 4개 분기" or "사업보고서"). in: corp.json epsIn or bpsIn. When
// the re-read wrote one with p, p decides ("fy" = the 사업보고서; "ttm" = the latest four quarters to this company's bq, which
// is what the DART re-read writes for epsIn and bpsIn; "YYYY.QQ" = the latest four quarters to that quarter);
// otherwise corp.json bq (the TTM quarter, as before) or the 사업보고서. -> { fy: true } | { y, q } | null (a p that
// cannot be read, or "ttm" without a readable bq: no label rather than a wrong one).
const Q_RX = /^(\d{4})\.([1-4])Q$/;
function periodOf(p, bq) {
  if (p === "fy") return { fy: true };
  const q = p === "ttm" ? bq : p;
  const m = typeof q === "string" ? Q_RX.exec(q) : null;
  return m ? { y: Number(m[1]), q: Number(m[2]) } : null;
}
export function periodFrom(co, key) {
  if (!co || typeof co !== "object") return null;
  const r = co[key];
  if (r && typeof r === "object" && r.p != null) return periodOf(r.p, co.bq);
  const m = typeof co.bq === "string" ? Q_RX.exec(co.bq) : null;
  return m ? { y: Number(m[1]), q: Number(m[2]) } : { fy: true };
}
export const epsPeriod = (co) => periodFrom(co, "epsIn");
export const bpsPeriod = (co) => periodFrom(co, "bpsIn");
// (2027-01-02) A quarter label ("{y}년 {q}분기까지 …", co.value.basisQ · co.earn.decomp basisQ) reads co.bq as a calendar quarter. DART
// numbers the quarterly reports of a company whose year does not end in December by its own fiscal year: a March year end's
// "2026.2Q" is the half to 2026-09, a June year end's "2026.3Q" the quarter to 2026-03. true when the record of 사업보고서 period
// ends (krPerEnds(data.json).map) says this company has a year end that is not December: the quarter label is not shown for it
// (no label rather than a wrong one). false when every one of its ends is December, and when the record cannot tell (no record,
// the company not in it): the label is as before there. The 사업보고서 label ("{fy}년 사업보고서") is true for any year end.
export function notDecEnd(co, ends) {
  if (!co || typeof co !== "object" || !ends || typeof ends.get !== "function") return false;
  const own = ends.get(co.t) || [];
  return own.some((x) => typeof x === "string" && x.slice(5) !== "12");
}

// ================= Line 5: the period behind each of PER · EPS, ROE and PBR (Jack, 2026-12-30, answer 5a) =================
// "PER과 EPS는 최근 4개 분기 이익, ROE는 {fy}년 사업보고서, PBR은 {y}년 {q}분기 말 순자산으로 계산했어요." and its short forms
// ("{fy}년" · "{y}년 {q}분기 말"), only where they are true for that Korean company (Jack: "Line 5 must be true for each stock. If a
// company's latest quarter differs, show its own quarter." and "If a line isn't true for a case, don't show it there"). The words are in
// src/copy/v2.js (co.period) and src/fixnote.jsx (FIX_PERIOD_*); this part is pure.
// What the pipeline writes (fetch_data.py fill_multiples · eps_source · bps_source · roe_source):
//   epsIn.p "ttm": EPS, and PER = price ÷ that EPS, from the latest four quarters to the company's bq
//   bpsIn.p "ttm": BPS, and PBR = price ÷ that BPS, from the equity on bq's balance sheet
//   roeIn.p "fy", or no roeIn (the 사업보고서's total net income ÷ total equity, as before the re-read): ROE from the fy 사업보고서
// The calendar year and quarter are only known for a December year end: DART names the reports of a March or June year end by a year
// and quarter that are not the calendar's (on the 2026-12-29 data a June year end's bq "2026.3Q" is the quarter to 31 March 2026, a
// March year end's "2026.2Q" the one to 30 September 2026). data.json divCheck.per.ends (#287's short-fiscal-period record: the period
// end "YYYY.MM" of every 사업보고서 filed since its `since`) says which year end a company has: line 5 needs `${fy}.12` among its own
// ends and no other month.

const END_RX = /^\d{4}\.(0[1-9]|1[0-2])$/;
// data.json -> { map: Map(code -> [its 사업보고서 period ends]) | null, why: null | "none" | "notReady" | "shape" }. Unusable (map null):
// no record, a record not ready (it has not read back far enough, fetch_data.kr_per_ready), or one in a shape this cannot read (one bad
// end or code makes the whole record unusable rather than half-read). Line 5 then shows nowhere and the caller says why in the console.
export function krPerEnds(d) {
  const dc = d && typeof d === "object" && !Array.isArray(d) && d.divCheck && typeof d.divCheck === "object" ? d.divCheck : null;
  const r = dc ? dc.per : null;
  if (r == null) return { map: null, why: "none" };
  if (typeof r !== "object" || r.ready !== true) return { map: null, why: "notReady" };
  const ends = r.ends;
  if (!ends || typeof ends !== "object" || Array.isArray(ends)) return { map: null, why: "shape" };
  const map = new Map();
  for (const [e, codes] of Object.entries(ends)) {
    if (!END_RX.test(e) || !Array.isArray(codes) || !codes.every((t) => typeof t === "string")) return { map: null, why: "shape" };
    for (const t of codes) { if (!map.has(t)) map.set(t, []); map.get(t).push(e); }
  }
  return { map, why: null };
}

// The periods for one Korean company. co: its corp.json row · ends: krPerEnds(data.json).map, from the same publish as co (the caller
// checks the two files' publishedAt). -> { fy, y, q } when line 5 is true for it (PER · EPS from the four quarters to y.q, ROE from the
// fy 사업보고서, PBR from the equity at the end of y.q, a December year end), else { why } with the first reason it is not:
//   noCo no corp.json row · cur statements not in won (stmtNotWon) · unit held for the unit check (unitHeld) · nioNa PER · EPS · ROE
//   blanked by the owners' profit check · noFy no 사업보고서 year · noQ no quarter (bq) · qOdd a quarter that is not one of the four after
//   the fy year end · bqLag a newer quarterly report is on DART but the numbers do not use it (corp.json bqLag, fetch_data.py
//   q_lag_mark since #311: the "latest four quarters" and the quarter named would not be the latest) · eps EPS not from the latest
//   four quarters (epsIn.p "fy", none, or another value) · bps PBR not from the latest quarter's equity · roe ROE not from the
//   사업보고서 · noRecord no usable 사업보고서 record (ends null) · notDec a year end that is not December · fyEnd no December fy
//   사업보고서 in the record (its year end cannot be confirmed)
// Whether each number is shown is the caller's question (a blank PER, a ROE that is "–"): see krPeriodsShown.
export function krPeriods(co, ends) {
  if (!co || typeof co !== "object") return { why: "noCo" };
  if (stmtNotWon(co)) return { why: "cur" };
  if (unitHeld(co)) return { why: "unit" };
  if (nioNa(co)) return { why: "nioNa" };
  const fy = co.fy;
  if (!Number.isInteger(fy)) return { why: "noFy" };
  const m = typeof co.bq === "string" ? Q_RX.exec(co.bq) : null;
  if (!m) return { why: "noQ" };
  const y = Number(m[1]), q = Number(m[2]);
  if (!((y === fy + 1 && q <= 3) || (y === fy && q === 4))) return { why: "qOdd" };
  // Review S1 of #308 (2026-12-30): a company whose newer quarterly report is filed but unused (wrong number 10, corp.json bqLag = that
  // quarter, e.g. "2026.3Q") gets no line 5 and no short form anywhere, and counts as "periods not the same" on a map or a table
  if (co.bqLag) return { why: "bqLag" };
  const e = co.epsIn, b = co.bpsIn, r = co.roeIn;
  if (!e || typeof e !== "object" || e.p !== "ttm") return { why: "eps" };
  if (!b || typeof b !== "object" || b.p !== "ttm") return { why: "bps" };
  if (r != null && (typeof r !== "object" || r.p !== "fy")) return { why: "roe" };
  if (!ends || typeof ends.get !== "function") return { why: "noRecord" };
  const own = ends.get(co.t) || [];
  if (own.some((x) => x.slice(5) !== "12")) return { why: "notDec" };
  if (!own.includes(fy + ".12")) return { why: "fyEnd" };
  return { fy, y, q };
}

// Line 5 in full where PER, PBR and ROE are shown together: the periods, only when each of the three is a number on the screen (a blank
// PER of a loss, a ROE left "–": the line would name a figure that is not there). nums: { per, pbr, roe } as shown. -> periods | { why }
// (why "shown" for a missing number).
export function krPeriodsShown(co, ends, nums) {
  const p = krPeriods(co, ends);
  if (p.why) return p;
  const fin = (v) => typeof v === "number" && Number.isFinite(v);
  return nums && fin(nums.per) && fin(nums.pbr) && fin(nums.roe) ? p : { why: "shown" };
}

// One period for several companies shown together (a table, a map): the same { fy, y, q } for every one of them, else null.
// list: periods (krPeriods / krPeriodsShown results).
export function samePeriods(list) {
  if (!Array.isArray(list) || !list.length) return null;
  const a = list[0];
  if (!a || a.why) return null;
  return list.every((p) => p && !p.why && p.fy === a.fy && p.y === a.y && p.q === a.q) ? { fy: a.fy, y: a.y, q: a.q } : null;
}

// The 이자보상배율 check is switched off for this company (corp.json flWhy.icr "off"; financial companies never carry it).
// Not for a company whose statements are not in won (stmtNotWon): no signal is computed for it at all, and the currency line
// says why.
export function icrOff(co) {
  return !!co && typeof co === "object" && !!co.flWhy && typeof co.flWhy === "object" && co.flWhy.icr === "off" && !stmtNotWon(co) && !unitHeld(co);
}

// ================= After the re-read: the week's notice and statements not in won (Jack, 2026-11-08) =================
// 3. For a week from the re-read, 2.0's 홈 and 포트폴리오 carry one notice "{date}부터 EPS와 ROE를 지배주주 몫으로 계산해요.
//    일부 규칙의 결과가 바뀔 수 있어요." ({date} = EPS_FIX_DATE as month-day): only while the corp.json on screen carries
//    epsBasis "owners" AND today (KST, YYYY-MM-DD) is from EPS_FIX_DATE to before EPS_FIX_DATE + EPS_NOTICE_DAYS. Before the
//    marker there is nothing to announce (the per-company line above says it); before the date it names it would read
//    wrong ("11월 10일부터" on the 9th), and from EPS_FIX_DATE + 7 days it goes by itself.
// 4. The re-read blanks the statement amounts (매출 · 영업이익 · 순이익 · 자본, PER · PBR · EPS · BPS and their receipts) of a
//    Korean company whose DART statements are not in won, and writes that currency in corp.json stmtCur ("USD"; absent
//    otherwise; validate_data.py lets through only a three-letter code other than KRW). Where those numbers would be, both
//    apps say "이 회사는 재무제표를 원화가 아닌 {currency}로 공시해서, 실적 숫자는 아직 보여 드리지 않아요." with the code as written.
export const EPS_NOTICE_DAYS = 7;
const ISO_RX = /^(\d{4})-(\d{2})-(\d{2})$/;
// "YYYY-MM-DD" + n calendar days -> "YYYY-MM-DD" (a date, not a time: no time zone involved). null for a date that does
// not exist ("2026-02-30") or anything else.
export function isoPlusDays(iso, n) {
  const m = typeof iso === "string" ? ISO_RX.exec(iso) : null;
  if (!m || !Number.isInteger(n)) return null;
  const y = Number(m[1]), mo = Number(m[2]) - 1, d = Number(m[3]);
  const at = new Date(Date.UTC(y, mo, d));
  if (at.getUTCFullYear() !== y || at.getUTCMonth() !== mo || at.getUTCDate() !== d) return null;
  return new Date(Date.UTC(y, mo, d + n)).toISOString().slice(0, 10);
}
// corp: the corp.json on screen · todayIso: today in KST. true = the week's notice shows.
export function epsNoticeOn(corp, todayIso, date = EPS_FIX_DATE) {
  const end = isoPlusDays(date, EPS_NOTICE_DAYS);
  return epsBasisLive(corp) && !!end && typeof todayIso === "string" && ISO_RX.test(todayIso) && todayIso >= date && todayIso < end;
}

// The currency of this company's statements when it is not won (corp.json stmtCur), exactly as written: "USD". null when
// the field is absent, or holds anything but a three-letter upper-case code other than KRW and XXX (no line with an odd
// slot; warnStmtCur says so in the console).
// "XXX" (ISO 4217 'no currency') is what the pipeline writes for a currency name it cannot read (fetch_data.py
// norm_currency): unreadable here too, never "원화가 아닌 XXX로".
const CUR_RX = /^[A-Z]{3}$/;
const CUR_NOT = ["KRW", "XXX"];
export function stmtCurOf(co) {
  const c = co && typeof co === "object" ? co.stmtCur : null;
  return typeof c === "string" && CUR_RX.test(c) && !CUR_NOT.includes(c) ? c : null;
}
// The statements are not in won: corp.json stmtCur is there and is not "KRW", readable or not ("XXX" too). This decides
// everything hidden for such a company (empty parts, untrue reasons, the two being-fixed lines); stmtCurOf only decides
// whether the currency line can be printed (fresh-eyes review, 2026-11-08: an unreadable code must not switch the hiding off).
export function stmtNotWon(co) {
  return !!co && typeof co === "object" && co.stmtCur != null && co.stmtCur !== "KRW";
}
const warnedCur = new Set();
// A stmtCur that cannot be shown: warns once per page, place and company. -> true when it warned (tests).
export function warnStmtCur(co, where) {
  if (!co || typeof co !== "object" || co.stmtCur == null || stmtCurOf(co)) return false;
  const k = where + "|" + co.t;
  if (warnedCur.has(k)) return false;
  warnedCur.add(k);
  console.warn(`[${where}] !! ${co.t}: corp.json stmtCur ${JSON.stringify(co.stmtCur)} is not a currency code the line can show (three `
    + "capital letters, not KRW, not XXX = unreadable): no currency line, so its blank statement amounts show with no reason on screen.");
  return true;
}

// ================= 5. 공시 단위 확인 (Jack, 2026-11-13) =================
// Some filings are read in the wrong unit: the 2026 반기보고서 of 진코스텍 and 디와이에이 head their statements "(단위 : 천원)" over
// numbers that are in 원, so DART holds every amount 1,000 times too large (PER and PBR came out 0.0). The pipeline
// (fetch_data.py unit_guard) checks every Korean company on every run and, for one that fails, blanks every number built on its
// statements (PER · PBR · EPS · BPS · ROE · 부채비율 · 영업이익률 · 매출 증가율 · the 3-year amounts · equity · EV multiples · receipts ·
// 재무 경고, and the 가치 · 퀄리티 scores) and marks it with unitChk, a list of reasons ("bs" assets ≠ liabilities + equity ·
// "scale" a quarterly report's balance sheet 100 times or more off the 사업보고서 · "is" / "cf" its previous-period income or
// cash-flow column 100 times or more off last year's same-quarter report · "eps" profit ÷ shares 300 times or more off the report's
// own 기본주당이익 · "cap" 자본금 ÷ 액면가 300 times or more off the share count; eps and cap only for statements in won), in
// data.json and corp.json. Dividends stay (a separate table). Such a company shows the unit line, never the currency line too
// (review #118 N7: a company with both stmtCur and unitChk).
// Where those numbers would be, both apps say "공시 자료의 단위를 확인하고 있어서 이 숫자를 잠시 비워 두었어요." once per section
// (2.0: src/copy/v2.js co.unitChk; the old app: src/fixnote.jsx FIX_UNIT). Such a company never gets the being-fixed, total-profit
// or 이자보상배율 lines above: the numbers they would explain are not shown. row: a data.json stock or a corp.json company.
export function unitHeld(row) {
  return !!row && typeof row === "object" && Array.isArray(row.unitChk) && row.unitChk.length > 0;
}

// ================= 6. 과거 주가 기록 오류 (Jack, 2026-11-14) =================
// Some Korean stocks' daily price history (Naver's adjusted series) still has a one-day move the daily limit cannot explain
// (±30%; KONEX ±15%): usually a capital reduction Naver did not rescale, a re-listing after a halt, or one bad bar (data.json
// krSeries.jump, e.g. 에이프로젠 +1,446% on 2026-05-08). Every number built on that history would be wrong, so the pipeline
// (fetch_data.py mark_px_bad) blanks them for each stock it names that day (52주 최고 · 최저, 변동성, 베타 with its band,
// 알파, 1 · 3개월 · 3년 · 1년 수익률, 샤프, 최대 낙폭, 상승 월 비율, and the 추세 · 저변동 scores; the ranks are made without the
// stock) and marks it with pxBad, the date of its latest such move (data.json and corp.json). Where those numbers would be,
// both apps say "과거 주가 기록 일부에 오류가 있어서 52주 범위와 출렁임·위험 숫자는 비워 두었어요." once per screen (2.0:
// src/copy/v2.js co.pxBad; the old app: src/fixnote.jsx FIX_PX_BAD). Repairing the history is a later PR: the mark then goes
// by itself. row: a data.json stock or a corp.json company. A mark that is not a non-empty string is no mark (the gate fails it).
export function pxBad(row) {
  return !!row && typeof row === "object" && typeof row.pxBad === "string" && row.pxBad.length > 0;
}
// 2026-11-14 evening (Jack: "hide only the numbers whose calculation window includes the bad day"): the pipeline blanks only the
// fields whose window holds the bad day and lists them in pxBadF (validate_data.py PX_BAD_WIN: the whole-series fields always; hi ·
// lo · mom · mz when the day is in the last 252 bars; r3 in the last 64; r1 in the last 22). The same list as validate_data.py
// PX_BAD_DATA (tests/test_px_bad_app.py checks). A mark without a readable list counts as everything blanked (never assume a
// number is good).
export const PX_BAD_ALL = ["hi", "lo", "vol", "beta", "betaSE", "betaN", "al", "r1", "r3", "r36", "mom", "sh", "mdd", "hit", "mz", "lz"];
export function pxBadFields(row) {
  if (!pxBad(row)) return [];
  const f = row.pxBadF;
  return Array.isArray(f) && f.every((k) => typeof k === "string") ? f : PX_BAD_ALL;
}
export const pxBadHides = (row, k) => pxBadFields(row).includes(k);
// The full line ("…52주 범위와 출렁임·위험 숫자는 비워 두었어요.") where the 52주 range is blanked too: the whole-series numbers (출렁임,
// 베타, 낙폭, 3년 수익률) always are, so then every number of Jack's list on the company screens is blank. Otherwise (a bad day over
// 252 bars back) each blanked number gets the short line ("…이 숫자는 비워 두었어요.") in its own place.
export const pxBadFull = (row) => pxBadHides(row, "hi");

// ================= 7. 달러 아닌 재무제표 회사의 회사 합계 숫자 (#181, Jack 2026-11-13 · switch-on yes 2026-11-27 · line 2026-12-03) ======
// With the pipeline's switch validate_data.US_FCUR_TOT_ON on (it is, since 2026-12-03), a US-listed company whose statements are not in
// dollars (data.json fcur) can carry PER, PBR and 배당수익률 again: computed from whole-company totals (market value ÷ net income ·
// equity, both converted at the exchange rate of the US close; the yield is Yahoo's, checked against the dividends actually paid),
// listed in its fcurTot mark, with the 가치 score vz from that PBR. Those PER · PBR are converted numbers, so they need their own line
// ("재무제표가 {currency} 기준이라 {md} 환율을 적용해 미국 달러로 바꿔 계산했어요." — 2.0 co.fcurTot, Jack 2026-12-03, answer 6). A screen
// that cannot say that line must not show the numbers either (CLAUDE.md: every adjusted number says what happened and why), so:
// - the old app (예전 뱁새) always reads such a stock as #114 left it ("–", as it shows today): it has no place for the line;
// - 2.0 does the same while the line's copy is missing (src/v2/load.js resolveLoad).
// fcurTotStrip removes the marked numbers (and vz when the PBR was one) from each stock in place -> the tickers it changed.
// keep(s) (2.0, #181 review round 1 nit): true for a stock whose line can be said (the words, its currency's Korean name and the US close
// date are there); such a stock keeps its numbers. Default: none (the old app).
export const FCUR_TOT_FIELDS = ["per", "pbr", "dy"];
export function fcurTotStrip(stocks, keep = () => false) {
  const out = [];
  for (const s of Array.isArray(stocks) ? stocks : []) {
    if (!s || typeof s !== "object" || s.fcurTot === undefined || keep(s)) continue;
    const marks = Array.isArray(s.fcurTot) ? s.fcurTot.filter((k) => FCUR_TOT_FIELDS.includes(k)) : FCUR_TOT_FIELDS;
    for (const k of marks) delete s[k];
    if (!Array.isArray(s.fcurTot) || marks.includes("pbr")) delete s.vz;
    delete s.fcurTot;
    out.push(s.t);
  }
  return out;
}
// ================= 7. 공시로 확인하지 못한 분할 (Jack, 2026-11-27, answer 11) =================
// A Korean stock whose listed share count changed by exactly n:1 or 1:n on a day its KRX base price moved by that ratio too, with no DART
// decision that confirms it (data.json splitsKr.nofile; not a must-have stock: those stop the publish). The pipeline (fetch_data.py
// mark_split_nofile) blanks the same numbers as for pxBad, by the same calculation windows, and marks the stock spNo (the date) with
// spNoF (the blanked fields), in data.json and corp.json. 2.0 says Jack's line "주식 수가 크게 바뀌었는데 공시로 확인하지 못해서 이 숫자는 비워
// 두었어요." (no comma since Jack, 2026-12-03, answer 9) in the places the pxBad lines go (src/v2/fix.js spNoFor · src/v2/fixnote.jsx), and
// in place of the value and gain of a holding bought before that day (src/v2/spheld.js); the old app shows "–" only (no line). A mark
// that is not a non-empty string is no mark; one without a readable list counts as everything blanked.
export function spNo(row) {
  return !!row && typeof row === "object" && typeof row.spNo === "string" && row.spNo.length > 0;
}
export function spNoFields(row) {
  if (!spNo(row)) return [];
  const f = row.spNoF;
  return Array.isArray(f) && f.every((k) => typeof k === "string") ? f : PX_BAD_ALL;
}
export const spNoHides = (row, k) => spNoFields(row).includes(k);
export const spNoFull = (row) => spNoHides(row, "hi");

// ================= 8. 과거 주가 병합 보정 (#182, switch on 2026-12-08) =================
// Naver's adjusted daily series left some old share-count events unadjusted (merges, capital reductions, splits, a bonus issue: the
// stocks of fetch_data.py KR_PX_REPAIRS, each ratio confirmed from two sources). With the pipeline's switch KR_PX_REPAIR_ON on, 뱁새
// multiplies the bars before each such event by that ratio, so those stocks leave krSeries.jump and their 52주 range, 출렁임, 베타 and
// returns come back, built on a repaired history. Every such number says so (CLAUDE.md: every adjusted number says what happened and
// why): the pipeline marks the stock pxAdj, its events today ([[date, kind]...], date order; kind merge · split · bonus), with pxAdjF,
// the fields whose calculation window holds a repaired bar (the whole-series ones always; the 52주 · 1년 · 3개월 · 1개월 ones only when
// the event is inside that window), in data.json and corp.json (fetch_data.py mark_px_adj · build_corp). A screen that shows one of
// those fields for the stock says one line per kind of event, once (2.0: src/copy/v2.js co.pxAdj via src/v2/fix.js pxAdjFor; the old
// app: src/fixnote.jsx FIX_PX_ADJ_SHARE · FIX_PX_ADJ_BONUS). Never for other stocks, US stocks or the English screens (no English line).
// An event that cannot be read is left out (a line needs its date: never a line with an empty slot; the gate warns about the shape);
// a field list that cannot be read counts as every field (never assume a number is not repaired).
export const PX_ADJ_KINDS = ["merge", "split", "bonus"];
const PX_ADJ_DAY = /^\d{4}-\d{2}-\d{2}$/;
export function pxAdjEvents(row) {
  const ev = row && typeof row === "object" && Array.isArray(row.pxAdj) ? row.pxAdj : [];
  return ev.filter((e) => Array.isArray(e) && e.length === 2 && typeof e[0] === "string" && PX_ADJ_DAY.test(e[0]) && PX_ADJ_KINDS.includes(e[1]))
    .map(([d, k]) => ({ d, k })).sort((a, b) => (a.d < b.d ? -1 : a.d > b.d ? 1 : 0));
}
export const pxAdj = (row) => pxAdjEvents(row).length > 0;
export function pxAdjFields(row) {
  if (!pxAdj(row)) return [];
  const f = row.pxAdjF;
  return Array.isArray(f) && f.every((k) => typeof k === "string") ? f : PX_BAD_ALL;
}
// true when row shows a number (a finite value) of one of keys that rests on the repaired history. keys: the fields that screen shows
// (default: all of them). A number blanked for another reason (pxBad, spNo: null in the files) is not shown, so it needs no line.
export function pxAdjShows(row, keys = PX_BAD_ALL) {
  const f = pxAdjFields(row);
  return f.length > 0 && keys.some((k) => f.includes(k) && typeof row[k] === "number" && Number.isFinite(row[k]));
}
// The lines a screen says, in date order: one per kind of event — "share" (a merge, capital reduction or split: the share count
// changed) and "bonus" (a bonus issue: the price basis changed) — each with that kind's latest date. Two events of one kind (012170:
// merges on 2025-03-06 and 2026-08-28) make one line with the later date: every price before it was recalculated on today's one-share
// basis (the earlier ones twice), so the line is true of them all, and one line per kind keeps it once per screen.
// -> [{ kind: "share" | "bonus", date: "YYYY-MM-DD" }]
export function pxAdjLines(row) {
  const last = {};
  for (const { d, k } of pxAdjEvents(row)) {
    const kind = k === "bonus" ? "bonus" : "share";
    if (!last[kind] || d > last[kind]) last[kind] = d;
  }
  return Object.entries(last).map(([kind, date]) => ({ kind, date })).sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
}
// #224 review round 1, B1 (2026-12-08): a repaired number never shows without its line. Only some screens say the line: 2.0's company
// page (every tab) and 두 종목 비교; the old app's 기업분석, 기업 비교 and an opened 종목 고르기 row on the Korean screen. Every other screen
// (2.0 홈, 내 기준으로 찾기, 종목 순위 on 종목 and 오늘, 만들기 with its pick cards and 추세 · 저변동 기준, 매수 계획, 포트폴리오's risk
// numbers; the old app's 시장 지도, 조건 검색, the search card, collapsed 종목 고르기 rows, 내 포트폴리오 진단; every English screen) reads a
// marked stock exactly as it read it while the stock was marked pxBad (before the switch-on): the repaired fields blank ("–"), the stock
// out of the 추세 · 저변동 lists, the ranks and the risk sums, with that screen's own behaviour for a blank and no new line. So each app
// takes the repaired values out of its rows once, where it loads them (pxAdjHold), and keeps them on the row (pxAdjV) only when a screen
// can say the line for it; a screen that says the line reads the row back with them (pxAdjFull). A mark that cannot be read (an event
// without a readable date and kind, a field list that is not a list of known field names) keeps nothing aside: those numbers show
// nowhere, because no line could be said beside them.
export const pxAdjMarked = (row) => !!row && typeof row === "object" && row.pxAdj != null && !(Array.isArray(row.pxAdj) && row.pxAdj.length === 0);
// a field list the app can read: a non-empty list of names, every one of them a field the repair can touch (PX_BAD_ALL, the gate's
// PX_BAD_DATA). #224 review round 2: a list with any other name (["price", …]) is a malformed mark, so it never takes a price or any
// other field out of a row.
const pxAdjFieldsOk = (f) => Array.isArray(f) && f.length > 0 && f.every((k) => typeof k === "string" && PX_BAD_ALL.includes(k));
// the fields to take out of a marked row: its pxAdjF when the app can read it, else every repairable field (never assume a number is
// not repaired). Always a part of PX_BAD_ALL.
export function pxAdjHeld(row) {
  const f = row && typeof row === "object" ? row.pxAdjF : null;
  return pxAdjFieldsOk(f) ? f : PX_BAD_ALL;
}
// true when a line can be said from this mark: every event readable and a field list the app can read (pxAdjFieldsOk)
export function pxAdjReadable(row) {
  if (!pxAdjMarked(row) || !Array.isArray(row.pxAdj)) return false;
  return pxAdjEvents(row).length === row.pxAdj.length && pxAdjFieldsOk(row.pxAdjF);
}
// rows: data.json stocks or corp.json companies (changed in place: the held fields are deleted, as the pipeline leaves a pxBad field out).
// keep(row, mark): true when a screen can say the line for it (its values then wait in row.pxAdjV for pxAdjFull). markOf(row): the row
// whose mark counts (default: itself; 2.0 falls back to the corp.json mark, as its line does). Calling it again on the same rows changes
// nothing. -> { held: [codes], kept: [codes] } (the caller says the counts in the console).
export function pxAdjHold(rows, keep = () => false, markOf = (r) => r) {
  const held = [], kept = [];
  for (const row of Array.isArray(rows) ? rows : []) {
    if (!row || typeof row !== "object") continue;
    const m = markOf(row);
    if (!pxAdjMarked(m)) continue;
    const v = row.pxAdjV && typeof row.pxAdjV === "object" ? { ...row.pxAdjV } : {};
    for (const k of pxAdjHeld(m)) {
      if (row[k] != null) v[k] = row[k];
      delete row[k];
    }
    if (keep(row, m) && Object.keys(v).length) { row.pxAdjV = v; kept.push(row.t); } else delete row.pxAdjV;
    held.push(row.t);
  }
  return { held, kept };
}
// The row with its repaired values back, for a screen that says the line beside them (the same object for one row each time, so a
// screen's memos keep working). A row with nothing set aside: the row itself.
const pxAdjFullMemo = new WeakMap();
export function pxAdjFull(row) {
  if (!row || typeof row !== "object" || !row.pxAdjV || typeof row.pxAdjV !== "object") return row;
  let f = pxAdjFullMemo.get(row);
  if (!f) { f = { ...row, ...row.pxAdjV }; pxAdjFullMemo.set(row, f); }
  return f;
}

// ================= ETF and fund PBR (Jack, 2026-11-27, answer 12: "Yes, hide them") =================
// A fund has no book value in the company sense, so Yahoo's fund-level PBR (SPY 1.70 against a real P/B of about 5) and the 가치 score
// vz made from it are never shown, in either app. The pipeline blanks both on every fund row (fetch_data.py fund_book_blank, data.json
// fundPb); each app's loader drops them too (2.0 src/v2/fcur.js fundBookOff · the old app src/data.js mergeStocks), so a file published
// before that change shows none either. A fund is the gate's factor_fund row (validate_data.py), 2.0's "not a company": etf true, or fund.
// The line "ETF는 회사가 아니어서 PBR과 가치 점수를 계산하지 않아요." (2.0 co.fundPbr · old app src/fixnote.jsx FIX_FUND_PBR) shows where a
// US fund's PBR stood (cls "us": the ones Yahoo gives a PBR; Korean funds never had one, and the line would be untrue for the listed
// infrastructure funds and KRX 금현물, which are not ETFs).
export const FUND_BOOK = ["pbr", "vz"];
export const fundRow = (s) => !!s && typeof s === "object" && (s.etf === true || !!s.fund);
