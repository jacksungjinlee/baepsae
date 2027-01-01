// ================= 두 종목 비교 · 바꾸기 (v19.7b, docs/tasks/v19.7-portfolio-edit.md Part E, board PfCompare3) =================
// #portfolio/edit/<portfolio id>/compare/<candidate code>, opened from 비교 on 내 기준으로 찾기. The candidate against one holding:
// by default the holding with a broken rule, else the one with the lowest 내 기준 rank (find.js defaultHolding); "어떤 종목과
// 비교할까요?" picks another (hidden with one holding).
// - Verdict (cards lead with the conclusion): only from two facts, 내 기준 (상위 x%) and the past year's price swings (vol), with the
//   approved variants (find.js verdictOf). A blank or equal fact is left out; with neither, no verdict line. Never returns.
// - Rows (holding | candidate), plain values, no colour judging, each the company page's own number and its own blank rules
//   (compareCells): 내 기준 · 업종 (+ 새 업종) · 주가 변동 (지난 1년) · 코스피 1% → (the β band, US against S&P 500; 자료가 없어요
//   when unreliable) · PBR · 배당수익률 (verified only) · 오늘 주가가 가정하는 성장 (impliedGrowth: its number and edge lines) ·
//   재무 경고 신호 ("확인한" rules). A number the data blanked reads "–" with the same approved line the company page puts there.
//   A 주가 변동 · 코스피 1% → number built on a price history 뱁새 repaired (data.json pxAdj, #182 switch-on) carries the company
//   page's line under it, once in that stock's column.
//   A held US ETF or fund has no PBR: "–" with Jack's line co.fundPbr (2026-11-27), once per table (oneFundLine).
//   A held listed infrastructure fund or KRX 금현물 (088980 · 415640 · 04020000) the same way with Jack's line co.infraPbr (2026-12-15).
//   Under the table the approved β note.
// - 바꾸면 업종 비중: the bar after the swap and "{group} {a}% → {b}% · 업종 {n}개 → {m}개" for the part that moves most.
// - "{candidate}만 담기" → the 담기 sheet (Part C). "{holding}과/와 바꾸기" → the 빼기 sheet for the holding with 더 잘 맞는 종목을
//   찾았어요 picked; after it completes the candidate takes the holding's target (edit.js swapDraft · sellAndSwap). The note under
//   the buttons explains both (its second sentence only when there are shares to sell).
// No 뱁이 (numbers). No Korean here: src/copy/v2.js.
import React, { useMemo, useState } from "react";
import { COLOR, SIZE, WEIGHT, SPACE, RADIUS, TOUCH } from "../ui/tokens.js";
import { Icon } from "../ui/icons.jsx";
import { Button, BottomSheet } from "../ui/components.jsx";
import { C, fill, p1, divCutText } from "./format.js";
import { Page, Card, AppBar, ScreenTitle, DateLine, Footer, Note, SIDE_W, tx, tap, useLayout, useHeld } from "./ui.jsx";
import { CoMark } from "./logo.jsx";
import { num } from "./engine.js";
import { riskTile, impliedGrowth, divKr, divUs, divHiddenLine, DIV_HIDDEN_UI, divSmallView, round, usNegEqOf } from "./company.js";
import { criteriaPct } from "./fitpct.js";
import { riskBandText, riskBandNote, timesText, yieldText, usOf, priceMd } from "./cofmt.js";
import { subjectParticle } from "./track.js";
import { stmtNotWonFor, unitHeldFor, pxBadFor, pxBadHidesFor, noStmtFor, fixNotesHidden, epsLineKind, epsBasisCardGone, perShortFor, PER_SHORT_CARDS } from "./fix.js";
import { pxBadText, pxBadOneText, unitChkText, stmtCurText, fcurNoteText, fcurTotNoteText, prefText, prefFitText, epsFixText, fundPbrText, pxAdjTexts } from "./fixnote.jsx";
import { fcurBlankOf, fcurDyBlank, fcurTotOf, pbrZeroOf, fgnBlank, fgnKindOf, FGN_LINE_KEYS, fundPbrOf, infraPbrOf } from "./fcur.js";
import { IndBar, pctText, addWarnView } from "./editparts.jsx";
import { indText, listDate } from "./finder.jsx";
import * as E from "./edit.js";
import * as F from "./find.js";
import { pxAdjFull } from "../repair.js";

