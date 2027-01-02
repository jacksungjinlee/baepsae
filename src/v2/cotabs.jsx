// ================= 회사 페이지의 탭과 자세히 (v19.1a Parts C · D; boards CoEarn · CoValue · CoValueMore · CoDiv · CoDisc) =================
// Each tab: one headline (a fixed variant of its tile's rule), one chart, two or three numbers, a link to 자세히.
// 실적: KR annual figures (corp.json, 억원) with the report year; revenue growth vs the industry only between peers whose
//   growth has the same basis (engine.growthBasis); 주가는 무엇으로 움직였나 (the old DecompCard maths, facts only).
//   US until v19.2: Yahoo's revenue growth, operating margin and ROE. The growth figure is the latest quarter against the
//   same quarter a year before and always carries that label (cofmt.usGrowthText; no label approved -> no number).
// 가치: PBR against the industry (strip), PBR · PER with industry medians, 지금 가격이 가정하는 것 (KR: the old DcfCard
//   reverse calculation; out of range -> its two messages), the 출렁임 line: the phrase, then (v19.1b data) the beta band
//   "코스피가 1% 움직일 때 평균 {lo}~{hi}% 움직였어요." with its note. No usable band: no card at all, as for a stock with no
//   beta (Jack, PR #68 B6; the 요약 tile says 자료가 없어요). Older files have no band: the phrase only, never a bare beta.
// 배당: KR dividend per share (report year) and three years; 100만원어치 rounded to 1,000원, before tax, with the basis it
//   was really computed on and the price date: KR 1,000,000 ÷ the close × the report's dividend per share (Jack,
//   2026-11-05); US 1,000,000 x Yahoo's yield until v19.2.
// 공시: KR only, disc.json (임원·주요주주 reports for 90 days, 국민연금 5% filings). A row with an exact receipt number is a
//   plain link to that filing on DART (new tab, Jack 2026-11-05: routes.dartFilingUrl); nothing is fetched from DART.
// 자세히: 가치 (every ratio with receipts that reproduce it, 업종 지도, the calculator) and 실적 (margins, 3-year table).
// Charts draw this company in navy and its peers in grey (apricot stays for the deck screens' data marks).
// 2026-11-08 (Jack): every card showing a Korean PER, EPS or a number from the same net income (ROE map, the reverse DCF
//   and its calculator, 배당성향, 주가는 무엇으로 움직였나) ends with the PER/EPS line until the DART re-read (fixnote.jsx).
// After the re-read (Jack, 2026-11-08): a Korean company whose statements are not in won (corp.json stmtCur) has its amounts
//   blanked; the 실적 and 가치 tabs and their 자세히 screens say why once, where those numbers would be (fixnote.jsx StmtCurNote).
// A US company whose statements are not in dollars (data.json fcur, Jack 2026-11-12) has PER · PBR · 배당수익률 blanked: the
//   가치 tab, 가치 자세히 and the 배당 tab keep those labels with "–" and say why once right under them (fixnote.jsx FcurNote),
//   with no date line or 자세히 link for numbers not shown (#114 review: the old app's 기업분석 keeps PER · PBR tiles at "—" for a
//   foreign issuer the same way). Keyed on the data (src/v2/fcur.js fcurBlank): while the currency's Korean name waits for Jack,
//   the same "–" without the line.
// 공시 단위 확인 (Jack, 2026-11-13): a Korean company whose statements were read in the wrong unit (data.json · corp.json unitChk)
//   has every statement number blanked; the same places say "공시 자료의 단위를 확인하고 있어서 이 숫자를 잠시 비워 두었어요."
//   once (fixnote.jsx UnitChkNote), and the 배당 tab once where 배당성향 would be (its profit is blanked; the dividend stays).
// Say-why, batch E (Jack, 2026-12-13, his answers § 4: audit rows 14 to 21, 24 and 25), each only where it is true (company.js):
//   실적: no 영업이익 in the 사업보고서 data (15) where the chart would be and under the 자세히 table; 주가는 무엇으로 움직였나's
//   자료가 없어요 says which input is missing (18). 가치: no PBR because the report data has no equity (16); the 출렁임 card's place
//   says why there is no beta (14); 지금 가격이 가정하는 것 keeps its card when the 사업보고서's net income was not found (19) and
//   says why the 지난 2년 bar is left out (20); a US company gets the SEC line in that card's place (25). 배당: no 주당 배당 in the
//   report (17); why there is no 배당성향 (21). 공시: only the newest 10 reports are listed (24).
// 과거 주가 기록 오류 (Jack, 2026-11-14): a Korean stock whose price-history numbers were blanked (data.json · corp.json pxBad: 52주,
//   베타, 변동성, 수익률 …) has no 주가는 무엇으로 움직였나 on 실적 and no 출렁임 card on 가치. The page header says why, once, in the
//   52주 bar's place (company.jsx, fixnote.jsx PxBadNote), on every tab; the 자세히 screens show none of these numbers.
import React, { useMemo, useState } from "react";
import { COLOR, SIZE, WEIGHT, SPACE, RADIUS, TOUCH, HOLDING_SHADES, CHART } from "../ui/tokens.js";
import { Icon, IconChip } from "../ui/icons.jsx";
import { StatusChip, Segmented, Amount, Button } from "../ui/components.jsx";
import { C, fill, nf, p1, mdText, priceText, todayKst, wonText, divCutText } from "./format.js";
import { Page, Card, AppBar, ScreenTitle, DateLine, LoadFail, Footer, Note, KrOwnCloseLine, tx, tap, useMode } from "./ui.jsx";
import { groupOf, earnKr, earnUs, valueTile, divKr, divUs, riskTile, growthVsInd, growthVsIndFew, annualRows, yoy, decompose, pbrStrip, indMedian,
  roePbrMap, impliedGrowth, receipt, discFor, discDate, perMillionView, perMillionKr, payout, DCF, round, pastNiGrowth, dcfVs, divHiddenLine, divYearsNc,
  divBlankKind, divSmallView, riskWhyOf, opMissingOf, pbrMissingOf, pbrNegOf, dpsMissingOf, decompWhyOf, dcfNoNiOf, dcfNoPastOf, dcfNoPastNioOf, payoutWhyOf, payoutNioOf, payoutShortOf,
  roePbrMapFew, roePbrMapOneFar, smallGroupOf, roePbrMapFewSmall, fineGroupOf, roePbrMapFine, usYahooNoOf, usNegEqOf, roePbrNegOf, mapPeriods, perEndsFor } from "./company.js";
import { growthBasis, num, exactData } from "./engine.js";
import { signedPct, eokText } from "./deckcalc.js";
import { withAssume, assumeOf } from "./store.js";
import { OLD_LINKS, dartFilingUrl } from "./routes.js";
import { usOf, priceMd, priceDate, lineDate, timesText, pctText, yieldText, manWon, bigWon, usGrowthText, dcfHeadText, riskBandText, riskBandNote } from "./cofmt.js";
import { epsFixFor, epsBasisCardGone, nioNaFor, perShortFor, stmtNotWonFor, unitHeldFor, pxBadFor, pxBadFullFor, pxBadPartFor } from "./fix.js";
import { epsPeriod, bpsPeriod, nioYear, perShort, notDecEnd } from "../repair.js";
import { EpsFixNote, StmtCurNote, FcurNote, FcurTotNote, FcurNiNote, PbrZeroNote, FgnCutNote, UnitChkNote, unitChkText, NoStmtNote, PxBadOneNote, pxBadOneText, valueFewWhy } from "./fixnote.jsx";
import { fcurBlank, fcurBlankOf, fcurDyBlank, fcurNiOf, fcurTotOf, FCUR_TOT_CONV, pbrZeroOf, fgnBlank } from "./fcur.js";
import { CoinFlow, PayoutRing } from "./coart.jsx";

const all = (...xs) => xs.every((x) => x != null && x !== "");
// A yearly rate inside "해마다 {g}%" (the template has the % sign): "22.1", "−3.2".
const rateText = (g) => (g < 0 ? "\u2212" : "") + p1(Math.abs(g));
const H = ({ children, ...rest }) => <h3 {...rest} style={tx(SIZE.h3, WEIGHT.heavy, COLOR.ink, { lineHeight: 1.4 })}>{children}</h3>;
const Src = ({ children, ...rest }) => (children ? <div {...rest} style={tx(SIZE.xs, WEIGHT.regular, COLOR.text3, { marginTop: SPACE(2) })}>{children}</div> : null);
const yearText = (fy) => (fy ? fill(C.app.reportYear, { year: fy }) : null);
function CardHead({ icon, tone, title }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: SPACE(2) }}>
      <IconChip name={icon} size={32} tone={tone} />
      <h3 style={tx(SIZE.body, WEIGHT.heavy, COLOR.ink, { lineHeight: 1.4 })}>{title}</h3>
    </div>
  );
}
function Stat({ label, value, sub, ...rest }) {
  return (
    <div {...rest} style={{ background: COLOR.page, borderRadius: RADIUS.sm, padding: `${SPACE(3)}px ${SPACE(3)}px`, minWidth: 0 }}>
      <div style={tx(SIZE.xs, WEIGHT.semi, COLOR.text2)}>{label}</div>
      <div style={tx(SIZE.h3, WEIGHT.heavy, COLOR.ink, { lineHeight: 1.3 })}>{value}</div>
      {sub && <div style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{sub}</div>}
    </div>
  );
}
const Stats = ({ children }) => <div style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: SPACE(2), marginTop: SPACE(3) }}>{children}</div>;
function MoreLink({ label, onClick, id }) {
  if (!label) return null;
  return (
    <button type="button" data-ui-v2={id} onClick={onClick}
      style={{ ...tap, width: "100%", marginTop: SPACE(3), minHeight: TOUCH + SPACE(2), border: "none", borderRadius: RADIUS.lg, background: COLOR.surface,
        padding: `0 ${SPACE(4)}px`, display: "flex", alignItems: "center", gap: SPACE(2), textAlign: "left" }}>
      <span style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink, { flex: 1 })}>{label}</span>
      <Icon name="chevronRight" size={18} tone="on" />
    </button>
  );
}

