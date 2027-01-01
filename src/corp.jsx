// ================= 뱁새 v12 — 기업분석 =================
// 시장 지도(업종 성장 사분면·업종 개요·PBR×ROE·멀티플 분포)와
// 기업 상세(멀티플 위치·3개년 재무·밸류에이션 풋볼필드·DCF 분석 + 리버스 DCF).
// 원칙: 값 하나를 단정하지 않고, 분포와 범위와 가정을 보여줍니다.
import React, { useState, useEffect, useMemo, useRef } from "react";
import { C, FONT, SERIF, RAD, HAIR, navPush } from "./tokens.js";
import { GUIDES, GUIDE_ORDER } from "./guides.jsx";
import { Ic } from "./icons.jsx";
import { Bird, store, SECTORS, SEC, KEY_SLOTS, KEY_SLOT, LoadFail, DateBadge, T_LOAD_FAIL, SiteFooterLine } from "./detail.jsx";
import { loadJson, krGrowthBasis, krGrowthDcfLine, krRevDcfText, krRevDcfNote, loadDataPublishFor, corpStaleArgs, corpPxAdjHold, corpPerShortHold, krDivAdjBars, oldDivPer, periodEndsFor } from "./data.js";
// 2026-11-08 (Jack): PER · EPS (와 같은 순이익으로 계산한 ROE · 배당성향 · 주가 분해 · DCF) 칸마다 한 줄, 이자보상배율이 꺼진 회사의
// 재무 신호 밑에 한 줄 — DART 다시 읽기 전까지 (src/repair.js, src/fixnote.jsx)
import { EpsFixLine, IcrOffLine, StmtCurLine, UnitChkLine, PxBadLine, PxBadOneLine, PxAdjLine, pxAdjLineTexts, epsLineKind, KrOwnCloseLine, KrOwnCloseListLine, PerShortListLine, FIX_KR_AGED, FIX_NIO_NA, FIX_PER_SHORT, PeriodLine, periodYearText, periodQuarterText } from "./fixnote.jsx";
import { epsBase, epsPeriod, stmtNotWon, stmtCurOf, unitHeld, pxBad, pxBadFull, spNo, spNoFull, pxAdjFull, nioNaNeeded, perShortNeeded, krPeriods, krPeriodsShown, samePeriods } from "./repair.js";

const KEY_DCF = "baepsae_v12_dcf";

// ---------------- 포맷 ----------------
const fmtEok = (v) => v == null ? "—" : Math.abs(v) >= 10000 ? (v / 10000).toFixed(1) + "조원" : Math.round(v).toLocaleString() + "억원";
const fmtWon = (v) => v == null ? "—" : Math.round(v).toLocaleString() + "원";
const fmtShort = (v) => v == null ? "—" : Math.abs(v) >= 1e8 ? (v / 1e8).toFixed(1) + "억" : Math.abs(v) >= 1e4 ? (v / 1e4).toFixed(1) + "만" : Math.round(v).toLocaleString();
const pc = (v, d = 1) => v == null ? "—" : v.toFixed(d) + "%";
const clamp = (v, a, b) => Math.min(Math.max(v, a), b);
// KRX 해외 기업 (900xxx·950xxx): DART 재무제표가 외화라 파이프라인이 금액을 비워요 (fetch_data.py is_foreign_issuer 와 같아요)
const isForeignIssuer = (code) => typeof code === "string" && code.length === 6 && code[0] === "9";
// 재무제표 숫자가 하나도 없는 회사 (02 3개년 실적 흐름이 '재무제표 데이터가 아직 없어요 …'라고 하는 바로 그 조건)
export const noStatements = (c) => !!c && (c.rev || [])[0] == null && (c.ni || [])[0] == null;
// 04 의 그 줄 (Jack Q3, 2026-11-14: '적자 구간 …' 대신 예전 앱의 '재무제표 데이터가 아직 없어요'): 해외 기업은 02 와 같은 외화 줄,
// 그 밖은 02 줄의 첫 문장
export const noStatementsText = (c) => (isForeignIssuer(c.t) ? "외화로 작성된 재무제표라 아직 보여 드리지 않아요." : "재무제표 데이터가 아직 없어요.");
// 우선주 (KRX: 보통주 코드는 0 으로 끝나요 — 2.0 engine.isPreferred 와 같아요). DART 가 보통주 코드만 올려서 파이프라인은 우선주의
// 재무제표를 찾지 않아요 (사업보고서를 '못 찾은' 게 아니에요). say-why NEW-9 (2026-11-14, Jack 의 yes 2026-11-15): 02 의 괄호 속 이유
// '(파이프라인이 사업보고서를 못 찾은 종목이에요)'는 우선주에게 틀린 말이라, 우선주는 첫 문장만
const isPrefCode = (code) => typeof code === "string" && code.length === 6 && !code.endsWith("0");
// KONEX · K-GAAP 회사 중 사업보고서 연도(fy)가 있는 회사도 같아요 (2026-11-14 마지막 리뷰, Jack 의 yes 2026-11-15): 사업보고서를 냈고
// DART 에 XBRL 이 없을 뿐이라 '못 찾은' 게 아니에요. 연도가 없는 새로 상장한 회사는 그 괄호를 그대로 둬요.

// ---------------- 공용 아톰 ----------------
const Card = ({ children, style = {} }) => (
  <div style={{ background: "#FFFFFF", border: HAIR, borderRadius: RAD.card, padding: 18, ...style }}>{children}</div>
);
const H = ({ num, main, sub, onWhy, children }) => (
  <div>
    <div style={{ display: "flex", alignItems: "baseline", gap: 8 }}>
      {num && <span style={{ fontFamily: FONT, fontSize: 11, fontWeight: 800, color: C.apricotDeep, letterSpacing: "0.1em" }}>{num}</span>}
      <span style={{ fontFamily: FONT, fontSize: 15.5, fontWeight: 800, color: C.ink, letterSpacing: "-0.01em" }}>{main || children}</span>
      {onWhy && <button onClick={onWhy} style={{ fontSize: 10, color: C.faint, background: C.bg, border: "none", borderRadius: 999, width: 16, height: 16, cursor: "pointer", fontWeight: 800, fontFamily: FONT, alignSelf: "center" }}>?</button>}
    </div>
    {sub && <div style={{ fontSize: 10.5, color: C.faint, marginTop: 3, letterSpacing: "0.02em" }}>{sub}</div>}
  </div>
);
const Sub = ({ children, style = {} }) => <div style={{ fontSize: 12, color: C.sub, lineHeight: 1.6, ...style }}>{children}</div>;
const ChipBtn = ({ on, onClick, children }) => (
  <button className="bchip" onClick={onClick} style={{ border: on ? "1.5px solid " + C.ink : "1.5px solid " + C.line, background: on ? C.ink : "#fff", color: on ? "#fff" : C.sub, borderRadius: 999, padding: "7px 13px", fontSize: 12, fontWeight: 800, cursor: "pointer", fontFamily: FONT }}>{children}</button>
);

// ---------------- 설명 시트 ----------------
const EXPL = {
  quad: { t: "업종 성장 사분면", b: "가로축은 업종의 최근 2년 연평균 매출 성장률(상장사 합산 기준), 세로축은 각 기업의 최근 2년 연평균 매출 성장률이에요. 오른쪽 위는 성장하는 산업 안에서 함께 성장하는 기업이고, 왼쪽 위는 산업이 역성장하는데 홀로 성장하는 기업 — 점유율 확대인지 일회성 효과인지 확인이 필요한 구간이에요. 주의: '업종 성장'은 상장사 매출 합산 기준이라, 비상장사와 해외 매출 구성에 따라 실제 시장 성장과 차이가 날 수 있어요." },
  secrank: { t: "업종 성장률 순위", b: "각 업종의 최근 2년 연평균 매출 성장률(상장사 합산 기준)을 큰 순서대로 늘어놓았어요. 막대 옆의 매출 규모와 수익성을 함께 보면 '커지는 판인가, 돈이 되는 판인가'를 같이 판단할 수 있어요. 표본이 5개 미만인 업종은 성장률을 표시하지 않아요." },
  scatter: { t: "수익성과 주가 수준 (ROE × PBR)", b: "가로축은 자기자본이익률(ROE), 세로축은 주가순자산비율(PBR)이에요. 보통 자본을 잘 굴리는 회사일수록 장부가치 대비 높은 값에 거래되고, 점선 추세선이 그 평균적 관계예요. 추세선보다 한참 위면 수익성에 비해 높은 평가, 한참 아래면 낮은 평가를 받고 있다는 뜻인데 — 거기엔 대개 이유가 있어요. 그 이유를 찾는 것이 분석이에요." },
  box: { t: "업종별 시장 눈높이", b: "업종마다 시장이 쳐주는 값의 눈높이가 달라요. 굵은 점이 그 업종의 중간값, 옅은 막대가 가운데 절반(25~75%)이 모여 있는 구간이에요. 같은 PER 10배라도 어떤 업종에선 비싼 값, 어떤 업종에선 싼 값이에요 — 그래서 멀티플은 늘 같은 업종 안에서 읽어요. 점선은 시장 전체의 중간값이라, 어떤 업종이 시장 평균보다 후하게 또는 박하게 평가받는지도 보여요." },
  per: { t: "PER (주가수익비율)", b: "시장이 이 회사의 이익 1원에 몇 원을 내고 있는지예요. 높다는 건 시장이 앞으로의 성장을 크게 기대한다는 뜻이고, 그 기대가 실현되지 않으면 주가가 조정될 수 있다는 뜻이기도 해요. 적자 기업은 PER을 계산할 수 없어요." },
  pbr: { t: "PBR (주가순자산비율)", b: "회사 장부상 순자산 1원을 시장이 몇 원으로 평가하는지예요. 1배 미만은 장부가치보다 싸게 거래된다는 뜻인데, 그 자체로 저평가라기보다 '시장이 이 자산의 수익성을 의심한다'는 신호일 때가 많아요. ROE와 함께 읽어야 해요." },
  roe: { t: "ROE (자기자본이익률)", b: "주주 돈 100원으로 1년에 몇 원을 벌었는지예요. 꾸준히 높은 ROE는 좋은 사업의 흔적이지만, 부채를 늘려도 ROE는 올라가요 — 부채비율과 함께 보세요." },
  payout: { t: "배당성향", b: "번 이익 중 얼마를 배당으로 돌려주는지예요. 이익보다 배당이 큰 상태(100% 초과)가 이어지면 지속되기 어려워요." },
  ff: { t: "업종 내 위치", b: "지표 하나로는 회사를 판단할 수 없어요. PER·PBR·PSR·EV/EBITDA 같은 여러 지표에서 같은 업종 회사들 가운데 낮은 쪽인지 높은 쪽인지를 나란히 놓은 그림이에요. 파란 상자는 업종의 25~75% 구간, 주황 점이 이 회사의 위치예요. 낮다고 곧 싸다는 뜻은 아니에요 — 시장이 왜 이 위치에 두었는지 물어보는 출발점이에요." },
  dcf: { t: "DCF (현금흐름할인)", b: "미래 이익을 가정하고 현재 가치로 할인해 더하는 계산이에요. 여기서는 순이익을 현금흐름으로 근사하는 큰 단순화를 써요(실제로는 투자·운전자본 등으로 달라요). 그래서 이 도구의 목적은 '적정주가 찾기'가 아니라, 가정을 바꿀 때 값이 얼마나 민감하게 움직이는지, 그리고 지금 주가에는 어떤 성장 기대가 담겨 있는지를 보는 거예요." },
  tree: { t: "수익률 지도", b: "칸의 크기는 시가총액, 색은 최근 3개월 수익률이에요(붉은색 상승·푸른색 하락, 국내 시장 관례를 따랐어요). 시장의 돈이 최근 어디로 흘렀는지 한 화면에서 보는 용도이고, 색이 진하다고 좋거나 나쁜 종목이라는 뜻은 아니에요. 과거 수익률은 미래를 보장하지 않아요." },
  evebitda: { t: "EV/EBITDA", b: "시가총액(우선주 포함)에 순차입금과 비지배지분을 더한 '기업 전체 가치(EV)'를 상각 전 영업이익(EBITDA)으로 나눈 값이에요. 부채까지 포함해 회사를 통째로 산다고 볼 때의 배수라서, 부채 구조가 다른 회사끼리 비교할 때 PER보다 공정할 때가 많아요. 상각비는 현금흐름표 기준 근사값이에요. 은행·보험·증권·지주는 사업 구조상 이 지표를 쓰지 않아요." },
  pocf: { t: "P/영업현금흐름", b: "시가총액을 영업활동으로 실제 들어온 현금으로 나눈 값이에요. 회계상 이익은 조정 여지가 있지만 현금은 비교적 정직해서, 이익과 현금흐름이 크게 다른 회사를 걸러내는 데 유용해요." },
  cmp: { t: "기업 비교", b: "같은 업종 회사들을 지표별로 나란히 놓은 표예요. 오른쪽 끝의 업종 중간값이 기준점 역할을 해요. 숫자가 큰 쪽이 항상 좋은 것도, 낮은 멀티플이 항상 싼 것도 아니에요 — 차이가 나는 항목에서 '왜?'를 묻는 것이 이 표의 사용법이에요." },
  trap: { t: "싼 값이 오래 싼 값으로 남는 이유", b: "한국 시장에서는 멀티플이 낮은 회사가 오래 낮은 채로 머무는 일이 흔해요. 격차가 좁혀지려면 계기가 필요한데 — 배당·자사주 같은 주주환원 확대, 지배구조 개선, 실적의 방향 전환 — 그 계기가 없으면 '싸다'는 상태가 몇 년씩 이어질 수 있어요. 그래서 낮은 PER·PBR은 결론이 아니라 질문이에요: 이 값이 제자리를 찾게 만들 계기가 있는가, 아니면 낮은 값에 그만한 이유가 있는가. 아울러 단기 주가는 실적보다 테마와 수급이 이끄는 날이 많다는 것도 한국 시장의 현실이에요 — 뱁새의 숫자들은 '오를 종목'이 아니라 '지금 가격에 담긴 가정'을 읽기 위한 것이에요." },
  screen: { t: "조건 검색", b: "지표와 성향으로 회사를 걸러내는 도구예요. 조건은 전부 내가 정해요. 뱁새는 걸러진 사실을 보여줄 뿐, 어떤 조합이 좋다고 말하지 않아요. 자주 쓰는 조건은 저장해두고 다시 돌릴 수 있어요." },
  factor: { t: "성향(팩터)", b: "숫자는 0~100 백분위예요. 가치 78이면 PBR 낮은 순으로 시장 상위 22%라는 뜻이에요. 다섯 성향의 기준: 가치(PBR 낮은 순) · 퀄리티(ROE 높은 순) · 모멘텀(최근 12개월 수익률 순) · 규모(시가총액 작은 순) · 저변동(변동성 낮은 순). 역사적으로 남다른 수익 패턴이 관찰됐지만, 10년 넘게 안 통한 시기도 있었어요. 내가 어느 성향에 몰려 있는지 아는 것이 이 숫자의 쓸모예요." },
  decomp: { t: "주가 분해", b: "주가는 주당이익(EPS)에 PER을 곱한 값이에요. 그래서 주가가 움직이면, 이익이 움직인 몫과 PER이 움직인 몫으로 나눠볼 수 있어요. 이익이 만든 상승은 회사가 번 거고, PER이 만든 상승은 시장의 기대예요. 기대는 식으면 되돌아가요." },
  rev: { t: "리버스 DCF", b: "계산 방향을 뒤집어서, '지금 주가가 정당화되려면 앞으로 몇 %씩 성장해야 하나'를 풉니다. 그 성장률이 회사의 과거와 업종 현실에 비추어 그럴듯한지 스스로 판단해보는 것 — 그게 이 도구의 핵심 질문이에요." },
};
function ExplainSheet({ id, onClose }) {
  if (!id || !EXPL[id]) return null;
  const e = EXPL[id];
  return (
    <div onClick={onClose} style={{ position: "fixed", inset: 0, background: "rgba(28,43,69,0.35)", zIndex: 90, display: "flex", alignItems: "flex-end", justifyContent: "center" }}>
      <div onClick={(ev) => ev.stopPropagation()} style={{ background: "#fff", borderRadius: "12px 12px 0 0", padding: "22px 20px 30px", maxWidth: 560, width: "100%", fontFamily: FONT }}>
        <div style={{ fontSize: 15.5, fontWeight: 800, color: C.ink }}>{e.t}</div>
        <div style={{ fontSize: 13.5, color: C.sub, lineHeight: 1.75, marginTop: 8 }}>{e.b}</div>
        <button onClick={onClose} style={{ marginTop: 16, width: "100%", background: C.blue, color: "#fff", border: "none", borderRadius: RAD.btn, padding: "12px", fontSize: 14, fontWeight: 800, cursor: "pointer", fontFamily: FONT }}>알겠어요</button>
      </div>
    </div>
  );
}

// ---------------- 사분면 라벨 (전문적 톤) ----------------
const QUADS = [
  { x: 1, y: 1, t: "성장 산업 · 성장 기업", s: "산업과 기업이 함께 성장" },
  { x: -1, y: 1, t: "역성장 산업 · 성장 기업", s: "산업 역풍 속 단독 성장 — 점유율 확대 여부 확인" },
  { x: 1, y: -1, t: "성장 산업 · 역성장 기업", s: "산업 성장의 수혜에서 소외" },
  { x: -1, y: -1, t: "역성장 산업 · 역성장 기업", s: "산업·기업 동반 위축" },
];

