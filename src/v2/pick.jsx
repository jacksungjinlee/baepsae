// 후보 고르기: top 2 x N candidates per market, N pre-selected; max 2 per industry group; 회사 단계 hidden (v18.0).
// 주의할 점 always shown when a check finds something; receipts show the inputs (no report-year label since 2026-12-30).
import React, { useMemo, useState } from "react";
import { COLOR, SIZE, WEIGHT, SPACE, RADIUS, TOUCH } from "../ui/tokens.js";
import { StatusChip, Collapsible } from "../ui/components.jsx";
import { NA, canAdd, cautionContext, cautions, fyOf, isFin, num, marketsOf, CARDS, growthBasis, krDivYield, krYieldToday } from "./engine.js";
import { C, fill, nf, p1, mdText, divCutText } from "./format.js";
import { Page, AppBar, ScreenTitle, DateLine, Footer, Note, OwnCloseNote, Card, ActionBar, CardPic, CardScores, tx, tap } from "./ui.jsx";
import { ownCloses } from "./stocklist.js";
import { deckState, deckDisplayName, cautionTexts } from "./deckcalc.js";
import { objectParticle } from "./track.js";
import { epsFixFor, nioNaFor, perShortFor } from "./fix.js";
import { EpsFixNote, UnitChkNote, FcurTotNote, usDebtNoText, usDebtNegEqText } from "./fixnote.jsx";
import { fcurTotOf } from "./fcur.js";
import { priceMd } from "./cofmt.js";
import { divHiddenLine, divSmallView, divYearOf, usNegEqOf, krPeriodOf } from "./company.js";

export function Pick({ load, builder, setBuilder }) {
  const st = builder.settings;
  const ds = useMemo(() => deckState(load, st), [load, st]);
  const ctx = useMemo(() => cautionContext(load.data.stocks), [load]);
  const [msg, setMsg] = useState(null);
  const picks = builder.picks || [];
  const all = Object.values(ds.cands).flat();
  const pickedStocks = picks.map((t) => load.byT.get(t)).filter(Boolean);
  const N = st.count;
  const total = picks.length + ds.pinned.length;
  const full = Object.keys(ds.cands).every((mk) => picks.filter((t) => (load.byT.get(t) || {}).cls === mk).length === (ds.counts[mk] || 0));
  const two = marketsOf(st).length === 2;
  const back = () => { setBuilder((b) => ({ ...b, stage: "steps", step: 3 })); try { window.scrollTo(0, 0); } catch (e) { /* ignore */ } };
  const toggle = (c) => {
    if (picks.includes(c.t)) { setMsg(null); setBuilder((b) => ({ ...b, picks: picks.filter((t) => t !== c.t) })); return; }
    const why = canAdd(c.s, pickedStocks, ds.pinned, ds.counts, ds.settings);
    if (why === "market") { setMsg(fill(C.pick.limitN, { n: ds.counts[c.s.cls] })); return; }
    if (why === "industry") { setMsg(C.pick.limitInd); return; }
    if (why === "indCap") { setMsg(fill(C.plan.clashParts.ind, { ind: c.s.indName })); return; }
    setMsg(null);
    setBuilder((b) => ({ ...b, picks: [...picks, c.t] }));
  };
  const toPlan = () => { setBuilder((b) => ({ ...b, stage: "plan" })); try { window.scrollTo(0, 0); } catch (e) { /* ignore */ } };
  const deckLine = [deckDisplayName(st), fill(C.app.stocksN, { n: N })].join(" · ");
  return (
    <Page pad={SPACE(30)}>
      <AppBar onBack={back} backLabel={C.pick.back || C.build.title} />
      <div style={tx(SIZE.xs, WEIGHT.bold, COLOR.text2, { marginTop: SPACE(1) })}>{C.pick.title}</div>
      <DateLine date={load.data.pxDate} fresh={load.fresh} />
      {ds.cands.us && ds.cands.us.length > 0 && load.data.usPxDate && load.data.usPxDate !== load.data.pxDate && (
        <Note style={{ marginTop: 0 }}>{fill(C.app.usClose, { md: mdText(load.data.usPxDate) })}</Note>
      )}
      {/* v19.1c: a candidate (or a 꼭 담을 종목) priced at an earlier US close (pxd) is named under the date line */}
      <OwnCloseNote groups={ownCloses(load, [...ds.pinned, ...all.map((c) => c.s)], { compact: true })} style={{ marginTop: 0 }} />
      <div style={tx(SIZE.xs, WEIGHT.semi, COLOR.text2, { marginTop: SPACE(1) })}>{deckLine}</div>
      <ScreenTitle sub={C.pick.body}>{fill(C.pick.heading, { n: N })}</ScreenTitle>
      {msg && <Note tone="watch" data-ui-v2="pick-limit">{msg}</Note>}
      {ds.pinned.map((s) => (
        <Candidate key={s.t} c={{ t: s.t, s, scores: {}, total: null }} pinned load={load} st={st} ctx={ctx} />
      ))}
      {Object.keys(ds.cands).map((mk) => (
        <section key={mk} data-market={mk}>
          {two && (
            <div style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink, { marginTop: SPACE(5) })}>
              <span>{C.pick.market[mk]}</span>{" "}
              <span>{picks.filter((t) => (load.byT.get(t) || {}).cls === mk).length}</span>{" / "}<span>{fill(C.app.count, { count: ds.counts[mk] })}</span>
            </div>
          )}
          {ds.cands[mk].map((c) => (
            <Candidate key={c.t} c={c} picked={picks.includes(c.t)} onToggle={() => toggle(c)} load={load} st={st} ctx={ctx} />
          ))}
        </section>
      ))}
      <Footer />
      <ActionBar summary={<span><span>{C.pick.picked}</span>{" "}<b style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink)}>{total}</b>{" / "}<span>{fill(C.app.count, { count: N })}</span></span>}
        action={full ? C.pick.makePlan : fill(C.pick.chooseN, { n: N })} disabled={!full} onAction={toPlan} />
    </Page>
  );
}

