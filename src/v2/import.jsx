// ================= 가진 종목 넣기 (v19.3d, v19.3 Part F, board Import2) =================
// Three steps: the holdings → 기준 (the 포트폴리오 만들기 기준 카드 step, build.jsx StepCards; 빼기 and 조건 are skipped)
// → 점검 (report.jsx). Address #portfolio/import; the half-made list lives in the app (app.jsx importer), so a tab switch
// keeps it.
// - Search by Korean name, English name, 6-digit code or US ticker (pf.js findStocks), Korea and US (and the bond / gold
//   funds). Each row: logo, name, market, quantity (Korea whole shares, US up to 4 decimals) or, with 금액으로 넣기, an
//   amount in 만원 (saved with that day's close and date: the value moves with the price afterwards), value and weight,
//   and an optional 평균 단가 (never filled in: "+ 평균 단가 넣기 (선택)").
// - 붙여 넣기: one stock per line, name or code then quantity. A preview shows what was read and nothing is added until
//   이대로 넣기; a line with no stock or no single clear quantity is listed with its number (the line itself in grey); a
//   partial name two or more stocks match asks the user to pick (never guessed).
// - Donut of value by holding in the navy shades by weight (Part C) with "{n}종목" and the total, and the date line.
// v19.3d2: the stepper's labels (종목 넣기 · 기준 · 점검); − and + around each quantity or amount (one share, or 10만원);
// a pasted line whose stock is already listed by amount says so; with 금액으로 넣기, "+ 종목 더하기" adds a stock that is
// not in the data by its name and an amount (stored with no code, marked unscored: its value is that amount as of today).
// v19.3d2 review: a row with no name yet is left out of the total and the ring (its name field is marked, 다음 waits); a
// name or code typed there that means one stock in the data exactly turns the row into that stock's own row when the
// field is left (priced at the close, its amount kept); one that means a stock already listed is marked and 다음 waits.
// The controls sit on their own line under the name (a 320px phone keeps − field + 만원 and 빼기 apart).
// No 뱁이 (numbers on every step). No Korean here: src/copy/v2.js.
import React, { useMemo, useState } from "react";
import { COLOR, SIZE, WEIGHT, SPACE, RADIUS, TOUCH, SELECTED, HOLDING_SHADES, holdingShades } from "../ui/tokens.js";
import { Icon } from "../ui/icons.jsx";
import { Amount } from "../ui/components.jsx";
import { C, fill, nf, mdText, wonText, todayKst } from "./format.js";
import { Page, Card, AppBar, ScreenTitle, DateLine, LoadFail, PendingBlock, Footer, Note, OwnCloseNote, ActionBar, useLayout, tx, tap } from "./ui.jsx";
import { CoMark } from "./logo.jsx";
import { ownCloses } from "./stocklist.js";
import { ownCarried } from "../data.js";
import { defaultSettings, activeCards, num } from "./engine.js";
import { deckState } from "./deckcalc.js";
import { StepCards } from "./build.jsx";
import { findStocks, parsePaste, okQty, draftOk, importedRecord, usdOf, wonPrice, marketKey, exactStock } from "./pf.js";
import { qtyText } from "./pfview.jsx";
import { Report } from "./report.jsx";
import { withDeck, writeStore } from "./store.js";

export const newImporter = () => ({ step: 0, drafts: [], settings: defaultSettings(), amount: false, paste: null });
// A draft's key: its stock code, or (added by name, no code) its own "n…" key.
export const keyOf = (d) => d.key || d.t;
// Something typed that leaving would throw away.
export const importInProgress = (im) => !!im && (im.drafts.length > 0 || im.step > 0);

const clean = (x) => String(x == null ? "" : x).replace(/[,\s]/g, "");
const NUM = /^\d+(\.\d+)?$/;
// What a row's fields say: { qty | amountWon, avg } as numbers (null when blank or not valid).
export function readDraft(d, s) {
  const q = clean(d.qty), a = clean(d.amount), v = clean(d.avg);
  const qty = NUM.test(q) && okQty(Number(q), s) ? Number(q) : null;
  const man = NUM.test(a) && Number(a) > 0 ? Number(a) : null;
  const avg = NUM.test(v) && Number(v) > 0 && (v.split(".")[1] || "").length <= 2 ? Number(v) : null;
  const name = d.t == null ? String(d.name == null ? "" : d.name).trim() : undefined;
  return { t: d.t, mode: d.mode, qty, amountWon: man != null ? Math.round(man * 10000) : null, avg, badQty: d.mode === "qty" && q !== "" && qty == null,
    badAmount: d.mode === "amount" && a !== "" && man == null, badAvg: v !== "" && avg == null, ...(d.t == null ? { name } : {}) };
}

