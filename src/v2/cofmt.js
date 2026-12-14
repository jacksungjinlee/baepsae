// Small formatting helpers shared by the company page (company.jsx) and its tabs (cotabs.jsx). No Korean here: words
// come from src/copy/v2.js. US per-share figures are $ first with 원 small (Jack's decision 7, v19.1).
import { C, fill, nf, p1, mdText, wonText } from "./format.js";
import { eokText, signedPct } from "./deckcalc.js";
import { stockPriceDate, ownCloseDate, ownCarried } from "../data.js";

export const usOf = (s) => !!s && s.cls === "us";
// The price date of this stock: its market's date (KR pxDate, US usPxDate: never the Korean date for a US price, none then),
// or, v19.1c (Jack, 2026-11-07), the stock's own date when it is priced at an earlier close (data.json pxd: "미국 11월 4일
// 종가" on the company page, its tiles, source lines and date lines; no new words). A pxd that cannot be read: no date at
// all (the price is not at the market's date, and a wrong date is worse than none). data.js stockPriceDate.
export const priceDate = (load, s) => stockPriceDate(s, usOf(s) ? load.data.usPxDate : load.data.pxDate);
export const priceMd = (load, s) => mdText(priceDate(load, s));
// priceMd for a screen that labels one stock's close ("{md} 종가"), said once per screen and stock in the console when there
// is no date to show: a US price never takes the Korean date (a file without usPxDate: no date, CLAUDE.md "a date shown to
// users describes the content"), a pxd that cannot be read, or no readable market date. The screen then leaves out the date
// and the words that need it (no new words). 왜 움직였나 (why.jsx) reads its header and price source with it.
const MD_SAID = new Set();
export function priceMdSaid(load, s, where) {
  const md = priceMd(load, s);
  if (md || !s) return md;
  const key = `${where} ${s.t}`;
  if (!MD_SAID.has(key)) {
    MD_SAID.add(key);
    const d = load.data;
    const why = s.pxd != null ? `its own close date (pxd ${JSON.stringify(s.pxd)}) cannot be read`
      : usOf(s) ? `data.json has no readable US close date (usPxDate ${JSON.stringify(d.usPxDate)}); a US price never takes the Korean date (pxDate ${JSON.stringify(d.pxDate)})`
        : `data.json has no readable close date (pxDate ${JSON.stringify(d.pxDate)})`;
    console.warn(`[v2] ${where} ${s.t}: the close date and the words that need it are left out (${why})`);
  }
  return md;
}
// 2026-11-19 (Jack): a Korean stock priced at its last confirmed close (data.json pxd, pxSrc.own: today's close could not be
// confirmed by two sources) says so wherever it is shown on its own: "오늘 종가를 확인하지 못해서 {date} 종가를 보여 드려요."
// (app.krOwnClose, Jack's line) with its own date. null for every other stock (US stocks keep their own-close wording; a Korean
// stock at pxDate says nothing) and for a pxd that cannot be read (its price shows no date: priceMdSaid says so).
// 2026-11-20 (Jack: "US stocks carry like Korean ones … with its own date and the same line"): a US stock the pipeline carried
// because Yahoo had no close (data.json pxc: true) gets the same line with its own date (against usPxDate). A US stock with a pxd
// but no pxc (Yahoo's own last bar: halted) keeps its existing wording.
export function krOwnCloseText(load, s) {
  if (!s || !ownCarried(s) || !load || load.status !== "ok" || !C.app.krOwnClose) return null;
  const md = mdText(ownCloseDate(s, s.cls === "us" ? load.data.usPxDate : load.data.pxDate));
  return md ? fill(C.app.krOwnClose, { date: md }) : null;
}
// The date of the company page's date lines (DateLine: "{md} 기준" and the stale warning beside it). Normally the price date
// above. A pxd that cannot be read leaves the price without a date, but must not take the date line and its stale warning
// away with it: the line falls back to the market's date (US usPxDate, KR pxDate), with a console warning once per stock.
// No market date (a US stock in a file without usPxDate): none, as before.
const LINE_WARNED = new Set();
export function lineDate(load, s) {
  const d = priceDate(load, s);
  if (d || !s || s.pxd == null) return d;
  const market = stockPriceDate(null, usOf(s) ? load.data.usPxDate : load.data.pxDate);
  if (market && !LINE_WARNED.has(String(s.t))) {
    LINE_WARNED.add(String(s.t));
    console.warn(`[v2] ${s.t}: pxd ${JSON.stringify(s.pxd)} cannot be read; its price shows no date, the date line uses the market date ${market}`);
  }
  return market;
}
// v19.3e (v19.3 Part I, board CoSummaryUS): the US header reads "{date} 종가 (미국 시간)" beside the $ price and
// "약 {won} · 환율 {fx}원" under it (one line instead of the 원 line and the rate sentence). On since Jack's yes (2026-11-08);
// off is the header before v19.3e.
export const US_HEAD2 = true;
// The date beside a price: KR "11월 3일 종가" (why.close), US "미국 11월 3일 종가" (pending; before: the approved sentence).
export function closeLine(load, s) {
  const md = priceMd(load, s);
  if (!md) return null;
  if (!usOf(s)) return fill(C.why.close, { md });
  if (US_HEAD2 && C.co.usCloseTime) return fill(C.co.usCloseTime, { date: md });
  return C.co.usClose ? fill(C.co.usClose, { md }) : fill(C.app.usClose, { md });
}
// "약 445,900원" under a $ price, at today's rate (data.json fx), rounded to 100원.
export function wonOfUsd(load, usd) {
  const fx = load.data.fx;
  if (!(typeof fx === "number" && fx > 0) || !(typeof usd === "number" && Number.isFinite(usd))) return null;
  return fill(C.app.about, { x: fill(C.app.won, { n: nf(Math.round((usd * fx) / 100) * 100) }) });
}
// US_HEAD2: "약 445,900원 · 12월 11일 환율 1,327.7원" (the rate with one decimal, as the sentence it replaces). say-why 49 (Jack,
// 2026-12-13): the rate's own date (data.json fxDate) is in the line. Without a readable fxDate (#251 review N2) the line main showed,
// "약 445,900원 · 환율 1,327.7원" (co.usWonNoDate, Jack 2026-11-06), never a broken date; said once in the console.
const FX_SAID = new Set();
export function wonLineUsd(load, usd) {
  const fx = load.data.fx;
  if (!C.co.usWon || !(typeof fx === "number" && fx > 0) || !(typeof usd === "number" && Number.isFinite(usd))) return null;
  const won = fill(C.app.won, { n: nf(Math.round((usd * fx) / 100) * 100) }), rate = nf(Math.round(fx * 10) / 10, 1);
  const md = mdText(load.data.fxDate);
  if (!md) {
    const key = String(load.data.fxDate);
    if (!FX_SAID.has(key)) { FX_SAID.add(key); console.warn(`[v2] US header: data.json fxDate ${JSON.stringify(load.data.fxDate)} cannot be read as a date; the won line shows the rate without its date, as before`); }
    return C.co.usWonNoDate ? fill(C.co.usWonNoDate, { won, fx: rate }) : null;
  }
  return fill(C.co.usWon, { won, md, fx: rate });
}
// The rate's own date under a US price, "원화는 {md} 환율 {fx}원으로 바꾼 값이에요.", or null. Only where it is the one line that
// dates the rate: without US_HEAD2 (or without its line), as before. The US_HEAD2 line "약 {won} · {md} 환율 {fx}원" (say-why 49,
// Jack's 12-13 wording) names the rate's date itself (wonLineUsd: co.usWon whenever fxDate reads as a date, and this line needs that
// too), so in batch G (#255) this sentence no longer comes under it, on a day the rate is from another day than the price either:
// the date once. Jack's table gives only the won line's wording; dropping this sentence waits for his yes (12-15 update, question 16).
export function fxDateLine(load, s) {
  const fx = load.data.fx, md = mdText(load.data.fxDate);
  if (!usOf(s) || !C.co.fxWon || !md || !(typeof fx === "number" && fx > 0) || !(typeof s.price === "number" && Number.isFinite(s.price))) return null;
  if (US_HEAD2 && wonLineUsd(load, s.price) && wonLineDated()) return null;
  // unreachable while co.usWon carries {md} (the check above returns first); kept for a won line without the date
  if (US_HEAD2 && wonLineUsd(load, s.price) && md === priceMd(load, s)) return null;
  return fill(C.co.fxWon, { md, fx: nf(Math.round(fx * 10) / 10, 1) });
}
// Whether wonLineUsd's line (with a readable fxDate) carries the rate's date: co.usWon has {md}.
const wonLineDated = () => typeof C.co.usWon === "string" && C.co.usWon.includes("{md}");
// The US 실적 figure says what it is (Jack, 2026-11-05): Yahoo's revenueGrowth is the latest quarter's revenue against the
// same quarter a year before, never a yearly or 3-year rate. "최근 분기 매출, 1년 전보다 +16.4%" (pending: null until then, and
// the number is left out with it, so it never shows without this label). g: a finite number, else null.
export function usGrowthText(g) {
  const L = C.co.tiles.usGrowth;
  return L && typeof g === "number" && Number.isFinite(g) ? fill(L, { pct: signedPct(g) }) : null;
}
// 지금 가격이 가정하는 것, first sentence (Jack, 2026-11-05): g >= 0 (0 included) -> headUp "… {g}% 는다는 …", g < 0 ->
// headDown "… {g}% 준다는 …" with g shown without its minus sign. g: the first-year rate already rounded to one decimal
// (cotabs Dcf); -0 reads as 0 (는다). Not a finite number, or the sentence not there -> null.
export function dcfHeadText(g) {
  if (typeof g !== "number" || !Number.isFinite(g)) return null;
  const L = g < 0 ? C.co.dcf.headDown : C.co.dcf.headUp;
  return L ? fill(L, { g: p1(Math.abs(g)) }) : null;
}
export const timesText = (x, d = 1) => fill(C.pick.receipt.times, { x: nf(x, d) });
// "12.3%", "−3.2%" (U+2212, as everywhere in 2.0), "0.0%" (no sign once rounded to zero).
export const pctText = (x) => { const r = Math.round(x * 10) / 10; return `${r < 0 ? "\u2212" : ""}${p1(Math.abs(r))}%`; };
// A dividend yield: two decimals below 0.1% so a payer never reads "0.0%" (삼천당제약 0.02%).
export const yieldText = (y) => (y > 0 && y < 0.1 ? `${nf(y, 2)}%` : pctText(y));
// "2.4만원" / "7,000원": 만원 style with one decimal when needed (so the 1,000원 rounding stays visible).
export function manWon(won) {
  if (won >= 10000) return fill(C.app.man, { n: nf(won / 10000, won % 10000 ? 1 : 0) });
  return fill(C.app.won, { n: nf(won) });
}
// Large won amounts: from 1억원 in 억원 · 조원 (the approved units, deckcalc.eokText), below that in 만원 style.
export function bigWon(won) {
  if (Math.abs(won) >= 1e8 && eokText(won / 1e8)) return eokText(won / 1e8);
  return wonText(won);
}
// Beta with its band (v19.1b data, Part O.1): one decimal, the true minus sign "−" (U+2212) for a negative end, "0.0" for
// zero. riskBandText: the 출렁임 tile's number ("코스피 1% → 평균 0.9~1.1%") or, with line = true, the 출렁임 line of the
// 가치 tab ("코스피가 1% 움직일 때 평균 …% 움직였어요."); both ends the same after rounding -> the single-number wording.
// Korea reads against 코스피, the US against S&P 500. r: company.js riskTile; no band -> null (no number, never a bare beta).
export const betaText = (v) => `${v < 0 ? "−" : ""}${nf(Math.abs(v), 1)}`;
export function riskBandText(s, r, line = false) {
  const b = r && r.band;
  if (!b) return null;
  const mk = usOf(s) ? "us" : "kr";
  const L = line ? (b.one ? C.co.risk.one : C.co.risk.band) : (b.one ? C.co.tiles.riskOne : C.co.tiles.riskBand);
  const t = L && L[mk];
  if (!t) return null;
  return b.one ? fill(t, { x: betaText(b.lo) }) : fill(t, { lo: betaText(b.lo), hi: betaText(b.hi) });
}
// The note under the 출렁임 line: a range ("과거 주가로 계산한 범위예요. …") or one number ("… 값이에요. …").
export const riskBandNote = (r) => (r && r.band ? (r.band.one ? C.co.risk.oneNote : C.co.risk.bandNote) || null : null);
