// ================= 데이터 파일 읽기 (v17.5) =================
// 여섯 군데(첫 화면 검색 · 포트폴리오 · 기업분석 · 기업분석의 공시 · 공시·수급 · 금리·원자재)가 모두 이걸 써요.
// 실패하면 { ok:false } 를 돌려주고, 화면은 '불러오지 못했어요'를 보여줘요.
// 빈 결과나 내장 예시 데이터를 실제 시세처럼 보여주지 않기 위해서예요.

import { pxBad, spNo, fundRow, pxAdj, pxAdjMarked, pxAdjHeld, pxAdjReadable, pxAdjHold, perShortHold, krPerEnds } from "./repair.js";   // 2026-11-14: 과거 주가 기록 오류 표시 (mergeStocks) · 2026-11-27: 공시로 확인하지 못한 분할 (spNo) · ETF · 펀드의 PBR

// JSON 에 NaN·Infinity 가 끼면 브라우저는 파일 전체를 거부해요. 따옴표 밖에 있는 것만 null 로 고쳐요
// (미국 기업 설명 글에는 'NaN' 같은 낱말이 들어갈 수 있어서 따옴표 안은 건드리지 않아요).
export function repairJsonText(s) {
  const parts = [];
  let last = 0, n = 0, inStr = false;
  for (let i = 0; i < s.length; i++) {
    const ch = s.charCodeAt(i);
    if (inStr) {
      if (ch === 92) { i++; continue; }          // \ 다음 글자는 건너뜀
      if (ch === 34) inStr = false;              // "
      continue;
    }
    if (ch === 34) { inStr = true; continue; }
    let len = 0;
    if (ch === 78 && s.startsWith("NaN", i)) len = 3;
    else if (ch === 73 && s.startsWith("Infinity", i)) len = 8;
    else if (ch === 45 && s.startsWith("-Infinity", i)) len = 9;
    if (len) {
      parts.push(s.slice(last, i), "null");
      i += len - 1; last = i + 1; n++;
    }
  }
  parts.push(s.slice(last));
  return { text: parts.join(""), n };
}

function gcEvent(name) {
  try { window.goatcounter && window.goatcounter.count({ path: "evt-" + name, title: name, event: true }); } catch (e) {}
}

// opts.signal (2026-11-08, 2.0 only): an AbortSignal that stops the request (2.0 load.js refetchNewer: a fetch made when a
// page comes back into view gives up after a while instead of hanging). Without it the request is exactly as before.
export async function loadJson(path, check, opts) {
  try {
    const r = await fetch(path, opts && opts.signal ? { cache: "no-store", signal: opts.signal } : { cache: "no-store" });
    if (!r.ok) return { ok: false, data: null, error: "HTTP " + r.status };
    const raw = await r.text();
    let data;
    try {
      data = JSON.parse(raw);
    } catch (e) {
      const fixed = repairJsonText(raw);
      if (!fixed.n) throw e;
      data = JSON.parse(fixed.text);
      console.warn("[뱁새] " + path + ": NaN·Infinity " + fixed.n + "개를 null 로 고쳐서 읽었어요");
      gcEvent("data-repair");
    }
    if (check && !check(data)) return { ok: false, data: null, error: "형식이 예상과 달라요" };
    return { ok: true, data, error: null };
  } catch (e) {
    return { ok: false, data: null, error: String((e && e.message) || e) };
  }
}

// ---- 날짜 (화면에는 실행일이 아니라 내용의 날짜를 보여줘요) ----
export const STALE_DAYS = 4;   // 발행(publishedAt) 뒤 이만큼 지나면 '갱신이 멈췄어요'. 주말·연휴에는 조용해요.
const MON_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function mdOf(iso, lang) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || ""));
  if (!m) return null;
  const mo = Number(m[2]), d = Number(m[3]);
  return lang === "en" ? MON_EN[mo - 1] + " " + d : mo + "월 " + d + "일";
}

export function daysSince(ts, now) {
  const t = Date.parse(ts || "");
  if (isNaN(t)) return null;
  return Math.floor(((now == null ? Date.now() : now) - t) / 86400000);
}

// v19.1c (Jack, 2026-11-07): data.json 의 staleAfter = 다음 발행이 와 있어야 하는 시각 (한국 시간 ISO, 예정일의 마지막 정해진
// 실행 + 2시간 · 주말·휴장일은 파이프라인이 이미 셌어요). 시각과 시간대가 다 적힌 값만 읽어요 ("2026-11-12" 같은 날짜만 있는 값은
// 브라우저가 UTC 자정으로 읽어서 받지 않아요). 못 읽으면 null → 예전 규칙(STALE_DAYS)만 써요.
const STALE_AT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})$/;
export function staleAfterTime(v) {
  if (typeof v !== "string" || !STALE_AT.test(v)) return null;
  const t = Date.parse(v);
  return Number.isFinite(t) ? t : null;
}

// 한국 날짜(YYYY-MM-DD) — 기기의 시간대와 상관없이 (한국은 서머타임이 없어서 +9시간이면 돼요). 날짜 사이의 날 수도 한국 달력으로.
const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;
export const kstDate = (t) => new Date(t + 9 * 3600000).toISOString().slice(0, 10);
const dayNo = (iso) => Date.UTC(Number(iso.slice(0, 4)), Number(iso.slice(5, 7)) - 1, Number(iso.slice(8, 10))) / 86400000;
export const kstDaysBetween = (fromIso, toIso) => Math.round(dayNo(toIso) - dayNo(fromIso));

// { md: "10월 30일", stale: bool, days } — 표시 문구는 detail.jsx 의 DateBadge 와 2.0 의 DateLine 이 만들어요.
// stale: staleAfter 가 지났거나(v19.1c), 발행 뒤 STALE_DAYS 일이 지났을 때. 4일 규칙은 staleAfter 가 있어도 그대로 둬요
// (Jack 확인, 2026-11-07): staleAfter 가 잘못 먼 날로 적혀도 경고가 예전보다 늦게 뜨는 일은 없어요.
// days = 경고 문구의 n. staleAfter 가 지났고 nextPub(발행 예정일, YYYY-MM-DD)이 있으면 그 예정일 아침부터 센 날 (Jack, 2026-11-07):
// n = 예정일부터 오늘까지 한국 달력의 날 수 + 1 (예정일 = 1일째 · 최소 1) — 이때 due: true 가 붙어요. 토요일 발행을 화요일에 놓치면
// 화요일 16:48 에 n = 1 ('갱신이 늦어지고 있어요'), 수요일에 2. 그 밖에는(예전 파일 · nextPub 없음 · 4일 규칙만 걸림) 지금처럼
// 발행 뒤 지난 날 수 (내림). 문구는 staleWordsLate 를 봐요.
// 날 수는 줄지 않아요: 4일 규칙의 경고가 staleAfter 보다 먼저 떴으면(긴 연휴처럼 예정일이 먼 때, backstopFirst) staleAfter 가 지난
// 뒤에도 두 셈 중 큰 쪽을 써요. '6일째 갱신이 멈췄어요'가 '갱신이 늦어지고 있어요'로 되돌아가는 일은 없어요. staleAfter 가 먼저
// 지났으면 예정일부터 센 날 그대로예요 (토요일 발행을 놓치면 목요일에 3, 그 아침 4일 규칙이 걸려도).
export function freshness(contentDate, publishedAt, lang, now, staleAfter, nextPub) {
  const t = now == null ? Date.now() : now;
  const sincePub = daysSince(publishedAt, t);
  const at = staleAfterTime(staleAfter);
  const late = at != null && t > at;
  const stale = late || (sincePub != null && sincePub > STALE_DAYS);
  if (late && typeof nextPub === "string" && ISO_DATE.test(nextPub)) {
    const fromDue = Math.max(1, kstDaysBetween(nextPub, kstDate(t)) + 1);
    const keep = backstopFirst(publishedAt, staleAfter) && sincePub != null;
    return { md: mdOf(contentDate, lang), days: keep ? Math.max(fromDue, sincePub) : fromDue, stale, due: true };
  }
  return { md: mdOf(contentDate, lang), days: sincePub, stale };
}