function StepBars({ step }) {
  return (
    <ol aria-label={C.build.stepsAria} data-ui-v2="import-steps" style={{ listStyle: "none", display: "flex", gap: SPACE(2), padding: 0, margin: `${SPACE(3)}px 0 0` }}>
      {C.imp.steps.map((label, i) => (
        <li key={i} aria-current={i === step ? "step" : undefined} style={{ flex: 1, minWidth: 0 }}>
          <div style={{ height: SPACE(1), borderRadius: 2, background: i <= step ? COLOR.ink : COLOR.border }} />
          <div style={tx(SIZE.xs, i === step ? WEIGHT.heavy : WEIGHT.semi, i <= step ? COLOR.ink : COLOR.text3, { marginTop: SPACE(1), textAlign: "center", whiteSpace: "nowrap" })}>{label}</div>
        </li>
      ))}
    </ol>
  );
}

// importer: { step, drafts, settings, amount, paste }; setImporter: its setter. onExit: leave (back). onSaved(deck): the
// portfolio was saved by 매일 점검 시작하기.
export function Import({ load, store, setStoreData, importer, setImporter, onExit, onSaved }) {
  if (load.status !== "ok" || load.missing.length) {
    return (
      <Page>
        <AppBar onBack={onExit} backLabel={C.build.prevStep} />
        <ScreenTitle>{C.imp.title}</ScreenTitle>
        {load.status === "ok" && <DateLine date={load.data.pxDate} fresh={load.fresh} />}
        {load.status === "fail" && <LoadFail />}
        {/* say-why 56 (Jack, 2026-12-13): the data lacks a field this screen needs (load.missing): why, under the chip */}
        {load.status === "ok" && <PendingBlock data-ui-v2="import-not-ready" why={C.app.dataNotReady} />}
        <Footer />
      </Page>
    );
  }
  const go = (step) => { setImporter((m) => ({ ...m, step })); try { window.scrollTo(0, 0); } catch (e) { /* ignore */ } };
  if (importer.step === 1) return <CardsStep load={load} importer={importer} setImporter={setImporter} go={go} />;
  if (importer.step === 2) {
    return <ReportStep load={load} store={store} setStoreData={setStoreData} importer={importer} go={go} onSaved={onSaved} />;
  }
  return <HoldingsStep load={load} importer={importer} setImporter={setImporter} go={go} onExit={onExit} />;
}

