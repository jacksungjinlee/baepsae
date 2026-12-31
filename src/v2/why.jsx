// 왜 움직였나 (v18.3 Part E): one held stock, one day. Reached from 오늘: the 크게 움직인 종목 note (자세히 보기) and a
// big mover's row in my stocks. REDESIGN 3: header (name, industry, official close, change, date), the verdict band,
// then the checks:
//   1. 이 종목만 빠진 게 아니에요: every stock of the same real industry group (5+ members, same market) today, mine
//      highlighted, group average marked. Never for a missing, "other" or "etc" group.
//   2. (news, v18.4) hidden.
//   3. 내 규칙: the rule book with today's results (Part C), the explainer folded.
// 다음에 확인할 일 and the "past big days" fold wait for v18.0. Sources are folded at the bottom.
// A price move is never a rule: the verdict comes from the daily check only.
// v19.0b: the verdict band carries a state icon (check-circle when calm, flag when there is something to look at), never a
// 뱁이 picture. Pill colours: 규칙 깨짐 navy, the other alerts amber (watch), calm green. The price is a big number with a
// smaller unit.
import React from "react";
import { COLOR, SIZE, WEIGHT, SPACE, RADIUS } from "../ui/tokens.js";
import { HeroBand, DotStrip, Collapsible, StatusChip, Amount } from "../ui/components.jsx";
import { hasGroup, todayD1 } from "./engine.js";
import { priceMdSaid, lineDate } from "./cofmt.js";
import { C, fill, priceText } from "./format.js";
import { Page, Card, AppBar, ScreenTitle, Footer, Note, DateLine, KrOwnCloseLine, tx } from "./ui.jsx";
import { CoMark } from "./logo.jsx";
import { SdivWaitNote } from "./fixnote.jsx";
import { StatusLines, HoldingRules, shortLineIn } from "./daily.jsx";
import { signedPct } from "./deckcalc.js";
import { peerGroup, keptCount } from "./track.js";
import { useDaily, confirmer, brokenTitle } from "./today.jsx";
import { backLabel } from "./build.jsx";
import { lateSay } from "./tradedays.js";
import { notCheckedRule } from "./rules.js";

const R = () => C.plan.rules;
const BAND = ["low", "high", "trim"];

// Rules with approved wording that the rule book shows (keptCount counts only those).
const kept = (x) => keptCount(x, { roe: !!R().roeLimit, op: !!R().opLimit });

// 준비 중 rules and those line 4c leaves not checked (rules.js notCheckedRule), as on 홈 and 포트폴리오 (evaluateDeck notChecked)
const pendingCount = (x) => (x.rules || []).filter((r) => notCheckedRule(r, x.unit)).length;
// The verdict band shows the holding's status lines (StatusLines) for every status but 할 일 없음 ("none"); #310 review S1: then the rule
// book below leaves line 4c out (daily.jsx shortLineIn), so the screen says it once.
const linesShown = (x) => x.status !== "none";

// wait: Jack's line 18 (2026-12-30) when the verdict shows the holding's weight (the band line 「비중 · 지금 x%」), right under it (Why below)
function Verdict({ x, g, names, onConfirm, wait = null }) {
  const nc = pendingCount(x);
  const ncLine = nc > 0 ? <span style={{ display: "block" }} data-ui-v2="why-not-checked">{fill(C.daily.notChecked, { n: nc })}</span> : null;
  if (x.status === "none" || BAND.includes(x.status)) {
    const k = kept(x);
    const together = g.ok && g.together;
    let title = together ? C.why.together : k ? fill(C.why.keptTitle, { n: k }) : null;
    const calm = x.status === "none";
    // 할 일 없음, or the weight band's own label (먼저 사요 · 더 안 사요 · 일부 팔아요) as on the chips
    const eyebrow = calm ? (title ? C.why.noTodo : undefined) : (C.daily.band && C.daily.band[x.status]) || undefined;
    if (!title) title = calm ? C.why.noTodo : x.nk;
    return (
      <div style={{ marginTop: SPACE(4) }} data-ui-v2="why-verdict" data-status={x.status}>
        <HeroBand tone={x.status === "trim" ? "alert" : "calm"} level="watch" eyebrow={eyebrow} title={title}
          body={together && k ? <><span style={{ display: "block" }}>{fill(C.why.keptBody, { n: k })}</span>{ncLine}</> : ncLine}
          inset={linesShown(x) ? <><StatusLines x={x} names={names} />{wait}</> : null} />
      </div>
    );
  }
  const eyebrow = x.status === "broken" ? C.daily.broken : x.status === "check" && C.daily.check ? C.daily.check : C.daily.watch;
  return (
    <div style={{ marginTop: SPACE(4) }} data-ui-v2="why-verdict" data-status={x.status}>
      <HeroBand tone="alert" level={x.status === "broken" ? "broken" : "watch"} eyebrow={eyebrow} title={x.status === "broken" ? brokenTitle(x.nk) : x.nk} body={ncLine}
        inset={<><StatusLines x={x} names={names} onConfirm={onConfirm} />{wait}</>} />
    </div>
  );
}

