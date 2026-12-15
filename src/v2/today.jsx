// 홈 (v19.0c; the 오늘 screen of v18.3 Part E). Returning visitors: the date line, the hero band with the rule verdict
// (REDESIGN 3), one strip per portfolio (value, return, today's move, my stocks), 시장 한눈에 (the 시장 tab's four
// tiles, each with its own date) and, under it, 종목 순위 (v19.5b, rank.jsx). First visit (no saved portfolio): the hero
// with the descriptor and catchphrase, 포트폴리오 만들기, the iPhone home-screen hint and 종목 순위 with its numbers.
// v19.5b: that screen shows numbers now, so it has no 뱁이 (the v19.3c welcome screen carries the 뱁이; CLAUDE.md: 뱁이
// never on a screen that shows numbers). Before v19.5b it showed the 뱁이 and 거래대금 상위 종목 as names only.
// States, from the daily check in rules.js (evaluateAll):
//   loading            nothing yet
//   failed / undated   the load-failure message (a file did not load, was refused, or cannot be dated)
//   stale              "데이터가 {n}일째 갱신되지 않아 오늘은 점검하지 않았어요" (no status is computed at all); when n <= 1
//                      (v19.1c: the due day, n counted from nextPub) today.staleLate instead (format.todayStaleText).
//                      Since Jack's 2026-11-19 change only once the closes are more than 5 trading days behind (rules.js
//                      checkState); until then the check runs on the last close: the verdict below with "{date} 종가로
//                      점검했어요" (pfr.checked) and, in place of "오늘은 할 일이 없어요", today.calmLate
//   no held stock      no verdict (nothing was checked), only the way to 포트폴리오 만들기
//   오늘 확인할 일      규칙 깨짐 or 확인 필요 (watch band, v19.0b: apricot marks data only): each one named, with its
//                      rule, numbers and report year. The pill is 규칙 깨짐's navy when any stock broke a rule, else amber.
//   할 일 없음          green band "매도 조건에 걸린 종목이 없어요": only when nothing is 규칙 깨짐 or 확인 필요. The
//                      eyebrow "오늘은 할 일이 없어요" only when every holding is 할 일 없음 (REDESIGN 2.1: steps 1-3 all
//                      clear, so no 지켜봐요 and no weight outside its band) and, on the new 홈 (HOME2), nothing else
//                      on the screen needs a look (Hero's quiet).
// Counts are of distinct stocks: a stock held in two portfolios is one stock to look at (its lines still show per
// portfolio, since each one keeps its own answers).
// Every verdict band carries "자동으로 확인할 자료가 아직 없는 규칙이 {n}개 있어요" whenever any rule is not checked, so a
// calm band never hides a sell condition we could not check. A big move (|d1| >= 5%) is a note with a link to 왜 움직였나,
// never a status. 다음 일정 is hidden until the v18.0 calendar.
// v19.0b: the verdict carries a state icon (check-circle on calm days, flag on 확인할 일 days), never a 뱁이 picture
// (CLAUDE.md: 뱁이 never beside a verdict or on a card with numbers). The stale band is not a verdict: no icon.
// PC (v19.0d, boards PcHome · PcHomeNew): the date line and the verdict across the top, then two columns — my portfolios
// on the left, 시장 한눈에 and 종목 순위 on the right (its tiles stacked). First visit: the hero across the top (포트폴리오
// 만들기 under the words), then 종목 순위 across the page (Cols: the one column with something in it takes the width).
import React, { useEffect, useMemo } from "react";
import { COLOR, SIZE, WEIGHT, SPACE, TOUCH } from "../ui/tokens.js";
import { HeroBand, StatStrip, ListRow, Button } from "../ui/components.jsx";
import { C, fill, mdText, wonText, todayKst, todayNy, todayStaleText } from "./format.js";
import { Page, Card, AppBar, DateLine, LoadFail, Footer, Note, OwnCloseNote, KrAgedLine, Cols, useLayout, useRoomy, useCol, useNav, tx, tap } from "./ui.jsx";
import { CoMark } from "./logo.jsx";
import { isCompany, ownCloses, ownCloseGroups } from "./stocklist.js";
import { shownName } from "./legacy.js";
import { MissingNote, SpNote } from "./tracking.jsx";
import { MarketTiles } from "./market.jsx";
import { RankCard } from "./rank.jsx";
import { IosHint } from "./hint.jsx";
import { Welcome } from "./guide.jsx";
import { evaluateAll, todayCtx, movesKnown } from "./rules.js";
import { lateSay } from "./tradedays.js";
import { withConfirm } from "./store.js";
import { reasonView, statusChips, DividendAnswers, Line } from "./daily.jsx";
import { signedPct } from "./deckcalc.js";
import { deckMoney, deckDayChange, peerGroup, subjectParticle, todayCounts } from "./track.js";
import { pfState, isImported, usHeld, usdOf } from "./pf.js";
import { ImportedDeck } from "./pfview.jsx";
import { Home2 } from "./home2.jsx";
import { EpsOwnersNote } from "./fixnote.jsx";
import { watchHits } from "./watch.js";
import { WatchHitRows } from "./watch.jsx";
import { lookModel, lookSay } from "./look.js";
import { LookRows, LookNotes, lookRowCount, pageHas } from "./todaylook.jsx";
import { LookHead } from "./home2.jsx";
import { hasTempRate } from "./records.js";