const DASH = "–";                                      // "–": a blank number, as everywhere in 2.0 (never 0)
const rateText = (g) => (g < 0 ? "−" : "") + p1(Math.abs(g));     // the company page's first-year rate (cotabs.jsx)
const cell = (text, note = null, data = {}) => ({ text, note, data });
// The verdict box (review, 2026-11-15): one neutral box for every wording, so "…덜 맞고 … 더 컸어요" never sits on the calm green; true
// gives the board's green (COLOR.heroCalm) to every wording, if Jack prefers it.
export const VERDICT_CALM = false;
// The β band in a cell: the short form (cmp.betaBand · betaOne, Jack 2026-11-19) only in a cell whose benchmark is the row label's
// (review S3: under "코스피 1% →" a US stock keeps "S&P 500 1% → 평균 …"); else the company page's approved tile text, whole.
const shortBeta = (b) => (b.one ? C.cmp.betaOne : C.cmp.betaBand);
function betaText(s, r, shortOk = false) {
  const b = r.band;
  const short = shortOk ? shortBeta(b) : null;
  if (short) return b.one ? fill(short, { x: (b.lo < 0 ? "−" : "") + p1(Math.abs(b.lo)) }) : fill(short, { lo: (b.lo < 0 ? "−" : "") + p1(Math.abs(b.lo)), hi: (b.hi < 0 ? "−" : "") + p1(Math.abs(b.hi)) });
  return riskBandText(s, r);
}
// The line under a foreign company's number blanked for its kind (fixnote.jsx FgnCutNote, #133: co.fgnCut, co.fgnNoCmp for
// "nocompare-own", co.fgnStopped for a day the check stopped); null while that kind's copy is missing (a plain "–").
function fgnLine(s, k) {
  const hit = FGN_LINE_KEYS.find(([, has]) => has(fgnKindOf(s, k)));
  return hit && C.co[hit[0]] ? C.co[hit[0]] : null;
}
// The company page's PER/EPS line where its 지금 가격이 가정하는 것 card has no numbers (impliedGrowth "basis"; cotabs Dcf).
function epsBasisLine(s) {
  if (epsBasisCardGone(s) || fixNotesHidden()) return null;
  const k = epsLineKind(s);
  // #262 (Jack, 2026-12-16 E1): "na" = PER · EPS · ROE blanked by the owners' profit check -> its line, never the being-fixed one
  return k === "total" ? C.fix.total || null : k === "chk" ? C.fix.nioChk || null : k === "na" ? C.fix.nioNa || null
    : k === "short" ? C.fix.perShort || null : epsFixText();
}

