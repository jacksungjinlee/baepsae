// ================= 2.0: the two lines until the DART re-read, as screen pieces (src/repair.js says why) =================
// EpsFixNote: "PER과 EPS는 계산 방법을 고치는 중이라 {date}에 바뀔 수 있어요." once per card or section that shows a Korean
// PER, EPS or a number from the same net income, under the numbers. The caller says whether its section shows one
// (fix.js epsFixFor: Korean only, and only while corp.json has no epsBasis "owners").
// IcrOffNote: "이자보상배율은 계산 방법을 고치는 중이라 지금은 확인하지 않아요." where 재무 경고 is shown for a company whose
// 이자보상배율 check is switched off (corp.json flWhy.icr "off"). Both are 13 px (SIZE.xs). No Korean here: C.fix.
// After the re-read (src/repair.js items 3 and 4):
// EpsOwnersNote: "{date}부터 EPS와 ROE를 지배주주 몫으로 계산해요. 일부 규칙의 결과가 바뀔 수 있어요." once near the top of 홈
// and 포트폴리오, while the corp.json on screen carries epsBasis "owners" and today (KST) is from EPS_FIX_DATE to before EPS_FIX_DATE + 7 days
// (fix.js epsNoticeShown). Never on the example page.
// StmtCurNote: "이 회사는 재무제표를 원화가 아닌 {currency}로 공시해서, 실적 숫자는 아직 보여 드리지 않아요." once where a
// Korean company's blanked 실적 · 가치 numbers would be (fix.js stmtCurFor: corp.json stmtCur; never for US stocks).
// Both are the same quiet note as the two lines above (ui.jsx Note, 13 px).
// FcurNote (Jack, 2026-11-12): "주가는 달러, 재무제표는 {currency} 기준이라 이 숫자는 계산하지 않았어요." once where a US
// company's blanked PER · PBR · 배당수익률 would be (src/v2/fcur.js: data.json fcur; {currency} = its Korean name, no line without one).
import React from "react";
import { COLOR, SIZE, WEIGHT, SPACE, TOUCH } from "../ui/tokens.js";
import { C, fill, mdText, recDate, todayKst } from "./format.js";
import { Note, tx, tap, useNav } from "./ui.jsx";
import { EPS_FIX_DATE, fixNotesHidden, epsNoticeShown, stmtCurFor, epsLineKind, unitHeldFor, noStmtFor, pxBadFullFor, pxBadPartFor, pxBadHidesFor, spNoFullFor, spNoHidesFor, pxAdjLinesFor } from "./fix.js";
import { fcurOf, fcurText, fcurTotText, fcurNiOf, pbrZeroOf, fgnCutOf, fgnKindOf, FGN_LINE_KEYS, fundPbrOf } from "./fcur.js";
import { isPreferred, prefCommonOf, noTradeOf, d1MissingOf } from "./engine.js";
import { smallRowsBlank, usDebtNoOf, usDebtRowsBlank, usDebtNegEqOf, usDebtNegEqRowsBlank, valueFewWhyOf } from "./company.js";
import { sdivWaitFor } from "./sdivwait.js";
import { sdivWaitLine, bonusWaitLine } from "./splitline.js";

// The line with its date ("11월 10일"), or null when a word or the date is missing (never a line with an empty slot).
export function epsFixText() {
  const md = mdText(EPS_FIX_DATE);
  return C.fix.eps && md ? fill(C.fix.eps, { date: md }) : null;
}

// Never on the example page (fix.js fixNotesHidden), even where a card would show the line in place of its numbers.
// s: the stock of this section (one company). After the marker, a company on total profit with minority shareholders gets
// C.fix.total in the same place (fix.js epsLineKind, Jack 2026-11-08); one whose this-year owners' profit the pipeline's check
// blanked gets C.fix.nioChk there (Jack, 2026-12-16 E1), or C.fix.nioNa when that check blanked PER · EPS · ROE instead; without s
// the being-fixed line. A perShort company (Jack, 2026-12-30, answer 4: one 사업보고서 covers under 12 months) gets line 4c,
// C.fix.perShort (data-ui-v2 per-short), where its blanked PER · EPS · ROE · 매출 · 매출 growth would show (fix.js perShortFor).
export function EpsFixNote({ show, s, style }) {
  const kind = show && !fixNotesHidden() ? epsLineKind(s) : null;
  const text = kind === "eps" ? epsFixText() : kind === "total" ? C.fix.total || null : kind === "chk" ? C.fix.nioChk || null
    : kind === "na" ? C.fix.nioNa || null : kind === "short" ? C.fix.perShort || null : null;
  return text ? <Note data-ui-v2={kind === "total" ? "eps-total" : kind === "chk" ? "eps-chk" : kind === "na" ? "eps-na" : kind === "short" ? "per-short" : "eps-fix"}
    style={style}>{text}</Note> : null;
}