// v19.3e (v19.3 Part H, board Home2): the new 홈 for returning visitors (home2.jsx). On since Jack's yes (2026-11-08): the
// verdict band of portfolios made with 포트폴리오 만들기 stays at the top as before (Hero below), portfolios made with 가진
// 종목 넣기 get the four portfolio rules in a navy hero, every portfolio gets the card with 오늘 and 산 가격보다 and the 가진
// 종목 list, then 오늘 볼 것. Off is 홈 as v19.3d left it (an emergency switch only). The first visit, the first-visit
// guide's welcome and the stale and failed states are the same either way.
export const HOME2 = true;

// The daily check for every saved deck (nothing is computed from stale or failed data: ev.ok false, ev.why says why).
export function useDaily(load, store) {
  const decks = store.data.decks;
  const ctx = useMemo(() => todayCtx(load), [load]);
  const ev = useMemo(() => evaluateAll(decks, ctx), [decks, ctx]);
  return { ev, ctx };
}

export function confirmer(store, setStoreData) {
  return (deckId, item, answer) => {
    const next = withConfirm(store.data, deckId, item, answer, todayKst(), Date.now());
    if (next) setStoreData(next);
    else console.warn("[v2] answer not recorded: " + JSON.stringify(item));
  };
}

// "{name}이 / 가\n매도 조건에 걸렸어요": the particle from the name's last letter or digit (track.js subjectParticle).
export function brokenTitle(name) {
  return fill(subjectParticle(name) === "i" ? C.today.brokenTitle : C.today.brokenTitleGa, { name });
}

const namesOf = (deck) => new Map(((deck && deck.holdings) || []).map((h) => [h.t, h.nk]));
export const isTodo = (x) => x.status === "broken" || x.status === "check";
// "오늘은 할 일이 없어요", or on late data checked on an older close (lateMd: that close's date, "11월 16일") "{date} 종가
// 기준으로는 할 일이 없어요." (Jack, 2026-11-19, late-check Q3). The band's eyebrow here and 홈's 오늘 볼 것 card (home2.jsx).
export const calmLine = (lateMd) => (lateMd ? fill(C.today.calmLate, { date: lateMd }) : C.today.calmEyebrow);
export const lines = (xs) => { const ls = xs.filter(Boolean); return ls.length ? ls.map((l, i) => <span key={i} style={{ display: "block" }}>{l}</span>) : null; };