// Three annual bars (oldest first), the latest in navy. values may be negative (a loss bar hangs below the line).
// latest · earlier: the bar colours (the 실적 tab passes tokens.js CHART's navy/slate ramp, Jack 2026-11-08; 배당 as before).
function Bars({ rows, fmt, aria, latest = COLOR.ink, earlier = COLOR.border }) {
  const vals = rows.map((r) => r.v);
  const mx = Math.max(...vals.map((v) => Math.abs(v)), 1e-9);
  const neg = vals.some((v) => v < 0);
  const H0 = 96, base = neg ? H0 / 2 : H0;
  return (
    <div data-ui-v2="bars" aria-label={aria} role={aria ? "img" : undefined} style={{ display: "grid", gridTemplateColumns: `repeat(${rows.length}, 1fr)`, gap: SPACE(4), marginTop: SPACE(3) }}>
      {rows.map((r, i) => {
        const h = Math.max(2, (Math.abs(r.v) / mx) * (neg ? H0 / 2 - 4 : H0 - 4));
        const last = i === rows.length - 1;
        return (
          <div key={r.year} data-year={r.year} data-v={r.v} style={{ textAlign: "center", minWidth: 0 }}>
            <div style={tx(SIZE.xs, WEIGHT.bold, COLOR.ink, { whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" })}>{fmt(r.v)}</div>
            <div aria-hidden="true" style={{ position: "relative", height: H0, marginTop: SPACE(1) }}>
              <div data-bar={last ? "latest" : "earlier"} style={{ position: "absolute", left: "28%", right: "28%", borderRadius: 4, background: last ? latest : earlier,
                ...(r.v >= 0 ? { bottom: H0 - base, height: h } : { top: base, height: h }) }} />
              <div style={{ position: "absolute", left: 0, right: 0, top: base, height: 1, background: COLOR.line }} />
            </div>
            <div style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { marginTop: SPACE(1) })}>{r.year}</div>
          </div>
        );
      })}
    </div>
  );
}

// ================= 실적 =================
function Decomp({ co, s, ends = null }) {
  const D = C.co.decomp;
  if (!D.title) return null;
  // 2026-11-14 evening (Jack): its 3-year price change (r36) was blanked for a bad day in the series while the 52주 range shows (a stock
  // whose 52주 range is blanked too has no card: the header says why). The card is decided as before from the other inputs (r36 stands
  // in: a loss, two bases or missing statements read as before); only where the numbers would be, "3년 주가 –" and the short line
  // (pxBad review round 2: the line points at a visible "–").
  const pxPart = pxBadPartFor(s, co);
  const cIn = pxPart ? { ...co, r36: 0 } : co;
  const d = decompose(cIn);
  // say-why 18 (Jack, 2026-12-13): under 자료가 없어요, which input is missing (company.js decompWhyOf: the 3-year price, or the report data)
  const why = d.why === "missing" ? decompWhyOf(s, cIn, d) : null;
  // #262 (Jack, 2026-12-16 E2): the year two back was blanked by the owners' profit check — his line with that year
  // 2026-12-30 (Jack's answer 4): EPS and PER blanked because one 사업보고서 covers under 12 months (company.js decompWhyOf "short"). Since
  // line 4c the 실적 tab leaves this card out for such a company (EarnTab short); this stays for a mark the tab cannot say (no line).
  const whyText = why === "price" ? D.noPrice : why === "report" ? D.noReport
    : why === "nio" && C.fix.nioYear ? fill(C.fix.nioYear, { year: nioYear(cIn, 2) }) : why === "short" ? C.fix.perShort || null : null;
  if (pxPart && d.head) {
    if (!D.price) return null;                 // never the numbers made with the stand-in r36
    return (
      <Card data-ui-v2="co-decomp" data-head="pxbad">
        <CardHead icon="chart-bar" tone="earn" title={D.title} />
        <p data-ui-v2="co-decomp-px" style={tx(SIZE.sm, WEIGHT.semi, COLOR.ink, { marginTop: SPACE(3) })}>{`${D.price} –`}</p>
        <PxBadOneNote s={s} co={co} field="r36" style={{ marginTop: SPACE(1) }} />
      </Card>
    );
  }
  const head = d.head ? D.head[d.head] : null;
  // multipliers, as the old card: 3년 주가 = 이익 × 눈높이 (a true equation), each with its inputs (then → now)
  const box = (label, v, from, to, dark) => (
    <div style={{ background: dark ? COLOR.primary : COLOR.page, borderRadius: RADIUS.sm, padding: `${SPACE(3)}px ${SPACE(1)}px`, textAlign: "center", minWidth: 0 }}>
      <div style={tx(SIZE.xs, WEIGHT.semi, dark ? COLOR.onPrimary : COLOR.text2)}>{label}</div>
      <div style={tx(SIZE.body, WEIGHT.heavy, dark ? COLOR.onPrimary : COLOR.ink)}>{timesText(v, v >= 100 ? 0 : 2)}</div>
      {from && to && <div style={tx(SIZE.xxs, WEIGHT.regular, dark ? COLOR.onPrimary : COLOR.text2, { lineHeight: 1.3 })}>{from}{" \u2192 "}{to}</div>}
    </div>
  );
  const op = (ch) => <span aria-hidden="true" style={tx(SIZE.body, WEIGHT.heavy, COLOR.text3, { textAlign: "center" })}>{ch}</span>;
  const won = (v) => (v != null ? fill(C.app.won, { n: nf(Math.round(v)) }) : null);
  const per = (v) => (v != null && v > 0 ? timesText(v, 1) : null);
  // EPS now's period (repair.js epsPeriod): the re-read's epsIn.p when it wrote one ("fy" = 사업보고서 even with bq set),
  // else bq as before; a p that cannot be read -> no basis line rather than a wrong one
  const pe = epsPeriod(co);
  // (2027-01-02) not for a year end that is not December: its quarter (bq) is DART's number there, not the calendar's (repair.js notDecEnd)
  const q = pe && !pe.fy && !notDecEnd(co, ends) ? pe : null;
  const basis = !d.head ? null : q && D.basisQ && d.fyThen ? fill(D.basisQ, { y: q.y, q: q.q, fy: d.fyThen })
    : pe && pe.fy && D.basisY && d.fyThen ? fill(D.basisY, { fy: d.fyThen, fyNow: d.fyThen + 2 }) : null;
  const msg = d.why === "loss" ? D.none : d.why === "missing" ? C.co.tiles.na : null;
  const noBasis = d.why === "basis";           // 2026-11-08: the two ends share no basis -> no numbers, the PER/EPS line in their place
  // After the re-read (Jack, 2026-11-08) the line in their place is the total-profit line, only for a company with minority
  // shareholders (fix.js epsFixFor); with no line to show, no card (not a title over nothing)
  const basisLine = noBasis && !epsBasisCardGone(s);
  if (!d.head && !msg && !basisLine) return null;
  return (
    <Card data-ui-v2="co-decomp" data-head={d.head || d.why}>
      <CardHead icon="chart-bar" tone="earn" title={D.title} />
      {d.head && all(head, D.price, D.eps, D.per) ? (
        <>
          <p style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink, { marginTop: SPACE(3) })}>{head}</p>
          <div data-ui-v2="co-decomp-eq" data-price={d.priceRatio} data-eps={d.eF} data-per={d.mF}
            style={{ display: "grid", gridTemplateColumns: "1fr auto 1fr auto 1fr", gap: SPACE(1), alignItems: "center", marginTop: SPACE(3) }}>
            {box(D.price, d.priceRatio, won(d.priceThen), won(d.priceNow), true)}{op("=")}{box(D.eps, d.eF, won(d.epsThen), won(d.epsNow))}
            {op("\u00d7")}{box(D.per, d.mF, per(d.perThen), per(d.perNow))}
          </div>
          {D.note && <Note>{D.note}</Note>}
          {basis && <Src>{basis}</Src>}
          {D.past && <Note style={{ marginTop: SPACE(1) }}>{D.past}</Note>}
        </>
      ) : !d.head && msg ? <Note>{msg}</Note> : null}
      {!d.head && msg && whyText && <Note data-ui-v2="co-decomp-why" data-why={why} style={{ marginTop: SPACE(1) }}>{whyText}</Note>}
      {/* EPS · PER (and the loss reading, from the same net income); not under 자료가 없어요 */}
      <EpsFixNote s={s} show={basisLine || (epsFixFor(s) && (!!d.head || d.why === "loss"))} />
    </Card>
  );
}

function GrowthVs({ load, s, co }) {
  const E = C.co.earn;
  const v = useMemo(() => growthVsInd(s, co, load.data.stocks, load.coByT), [load, s, co]);
  const few = useMemo(() => !v && growthVsIndFew(s, co, load.data.stocks, load.coByT), [v, load, s, co]);
  const label = v ? (v.basis === "y2" ? C.pick.receipt.growthKr : v.basis === "y1" ? C.pick.receipt.growthKr1y : null) : null;
  // say-why 44 (Jack, 2026-12-13): the comparison is left out because fewer than 5 peers' growth stands on the same basis: why, in its place
  if (few && E.vsFew) return <Card data-ui-v2="co-growth-few"><Note style={{ marginTop: 0 }}>{E.vsFew}</Note></Card>;
  if (!v || !all(E.vs[v.rule], E.mine, E.ind, label)) return null;
  const mx = Math.max(Math.abs(v.mine), Math.abs(v.med), 1e-9);
  const bar = (x, dark) => (
    <div aria-hidden="true" style={{ height: SPACE(2), background: COLOR.line, borderRadius: 999, marginTop: SPACE(1), overflow: "hidden" }}>
      <div style={{ width: `${Math.max(2, (Math.max(0, x) / mx) * 100)}%`, height: "100%", background: dark ? COLOR.ink : COLOR.border, borderRadius: 999 }} />
    </div>
  );
  return (
    <Card data-ui-v2="co-growth" data-rule={v.rule} data-mine={v.mine} data-med={v.med} data-basis={v.basis}>
      <CardHead icon="trend-up" tone="earn" title={E.vs[v.rule]} />
      <div style={{ marginTop: SPACE(3) }}>
        <div style={{ display: "flex", justifyContent: "space-between", ...tx(SIZE.xs, WEIGHT.semi, COLOR.ink) }}><span>{E.mine}</span><span>{signedPct(v.mine)}</span></div>
        {bar(v.mine, true)}
        <div style={{ display: "flex", justifyContent: "space-between", marginTop: SPACE(3), ...tx(SIZE.xs, WEIGHT.semi, COLOR.ink) }}>
          <span>{fill(E.ind, { ind: s.indName })}</span><span>{signedPct(v.med)}</span></div>
        {bar(v.med, false)}
      </div>
      <Src>{label}</Src>
    </Card>
  );
}

export function EarnTab({ load, s, onMore }) {
  const E = C.co.earn;
  const co = load.coByT.get(s.t) || null;
  const [metric, setMetric] = useState("op");
  if (usOf(s)) {
    const r = earnUs(s);
    const growth = usGrowthText(r.g);            // "최근 분기 매출, 1년 전보다 +16.4%": the number only with what it is
    // The verdict (매출이 늘고 있어요 …) reads one quarter against a year before: it shows only with that labelled number.
    const head = r.rule === "na" || !growth ? null : C.co.tiles.earnUs[r.rule];
    const md = priceMd(load, s);
    // question 6 (Jack, 2026-12-17): ROE · 영업이익률 left blank because Yahoo sent no value (company.js usYahooNoOf, data.json yNo)
    const noY = usYahooNoOf(s);
    const noYText = noY.length && E.usNo && E.opm ? fill(E.usNo, { names: noY.map((k) => (k === "roe" ? "ROE" : E.opm)).join("·") }) : null;
    const stat = (num(s.opm) != null && !!E.opm) || num(s.roe) != null;
    // 2026-12-23 (Jack): ROE (and PBR) blanked by the daily run because the latest-quarter equity is below zero (company.js usNegEqOf
    // "both"): the 12-16 line where the ROE would be (usYahooNoOf never names that ROE)
    const negText = num(s.roe) == null && usNegEqOf(s) === "both" && C.co.tiles.roePbrNeg ? C.co.tiles.roePbrNeg : null;
    return (
      <div data-ui-v2="co-earn" data-cls="us" data-rule={r.rule}>
        <Card>
          {head && <H>{head}</H>}
          {growth && <p data-ui-v2="co-us-g3" data-g={r.g} style={tx(SIZE.body, WEIGHT.bold, COLOR.ink, { marginTop: SPACE(2) })}>{growth}</p>}
          {((!noYText && !negText) || stat) && (
            <Stats>
              {num(s.opm) != null && E.opm && <Stat label={E.opm} value={pctText(s.opm)} />}
              {num(s.roe) != null && <Stat label="ROE" value={pctText(s.roe)} />}
            </Stats>
          )}
          {/* with no figure left above it, the line takes the figures' place (no empty row, as before only when it shows) */}
          {noYText && <Note data-ui-v2="co-earn-us-yno" style={stat || head || growth ? undefined : { marginTop: 0 }}>{noYText}</Note>}
          {negText && <Note data-ui-v2="co-earn-us-negeq" style={stat || head || growth || noYText ? undefined : { marginTop: 0 }}>{negText}</Note>}
          <Src>{C.why.srcPriceUs && md ? fill(C.why.srcPriceUs, { md }) : null}</Src>
          {E.usLater && <Note>{E.usLater}</Note>}
        </Card>
      </div>
    );
  }
  const r = earnKr(co);
  const rows = annualRows(co);
  // statements not in won (corp.json stmtCur): only the currency line; no toggle, year line, 주가 분해 or 자세히 for amounts not shown.
  // The same with the unit check (unitChk): only its line.
  const cur = stmtNotWonFor(s, co) || unitHeldFor(s, co);
  // 2026-12-30 (Jack's answer 4, option b, line 4c): one 사업보고서 covers under 12 months (fix.js perShortFor), so 매출 · 영업이익 · 순이익
  // and what is built on them are blank. As for cur: no headline, toggle, chart, year line, industry comparison, 주가 분해 or 자세히 (its
  // table's columns are years, and these reports' periods are not); line 4c once, where the chart would be. Keyed on the mark, not on the
  // blank figures, so a file published before line 4c reads the same.
  const short = !cur && perShortFor(s);
  const opts = [{ value: "rev", label: C.pick.checks.rev }, { value: "op", label: C.plan.rules.opProfit }, { value: "ni", label: E.ni }].filter((o) => o.label);
  const m = opts.some((o) => o.value === metric) ? metric : "op";
  const series = rows && !short ? rows.map((x) => ({ year: x.year, v: x[m] })) : null;
  const okSeries = series && series.every((x) => x.v != null) && series.every((x) => eokText(x.v));
  const last = okSeries ? series[2].v : null, prev = okSeries ? series[1].v : null;
  const ch = okSeries ? yoy(last, prev) : null;
  return (
    <div data-ui-v2="co-earn" data-cls="kr" data-rule={short ? "perShort" : r.rule}>
      <Card>
        {!short && r.rule !== "na" && E.head[r.rule] && <H>{E.head[r.rule]}</H>}
        {!cur && !short && opts.length > 1 && <div style={{ marginTop: SPACE(3) }}><Segmented label={C.co.tabs.earn || C.plan.rules.opProfit} value={m} onChange={setMetric} options={opts} /></div>}
        {/* statements not in won (corp.json stmtCur): no amounts; the reason where they would be */}
        <StmtCurNote s={s} co={co} style={{ marginTop: 0 }} />
        <UnitChkNote s={s} co={co} style={{ marginTop: 0 }} />
        {/* no statements at all (fix.js noStmtFor, Jack 2026-11-14): why there are no amounts, where they would be */}
        <NoStmtNote s={s} co={co} style={{ marginTop: 0 }} />
        {/* say-why 15 (Jack, 2026-12-13): no 영업이익 in the 사업보고서 data although the report was filed (company.js opMissingOf):
            why, where the 영업이익 chart would be */}
        {!short && m === "op" && r.rule === "na" && C.co.tiles.opMissing && opMissingOf(s, co, r) && (
          <Note data-ui-v2="co-earn-op-missing" style={{ marginTop: SPACE(3) }}>{C.co.tiles.opMissing}</Note>
        )}
        {/* 2026-12-30 (Jack's answer 4, line 4c): 매출 · 영업이익 · 순이익 blanked because one 사업보고서 covers under 12 months: line 4c
            where the chart would be, once on this tab */}
        <EpsFixNote s={s} show={short} style={{ marginTop: 0 }} />
        {okSeries && (
          <>
            <div data-ui-v2="co-earn-big" data-metric={m} style={{ display: "flex", alignItems: "baseline", gap: SPACE(2), flexWrap: "wrap", marginTop: SPACE(3) }}>
              <span style={tx(SIZE.h1, WEIGHT.heavy, COLOR.ink)}><Amount text={eokText(last)} /></span>
              {ch != null && E.yoy && <span style={tx(SIZE.xs, WEIGHT.bold, ch < 0 ? COLOR.down : ch > 0 ? COLOR.up : COLOR.text2)}>{fill(E.yoy, { pct: signedPct(ch) })}</span>}
            </div>
            <Bars rows={series} fmt={(v) => eokText(v)} latest={CHART.latest} earlier={CHART.earlier} />
          </>
        )}
        {!cur && !short && <Src>{yearText(co && co.fy)}</Src>}
      </Card>
      {!cur && !short && <GrowthVs load={load} s={s} co={co} />}
      {/* 과거 주가 기록 오류 (data.json pxBad, Jack 2026-11-14): its 3-year price change was blanked, so no 주가 분해 (the header says why) */}
      {!cur && !short && !pxBadFullFor(s, co) && <Decomp co={co} s={s} ends={perEndsFor(load)} />}
      {!cur && !short && rows && E.moreTitle && <MoreLink id="co-earn-more" label={E.more} onClick={onMore} />}
    </div>
  );
}