// 4일 규칙의 경고(발행 뒤 STALE_DAYS 일 넘게)가 staleAfter 가 지나기 전에 이미 떴는지: 발행 시각 + (STALE_DAYS + 1)일 ≤ staleAfter.
// 그랬다면 화면은 그때부터 발행 뒤 날 수를 보여 왔으니, staleAfter 뒤에도 그 날 수보다 작은 n 으로 바꾸지 않아요 (freshness ·
// 2.0 홈 띠 rules.js dayState). 둘 중 하나라도 읽을 수 없으면 false.
export function backstopFirst(publishedAt, staleAfter) {
  const p = Date.parse(publishedAt || "");
  const at = staleAfterTime(staleAfter);
  return Number.isFinite(p) && at != null && p + (STALE_DAYS + 1) * 86400000 <= at;
}

// v19.1c: 늦음 판단에 쓰는 data.json 의 두 칸을 읽을 수 없을 때 크게 남겨요 (조용한 대체 없음). 돌려줌: 남긴 경고 수.
// staleAfter 가 없거나 못 읽으면 발행 뒤 4일 규칙만 쓰고, staleAfter 는 읽는데 nextPub 이 없거나 날짜가 아니면 n 을 발행 뒤 날 수로 세요.
export function warnStaleFields(j, where) {
  const sa = j && j.staleAfter, np = j && j.nextPub;
  if (sa == null) { console.warn("[뱁새] " + where + ": data.json 에 staleAfter 가 없어요 · 늦음 경고는 발행 뒤 " + STALE_DAYS + "일 규칙만 써요"); return 1; }
  if (staleAfterTime(sa) == null) {
    console.warn("[뱁새] " + where + ": data.json 의 staleAfter " + JSON.stringify(sa) + " 를 읽을 수 없어요 · 늦음 경고는 발행 뒤 " + STALE_DAYS + "일 규칙만 써요");
    return 1;
  }
  if (!(typeof np === "string" && ISO_DATE.test(np))) {
    console.warn("[뱁새] " + where + ": data.json 의 nextPub " + (np == null ? "이 없어요" : JSON.stringify(np) + " 이 날짜가 아니에요")
      + " · staleAfter 가 지나면 늦음 경고의 n 은 예정일이 아니라 발행 뒤 날 수로 세요");
    return 1;
  }
  return 0;
}

// v19.1c: 예전 뱁새의 기업분석 · 첫 화면 성적표는 corp.json 의 날짜를 보여요. corp.json 에는 staleAfter · nextPub 이 없어서, data.json
// 과 같은 발행(publishedAt 이 같은 시각)일 때만 data.json 의 것을 빌려 써요. 다른 발행이면 예전 4일 규칙 (console 에 남겨요).
// data.json 의 발행 정보는 한 번 받아 두고, corp.json 이 다른 발행이면 다시 받아요 (포트폴리오가 받은 data.json 도 같이 써요).
let DATA_PUB = null, DATA_PUB_PENDING = null;
// perEnds (Jack 2026-12-30, 답 5a): 사업보고서 기간 끝 기록 (repair.js krPerEnds · divCheck.per.ends) — 줄 5 가 그 회사의 결산월을 확인해요.
// corp.json 과 같은 발행일 때만 쓰여요 (periodEndsFor).
const pubOf = (j) => ({ publishedAt: (j && j.publishedAt) || null, staleAfter: j && j.staleAfter != null ? j.staleAfter : null,
  nextPub: j && j.nextPub != null ? j.nextPub : null, aged: ownAgedOf(j), perEnds: krPerEnds(j) });   // aged (2026-11-20): 기업분석의 '잠시 빼 두었어요' 줄
export function samePublish(a, b) {
  const x = Date.parse(a || ""), y = Date.parse(b || "");
  return Number.isFinite(x) && x === y;
}
export function rememberDataPublish(j) { DATA_PUB = pubOf(j); }
export async function loadDataPublishFor(corpPublishedAt) {
  if (DATA_PUB && samePublish(DATA_PUB.publishedAt, corpPublishedAt)) return DATA_PUB;
  if (!DATA_PUB_PENDING) {
    DATA_PUB_PENDING = loadJson("./data.json", (j) => !!j && typeof j === "object" && !Array.isArray(j)).then((r) => {
      DATA_PUB_PENDING = null;
      if (!r.ok) {
        console.warn("[뱁새] data.json: " + r.error + " · 기업분석 · 첫 화면 성적표의 늦음 경고는 발행 뒤 " + STALE_DAYS + "일 규칙만 써요");
        return null;
      }
      warnStaleFields(r.data, "기업분석 · 첫 화면 성적표");
      DATA_PUB = pubOf(r.data);
      return DATA_PUB;
    });
  }
  return DATA_PUB_PENDING;
}
// corp.json 의 날짜 표시(DateBadge)에 넘길 staleAfter · nextPub. pub: loadDataPublishFor 의 결과 (null 이면 받는 중이거나 못 받음 ·
// 못 받은 건 그쪽에서 남겨요). 같은 발행이 아니면 null 둘 (4일 규칙)이고 그 이유를 남겨요.
export function corpStaleArgs(corpPublishedAt, pub, where) {
  const none = { staleAfter: null, nextPub: null };
  if (!pub) return none;
  if (!samePublish(corpPublishedAt, pub.publishedAt)) {
    console.warn("[뱁새] " + where + ": corp.json(" + corpPublishedAt + ")과 data.json(" + pub.publishedAt + ")의 발행이 달라 늦음 경고는 발행 뒤 "
      + STALE_DAYS + "일 규칙만 써요");
    return none;
  }
  return { staleAfter: pub.staleAfter, nextPub: pub.nextPub };
}

// 줄 5 (Jack 2026-12-30, 답 5a): corp.json 화면이 쓰는 사업보고서 기간 끝 기록 (repair.js krPerEnds 의 map) — data.json 과 같은 발행일 때만.
// pub: loadDataPublishFor 의 결과 (null: 받는 중이거나 못 받음 → 줄 없음). 쓸 수 없으면 null 이고 그 까닭을 화면마다 한 번 남겨요.
const PER_WARNED = new Set();
const PER_WHY_KO = { none: "data.json 에 divCheck.per 기록이 없어요", notReady: "data.json 의 divCheck.per 가 아직 다 읽히지 않았어요 (ready 아님)",
  shape: "data.json 의 divCheck.per.ends 를 읽을 수 없어요", publish: "corp.json 과 data.json 의 발행이 달라요" };
export function periodEndsFor(corpPublishedAt, pub, where) {
  if (!pub) return null;
  const r = samePublish(corpPublishedAt, pub.publishedAt) ? pub.perEnds || { map: null, why: "none" } : { map: null, why: "publish" };
  if (!r.map && !PER_WARNED.has(where + r.why)) {
    PER_WARNED.add(where + r.why);
    console.warn("[뱁새] " + where + ": 줄 5 (PER · EPS · ROE · PBR 의 기간) 를 보이지 않아요 · " + (PER_WHY_KO[r.why] || r.why));
  }
  return r.map;
}

// v19.1c: 열어 둔 화면이 '늦음'을 놓치지 않게 다시 볼 시각 (데이터를 다시 받지는 않아요). 아침에 열어 둔 앱도 staleAfter(예정일 16:47)가
// 지나면 경고가 떠야 해요. → 지금부터 freshness 가 바뀔 수 있는 가장 이른 때까지 남은 ms: staleAfter 바로 뒤, 각 발행 시각
// (publishedAts) 에서 날 수가 하나 느는 때 (4일 규칙 · 예전 n), 그리고 staleAfter 가 있으면 다음 한국 자정 (예정일부터 센 n).
// 1초 여유를 두고, 길어도 FRESH_RECHECK_MAX_MS (1시간) 마다 다시 봐요.
// 읽을 수 있는 시각이 하나도 없으면 null (그때는 화면이 다시 보일 때만 다시 봐요).
const DAY_MS = 86400000;
export const FRESH_RECHECK_MAX_MS = 3600000;
export function nextFreshChange(now, publishedAts, staleAfter) {
  const t = now == null ? Date.now() : now;
  const at = [];
  const due = staleAfterTime(staleAfter);
  if (due != null && due >= t) at.push(due + 1000);
  if (due != null) at.push(Date.parse(kstDate(t) + "T00:00:00+09:00") + DAY_MS + 1000);
  for (const p of publishedAts || []) {
    const pt = Date.parse(p || "");
    if (Number.isFinite(pt)) at.push(pt + (Math.floor((t - pt) / DAY_MS) + 1) * DAY_MS + 1000);
  }
  if (!at.length) return null;
  return Math.max(1000, Math.min(FRESH_RECHECK_MAX_MS, Math.min(...at) - t));
}