// One candidate. pinned = a 꼭 담을 종목: no score (it skipped screening), labelled 직접 추가 only, cautions still shown,
// and its 근거 수치 open with the sentence that it skipped the score criteria (Jack, 2026-11-01).
function Candidate({ c, picked, onToggle, load, st, ctx, pinned }) {
  const s = c.s;
  const co = load.coByT.get(s.t) || null;
  const cau = cautions(s, co, ctx);
  const lines = cau.items.flatMap((x) => cautionTexts(x, s).map((t, i) => ({ t, body: i > 0 })));
  // debt, revenue and dividends come from the annual report: say which year (KR, DART)
  const annualFy = s.cls === "kr" && cau.items.some((x) => ["debtHigh", "revFall", "divDrop", "opFall"].includes(x.code)) ? fyOf(s, co) : null;
  const ranked = Object.entries(c.scores).filter(([, v]) => v !== NA).sort((a, b) => (st.points[b[0]] || 0) * b[1] - (st.points[a[0]] || 0) * a[1]).slice(0, 2);
  const indLine = s.cls === "us" ? (s.indName ? fill(C.pick.usInd, { ind: s.indName }) : null) : s.indName || null;
  return (
    <Card data-cand={pinned ? undefined : s.t} data-pinned={pinned ? s.t : undefined} data-picked={picked ? "1" : "0"}
      style={{ border: picked || pinned ? `2px solid ${COLOR.ink}` : `2px solid transparent` }}>
      <div style={{ display: "flex", gap: SPACE(3), alignItems: "flex-start" }}>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={tx(SIZE.body, WEIGHT.heavy, COLOR.ink)}>{s.nk}</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: SPACE(2), alignItems: "center", marginTop: SPACE(1) }}>
            {pinned ? <span data-ui-v2="manual-chip"><StatusChip tone="neutral">{C.pick.manual}</StatusChip></span>
              : <StatusChip tone="neutral">{fill(C.build.s1.score, { score: Math.round(c.total) })}</StatusChip>}
            {indLine && <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text3)}>{indLine}</span>}
          </div>
          <div style={tx(SIZE.xs, WEIGHT.semi, COLOR.text2, { marginTop: SPACE(1) })}>
            <CardScores list={ranked} />
          </div>
        </div>
        {!pinned && (
          <button type="button" onClick={onToggle} aria-pressed={picked} aria-label={fill(picked ? C.build.s4.removeAria : C.build.s4.addAria, { name: s.nk })}
            style={{ ...tap, minHeight: TOUCH, minWidth: TOUCH + SPACE(4), borderRadius: RADIUS.sm, flexShrink: 0, padding: `0 ${SPACE(3)}px`,
              border: picked ? `1px solid ${COLOR.border}` : "none", background: picked ? COLOR.surface : COLOR.primary, ...tx(SIZE.xs, WEIGHT.bold, picked ? COLOR.ink : COLOR.onPrimary) }}>
            {picked ? C.build.s4.remove : C.build.s4.add}
          </button>
        )}
      </div>
      {lines.length > 0 && (
        <div data-ui-v2="caution" style={{ marginTop: SPACE(2), background: COLOR.watchBg, borderRadius: RADIUS.sm, padding: `${SPACE(2)}px ${SPACE(3)}px` }}>
          {lines.map((l, i) => (
            <div key={i} style={tx(SIZE.xs, l.body ? WEIGHT.regular : WEIGHT.semi, COLOR.watch)}>{l.body ? l.t : fill(C.pick.worry, { worry: l.t })}</div>
          ))}
          {annualFy != null && <div style={tx(SIZE.xs, WEIGHT.regular, COLOR.watch)}>{fill(C.app.reportYear, { year: annualFy })}</div>}
        </div>
      )}
      {!lines.length && C.pick.caution.checksRun && checkNames(cau.ran).length > 0 && (
        <Note data-ui-v2="caution-none">{checksRunLine(checkNames(cau.ran))}</Note>
      )}
      <div style={{ marginTop: SPACE(2) }}>
        <Collapsible title={C.pick.receipts}>
          {pinned && <div data-ui-v2="manual-note" style={tx(SIZE.xs, WEIGHT.semi, COLOR.text2, { marginBottom: SPACE(1) })}>{C.pick.manualNote}</div>}
          <Receipts s={s} co={co} c={c} st={st} load={load} />
        </Collapsible>
      </div>
    </Card>
  );
}