export function LinkButton({ children, onClick, ...rest }) {
  return (
    <button type="button" onClick={onClick} {...rest}
      style={{ ...tap, border: "none", background: "none", minHeight: TOUCH, ...tx(SIZE.xs, WEIGHT.bold, COLOR.text2, { textDecoration: "underline", textUnderlineOffset: 3, whiteSpace: "nowrap" }) }}>
      {children}
    </button>
  );
}

// One stock to look at today: its name, the rule that fired (or what needs confirming), numbers, report year, and the
// 확인 필요 answers (Part C's DividendAnswers: both answers stay open, the chosen one marked). sellSaid: the band above
// already says "규칙대로면 팔 때예요…", so a confirmed cut does not repeat it.
export function TodoItem({ x, deck, onConfirm, sellSaid, first }) {    // first: its name is already the band's title
  const names = namesOf(deck);
  const views = x.reasons.filter((r) => (r.level === "broken" || r.level === "check") && r.code !== "divCut" && r.code !== "divDrop")
    .map((r) => [r, reasonView(r, x, names)]).filter(([, v]) => v);
  return (
    <div data-ui-v2="todo-item" data-t={x.t} data-status={x.status} style={{ paddingTop: first ? 0 : SPACE(3), marginTop: first ? 0 : SPACE(3), borderTop: first ? "none" : `1px solid ${COLOR.line}` }}>
      {!first && <div style={tx(SIZE.sm, WEIGHT.heavy, COLOR.ink)}>{x.nk}</div>}
      {x.status === "broken" && <div style={tx(SIZE.xs, WEIGHT.bold, COLOR.text2)}>{C.today.sellLabel}</div>}
      <div style={{ marginTop: SPACE(1) }}>
        <DividendAnswers x={x} onConfirm={(item, answer) => onConfirm(deck.id, item, answer)} sellSaid={sellSaid} />
        {views.map(([r, v], i) => <Line key={i} code={r.code} level={r.level} {...v} first={i === 0 && !x.divDrops.length} />)}
      </div>
    </div>
  );
}

// 크게 움직인 종목: name, today's change, and "같은 업종이 다 같이 빠졌어요" only when its real industry group (5+
// members) fell together. A note only: it never changes a status. 자세히 보기 opens 왜 움직였나.
export function BigMoves({ items, load, onWhy }) {
  return (
    <div data-ui-v2="big-moves">
      <div style={tx(SIZE.xs, WEIGHT.heavy, COLOR.ink)}>{fill(C.today.bigInset, { n: items.length })}</div>
      {items.map(({ x, deckId }) => {
        const g = peerGroup(load.byT.get(x.t), load.data.stocks);
        return (
          <div key={x.t} data-big-move={x.t} style={{ display: "flex", alignItems: "center", gap: SPACE(2), marginTop: SPACE(1) }}>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={tx(SIZE.sm, WEIGHT.bold, COLOR.ink)}>
                <span>{x.nk}</span>{" "}<span style={{ color: x.d1 < 0 ? COLOR.down : COLOR.up }}>{signedPct(x.d1)}</span>
              </div>
              {g.ok && g.together && <div data-ui-v2="together" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{C.today.together}</div>}
            </div>
            <LinkButton data-ui-v2="why-link" onClick={() => onWhy(deckId, x.t)}>{C.today.more}</LinkButton>
          </div>
        );
      })}
    </div>
  );
}