// ---------------- step 1: the holdings ----------------
function HoldingsStep({ load, importer, setImporter, go, onExit }) {
  const [q, setQ] = useState("");
  const stocks = load.data.stocks;
  const byT = load.byT;
  const fx = num(load.data.fx);
  const drafts = importer.drafts;
  const set = (patch) => setImporter((m) => ({ ...m, ...patch }));
  const setDraft = (k, patch) => setImporter((m) => ({ ...m, drafts: m.drafts.map((d) => (keyOf(d) === k ? { ...d, ...patch } : d)) }));
  const add = (s, extra = {}) => setImporter((m) => (m.drafts.some((d) => d.t === s.t) ? m
    : { ...m, drafts: [...m.drafts, { t: s.t, mode: m.amount ? "amount" : "qty", qty: "", amount: "", avg: "", avgOpen: false, ...extra }] }));
  // + 종목 더하기 (금액으로 넣기): a stock not in the data, by its name and an amount
  const addName = () => setImporter((m) => ({ ...m, drafts: [...m.drafts, { key: "n" + Date.now().toString(36) + m.drafts.length, t: null, name: "", mode: "amount",
    qty: "", amount: "", avg: "", avgOpen: false }] }));
  const remove = (k) => setImporter((m) => ({ ...m, drafts: m.drafts.filter((d) => keyOf(d) !== k) }));
  // a "+ 종목 더하기" row whose name or code means one stock in the data exactly, and not listed yet: that stock's own row,
  // by amount (the amount typed stays), when the name field is left
  const settle = (k) => setImporter((m) => {
    const d = m.drafts.find((x) => keyOf(x) === k);
    const s = d && d.t == null ? exactStock(stocks, d.name) : null;
    if (!s || m.drafts.some((x) => x.t === s.t)) return m;
    // the row keeps its key (keyOf), so the screen keeps it in place: a tap on its amount field keeps the focus there
    return { ...m, drafts: m.drafts.map((x) => (x === d ? { key: d.key, t: s.t, mode: "amount", qty: "", amount: d.amount, avg: "", avgOpen: false } : x)) };
  });
  const results = useMemo(() => findStocks(stocks, q, 8), [stocks, q]);
  // values and weights of the rows that are ready (a quantity or an amount, and today's price)
  const rows = drafts.map((d) => {
    const s = byT.get(d.t) || null;
    const r = readDraft(d, s);
    const px = s ? wonPrice(s, fx) : null;
    // a row added by name counts once it has a name (else it is left out of the total and the ring)
    const value = d.t == null ? (r.name ? r.amountWon : null) : !(px > 0) ? null : d.mode === "amount" ? r.amountWon : r.qty != null ? r.qty * px : null;
    // added by name with a name that means a stock already listed: marked, and 다음 waits
    const same = d.t == null && r.name ? exactStock(stocks, r.name) : null;
    const dupe = !!same && drafts.some((x) => x.t === same.t);
    return { d, s, r, dupe, value: value > 0 ? value : null };
  });
  const ready = rows.filter((x) => x.value != null);
  const total = ready.reduce((a, x) => a + x.value, 0);
  const shades = holdingShades(rows.map((x) => (x.value != null && total > 0 ? x.value / total : null)));
  // every row must make a record store.js accepts (draftOk mirrors its checks), so 매일 점검 시작하기 can never be refused
  const allOk = rows.length > 0 && rows.every((x) => (x.d.t == null ? !x.dupe && draftOk({ t: null, name: x.r.name, mode: "amount", amountWon: x.r.amountWon })
    : x.s && draftOk({ mode: x.d.mode, qty: x.r.qty, amountWon: x.r.amountWon }, x.s, fx)) && !x.r.badAvg);
  const us = rows.some((x) => usdOf(x.s));
  const md = mdText(load.data.pxDate);
  const usMd = us && load.data.usPxDate && load.data.usPxDate !== load.data.pxDate ? mdText(load.data.usPxDate) : null;
  return (
    <Page pad={SPACE(30)}>
      <AppBar onBack={onExit} backLabel={C.build.prevStep} />
      <StepBars step={0} />
      <DateLine date={load.data.pxDate} fresh={load.fresh} />
      <ScreenTitle>{C.imp.title}</ScreenTitle>
      <Search q={q} setQ={setQ} results={results} drafts={drafts} onAdd={(s) => { add(s); setQ(""); }} />
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: SPACE(2), marginTop: SPACE(3) }}>
        <ModeButton icon="clipboard-text" title={C.imp.paste} sub={C.imp.pasteSub} on={!!importer.paste} data="paste"
          onClick={() => set({ paste: importer.paste ? null : { text: "", picks: {} } })} />
        <ModeButton icon="scales" title={C.imp.amount} sub={C.imp.amountSub} on={importer.amount} data="amount"
          onClick={() => set({ amount: !importer.amount })} />
      </div>
      {importer.paste && <PastePanel load={load} paste={importer.paste} setPaste={(p) => set({ paste: p })} drafts={drafts}
        onConfirm={(lines) => setImporter((m) => ({ ...m, paste: null, drafts: mergeLines(m.drafts, lines) }))} />}
      {ready.length > 0 && <Donut rows={rows} total={total} shades={shades} />}
      {rows.length > 0 && (
        <Card data-ui-v2="import-rows">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: SPACE(2) }}>
            <span style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink)}>{C.pick.picked}</span>
            <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{C.imp.cols}</span>
          </div>
          {rows.map((x, i) => (
            <DraftRow key={keyOf(x.d)} x={x} shade={shades[i]} total={total} onChange={(patch) => setDraft(keyOf(x.d), patch)} onRemove={() => remove(keyOf(x.d))}
              onNameDone={() => settle(keyOf(x.d))} />
          ))}
          {md && (
            <p data-ui-v2="import-date" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { marginTop: SPACE(3) })}>
              {us && fx ? fill(C.imp.priceLine, { date: md, fx: nf(Math.round(fx)) }) : fill(C.why.close, { md })}
            </p>
          )}
          {usMd && <Note>{fill(C.app.usClose, { md: usMd })}</Note>}
          {/* 2026-11-19 (Jack): a Korean stock at its last confirmed close (pxd) is valued at that close: named, with his line.
              Korean rows only: this screen named no US stock at an earlier close before, and that stays as it was. 2026-11-20 (Jack):
              a US row carried because Yahoo had no close (pxc) is named the same way */}
          <OwnCloseNote groups={ownCloses(load, rows.map((x) => x.s).filter(ownCarried))} data-ui-v2="import-own-close" />
        </Card>
      )}
      {importer.amount && (
        <div data-ui-v2="import-add-name" style={{ marginTop: SPACE(3) }}>
          <button type="button" onClick={addName}
            style={{ ...tap, width: "100%", minHeight: TOUCH, border: `1px dashed ${COLOR.border}`, borderRadius: RADIUS.sm, background: COLOR.surface,
              ...tx(SIZE.sm, WEIGHT.bold, COLOR.ink) }}>{C.imp.addName}</button>
        </div>
      )}
      <Footer />
      <ActionBar summary={rows.length ? fill(C.app.stocksN, { n: rows.length }) : null} action={C.imp.check} disabled={!allOk} onAction={() => go(1)} />
    </Page>
  );
}

