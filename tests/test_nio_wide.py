# -*- coding: utf-8 -*-
"""더 넓은 지배주주 순이익 검사 (2026-12-17 · Jack 12-16 저녁 답 4 · 12-17 낮 답 3 · fetch_data.py nio_nomin · nio_check_wide ·
nio_guard 의 까닭 "nomin" · 다시 읽기 nio3 · nio_minority 의 pl0 · validate_data.py 지배주주 순이익 검사 줄).

#262 의 합계 검사(지배주주 + 비지배지분 = 당기순이익)는 비지배지분 순이익 줄이 있을 때만 돌아서, 소수주주가 아예 없는 사업보고서의 틀린
지배주주 순이익(총포괄이익을 지배주주 줄에 적음 · 자릿수 실수 · 계속영업 몫만)을 보지 못했어요. 소수주주를 하나도 보이지 않는 해는
지배주주 순이익 = 당기순이익이어야 해요 — 연결 · 별도 모두. 걸린 해는 #262 와 같은 길이에요 (올해: 소수주주 몫이 작으면 E1 · 아니면
비움 줄, 지난 해: 그 해만 · E2). 비지배지분 순이익 줄이 0 이면 소수주주 몫이 작아요 (12-17 낮 답 3: E1). 발행을 멈추지 않아요 (관문은 경고만).
픽스처 tests/fixtures/dart_nio_wide_samples.json 은 실제 2025 사업보고서의 줄이에요 (네트워크 없음 · 2026-12-16 점검 · 12-17 시험).
dart_nio_hand_samples.json · dart_nio_samples.json 은 #268 · #262 의 픽스처를 그대로 함께 써요."""
import copy
import datetime as dt
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402


def _load(name):
    with open(os.path.join(ROOT, "tests", "fixtures", name), encoding="utf-8") as fh:
        return json.load(fh)["statements"]


ST = {**_load("dart_nio_samples.json"), **_load("dart_nio_hand_samples.json"), **_load("dart_nio_wide_samples.json")}
# 2026-12-16 발행본의 주식 수 (corp.json epsIn.sh) — 주당이익 부호 검사가 쓰는 곳만
SH = {"009320": 49299770, "075180": 19200000, "080520": 11322417, "182400": 72342431, "302430": 9803208, "494120": 15259764,
      "019990": 9756088, "049630": 23365139}


def fin_of(t):
    f = F.parse_dart_list(copy.deepcopy(ST[t]["rows"]))["_fin"]
    if ST[t].get("fs") == "OFS":
        f["fs"] = "OFS"                    # dart_financials 가 적는 칸 (별도 재무제표)
    return f


def old_cache(f):
    """#262 전에 저장된 캐시 항목처럼 (증거 nioEv 없이)"""
    return {k: v for k, v in f.items() if k != F.NIO_EV_KEY}


def stock(t, fy=2025, cls="kr"):
    return {"t": t, "nk": f"회사{t}", "cls": cls, "fy": fy, "shr": SH.get(t, 10_000_000), "price": 5000.0}


def guard(ts, fm=None, **k):
    fm = fm or {t: fin_of(t) for t in ts}
    kr = [stock(t) for t in ts]
    rec = F.nio_guard(kr, fm, {}, must=k.pop("must", ()), **k)
    return kr, fm, rec


def nomin_fin(nio3, ni, fs=None, hyb=None, x=0, b=0.0, m=None, c=None):
    f = {"nio3": list(nio3), "ni": list(ni), "eq": 500.0, "eqo": 500.0, "nciBs": None, "nciPl": None,
         F.NIO_EV_KEY: {"m": m, "e": [1.0, 1.0, 1.0], "c": c, "b": b, "x": x}}
    if fs:
        f["fs"] = fs
    if hyb:
        f["hyb"] = hyb
    return f


# ── 1. 실제 사업보고서: 소수주주가 없는 해의 지배주주 순이익 = 당기순이익 ─────────────────────
@pytest.mark.parametrize("t, bad", [
    ("0007C0", {2}),          # 아크릴 2023: 자릿수 실수 (−496.3 · 전체 −49.6)
    ("001260", {1, 2}),       # 남광토건 2024 · 2023 (2023 은 0.2억 — 12-17 의 작은 여섯 가운데 하나)
    ("025560", {1, 2}),       # 미래산업: 계속영업 몫만
    ("302430", {0, 1, 2}),    # 이노메트리: 총포괄이익을 지배주주 줄에
    ("080520", {0, 1, 2}),    # 오디텍 (재무상태표 비지배지분 줄 하나만 · 0)
    ("075180", {0, 1, 2}),    # 새론오토모티브
    ("009320", {0, 1, 2}),    # 아진전자부품 (재무상태표 비지배지분 줄 하나만 · 0)
])
def test_filings_with_no_minority_line_are_now_checked(t, bad):
    f = fin_of(t)
    assert F.nio_nomin(f) == [True, True, True]
    w = F.nio_check_wide(f)
    assert set(w["bad"]) == bad and w["seen"] == [0, 1, 2] and w["skip"] == []
    assert all(v == F.NIO_WIDE_WHY for v in w["bad"].values())
    r = F.nio_check(f)                        # #262 의 합계 검사는 비지배지분 순이익 줄이 없어 돌지 않아요 (주식 수가 있으면 주당이익 부호만 — 몇 해)
    assert r["sum"] == [] and r["bad"] == {}


@pytest.mark.parametrize("t", ["014950", "022220", "036170"])
def test_a_minority_profit_line_of_zero_means_no_minority(t):
    # 삼익제약 · 티케이지애강 · 에이치엠넥스: 비지배지분 순이익 줄이 세 해 모두 0.0 — 그해 소수주주가 없어요 (#262 의 합계 검사도 잡아요)
    f = fin_of(t)
    assert f[F.NIO_EV_KEY]["m"] == [0.0, 0.0, 0.0]
    assert F.nio_nomin(f) == [True, True, True]
    assert set(F.nio_check_wide(f)["bad"]) == {0, 1, 2}
    assert set(F.nio_check(f)["bad"]) == {0, 1, 2}


