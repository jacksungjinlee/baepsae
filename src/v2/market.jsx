// 시장 tab (v19.0c, Jack's choice for step 1: the plan's question 2). Four tiles — 코스피, S&P 500 (level and change from
// macro.json idxHist), 국고채 3년 (level only, no change shown) and 원/달러 (level from data.json fx, change from macro.json fxHist,
// stocklist.marketTiles · fxday.fxTile) — each with its own content date; a value that is missing or cannot be dated shows "–". When macro.json did not load, the
// approved load-failure line is shown above the tiles (원/달러 still comes from data.json). Two buttons open the old app's
// full screens (금리·원자재, 공시·수급: ./baepsae.html?from=app#macro · #disc, routes.js OLD_LINKS, read once by src/shell.jsx); the preview page has
// none. MarketTiles is also 홈's 시장 한눈에. No 뱁이 here: the tiles are numbers.
// PC (v19.0d, board PcMarket): two columns, the tiles on the left and the two buttons on the right (the preview page,
// without the buttons: the four tiles in one row). In 홈's narrow side column the tiles stack (cols 1).
// Say-why (Jack, 2026-12-13, his answers § 4): a "–" tile says why under it (row 52, market.noData), and 국고채 3년 says in the
// change's place that there is no daily change (row 53, market.noDay), on 시장 and 홈 alike: macro.json has the 3-year rate only as
// today's value and the value a year ago (curve now · ago), no daily series (its monthly series are the 10-year rate g10.kr and the
// 10y−3y spread sprKr). 원/달러 (the 12-15 update, question 14) shows its day change from macro.json fxHist like the index tiles, and
// the same line only on a day the change cannot be worked out (no history, no previous business day's close, or data.json fx is not
// the history's last final row: fxday.fxTile). The general "–"
// line (co.fit.dash, rows 23 · 35 · 52) follows #242's rule: under the tiles only while a "–" tile shows no line of its own.
import React, { useEffect } from "react";
import { COLOR, SIZE, WEIGHT, SPACE, RADIUS, TOUCH } from "../ui/tokens.js";
import { Icon, IconChip } from "../ui/icons.jsx";
import { C, fill, nf, mdText } from "./format.js";
import { Page, Card, AppBar, ScreenTitle, DateLine, LoadFail, Footer, Note, Cols, tx, tap, useMode, useLayout } from "./ui.jsx";
import { signedPct } from "./deckcalc.js";
import { marketTiles } from "./stocklist.js";
import { OLD_LINKS } from "./routes.js";

const DASH = "–";
const warned = new Set();
const warnOnce = (msg) => { if (!warned.has(msg)) { warned.add(msg); console.warn(msg); } };

function valueText(x) {
  if (x.value == null) return DASH;
  if (x.kind === "index") return nf(x.value, 2);
  if (x.kind === "rate") return `${nf(x.value, 2)}%`;
  return fill(C.app.won, { n: nf(x.value, 1) });
}

// The tiles that say so when they show no daily change (row 53): 국고채 3년 (macro.json's curve: now and a year ago only, no daily
// series: always) and 원/달러 (only on a day fxHist cannot give its change: stocklist.marketTiles change null).
const NO_DAY = new Set(["kr3y", "usdkrw"]);
const noDataShown = (x) => x.value == null && !!C.market.noData;

