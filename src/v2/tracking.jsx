// 포트폴리오 tracking sheet (v18.3 Part E): value, money put in and return, the return since the start against KOSPI over
// the same dates (two numbers; the line chart comes with v18.0's per-stock history), each holding's weight bar with its
// target mark, and 추가로 넣을 돈. Everything reads the daily check (rules.js): nothing is shown from stale or failed
// data, and a number whose input is missing is left out, never estimated.
import React, { useEffect, useMemo, useState } from "react";
import { COLOR, SIZE, WEIGHT, SPACE } from "../ui/tokens.js";
import { MoneyInput, Amount } from "../ui/components.jsx";
import { C, fill, p1, wonText } from "./format.js";
import { Note, OwnCloseNote, tx } from "./ui.jsx";
import { ownCloseGroups } from "./stocklist.js";
import { signedPct } from "./deckcalc.js";
import { deckMoney, deckVsKospi, spWhole, addMoney, addMessage, bandOf, plainEdges } from "./track.js";

// "+" only when the amount shown is above 0 (2026-11-24, PR #177: a fraction of a won reads "0원", never "+0원", as on 홈)
const signedWon = (v) => (Math.round(v) > 0 ? "+" : "") + wonText(v);
// Each left-out number is logged once per page view (loudly, with the reason), not on every render.
const warned = new Set();
const warnOnce = (msg) => { if (!warned.has(msg)) { warned.add(msg); console.warn(msg); } };
const BAND = ["low", "high", "trim"];

// Value, 원금 · 수익, and 포트폴리오 vs 코스피 since the deck's first purchase. m: deckMoney(deck, de).
// v19.0c: a held stock missing from today's data is left out of the comparison too (the same money as the totals).
// The two comparison boxes wait for the approved name of the first one (deck.vsMine).
// spT (#213 review, 2026-12-07; track.spOut): the stocks 내 수익 leaves out whole for a split no filing confirms, its history entries
// included; they leave the comparison and the notes under it whole too (portfolio.jsx names them with SpNote: spLine). vs: the comparison
// the screen already made with the same inputs (track.deckVsKospi), else it is made here. Without either, as before.
export function DeckSummary({ deck, de, m, load, spT = null, vs = null }) {
  // v19.6a [Q4]: with sales, 내 포트폴리오 = (value now + sale money) / all money put in − 1 (lots.kospiMirror), the same money
  // KOSPI is measured on; with no sale it equals the return above. Each held stock's value is the daily check's own.
  const k = useMemo(() => vs || deckVsKospi(deck, de, m, load, spT), [vs, deck, de, load, m.cost, m.per, spT]);
  // the notes under the boxes speak of the records the comparison counts: a stock it leaves out whole (spWhole) is not in them
  const whole = spWhole(de, spT);
  const kept = (r) => !(whole && r && whole.has(r.t));
  const hasDivs = (deck.divs || []).some(kept) || (deck.history || []).some((e) => e && kept(e) && (e.divs || []).length > 0);
  const hasSales = (deck.sales || []).some(kept) || (deck.history || []).some((e) => e && kept(e) && (e.sales || []).length > 0);
  // the two boxes only on the same basis (round-1 review): without 내 포트폴리오 on the KOSPI basis (a held stock's value
  // unknown, k.mine null) neither box shows; the return above (원금 basis) is never put beside 코스피.
  const both = k.ok && k.mine != null;
  // the note under them (Jack, 2026-11-13): after a sale deck.vsSold ("판 금액까지 넣어서 비교했어요. 배당은 넣지 않았어요."),
  // with dividends only deck.vsNoDiv ("배당은 빼고 비교했어요.")
  const vsNote = both && hasSales ? C.deck.vsSold : both && hasDivs ? C.deck.vsNoDiv : null;
  // Jack 12-03 (answer 10): when money went in or out after the comparison's start (a sale, or a purchase dated after the first
  // purchase: k.flows, track.indexSince), the KOSPI figure follows those dates instead of KOSPI's plain change since the start:
  // deck.vsFlow says so, right under the two boxes and before the note above. A portfolio bought on one date with no sale has none.
  const flowNote = both && k.flows > 0 ? C.deck.vsFlow : null;
  // say-why 36 (Jack, 2026-12-13): the comparison could have been made (the money put in is known) but KOSPI's own record does not
  // cover the same dates (track.indexSince: no KOSPI history in macro.json, noIndex; it does not end on today's price date, end; it
  // starts after a purchase date, start): his line in the boxes' place. Not for any other reason (a record without a won cost or a
  // readable date, a 가진 종목 row: track.js why cost · date · sale · imported), where his line would not be true.
  const noIdx = C.deck.vsMine && C.deck.vsNoIdx && m.cost != null && !k.ok && ["noIndex", "end", "start"].includes(k.why);
  useEffect(() => {
    if (m.noFx.length) warnOnce(`[v2] ${deck.id}: US purchases without an exchange rate (${m.noFx.join(", ")}): money put in and return left out`);
    if (m.cost != null && !k.ok) warnOnce(`[v2] ${deck.id}: KOSPI comparison left out (${k.why})`);
    if (k.ok && k.mine == null) warnOnce(`[v2] ${deck.id}: KOSPI comparison left out (a held stock's value is unknown, so the portfolio side has no number on the same basis)`);
  });
  return (
    <div data-ui-v2="deck-summary" style={{ marginTop: SPACE(3) }}>
      <div data-ui-v2="deck-value" style={tx(SIZE.h2, WEIGHT.heavy, COLOR.ink)}><Amount text={wonText(m.value)} /></div>
      {m.cost != null && (
        <div data-ui-v2="deck-money" style={tx(SIZE.xs, WEIGHT.semi, COLOR.text2)}>
          {fill(C.deck.money, { cost: wonText(m.cost), gain: signedWon(m.gain), pct: signedPct(m.ret * 100) })}
        </div>
      )}
      {m.noFx.length > 0 && C.deck.noFx && <Note data-ui-v2="deck-no-fx">{C.deck.noFx}</Note>}
      {both && !C.deck.vsMine && <span data-ui-v2="vs-kospi" data-pending="1" hidden />}
      {both && C.deck.vsMine && (
        <div data-ui-v2="vs-kospi" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))", gap: SPACE(2), marginTop: SPACE(3) }}>
          <div data-ui-v2="vs-mine" style={{ background: COLOR.page, borderRadius: 12, padding: `${SPACE(2)}px ${SPACE(3)}px`, ...tx(SIZE.sm, WEIGHT.heavy, COLOR.ink) }}>
            {fill(C.deck.vsMine, { pct: signedPct(k.mine * 100) })}
          </div>
          <div data-ui-v2="vs-index" style={{ background: COLOR.page, borderRadius: 12, padding: `${SPACE(2)}px ${SPACE(3)}px`, ...tx(SIZE.sm, WEIGHT.heavy, COLOR.text2) }}>
            {fill(C.deck.vsKospi, { pct: signedPct(k.ret * 100) })}
          </div>
        </div>
      )}
      {noIdx && <Note data-ui-v2="vs-no-index" data-why={k.why}>{C.deck.vsNoIdx}</Note>}
      {C.deck.vsMine && flowNote && <Note data-ui-v2="vs-flow" data-flows={k.flows}>{flowNote}</Note>}
      {C.deck.vsMine && vsNote && <Note data-ui-v2="vs-note" data-why={hasSales ? "sold" : "divs"}>{vsNote}</Note>}
    </div>
  );
}