export function EarnMore({ load, s, pad, onBack, backLabel }) {
  const E = C.co.earn;
  const co = load.coByT.get(s.t) || null;
  const rows = annualRows(co);
  const cur = stmtNotWonFor(s, co) || unitHeldFor(s, co);        // statements not in won · the unit check: only the line (no table of – )
  // line 4c (Jack, 2026-12-30): one 사업보고서 covers under 12 months (fix.js perShortFor): every cell would be "–" under columns named for
  // years these reports' periods are not, so only line 4c (the 실적 tab has no link here then; this is for a page opened directly)
  const short = !cur && perShortFor(s);
  const cols = [[C.pick.checks.rev, "rev"], [C.plan.rules.opProfit, "op"], [E.ni, "ni"]].filter(([l]) => l);
  const margin = (x, k) => (num(x[k]) != null && num(x.rev) > 0 ? pctText((x[k] / x.rev) * 100) : "–");
  return (
    <Page pad={pad}>
      <AppBar onBack={onBack} backLabel={backLabel} />
      <div data-ui-v2="co-earn-more" data-t={s.t}>
        {E.moreTitle && <ScreenTitle>{fill(E.moreTitle, { name: s.nk })}</ScreenTitle>}
        {rows && (
          <Card>
            <StmtCurNote s={s} co={co} style={{ marginTop: 0 }} />
            <UnitChkNote s={s} co={co} style={{ marginTop: 0 }} />
            <EpsFixNote s={s} show={short} style={{ marginTop: 0 }} />
            {!cur && !short && (<>
            <div role="table" style={{ display: "grid", gridTemplateColumns: `auto repeat(${rows.length}, minmax(0, 1fr))`, columnGap: SPACE(3), rowGap: SPACE(2) }}>
              <span role="columnheader" />
              {rows.map((x) => <span key={x.year} role="columnheader" style={tx(SIZE.xs, WEIGHT.bold, COLOR.text2, { textAlign: "right" })}>{x.year}</span>)}
              {cols.map(([label, k]) => (
                <React.Fragment key={k}>
                  <span role="rowheader" style={tx(SIZE.xs, WEIGHT.bold, COLOR.ink)}>{label}</span>
                  {rows.map((x) => <span key={x.year} role="cell" style={tx(SIZE.xs, WEIGHT.semi, COLOR.ink, { textAlign: "right" })}>{num(x[k]) != null ? eokText(x[k]) : "–"}</span>)}
                </React.Fragment>
              ))}
              {[[E.opm, "op"], [E.nim, "ni"]].filter(([l]) => l).map(([label, k]) => (
                <React.Fragment key={"m" + k}>
                  <span role="rowheader" style={tx(SIZE.xs, WEIGHT.bold, COLOR.text2)}>{label}</span>
                  {rows.map((x) => <span key={x.year} role="cell" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { textAlign: "right" })}>{margin(x, k)}</span>)}
                </React.Fragment>
              ))}
            </div>
            {/* say-why 15 (Jack, 2026-12-13): the 영업이익 row's "–" because the 사업보고서's operating profit was not found */}
            {C.co.tiles.opMissing && opMissingOf(s, co, earnKr(co)) && <Note data-ui-v2="co-earn-more-op-missing">{C.co.tiles.opMissing}</Note>}
            {E.marginNote && <Note>{E.marginNote}</Note>}
            <Src>{yearText(co && co.fy)}</Src>
            </>)}
          </Card>
        )}
      </div>
      <Footer />
    </Page>
  );
}

// ================= 가치 =================
// v19.3e (board CoValue2): inside the "업종 {n}개 회사와 비교" card the strip is titled "업종 안 PBR 위치" (the count is in
// the card's title); without that title approved, the earlier "업종 {n}개 회사 중 PBR 위치".
function Strip({ s, group, inCard = false }) {
  const V = C.co.value;
  const st = useMemo(() => pbrStrip(s, group), [s, group]);
  if (!st || !all(V.strip, V.me, V.med, V.axisMax, V.stripAria)) return null;
  const X = (x) => `${(x * 100).toFixed(2)}%`;
  return (
    <div data-ui-v2="co-strip" data-n={st.n} data-co={st.co} data-med={st.med} style={{ marginTop: SPACE(4) }}>
      {/* "업종 {n}개 회사": companies (Jack, 2026-11-08: two share classes of one company are one; company.pbrStrip co) */}
      <div style={tx(SIZE.xs, WEIGHT.bold, COLOR.text2)}>{inCard && V.where ? V.where : fill(V.strip, { n: st.co })}</div>
      <div role="img" aria-label={fill(V.stripAria, { ind: s.indName, n: st.co, x: nf(s.pbr, 2), y: nf(st.med, 2) })} style={{ position: "relative", height: SPACE(10), marginTop: SPACE(2) }}>
        <div style={{ position: "absolute", left: 0, right: 0, top: SPACE(5), height: 1, background: COLOR.border }} />
        {st.dots.filter((d) => !d.mine).map((d) => (
          <span key={d.t} style={{ position: "absolute", left: `calc(${X(d.x)} - 4px)`, top: SPACE(5) - 4, width: 8, height: 8, borderRadius: 999, background: COLOR.text3, opacity: 0.45 }} />
        ))}
        <span style={{ position: "absolute", left: `calc(${X(st.medX)} - 1px)`, top: SPACE(2), width: 2, height: SPACE(6), background: COLOR.text2 }} />
        <span data-ui-v2="co-strip-me" style={{ position: "absolute", left: `calc(${X(st.mine)} - 7px)`, top: SPACE(5) - 7, width: 14, height: 14, borderRadius: 999, background: COLOR.ink, border: `2px solid ${COLOR.surface}` }} />
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", gap: SPACE(2), ...tx(SIZE.xs, WEIGHT.regular, COLOR.text2) }}>
        <span>{timesText(0, 0)}</span><span>{fill(V.axisMax, { x: nf(round(st.cap, 1), 1) })}</span>
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: SPACE(3), marginTop: SPACE(1), ...tx(SIZE.xs, WEIGHT.bold, COLOR.ink) }}>
        <span>{fill(V.me, { x: nf(s.pbr, 2) })}</span><span style={{ color: COLOR.text2 }}>{fill(V.med, { x: nf(st.med, 2) })}</span>
      </div>
    </div>
  );
}