// The checks that ran (cautions().ran codes) by their short names, in the order they ran. A check without a name is
// left out of the sentence rather than shown as a code.
const CHECK_NAME = { pbr: () => "PBR", debt: () => C.pick.receipt.debt, rev: () => C.pick.checks.rev, op: () => C.plan.rules.opProfit,
  vol: () => C.pick.checks.vol, div: () => C.plan.rules.dividend };
export const checkNames = (ran) => ran.map((k) => (CHECK_NAME[k] ? CHECK_NAME[k]() : null)).filter(Boolean);
// Two or more checks: "{checks} 모두 확인했어요". One: "{check}을 / 를 확인했어요", without 모두 and with the particle matched to
// the name (Jack, 2026-11-03, option (b)).
export function checksRunLine(names) {
  if (names.length === 1) return fill(objectParticle(names[0]) === "eul" ? C.pick.caution.checksRunOne : C.pick.caution.checksRunOneReul, { check: names[0] });
  return fill(C.pick.caution.checksRun, { checks: names.join(" · ") });
}

// card: the 기준 this row scores (v19.3b Part A: its picture in front of the name).
function Row({ k, v, id, basis, card }) {
  return (
    <div data-ui-v2={id} data-basis={basis} style={{ display: "flex", gap: SPACE(3), padding: `${SPACE(1)}px 0`, alignItems: card ? "center" : undefined }}>
      <span style={tx(SIZE.xs, WEIGHT.bold, COLOR.text3, { width: SPACE(32), flexShrink: 0, ...(card ? { display: "flex", alignItems: "center", gap: SPACE(2) } : {}) })}>
        {card && <CardPic id={card} />}{k}</span>
      <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.ink)}>{v}</span>
    </div>
  );
}