// ---------------- SVG 산점도 (사분면 / PBR×ROE 공용) ----------------
function Scatter({ pts, xDomain, yDomain, xLabel, yLabel, quads, trend, onPick, height = 420, zoomable }) {
  const W = 720, Hh = height, m = { l: 46, r: 14, t: 26, b: 40 };
  const [z, setZ] = useState({ k: 1, cx: (xDomain[0] + xDomain[1]) / 2, cy: (yDomain[0] + yDomain[1]) / 2 });
  const svgRef = useRef(null);
  const drag = useRef(null);
  const moved = useRef(false);
  const spanX = (xDomain[1] - xDomain[0]) / z.k, spanY = (yDomain[1] - yDomain[0]) / z.k;
  const cx = clamp(z.cx, xDomain[0] + spanX / 2, xDomain[1] - spanX / 2);
  const cy = clamp(z.cy, yDomain[0] + spanY / 2, yDomain[1] - spanY / 2);
  const xd = [cx - spanX / 2, cx + spanX / 2], yd = [cy - spanY / 2, cy + spanY / 2];
  const plotW = W - m.l - m.r, plotH = Hh - m.t - m.b;
  const sx = (v) => m.l + (clamp(v, xd[0], xd[1]) - xd[0]) / (xd[1] - xd[0]) * plotW;
  const sy = (v) => Hh - m.b - (clamp(v, yd[0], yd[1]) - yd[0]) / (yd[1] - yd[0]) * plotH;
  const x0 = xd[0] < 0 && xd[1] > 0 ? sx(0) : null;
  const y0 = yd[0] < 0 && yd[1] > 0 ? sy(0) : null;
  const ticksX = [xd[0], (xd[0] + xd[1]) / 2, xd[1]];
  const ticksY = [yd[0], (yd[0] + yd[1]) / 2, yd[1]];

  // 휠 확대 (커서 기준) — passive:false 로 직접 부착
  useEffect(() => {
    if (!zoomable) return;
    const el = svgRef.current; if (!el) return;
    const onWheel = (e) => {
      e.preventDefault();
      const rect = el.getBoundingClientRect();
      const vx = (e.clientX - rect.left) * W / rect.width;
      const vy = (e.clientY - rect.top) * Hh / rect.height;
      const dx = xd[0] + clamp((vx - m.l) / plotW, 0, 1) * (xd[1] - xd[0]);
      const dyv = yd[0] + clamp((Hh - m.b - vy) / plotH, 0, 1) * (yd[1] - yd[0]);
      const nk = clamp(z.k * (e.deltaY < 0 ? 1.25 : 0.8), 1, 12);
      const r = z.k / nk;
      setZ({ k: nk, cx: dx + (cx - dx) * r, cy: dyv + (cy - dyv) * r });
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
  });

  const zoomBy = (f) => setZ((o) => ({ ...o, k: clamp(o.k * f, 1, 12), cx, cy }));
  const reset = () => setZ({ k: 1, cx: (xDomain[0] + xDomain[1]) / 2, cy: (yDomain[0] + yDomain[1]) / 2 });
  const onPointerDown = (e) => {
    if (!zoomable || z.k === 1) return;
    moved.current = false;
    drag.current = { x: e.clientX, y: e.clientY, cx, cy };
    try { e.currentTarget.setPointerCapture(e.pointerId); } catch (err) {}
  };
  const onPointerMove = (e) => {
    const d = drag.current; if (!d || !svgRef.current) return;
    if (Math.abs(e.clientX - d.x) + Math.abs(e.clientY - d.y) > 5) moved.current = true;
    const rect = svgRef.current.getBoundingClientRect();
    const ddx = (e.clientX - d.x) * (W / rect.width) * (xd[1] - xd[0]) / plotW;
    const ddy = (e.clientY - d.y) * (Hh / rect.height) * (yd[1] - yd[0]) / plotH;
    setZ((o) => ({ ...o, cx: d.cx - ddx, cy: d.cy + ddy }));
  };
  const onPointerUp = () => { drag.current = null; };

  const visible = pts.filter((p) => p.x >= xd[0] && p.x <= xd[1] && p.y >= yd[0] && p.y <= yd[1]);
  const labelOn = zoomable && z.k >= 2 && visible.length <= 30;

  return (
    <div style={{ position: "relative" }}>
      <svg ref={svgRef} viewBox={`0 0 ${W} ${Hh}`}
        onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={onPointerUp} onPointerLeave={onPointerUp}
        style={{ width: "100%", height: "auto", display: "block", touchAction: zoomable && z.k > 1 ? "none" : "pan-y", cursor: zoomable && z.k > 1 ? "grab" : "default" }}>
        <rect x={m.l} y={m.t} width={plotW} height={plotH} fill={C.bg} rx="6" />
        {quads && x0 != null && y0 != null && (
          <g>
            <rect x={x0} y={m.t} width={W - m.r - x0} height={y0 - m.t} fill={C.tealSoft} opacity="0.5" />
            <rect x={m.l} y={m.t} width={x0 - m.l} height={y0 - m.t} fill={C.blueSoft} opacity="0.3" />
            <rect x={x0} y={y0} width={W - m.r - x0} height={Hh - m.b - y0} fill={C.sandSoft} opacity="0.35" />
            <rect x={m.l} y={y0} width={x0 - m.l} height={Hh - m.b - y0} fill={C.coralSoft} opacity="0.4" />
            {QUADS.map((q) => {
              const qx = q.x > 0 ? W - m.r - 8 : m.l + 8, anchor = q.x > 0 ? "end" : "start";
              const qy = q.y > 0 ? m.t + 16 : Hh - m.b - 20;
              return (
                <g key={q.t}>
                  <text x={qx} y={qy} textAnchor={anchor} fontSize="11.5" fontWeight="800" fill={C.ink} fontFamily={FONT}>{q.t}</text>
                  <text x={qx} y={qy + 13} textAnchor={anchor} fontSize="9" fill={C.faint} fontFamily={FONT}>{q.s}</text>
                </g>
              );
            })}
          </g>
        )}
        {x0 != null && <line x1={x0} y1={m.t} x2={x0} y2={Hh - m.b} stroke={C.line} strokeWidth="1.5" />}
        {y0 != null && <line x1={m.l} y1={y0} x2={W - m.r} y2={y0} stroke={C.line} strokeWidth="1.5" />}
        {ticksX.map((t, i) => <text key={"x" + i} x={sx(t)} y={Hh - m.b + 16} textAnchor="middle" fontSize="10" fill={C.faint} fontFamily={FONT}>{Math.round(t)}</text>)}
        {ticksY.map((t, i) => <text key={"y" + i} x={m.l - 8} y={sy(t) + 3} textAnchor="end" fontSize="10" fill={C.faint} fontFamily={FONT}>{Math.round(t * 10) / 10}</text>)}
        <text x={(m.l + W - m.r) / 2} y={Hh - 6} textAnchor="middle" fontSize="10.5" fill={C.sub} fontFamily={FONT}>{xLabel}</text>
        <text x={12} y={(m.t + Hh - m.b) / 2} textAnchor="middle" fontSize="10.5" fill={C.sub} fontFamily={FONT} transform={`rotate(-90 12 ${(m.t + Hh - m.b) / 2})`}>{yLabel}</text>
        {trend && (() => {
          const yA = trend.a + trend.b * xd[0], yB = trend.a + trend.b * xd[1];
          const inPlot = (yv) => yv >= yd[0] && yv <= yd[1];
          if (!isFinite(yA) || !isFinite(yB)) return null;
          const lx = xd[0] + (xd[1] - xd[0]) * 0.72;
          const ly = trend.a + trend.b * lx;
          return (
            <g>
              <line x1={sx(xd[0])} y1={sy(clamp(yA, yd[0], yd[1]))} x2={sx(xd[1])} y2={sy(clamp(yB, yd[0], yd[1]))}
                stroke={C.ink} strokeWidth="1.5" strokeDasharray="5 4" opacity="0.55" />
              {inPlot(ly) && (
                <g>
                  <text x={sx(lx)} y={clamp(sy(ly) - 12, m.t + 12, Hh - m.b - 20)} textAnchor="middle" fontSize="10" fontWeight="800" fill={C.ink} fontFamily={FONT} opacity="0.8">{trend.up}</text>
                  <text x={sx(lx)} y={clamp(sy(ly) + 20, m.t + 24, Hh - m.b - 6)} textAnchor="middle" fontSize="10" fontWeight="800" fill={C.faint} fontFamily={FONT}>{trend.down}</text>
                </g>
              )}
            </g>
          );
        })()}
        {pts.map((p) => (
          <circle key={p.id} cx={sx(p.x)} cy={sy(p.y)} r={p.r} fill={p.color} opacity={p.held ? 0.95 : 0.55}
            stroke={p.held ? C.apricotDeep : "#fff"} strokeWidth={p.held ? 2 : 0.5}
            onClick={() => { if (!moved.current && onPick) onPick(p.id); }} style={{ cursor: onPick ? "pointer" : "default" }}>
            <title>{p.label}</title>
          </circle>
        ))}
        {labelOn && visible.map((p) => (
          <text key={"l" + p.id} x={sx(p.x) + p.r + 3} y={sy(p.y) + 3.5} fontSize="9.5" fontWeight="700" fill={C.ink} fontFamily={FONT} pointerEvents="none">{p.nm}</text>
        ))}
      </svg>
      {zoomable && (
        <div style={{ position: "absolute", top: 6, right: 6, display: "flex", gap: 4 }}>
          {[["+", () => zoomBy(1.5)], ["-", () => zoomBy(1 / 1.5)], ["1:1", reset]].map(([ko, fn]) => (
            <button key={ko} onClick={fn} style={{ width: ko === "1:1" ? 34 : 26, height: 26, border: HAIR, background: "#fff", borderRadius: 6, fontSize: 13, fontWeight: 800, color: C.ink, cursor: "pointer", fontFamily: FONT, padding: 0 }}>{ko}</button>
          ))}
        </div>
      )}
    </div>
  );
}

// ---------------- 트리맵 (수익률 지도) ----------------
export function squarify(items, x, y, w, h) {
  // items: [{v>0, ...}] 내림차순. 최악 종횡비를 최소화하며 행 단위로 배치.
  const out = [];
  let rest = items.filter((i) => i.v > 0);
  let total = rest.reduce((s, i) => s + i.v, 0);
  let rx = x, ry = y, rw = w, rh = h;
  while (rest.length && total > 0 && rw > 0.5 && rh > 0.5) {
    const horiz = rw >= rh;
    const side = horiz ? rh : rw;
    const scale = (rw * rh) / total;
    const worst = (arr, sum) => {
      const thick = (sum * scale) / side;
      let mx = 0;
      for (const it of arr) {
        const l = (it.v * scale) / thick;
        mx = Math.max(mx, Math.max(l / thick, thick / l));
      }
      return mx;
    };
    let row = [rest[0]], rowSum = rest[0].v, cur = worst(row, rowSum), i = 1;
    while (i < rest.length) {
      const trial = worst(row.concat(rest[i]), rowSum + rest[i].v);
      if (trial <= cur) { row.push(rest[i]); rowSum += rest[i].v; cur = trial; i++; } else break;
    }
    const thick = (rowSum * scale) / side;
    let off = 0;
    for (const it of row) {
      const l = (it.v * scale) / thick;
      out.push(horiz ? { x: rx, y: ry + off, w: thick, h: l, item: it } : { x: rx + off, y: ry, w: l, h: thick, item: it });
      off += l;
    }
    if (horiz) { rx += thick; rw -= thick; } else { ry += thick; rh -= thick; }
    rest = rest.slice(row.length);
    total -= rowSum;
  }
  return out;
}

function Treemap({ comps, heldMap, onOpen }) {
  const W = 720, Hh = 430;
  const rects = useMemo(() => {
    const ok = comps.filter((c) => c.r3 != null && (c.cap || 0) >= 0.3);
    if (ok.length < 10) return null;
    const bySec = {};
    ok.forEach((c) => (bySec[c.s] = bySec[c.s] || []).push(c));
    const secs = Object.entries(bySec)
      .map(([k, arr]) => ({ v: arr.reduce((s, c) => s + c.cap, 0), k, arr: arr.sort((a, b) => b.cap - a.cap).slice(0, 14) }))
      .sort((a, b) => b.v - a.v).slice(0, 16);
    const out = [];
    for (const sr of squarify(secs, 0, 0, W, Hh)) {
      const pad = 2, head = sr.h > 34 && sr.w > 46 ? 15 : 0;
      out.push({ type: "sec", ...sr, head });
      const inner = squarify(sr.item.arr.map((c) => ({ v: c.cap, c })), sr.x + pad, sr.y + pad + head, Math.max(sr.w - pad * 2, 1), Math.max(sr.h - pad * 2 - head, 1));
      inner.forEach((r) => out.push({ type: "co", ...r }));
    }
    return out;
  }, [comps]);
  if (!rects) return <Sub style={{ padding: "26px 0", textAlign: "center" }}>수익률 데이터가 아직 없어요. 데이터 갱신 후 표시돼요.</Sub>;
  const col = (r3) => {
    const t = clamp(Math.abs(r3) / 15, 0.08, 1);
    return { fill: r3 >= 0 ? C.up : C.down, opacity: 0.14 + t * 0.62 };
  };
  return (
    <div className="chartbox">
      <svg viewBox={`0 0 ${W} ${Hh}`} style={{ width: "100%", height: "auto", display: "block", borderRadius: 8 }}>
        <rect x="0" y="0" width={W} height={Hh} fill={C.bg} />
        {rects.map((r, i) => r.type === "co" ? (
          <g key={i} onClick={() => onOpen(r.item.c.t)} style={{ cursor: "pointer" }}>
            <rect x={r.x} y={r.y} width={Math.max(r.w - 1, 0.5)} height={Math.max(r.h - 1, 0.5)} {...col(r.item.c.r3)}
              stroke={heldMap[r.item.c.t] ? C.apricotDeep : "#FFFFFF"} strokeWidth={heldMap[r.item.c.t] ? 2 : 0.8} />
            <title>{`${r.item.c.nk} · ${SEC(r.item.c.s).ko}\n3개월 ${r.item.c.r3 >= 0 ? "+" : ""}${r.item.c.r3}% · ${r.item.c.cap.toFixed(1)}조`}</title>
            {r.w > 56 && r.h > 30 && (
              <>
                <text x={r.x + 5} y={r.y + 13} fontSize="9.5" fontWeight="800" fill={C.ink} fontFamily={FONT} pointerEvents="none">{r.item.c.nk.slice(0, Math.floor(r.w / 9))}</text>
                <text x={r.x + 5} y={r.y + 24} fontSize="9" fontWeight="700" fill={r.item.c.r3 >= 0 ? C.up : C.down} fontFamily={FONT} pointerEvents="none">{r.item.c.r3 >= 0 ? "+" : ""}{r.item.c.r3}%</text>
              </>
            )}
          </g>
        ) : (
          <g key={i} pointerEvents="none">
            <rect x={r.x} y={r.y} width={r.w} height={r.h} fill="none" stroke={C.ink} strokeWidth="1.1" opacity="0.35" />
            {r.head > 0 && <text x={r.x + 4} y={r.y + 11.5} fontSize="9" fontWeight="800" fill={C.sub} fontFamily={FONT} letterSpacing="0.02em">{SEC(r.item.k).ko}</text>}
          </g>
        ))}
      </svg>
      {/* 2026-11-19 (Jack; review M3): a company drawn here at its last confirmed close (corp.json pxd) shows its 3-month % and 시가총액
          from that close: named under the map with his line (the companies drawn only) */}
      <KrOwnCloseListLine list={rects.filter((r) => r.type === "co").map((r) => r.item.c)} />
    </div>
  );
}

// ---------------- 사분위 밴드 (기업 페이지 멀티플 행) ----------------
function QuartBand({ q, v, max }) {
  if (!q) return <div style={{ fontSize: 10.5, color: C.faint }}>업종 표본 부족</div>;
  const W = 190, Hh = 16;
  const s = (x) => clamp(x / max, 0, 1) * W;
  return (
    <svg viewBox={`0 0 ${W} ${Hh}`} style={{ display: "block", width: "100%", height: Hh }}>
      <line x1="0" y1={Hh / 2} x2={W} y2={Hh / 2} stroke={C.line} strokeWidth="2" />
      <rect x={s(q[0])} y={3} width={Math.max(2, s(q[2]) - s(q[0]))} height={Hh - 6} fill={C.blueSoft} rx="3" />
      <line x1={s(q[1])} y1={2} x2={s(q[1])} y2={Hh - 2} stroke={C.blue} strokeWidth="2" />
      {v != null && <circle cx={s(v)} cy={Hh / 2} r="4.5" fill={C.apricotDeep} stroke="#fff" strokeWidth="1.5" />}
    </svg>
  );
}

// ---------------- 3개년 스파크바 ----------------
function Spark3({ label, arr }) {
  const vals = [arr[2], arr[1], arr[0]]; // 과거 → 현재
  if (vals.every((v) => v == null)) return null;
  const mx = Math.max(...vals.map((v) => Math.abs(v || 0)), 1);
  const W = 92, Hh = 62, bw = 22, base = vals.some((v) => (v || 0) < 0) ? Hh * 0.62 : Hh - 14;
  const yoy = (() => {
    const c = arr[0], p = arr[1];
    if (c == null || p == null) return null;
    if (p > 0 && c > 0) return (c / p - 1) * 100;
    if (p <= 0 && c > 0) return "흑전";
    if (p > 0 && c <= 0) return "적전";
    return "적자";
  })();
  return (
    <div style={{ textAlign: "center" }}>
      <svg width={W} height={Hh} style={{ display: "block", margin: "0 auto" }}>
        {vals.map((v, i) => {
          if (v == null) return null;
          const h = Math.abs(v) / mx * (base - 8);
          const x = 6 + i * (bw + 7);
          const y = v >= 0 ? base - h : base;
          return <rect key={i} x={x} y={y} width={bw} height={Math.max(h, 1.5)} rx="2.5"
            fill={v < 0 ? (i === 2 ? C.coral : "#E9B8B3") : (i === 2 ? C.blue : "#C7CEDB")} />;
        })}
        <line x1="4" y1={base} x2={W - 4} y2={base} stroke={C.faint} strokeWidth="1.5" />
      </svg>
      <div style={{ fontSize: 11, fontWeight: 800, color: C.ink, marginTop: 4 }}>{label}</div>
      <div style={{ fontSize: 10, fontWeight: 700, color: arr[0] != null && arr[0] < 0 ? C.coral : C.sub }}>{fmtEok(arr[0])}</div>
      <div style={{ fontSize: 10, fontWeight: 800, color: typeof yoy === "number" ? (yoy >= 0 ? C.teal : C.coral) : C.coral }}>
        {typeof yoy === "number" ? (yoy >= 0 ? "+" : "") + yoy.toFixed(1) + "%" : yoy || ""}
      </div>
    </div>
  );
}

// ---------------- DCF 계산 (순수 함수) ----------------
export function dcfPerShare({ ni0, sharesM, g1, fade, disc, term }) {
  // ni0: 억원, sharesM: 백만주, 수익률은 %. 반환: 원/주
  if (!ni0 || !sharesM || sharesM <= 0) return null;
  const d = disc / 100, tg = term / 100;
  if (d <= tg + 0.005) return null;
  let pv = 0, ni = ni0;
  for (let t = 1; t <= 5; t++) {
    const g = fade ? (g1 + (term - g1) * (t - 1) / 4) / 100 : g1 / 100;
    ni = ni * (1 + g);
    pv += ni / Math.pow(1 + d, t);
  }
  const tv = ni * (1 + tg) / (d - tg);
  pv += tv / Math.pow(1 + d, 5);
  return pv / sharesM * 100; // 억원/백만주 → 원
}
export function reverseDcf({ price, ni0, sharesM, fade, disc, term }) {
  if (!price || !ni0 || ni0 <= 0 || !sharesM) return null;
  const f = (g) => dcfPerShare({ ni0, sharesM, g1: g, fade, disc, term }) - price;
  let lo = -30, hi = 60;
  if (f(lo) > 0) return { edge: "low" };
  if (f(hi) < 0) return { edge: "high" };
  for (let i = 0; i < 60; i++) { const mid = (lo + hi) / 2; (f(mid) > 0 ? hi = mid : lo = mid); }
  return { g: (lo + hi) / 2 };
}


// ---------------- 조건 검색 (스크리너) ----------------
export const SCREEN_COLS = [
  { k: "cap", ko: "시총(조)", grp: "기본", fmt: (v) => v >= 10 ? v.toFixed(0) : v.toFixed(1) },
  { k: "per", ko: "PER", grp: "가치", fmt: (v) => v.toFixed(1) },
  { k: "pbr", ko: "PBR", grp: "가치", fmt: (v) => v.toFixed(2) },
  { k: "psr", ko: "PSR", grp: "가치", fmt: (v) => v.toFixed(2) },
  { k: "evE", ko: "EV/EBITDA", grp: "가치", fmt: (v) => v.toFixed(1) },
  { k: "pcf", ko: "P/OCF", grp: "가치", fmt: (v) => v.toFixed(1) },
  { k: "dy", ko: "배당(%)", grp: "가치", fmt: (v) => v.toFixed(1) },
  { k: "roe", ko: "ROE(%)", grp: "수익성", fmt: (v) => v.toFixed(1) },
  { k: "g3", ko: "매출성장(%)", grp: "수익성", fmt: (v) => v.toFixed(1) },
  { k: "r3", ko: "3개월(%)", grp: "성과", fmt: (v) => v.toFixed(1) },
  { k: "r36", ko: "3년(%)", grp: "성과", fmt: (v) => v.toFixed(0) },
  { k: "beta", ko: "베타", grp: "위험", fmt: (v) => v.toFixed(2) },
  { k: "vol", ko: "변동성(%)", grp: "위험", fmt: (v) => v.toFixed(0) },
  { k: "sh", ko: "샤프", grp: "위험", fmt: (v) => v.toFixed(2) },
  { k: "mdd", ko: "최대낙폭(%)", grp: "위험", fmt: (v) => v.toFixed(0) },
  { k: "vz", ko: "가치", grp: "팩터", fmt: (v) => v + "" },
  { k: "qz", ko: "퀄리티", grp: "팩터", fmt: (v) => v + "" },
  { k: "mz", ko: "모멘텀", grp: "팩터", fmt: (v) => v + "" },
  { k: "pz", ko: "규모", grp: "팩터", fmt: (v) => v + "" },
  { k: "lz", ko: "저변동", grp: "팩터", fmt: (v) => v + "" },
];
const DEFAULT_COLS = ["cap", "per", "pbr", "roe", "dy", "r3"];
const SHORT_COLS = ["per", "roe", "g3", "qz", "evE", "pcf"];     // 2026-12-30 (줄 4c): 짧은 회계기간 회사 (perShort) 에서 비는 열
const FACTORS = [["vz", "가치", "PBR 낮은 순"], ["qz", "퀄리티", "ROE 높은 순"], ["mz", "모멘텀", "12개월 수익률 순"], ["pz", "규모", "시가총액 작은 순"], ["lz", "저변동", "변동성 낮은 순"]];
const F_STEPS = [[0, "전체"], [50, "상위 50%"], [70, "상위 30%"], [90, "상위 10%"]];
const KEY_SCREENS = "baepsae_screens";

export function screenFilter(companies, f) {
  return companies.filter((c) => {
    if (f.sec !== "all" && c.s !== f.sec) return false;
    if (f.capMin && (!c.cap || c.cap < f.capMin)) return false;
    for (const [k] of FACTORS) {
      if (f[k] > 0 && (c[k] == null || c[k] < f[k])) return false;
    }
    return true;
  });
}

// perEnds: data.json 의 사업보고서 기간 끝 기록 (CompanyView 와 같아요 · null 이면 줄 5 가 없어요)
export function ScreenerView({ data, onOpen, setExplain, perEnds = null }) {
  const [f, setF] = useState({ sec: "all", capMin: 0, vz: 0, qz: 0, mz: 0, pz: 0, lz: 0 });
  const [cols, setCols] = useState(DEFAULT_COLS);
  const [sort, setSort] = useState({ k: "cap", dir: -1 });
  const [colPick, setColPick] = useState(false);
  const [saved, setSaved] = useState(() => { try { return JSON.parse(localStorage.getItem(KEY_SCREENS) || "[]"); } catch (e) { return []; } });

  const secs = useMemo(() => {
    const set = new Set(data.companies.map((c) => c.s));
    return [...set].sort((a, b) => (SEC(a).ko || a).localeCompare(SEC(b).ko || b, "ko"));
  }, [data]);
  const rows = useMemo(() => {
    const r = screenFilter(data.companies, f);
    const { k, dir } = sort;
    return [...r].sort((a, b) => {
      const av = a[k], bv = b[k];
      if (av == null && bv == null) return 0;
      if (av == null) return 1;
      if (bv == null) return -1;
      return (av - bv) * dir;
    });
  }, [data, f, sort]);

  const persist = (next) => { setSaved(next); try { localStorage.setItem(KEY_SCREENS, JSON.stringify(next)); } catch (e) {} };
  const saveNow = () => {
    const name = prompt("이 조건의 이름을 지어주세요 (예: 내 가치주 조건)");
    if (!name) return;
    persist([...saved.filter((x) => x.name !== name), { name, f, cols, sort }].slice(0, 12));
  };
  const cs = SCREEN_COLS.filter((c) => cols.includes(c.k));
  // Jack 2026-12-30 (답 5a, 줄 5): 표 밑에 한 번, PER · PBR · ROE 열이 모두 보이고 보이는 회사(넓은 화면 100 · 휴대폰은 그 앞 50)가 모두
  // 같은 기간일 때만 (repair.js krPeriods · samePeriods: 열의 숫자가 어느 기간인지 — 빈 칸 '–' 은 숫자가 없을 뿐 다른 기간이 아니에요).
  // 한 회사라도 다른 분기 · 다른 결산월 · 모르는 기간이면 줄이 없어요
  const per5 = ["per", "pbr", "roe"].every((k) => cols.includes(k)) && rows.length
    ? samePeriods(rows.slice(0, 100).map((c) => krPeriods(c, perEnds))) : null;
  const chip = (on, label, onClick, key) => (
    <button key={key || label} className="bchip" onClick={onClick} style={{ border: "1.5px solid " + (on ? C.ink : C.line), background: on ? C.ink : "#fff", color: on ? "#fff" : C.sub, borderRadius: 999, padding: "5px 11px", fontSize: 11, fontWeight: 700, cursor: "pointer", fontFamily: FONT }}>{label}</button>
  );

  return (
    <div>
      <Card>
        <H main="조건 검색" sub="내 기준으로 거르고, 저장해두고, 언제든 다시 돌려요" onWhy={() => setExplain("screen")} />
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 12, alignItems: "center" }}>
          <select value={f.sec} onChange={(e) => setF({ ...f, sec: e.target.value })} style={{ border: "1.5px solid " + C.line, borderRadius: 8, padding: "6px 8px", fontSize: 11.5, fontFamily: FONT, color: C.ink, background: "#fff" }}>
            <option value="all">모든 업종</option>
            {secs.map((s) => <option key={s} value={s}>{SEC(s).ko || s}</option>)}
          </select>
          {[[0, "시총 전체"], [0.1, "1000억 이상"], [1, "1조 이상"], [10, "10조 이상"]].map(([v, label]) =>
            chip(f.capMin === v, label, () => setF({ ...f, capMin: v }), "cap" + v))}
        </div>
        <div style={{ fontSize: 10.5, color: C.faint, marginTop: 12 }}>각 성향의 정렬 기준을 따라 상위만 남겨요. "가치 상위 30%" = PBR 낮은 순으로 30%.</div>
        <div style={{ marginTop: 8, display: "flex", flexDirection: "column", gap: 8 }}>
          {FACTORS.map(([k, ko, formal]) => (
            <div key={k} style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <span style={{ width: 104, flexShrink: 0 }}><span style={{ display: "block", fontSize: 11.5, fontWeight: 800, color: C.ink }}>{ko}</span><span style={{ display: "block", fontSize: 9, color: C.faint, marginTop: 1 }}>{formal}</span></span>
              {F_STEPS.map(([v, label]) => chip(f[k] === v, label, () => setF({ ...f, [k]: v }), k + v))}
              <span style={{ flex: 1 }} />
              <button onClick={() => setExplain("factor")} title="설명" style={{ background: "none", border: "1px solid " + C.line, borderRadius: 999, width: 18, height: 18, fontSize: 10, color: C.faint, cursor: "pointer", lineHeight: 1 }}>?</button>
            </div>
          ))}
        </div>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 12, alignItems: "center" }}>
          <button className="bchip" onClick={() => setColPick(!colPick)} style={{ border: "1.5px solid " + C.line, background: "#fff", color: C.sub, borderRadius: 8, padding: "6px 11px", fontSize: 11, fontWeight: 700, cursor: "pointer", fontFamily: FONT }}>열 고르기 ({cols.length})</button>
          <button className="bchip" onClick={saveNow} style={{ border: "1.5px solid " + C.teal, background: "#fff", color: C.teal, borderRadius: 8, padding: "6px 11px", fontSize: 11, fontWeight: 800, cursor: "pointer", fontFamily: FONT }}>이 조건 저장</button>
          {saved.map((p) => (
            <span key={p.name} style={{ display: "inline-flex", alignItems: "center", gap: 4, border: "1px solid " + C.line, borderRadius: 999, padding: "4px 8px", fontSize: 10.5, background: C.bg }}>
              <button onClick={() => { setF(p.f); setCols(p.cols); setSort(p.sort); }} style={{ background: "none", border: "none", fontWeight: 800, color: C.ink, cursor: "pointer", fontSize: 10.5, fontFamily: FONT }}>{p.name}</button>
              <button onClick={() => persist(saved.filter((x) => x.name !== p.name))} style={{ background: "none", border: "none", cursor: "pointer", padding: 0, lineHeight: 0 }}><Ic name="close" size={9} color={C.faint} /></button>
            </span>
          ))}
        </div>
        {colPick && (
          <div style={{ marginTop: 10, background: C.bg, border: HAIR, borderRadius: 10, padding: 12 }}>
            {["기본", "가치", "수익성", "성과", "위험", "팩터"].map((g) => (
              <div key={g} style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center", padding: "4px 0" }}>
                <span style={{ width: 46, fontSize: 10.5, fontWeight: 800, color: C.faint }}>{g}</span>
                {SCREEN_COLS.filter((c) => c.grp === g).map((c) =>
                  chip(cols.includes(c.k), c.ko, () => setCols(cols.includes(c.k) ? cols.filter((x) => x !== c.k) : [...cols, c.k]), "col" + c.k))}
              </div>
            ))}
          </div>
        )}
      </Card>

      <Card style={{ marginTop: 12 }}>
        <div style={{ fontSize: 11.5, color: C.sub, marginBottom: 8 }}>{rows.length.toLocaleString()}개 회사가 조건에 맞아요. 이름을 누르면 기업 페이지로 가요. 열 이름을 누르면 정렬돼요.</div>
        {rows.length === 0 ? (
          <div style={{ textAlign: "center", padding: "30px 0" }}>
            <Bird mood="work" size={64} />
            <div style={{ fontSize: 12.5, color: C.sub, marginTop: 10 }}>조건에 맞는 회사가 없어요. 조건을 조금 풀어보세요.</div>
          </div>
        ) : (
          <>
            <div className="deskOnly" style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 11.5 }}>
                <thead><tr>
                  <th style={{ textAlign: "left", padding: "7px 6px", borderBottom: "2px solid " + C.ink, fontSize: 10.5, color: C.faint }}>회사</th>
                  {cs.map((c) => (
                    <th key={c.k} onClick={() => setSort({ k: c.k, dir: sort.k === c.k ? -sort.dir : -1 })}
                      style={{ textAlign: "right", padding: "7px 6px", borderBottom: "2px solid " + C.ink, fontSize: 10.5, color: sort.k === c.k ? C.ink : C.faint, cursor: "pointer", whiteSpace: "nowrap", fontWeight: sort.k === c.k ? 800 : 600 }}>
                      {c.ko}{sort.k === c.k ? (sort.dir === -1 ? " ↓" : " ↑") : ""}
                    </th>
                  ))}
                </tr></thead>
                <tbody>
                  {rows.slice(0, 100).map((c) => (
                    <tr key={c.t} onClick={() => onOpen(c.t)} style={{ cursor: "pointer", borderBottom: "1px solid " + C.line }}>
                      <td style={{ padding: "7px 6px", fontWeight: 800, color: C.ink, whiteSpace: "nowrap" }}>{c.nk}<span style={{ fontWeight: 500, color: C.faint, fontSize: 9.5, marginLeft: 5 }}>{SEC(c.s).ko}</span></td>
                      {cs.map((cc) => <td key={cc.k} style={{ textAlign: "right", padding: "7px 6px", fontVariantNumeric: "tabular-nums", color: C.ink }}>{c[cc.k] == null ? "–" : cc.fmt(c[cc.k])}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="mobOnly" style={{ display: "none", flexDirection: "column", gap: 8 }}>
              <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                <span style={{ fontSize: 11, color: C.sub, fontWeight: 700 }}>정렬</span>
                <select value={sort.k} onChange={(e) => setSort({ k: e.target.value, dir: sort.dir })}
                  style={{ flex: 1, border: "1.5px solid " + C.line, borderRadius: 8, padding: "7px 8px", fontSize: 12, fontFamily: FONT, color: C.ink, background: "#fff" }}>
                  {cs.map((c) => <option key={c.k} value={c.k}>{c.ko}</option>)}
                </select>
                <button onClick={() => setSort({ k: sort.k, dir: -sort.dir })}
                  style={{ border: "1.5px solid " + C.line, background: "#fff", borderRadius: 8, padding: "7px 11px", fontSize: 12, fontWeight: 800, color: C.ink, cursor: "pointer", fontFamily: FONT }}>{sort.dir === -1 ? "높은 순" : "낮은 순"}</button>
              </div>
              {rows.slice(0, 50).map((c) => (
                <button key={c.t} onClick={() => onOpen(c.t)} style={{ textAlign: "left", background: C.bg, border: HAIR, borderRadius: 10, padding: "10px 12px", cursor: "pointer", fontFamily: FONT }}>
                  <div style={{ fontSize: 13, fontWeight: 800, color: C.ink }}>{c.nk} <span style={{ fontWeight: 500, color: C.faint, fontSize: 10 }}>{SEC(c.s).ko}</span></div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "4px 12px", marginTop: 5 }}>
                    {cs.map((cc) => <span key={cc.k} style={{ fontSize: 10.5, color: C.sub }}>{cc.ko} <b style={{ color: C.ink, fontVariantNumeric: "tabular-nums" }}>{c[cc.k] == null ? "–" : cc.fmt(c[cc.k])}</b></span>)}
                  </div>
                </button>
              ))}
            </div>
            {rows.length > 100 && <div style={{ fontSize: 10.5, color: C.faint, marginTop: 8 }}>상위 100개까지 보여요. 조건을 좁히면 더 정확해져요.</div>}
            <PeriodLine p={per5} />
            <EpsFixLine many corp={data} cos={rows.slice(0, 100).filter((c) => c.per != null || c.roe != null)}
              show={cs.some((x) => x.k === "per" || x.k === "roe") && rows.slice(0, 100).some((c) => c.per != null || c.roe != null)} />
            {/* 2026-12-30 (Jack 답 4 · 줄 4c): 보이는 줄에 짧은 회계기간으로 비운 회사가 있고, 비운 숫자 (PER · ROE · 매출성장 · 퀄리티 · EV/EBITDA · P/OCF) 의 열이 보이면 한 번 */}
            <PerShortListLine corp={data} cos={rows.slice(0, 100)} show={cs.some((x) => SHORT_COLS.includes(x.k))} />
            {/* 2026-11-19 (Jack): 마지막 확인 종가(pxd)로 실은 회사가 보이는 줄에 있으면 이름 · 날짜와 Jack 의 줄 */}
            <KrOwnCloseListLine list={rows.slice(0, 100)} />
          </>
        )}
      </Card>
    </div>
  );
}