// quiet (v19.3e, 홈 with HOME2): false when a portfolio made with 가진 종목 넣기 is not quiet (home.quietBlock: a broken rule,
// 한 종목 · 한 업종 · 내 기준 not all checked, or its value unknown) or 오늘 볼 것 has a card (home2.jsx lookOf): the calm band
// then drops "오늘은 할 일이 없어요" (the rest of the band is about the built portfolios' own rules and stays). Default true:
// 홈 without HOME2 as before.
export function Hero({ load, ev, held, decks, onConfirm, onWhy, quiet = true }) {
  if (!ev.ok) {
    if (ev.why === "loading") return null;
    if (ev.why === "stale") {
      return (
        <div style={{ marginTop: SPACE(4) }} data-ui-v2="today-stale">
          <HeroBand tone="stale" title={todayStaleText(ev.days)} />
        </div>
      );
    }
    return <LoadFail />;                                  // failed, refused, or a publication time that cannot be read
  }
  if (!held.length) return null;                         // nothing held, nothing checked: no verdict at all
  // v19.6a: a holding sold out and kept (0 shares) is not on 홈 (track.todayCounts): only its 포트폴리오 row and company page
  // show its 먼저 사요
  const all = held.flatMap((de) => de.holdings.filter((x) => x.qty !== 0).map((x) => ({ x, deckId: de.id })));
  const todo = all.filter(({ x }) => isTodo(x)).sort((a, b) => (a.x.status === "broken" ? 0 : 1) - (b.x.status === "broken" ? 0 : 1));
  const seen = new Set();
  const bigs = all.filter(({ x }) => x.bigMove && !seen.has(x.t) && seen.add(x.t));
  const nc = ev.notChecked > 0 ? <span data-ui-v2="today-not-checked">{fill(C.daily.notChecked, { n: ev.notChecked })}</span> : null;
  // Late data within 5 trading days (rules.js checkState, Jack 2026-11-19): the check ran on the last official close, so the
  // band says that close's date ("11월 16일 종가로 점검했어요", pfr.checked) and, where it would say "오늘은 할 일이 없어요",
  // "{date} 종가 기준으로는 할 일이 없어요." (today.calmLate, Jack's Q3); the date line above keeps its stale words.
  const lateMd = ev.late && load.status === "ok" ? mdText(load.data.pxDate) : null;
  const dated = lateMd ? <span data-ui-v2="today-late" data-n={ev.late.n}>{fill(C.pfr.checked, { date: lateMd })}</span> : null;
  const deckOf = (id) => decks.find((d) => d.id === id);
  if (todo.length) {
    const first = todo[0].x;
    const broken = first.status === "broken";
    const { todoTs, rest, restCalm } = todayCounts(held);
    if (dated) lateSay(`the home band's count label (things to check today) is left out (${todoTs.size} found on the ${load.data.pxDate} close; they show without it)`);
    return (
      <>
        <div style={{ marginTop: SPACE(4) }} data-ui-v2="today-hero" data-state="todo" data-late={dated ? "1" : undefined}>
          {/* late: the findings without their "오늘 확인할 일 {n}개" count label (review, 2026-11-19: nothing labelled 오늘 on an
              older close); the dated line in the body says which close they come from */}
          <HeroBand tone="alert" level={broken ? "broken" : "watch"} eyebrow={dated ? undefined : fill(C.today.todoN, { n: todoTs.size })} title={broken ? brokenTitle(first.nk) : first.nk}
            body={lines([dated, broken ? C.daily.sellNow : null, restCalm ? fill(C.today.rest, { n: rest }) : null, nc])}
            inset={<>
              {todo.map(({ x, deckId }, i) => <TodoItem key={deckId + x.t} x={x} deck={deckOf(deckId)} onConfirm={onConfirm} sellSaid={broken} first={i === 0} />)}
              {/* v19.1c: an item here about a US stock priced at an earlier close (pxd, carried by the daily check) read that
                  close: the same note, naming only those stocks */}
              <OwnCloseNote groups={ownCloseGroups(todo.map(({ x }) => x), null)} data-scope="todo" />
            </>} />
        </div>
        {bigs.length > 0 && <Card><BigMoves items={bigs} load={load} onWhy={onWhy} /></Card>}
      </>
    );
  }
  const { allNone } = todayCounts(held);
  const allD1 = movesKnown(all.map(({ x }) => x));    // 2026-11-14: a halted stock counts at its reference price's change (rules.js)
  return (
    <div style={{ marginTop: SPACE(4) }} data-ui-v2="today-hero" data-state="calm" data-late={dated ? "1" : undefined}>
      <HeroBand tone="calm" eyebrow={allNone && quiet ? calmLine(lateMd) : undefined} title={C.today.calmTitle}
        body={lines([dated, bigs.length ? fill(C.today.bigN, { n: bigs.length }) : allD1 ? C.today.noBigMove : null, nc])}
        inset={bigs.length ? <BigMoves items={bigs} load={load} onWhy={onWhy} /> : null} />
    </div>
  );
}