export function IcrOffNote({ show, style }) {
  return show && C.fix.icr && !fixNotesHidden() ? <Note data-ui-v2="icr-off" style={style}>{C.fix.icr}</Note> : null;
}

// Inside a button or a tile (phrasing content only): the same line as a block span.
export function IcrOffLine({ show, style }) {
  return show && C.fix.icr && !fixNotesHidden()
    ? <span data-ui-v2="icr-off" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block", marginTop: 2, ...style })}>{C.fix.icr}</span>
    : null;
}

// 공시 단위 확인 (Jack, 2026-11-13): "공시 자료의 단위를 확인하고 있어서 이 숫자를 잠시 비워 두었어요." once per section where a
// Korean company's numbers blanked by the unit check would be (fix.js unitHeldFor: data.json or corp.json unitChk; never for US
// stocks). The same quiet note (ui.jsx Note, 13 px). Shown on the example page too: it is about the data, not a fix.
// -> the line for this company, or null (not held by the unit check, a US stock, or the words not there).
export const unitChkText = (s, co) => (unitHeldFor(s, co) && C.co.unitChk ? C.co.unitChk : null);
// s: the data.json row · co: its corp.json row · show: the section really has a blanked number in it (default true).
export function UnitChkNote({ s, co, show = true, style }) {
  const text = show ? unitChkText(s, co) : null;
  return text ? <Note data-ui-v2="unit-chk" style={style}>{text}</Note> : null;
}

// 과거 주가 기록 오류 (Jack, 2026-11-14): "과거 주가 기록 일부에 오류가 있어서 52주 범위와 출렁임·위험 숫자는 비워 두었어요." once per
// screen for a Korean stock whose 52주 range was blanked too (fix.js pxBadFullFor: a bad day within the last 252 bars, data.json or
// corp.json pxBad · pxBadF; never for US stocks): the company page header, in the 52주 bar's place, on every tab. The same quiet note
// (ui.jsx Note, 13 px). Shown on the example page too: it is about the data, not a fix.
// -> the line for this stock, or null (not marked, only some numbers blanked, a US stock, or the words not there).
// 2026-11-27 (Jack, answer 11): a stock whose 52주 range was blanked for a split no DART filing confirms (fix.js spNoFullFor) gets Jack's line
// for that, "주식 수가 크게 바뀌었는데 공시로 확인하지 못해서 이 숫자는 비워 두었어요." (no comma since Jack, 2026-12-03, answer 9), in the same
// place (data-ui-v2 sp-no).
export const pxBadText = (s, co) => (spNoFullFor(s, co) ? C.co.spNo || null : pxBadFullFor(s, co) && C.co.pxBad ? C.co.pxBad : null);
export function PxBadNote({ s, co, style }) {
  const text = pxBadText(s, co);
  return text ? <Note data-ui-v2={spNoFullFor(s, co) ? "sp-no" : "px-bad"} style={style}>{text}</Note> : null;
}
// 2026-11-14 evening (Jack): a stock whose bad day is over 252 bars back keeps its 52주 range; each blanked number says
// "과거 주가 기록 일부에 오류가 있어서 이 숫자는 비워 두었어요." in its own place (fix.js pxBadPartFor). field: the data.json field that
// number is (e.g. "beta", "r36", "lz"); the line shows only when that field was blanked. -> the line, or null.
// 2026-11-27 (Jack, answer 11): a number blanked for a split no DART filing confirms (fix.js spNoHidesFor) gets his line for that instead.
const spOne = (s, co, field) => pxBadPartFor(s, co) && spNoHidesFor(s, co, field);
export const pxBadOneText = (s, co, field) => (spOne(s, co, field) ? C.co.spNo || null
  : pxBadPartFor(s, co) && pxBadHidesFor(s, co, field) && C.co.pxBadOne ? C.co.pxBadOne : null);