// 지금 가격이 가정하는 것 (KR): headline, two bars, the reading note, and the inputs as a receipt (start profit with its
// report year, discount rate, 5년 뒤 성장률); out of range or a loss: the old card's message instead. The old card's
// defaults (fade on): parity tests.
// v19.3e 가치 fix (v19.3 Part I): impliedGrowth grows 순이익, so the second bar is the company's own past 순이익
// growth (company.pastNiGrowth, on the same basis as EPS via src/repair.js epsBase: owners' profit nio3 when epsIn.b is "o",
// total ni otherwise, from year [2] to year [0], both above 0; when epsIn.b is "t" the card shows the PER/EPS line instead
// of numbers, so no bar), labelled "지난 2년 실제 이익 ·
// 연평균 {x}% 늘었어요 / 줄었어요" (no minus sign), then "지금 주가가 가정하는 이익 증가는 지난 2년보다 낮아요. / 높아요. /
// 지난 2년과 비슷해요." (비슷 = within 3 percentage points, on the numbers shown) before the approved note. Never revenue.
// Without both profits above 0 the comparison is hidden (the bar and the sentence), not the card. At the model's edge
// only its message shows, as before.
const pctNum = (v) => nf(v, v % 1 ? 1 : 0);
export function dcfInputs(r) {
  const D = C.co.dcf;
  if (!D.inputs || r.fy == null || r.ni0 == null || !eokText(r.ni0)) return null;
  return fill(D.inputs, { fy: r.fy, ni: eokText(r.ni0), d: pctNum(r.disc), t: pctNum(r.term) });
}
// The past 순이익 line: "연평균 {x}% 늘었어요" / "줄었어요" with x shown without its sign (one decimal, as the first-year rate).
export function pastNiText(x) {
  const D = C.co.dcf;
  if (typeof x !== "number" || !Number.isFinite(x)) return null;
  const r = round(x, 1);
  const L = r < 0 ? D.pastDown : D.pastUp;
  return L ? fill(L, { x: p1(Math.abs(r)) }) : null;
}
function DcfBar({ icon, tone, label, value, x, mx, dark, ...rest }) {
  return (
    <div {...rest} style={{ display: "flex", alignItems: "center", gap: SPACE(3), marginTop: SPACE(3) }}>
      <IconChip name={icon} size={32} tone={tone} />
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ display: "flex", justifyContent: "space-between", gap: SPACE(2), flexWrap: "wrap", ...tx(SIZE.xs, WEIGHT.semi, COLOR.ink) }}>
          <span>{label}</span><span style={{ whiteSpace: "nowrap", fontWeight: WEIGHT.heavy }}>{value}</span></div>
        <div aria-hidden="true" style={{ height: SPACE(2), background: COLOR.line, borderRadius: 999, marginTop: SPACE(1), overflow: "hidden" }}>
          {/* what today's price assumes navy (this company now), its past 순이익 growth slate (the comparison), never blue */}
          {x > 0 && <div data-bar={dark ? "mine" : "compare"} style={{ width: `${Math.max(2, (x / mx) * 100)}%`, height: "100%", background: dark ? CHART.mine : CHART.compare, borderRadius: 999 }} />}
        </div>
      </div>
    </div>
  );
}
function Dcf({ load, s, co, a, onTry }) {
  const D = C.co.dcf;
  const r = impliedGrowth(s, co, a);
  // line 4c (Jack, 2026-12-30): "hide ... the reverse DCF" — no card; the tab says line 4c once, under PER's "–"
  if (!D.title || r.why === "us" || r.why === "short") return null;
  if (r.why === "notReady") {
    // say-why 19 (Jack, 2026-12-13): the card stays when the 사업보고서's net income was not found (company.js dcfNoNiOf), with his
    // line in the calculation's place; for any other missing input, no card, as before
    if (!D.noNi || !dcfNoNiOf(s, co, r)) return null;
    return (
      <Card data-ui-v2="co-dcf" data-edge="noNi">
        <CardHead icon="scales" tone="value" title={D.title} />
        <Note data-ui-v2="co-dcf-no-ni">{D.noNi}</Note>
      </Card>
    );
  }
  // 2026-11-08: no start profit on EPS's basis (company.js impliedGrowth "basis"): no numbers, the PER/EPS line in their place
  if (r.why === "basis") {
    if (epsBasisCardGone(s)) return null;     // after the re-read: no line to put in their place, no card (as 주가 분해)
    return (
      <Card data-ui-v2="co-dcf" data-edge="basis">
        <CardHead icon="scales" tone="value" title={D.title} />
        <EpsFixNote s={s} show />
      </Card>
    );
  }
  const msg = r.edge === "low" ? D.low : r.edge === "high" ? D.high : r.why === "loss" ? D.loss : null;
  const g = r.g != null ? round(r.g, 1) : null;
  const head = dcfHeadText(g);                 // 는다 (g >= 0) / 준다 (g < 0, no minus sign): Jack, 2026-11-05
  const inputs = dcfInputs(r);
  if (g != null && !all(head, D.impliedNi, D.perYear, D.note, inputs)) return null;
  if (g == null && !msg) return null;
  const past = g != null ? pastNiGrowth(co) : null;
  const pastText = past ? pastNiText(past.x) : null;
  const vs = past && pastText && D.past ? dcfVs(g, past.x) : null;
  const vsText = vs && D.vs ? D.vs[vs] || null : null;
  const mx = Math.max(Math.abs(g || 0), vs ? Math.abs(past.x) : 0, 1e-9);
  return (
    <Card data-ui-v2="co-dcf" data-g={g ?? ""} data-edge={r.edge || r.why || ""} data-disc={a.disc} data-term={a.term}
      data-past={vs ? round(past.x, 1) : ""} data-vs={vs || ""}>
      <CardHead icon="scales" tone="value" title={D.title} />
      {g != null ? (
        <>
          <p data-ui-v2="co-dcf-head" style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink, { marginTop: SPACE(3) })}>{head}</p>
          <DcfBar data-ui-v2="co-dcf-implied" icon="scales" tone="on" label={D.impliedNi} value={fill(D.perYear, { g: rateText(g) })} x={g} mx={mx} dark />
          {vs && <DcfBar data-ui-v2="co-dcf-past" icon="trend-up" tone="earn" label={D.past} value={pastText} x={past.x} mx={mx} />}
          {/* say-why 20 (Jack, 2026-12-13): the 지난 2년 bar is left out because the net income two years back is blank or a loss */}
          {!vs && D.noPast && dcfNoPastOf(co, r) && <Note data-ui-v2="co-dcf-no-past">{D.noPast}</Note>}
          {/* #262 (Jack, 2026-12-16 E2): left out because the owners' profit check blanked that year's net income: his line with the year */}
          {!vs && C.fix.nioYear && dcfNoPastNioOf(co, r) != null && (
            <Note data-ui-v2="co-dcf-no-past" data-why="nio">{fill(C.fix.nioYear, { year: dcfNoPastNioOf(co, r) })}</Note>
          )}
          {vsText && <Note data-ui-v2="co-dcf-vs">{vsText}</Note>}
          <Note>{fill(D.note, { t: pctNum(a.term) })}</Note>
          <div data-ui-v2="co-dcf-inputs" style={{ marginTop: SPACE(2), border: `1px dashed ${COLOR.border}`, borderRadius: RADIUS.sm, padding: `${SPACE(2)}px ${SPACE(3)}px`,
            ...tx(SIZE.xs, WEIGHT.bold, COLOR.ink) }}>{inputs}</div>
        </>
      ) : <Note>{msg}</Note>}
      <EpsFixNote s={s} show={epsFixFor(s)} />
      {D.try && onTry && C.co.valueMore.title && C.co.calc.title && <div style={{ marginTop: SPACE(3) }}><Button kind="secondary" onClick={onTry}>{D.try}</Button></div>}
    </Card>
  );
}

// PER and PBR basis (KR): fetch_data fill_multiples uses the latest four quarters' net income and that quarter's equity
// when corp.json carries the TTM quarter (bq), else the 사업보고서 (fy). After the DART re-read epsIn.p / bpsIn.p say each
// one's period (repair.js epsPeriod · bpsPeriod: "fy" can come with bq set). The existing lines name both at once, so a line
// only when PER and PBR are on the same period; on different periods (or a p that cannot be read) no line, never a wrong one.
// ends: the record of 사업보고서 period ends (company.js perEndsFor): no quarter line for a company whose year does not end in December
// (repair.js notDecEnd · 2027-01-02), the 사업보고서 line as before.
export function valueBasis(co, ends = null) {
  const V = C.co.value;
  if (!co) return null;
  const pe = epsPeriod(co), pb = bpsPeriod(co);
  if (!pe || !pb) return null;
  if (!pe.fy && !pb.fy && pe.y === pb.y && pe.q === pb.q) return V.basisQ && !notDecEnd(co, ends) ? fill(V.basisQ, { y: pe.y, q: pe.q }) : null;
  if (pe.fy && pb.fy) return Number.isInteger(co.fy) && V.basisY ? fill(V.basisY, { fy: co.fy }) : null;
  return null;
}

// "업종 {n}개 회사와 비교": the companies both medians stand on can differ (PBR from the strip's companies, PER only from
// those with a profit), so the title says the smaller count. The caller passes company counts (Jack, 2026-11-08: two share
// classes of one company are one): pbrStrip's co and perCo below.
export const compareN = (pbrN, perMed) => (perMed && perMed.n > 0 ? Math.min(pbrN, perMed.n) : pbrN);
// indMedian's companies in compareN's shape (n = its co), or null.
const perCo = (m) => (m ? { med: m.med, n: m.co } : null);
// One ratio against the industry median (board CoValue2): "PBR · 1.10배 · 업종 1.60배" and a bar each for 이 회사 (navy,
// the company page's colour for this company) and 업종 (grey). The first two lines keep the label, then the value, as the
// Stat they replace. A negative PER (a loss) has no bar.
function CompareRow({ id, label, mine, med, value, sub }) {
  const mx = Math.max(mine > 0 ? mine : 0, med > 0 ? med : 0, 1e-9);
  const bar = (name, v, dark) => (
    <div style={{ display: "grid", gridTemplateColumns: "48px 1fr", alignItems: "center", gap: SPACE(2), marginTop: SPACE(1) }}>
      <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{name}</span>
      <div aria-hidden="true" style={{ height: SPACE(2), background: COLOR.line, borderRadius: 999, overflow: "hidden" }}>
        {v > 0 && <div style={{ width: `${Math.max(2, (v / mx) * 100)}%`, height: "100%", background: dark ? COLOR.ink : HOLDING_SHADES[HOLDING_SHADES.length - 1], borderRadius: 999 }} />}
      </div>
    </div>
  );
  return (
    <div data-ui-v2={id} style={{ padding: `${SPACE(3)}px 0`, borderBottom: `1px solid ${COLOR.line}` }}>
      <div style={{ display: "flex", alignItems: "baseline", gap: SPACE(2), flexWrap: "wrap" }}>
        <span style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink, { flex: 1 })}>{label}</span>
        <span style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink)}>{value}</span>
        {sub && <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{sub}</span>}
      </div>
      {bar(C.co.earn.mine, mine, true)}
      {med != null && bar(C.why.srcInd, med, false)}
    </div>
  );
}

