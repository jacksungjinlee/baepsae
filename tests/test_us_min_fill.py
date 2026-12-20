# -*- coding: utf-8 -*-
"""#236 리뷰 1차 B1 (2026-12-20): 미국 최소 크기(성장 qrev · 수익성 qeq)는 usSize.pending 0 만으로 켜지지 않아요.

pending 은 아직 차례가 남은 회사만 세요. 답은 왔는데 그 줄이 없는 회사(noRow)는 세지 않아요. 야후가 TotalRevenue 를 뺀 12-08 부터 qrev 가
424 → 127 → 4 로 지워졌는데 pending 은 0 이었고, 그대로 켰으면 미국 성장 목록이 3곳으로 줄었을 거예요 (「분기 매출 25억원 이상」 아래).
그래서 이제 달러 재무제표 회사(cls us · ETF · 펀드 아님 · fcur 없음 · usFcurUnknown 아님)의 US_MIN_FILL_PCT(90%) 이상에 그 숫자가 있어야
켜져요. 그 아래면 목록과 줄은 예전 그대로이고 콘솔이 숫자와 함께 경고해요.

- 90% 아래 → 예전 그대로 (목록 · 줄 · usMinOf 없음) · 경고 · 90% 딱 → 켜짐 · 그 위 → 켜짐 (두 목록 모두)
- ETF · 펀드 · fcur · usFcurUnknown 은 세지 않아요 · 달러 회사가 없으면 켜지 않아요 · 아직 받는 중(pending)이 먼저예요
- 90% 는 발행 관문 줄 「미국 회사 크기」의 '채움이 90% 아래' 경고와 같은 수 · 같은 회사로 세요 (관문의 매출 · 자본 · 달러 회사 수와 맞춰 봐요)
- 화면: 종목 순위 카드도 90% 아래면 줄과 목록이 예전 그대로예요
"""
import json
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, ROOT)
from test_us_min_ranks import FILE, FIX, NODE, card, render, us  # noqa: E402,F401  (card: pytest fixture)
from test_v2_ranks import run  # noqa: E402
import validate_data as V  # noqa: E402

pytestmark = pytest.mark.skipif(NODE is None, reason="node 가 없어요")


def dollar_file(field, filled, total=100, extra=True):
    """달러 재무제표 회사 total 곳 (D000 …, ROE · 성장률은 위에서부터 높은 순) 중 앞의 filled 곳에만 field 가 있어요 (모두 최소 크기보다 커요).
    extra: 세지 않는 행 — ETF · 펀드 · 다른 통화(fcur) · 통화를 모름(usFcurUnknown 으로) — 모두 field 가 없어요."""
    rows = []
    for i in range(total):
        s = us(f"D{i:03d}", roe=90.0 - i * 0.5, g3=300.0 - i, cap=10.0 - i * 0.01)
        if i < filled:
            s[field], s[field + "D"] = 5_000_000_000, "2026-09-30"
        rows.append(s)
    if extra:
        rows += [us("ETF1", etf=True), us("FND1", fund=True), us("EUR1", roe=1.0, g3=1.0, fcur="EUR"), us("UNK1", roe=1.0, g3=1.0)]
    return rows


CASE = FILE + """const logs = []; console.info = (m) => logs.push('I ' + m); console.warn = (m) => logs.push('W ' + m);
const f = { fx: 1000, usSize: { v: 1, pending: PEND, blank: {} }, usFcurUnknown: ['UNK1'] };
out = { st: K.usMinState(S, 'us', CID, f), fill: K.usMinFill(S, FIELD, f), min: !!K.usMinOf(S, 'us', CID, f),
  rows: ts(K.critList(S, 'us', CID, null, f)), cs: K.critState(S, 'us', CID, null, f), pct: K.US_MIN_FILL_PCT,
  logs: logs.filter((l) => l.includes('(us)') && l.includes(CID + ' list')) };"""


@pytest.mark.parametrize("cid,field", [("growth", "qrev"), ("profit", "qeq")])
def test_a_us_minimum_waits_while_its_figure_is_on_under_90_percent_of_the_dollar_filers(cid, field):
    def case(filled, pending=0, **kw):
        stocks = dollar_file(field, filled, **kw)
        return run(CASE, S=stocks, PEND=pending, CID=cid, FIELD=field), stocks
    low, stocks = case(89)
    every = [s["t"] for s in stocks if not s.get("etf") and not s.get("fund")]          # 예전 목록: 기준값이 있는 모든 행 (ROE · 성장률 순)
    assert low["pct"] == 90 and low["fill"] == {"n": 89, "base": 100}, low                # ETF · 펀드 · fcur · usFcurUnknown 은 세지 않아요
    assert low["st"] == "lowFill" and low["min"] is False and low["cs"] == "rows", low
    assert low["rows"] == every, low["rows"][-6:]                                       # 예전 그대로: 빈 칸 · fcur · 모름 회사도 남아요
    assert any(l.startswith("W ") and f"keeps no minimum size (no line), as before: only 89 of 100 US companies with dollar statements have {field} (89.0%, under 90%)" in l
               for l in low["logs"]), low["logs"]
    assert not any("leaves out" in l for l in low["logs"]), low["logs"]
    edge, _ = case(90)                                                                    # 딱 90%: 켜져요
    assert edge["st"] == "on" and edge["min"] is True and edge["fill"] == {"n": 90, "base": 100}, edge
    assert edge["rows"] == every[:90], edge["rows"][-3:]                                  # 숫자가 없는 10곳과 fcur · 모름 행이 빠져요
    assert any(l.startswith("I ") and f"applies the US minimum" in l and f"90 of 100 US companies with dollar statements have {field} (90.0%)" in l
               for l in edge["logs"]), edge["logs"]
    more, _ = case(91)
    assert more["st"] == "on" and more["rows"] == every[:91], more
    wait, _ = case(50, pending=3)                                                         # 아직 받는 중이 먼저예요 (그 줄 그대로)
    assert wait["st"] == "pending" and wait["min"] is False, wait
    none, _ = case(0)                                                                     # 아무도 없으면 예전처럼 noFigure
    assert none["st"] == "noFigure", none