def test_years_with_a_minority_are_left_to_the_262_rule():
    # 에너토크 · 재영솔루텍: 2024 · 2023 은 비지배지분 순이익이 있어요 (−0.5 · −0.7 / 1.2 · −2.4) — 올해만 봐요
    for t in ("019990", "049630"):
        f = fin_of(t)
        assert F.nio_nomin(f) == [True, False, False], t
        assert F.nio_check_wide(f)["bad"] == {0: F.NIO_WIDE_WHY}, t
    # 알체라: 소수주주가 있어요 (2023 자릿수 실수는 #262 의 합계 검사가 맡아요 · 손 목록에 남아요)
    f = fin_of("347860")
    assert F.nio_nomin(f) == [False, False, False] and F.nio_check_wide(f)["bad"] == {}
    assert F.nio_check(f)["bad"] == {2: "sum"}
    assert not F.nio_wide_suspect(f)                  # 올해는 맞아 더 넓은 검사가 다시 받지 않아요
    # HEM파마: 올해만 소수주주 (2025 비지배지분 1.2) · 2023 은 두 검사가 함께 잡아요
    f = fin_of("376270")
    assert F.nio_nomin(f) == [False, True, True] and F.nio_check_wide(f)["bad"] == {2: F.NIO_WIDE_WHY}
    assert F.nio_check(f)["bad"][2] == "sum"


def test_a_minority_that_left_during_the_year_is_not_caught():
    # SFA반도체 2025: 해 말 비지배지분 0 · 지난해 말 11.5억 (해 중간에 나감) — 소수주주가 있던 해라 보지 않아요
    f = fin_of("036540")
    assert f[F.NIO_EV_KEY]["b"] == 11.5 and f["nciBs"] == 0.0
    assert F.nio_nomin(f) == [False, False, False] and F.nio_check_wide(f) == {"bad": {}, "seen": [], "skip": []}
    assert F.nio_wide_suspect(f)                     # 캐시 값만으로는 볼 만해 보여요 — 그래서 증거 없이는 판정하지 않고 다시 받아요


def test_a_minority_only_in_an_older_year_limits_the_check_to_the_other_years():
    # 큐리오시스: 2023 에만 비지배지분 (−1.1) — 2025 · 2024 만 봐요
    f = fin_of("494120")
    assert F.nio_nomin(f) == [True, True, False]
    assert F.nio_check_wide(f)["bad"] == {0: F.NIO_WIDE_WHY, 1: F.NIO_WIDE_WHY}


def test_this_year_with_a_blank_minority_profit_line():
    # 엔케이젠바이오텍코리아 2025: 비지배지분 줄이 둘 (x 2) 이지만 올해 칸이 비어 있어요 · 지난해 말 비지배지분 0 — 올해만 봐요
    f = fin_of("182400")
    assert f[F.NIO_EV_KEY]["x"] == 2 and f[F.NIO_EV_KEY]["m"] is None and f["nciPl"] is None
    assert F.nio_nomin(f) == [True, False, False]
    assert F.nio_check_wide(f)["bad"] == {0: F.NIO_WIDE_WHY}


def test_separate_statement_with_two_different_minority_lines_is_not_caught():
    # 디지캡 (별도 재무제표): 비지배지분 줄이 다섯 (값이 다른 줄이 둘이라 nioEv m 을 못 읽어요) — 2024 · 2023 은 보지 않아요 (손 목록 #268 은
    # 별도 재무제표라 비우지 않고 크게 남겨요 — 그대로). 올해는 보지만 맞아요.
    f = fin_of("197140")
    assert f["fs"] == "OFS" and f[F.NIO_EV_KEY]["x"] == 5 and f[F.NIO_EV_KEY]["m"] is None
    assert F.nio_nomin(f) == [True, False, False]
    assert F.nio_check_wide(f) == {"bad": {}, "seen": [0], "skip": []}


def test_the_tolerance_is_one_tenth_and_blank_cells_are_not_checked():
    assert F.nio_check_wide(nomin_fin([10.1, 5.0, 3.0], [10.0, 5.0, 3.0]))["bad"] == {}      # 0.1억: 반올림
    assert F.nio_check_wide(nomin_fin([10.2, 5.0, 3.0], [10.0, 5.0, 3.0]))["bad"] == {0: "nomin"}
    assert F.nio_check_wide(nomin_fin([-10.2, 5.0, 3.0], [-10.0, 5.0, 3.0]))["bad"] == {0: "nomin"}
    w = F.nio_check_wide(nomin_fin([None, 5.0, 9.0], [10.0, None, 3.0]))
    assert w == {"bad": {2: "nomin"}, "seen": [2], "skip": []}


def test_hybrid_payouts_taken_off_the_owners_line_still_add_up():
    h = {"ok": True, "eq": 100.0, "dist": 5.0, "dist3": [5.0, 5.0, 5.0]}
    assert F.nio_check_wide(nomin_fin([95.0, 45.0, 40.0], [100.0, 50.0, 40.0], hyb=h))["bad"] == {}       # 지배주주 + 분배 = 전체
    assert F.nio_check_wide(nomin_fin([94.0, 45.0, 40.0], [100.0, 50.0, 40.0], hyb=h))["bad"] == {0: "nomin"}
    assert not F.nio_wide_suspect({**nomin_fin([95.0, 45.0, 40.0], [100.0, 50.0, 40.0], hyb=h), F.NIO_EV_KEY: None})
    # 어디 몫인지 모르는 신종자본증권: 보지 않고 세요 (skip)
    w = F.nio_check_wide(nomin_fin([94.0, 45.0, 40.0], [100.0, 50.0, 40.0], hyb={"ok": False}))
    assert w == {"bad": {}, "seen": [], "skip": [0, 1, 2]}


def test_without_the_three_year_evidence_nothing_is_judged():
    for t in ("302430", "0007C0", "080520"):
        f = fin_of(t)
        assert F.nio_nomin(old_cache(f)) == [False, False, False]
        assert F.nio_check_wide(old_cache(f)) == {"bad": {}, "seen": [], "skip": []}
        ev = {k: v for k, v in f[F.NIO_EV_KEY].items() if k != "x"}            # 증거는 있는데 x 칸이 없는 해석
        assert F.nio_nomin({**f, F.NIO_EV_KEY: ev}) == [False, False, False]
        assert F.nio_nomin({**f, F.NIO_EV_KEY: {**f[F.NIO_EV_KEY], "x": True}}) == [False, False, False]
    assert F.nio_check_wide({}) == {"bad": {}, "seen": [], "skip": []}