// 멈춤 문구 (Jack, 2026-11-07 디자인 채팅): n ≤ 1 (예정일 당일, 또는 예전 셈으로 발행 뒤 하루 이내)은 '갱신이 늦어지고 있어요',
// 2부터는 예전 그대로 '{n}일째 갱신이 멈췄어요'. n 을 모르면(발행 시각을 읽을 수 없음) 날 수를 말할 수 없어서 '늦어지고 있어요'.
export const STALE_LATE_MAX_DAYS = 1;
export const staleWordsLate = (days) => days == null || days <= STALE_LATE_MAX_DAYS;

// ---- 미국 종목의 자기 가격 날짜 (v19.1c, Jack 2026-11-07) ----
// data.json 의 미국 종목 pxd = 그 종목의 마지막 종가 날짜. 미국 기준일(usPxDate)의 봉이 없는 종목에만 있고, 그때 d1 은 없어요.
// 가격은 숨기지 않고 그 날짜를 보여 주며, 그 종목이 들어간 목록·합계에는 짧은 안내를 붙여요. 시장 구분(cls)이 아니라 pxd 가
// 있는지로만 봐요 (379800 KODEX 미국S&P500 은 cls 가 us 지만 한국거래소 가격이에요).
// ownCloseDate: 읽을 수 있는 날짜(YYYY-MM-DD)이고 기준일과 다를 때만 그 날짜, 아니면 null.
const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;
export function ownCloseDate(s, marketDate) {
  const d = s && s.pxd;
  return typeof d === "string" && ISO_DAY.test(d) && d !== marketDate ? d : null;
}
// 화면에 나온 종목들 → [{ date, ts }]: 날짜마다 한 묶음, 새 날짜 먼저, 묶음 안은 화면 순서, 같은 종목은 한 번만. 오늘 데이터에
// 없는 종목(null)이나 자기 날짜가 없는 종목은 빠져요. 이름은 티커(t).
// 2026-11-19 (Jack): 국내 종목도 pxd 를 가질 수 있어요 — 2차 출처 날에 오늘 종가를 두 출처로 확인하지 못해 마지막 확인 종가로 실은 종목
// (data.json pxSrc.own). 그 종목은 따로 묶어요: { date, ts, kr: true, names } (names = 한글 이름 nk · 화면이 Jack 의 줄 "오늘 종가를 확인하지
// 못해서 {date} 종가를 보여 드려요." 를 덧붙여요). 미국 종목의 묶음은 예전 그대로 { date, ts } 예요. 같은 날짜면 미국 묶음이 먼저.
// marketDate: 기준일 하나 (예전처럼 · 모든 종목을 그 날짜와 비교) 또는 { kr, us } (종목마다 자기 시장의 기준일 — 국내 pxDate · 미국 usPxDate).
// 2026-11-20 (Jack: "Also: US stocks carry like Korean ones. A US stock with no close from Yahoo carries its last confirmed close with
// its own date and the same line."): 미국 종목도 야후 종가가 없으면 지난 발행본의 마지막 확인 종가로 실어요 (data.json pxc: true · usSrc.own).
// 그 종목도 국내 마지막 확인 종가와 같은 묶음 ({ kr: true } — 이름은 예전 그대로 · '마지막 확인 종가 · Jack 의 줄'이라는 뜻)에 들어가요.
// names = 티커 (미국 종목의 안내 문장처럼). pxc 없는 미국 pxd (야후의 마지막 봉 날짜 · 거래 정지)는 예전 그대로 { date, ts } 묶음.
const krOwnOf = (s) => !!s && s.cls === "kr";
export const ownCarried = (s) => !!s && s.pxd != null && (s.cls === "kr" || (s.cls === "us" && s.pxc === true));
const marketOf = (marketDate, s) => (marketDate && typeof marketDate === "object" ? (krOwnOf(s) ? marketDate.kr : marketDate.us) : marketDate);
// 2026-11-20 (Jack: "After 5 trading days, show "며칠째 종가를 확인하지 못해서 이 종목은 잠시 빼 두었어요." instead of "데이터를 찾지
// 못했어요""): the Korean stocks the pipeline left out because their last confirmed close is past the age limit (data.json
// pxSrc.own.aged: [{ t, nk, pxd }], fetch_data.kr_own_aged). -> Map t -> { nk, pxd } (empty for files without it). A record
// that cannot be read is said in the console once and read as empty (those stocks then read as not in the data, as before).
// 2026-11-20 (Jack, US carry): the US stocks left out the same way (data.json usSrc.own.aged, fetch_data.us_own_aged) are in the
// same Map (tickers and Korean codes never collide).
const AGED_SAID = new Set();
function agedList(j, key) {
  const src = j && j[key] && typeof j[key] === "object" ? j[key] : null;
  const own = src && typeof src.own === "object" ? src.own : null;
  const a = own ? own.aged : undefined;
  if (a === undefined || a === null) return [];
  const ok = Array.isArray(a) && a.every((x) => x && typeof x === "object" && typeof x.t === "string" && x.t);
  if (!ok) {
    if (!AGED_SAID.has(key)) { AGED_SAID.add(key); console.warn(`[뱁새] data.json ${key}.own.aged 를 읽을 수 없어요 — 그 종목들은 예전처럼 '데이터에 없음'으로 보여요`); }
    return [];
  }
  return a;
}
export function ownAgedOf(j) {
  const a = [...agedList(j, "pxSrc"), ...agedList(j, "usSrc")];
  if (!a.length) return new Map();
  const have = new Set(Array.isArray(j.stocks) ? j.stocks.map((s) => s && s.t) : []);
  return new Map(a.filter((x) => !have.has(x.t)).map((x) => [x.t, { nk: typeof x.nk === "string" ? x.nk : x.t, pxd: x.pxd || null }]));
}