export function ValueTab({ load, s, store, onMore }) {
  const V = C.co.value;
  const co = load.coByT.get(s.t) || null;
  const group = groupOf(load.data.stocks, s);
  const r = valueTile(s, group);
  const fine = useMemo(() => fineGroupOf(load.data.stocks, s), [load, s]);   // a US fine group under 5 companies (data.json indFine)
  const fewWhy = useMemo(() => (r.rule === "few" ? valueFewWhy(load.data.stocks, s) : null), [load, s, r.rule]);   // question 5 (12-23)
  const per = num(s.per);
  // statements not in won (corp.json stmtCur): no PER · PBR, so no basis line, date line or 자세히 for them
  // The same with the unit check (unitChk).
  const cur = stmtNotWonFor(s, co) || unitHeldFor(s, co);
  // #262 (Jack, 2026-12-16 E1): PER · EPS · ROE blanked by the owners' profit check (fix.js nioNaFor): PER "–" with his line
  // 2026-12-30 (Jack's answer 4, line 4c): PER blanked because one 사업보고서 covers under 12 months (fix.js perShortFor): the same "–" with
  // line 4c, the tab's one line (its 지금 가격이 가정하는 것 card is left out: impliedGrowth "short")
  const shortV = per == null && !cur && !fcurBlank(s) && perShortFor(s);
  const naV = (per == null && !cur && !fcurBlank(s) && nioNaFor(s)) || shortV;
  // US statements not in dollars (data.json fcur): PBR · PER as "–" under their labels, the reason under them, no date or 자세히
  const fc = fcurBlank(s);
  // a PBR that rounds to 0.00 (data.json pbrZero, Jack 2026-11-13): PBR – with its line under it; PER as usual (and its date)
  const p0 = pbrZeroOf(s);
  // a foreign company's PBR · PER that did not match its own totals (data.json fgnCut, Jack 2026-11-14): each "–" under its label,
  // the line once under them; no date line when neither number is left
  const gP = fgnBlank(s, "pbr"), gE = fgnBlank(s, "per");
  const gAll = (gP || gE) && (gP || r.pbr == null) && (gE || per == null) && !p0;
  // #181 switch-on (Jack, 2026-11-27): with the pipeline's switch on, one of PBR · PER can be back from whole-company totals
  // (data.json fcurTot) while the other is not. Each blank one keeps its "–" with its own line: the currency line (cP · cE) or, for
  // a PER whose two net-income figures disagree (Sony, data.json fcurNi), Jack's line co.fcurNi (nE). A converted one shows as
  // usual with the converted line under the card it is in (conv). With the switch off none of these is ever true (fc as before).
  const cP = !fc && fcurBlankOf(s, "pbr"), cE = !fc && fcurBlankOf(s, "per"), nE = fcurNiOf(s);
  const cAll = (cP || cE || nE) && (cP || r.pbr == null) && (cE || nE || per == null);
  const conv = fcurTotOf(s).some((k) => FCUR_TOT_CONV.includes(k));
  const perMed = useMemo(() => indMedian(group, (x) => num(x.per)), [group]);
  const head = r.rule === "na" ? null : V.head[r.rule];
  const sub = V.sub[r.rule] || null;
  const risk = riskTile(s);
  const bandLine = riskBandText(s, risk, true);
  const riskWhyK = risk.rule === "na" && !pxBadFor(s, co) ? riskWhyOf(s, risk) : null;
  const riskWhy = riskWhyK && (riskWhyK === "short" ? C.co.tiles.riskShort : C.co.tiles.riskBigSe) ? riskWhyK : null;
  const a = assumeOf(store.data, s.t) || { disc: DCF.disc, term: DCF.term };
  const st = useMemo(() => pbrStrip(s, group), [s, group]);
  // v19.3e (board CoValue2): with an industry to compare (a median from 5 or more companies), PBR and PER sit in one card
  // "업종 {n}개 회사와 비교" with a bar each for 이 회사 and 업종, then the 업종 안 PBR 위치 strip. Otherwise as before.
  const compare = r.med != null && st && V.compare && V.where && C.co.earn.mine && C.why.srcInd;
  const pbrSub = r.med != null && V.indMed ? fill(V.indMed, { x: nf(r.med, 2) }) : null;
  const perSub = perMed && V.indMed ? fill(V.indMed, { x: nf(round(perMed.med, 1), 1) }) : null;
  return (
    <div data-ui-v2="co-value" data-rule={r.rule}>
      <Card>
        {head && <H>{head}</H>}
        {head && sub && <p style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { marginTop: SPACE(1) })}>{sub}</p>}
        {/* design chat item 2 (Jack, 2026-12-17): "업종과 비교할 자료가 부족해요" because the company's own fine industry group has fewer than
            5 US companies and it has no group to compare with (company.js fineGroupOf, data.json indFine): his line under the headline */}
        {head && r.rule === "few" && fine && V.fine && <Note data-ui-v2="co-value-fine">{V.fine}</Note>}
        {/* Jack's 12-23 answers, question 5: the same headline with no reason under it (CRH · MLM · VMC, and a group whose other figures
            are missing): the line for its true reason (fixnote.jsx valueFewWhy), once; never beside the fine-group line above */}
        {head && fewWhy && !(fine && V.fine) && <Note data-ui-v2="co-value-few-why" data-why={fewWhy.why}>{fewWhy.text}</Note>}
        {/* statements not in won (corp.json stmtCur): no PBR · PER; the reason where they would be */}
        <StmtCurNote s={s} co={co} style={head ? undefined : { marginTop: 0 }} />
        <UnitChkNote s={s} co={co} style={head ? undefined : { marginTop: 0 }} />
        <NoStmtNote s={s} co={co} style={head ? undefined : { marginTop: 0 }} />
        {/* say-why 16 (Jack, 2026-12-13): no PBR because the report data has no equity to make a BPS from (company.js pbrMissingOf) */}
        {r.rule === "na" && C.co.tiles.pbrMissing && pbrMissingOf(s, co, r) && (
          <Note data-ui-v2="co-pbr-missing" style={head ? undefined : { marginTop: 0 }}>{C.co.tiles.pbrMissing}</Note>
        )}
        {/* 2026-12-23 (Jack): a US company whose equity is below zero, ROE and PBR both blanked by the daily run (company.js
            roePbrNegOf): the 12-16 line in pbrNeg's place (one line per place) */}
        {C.co.tiles.roePbrNeg && roePbrNegOf(s, r) && (
          <Note data-ui-v2="co-roe-pbr-neg" style={head ? undefined : { marginTop: 0 }}>{C.co.tiles.roePbrNeg}</Note>
        )}
        {/* say-why 18c · 19 (Jack, 2026-12-15): no PBR because the company's equity is below zero (company.js pbrNegOf) */}
        {r.rule === "na" && C.co.tiles.pbrNeg && pbrNegOf(s, co, r) && (
          <Note data-ui-v2="co-pbr-neg" style={head ? undefined : { marginTop: 0 }}>{C.co.tiles.pbrNeg}</Note>
        )}
        {!compare && r.rule !== "na" && r.rule !== "few" && <Strip s={s} group={group} />}
        {!compare && !cur && !fc && (
          <Stats>
            {r.pbr != null && <Stat data-ui-v2="co-pbr" label="PBR" value={timesText(r.pbr, 2)} sub={pbrSub} />}
            {p0 && <Stat data-ui-v2="co-pbr" data-blank="pbr0" label="PBR" value="–" />}
            {gP && <Stat data-ui-v2="co-pbr" data-blank="fgn" label="PBR" value="–" />}
            {cP && <Stat data-ui-v2="co-pbr" data-blank="fcur" label="PBR" value="–" />}
            {per != null && <Stat data-ui-v2="co-per" label="PER" value={timesText(per, 1)} sub={perSub} />}
            {naV && <Stat data-ui-v2="co-per" data-blank={shortV ? "perShort" : "nioNa"} label="PER" value="–" />}
            {gE && <Stat data-ui-v2="co-per" data-blank="fgn" label="PER" value="–" />}
            {(cE || nE) && <Stat data-ui-v2="co-per" data-blank={nE ? "fcurNi" : "fcur"} label="PER" value="–" />}
          </Stats>
        )}
        {!compare && p0 && <PbrZeroNote s={s} />}
        {/* with an industry to compare, PER sits in the compare card; when it was blanked, its "–" stays here */}
        {compare && gE && <Stats><Stat data-ui-v2="co-per" data-blank="fgn" label="PER" value="–" /></Stats>}
        {/* #262 (Jack, 2026-12-16 E1): PER · EPS · ROE blanked by the owners' profit check: PER's "–" here, his line under it */}
        {compare && naV && <Stats><Stat data-ui-v2="co-per" data-blank={shortV ? "perShort" : "nioNa"} label="PER" value="–" /></Stats>}
        {compare && (cE || nE) && <Stats><Stat data-ui-v2="co-per" data-blank={nE ? "fcurNi" : "fcur"} label="PER" value="–" /></Stats>}
        {(gP || gE) && !cur && <FgnCutNote s={s} fields={["pbr", "per"]} />}
        {/* #181 switch-on: the blank one's own line (currency · Sony), and the converted line when no compare card holds the numbers */}
        {(cP || cE) && <FcurNote s={s} />}
        {nE && <FcurNiNote s={s} />}
        {conv && !compare && <FcurTotNote s={s} md={priceMd(load, s)} />}
        {/* US statements not in dollars (data.json fcur): PBR · PER keep their labels with –, the reason right under them */}
        {fc && (
          <>
            <Stats>
              <Stat data-ui-v2="co-pbr" data-blank="fcur" label="PBR" value="–" />
              <Stat data-ui-v2="co-per" data-blank="fcur" label="PER" value="–" />
            </Stats>
            <FcurNote s={s} />
          </>
        )}
        {/* #262 review N3: not beside a PER the owners' profit check blanked (naV) */}
        {!usOf(s) && !cur && !naV && valueBasis(co, perEndsFor(load)) && <Src data-ui-v2="co-value-basis">{valueBasis(co, perEndsFor(load))}</Src>}
        <EpsFixNote s={s} show={(epsFixFor(s) && per != null && !compare) || naV} />
        {!cur && !fc && !gAll && !cAll && <DateLine date={lineDate(load, s)} fresh={load.fresh} />}
      </Card>
      {compare && (
        <Card data-ui-v2="co-compare" data-n={compareN(st.co, per != null ? perCo(perMed) : null)}>
          <CardHead icon="tag" tone="value" title={fill(V.compare, { n: compareN(st.co, per != null ? perCo(perMed) : null) })} />
          <CompareRow id="co-pbr" label="PBR" mine={r.pbr} med={r.med} value={timesText(r.pbr, 2)} sub={pbrSub} />
          {per != null && <CompareRow id="co-per" label="PER" mine={per} med={perMed ? perMed.med : null} value={timesText(per, 1)} sub={perSub} />}
          <Strip s={s} group={group} inCard />
          {/* 2026-11-08 (Jack): PER sits in this card when there is an industry to compare (v19.3e) */}
          <EpsFixNote s={s} show={epsFixFor(s) && per != null} />
          {/* #181 switch-on: PBR · PER converted from whole-company totals sit in this card: their line once, here */}
          {conv && <FcurTotNote s={s} md={priceMd(load, s)} />}
        </Card>
      )}
      {!usOf(s) && <Dcf load={load} s={s} co={co} a={a} onTry={onMore} />}
      {/* say-why 25 (Jack, 2026-12-13): a US company has no 지금 가격이 가정하는 것 until US filings (SEC) are added: his line in its place */}
      {usOf(s) && C.co.dcf.usLater && <Card data-ui-v2="co-dcf-us"><Note data-ui-v2="co-dcf-us-line" style={{ marginTop: 0 }}>{C.co.dcf.usLater}</Note></Card>}
      {/* 과거 주가 기록 오류 (pxBad): the beta was blanked; no 출렁임 card even if a beta came through (the header says why) */}
      {/* 2026-11-14 evening (Jack): the 52주 range shows, so the blanked beta says so where the 출렁임 card would be, under its label */}
      {pxBadPartFor(s, co) && C.co.tiles.label.risk && pxBadOneText(s, co, "beta") && (
        <Card data-ui-v2="co-risk" data-rule="pxbad">
          <CardHead icon="umbrella" tone="risk" title={C.co.tiles.label.risk} />
          <p data-ui-v2="co-risk-px" style={tx(SIZE.h3, WEIGHT.heavy, COLOR.ink, { marginTop: SPACE(2) })}>–</p>
          <PxBadOneNote s={s} co={co} field="beta" style={{ marginTop: SPACE(1) }} />
        </Card>
      )}
      {risk.rule !== "na" && C.co.risk[risk.rule] && !pxBadFor(s, co) && (
        <Card data-ui-v2="co-risk" data-rule={risk.rule} data-beta={risk.beta} data-lo={risk.band ? risk.band.lo : ""} data-hi={risk.band ? risk.band.hi : ""}>
          <CardHead icon="umbrella" tone="risk" title={C.co.risk[risk.rule]} />
          {bandLine && <p data-ui-v2="co-risk-band" style={tx(SIZE.sm, WEIGHT.semi, COLOR.ink, { marginTop: SPACE(2) })}>{bandLine}</p>}
          {bandLine && riskBandNote(risk) && <Note>{riskBandNote(risk)}</Note>}
        </Card>
      )}
      {/* say-why 14 (Jack, 2026-12-13): no 출렁임 card because there is no beta to show (company.js riskWhyOf: a price record too short
          for one, or an error too big); his line where the card would be, under the tile's label. Not for a stock the pipeline marked
          (pxBad · spNo: its own line). */}
      {riskWhy && C.co.tiles.label.risk && (
        <Card data-ui-v2="co-risk-why" data-why={riskWhy}>
          <CardHead icon="umbrella" tone="risk" title={C.co.tiles.label.risk} />
          <Note data-ui-v2="co-risk-why-line">{riskWhy === "short" ? C.co.tiles.riskShort : C.co.tiles.riskBigSe}</Note>
        </Card>
      )}
      {!cur && !fc && C.co.valueMore.title && <MoreLink id="co-value-more" label={V.more} onClick={onMore} />}
    </div>
  );
}

function Scatter({ s, group, small, fine, load }) {
  const M = C.co.map;
  const m = useMemo(() => roePbrMap(s, group), [s, group]);
  // line 5 short (Jack, 2026-12-30, answer 5a: "on a map axis"): a Korean map's ROE axis ends with the 사업보고서 year and its PBR axis
  // with the quarter-end of the equity, only when every point on it has those same periods (company.js mapPeriods)
  const PD = C.co.period || {};
  const ax = !usOf(s) && m ? mapPeriods(load, m) : null;
  // design chat item 2 (Jack, 2026-12-17): no map because the company's own fine industry group has fewer than 5 US companies and it has
  // no group to draw one from (company.js fineGroupOf · roePbrMapFine, data.json indFine): the card keeps its title, with his line
  if (!m && !small && all(M.title, M.fine) && roePbrMapFine(s, fine)) {
    return (
      <Card data-ui-v2="co-map-fine">
        <CardHead icon="chart-scatter" tone="value" title={M.title} />
        <Note data-ui-v2="co-map-fine-line">{M.fine}</Note>
      </Card>
    );
  }
  // say-why 46 (Jack, 2026-12-15, answer 9b): no map only because fewer than 5 other companies of the group have both numbers
  // (company.js roePbrMapFew): the card keeps its title, with his line in the chart's place. 2026-12-16 (Jack's 12-16 answers, H): the
  // same for a company whose group the daily run dropped because it has fewer than 5 companies (company.js roePbrMapFewSmall)
  if (!m && all(M.title, M.few) && (roePbrMapFew(s, group) || roePbrMapFewSmall(s, small))) {
    return (
      <Card data-ui-v2="co-map-few">
        <CardHead icon="chart-scatter" tone="value" title={M.title} />
        <Note data-ui-v2="co-map-few-line">{M.few}</Note>
      </Card>
    );
  }
  // 12-16 (Jack, answer H): no map only because exactly one other company of the group has a ROE beyond the map's ±100%
  // (company.js roePbrMapOneFar): the card keeps its title, with his line in the chart's place
  if (!m && all(M.title, M.oneFar) && roePbrMapOneFar(s, group)) {
    return (
      <Card data-ui-v2="co-map-far">
        <CardHead icon="chart-scatter" tone="value" title={M.title} />
        <Note data-ui-v2="co-map-far-line">{M.oneFar}</Note>
      </Card>
    );
  }
  if (!m || !all(M.title, M.x, M.y, M.line, M.aria)) return null;
  const W = 320, Hh = 220, P = 24;
  const xs = m.pts.map((p) => p.x), ys = m.pts.map((p) => p.y);
  const x0 = Math.min(0, ...xs), x1 = Math.max(...xs, 1), y1 = Math.max(...ys) * 1.1;
  const sx = (x) => P + ((x - x0) / (x1 - x0 || 1)) * (W - 2 * P), sy = (y) => Hh - P - (y / (y1 || 1)) * (Hh - 2 * P);
  const lineY = (x) => Math.max(0, Math.min(y1, m.a + m.b * x));
  const [lx0, lx1] = m.range;                                         // the line only over the peers' ROE range
  const me = m.pts.find((p) => p.mine);
  return (
    <Card data-ui-v2="co-map" data-pos={m.pos} data-n={m.n} data-co={m.co}>
      <CardHead icon="chart-scatter" tone="value" title={M.title} />
      <svg viewBox={`0 0 ${W} ${Hh}`} width="100%" role="img" aria-label={fill(M.aria, { ind: s.indName, n: m.co, roe: p1(me.x), pbr: nf(me.y, 2) })}
        style={{ display: "block", marginTop: SPACE(3), maxWidth: 480, marginLeft: "auto", marginRight: "auto" }}>
        <line x1={P} y1={Hh - P} x2={W - P} y2={Hh - P} style={{ stroke: COLOR.border }} />
        <line x1={P} y1={P} x2={P} y2={Hh - P} style={{ stroke: COLOR.border }} />
        <line x1={sx(lx0)} y1={sy(lineY(lx0))} x2={sx(lx1)} y2={sy(lineY(lx1))} style={{ stroke: COLOR.text2 }} strokeDasharray="4 4" />
        {m.pts.filter((p) => !p.mine).map((p) => <circle key={p.t} cx={sx(p.x)} cy={sy(p.y)} r={4} style={{ fill: COLOR.text3 }} opacity={0.45} />)}
        <circle cx={sx(me.x)} cy={sy(me.y)} r={7} style={{ fill: COLOR.ink, stroke: COLOR.surface }} strokeWidth={2} />
      </svg>
      <div style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { marginTop: SPACE(1) })}>
        <div>{M.x}{ax && PD.year && <span data-ui-v2="co-map-x-period">{" · "}{fill(PD.year, { fy: ax.fy })}</span>}</div>
        <div>{M.y}{ax && PD.quarter && <span data-ui-v2="co-map-y-period">{" · "}{fill(PD.quarter, { y: ax.y, q: ax.q })}</span>}</div>
        <div>{M.line}</div>
      </div>
      {M[m.pos] && <p style={tx(SIZE.xs, WEIGHT.semi, COLOR.ink, { marginTop: SPACE(2) })}>{M[m.pos]}</p>}
      {/* say-why 46 (Jack, 2026-12-13): the company's ROE lies outside the peers' ROE range, so no sentence: why, in its place */}
      {m.pos === "out" && M.outWhy && <Note data-ui-v2="co-map-out">{M.outWhy}</Note>}
      <EpsFixNote s={s} show={epsFixFor(s)} />
    </Card>
  );
}

