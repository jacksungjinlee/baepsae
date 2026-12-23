// ================= 포트폴리오 규칙 네 가지 on screen (v19.3d, v19.3 Parts F.1 and G) =================
// A portfolio made with 가진 종목 넣기 has no per-stock rule book (store.js kind "imported"), so 홈 and 포트폴리오 show
// its four portfolio rules (pf.js pfState) instead of 확인 필요 for every stock: "{date} 종가로 점검했어요", "내 규칙 {n}개
// 중 {k}개를 지키고 있어요", one tile per rule with ✓, ! or "확인하지 못했어요" (never ✓ when a rule could not be checked),
// the one-line reason of the first broken concentration rule, and the holdings with their weights and today's change.
// Stale or failed data: nothing is checked (the screens' own stale line or load-failure message says so). No 뱁이 here.
// The same tiles open the 점검 report's 어느 업종에 몰려 있나요? chips (report.jsx). No Korean here: src/copy/v2.js.
import React from "react";
import { COLOR, SIZE, WEIGHT, SPACE, RADIUS, HOLDING_SHADES, holdingShades } from "../ui/tokens.js";
import { Icon } from "../ui/icons.jsx";
import { Button, ListRow, StatStrip } from "../ui/components.jsx";
import { C, fill, nf, mdText, wonText } from "./format.js";
import { Card, Note, OwnCloseNote, KrAgedLine, tx } from "./ui.jsx";
import { CoMark } from "./logo.jsx";
import { shownName } from "./legacy.js";
import { isCompany, ownCloseGroups } from "./stocklist.js";
import { ownCarried } from "../data.js";
import { subjectParticle } from "./track.js";
import { MissingNote, SpNote } from "./tracking.jsx";
import { avgOf, CHIP_GROUP } from "./pf.js";
import { signedPct } from "./deckcalc.js";
import { IcrOffLine, StmtCurLine, UnitChkLine, NoDataLine, UsEtfLine, DayNote, SpHeldNote, SpDash, SpOutNote } from "./fixnote.jsx";
import { heldUnits } from "./held.js";
import { RecordButton } from "./records.jsx";
import { HeldCountNote } from "./sharecount.jsx";
import { spWhyOf } from "./spheld.js";
import { lateSay } from "./tradedays.js";

const pct = (w) => Math.round(w * 100);
// v19.3e: a share shown against its limit. Whole %, but with one decimal (two if needed) whenever the whole number would
// put it on the wrong side of the limit: 30.4% against "30% 이하" is broken and must not read "30%" (pf.js compares the
// exact share). -> the number as text, without "%".
export function limitPct(w, limit) {
  const p = w * 100;
  if (p > 0 && p < 0.95) return nf(Math.round(p * 10) / 10, 1);         // a small holding never reads 0%
  const over = p > limit + 1e-9;
  for (const d of [0, 1, 2]) {
    const k = 10 ** d;
    const r = Math.round(p * k) / k;
    if (d === 2 || (over ? r > limit : r <= limit)) return nf(r, d);
  }
  return nf(p, 2);
}
// Shares: whole numbers as they are, a fraction (US, or derived from an amount) with up to 4 decimals.
export const qtyText = (q) => Number(q).toLocaleString("ko-KR", { maximumFractionDigits: 4 });
const money = (v, ccy) => (ccy === "USD" ? "$" + nf(v, 2) : fill(C.app.won, { n: nf(Math.round(v)) }));
const cardName = (id) => C.build.cards[id].name;
// An industry group's name on 점검 and in the 한 업종 rule: the data's group name, or 반도체·전자부품 for the one chip group
// (pf.js CHIP_GROUP, Jack Q8). null when the data has none.
export const groupName = (g) => (g && g.ind === CHIP_GROUP ? C.rpt.chipGroup : (g && g.name) || null);