// One deck: value, return since purchase, today's move as a small grey line, then my stocks (chips only on
// exceptions). A big mover's row opens 왜 움직였나; any other row opens the 2.0 company page (v19.1a), each with its mark.
// late (rules.js checkState, Jack 2026-11-19; review): nothing labelled 오늘 or meaning today's move: no "오늘 {x}%", no change
// on the rows, and with a stock missing from the data no value (its line speaks of today's data) and no missing line.
function DeckStrip({ de, deck, ctx, onWhy, go, load, late = false }) {
  const { openStock } = useNav();
  const m0 = deckMoney(deck, de, ctx);                   // v19.0c: a stock missing from today's data is left out, and said
  const m = late && m0.absent && m0.absent.length ? { ok: false } : m0;
  if (m !== m0) lateSay(`${de.id}: the value and return are left out (${m0.absent.map((a) => a.t).join(", ")} missing from the data; the line that says so speaks of today's data)`);
  if (late) lateSay(`${de.id}: today's change and the rows' day's change are left out`);
  const gone = new Set(de.absent || []);
  const day = late ? null : deckDayChange(de, deck, ctx.pxDate, ctx.byT || null);   // 2026-11-24: only what was held over the change (track.deckDayMove)
  const items = m.ok ? [{ label: C.today.value, value: wonText(m.value) },
    ...(m.ret != null ? [{ label: C.today.ret, value: signedPct(m.ret * 100), tone: m.ret > 0 ? "up" : m.ret < 0 ? "down" : undefined }] : [])] : [];
  return (
    <Card data-ui-v2="deck-strip" data-deck-id={de.id}>
      <div style={{ display: "flex", alignItems: "center", gap: SPACE(2) }}>
        <h3 style={tx(SIZE.h3, WEIGHT.heavy, COLOR.ink, { flex: 1, minWidth: 0 })}>{shownName(deck ? deck.name : de.name)}</h3>
        <LinkButton onClick={() => go("portfolio")}>{C.today.more}</LinkButton>
      </div>
      {items.length > 0 && (
        <div style={{ marginTop: SPACE(2) }}>
          <StatStrip items={items} note={day != null ? <span data-ui-v2="day-change"><span>{C.today.day}</span>{" "}<span>{signedPct(day)}</span></span> : null} />
        </div>
      )}
      {m.absent && m.absent.length > 0 && <MissingNote absent={m.absent} deckId={de.id} />}
      {/* #186 follow-up (Jack, 2026-12-03, answer 9): bought before a split no filing confirms, left out of the value and return */}
      {m.spl && m.spl.length > 0 && <SpNote spl={m.spl} deckId={de.id} />}
      {/* v19.1c: a held US stock priced at an earlier close (pxd) is in the value and the list below: named once here */}
      <OwnCloseNote groups={ownCloses(load, de.holdings.filter((x) => !gone.has(x.t)).map((x) => ctx.byT.get(x.t)))} data-deck-id={de.id} />
      <div style={tx(SIZE.xs, WEIGHT.bold, COLOR.text2, { marginTop: SPACE(4) })}>{fill(C.deck.mine, { n: de.holdings.length })}</div>
      {de.holdings.map((x) => (
        <div key={x.t} data-today-holding={x.t} data-status={x.status}>
          <ListRow title={x.nk} change={gone.has(x.t) || late ? null : x.d1} chip={statusChips(x)} lead={<CoMark t={x.t} name={x.nk} size={SPACE(9)} />}
            onClick={x.bigMove && !gone.has(x.t) ? () => onWhy(de.id, x.t) : !gone.has(x.t) && openStock && isCompany(ctx.byT.get(x.t)) ? () => openStock(x.t) : undefined} />
          {gone.has(x.t) && <KrAgedLine aged={ctx.aged} t={x.t} style={{ marginTop: SPACE(1) }} />}
        </div>
      ))}
    </Card>
  );
}