// v19.0c: "오늘 데이터에 없는 종목 {n}개({names})는 빼고 계산했어요." — the old app's sentence (Jack, 2026-11-04). names:
// "이름 금액" joined by ", " like the old app: the Korean name (or a US ticker, easier to recognise than the cut-off US
// names), then the money put in (만원 style); a stock without a won cost shows its name only. Logged once per view.
export function missingNames(absent) {
  return (absent || []).map((a) => {
    const name = a.cls === "us" ? a.t : (a.nk || a.t);
    return a.cost != null && a.cost > 0 ? `${name} ${wonText(a.cost)}` : name;
  }).join(", ");
}
export function MissingNote({ absent, deckId }) {
  const names = missingNames(absent);
  useEffect(() => {
    warnOnce(`[v2] ${deckId}: ${absent.length} held stock(s) not in today's data, left out of the totals and the weights: ${absent.map((a) => a.t).join(", ")}`);
  });
  return <Note tone="watch" data-ui-v2="missing-line">{fill(C.missing.line, { n: absent.length, names })}</Note>;
}
// #186 follow-up (Jack, 2026-12-03, answer 9): "주식 수가 크게 바뀌었는데 공시로 확인하지 못한 종목 {n}개({names})는 빼고 계산했어요." — the
// held stocks bought before a split no filing confirms (track.js spl · spheld.js), left out of the totals. Placed, filled and logged as the
// missing line above (names: missingNames, "이름 금액" joined by ", "), right after it when both show.
export function SpNote({ spl, deckId }) {
  const names = missingNames(spl);
  useEffect(() => {
    warnOnce(`[v2] ${deckId}: ${spl.length} held stock(s) bought before a split no filing confirms (spNo), left out of the totals and the weights: ${spl.map((a) => a.t).join(", ")}`);
  });
  return C.missing.spNo ? <Note tone="watch" data-ui-v2="sp-no-line">{fill(C.missing.spNo, { n: spl.length, names })}</Note> : null;
}
// The stocks SpNote names on a built portfolio's card: deckMoney's (m.spl: held over the day, left out of the totals), then (#213 review,
// 2026-12-07), while 내 포트폴리오 · 코스피 shows (vs: track.deckVsKospi with spT; DeckSummary's both, with its approved name), every other
// stock that comparison leaves out whole for the same split (spT: one taken out with its sales kept in history, a sold-out one kept, or
// one bought again after the day), by the name its records keep and without an amount (what is left of its money at the old count is
// not known). One line for all of them.
export function spLine(deck, m, spT, vs) {
  const held = (m && m.spl) || [];
  if (!(spT instanceof Set) || !spT.size || !(vs && vs.ok && vs.mine != null) || !C.deck.vsMine) return held;
  const named = new Set(held.map((a) => a.t));
  const more = [...spT].filter((t) => !named.has(t)).map((t) => {
    const h = ((deck && deck.holdings) || []).find((x) => x && x.t === t) || ((deck && deck.history) || []).filter((e) => e && e.t === t).pop() || {};
    return { t, nk: h.nk || t, cls: h.cls || null, cost: null };
  });
  if (more.length) warnOnce(`[v2] ${deck && deck.id}: ${more.map((a) => a.t).join(", ")}: records held over a split no filing confirms (spNo), the stock not blanked as a holding (taken out, sold out, or bought again after the day): left out of the KOSPI comparison whole, as on the returns screen`);
  return more.length ? [...held, ...more] : held;
}
// The weight bars, the bands and 추가로 넣을 돈 wait while a held stock is missing from today's data (rules.js paused).
export function PausedNote() {
  return <Note data-ui-v2="weights-paused">{C.missing.paused}</Note>;
}