// 2026-11-21 (Jack, answer 6, verbatim: "Yes, with a cap. If more than about half of US stocks would carry, the US side shows one
// line: "미국 종목은 오늘 종가를 확인하지 못해서 {date} 종가를 보여 드려요." Set the exact cap from history."): the cap is more than half
// of the US stocks in the file (history: a partial Yahoo gap left about 200 of 800 without a close, 11-20 03:59 and 04:19 UTC; a full
// blank 799 of 800, 11-20 01:11 UTC, and 11-07). Above it, market-wide lists name no US carried stock; their group is { usWide: true }
// and the screens show the market-wide line (format.js ownCloseParts · detail.jsx ownCloseLines). Company pages keep the per-stock line.
// setOwnCarryWide(data) is called where data.json is loaded (2.0 load.js resolveLoad and keepGlobals, so a later publish held off
// screen never changes it · old app detail.jsx); before that (tests, preview) it is off.
// Market-wide lists only (2026-11-21, review of Jack's answers 6 and 8): opts.compact — ranking, finder, pick, the build preview,
// search results, the old app's 종목 고르기 (Korean and, since 2026-11-22 (Jack), English screens). There the name lines stop at five
// names + '외 {n}종목' / "and {n} more" (group.cut) and, above the cap, the US carries are the market-wide group. Lists of the user's
// own stocks (holdings, plans, records, the watch list) leave it off: they name every carried stock in the existing line, grouped as before.
export const US_CARRY_WIDE = 0.5;
let US_WIDE = false;
export function usCarryCounts(j) {
  const us = (j && Array.isArray(j.stocks) ? j.stocks : []).filter((s) => s && s.cls === "us" && !s.fund);
  return { carried: us.filter((s) => s.pxc === true && s.pxd != null).length, total: us.length };
}
export function setOwnCarryWide(j) {
  const { carried, total } = usCarryCounts(j);
  US_WIDE = total > 0 && carried > total * US_CARRY_WIDE;
  return US_WIDE;
}
export const ownCarryWide = () => US_WIDE;
export function ownCloseGroups(stocks, marketDate, opts) {
  const compact = !!(opts && opts.compact);
  const by = new Map(), seen = new Set();
  for (const s of stocks || []) {
    if (!s || s.t == null || s.t === "") continue;
    const t = String(s.t);
    const d = ownCloseDate(s, marketOf(marketDate, s));
    if (!d || seen.has(t)) continue;
    seen.add(t);
    const kr = ownCarried(s), wide = kr && compact && US_WIDE && s.cls === "us";
    const key = (wide ? "uw " : kr ? "kr " : "us ") + d;
    if (!by.has(key)) by.set(key, wide ? { date: d, ts: [], kr: true, names: [], usWide: true } : kr ? { date: d, ts: [], kr: true, names: [], ...(compact ? { cut: true } : {}) } : { date: d, ts: [] });
    const g = by.get(key);
    g.ts.push(t);
    if (kr) g.names.push(String(krOwnOf(s) ? s.nk || t : t));   // 미국 마지막 확인 종가 (2026-11-20): 티커
  }
  const rank = (g) => (g.usWide ? 2 : g.kr ? 1 : 0);              // 같은 날짜: 예전 미국 문장 · 이름 줄 · 미국 전체 줄
  return [...by.values()].sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : rank(a) - rank(b)));
}
// 그 종목 가격의 날짜: pxd 가 없으면 기준일(marketDate), 읽을 수 있는 pxd 면 그 날짜, pxd 가 기준일과 같으면 기준일, 읽을 수 없는
// pxd 면 null (기준일이 아닌 건 아는데 언제인지 몰라요: 틀린 날짜를 보이느니 날짜를 빼요).
export function stockPriceDate(s, marketDate) {
  const md = typeof marketDate === "string" && ISO_DAY.test(marketDate) ? marketDate : null;
  if (!s || s.pxd == null) return md;
  return ownCloseDate(s, marketDate) || (s.pxd === marketDate ? md : null);
}
// 불러올 때 남기는 기록: 자기 날짜가 있는 종목(own: [[t, 날짜]]) · pxd 가 기준일과 같은 종목(same: [t], 가격은 기준일 것이라 그대로) ·
// pxd 를 읽을 수 없는 종목(bad: [t] — 날짜를 말할 수 없어서 화면에 날짜 없이, 오늘 변화도 없이 나가요. 관문이 막는 경우라 여기 오면
// 크게 알려요).
export function ownCloseReport(stocks, marketDate) {
  const own = [], same = [], bad = [];
  for (const s of stocks || []) {
    if (!s || s.pxd == null) continue;
    const d = ownCloseDate(s, marketDate);
    if (d) own.push([String(s.t), d]);
    else if (s.pxd === marketDate) same.push(String(s.t));
    else bad.push(String(s.t));
  }
  return { own, same, bad };
}

// ---- 고친 과거 주가 (#224 리뷰 B1, 2026-12-08 · src/repair.js pxAdjHold) ----
// 예전 뱁새에서 그 줄을 말하는 곳은 기업분석 · 기업 비교 (corp.jsx · corp.json) 와 종목 고르기에서 펼친 종목 (한국어 화면 · detail.jsx StockRow) 뿐이에요.
// 그 밖의 곳 (시장 지도 · 조건 검색 · 첫 화면 기업 카드 · 접힌 종목 줄 · 내 포트폴리오 진단 · 영어 화면) 은 그 종목을 pxBad 였을 때처럼 읽어요: 고친 칸은 '–'.
// 합친 줄에 두는 값 (줄을 말할 수 있을 때만 · 한국 종목): 합친 줄이 갖는 칸만 (52주는 x.lo · x.hi 자리).
const PX_ADJ_ROW = ["beta", "vol", "al", "sh", "mdd", "hit", "mom", "mz", "lo", "hi"];
// L: data.json 의 그 종목 (pxAdjHold 를 지났으면 값은 L.pxAdjV 에) → { held: 비울 칸 Set, v: 펼친 종목이 다시 읽을 값 또는 null }
function pxAdjOf(L) {
  if (!pxAdjMarked(L)) return { held: new Set(), v: null };
  const held = new Set(pxAdjHeld(L));
  const src = { ...(L.pxAdjV && typeof L.pxAdjV === "object" ? L.pxAdjV : {}), ...Object.fromEntries([...held].filter((k) => L[k] != null).map((k) => [k, L[k]])) };
  const v = pxAdjReadable(L) ? Object.fromEntries(PX_ADJ_ROW.filter((k) => held.has(k) && src[k] != null).map((k) => [k, src[k]])) : {};
  return { held, v: Object.keys(v).length ? v : null };
}
// 종목 고르기에서 펼친 한국어 화면의 종목: 고친 값을 다시 넣은 줄 (같은 줄에는 늘 같은 것). 값이 없으면 그 줄 그대로.
// #224 리뷰 2차: 비어 있는 칸에만 다시 넣어요 — '데이터 수정' 칸에 사용자가 넣은 값 (detail.jsx updateStock 이 그 줄에 써요) 을 덮지 않아요.
const pxAdjRowMemo = new WeakMap();
export function pxAdjRowFull(s) {
  if (!s || typeof s !== "object" || !s.pxAdjV || typeof s.pxAdjV !== "object") return s;
  let f = pxAdjRowMemo.get(s);
  if (!f) {
    const { lo, hi, ...top } = s.pxAdjV;
    const x = s.x || {};
    const back = Object.fromEntries(Object.entries(top).filter(([k, v]) => v != null && s[k] == null));
    f = { ...s, ...back, x: { ...x, ...(lo != null && x.lo == null ? { lo } : {}), ...(hi != null && x.hi == null ? { hi } : {}) } };
    pxAdjRowMemo.set(s, f);
  }
  return f;
}
// corp.json 을 받은 곳마다 한 번 (기업분석 화면 · loadCorpOnce): 고친 칸을 빼 두고 (줄을 말할 수 있는 한국 회사만 pxAdjV 에) 콘솔에 수를 남겨요.
// 기업분석 · 기업 비교는 그 회사를 repair.js pxAdjFull 로 다시 읽어요.
export function corpPxAdjHold(d, where) {
  if (!d || !Array.isArray(d.companies)) return [];
  const h = pxAdjHold(d.companies, (c, m) => pxAdjReadable(m) && (c.cls == null || c.cls === "kr"));
  if (h.held.length) {
    console.warn("[뱁새] 고친 과거 주가로 만든 숫자가 있는 회사 " + h.held.length + "곳 (corp.json pxAdj · " + where + "): 기업분석 · 기업 비교에서만 그 줄과 함께 "
      + "보이고 (" + h.kept.length + "곳) 다른 곳은 예전처럼 비워요: " + h.held.slice(0, 30).join(", "));
  }
  return h.held;
}

// 2026-12-30 (Jack 답 4 · 줄 4c): 줄 4c 전에 발행한 corp.json (줄 4a 때 · #307) 은 짧은 회계기간 회사 (perShort) 의 영업이익 · 순이익 · EV/EBITDA ·
// EV/매출 · P/CF · 지배주주 순이익 · DCF 시작값을 아직 담고 있어요. 받은 곳마다 한 번 다음 발행처럼 비우고 (repair.js perShortHold) 콘솔에 수를 남겨요.
export function corpPerShortHold(d, where) {
  if (!d || !Array.isArray(d.companies)) return [];
  const held = perShortHold(d.companies);
  if (held.length) {
    console.warn("[뱁새] 짧은 회계기간 회사 " + held.length + "곳 (corp.json perShort · " + where + "): 줄 4c 전에 발행한 파일이라 매출 · 이익과 그 숫자로 "
      + "계산하는 지표를 다음 발행처럼 비워요: " + held.slice(0, 30).join(", "));
  }
  return held;
}

