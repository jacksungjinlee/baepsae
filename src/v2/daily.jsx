// 매일 점검 on 포트폴리오 (v18.3 Part C): each held stock's status from the daily rule check (rules.js), the reasons with
// their numbers and report year, the 확인 필요 answers (실제로 줄였어요 / 줄인 게 아니에요: both stay open with the
// chosen one marked, so a mis-tap can be changed), and the rule book with today's results. The 오늘 hero (today.jsx),
// the 포트폴리오 tracking sheet (tracking.jsx) and 왜 움직였나 (why.jsx) are Part E: they read the same evaluation and reuse
// the pieces exported here.
// A chip only on exceptions (REDESIGN 3): 규칙 깨짐, 지켜봐요 (also for 확인 필요), 큰 움직임. No chip = fine.
import React from "react";
import { COLOR, SIZE, WEIGHT, SPACE } from "../ui/tokens.js";
import { ListRow, StatusChip, Collapsible } from "../ui/components.jsx";
import { C, fill, nf, p1 } from "./format.js";
import { RuleLine, ChoiceGrid, tx } from "./ui.jsx";
import { opPieces, opAmounts, divDropBody } from "./deckcalc.js";
import { CoMark } from "./logo.jsx";
import { epsFixFor } from "./fix.js";
import { EpsFixNote } from "./fixnote.jsx";
import { UNIT_INPUTS, shortUnchecked } from "./rules.js";

const R = () => C.plan.rules;
const yearText = (fy) => (fy ? fill(C.app.reportYear, { year: fy }) : null);
const won = (v) => nf(Math.round(v));

// The {항목} of "… 자료를 받지 못해 확인이 필요해요". A band without weights names the stocks whose price is missing.
function itemOf(r, x, names) {
  const map = { dps: R().dividend, debt: R().debt, roe: R().roe, op: R().opProfit, price: C.daily.price };
  if (r.input === "price" && r.missingPrice && r.missingPrice.length && !r.missingPrice.includes(x.t)) {
    return [r.missingPrice.map((t) => names.get(t) || t).join(" · "), C.daily.price].join(" ");
  }
  return map[r.input] || null;
}

// 지켜봐요 · operating profit down 2 years running: the fact, the three amounts (when their unit is approved), the rule.
function opLine(op) {
  const pct = op && op[0] != null && op[1] != null && op[1] > 0 ? (op[0] / op[1] - 1) * 100 : null;
  return [...opPieces(op, pct), R().opLimit].filter(Boolean);
}

const bandPiece = (band, bands) => (band === "low" ? fill(C.daily.bandLow, { x: p1(bands[0] * 100) })
  : band === "high" ? fill(C.daily.bandHigh, { x: p1(bands[1] * 100) }) : fill(C.daily.bandTrim, { x: p1(bands[2] * 100) }));

// One reason -> { pieces, body, source }. Dividend drops are drawn by DividendAnswers (with their answer buttons).
export function reasonView(r, x, names) {
  switch (r.code) {
    case "missing": {
      // 공시 단위 확인 (Jack, 2026-11-13): the input was blanked because the statements were read in the wrong unit, not lost
      if (r.unit) return C.co.unitChk ? { pieces: [C.co.unitChk] } : null;
      // #262 review S2: ROE blanked by the owners' profit check (rules.js evalRoe na): Jack's line (2026-12-16 E1), never "자료를 받지 못해"
      if (r.na) return C.fix.nioNa ? { pieces: [C.fix.nioNa] } : null;
      // 2026-12-30 (Jack's answer 4, line 4c): ROE or 영업이익 blanked because one 사업보고서 covers under 12 months (rules.js evalRoe ·
      // evalOp short; reasonsOf keeps one such reason)
      if (r.short) return C.fix.perShort ? { pieces: [C.fix.perShort] } : null;
      // 2026-12-23 (Jack, question 8): a US ROE blank because the equity is below zero (rules.js evalRoe negEq): his line
      if (r.negEq) return C.daily.negEqRoe ? { pieces: [C.daily.negEqRoe] } : null;
      const item = itemOf(r, x, names); return item ? { pieces: [fill(C.daily.missing, { item })] } : null;
    }
    case "debtOver": return { pieces: [fill(C.daily.keepLine, { item: R().debt, x: won(r.now), limit: r.limit })], source: yearText(r.fy) };
    case "roeUnder": return { pieces: [fill(C.daily.keepLine, { item: R().roe, x: p1(r.now), limit: r.limit })], source: yearText(r.fy) };
    case "opFell2": return { pieces: opLine(r.op), source: yearText(r.fy) };
    case "band": return { pieces: [C.daily.weight, fill(R().now, { x: p1(r.now * 100) }), bandPiece(r.band, r.bands)] };
    case "noRules": return { pieces: [C.app.notChecked] };
    default: return null;
  }
}