function Check({ n, title, children, ...rest }) {
  return (
    <Card {...rest}>
      <div style={{ display: "flex", gap: SPACE(3), alignItems: "flex-start" }}>
        <span aria-hidden="true" style={{ width: SPACE(7), height: SPACE(7), borderRadius: 999, background: COLOR.primary, flexShrink: 0,
          display: "flex", alignItems: "center", justifyContent: "center", ...tx(SIZE.xs, WEIGHT.heavy, COLOR.onPrimary) }}>{n}</span>
        <div style={{ flex: 1, minWidth: 0 }}>
          {title && <h3 style={tx(SIZE.body, WEIGHT.heavy, COLOR.ink, { lineHeight: 1.4 })}>{title}</h3>}
          {children}
        </div>
      </div>
    </Card>
  );
}

function Explainer() {
  const arrow = <span aria-hidden="true" style={tx(SIZE.xs, WEIGHT.bold, COLOR.text3)}>{"→"}</span>;
  return (
    <div style={{ marginTop: SPACE(3) }}>
      <Collapsible title={C.why.explainTitle}>
        <div data-ui-v2="why-explain" style={{ display: "flex", flexWrap: "wrap", gap: SPACE(2), alignItems: "center" }}>
          <StatusChip tone="ok">{C.daily.ok}</StatusChip>{arrow}<StatusChip tone="watch">{C.daily.watch}</StatusChip>{arrow}
          <StatusChip tone="broken">{C.daily.broken}</StatusChip>
        </div>
        {C.why.explainBody && <p style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { marginTop: SPACE(2) })}>{C.why.explainBody}</p>}
      </Collapsible>
    </div>
  );
}

function Sources({ s, g, x, md }) {
  const fy = (x.rules || []).reduce((a, r) => (Number.isInteger(r.fy) && (a == null || r.fy > a) ? r.fy : a), null);
  const rows = [
    // Every non-US row is a Korean-market close (stocks, and the bond and gold cushion ETFs, cls bond / metal). Without a
    // close date (md null: a US stock in a file without usPxDate, never the Korean date) the price row is left out: both
    // lines need the date (said in the console by priceMdSaid).
    !md ? null : s.cls === "us" ? (C.why.srcPriceUs ? [C.why.srcPrice, fill(C.why.srcPriceUs, { md })] : null) : [C.why.srcPrice, fill(C.why.srcPriceKr, { md })],
    g.ok ? [C.why.srcInd, fill(C.why.srcIndN, { ind: s.indName, n: g.n })] : null,
    fy ? [C.why.srcRules, fill(C.app.reportYear, { year: fy })] : null,
  ].filter(Boolean);
  if (!rows.length) return null;
  return (
    <Card data-ui-v2="why-sources">
      <Collapsible title={C.why.sources}>
        {rows.map(([k, v]) => (
          <div key={k} style={{ display: "flex", gap: SPACE(3), padding: `${SPACE(2)}px 0`, borderBottom: `1px solid ${COLOR.line}` }}>
            <span style={tx(SIZE.xs, WEIGHT.bold, COLOR.ink, { width: SPACE(16), flexShrink: 0 })}>{k}</span>
            <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { minWidth: 0 })}>{v}</span>
          </div>
        ))}
      </Collapsible>
    </Card>
  );
}

