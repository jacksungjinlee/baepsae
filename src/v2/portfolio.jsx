// 포트폴리오 tab (v19.0c; the screen was called by the old name before: v18.3 A+B, the Part C daily check, and the
// Part E tracking sheet). It shows the user's own purchase records and, when today's data is fresh, each held stock's
// rule check (daily.jsx), the portfolio's value · 원금 · return against KOSPI, weight bars with target marks and
// 추가로 넣을 돈 (tracking.jsx). No example data. 홈 is in today.jsx. 포트폴리오 만들기 starts here (and on 홈's first visit).
// v19.0b: with no saved portfolio (and data that did not fail, and records that could be read), an empty-state card shows
// the 뱁이 in its nest (baepi-15-portfolio) and the way to 포트폴리오 만들기. No numbers on that screen.
// With saved portfolios the screen shows their figures, so a load failure here shows its message without the 뱁이 picture.
// v19.0c, a saved stock missing from today's data (Jack's design): its row stays with its line and 확인 필요 chip and a
// 포트폴리오에서 빼기 button (removes that stock from that portfolio, only when tapped); the totals leave it out with the
// line "오늘 데이터에 없는 종목 {n}개({names})는 빼고 계산했어요."; the weight bars, bands and 추가로 넣을 돈 pause with
// "빠진 종목이 다시 들어오거나 직접 뺄 때까지 비중은 점검하지 않아요." Names saved before v19.0c show their new form
// (legacy.js); the saved record keeps its name. iPhone Safari (not the home-screen app): a note on moving the records.
import React, { useMemo, useRef, useState } from "react";
import { COLOR, SIZE, WEIGHT, SPACE, TOUCH } from "../ui/tokens.js";
import { Button, StatusChip } from "../ui/components.jsx";
import { C, fill, nf, mdText, todayKst, todayStaleText } from "./format.js";
import { Page, Card, AppBar, ScreenTitle, DateLine, LoadFail, Footer, Note, OwnCloseNote, KrAgedLine, OldAppNote, Mascot, IMG, tx, tap, useNav } from "./ui.jsx";
import { parseImport, importProblem, importIssues, mergeStores, storedStores, downloadRecords, isSafariLike, withConfirm, WATCH_DROPPED } from "./store.js";
import { withRemoval } from "./edit.js";
import { evaluateAll, todayCtx } from "./rules.js";
import { lateSay } from "./tradedays.js";
import { HoldingRow } from "./daily.jsx";
import { deckMoney, deckVsKospi, spOut } from "./track.js";
import { DeckSummary, ByStockHead, WeightLine, AddMoney, MissingNote, SpNote, PausedNote, plainEdges, spLine } from "./tracking.jsx";
import { shownName } from "./legacy.js";
import { IosHint } from "./hint.jsx";
import { isCompany, ownCloses } from "./stocklist.js";
import { heldQty } from "./held.js";
import { pfState, isImported, usHeld, avgOf, usdOf } from "./pf.js";
import { ImportedDeck, qtyText } from "./pfview.jsx";
import { EpsOwnersNote, SpHeldNote, SpDash, SdivWaitNote } from "./fixnote.jsx";
import { RecordButton, RecordFlow, startFlow } from "./records.jsx";
import { hasTempRate } from "./records.js";
import { Icon } from "../ui/icons.jsx";