// The rule's name with its limit ("한 종목 30% 이하") and what was found ("최대 25%", "반도체 38%"), or null.
export function ruleLabel(r) {
  if (r.id === "stock") return fill(C.pfr.stock, { x: r.limit });
  if (r.id === "ind") return fill(C.pfr.ind, { x: r.limit });
  if (r.id === "fit") return fill(C.pfr.fit, { top: r.limit });
  return C.pfr.warn;
}
export function ruleDetail(r) {
  if (r.state === "unknown") return null;
  if (r.id === "stock") return fill(C.pfr.max, { y: limitPct(r.max.w, r.limit) });
  if (r.id === "ind") return groupName(r.top) ? `${groupName(r.top)} ${limitPct(r.top.w, r.limit)}%` : null;
  if (r.id === "fit") {
    const worst = r.cards.map((c) => [c.id, r.avg[c.id]]).sort((a, b) => b[1].shown - a[1].shown)[0];
    return worst ? `${cardName(worst[0])} ${fill(C.rpt.avgTop, { x: worst[1].shown })}` : null;
  }
  return r.flagged.length ? r.flagged.join(", ") : null;
}
// "{group}이 38%예요. 내 규칙은 35%까지예요." for the first broken concentration rule (the stock's or the group's name).
export function brokenLine(st) {
  const r = st && st.ok ? st.rules.find((x) => x.state === "broken" && (x.id === "stock" || x.id === "ind")) : null;
  if (!r) return null;
  const group = r.id === "stock" ? r.max.nk : groupName(r.top);
  if (!group) return null;
  const w = r.id === "stock" ? r.max.w : r.top.w;
  return fill(subjectParticle(group) === "i" ? C.pfr.over : C.pfr.overGa, { group, x: limitPct(w, r.limit), limit: r.limit });
}

// say-why 32 (Jack, 2026-12-13): his line for why a rule is 확인하지 못했어요 (pf.js pfState why), or null. It ends in 확인하지 못했어요,
// so it stands in that text's place in a tile. late (rules.js checkState): not the price reason, which speaks of today's price
// (nothing labelled 오늘 on an older close).
export function unknownWhy(r, late = false) {
  if (!r || r.state !== "unknown" || !r.why) return null;
  if (r.why === "noPrice") return late ? null : C.pfr.noPrice || null;
  if (r.why === "noInd") return C.pfr.noInd || null;
  if (r.why === "noScore") return C.pfr.noScore || null;
  return null;
}

// The count in "자동으로 확인할 자료가 아직 없는 규칙이 {n}개 있어요" (daily.notChecked): the unknown rules whose own reason (unknownWhy,
// say-why 32) is not shown. #248 review: with SK하이닉스 missing today's price, the three tiles' price reason was there and the line
// still said the rules had no data; a rule its own line explains is not counted, and with every one explained the line is not shown.
// #252 review S2: nor the 재무 경고 rule when every holding it could not check is a US stock or an ETF (pf.js usEtfOnly) and say-why 7's
// line says so (fixnote.jsx UsEtfLine). Any other unchecked holding (a Korean one, a listed infrastructure fund, KRX 금현물) still counts.
const usEtfExplained = (r) => r.id === "warn" && !!r.usEtfOnly && !!(C.pfr && C.pfr.usEtf);
export const notCheckedN = (st, late = false) => (st && Array.isArray(st.rules)
  ? st.rules.filter((r) => r.state === "unknown" && !unknownWhy(r, late) && !usEtfExplained(r)).length : 0);