// Pasted lines the user confirmed: a stock already listed gets the quantity added (two accounts); otherwise a new row.
function mergeLines(drafts, lines) {
  const out = drafts.map((d) => ({ ...d }));
  for (const l of lines) {
    const cur = out.find((d) => d.t === l.s.t);
    if (!cur) { out.push({ t: l.s.t, mode: "qty", qty: String(l.qty), amount: "", avg: "", avgOpen: false }); continue; }
    if (cur.mode !== "qty") continue;          // never reached: PastePanel marks such a line "amount" and does not pass it
    const before = Number(clean(cur.qty));
    cur.qty = NUM.test(clean(cur.qty)) ? String(Math.round((before + l.qty) * 10000) / 10000) : String(l.qty);
  }
  return out;
}

function Search({ q, setQ, results, drafts, onAdd }) {
  const s4 = C.build.s4;
  return (
    <div data-ui-v2="import-search" style={{ marginTop: SPACE(3) }}>
      <label style={{ display: "flex", alignItems: "center", gap: SPACE(2), background: COLOR.surface, border: `2px solid ${COLOR.ink}`, borderRadius: RADIUS.md,
        padding: `0 ${SPACE(3)}px`, minHeight: TOUCH + SPACE(2) }}>
        <Icon name="magnifying-glass" size={20} tone="on" />
        <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={C.imp.search} aria-label={C.imp.search} autoComplete="off"
          style={{ flex: 1, minWidth: 0, border: "none", outline: "none", background: "transparent", ...tx(SIZE.body, WEIGHT.semi, COLOR.ink) }} />
      </label>
      {q.trim() && !results.length && <Note data-ui-v2="import-none">{C.imp.none}</Note>}
      {results.length > 0 && (
        <Card style={{ padding: `${SPACE(1)}px ${SPACE(4)}px`, marginTop: SPACE(2) }}>
          {results.map((s) => {
            const had = drafts.some((d) => d.t === s.t);
            return (
              <div key={s.t} data-import-result={s.t} style={{ display: "flex", alignItems: "center", gap: SPACE(3), padding: `${SPACE(2)}px 0`, borderBottom: `1px solid ${COLOR.line}` }}>
                <CoMark s={s} size={SPACE(8)} />
                <span style={{ flex: 1, minWidth: 0 }}>
                  <span style={tx(SIZE.sm, WEIGHT.bold, COLOR.ink, { display: "block", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" })}>{s.nk}</span>
                  <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text3)}>{s.t} · {marketOf(s)}</span>
                </span>
                {had ? <span style={tx(SIZE.xs, WEIGHT.bold, COLOR.text2)}>{s4.added}</span> : (
                  <button type="button" aria-label={fill(s4.addAria, { name: s.nk })} onClick={() => onAdd(s)}
                    style={{ ...tap, minHeight: TOUCH, minWidth: TOUCH, border: `1px solid ${COLOR.border}`, borderRadius: RADIUS.sm, background: COLOR.surface,
                      padding: `0 ${SPACE(3)}px`, ...tx(SIZE.xs, WEIGHT.bold, COLOR.ink) }}>{s4.add}</button>
                )}
              </div>
            );
          })}
        </Card>
      )}
    </div>
  );
}

// The market a row shows: the data has no exchange name, so 한국 / 미국 (Part F: "otherwise 한국 / 미국").
// v19.3d review: the currency decides (pf.js marketKey): 379800 KODEX 미국S&P500 is a KRX listing in won (한국).
const marketOf = (s) => C.pick.market[marketKey(s)];

function ModeButton({ icon, title, sub, on, onClick, data }) {
  return (
    <button type="button" data-ui-v2="import-mode" data-mode={data} aria-pressed={on} onClick={onClick}
      style={{ ...tap, display: "flex", alignItems: "center", gap: SPACE(2), textAlign: "left", minHeight: TOUCH + SPACE(4), padding: `${SPACE(2)}px ${SPACE(3)}px`,
        borderRadius: RADIUS.md, background: on ? SELECTED.background : COLOR.surface, border: on ? `2px solid ${COLOR.ink}` : "2px solid transparent", minWidth: 0 }}>
      <span style={{ width: SPACE(9), height: SPACE(9), borderRadius: "30%", background: COLOR.select, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
        <Icon name={icon} size={20} tone="on" />
      </span>
      <span style={{ minWidth: 0 }}>
        <span style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink, { display: "block" })}>{title}</span>
        <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { display: "block" })}>{sub}</span>
      </span>
    </button>
  );
}