// 확인 필요 shows the 지켜봐요 chip until its own chip label is approved (C.daily.check); a weight band gets a chip
// only once its name is approved (C.daily.band), otherwise its line on 포트폴리오 says it (Part E).
export function statusChips(x) {
  const chips = [];
  const band = C.daily.band && C.daily.band[x.status];
  if (x.status === "broken") chips.push(<StatusChip key="s" tone="broken">{C.daily.broken}</StatusChip>);
  else if (x.status === "check" && C.daily.check) chips.push(<StatusChip key="s" tone="watch">{C.daily.check}</StatusChip>);
  else if (x.status === "check" || x.status === "watch") chips.push(<StatusChip key="s" tone="watch">{C.daily.watch}</StatusChip>);
  else if (band) chips.push(<StatusChip key="s" tone="neutral">{band}</StatusChip>);
  if (x.bigMove) chips.push(<StatusChip key="b" tone="neutral">{C.daily.bigMove}</StatusChip>);
  return chips.length ? <span data-ui-v2="status-chips" style={{ display: "inline-flex", flexWrap: "wrap", gap: SPACE(1) }}>{chips}</span> : null;
}

const levelColor = (level) => (level === "broken" ? COLOR.ink : level === "check" || level === "watch" ? COLOR.watch : COLOR.text2);

export function Line({ code, level, pieces, body, source, children, first }) {
  return (
    <div data-ui-v2="status-line" data-code={code} style={{ marginTop: first ? 0 : SPACE(2) }}>
      <div style={tx(SIZE.xs, WEIGHT.bold, levelColor(level))}>{pieces.map((p, j) => <span key={j}>{j ? " · " : ""}{p}</span>)}</div>
      {body && <div style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{body}</div>}
      {source && <div style={tx(SIZE.xs, WEIGHT.regular, COLOR.text3)}>{source}</div>}
      {children}
    </div>
  );
}

// Every dividend drop after purchase, with both answers kept open. Not answered: the 확인 필요 pair. 실제로 줄였어요:
// 규칙 깨짐 (배당 삭감 · 주당 a원 → b원 + 규칙대로면 팔 때예요…). 줄인 게 아니에요: the fact only, cleared. Tapping the
// other answer replaces the first (store.withConfirm). sellSaid (오늘 hero, Part E): the band above already says
// "규칙대로면 팔 때예요…", so a confirmed cut does not repeat it.
export function DividendAnswers({ x, onConfirm, sellSaid }) {
  return x.divDrops.map((d, i) => {
    const item = { t: d.t, rule: "divCut", fy: d.fy, a: d.a, b: d.b };
    const drop = fill(C.pick.caution.divDrop, { name: x.nk, a: won(d.a), b: won(d.b) });
    const v = d.answer === "cut" ? { code: "divCut", level: "broken", pieces: [R().divCut, fill(R().dpsChange, { a: won(d.a), b: won(d.b) })], body: sellSaid ? null : C.daily.sellNow }
      : d.answer === "notCut" ? { code: "divCleared", level: "none", pieces: [drop] }
      : { code: "divDrop", level: "check", pieces: [drop], body: divDropBody() };
    return (
      <Line key={`d${d.fy}${d.a}${d.b}`} {...v} source={yearText(d.fy)} first={i === 0}>
        {onConfirm && (
          <div data-ui-v2="confirm" data-answer={d.answer || ""} style={{ marginTop: SPACE(2) }}>
            <ChoiceGrid label={drop} value={d.answer} min={120} onChange={(a) => a !== d.answer && onConfirm(item, a)}
              options={[{ value: "cut", label: C.daily.confirmCut }, { value: "notCut", label: C.daily.confirmNotCut }]} />
          </div>
        )}
      </Line>
    );
  });
}