// The held quantity (held.js: the one rule every screen uses) and the 평균 단가 (v19.6a: the moving average of the lots,
// pf.avgOf, so a sale never changes it and a purchase after a sale averages with what is left). The row writes the quantity
// with pfview.qtyText, as the records and the 가진 종목 rows do: a fraction of a US share with up to 4 decimals (7.5주,
// 0.4주), whole shares as before (audit 1.2, 2026-11-23: nf rounded 7.5 to "8주" and 0.4 to "0주").
function avgCost(deck, t) {
  const held = heldQty(deck).get(t) || 0;
  const a = held > 0 ? avgOf(deck, t) : null;
  return a ? { qty: held, avg: a.avg, ccy: a.ccy } : null;
}
// v19.6a: a portfolio with any record (a purchase, a sale, a dividend, an imported row, a stock taken out) has a 내 수익.
export const hasRecords = (d) => !!d && ["purchases", "sales", "divs", "imported", "history"].some((k) => Array.isArray(d[k]) && d[k].length > 0);
// "내 수익 ›": the link to that portfolio's 내 수익 (#portfolio/returns/<id>), the board's chevron row.
export function ReturnsLink({ onClick }) {
  return (
    <button type="button" data-ui-v2="returns-link" onClick={onClick}
      style={{ ...tap, width: "100%", minHeight: TOUCH, marginTop: SPACE(3), display: "flex", alignItems: "center", gap: SPACE(2), border: "none", borderTop: `1px solid ${COLOR.line}`,
        background: "none", padding: `${SPACE(2)}px 0 0`, textAlign: "left" }}>
      <span style={tx(SIZE.sm, WEIGHT.bold, COLOR.ink, { flex: 1 })}>{C.ret.title}</span>
      <Icon name="chevronRight" size={18} tone="on" />
    </button>
  );
}

// 종목 바꾸기 (v19.7a): a small secondary button beside the portfolio's holdings title.
function EditButton({ onClick }) {
  return (
    <Button kind="secondary" onClick={onClick} style={{ width: "auto", flexShrink: 0, padding: `0 ${SPACE(3)}px`, minHeight: TOUCH, ...tx(SIZE.xs, WEIGHT.bold, COLOR.ink) }}>
      <span data-ui-v2="edit-open">{C.edit.title}</span>
    </Button>
  );
}

// 포트폴리오에서 빼기 (the old app's label): a small secondary button under the missing stock's row, and (Jack, 2026-12-07, answer 3 on
// #213: "Keep the pause only if the same PR adds the remove button to that row; the screen already promises it.") under the row of a
// holding bought before a split no filing confirms whose weights wait (rules.js de.spl): the paused line promises "직접 뺄 때까지".
function RemoveButton({ onClick }) {
  return (
    <div data-ui-v2="missing-remove" style={{ padding: `${SPACE(1)}px 0 ${SPACE(2)}px` }}>
      <Button kind="secondary" onClick={onClick} style={{ width: "auto", padding: `0 ${SPACE(4)}px` }}>{C.missing.remove}</Button>
    </div>
  );
}

const money = (v, ccy) => (ccy === "USD" ? "$" + nf(v, 2) : fill(C.app.won, { n: nf(Math.round(v)) }));