// ---- 오늘 데이터(data.json)와 앱 내장 목록 합치기 ----
// 금현물을 KRX 에서 못 받아 국제 금값으로 환산했을 때: KRX 가격처럼 보이지 않게 이름부터 바꿔요
export const EST_NAME = { ko: "금현물 · 국제 금값 환산", en: "Gold · converted from world price" };
// #300 (2026-12-29): a US company with no debt has data.json debt 0 (차입금 비율 0%). The old app labels that figure 부채비율, which in
// Korean means total liabilities ÷ equity and is never 0 for these companies, so the old app keeps "–" for them, as before #300.
const oldDebt = (cls, d) => (cls === "us" && d === 0 ? null : d);
// 2026-12-30 (Jack, 12-30 answer 1: "the old app's 45 pages"): a US company share whose latest-quarter common equity (data.json qeq) is a
// finite number below 0 and whose Yahoo PBR is not above 0: the daily run's rule for blanking its ROE and PBR (validate_data.us_neg_eq_of).
// The merged row carries only the mark (negEq), not qeq; fixnote.jsx NegEqLine shows the line where both are blank.
export const usNegEqLive = (L) => !!L && L.cls === "us" && !fundRow(L) && typeof L.qeq === "number" && Number.isFinite(L.qeq) && L.qeq < 0
  && !(typeof L.pbr === "number" && Number.isFinite(L.pbr) && L.pbr > 0);

export function mergeStocks(base, live) {
  if (!live) return base.map((b) => ({ ...b, live: false }));
  // 미국 티커는 표기가 갈려요(BRK.B / BRK-B). 점·하이픈을 무시하고 맞춰봅니다.
  const norm = (x) => String(x || "").toUpperCase().replace(/[.\-]/g, "");
  const byT = Object.fromEntries(base.map((s) => [s.t, s]));
  const byNorm = {};
  base.forEach((s) => { byNorm[norm(s.t)] = s; });
  const out = [], skipped = [], fundOff = [];
  let noRiskN = 0;
  const keep = (x) => (x != null ? x : null);   // 빈 칸은 빈 칸으로 (0 으로 바꾸지 않음)
  // 2026-11-27 (Jack, answer 12: "Yes, hide them"): ETF · 펀드(etf 참 또는 fund · repair.js fundRow)의 PBR 과 그 PBR 로 매긴 가치 점수(vz)는
  // 싣지 않아요 (펀드에는 회사의 장부가가 없어요). 파이프라인이 비우고 (data.json fundPb), 그 전에 발행된 파일이면 여기서 빼요 (console 에 종목).
  // 합친 줄에는 fundNoBook 표시 — 미국 펀드면 종목 고르기 · 내 포트폴리오의 성향에 Jack 의 줄 (fixnote.jsx FundPbrLine · 한국어 화면만).
  live.forEach((L) => {
    const b = byT[L.t] || byNorm[norm(L.t)];
    const fund = fundRow(L);
    if (fund && (L.pbr != null || L.vz != null)) fundOff.push(L.t);
    if (b) {
      // v17.5: 오늘 데이터의 값만 써요. 빈 칸(적자라 PER 없음 등)은 '–'로 두고, 2025 내장 값을 섞지 않아요.
      // 베타·변동성은 계산에 꼭 필요해서 비었으면 내장 값을 쓰되, 그 종목은 '실시간 아님'으로 표시해요.
      // 2026-11-14 (Jack): 과거 주가 기록 오류로 비운 종목(pxBad · repair.js)은 내장 값도 쓰지 않아요 — 베타·변동성 없음(noRisk: '–', 위험 계산에서 빼요).
      // 그 종목의 비운 베타·변동성은 내장 값을 쓴 게 아니라서 '실시간 아님'(예시 가격 안내)이 되지 않아요 — 가격은 오늘 것이에요.
      const bad = pxBad(L);
      // 2026-11-27 (Jack, 답 11): 공시로 확인하지 못한 분할로 비운 종목(spNo)도 내장 값을 쓰지 않아요 — 베타·변동성 '–' (noRisk). 예전 뱁새에는 그 줄이
      // 없어요 ('–' 만 · Jack: 다른 줄처럼) · 표시도 옮기지 않아요 (과거 주가 기록 오류 줄이 나오지 않게)
      const sp = !bad && spNo(L);
      // #224 리뷰 B1 (2026-12-08): 고친 과거 주가 (pxAdj) 의 칸은 pxBad 처럼 — 그 줄을 말하지 않는 곳 (목록 · 위험 계산 · 영어 화면) 은 '–' 이고 내장
      // 값도 쓰지 않아요 (베타·변동성이면 noRisk · 실시간 아님이 아니에요). 그 값은 pxAdjV 에 두고 줄을 말하는 펼친 종목만 다시 읽어요 (pxAdjRowFull)
      const A = pxAdjOf(L);
      const g = (k) => (A.held.has(k) ? null : L[k]);
      const riskOff = bad || sp || A.held.has("beta") || A.held.has("vol");
      const partial = L.price == null || (!riskOff && (L.beta == null || L.vol == null));
      const v = (k) => (g(k) != null ? g(k) : null);
      out.push({ ...b, price: L.price != null ? L.price : b.price, beta: riskOff ? null : L.beta != null ? L.beta : b.beta,
        vol: riskOff ? null : L.vol != null ? L.vol : b.vol, ...(bad ? { noRisk: true, pxBad: L.pxBad, pxBadF: L.pxBadF } : riskOff ? { noRisk: true } : {}), per: v("per"), pbr: fund ? null : v("pbr"), dy: v("dy"), al: v("al"),
        sh: g("sh"), mdd: g("mdd"), hit: g("hit"), mom: g("mom"), cap: L.cap, val: L.val,
        pz: L.pz, vz: fund ? null : L.vz, mz: g("mz"), qz: L.qz, ...(fund ? { fundNoBook: true } : {}),
        x: { ...(b.x || {}), roe: v("roe"), debt: oldDebt(L.cls || b.cls, v("debt")), opm: v("opm"), g3: v("g3"), frn: v("frn"),
             mcap: v("cap"), lo: v("lo"), hi: v("hi"), g3Q: (L.cls || b.cls) === "us", g3Kr: (L.cls || b.cls) === "kr" },   // 미국 g3 = 최근 분기 · 1년 전 대비
        ...(L.est ? { nk: EST_NAME.ko, ne: EST_NAME.en, est: true } : {}),
        ...(L.pxd != null ? { pxd: L.pxd } : {}),   // v19.1c: 미국 종목의 자기 가격 날짜 (그 종목이 들어간 화면이 안내해요)
        ...(pxAdj(L) ? { pxAdj: L.pxAdj, pxAdjF: L.pxAdjF } : {}),   // 2026-12-08 (#182 켜는 PR): 고친 과거 주가 — 펼친 종목에 그 줄 (detail.jsx StockRow)
        ...(A.v && (L.cls || b.cls) === "kr" ? { pxAdjV: A.v } : {}),   // #224 리뷰 B1: 줄을 말하는 펼친 종목 (한국어 화면) 만 다시 읽는 값
        ...(L.pxc === true ? { pxc: true } : {}),   // 2026-11-20 (Jack): 야후 종가가 없어 마지막 확인 종가로 실은 미국 종목 (Jack 의 줄)
        ...(L.perShort === 1 ? { perShort: 1 } : {}),   // 2026-12-30 (Jack 답 4 · 줄 4c): 짧은 회계기간으로 비운 종목 — 펼친 종목에 그 줄 (detail.jsx StockRow)
        ...(usNegEqLive({ ...L, cls: L.cls || b.cls }) ? { negEq: true } : {}),   // 2026-12-30: 자본이 0 밑인 미국 회사 (fixnote.jsx NegEqLine)
        live: !L.est && !partial });
      delete byT[b.t]; delete byNorm[norm(b.t)];
    } else {
      // 내장 목록에 없는 종목 (v17.5 리뷰): 지어낸 기본값(베타 1 · 변동성 30 · PER 0 …)을 넣지 않아요.
      // · 가격이 없으면 담을 수 없어 목록에서 빼요 (크게 기록).
      // · 베타·변동성이 없으면 목록에는 두되(이미 담은 종목이 사라지지 않게) noRisk 로 표시해요.
      //   화면에는 β·σ 를 '–'로, 위험 계산에서는 빼요(그 비중은 위험 계산에서 현금처럼). 담고 있으면 배너로 알려요.
      // · PER·PBR·배당·알파·시총 같은 빈 칸은 0 이 아니라 비워 두고 화면에 '–'로 보여요.
      if (!(L.price > 0)) { skipped.push(L.t); return; }
      const A = pxAdjOf(L);                    // #224 리뷰 B1: 위와 같아요 (고친 과거 주가의 칸은 pxBad 처럼 '–')
      const g = (k) => (A.held.has(k) ? null : L[k]);
      const noRisk = g("beta") == null || g("vol") == null;
      if (noRisk) noRiskN += 1;
      out.push({ t: L.t, nk: L.nk || L.t, ne: L.ne || L.t, s: L.s || "index", cls: L.cls || "kr",
        ccy: L.ccy, fxu: !!L.fxu, price: L.price, beta: noRisk ? null : L.beta, vol: noRisk ? null : L.vol,
        ...(noRisk ? { noRisk: true } : {}),
        per: keep(L.per), pbr: fund ? null : keep(L.pbr), dy: keep(L.dy), al: keep(g("al")),
        cap: keep(L.cap), val: keep(L.val), sh: g("sh"), mdd: g("mdd"), hit: g("hit"), mom: g("mom"),
        pz: L.pz, vz: fund ? null : L.vz, mz: g("mz"), qz: L.qz, live: !L.est, auto: true, ...(fund ? { fundNoBook: true } : {}),
        ...(pxBad(L) ? { pxBad: L.pxBad, pxBadF: L.pxBadF } : {}),   // 2026-11-14: 과거 주가 기록 오류 — 펼친 종목의 52주 막대 자리에 그 줄 (detail.jsx StockRow)
        ...(L.pxd != null ? { pxd: L.pxd } : {}),   // v19.1c: 위와 같아요
        ...(pxAdj(L) ? { pxAdj: L.pxAdj, pxAdjF: L.pxAdjF } : {}),   // 2026-12-08: 위와 같아요
        ...(A.v && (L.cls || "kr") === "kr" ? { pxAdjV: A.v } : {}),   // #224 리뷰 B1: 위와 같아요
        ...(L.pxc === true ? { pxc: true } : {}),   // 2026-11-20: 위와 같아요
        ...(L.perShort === 1 ? { perShort: 1 } : {}),   // 2026-12-30: 위와 같아요
        ...(usNegEqLive({ ...L, cls: L.cls || "kr" }) ? { negEq: true } : {}),   // 2026-12-30: 위와 같아요
        x: { dk: L.dk, de: L.de, roe: L.roe, debt: oldDebt(L.cls, L.debt), opm: L.opm, g3: L.g3, frn: L.frn,
             mcap: L.cap, lo: g("lo"), hi: g("hi"), g3Q: L.cls === "us", g3Kr: L.cls === "kr" } });
    }
  });
  if (skipped.length) {
    console.warn("[뱁새] 가격이 없어 포트폴리오 목록에서 뺀 종목 " + skipped.length + "개: "
      + skipped.slice(0, 20).join(", ") + (skipped.length > 20 ? " …" : ""));
  }
  if (noRiskN) console.warn("[뱁새] 베타·변동성이 없어 위험 계산에서 빼는 종목 " + noRiskN + "개 (목록에는 있어요)");
  if (fundOff.length) console.warn("[뱁새] ETF·펀드의 PBR · 가치 점수(vz)를 뺀 종목 " + fundOff.length + "개 (파이프라인이 비우기 전에 발행된 파일): "
    + fundOff.slice(0, 20).join(", ") + (fundOff.length > 20 ? " …" : ""));
  Object.values(byT).forEach((b) => out.push({ ...b, live: false }));   // 오늘 데이터에 없는 내장 종목 = 예시 가격
  return out;
}