// The eight cells of one stock (pure; tests). s: its data.json row (null: not in today's data, every number "–") · co: its corp.json
// row · ctx: { stocks, points, names, load, groups (the portfolio's industry groups, for 새 업종) | null, row (its edit row) | null,
// betaShort (this cell's benchmark is the β row label's: the short β form) }.
// -> { fit, ind, vol, beta, pbr, dy, growth, warn }: { text, note, data }
export function compareCells(s, co, ctx) {
  const out = {};
  // 내 기준: the one number (criteriaPct), "–" when it cannot be scored (우선주: the company page's line)
  const mk = s && s.cls === "us" ? "us" : "kr";
  const pct = s && (s.cls === "kr" || s.cls === "us") && ctx.points ? criteriaPct(ctx.stocks, mk, ctx.points).get(s.t) : undefined;
  // 2026-12-30 (Jack's answer 4, line 4c): not scored because the 수익성 or 성장 기준 it needs is blank (one 사업보고서 covers under 12 months,
  // fix.js perShortFor): "–" with line 4c
  const shortFit = typeof pct !== "number" && !!s && !prefFitText(s) && perShortFor(s) && !!ctx.points
    && PER_SHORT_CARDS.some((id) => (ctx.points[id] || 0) > 0);
  out.fit = typeof pct === "number" ? cell(fill(C.rank.mineX, { x: pct }), null, { pct })
    : cell(DASH, s ? prefFitText(s) || (shortFit ? C.fix.perShort : null) : null, { pct: "", ...(shortFit ? { blank: "perShort" } : {}) });
  // 업종: the group's name (안전자산 for a 채권·금 holding); a candidate whose group is new to the portfolio adds 새 업종
  const row = ctx.row || (s ? { t: s.t, add: { ind: s.ind || null } } : null);
  const g = row ? E.indOf(row, ctx.load.byT, ctx.names) : null;
  const indName = g === E.CUSHION ? C.build.s4.cushionLabel : s ? indText(s, ctx.load, ctx.names) : g || C.rpt.noInd;
  const fresh = !!(ctx.groups && s && F.newGroup(s, ctx.groups));
  out.ind = cell(fresh ? `${indName} · ${C.find.newInd}` : indName, null, { newInd: fresh ? "1" : "" });
  if (!s) {
    for (const k of ["vol", "beta", "pbr", "dy", "growth", "warn"]) out[k] = cell(DASH);
    return out;
  }
  // 주가 변동 (지난 1년): vol, "연 변동성 {x}%"; blanked for a broken price history -> the company page's line
  // #182 switch-on (2026-12-08): a number built on a history 뱁새 repaired for an old share-count event carries the company page's line
  // (fixnote.jsx pxAdjTexts) under it, once in this stock's column: the 주가 변동 cell, else the 코스피 1% → cell when only the band shows
  const adj = (k) => pxAdjTexts(s, co, [k], ctx.today).map((x) => x.text).join(" ") || null;
  const v = num(s.vol);
  const volAdj = v != null ? adj("vol") : null;
  out.vol = v != null ? cell(fill(C.rank.num.vol, { x: p1(v) }), volAdj, volAdj ? { vol: v, adj: "1" } : { vol: v })
    : cell(DASH, pxBadHidesFor(s, co, "vol") ? pxBadText(s, co) || pxBadOneText(s, co, "vol") : null, { vol: "" });
  // 코스피 1% →: the β band (riskTile, v19.3 Part O); a broken price history -> "–" with its line; no band -> 자료가 없어요
  if (pxBadFor(s, co)) out.beta = cell(DASH, pxBadOneText(s, co, "beta") || pxBadText(s, co), { band: "pxbad" });
  else {
    const r = riskTile(s);
    // the whole tile text (a US stock under "코스피 1% →") is long for a narrow column: the small type, as the edge lines
    const whole = !(ctx.betaShort && r.band && shortBeta(r.band));
    const betaAdj = r.band && !volAdj ? adj("beta") : null;
    out.beta = r.band ? cell(betaText(s, r, !!ctx.betaShort), betaAdj, { lo: r.band.lo, hi: r.band.hi, one: r.band.one ? "1" : "", ...(whole ? { long: "1" } : {}), ...(betaAdj ? { adj: "1" } : {}) })
      : cell(C.co.tiles.na, null, { band: "" });
  }
  // PBR: the company page's order of blanks (Tiles: statements not in won or the unit check; then the US lines); else the PBR
  // with two decimals, or 자료가 없어요 for none (and the no-statements line where it explains it)
  if (stmtNotWonFor(s, co) || unitHeldFor(s, co)) out.pbr = cell(DASH, unitChkText(s, co) || stmtCurText(s, co), { blank: "cur" });
  // a US ETF or fund (Jack, 2026-11-27, answer 12): no PBR (fcur.js fundPbrOf: Yahoo's fund figure is never shown) -> "–" with his
  // line, ahead of the US companies' lines (a fund's reason holds whatever else the data marked)
  else if (fundPbrOf(s)) out.pbr = cell(DASH, fundPbrText(s), { blank: "fund" });
  // a listed infrastructure fund or KRX 금현물 (Jack, 2026-12-15, answer 17: fcur.js infraPbrOf, exactly 088980 · 415640 · 04020000):
  // not a company, so no PER or PBR -> "–" with his line, as a US fund's (never 094800, a real-estate fund: 자료가 없어요 as before)
  else if (infraPbrOf(s) && C.co.infraPbr) out.pbr = cell(DASH, C.co.infraPbr, { blank: "infra" });
  else if (fcurBlankOf(s, "pbr")) out.pbr = cell(DASH, fcurNoteText(s), { blank: "fcur" });
  else if (pbrZeroOf(s)) out.pbr = cell(DASH, C.co.pbrZero || null, { blank: "pbr0" });
  else if (fgnBlank(s, "pbr")) out.pbr = cell(DASH, fgnLine(s, "pbr"), { blank: "fgn" });
  else {
    const pbr = num(s.pbr);
    // none: 자료가 없어요, with the company page's reason when it has one (no statements yet; a 우선주: its header line)
    // #181 switch-on (2026-11-27): a PBR converted from whole-company totals (data.json fcurTot) carries its line in the cell
    const conv = pbr > 0 && fcurTotOf(s).includes("pbr") ? fcurTotNoteText(s, ctx.load ? priceMd(ctx.load, s) : null, ["pbr"]) : null;
    // 2026-12-23 (Jack): a US company whose equity is below zero (company.js usNegEqOf): the company page's line for it, the 12-16 line
    // when ROE and PBR are both blank, else pbrNeg (an older file whose ROE is still there)
    const neg = pbr > 0 ? null : usNegEqOf(s);
    const negNote = neg === "both" ? C.co.tiles.roePbrNeg || null : neg === "pbr" ? C.co.tiles.pbrNeg || null : null;
    out.pbr = pbr > 0 ? cell(timesText(pbr, 2), conv, conv ? { pbr, conv: "1" } : { pbr })
      : cell(C.co.tiles.na, noStmtFor(s, co) ? C.co.noStmt || null : prefText(s) || negNote, neg ? { pbr: "", neg } : { pbr: "" });
  }
  // 배당수익률: verified only (divKr / divUs, the 배당 tile's yield), else "–" with the line the company page gives that blank
  if (fcurDyBlank(s)) out.dy = cell(DASH, fcurNoteText(s), { blank: "fcur" });
  else if (fgnBlank(s, "dy")) out.dy = cell(DASH, fgnLine(s, "dy"), { blank: "fgn" });
  else {
    const r = usOf(s) ? divUs(s) : divKr(s, co);
    // a hidden Korean yield (say-why N-02, 2026-11-22): the line the 배당 tile puts in the number's place, by the same pipeline mark
    // (company.js divHiddenLine: dvLine 1 share count · 2 rights issue · 3 dividend table · 4 missing filing data); else no statements
    const hid = r.yieldPct == null && !usOf(s) ? divHiddenLine(s, co) : null;
    const hidText = hid && C.co.div[hid] ? C.co.div[hid] : null;
    // 2026-11-23 (Jack, 11-19 Q6): a 차등배당 company's 소액주주 yield, labelled, with the company page's line (company.js divSmallView:
    // the switch in smallcfg.js and both lines approved) in the hidden-yield line's place
    const Dv = C.co.div;
    const small = r.yieldPct == null && !usOf(s) && Dv.smallBasis && Dv.smallLine ? divSmallView(s, co) : null;
    // 2026-12-24 (Jack, 2026-12-23, A3 · line 1b): a short-period payer's full-year yield (divKr year) carries line 1b in its cell
    const yr = r.yieldPct != null && r.year && Dv.periodYear ? fill(Dv.periodYear, { n: r.year.n }) : null;
    // 2026-12-31 (Jack, 12-30, line 6d): the latest dividend added is under half of the one before it — line 6d after line 1b, in the same note
    const cut = yr ? divCutText(r.year) : null;
    out.dy = r.yieldPct != null ? cell(yieldText(r.yieldPct), cut ? `${yr} ${cut}` : yr, yr ? { y: r.yieldPct, year: r.year.n, ...(cut ? { cut: "1" } : {}) } : { y: r.yieldPct })
      : small ? cell(`${yieldText(small.y)} · ${Dv.smallBasis}`, Dv.smallLine, { y: "", ysmall: small.y, long: "1" })
      : cell(DASH, hidText || (noStmtFor(s, co) ? C.co.noStmt || null : null), { y: "", ...(hidText ? { blank: DIV_HIDDEN_UI[hid] } : {}) });
  }
  // 오늘 주가가 가정하는 성장: impliedGrowth, the company page's number ("첫해 {g}%") or its edge line; US and no data -> "–"
  const ig = impliedGrowth(s, co);
  const D = C.co.dcf;
  if (ig.g != null) out.growth = cell(fill(D.perYear, { g: rateText(round(ig.g, 1)) }), null, { g: round(ig.g, 1) });
  else if (ig.edge === "low" || ig.edge === "high") out.growth = cell(D[ig.edge], null, { edge: ig.edge, long: "1" });
  else if (ig.why === "loss") out.growth = cell(D.loss, null, { edge: "loss", long: "1" });
  // line 4c (Jack, 2026-12-30: "hide ... the reverse DCF"): one 사업보고서 covers under 12 months (impliedGrowth "short") -> "–" with line 4c,
  // unless this column's 내 기준 cell already says it (once per column; oneShortLine makes it once per table)
  else if (ig.why === "short") out.growth = cell(DASH, perShortFor(s) && out.fit.note !== C.fix.perShort ? C.fix.perShort || null : null, { edge: "short", blank: "perShort" });
  else out.growth = cell(DASH, ig.why === "basis" ? epsBasisLine(s) : null, { edge: ig.why || "" });
  // 재무 경고 신호: the 담기 sheet's rule (the company page's): a count when every check ran, "확인한 …" when only some did, Jack's
  // line when none could; the lines that say what could not be checked under it. US stocks: no Korean filings to check -> "–".
  const wv = addWarnView(s, co);
  if (wv.kind === "flags" || wv.kind === "none") out.warn = cell(fill(C.app.count, { count: wv.w.flags.length }), wv.why, { n: wv.w.flags.length, kind: wv.kind });
  else if (wv.kind === "partial" || wv.kind === "some") out.warn = cell(wv.warnLine, wv.why, { n: 0, kind: wv.kind, long: "1" });
  else if (wv.unchecked) out.warn = cell(C.co.warn.noData, null, { kind: "unchecked", long: "1" });
  else out.warn = cell(DASH, null, { kind: "" });
  return out;
}
export const ROWS = ["fit", "ind", "vol", "beta", "pbr", "dy", "growth", "warn"];
// The fund line once per table (Jack's line is about funds, not about one column): when both columns are US funds the candidate's
// PBR cell keeps its "–" and the holding's carries the line. a · b: the two compareCells results, changed in place. (pure; tests)
export function oneFundLine(a, b) {
  const once = (k) => a && b && a.pbr.data.blank === k && b.pbr.data.blank === k && a.pbr.note && b.pbr.note === a.pbr.note;
  if (once("fund") || once("infra")) b.pbr = { ...b.pbr, note: null };     // the infra line (answer 17) likewise, once per table
  return [a, b];
}
// Line 4c (Jack, 2026-12-30: once per screen) once per table: when both columns are companies whose 사업보고서 covers under 12 months, the
// first cell in reading order (row by row, the holding's column first) keeps it and the others keep their "–". a · b: the two
// compareCells results, changed in place. (pure; tests)
export function oneShortLine(a, b) {
  const line = C.fix && C.fix.perShort;
  if (!line || !a || !b) return [a, b];
  let said = false;
  for (const k of ROWS) {
    for (const x of [a, b]) {
      if (!x[k] || x[k].note !== line) continue;
      if (said) x[k] = { ...x[k], note: null };
      said = true;
    }
  }
  return [a, b];
}