// 붙여 넣기: the text, then what was read (nothing is added until 이대로 넣기).
function PastePanel({ load, paste, setPaste, onConfirm, drafts = [] }) {
  const parsed = useMemo(() => parsePaste(paste.text, load.data.stocks, around(C.plan.shares, "n")[1]), [paste.text, load.data.stocks]);
  // a line where the user picked one of several stocks: read again with that stock (its own quantity rule)
  const lines = parsed.map((l) => {
    if (l.st !== "pick" || !paste.picks[l.line]) return l;
    const s = load.byT.get(paste.picks[l.line]);
    return s && l.qty != null && okQty(l.qty, s) ? { ...l, st: "ok", s } : { ...l, st: "noQty", s };
  }).map((l) => (l.st === "ok" && drafts.some((d) => d.t === l.s.t && d.mode === "amount") ? { ...l, st: "amount" } : l));
  // "amount": the stock is already listed by amount, and a quantity cannot be added to an amount: the line says so
  // ("{n}번째 줄은 금액으로 넣어 둔 종목과 같아서 넣지 않았어요.", the line in grey) and 이대로 넣기 leaves it out.
  const ok = lines.filter((l) => l.st === "ok");
  return (
    <Card data-ui-v2="paste-panel">
      <label style={tx(SIZE.xs, WEIGHT.bold, COLOR.ink, { display: "block" })}>
        {C.imp.paste}
        <textarea value={paste.text} onChange={(e) => setPaste({ ...paste, text: e.target.value })} rows={5} aria-label={C.imp.paste}
          style={{ display: "block", width: "100%", marginTop: SPACE(1), border: `1px solid ${COLOR.border}`, borderRadius: RADIUS.sm, padding: SPACE(3), resize: "vertical",
            boxSizing: "border-box", background: COLOR.surface, ...tx(SIZE.body, WEIGHT.regular, COLOR.ink) }} />
      </label>
      {lines.length > 0 && (
        <div data-ui-v2="paste-preview" style={{ marginTop: SPACE(3) }}>
          <div style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink)}>{C.imp.previewTitle}</div>
          {lines.map((l) => <PasteLine key={l.line} l={l} onPick={(t) => setPaste({ ...paste, picks: { ...paste.picks, [l.line]: t } })} />)}
          <div style={{ marginTop: SPACE(3) }}>
            <button type="button" data-ui-v2="paste-confirm" disabled={!ok.length} onClick={() => onConfirm(ok)}
              style={{ ...tap, width: "100%", minHeight: TOUCH, border: "none", borderRadius: RADIUS.sm, background: COLOR.primary, opacity: ok.length ? 1 : 0.45,
                ...tx(SIZE.body, WEIGHT.bold, COLOR.onPrimary) }}>{C.imp.confirm}</button>
          </div>
        </div>
      )}
    </Card>
  );
}

function PasteLine({ l, onPick }) {
  const row = { padding: `${SPACE(2)}px 0`, borderTop: `1px solid ${COLOR.line}` };
  if (l.st === "ok") {
    return (
      <div data-paste-line={l.line} data-st="ok" style={{ ...row, display: "flex", alignItems: "center", gap: SPACE(2) }}>
        <CoMark s={l.s} size={SPACE(7)} />
        <span style={tx(SIZE.sm, WEIGHT.bold, COLOR.ink, { flex: 1, minWidth: 0 })}>{l.s.nk}</span>
        <span style={tx(SIZE.sm, WEIGHT.semi, COLOR.ink)}>{fill(C.plan.shares, { n: qtyText(l.qty) })}</span>
      </div>
    );
  }

  if (l.st === "pick") {
    return (
      <div data-paste-line={l.line} data-st="pick" style={row}>
        <div style={tx(SIZE.xs, WEIGHT.bold, COLOR.watch)}>{fill(C.imp.pick, { q: l.q })}</div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: SPACE(1), marginTop: SPACE(1) }}>
          {l.choices.map((s) => (
            <button key={s.t} type="button" data-pick={s.t} onClick={() => onPick(s.t)}
              style={{ ...tap, minHeight: TOUCH, border: `1px solid ${COLOR.border}`, borderRadius: RADIUS.sm, background: COLOR.surface, padding: `0 ${SPACE(3)}px`,
                ...tx(SIZE.xs, WEIGHT.bold, COLOR.ink) }}>{s.nk}</button>
          ))}
        </div>
      </div>
    );
  }
  return (
    <div data-paste-line={l.line} data-st={l.st} style={row}>
      <div style={tx(SIZE.xs, WEIGHT.bold, COLOR.watch)}>{fill(l.st === "noStock" ? C.imp.noStockLine : l.st === "amount" ? C.imp.amountLine : C.imp.noQtyLine, { n: l.line })}</div>
      <div style={tx(SIZE.xs, WEIGHT.regular, COLOR.text3, { wordBreak: "break-all" })}>{l.text}</div>
    </div>
  );
}