const STATE_ICON = { ok: { name: "check-circle", tone: "ok" }, broken: { name: "warning", tone: "on" } };
// One rule: its name, then ✓ (괜찮아요) or ! with what was found, or 확인하지 못했어요 (with its reason when there is one: say-why 32).
export function RuleTile({ r, late = false }) {
  const ic = STATE_ICON[r.state];
  const detail = ruleDetail(r);
  const why = unknownWhy(r, late);
  const bg = r.state === "ok" ? COLOR.okBg : r.state === "broken" ? COLOR.watchBg : COLOR.page;
  return (
    <div data-ui-v2="pf-rule" data-rule={r.id} data-state={r.state} style={{ background: bg, borderRadius: RADIUS.md, padding: `${SPACE(2) + 2}px ${SPACE(3)}px`,
      display: "flex", alignItems: "flex-start", gap: SPACE(2), minWidth: 0 }}>
      {ic && <span role="img" aria-label={r.state === "ok" ? C.daily.ok : undefined} aria-hidden={r.state === "ok" ? undefined : true}
        style={{ display: "flex", flexShrink: 0, marginTop: 1 }}><Icon name={ic.name} size={20} tone={ic.tone} /></span>}
      <span style={{ minWidth: 0, flex: 1 }}>
        <span style={tx(SIZE.xs, WEIGHT.bold, COLOR.ink, { display: "block", lineHeight: 1.4 })}>{ruleLabel(r)}</span>
        {r.state === "unknown" ? <span data-ui-v2="pf-rule-unknown" data-why={why ? r.why : undefined} style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block", wordBreak: "keep-all" })}>{why || C.pfr.unknown}</span>
          : detail && <span data-ui-v2="pf-rule-detail" style={tx(SIZE.xs, WEIGHT.bold, r.state === "broken" ? COLOR.watch : COLOR.ok, { display: "block", wordBreak: "keep-all" })}>{detail}</span>}
        {/* 2026-11-08 (Jack): why 재무 경고 0개 could not be checked, when a Korean holding's 이자보상배율 check is off */}
        <IcrOffLine show={r.id === "warn" && r.state === "unknown" && !!r.icrOff} />
        {/* 2026-11-13 (Jack, Q14): and when a holding's numbers are blank because of the unit check (pf.js unit), before the currency */}
        <UnitChkLine show={r.id === "warn" && r.state === "unknown" && !!r.unit} />
        {/* 2026-11-08 (Jack): and when a Korean holding files its statements in another currency (pf.js stmtCur) */}
        {r.id === "warn" && r.state === "unknown" && <StmtCurLine cur={r.stmtCur} />}
        {/* 2026-11-14 (Jack): and when a Korean holding's checks could not run for lack of input (pf.js noData) */}
        <NoDataLine show={r.id === "warn" && r.state === "unknown" && !!r.noData} />
        {/* say-why 7 (Jack, 2026-12-13): and when a holding is a US stock or an ETF, which this rule does not check yet (pf.js usEtf) */}
        <UsEtfLine show={r.id === "warn" && r.state === "unknown" && !!r.usEtf} />
      </span>
    </div>
  );
}

export function RuleTiles({ st, late = false }) {
  return (
    <div data-ui-v2="pf-rules" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: SPACE(2), marginTop: SPACE(3) }}>
      {st.rules.map((r) => <RuleTile key={r.id} r={r} late={late} />)}
    </div>
  );
}

// "{date} 종가로 점검했어요" (only when at least one rule was checked: with every tile 확인하지 못했어요 nothing was) ·
// "내 규칙 {n}개 중 {k}개를 지키고 있어요" · the first broken rule's line · the unchecked count.
export function RulesHead({ st, pxDate, late = false }) {
  const md = mdText(pxDate);
  const line = brokenLine(st);
  return (
    <div data-ui-v2="pf-head" data-kept={st.kept} data-checked={st.checked} style={{ marginTop: SPACE(3) }}>
      {md && st.checked > 0 && <div data-ui-v2="pf-checked" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{fill(C.pfr.checked, { date: md })}</div>}
      {st.checked > 0 && <div data-ui-v2="pf-kept" style={tx(SIZE.body, WEIGHT.heavy, COLOR.ink, { marginTop: SPACE(1) })}>{fill(C.pfr.kept, { n: st.checked, k: st.kept })}</div>}
      {line && <div data-ui-v2="pf-broken" style={tx(SIZE.sm, WEIGHT.semi, COLOR.watch, { marginTop: SPACE(1) })}>{line}</div>}
      {notCheckedN(st, late) > 0 && <Note data-ui-v2="pf-not-checked">{fill(C.daily.notChecked, { n: notCheckedN(st, late) })}</Note>}
      {/* Jack, 2026-12-16 (answer A): a holding 점검 leaves out alone (pf.js pfState left), with his line */}
      <SpOutNote left={st.left} />
      <RuleTiles st={st} late={late} />
    </div>
  );
}