// line 4c (Jack, 2026-12-30, answer 4) once per screen (#310 review S1): StatusLines says it for this holding (its reason; reasonsOf keeps
// one for the ROE and 영업이익 rules together, not checked and no status since option b of question 4 of the 12-31 morning update). A screen
// that also draws the holding's HoldingRules passes shortSaid there.
export const shortLineIn = (x) => !!C.fix.perShort && !!x && (x.reasons || []).some((r) => r.code === "missing" && r.short && !r.unit);
// The rule row of HoldingRules that says line 4c: the first rule whose input a 사업보고서 under 12 months blanked (rules.js evalRoe · evalOp
// short) among the rows it draws (the ROE and 영업이익 rows need their limit's words), not one the unit check holds (its own line). null: none.
const ruleRowDrawn = (r) => r.check !== "pending" && (r.id === "roeFloor" ? !!R().roeLimit : r.id === "opDecline" ? !!R().opLimit : true);
export const shortRuleOf = (x) => (!x || !C.fix.perShort ? null
  : (x.rules || []).find((r) => r.result === "missing" && r.short && !(x.unit && UNIT_INPUTS.includes(r.input)) && ruleRowDrawn(r)) || null);

// shortSaid (#310 review S1): line 4c is already on this screen (the company page's 요약 says it before the tiles), so its reason is left out.
export function StatusLines({ x, names, onConfirm, shortSaid = false }) {
  const views = x.reasons.filter((r) => r.code !== "divCut" && r.code !== "divDrop" && !(shortSaid && r.code === "missing" && r.short))
    .map((r) => [r, reasonView(r, x, names)]).filter(([, v]) => v);
  if (!views.length && !x.divDrops.length) return null;
  return (
    <div data-ui-v2="status-lines" style={{ padding: `${SPACE(1)}px 0 ${SPACE(2)}px` }}>
      {/* a holding sold out and kept (0 shares, Jack 2026-11-14): its broken rule shows, never "규칙대로면 팔 때예요" */}
      <DividendAnswers x={x} onConfirm={onConfirm} sellSaid={x.qty === 0} />
      {views.map(([r, v], i) => <Line key={i} code={r.code} level={r.level} {...v} first={i === 0 && !x.divDrops.length} />)}
      {/* 2026-11-08 (Jack): a Korean ROE is from the same net income as PER/EPS (fixnote.jsx) */}
      <EpsFixNote s={x} show={epsFixFor(x) && views.some(([r]) => r.code === "roeUnder")} />
    </div>
  );
}

// Today's result -> the RuleLine state: ok (check) · watch (alert: fails, needs a check, or input missing) · broken.
// An annual rule whose report is still the purchase report shows the plain rule icon: nothing new to compare yet.
// A rule line 4c leaves not checked (rules.js shortUnchecked) is "unknown" instead (HoldingRules): 확인하지 못했어요, never watch.
function stateOf(r) {
  if (r.result === "broken") return "broken";
  if (r.result === "fail" || r.result === "check" || r.result === "missing" || r.result === "band") return "watch";
  if (r.result === "ok") return r.newer === false ? undefined : "ok";
  return undefined;
}