// A number field with its unit after it ("[40]주", "[150]만원"); label: what a screen reader says.
function NumField({ value, onChange, label, unit, before, invalid, width = 88, decimals = true, dataUi }) {
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: SPACE(1), ...tx(SIZE.sm, WEIGHT.semi, COLOR.ink) }}>
      {before && <span>{before}</span>}
      <input type="text" inputMode={decimals ? "decimal" : "numeric"} value={value} aria-label={label} aria-invalid={invalid ? "true" : undefined} data-ui-v2={dataUi}
        onChange={(e) => onChange(e.target.value)}
        style={{ width, minHeight: TOUCH - SPACE(1), border: invalid ? `2px solid ${COLOR.watch}` : `1px solid ${COLOR.border}`, borderRadius: RADIUS.sm,
          padding: `0 ${SPACE(2)}px`, textAlign: "right", background: COLOR.surface, ...tx(SIZE.body, WEIGHT.semi, COLOR.ink) }} />
      {unit && <span>{unit}</span>}
    </span>
  );
}
// − / + around a number field: one share (a dollar listing keeps its decimals) or 10만원; never below the smallest value.
const STEP = { qty: 1, amount: 10 };
function stepped(value, mode, dir) {
  const v = clean(value), cur = NUM.test(v) ? Number(v) : null;
  const next = cur == null ? (dir > 0 ? STEP[mode] : null) : Math.round((cur + dir * STEP[mode]) * 10000) / 10000;
  return next != null && next >= (mode === "qty" ? 1 : 1) ? String(next) : null;
}
function StepButton({ label, sign, onClick, disabled }) {
  return (
    <button type="button" aria-label={label} disabled={disabled} onClick={onClick} data-ui-v2="import-step"
      style={{ ...tap, width: TOUCH, minHeight: TOUCH, flexShrink: 0, border: `1px solid ${COLOR.border}`, borderRadius: RADIUS.sm, background: COLOR.page,
        opacity: disabled ? 0.45 : 1, ...tx(SIZE.body, WEIGHT.heavy, COLOR.ink) }}><span aria-hidden="true">{sign}</span></button>
  );
}
// A copy line split at one {slot}: [before, after].
const around = (tpl, slot) => { const i = tpl.indexOf(`{${slot}}`); return i < 0 ? [tpl, ""] : [tpl.slice(0, i), tpl.slice(i + slot.length + 2)]; };