// v19.3d: one portfolio made with 가진 종목 넣기 on 홈: its four portfolio rules and its holdings (pfview.jsx).
function ImportedStrip({ deck, de, ctx, load, go, late = false }) {
  const { openStock } = useNav();
  const st = useMemo(() => pfState(deck, ctx, load.status === "ok" ? load.data.stocks : []), [deck, ctx, load]);
  const m = de && de.ok ? deckMoney(deck, de, ctx) : { ok: false };
  return <ImportedDeck deck={deck} st={st} m={m} openStock={openStock} byT={ctx.byT} onMore={() => go("portfolio")} aged={ctx.aged} home
    pxDate={load.status === "ok" ? load.data.pxDate : null} late={late} countCtx={ctx} />;
}

// 홈's first visit (no saved portfolio): the descriptor, 포트폴리오 만들기 and 종목 순위 (v19.5b: with its numbers, so no 뱁이
// here; the v19.3c welcome screen before it carries the 뱁이). The date line stays, with the stale warning when there is one.
// A failed load shows the load-failure message where 종목 순위 would be (no picture: the screen around it is the same).
// v19.6c (Part C): a 관심 종목 condition met today shows here too, under 오늘 볼 것 (a watch list needs no portfolio), and on
// 홈 without HOME2 (review B3: app.jsx stores the mark whichever 홈 shows, so the one row must show on both). No row when the
// records cannot be written (the mark could not stop it repeating, review S1).
// v19.6b (Part B.2): a 관심 종목's 지분 변동 · 국민연금 · 다가오는 일정 rows join it (look.js: the cards cover watched stocks), each
// opening the 오늘 볼 것 page, with the 공시 tab's failure message or date line when a watched Korean stock's filings did not load.
function WatchLook({ load, store, onWatch, disc = null, onToday = null }) {
  const canMark = !!(store.writable && !store.locked);
  const hits = useMemo(() => watchHits(store.data, load, undefined, canMark), [store.data, load, canMark]);
  const m = useMemo(() => lookModel(load, store, disc, todayKst()), [load, store, disc, todayKst(), todayNy()]);   // again when either date turns
  useEffect(() => { lookSay(m, "home"); }, [m]);
  const notes = m.discFail || m.discOld || m.issueFail;
  if ((!hits.length && !lookRowCount(m) && !notes) || !C.home.look) return null;
  return (
    <section data-ui-v2="home-look" data-watch-only="1" style={{ marginTop: SPACE(5) }}>
      <LookHead open={onToday && (pageHas(m) || hits.length > 0) ? onToday : null} />
      <LookRows m={m} part="issue" onOpen={onToday} />
      <WatchHitRows hits={hits} load={load} onOpen={onToday || onWatch} />
      <LookRows m={m} part="filings" onOpen={onToday} />
      <LookRows m={m} part="dates" onOpen={onToday} />
      <LookNotes m={m} prefix="home" />
    </section>
  );
}
function FirstVisit({ load, store, go, onWatch, disc, onToday }) {
  const { wide } = useLayout();
  const rank = load.status === "ok" && <RankCard load={load} store={store} go={go} />;
  if (wide) {
    return (
      <>
        {load.status === "ok" && <DateLine date={load.data.pxDate} fresh={load.fresh} />}
        <EpsOwnersNote load={load} />
        <Card data-ui-v2="home-hero" style={{ display: "flex", alignItems: "center", gap: SPACE(6), marginTop: SPACE(4), padding: `${SPACE(6)}px ${SPACE(8)}px` }}>
          <div style={{ flex: 1, minWidth: 0 }}>
            <h2 style={tx(SIZE.h1, WEIGHT.heavy, COLOR.ink, { lineHeight: 1.3 })}>{C.about.ko.hero.descriptor}</h2>
            <p style={tx(SIZE.body, WEIGHT.semi, COLOR.text2, { marginTop: SPACE(2) })}>{C.about.ko.hero.catch}</p>
            <div data-ui-v2="home-start" style={{ marginTop: SPACE(5), maxWidth: SPACE(70) }}><Button onClick={() => go("build")}>{C.build.title}</Button></div>
          </div>
        </Card>
        <IosHint kind="first" />
        {load.status === "fail" && <LoadFail picture={false} />}
        <WatchLook load={load} store={store} onWatch={onWatch} disc={disc} onToday={onToday} />
        {rank && <Cols main={null} side={rank} />}
      </>
    );
  }
  return (
    <>
      {load.status === "ok" && <DateLine date={load.data.pxDate} fresh={load.fresh} />}
      <EpsOwnersNote load={load} />
      <Card data-ui-v2="home-hero" style={{ marginTop: SPACE(4) }}>
        <h2 style={tx(SIZE.h2, WEIGHT.heavy, COLOR.ink, { lineHeight: 1.3 })}>{C.about.ko.hero.descriptor}</h2>
        <p style={tx(SIZE.xs, WEIGHT.semi, COLOR.text2, { marginTop: SPACE(1) })}>{C.about.ko.hero.catch}</p>
      </Card>
      <div data-ui-v2="home-start" style={{ marginTop: SPACE(3) }}><Button onClick={() => go("build")}>{C.build.title}</Button></div>
      <IosHint kind="first" />
      {load.status === "fail" && <LoadFail picture={false} />}
      <WatchLook load={load} store={store} onWatch={onWatch} disc={disc} onToday={onToday} />
      {rank}
    </>
  );
}