export function PxBadOneNote({ s, co, field, show = true, style }) {
  const text = show ? pxBadOneText(s, co, field) : null;
  return text ? <Note data-ui-v2={spOne(s, co, field) ? "sp-no-one" : "px-bad-one"} style={style}>{text}</Note> : null;
}

// 과거 주가 병합 보정 (#182 switch-on, 2026-12-08; repair.js pxAdj · fix.js pxAdjLinesFor): a Korean stock whose price history 뱁새 repaired
// for an old share-count event says why, once per screen that shows a repaired number: "{date}에 주식 수가 바뀌어 그 전 주가는 지금 1주
// 기준으로 다시 계산했어요." (a merge, capital reduction or split: C.co.pxAdj.share) or "{date}에 무상증자가 있어 그 전 주가는 지금 1주
// 기준으로 다시 계산했어요." (a bonus issue: C.co.pxAdj.bonus; Jack, 2026-12-13), one line per kind in date order, {date} the event's date in the app's
// full-date form (format.js recDate: "8월 28일" this year, "2025년 3월 6일" before). On the company page header (every tab, under the 52주
// bar) and in 두 종목 비교 that stock's 주가 변동 cell. Shown on the example page too: it is about the data. Never beside 뱁이.
// keys: the fields the place shows (fix.js pxAdjShownFor) · today: KST "YYYY-MM-DD" (default now). -> [{ kind, date, text }]
export function pxAdjTexts(s, co, keys, today = todayKst()) {
  const P = C.co.pxAdj || {};
  return pxAdjLinesFor(s, co, keys).map(({ kind, date }) => {
    const d = recDate(date, today);
    return { kind, date, text: P[kind] && d ? fill(P[kind], { date: d }) : null };
  }).filter((x) => x.text);
}
export function PxAdjNote({ s, co, keys, today, style }) {
  const lines = pxAdjTexts(s, co, keys, today);
  return lines.length ? (
    <>{lines.map((x, i) => (
      <Note key={x.kind} data-ui-v2="px-adj" data-kind={x.kind} data-date={x.date} style={i ? { marginTop: SPACE(1) } : style}>{x.text}</Note>
    ))}</>
  ) : null;
}

// #186 follow-up (Jack, 2026-12-03, answer 9): a holding bought before a split no DART filing confirms (spheld.js: its records count the old
// number of shares) has its value and gain blanked with the same line, C.co.spNo, once in their place (data-ui-v2 sp-no-held; the totals
// leave it out and say so with tracking.jsx SpNote). show: this holding is one (rules.js de.spl · pf.js row spl · lots.js spl) · t: its
// code · block: false inside phrasing content (a span), as DayNote. The same quiet 13 px line as the others.
// #213 review (SHOULD 1): the line always sits under a visible "–" in the blanked number's own place (the weight, value, return or gain
// that place shows), as co.pxBadOne does (pxBad review round 2), never beside a number that is not blank. SpDash is that "–" (a blank
// number, as everywhere in 2.0: never 0); it takes the look of the slot it stands in (style).
export const SP_DASH = "–";
export function SpDash({ t = null, style }) {
  return <span data-ui-v2="sp-no-dash" data-t={t || undefined} style={style}>{SP_DASH}</span>;
}
export function SpHeldNote({ show = true, t = null, block = true, style }) {
  const text = show && C.co.spNo ? C.co.spNo : null;
  if (!text) return null;
  if (block) return <Note data-ui-v2="sp-no-held" data-t={t || undefined} style={style}>{text}</Note>;
  return <span data-ui-v2="sp-no-held" data-t={t || undefined} style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block", wordBreak: "keep-all", ...style })}>{text}</span>;
}