def test_the_balance_sheet_and_comprehensive_income_must_also_show_no_minority():
    base = nomin_fin([10.0, 5.0, 3.0], [12.0, 6.0, 4.0])
    assert F.nio_nomin(base) == [True, True, True]
    # 올해 말 · 지난해 말 재무상태표에 소수주주가 보이면 2년 전도 보지 않아요 — 손익 쪽 비지배지분 줄이 없어 (x 0) 2년 전 해를 따로 알 수 없어요
    # (리뷰 #274 S3)
    assert F.nio_nomin({**base, "nciBs": 0.5}) == [False, True, False]                # 올해 말 비지배지분
    assert F.nio_nomin({**base, "eqo": 499.0}) == [False, True, False]                # 자본총계 ≠ 지배기업 소유주지분
    assert F.nio_nomin({**base, F.NIO_EV_KEY: {**base[F.NIO_EV_KEY], "b": 0.5}}) == [False, False, False]  # 지난해 말
    assert F.nio_nomin({**base, F.NIO_EV_KEY: {**base[F.NIO_EV_KEY], "c": [0.0, 0.3, 0.0]}}) == [True, False, True]
    assert F.nio_nomin({**base, F.NIO_EV_KEY: {**base[F.NIO_EV_KEY], "x": 2, "m": [0.0, None, -0.3]}}) == [True, True, False]
    # 비지배지분 줄이 손익 쪽에 있지만 못 읽으면 (m 없음): 올해 캐시의 nciPl 이 0 · 빈 칸일 때 올해만
    assert F.nio_nomin({**base, F.NIO_EV_KEY: {**base[F.NIO_EV_KEY], "x": 2}}) == [True, False, False]
    assert F.nio_nomin({**base, "nciPl": 0.4, F.NIO_EV_KEY: {**base[F.NIO_EV_KEY], "x": 2}}) == [False, False, False]
    # x 1 인데 재무상태표 비지배지분 칸이 없으면 그 한 줄은 손익 쪽 줄이에요
    assert F.nio_nomin({**base, F.NIO_EV_KEY: {**base[F.NIO_EV_KEY], "x": 1}}) == [True, False, False]
    assert F.nio_nomin({**base, "nciBs": 0.0, F.NIO_EV_KEY: {**base[F.NIO_EV_KEY], "x": 1}}) == [True, True, True]


def test_the_year_two_back_needs_a_balance_sheet_without_minority_when_the_income_side_has_no_line():
    # 리뷰 #274 S3: 손익 쪽에 읽을 비지배지분 줄이 없는데 (x 1 = 재무상태표 줄 하나) 재무상태표에 비지배지분 50억 (지난해 말 45억) — 2년 전 해도
    # 소수주주가 없는 해로 보지 않아요 (그 회사가 소수주주 순이익을 다른 이름으로 적었으면 숫자는 맞는데 E2 가 붙을 뻔했어요)
    f = {"nio3": [100.0, 90.0, 80.0], "ni": [105.0, 94.0, 84.0], "eq": 500.0, "eqo": 450.0, "nciBs": 50.0, "nciPl": None,
         F.NIO_EV_KEY: {"m": None, "c": None, "b": 45.0, "x": 1, "e": [1.0, 1.0, 1.0]}}
    assert F.nio_nomin(f) == [False, False, False]
    assert F.nio_check_wide(f) == {"bad": {}, "seen": [], "skip": []}
    kr, fm, rec = guard(["111110"], {"111110": copy.deepcopy(f)})
    assert rec["bad"] == {} and fm["111110"]["nio3"] == [100.0, 90.0, 80.0] and rec["wide"]["hit"] == 0
    # 비지배지분 줄이 아예 없는데 (x 0) 자본총계 − 지배기업 소유주지분 = 50억: 2년 전도 보지 않아요
    g = {**f, "nciBs": None, F.NIO_EV_KEY: {**f[F.NIO_EV_KEY], "x": 0, "b": None}}
    assert F.nio_nomin(g)[0] is False and F.nio_nomin(g)[2] is False and 2 not in F.nio_check_wide(g)["bad"]
    # 손익 쪽 비지배지분 줄을 읽으면 (m) 2년 전은 그 줄의 그 해 값으로 봐요 (그대로)
    h = {**f, F.NIO_EV_KEY: {**f[F.NIO_EV_KEY], "x": 2, "m": [None, None, 0.0]}}
    assert F.nio_nomin(h) == [False, False, True]
    # 재무상태표에도 소수주주가 없으면 2년 전도 봐요 (예전과 같아요)
    z = {**f, "nciBs": 0.0, "eqo": 500.0, F.NIO_EV_KEY: {**f[F.NIO_EV_KEY], "b": 0.0}}
    assert F.nio_nomin(z) == [True, True, True] and set(F.nio_check_wide(z)["bad"]) == {0, 1, 2}


# ── 2. 올해 소수주주 몫: 비지배지분 순이익 줄이 0 이면 E1 (Jack 12-17 낮 답 3) ───────────────────
@pytest.mark.parametrize("t", ["014950", "022220"])
def test_a_zero_minority_profit_line_gets_e1_not_the_blank(t):
    f = fin_of(t)
    assert f[F.NIO_EV_KEY]["c"] is None and f[F.NIO_EV_KEY]["x"] == 2       # 포괄손익의 비지배지분 줄이 없고 비지배지분 줄은 있어요
    mm = F.nio_minority(f, "sum+nomin")
    assert mm["ok"] is True and mm["why"] == "small" and mm["pl0"] is True
    # 12-17 규칙이 없으면 (비지배지분 순이익 줄이 0 이 아니거나 증거가 없으면) 예전처럼 잴 수 없어요 → 비움
    assert F.nio_minority({**f, F.NIO_EV_KEY: {**f[F.NIO_EV_KEY], "m": [0.3, 0.0, 0.0]}}, "sum")["why"] == "noCi"
    assert F.nio_minority({**f, F.NIO_EV_KEY: {**f[F.NIO_EV_KEY], "m": None}}, "sum")["why"] == "noCi"
    assert F.nio_minority(old_cache(f), "sum")["why"] == "noCi"
    # 재무상태표 비지배지분이 크면 그대로 큼 (12-17 규칙은 포괄손익 줄 자리만)
    assert F.nio_minority({**f, "nciBs": 50.0}, "sum")["why"] == "big"