// One tile: name, value, today's change (the indices and 원/달러), its own date.
function Tile({ x }) {
  const change = (x.kind === "index" || x.kind === "fx") && x.change != null && x.value != null ? x.change : null;
  const noDay = x.value != null && change == null && NO_DAY.has(x.id) && !!C.market.noDay;
  return (
    <div data-ui-v2="market-tile" data-id={x.id} data-has-value={x.value != null ? "1" : "0"}
      style={{ background: COLOR.page, borderRadius: RADIUS.md, padding: `${SPACE(3)}px ${SPACE(3)}px`, minWidth: 0 }}>
      <div style={tx(SIZE.xs, WEIGHT.bold, COLOR.text2)}>{C.market[x.id]}</div>
      <div data-ui-v2="tile-value" style={tx(SIZE.h3, WEIGHT.heavy, COLOR.ink, { marginTop: SPACE(1), whiteSpace: "nowrap" })}>{valueText(x)}</div>
      {noDataShown(x) && <div data-ui-v2="tile-no-data" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { wordBreak: "keep-all" })}>{C.market.noData}</div>}
      <div style={{ display: "flex", flexWrap: "wrap", columnGap: SPACE(2), alignItems: "baseline" }}>
        {change != null && <span data-ui-v2="tile-change" style={tx(SIZE.xs, WEIGHT.bold, change < 0 ? COLOR.down : change > 0 ? COLOR.upOnPage : COLOR.text2)}>{signedPct(change)}</span>}
        {noDay && <span data-ui-v2="tile-no-day" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2, { wordBreak: "keep-all" })}>{C.market.noDay}</span>}
        {x.date && <span data-ui-v2="tile-date" style={tx(SIZE.xs, WEIGHT.regular, COLOR.text2)}>{fill(C.app.asOf, { md: mdText(x.date) })}</span>}
      </div>
    </div>
  );
}

// cols: tiles per row (2 by default: the phone, and 시장's left column on PC).
export function MarketTiles({ load, cols = 2 }) {
  const tiles = marketTiles(load);
  useEffect(() => {
    for (const x of tiles) if (x.why && load.status === "ok") warnOnce(`[v2] market tile ${x.id}: ${x.value == null ? "no value" : "no change"} (${x.why})`);
  });
  // #242's rule for the general "–" line: only while a "–" tile says nothing of its own
  const dash = C.co.fit && C.co.fit.dash && tiles.some((x) => x.value == null && !noDataShown(x));
  return (
    <>
      <div data-ui-v2="market-tiles" data-cols={cols} style={{ display: "grid", gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))`, gap: SPACE(2) }}>
        {tiles.map((x) => <Tile key={x.id} x={x} />)}
      </div>
      {dash && <Note data-ui-v2="market-dash">{C.co.fit.dash}</Note>}
    </>
  );
}

// A button into the old app: icon chip, label, chevron.
function OldLink({ href, icon, label, id, first }) {
  return (
    <a data-ui-v2="old-screen" data-id={id} href={href}
      style={{ ...tap, display: "flex", alignItems: "center", gap: SPACE(3), minHeight: TOUCH + SPACE(3), borderTop: first ? "none" : `1px solid ${COLOR.line}`, textDecoration: "none" }}>
      <IconChip name={icon} size={36} />
      <span style={tx(SIZE.body, WEIGHT.bold, COLOR.ink, { flex: 1, minWidth: 0 })}>{label}</span>
      <Icon name="chevronRight" size={20} tone="off" />
    </a>
  );
}

export function Market({ load, pad }) {
  const { preview } = useMode();
  const { wide } = useLayout();
  const ok = load.status === "ok";
  return (
    <Page pad={pad} cols={2}>
      <AppBar />
      <ScreenTitle>{C.app.tabs.market}</ScreenTitle>
      {ok && <DateLine date={load.data.pxDate} fresh={load.fresh} />}
      {load.status === "fail" && <LoadFail />}
      {ok && !load.macro && <LoadFail picture={false} />}
      <Cols main={ok && <Card data-ui-v2="market-tiles-card"><MarketTiles load={load} cols={wide && preview ? 4 : 2} /></Card>}
        side={!preview && (
          <Card data-ui-v2="market-more" style={{ paddingTop: SPACE(2), paddingBottom: SPACE(2) }}>
            {C.market.oldNote && <Note style={{ marginBottom: SPACE(2) }}>{C.market.oldNote}</Note>}
            <OldLink id="macro" href={OLD_LINKS.macro} icon="percent" label={C.market.macro} first />
            <OldLink id="disc" href={OLD_LINKS.disc} icon="file-text" label={C.market.disc} />
          </Card>
        )} />
      <Footer />
    </Page>
  );
}