// ---- 한국 매출 성장(g3)이 어떻게 계산됐는지 (Jack, 2026-11-05: '3년'이라고 부르지 않아요) ----
// 파이프라인(fetch_data.py parse_dart_list): 당기 · 전전기 매출이 둘 다 0 보다 크면 최근 2년 연평균 ((당기 ÷ 전전기)^0.5 − 1),
// 아니면 (전전기 매출이 없거나 0 이하, 또는 당기 매출이 0 이하) 당기가 0 이 아니고 전기가 0 보다 클 때 최근 1년 (당기 ÷ 전기 − 1).
// corp.json 의 매출(rev, [당기, 전기, 전전기], 억원, 0.1 단위로 반올림)과 g3(0.1 단위)로 거꾸로 맞춰 봐요.
// 2.0 의 src/v2/engine.js growthBasis 와 같은 규칙이에요. 예전 뱁새는 2.0 코드를 가져오지 않아서 여기 따로 두고 (2.0 이 이걸
// 가져다 쓰도록 합치는 건 이 PR 밖이에요), tests/test_app_data.py 가 둘이 같은지 봐요.
// "y2" (최근 2년 연평균) · "y1" (최근 1년) · null (알 수 없음: 이름표 없이 숨겨요).
const REV_HALF = 0.05, G3_HALF = 0.05;
export function krGrowthBasis(g3, rev) {
  const g = typeof g3 === "number" && Number.isFinite(g3) ? g3 : null;
  if (g == null || !Array.isArray(rev)) return null;
  const r = [0, 1, 2].map((i) => (typeof rev[i] === "number" && Number.isFinite(rev[i]) ? rev[i] : null));
  const has = (i) => r[i] != null;
  const lo = (i) => r[i] - REV_HALF, hi = (i) => r[i] + REV_HALF;
  const pos = (x) => Math.max(x, 1e-9);
  const sure2 = has(0) && has(2) && lo(0) > 0 && lo(2) > 0;
  const may2 = has(0) && has(2) && hi(0) > 0 && hi(2) > 0;
  const may1 = !sure2 && has(0) && has(1) && hi(1) > 0;
  const range2 = may2 ? [(Math.sqrt(pos(lo(0)) / hi(2)) - 1) * 100, lo(2) > 0 ? (Math.sqrt(hi(0) / lo(2)) - 1) * 100 : Infinity] : null;
  let range1 = null;
  if (may1) {
    if (lo(1) > 0) {
      const c = [lo(0), hi(0)].flatMap((a) => [lo(1), hi(1)].map((b) => (a / b - 1) * 100));
      range1 = [Math.min(...c), Math.max(...c)];
    } else range1 = [-Infinity, Infinity];
  }
  const fits = (rg) => !!rg && rg[0] <= g + G3_HALF + 1e-9 && rg[1] >= g - G3_HALF - 1e-9;
  const in2 = fits(range2), in1 = fits(range1);
  return in2 && !in1 ? "y2" : in1 && !in2 ? "y1" : null;
}