export function Receipts({ s, co, c, st, load }) {
  const R = C.pick.receipt;
  const pbr = num(s.pbr), roe = num(s.roe), debt = num(s.debt);
  // KR: dps / close, only when it agrees with the report's yield and passes the interim split guard (engine.js krYieldToday;
  // v19.1b data: the verified today's-close yield dyt)
  const y = s.cls === "kr" ? krYieldToday(s) : num(s.dy);
  const fy = s.cls === "kr" ? fyOf(s, co) : null;
  // say-why 12 (Jack, 2026-12-13): a Korean payer's 배당수익률 row left out because its yield could not be checked says why in the
  // row's place, with the company page's line for the same reason (company.js divHiddenLine: the pipeline's mark, or an uneven share
  // count change, co.div.shareChanged). Not for a 차등배당 company the company page shows with its 소액주주 yield (divSmallView).
  const hidKey = s.cls === "kr" && y == null && fy != null && !divSmallView(s, co) ? divHiddenLine(s, co) : null;
  const hidText = hidKey && C.co.div[hidKey] ? C.co.div[hidKey] : null;
  // 2026-12-24 (Jack, 2026-12-23, A3 · line 1b): the yield above is a short-period payer's full-year yield (engine.krDivYear): line 1b under it
  const yr = s.cls === "kr" && y != null && fy != null ? divYearOf(s) : null;
  const yrText = yr && C.co.div.periodYear ? fill(C.co.div.periodYear, { n: yr.n }) : null;
  const cutText = yrText ? divCutText(yr) : null;          // 2026-12-31 (Jack, 12-30, line 6d): the latest dividend under half of the one before
  // Korean growth is labelled by how it was actually calculated (engine.growthBasis); no label = the row is hidden.
  const gb = s.cls === "kr" ? growthBasis(s, co) : null;
  const growth = num(s.g3), growthLabel = s.cls === "us" ? R.growthUs : gb === "y2" ? R.growthKr : gb === "y1" ? R.growthKr1y : null;
  // 2026-12-23 (Jack): a US company whose equity is below zero has no PBR and no ROE row (the daily run blanked both: company.js
  // usNegEqOf "both"): the company page's 12-16 line once, where the PBR row would be
  const negText = usNegEqOf(s) === "both" && C.co.tiles.roePbrNeg ? C.co.tiles.roePbrNeg : null;
  // Jack's 12-23 answers, question 4: a US 차입금 비율 row left out because Yahoo sent no value for it (company.js usDebtNoOf: never a
  // financial company, never equity below 0, never a figure 뱁새 dropped itself) says why in the row's place, with the 실적 tab's line
  const debtNo = debt == null && s.cls === "us" && R.debtUs ? usDebtNoText(s) : null;
  // Jack, 2026-12-30 (his answer 1, line 10b): the same row left out because the company's equity is below zero (company.js usDebtNegEqOf:
  // the daily run blanked it with the ROE and the PBR) says so in the row's place. Never with debtNo (that one is never for equity below
  // zero); beside negText, each says why for its own rows (ROE and PBR there, 차입금 비율 here).
  const debtNeg = debt == null && s.cls === "us" && R.debtUs ? usDebtNegEqText(s) : null;
  // line 5 short (Jack, 2026-12-30, answer 5a: "beside one number"): beside a Korean stock's PBR the quarter-end of its equity, beside its
  // ROE the 사업보고서 year, each stock's own, only where src/repair.js krPeriods says they are true for it (company.js krPeriodOf)
  const P = C.co.period || {};
  const per5 = s.cls === "kr" && load ? krPeriodOf(load, s) : null;
  const known = !!per5 && !per5.why;
  const tag = (id, text) => <span data-ui-v2={id} style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{" · "}{text}</span>;
  const pbrTag = known && P.quarter ? tag("receipt-pbr-period", fill(P.quarter, { y: per5.y, q: per5.q })) : null;
  const roeTag = known && P.year ? tag("receipt-roe-period", fill(P.year, { fy: per5.fy })) : null;
  return (
    <div data-ui-v2="receipts">
      {c.total != null && CARDS.filter((x) => !x.pending && (st.points[x.id] || 0) > 0).map((x) => (
        <Row key={x.id} card={x.id} k={C.build.cards[x.id].name} v={c.scores[x.id] === NA ? C.build.s1.finNA : fill(C.build.s1.score, { score: Math.round(c.scores[x.id]) })} />
      ))}
      {pbr != null && <Row k="PBR" v={<>{fill(R.times, { x: nf(pbr, 2) })}{pbrTag}</>} />}
      {negText && <div data-ui-v2="receipt-negeq" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { padding: `${SPACE(1)}px 0`, wordBreak: "keep-all" })}>{negText}</div>}
      {y != null && (s.cls === "us" || fy != null) && <Row k={R.yield} v={`${p1(y)}%`} />}
      {yrText && <div data-ui-v2="receipt-div-year" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { padding: `${SPACE(1)}px 0`, wordBreak: "keep-all" })}>{yrText}</div>}
      {cutText && <div data-ui-v2="receipt-div-cut" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { padding: `${SPACE(1)}px 0`, wordBreak: "keep-all" })}>{cutText}</div>}
      {hidText && <div data-ui-v2="receipt-div-hidden" data-key={hidKey} style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { padding: `${SPACE(1)}px 0`, wordBreak: "keep-all" })}>{hidText}</div>}
      {roe != null && (s.cls === "us" || fy != null) && <Row k="ROE" v={<>{`${p1(roe)}%`}{roeTag}</>} />}
      {debt != null && s.cls === "kr" && fy != null && <Row k={R.debt} v={isFin(s) ? C.build.s1.finNA : `${nf(Math.round(debt))}%`} />}
      {debt != null && s.cls === "us" && R.debtUs && <Row id="debt-us" k={R.debtUs} v={isFin(s) ? C.build.s1.finNA : `${nf(Math.round(debt))}%`} />}
      {debtNo && <div data-ui-v2="receipt-debt-us-yno" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { padding: `${SPACE(1)}px 0`, wordBreak: "keep-all" })}>{debtNo}</div>}
      {debtNeg && <div data-ui-v2="receipt-debt-us-negeq" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { padding: `${SPACE(1)}px 0`, wordBreak: "keep-all" })}>{debtNeg}</div>}
      {growth != null && growthLabel && <Row id="growth" basis={gb || undefined} k={growthLabel} v={`${p1(growth)}%`} />}
      {/* Jack, 2026-12-30 (answer 5b): the receipt's one report-year label (C.app.reportYear) is gone. It was true for ROE but not for PBR,
          which uses the latest quarter's equity; his line 5's short forms (answer 5a) now sit beside PBR and ROE above, where true */}
      {/* 2026-11-08 (Jack): Korean ROE is total net income ÷ equity, the same net income as PER/EPS (fixnote.jsx) */}
      {/* #262 (Jack, 2026-12-16 E1): ROE blanked by the owners' profit check (no row above): his line says why */}
      <EpsFixNote s={s} show={epsFixFor(s) && fy != null && (roe != null || nioNaFor(s))} />
      {/* 2026-12-30 (Jack's answer 4, line 4c): no ROE or 매출 증가율 row because one 사업보고서 covers under 12 months: line 4c, once */}
      <EpsFixNote s={s} show={perShortFor(s) && fy != null} />
      {/* 공시 단위 확인 (Jack, 2026-11-13): PBR · ROE · 부채비율 · 매출 증가율 were blanked (unitChk); the reason once */}
      <UnitChkNote s={s} co={co} />
      {/* #181 switch-on (review round 1 S2): a PBR converted from whole-company totals (data.json fcurTot) shown above: its line once */}
      {pbr != null && load && fcurTotOf(s).includes("pbr") && <FcurTotNote s={s} md={priceMd(load, s)} fields={["pbr"]} />}
    </div>
  );
}