// ---------------- 산업 읽는 법 ----------------
export function GuideReader({ id, onClose }) {
  const g = GUIDES[id];
  if (!g) return null;
  const Sec = ({ title, items }) => (
    <div style={{ marginTop: 14 }}>
      <div style={{ fontSize: 12.5, fontWeight: 800, color: C.apricotDeep }}>{title}</div>
      <div style={{ marginTop: 6, display: "flex", flexDirection: "column", gap: 6 }}>
        {items.map((x, i) => (
          Array.isArray(x)
            ? <div key={i} style={{ fontSize: 12.5, color: C.ink, lineHeight: 1.65 }}><b>{x[0]}</b> — <span style={{ color: C.sub }}>{x[1]}</span></div>
            : <div key={i} style={{ fontSize: 12.5, color: C.ink, lineHeight: 1.65 }}>{x}</div>
        ))}
      </div>
    </div>
  );
  return (
    <div onClick={onClose} style={{ position: "fixed", inset: 0, background: "rgba(28,43,69,0.5)", zIndex: 90, display: "flex", alignItems: "flex-end", justifyContent: "center" }}>
      <div onClick={(e) => e.stopPropagation()} style={{ background: "#fff", borderRadius: "16px 16px 0 0", padding: "20px 18px calc(24px + env(safe-area-inset-bottom))", width: "100%", maxWidth: 640, maxHeight: "84vh", overflowY: "auto", fontFamily: FONT }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div style={{ fontSize: 17, fontWeight: 900, color: C.ink }}>{g.ko} 읽는 법</div>
          <button onClick={onClose} style={{ background: "none", border: "none", cursor: "pointer", padding: 6, lineHeight: 0 }}><Ic name="close" size={14} color={C.faint} /></button>
        </div>
        {g.tldr && (
          <div style={{ marginTop: 12, background: C.bg, border: HAIR, borderRadius: 10, padding: "12px 14px" }}>
            {g.tldr.map((x, i) => <div key={i} style={{ fontSize: 12.5, fontWeight: 800, color: C.ink, lineHeight: 1.7 }}>· {x}</div>)}
            {g.tags && <div style={{ display: "flex", gap: 6, marginTop: 8 }}>{g.tags.map((tg) => <span key={tg} style={{ border: "1px solid " + C.line, borderRadius: 999, padding: "3px 10px", fontSize: 10, fontWeight: 700, color: C.sub }}>{tg}</span>)}</div>}
          </div>
        )}
        {g.eq && (
          <div style={{ marginTop: 14 }}>
            <div style={{ fontSize: 12.5, fontWeight: 800, color: C.apricotDeep }}>수익 방정식</div>
            <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 7, marginTop: 8 }}>
              {g.eq.map(([txt, kind], i) => kind === "" 
                ? <span key={i} style={{ fontSize: 15, fontWeight: 800, color: C.faint }}>{txt}</span>
                : <span key={i} style={{ border: "1.6px solid " + (kind === "+" ? C.teal : kind === "-" ? C.coral : C.ink), color: kind === "+" ? C.teal : kind === "-" ? C.coral : C.ink, borderRadius: 9, padding: "6px 11px", fontSize: 12.5, fontWeight: 800 }}>{txt}</span>)}
            </div>
            {g.eqnote && <div style={{ fontSize: 10.5, color: C.faint, marginTop: 7, lineHeight: 1.6 }}>{g.eqnote}</div>}
            {g.lev && <div style={{ fontSize: 11.5, color: C.sub, marginTop: 8, lineHeight: 1.65, background: C.bg, borderRadius: 8, padding: "9px 11px" }}>{g.lev}</div>}
          </div>
        )}
        <Sec title="돈 버는 구조" items={g.money} />
        {g.chain && <Sec title="판의 구조 — 누가 누구에게 파나" items={g.chain} />}
        {g.switches && (
          <div style={{ marginTop: 14 }}>
            <div style={{ fontSize: 12.5, fontWeight: 800, color: C.apricotDeep }}>이 업종을 움직이는 스위치</div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 8 }}>
              {g.switches.map(([a, b, dir], i) => (
                <div key={i} style={{ display: "flex", alignItems: "baseline", gap: 8, border: HAIR, borderRadius: 9, padding: "9px 12px" }}>
                  <span style={{ fontSize: 12, fontWeight: 800, color: C.ink, flexShrink: 0 }}>{a}</span>
                  <span style={{ fontSize: 12, fontWeight: 800, color: dir === "+" ? C.teal : C.coral }}>→ {b}</span>
                </div>
              ))}
            </div>
          </div>
        )}
        <Sec title="사이클" items={g.cycle} />
        {g.phases && (
          <div style={{ marginTop: 10 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 4, flexWrap: "wrap" }}>
              {g.phases.map((p, i) => (
                <React.Fragment key={p}>
                  <span style={{ border: "1.4px solid " + C.line, borderRadius: 8, padding: "5px 9px", fontSize: 10.5, fontWeight: 800, color: C.ink }}>{p}</span>
                  {i < g.phases.length - 1 && <span style={{ color: C.faint, fontSize: 11 }}>→</span>}
                </React.Fragment>
              ))}
              <span style={{ color: C.faint, fontSize: 11 }}>↻</span>
            </div>
            {g.marker && <div style={{ fontSize: 11, fontWeight: 800, color: C.apricotDeep, marginTop: 7 }}>{g.marker}</div>}
          </div>
        )}
        <Sec title="봐야 할 지표" items={g.metrics} />
        <Sec title="흔한 함정" items={g.traps} />
        {g.ask && (
          <div style={{ marginTop: 16, border: "1.6px solid " + C.ink, borderRadius: 11, padding: "13px 15px" }}>
            <div style={{ fontSize: 12.5, fontWeight: 800, color: C.ink }}>사기 전에 물을 세 가지</div>
            {g.ask.map((q, i) => (
              <div key={i} style={{ display: "flex", gap: 9, marginTop: 8, alignItems: "flex-start" }}>
                <span style={{ width: 18, height: 18, borderRadius: 999, background: C.ink, color: "#fff", fontSize: 10.5, fontWeight: 800, display: "inline-flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>{i + 1}</span>
                <span style={{ fontSize: 12, color: C.ink, lineHeight: 1.6 }}>{q}</span>
              </div>
            ))}
          </div>
        )}
        <div style={{ fontSize: 10, color: C.faint, marginTop: 16 }}>업종을 이해하기 위한 자료예요. 특정 종목 추천이 아니에요.</div>
      </div>
    </div>
  );
}

export function GuideListView({ onRead }) {
  return (
    <Card>
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <Bird mood="grow" size={54} />
        <div>
          <div style={{ fontSize: 15.5, fontWeight: 800, color: C.ink }}>산업 읽는 법</div>
          <div style={{ fontSize: 11.5, color: C.sub, marginTop: 3 }}>업종마다 돈 버는 구조가 달라요. 구조를 알면 어떤 지표를 봐야 할지 보여요.</div>
        </div>
      </div>
      <div className="mgrid" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginTop: 14 }}>
        {GUIDE_ORDER.map((id) => (
          <button key={id} onClick={() => onRead(id)} style={{ textAlign: "left", background: C.bg, border: HAIR, borderRadius: 10, padding: "13px 14px", cursor: "pointer", fontFamily: FONT }}>
            <div style={{ fontSize: 13.5, fontWeight: 800, color: C.ink }}>{GUIDES[id].ko}</div>
            <div style={{ fontSize: 10.5, color: C.faint, marginTop: 3 }}>{GUIDES[id].money[0].split(".")[0]}.</div>
          </button>
        ))}
      </div>
    </Card>
  );
}