// ---- 한국 매출 성장 문장 (Jack, 2026-11-05) ----
// 줄어든 경우 '감소했어요' · '줄었어요' · 'shrank' 옆에 마이너스 부호를 붙이지 않아요: 숫자는 절댓값이에요.
// 보이는 숫자(소수 한 자리로 반올림, 부호 없이)가 0.0 이면 늘었다고도 줄었다고도 하지 않고 '거의 변하지 않았어요' ·
// 'was flat' 이라고 써요 (Jack, 2026-11-05). 0.04 → 0.0 → 그대로, 0.05 → 0.1 → 늘었어요 (자바스크립트 toFixed 반올림).
// 계산 기준을 모르면 null: 문장을 빼요.
const g3Shown = (g3) => Math.abs(g3).toFixed(1);
// 성적표(검색 결과 카드)의 한 줄. 숫자는 소수 한 자리까지 (g3 는 원래 0.1 단위라 보이는 숫자는 예전 그대로예요: 13.5, 3), 늘었으면 '+'.
export function krGrowthScoreLine(g3, rev, en) {
  const basis = krGrowthBasis(g3, rev);
  if (!basis) return null;
  const two = basis === "y2", n = Number(g3Shown(g3));
  if (n === 0) return en ? `Revenue was flat over the last ${two ? "2 years" : "year"}.` : `매출은 최근 ${two ? "2년" : "1년"} 동안 거의 변하지 않았어요.`;
  const up = g3 > 0, x = (up ? "+" : "") + n;
  if (en) return two ? `Revenue ${up ? "grew" : "shrank"} ${x}% a year over the last 2 years.` : `Revenue ${up ? "grew" : "shrank"} ${x}% over the last year.`;
  return two ? `매출은 최근 2년간 연평균 ${x}% ${up ? "성장했어요" : "감소했어요"}.` : `매출은 최근 1년간 ${x}% ${up ? "성장했어요" : "감소했어요"}.`;
}
// 기업분석 리버스 DCF 의 문장 (줄표 없이 두 문장, 부호 없는 숫자, 소수 한 자리). 1년짜리에는 '연평균'이 없어요.
export function krGrowthDcfLine(g3, rev) {
  const basis = krGrowthBasis(g3, rev);
  if (!basis) return null;
  const x = g3Shown(g3);
  const what = Number(x) === 0 ? "거의 변하지 않았어요" : `${basis === "y2" ? "연평균 " : ""}${x}% ${g3 < 0 ? "줄었어요" : "늘었어요"}`;
  return `이 회사 매출은 최근 ${basis === "y2" ? "2년" : "1년"} 동안 ${what}. 지금 주가가 가정하는 성장률과 비교해 보세요.`;
}