// shortSaid (#310 review S1): line 4c is already on this screen (the holding's StatusLines, or the company page's 요약 before the tiles), so
// no rule row says it again; the rows still show as not checked. Since option b of question 4 of the 12-31 morning update such a row is
// 확인하지 못했어요 (state "unknown", pfr.unknown) with line 4c as its reason on the first of them, the way the portfolio rules put a reason in
// place of 확인하지 못했어요 (pfview.jsx RuleTile).
export function HoldingRules({ x, names, shortSaid = false }) {
  // 공시 단위 확인 (Jack, 2026-11-13): the rules whose input the unit check blanked say why once (the first of them), with the
  // approved line, never "자료를 받지 못해"
  const unitFirst = x.unit ? x.rules.find((r) => r.result === "missing" && UNIT_INPUTS.includes(r.input)) : null;
  // line 4c likewise once: the first rule row whose input a 사업보고서 under 12 months blanked (rules.js evalRoe · evalOp short), unless the
  // screen already says it (shortSaid)
  const shortFirst = shortSaid ? null : shortRuleOf(x);
  const line = (r) => {
    const src = yearText(r.fy);
    const unk = shortUnchecked(r, x.unit);
    const st = unk ? "unknown" : stateOf(r);
    const miss = r.result !== "missing" ? null
      : x.unit && UNIT_INPUTS.includes(r.input) ? (r === unitFirst ? C.co.unitChk || null : null)
      : r.na ? C.fix.nioNa || null                     // #262 review S2: ROE blanked by the owners' profit check
      // 2026-12-30 (Jack's answer 4, line 4c): a 사업보고서 under 12 months; the other rows (and every row when the screen says it) 확인하지 못했어요
      : r.short ? (r === shortFirst ? C.fix.perShort || C.pfr.unknown || null : C.pfr.unknown || null)
      : r.negEq ? C.daily.negEqRoe || null             // 2026-12-23 (Jack, question 8): a US ROE blank because the equity is below zero
      : (() => { const item = itemOf(r, x, names); return item ? fill(C.daily.missing, { item }) : null; })();
    const label = r.result === "broken" ? C.daily.broken : null;
    // say-why 9 (Jack, 2026-12-13): why each pending rule is not checked, in place of the generic line (ui.jsx RuleLine why)
    const pend = (name, why = null) => <RuleLine key={r.id} name={name} pending why={why || undefined} />;
    switch (r.id) {
      case "divCut": return r.check === "pending" ? pend(R().divCut, r.nc ? R().whyDivNc : null)
        : <RuleLine key={r.id} name={R().dividend} now={r.now ? fill(R().dpsChange, { a: won(r.now.a), b: won(r.now.b) }) : null} limit={R().divLimit}
            source={src} state={st} stateLabel={label} note={miss} />;
      case "audit": return pend(R().audit, R().whyDisc);
      case "acquisition": return pend(R().acquisition, R().whyDisc);
      case "embezzle": return R().embezzle ? pend(R().embezzle, R().whyDisc) : null;
      case "cet1": return pend(R().cet1, R().whyRatio);
      case "kics": return pend(R().kics, R().whyRatio);
      case "debtCeiling":
        if (r.check === "pending") return pend(R().debt);
        if (r.result === "na") return <RuleLine key={r.id} name={R().debt} now={C.daily.finNA} />;
        return <RuleLine key={r.id} name={R().debt} now={r.now != null ? fill(R().now, { x: won(r.now) }) : null} limit={fill(R().over, { x: r.limit })}
          source={src} state={st} note={miss} />;
      // a ROE rule saved as not checked yet because of line 4c (rules.js evalSlot slot): 준비 중 once the mark is gone, its floor unknown
      case "roeFloor": return !R().roeLimit ? null : r.check === "pending" ? (r.slot ? pend(R().roe) : null)
        : <RuleLine key={r.id} name={R().roe} now={r.now != null ? fill(R().now, { x: p1(r.now) }) : null} limit={r.limit != null ? fill(R().roeLimit, { x: r.limit }) : null}
            source={src} state={st} note={miss} />;
      case "opDecline": return R().opLimit && r.check !== "pending"
        ? <RuleLine key={r.id} name={R().opProfit} now={r.now ? opAmounts(r.now) : null} limit={R().opLimit} source={src} state={st} note={miss} /> : null;
      default: return null;
    }
  };
  const section = (kind, title) => {
    const rows = x.rules.filter((r) => r.kind === kind).map(line).filter(Boolean);
    return rows.length ? <div style={{ marginTop: SPACE(2) }}><div style={tx(SIZE.xs, WEIGHT.heavy, COLOR.ink)}>{title}</div>{rows}</div> : null;
  };
  // v19.0c: a paused band (a held stock is missing from today's data) is not shown: the portfolio says why (PausedNote).
  const band = x.rules.find((r) => r.id === "band" && r.check === "checked" && r.result !== "paused");
  const bandMiss = band && band.result === "missing" ? itemOf(band, x, names) : null;
  // 2026-11-08 (Jack): today's Korean ROE (the ROE floor rule, with its number) is from the same net income as PER/EPS
  const roeShown = !!R().roeLimit && x.rules.some((r) => r.id === "roeFloor" && r.check !== "pending" && r.now != null);
  return (
    <div data-rules-today={x.t}>
      {section("sell", R().sell)}
      {section("keep", R().keep)}
      {band && (
        <div style={{ marginTop: SPACE(3) }}>
          <div style={tx(SIZE.xs, WEIGHT.heavy, COLOR.ink)}>{fill(R().band, { pct: p1(band.target * 100) })}</div>
          <RuleLine name={fill(R().bandText, { a: p1(band.bands[0] * 100), b: p1(band.bands[1] * 100), c: p1(band.bands[2] * 100) })}
            now={band.now != null ? fill(R().now, { x: p1(band.now * 100) }) : null} state={stateOf(band)}
            note={bandMiss ? fill(C.daily.missing, { item: bandMiss }) : null} />
        </div>
      )}
      <EpsFixNote s={x} show={epsFixFor(x) && roeShown} />
    </div>
  );
}