// The field for a quantity or an amount: wide enough for 6 digits, or a US quantity with 4 decimals.
const FIELD_W = 96;
function DraftRow({ x, shade, total, onChange, onRemove, onNameDone }) {
  const { wide } = useLayout();
  const { d, s, r, value, dupe } = x;
  const byName = d.t == null;
  const name = byName ? (r.name || "") : s ? s.nk : d.t;
  // what a screen reader calls the row's buttons while it has no name yet
  const said = name || C.app.tabs.stocks;
  const mode = d.mode === "amount" ? "amount" : "qty";
  const field = mode === "amount" ? d.amount : d.qty;
  const step = (dir) => { const v = stepped(field, mode, dir); if (v != null) onChange(mode === "amount" ? { amount: v } : { qty: v }); };
  const MINUS = "−";
  const usd = usdOf(s);
  // Each word next to a field is a whole approved piece: 수량 (주) before the quantity, 만원 after the amount, 평균 단가 before
  // the 평균 단가 (US: "$" in front; the won amount needs no unit word of its own).
  const [ab] = around(C.imp.avg, "price");
  const w = value != null && total > 0 ? value / total : null;
  // the name field is marked when an amount is typed and there is no name yet, or the name means a stock already listed
  const badName = byName && ((!r.name && clean(d.amount) !== "") || dupe);
  return (
    <div data-import-row={byName ? "name" : d.t} data-mode={d.mode} style={{ padding: `${SPACE(3)}px 0`, borderTop: `1px solid ${COLOR.line}` }}>
      <div style={{ display: "flex", gap: SPACE(3), alignItems: "flex-start" }}>
        <CoMark s={s} t={d.t} name={name || "?"} size={SPACE(10)} />
        <div style={{ flex: 1, minWidth: 0 }}>
          {byName ? (
            <input type="text" value={d.name} onChange={(e) => onChange({ name: e.target.value.slice(0, 120) })} onBlur={onNameDone}
              placeholder={C.imp.search} aria-label={C.imp.search} aria-invalid={badName ? "true" : undefined} data-ui-v2="import-name" autoComplete="off"
              style={{ width: "100%", boxSizing: "border-box", minHeight: TOUCH - SPACE(1), border: badName ? `2px solid ${COLOR.watch}` : `1px solid ${COLOR.border}`,
                borderRadius: RADIUS.sm, padding: `0 ${SPACE(2)}px`, background: COLOR.surface, ...tx(SIZE.body, WEIGHT.heavy, COLOR.ink) }} />
          ) : (
            <div style={{ display: "flex", alignItems: "baseline", gap: SPACE(2), flexWrap: "wrap" }}>
              <span style={tx(SIZE.body, WEIGHT.heavy, COLOR.ink)}>{name}</span>
              <span data-ui-v2="import-market" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text3)}>{marketOf(s)}</span>
            </div>
          )}
          {/* say-why 57 (Jack, 2026-12-13): a stock in the data with no price today can't be saved (pf.draftOk), so 매일 점검 시작하기
              stays off: why, under its name */}
          {!byName && s && !(num(s.price) > 0) && C.imp.noPrice && (
            <div data-ui-v2="import-no-price" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { marginTop: SPACE(1), wordBreak: "keep-all" })}>{C.imp.noPrice}</div>)}
        </div>
        <div style={{ textAlign: "right", flexShrink: 0, display: "flex", flexDirection: "column", alignItems: "flex-end" }}>
          {value != null && <span data-ui-v2="import-value" style={tx(SIZE.body, WEIGHT.heavy, COLOR.ink)}><Amount text={wonText(value)} /></span>}
          {w != null && <span data-ui-v2="import-weight" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{Math.round(w * 100)}%</span>}
        </div>
      </div>
      {/* the controls on their own line (under the name on a wide screen): − field + stay together, 만원 and 빼기 wrap */}
      <div data-ui-v2="import-controls" style={{ display: "flex", alignItems: "center", columnGap: SPACE(2), rowGap: SPACE(1), flexWrap: "wrap", marginTop: SPACE(2),
        paddingLeft: wide ? SPACE(10) + SPACE(3) : 0 }}>
        {mode === "qty" && <span style={tx(SIZE.sm, WEIGHT.semi, COLOR.ink)}>{C.plan.qty}</span>}
        <span data-ui-v2="import-stepper" style={{ display: "inline-flex", alignItems: "center", gap: SPACE(1), flexWrap: "nowrap" }}>
          <StepButton sign={MINUS} label={fill(mode === "amount" ? C.imp.amountDown : C.imp.qtyDown, { name: said })} disabled={stepped(field, mode, -1) == null} onClick={() => step(-1)} />
          {mode === "amount"
            ? <NumField value={d.amount} onChange={(v) => onChange({ amount: v })} label={C.today.value} invalid={r.badAmount} dataUi="import-amount" width={FIELD_W} />
            : <NumField value={d.qty} onChange={(v) => onChange({ qty: v })} label={C.plan.qty} invalid={r.badQty} decimals={usd} dataUi="import-qty" width={FIELD_W} />}
          <StepButton sign="+" label={fill(mode === "amount" ? C.imp.amountUp : C.imp.qtyUp, { name: said })} onClick={() => step(1)} />
        </span>
        {mode === "amount" && <span data-ui-v2="import-unit" style={tx(SIZE.sm, WEIGHT.semi, COLOR.ink)}>{C.app.manUnit}</span>}
        <button type="button" data-ui-v2="import-remove" aria-label={fill(C.build.s4.removeAria, { name: said })} onClick={onRemove}
          style={{ ...tap, minHeight: TOUCH, minWidth: TOUCH, border: "none", background: "none", ...tx(SIZE.xs, WEIGHT.bold, COLOR.text2, { marginLeft: "auto" }) }}>{C.build.s4.remove}</button>
      </div>
      <div style={{ paddingLeft: wide ? SPACE(10) + SPACE(3) : 0 }}>
        {w != null && (
          <div aria-hidden="true" style={{ height: SPACE(1) + 2, background: COLOR.page, borderRadius: 999, marginTop: SPACE(2) }}>
            <div style={{ width: `${Math.min(100, w * 100)}%`, height: "100%", background: shade || HOLDING_SHADES[HOLDING_SHADES.length - 1], borderRadius: 999 }} />
          </div>
        )}
        {!byName && <div style={{ marginTop: SPACE(1) }}>
          {d.avgOpen || d.avg ? (
            <NumField value={d.avg} onChange={(v) => onChange({ avg: v })} label={C.imp.addAvg} before={usd ? `${ab.trim()} $` : ab.trim()}
              invalid={r.badAvg} dataUi="import-avg" />
          ) : (
            <button type="button" data-ui-v2="import-add-avg" onClick={() => onChange({ avgOpen: true })}
              style={{ ...tap, border: "none", background: "none", minHeight: TOUCH, padding: 0, ...tx(SIZE.xs, WEIGHT.bold, COLOR.text2) }}>{C.imp.addAvg}</button>
          )}
        </div>}
      </div>
    </div>
  );
}