function Calc({ load, s, store, setStoreData }) {
  const K = C.co.calc, D = C.co.dcf;
  const co = load.coByT.get(s.t) || null;
  const saved = assumeOf(store.data, s.t);
  const [a, setA] = useState(() => saved || { disc: DCF.disc, term: DCF.term });
  const [done, setDone] = useState(false);
  const r = impliedGrowth(s, co, a);
  if (usOf(s) || r.why === "notReady" || r.why === "us" || r.why === "short" || !all(K.title, K.intro, K.disc, K.term, K.result)) return null;
  if (r.why === "basis") {                     // 2026-11-08: as the 가치 tab's card (no numbers, the PER/EPS line)
    if (epsBasisCardGone(s)) return null;
    return (
      <Card data-ui-v2="co-calc" data-g="" data-edge="basis">
        <CardHead icon="calculator" tone="value" title={K.title} />
        <EpsFixNote s={s} show />
      </Card>
    );
  }
  const set = (k, v) => { setDone(false); setA((x) => ({ ...x, [k]: v })); };
  const slider = (k, label, [lo, hi]) => (
    <label style={{ display: "block", marginTop: SPACE(3) }}>
      <span style={{ display: "flex", justifyContent: "space-between", ...tx(SIZE.xs, WEIGHT.bold, COLOR.ink) }}><span>{label}</span><span>{pctText(a[k])}</span></span>
      <input type="range" min={lo} max={hi} step={DCF.step} value={a[k]} aria-label={label} onChange={(e) => set(k, Number(e.target.value))}
        style={{ width: "100%", minHeight: TOUCH, accentColor: COLOR.ink }} />
    </label>
  );
  const res = r.g != null ? fill(K.result, { g: rateText(round(r.g, 1)) }) : r.edge === "low" ? D.low : r.edge === "high" ? D.high : D.loss;
  const inputs = r.g != null ? dcfInputs(r) : null;
  const save = () => {
    const next = withAssume(store.data, s.t, a, todayKst(), Date.now());
    if (next) { setStoreData(next); setDone(true); } else console.warn("[v2] assumption not saved for " + s.t);
  };
  return (
    <Card data-ui-v2="co-calc" data-disc={a.disc} data-term={a.term} data-g={r.g != null ? round(r.g, 1) : ""}>
      <CardHead icon="calculator" tone="value" title={K.title} />
      <p style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { marginTop: SPACE(2) })}>{K.intro}</p>
      {slider("disc", K.disc, DCF.discRange)}
      {slider("term", K.term, DCF.termRange)}
      {res && <div data-ui-v2="co-calc-result" style={{ marginTop: SPACE(3), background: COLOR.page, borderRadius: RADIUS.sm, padding: SPACE(3), ...tx(SIZE.sm, WEIGHT.heavy, COLOR.ink) }}>{res}</div>}
      {inputs && <Src>{inputs}</Src>}
      <EpsFixNote s={s} show={epsFixFor(s)} />
      {K.save && store.writable && (
        <div style={{ marginTop: SPACE(3) }}>
          <Button kind="secondary" onClick={save}>{done && K.saved ? K.saved : K.save}</Button>
        </div>
      )}
      {store.refused && <Note tone="watch" data-ui-v2="store-refused">{C.plan.badInput}</Note>}
    </Card>
  );
}

function RatioRow({ label, mean, value, med, calc, first }) {
  const { preview } = useMode();
  return (
    <div data-ui-v2="co-ratio" style={{ padding: `${SPACE(3)}px 0`, borderTop: first ? "none" : `1px solid ${COLOR.line}` }}>
      <div style={{ display: "flex", alignItems: "center", gap: SPACE(1) }}>
        <span style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink)}>{label}</span>
        {!preview && C.menu.glossary && (
          <a href={OLD_LINKS.glossary} aria-label={C.menu.glossary} style={{ ...tap, display: "inline-flex", alignItems: "center", justifyContent: "center", width: TOUCH - 12, height: TOUCH - 12 }}>
            <Icon name="info" size={16} tone="off" />
          </a>
        )}
        <span style={{ flex: 1 }} />
        <span style={tx(SIZE.body, WEIGHT.heavy, COLOR.ink)}>{value}</span>
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", gap: SPACE(2), ...tx(SIZE.xs, WEIGHT.regular, COLOR.text2) }}>
        <span>{mean}</span>{med && <span style={{ whiteSpace: "nowrap" }}>{med}</span>}
      </div>
      {calc && <div data-ui-v2="co-receipt" style={{ marginTop: SPACE(2), border: `1px dashed ${COLOR.border}`, borderRadius: RADIUS.sm, padding: `${SPACE(2)}px ${SPACE(3)}px`, ...tx(SIZE.xs, WEIGHT.bold, COLOR.ink) }}>{calc}</div>}
    </div>
  );
}

export function ValueMore({ load, s, store, setStoreData, pad, onBack, backLabel }) {
  const V = C.co.valueMore;
  const co = load.coByT.get(s.t) || null;
  const group = groupOf(load.data.stocks, s);
  const r = valueTile(s, group);
  const per = num(s.per);
  const perMed = indMedian(group, (x) => num(x.per));
  const corpOf = (x) => load.coByT.get(x.t) || null;
  const oneShort = perShortFor(s);           // line 4c: one 사업보고서 covers under 12 months
  // the industry medians leave out a peer with that mark too (its EV/EBITDA · P/CF is one period's figure over today's price)
  const peerCo = (x) => { const c = corpOf(x); return c && !perShort(c) ? c : {}; };
  const evMed = !usOf(s) ? indMedian(group, (x) => num(peerCo(x).evE)) : null;
  const pcfMed = !usOf(s) ? indMedian(group, (x) => num(peerCo(x).pcf)) : null;
  const med = (m, d = 1) => (m && V.med ? fill(V.med, { x: nf(round(m.med, d), d) }) : null);
  const kr = !usOf(s);
  const pbrR = kr ? receipt(s.price, s.bps, s.pbr, 2) : null;
  const perR = kr ? receipt(s.price, s.eps, s.per, 1) : null;
  const won = (v) => fill(C.app.won, { n: nf(Math.round(v)) });
  // US statements not in dollars (data.json fcur): PBR · PER keep their rows with –, the reason under them, no date line
  const fc = fcurBlank(s);
  const p0 = pbrZeroOf(s);                    // PBR that rounds to 0.00 (data.json pbrZero): PBR row –, the line under the rows
  // a foreign company's PBR · PER that did not match its own totals (data.json fgnCut): their rows –, the line under the rows
  const gP = fgnBlank(s, "pbr"), gE = fgnBlank(s, "per");
  const gAll = (gP || gE) && (gP || r.pbr == null) && (gE || per == null) && !p0;
  // #181 switch-on (2026-11-27): each of PBR · PER on its own, as on the 가치 tab (ValueTab: cP · cE currency, nE Sony, conv converted)
  const cP = !fc && fcurBlankOf(s, "pbr"), cE = !fc && fcurBlankOf(s, "per"), nE = fcurNiOf(s);
  const cAll = (cP || cE || nE) && (cP || r.pbr == null) && (cE || nE || per == null);
  const conv = fcurTotOf(s).some((k) => FCUR_TOT_CONV.includes(k));
  // 2026-12-23 (Jack): a US company whose equity is below zero, ROE and PBR both blanked by the daily run (company.js usNegEqOf): the
  // 12-16 line once in the ratios card, where the PBR row would be (the card shows for it even when no other row is left)
  const negV = usNegEqOf(s) === "both" && !!C.co.tiles.roePbrNeg;
  const rows = fc ? [V.mean.pbr ? { label: "PBR", mean: V.mean.pbr, value: "–" } : null, V.mean.per ? { label: "PER", mean: V.mean.per, value: "–" } : null].filter(Boolean) : [
    p0 && V.mean.pbr ? { label: "PBR", mean: V.mean.pbr, value: "–" } : null,
    gP && V.mean.pbr ? { label: "PBR", mean: V.mean.pbr, value: "–" } : null,
    cP && V.mean.pbr ? { label: "PBR", mean: V.mean.pbr, value: "–" } : null,
    r.pbr != null && V.mean.pbr ? { label: "PBR", mean: V.mean.pbr, value: timesText(r.pbr, 2), med: r.med != null && V.med ? fill(V.med, { x: nf(r.med, 2) }) : null,
      calc: pbrR && V.calcPbr ? fill(V.calcPbr, { p: won(pbrR.price), b: won(pbrR.per), x: nf(pbrR.value, 2) }) : null } : null,
    per != null && V.mean.per ? { label: "PER", mean: V.mean.per, value: timesText(per, 1), med: med(perMed),
      calc: perR && V.calcPer ? fill(V.calcPer, { p: won(perR.price), e: won(perR.per), x: nf(perR.value, 1) }) : null } : null,
    gE && V.mean.per ? { label: "PER", mean: V.mean.per, value: "–" } : null,
    (cE || nE) && V.mean.per ? { label: "PER", mean: V.mean.per, value: "–" } : null,
    // line 4c (Jack, 2026-12-30): EV/EBITDA and P/CF of a company whose 사업보고서 covers under 12 months are left out (one period's profit or
    // cash flow over today's price), keyed on the mark; the page's line 4c (under the rows, for PER's blank) says why
    kr && co && !oneShort && num(co.evE) != null && V.mean.evE ? { label: "EV/EBITDA", mean: V.mean.evE, value: timesText(co.evE, 1), med: med(evMed) } : null,
    kr && co && !oneShort && num(co.pcf) != null && all(V.mean.pcf, V.pcf) ? { label: V.pcf, mean: V.mean.pcf, value: timesText(co.pcf, 1), med: med(pcfMed) } : null,
  ].filter(Boolean);
  return (
    <Page pad={pad}>
      <AppBar onBack={onBack} backLabel={backLabel} />
      <div data-ui-v2="co-value-more" data-t={s.t}>
        {V.title && <ScreenTitle sub={V.intro || undefined}>{fill(V.title, { name: s.nk })}</ScreenTitle>}
        {/* statements not in won (corp.json stmtCur): no ratios to list; the reason where they would be */}
        <StmtCurNote s={s} co={co} />
        <UnitChkNote s={s} co={co} />
        {/* 2026-11-19 (Jack; review S1): a Korean stock at its last confirmed close (pxd): the receipts ("{p}원"), the map and the
            calculator below all use that close — his line once, at the top of the page */}
        <KrOwnCloseLine load={load} s={s} />
        {(rows.length > 0 || negV) && V.ratios && (
          <Card data-ui-v2="co-ratios">
            <CardHead icon="tag" tone="value" title={V.ratios} />
            {rows.length > 0 && <div style={{ marginTop: SPACE(2) }}>{rows.map((x, i) => <RatioRow key={x.label} {...x} first={i === 0} />)}</div>}
            {negV && <Note data-ui-v2="co-value-more-negeq">{C.co.tiles.roePbrNeg}</Note>}
            {/* #262 review N3: not when the owners' profit check blanked PER (its line below says so) */}
            {!usOf(s) && !(num(s.per) == null && (nioNaFor(s) || perShortFor(s))) && valueBasis(co, perEndsFor(load)) && <Src>{valueBasis(co, perEndsFor(load))}</Src>}
            {/* 공시 단위 고침 (corp.json unitFix): the receipts above use a quarterly report read in the right unit; Jack's approved
                line (co.unitFix, 2026-11-13), here on 가치 자세히 only */}
            {!usOf(s) && co && Array.isArray(co.unitFix) && co.unitFix.length > 0 && C.co.unitFix && <Note data-ui-v2="unit-fix">{C.co.unitFix}</Note>}
            <EpsFixNote s={s} show={(epsFixFor(s) && rows.some((x) => x.label === "PER")) || (num(s.per) == null && (nioNaFor(s) || perShortFor(s)))} />
            {p0 && <PbrZeroNote s={s} />}
            {(gP || gE) && <FgnCutNote s={s} fields={["pbr", "per"]} />}
            {(cP || cE) && <FcurNote s={s} />}
            {nE && <FcurNiNote s={s} />}
            {conv && <FcurTotNote s={s} md={priceMd(load, s)} />}
            {fc ? <FcurNote s={s} /> : gAll || cAll || !rows.length ? null : <DateLine date={lineDate(load, s)} fresh={load.fresh} />}
          </Card>
        )}
        <Scatter s={s} group={group} small={smallGroupOf(load.data.stocks, s)} fine={fineGroupOf(load.data.stocks, s)} load={load} />
        <Calc load={load} s={s} store={store} setStoreData={setStoreData} />
      </div>
      <Footer />
    </Page>
  );
}