export function Why({ load, store, setStoreData, target, onBack, pad }) {
  const { ev } = useDaily(load, store);
  const de = ev.ok && target ? ev.decks.find((d) => d.id === target.deckId) : null;
  const x = de && de.ok ? de.holdings.find((h) => h.t === target.t) || null : null;
  const s = x && load.status === "ok" ? load.byT.get(x.t) : null;
  const deck = de ? store.data.decks.find((d) => d.id === de.id) : null;
  if (!x || !s || !deck) {
    return <Page pad={pad}><AppBar onBack={onBack} backLabel={backLabel()} /><Footer /></Page>;
  }
  const names = new Map(deck.holdings.map((h) => [h.t, h.nk]));
  const conf = confirmer(store, setStoreData);
  // late data (rules.js checkState): the peer group is not read (its chart is "…의 오늘 등락"), so the verdict, the peers card
  // and the sources all go without it (verification review, 2026-11-19); said once in the console
  const g = ev.late ? { ok: false } : peerGroup(s, load.data.stocks);
  if (ev.late) lateSay(`why-it-moved ${x.t}: the peer group (same industry) is not read`);
  // The close date of this stock's price (cofmt.priceDate): KR pxDate, US usPxDate, or (v19.1c) its own earlier close (pxd).
  // A US price never takes the Korean date: in a file without usPxDate it has no date, and the header and the price source
  // leave the date out with the words that need it (no new words; said once in the console).
  const md = priceMdSaid(load, s, "why-it-moved");
  // The late date line (below) is this stock's market's date, as on the company page (cofmt.lineDate: KR pxDate, US usPxDate,
  // or its own pxd): a US stock on late data is never headed with the Korean date (review 2026-11-19, from #144). A late check
  // needs both dates readable (tradedays.lateDays), so it is not empty; if it ever is, the line is left out (said once).
  const lateDate = ev.late ? lineDate(load, s) : null;
  if (ev.late && !lateDate) lateSay(`why-it-moved ${x.t}: no date of its own market to head the late data with, so the date line is left out`);
  // Today's change as the data gives it (d1, % between official closes). The won change is not shown: worked back from
  // a rounded percentage it would look exact and be off by a few won.
  const d1 = todayD1(s);
  // Jack, 2026-12-30 (answer 18; review of #314, S1): bought before a 주식배당's 배당락, its new shares not listed yet (sdivwait.js): the weight
  // this page shows (the verdict's band line, else the rule book's 지금 x%) reads the old number of shares at the price that already shows the
  // 주식배당. His line once, beside the first of them (none for a holding left out: x.spl, whose weight is blank)
  const waitNote = x.spl ? null : <SdivWaitNote recs={deck} t={x.t} s={s} co={load.coByT ? load.coByT.get(x.t) || null : null} />;
  const bandInVerdict = x.status !== "none" && x.reasons.some((r) => r.code === "band");
  const bandInRules = x.rules.some((r) => r.id === "band" && r.check === "checked" && r.result !== "paused" && r.now != null);
  return (
    <Page pad={pad}>
      <AppBar onBack={onBack} backLabel={backLabel()} />
      {store.refused && <Note tone="watch" data-ui-v2="store-refused">{C.plan.badInput}</Note>}
      {/* late data within 5 trading days (rules.js checkState, Jack 2026-11-19): the date line with its stale words, as on 홈 */}
      {lateDate && <DateLine date={lateDate} fresh={load.fresh} />}
      <div style={{ display: "flex", alignItems: "center", gap: SPACE(3) }}>
        <CoMark t={x.t} name={x.nk} size={SPACE(10)} />
        <div style={{ flex: 1, minWidth: 0 }}><ScreenTitle>{fill(C.why.title, { name: x.nk })}</ScreenTitle></div>
      </div>
      <div data-ui-v2="why-head" style={{ marginTop: SPACE(1) }}>
        <div style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>
          {hasGroup(s) && s.indName ? <><span>{s.indName}</span>{md ? " · " : null}</> : null}{md ? <span>{fill(C.why.close, { md })}</span> : null}
        </div>
        <div style={{ display: "flex", alignItems: "baseline", gap: SPACE(2), flexWrap: "wrap", marginTop: SPACE(1) }}>
          <span data-ui-v2="why-price" style={tx(SIZE.h2, WEIGHT.heavy, COLOR.ink)}><Amount text={priceText(s)} /></span>
          {d1 != null && <span data-ui-v2="why-change" style={tx(SIZE.sm, WEIGHT.bold, d1 < 0 ? COLOR.down : d1 > 0 ? COLOR.upOnPage : COLOR.text2)}>
            {signedPct(d1)}</span>}
        </div>
        {/* 2026-11-19 (Jack): a Korean stock at its last confirmed close (pxd; never a big move, so not expected here): his line */}
        <KrOwnCloseLine load={load} s={s} />
      </div>
      <Verdict x={x} g={g} names={names} onConfirm={(item, answer) => conf(deck.id, item, answer)} wait={bandInVerdict ? waitNote : null} />
      {/* late data (rules.js checkState): no peers card, whose chart is read out as "…의 오늘 등락" (review, 2026-11-19:
          nothing labelled 오늘 on an older close) */}
      {g.ok && (
        <Check n={1} title={g.together ? C.why.c1Title : null} data-ui-v2="why-peers">
          <p style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { marginTop: g.together ? SPACE(1) : 0 })}>
            {fill(C.why.c1Body, { ind: s.indName, n: g.n, k: g.fell })}</p>
          <div style={{ marginTop: SPACE(2), background: COLOR.surface, borderRadius: RADIUS.sm }}>
            <DotStrip items={g.items} mine={x.t} avgLabel={C.why.avg} mineLabel={fill(C.why.mine, { name: x.nk })}
              aria={fill(C.why.c1Aria, { ind: s.indName, n: g.n, name: x.nk, pct: signedPct(d1), avg: signedPct(g.avg) })} />
          </div>
        </Check>
      )}
      <Check n={g.ok ? 2 : 1} title={kept(x) ? fill(C.why.keptTitle, { n: kept(x) }) : R().title} data-ui-v2="why-rules">
        {C.why.alertLine && <p style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { marginTop: SPACE(1) })}>{C.why.alertLine}</p>}
        <HoldingRules x={x} names={names} shortSaid={linesShown(x) && shortLineIn(x)} />
        {!bandInVerdict && bandInRules && waitNote}
        {de.rebased && C.daily.rebasedNote && (                       // the same note as under the deck on 포트폴리오
          <p data-ui-v2="why-rebased" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { marginTop: SPACE(2) })}>
            {fill(C.daily.rebasedNote, { n: de.bandPlanned, m: de.bandHeld })}</p>
        )}
        <Explainer />
      </Check>
      <Sources s={s} g={g} x={x} md={md} />
      <Footer />
    </Page>
  );
}