// A weight bar in the holding's navy shade (Part C: by weight rank; logo colours never colour a chart).
function WeightBar({ w, shade }) {
  return (
    <div aria-hidden="true" style={{ height: SPACE(1) + 2, background: COLOR.page, borderRadius: 999, marginTop: SPACE(1) }}>
      <div style={{ width: `${Math.min(100, Math.max(0, w * 100))}%`, height: "100%", background: shade, borderRadius: 999 }} />
    </div>
  );
}

// One portfolio made with 가진 종목 넣기 (홈 · 포트폴리오). st: pfState (or { ok: false } on stale or failed data, then
// no number), m: deckMoney (value and, when every holding has a 평균 단가, 원금 · 수익).
// onRules: opens 내 규칙 정하기 (포트폴리오 only).
// onRecord (v19.6a, 포트폴리오 only): (t, name) opens that stock's record sheet; a holding sold down to 0 and kept (남겨 두기)
// is listed after the held ones with "0주", so its 기록 (a later dividend, a new purchase) stays reachable. footer: under the list.
// pxDate (2026-11-14): the data's Korean price date, the no-trade line's date when the check carries none (st.pxDate first).
// late (rules.js checkState, Jack 2026-11-19; review): data checked on an older close shows nothing labelled 오늘 or meaning
// today: no line about today's rate or today's data and none of the numbers only they explain (with a stock missing from the
// data: no value and no 원금 · 수익; with dollar costs at today's rate: no 원금 · 수익), no day's change on the rows and no
// no-trade line, no 포트폴리오에서 빼기 (its reason is the missing line). The rule head and the weights stay.
// countRowOf (포트폴리오 only): (t) -> sharecount.countRow's { note, card, button } (지금 가진 주식 수를 알려 주세요, jack_1213 section 5).
// countCtx (홈): rules.js todayCtx, for the lines of a typed count in use (sharecount.jsx HeldCountNote).
// whyCtx (포트폴리오; 홈 uses countCtx): rules.js todayCtx, for the line of a holding left out (spheld.js spWhyOf: Jack's lines of 12-15).
export function ImportedDeck({ deck, st, m: m0, openStock, byT, onRemove, onMore, onRules, onRecord = null, footer = null, home = false, pxDate = null, late = false, aged = null,
  countRowOf = null, countCtx = null, whyCtx = null }) {
  const m = late && m0 && m0.absent && m0.absent.length ? { ok: false } : m0;
  const moneyLine = !!(m && m.ok && m.cost != null && !(late && m.usdToday));
  const noAvgShown = !!(m && m.ok && m.cost == null && C.deck.noAvg && (m.noAvg || []).some((k) => String(k).startsWith("name:") || !avgOf(deck, k)));
  const noPx = !!(m && !m.ok && !late && m.why === "price" && Array.isArray(m.noPx) && m.noPx.length > 0 && C.deck.noPrice);
  if (m !== m0) lateSay(`${deck.id}: the value, money put in and return are left out (${m0.absent.map((a) => a.t).join(", ")} missing from the data; the line that says so speaks of today's data)`);
  else if (late && m && m.ok && m.cost != null && m.usdToday) lateSay(`${deck.id}: money put in and return are left out (dollar average prices converted at the data's rate, which the approved line calls today's)`);
  if (late) lateSay(`${deck.id}: the rows' day's change and no-trade line are left out (they speak of today)`);
  // every holding, also one 점검 leaves out alone (pf.js pfState rowsAll: its row keeps its "–" and line, the others their weights)
  const rows = st && st.ok ? st.rowsAll || st.view.rows : null;
  const shades = rows ? holdingShades(rows.map((r) => r.w)) : [];
  const n = rows ? rows.length : (deck.imported || []).length;
  const items = m && m.ok ? [{ label: C.today.value, value: wonText(m.value) }] : [];
  // v19.6a: holdings sold down to 0 and kept (their records add up to 0 shares, held.js)
  const units = onRecord ? heldUnits(deck) : null;
  const soldOut = onRecord ? (deck.holdings || []).filter((h) => h && units.has(h.t) && !(units.get(h.t) > 0)) : [];
  return (
    <Card data-ui-v2={home ? "deck-strip" : undefined} data-deck-id={deck.id} data-kind="imported">
      <div style={{ display: "flex", alignItems: "center", gap: SPACE(2) }}>
        <h3 style={tx(SIZE.h3, WEIGHT.heavy, COLOR.ink, { flex: 1, minWidth: 0 })}>{shownName(deck.name)}</h3>
        {onMore && <button type="button" onClick={onMore} style={{ border: "none", background: "none", minHeight: 44, cursor: "pointer",
          ...tx(SIZE.xs, WEIGHT.bold, COLOR.text2, { textDecoration: "underline", textUnderlineOffset: 3 }) }}>{C.today.more}</button>}
      </div>
      {items.length > 0 && <div style={{ marginTop: SPACE(2) }}><StatStrip items={items} /></div>}
      {moneyLine && (
        <div data-ui-v2="deck-money" style={tx(SIZE.xs, WEIGHT.semi, COLOR.text2)}>
          {fill(C.deck.money, { cost: wonText(m.cost), gain: (Math.round(m.gain) > 0 ? "+" : "") + wonText(m.gain), pct: signedPct(m.ret * 100) })}
        </div>
      )}
      {moneyLine && m.usdToday && <Note data-ui-v2="usd-today">{C.pfr.usdToday}</Note>}
      {/* say-why 27 (Jack, 2026-12-13): no 원금 · 수익 because a holding has no 평균 단가 (track.js importedMoney noAvg: a row added by name
          only, or a held stock whose open lots have no price typed, pf.avgOf null), said in that line's place. Not when every such row
          has a 평균 단가 and the money put in is unknown for another reason (a dollar lot without today's rate): his line would not be true */}
      {noAvgShown && <Note data-ui-v2="deck-no-avg">{C.deck.noAvg}</Note>}
      {/* say-why 38 (Jack, 2026-12-13): no value because a held stock in today's data has no price today (track.js noPx), named in the
          value's place; not on an older close (his line speaks of today's price) */}
      {noPx && <Note data-ui-v2="deck-no-price">{fill(C.deck.noPrice, { names: m.noPx.join(", ") })}</Note>}
      {m && m.absent && m.absent.length > 0 && <MissingNote absent={m.absent} deckId={deck.id} />}
      {/* #186 follow-up (Jack, 2026-12-03, answer 9): held stocks bought before a split no filing confirms (pf.js spl), left out of the
          value and 원금 · 수익; each one's row says why its weight is blank (SpHeldNote) */}
      {m && m.spl && m.spl.length > 0 && <SpNote spl={m.spl} deckId={deck.id} />}
      {/* 2026-11-19 (Jack): a held Korean stock at its last confirmed close (pxd) is in the value and the rows below: named, with his
          line. Korean stocks only: this card named no US stock at an earlier close before, and that stays as it was. 2026-11-20 (Jack:
          "US stocks carry like Korean ones … the same line"): a US stock carried because Yahoo had no close (pxc) is named too */}
      {rows && <OwnCloseNote groups={ownCloseGroups(rows.map((r) => r.s).filter(ownCarried), { kr: pxDate, us: null })} data-deck-id={deck.id} />}
      {st && st.ok && <RulesHead st={st} pxDate={st.pxDate} late={late} />}
      {onRules && (
        <div data-ui-v2="pf-rules-edit" style={{ marginTop: SPACE(2) }}>
          <Button kind="secondary" onClick={onRules}>{C.lim.title}</Button>
        </div>
      )}
      <div style={tx(SIZE.xs, WEIGHT.bold, COLOR.text2, { marginTop: SPACE(4) })}>{fill(C.deck.mine, { n })}</div>
      {rows && rows.map((r, i) => {
        const a = r.t ? avgOf(deck, r.t) : null;
        const sub = r.frozen ? fill(C.app.asOf, { md: mdText(r.date) })
          // say-why 31 (Jack, 2026-12-13): a held row put in by amount (금액으로 넣기: held.importedUnits turned it into shares at that day's
          // close) shows no quantity: his line in the quantity's place
          : r.byAmount ? (C.deck.byAmount ? <span data-ui-v2="pf-by-amount">{C.deck.byAmount}</span> : null)
          : a ? fill(C.deck.holding, { qty: qtyText(r.qty), price: money(a.avg, a.ccy) }) : fill(C.plan.shares, { n: qtyText(r.qty) });
        const open = r.t && !r.absent && openStock && isCompany(byT && byT.get(r.t)) ? () => openStock(r.t) : undefined;
        const cr = r.t && !r.absent && countRowOf ? countRowOf(r.t) : { note: null, card: null, button: null };
        return (
          <div key={r.key} data-pf-holding={r.key} data-weight={r.w != null ? Math.round(r.w * 1000) / 10 : undefined}>
            <ListRow title={r.nk} sub={sub} value={r.w != null ? `${pct(r.w)}%` : r.spl ? <SpDash t={r.t} /> : null} change={!late && !r.absent && r.s ? (r.s.d1 ?? null) : null} onClick={open}
              lead={r.t ? <CoMark t={r.t} name={r.nk} size={SPACE(9)} /> : null} />
            {r.w != null && <WeightBar w={r.w} shade={shades[i] || HOLDING_SHADES[HOLDING_SHADES.length - 1]} />}
            {/* 2026-11-14 (Jack, design chat 2026-11-08): no change today, said under the row (its change stays empty, never 0.0%) */}
            {!late && !r.absent && r.s && <DayNote s={r.s} md={mdText((st && st.pxDate) || pxDate)} style={{ marginTop: SPACE(1) }} />}
            {/* 2026-11-20 (Jack, a): left out past the age limit of its last confirmed close: his line under the row */}
            {r.absent && <KrAgedLine aged={aged} t={r.t} style={{ marginTop: SPACE(1) }} />}
            <SpHeldNote show={!!r.spl} t={r.t} why={r.spl && (whyCtx || countCtx) ? spWhyOf(deck, r.t, whyCtx || countCtx) : null} style={{ marginTop: SPACE(1) }} />
            {cr.note}
            {!countRowOf && countCtx && r.t && !r.absent && <HeldCountNote deck={deck} t={r.t} ctx={countCtx} style={{ marginTop: SPACE(1) }} />}
            {cr.card}
            {/* Jack, 2026-12-07 (answer 3 on #213): a row bought before a split no filing confirms (pf.js spl: its weight rules cannot be
                checked) gets the missing row's 포트폴리오에서 빼기 too, the same removal (also on an older close: its line does not speak of
                today's data) */}
            {((r.absent && onRemove && !late) || (r.spl && onRemove) || (onRecord && r.t) || cr.button) && (
              <div data-ui-v2="row-actions" style={{ display: "flex", gap: SPACE(2), flexWrap: "wrap", padding: `${SPACE(1)}px 0 ${SPACE(2)}px` }}>
                {onRecord && r.t && <RecordButton name={r.nk} onClick={() => onRecord(r.t, r.nk)} />}
                {cr.button}
                {((r.absent && !late) || r.spl) && onRemove && (
                  <div data-ui-v2="missing-remove">
                    <Button kind="secondary" onClick={() => onRemove(r.t, r.absent ? "absent" : "spl")} style={{ width: "auto", padding: `0 ${SPACE(4)}px` }}>{C.missing.remove}</Button>
                  </div>
                )}
              </div>
            )}
          </div>
        );
      })}
      {onRecord && soldOut.map((h) => (
        <div key={h.t} data-pf-holding={h.t} data-sold-out={h.t}>
          <ListRow title={h.nk} sub={fill(C.plan.shares, { n: 0 })} lead={<CoMark t={h.t} name={h.nk} size={SPACE(9)} />} />
          <div data-ui-v2="row-actions" style={{ padding: `${SPACE(1)}px 0 ${SPACE(2)}px` }}><RecordButton name={h.nk} onClick={() => onRecord(h.t, h.nk)} /></div>
        </div>
      ))}
      {footer}
    </Card>
  );
}