// ================= 배당 =================
// KR (Jack, 2026-11-05): the yield and the 100만원 line both use the latest 사업보고서's dividend per share over today's
// close (engine.js krYieldToday, company.js perMillionKr), so they always agree; a dps that fails the cross-check with the report's
// own yield shows neither. The per-share figure only when it passes (divKr dpsOk); the 3-year bars and the trend headline
// only with engine.js KR_DIV_TREND on (off until the history is split-adjusted). 배당성향 on one basis (payout).
// v19.1b data (engine.exactData): the yield is the pipeline's verified dyt, the per-share figure and the bars are on
// today's share basis (dps3a: a report year before a split divided by its exact factor), and the trend headline and bars
// show for every comparable stock (divSt same · adj · zero; nc · nd -> 배당을 줘요, no bars). The bars show the years the
// data has (Part O.3 of the v19.3 spec), at least two. Jack, 2026-12-16 evening (#249): an nc payer whose only unreadable year is
// the year two back (engine.divTwoYears) gets the trend and two bars, with co.div.twoYears naming the year left out.
// US: Yahoo's yield only (no per-share dividend in the data until v19.2).
// The payout as won out of 100원 of profit: whole won, one decimal when the whole number would be 0 or 100 (0.3원 is not
// 0원, 99.6원 is not all of it). -> { x, y } as shown text.
export function payoutWon(pct) {
  const w = Math.round(pct);
  const d = w <= 0 || w >= 100 ? 1 : 0;
  const x = Math.round(pct * 10 ** d) / 10 ** d;
  const y = Math.round((100 - x) * 10 ** d) / 10 ** d;
  return { x: nf(x, d), y: nf(y, d), rest: y > 0 };            // rest false: "나머지 0원" is not said
}
const warnedPayout = new Set();
const HID_UI = { shareHidden: "co-div-share-hidden", rightsHidden: "co-div-rights-hidden", dataHidden: "co-div-data-hidden",
  missingHidden: "co-div-missing-hidden", periodHidden: "co-div-period-hidden", periodShort: "co-div-period-short", periodWait: "co-div-period-wait",
  shareChanged: "co-div-nc-hidden" };
export function DivTab({ load, s }) {
  const Dv = C.co.div;
  const co = load.coByT.get(s.t) || null;
  const us = usOf(s);
  const r = us ? divUs(s) : divKr(s, co);
  const hidLine = us ? null : divHiddenLine(s, co);         // v19.1j: the hidden-yield reason line's copy key (company.js), or null
  // 2026-11-23 (Jack, 11-19 Q6): a 차등배당 company's 소액주주 dividend and yield, labelled, with its line in the hidden-yield line's place
  // (company.js divSmallView: the switch in smallcfg.js and both lines approved; never beside an all-holder yield)
  const small = us || r.yieldPct != null || !all(Dv.smallBasis, Dv.smallLine) ? null : divSmallView(s, co);
  // US statements not in dollars (data.json fcur): the yield was not computed — 배당수익률 – with the reason under it, never
  // 자료가 없어요 (keyed on the data, src/v2/fcur.js)
  const fc = us && fcurDyBlank(s);
  // a foreign company's yield that did not match the dividends it paid (data.json fgnCut, Jack 2026-11-14): 배당수익률 – with
  // its own line under it, never 자료가 없어요
  const fg = us && !fc && fgnBlank(s, "dy");
  // na (the per-share figures disagree with the report's yield, or are missing): the tile's own phrase, never an empty card
  // KR payer (trend off): the tile's own phrase 배당을 줘요 (Jack, 2026-11-05); US keeps 배당을 주는 회사예요
  const head = fc || fg ? null : r.rule === "na" ? C.co.tiles.na : r.rule === "noPrev" ? C.co.tiles.div.noPrev
    : r.rule === "streak" ? (Dv.head.streak ? fill(Dv.head.streak, { n: r.n }) : null)
    : r.rule === "pays" ? (us ? Dv.head.pays : C.co.tiles.div.pays) : Dv.head[r.rule];
  const md = priceMd(load, s);
  const fy = us ? null : r.fy;
  // KR (Jack, 2026-11-05): 1,000,000 ÷ today's close × the report's dividend per share (company.js perMillionKr); US: Yahoo's yield
  // (v19.1b data: perMillionKr can also read corp.json's dps3a, but a verified dyt only exists with data.json's own dps3a,
  // so this call needs no corp row; tests/test_v2_company.py pins this line.)
  const pm = r.rule === "none" ? null : us ? perMillionView(r.yieldPct) : perMillionKr(s);
  // 2026-12-24 (#293 review N2): a short-period payer's full-year yield (divKr year): the card says how its dividend was made with line 1b
  // (co.div.periodYear), not a report year (the figure is the past 12 months' dividends, not one 사업보고서's)
  const basis = us ? Dv.basisUs : r.year ? (Dv.periodYear ? fill(Dv.periodYear, { n: r.year.n }) : null) : Dv.basisKr && fy ? fill(Dv.basisKr, { fy }) : null;  // #293 round-2 N4: never the 사업보고서 line under a 12-month figure
  const po = us ? null : payout(s, co);
  if (po && po.out != null && !warnedPayout.has(s.t)) {
    warnedPayout.add(s.t);
    console.warn(`[v2] payout ratio not shown for ${s.t}: ${po.out.toFixed(1)}% is outside 0-100% (${exactData() ? "cash dividends" : "dividend x shares"} / net income, ${po.fy})`);
  }
  const showDps = !us && r.dpsOk && r.dps != null && r.dps > 0;
  // 2026-12-24 (Jack, 2026-12-23, A3 · line 1b): a short-period payer's full-year yield (divKr year): the dividends of the past 12 months it
  // adds, per share, as 1주당 1년 배당 with line 1b under it (no report year: the figure is not one 사업보고서's), never bars or a trend
  const yr = !us && r.year && r.year.sum > 0 && Dv.dps && Dv.periodYear ? r.year : null;
  const years = showDps && r.d3 && fy ? [2, 1, 0].filter((i) => r.d3[i] != null).map((i) => ({ year: fy - i, v: r.d3[i] })) : [];
  const bars = years.length >= 2 ? years : null;
  const adjYears = bars && r.adjYears ? r.adjYears.filter((y) => bars.some((b) => b.year === y)) : [];   // earlier bars recalculated
  const line = pm ? (pm.under ? Dv.under1000 : Dv.perYear ? fill(Dv.perYear, { x: manWon(pm.won) }) : null) : null;
  // v19.3e (board CoDiv2, wording Jack 2026-11-08): the coin picture labelled "100만원어치" with its sentence under it. Korea:
  // "100만원어치면 지난 1년 배당으로 약 {x}이에요." (the 사업보고서 dividend: the past year). US: the line as before ("1년에 약 {x}"),
  // because Yahoo's yield is the current dividend rate, not the past year. Below 1,000원 the sentence as before (never "약 0원").
  const flowText = pm && !pm.under ? (us ? line : Dv.pastYear ? fill(Dv.pastYear, { x: manWon(pm.won) }) : null) : null;
  const flow = flowText && Dv.coins ? flowText : null;
  // 이익 중 얼마를 배당으로 줬나요?: the payout as "이익 100원 중 {x}원" and "나머지 {y}원은 회사에 남았어요." (whole won; one
  // decimal when the whole number would read 0 or 100).
  const ring = po && po.pct != null && all(Dv.payoutQ, Dv.payoutOf, Dv.payoutRest) ? payoutWon(po.pct) : null;
  const payWhyK = us || ring ? null : payoutWhyOf(s, co);
  const payWhy = payWhyK && (payWhyK === "over" ? Dv.payoutOver : Dv.payoutLoss) ? payWhyK : null;
  // design chat item 3 (Jack, 2026-12-17): the owners' profit check blanked this year's owners' profit, so a payer's 배당성향 card is gone
  const payNio = !us && !ring && !!Dv.payoutNio && payoutNioOf(s, co);
  // line 4c (Jack, 2026-12-30: "hide ... 배당성향"): a payer whose 사업보고서 covers under 12 months has no 배당성향 (company.js payout, its
  // profit is blanked): line 4c where the card would be, once on this tab (company.js payoutShortOf · fix.js perShortFor for the line)
  const payShort = !us && !ring && perShortFor(s) && payoutShortOf(s, co);
  return (
    <div data-ui-v2="co-div" data-cls={s.cls} data-rule={r.rule}>
      {(head || (showDps && Dv.dps) || us || small || yr) && <Card data-ui-v2="co-div-head">
        {head && <H>{head}</H>}
        {/* 자료가 없어요 for a company with no statements at all (fix.js noStmtFor, Jack 2026-11-14): why, under it */}
        <NoStmtNote s={s} co={co} show={!us && r.rule === "na"} />
        {/* say-why 17 (Jack, 2026-12-13): 자료가 없어요 because the 사업보고서's dividend per share was not found (company.js dpsMissingOf) */}
        {!us && !small && r.rule === "na" && C.co.tiles.dpsMissing && dpsMissingOf(s, co, r) && <Note data-ui-v2="co-div-dps-missing">{C.co.tiles.dpsMissing}</Note>}
        {/* v19.1i (Jack's line, 2026-11-08) and v19.1j (Jack, 2026-11-15): why the yield is hidden, by the pipeline's mark (one line at most) */}
        {/* 2026-11-23: a report per-share figure the pipeline blanked (company.js divBlankKind) — 자료가 없어요 with line 4, or 배당을 줘요 with line 3 */}
        {!us && (r.rule === "pays" || (r.rule === "na" && divBlankKind(s, co))) && !small && hidLine && Dv[hidLine] && <Note data-ui-v2={HID_UI[hidLine]}>{Dv[hidLine]}</Note>}
        {small && <Note data-ui-v2="co-div-small">{Dv.smallLine}</Note>}
        {small && Dv.dps && (
          <div data-ui-v2="co-dps-small" data-dps={small.dps} style={{ display: "flex", alignItems: "baseline", gap: SPACE(2), flexWrap: "wrap", marginTop: SPACE(3) }}>
            <span style={tx(SIZE.h1, WEIGHT.heavy, COLOR.ink)}><Amount text={fill(C.app.won, { n: nf(small.dps) })} /></span>
            <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{`${Dv.dps} · ${Dv.smallBasis}`}</span>
          </div>
        )}
        {small && Dv.dps && <Src>{yearText(fy)}</Src>}
        {yr && (
          <div data-ui-v2="co-dps-year" data-dps={yr.sum} data-n={yr.n} style={{ display: "flex", alignItems: "baseline", gap: SPACE(2), flexWrap: "wrap", marginTop: SPACE(3) }}>
            <span style={tx(SIZE.h1, WEIGHT.heavy, COLOR.ink)}><Amount text={fill(C.app.won, { n: nf(yr.sum) })} /></span>
            <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{Dv.dps}</span>
          </div>
        )}
        {yr && <Note data-ui-v2="co-div-period-year">{fill(Dv.periodYear, { n: yr.n })}</Note>}
        {showDps && Dv.dps && (
          <div data-ui-v2="co-dps" style={{ display: "flex", alignItems: "baseline", gap: SPACE(2), flexWrap: "wrap", marginTop: SPACE(3) }}>
            <span style={tx(SIZE.h1, WEIGHT.heavy, COLOR.ink)}><Amount text={fill(C.app.won, { n: nf(r.dps) })} /></span>
            <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{Dv.dps}</span>
          </div>
        )}
        {/* v19.1b data (Jack, PR #68 B3): the figure above was recalculated for a share count change; say what the report says */}
        {showDps && r.adjFrom != null && Dv.adjNote && <Note data-ui-v2="co-dps-adj">{fill(Dv.adjNote, { x: nf(r.adjFrom) })}</Note>}
        {bars && <Bars rows={bars} fmt={(v) => nf(v)} />}
        {/* Jack's decision of 2026-12-16 evening (#249): the two years that compare, and the year left out because it could not be put on today's share count (divKr leftOut) */}
        {!us && bars && bars.length === 2 && r.leftOut != null && Dv.twoYears && <Note data-ui-v2="co-div-two-years">{fill(Dv.twoYears, { y: r.leftOut })}</Note>}
        {/* say-why 11 (Jack, 2026-12-13): a yield but no bars or trend, because a year could not be put on today's share count (divShareChanged) */}
        {!us && !bars && divYearsNc(s, co, r) && Dv.yearsNc && <Note data-ui-v2="co-div-years-nc">{Dv.yearsNc}</Note>}
        {/* v19.1b data (Jack, PR #68 2022/bars): an earlier bar was recalculated for a share count change */}
        {adjYears.length > 0 && Dv.barsAdjNote && <Note data-ui-v2="co-bars-adj">{fill(Dv.barsAdjNote, { years: adjYears.join("·") })}</Note>}
        {showDps && <Src>{yearText(fy)}</Src>}
        {us && Dv.usLater && <Note>{Dv.usLater}</Note>}
      </Card>}
      {pm && all(Dv.million, line, basis) && (
        <Card data-ui-v2="co-million" data-won={pm.won ?? ""} data-under={pm.under ? "1" : ""} data-raw={pm.raw}>
          <CardHead icon="coins" tone="div" title={Dv.million} />
          {flow ? <CoinFlow label={Dv.coins} sentence={flow} />
            : <div style={tx(SIZE.h2, WEIGHT.heavy, COLOR.ink, { marginTop: SPACE(2) })}><Amount text={line} /></div>}
          <Note>{[basis, Dv.noPromise].filter(Boolean).map((x, i) => <span key={i}>{i ? " " : ""}{x}</span>)}</Note>
          <div style={{ marginTop: SPACE(2) }}><StatusChip tone="neutral">{C.plan.preTax}</StatusChip></div>
          <DateLine date={lineDate(load, s)} fresh={load.fresh} />
        </Card>
      )}
      {ring && (
        <Card data-ui-v2="co-payout" data-pct={po.pct}>
          <CardHead icon="chart-pie-slice" tone="div" title={Dv.payoutQ} />
          <div style={{ display: "flex", alignItems: "center", gap: SPACE(4), marginTop: SPACE(3) }}>
            <PayoutRing pct={po.pct} label={`${ring.x}%`} />
            <div style={{ minWidth: 0 }}>
              <p data-ui-v2="co-payout-of" style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink)}>{fill(Dv.payoutOf, { x: ring.x })}</p>
              {ring.rest && <p style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { marginTop: SPACE(1) })}>{fill(Dv.payoutRest, { y: ring.y })}</p>}
              {yearText(po.fy) && <Src>{yearText(po.fy)}</Src>}
            </div>
          </div>
          {/* 배당성향 = 현금배당금총액 ÷ net income (company.js payout): the line while the company's EPS is not fixed, and also
              when the payout still uses total profit after the re-read (basis "total") */}
          <EpsFixNote s={s} show={epsFixFor(s)} />
        </Card>
      )}
      {/* say-why 21 (Jack, 2026-12-13): a payer with no 배당성향 because its net income is blank or a loss, or the dividends are more
          than it (company.js payoutWhyOf): why, where the 배당성향 card would be */}
      {payWhy && (
        <Card data-ui-v2="co-payout-why" data-why={payWhy}>
          <Note data-ui-v2="co-payout-why-line" style={{ marginTop: 0 }}>{payWhy === "over" ? Dv.payoutOver : Dv.payoutLoss}</Note>
        </Card>
      )}
      {/* design chat item 3 (Jack, 2026-12-17: 오디텍): the owners' profit check (#262 · #268) blanked this year's owners' profit, so the
          payer's 배당성향 card is gone (company.js payoutNioOf): why, where the card would be */}
      {payNio && (
        <Card data-ui-v2="co-payout-nio">
          <Note data-ui-v2="co-payout-nio-line" style={{ marginTop: 0 }}>{Dv.payoutNio}</Note>
        </Card>
      )}
      {/* 2026-12-30 (Jack's answer 4, option b, line 4c): one 사업보고서 covers under 12 months, so no 배당성향: line 4c where the card would be */}
      {payShort && (
        <Card data-ui-v2="co-payout-short"><EpsFixNote s={s} show style={{ marginTop: 0 }} /></Card>
      )}
      {/* 공시 단위 확인 (unitChk): 배당성향 needs the profit, which is blanked; a payer gets the line where it would be */}
      {!us && r.rule !== "none" && r.rule !== "na" && unitChkText(s, co) && (
        <Card data-ui-v2="co-payout-unit"><UnitChkNote s={s} co={co} style={{ marginTop: 0 }} /></Card>
      )}
      {(r.yieldPct != null || small || fc || fg || (!ring && po && po.pct != null && all(Dv.payout, Dv.payoutSub))) && <Card data-ui-v2="co-div-stats">
        <Stats>
          {r.yieldPct != null && <Stat data-ui-v2="co-yield" data-y={r.yieldPct} label={C.pick.receipt.yield} value={yieldText(r.yieldPct)}
            sub={us ? Dv.yieldSubUs : fy && !r.year ? fill(Dv.basisKr, { fy }) : null} />}
          {small && <Stat data-ui-v2="co-yield-small" data-y={small.y} label={`${C.pick.receipt.yield} · ${Dv.smallBasis}`} value={yieldText(small.y)}
            sub={fy ? fill(Dv.basisKr, { fy }) : null} />}
          {fc && <Stat data-ui-v2="co-yield" data-blank="fcur" label={C.pick.receipt.yield} value="–" />}
          {fg && <Stat data-ui-v2="co-yield" data-blank="fgn" label={C.pick.receipt.yield} value="–" />}
          {!ring && po && po.pct != null && all(Dv.payout, Dv.payoutSub) && <Stat data-ui-v2="co-payout" data-pct={po.pct} label={Dv.payout} value={pctText(po.pct)} sub={Dv.payoutSub} />}
        </Stats>
        {/* 2026-12-31 (Jack, 12-30, line 6d): a full-year yield whose latest dividend is under half of the one before it: line 6d under it */}
        {r.yieldPct != null && !us && r.year && divCutText(r.year) && <Note data-ui-v2="co-div-period-cut">{divCutText(r.year)}</Note>}
        {/* US statements not in dollars (data.json fcur): the reason right under 배당수익률 – */}
        {fc && <FcurNote s={s} />}
        {fg && <FgnCutNote s={s} fields={["dy"]} />}
        {us && !fc && !fg && <Src>{C.why.srcPriceUs && md ? fill(C.why.srcPriceUs, { md }) : null}</Src>}
        {/* 배당성향 = 현금배당금총액 ÷ net income (company.js payout): the line while the company's EPS is not fixed, and also
            when the payout still uses total profit after the re-read (basis "total") */}
        <EpsFixNote s={s} show={!ring && epsFixFor(s) && !!po && po.pct != null && all(Dv.payout, Dv.payoutSub)} />
      </Card>}
    </div>
  );
}