// ---------------- 시장 지도 ----------------
// stale (v19.1c): data.json 의 staleAfter · nextPub — corp.json 과 같은 발행일 때만 (data.js corpStaleArgs), 아니면 null (4일 규칙)
// perEnds: data.json 의 사업보고서 기간 끝 기록 (CorpApp · null 이면 04 의 축에 기간이 없어요)
export function MarketView({ data, heldMap, onOpen, setExplain, stale = null, perEnds = null }) {
  const [capMin, setCapMin] = useState(1);
  const [secFilter, setSecFilter] = useState("all");
  const [heldOnly, setHeldOnly] = useState(false);
  const [heldNote, setHeldNote] = useState(false);
  const [boxKey, setBoxKey] = useState("per");
  const comps = data.companies, secs = data.sectors;
  const heldCount = Object.keys(heldMap).length;
  const passBase = (c) => (heldOnly ? !!heldMap[c.t] : (c.cap || 0) >= capMin) && (secFilter === "all" || c.s === secFilter);

  const quadPts = useMemo(() => {
    // 세로축은 최근 2년 연평균인 회사만 (업종 축과 같은 기준, 부제와 같은 말 · Jack 2026-11-05: 1년짜리 · 기준을 모르는 값은 빼요).
    // 뺀 회사 수는 console 에 남겨요.
    const all = comps.filter((c) => c.g3 != null && secs[c.s]?.g != null && passBase(c));
    const two = all.filter((c) => krGrowthBasis(c.g3, c.rev) === "y2");
    if (two.length < all.length) console.warn(`[뱁새] 성장 지도: 매출성장이 최근 2년 연평균이 아닌 회사 ${all.length - two.length}개(최근 1년 · 기준을 모름)는 빼고 ${two.length}개를 그렸어요`);
    return two.map((c) => ({ id: c.t, nm: c.nk, x: secs[c.s].g, y: c.g3, r: clamp(Math.sqrt(c.cap || 0.3) * 2.6, 2.5, 15),
      color: SEC(c.s).color, held: !!heldMap[c.t], label: `${c.nk} · ${SEC(c.s).ko}\n업종 ${pc(secs[c.s].g)} · 기업 ${pc(c.g3)} · ${c.cap ? c.cap.toFixed(1) + "조" : ""}` }));
  }, [comps, secs, capMin, secFilter, heldMap, heldOnly]);

  const secRank = useMemo(() => Object.entries(secs)
    .filter(([k, s]) => s.g != null)
    .map(([k, s]) => ({ k, ko: SEC(k).ko, g: s.g, rev0: s.rev0, opm: s.opm, roe: s.roe, color: SEC(k).color }))
    .sort((a, b) => b.g - a.g), [secs]);
  const secGMax = Math.max(...secRank.map((r) => Math.abs(r.g)), 1);
  const secExcluded = Object.entries(secs).filter(([k, s]) => s.g == null).map(([k, s]) => `${SEC(k).ko}(${s.n})`);

  const quadIds = useMemo(() => new Set(quadPts.map((p) => p.id)), [quadPts]);
  const pbrRoePts = useMemo(() => comps
    .filter((c) => c.pbr != null && c.roe != null && passBase(c))
    .map((c) => ({ id: c.t, nm: c.nk, x: c.roe, y: c.pbr, r: clamp(Math.sqrt(c.cap || 0.3) * 2.6, 2.5, 15),
      color: SEC(c.s).color, held: !!heldMap[c.t], label: `${c.nk}\nROE ${pc(c.roe)} · PBR ${c.pbr}배` })), [comps, capMin, secFilter, heldMap, heldOnly]);
  // Jack 2026-12-30 (답 5a, 줄 5 짧은 꼴 "on a map axis"): 04 에 그린 회사 모두가 같은 기간일 때만 ROE 축 끝에 사업보고서 연도, PBR 축 끝에
  // 자본의 분기 말 (repair.js krPeriods · samePeriods). 한 곳이라도 다른 분기 · 다른 결산월 · 모르는 기간이면 그 축에 기간이 없어요
  const ax04 = useMemo(() => samePeriods(comps.filter((c) => c.pbr != null && c.roe != null && passBase(c)).map((c) => krPeriods(c, perEnds))),
    [comps, capMin, secFilter, heldMap, heldOnly, perEnds]);
  const axTag = (t) => (t ? " · " + t : "");
  const hasMult = useMemo(() => comps.some((c) => c.per != null || c.pbr != null), [comps]);
  const roeTrend = useMemo(() => {
    const ps = pbrRoePts;
    if (ps.length < 10) return null;
    const n = ps.length;
    const mx = ps.reduce((s, p) => s + p.x, 0) / n, my = ps.reduce((s, p) => s + p.y, 0) / n;
    let sxy = 0, sxx = 0;
    ps.forEach((p) => { sxy += (p.x - mx) * (p.y - my); sxx += (p.x - mx) * (p.x - mx); });
    if (sxx === 0) return null;
    const b = sxy / sxx, a = my - b * mx;
    return { a, b, up: "추세보다 위 — 수익성 대비 높은 평가", down: "추세보다 아래 — 수익성 대비 낮은 평가" };
  }, [pbrRoePts]);

  const boxRows = useMemo(() => Object.entries(secs)
    .map(([k, s]) => ({ k, ko: SEC(k).ko, n: s.n, q: boxKey === "per" ? s.perQ : s.pbrQ, color: SEC(k).color }))
    .filter((r) => r.q).sort((a, b) => a.q[1] - b.q[1]), [secs, boxKey]);
  const boxMax = boxKey === "per" ? 60 : 8;
  const mktMed = useMemo(() => {
    const vals = comps.map((c) => boxKey === "per" ? c.per : c.pbr).filter((v) => v != null && v > 0 && v < (boxKey === "per" ? 200 : 20)).sort((a, b) => a - b);
    return vals.length >= 20 ? vals[Math.floor(vals.length / 2)] : null;
  }, [comps, boxKey]);

  const secKeys = useMemo(() => [...new Set(comps.map((c) => c.s))].sort((a, b) => (secs[b]?.mc || 0) - (secs[a]?.mc || 0)), [comps, secs]);
  const heldN = quadPts.filter((p) => p.held).length;

  const mkt = data.market || {};
  const Ret = ({ ko, v }) => v == null ? null : (
    <span style={{ fontSize: 11.5, color: C.sub }}>{ko} <b style={{ color: v >= 0 ? C.up : C.down, fontVariantNumeric: "tabular-nums" }}>{v >= 0 ? "+" : ""}{v}%</b></span>
  );
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      {mkt.kospi != null && (
        <div style={{ display: "flex", gap: 16, alignItems: "center", flexWrap: "wrap", background: "#fff", border: HAIR, borderRadius: RAD.card, padding: "10px 16px" }}>
          <span style={{ fontFamily: FONT, fontSize: 12, fontWeight: 800, color: C.ink }}>KOSPI <b style={{ fontSize: 14, fontVariantNumeric: "tabular-nums" }}>{mkt.kospi.toLocaleString()}</b></span>
          <Ret ko="1개월" v={mkt.k1} /><Ret ko="3개월" v={mkt.k3} />
          {mkt.fx != null && <span style={{ fontSize: 11.5, color: C.sub, borderLeft: "1px solid " + C.line, paddingLeft: 14 }}>원달러 <b style={{ color: C.ink }}>{mkt.fx.toLocaleString()}원</b></span>}
          {mkt.rf != null && <span style={{ fontSize: 11.5, color: C.sub }}>국고채 10년 <b style={{ color: C.ink }}>{mkt.rf}%</b></span>}
          <DateBadge date={data.pxDate || data.asOf} publishedAt={data.publishedAt || data.asOf} staleAfter={stale && stale.staleAfter} nextPub={stale && stale.nextPub} style={{ fontSize: 10, marginLeft: "auto" }} />
        </div>
      )}
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
        {[[0, "전체"], [1, "1조 이상"], [10, "10조 이상"]].map(([v, ko]) => (
          <ChipBtn key={v} on={capMin === v && !heldOnly} onClick={() => { setHeldOnly(false); setCapMin(v); }}>{ko}</ChipBtn>
        ))}
        <ChipBtn on={heldOnly} onClick={() => { if (heldCount === 0) { setHeldNote(true); } else { setHeldNote(false); setHeldOnly(!heldOnly); } }}>내 포트폴리오만</ChipBtn>
        <select value={secFilter} onChange={(e) => setSecFilter(e.target.value)}
          style={{ border: "1.5px solid " + C.line, borderRadius: 999, padding: "5px 10px", fontSize: 11.5, fontWeight: 700, color: C.sub, fontFamily: FONT, background: "#fff" }}>
          <option value="all">전체 업종</option>
          {secKeys.map((k) => <option key={k} value={k}>{SEC(k).ko}</option>)}
        </select>
      </div>
      {heldNote && <Sub style={{ color: C.coral }}>저장된 포트폴리오가 없어요. 포트폴리오 탭에서 하나 저장하면 이 필터를 쓸 수 있어요.</Sub>}

      <Card>
        <H num="01" main="성장 지도" sub="업종 × 기업 매출 성장률 사분면 · 최근 2년 연평균 · 원 크기는 시가총액" onWhy={() => setExplain("quad")} />
        {heldN > 0 && <Sub style={{ marginTop: 5 }}><span style={{ color: C.apricotDeep, fontWeight: 800 }}>주황 테두리 {heldN}개는 내 포트폴리오 보유 종목이에요</span></Sub>}
        <div className="cgrid4" style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr", gap: 6, margin: "10px 0" }}>
          {[
            { t: "성장 산업 · 성장 기업", s: "산업과 기업이 함께 성장 — 가장 탄탄한 조합", bg: C.tealSoft, dot: C.teal },
            { t: "역성장 산업 · 성장 기업", s: "산업 역풍 속 단독 성장 — 점유율 확대인지 확인", bg: C.blueSoft, dot: C.blue },
            { t: "성장 산업 · 역성장 기업", s: "성장하는 산업에서 소외 — 경쟁력 점검 필요", bg: C.sandSoft, dot: C.sand },
            { t: "역성장 산업 · 역성장 기업", s: "산업·기업 동반 위축 — 구조적 어려움 신호", bg: C.coralSoft, dot: C.coral },
          ].map((q) => (
            <div key={q.t} style={{ background: q.bg, borderRadius: 7, padding: "8px 10px" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 5 }}>
                <span style={{ width: 7, height: 7, borderRadius: 999, background: q.dot, flexShrink: 0 }} />
                <span style={{ fontSize: 10.5, fontWeight: 800, color: C.ink }}>{q.t}</span>
              </div>
              <div style={{ fontSize: 9.5, color: C.sub, marginTop: 3, lineHeight: 1.45 }}>{q.s}</div>
            </div>
          ))}
        </div>
        <Scatter pts={quadPts} xDomain={[-30, 50]} yDomain={[-30, 50]} quads zoomable
          xLabel="업종 매출 성장률 (%) — 오른쪽일수록 성장하는 산업" yLabel="기업 매출 성장률 (%) — 위일수록 성장하는 기업" onPick={onOpen} />
        {/* 2026-11-19 (Jack; review M3): the circle's size and its label's 시가총액 come from the price — a company drawn at its last
            confirmed close (pxd) is named under the map with his line */}
        <KrOwnCloseListLine list={comps.filter((c) => quadIds.has(c.t))} />
        <Sub style={{ marginTop: 8, fontSize: 11, color: C.faint }}>휠이나 + 버튼으로 확대, 드래그로 이동할 수 있어요 · 확대하면 회사 이름이 나타나요 · 원을 누르면 기업 페이지로 이동해요</Sub>
      </Card>

      <Card>
        <H num="02" main="최근 3개월 수익률 지도" sub="시가총액 가중 트리맵 · 붉은색 상승 · 푸른색 하락" onWhy={() => setExplain("tree")} />
        {(() => {
          const agg = {};
          data.companies.forEach((co) => {
            if (co.r3 == null || !co.cap) return;
            (agg[co.s] = agg[co.s] || { w: 0, s: 0 });
            agg[co.s].w += co.cap; agg[co.s].s += co.r3 * co.cap;
          });
          const secs = Object.entries(agg).filter(([, v]) => v.w > 0).map(([k, v]) => ({ k, r3: v.s / v.w }));
          if (secs.length < 4) return null;
          secs.sort((a, b) => b.r3 - a.r3);
          const nm = (k) => (SEC(k).ko || k);
          return <Verdict>{`최근 3개월, 돈은 ${nm(secs[0].k)}·${nm(secs[1].k)}로 몰렸고 ${nm(secs[secs.length - 1].k)}에서 빠졌어요.`}</Verdict>;
        })()}
        <div style={{ marginTop: 10 }}>
          <Treemap comps={comps.filter((c) => secFilter === "all" || c.s === secFilter)} heldMap={heldMap} onOpen={onOpen} />
        </div>
        <Sub style={{ marginTop: 8, fontSize: 10.5, color: C.faint }}>칸을 누르면 기업 페이지로 이동해요 · 색과 크기는 사실의 표시일 뿐, 추천이 아니에요</Sub>
      </Card>

      <div className="cgrid2" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
        <Card>
          <H num="03" main="업종별 성장률 순위" sub="최근 2년 연평균 · 상장사 매출 합산 기준" onWhy={() => setExplain("secrank")} />
          <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 12, maxHeight: 340, overflowY: "auto", paddingRight: 4 }}>
            {secRank.map((r) => (
              <div key={r.k} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ width: 96, fontSize: 11, fontWeight: 800, color: C.ink, flexShrink: 0, textAlign: "right" }}>{r.ko}</span>
                <svg viewBox="0 0 200 15" style={{ flex: 1, height: 15, minWidth: 90 }}>
                  <line x1="100" y1="0" x2="100" y2="15" stroke={C.line} strokeWidth="1" />
                  <rect x={r.g >= 0 ? 100 : 100 - Math.abs(r.g) / secGMax * 96} y="2.5"
                    width={Math.max(Math.abs(r.g) / secGMax * 96, 1.5)} height="10" rx="3"
                    fill={r.g >= 0 ? C.teal : C.coral} opacity="0.85" />
                </svg>
                <span style={{ width: 48, fontSize: 11.5, fontWeight: 800, textAlign: "right", flexShrink: 0, color: r.g >= 0 ? C.teal : C.coral }}>{r.g >= 0 ? "+" : ""}{r.g}%</span>
                <span style={{ width: 104, fontSize: 9.5, color: C.faint, flexShrink: 0 }}>매출 {r.rev0 >= 100 ? Math.round(r.rev0) : r.rev0}조{r.opm != null ? ` · 이익률 ${r.opm}%` : r.roe != null ? ` · ROE ${r.roe}%` : ""}</span>
              </div>
            ))}
          </div>
          {secExcluded.length > 0 && <Sub style={{ marginTop: 8, fontSize: 10.5, color: C.faint }}>표본 부족으로 표시하지 않음: {secExcluded.join(", ")}</Sub>}
          <EpsFixLine many corp={data} cos={comps.filter((c) => secs[c.s] && secs[c.s].opm == null && secs[c.s].roe != null)} show={secRank.some((r) => r.opm == null && r.roe != null)} />
        </Card>
        <Card>
          <H num="04" main="수익성과 주가 수준" sub="ROE × PBR · 원 크기는 시가총액" onWhy={() => setExplain("scatter")} />
          <Sub style={{ marginTop: 5 }}>잘 버는 회사일수록 장부가치보다 비싸게 거래되는 경향이 있어요. 추세선에서 크게 벗어난 회사가 살펴볼 후보예요.</Sub>
          <div style={{ marginTop: 8 }}>
            {!hasMult ? <Sub style={{ padding: "30px 0", textAlign: "center" }}>PER·PBR 데이터가 아직 없어요.<br />데이터 갱신을 한 번 실행하면 채워져요.</Sub>
              : <Scatter pts={pbrRoePts} xDomain={[-10, 40]} yDomain={[0, 8]} height={340} zoomable trend={roeTrend}
                  xLabel={"ROE (%) — 오른쪽일수록 자본을 잘 굴리는 회사" + axTag(periodYearText(ax04))}
                  yLabel={"PBR (배) — 위일수록 장부가치 대비 비싼 회사" + axTag(periodQuarterText(ax04))} onPick={onOpen} />}
          </div>
          <EpsFixLine many corp={data} cos={comps.filter((c) => c.pbr != null && c.roe != null && passBase(c))} show={hasMult && pbrRoePts.length > 0} />
          {/* 2026-11-19 (Jack): PBR 은 가격으로 만든 숫자예요 — 마지막 확인 종가(pxd)로 실은 회사가 점으로 있으면 이름 · 날짜와 Jack 의 줄 */}
          {hasMult && <KrOwnCloseListLine list={comps.filter((c) => c.pbr != null && c.roe != null && passBase(c))} />}
        </Card>
      </div>

      <Card>
        <H num="05" main="업종별 시장 눈높이" sub="PER·PBR 사분위 분포 · 업종 중간값 기준 정렬" onWhy={() => setExplain("box")} />
        <div style={{ display: "flex", gap: 6, margin: "8px 0" }}>
          <ChipBtn on={boxKey === "per"} onClick={() => setBoxKey("per")}>PER</ChipBtn>
          <ChipBtn on={boxKey === "pbr"} onClick={() => setBoxKey("pbr")}>PBR</ChipBtn>
        </div>
        {boxRows.length === 0 && <Sub style={{ padding: "22px 0", textAlign: "center" }}>PER·PBR 데이터가 아직 없어요. 데이터 갱신을 한 번 실행하면 채워져요.</Sub>}
        {boxRows.length > 0 && (
          <>
            <Sub style={{ marginTop: 6, fontSize: 11 }}>막대의 <b style={{ color: C.ink }}>왼쪽일수록 시장이 낮게</b>, <b style={{ color: C.ink }}>오른쪽일수록 높게</b> 평가하는 업종이에요.</Sub>
            <div className="cgrid2" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", columnGap: 26, rowGap: 8, marginTop: 10 }}>
              {boxRows.map((r) => (
                <div key={r.k} style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <span style={{ width: 104, fontSize: 11.5, fontWeight: 700, color: C.ink, flexShrink: 0, textAlign: "right" }}>{r.ko} <span style={{ color: C.faint, fontWeight: 400 }}>({r.n})</span></span>
                  <svg viewBox="0 0 240 18" style={{ flex: 1, height: 18, minWidth: 100 }}>
                    <line x1="3" y1="9" x2="237" y2="9" stroke={C.line} strokeWidth="1.5" />
                    <rect x={3 + clamp(r.q[0] / boxMax, 0, 1) * 234} y="6.5" width={Math.max(2, (clamp(r.q[2] / boxMax, 0, 1) - clamp(r.q[0] / boxMax, 0, 1)) * 234)} height="5" rx="2.5" fill={C.blueSoft} />
                    {mktMed != null && <line x1={3 + clamp(mktMed / boxMax, 0, 1) * 234} y1="2" x2={3 + clamp(mktMed / boxMax, 0, 1) * 234} y2="16" stroke={C.faint} strokeWidth="1.3" strokeDasharray="2.5 2" />}
                    <circle cx={3 + clamp(r.q[1] / boxMax, 0, 1) * 234} cy="9" r="5" fill={C.ink} />
                  </svg>
                  <span style={{ width: 96, fontSize: 10.5, color: C.sub, flexShrink: 0 }}><b style={{ color: C.ink, fontSize: 12 }}>{r.q[1]}배</b> <span style={{ color: C.faint }}>({r.q[0]}–{r.q[2]})</span></span>
                </div>
              ))}
            </div>
            <Sub style={{ marginTop: 9, fontSize: 10.5, color: C.faint }}>굵은 점: 업종 중간값 · 옅은 막대: 업종의 25~75% 구간 · 점선: 시장 전체 중간값{boxKey === "per" ? " · 적자 기업 제외" : ""}</Sub>
            <EpsFixLine many corp={data} cos={comps.filter((c) => c.per != null && c.per > 0)} show={boxKey === "per"} />
          </>
        )}
      </Card>
    </div>
  );
}

// ---------------- 기업 찾기 ----------------
export function SearchView({ data, heldMap, onOpen }) {
  const [q, setQ] = useState("");
  const [sec, setSec] = useState("all");
  const [sort, setSort] = useState("cap");
  const [heldOnly, setHeldOnly] = useState(false);
  const [limit, setLimit] = useState(30);
  const comps = data.companies;
  const secKeys = useMemo(() => [...new Set(comps.map((c) => c.s))].sort((a, b) => (data.sectors[b]?.mc || 0) - (data.sectors[a]?.mc || 0)), [comps, data.sectors]);
  const rows = useMemo(() => {
    let r = comps;
    if (q.trim()) { const s = q.trim().toLowerCase(); r = r.filter((c) => c.nk.toLowerCase().includes(s) || c.t.includes(s)); }
    if (sec !== "all") r = r.filter((c) => c.s === sec);
    if (heldOnly) r = r.filter((c) => heldMap[c.t]);
    const key = { cap: (c) => -(c.cap || 0), g3: (c) => -(c.g3 ?? -999), per: (c) => (c.per && c.per > 0 ? c.per : 9e9), roe: (c) => -(c.roe ?? -999) }[sort];
    return [...r].sort((a, b) => key(a) - key(b));
  }, [comps, q, sec, sort, heldOnly, heldMap]);
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      <Card style={{ padding: 14 }}>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="회사 이름이나 종목코드로 찾기"
          style={{ width: "100%", boxSizing: "border-box", border: "1.5px solid " + C.line, borderRadius: RAD.input, padding: "11px 12px", fontSize: 14, fontFamily: FONT, color: C.ink, outline: "none" }} />
        <div style={{ display: "flex", gap: 6, marginTop: 10, flexWrap: "wrap" }}>
          <select value={sec} onChange={(e) => setSec(e.target.value)} style={{ border: "1.5px solid " + C.line, borderRadius: 999, padding: "5px 10px", fontSize: 11.5, fontWeight: 700, color: C.sub, fontFamily: FONT, background: "#fff" }}>
            <option value="all">전체 업종</option>
            {secKeys.map((k) => <option key={k} value={k}>{SEC(k).ko}</option>)}
          </select>
          {[["cap", "시가총액순"], ["g3", "성장률순"], ["per", "PER 낮은순"], ["roe", "ROE 높은순"]].map(([v, ko]) => (
            <ChipBtn key={v} on={sort === v} onClick={() => setSort(v)}>{ko}</ChipBtn>
          ))}
          <ChipBtn on={heldOnly} onClick={() => setHeldOnly(!heldOnly)}>보유만</ChipBtn>
        </div>
      </Card>
      <Card style={{ padding: "6px 14px" }}>
        {rows.slice(0, limit).map((c) => (
          <button key={c.t} onClick={() => onOpen(c.t)}
            style={{ display: "flex", alignItems: "center", gap: 10, width: "100%", background: "none", border: "none", borderBottom: "1px solid " + C.line, padding: "11px 2px", cursor: "pointer", fontFamily: FONT, textAlign: "left" }}>
            <span style={{ width: 9, height: 9, borderRadius: 999, background: SEC(c.s).color, flexShrink: 0 }} />
            <span style={{ flex: 1, minWidth: 0 }}>
              <span style={{ fontSize: 13.5, fontWeight: 800, color: C.ink }}>{c.nk}</span>
              {heldMap[c.t] && <span style={{ marginLeft: 6, fontSize: 9.5, fontWeight: 800, color: C.apricotDeep, background: C.apricotSoft, borderRadius: 999, padding: "2px 7px" }}>보유</span>}
              <span style={{ display: "block", fontSize: 10.5, color: C.faint }}>{SEC(c.s).ko} · {c.cap ? c.cap.toFixed(1) + "조" : "—"}</span>
            </span>
            <span style={{ textAlign: "right", flexShrink: 0 }}>
              <span style={{ display: "block", fontSize: 12.5, fontWeight: 800, color: C.ink }}>{fmtWon(c.price)}</span>
              <span style={{ display: "block", fontSize: 10, color: C.sub }}>PER {c.per ?? "—"} · 성장 {pc(c.g3)}</span>
            </span>
          </button>
        ))}
        {rows.length > limit && (
          <button onClick={() => setLimit(limit + 30)} style={{ display: "block", width: "100%", background: "none", border: "none", color: C.blue, fontSize: 12.5, fontWeight: 800, padding: "12px", cursor: "pointer", fontFamily: FONT }}>더 보기 ({rows.length - limit}개 남음)</button>
        )}
        {rows.length === 0 && <Sub style={{ padding: "14px 2px" }}>{/[a-zA-Z]{2,}/.test(q) ? '미국 종목은 포트폴리오 탭에서 담을 수 있어요. 기업분석은 한국 공시(DART) 기반이라 국내 상장사만 다뤄요.' : '검색 결과가 없어요. 회사 이름이나 6자리 코드로 찾아보세요.'}</Sub>}
        <EpsFixLine many corp={data} cos={rows.slice(0, limit).filter((c) => c.per != null)} show={rows.slice(0, limit).some((c) => c.per != null)} style={{ margin: "8px 2px 10px" }} />
        {/* 2026-12-30 (Jack 답 4 · 줄 4c): 보이는 줄에 짧은 회계기간으로 PER · 성장을 비운 회사가 있으면 한 번 */}
        <PerShortListLine corp={data} cos={rows.slice(0, limit)} style={{ margin: "8px 2px 10px" }} />
        {/* 2026-11-19 (Jack): 보이는 줄에 마지막 확인 종가(pxd)로 실은 회사가 있으면 이름 · 날짜와 Jack 의 줄 */}
        <KrOwnCloseListLine list={rows.slice(0, limit)} style={{ margin: "8px 2px 10px" }} />
      </Card>
    </div>
  );
}

// ---------------- 기업 상세 ----------------
export function Verdict({ children }) {
  if (!children) return null;
  return (
    <div style={{ display: "flex", gap: 9, margin: "10px 0 2px", alignItems: "flex-start" }}>
      <span style={{ width: 3.5, alignSelf: "stretch", background: C.apricotDeep, borderRadius: 2, flexShrink: 0 }} />
      <span style={{ fontSize: 13, fontWeight: 800, color: C.ink, lineHeight: 1.55 }}>{children}</span>
    </div>
  );
}