def test_the_fill_counts_only_dollar_filers_and_none_of_them_means_off():
    fcur_only = [us("EUR1", roe=5.0, qeq=5_000_000_000, qeqD="2026-09-30", fcur="EUR")]   # 숫자는 있지만 달러 회사가 없어요
    got = run(FILE + """const f = { fx: 1000, usSize: { v: 1, pending: 0 } }; console.warn = () => {}; console.info = () => {};
out = { st: K.usMinState(S, 'us', 'profit', f), fill: K.usMinFill(S, 'qeq', f), noArr: K.usMinFill(null, 'qeq', f),
  unk: K.usMinFill(W, 'qeq', { usFcurUnknown: ['B'] }), str: K.usMinFill(U, 'qeq', null) };""",
              S=fcur_only, W=[us("A", qeq=1.0), us("B")], U=[us("A", qeq="5000"), us("B", qeq=True), us("C", qeq=1.0)])
    assert got["st"] == "lowFill" and got["fill"] == {"n": 0, "base": 0} and got["noArr"] == {"n": 0, "base": 0}, got
    assert got["unk"] == {"n": 1, "base": 1}, got                                         # 통화를 모르는 회사는 세지 않아요
    assert got["str"] == {"n": 1, "base": 3}, got                                         # 숫자만 세요 (글자 '5000' · true 는 빈 칸)


def test_the_90_percent_is_the_gate_rows_and_counts_the_same_companies():
    ranks = open(os.path.join(ROOT, "src", "v2", "ranks.js"), encoding="utf-8").read()
    pct = re.search(r"export const US_MIN_FILL_PCT = (\d+);", ranks).group(1)
    assert float(pct) == V.US_SIZE_FILL_WARN == 90.0                                       # 관문의 '채움이 90% 아래' 경고와 같은 수
    stocks = dollar_file("qrev", 95) + [us("NEG", qrev=1, qrevD="2026-09-30", qeq=-5, qeqD="2026-09-30")]
    for s in stocks[:80]:
        s["qeq"], s["qeqD"] = 7_000_000_000, "2026-09-30"
    data = {"usPxDate": "2026-12-18", "fx": 1000.0, "usFcurUnknown": ["UNK1"], "stocks": stocks,
            "usSize": {"v": 1, "unit": "USD", "usd": 101, "qrev": 96, "qeq": 81, "pending": 0, "why": {"qrev": {"noRow": 5}, "qeq": {"noRow": 20}}}}
    rep = V.Report()
    V.check_us_size(rep, data)
    val = rep.rows[0][1]
    m = re.match(r"(?:.*? · )?매출 (\d+) · 자본 (\d+) / 달러 재무제표 회사 (\d+) ", val)
    assert m, val
    got = run(FILE + """console.warn = () => {}; console.info = () => {};
out = [K.usMinFill(D.stocks, 'qrev', D), K.usMinFill(D.stocks, 'qeq', D), K.usMinState(D.stocks, 'us', 'growth', D), K.usMinState(D.stocks, 'us', 'profit', D)];""", D=data)
    assert [got[0]["n"], got[1]["n"], got[0]["base"]] == [int(m.group(1)), int(m.group(2)), int(m.group(3))] == [96, 81, 101], (got, val)
    assert got[2:] == ["on", "lowFill"], got                                              # 매출 95.0% 켜짐 · 자본 80.2% 꺼짐
    assert rep.rows[0][3] == "WARN" and "채움이 90% 아래" in val, val                      # 관문은 같은 날 경고해요
    assert "채움이 90% 아래인 자본 칸은 앱의 미국 최소 크기 꺼짐" in val and "앱의 미국 최소 크기가 켜지면 목록에서 빠져요" in val, val


@pytest.mark.parametrize("cid,field,tail", [("growth", "qrev", " · 분기 매출 25억원 이상)예요."), ("profit", "qeq", " · 자본 100억원 이상)예요.")])
def test_the_rank_card_keeps_its_line_and_list_as_before_under_90_percent(card, cid, field, tail):
    with open(os.path.join(FIX, "data.json"), encoding="utf-8") as f:
        plain = json.load(f)
    before = render(card, plain, crit=cid)
    base = [s["t"] for s in plain["stocks"] if s.get("cls") == "us" and not s.get("etf") and not s.get("fund") and not s.get("fcur")]
    need = -(-90 * len(base) // 100)                                                      # 90% 가 되는 가장 작은 수 (올림)

    def filled(n):
        data = json.loads(json.dumps(plain))
        data["fx"] = data.get("fx") or 1400.0
        keep = set(base[:n])
        for s in data["stocks"]:
            if s["t"] in keep:
                s[field], s[field + "D"] = 50_000_000_000, "2026-09-30"
        data["usSize"] = {"v": 1, "unit": "USD", "pending": 0}
        return data
    under, at = render(card, filled(need - 1), crit=cid), render(card, filled(need), crit=cid)
    assert len(base) > 50 and before["rows"], (len(base), before)
    assert under == before, under                                                         # 90% 아래: 줄도 목록도 예전 그대로
    assert len(at["lines"]) == 1 and at["lines"][0].endswith(tail), at["lines"]           # 딱 90%: 최소 크기와 그 줄
    assert set(at["rows"]) <= set(base[:need]), at["rows"]                                # 숫자가 없는 회사는 빠져요