def test_the_zero_rule_does_not_change_companies_with_a_comprehensive_income_line_or_no_minority_at_all():
    f = fin_of("036170")                                                       # 포괄손익의 비지배지분 줄 0.0: 예전처럼 작아요 (pl0 없음)
    assert F.nio_minority(f, "sum+nomin") == {"ok": True, "nci": 0.0, "base": 109.1, "pct": 0.0, "why": "small"}
    f = fin_of("302430")                                                       # 비지배지분 줄이 아예 없어요 (x 0): 예전처럼 작아요
    assert F.nio_minority(f, "nomin") == {"ok": True, "nci": 0.0, "base": 43.0, "pct": 0.0, "why": "small"}
    for t in ("080520", "182400", "494120"):                                    # 0 이 적힌 줄이 없어요: 예전처럼 잴 수 없어요 → 비움
        assert F.nio_minority(fin_of(t), "nomin")["why"] == "noCi", t


def test_the_zero_rule_is_only_for_years_the_wider_check_caught():
    # 리뷰 #274 B1: Jack 의 답 3 은 "In the wider check" — #262 의 합계 · 주당이익 부호나 손 목록으로만 잡은 올해는 예전처럼 잴 수 없어 비워요
    f = fin_of("014950")                                                       # 삼익제약: 비지배지분 순이익 줄 0 · 포괄손익 줄 없음
    for why in ("sum", "eps", "sum+eps", F.NIO_HAND_WHY, None):
        mm = F.nio_minority(f, why)
        assert mm["ok"] is False and mm["why"] == "noCi" and "pl0" not in mm, why
    for why in ("nomin", "sum+nomin", "eps+nomin"):
        mm = F.nio_minority(f, why)
        assert mm["ok"] is True and mm["pl0"] is True, why


def test_an_eps_only_catch_with_a_zero_minority_line_keeps_the_blank_as_on_main():
    # 리뷰 #274 B1 의 꼴: 기본주당이익(−300원)과 지배주주 순이익(+30억)의 부호가 달라 #262 의 주당이익 부호 검사만 잡아요 · 지배주주 = 회사 전체
    # (더 넓은 검사는 맞아요) · 비지배지분 순이익 줄 0 · 포괄손익의 비지배지분 줄 없음. main 처럼 PER · EPS · ROE 를 비워요 (noCi) — 의심받는
    # 바로 그 값(+30억)으로 E1 을 계산하지 않아요
    f = {"nio3": [30.0, 20.0, 10.0], "ni": [30.0, 20.0, 10.0], "nio": 30.0, "eq": 500.0, "eqo": 500.0, "nciBs": 0.0, "nciPl": 0.0,
         "fs": "CFS", F.NIO_EV_KEY: {"m": [0.0, 0.0, 0.0], "e": [-300.0, 200.0, 100.0], "c": None, "b": 0.0, "x": 2}}
    assert F.nio_check(f, 1_000_000)["bad"] == {0: "eps"}
    assert F.nio_check_wide(f)["bad"] == {} and F.nio_nomin(f) == [True, True, True]
    kr = [{"t": "123450", "nk": "가", "cls": "kr", "fy": 2025, "shr": 1_000_000, "price": 5000.0}]
    fm = {"123450": copy.deepcopy(f)}
    rec = F.nio_guard(kr, fm, {}, must=())
    g = fm["123450"]
    assert g["nio3"][0] is None and g["nioBad"] == [0]
    assert g["nioMin"]["ok"] is False and g["nioMin"]["why"] == "noCi" and "pl0" not in g["nioMin"] and g["nioNa"] is True
    assert F.eps_source(g) is None
    assert rec["na"] == ["123450"] and rec["wide"]["pl0"] == [] and rec["bad"] == {"123450": [2025]}


# ── 3. nio_guard: #262 와 같은 길 ─────────────────────────────────────
def test_guard_blanks_what_only_the_wider_check_caught_with_e1_and_e2(capsys):
    kr, fm, rec = guard(["302430", "001260", "0007C0"])
    f = fm["302430"]                                                           # 올해 + 지난 두 해 · 소수주주가 없어 E1
    assert f["nio3"] == [None, None, None] and f["nioBad"] == [0, 1, 2] and f["nio"] is None
    assert f["nioMin"]["ok"] is True and not f.get("nioNa")
    assert F.eps_source(f)[1] == "t" and F.eps_source(f)[3] == "chk"         # Jack 의 E1 줄 (회사 전체 순이익)
    f = fm["001260"]                                                           # 지난 두 해만: EPS 는 그대로 지배주주 (E2)
    assert f["nio3"] == [52.9, None, None] and f["nioBad"] == [1, 2] and "nioMin" not in f and F.eps_source(f)[1] == "o"
    assert fm["0007C0"]["nio3"] == [-28.1, -54.7, None] and fm["0007C0"]["nioBad"] == [2]
    assert rec["bad"] == {"0007C0": [2023], "001260": [2023, 2024], "302430": [2023, 2024, 2025]}
    w = rec["wide"]
    assert (w["seen"], w["hit"], w["cfs"], w["ofs"], w["fy"], w["old"], w["only"], w["new"], w["capped"], w["noEv"], w["pl0"], w["held"]) \
        == (9, 6, 6, 0, 1, 5, 6, 3, False, 0, [], {})
    assert rec["capped"] is False and rec["yrs"]["sum"] == 0                   # #262 의 수는 그대로 (합계 검사는 못 봐요)
    out = capsys.readouterr().out.splitlines()
    line = [x for x in out if "더 넓은 지배주주 순이익 검사 (소수주주를 보이지 않는 해" in x]
    assert len(line) == 1 and line[0].startswith("  !! ") and "본 해 9 · 잡은 해 6 (연결 6 · 별도 0 · 올해 1 · 지난 해 5)" in line[0]
    assert "#262 규칙(합계 · 주당이익 부호)은 못 잡은 해 6 · 이 검사로만 새로 걸린 회사 3 (한도 25)" in line[0]
    assert any("302430 회사302430 2025 nomin" in x for x in out)
    corp = {c["t"]: c for c in F.build_corp(kr, fm, "2026-12-17")["companies"]}
    assert corp["302430"]["nioChk"] == [2023, 2024, 2025] and corp["302430"]["nioMin"]["ok"] is True
    assert corp["001260"]["nioChk"] == [2023, 2024] and "nioMin" not in corp["001260"]
    json.dumps(rec, allow_nan=False)