// Value by holding: a ring in the navy shades (Part C) with "{n}종목" and the total, and a legend with each weight.
function Donut({ rows, total, shades }) {
  const { wide } = useLayout();
  const R = 52, SW = 22, L = 2 * Math.PI * R;
  let at = 0;
  const segs = rows.map((x, i) => ({ x, i })).filter(({ x }) => x.value != null).map(({ x, i }) => {
    const f = x.value / total;
    const seg = { key: keyOf(x.d), len: f * L, off: at, color: shades[i] };
    at += f * L;
    return seg;
  });
  const legend = rows.filter((x) => x.value != null).map((x) => ({ t: keyOf(x.d), s: x.s, nk: x.d.t == null ? x.r.name : null, w: x.value / total, color: shades[rows.indexOf(x)] }));
  return (
    <Card data-ui-v2="import-donut" style={{ display: "flex", alignItems: "center", gap: SPACE(4), flexWrap: wide ? "nowrap" : "wrap" }}>
      <div style={{ position: "relative", width: 128, height: 128, flexShrink: 0, margin: "0 auto" }}>
        <svg width={128} height={128} viewBox="0 0 128 128" aria-hidden="true">
          <circle cx={64} cy={64} r={R} fill="none" style={{ stroke: COLOR.page }} strokeWidth={SW} />
          {segs.map((g) => (
            <circle key={g.key} cx={64} cy={64} r={R} fill="none" style={{ stroke: g.color }} strokeWidth={SW} strokeDasharray={`${Math.max(0, g.len - 1.5)} ${L}`}
              strokeDashoffset={-g.off} transform="rotate(-90 64 64)" />
          ))}
        </svg>
        <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center" }}>
          <span style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{fill(C.app.stocksN, { n: legend.length })}</span>
          <span data-ui-v2="import-total" style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink)}>{wonText(total)}</span>
        </div>
      </div>
      <ul style={{ listStyle: "none", padding: 0, margin: 0, flex: 1, minWidth: 180 }}>
        {legend.map((g) => (
          <li key={g.t} style={{ display: "flex", alignItems: "center", gap: SPACE(2), padding: `${SPACE(1)}px 0` }}>
            <span aria-hidden="true" style={{ width: 10, height: 10, borderRadius: 3, background: g.color, flexShrink: 0 }} />
            <span style={tx(SIZE.xs, WEIGHT.semi, COLOR.ink, { flex: 1, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" })}>{g.s ? g.s.nk : g.nk || g.t}</span>
            <span style={tx(SIZE.xs, WEIGHT.heavy, COLOR.ink)}>{Math.round(g.w * 100)}%</span>
          </li>
        ))}
      </ul>
    </Card>
  );
}

// ---------------- step 2: 기준 ----------------
function CardsStep({ load, importer, setImporter, go }) {
  const st = importer.settings;
  const set = (patch) => setImporter((m) => ({ ...m, settings: { ...m.settings, ...patch } }));
  const ds = useMemo(() => deckState(load, st), [load, st]);
  const none = !activeCards(st.points).length;
  return (
    <Page pad={SPACE(30)}>
      <AppBar onBack={() => go(0)} backLabel={C.build.prevStep} />
      <StepBars step={1} />
      <DateLine date={load.data.pxDate} fresh={load.fresh} />
      <StepCards st={st} set={set} ds={ds} load={load} coach={null} />
      <Footer />
      <ActionBar summary={null} action={none ? C.build.pickCardsBtn : C.build.next} disabled={none} onAction={() => go(2)} />
    </Page>
  );
}

// ---------------- step 3: 점검 ----------------
function ReportStep({ load, store, setStoreData, importer, go, onSaved }) {
  const today = todayKst();
  const deck = useMemo(() => importedRecord({ drafts: importer.drafts.map((d) => readDraft(d, load.byT.get(d.t))), load, settings: importer.settings,
    id: "d" + Date.now().toString(36), name: C.deck.title, today }), [importer.drafts, importer.settings, load]);
  const [fail, setFail] = useState(false);
  // 매일 점검 시작하기: the portfolio is checked (store.js withDeck names a refused one in the console) and written here,
  // so the screen moves on only once it is really saved.
  const start = () => {
    // the rows were checked on the first step (draftOk mirrors store.js), so withDeck refusing is not expected; if it ever
    // does, the console names the row and the screen asks to check the inputs (never the storage line, which is not why)
    const next = withDeck(store.data, deck, today);
    if (!next) { setFail("input"); return; }
    if (!store.writable || !writeStore(next, store.key, today)) { setFail("storage"); return; }
    setFail(false);
    setStoreData(next, true);
    onSaved(deck);
  };
  return (
    <Page pad={SPACE(10)}>
      <AppBar onBack={() => go(1)} backLabel={C.build.prevStep} />
      <StepBars step={2} />
      <Report load={load} deck={deck} />
      {fail === "storage" && <Note tone="watch" data-ui-v2="report-fail">{C.store.unavailable}</Note>}
      {fail === "input" && <Note tone="watch" data-ui-v2="report-fail">{C.plan.badInput}</Note>}
      <div data-ui-v2="report-buttons" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: SPACE(2), marginTop: SPACE(4) }}>
        <button type="button" data-ui-v2="report-again" onClick={() => go(0)}
          style={{ ...tap, minHeight: TOUCH + SPACE(1), borderRadius: RADIUS.sm, border: `1px solid ${COLOR.border}`, background: COLOR.surface, ...tx(SIZE.sm, WEIGHT.bold, COLOR.ink) }}>{C.rpt.again}</button>
        <button type="button" data-ui-v2="report-start" onClick={start}
          style={{ ...tap, minHeight: TOUCH + SPACE(1), borderRadius: RADIUS.sm, border: "none", background: COLOR.primary, ...tx(SIZE.sm, WEIGHT.bold, COLOR.onPrimary) }}>{C.rpt.start}</button>
      </div>
      <Footer />
    </Page>
  );
}