// ================= 공시 (KR) =================
export const DISC_ROWS = 10;                  // the newest reports listed (the counts cover all 90 days); co.disc.top10 says "10건" (say-why 24)
export function DiscTab({ load, s, disc }) {
  const D = C.co.disc;
  const v = useMemo(() => (disc && disc.status === "ok" ? discFor(disc.data, s) : null), [disc, s]);
  if (!disc || disc.status === "loading" || disc.status === "idle") return <div data-ui-v2="co-disc" data-state="loading" />;
  if (disc.status !== "ok" || !v) return <div data-ui-v2="co-disc" data-state="fail"><LoadFail picture={false} /></div>;
  const n = v.rows.length;
  const dd = discDate(disc.data);              // the newest filing's date, stale when the file stopped or today's list failed
  const side = (label, x, id) => (
    <Stat data-ui-v2={id} label={label} value={fill(D.count, { n: x.n })} sub={x.won != null && x.n > 0 && D.amt ? fill(D.amt, { x: bigWon(x.won) }) : null} />
  );
  return (
    <div data-ui-v2="co-disc" data-state="ok" data-n={n} data-stale={dd && dd.stale ? "1" : "0"}>
      <Card>
        <CardHead icon="identification-badge" tone="disc" title={n ? (D.head ? fill(D.head, { n }) : null) : D.none} />
        {n > 0 && all(D.buys, D.sells, D.count) && <Stats>{side(D.buys, v.buys, "co-buys")}{side(D.sells, v.sells, "co-sells")}</Stats>}
        {n > 0 && D.amtNote && <Note>{D.amtNote}</Note>}
        {n > 0 && D.why && <Note style={{ marginTop: SPACE(1) }}>{D.why}</Note>}
        {n > 0 && D.note && <Note style={{ marginTop: SPACE(1) }}>{D.note}</Note>}
        {n > 0 && all(D.buy, D.sell) && (
          <div data-ui-v2="co-disc-rows" style={{ marginTop: SPACE(3) }}>
            {v.rows.slice(0, DISC_ROWS).map((x) => {
              // The row itself is the link to that filing on DART (exact receipt number only; none -> a plain row of the same
              // height). The arrow-out mark says it opens outside the app (in-app moves use the caret).
              const href = dartFilingUrl(x.rc);
              const st = { display: "flex", alignItems: "center", gap: SPACE(3), minHeight: TOUCH, padding: `${SPACE(2)}px 0`, borderTop: `1px solid ${COLOR.line}` };
              const body = (
                <>
                  <span style={tx(SIZE.xs, WEIGHT.semi, COLOR.text2, { width: SPACE(14), flexShrink: 0 })}>{mdText(x.date)}</span>
                  <span style={{ flex: 1, minWidth: 0 }}>
                    <span style={tx(SIZE.xs, WEIGHT.bold, COLOR.ink, { display: "block", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" })}>
                      {x.nm}{x.pos ? <span style={{ color: COLOR.text2, fontWeight: WEIGHT.regular }}>{" · "}{x.pos}</span> : null}</span>
                    <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block" })}>
                      {fill(C.plan.shares, { n: nf(Math.abs(x.q)) })}{x.won != null ? <>{" · "}{fill(C.app.about, { x: bigWon(x.won) })}</> : null}</span>
                  </span>
                  <StatusChip tone="neutral">{x.q > 0 ? D.buy : D.sell}</StatusChip>
                  {href && <Icon name="arrow-square-out" size={16} tone="on" />}
                </>
              );
              const key = x.rc || x.date + x.nm + x.q;
              return href
                ? <a key={key} data-ui-v2="co-disc-row" data-q={x.q} data-rc={x.rc} href={href} target="_blank" rel="noopener"
                    style={{ ...tap, ...st, textDecoration: "none", color: "inherit" }}>{body}</a>
                : <div key={key} data-ui-v2="co-disc-row" data-q={x.q} style={st}>{body}</div>;
            })}
          </div>
        )}
        {/* say-why 24 (Jack, 2026-12-13): the list stops at DISC_ROWS (10) while the count above covers all 90 days */}
        {n > DISC_ROWS && all(D.buy, D.sell) && D.top10 && <Note data-ui-v2="co-disc-top10">{D.top10}</Note>}
        {D.source && <Src>{D.source}</Src>}
        {dd && dd.date && <DateLine date={dd.date} fresh={{ stale: dd.stale, days: dd.days }} />}
      </Card>
      {v.nps && all(D.nps, D.npsNote) && (
        <Card data-ui-v2="co-nps" data-rt={v.nps.rt}>
          <CardHead icon="bank" tone="disc" title={fill(D.nps, { rt: p1(v.nps.rt) })} />
          {v.nps.chg != null && Math.round(v.nps.chg * 10) !== 0 && <p style={tx(SIZE.sm, WEIGHT.bold, COLOR.ink, { marginTop: SPACE(2) })}>{`${signedPct(v.nps.chg)}p`}</p>}
          <Note>{D.npsNote}</Note>
          <DateLine date={v.nps.date} />
        </Card>
      )}
    </div>
  );
}
