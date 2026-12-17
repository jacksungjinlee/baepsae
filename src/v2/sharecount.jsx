// ================= 지금 가진 주식 수를 알려 주세요 (Jack's share-count follow-up, jack_1213 section 5): the screen =================
// The question card under a holding on 포트폴리오 (built and 가진 종목 portfolios), its button, and the lines on a holding counted with a
// typed count (포트폴리오, 홈, the company page). What each holding shows and the saving are sharecount.js; every word is src/copy/v2.js
// share.* (Jack's lines word for word).
// No 뱁이 here: the card sits on a screen of numbers (CLAUDE.md). Colours are the theme's tokens (light and dark, v19.6 Part D).
import React, { useState, useRef, useEffect } from "react";
import { COLOR, SIZE, WEIGHT, SPACE, RADIUS, TOUCH } from "../ui/tokens.js";
import { Button } from "../ui/components.jsx";
import { C, fill, recDate, todayKst } from "./format.js";
import { Note, TextInput, tx } from "./ui.jsx";
import { countView, countSave, countApply, readLater, writeLater, askKey, countInput } from "./sharecount.js";

const shares = (n) => (Number.isFinite(n) ? Number(n).toLocaleString("ko-KR") : "");
// The card's body, one text piece per sentence (the same words, read and shown as one paragraph): the smoke test's check that every
// Korean text on screen comes from src/copy/v2.js reads each text piece, and with the date filled in, a sentence naming 증권사 (증권 is
// also an industry name in the data) is traced sentence by sentence (tests/copytrace.py). Split on ". " with the full stop put back,
// never a lookbehind regex: Safari before 16.4 cannot parse one and the whole 2.0 script would fail (tests/test_no_lookbehind.py).
const sentences = (s) => {
  const parts = String(s).split(". ");
  return parts.map((x, i) => <React.Fragment key={i}>{i ? " " : ""}{i < parts.length - 1 ? `${x}.` : x}</React.Fragment>);
};

// Which cards are open, per screen (Portfolio). A question opens by itself the first time (until 나중에 할게요 on this device); the
// card of a typed count opens only from its button. Focus (round-1 review): a card opened from its button takes it in its field, and
// once the card closes (saved, 나중에 할게요) its button takes it back; a card that opens by itself never takes it.
// -> { isOpen(key, kind), open(key), close(key), later(key), focusOn(key, "field" | "button") (true once, right after the change) }
export function useAskOpen(storeKey) {
  const [later, setLater] = useState(() => readLater(storeKey));
  const [opened, setOpened] = useState({});
  const want = useRef(null);
  const aim = (k, to) => { want.current = { k, to, at: Date.now() }; };
  return {
    isOpen: (k, kind) => (kind === "ask" ? (opened[k] != null ? opened[k] : !(k in later)) : opened[k] === true),
    open: (k) => { aim(k, "field"); setOpened((o) => ({ ...o, [k]: true })); },
    close: (k) => { aim(k, "button"); setOpened((o) => ({ ...o, [k]: false })); },
    later: (k) => {
      aim(k, "button");
      writeLater(storeKey, k, todayKst());
      setLater((l) => ({ ...l, [k]: todayKst() }));
      setOpened((o) => ({ ...o, [k]: false }));
    },
    focusOn: (k, to) => {
      const w = want.current;
      if (!w || w.k !== k || w.to !== to || Date.now() - w.at > 2000) return false;
      want.current = null;
      return true;
    },
  };
}

// The question for one holding (cv: sharecount.countView, kind ask, entered or differ). onSave(text) -> null when saved, else "min" ·
// "dec" · "fit" (the line under the field: share.askErr · askErrDec (Jack, 2026-12-16, answer G) · askErrAfter (Jack, 2026-12-17, answer
// 5)) · "gone" (no line: sharecount.countSave, said in the console). The field keeps only
// what a count can hold (sharecount.countInput). The field starts empty for a question, with the typed count to change it. Enter in the field
// saves, as the button does. focus: () -> true when the card was opened from its button (the field takes the focus).
const ERR_LINE = { min: "askErr", dec: "askErrDec", fit: "askErrAfter" };
export function CountAsk({ cv, t, onSave, onLater, focus = null }) {
  const [text, setText] = useState(cv.kind === "ask" ? "" : String(cv.n));
  const [err, setErr] = useState(null);
  const box = useRef(null);
  useEffect(() => {
    if (!focus || !focus()) return;
    const el = box.current && box.current.querySelector("input");
    if (el) el.focus();
  }, []);
  const body = cv.kind === "differ" ? fill(C.share.differ, { n: shares(cv.dartN), m: shares(cv.n) })
    : fill(C.share.askBody, { date: recDate(cv.day, todayKst()) || cv.day });
  const save = () => { const e = onSave(text); setErr(e || null); };
  const onKeyDown = (e) => {
    if (e.key !== "Enter" || !e.target || e.target.tagName !== "INPUT" || (e.nativeEvent && e.nativeEvent.isComposing)) return;
    e.preventDefault();
    save();
  };
  return (
    <div ref={box} onKeyDown={onKeyDown} data-ui-v2="share-ask" data-t={t} data-day={cv.day} data-kind={cv.kind}
      style={{ marginTop: SPACE(2), marginBottom: SPACE(1), background: COLOR.page, borderRadius: RADIUS.md, padding: `${SPACE(3)}px ${SPACE(4)}px ${SPACE(4)}px` }}>
      <h4 data-ui-v2="share-ask-title" style={tx(SIZE.sm, WEIGHT.bold, COLOR.ink, { margin: 0, wordBreak: "keep-all" })}>{C.share.askTitle}</h4>
      <p data-ui-v2="share-ask-body" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { margin: `${SPACE(1)}px 0 0`, wordBreak: "keep-all" })}>{sentences(body)}</p>
      <TextInput label={C.share.askLabel} placeholder={C.share.askPlaceholder} inputMode="numeric" value={text} invalid={!!ERR_LINE[err]}
        onChange={(v) => { setText(countInput(v)); if (err) setErr(null); }} />
      {ERR_LINE[err] && C.share[ERR_LINE[err]] && <Note tone="watch" data-ui-v2="share-ask-err" data-why={err}>{C.share[ERR_LINE[err]]}</Note>}
      <div style={{ display: "flex", gap: SPACE(2), flexWrap: "wrap", marginTop: SPACE(3) }}>
        <Button onClick={save} style={{ width: "auto", flex: "1 1 auto", padding: `0 ${SPACE(4)}px`, ...tx(SIZE.sm, WEIGHT.bold, COLOR.onPrimary) }}>
          <span data-ui-v2="share-ask-save">{C.share.askSave}</span></Button>
        <Button kind="secondary" onClick={onLater} style={{ width: "auto", flex: "1 1 auto", padding: `0 ${SPACE(4)}px`, ...tx(SIZE.sm, WEIGHT.bold, COLOR.ink) }}>
          <span data-ui-v2="share-ask-later">{C.share.askLater}</span></Button>
      </div>
    </div>
  );
}