// The verdict line (find.js verdictOf's kind), with the particle after the candidate's name. -> string or null
export function verdictText(kind, b) {
  if (!kind) return null;
  const V = C.cmp.verdict;
  const consonant = subjectParticle(b) === "i";
  const topic = kind === "lessSmall" || kind === "worse" || kind === "less";
  const key = consonant ? kind : kind + (topic ? "Neun" : "Ga");
  return V[key] ? fill(V[key], { b }) : null;
}
export const swapLabel = (a) => fill(subjectParticle(a) === "i" ? C.cmp.swap : C.cmp.swapWa, { a });
export const swapNoteText = (a, b, x) => fill(subjectParticle(b) === "i" ? C.cmp.swapNote : C.cmp.swapNoteGa, { a, b, x });
// The note under the buttons, from the swap's view (edit.swapView, always at the cap as it stands; pure, tests). Nothing untrue
// (round-2 review SF1): "…{a}의 목표 비중({x}%)을 이어받아요." only when the candidate takes the holding's whole target as the screen
// writes targets — a cut that does not show (10.04% saved under a 10% cap: "10.0%" and "10%") is no cut (pctShown's numbers). When
// the cap cuts it (a 채권·금 holding saved above the cap), "바꾸면 {b}이/가 {a}의 목표 비중 {y}% 중 {x}%만 이어받아요." (Jack,
// 2026-11-19, P5; 이/가 as the verdict picks it) and right after it why, only where the candidate gets exactly the cap as it stands:
// where the next screen offers no raise (the cap is a hard stop) the approved "이 포트폴리오는 한 종목 최대 비중이 {x}%라서 더 올릴 수
// 없어요." (Q8a); where it will offer 최대 비중을 {y}%로 올리기 (sv.low: the list cannot reach 100% at the cap, edits still waiting
// included; the very checks those screens make, edit.swapView), "이 포트폴리오는 한 종목 최대 비중이 {x}%예요." (Jack, 2026-11-19, Q8b). The same on both paths. The second sentence
// only with shares to sell. -> { first: string | null, cap: string | null, sale: string | null, capped }
export function swapNoteParts(sv, a, b) {
  if (!sv || sv.pct == null) return { first: null, cap: null, sale: null, capped: false };
  const shown = (p) => E.pctShown(p).n;
  const capped = sv.from != null && sv.pct < sv.from - 1e-9 && shown(sv.pct) !== shown(sv.from);
  const atCap = capped && sv.cap != null && Math.abs(sv.pct - sv.cap) < 1e-9;
  const P5 = subjectParticle(b) === "i" ? C.cmp.swapNoteCap : C.cmp.swapNoteCapGa;
  const first = !capped ? swapNoteText(a, b, pctText(sv.pct)) : atCap ? fill(P5, { a, b, x: pctText(sv.pct), y: pctText(sv.from) }) : null;
  const cap = atCap ? fill(sv.low ? C.edit.maxNow : C.edit.max, { x: sv.cap }) : null;     // the cap as the editor writes it (editor.jsx edit-max)
  return { first, cap, sale: sv.path === "sale" ? C.cmp.swapSale : null, capped };
}