// 시장 한눈에: the 시장 tab's four tiles and the way there. Without macro.json: the same failure line as the 시장 tab,
// in place of the tiles (never a row of "–" without a word).
// PC: in the narrow side column the four tiles stack; standing alone across the page (nothing in the main column, e.g.
// stale data or no saved portfolio with stocks) they sit four in a row.
export function MarketGlance({ load, go }) {
  const { wide } = useLayout();
  const col = useCol();
  const tiles = !wide ? 2 : col === "side" ? 1 : 4;
  return (
    <Card data-ui-v2="market-glance">
      <div style={{ display: "flex", alignItems: "center", gap: SPACE(2), marginBottom: SPACE(3) }}>
        <h3 style={tx(SIZE.h3, WEIGHT.heavy, COLOR.ink, { flex: 1, minWidth: 0 })}>{C.home.market || C.app.tabs.market}</h3>
        <LinkButton data-ui-v2="market-more-link" onClick={() => go("market")}>{C.home.marketMore || C.today.more}</LinkButton>
      </div>
      {load.macro ? <MarketTiles load={load} cols={tiles} /> : <LoadFail picture={false} />}
    </Card>
  );
}

// welcome (v19.3c Part E): { onTry, onBrowse } while the first-visit guide's welcome is on (guide.jsx): it takes the place of
// 홈's content until the user picks 직접 해 보기 or 그냥 둘러볼게요.
// onWatch (v19.6c): opens 관심 종목 from a 관심 종목 조건 row. onToday (v19.6b): opens the 오늘 볼 것 page.
export function Home({ load, store, setStoreData, pad, onWhy, go, welcome = null, disc = null, onWatch = null, onToday = null }) {
  const decks = store.data.decks;
  const first = decks.length === 0 && !store.locked;
  const { ev, ctx } = useDaily(load, store);
  const onConfirm = confirmer(store, setStoreData);
  const ok = load.status === "ok";
  const held = ev.ok ? ev.decks.filter((d) => d.ok && d.holdings.some((x) => x.qty !== 0)) : [];
  // v19.3d (v19.3 F.1): portfolios made with 가진 종목 넣기 have no per-stock rules: their own strip shows the four
  // portfolio rules (pf.js), never 확인 필요 for every stock, and they take no part in the verdict above.
  const imported = ev.ok ? decks.filter(isImported) : [];
  // v19.3d: 가진 종목 too. A US stock is one priced in dollars (pf.usdOf, as usHeld and 포트폴리오, #187): x.cls "us" also took
  // 379800 KODEX 미국S&P500, a KRX listing priced in won at the Korean close
  const us = held.some((de) => de.holdings.some((x) => usdOf(load.byT.get(x.t)))) || (ev.ok && decks.some((d) => usHeld(d, load)));
  const usDate = ok && us && load.data.usPxDate && load.data.usPxDate !== load.data.pxDate ? mdText(load.data.usPxDate) : null;
  // 종목 순위: PC from 1200 px in the right column under 시장 한눈에; from 1024 to 1199 px at the end of the main column (Jack, 2026-11-12)
  const { wide } = useLayout();
  const roomy = useRoomy();
  const rankInMain = wide && !roomy;
  const rankCard = ok && <RankCard key="rank" load={load} store={store} go={go} />;
  if (welcome) {
    return (
      <Page pad={pad} cols={2}>
        <AppBar />
        <Welcome load={load} first={first} onTry={welcome.onTry} onBrowse={welcome.onBrowse} onImport={welcome.onImport} />
        <Footer />
      </Page>
    );
  }
  if (first) {
    return (
      <Page pad={pad} cols={2}>
        <AppBar />
        <FirstVisit load={load} store={store} go={go} onWatch={onWatch} disc={disc} onToday={onToday} />
        <Footer />
      </Page>
    );
  }
  if (HOME2) return <Home2 load={load} store={store} ev={ev} ctx={ctx} onConfirm={onConfirm} pad={pad} onWhy={onWhy} go={go} disc={disc} onWatch={onWatch} onToday={onToday} />;
  return (
    <Page pad={pad} cols={2}>
      <AppBar />
      {ok && <DateLine date={load.data.pxDate} fresh={load.fresh} />}
      {usDate && <Note>{fill(C.app.usClose, { md: usDate })}</Note>}
      <EpsOwnersNote load={load} />
      {store.restored && <Note tone="watch" data-ui-v2="store-merged">{C.store.merged}</Note>}
      {store.unmerged && C.store.locked && <Note tone="watch" data-ui-v2="store-unmerged">{C.store.locked}</Note>}
      {store.refused && <Note tone="watch" data-ui-v2="store-refused">{C.plan.badInput}</Note>}
      {/* #191 (Jack, 2026-11-27): a US record saved at the latest rate (its date's rate not in yet) counts here at that rate: once per screen */}
      {ok && decks.some((d) => hasTempRate(d)) && C.rec.rateTemp && <Note data-ui-v2="home-rate-temp">{C.rec.rateTemp}</Note>}
      <Hero load={load} ev={ev} held={held} decks={decks} onConfirm={onConfirm} onWhy={onWhy} />
      <WatchLook load={load} store={store} onWatch={onWatch} disc={disc} onToday={onToday} />
      <Cols main={[
        ...held.map((de) => <DeckStrip key={de.id} de={de} deck={decks.find((d) => d.id === de.id)} ctx={ctx} onWhy={onWhy} go={go} load={load} late={!!ev.late} />),
        ...imported.map((d) => <ImportedStrip key={d.id} deck={d} de={ev.decks.find((x) => x.id === d.id)} ctx={ctx} load={load} go={go} late={!!ev.late} />),
        ev.ok && !held.length && !imported.length && (
          <Card key="today-empty" data-ui-v2="today-empty"><Button kind="secondary" onClick={() => go("build")}>{C.build.title}</Button></Card>
        ),
        rankInMain && rankCard,
      ]} side={ok && [<MarketGlance key="glance" load={load} go={go} />, !rankInMain && rankCard]} />
      <Footer />
    </Page>
  );
}