// ---- 주가 분해: 주가 배율 = 이익 배율 × 눈높이 배율 (과거 확정치의 항등식) ----
// 2026-11-08: 3년 전 EPS 는 지금 EPS(c.eps)와 같은 기준이에요 (repair.js epsBase). 다시 읽기 전 파일은 총 순이익 ÷ 보통주(c.ni[2] ÷ c.shm,
// 예전 그대로), 다시 읽은 뒤에는 지배주주 순이익(nio3[2], 별도 재무제표면 ni[2]) ÷ epsIn.sh(보통주 + 상장 우선주). 같은 기준에 세울 수
// 없으면 { why: "basis" }: 카드는 숫자 없이 PER · EPS 줄만 보여요.
export function decomposeReturn(c) {
  if (c.r36 == null) return null;
  const base = epsBase(c, 2);
  if (base && base.bad) return { why: "basis" };
  if (!base || !base.sharesM) return null;
  const epsNow = c.eps;
  const niThen = base.ni;
  if (epsNow == null || epsNow <= 0 || niThen == null || niThen <= 0) return null;
  const epsThen = niThen * 100 / base.sharesM;     // 억원 → 원/주 (주식수 백만주)
  const priceRatio = 1 + c.r36 / 100;
  if (priceRatio <= 0) return null;
  const eF = epsNow / epsThen;                     // 이익 배율
  if (eF <= 0) return null;
  const mF = priceRatio / eF;                      // 눈높이(PER) 배율 = 항등식의 나머지
  return { eF, mF, priceRatio, epsThen };
}

// 주가는 무엇으로 움직였나를 나누지 못한 까닭 (decomposeReturn 이 null 일 때, 2026-11-14 Jack Q3 · say-why NEW-8):
//   "noStatements" 재무제표 숫자가 하나도 없어요 (우선주 · KONEX · 새로 상장 · 해외 기업): 02 와 같은 줄 ('적자 구간'이 아니에요)
//   "loss"         나누기를 막는 게 정말 적자예요: 지금 EPS ≤ 0 이거나, EPS 와 같은 기준의 3년 전 순이익 ≤ 0 → '적자 구간이 있어서 …'
//   null           그 밖 (3년 주가가 없음 · 한 해가 빔 · 주식 수 없음): 틀린 '적자' 줄 대신 칸을 보이지 않아요 (Jack, 2026-11-14:
//                  예전 앱은 은퇴할 앱이라 숨긴 채로 둬요 · stmtCur 회사의 02 · 04 를 숨긴 것과 같은 방식, Jack 2026-11-08)
export function decompGap(c) {
  if (noStatements(c)) return "noStatements";
  const base = epsBase(c, 2);
  const niThen = base && !base.bad ? base.ni : null;
  return (typeof c.eps === "number" && c.eps <= 0) || (typeof niThen === "number" && niThen <= 0) ? "loss" : null;
}

// '이익 없이 움직인 가격은 기대와 수급이 만든 거예요.'가 맞는 회사 (2026-11-14, Jack 의 yes 2026-11-15): 3년의 두 끝이 모두 적자 — 지금
// EPS ≤ 0 이고 EPS 와 같은 기준의 3년 전 순이익 ≤ 0. 한 끝이라도 이익이었으면(적자 → 흑자 · 흑자 → 적자) 그 문장은 틀려요. 모르면 말하지 않아요.
export function lossBothEnds(c) {
  const base = epsBase(c, 2);
  const niThen = base && !base.bad ? base.ni : null;
  return typeof c.eps === "number" && c.eps <= 0 && typeof niThen === "number" && niThen <= 0;
}

function DecompCard({ c, setExplain, corp }) {
  // 2026-11-14 저녁 (Jack): 3년 주가 변화(r36)를 과거 주가 기록 오류로 비웠고 52주는 보이는 회사 (52주까지 비운 회사는 칸이 없어요: 머리의 줄이
  // 말해요). 칸을 어떻게 그릴지는 예전 그대로 다른 입력으로 정하고 (r36 자리에 아무 값 · 적자 · 기준이 다름 · 자료 없음은 예전처럼), 숫자가 나왔을
  // 자리에만 '주가 (3년) —' 와 그 줄을 넣어요 (pxBad 리뷰 2차)
  // 2026-11-27 (Jack, 답 11): 공시로 확인하지 못한 분할로 r36 을 비운 회사(spNo)도 같은 칸 모양 — 예전 뱁새에는 그 줄이 없어요 ('주가 (3년) —' 만)
  const px = pxBad(c) || spNo(c);
  if (px) {
    const p0 = decomposeReturn({ ...c, r36: 0 });
    if (p0 && p0.why !== "basis") {
      return (
        <Card>
          <H num="04" main="주가는 무엇으로 움직였나" sub="지난 3년 주가 = 이익 변화 × 눈높이 변화" onWhy={() => setExplain("decomp")} />
          <div data-px="r36" style={{ fontSize: 12, color: C.sub, marginTop: 12 }}>주가 (3년) —</div>
          <PxBadOneLine c={c} field="r36" style={{ marginTop: 4 }} />
        </Card>
      );
    }
  }
  const d0 = decomposeReturn(px ? { ...c, r36: 0 } : c);
  const basisBad = !!d0 && d0.why === "basis";     // 두 끝을 같은 기준에 세울 수 없어요: 숫자도 '적자 구간' 문장도 없이 PER · EPS 줄만
  const d = basisBad ? null : d0;
  const gap = d || basisBad ? null : decompGap(c);
  if (!d && !basisBad && !gap) return null;        // 맞는 말이 없으면 틀린 '적자' 줄 대신 칸이 없어요 (Jack Q3, 2026-11-14)
  // 다시 읽은 뒤(Jack, 2026-11-08): 숫자를 뺀 칸에 보일 줄이 없으면(소수주주가 없는 총 순이익 회사) 제목만 남은 칸 대신 칸이 없어요
  if (basisBad && !epsLineKind({ corp, cos: [c], force: true })) return null;
  const fx = (v) => (v >= 100 ? v.toFixed(0) : v.toFixed(2)) + "배";
  let verdict = null, body = null;
  if (d) {
    const epsThen = d.epsThen;
    const priceThen = c.price / d.priceRatio;
    const perThen = priceThen / epsThen;
    const perNow = c.price / c.eps;
    const won = (v) => Math.round(v).toLocaleString() + "원";
    const up = d.priceRatio >= 1;
    const eDom = Math.abs(Math.log(d.eF)) >= Math.abs(Math.log(d.mF));
    verdict = up
      ? (eDom ? "지난 3년 상승은 대부분 이익이 만들었어요. 이런 상승이 오래가요."
              : "지난 3년 상승은 이익보다 기대가 만든 몫이 커요. 기대는 식으면 되돌아가요.")
      : (eDom ? "주가가 내린 만큼 이익도 줄었어요. 가격보다 실적이 문제였어요."
              : "이익보다 기대가 더 크게 꺾였어요. 시장이 이 회사를 다시 보고 있어요.");
    body = (
      <>
        <div style={{ display: "grid", gridTemplateColumns: "1fr auto 1fr auto 1fr", gap: 6, alignItems: "center", marginTop: 12, textAlign: "center" }}>
          <div style={{ background: C.bg, border: HAIR, borderRadius: 10, padding: "13px 6px" }}>
            <div style={{ fontSize: 10, color: C.faint }}>이익(EPS) 변화</div>
            <div style={{ fontSize: 21, fontWeight: 800, color: d.eF >= 1 ? C.up : C.down }}>{fx(d.eF)}</div>
            <div style={{ fontSize: 9.5, color: C.faint }}>{won(epsThen)} → {won(c.eps)}</div>
          </div>
          <div style={{ fontSize: 16, fontWeight: 800, color: C.faint }}>×</div>
          <div style={{ background: C.bg, border: HAIR, borderRadius: 10, padding: "13px 6px" }}>
            <div style={{ fontSize: 10, color: C.faint }}>눈높이(PER) 변화</div>
            <div style={{ fontSize: 21, fontWeight: 800, color: d.mF >= 1 ? C.up : C.down }}>{fx(d.mF)}</div>
            <div style={{ fontSize: 9.5, color: C.faint }}>{perThen.toFixed(1)}배 → {perNow.toFixed(1)}배</div>
          </div>
          <div style={{ fontSize: 16, fontWeight: 800, color: C.faint }}>=</div>
          <div style={{ background: C.ink, borderRadius: 10, padding: "13px 6px" }}>
            <div style={{ fontSize: 10, color: "rgba(255,255,255,0.72)" }}>주가 (3년)</div>
            <div style={{ fontSize: 21, fontWeight: 800, color: "#fff" }}>{c.r36 >= 0 ? "+" : ""}{c.r36}%</div>
            <div style={{ fontSize: 9.5, color: "rgba(255,255,255,0.55)" }}>{won(priceThen)} → {won(c.price)}</div>
          </div>
        </div>
        <div style={{ fontSize: 10.5, color: C.faint, marginTop: 10, lineHeight: 1.6 }}>
          지난 3년을 둘로 나눠본 것뿐, 예측이 아니에요. 주식수 변화와 배당은 눈높이 쪽에 함께 들어 있어요.
        </div>
      </>
    );
  } else if (gap === "noStatements") {
    body = (
      <div data-decomp="no-statements" style={{ fontSize: 12, color: C.sub, marginTop: 12, lineHeight: 1.7, wordBreak: "keep-all", overflowWrap: "break-word" }}>
        {noStatementsText(c)}
      </div>
    );
  } else if (gap === "loss") {
    body = (
      <div data-decomp="loss" style={{ fontSize: 12, color: C.sub, marginTop: 12, lineHeight: 1.7, wordBreak: "keep-all", overflowWrap: "break-word" }}>
        적자 구간이 있어서 이익과 눈높이로 나누기 어려워요.
        {/* 보이는 숫자가 0 이면 '+0% 올랐어요' 대신 '거의 변하지 않았어요', 움직이지 않았으니 뒤 문장(움직인 가격은…)은 빼요 (Jack, 2026-11-05).
            r36 은 소수 한 자리 그대로 보여요 (0 · −0 이면 0) */}
        {c.r36 != null && (c.r36 === 0
          ? <> 지난 3년 주가는 거의 변하지 않았어요.</>
          : <> 지난 3년 주가는 {c.r36 >= 0 ? "+" + c.r36 : Math.abs(c.r36)}% {c.r36 >= 0 ? "올랐어요" : "내렸어요"}.{lossBothEnds(c) && " 이익 없이 움직인 가격은 기대와 수급이 만든 거예요."}</>)}
      </div>
    );
  }
  return (
    <Card>
      <H num="04" main="주가는 무엇으로 움직였나" sub="지난 3년 주가 = 이익 변화 × 눈높이 변화" onWhy={() => setExplain("decomp")} />
      {verdict && <Verdict>{verdict}</Verdict>}
      {body}
      {/* PER · EPS 줄은 이 칸이 EPS 를 말할 때만 (Jack Q3, 2026-11-14): EPS 가 없는 회사(우선주 · 재무제표 없음)에는 바뀔 EPS 가 없어요 */}
      <EpsFixLine corp={corp} cos={[c]} show={!!corp && c.eps != null} force={basisBad} />
    </Card>
  );
}

function MTile({ label, val, band, cap, onWhy }) {
  return (
    <div style={{ border: HAIR, borderRadius: 8, padding: "12px 13px", background: "#fff", display: "flex", flexDirection: "column", gap: 7 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <span style={{ fontSize: 11, fontWeight: 800, color: C.sub, letterSpacing: "0.01em" }}>{label}</span>
        {onWhy && <button onClick={onWhy} style={{ fontSize: 9.5, color: C.faint, background: C.bg, border: "none", borderRadius: 999, width: 15, height: 15, cursor: "pointer", fontWeight: 800, fontFamily: FONT, flexShrink: 0 }}>?</button>}
      </div>
      <div style={{ fontSize: 19, fontWeight: 800, color: C.ink, fontVariantNumeric: "tabular-nums", lineHeight: 1 }}>{val}</div>
      {band}
      {cap != null && <div style={{ fontSize: 10.5, color: C.sub, lineHeight: 1.5 }}>{cap}</div>}
    </div>
  );
}

function MultRow({ label, valTxt, band, sentence, onWhy }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 12, padding: "11px 0", borderBottom: "1px solid " + C.line, flexWrap: "wrap" }}>
      <button onClick={onWhy} style={{ width: 118, textAlign: "left", background: "none", border: "none", padding: 0, cursor: onWhy ? "pointer" : "default", fontFamily: FONT, flexShrink: 0 }}>
        <span style={{ fontSize: 12.5, fontWeight: 800, color: C.ink }}>{label}</span>
        {onWhy && <span style={{ marginLeft: 4, fontSize: 9, color: C.faint }}>?</span>}
        <span style={{ display: "block", fontSize: 14, fontWeight: 800, color: C.blue, marginTop: 1 }}>{valTxt}</span>
      </button>
      {band}
      <span style={{ flex: 1, minWidth: 160, fontSize: 11.5, color: C.sub, lineHeight: 1.55 }}>{sentence}</span>
    </div>
  );
}

// 투자지표 부제의 기간: 다시 읽은 epsIn.p 가 있으면 그것("fy" = 직전 사업보고서, bq 가 있어도), 없으면 예전처럼 bq. 읽을 수 없는 p 면
// 기간을 말하지 않아요 (틀린 말 대신). (repair.js epsPeriod, PR #89 리뷰)
// Jack 2026-12-30 (답 5): 예전의 ' · 최근 4개분기 합산(YYYY.QQ)' 은 ROE (사업보고서) 위에도 있어 맞지 않았어요 — 빼요. 맞는 회사에는 칸 밑의
// 줄 5 (PeriodLine) 가 숫자마다의 기간을 말해요 (답 5b: 줄 5 가 맞지 않는 회사도 틀린 이름표는 내려요). ' · 직전 사업보고서' 는 그대로예요.
export function epsPeriodSub(c) {
  const pe = epsPeriod(c);
  return pe && pe.fy ? " · 직전 사업보고서" : "";
}