// "종목별 · 수익률" header and the legend of the weight bars. plain: see plainEdges. paused: no weight bars today, so no legend.
export function ByStockHead({ plain, paused }) {
  return (
    <div style={{ marginTop: SPACE(4) }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
        <span style={tx(SIZE.sm, WEIGHT.bold, COLOR.ink)}>{C.deck.byStock}</span>
        <span style={tx(SIZE.xs, WEIGHT.semi, COLOR.text3)}>{C.deck.ret}</span>
      </div>
      {!paused && (
        <div data-ui-v2="weight-legend" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>
          <span style={{ display: "block" }}>{C.plan.targetNote}</span>
          {plain && <span style={{ display: "block" }} data-ui-v2="band-note">{C.deck.bandNote}</span>}
        </div>
      )}
    </div>
  );
}

// The weight bar: today's weight (filled), the target (apricot mark) and the three edges used today (thin marks), on a
// scale wide enough for all of them. The v18.1 WeightBar draws only the target, so this one is drawn here.
function BandBar({ w, target, bands, out }) {
  const top = Math.max(w * 1.1, target * 1.6, (bands ? bands[2] : 0) * 1.1, 0.01);
  const at = (v) => `${Math.min(100, Math.max(0, (v / top) * 100))}%`;
  return (
    <div data-ui-v2="band-bar" data-top={top} role="meter" aria-label={C.daily.weight} aria-valuemin={0} aria-valuemax={Math.round(top * 1000) / 10}
      aria-valuenow={Math.round(w * 1000) / 10} aria-valuetext={`${p1(w * 100)}%`}
      style={{ position: "relative", height: SPACE(2) + 2, background: COLOR.page, borderRadius: 999 }}>
      <div style={{ position: "absolute", left: 0, top: 0, bottom: 0, width: at(w), background: out ? COLOR.watch : COLOR.ink, borderRadius: 999 }} />
      {(bands || []).map((b, i) => (
        <div key={i} data-edge={i} style={{ position: "absolute", top: -2, bottom: -2, width: 1, left: at(b), background: COLOR.text3 }} />
      ))}
      <div data-target="1" style={{ position: "absolute", top: -SPACE(1), bottom: -SPACE(1), width: 3, borderRadius: 2, background: COLOR.apricot, left: at(target), transform: "translateX(-1.5px)" }} />
    </div>
  );
}

// Today's weight against the target (both from the daily check), and under it the edges actually used today (CSV 543
// pieces, as the rule book shows them). Outside the band (the status from rules.js) the bar turns amber.
export function WeightLine({ x }) {
  if (x.w == null || !(x.target > 0)) return null;
  const out = BAND.includes(x.status);
  const b = bandOf(x);
  const edges = b ? [fill(C.daily.bandLow, { x: p1(b.bands[0] * 100) }), fill(C.daily.bandHigh, { x: p1(b.bands[1] * 100) }),
    fill(C.daily.bandTrim, { x: p1(b.bands[2] * 100) })] : [];
  return (
    <div data-ui-v2="weight" data-band={out ? x.status : undefined} style={{ padding: `${SPACE(1)}px 0 ${SPACE(2)}px` }}>
      <div style={{ display: "flex", alignItems: "center", gap: SPACE(3) }}>
        <span style={tx(SIZE.xs, WEIGHT.semi, COLOR.text3, { width: SPACE(8) })}>{C.daily.weight}</span>
        <div style={{ flex: 1, minWidth: 0 }}><BandBar w={x.w} target={x.target} bands={b ? b.bands : null} out={out} /></div>
        <span style={tx(SIZE.xs, WEIGHT.bold, COLOR.text2, { minWidth: SPACE(12), textAlign: "right", whiteSpace: "nowrap" })}>{`${p1(x.w * 100)}%`}</span>
      </div>
      {edges.length > 0 && (
        <div data-ui-v2="weight-edges" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { marginTop: SPACE(1) })}>
          {edges.map((e, i) => <span key={i}>{i ? " · " : ""}{e}</span>)}
        </div>
      )}
    </div>
  );
}