def test_guard_joins_the_reasons_and_gives_e1_for_a_zero_minority_line(capsys):
    kr, fm, rec = guard(["014950", "022220"])
    for t in ("014950", "022220"):
        f = fm[t]
        assert f["nio3"] == [None, None, None] and f["nioMin"]["ok"] is True and f["nioMin"]["pl0"] is True and not f.get("nioNa")
        assert F.eps_source(f)[1] == "t"
    assert rec["wide"]["pl0"] == ["014950", "022220"] and rec["wide"]["only"] == 0 and rec["wide"]["new"] == 0
    assert rec["na"] == [] and set(rec["min"]) == {"014950", "022220"}
    out = capsys.readouterr().out
    assert "014950 회사014950 2025 sum+nomin" in out and "소수주주 순이익 줄이 0 (12-17)" in out
    assert "(12-17 규칙) 2 (014950, 022220)" in out
    corp = {c["t"]: c for c in F.build_corp(kr, fm, "2026-12-17")["companies"]}
    assert corp["014950"]["nioMin"]["ok"] is True and corp["014950"]["nioChk"] == [2023, 2024, 2025]


@pytest.mark.parametrize("t", ["080520", "182400"])
def test_this_year_without_a_measure_of_the_minority_still_gets_the_blank(t):
    # 오디텍 · 엔케이젠바이오텍코리아: #268 의 손 목록과 같은 결과 (비움 줄) — 이제 더 넓은 검사가 스스로 잡아요
    kr, fm, rec = guard([t])
    f = fm[t]
    assert f["nio3"][0] is None and 0 in f["nioBad"] and f["nioNa"] is True and f["nioMin"]["why"] == "noCi"
    assert rec["na"] == [t] and F.eps_source(f) is None


def test_separate_statement_hits_are_counted_but_not_blanked():
    f = nomin_fin([10.0, 20.0, 30.0], [10.0, 25.0, 30.0], fs="OFS", b=None)
    f["eqo"] = None
    before = copy.deepcopy(f)
    kr, fm, rec = guard(["111110"], {"111110": f})
    assert f == before and rec["noBlank"] == {"111110": [2024]} and rec["bad"] == {}
    assert rec["wide"]["ofs"] == 1 and rec["wide"]["cfs"] == 0


def test_hand_rows_the_wider_check_catches_are_marked_self():
    fm = {"302430": fin_of("302430")}
    kr = [stock("302430")]
    rows = [{"t": "302430", "nk": "이노메트리", "y": 2024, "f": "nio3", "shown": -13.0, "right": -14.7, "cause": "까닭", "rc": "1", "line": 3}]
    mark = F.nio_hand_mark(kr, fm, rows, ())
    rec = F.nio_guard(kr, fm, {}, must=())
    hand = F.nio_hand_report(mark, rec, fm)
    assert hand["self"] == ["302430 2024"] and hand["e2"] == ["302430 2024"]


def test_must_have_stocks_keep_this_year_like_262():
    kr, fm, rec = guard(["302430"], must=("302430",))
    assert fm["302430"]["nio3"][0] == -42.8 and fm["302430"]["nioBad"] == [1, 2] and rec["kept"] == ["302430"]


# ── 4. 한도: 더 넓은 검사는 #262 의 한도와 비우기를 바꾸지 않아요 ─────────────────────────
def test_wide_only_companies_have_their_own_cap_and_262_still_blanks(monkeypatch, capsys):
    monkeypatch.setattr(F, "NIO_WIDE_MAX", 1)
    kr, fm, rec = guard(["302430", "001260", "014950"])
    assert rec["wide"]["capped"] is True and rec["wide"]["new"] == 2 and rec["capped"] is False
    assert fm["302430"]["nio3"] == [-42.8, -13.0, 77.6] and "nioBad" not in fm["302430"]          # 이 검사로만 잡은 해: 그대로
    assert fm["001260"]["nio3"] == [52.9, 66.5, 60.1]
    assert fm["014950"]["nio3"] == [None, None, None] and fm["014950"]["nioMin"]["ok"] is True     # #262 규칙도 잡은 해: 비워요
    assert rec["bad"] == {"014950": [2023, 2024, 2025]}
    assert rec["wide"]["held"] == {"001260": [2023, 2024], "302430": [2023, 2024, 2025]}
    out = capsys.readouterr().out.splitlines()
    assert any(x.startswith("  !! ") and "이 검사로만 새로 걸린 곳이 2곳으로 한도(1)를 넘었어요" in x and "302430 2023 · 2024 · 2025" in x for x in out)
    assert any(x.startswith("  !! 지배주주 순이익을 비운 회사 1: 014950") for x in out)
    # 다음 실행: 비우지 않은 해는 '이미 걸림'이 아니에요 — 같은 일이면 다시 한도에 걸려요 (#262 의 한도처럼)
    known = F.nio_known(rec)
    assert known == {"001260": set(), "014950": {2023, 2024, 2025}, "302430": set()}
    kr, fm, rec2 = guard(["302430", "001260", "014950"], prev=rec)
    assert rec2["wide"]["capped"] is True and rec2["bad"] == {"014950": [2023, 2024, 2025]}
    json.dumps(rec, allow_nan=False)