// One held stock on 포트폴리오: the row, then (when the check ran today) its status lines and its rule book with results.
// Part E: change = the return since purchase (won, %), extra = the weight bar with its target mark.
// v19.0c: action = a button under the status lines (포트폴리오에서 빼기 for a stock missing from today's data).
// v19.1a: the company mark in front of the name; tapping the row opens the 2.0 company page (onOpen), when the stock is
// still in today's data.
// value (#213 review): what stands in the side slot above the return (the "–" of a holding whose return is blanked: fixnote.jsx SpDash).
export function HoldingRow({ title, sub, x, names, onConfirm, change, extra, action, t, onOpen, value = null }) {
  const code = t || (x && x.t);
  return (
    <div data-holding={x ? x.t : undefined} data-status={x ? x.status : undefined} data-big={x && x.bigMove ? "1" : undefined}>
      <ListRow title={title} sub={sub} chip={x ? statusChips(x) : null} value={value} change={change} onClick={onOpen}
        lead={code ? <CoMark t={code} name={title} size={SPACE(9)} /> : null} />
      {extra}
      {x && <StatusLines x={x} names={names} onConfirm={onConfirm} />}
      {action}
      {x && (
        <Collapsible title={fill(R().open, { name: title })}>
          {/* #310 review S1: the status lines above already say line 4c for this holding, so its opened rules don't repeat it */}
          <HoldingRules x={x} names={names} shortSaid={shortLineIn(x)} />
        </Collapsible>
      )}
    </div>
  );
}