// 추가로 넣을 돈: most underweight first, whole shares, skipping 규칙 깨짐 · 확인 필요 · 지켜봐요 and anything above 1.25x
// target (track.js addMoney), then the money left.
export function AddMoney({ de }) {
  const [man, setMan] = useState(0);
  const r = useMemo(() => addMoney(de, man * 10000), [de, man]);
  if (!r.ok) return null;
  const A = C.deck.add;
  const msg = addMessage(r, man * 10000);
  return (
    <div data-ui-v2="add-money" style={{ marginTop: SPACE(5), paddingTop: SPACE(4), borderTop: `1px solid ${COLOR.line}` }}>
      <MoneyInput label={A.label} unit={C.app.manUnit} value={man} onChange={setMan} clearLabel={A.clear}
        quick={[{ label: A.quick[0], add: 10 }, { label: A.quick[1], add: 100 }, { label: A.quick[2], add: 1000 }]} />
      <Note>{A.body}</Note>
      {!man && <Note data-ui-v2="add-empty">{A.empty}</Note>}
      {/* "금액을 늘려 보세요" (CSV 79) only when even the cheapest eligible share costs more than the amount. When every name
          is skipped, or the edges stop every buy, more money would not help: the pending line (omitted until approved). */}
      {msg === "none" && <Note tone="watch" data-ui-v2="add-none">{A.none}</Note>}
      {msg === "noneEligible" && (A.noneEligible ? <Note tone="watch" data-ui-v2="add-none-eligible">{A.noneEligible}</Note>
        : <span data-ui-v2="add-none-eligible" hidden />)}
      {r.buys.length > 0 && (
        <div data-ui-v2="add-buys" style={{ marginTop: SPACE(3) }}>
          {r.buys.map((b) => (
            <div key={b.t} data-add={b.t} style={{ display: "flex", justifyContent: "space-between", gap: SPACE(3), padding: `${SPACE(2)}px 0`, borderBottom: `1px solid ${COLOR.line}` }}>
              <span style={tx(SIZE.sm, WEIGHT.bold, COLOR.ink, { minWidth: 0 })}>{b.nk}</span>
              <span style={tx(SIZE.sm, WEIGHT.bold, COLOR.ink, { flexShrink: 0, textAlign: "right" })}>
                <span>{fill(C.plan.shares, { n: b.shares.toLocaleString("ko-KR") })}</span>{" · "}<span>{wonText(b.cost)}</span>
              </span>
            </div>
          ))}
          <div data-ui-v2="add-left" style={tx(SIZE.xs, WEIGHT.semi, COLOR.text2, { marginTop: SPACE(2) })}>
            {fill(A.left, { leftText: fill(A.leftText, { x: wonText(r.left) }) })}
          </div>
          {/* v19.1c: a share bought here at a US stock's earlier close (its pxd, carried by the daily check) is named */}
          <OwnCloseNote groups={ownCloseGroups(r.buys.map((b) => de.holdings.find((x) => x.t === b.t)), null)} />
        </div>
      )}
    </div>
  );
}

export { deckMoney, plainEdges };