def test_a_hand_year_is_blanked_even_when_the_wide_cap_is_hit(monkeypatch):
    monkeypatch.setattr(F, "NIO_WIDE_MAX", 0)
    fm = {"302430": fin_of("302430")}
    kr = [stock("302430")]
    rows = [{"t": "302430", "nk": "이노메트리", "y": 2025, "f": "nio3", "shown": -42.8, "right": -43.0, "cause": "까닭", "rc": "1", "line": 3}]
    F.nio_hand_mark(kr, fm, rows, ())
    rec = F.nio_guard(kr, fm, {}, must=())
    assert rec["wide"]["capped"] is True and rec["bad"] == {"302430": [2025]} and rec["wide"]["held"] == {"302430": [2023, 2024]}
    assert fm["302430"]["nio3"] == [None, -13.0, 77.6] and fm["302430"]["nioMin"]["ok"] is True


def test_wide_only_companies_never_count_toward_the_262_cap(monkeypatch):
    monkeypatch.setattr(F, "NIO_CHK_MAX", 0)
    kr, fm, rec = guard(["302430", "001260", "0007C0"])
    assert rec["capped"] is False and rec["bad"] == {"0007C0": [2023], "001260": [2023, 2024], "302430": [2023, 2024, 2025]}
    kr, fm, rec = guard(["302430", "014950"])                                  # #262 규칙으로 잡은 회사는 예전처럼 #262 의 한도에
    assert rec["capped"] is True and rec["wide"]["capped"] is False and rec["bad"] == {}


def test_already_known_years_are_not_new_for_either_cap():
    kr, fm, rec = guard(["302430", "014950"])
    kr, fm, rec2 = guard(["302430", "014950"], prev=rec)
    assert rec2["new"] == [] and rec2["wide"]["new"] == 0 and rec2["old"] == 2
    prev = {**rec, "hy": {"014950": [2023, 2024, 2025]}}                       # 302430 은 지난 발행본에 없었어요
    kr, fm, rec3 = guard(["302430", "014950"], prev=prev)
    assert rec3["new"] == ["302430"] and rec3["wide"]["new"] == 1


def test_known_reads_the_held_years_safely():
    prev = {"v": 1, "bad": {}, "hy": {"111110": [2024, 2025]}, "wide": {"held": {"111110": [2024, "x"], "222220": [2025]}}}
    assert F.nio_known(prev) == {"111110": {2025}}
    assert F.nio_known({**prev, "wide": "이상한 값"}) == {"111110": {2024, 2025}}
    assert F.nio_known({**prev, "wide": {"held": [1]}}) == {"111110": {2024, 2025}}


# ── 5. 다시 받기 (증거 없이 저장된 캐시 항목 · nio3) ───────────────────────────
def test_cached_values_pick_the_statements_to_read_again():
    assert F.nio_now_nomin({"nciBs": 0.0, "nciPl": None, "eq": 100.0, "eqo": 100.0})
    assert F.nio_now_nomin({"eq": 100.0})
    assert not F.nio_now_nomin({"nciBs": 0.5, "eq": 100.0, "eqo": 99.5})
    assert not F.nio_now_nomin({"nciPl": 0.3})
    assert not F.nio_now_nomin({"eq": 100.0, "eqo": 99.0})
    for t in ("302430", "0007C0", "014950", "036540", "080520", "182400"):
        assert F.nio_wide_suspect(old_cache(fin_of(t))), t
    for t in ("347860", "376270", "478560"):                                   # 소수주주가 보이는 사업보고서
        assert not F.nio_wide_suspect(old_cache(fin_of(t))), t
    assert not F.nio_wide_suspect({"nio3": [10.0, 5.0, 3.0], "ni": [10.0, 5.0, 3.0]})
    assert not F.nio_wide_suspect({"nio3": [10.0, 5.0, None], "ni": [10.0, 5.0, 3.0]})
    assert F.nio_wide_suspect({"nio3": [10.0, 5.0, 3.5], "ni": [10.0, 5.0, 3.0]})
    assert not F.nio_wide_suspect({"nio3": None, "ni": [1.0]})


def test_only_statements_saved_without_the_evidence_are_read_again():
    old = {"_inc": {}, "_fin": old_cache(fin_of("302430"))}
    assert F.needs_nio_wide(old)
    assert not F.needs_nio_wide({"_inc": {}, "_fin": fin_of("302430")})        # 새 해석 (증거 · x 칸)
    ev = {k: v for k, v in fin_of("302430")[F.NIO_EV_KEY].items() if k != "x"}
    assert F.needs_nio_wide({"_inc": {}, "_fin": {**old_cache(fin_of("302430")), F.NIO_EV_KEY: ev}})   # x 칸이 없는 증거
    assert not F.needs_nio_wide({"_fin": old_cache(fin_of("302430"))})        # v19.1f 전 해석은 own1 이 맡아요
    assert not F.needs_nio_wide({"_inc": {}, "_fin": old_cache(fin_of("347860"))})
    assert not F.needs_nio_wide(None) and not F.needs_nio_wide({"_inc": {}, "_fin": None})
    assert F.NIO_WIDE_TAG in F.REDO_LABEL and F.NIO_WIDE_TAG not in F.RP_MARK_TAGS
    assert len({F.NIO_REDO_TAG, F.NIO_HAND_REDO_TAG, F.NIO_WIDE_TAG, F.CAP_REDO_TAG, F.OWN_REDO_TAG}) == 5


def test_backlog_and_targets_cover_both_statement_kinds_and_the_two_years():
    today = dt.date(2026, 12, 17)
    old = {"st": "000", "at": "2026-11-01", "d": {"_inc": {}, "_fin": old_cache(fin_of("302430"))}}
    entries = {"00000001|2025|11011|CFS": old, "00000002|2024|11011|OFS": old, "00000003|2023|11011|CFS": old,
               "00000004|2025|11012|CFS": old,
               "00000005|2025|11011|CFS": {"st": "000", "at": "2026-11-01", "d": {"_inc": {}, "_fin": fin_of("302430")}},
               "00000006|2025|11011|CFS": {**old, "rpTry": "2026-12-15"},                 # 찾은 보고서가 없다는 답 (7일 뒤 다시)
               "00000007|2025|11011|CFS": {**old, "st": "013"}}
    assert F.nio_wide_backlog(entries, (2025, 2024), today) == 2
    assert F.nio_wide_targets(entries, (2025, 2024), today) == frozenset({("00000001", 2025), ("00000002", 2024)})
    assert F.redo_due(old, (F.NIO_WIDE_TAG, F.needs_nio_wide), today)