// perEnds: data.json 의 사업보고서 기간 끝 기록 (data.js periodEndsFor · 같은 발행일 때만, 아니면 null: 줄 5 가 없어요)
export function CompanyView({ data, t, heldInfo, onBack, onOpen, onCompare, setExplain, aged = null, perEnds = null }) {
  const [guideOpen, setGuideOpen] = useState(false);
  // #224 리뷰 B1 (2026-12-08): 기업분석은 베타 줄 밑에 고친 과거 주가의 줄을 말해요 (PxAdjLine) — 그 회사는 고친 숫자를 다시 넣어 읽어요 (repair.js
  // pxAdjFull · 받을 때 data.js corpPxAdjHold 가 다른 화면을 위해 빼 두었어요). 같은 업종 회사들은 목록처럼 그대로.
  const c = pxAdjFull(data.companies.find((x) => x.t === t));
  const sec = c ? data.sectors[c.s] : null;
  // 2026-11-20 (Jack, a): 마지막 확인 종가가 나이 상한을 넘어 잠시 뺀 종목 (data.json pxSrc.own.aged) 은 '찾지 못했어요' 대신 그 줄
  if (!c) return <Card>{aged && aged.has(t) ? <Sub><span data-fix="kr-aged">{FIX_KR_AGED}</span></Sub> : <Sub>이 종목의 데이터를 찾지 못했어요.</Sub>}</Card>;

  const sharesM = c.shm || (c.cap && c.price ? c.cap * 1e12 / c.price / 1e6 : null);
  // DART 다시 읽기 뒤 (Jack, 2026-11-08): 재무제표를 원화가 아닌 통화로 공시한 회사(corp.json stmtCur)는 금액 · PER · PBR · EPS 가 비어요.
  // 그 이유는 투자지표의 한 줄(StmtCurLine)이 말하고, '적자이거나 데이터가 없어요' 같은 맞지 않는 이유 · 보이지 않는 숫자의 기간 ·
  // 숫자 없이 빈 칸(3개년 실적 흐름 · 주가는 무엇으로 움직였나)은 보이지 않아요. 글을 새로 쓰지 않고 숨기기만 해요.
  // 2026-11-13 (Jack): 공시 단위 확인에 걸린 회사(corp.json unitChk)도 재무제표로 만든 숫자가 비어요 — 같은 것을 숨기고 이유는 UnitChkLine 한 줄
  const cur = stmtNotWon(c) || unitHeld(c);       // 읽을 수 없는 코드("XXX")여도 숨겨요 (통화 줄은 읽을 수 있을 때만: StmtCurLine)
  // #262 (Jack, 2026-12-16 E1): 지배주주 순이익 검사가 PER · EPS · ROE 를 비운 회사 (repair.js nioNaNeeded) — 맞지 않는 칸 아래 이유는 빼고 투자지표 칸에 그 줄
  const naC = !cur && nioNaNeeded(data, c) && !!FIX_NIO_NA;
  // 2026-12-30 (Jack 답 4 · 안 a 줄 4a, 안 b 줄 4c): 사업보고서 하나가 12개월보다 짧아 매출 · 이익과 그것으로 계산하는 지표 (PER · EPS · ROE ·
  // 매출 증가율 · EV/EBITDA · P/영업현금흐름 · 배당성향 · DCF) 를 비운 회사 (repair.js perShortNeeded) — 맞지 않는 칸 밑 이유는 빼고 투자지표 칸에
  // 줄 4c 한 번. 그 숫자로만 그리는 02 3개년 실적 흐름 · 04 주가는 무엇으로 움직였나 · DCF 칸은 빼요 (줄 4c 가 이 화면에서 모두 말해요).
  // 영업이익률 · 부채비율 · PBR 처럼 같은 기간의 두 숫자나 한 날짜의 재무상태로 만든 숫자는 그대로예요.
  const shortC = !cur && !naC && perShortNeeded(data, c) && !!FIX_PER_SHORT;
  const volTxt = c.beta == null ? null : c.beta > 1.15 ? "시장보다 출렁임이 큰 편" : c.beta < 0.85 ? "시장보다 출렁임이 작은 편" : "시장과 비슷하게 움직이는 편";
  const payout = c.dps && c.eps && c.eps > 0 ? c.dps / c.eps * 100 : null;

  // 멀티플 문장
  const FIN_SECS = { bank: 1, insure: 1, broker: 1, holding: 1 };
  // 2026-12-16: 분할 · 무상증자로 지금 1주 기준으로 다시 계산한 회사(divSt adj)만, 2.0 회사 화면과 같은 지금 1주 기준 숫자로 막대와
  // 증가 · 감소 · 유지를 정해요 (data.js krDivAdjBars: 리노공업 3,000 → 800원은 지금 1주 기준 600 → 800원). 그 밖의 회사는 예전 그대로 dps3.
  const divAdj = krDivAdjBars(c);
  // 2026-12-23 (Jack A 1a): 회계기간이 12개월보다 짧은 배당 회사 (corp.json dvPer · 파이프라인이 dy 를 비웠어요) — 배당수익률 칸 밑 줄은 2.0 과 같은 줄 하나
  // 2026-12-24 (Jack A3 · A4): 1년 치를 셈한 회사 (dvPer 2) 는 그 배당수익률 (dyt) 과 줄 1b, 1년이 안 된 회사 (dvPer 3) 는 줄 1c (data.js oldDivPer).
  // 막대 · 증가 · 감소 · 유지는 짧은 회계기간 회사 모두 그리지 않아요 (perBars)
  // 2026-12-31 (Jack 12-30 답 6c · 6d): 공시를 기다리는 회사 (dvWait) 는 줄 1a 대신 줄 6c · 1년 치 수익률 옆에 가장 최근 배당이 그 전의 절반이 안 되면
  // 줄 6d (per.cut · data-div-cut)
  const per = oldDivPer(c);
  const perLine = per ? per.line : null;
  const perBars = typeof c.dvPer === "number";
  const dps3 = divAdj ? divAdj.d3 : c.dps3;
  const dpsTrend = (() => {
    const d3 = dps3;
    if (!d3 || d3[0] == null) return null;
    const [cur, prv, lwf] = d3;
    if (prv == null) return null;
    if (cur > prv * 1.03) return { w: "증가", col: C.teal };
    if (cur < prv * 0.97) return { w: "감소", col: C.coral };
    return { w: "유지", col: C.sub };
  })();


  // 매출↑ 이익 정체 플래그
  const revUp = c.rev[0] && c.rev[2] && c.rev[0] > c.rev[2] * 1.1;
  const niFlat = c.ni[0] != null && c.ni[2] != null && c.ni[0] <= c.ni[2] * 1.02;

  // 가격·실적 간극 — 최근 3개월 주가와 연간 실적 추세가 크게 어긋날 때만
  const gapNote = (() => {
    if (c.r3 == null) return null;
    const niYoY = c.ni[0] != null && c.ni[1] > 0 ? (c.ni[0] / c.ni[1] - 1) * 100 : null;
    if (c.r3 >= 15 && niYoY != null && niYoY <= 5)
      return `최근 3개월 주가는 +${c.r3}% 올랐지만 연간 실적 추세는 뚜렷이 개선되지 않았어요. 가격을 움직인 것이 실적보다 기대나 수급일 가능성을 염두에 둘 대목이에요.`;
    if (c.r3 <= -15 && niYoY != null && niYoY >= 10)
      return `실적은 좋아졌는데 3개월간 ${Math.abs(c.r3)}% 내렸어요. 시장이 무엇을 걱정하는지 살펴볼 만해요.`;   // 성적표와 같은 문장 (Jack, 2026-11-05)
    return null;
  })();

  // 밸류에이션 풋볼필드 — 여러 잣대에서 업종 내 위치 (p5~p95 스케일, 25~75% 상자)
  const peers = data.companies.filter((x) => x.s === c.s && !isPrefCode(x.t));   // #146: 우선주는 업종 비교에서 빼요 (같은 회사가 두 번)
  const psrOf = (x) => x.cap && x.rev && x.rev[0] > 0 ? x.cap * 1e4 / x.rev[0] : null;
  const mkPos = (ko, vals, v, fmt, dir) => {
    const arr = vals.filter((x) => x != null && isFinite(x)).sort((a, b) => a - b);
    if (v == null || !isFinite(v) || arr.length < 5) return null;
    const q = (pp) => { const i = pp * (arr.length - 1), lo = Math.floor(i), hi = Math.ceil(i); return arr[lo] + (arr[hi] - arr[lo]) * (i - lo); };
    const lo = q(0.05), hi = q(0.95);
    const span = hi - lo || 1;
    const below = arr.filter((x) => x < v).length;
    const rank = dir === "high" ? arr.length - below : below + 1;
    return { ko, v, fmt, pos: clamp((v - lo) / span, 0, 1), band: [clamp((q(0.25) - lo) / span, 0, 1), clamp((q(0.75) - lo) / span, 0, 1)],
      mid: clamp((q(0.5) - lo) / span, 0, 1), n: arr.length,
      sent: dir === "high" ? `업종 ${arr.length}개사 중 높은 쪽에서 ${rank}번째` : `업종 ${arr.length}개사 중 낮은 쪽에서 ${rank}번째` };
  };
  const ffRows = [
    c.lo && c.hi && c.price ? { ko: "52주 주가 위치", v: c.price, fmt: (x) => fmtShort(x) + "원", pos: clamp((c.price - c.lo) / ((c.hi - c.lo) || 1), 0, 1), band: null, mid: null,
      sent: `52주 범위(${fmtShort(c.lo)}~${fmtShort(c.hi)}원)의 ${Math.round(clamp((c.price - c.lo) / ((c.hi - c.lo) || 1), 0, 1) * 100)}% 지점` } : null,
    mkPos("PER", peers.map((x) => (x.per > 0 && x.per < 200 ? x.per : null)), c.per > 0 && c.per < 200 ? c.per : null, (x) => x.toFixed(1) + "배"),
    mkPos("PBR", peers.map((x) => (x.pbr > 0 && x.pbr < 20 ? x.pbr : null)), c.pbr > 0 && c.pbr < 20 ? c.pbr : null, (x) => x.toFixed(2) + "배"),
    mkPos("PSR (매출 대비)", peers.map((x) => { const ps = psrOf(x); return ps > 0 && ps < 50 ? ps : null; }), (() => { const ps = psrOf(c); return ps > 0 && ps < 50 ? ps : null; })(), (x) => x.toFixed(1) + "배"),
    mkPos("EV/EBITDA", peers.map((x) => (x.evE > 0 && x.evE < 60 ? x.evE : null)), c.evE > 0 && c.evE < 60 ? c.evE : null, (x) => x.toFixed(1) + "배"),
    mkPos("EV/매출", peers.map((x) => (x.evR > 0 && x.evR < 30 ? x.evR : null)), c.evR > 0 && c.evR < 30 ? c.evR : null, (x) => x.toFixed(2) + "배"),
    mkPos("P/현금흐름", peers.map((x) => (x.pcf > 0 && x.pcf < 60 ? x.pcf : null)), c.pcf > 0 && c.pcf < 60 ? c.pcf : null, (x) => x.toFixed(1) + "배"),
    c.dy > 0 ? mkPos("배당수익률", peers.map((x) => (x.dy > 0 ? x.dy : null)), c.dy, (x) => x.toFixed(1) + "%", "high") : null,
  ].filter(Boolean);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <button onClick={onBack} style={{ alignSelf: "flex-start", display: "inline-flex", alignItems: "center", gap: 5, border: HAIR, background: "#fff", borderRadius: 999, padding: "6px 12px", fontSize: 11.5, fontWeight: 700, color: C.sub, cursor: "pointer", fontFamily: FONT }}>
        <Ic name="back" size={12} color={C.sub} />기업 찾기
      </button>

      <Card>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 10, flexWrap: "wrap" }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
              <span style={{ fontSize: 20, fontWeight: 800, color: C.ink }}>{c.nk}</span>
              <span style={{ fontSize: 10.5, fontWeight: 800, color: "#fff", background: SEC(c.s).color, borderRadius: 999, padding: "3px 9px" }}>{SEC(c.s).ko}</span>
              <span style={{ fontSize: 10.5, color: C.faint }}>{c.t}</span>
            </div>
            {/* 과거 주가 기록 오류 (corp.json pxBad, Jack 2026-11-14): 베타 · 변동성 · 52주 · 수익률이 비어요 — 베타 줄 자리에 그 줄 한 번 */}
            {/* 2026-11-14 저녁 (Jack): 52주까지 비웠으면 그 줄, 52주는 보이면 베타 자리에 '이 숫자는 비워 두었어요' */}
            {/* 52주는 보이면 비운 두 숫자를 그 이름과 '—' 로 보이고 바로 밑에 짧은 줄 (pxBad 리뷰 2차: 줄이 가리킬 숫자가 보이게) */}
            {pxBad(c) ? (pxBadFull(c) ? <PxBadLine c={c} style={{ marginTop: 5 }} />
              : <><div data-px="beta" style={{ fontSize: 12, color: C.sub, lineHeight: 1.6, marginTop: 5 }}>β — · 연 변동성 —</div><PxBadOneLine c={c} field="beta" style={{ marginTop: 2 }} /></>)
              : volTxt && <Sub style={{ marginTop: 5 }}>{volTxt} (β {c.beta} · 연 변동성 {pc(c.vol, 0)})</Sub>}
            {/* 2026-12-08 (#182 켜는 PR): 고친 과거 주가로 만든 숫자(베타 · 변동성 · 52주 · 수익률)가 보이면 베타 줄 밑에 그 까닭 한 번 (corp.json pxAdj) */}
            <PxAdjLine c={c} style={{ marginTop: 4 }} />
            {heldInfo && heldInfo.length > 0 && (
              <div style={{ display: "flex", gap: 5, flexWrap: "wrap", marginTop: 7 }}>
                {heldInfo.map((h, i) => (
                  <span key={i} style={{ fontSize: 10.5, fontWeight: 800, color: C.apricotDeep, background: C.apricotSoft, borderRadius: 999, padding: "3px 9px" }}>
                    {h.slot}에 {h.pct != null ? h.pct.toFixed(0) + "%" : ""} 보유
                  </span>
                ))}
              </div>
            )}
          </div>
          <div style={{ textAlign: "right" }}>
            <div style={{ fontSize: 21, fontWeight: 800, color: C.ink, fontVariantNumeric: "tabular-nums" }}>{fmtWon(c.price)}</div>
            <div style={{ fontSize: 11, color: C.sub }}>시가총액 {c.cap ? c.cap.toFixed(1) + "조원" : "—"}{c.r3 != null && <> · 3개월 <b style={{ color: c.r3 >= 0 ? C.up : C.down }}>{c.r3 >= 0 ? "+" : ""}{c.r3}%</b></>}</div>
            {onCompare && <button onClick={onCompare} style={{ marginTop: 7, border: "1.5px solid " + C.ink, background: "#fff", color: C.ink, borderRadius: 999, padding: "5px 12px", fontSize: 11, fontWeight: 800, cursor: "pointer", fontFamily: FONT }}>같은 업종과 비교</button>}
          </div>
        </div>
      </Card>

      <Card>
        {/* 줄 4c (2026-12-30): 짧은 회계기간 회사 (shortC) 는 PER · EPS 가 비어요 — 보이지 않는 숫자의 기간은 cur 처럼 빼요 */}
        <H num="01" main="투자지표" sub={"밸류에이션 멀티플 · 업종 사분위 대비" + (cur || shortC ? "" : epsPeriodSub(c))} onWhy={() => setExplain("box")} />
        {/* DART 다시 읽기 뒤 (Jack, 2026-11-08): 재무제표를 원화가 아닌 통화로 공시한 회사(corp.json stmtCur)는 금액이 비어요 — 그 이유를 한 번 */}
        {/* 2026-11-19 (Jack): 마지막 확인 종가(pxd)로 실은 회사 — 가격 · 시가총액 · PER · PBR 이 그 종가의 것이라 그 날짜와 Jack 의 줄 */}
        <KrOwnCloseLine c={c} marketDate={data.pxDate} style={{ marginTop: 6 }} />
        <StmtCurLine c={c} style={{ marginTop: 6 }} />
        <UnitChkLine c={c} style={{ marginTop: 6 }} />
          {[c.vz, c.qz, c.mz, c.pz, c.lz].some((v) => v != null) && (
            <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 10, padding: "9px 11px", background: C.bg, border: HAIR, borderRadius: 8, alignItems: "center" }}>
              <button onClick={() => setExplain("factor")} style={{ background: "none", border: "none", padding: 0, fontSize: 10.5, fontWeight: 800, color: C.faint, cursor: "pointer", fontFamily: FONT }}>성향(팩터) ?</button>
              {[["vz", "가치"], ["qz", "퀄리티"], ["mz", "모멘텀"], ["pz", "규모"], ["lz", "저변동"]].map(([k, ko]) => c[k] == null ? null : (
                <span key={k} style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
                  <span style={{ fontSize: 10.5, color: C.sub }}>{ko}</span>
                  <span style={{ width: 40, height: 5, background: C.line, borderRadius: 3, position: "relative", display: "inline-block" }}>
                    <span style={{ position: "absolute", left: 0, top: 0, bottom: 0, width: c[k] * 0.4 + "px", background: c[k] >= 70 ? C.teal : c[k] >= 40 ? C.sub : C.line, borderRadius: 3 }} />
                  </span>
                  <b style={{ fontSize: 10.5, color: C.ink, fontVariantNumeric: "tabular-nums" }}>{c[k]}</b>
                </span>
              ))}
            </div>
          )}
        <Sub style={{ marginTop: 5 }}>주황 점이 이 회사, 파란 상자가 업종의 가운데 절반(25~75%)이에요.</Sub>
        <div className="mgrid" style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10, marginTop: 12 }}>
          <MTile label="PER" val={c.per != null ? c.per + "배" : "—"} onWhy={() => setExplain("per")}
            band={<QuartBand q={sec?.perQ} v={c.per} max={60} />}
            cap={c.per == null ? (cur || naC || shortC ? null : "적자이거나 데이터가 없어요") : sec?.perQ ? `업종 중간 ${sec.perQ[1]}배보다 ${c.per > sec.perQ[1] ? "높아요" : "낮아요"}` : "업종 표본 부족"} />
          <MTile label="PBR" val={c.pbr != null ? c.pbr + "배" : "—"} onWhy={() => setExplain("pbr")}
            band={<QuartBand q={sec?.pbrQ} v={c.pbr} max={8} />}
            cap={c.pbr == null ? (cur ? null : "데이터가 없어요") : sec?.pbrQ ? `업종 중간 ${sec.pbrQ[1]}배 · ROE와 함께 읽기` : "업종 표본 부족"} />
          <MTile label="EV/EBITDA" val={c.evE != null ? c.evE + "배" : "—"} onWhy={() => setExplain("evebitda")}
            band={<QuartBand q={sec?.evEQ} v={c.evE} max={40} />}
            cap={c.evE != null ? (sec?.evEQ ? `업종 중간 ${sec.evEQ[1]}배 · 부채 포함 기준` : "부채 포함 기업가치 기준") : FIN_SECS[c.s] ? "금융업은 미적용 지표예요" : cur || shortC ? null : "차입금·상각비 데이터 부족"} />
          <MTile label="P/영업현금흐름" val={c.pcf != null ? c.pcf + "배" : "—"} onWhy={() => setExplain("pocf")}
            band={<QuartBand q={sec?.pcfQ} v={c.pcf} max={40} />}
            cap={c.pcf != null ? (sec?.pcfQ ? `업종 중간 ${sec.pcfQ[1]}배 · 현금 기준 가격` : "실제 들어온 현금 기준") : cur || shortC ? null : "현금흐름 데이터가 없어요"} />
          <MTile label="ROE" val={pc(c.roe)} onWhy={() => setExplain("roe")}
            band={<div style={{ height: 16, fontSize: 10.5, color: C.faint, display: "flex", alignItems: "center" }}>업종 중간 {pc(sec?.roe)}</div>}
            cap={c.roe == null ? (cur || naC || shortC ? null : "데이터가 없어요") : `주주 돈 100원으로 연 ${c.roe}원${c.debt != null && c.debt > 200 ? " · 부채비율 " + c.debt + "% 감안" : ""}`} />
          {/* #287 (Jack 12-23 A2, line 1a): a stock whose 사업보고서 periods are under 12 months shows no per-period bars or 증가·감소·유지 here, only line 1a */}
          <MTile label="배당수익률" val={per && per.y != null ? pc(per.y) : pc(c.dy)} onWhy={() => setExplain("payout")}
            band={!perBars && dps3 && dps3[0] != null ? (<>
              <div style={{ height: 20, display: "flex", alignItems: "flex-end", gap: 3 }}>
                {[dps3[2], dps3[1], dps3[0]].map((v, i) => {
                  const mx = Math.max(...dps3.filter((x) => x != null), 1);
                  return v == null ? null : <div key={i} style={{ width: 14, height: Math.max((v / mx) * 18, 2), borderRadius: 2, background: i === 2 ? C.ink : "#C7CEDB" }} />;
                })}
                {dpsTrend && <span style={{ fontSize: 10, fontWeight: 800, color: dpsTrend.col, marginLeft: 5 }}>{dpsTrend.w}</span>}
              </div>
              {divAdj && divAdj.line && <div data-div-line="barsAdj" style={{ fontSize: 10.5, color: C.sub, lineHeight: 1.5 }}>{divAdj.line}</div>}
            </>) : perBars ? <div data-div-bars="perHidden" style={{ height: 16 }} /> : <div style={{ height: 16, fontSize: 10.5, color: C.faint, display: "flex", alignItems: "center" }}>3년 추이 데이터 없음</div>}
            cap={perLine ? <><span data-div-line={per.ui}>{perLine}</span>{per.cut ? <span data-div-cut="1">{" "}{per.cut}</span> : null}</> : perBars ? null : payout == null ? (cur || naC || shortC ? null : "배당이 없거나 이익 데이터가 없어요") : payout > 100 ? `배당성향 ${payout.toFixed(0)}% — 이익보다 커요` : `배당성향 ${payout.toFixed(0)}% · 3년 주당배당 기준`} />
        </div>
        {/* Jack 2026-12-30 (답 5a, 줄 5): PER · PBR · ROE 가 다 보이고 그 기간이 이 회사에 맞을 때 (repair.js krPeriodsShown), 이 회사의 분기로 */}
        <PeriodLine p={krPeriodsShown(c, perEnds, { per: c.per, pbr: c.pbr, roe: c.roe })} style={{ marginTop: 10 }} />
        {/* #262 (Jack, 2026-12-16 E1): PER · EPS · ROE blanked by the owners' profit check (nioNa): the tiles' "—" without a cap, his line here */}
        {/* 2026-12-30 (Jack 답 4 · 줄 4c): 짧은 회계기간으로 비운 회사 (shortC) — 타일의 "—" 밑 이유 없이, 이 줄 (shortLine) 한 번 */}
        <EpsFixLine corp={data} cos={[c]} show={c.per != null || c.roe != null || payout != null || naC || shortC} shortLine={FIX_PER_SHORT} style={{ marginTop: 10 }} />
        <button onClick={() => setExplain("trap")} style={{ marginTop: 14, background: C.apricotSoft, border: "none", borderRadius: 999, padding: "7px 14px", fontSize: 12, fontWeight: 800, color: C.apricotDeep, cursor: "pointer", fontFamily: FONT }}>싼 값이 오래 싼 값으로 남는 이유 →</button>
      </Card>

      <DiscSignals c={c} />

      <div className="cgrid2" style={{ display: "grid", gridTemplateColumns: cur || shortC ? "1fr" : "1fr 1fr", gap: 12 }}>
        {!cur && !shortC && <Card>
          <H num="02" main="3개년 실적 흐름" sub="매출·영업이익·순이익 · 사업보고서 기준" />
          {(() => {
            const r = c.rev, n = c.ni;
            if (!r || r.length < 3 || r[2] == null || r[0] == null) return null;
            const rUp = r[0] > r[2], nUp = n && n[0] != null && n[2] != null ? n[0] > n[2] : null;
            let v;
            if (rUp && nUp === true) v = "매출과 이익이 같이 늘고 있어요. 좋은 흐름이에요.";
            else if (rUp && nUp === false) v = "매출은 느는데 이익이 줄어요. 남는 장사인지 봐야 해요.";
            else if (!rUp && nUp === true) v = "매출은 줄었지만 이익은 늘었어요. 몸집 대신 수익성을 챙겼어요.";
            else if (!rUp && nUp === false) v = "매출도 이익도 줄고 있어요. 업황 탓인지 회사 탓인지가 관건이에요.";
            else return null;
            return <Verdict>{v}</Verdict>;
          })()}
          {c.rev[0] == null && c.ni[0] == null ? <Sub style={{ marginTop: 8 }}>{isForeignIssuer(c.t) || isPrefCode(c.t) || c.fy != null ? noStatementsText(c) : "재무제표 데이터가 아직 없어요. (파이프라인이 사업보고서를 못 찾은 종목이에요)"}</Sub> : (
            <>
              <div style={{ display: "flex", justifyContent: "space-around", marginTop: 12, gap: 6 }}>
                <Spark3 label="매출" arr={c.rev} />
                <Spark3 label="영업이익" arr={c.op} />
                <Spark3 label="순이익" arr={c.ni} />
              </div>
              <table style={{ width: "100%", borderCollapse: "collapse", marginTop: 14, fontFamily: FONT }}>
                <thead>
                  <tr>
                    {["", "매출", "영업이익", "순이익"].map((h, i) => (
                      <th key={i} style={{ padding: "5px 6px", fontSize: 10, color: C.faint, fontWeight: 700, textAlign: i === 0 ? "left" : "right", borderBottom: "1.5px solid " + C.line }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {[["당기", 0], ["전기", 1], ["전전기", 2]].map(([ko, i]) => (
                    <tr key={ko}>
                      <td style={{ padding: "6px", fontSize: 10.5, fontWeight: 700, color: C.sub }}>{ko}</td>
                      {[c.rev[i], c.op[i], c.ni[i]].map((v, j) => (
                        <td key={j} style={{ padding: "6px", fontSize: 11, fontWeight: 700, color: v != null && v < 0 ? C.coral : C.ink, textAlign: "right", borderBottom: "1px solid " + C.line, fontVariantNumeric: "tabular-nums" }}>
                          {fmtEok(v)}
                          {j > 0 && v != null && c.rev[i] > 0 && <span style={{ display: "block", fontSize: 9, color: C.faint, fontWeight: 400 }}>{(v / c.rev[i] * 100).toFixed(1)}%</span>}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              <Sub style={{ fontSize: 9.5, color: C.faint, marginTop: 4 }}>이익 칸의 작은 숫자는 그해 매출 대비 이익률이에요.</Sub>
              {revUp && niFlat && (
                <div style={{ marginTop: 10, fontSize: 11.5, color: C.apricotDeep, background: C.apricotSoft, borderRadius: 6, padding: "9px 11px", lineHeight: 1.6 }}>
                  매출은 성장했지만 이익이 따라오지 못했어요. 원가·비용 구조나 일회성 요인을 확인해볼 대목이에요.
                </div>
              )}
              {gapNote && (
                <div style={{ marginTop: 10, fontSize: 11.5, color: C.ink, background: C.bg, border: HAIR, borderRadius: 6, padding: "9px 11px", lineHeight: 1.6 }}>
                  {gapNote}
                </div>
              )}
            </>
          )}
        </Card>}
        <Card>
          <H num="03" main="업종 내 위치" sub="상대가치 지표 비교 · PER·PBR·PSR·EV/EBITDA" onWhy={() => setExplain("ff")} />
          {(() => {
            const sec = data.sectors[c.s] || {};
            let hi = 0, lo = 0;
            [["per", "perQ"], ["pbr", "pbrQ"], ["psr", "psrQ"], ["evE", "evQ"]].forEach(([k, q]) => {
              if (c[k] != null && sec[q] && sec[q][1] != null) (c[k] > sec[q][1] ? hi++ : lo++);
            });
            if (hi + lo < 2) return null;
            const v = hi > lo
              ? "여러 지표에서 업종 중간보다 비싸요. 그만한 이유가 있는지 볼 차례예요."
              : hi < lo
              ? "여러 지표에서 업종 중간보다 싸요. 싼 데는 이유가 있는지 먼저 보세요."
              : "지표마다 평가가 달라요. 이 업종에 맞는 지표부터 고르세요.";
            return <Verdict>{v}</Verdict>;
          })()}
          {ffRows.length === 0 ? <Sub style={{ marginTop: 8 }}>표시할 지표가 없어요. 데이터 갱신 후 채워져요.</Sub> : (
            <div style={{ marginTop: 6 }}>
              <div style={{ display: "flex", justifyContent: "flex-end", gap: 0, fontSize: 9, color: C.faint, paddingRight: 2 }}>
                <span style={{ width: "52%", display: "flex", justifyContent: "space-between" }}><span>낮음</span><span>높음</span></span>
              </div>
              {ffRows.map((r) => (
                <div key={r.ko} style={{ display: "flex", alignItems: "center", gap: 10, padding: "9px 0", borderBottom: "1px solid " + C.line }}>
                  <span style={{ width: 108, flexShrink: 0 }}>
                    <span style={{ display: "block", fontSize: 11.5, fontWeight: 800, color: C.ink }}>{r.ko}</span>
                    <span style={{ display: "block", fontSize: 12.5, fontWeight: 800, color: C.blue }}>{r.fmt(r.v)}</span>
                  </span>
                  <svg viewBox="0 0 200 16" style={{ flex: 1, height: 16, minWidth: 90 }}>
                    <line x1="3" y1="8" x2="197" y2="8" stroke={C.line} strokeWidth="2" />
                    {r.band && <rect x={3 + r.band[0] * 194} y="4" width={Math.max(2, (r.band[1] - r.band[0]) * 194)} height="8" rx="3" fill={C.blueSoft} />}
                    {r.mid != null && <line x1={3 + r.mid * 194} y1="3" x2={3 + r.mid * 194} y2="13" stroke={C.blue} strokeWidth="1.5" />}
                    <circle cx={3 + r.pos * 194} cy="8" r="5" fill={C.apricotDeep} stroke="#fff" strokeWidth="1.5" />
                  </svg>
                </div>
              ))}
              <Sub style={{ fontSize: 10.5, color: C.faint, marginTop: 8 }}>
                {ffRows.filter((r) => r.sent).map((r) => `${r.ko}: ${r.sent}`).join(" · ")}
              </Sub>
              <Sub style={{ fontSize: 10.5, color: C.faint, marginTop: 4 }}>파란 상자: 업종 25~75% 구간 · 파란 선: 중간값 · 주황 점: 이 회사. 낮다고 곧 싸다는 뜻은 아니에요.</Sub>
              <EpsFixLine corp={data} cos={[c]} show={ffRows.some((r) => r.ko === "PER")} />
            </div>
          )}
        </Card>
      </div>

      {GUIDES[c.s] && (
        <button onClick={() => setGuideOpen(true)} style={{ display: "flex", alignItems: "center", gap: 8, width: "100%", textAlign: "left", background: "#fff", border: "1.5px solid " + C.line, borderRadius: RAD.card, padding: "12px 16px", cursor: "pointer", fontFamily: FONT }}>
          <Bird mood="grow" size={30} />
          <span style={{ fontSize: 12.5, fontWeight: 800, color: C.ink }}>{GUIDES[c.s].ko} 업종 읽는 법</span>
          <span style={{ fontSize: 11, color: C.faint, marginLeft: "auto" }}>돈 버는 구조 · 사이클 · 지표 · 함정</span>
        </button>
      )}
      {guideOpen && <GuideReader id={c.s} onClose={() => setGuideOpen(false)} />}
      {/* 2026-12-30 (Jack 답 4 · 줄 4c: "hide ... the reverse DCF"): 짧은 회계기간 회사는 주가 분해 (04) 와 DCF (05) 칸이 없어요 — 둘 다 그 한
          기간의 순이익으로 계산해요 (이유는 투자지표 칸의 줄 4c). 주가 분해 줄의 조건은 tests/test_screen_check.py 가 그대로 확인해요 */}
      {!shortC && (<>
      {/* 과거 주가 기록 오류 (pxBad): 3년 주가 변화가 비어요 — '적자 구간이 있어서…' 같은 맞지 않는 이유 대신 칸이 없어요 (이유는 머리의 줄) */}
      {!cur && !pxBadFull(c) && !spNoFull(c) && <DecompCard c={c} setExplain={setExplain} corp={data} />}
      <DcfCard c={c} sharesM={sharesM} setExplain={setExplain} corp={data} />
      </>)}

      <div style={{ fontSize: 10.5, color: C.faint, textAlign: "center", lineHeight: 1.7, padding: "6px 0 20px" }}>
        <SiteFooterLine />
      </div>
    </div>
  );
}

// ---------------- 공시·재무 신호 (기업 페이지) ----------------
function DiscSignals({ c }) {
  const [mine, setMine] = useState(null);
  useEffect(() => { let ok = true; (async () => {
    const d = await loadDisc();
    if (!ok) return;
    setMine({
      failed: !!d.failed,
      ins: (d.insider || []).filter((x) => x.t === c.t).slice(0, 5),
      nps: (d.nps || []).find((x) => x.t === c.t) || null,
    });
  })(); return () => { ok = false; }; }, [c.t]);

  const fl = c.fl || {};
  const flags = [
    fl.cr != null && `유동비율 ${fl.cr}% — 1년 안에 갚아야 할 돈이 유동자산보다 많아요`,
    fl.icr != null && `이자보상배율 ${fl.icr}배 — 영업이익으로 이자를 다 감당하지 못하는 수준이에요`,
    fl.l3 && "3년 연속 순손실이 이어지고 있어요",
    fl.imp && "자본총계가 자본금보다 작아요 — 자본잠식 신호예요",
  ].filter(Boolean);
  const hasAny = flags.length > 0 || (mine && (mine.ins.length > 0 || mine.nps || mine.failed));
  if (!hasAny) return null;

  return (
    <Card style={{ borderLeft: "3px solid " + C.coral }}>
      <H main="짚고 갈 것" sub="공시·재무 신호 · 판단이 아니라 확인 목록" />
      {mine && mine.failed && <Sub style={{ marginTop: 8, color: "#8A5A16", fontWeight: 700 }}>{T_LOAD_FAIL.ko}</Sub>}
      {flags.length > 0 && (
        <div style={{ marginTop: 10, display: "flex", flexDirection: "column", gap: 6 }}>
          {flags.map((f, i) => (
            <div key={i} style={{ display: "flex", gap: 8, alignItems: "flex-start", fontSize: 12, color: C.ink, lineHeight: 1.55 }}>
              <Ic name="alert" size={14} color={C.coral} />
              <span>{f}</span>
            </div>
          ))}
          <Sub style={{ fontSize: 10.5, color: C.faint }}>직전 사업보고서 기준이에요. 신호는 위험의 단정이 아니라 확인해볼 항목이에요.</Sub>
          <IcrOffLine co={c} style={{ marginTop: 0 }} />
        </div>
      )}
      {mine && mine.nps && (
        <Sub style={{ marginTop: 10, fontSize: 12, color: C.ink }}>
          국민연금 보유 <b>{mine.nps.rt != null ? mine.nps.rt + "%" : "—"}</b>
          {mine.nps.chg != null && mine.nps.chg !== 0 && <span style={{ color: mine.nps.chg > 0 ? C.up : C.down }}> ({mine.nps.chg > 0 ? "+" : ""}{mine.nps.chg}%p)</span>}
          <span style={{ color: C.faint }}> · 5% 대량보유 보고 기준</span>
        </Sub>
      )}
      {mine && mine.ins.length > 0 && (
        <div style={{ marginTop: 10 }}>
          <div style={{ fontSize: 11, fontWeight: 800, color: C.sub }}>최근 내부자 보고</div>
          {mine.ins.map((x) => (
            <div key={x.rc} style={{ display: "flex", gap: 8, alignItems: "center", padding: "6px 0", borderBottom: "1px solid " + C.line, fontSize: 11.5 }}>
              <span style={{ width: 40, color: C.faint, fontVariantNumeric: "tabular-nums" }}>{x.d && x.d.length === 8 ? x.d.slice(4, 6) + "." + x.d.slice(6, 8) : x.d}</span>
              <span data-insider-name="1" style={{ flex: 1, color: C.ink }}>{x.nm}{x.pos ? ` · ${x.pos}` : ""}</span>
              <span style={{ fontWeight: 800, color: x.q > 0 ? C.up : C.down, fontVariantNumeric: "tabular-nums" }}>{(x.q > 0 ? "+" : "−") + Math.abs(x.q).toLocaleString()}주</span>
            </div>
          ))}
          <Sub style={{ fontSize: 10.5, color: C.faint, marginTop: 5 }}>전체 피드는 공시·수급 탭에서 볼 수 있어요 · 내부자 매매는 신호가 아니라 사실이에요</Sub>
        </div>
      )}
    </Card>
  );
}

// ---------------- 기업 비교 ----------------
// perEnds: data.json 의 사업보고서 기간 끝 기록 (CompanyView 와 같아요 · null 이면 줄 5 가 없어요)
export function CompareView({ data, baseT, onOpen, onBack, setExplain, perEnds = null }) {
  // #224 리뷰 B1: 기업 비교는 베타 밑 그 회사 칸에 고친 과거 주가의 줄을 말해요 — 나란히 놓는 회사는 고친 숫자를 다시 넣어 읽어요 (pxAdjFull)
  const base = pxAdjFull(data.companies.find((x) => x.t === baseT));
  const peers = useMemo(() => data.companies.filter((x) => x.s === base?.s && x.t !== baseT && !isPrefCode(x.t))     // #146: 우선주는 비교 후보에서 빼요
    .sort((a, b) => (b.cap || 0) - (a.cap || 0)), [data, base, baseT]);
  const [sel, setSel] = useState(() => peers.slice(0, 2).map((x) => x.t));
  if (!base) return <Card><Sub>데이터를 찾지 못했어요.</Sub></Card>;
  const cols = [base, ...sel.map((t) => pxAdjFull(data.companies.find((x) => x.t === t))).filter(Boolean)];
  const gb = new Map(cols.map((c) => [c.t, krGrowthBasis(c.g3, c.rev)]));      // 회사마다 매출 성장 계산 기준 (null: 모름)
  // Jack 2026-12-30 (답 5a, 줄 5): 회사마다 그 회사의 기간으로, PER · PBR · ROE 가 다 보이고 기간이 맞는 회사의 칸에만 (PBR 줄 바로 밑)
  const per5 = new Map(cols.map((c) => [c.t, krPeriodsShown(c, perEnds, { per: c.per, pbr: c.pbr, roe: c.roe })]));
  const sec = data.sectors[base.s] || {};
  const toggle = (t) => setSel(sel.includes(t) ? sel.filter((x) => x !== t) : sel.length < 3 ? [...sel, t] : sel);
  const F = {
    num: (v, d = 1, u = "") => v == null ? "—" : v.toFixed(d) + u,
    won: (v) => v == null ? "—" : fmtEok(v),
  };
  const ROWS = [
    ["시가총액", (c) => c.cap != null ? c.cap.toFixed(1) + "조" : "—", null],
    ["최근 매출", (c) => F.won(c.rev && c.rev[0]), null],
    // 매출 성장: 회사마다 계산 기준대로 (Jack, 2026-11-05: 최근 2년 연평균 · 최근 1년, '3년' 아님). 기준을 모르면 '—'.
    // 그 기준을 쓰는 회사가 있을 때만 그 줄이 생겨요. 0 은 부호 없이.
    ...[["y2", "매출성장(최근 2년 연평균)"], ["y1", "매출성장(최근 1년)"]]
      .filter(([b]) => cols.some((c) => gb.get(c.t) === b))
      .map(([b, label]) => [label, (c) => gb.get(c.t) === b ? (c.g3 > 0 ? "+" : "") + c.g3 + "%" : "—", null]),
    ["영업이익률", (c) => F.num(c.opm, 1, "%"), sec.opm != null ? sec.opm + "%" : "—"],
    ["ROE", (c) => F.num(c.roe, 1, "%"), sec.roe != null ? sec.roe + "%" : "—"],
    ["PER", (c) => F.num(c.per, 1, "배"), sec.perQ ? sec.perQ[1] + "배" : "—"],
    ["PBR", (c) => F.num(c.pbr, 2, "배"), sec.pbrQ ? sec.pbrQ[1] + "배" : "—"],
    ["EV/EBITDA", (c) => F.num(c.evE, 1, "배"), sec.evEQ ? sec.evEQ[1] + "배" : "—"],
    ["P/영업현금흐름", (c) => F.num(c.pcf, 1, "배"), sec.pcfQ ? sec.pcfQ[1] + "배" : "—"],
    ["배당수익률", (c) => F.num(c.dy, 1, "%"), null],
    ["베타 (시장 대비 출렁임)", (c) => F.num(c.beta, 2), null],
  ];
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <button onClick={onBack} style={{ alignSelf: "flex-start", display: "inline-flex", alignItems: "center", gap: 5, border: HAIR, background: "#fff", borderRadius: 999, padding: "6px 12px", fontSize: 11.5, fontWeight: 700, color: C.sub, cursor: "pointer", fontFamily: FONT }}>
        <Ic name="back" size={12} color={C.sub} />{base.nk}로 돌아가기
      </button>
      <Card>
        <H main="기업 비교" sub={`${SEC(base.s).ko} · 지표별 나란히 보기 · 최대 4개사`} onWhy={() => setExplain("cmp")} />
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 10 }}>
          {peers.slice(0, 12).map((x) => (
            <ChipBtn key={x.t} on={sel.includes(x.t)} onClick={() => toggle(x.t)}>{x.nk}</ChipBtn>
          ))}
        </div>
        <div className="mobOnly" style={{ display: "none", flexDirection: "column", gap: 10, marginTop: 14 }}>
          {cols.map((c, i) => (
            <div key={c.t} style={{ border: i === 0 ? "1.5px solid " + C.apricotDeep : HAIR, borderRadius: 10, padding: "12px 14px", background: "#fff" }}>
              <button onClick={() => onOpen(c.t)} style={{ background: "none", border: "none", padding: 0, cursor: "pointer", fontFamily: FONT, fontSize: 14, fontWeight: 800, color: C.ink }}>{c.nk}{i === 0 && <span style={{ marginLeft: 6, fontSize: 9.5, color: C.apricotDeep, fontWeight: 800 }}>기준</span>}</button>
              <div style={{ marginTop: 8 }}>
                {ROWS.map(([ko, fn, med]) => (
                  <React.Fragment key={ko}>
                    <div style={{ display: "flex", justifyContent: "space-between", gap: 10, padding: "5px 0", borderBottom: "1px solid " + C.line, fontSize: 11.5 }}>
                      <span style={{ color: C.sub }}>{ko}</span>
                      <span style={{ fontWeight: 800, color: C.ink, fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap" }}>{fn(c)}{med && <span style={{ marginLeft: 7, fontWeight: 400, color: C.faint }}>중간 {med}</span>}</span>
                    </div>
                    {ko === "PBR" && <PeriodLine p={per5.get(c.t)} style={{ marginTop: 4, marginBottom: 4 }} />}
                  </React.Fragment>
                ))}
                {/* 2026-11-14 저녁 (Jack): 52주는 보이는 회사의 '베타' 가 과거 주가 기록 오류로 비었으면, 그 회사 칸의 맨 끝 줄(베타) 바로 밑에 짧은 줄 */}
                <PxBadOneLine c={c} field="beta" style={{ marginTop: 6 }} />
                {/* 2026-12-08 (#182 켜는 PR): 고친 과거 주가로 만든 '베타' 가 보이면 그 회사 카드 끝에 그 까닭 (그 회사의 날짜라 회사마다) */}
                <PxAdjLine c={c} keys={["beta"]} style={{ marginTop: 6 }} />
              </div>
            </div>
          ))}
        </div>
        <div className="deskOnly" style={{ overflowX: "auto", marginTop: 14 }}>
          <table style={{ borderCollapse: "collapse", fontFamily: FONT, minWidth: 480, width: "100%" }}>
            <thead>
              <tr>
                <th style={{ textAlign: "left", padding: "7px 10px", fontSize: 10.5, color: C.faint, fontWeight: 700, borderBottom: "2px solid " + C.ink }}>지표</th>
                {cols.map((c, i) => (
                  <th key={c.t} style={{ padding: "7px 10px", borderBottom: "2px solid " + C.ink, background: i === 0 ? C.apricotSoft : "transparent" }}>
                    <button onClick={() => onOpen(c.t)} style={{ background: "none", border: "none", cursor: "pointer", fontFamily: FONT, fontSize: 12.5, fontWeight: 800, color: C.ink, padding: 0 }}>{c.nk}</button>
                  </th>
                ))}
                <th style={{ padding: "7px 10px", fontSize: 10.5, color: C.faint, fontWeight: 700, borderBottom: "2px solid " + C.ink }}>업종 중간값</th>
              </tr>
            </thead>
            <tbody>
              {ROWS.map(([ko, fn, med]) => (
                <React.Fragment key={ko}>
                  <tr>
                    <td style={{ padding: "8px 10px", fontSize: 11.5, fontWeight: 700, color: C.sub, borderBottom: "1px solid " + C.line }}>{ko}</td>
                    {cols.map((c, i) => (
                      <td key={c.t} style={{ padding: "8px 10px", fontSize: 12.5, fontWeight: 800, color: C.ink, textAlign: "center", borderBottom: "1px solid " + C.line, background: i === 0 ? C.apricotSoft : "transparent", fontVariantNumeric: "tabular-nums" }}>{fn(c)}</td>
                    ))}
                    <td style={{ padding: "8px 10px", fontSize: 11.5, color: C.faint, textAlign: "center", borderBottom: "1px solid " + C.line, fontVariantNumeric: "tabular-nums" }}>{med || "—"}</td>
                  </tr>
                  {/* Jack 2026-12-30 (답 5a, 줄 5): PBR 줄 밑, 그 회사 칸에만 그 회사의 기간 */}
                  {ko === "PBR" && cols.some((c) => !per5.get(c.t).why) && (
                    <tr data-period="5">
                      <td style={{ padding: "4px 10px" }} />
                      {cols.map((c, i) => (
                        <td key={c.t} style={{ padding: "4px 10px", verticalAlign: "top", background: i === 0 ? C.apricotSoft : "transparent" }}><PeriodLine p={per5.get(c.t)} style={{ marginTop: 0 }} /></td>
                      ))}
                      <td />
                    </tr>
                  )}
                </React.Fragment>
              ))}
              {/* 2026-11-14 저녁 (Jack): 52주는 보이는 회사의 '베타' 가 과거 주가 기록 오류로 비었으면, 베타 줄 바로 밑에 그 회사 칸에만 짧은 줄 */}
              {cols.some((c) => pxBad(c) && !pxBadFull(c)) && (
                <tr data-px="beta">
                  <td style={{ padding: "4px 10px" }} />
                  {cols.map((c, i) => (
                    <td key={c.t} style={{ padding: "4px 10px", verticalAlign: "top", background: i === 0 ? C.apricotSoft : "transparent" }}><PxBadOneLine c={c} field="beta" style={{ marginTop: 0 }} /></td>
                  ))}
                  <td />
                </tr>
              )}
              {/* 2026-12-08 (#182 켜는 PR): 고친 과거 주가로 만든 '베타' 가 보이는 회사 — 베타 줄 밑에 그 회사 칸에만 그 까닭 */}
              {cols.some((c) => pxAdjLineTexts(c, ["beta"]).length > 0) && (
                <tr data-px="adj">
                  <td style={{ padding: "4px 10px" }} />
                  {cols.map((c, i) => (
                    <td key={c.t} style={{ padding: "4px 10px", verticalAlign: "top", background: i === 0 ? C.apricotSoft : "transparent" }}><PxAdjLine c={c} keys={["beta"]} style={{ marginTop: 0 }} /></td>
                  ))}
                  <td />
                </tr>
              )}
            </tbody>
          </table>
        </div>
        <Sub style={{ marginTop: 10, fontSize: 10.5, color: C.faint }}>숫자가 큰 쪽이 항상 좋은 것도, 낮은 멀티플이 항상 싼 것도 아니에요. 차이가 나는 항목에서 이유를 묻는 것이 이 표의 사용법이에요.</Sub>
        <EpsFixLine many corp={data} cos={cols.filter((c) => c.per != null || c.roe != null)} show={cols.some((c) => c.per != null || c.roe != null)} />
        {/* 2026-11-19 (Jack): 비교하는 회사 중 마지막 확인 종가(pxd)로 실은 회사 — 이름 · 날짜와 Jack 의 줄 */}
        <KrOwnCloseListLine list={cols} />
        {/* 2026-12-30 (Jack 답 4 · 줄 4c): 비교하는 회사 중 짧은 회계기간으로 매출 · 이익과 그 숫자로 계산하는 지표를 비운 회사가 있으면 한 번 */}
        <PerShortListLine corp={data} cos={cols} />
        {/* 2026-11-08 (Jack): once, when a compared company files its statements in another currency (its numbers are blank):
            the first such company's currency (repair.js stmtCurOf) */}
        {/* 리뷰 #118 N7: 단위 확인에 걸린 회사는 통화 줄이 아니라 아래 단위 줄로 */}
        {cols.some((c) => stmtCurOf(c) && !unitHeld(c)) && <StmtCurLine c={cols.find((c) => stmtCurOf(c) && !unitHeld(c))} />}
        {/* 2026-11-13 (Jack): once, when a compared company's numbers were blanked by the unit check (corp.json unitChk) */}
        {cols.some(unitHeld) && <UnitChkLine c={cols.find(unitHeld)} />}
        {/* 2026-11-14 (Jack): once, when a compared company's price-history numbers were blanked (corp.json pxBad): its 베타 reads — */}
        {cols.some(pxBadFull) && <PxBadLine c={cols.find(pxBadFull)} />}
      </Card>
    </div>
  );
}

// ---------------- DCF 분석 ----------------
function Slider({ label, val, setVal, min, max, step, unit }) {
  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
        <span style={{ fontSize: 12, fontWeight: 700, color: C.ink }}>{label}</span>
        <span style={{ fontSize: 14, fontWeight: 800, color: C.blue }}>{val}{unit}</span>
      </div>
      <input type="range" min={min} max={max} step={step} value={val} onChange={(e) => setVal(+e.target.value)} style={{ width: "100%", accentColor: C.blue }} />
    </div>
  );
}

export function DcfCard({ c, sharesM, setExplain, corp }) {
  // 2026-11-08: 시작 순이익 · 주식 수도 EPS 와 같은 기준 (repair.js epsBase): 다시 읽기 전 파일은 예전 그대로(ni[0] · sharesM), 다시 읽은
  // 뒤에는 지배주주 순이익(nio3[0], 별도면 ni[0]) · epsIn.sh. 같은 기준이 없으면 채우지 않고(직접 입력) PER · EPS 줄을 보여요.
  const base = epsBase(c, 0);
  const basisBad = !!base && !!base.bad;
  const startNi = basisBad || !base ? null : base.ni;
  const startSh = basisBad ? null : !base || base.basis === "today" ? sharesM : base.sharesM;
  const auto = !basisBad && c.dcfReady && startNi != null && startSh;
  const [ni0, setNi0] = useState(auto ? startNi : "");
  const [shm, setShm] = useState(startSh ? Math.round(startSh * 10) / 10 : "");
  const [g1, setG1] = useState(clamp(Math.round(c.g3 ?? 10), -10, 25));
  const [fade, setFade] = useState(true);
  const [disc, setDisc] = useState(10);
  const [term, setTerm] = useState(2);
  const [saved, setSaved] = useState(false);
  useEffect(() => { (async () => {
    try { const raw = await store.get(KEY_DCF); const m = raw ? JSON.parse(raw) : {}; const s = m[c.t];
      if (s) { setNi0(s.ni0); setShm(s.shm); setG1(s.g1); setFade(s.fade); setDisc(s.disc); setTerm(s.term); } } catch (e) {}
  })(); }, [c.t]);

  const N = +ni0 || null, S = +shm || null;
  const val = dcfPerShare({ ni0: N, sharesM: S, g1, fade, disc, term });
  const gap = val && c.price ? (val / c.price - 1) * 100 : null;
  const rev0 = useMemo(() => reverseDcf({ price: c.price, ni0: N, sharesM: S, fade, disc, term }), [c.price, N, S, fade, disc, term]);
  // 수렴 칸이 켜져 있을 때(기본)의 문장 (data.js). 만들 수 없으면 리버스 DCF 칸을 빼고 console 에 남겨요 (빈 칸을 보여 주지 않게)
  const revText = rev0 && fade ? krRevDcfText(rev0) : null;
  const revNote = rev0 && fade && !rev0.edge ? krRevDcfNote(term) : null;
  const revBad = !!rev0 && fade && !revText;
  const rev = revBad ? null : rev0;
  useEffect(() => { if (revBad) console.warn(`[뱁새] 리버스 DCF 문장을 만들지 못해 칸을 뺐어요 (${c.t}): ${JSON.stringify(rev0)}`); }, [revBad, c.t, rev0]);
  // 리버스 DCF 옆의 매출 성장 문장 (Jack, 2026-11-05: 줄표 없이, 부호 없는 숫자로 늘었어요 · 줄었어요, 0.0% 면 거의 변하지 않았어요). 기준을 모르면 빼요.
  const growthLine = krGrowthDcfLine(c.g3, c.rev);

  // 민감도: 할인율 × 영구성장률
  const discs = [disc - 2, disc - 1, disc, disc + 1, disc + 2].filter((d) => d >= 5);
  const terms = [term - 1, term - 0.5, term, term + 0.5, term + 1].filter((t) => t >= 0);
  const grid = discs.map((d) => terms.map((tg) => (tg < d - 1 ? dcfPerShare({ ni0: N, sharesM: S, g1, fade, disc: d, term: tg }) : null)));
  const flat = grid.flat().filter((v) => v != null);
  const sensLo = flat.length ? Math.min(...flat) : null, sensHi = flat.length ? Math.max(...flat) : null;

  const save = async () => {
    try {
      const raw = await store.get(KEY_DCF); const m = raw ? JSON.parse(raw) : {};
      m[c.t] = { ni0: N, shm: S, g1, fade, disc, term, lo: sensLo, hi: sensHi, val };
      await store.set(KEY_DCF, JSON.stringify(m));
      setSaved(true); setTimeout(() => setSaved(false), 1600);
    } catch (e) {}
  };

  return (
    <Card>
      <H num="05" main="가정으로 계산하는 가치" sub="DCF(현금흐름할인) 모형 · 민감도 분석" onWhy={() => setExplain("dcf")} />
      <Sub style={{ marginTop: 3 }}>
        순이익을 현금흐름으로 근사한 <b style={{ color: C.ink }}>단순화 모형</b>입니다. 특정 가격을 제시하기 위한 것이 아니라, 가정이 바뀔 때 가치 추정이 얼마나 달라지는지 확인하는 도구예요.
        {!auto && " 이 종목은 자동 채움 데이터가 없어 직접 입력이 필요해요."}
      </Sub>

      <div className="cgrid2" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginTop: 14 }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 13 }}>
          <div style={{ display: "flex", gap: 10 }}>
            <label style={{ flex: 1 }}>
              <span style={{ fontSize: 11, fontWeight: 700, color: C.sub }}>시작 순이익 (억원)</span>
              <input type="number" value={ni0} onChange={(e) => setNi0(e.target.value)} placeholder="예: 3000"
                style={{ width: "100%", boxSizing: "border-box", border: "1.5px solid " + C.line, borderRadius: RAD.input, padding: "8px 9px", fontSize: 13, fontWeight: 800, color: C.ink, fontFamily: FONT, marginTop: 3 }} />
            </label>
            <label style={{ flex: 1 }}>
              <span style={{ fontSize: 11, fontWeight: 700, color: C.sub }}>주식 수 (백만주)</span>
              <input type="number" value={shm} onChange={(e) => setShm(e.target.value)} placeholder="예: 130"
                style={{ width: "100%", boxSizing: "border-box", border: "1.5px solid " + C.line, borderRadius: RAD.input, padding: "8px 9px", fontSize: 13, fontWeight: 800, color: C.ink, fontFamily: FONT, marginTop: 3 }} />
            </label>
          </div>
          <Slider label="향후 5년 이익 성장률 (연)" val={g1} setVal={setG1} min={-20} max={40} step={1} unit="%" />
          <label style={{ display: "flex", alignItems: "center", gap: 7, fontSize: 12, color: C.ink, fontWeight: 700, cursor: "pointer" }}>
            <input type="checkbox" checked={fade} onChange={(e) => setFade(e.target.checked)} style={{ width: 15, height: 15, accentColor: C.blue }} />
            성장률이 5년에 걸쳐 영구성장률로 수렴
          </label>
          <Slider label="할인율 (요구수익률)" val={disc} setVal={setDisc} min={6} max={16} step={0.5} unit="%" />
          <Slider label="영구성장률" val={term} setVal={setTerm} min={0} max={4} step={0.5} unit="%" />
          {disc <= term + 1 && <Sub style={{ color: C.coral, fontSize: 11 }}>할인율이 영구성장률에 너무 가까우면 값이 무한대로 발산해요. 할인율을 높이거나 영구성장률을 낮춰주세요.</Sub>}
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <div style={{ background: C.bg, borderRadius: RAD.card, padding: 16, border: HAIR }}>
            <div style={{ fontSize: 11, color: C.sub }}>이 가정에서의 모형값 (주당)</div>
            <div style={{ fontSize: 25, fontWeight: 800, color: C.ink, marginTop: 2 }}>{val ? fmtWon(val) : "—"}</div>
            {gap != null && (
              <div style={{ fontSize: 12, fontWeight: 800, marginTop: 3, color: gap >= 0 ? C.teal : C.coral }}>
                현재 주가 대비 {gap >= 0 ? "+" : ""}{gap.toFixed(0)}%
                <span style={{ color: C.faint, fontWeight: 400 }}> — 가정이 바뀌면 이 숫자도 바뀌어요</span>
              </div>
            )}
          </div>
          {rev && (
            <div style={{ background: C.apricotSoft, borderRadius: RAD.card, padding: 14, border: "1px solid " + C.apricot + "55" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                <span style={{ fontSize: 12, fontWeight: 800, color: C.apricotDeep }}>리버스 DCF</span>
                <button onClick={() => setExplain("rev")} style={{ fontSize: 9, color: C.apricotDeep, background: "#fff", border: "none", borderRadius: 999, width: 15, height: 15, cursor: "pointer", fontWeight: 800, fontFamily: FONT }}>?</button>
              </div>
              {fade ? (
                /* 수렴 칸이 켜져 있으면(기본) 2.0 '지금 가격이 가정하는 것'과 같은 계산이라 그 문장 그대로 (Jack, 2026-11-05, data.js krRevDcfText):
                   첫 문장은 마침표 없이 한 줄, 매출 문장(PR #47), 2.0 의 설명 줄(영구성장률). 줄은 2.0 처럼 낱말 사이에서만 바꿔요 (keep-all) */
                <div data-rev-dcf={rev.edge || "g"} style={{ fontSize: 12.5, color: C.ink, lineHeight: 1.65, marginTop: 5, wordBreak: "keep-all", overflowWrap: "break-word" }}>
                  {rev.edge ? revText
                    : <><b style={{ display: "block" }}>{revText}</b>{growthLine && <span style={{ display: "block", marginTop: 4 }}>{growthLine}</span>}
                      {revNote && <span data-rev-dcf-note="" style={{ display: "block", marginTop: 6, fontSize: 11, color: C.sub, lineHeight: 1.6 }}>{revNote}</span>}</>}
                </div>
              ) : (
                /* 수렴 칸을 끄면 5년 내내 같은 증가율이라 '첫해' 문장이 맞지 않아요: 예전 문장 그대로 */
                <div data-rev-dcf-flat={rev.edge || "g"} style={{ fontSize: 12.5, color: C.ink, lineHeight: 1.65, marginTop: 5 }}>
                  {rev.edge === "low" ? "지금 주가는 연 −30% 이하의 역성장을 가정해도 설명되지 않을 만큼 낮아요. 모형 밖의 이유(부채, 소송, 지배구조 등)를 봐야 해요."
                    : rev.edge === "high" ? "지금 주가를 정당화하려면 5년간 연 60%가 넘는 성장이 필요해요. 그만한 근거가 있는지가 질문이에요."
                    : <>지금 주가에는 <b>향후 5년 연 {rev.g.toFixed(1)}% 성장</b>(이후 {term}%)이 담겨 있어요.{growthLine ? " " + growthLine : null}</>}
                </div>
              )}
            </div>
          )}
          {N != null && N <= 0 && <Sub style={{ color: C.coral, fontSize: 11 }}>순이익이 0 이하라 이 단순 모형으로는 계산할 수 없어요. 흑자 전환 가정을 직접 입력해보거나, 이 회사엔 다른 지표가 필요해요.</Sub>}
          {/* 시작 순이익을 corp.json 에서 채웠을 때 (auto): PER · EPS 와 같은 순이익이에요 */}
          <EpsFixLine corp={corp} cos={[c]} show={!!corp && !!auto} force={basisBad} style={{ marginTop: 0 }} />
        </div>
      </div>

      {flat.length > 0 && (
        <div style={{ marginTop: 16 }}>
          <div style={{ fontSize: 12, fontWeight: 800, color: C.ink, marginBottom: 6 }}>민감도 — 할인율 × 영구성장률에 따라 (주당, 원)</div>
          <div style={{ overflowX: "auto" }}>
            <table style={{ borderCollapse: "collapse", fontSize: 11, fontFamily: FONT, minWidth: 380 }}>
              <thead><tr>
                <th style={{ padding: "5px 8px", color: C.faint, fontWeight: 700, textAlign: "left" }}>할인율↓ 영구성장→</th>
                {terms.map((tg) => <th key={tg} style={{ padding: "5px 8px", color: C.sub, fontWeight: 800 }}>{tg}%</th>)}
              </tr></thead>
              <tbody>
                {discs.map((d, i) => (
                  <tr key={d}>
                    <td style={{ padding: "5px 8px", color: C.sub, fontWeight: 800 }}>{d}%</td>
                    {terms.map((tg, j) => {
                      const v = grid[i][j];
                      let bgc = "#fff";
                      if (v != null && sensHi > sensLo) {
                        const tt = (v - sensLo) / (sensHi - sensLo);
                        const base = tt >= 0.5 ? C.up : C.down;
                        const a = Math.round((0.06 + Math.abs(tt - 0.5) * 2 * 0.34) * 255).toString(16).padStart(2, "0");
                        bgc = base + a;
                      }
                      const on = d === disc && tg === term;
                      return <td key={tg} style={{ padding: "5px 8px", textAlign: "right", background: bgc, border: on ? "1.5px solid " + C.ink : "1px solid " + C.line, fontWeight: on ? 800 : 500, color: C.ink, fontVariantNumeric: "tabular-nums" }}>{v ? fmtShort(v) : "—"}</td>;
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Sub style={{ fontSize: 10.5, color: C.faint, marginTop: 5 }}>붉은색일수록 모형값이 크고(우상단 방향), 푸른색일수록 작아요(좌하단 방향). 색은 크기의 표시일 뿐, 판단이 아니에요.</Sub>
          <button onClick={save} style={{ marginTop: 10, background: saved ? C.teal : C.blue, color: "#fff", border: "none", borderRadius: RAD.btn, padding: "10px 16px", fontSize: 12.5, fontWeight: 800, cursor: "pointer", fontFamily: FONT }}>
            {saved ? "저장됐어요" : "이 가정 저장하기 (다음에 이 종목을 열 때 불러와요)"}
          </button>
        </div>
      )}
    </Card>
  );
}

// ---------------- 루트 ----------------
const CORP_CSS = `
  @media (max-width: 880px) { .cgrid2 { grid-template-columns: 1fr !important } .cgrid4 { grid-template-columns: 1fr 1fr !important } }
  .cwrap svg, .cwrap svg text { user-select: none; -webkit-user-select: none; -moz-user-select: none; }
  @media (max-width: 880px) { .mgrid { grid-template-columns: 1fr 1fr !important } }
  @media (max-width: 480px) { .mgrid { grid-template-columns: 1fr !important } }
  @media (max-width: 880px) { .bchip { padding: 8px 14px !important; font-size: 12.5px !important } input[type="range"] { height: 30px } }
  @media (max-width: 880px) { .deskOnly { display: none !important } .mobOnly { display: flex !important } }
  .cwrap .chartbox { user-select: none; -webkit-user-select: none; }
`;

let DISC_CACHE = null;
async function loadDisc() {
  if (DISC_CACHE) return DISC_CACHE;
  const r = await loadJson("./disc.json", (d) => d && Array.isArray(d.insider));
  if (!r.ok) return { failed: true, insider: [], nps: [] };   // 실패는 캐시하지 않아요
  DISC_CACHE = r.data;
  return DISC_CACHE;
}

// 기업분석이 corp.json 을 받는 길 (CorpApp). #224 리뷰 B1 (2026-12-08): 고친 과거 주가로 만든 숫자는 그 줄을 말하는 기업분석 · 기업 비교에서만
// (CompanyView · CompareView 가 pxAdjFull 로 다시 읽어요) — 시장 지도 · 조건 검색 · 기업 찾기는 그 회사를 pxBad 였을 때처럼 읽어요 (고친 칸 '–' ·
// 순위와 업종 평균에서 빠져요). export: tests/test_kr_px_repair_app.py 가 이 길로 받아 그려 봐요 (#224 리뷰 2차).
export async function loadCorpView() {
  const r = await loadJson("./corp.json", (d) => d && Array.isArray(d.companies) && d.companies.length > 0);
  if (r.ok) corpPxAdjHold(r.data, "기업분석");
  if (r.ok) corpPerShortHold(r.data, "기업분석");     // 줄 4c: 줄 4c 전에 발행한 파일의 짧은 회계기간 회사도 다음 발행처럼 (data.js)
  return r;
}

// first: 2.0 의 종목 탭에서 연 회사 (shell.jsx 의 #corp=코드, v19.0c). 첫 화면이라 기록을 쌓지 않아요 — 뒤로 가면 2.0 으로 돌아가요.
export default function CorpApp({ jump, onJumpDone, lang, first, onFirstDone }) {
  const [state, setState] = useState({ st: "loading" });
  const [view, setViewRaw] = useState(() => (first ? { kind: "co", t: first } : { kind: "market" }));
  useEffect(() => { if (first && onFirstDone) onFirstDone(); }, []);
  const setView = (v) => { setViewRaw((prev) => { navPush(() => setViewRaw(prev)); return v; }); };
  const [heldMap, setHeldMap] = useState({});
  const [explain, setExplain] = useState(null);
  const [guideId, setGuideIdRaw] = useState(null);
  const setGuideId = (g) => { if (g) navPush(() => setGuideIdRaw(null)); setGuideIdRaw(g); };
  const [tries, setTries] = useState(0);
  const [pub, setPub] = useState(null);
  useEffect(() => {
    if (jump) { setView({ kind: "co", t: jump }); onJumpDone && onJumpDone(); }
  }, [jump]);

  useEffect(() => { (async () => {
    setState({ st: "loading" });
    setPub(null);
    const r = await loadCorpView();       // #224 리뷰 B1: 받은 뒤 고친 과거 주가의 칸을 빼 두어요 (위)
    setState(r.ok ? { st: "ready", data: r.data } : { st: "missing" });
    // v19.1c: 날짜 표시의 늦음 시각은 data.json 의 것 (같은 발행일 때만). 받는 동안은 4일 규칙, 받으면 다시 그려요.
    if (r.ok) setPub(await loadDataPublishFor(r.data.publishedAt));
  })(); }, [tries]);
  const stale = useMemo(() => (state.st === "ready" ? corpStaleArgs(state.data.publishedAt, pub, "기업분석") : null), [state, pub]);
  // 줄 5 (Jack 2026-12-30, 답 5a): 회사마다의 결산월을 확인하는 data.json 의 사업보고서 기간 끝 기록 — 같은 발행일 때만 (받는 중 · 못 받음 ·
  // 다른 발행이면 null: 줄 5 와 짧은 꼴이 없어요, 까닭은 console)
  const perEnds = useMemo(() => (state.st === "ready" ? periodEndsFor(state.data.publishedAt, pub, "기업분석") : null), [state, pub]);

  // 포트폴리오 보유 종목 맵 (읽기 전용)
  useEffect(() => { (async () => {
    try {
      const raw = await store.get(KEY_SLOTS); const slots = raw ? JSON.parse(raw) : [];
      const map = {};
      for (const meta of (Array.isArray(slots) ? slots : []).slice(0, 20)) {
        try {
          const praw = await store.get(KEY_SLOT(meta.id)); if (!praw) continue;
          const p = JSON.parse(praw); const hs = Array.isArray(p.holdings) ? p.holdings : [];
          const tot = hs.reduce((s, h) => s + (h.mw || 0), 0);
          hs.forEach((h) => {
            if (!h.t) return;
            (map[h.t] = map[h.t] || []).push({ slot: meta.name || "포트폴리오", pct: tot > 0 ? (h.mw || 0) / tot * 100 : null });
          });
        } catch (e) {}
      }
      setHeldMap(map);
    } catch (e) {}
  })(); }, []);

  if (state.st === "loading") return (
    <div style={{ minHeight: "50vh", display: "flex", alignItems: "center", justifyContent: "center", fontFamily: FONT }}>
      <div style={{ textAlign: "center" }}><Bird mood="data" size={64} /><div style={{ fontSize: 12.5, color: C.sub, marginTop: 8 }}>기업 데이터를 불러오는 중…</div></div>
    </div>
  );
  if (state.st === "missing") return <LoadFail lang={lang} onRetry={() => setTries(tries + 1)} />;

  const d = state.data;
  return (
    <div className="cwrap" style={{ maxWidth: 1140, margin: "0 auto", padding: "14px 16px 40px", fontFamily: FONT, color: C.ink }}>
      <style>{CORP_CSS}</style>
      {lang === "en" && (
        <div style={{ background: "#fff", border: HAIR, borderRadius: 10, padding: "10px 14px", marginBottom: 12, fontSize: 12, color: C.sub, lineHeight: 1.6 }}>
          This section is <b style={{ color: C.ink }}>Korean-only for now</b> — it reads Korean corporate filings and market data. The <b style={{ color: C.ink }}>Portfolio</b> tab is fully bilingual.
        </div>
      )}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12, gap: 8, flexWrap: "wrap" }}>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          <ChipBtn on={view.kind === "market"} onClick={() => setView({ kind: "market" })}>시장 지도</ChipBtn>
          <ChipBtn on={view.kind === "search" || view.kind === "co" || view.kind === "cmp"} onClick={() => setView({ kind: "search" })}>기업 찾기</ChipBtn>
          <ChipBtn on={view.kind === "screen"} onClick={() => setView({ kind: "screen" })}>조건 검색</ChipBtn>
          <ChipBtn on={view.kind === "guide"} onClick={() => setView({ kind: "guide" })}>산업 읽는 법</ChipBtn>
        </div>
        <DateBadge date={d.pxDate || d.asOf} publishedAt={d.publishedAt || d.asOf} staleAfter={stale && stale.staleAfter} nextPub={stale && stale.nextPub} suffix=" · 사업보고서는 직전 연도 기준" />
      </div>
      {view.kind === "market" && <MarketView data={d} heldMap={heldMap} onOpen={(t) => setView({ kind: "co", t })} setExplain={setExplain} stale={stale} perEnds={perEnds} />}
      {view.kind === "screen" && <ScreenerView data={d} onOpen={(t) => setView({ kind: "co", t })} setExplain={setExplain} perEnds={perEnds} />}
      {view.kind === "guide" && <GuideListView onRead={setGuideId} />}
      {view.kind === "search" && <SearchView data={d} heldMap={heldMap} onOpen={(t) => setView({ kind: "co", t })} />}
      {view.kind === "co" && <CompanyView data={d} t={view.t} heldInfo={heldMap[view.t]} onBack={() => setView({ kind: "search" })} onOpen={(t) => setView({ kind: "co", t })} onCompare={() => setView({ kind: "cmp", t: view.t })} setExplain={setExplain} aged={pub ? pub.aged : null} perEnds={perEnds} />}
      {view.kind === "cmp" && <CompareView data={d} baseT={view.t} onOpen={(t) => setView({ kind: "co", t })} onBack={() => setView({ kind: "co", t: view.t })} setExplain={setExplain} perEnds={perEnds} />}
      {view.kind === "market" && (
        <div style={{ fontSize: 10.5, color: C.faint, textAlign: "center", marginTop: 20, lineHeight: 1.7 }}>
          <SiteFooterLine />
        </div>
      )}
      <ExplainSheet id={explain} onClose={() => setExplain(null)} />
      {guideId && <GuideReader id={guideId} onClose={() => setGuideId(null)} />}
    </div>
  );
}
