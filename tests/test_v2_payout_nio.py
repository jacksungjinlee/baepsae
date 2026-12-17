# -*- coding: utf-8 -*-
"""배당 탭: 지배주주 순이익 검사가 올해 지배주주 순이익을 비워 배당성향 카드가 사라진 회사 (디자인 채팅 3, Jack 2026-12-17 · 오디텍).

Jack 의 줄 「공시된 지배주주 순이익이 다른 재무 숫자와 맞지 않아 배당성향을 비워 두었어요.」 (co.div.payoutNio) 이 카드 자리에 나와요
(company.js payoutNioOf): 한국 회사 · 정확한 데이터 · 올해 지배주주 순이익을 검사가 비움 (repair.js nioNa: #262 의 검사, 또는 #268 의
손 목록이 같은 길로) · 올해 현금배당이 0 보다 큼 (payoutIn 의 규칙). 회사 전체 순이익으로 대신 계산한 배당성향은 어디에도 없어요.
나오지 않는 곳: 배당을 주지 않은 회사 (엔케이젠바이오텍코리아 꼴), 회사 전체 순이익으로 계산한 회사 (E1 · nioMin.ok true), 검사가 비우지
않은 회사, 다른 줄이 이미 까닭을 말하는 회사 (공시 단위 확인), 미국 회사.
회사 줄은 #268 의 첫 발행 재현 (pxDate 2026-12-15) 의 오디텍 080520 값 그대로예요. 브라우저 화면은 tests/smoke_v2.py 가 봐요."""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
from test_nio_guard_app import NA_SHAPE, NODE, run  # noqa: E402

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")
LINE = "공시된 지배주주 순이익이 다른 재무 숫자와 맞지 않아 배당성향을 비워 두었어요."
PAY_LOSS = "순이익이 없거나 적자라 배당성향을 계산하지 않았어요."
PAY_OVER = "배당금이 순이익보다 많아 배당성향은 빼 두었어요."

# 오디텍 (080520) after #268's first publish (emulated on the 12-15 data): every year's owners' profit blanked by the hand list,
# the minority part cannot be measured (noCi), so PER · EPS · ROE blank and no epsIn; the 사업보고서 still pays 100원 a share.
ODITEK = """
      const oditek = (o) => { o.nio3 = [null, null, null]; o.nioChk = [2023, 2024, 2025]; o.ni = [8.9, 54.7, 29.5]; o.cash3 = [10.32, 10.58, 10.89];
        o.fy = 2025; o.nioMin = { ok: false, nci: 0.0, base: 8.9, pct: 0.0, why: 'noCi' }; delete o.epsIn; o.eps = null; o.per = null; o.roe = null;
        o.roeIn = undefined; };
      const oditekData = (s) => { s.eps = null; s.per = null; s.roe = null; s.fy = 2025; };
"""
PAGE = """
      const one = (fs_, fc, code = '005930') => { const L = LOAD(code, fs_, fc); const s = L.byT.get(code), co = L.coByT.get(code);
        const T = tabs(L, code), more = page(L, code, 'value-more'), earnMore = page(L, code, 'earn-more');
        return { nio: K.payoutNioOf(s, co), po: K.payout(s, co), why: K.payoutWhyOf(s, co),
          line: count(T.div, C2.co.div.payoutNio), lineAll: count(all(T) + more + earnMore, C2.co.div.payoutNio),
          card: ui(T.div, 'co-payout-nio'), lineUi: ui(T.div, 'co-payout-nio-line'), ring: ui(T.div, 'co-payout'),
          loss: count(T.div, C2.co.div.payoutLoss), over: count(T.div, C2.co.div.payoutOver), unit: ui(T.div, 'co-payout-unit'),
          // the line sits in the 배당성향 card's place: after 100만원어치, before the stats card
          order: [T.div.indexOf('co-million'), T.div.indexOf('co-payout-nio'), T.div.indexOf('co-div-stats')] }; };
"""


def test_the_line_is_jacks_approved_one():
    got = run("out = [C2.co.div.payoutNio, C2.co.div.payoutLoss, C2.co.div.payoutOver];")
    assert got == [LINE, PAY_LOSS, PAY_OVER]