// ---- 기업분석 리버스 DCF 의 첫 문장 (Jack, 2026-11-05) ----
// 카드의 '성장률이 5년에 걸쳐 영구성장률로 수렴' 칸이 켜져 있으면(기본) 2.0 의 '지금 가격이 가정하는 것'과 같은 계산이에요
// (corp.jsx reverseDcf: 첫해 증가율이 5년에 걸쳐 영구성장률로 바뀌고, 첫해 범위는 −30% ~ +60%). 그래서 그때는 2.0 의 승인된
// 문장(src/copy/v2.js co.dcf.headUp · headDown · high · low · note)을 글자 그대로 써요. 칸을 끄면 5년 내내 같은 증가율이라
// '첫해' 문장이 맞지 않아요: 카드가 예전 문장을 그대로 보여요 (corp.jsx DcfCard).
// 예전 뱁새는 2.0 코드를 가져오지 않아서 여기 따로 두고, tests/test_oldapp_dcf_wording.py 가 2.0 과 같은지 봐요.
// 숫자도 2.0 처럼: 첫해 증가율을 소수 한 자리로 반올림한 뒤 0 이상(0, −0 포함)이면 '는다는', 0보다 작으면 '준다는' 에 빼기 없이.
// 첫 문장(head)에는 2.0 처럼 마침표가 없어요: 카드에서 한 줄을 따로 차지해요.
const REV_DCF = {
  headUp: "지금 주가에는 이익이 첫해 {g}% 는다는 가정이 담겨 있어요",
  headDown: "지금 주가에는 이익이 첫해 {g}% 준다는 가정이 담겨 있어요",
  high: "지금 주가가 맞으려면 이익이 첫해 60% 넘게 늘어야 해요.",
  low: "지금 주가는 이익이 첫해 30% 넘게 준다고 가정해도 설명되지 않을 만큼 낮아요. 모형 밖의 이유(부채, 소송, 지배구조 등)가 있을 수 있어요.",
  note: "예측이 아니라 지금 가격을 거꾸로 읽은 숫자예요. 증가율은 5년에 걸쳐 {t}%까지 바뀐다고 놓고 계산했어요.",
};
// 첫 문장 아래 2.0 의 설명 줄 (co.dcf.note): 2.0 카드처럼 영구성장률({t})을 이 줄에 보여요 (예전 첫 문장의 '(이후 2%)' 대신).
// {t} 는 2.0 cotabs pctNum 그대로: 2 → "2", 2.5 → "2.5". 숫자가 아니면 null.
export function krRevDcfNote(term) {
  if (typeof term !== "number" || !Number.isFinite(term)) return null;
  return REV_DCF.note.replace("{t}", term.toLocaleString("ko-KR", { minimumFractionDigits: term % 1 ? 1 : 0, maximumFractionDigits: term % 1 ? 1 : 0 }));
}
// rev: reverseDcf 의 결과 ({ g } · { edge: "high" | "low" }). 문장을 만들 수 없으면 null.
export function krRevDcfText(rev) {
  if (!rev) return null;
  if (rev.edge === "high") return REV_DCF.high;
  if (rev.edge === "low") return REV_DCF.low;
  if (typeof rev.g !== "number" || !Number.isFinite(rev.g)) return null;
  const g = Math.round(rev.g * 10) / 10;                                           // 2.0 cotabs: round(r.g, 1)
  const x = (Math.round(Math.abs(g) * 10) / 10).toLocaleString("ko-KR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });   // 2.0 p1
  return (g < 0 ? REV_DCF.headDown : REV_DCF.headUp).replace("{g}", x);
}

// ---- 기업분석 배당수익률 칸: 분할 · 무상증자로 다시 계산한 회사의 3년 막대 (2026-12-16) ----
// 예전에는 사업보고서의 주당 배당(dps3)을 그대로 견줘서, 분할 · 무상증자로 1주당 숫자만 작아진 회사(리노공업 3,000 → 800원, 5:1
// 분할: 지금 1주 기준으로는 600 → 800원)에도 '감소'를 붙였어요. 2.0 회사 화면은 이런 회사(corp.json divSt "adj": 주식 수가 고르게
// 바뀌어 해마다 지금 1주 기준으로 다시 계산한 회사)의 막대를 지금 1주 기준 숫자(dps3a, 원 단위 반올림: 2.0 engine.krDivHistory)로
// 그려요. 이 칸도 그 회사에서만, 2.0 배당 탭이 막대를 그리는 때(src/v2/company.js divKrExact 가 해마다 견주고 · cotabs.jsx DivTab
// showDps: 이번 해 배당 > 0, 확인된 배당수익률 dyt 0~30%, 사업보고서 연도, 작년 숫자)에만 같은 숫자로 막대를 그리고, 이름표는
// 예전 그대로 ±3% 로 그 숫자를 견줘요. 앞 해 막대를 다시 계산했으면(dpsF ≠ 1) 2.0 과 같은 자리 · 같은 줄 (barsAdj).
// 이번 해도 다시 계산한 회사(dpsF[0] ≠ 1: 마지막 사업보고서 뒤에 주식 수가 바뀜, LS ELECTRIC 2026 분할 등)는 고치지 않아요: 2.0 은 그때
// barsAdj 줄을 이번 해 숫자 밑의 다른 줄(adjNote)과 함께 보이는데 이 칸에는 그 숫자가 없어서, 줄만 보이면 이번 해가 그대로인 것처럼 읽혀요.
// 세 해 모두 같은 배율이면 사업보고서 숫자끼리 견줘도 맞아요 (#265 리뷰 B1).
// 그 밖의 회사(divSt same · zero · nc · nd · 없음, 배당 0, 작년 숫자 없음, 확인된 배당수익률 없음)는 null: 예전 그대로 dps3 로 그려요.
// 줄은 2.0 의 승인된 문장 C.co.div.barsAdjNote 를 글자 그대로 써요 (예전 뱁새는 2.0 문구 파일을 가져오지 않아서 여기 따로 두고,
// tests/test_oldapp_div_trend.py 가 src/copy/v2.js 와 같은지 봐요).
export const OLD_DIV_BARS_ADJ = "주식 수가 달라지기 전인 {years}년 배당은 지금 1주 기준으로 다시 계산했어요.";   // 2.0 C.co.div.barsAdjNote ({years}: 오래된 해 먼저, '·')
// 2026-12-23 (Jack A 1a): 회계기간이 12개월보다 짧은 배당 회사 (corp.json dvPer 1 · 파이프라인이 DART 배당수익률 dy 를 비웠어요) — 기업분석 배당수익률
// 칸 밑에 2.0 과 같은 줄 (2.0 C.co.div.periodHidden · 테스트가 같은지 봐요). dy 가 비었을 때만
export const OLD_DIV_PER_HIDDEN = "한 해에 여러 번 주는 배당을 한 번만 세고 있어, 고치는 동안 배당수익률을 비워 두었어요.";
export const oldDivPerHidden = (c) => (!!c && c.dvPer === 1 && finNum(c.dy) == null ? OLD_DIV_PER_HIDDEN : null);
// 2026-12-24 (Jack A3 · A4 · 줄 1b · 1c): 그중 1년 치를 셈한 회사 (corp.json dvPer 2 · dyt = 배당기준일이 종가일까지 12달 안에 든 1주당 현금배당의 합
// dpsY ÷ 오늘 종가 · dvYn 그 수) 는 배당수익률 칸에 dyt 와 줄 1b, 상장한 지 12달이 안 돼 비운 회사 (dvPer 3) 는 빈 칸과 줄 1c — 2.0 의
// C.co.div.periodYear · periodShort 와 같은 글자 (테스트가 봐요). 막대와 증가 · 감소 · 유지는 #287 그대로 그리지 않아요 (한 기간씩이라).
// 2026-12-31 (Jack 12-30 답 6a · 6c · 6d): 줄 1b 는 새 글자 · 12달 안 배당이 모자란 까닭이 아직 공시되지 않은 배당결정뿐인 회사 (corp.json dvWait 1 ·
// dvPer 1) 는 줄 1a 대신 줄 6c · 1년 치 배당수익률 옆에는 가장 최근 배당이 그 전 배당의 절반이 안 될 때 (corp.json dvCut [가장 최근, 그 전]) 줄 6d —
// 2.0 의 C.co.div.periodWait · periodCut 과 같은 글자 (테스트가 봐요).
export const OLD_DIV_PER_YEAR = "최근 1년 배당 {n}번을 합쳐서 계산했어요.";
export const OLD_DIV_PER_SHORT = "배당을 주기 시작한 지 1년이 안 돼 1년 치를 합칠 수 없어 비워 두었어요.";
export const OLD_DIV_PER_WAIT = "1년 치 배당 공시가 아직 다 나오지 않아 배당수익률을 비워 두었어요.";
export const OLD_DIV_PER_CUT = "가장 최근 배당은 1주당 {latest}원으로, 그 전 배당 {prev}원의 절반이 안 돼요.";
// 줄 6d 의 두 금액 (corp.json dvCut): 둘 다 0 보다 큰 유한한 숫자이고 가장 최근이 그 전의 절반이 안 될 때만 → [가장 최근, 그 전] 또는 null
export const oldDivCut = (c) => {
  const v = c && Array.isArray(c.dvCut) && c.dvCut.length === 2 ? c.dvCut.map(finNum) : null;
  return v && v[0] != null && v[1] != null && v[0] > 0 && v[1] > 0 && v[0] * 2 < v[1] ? v : null;
};
const wonText = (x) => Math.round(x).toLocaleString();   // 예전 앱의 원 숫자 (corp.jsx fmtWon) 처럼 쉼표
// c: corp.json 회사 하나 → { y: 보일 배당수익률 (없으면 null), line, ui, cut (줄 6d 또는 없음) } 또는 null (짧은 회계기간 회사가 아님 · 줄을 쓸 수 없음)
export function oldDivPer(c) {
  if (!c || typeof c.dvPer !== "number") return null;
  if (c.dvPer === 2) {
    const y = finNum(c.dyt), sum = finNum(c.dpsY), p = finNum(c.price), n = c.dvYn;
    const ok = y != null && y >= 0 && y <= DIV_Y_MAX && sum != null && sum > 0 && Number.isInteger(n) && n >= 2
      && (p == null || Math.abs((sum / p) * 100 - y) <= 0.011);
    if (!ok) return null;
    const k = oldDivCut(c);
    return { y, line: OLD_DIV_PER_YEAR.replace("{n}", String(n)), ui: "perYear",
      ...(k ? { cut: OLD_DIV_PER_CUT.replace("{latest}", wonText(k[0])).replace("{prev}", wonText(k[1])) } : {}) };
  }
  if (c.dvPer === 3 && finNum(c.dy) == null) return { y: null, line: OLD_DIV_PER_SHORT, ui: "perShort" };
  if (c.dvPer === 1 && c.dvWait === 1 && finNum(c.dy) == null && finNum(c.dyt) == null) return { y: null, line: OLD_DIV_PER_WAIT, ui: "perWait" };
  const line = oldDivPerHidden(c);
  return line ? { y: null, line, ui: "perHidden" } : null;
}
const DIV_Y_MAX = 30;                                     // 2.0 engine.DY_MAX: 30% 넘는 배당수익률은 믿지 않아요
const finNum = (x) => (typeof x === "number" && Number.isFinite(x) ? x : null);
// c: corp.json 회사 하나 → null (예전 그대로) 또는 { d3, line }
//   d3: [이번 해, 작년, 재작년] 지금 1주 기준 원 (없는 해 null: 이름표는 corp.jsx 가 이 숫자로 예전 ±3% 규칙대로)
//   line: barsAdj 줄 (다시 계산한 앞 해, 오래된 해 먼저) 또는 null
export function krDivAdjBars(c) {
  if (!c || c.divSt !== "adj") return null;
  const dps = finNum(c.dps), fy = finNum(c.fy), dyt = finNum(c.dyt);
  if (dps == null || !(dps > 0) || fy == null || dyt == null || dyt < 0 || dyt > DIV_Y_MAX) return null;
  if (!Array.isArray(c.dps3a)) return null;
  const F = Array.isArray(c.dpsF) ? c.dpsF : [];
  if (finNum(F[0]) != null && F[0] !== 1) return null;    // 이번 해도 다시 계산했으면 예전 그대로 (위)
  const d3 = [0, 1, 2].map((i) => { const x = finNum(c.dps3a[i]); return x == null ? null : Math.round(x); });
  if (!(d3[0] > 0) || d3[1] == null) return null;          // 2.0: 배당을 줘요 · 작년과 비교할 기록이 없어요 (견주지 않아요)
  const adj = [2, 1].filter((i) => d3[i] != null && finNum(F[i]) != null && F[i] !== 1).map((i) => fy - i);   // 2.0 adjYears
  return { d3, line: adj.length ? OLD_DIV_BARS_ADJ.replace("{years}", adj.join("·")) : null };
}

// corp.json 을 한 번만 받아요 (검색 칸의 성적표와 포트폴리오의 한국 매출성장 이름표가 같이 써요. 기업분석 탭은 따로 받아요). 받는 중이면 그 요청을 같이 기다리고,
// 못 받으면 { failed: true } (실패는 기억하지 않아요: 다음에 다시 받아요).
let CORP_DATA = null, CORP_PENDING = null;
export async function loadCorpOnce() {
  if (CORP_DATA) return CORP_DATA;
  if (!CORP_PENDING) {
    CORP_PENDING = loadJson("./corp.json", (d) => d && Array.isArray(d.companies) && d.companies.length > 0).then((r) => {
      CORP_PENDING = null;
      if (!r.ok) return { failed: true, companies: [], sectors: {} };
      corpPxAdjHold(r.data, "포트폴리오 · 첫 화면");      // #224 리뷰 B1: 이 corp.json 을 읽는 곳 (첫 화면 기업 카드 · PER 줄 · 성장 기준) 은 줄을 말하지 않아요
      corpPerShortHold(r.data, "포트폴리오 · 첫 화면");   // 줄 4c: 짧은 회계기간 회사는 다음 발행처럼 읽어요
      CORP_DATA = r.data;
      return CORP_DATA;
    });
  }
  return CORP_PENDING;
}