// The button that opens the card again (a question put off with 나중에 할게요) or to change a typed count; it sits with the row's buttons.
// focus: () -> true right after its card closed (the button takes the focus back).
export function CountButton({ onClick, focus = null }) {
  const mark = useRef(null);
  useEffect(() => {
    if (!focus || !focus()) return;
    const b = mark.current && mark.current.closest("button");
    if (b) b.focus();
  }, []);
  return (
    <Button kind="secondary" onClick={onClick} style={{ width: "auto", padding: `0 ${SPACE(4)}px`, minHeight: TOUCH }}>
      <span ref={mark} data-ui-v2="share-ask-open">{C.share.askReopen}</span>
    </Button>
  );
}

// The lines on a holding counted with a typed count: the after-entry line, and the mismatch line when DART has since confirmed another
// count (not while the card is open: its body says it). Where co.spNo shows today (block false: inside a row's text, as on 홈).
export function CountNote({ cv, t, block = true, hideDiffer = false, style }) {
  if (!cv || (cv.kind !== "entered" && cv.kind !== "differ") || !C.share.after) return null;
  const after = fill(C.share.after, { n: shares(cv.n) });
  const differ = cv.kind === "differ" && !hideDiffer && C.share.differ ? fill(C.share.differ, { n: shares(cv.dartN), m: shares(cv.n) }) : null;
  if (!block) {
    const line = (x, k) => <span data-ui-v2={k} data-t={t} style={tx(SIZE.xs, WEIGHT.regular, k === "share-differ" ? COLOR.watch : COLOR.text2, { display: "block", wordBreak: "keep-all", ...style })}>{x}</span>;
    return <>{line(after, "share-after")}{differ && line(differ, "share-differ")}</>;
  }
  return (
    <>
      <Note data-ui-v2="share-after" data-t={t} style={style}>{after}</Note>
      {differ && <Note tone="watch" data-ui-v2="share-differ" data-t={t} style={style}>{differ}</Note>}
    </>
  );
}

// One holding's lines from its portfolio (홈 and the company page: no card there). deck as the screens read it; ctx rules.js todayCtx.
export function HeldCountNote({ deck, t, ctx, block = true, style }) {
  const cv = deck && ctx ? countView(deck, t, ctx) : null;
  return cv && cv.kind !== "ask" ? <CountNote cv={cv} t={t} block={block} style={style} /> : null;
}

// Everything a 포트폴리오 row needs for one holding: { cv, note, card, button } (each null when it does not show).
// can: the records can be written and today's data loaded (the question saves); ask: useAskOpen's; data: the store as the screens read it.
export function countRow({ deck, t, ctx, can, ask, data, setStoreData, preview = false }) {
  const cv = deck && ctx ? countView(deck, t, ctx, data && Array.isArray(data.decks) ? data.decks : []) : null;
  if (!cv) return { cv: null, note: null, card: null, button: null };
  const k = askKey(deck.id, t, cv.day);
  const canAsk = can && !preview && !cv.locked;
  const open = canAsk && ask.isOpen(k, cv.kind);
  const onSave = (text) => {
    const today = todayKst();
    const ts = Date.now();
    const r = countSave(data, deck.id, t, cv.day, text, today, ts);
    if (r.err) return r.err;
    console.info(`[v2] ${deck.id}: share count of ${t} for ${cv.day} ${!r.agree ? "saved: " + r.n : r.kept
      ? "agrees with the confirmed split: kept until that split is stored with the records (a sale needs it), the screens read the split"
      : "agrees with the confirmed split: the typed count is taken out"}`);
    setStoreData((cur) => countApply(cur, deck.id, t, cv.day, r, today, ts));
    ask.close(k);
    return null;
  };
  const onLater = () => (cv.kind === "ask" ? ask.later(k) : ask.close(k));
  return {
    cv,
    note: <CountNote cv={cv} t={t} hideDiffer={open} style={{ marginTop: SPACE(1) }} />,
    card: open ? <CountAsk key={k + "|" + cv.kind} cv={cv} t={t} onSave={onSave} onLater={onLater} focus={() => ask.focusOn(k, "field")} /> : null,
    button: canAsk && !open ? <CountButton key={k} onClick={() => ask.open(k)} focus={() => ask.focusOn(k, "button")} /> : null,
  };
}