// Jack, 2026-12-30 (answer 18): a holding bought before a 주식배당's 배당락 whose new shares are not listed yet (sdivwait.js sdivWaitFor: its
// records still count the old shares at the price that already shows the 주식배당) gets C.rec.sdivWait, one line per such event, oldest first,
// under its numbers (data-ui-v2 sdiv-wait). recs: the portfolio as the screens read it · t: the code · s: today's data.json row · co: its
// corp.json row (or null) · block: false inside phrasing content (a span), as SpHeldNote. The same quiet 13 px line. Never with SpHeldNote:
// sdivWaitFor says nothing for a holding spheld.js leaves out, and every place also skips the rows it already leaves out.
// A small 무상증자 waiting the same way (wrong number 11: sdivWaitFor's kind "bonus") gets C.rec.bonusWait in the same places, the same
// quiet line (data-ui-v2 sdiv-wait, data-kind bonus; data-kind sdiv for a 주식배당).
export function SdivWaitNote({ recs, t, s, co = null, block = true, style }) {
  const today = todayKst();
  const rows = sdivWaitFor(recs, t, s, co).map((e) => ({ e, text: e.kind === "bonus" ? bonusWaitLine(e, today) : sdivWaitLine(e, today) }))
    .filter((r) => r.text);
  if (!rows.length) return null;
  return <>{rows.map(({ e, text }) => (block
    ? <Note key={`${e.kind}-${e.date}`} data-ui-v2="sdiv-wait" data-kind={e.kind} data-t={t} data-date={e.date} data-n={e.n} style={style}>{text}</Note>
    : <span key={`${e.kind}-${e.date}`} data-ui-v2="sdiv-wait" data-kind={e.kind} data-t={t} data-date={e.date} data-n={e.n}
      style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block", wordBreak: "keep-all", ...style })}>{text}</span>))}</>;
}

// The unit-check line inside a rule tile (phrasing content): the reason 재무 경고 0개 could not be checked for a holding the
// unit check holds (pf.js rule "warn" unit · Jack 2026-11-13 Q14: his approved co.unitChk line, the company page's key).
export function UnitChkLine({ show = true, style }) {
  const text = show && C.co.unitChk ? C.co.unitChk : null;
  return text ? <span data-ui-v2="unit-chk-tile" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block", marginTop: 2, ...style })}>{text}</span> : null;
}

// The currency line inside a rule tile (phrasing content), for a code already read (pf.js rule "warn" stmtCur): the
// reason 재무 경고 0개 could not be checked for a holding whose statements are not in won (Jack, 2026-11-08).
export function StmtCurLine({ cur, style }) {
  const text = cur && C.co.stmtCur ? fill(C.co.stmtCur, { currency: cur }) : null;
  return text ? <span data-ui-v2="stmt-cur" data-cur={cur} style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block", marginTop: 2, ...style })}>{text}</span> : null;
}

// The week's notice with its date ("11월 10일"), or null when a word or the date is missing.
export function epsOwnersText() {
  const md = mdText(EPS_FIX_DATE);
  return C.fix.owners && md ? fill(C.fix.owners, { date: md }) : null;
}

// load: the load state on screen (its corp.json decides) · now: ms (tests; the screen uses the clock).
export function EpsOwnersNote({ load, now, style }) {
  const text = epsNoticeShown(load, todayKst(now)) ? epsOwnersText() : null;
  return text ? <Note data-ui-v2="eps-owners" style={style}>{text}</Note> : null;
}

// The currency line for this company, or null (no stmtCur, a US stock, or the words not there). Not for a company the unit
// check holds (unitChk): its blanks are explained by the unit line beside it, once (review #118 N7: never both lines).
export function stmtCurText(s, co) {
  if (unitHeldFor(s, co)) return null;
  const cur = stmtCurFor(s, co);
  return cur && C.co.stmtCur ? fill(C.co.stmtCur, { currency: cur }) : null;
}

// No statements at all (fix.js noStmtFor, Jack 2026-11-14): "공시된 재무제표가 아직 없어서 계산할 수 없어요." once where the
// company's 실적 · 가치 · 배당 numbers would be. s: the data.json row · co: its corp.json row.
export function NoStmtNote({ s, co, show = true, style }) {
  const text = show && noStmtFor(s, co) && C.co.noStmt ? C.co.noStmt : null;
  return text ? <Note data-ui-v2="no-stmt" style={style}>{text}</Note> : null;
}

// The reason inside a rule tile (phrasing content) when a held Korean company's checks could not run for lack of input (pf.js
// rule "warn" noData · Jack 2026-11-14: his approved co.warn.noData line).
export function NoDataLine({ show = true, style }) {
  const text = show && C.co.warn && C.co.warn.noData ? C.co.warn.noData : null;
  return text ? <span data-ui-v2="warn-nodata" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block", marginTop: 2, ...style })}>{text}</span> : null;
}

// The reason inside a rule tile (phrasing content) when a holding is a US stock or an ETF, which the warn rule does not check yet
// (pf.js rule "warn" usEtf · Jack 2026-12-13, say-why 7: his approved pfr.usEtf line).
export function UsEtfLine({ show = true, style }) {
  const text = show && C.pfr && C.pfr.usEtf ? C.pfr.usEtf : null;
  return text ? <span data-ui-v2="warn-us-etf" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block", marginTop: 2, ...style })}>{text}</span> : null;
}

// s: the data.json row · co: its corp.json row. data-cur: the code shown (tests).
export function StmtCurNote({ s, co, style }) {
  const text = stmtCurText(s, co);
  return text ? <Note data-ui-v2="stmt-cur" data-cur={stmtCurFor(s, co)} style={style}>{text}</Note> : null;
}

// The reason line for a US company whose statements are not in dollars (src/v2/fcur.js), or null (no fcur, no name, no words).
export const fcurNoteText = (s) => fcurText(s, C.co.fcur, C.co.curName);

// s: the data.json row. data-cur: the ISO code (tests). Shown on the example page too: it is about the data, not a fix.
export function FcurNote({ s, style }) {
  const text = fcurNoteText(s);
  return text ? <Note data-ui-v2="fcur" data-cur={fcurOf(s)} style={style}>{text}</Note> : null;
}

// FcurTotNote (#181 switch-on, Jack 2026-11-27; the words approved 2026-12-03, answer 6): "재무제표가 {currency} 기준이라 {md} 환율을
// 적용해 미국 달러로 바꿔 계산했어요." once under a section that shows a PER or PBR the pipeline computed from whole-company totals
// (data.json fcurTot, src/v2/fcur.js fcurTotText). md: the US close date of the price and the rate (cofmt.priceMd). fields: the numbers
// the section shows (default PER and PBR). Nothing if co.fcurTot is ever null (and then the app has dropped those numbers:
// src/repair.js fcurTotStrip).
export const fcurTotNoteText = (s, md, fields) => fcurTotText(s, C.co.fcurTot, C.co.curName, md, fields);
export function FcurTotNote({ s, md, fields, style }) {
  const text = fcurTotNoteText(s, md, fields);
  return text ? <Note data-ui-v2="fcur-tot" data-cur={fcurOf(s)} style={style}>{text}</Note> : null;
}

// Inside a button (phrasing content only, review round 1 S2: 홈 / 오늘 볼 것's 관심 종목 condition rows): the same line as a block span.
export function FcurTotLine({ s, md, fields, style }) {
  const text = fcurTotNoteText(s, md, fields);
  return text ? <span data-ui-v2="fcur-tot" data-cur={fcurOf(s)} style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block", marginTop: 2, ...style })}>{text}</span> : null;
}

// FcurNiNote (Jack, 2026-11-27, the Sony case): "자료의 숫자가 회사 전체 재무제표와 맞지 않아서 비워 두었어요." right under the PER "–" of a
// company whose statements are not in dollars and whose two net-income figures disagree (data.json fcurNi, fcur.js fcurNiOf).
export const fcurNiText = (s) => (fcurNiOf(s) && C.co.fcurNi ? C.co.fcurNi : null);
export function FcurNiNote({ s, style }) {
  const text = fcurNiText(s);
  return text ? <Note data-ui-v2="fcur-ni" style={style}>{text}</Note> : null;
}

// PbrZeroNote (Jack, 2026-11-13): "자료상 PBR이 0에 가깝게 나와서 확인하는 동안 비워 두었어요." right under a US stock's PBR "–" when the
// pipeline blanked a PBR that rounds to 0.00 (data.json pbrZero, src/v2/fcur.js pbrZeroOf).
export function PbrZeroNote({ s, style }) {
  return pbrZeroOf(s) && C.co.pbrZero ? <Note data-ui-v2="pbr-zero" style={style}>{C.co.pbrZero}</Note> : null;
}

// FundPbrNote (Jack, 2026-11-27, answer 12): "ETF는 회사가 아니어서 PBR과 가치 점수를 계산하지 않아요." where a US fund's PBR stood
// (src/v2/fcur.js fundPbrOf: the PBR and the 가치 score are never shown for a fund). fundPbrText: the words, or null (tests · 두 종목 비교).
export const fundPbrText = (s) => (fundPbrOf(s) && C.co.fundPbr ? C.co.fundPbr : null);
export function FundPbrNote({ s, style }) {
  const text = fundPbrText(s);
  return text ? <Note data-ui-v2="fund-pbr" style={style}>{text}</Note> : null;
}

// FgnCutNote (Jack, 2026-11-14): "자료의 숫자가 회사 전체 재무제표와 맞지 않아서 비워 두었어요." right under a US-listed foreign
// company's PER, PBR or 배당수익률 "–" when the pipeline blanked it for not matching the company's totals (data.json fgnCut,
// src/v2/fcur.js fgnCutOf). fields: the blanked numbers this section would show (default all three); the line only when one of
// them is blanked this way. data-fields: the ones it covers (tests).
// The line follows each number's kind (fcur.js FGN_LINE_KEYS): "nocompare-own" (nothing to compare it with; the pipeline's switch
// validate_data.US_FGN_NOCMP is "own") takes co.fgnNoCmp (Jack, 2026-11-15), "stopped" (the check stopped that day) co.fgnStopped
// (Jack, 2026-11-15), every other kind the approved co.fgnCut. One line per kind present in the section, each only when its copy exists.
export function FgnCutNote({ s, fields, style }) {
  const cut = fgnCutOf(s).filter((k) => !fields || fields.includes(k));
  if (!cut.length) return null;
  const notes = FGN_LINE_KEYS.map(([key, has]) => [key, cut.filter((k) => has(fgnKindOf(s, k)))])
    .filter(([key, ks]) => ks.length && C.co[key])
    .map(([key, ks]) => <Note key={key} data-ui-v2="fgn-cut" data-kind={key === "fgnCut" ? undefined : key === "fgnNoCmp" ? "own" : "stopped"}
      data-fields={ks.join(",")} style={style}>{C.co[key]}</Note>);
  return notes.length ? <>{notes}</> : null;
}

// ---------------- 2026-11-14 (Jack: design chat 2026-11-08 lines, relayed 2026-11-14) ----------------
// DayNote: where a Korean stock's change today would show, when it has none. A stock that did not trade on the price date
// (engine.noTradeOf, data.json noTrade): "{md} 거래 없음 (거래정지일 수 있어요)" with the price date (md: "11월 13일"); another blank
// d1 (engine.d1MissingOf: ±30%, no row or no usable file the day before): "오늘 등락률은 받지 못했어요." (say-why 42). Neither for a
// stock with a change, a US stock (its own close-date line says why) or a stock missing from today's data. 13 px, the quiet grey of
// the screen's notes, never price red or blue. Places: the company page header (under the price), 홈 가진 종목 rows, 포트폴리오's
// 가진 종목 rows, the 종목 tab's lists (under the name). Shown on the example page too: it is about the data.
// -> { kind: "noTrade" | "missing", text } or null.
export function dayNoteOf(s, md) {
  if (noTradeOf(s)) return md && C.co.noTrade ? { kind: "noTrade", text: fill(C.co.noTrade, { md }) } : null;
  if (d1MissingOf(s)) return C.co.d1Missing ? { kind: "missing", text: C.co.d1Missing } : null;
  return null;
}
// s: the data.json row · md: its price date as shown ("11월 13일") · block: a line of its own (div) or phrasing content (span).
export function DayNote({ s, md, block = true, style }) {
  const n = dayNoteOf(s, md);
  if (!n) return null;
  const Tag = block ? "div" : "span";
  return <Tag data-ui-v2="day-note" data-kind={n.kind} data-t={s.t} style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block", wordBreak: "keep-all", ...style })}>{n.text}</Tag>;
}

// The 종목 순위 rows' change spot (Jack, 2026-11-15: "yes, but with two labels"): a fixed 58px row has no room for DayNote's line.
// No trade on the price date -> "거래 없음"; "거래정지" only for a stock the data marks as halted (halt: true), and only with
// HALT_LABEL on: the KRX listing file the daily run reads has no halt field (2026-11-15: its columns are a price-direction code,
// 소속부 and a constant message code; a halt and a day nobody traded look the same), so it stays off and every no-trade stock reads
// "거래 없음", true for a halted stock too. Another blank d1 -> "등락률 없음". -> { kind: "halt" | "noTrade" | "missing", text } or null.
export const HALT_LABEL = false;
export function rankDayLabel(s, halt = HALT_LABEL) {
  if (noTradeOf(s)) {
    if (halt && s.halt === true && C.rank.halt) return { kind: "halt", text: C.rank.halt };
    return C.rank.noTrade ? { kind: "noTrade", text: C.rank.noTrade } : null;
  }
  if (d1MissingOf(s)) return C.rank.d1Missing ? { kind: "missing", text: C.rank.d1Missing } : null;
  return null;
}

// PrefNote (say-why 22; Jack 2026-12-13): "우선주예요. 회사 숫자는 보통주 페이지에서 볼 수 있어요." once under the header of a Korean
// preferred share's company page (engine.isPreferred: a KRX code not ending in 0, the rule 2.0 already uses for 우선주), on every tab,
// and where a 관심 종목 card or 두 종목 비교 gives a 우선주's blank its reason. Known limit (session lead's call, batch G): when the common
// share has no company page in today's data (engine.prefCommonOf null; 0 of 59 on the 12-11 data) the line still shows, without
// its link, exactly as main's line did: its words then name a page 뱁새 does not have.
export const prefText = (s) => (!!s && isPreferred(s) && C.co.pref ? C.co.pref : null);
// The words of the line that carry the link: its last sentence ("회사 숫자는 보통주 페이지에서 볼 수 있어요.", the one that names the
// page), underlined. Cut at a sentence end only, so every piece on screen is a whole sentence of the approved line (the visible-text
// check in tests/smoke_v2.py traces each piece to it; two words cut out of a sentence would not trace). -> [before, words, after]
export function prefLinkParts(text) {
  if (typeof text !== "string" || !text) return null;
  let cut = 0;
  for (const m of text.matchAll(/[.?!]\s+(?=\S)/g)) cut = m.index + m[0].length;
  return [text.slice(0, cut), text.slice(cut), ""];
}
// The line opens the common share's company page (useNav().openStock: the app's own in-app navigation, one history entry) where the
// app shell provides it and the common share has a page today (byT: data.json stocks by code); the whole line is the button (44px
// tall, as the other in-line links of 2.0) and its last sentence is underlined. Elsewhere (the preview, a test without the shell,
// no common share page) the plain line.
export function PrefNote({ s, byT, style }) {
  const { openStock } = useNav();
  const text = prefText(s);
  if (!text) return null;
  const common = byT ? prefCommonOf(s, byT) : null;
  const parts = common && openStock ? prefLinkParts(text) : null;
  if (!parts) return <Note data-ui-v2="co-pref" style={style}>{text}</Note>;
  return (
    <Note data-ui-v2="co-pref" data-common={common.t} style={style}>
      <button type="button" data-ui-v2="co-pref-link" onClick={() => openStock(common.t)}
        style={{ ...tap, border: "none", background: "none", padding: 0, textAlign: "left", minHeight: TOUCH, color: "inherit", font: "inherit", wordBreak: "keep-all" }}>
        {parts[0]}<span style={{ textDecoration: "underline", textUnderlineOffset: 3 }}>{parts[1]}</span>{parts[2]}
      </button>
    </Note>
  );
}
// The 내 기준과 맞는 정도 card and sheet of a preferred share (say-why 23): "우선주는 순위를 매기지 않아요." under the rows.
export const prefFitText = (s) => (!!s && isPreferred(s) && C.co.fit && C.co.fit.pref ? C.co.fit.pref : null);
export function PrefFitNote({ s, style }) {
  const text = prefFitText(s);
  return text ? <Note data-ui-v2="co-fit-pref" style={style}>{text}</Note> : null;
}
// 차등배당 (Jack 2026-12-07, answer 8; #210 review S2): "배당 순위는 모든 주주에게 똑같이 주는 배당으로 매겨요. 이 회사는 주주마다 배당금이
// 달라서 순위에 넣지 않았어요." once under the rows of 내 기준과 맞는 정도, in the card and in its 8-card sheet (as the fcur and 공시 단위 lines),
// when that section's 배당 row is blank because the company page shows a 소액주주 yield (company.js smallRowsBlank: any company the data
// marks). Only where the page's own label and line for that yield are set too (the 배당 tile shows them: company.jsx tileViews), so it never
// stands beside the hidden-yield line. s: the data.json row · co: its corp.json row · rows: the section's rows. -> the words, or null.
export const smallFitText = (s, co, rows) => (C.co.fit && C.co.fit.smallDiv && C.co.div && C.co.div.smallBasis && C.co.div.smallLine
  && smallRowsBlank(s, co, rows) ? C.co.fit.smallDiv : null);
export function SmallFitNote({ s, co, rows, style }) {
  const text = smallFitText(s, co, rows);
  return text ? <Note data-ui-v2="co-fit-small" style={style}>{text}</Note> : null;
}

// Jack's 12-23 answers, question 4: 「{names} 자료를 받지 못해 비워 두었어요.」 (co.earn.usNo, the US 실적 tab's line, unchanged) for a US
// debt figure Yahoo sent no value for (company.js usDebtNoOf; only on a file with data.json usYNoDebt, the 12-24 rule's record:
// engine.usDebtRule, set with the data shape). {names} = the figure's name as the 후보 receipts label it: the name part of
// pick.receipt.debtUs ("차입금 비율 (차입금 ÷ 자기자본)" -> "차입금 비율"; US debt is never called 부채비율). -> the words, or null.
const debtUsName = () => {
  const l = C.pick && C.pick.receipt ? C.pick.receipt.debtUs : null;
  const i = typeof l === "string" ? l.indexOf(" (") : -1;
  return i > 0 ? l.slice(0, i) : null;
};
export const usDebtNoText = (s) => (usDebtNoOf(s) && C.co.earn && C.co.earn.usNo && debtUsName() ? fill(C.co.earn.usNo, { names: debtUsName() }) : null);
// Jack, 2026-12-30 (his answer 1, line 10b): 「주주 몫의 순자산이 마이너스라 차입금 비율을 계산하지 않았어요.」 (co.tiles.debtNeg) where the US
// debt figure is blank because the company's equity is below zero (company.js usDebtNegEqOf: the daily run's rule; never a financial
// company, never a figure that is there). The question-4 line above is never for equity below zero, so the two never meet. -> the words, or null.
export const usDebtNegEqText = (s) => (usDebtNegEqOf(s) && C.co.tiles && C.co.tiles.debtNeg ? C.co.tiles.debtNeg : null);
// The 8-card sheet: once under its rows when its 재무 안정 row reads "–" for one of these two reasons (company.js usDebtRowsBlank ·
// usDebtNegEqRowsBlank); the sheet's dash line then does not count that row (company.jsx Fit). "yno": Yahoo sent no value (question 4),
// "negeq": equity below zero (10b), null: neither.
const usDebtFitKind = (s, rows, stocks) => (usDebtRowsBlank(s, rows, stocks) ? "yno" : usDebtNegEqRowsBlank(s, rows, stocks) ? "negeq" : null);
export const usDebtFitText = (s, rows, stocks) => {
  const k = usDebtFitKind(s, rows, stocks);
  return k === "yno" ? usDebtNoText(s) : k === "negeq" ? usDebtNegEqText(s) : null;
};
export function UsDebtFitNote({ s, rows, stocks, style }) {
  const k = usDebtFitKind(s, rows, stocks), text = usDebtFitText(s, rows, stocks);
  return text ? <Note data-ui-v2={k === "negeq" ? "co-fit-debt-negeq" : "co-fit-debt-yno"} style={style}>{text}</Note> : null;
}
// Jack's 12-23 answers, question 5: the reason under 「업종 비교 자료가 부족해요」 (요약 가치 tile) and 「업종과 비교할 자료가 부족해요」
// (가치 tab): co.value.fewCos with {n}, or co.value.fewData (company.js valueFewWhyOf). -> { why, text } or null.
export function valueFewWhy(stocks, s) {
  const r = valueFewWhyOf(stocks, s);
  const V = C.co.value || {};
  if (!r) return null;
  if (r.why === "fewCos") return V.fewCos ? { why: r.why, n: r.n, text: fill(V.fewCos, { n: String(r.n) }) } : null;
  return V.fewData ? { why: r.why, text: V.fewData } : null;
}