def test_oditek_after_the_hand_list_gets_the_line_in_the_cards_place():
    """오디텍: 배당성향 카드(예전 78%: 틀린 지배주주 순이익 13.2억 기준)가 사라진 자리에 Jack 의 줄 한 번. 회사 전체 순이익(8.9억)으로 대신
    계산한 숫자도, '적자라' · '배당금이 순이익보다 많아' 줄도 없어요. 다른 탭 · 자세히에는 없어요."""
    got = run(ODITEK + PAGE + "out = one(oditekData, oditek);")
    assert got["nio"] is True and got["po"] is None and got["why"] is None, got
    assert got["line"] == 1 and got["lineAll"] == 1 and got["card"] == 1 and got["lineUi"] == 1, got
    assert got["ring"] == 0 and got["loss"] == 0 and got["over"] == 0 and got["unit"] == 0, got
    m, n, st = got["order"]
    assert 0 <= m < n and (st == -1 or n < st), got


def test_blanked_case_shape_of_262_gets_the_line():
    """#262 의 비움 꼴 (소수주주 몫 37.5% · 올해 현금배당 20억): 같은 줄."""
    got = run(NA_SHAPE + PAGE + "out = one(naData, naShape);")
    assert got["nio"] is True and got["line"] == 1 and got["card"] == 1 and got["ring"] == 0 and got["loss"] == 0, got


def test_no_line_where_it_would_not_be_true():
    got = run(ODITEK + NA_SHAPE + PAGE + """
      out = {
        // 배당을 주지 않은 회사 (엔케이젠바이오텍코리아 꼴: 현금배당 0) — 배당성향 카드가 원래 없어요
        noPay: one(oditekData, (o) => { oditek(o); o.cash3 = [0, 0, 0]; }),
        noCash: one(oditekData, (o) => { oditek(o); o.cash3 = [null, 10.58, 10.89]; }),
        // 회사 전체 순이익으로 계산한 회사 (E1 · 소수주주 몫 2% 미만): 카드가 있어요
        e1: one((s) => { s.eps = 385; s.per = 8.7; }, (o) => { o.nio3 = [null, null, null]; o.nioChk = [2023, 2024, 2025]; o.ni = [56.4, 69.8, 62.1];
          o.epsIn = { ni: 99.4, b: 't', p: 'ttm', sh: 25830298, how: 'chk' }; o.eps = 385; o.per = 8.7; o.cash3 = [28.32, 20.93, 0];
          o.nioMin = { ok: true, nci: 0.9, base: 56.4, pct: 1.6, why: 'small' }; }),
        // 검사가 비우지 않은 같은 회사: 배당성향 카드 그대로
        plain: one(() => {}, (o) => { naShape(o); delete o.nioMin; delete o.nioChk; o.nio3 = [80.0, 70, 60]; }),
        // 지난 해만 비운 회사 (E2): 올해 배당성향은 그대로
        older: one(() => {}, (o) => { o.nio3 = [80.0, 70, null]; o.ni = [80.0, 70, 60]; o.nioChk = [2023]; o.cash3 = [20, 18, 15]; }),
        // 공시 단위 확인 중인 회사: 그 줄이 카드 자리에 이미 있어요
        unit: one((s) => { s.unitChk = ['ni']; }, (o) => { naShape(o); o.unitChk = ['ni']; }),
        // nioChk 만 있고 nioMin 이 없는 줄 (모양이 다름): 비움으로 보지 않아요 (repair.js nioNa)
        noMin: one(naData, (o) => { naShape(o); delete o.nioMin; }),
      };""")
    for k in ("noPay", "noCash", "e1", "plain", "older", "unit", "noMin"):
        g = got[k]
        assert g["nio"] is False and g["line"] == 0 and g["lineAll"] == 0 and g["card"] == 0, (k, g)
    assert got["e1"]["ring"] == 1, got["e1"]                       # E1: the card on the whole company's profit, with its own line
    assert got["plain"]["ring"] == 1 and got["older"]["ring"] == 1, got
    assert got["unit"]["unit"] == 1, got["unit"]


def test_us_and_old_files_never_get_it():
    got = run(ODITEK + PAGE + """
      const L = LOAD('005930', oditekData, oditek); const co = L.coByT.get('005930'); const s = L.byT.get('005930');
      const us = L.data.stocks.find((x) => x.cls === 'us' && !x.etf);
      E.setDataShape({ stocks: [] });                    // a file before exact data (no divCheck): no line, as payoutWhyOf
      const old = K.payoutNioOf(s, co);
      E.setDataShape(L.data);
      out = { us: K.payoutNioOf(us, co), old, back: K.payoutNioOf(s, co), none: K.payoutNioOf(s, null), nos: K.payoutNioOf(null, co) };""")
    assert got == {"us": False, "old": False, "back": True, "none": False, "nos": False}, got