class FakeDart:
    """client.report 를 흉내 내요: 받은 redo 목록을 적어 두고, 연결이 없으면(cfs False) 별도로 넘어가요."""
    def __init__(self, wide=None, cfs=True):
        self.redos, self.cfs = [], cfs
        if wide is not None:
            self.nio_wide_ev = wide

    def report(self, endpoint, corp, year, reprt, tag, parse, extra=None, redo=None):
        self.redos.append((corp, year, tag, [t for t, _ in redo]))
        if tag == "CFS" and not self.cfs:
            return None
        return {"_fin": {"nio3": [1.0, 1.0, 1.0], "ni": [1.0, 1.0, 1.0]}, "_inc": {}}


def test_the_annual_read_asks_for_the_wider_evidence_only_for_picked_statements():
    base = [F.CAP_REDO_TAG, F.OWN_REDO_TAG, F.NIO_REDO_TAG]
    c = FakeDart(frozenset({("00000001", 2025)}))
    F.dart_financials(c, "00000001", 2025)
    F.dart_financials(c, "00000001", 2024)
    F.dart_financials(c, "00000002", 2025)
    assert [r[3] for r in c.redos] == [base + [F.NIO_WIDE_TAG], base, base]
    c = FakeDart(frozenset({("00000001", 2025)}), cfs=False)                  # 별도 재무제표 회사: 별도 항목도
    d = F.dart_financials(c, "00000001", 2025)
    assert [(r[2], r[3][-1]) for r in c.redos] == [("CFS", F.NIO_WIDE_TAG), ("OFS", F.NIO_WIDE_TAG)] and d["_fin"]["fs"] == "OFS"
    c = FakeDart()                                                             # 대상이 없는 실행: 예전과 같아요
    F.dart_financials(c, "00000001", 2025)
    assert c.redos[0][3] == base
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    i = src.index("def enrich_with_dart(")
    body = src[i:src.index("\ndef ", i + 10)]
    assert 'wide0 = nio_wide_backlog(client.entries, (year, year - 1), today) if client.mode != "full" else 0' in body
    assert "client.nio_wide_ev = nio_wide_targets(client.entries, (year, year - 1), today)" in body
    j = body.index("DART 더 넓은 지배주주 순이익 검사용 다시 읽기: 대상")
    blk = body[body.rindex("    if wide0:", 0, j):j + 400]
    assert "capped = client.redo_left <= 0" in blk and "{'  !! ' if capped else '· '}" in blk and "'  !! ' if left" not in blk


def test_a_company_the_check_could_not_see_is_loud(capsys):
    # 다시 받기 전이거나 다시 받지 못한 사업보고서 (증거 없음): 볼 만한데 못 본 곳으로 크게 · 관문 경고
    fm = {"302430": old_cache(fin_of("302430")), "347860": old_cache(fin_of("347860"))}
    kr, fm, rec = guard(["302430", "347860"], fm)
    assert rec["wide"]["noEv"] == 1 and rec["wide"]["seen"] == 0 and rec["bad"] == {} and fm["302430"]["nio3"][0] == -42.8
    out = capsys.readouterr().out.splitlines()
    assert any(x.startswith("  !! ") and "증거(nioEv)가 없어 보지 못한 곳 1" in x and "302430" in x and "347860" not in x for x in out)
    line = [x for x in out if "더 넓은 지배주주 순이익 검사 (소수주주를 보이지 않는 해" in x]
    assert line[0].startswith("· ") and "본 해 0 · 잡은 해 0" in line[0]


@pytest.mark.parametrize("ev", ["이상한 값", ["x", 1], 7, True])
def test_an_odd_evidence_value_does_not_stop_the_guard(ev, capsys):
    # 리뷰 #274 N1: dict 가 아닌 nioEv (오늘은 parse_dart_list 가 늘 dict 를 써요) — 검사가 멈추면 그날 #262 · 손 목록의 비우기가 모두 풀려요.
    # 증거가 없는 것으로 보고 '!!' 줄에 세요
    fm = {"302430": {**old_cache(fin_of("302430")), F.NIO_EV_KEY: ev}, "014950": fin_of("014950")}
    kr, fm, rec = guard(["302430", "014950"], fm)
    assert rec["wide"]["noEv"] == 1 and "302430" not in rec["bad"] and fm["302430"]["nio3"][0] == -42.8
    assert rec["bad"]["014950"] == [2023, 2024, 2025]                          # 다른 회사는 그대로 비워요
    assert any(x.startswith("  !! ") and "증거(nioEv)가 없어 보지 못한 곳 1" in x for x in capsys.readouterr().out.splitlines())
    # x 칸이 참·거짓 값이면 (nio_nomin 처럼) 증거가 없는 것으로 세요
    fm = {"302430": {**fin_of("302430"), F.NIO_EV_KEY: {**fin_of("302430")[F.NIO_EV_KEY], "x": True}}}
    kr, fm, rec = guard(["302430"], fm)
    assert rec["wide"]["noEv"] == 1 and rec["wide"]["seen"] == 0
    json.dumps(rec, allow_nan=False)


# ── 6. 관문: 요약에 수 · 경고만 (늘 통과) ─────────────────────────────────
class _Rep:
    def __init__(self):
        self.rows = []

    def add(self, name, ok, value, threshold, warn=False):
        self.rows.append((name, ok, value, warn))

    def detail(self, *a):
        pass