// onImport (v19.3d): opens 가진 종목 넣기.
// onEdit (v19.7a): opens 종목 바꾸기 of a portfolio made with 포트폴리오 만들기 (#portfolio/edit/<id>).
export function Portfolio({ load, store, setStoreData, pad, go, onImport: openImport = null, onRules = null, onReturns = null, onEdit = null }) {
  const { openStock } = useNav();
  const [flow, setFlow] = useState(null);                // v19.6a: the record sheet (records.jsx)
  const canRecord = load.status === "ok" && store.writable && !store.locked;
  const record = (deckId, t, nk) => (canRecord ? () => setFlow(startFlow([deckId], t, nk)) : null);
  const fileRef = useRef(null);
  const [importBad, setImportBad] = useState(false);
  const [importCap, setImportCap] = useState(0);        // v19.6c [Q6]: 관심 종목 the last records file brought that did not fit (30)
  const decks = store.data.decks;
  // The daily rule check: nothing is computed from stale or failed data (ev.ok false, ev.why says why). Then the screen
  // says so (the stale line, or the load-failure message), so a held stock without a chip never reads as "fine".
  const ctx = useMemo(() => todayCtx(load), [load]);
  const ev = useMemo(() => evaluateAll(decks, ctx), [decks, ctx]);
  const late = !!(ev.ok && ev.late);                     // the check ran on an older close (rules.js checkState, Jack 2026-11-19)
  // Part E: values use US prices at their own close date; say so when it differs from the Korean one.
  // v19.3d: a 가진 종목 portfolio has no per-stock rows in the daily check, so its dollar holdings are looked up here.
  // A US stock is one priced in dollars (pf.usdOf, as usHeld; #187 review: x.cls "us" also took 379800 KODEX 미국S&P500, a KRX
  // listing priced in won, and said its price was the US close)
  const us = ev.ok && (ev.decks.some((de) => de.ok && de.holdings.some((x) => usdOf(load.byT.get(x.t)))) || decks.some((d) => usHeld(d, load)));
  const usDate = us && load.data.usPxDate && load.data.usPxDate !== load.data.pxDate ? mdText(load.data.usPxDate) : null;
  // 포트폴리오에서 빼기: only the stock missing from today's data, or (Jack, 2026-12-07, answer 3 on #213) a holding bought before a split no
  // filing confirms whose weights wait (why "spl"), only from this portfolio, only when tapped. The same removal either way.
  const onRemove = (deckId, t, why = "absent") => {
    const next = withRemoval(store.data, deckId, t, todayKst(), Date.now());   // with a removal mark (two tabs); v19.7a: logged
    const said = why === "spl" ? "it was bought before a split no filing confirms (spNo) and its weights waited" : "it was not in today's data";
    if (next) { console.warn(`[v2] ${deckId}: ${t} removed from the portfolio (user tapped remove; ${said})`); setStoreData(next); }
    else console.warn("[v2] remove refused: " + JSON.stringify({ deckId, t }));
  };
  const onConfirm = (deckId, item, answer) => {
    const next = withConfirm(store.data, deckId, item, answer, todayKst(), Date.now());
    if (next) setStoreData(next);
    else console.warn("[v2] answer not recorded: " + JSON.stringify(item));
  };
  const onImport = async (e) => {
    setImportCap(0);                                     // a later import's line never sits beside an earlier one's (review B4)
    const f = e.target.files && e.target.files[0];
    e.target.value = "";
    if (!f) return;
    let text = null;
    try { text = await f.text(); } catch (err) { text = null; }
    const inc = text != null ? parseImport(text, todayKst(), store.preview) : null;  // any bad field, or the other page's file, rejects it
    if (!inc) {
      const why = text == null ? "bad" : importProblem(text, todayKst(), store.preview) || "bad";
      // v19.3 F.1: name what is wrong (the portfolio, the part, the row, the stock), not only that it is
      const issues = text == null ? [] : importIssues(text, todayKst());
      console.warn("[v2] import refused: " + why + (issues.length ? " · " + issues.join("; ") : ""));
      setImportBad(why);
      return;
    }
    setImportBad(false);
    const merged = mergeStores(store.data, inc, Date.now(), storedStores(store.key, todayKst()), todayKst());   // what the file brings back is an edit made now
    const dropped = merged[WATCH_DROPPED] || 0;
    if (dropped) console.warn(`[v2] import: ${dropped} watch-list stock(s) from the file did not fit (at most 30)`);
    setImportCap(dropped);
    setStoreData(merged);
  };
  // The record sheet sits outside Page: Page's wrapper changes at the PC width (1024 px), and a half-typed record must
  // survive a window resized or a tablet turned across it.
  return (
    <>
    <Page pad={pad}>
      <AppBar />
      <ScreenTitle>{C.deck.title}</ScreenTitle>
      {load.status === "ok" && <DateLine date={load.data.pxDate} fresh={load.fresh} />}
      {usDate && <Note>{fill(C.app.usClose, { md: usDate })}</Note>}
      {/* the week after the DART re-read (src/repair.js epsNoticeOn): one quiet line near the top */}
      <EpsOwnersNote load={load} />
      {!ev.ok && (ev.why === "fail" || ev.why === "undated") && <LoadFail picture={decks.length === 0} />}
      <OldAppNote />
      {decks.length === 0 && !store.locked && ev.why !== "fail" && ev.why !== "undated" && (
        <Card data-ui-v2="deck-empty" style={{ textAlign: "center" }}>
          <Mascot src={IMG.empty} alt={C.deck.emptyAlt} size={112} style={{ display: "inline-block" }} />
          {go && <div style={{ marginTop: SPACE(3) }}><Button kind="secondary" onClick={() => go("build")}>{C.build.title}</Button></div>}
        </Card>
      )}
      {decks.length === 0 && !store.locked && <IosHint kind="first" />}
      {decks.length > 0 && !ev.ok && ev.why === "stale" && (
        <Note tone="watch" data-ui-v2="deck-stale">{todayStaleText(ev.days)}</Note>
      )}
      {/* late data within 5 trading days (rules.js checkState, Jack 2026-11-19): the check ran on the last official close;
          its date here for the portfolios made with 포트폴리오 만들기 (a 가진 종목 portfolio says it in its own head) */}
      {ev.ok && ev.late && decks.some((d) => !isImported(d)) && (
        <Note tone="watch" data-ui-v2="deck-late" data-n={ev.late.n}>{fill(C.pfr.checked, { date: mdText(load.data.pxDate) })}</Note>
      )}
      {/* #191 (Jack, 2026-11-27): a US record saved at the latest rate (its date's rate not in yet) counts here at that rate: once per screen, above the cards */}
      {load.status === "ok" && decks.some((d) => hasTempRate(d)) && C.rec.rateTemp && <Note data-ui-v2="pf-rate-temp">{C.rec.rateTemp}</Note>}
      {decks.map((d) => {
        if (isImported(d)) return <ImportedCard key={d.id} deck={d} ev={ev} ctx={ctx} load={load} openStock={openStock} onRemove={(t, why) => onRemove(d.id, t, why)} onRules={onRules ? () => onRules(d.id) : null} late={late}
          onRecord={canRecord ? (t, nk) => setFlow(startFlow([d.id], t, nk)) : null} onReturns={onReturns && hasRecords(d) ? () => onReturns(d.id) : null} />;
        const ts = [...heldQty(d).keys()];
        const de = ev.ok ? ev.decks.find((x) => x.id === d.id) : null;
        const names = new Map(d.holdings.map((h) => [h.t, h.nk]));
        const m0 = de && de.ok ? deckMoney(d, de, ctx) : { ok: false };   // Part E: value · 원금 · return (fresh data only)
        // late data (rules.js checkState; review 2026-11-19): with a stock missing from the data, no totals (the line that explains
        // them speaks of today's data, so it is not shown on an older close) and no 포트폴리오에서 빼기, as before the late check
        const m = late && m0.absent && m0.absent.length ? { ok: false } : m0;
        if (m !== m0) lateSay(`${d.id}: the value, money put in and return are left out (${m0.absent.map((a) => a.t).join(", ")} missing from the data; the line that says so speaks of today's data)`);
        const paused = !!(de && de.ok && de.weights && de.weights.paused);    // v19.0c: a held stock is missing from today's data (or spl)
        // #213 review (2026-12-07): the stocks 내 수익 leaves out whole for a split no filing confirms (track.spOut: any record set of theirs,
        // history entries included, held shares over the day) leave 내 포트폴리오 · 코스피 whole too, so the two screens agree after a
        // 포트폴리오에서 빼기 or 종목 바꾸기's 빼기 moved a sale into history; the line names every stock it leaves out (spLine)
        const spT = de && de.ok ? spOut(d, ctx) : null;
        const vs = m.ok ? deckVsKospi(d, de, m, load, spT) : null;
        const spl = spLine(d, m, spT, vs);
        const start = d.purchases.reduce((a, p) => (p.qty > 0 && (a == null || p.date < a) ? p.date : a), null);
        return (
          <Card key={d.id} data-deck-id={d.id}>
            <h3 style={tx(SIZE.h3, WEIGHT.heavy, COLOR.ink)}>{shownName(d.name)}</h3>
            <div style={{ display: "flex", alignItems: "center", gap: SPACE(2), marginTop: SPACE(1) }}>
              <div style={tx(SIZE.xs, WEIGHT.semi, COLOR.text2, { flex: 1, minWidth: 0 })}>
                <span>{fill(C.deck.mine, { n: ts.length })}</span>
                {start && mdText(start) && <><span>{" · "}</span><span data-ui-v2="deck-start">{fill(C.deck.start, { md: mdText(start) })}</span></>}
              </div>
              {/* v19.7a: 종목 바꾸기 next to the holdings title (records that can be written, today's data loaded: 담기 reads it) */}
              {onEdit && canRecord && <EditButton onClick={() => onEdit(d.id)} />}
            </div>
            {m.ok && <DeckSummary deck={d} de={de} m={m} load={load} spT={spT} vs={vs} />}
            {/* say-why 38 (Jack, 2026-12-13): no value because a held stock in today's data has no price today (track.js noPx), named in
                the totals' place; not on an older close (his line speaks of today's price) */}
            {!m.ok && !late && m.why === "price" && Array.isArray(m.noPx) && m.noPx.length > 0 && C.deck.noPrice && (
              <Note data-ui-v2="deck-no-price">{fill(C.deck.noPrice, { names: m.noPx.join(", ") })}</Note>
            )}
            {m.absent && m.absent.length > 0 && <MissingNote absent={m.absent} deckId={d.id} />}
            {/* #186 follow-up (Jack, 2026-12-03, answer 9): held stocks bought before a split no filing confirms (track.js spl), left out of
                the totals; their rows say why their own numbers are blank (SpHeldNote). #213 review: and, while the comparison shows, the
                others it leaves out whole for that (spLine) */}
            {spl.length > 0 && <SpNote spl={spl} deckId={d.id} />}
            {/* v19.1c: the totals and rows include a US stock priced at an earlier close (pxd): named here, beside the missing line */}
            {de && de.ok && <OwnCloseNote groups={ownCloses(load, de.holdings.filter((x) => !x.absent).map((x) => ctx.byT.get(x.t)))} data-deck-id={d.id} />}
            {m.ok && <ByStockHead plain={plainEdges(de)} paused={paused} />}
            {paused && <PausedNote />}
            {ts.map((t) => {
              const h = d.holdings.find((x) => x.t === t) || { nk: t };
              const a = avgCost(d, t);
              const x = de && de.ok ? de.holdings.find((y) => y.t === t) || null : null;
              const ret = m.ok && m.per[t] && m.per[t].ret != null ? m.per[t].ret * 100 : null;
              const gone = !!(x && x.absent);
              // Jack, 2026-12-07 (answer 3 on #213): bought before a split no filing confirms, its weights waiting: the missing row's button
              // (also on an older close: the paused line and Jack's line both show then, and neither speaks of today's data)
              const spOut = !gone && !!(x && x.spl) && paused;
              const rec = record(d.id, t, h.nk);
              // Jack, 2026-12-30 (answer 18): bought before a 주식배당's 배당락, its new shares not listed yet (sdivwait.js): the share count, value and
              // return read the old number of shares at the price that already shows the 주식배당, said right under them, above the weight line
              // (not for a row left out)
              const wait = !gone && !(x && x.spl) && load.status === "ok"
                ? <SdivWaitNote recs={d} t={t} s={ctx.byT.get(t)} co={ctx.coByT ? ctx.coByT.get(t) || null : null} style={{ marginTop: SPACE(1) }} /> : null;
              return <HoldingRow key={t} t={t} title={h.nk} sub={a ? fill(C.deck.holding, { qty: qtyText(a.qty), price: money(a.avg, a.ccy) }) : null}
                onOpen={!gone && openStock && load.status === "ok" && isCompany(load.byT.get(t)) ? () => openStock(t) : undefined}
                x={x} names={names} onConfirm={(item, answer) => onConfirm(d.id, item, answer)} change={ret}
                value={!gone && x && x.spl && ret == null ? <SpDash t={t} style={tx(SIZE.xs, WEIGHT.bold, COLOR.text2)} /> : null}
                extra={!gone && x && x.spl ? <SpHeldNote t={t} style={{ marginTop: SPACE(1) }} />
                  : !gone && m.ok && x ? <>{wait}<WeightLine x={x} /></> : gone ? <KrAgedLine aged={ctx.aged} t={t} style={{ marginTop: SPACE(1) }} /> : wait}
                action={(gone && !late) || spOut || rec ? (
                  <div data-ui-v2="row-actions" style={{ display: "flex", gap: SPACE(2), flexWrap: "wrap", padding: `${SPACE(1)}px 0 ${SPACE(2)}px` }}>
                    {rec && <RecordButton name={h.nk} onClick={rec} />}
                    {gone && !late && <RemoveButton onClick={() => onRemove(d.id, t)} />}
                    {spOut && <RemoveButton onClick={() => onRemove(d.id, t, "spl")} />}
                  </div>
                ) : null} />;
            })}
            {de && de.ok && (de.soldOut || []).map((t) => {
              const nk = (d.holdings.find((x) => x.t === t) || { nk: t }).nk;
              const rec = record(d.id, t, nk);
              // rules.SOLD_OUT_BANDS "own" (what ships) · "spec": the band rules read it with 0 shares, so its chips and weight
              // line show; "off": no status, the approved sold-out line only
              const zx = de.holdings.find((y) => y.t === t) || null;
              // Jack, 2026-12-30 (answer 18; review of #314, N4): sold out on or after a 주식배당's 배당락, so its records held shares that day and
              // get the new shares once they are listed: its 0 shares and the weight line read from them (0%, 먼저 사요) change then, so his
              // line shows here too (sdivwait.js decides; not for a row left out)
              const zwait = !(zx && zx.spl) && load.status === "ok"
                ? <SdivWaitNote recs={d} t={t} s={ctx.byT.get(t)} co={ctx.coByT ? ctx.coByT.get(t) || null : null} style={{ marginTop: SPACE(1) }} /> : null;
              return (
                <div key={t} data-sold-out={t}>
                  <HoldingRow t={t} title={nk} sub={C.daily.soldOut} x={zx} names={names} onConfirm={(item, answer) => onConfirm(d.id, item, answer)}
                    extra={zx && m.ok ? <>{zwait}<WeightLine x={zx} /></> : zwait}
                    action={rec ? <div data-ui-v2="row-actions" style={{ padding: `${SPACE(1)}px 0 ${SPACE(2)}px` }}><RecordButton name={nk} onClick={rec} /></div> : null} />
                  {/* Jack, 2026-11-13: a stock sold out and kept is still in the plan; one line says what to do about it. Where
                      종목 바꾸기 opens (J4), the line itself opens it with this stock's 빼기 sheet */}
                  {C.daily.soldOutKept && <Note data-ui-v2="sold-out-kept">{onEdit && canRecord
                    ? <button type="button" data-ui-v2="sold-out-remove" onClick={() => onEdit(d.id, t)}
                      style={{ ...tap, border: "none", background: "none", padding: 0, textAlign: "left", minHeight: TOUCH, color: "inherit", font: "inherit",
                        textDecoration: "underline", textUnderlineOffset: 3 }}>{C.daily.soldOutKept}</button>
                    : C.daily.soldOutKept}</Note>}
                </div>
              );
            })}
            {de && de.ok && de.rebased && C.daily.rebasedNote && (
              <Note data-ui-v2="rebased-note">{fill(C.daily.rebasedNote, { n: de.bandPlanned, m: de.bandHeld })}</Note>
            )}
            {de && de.ok && de.notChecked > 0 && <Note data-ui-v2="not-checked">{fill(C.daily.notChecked, { n: de.notChecked })}</Note>}
            {m.ok && <AddMoney de={de} />}
            {onReturns && hasRecords(d) && <ReturnsLink onClick={() => onReturns(d.id)} />}
          </Card>
        );
      })}
      {decks.length > 0 && go && (
        <Card data-ui-v2="build-more"><Button kind="secondary" onClick={() => go("build")}>{C.build.title}</Button></Card>
      )}
      {decks.length > 0 && openImport && (
        <Card data-ui-v2="import-more"><Button kind="secondary" onClick={openImport}>{C.build.s0.holdings}</Button></Card>
      )}
      <Card data-ui-v2="records">
        {!store.writable && <Note tone="watch">{C.store.unavailable}</Note>}
        {store.locked && C.store.locked && <Note tone="watch" data-ui-v2="store-locked">{C.store.locked}</Note>}
        {store.restored && <Note tone="watch" data-ui-v2="store-merged">{C.store.merged}</Note>}
        {store.unmerged && !store.locked && C.store.locked && <Note tone="watch" data-ui-v2="store-unmerged">{C.store.locked}</Note>}
        {store.refused && <Note tone="watch" data-ui-v2="store-refused">{C.plan.badInput}</Note>}
        <div style={{ display: "flex", flexDirection: "column", gap: SPACE(2), marginTop: store.writable ? 0 : SPACE(3) }}>
          <Button kind="secondary" onClick={() => downloadRecords(store.data, todayKst(), store.exportPrefix, store.preview, store.key)}>{C.store.export}</Button>
          <Button kind="secondary" disabled={!store.writable} onClick={() => fileRef.current && fileRef.current.click()}>{C.store.import}</Button>
          <input ref={fileRef} type="file" accept="application/json,.json" onChange={onImport} style={{ display: "none" }} data-ui-v2="import-file" />
        </div>
        {importCap > 0 && <Note tone="watch" data-ui-v2="import-watch-cap" data-n={importCap}>{fill(C.watch.importCap, { n: importCap })}</Note>}
        {importBad && (
          // a preview file in the live app: otherKind · a live file in the preview: the plain chip · anything else: importFail
          <div data-ui-v2="import-bad" data-why={importBad} style={{ marginTop: SPACE(2) }}>
            {importBad === "preview" && !store.preview ? <Note tone="watch">{C.store.otherKind}</Note>
              : importBad === "live" && store.preview ? <StatusChip tone="watch" icon="alert">{C.store.import}</StatusChip>
              : <Note tone="watch">{C.store.importFail}</Note>}
          </div>
        )}
        {/* v19.0c: only with records to lose (an empty 포트폴리오 shows the 뱁이, and "7일" there would be the only number) */}
        {isSafariLike() && decks.length > 0 && <Note>{C.store.safari}</Note>}
        {decks.length > 0 && <IosHint kind="move" />}
      </Card>
      <Footer />
    </Page>
    <RecordFlow flow={flow} setFlow={setFlow} load={load} store={store} setStoreData={setStoreData} />
    </>
  );
}

// v19.3d (v19.3 F.1): a portfolio made with 가진 종목 넣기. Its four portfolio rules instead of 확인 필요 for every stock;
// on stale or failed data no number and no rule (the screen's own line says why).
function ImportedCard({ deck, ev, ctx, load, openStock, onRemove, onRules, onRecord, onReturns, late = false }) {
  const de = ev.ok ? ev.decks.find((x) => x.id === deck.id) : null;
  const st = useMemo(() => pfState(deck, ctx, load.status === "ok" ? load.data.stocks : []), [deck, ctx, load]);
  const m = de && de.ok ? deckMoney(deck, de, ctx) : { ok: false };
  return <ImportedDeck deck={deck} st={st} m={m} openStock={openStock} byT={ctx.byT} onRemove={onRemove} onRules={onRules} onRecord={onRecord} aged={ctx.aged}
    footer={onReturns ? <ReturnsLink onClick={onReturns} /> : null} pxDate={load.status === "ok" ? load.data.pxDate : null} late={late} />;
}