// "어떤 종목과 비교할까요?": the holdings, one to pick (a radio group in a sheet).
function Picker({ rows, value, deck, load, names, shift, onPick, onClose }) {
  return (
    <BottomSheet open title={C.cmp.picker} onClose={onClose} closeLabel={C.app.close} shift={shift}>
      <div role="radiogroup" aria-label={C.cmp.picker} data-ui-v2="cmp-picker" style={{ display: "flex", flexDirection: "column" }}>
        {rows.map((r) => {
          const on = r.t === value;
          const ind = E.indOf(r, load.byT, names);
          return (
            <button key={r.t} type="button" role="radio" aria-checked={on ? "true" : "false"} data-pick={r.t} onClick={() => onPick(r.t)}
              style={{ ...tap, display: "flex", alignItems: "center", gap: SPACE(3), minHeight: TOUCH + SPACE(2), padding: `${SPACE(1)}px ${SPACE(2)}px`, border: "none",
                borderRadius: RADIUS.sm, background: on ? COLOR.select : "none", boxShadow: on ? `inset 3px 0 0 ${COLOR.ink}` : "none", textAlign: "left" }}>
              <CoMark t={r.t} name={r.nk} s={load.byT.get(r.t)} size={SPACE(8)} />
              <span style={{ flex: 1, minWidth: 0 }}>
                <span style={tx(SIZE.sm, WEIGHT.bold, COLOR.ink, { display: "block", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" })}>{r.nk}</span>
                <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block" })}>
                  {fill(C.edit.row, { qty: E.heldShares(deck, r.t).toLocaleString("ko-KR", { maximumFractionDigits: 4 }), industry: ind === E.CUSHION ? C.build.s4.cushionLabel : ind || C.rpt.noInd })}</span>
              </span>
              {on && <Icon name="check" size={18} tone="on" />}
            </button>
          );
        })}
      </div>
    </BottomSheet>
  );
}

// deck · draft: the stored portfolio and the edits waiting · candT: the candidate's code · holdT / setHoldT: the holding chosen
// (null: the default) · xOf(t): today's evaluation of a holding (its broken rule) · onAdd(s) · onSwap(holdT, s): the two buttons.
export function Compare({ deck, draft, load, pad, candT, holdT, setHoldT, xOf, onBack, onAdd, onSwap }) {
  const { wide } = useLayout();
  const held = useHeld();
  const [picking, setPicking] = useState(false);
  const names = useMemo(() => E.indNames(load.data.stocks), [load]);
  const points = (F.findSettings(deck) || {}).points || null;
  const cand = load.byT.get(candT) || null;
  const holds = F.compareHoldings(deck, draft);
  const pctOf = (t) => {
    const s = load.byT.get(t);
    if (!s || !points || (s.cls !== "kr" && s.cls !== "us")) return null;
    const p = criteriaPct(load.data.stocks, s.cls === "us" ? "us" : "kr", points).get(t);
    return typeof p === "number" ? p : null;
  };
  const def = F.defaultHolding(holds, pctOf, (t) => !!E.brokenReason(xOf(t)));
  const h = holds.find((r) => r.t === holdT) || holds.find((r) => r.t === def) || null;
  const groups = F.heldGroups(deck, draft, load.byT);
  const page = (body) => (
    <Page pad={pad}>
      <AppBar onBack={onBack} backLabel={C.find.title} />
      {(load.fresh && load.fresh.stale) || held ? <DateLine date={load.data.pxDate} fresh={load.fresh} /> : null}
      <div data-ui-v2="cmp" data-deck-id={deck.id} data-cand={candT} data-hold={h ? h.t : ""}>
        <ScreenTitle>{C.cmp.title}</ScreenTitle>
        {body}
      </div>
      <Footer />
    </Page>
  );
  // a code not in today's data: the company page's own line (editor.jsx shows 내 기준으로 찾기 instead when there is no 기준 or no
  // holding to compare with)
  if (!cand || !h || !points) return page(<Note data-ui-v2="cmp-none">{C.co.notFound}</Note>);
  const hs = load.byT.get(h.t) || null;
  const ctxBase = { stocks: load.data.stocks, points, names, load };
  // the β row's label: "코스피 1% →"; two US stocks read against S&P 500: "S&P 500 1% →" (Jack, 2026-11-19, P4). A cell may drop its
  // benchmark only when it is the label's.
  const bothUs = !!hs && usOf(hs) && usOf(cand);
  const betaLabel = bothUs ? C.cmp.rows.betaUs : C.cmp.rows.beta;
  const sameBench = (s) => !!s && (bothUs || !usOf(s));
  // #224 review B1 (2026-12-08): the cells say the repaired-history line under a repaired number (compareCells adj), so they read a stock whose
  // price history 뱁새 repaired with its repaired numbers back (repair.js pxAdjFull; load.js took them out for every other screen). The rest
  // of this screen (the 내 기준 %, the swap and its bar) reads the stocks as every list does.
  const hsV = pxAdjFull(hs), candV = pxAdjFull(cand);
  const A = compareCells(hsV, hs ? load.coByT.get(h.t) || null : null, { ...ctxBase, groups: null, row: h, betaShort: sameBench(hs) });
  const B = compareCells(candV, load.coByT.get(cand.t) || null, { ...ctxBase, groups, row: null, betaShort: sameBench(cand) });
  oneFundLine(A, B);
  oneShortLine(A, B);
  const vd = F.verdictOf({ pct: A.fit.data.pct === "" ? null : A.fit.data.pct, vol: A.vol.data.vol === "" ? null : A.vol.data.vol },
    { pct: B.fit.data.pct === "" ? null : B.fit.data.pct, vol: B.vol.data.vol === "" ? null : B.vol.data.vol });
  const verdict = verdictText(vd.kind, cand.nk);
  const bandShown = [hsV, candV].map((s) => (s && !pxBadFor(s, load.coByT.get(s.t) || null) ? riskTile(s) : null)).filter((r) => r && r.band);
  const betaNote = bandShown.length ? (bandShown.some((r) => !r.band.one) ? C.co.risk.bandNote : riskBandNote(bandShown[0])) : null;
  // after the swap: the bar, its line and the note's targets all come from the edited list as the swap leaves it on 종목 바꾸기,
  // with or without shares (edit.swapView: swapDraft on the draft as it stands; with shares that is what waits after 팔고 빼기,
  // draftAfterSwap, round-3 S1), at the cap as it stands (Jack, 2026-11-19, Q8b: never at a raise the next screen has yet to offer)
  const add = { t: cand.t, nk: cand.nk, cls: cand.cls === "us" || cand.cls === "kr" ? cand.cls : null, ind: cand.ind || null, kind: "pinned", s: cand };
  const sv = E.swapView(deck, draft, h.t, add);
  const before = E.indBar(sv ? sv.before : E.editRows(deck, draft), load.byT, names);
  const after = sv ? E.indBar(sv.rows, load.byT, names) : before;
  const ch = sv ? F.afterChange(before, after) : null;
  const note = swapNoteParts(sv, h.nk, cand.nk);
  const head = (s, nk, t, label) => (
    <th scope="col" style={{ textAlign: "left", verticalAlign: "bottom", padding: `0 0 ${SPACE(2)}px ${SPACE(2)}px`, fontWeight: "normal" }}>
      <div style={{ display: "flex" }}><CoMark s={s || undefined} t={t} name={nk} size={SPACE(8)} /></div>
      <span style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink, { display: "block", marginTop: SPACE(1), wordBreak: "keep-all", overflowWrap: "anywhere" })}>{nk}</span>
      <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block" })}>{label}</span>
    </th>
  );
  const val = (c, id, side) => (
    <td data-cmp-cell={id} data-side={side} {...Object.fromEntries(Object.entries(c.data).map(([k, v]) => [`data-${k}`, v == null ? "" : String(v)]))}
      style={{ verticalAlign: "top", padding: `${SPACE(2) + 2}px 0 ${SPACE(2) + 2}px ${SPACE(2)}px`, borderTop: `1px solid ${COLOR.line}` }}>
      <span style={tx(c.data.long ? SIZE.xs : SIZE.sm, c.data.long ? WEIGHT.semi : WEIGHT.heavy, COLOR.ink, { display: "block", wordBreak: "keep-all", overflowWrap: "anywhere" })}>{c.text}</span>
      {c.note && <span data-ui-v2="cmp-note" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block", marginTop: 2, wordBreak: "keep-all" })}>{c.note}</span>}
    </td>
  );
  const labels = { ...C.cmp.rows, beta: betaLabel };
  const dates = listDate(load, [hs, cand].filter(Boolean).map((s) => ({ s })), points);
  return (
    <>
      {page(
        <>
          {verdict && (
            <section data-ui-v2="cmp-verdict" data-kind={vd.kind} data-tint={VERDICT_CALM ? "calm" : "neutral"} style={{ background: VERDICT_CALM ? COLOR.heroCalm : COLOR.neutralBg, borderRadius: RADIUS.lg, padding: `${SPACE(3) + 2}px ${SPACE(4)}px`, marginTop: SPACE(3) }}>
              <p style={tx(SIZE.body, WEIGHT.heavy, COLOR.ink, { lineHeight: 1.45, wordBreak: "keep-all" })}>{verdict}</p>
            </section>
          )}
          {holds.length > 1 && (
            <div data-ui-v2="cmp-pick" style={{ display: "flex", alignItems: "center", flexWrap: "wrap", gap: SPACE(2), marginTop: SPACE(3) }}>
              <span id="cmp-pick-q" style={tx(SIZE.xs, WEIGHT.bold, COLOR.text2)}>{C.cmp.picker}</span>
              <button type="button" id="cmp-pick-btn" data-ui-v2="cmp-pick-open" aria-haspopup="dialog" aria-labelledby="cmp-pick-q cmp-pick-btn" onClick={() => setPicking(true)}
                style={{ ...tap, display: "inline-flex", alignItems: "center", gap: SPACE(1), minHeight: TOUCH, padding: `0 ${SPACE(3)}px`, borderRadius: TOUCH / 2,
                  border: "none", background: COLOR.surface, boxShadow: `inset 0 0 0 1px ${COLOR.chipEdge}`, ...tx(SIZE.xs, WEIGHT.heavy, COLOR.ink, { maxWidth: "100%" }) }}>
                <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{h.nk}</span>
                <Icon name="caret-down" size={16} tone="on" />
              </button>
            </div>
          )}
          <Card data-ui-v2="cmp-table" style={{ padding: `${SPACE(3) + 2}px ${SPACE(4)}px` }}>
            <table style={{ width: "100%", borderCollapse: "collapse", tableLayout: "fixed" }}>
              <colgroup><col style={{ width: "32%" }} /><col style={{ width: "34%" }} /><col style={{ width: "34%" }} /></colgroup>
              <thead><tr><td />{head(hs, h.nk, h.t, C.cmp.held)}{head(cand, cand.nk, cand.t, C.cmp.cand)}</tr></thead>
              <tbody>
                {ROWS.map((id) => (
                  <tr key={id} data-cmp-row={id}>
                    <th scope="row" style={{ textAlign: "left", verticalAlign: "top", padding: `${SPACE(2) + 2}px 0`, borderTop: `1px solid ${COLOR.line}`,
                      ...tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { wordBreak: "keep-all" }) }}>{labels[id]}</th>
                    {val(A[id], id, "hold")}
                    {val(B[id], id, "cand")}
                  </tr>
                ))}
              </tbody>
            </table>
            {betaNote && <Note data-ui-v2="cmp-beta-note">{betaNote}</Note>}
          </Card>
          <Card data-ui-v2="cmp-after" data-path={sv ? sv.path : ""} data-x={sv && sv.pct != null ? sv.pct : ""} data-capped={note.capped ? "1" : undefined} style={{ padding: `${SPACE(3) + 2}px ${SPACE(4)}px` }}>
            <h3 style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink, { marginBottom: SPACE(2) })}>{C.cmp.after}</h3>
            <IndBar parts={after} />
            {ch && (
              <p data-ui-v2="cmp-after-line" data-ind={ch.key} style={tx(SIZE.xs, WEIGHT.semi, COLOR.text2, { marginTop: SPACE(2), wordBreak: "keep-all" })}>
                {fill(C.cmp.afterLine, { group: ch.name, a: pctText(ch.a), b: pctText(ch.b), n: ch.n, m: ch.m })}</p>
            )}
          </Card>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: SPACE(2), marginTop: SPACE(4) }}>
            <Button kind="secondary" onClick={() => onAdd(cand)} style={{ padding: `0 ${SPACE(2)}px`, fontSize: SIZE.sm, wordBreak: "keep-all" }}>
              <span data-ui-v2="cmp-add">{fill(C.cmp.addOnly, { b: cand.nk })}</span></Button>
            <Button onClick={() => onSwap(h.t, cand)} style={{ padding: `0 ${SPACE(2)}px`, fontSize: SIZE.sm, wordBreak: "keep-all" }}>
              <span data-ui-v2="cmp-swap">{swapLabel(h.nk)}</span></Button>
          </div>
          {(note.first || note.cap || note.sale) && (
            <p data-ui-v2="cmp-swap-note" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { margin: `${SPACE(2)}px ${SPACE(1)}px 0`, lineHeight: 1.5, wordBreak: "keep-all" })}>
              {note.first && <span data-ui-v2="cmp-swap-x" data-x={sv.pct}>{note.first}</span>}
              {note.cap && <>{note.first ? " " : ""}<span data-ui-v2="cmp-cap">{note.cap}</span></>}
              {note.sale && <>{note.first || note.cap ? " " : ""}<span>{note.sale}</span></>}
            </p>
          )}
          {dates.length > 0 && (
            <p data-ui-v2="cmp-date" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { margin: `${SPACE(2)}px ${SPACE(1)}px 0` })}>
              {dates.map((d, i) => <span key={i}>{i ? " · " : ""}{d}</span>)}
            </p>
          )}
        </>
      )}
      {picking && <Picker rows={holds} value={h.t} deck={deck} load={load} names={names} shift={wide ? SIDE_W : 0}
        onPick={(t) => { setHoldT(t); setPicking(false); }} onClose={() => setPicking(false)} />}
    </>
  );
}