def test_gate_shows_the_wider_check_and_warns_only():
    kr, fm, rec = guard(["302430", "001260", "014950"])
    comps = F.build_corp(kr, fm, "2026-12-17")["companies"]
    head, warns, det = V.nio_chk_problems({"nioChk": rec}, comps)
    assert "넓은 검사: 잡은 해 8 (#262 규칙은 못 잡은 해 5 · 별도 0) · 증거가 없어 못 본 곳 0" in head
    assert not any("넓은 검사" in w for w in warns)
    rec = {**rec, "wide": {**rec["wide"], "capped": True, "held": {"302430": [2025]}, "noEv": 2}}
    head, warns, det = V.nio_chk_problems({"nioChk": rec}, comps)
    assert ("더 넓은 검사로만 새로 걸린 회사가 한도(25)를 넘어 그 검사로만 새로 잡은 해는 비우지 않았어요 (오류 없이 검사한 마지막 발행본까지 걸린 해는 "
            "비웠어요 · 틀린 값이 나갈 수 있어요 · 1곳)") in warns
    assert "더 넓은 검사가 3년 증거가 없어 보지 못한 회사 2 (다시 받기 전이거나 실패 · 틀린 값이 나갈 수 있어요)" in warns
    rep = _Rep()
    V.check_nio_guard(rep, {"nioChk": rec}, comps, {})
    assert rep.rows == [(V.NIO_CHK_ROW, True, rep.rows[0][2], True)]
    rep = _Rep()
    V.check_nio_guard(rep, {"nioChk": {**rec, "wide": "이상한 값"}}, comps, {})     # 모양이 이상해도 멈추지 않아요
    assert rep.rows[0][1] is True


# ── 7. 12-17 의 작은 여섯 · 손 목록에서 뺀 18줄 (이제 검사가 스스로 비워요) ─────────────────────────
@pytest.mark.parametrize("t, y, shown, right, screen", [
    ("014950", 2025, -7.9, -7.5, "E1"),       # 삼익제약: 비지배지분 순이익 줄 0 → E1 (12-17 낮 답 3)
    ("022220", 2025, -113.3, -115.3, "E1"),   # 티케이지애강: 같은 까닭으로 E1
    ("022220", 2023, 55.7, 54.6, "E2"),
    ("302430", 2025, -42.8, -43.0, "E1"),     # 이노메트리: 소수주주 줄이 아예 없어요 → E1
    ("302430", 2023, 77.6, 78.1, "E2"),
    ("001260", 2023, 60.1, 59.9, "E2"),       # 남광토건
])
def test_the_six_small_filing_errors_are_caught_and_shown_with_the_right_line(t, y, shown, right, screen):
    f = fin_of(t)
    i = 2025 - y
    assert f["nio3"][i] == shown and f["ni"][i] == right
    assert i in F.nio_check_wide(f)["bad"]
    kr, fm, rec = guard([t])
    f = fm[t]
    assert f["nio3"][i] is None and y in rec["bad"][t]
    if screen == "E1":
        assert f["nioMin"]["ok"] is True and not f.get("nioNa") and F.eps_source(f)[1] == "t"
    else:                                     # 지난 해: 그 해만 비워요 (앱: repair.js nioYear · 그 해가 필요한 카드에 E2 줄)
        assert i > 0 and i in f["nioBad"]


# data/nio_known_wrong.csv 에서 뺀 18줄 — 검사가 스스로 잡아요 (증거가 있을 때 · 더 넓은 검사 또는 #262). #274 는 목록에 그대로 뒀어요 (첫 실행의
# DART 다시 받기가 실패해도 틀린 숫자가 다시 나오지 않게). 첫 실제 발행(2026-12-18 · update-data 실행 50164129738 · pxDate 2026-12-17)에서 18줄이
# 모두 self 로 나왔고 corp.json 의 해 · 길(E1 · 비움 · E2)이 목록이 하던 것과 같아 목록에서 뺐어요. 이제 이 시험이 목록 없이 검사만으로 그 해를
# 같은 길로 비우는지 지켜요 (줄마다 목록이 하던 길: e1 = 올해 · 회사 전체 순이익으로 · na = 올해 · PER·EPS·ROE 비움 · e2 = 지난 해만)
CAUGHT_OFF = [("0007C0", 2023, "e2"), ("001260", 2024, "e2"), ("014950", 2023, "e2"), ("014950", 2024, "e2"), ("019990", 2025, "e1"),
              ("022220", 2024, "e2"), ("025560", 2023, "e2"), ("025560", 2024, "e2"), ("049630", 2023, "e2"), ("049630", 2024, "e2"),
              ("049630", 2025, "e1"), ("075180", 2023, "e2"), ("075180", 2024, "e2"), ("080520", 2023, "e2"), ("080520", 2024, "e2"),
              ("080520", 2025, "na"), ("182400", 2025, "na"), ("302430", 2024, "e2")]
# 남긴 4줄 — 소수주주가 있는 회사라 더 넓은 검사가 보지 않아요 (#262 의 합계 검사가 증거로 잡을 때까지 손 목록이 맡아요)
KEPT = [("080160", 2023), ("080160", 2024), ("080160", 2025), ("347860", 2023)]


def test_the_18_rows_taken_off_the_hand_list_are_blanked_by_the_checks_themselves_the_same_way():
    rows, errs = F.load_nio_hand()
    listed = {(r["t"], r["y"]) for r in rows}
    assert errs == [] and set(KEPT) <= listed and len(CAUGHT_OFF) == 18
    for t, y, kind in CAUGHT_OFF:
        f = fin_of(t)
        i = 2025 - y
        caught = set(F.nio_check_wide(f)["bad"]) | set(F.nio_check(f, SH.get(t))["bad"])
        assert i in caught, (t, y)
        kr, fm, rec = guard([t])                                               # 손 목록의 표시 없이 검사만으로
        g = fm[t]
        assert F.NIO_HAND_KEY not in g and y in rec["bad"][t] and g["nio3"][i] is None and i in g["nioBad"], (t, y)
        if kind == "e1":                                                       # Jack 의 E1 줄 (회사 전체 순이익)
            assert i == 0 and g["nioMin"]["ok"] is True and not g.get("nioNa") and F.eps_source(g)[1] == "t", (t, y)
        elif kind == "na":                                                     # 비움 줄 (PER·EPS·ROE 빈 칸)
            assert i == 0 and g["nioMin"]["ok"] is False and g["nioNa"] is True and F.eps_source(g) is None, (t, y)
        else:                                                                  # 지난 해: 그 해만 (E2)
            assert kind == "e2" and i > 0, (t, y)
    for t, y in KEPT:                                                          # 더 넓은 검사는 보지 않아요 (소수주주가 있어요)
        assert 2025 - y not in F.nio_check_wide(fin_of(t))["bad"], (t, y)
