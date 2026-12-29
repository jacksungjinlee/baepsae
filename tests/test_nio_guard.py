# -*- coding: utf-8 -*-
"""지배주주 순이익 검사 (2026-12-15 · fetch_data.py nio_evidence · nio_check · nio_guard · validate_data.py check_nio_guard).

2026-12-15 발행본의 corp.json nio3 (지배주주 순이익 [fy, fy−1, fy−2] · 억원) 두 곳이 틀렸어요: 블랙야크아이앤씨(478560)는 2025
사업보고서가 지배주주 줄과 비지배지분 줄을 바꿔 적었고 (지배주주 0.9 · 0.0 · 0.0, 기본주당이익 −299 · 355 · 327원), HEM파마(376270)는
2023 칸의 지배주주 순이익이 0 이었어요 (당기순이익 −116.7억 · 비지배지분 0 · 기본주당이익 −1,938원). 같은 사업보고서의 비지배지분
순이익 (지배주주 + 비지배지분 = 당기순이익) 과 기본주당이익 (부호가 같음) 으로 해마다 맞춰 보고, 어긋난 해는 비워요.
픽스처 tests/fixtures/dart_nio_samples.json 은 그날 받은 실제 2025 사업보고서 연결 재무제표의 줄이에요 (네트워크 없음).
바른 회사들은 비지배지분이 커서 지배주주 순이익과 회사 전체 순이익의 부호가 달라도 맞아요 (신세계 · 영풍 · 코윈로보틱스 …).
앱 쪽 (이 회사의 화면이 무엇을 말하는지)은 아래 test_app_* 가 실제 컴포넌트를 그려서 봐요."""
import copy
import datetime as dt
import json
import os
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys  # noqa: E402

sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402

with open(os.path.join(ROOT, "tests", "fixtures", "dart_nio_samples.json"), encoding="utf-8") as _f:
    ST = json.load(_f)["statements"]
# 2026-12-15 발행본의 주식 수 (corp.json epsIn.sh · 보통주 + 상장 우선주)
SH = {"478560": 25830298, "376270": 7253247, "002220": 26697460, "120110": 32713892, "004170": 9445181, "282880": 11694082,
      "000670": 18410683, "067290": 56037103, "009320": 49299770, "075180": 19200000, "003670": 88946220, "017810": 38120542,
      "064240": 34694251, "067920": 10996119, "038290": 10841400, "024720": 34296259, "001740": 200593889}


def fin_of(t):
    return F.parse_dart_list(copy.deepcopy(ST[t]["rows"]))["_fin"]


# ── 1. 실제 재무제표 ──────────────────────────────────────────
def test_the_evidence_is_read_from_the_same_report():
    f = fin_of("478560")
    # 블랙야크아이앤씨: 바뀐 두 줄은 그 자체로 합이 맞아요 (−0.9억 + … ) — 합계 검사로는 못 잡고, 기본주당이익(표준 코드 없는 줄)이 잡아요
    assert f["nio3"] == [0.9, 0.0, 0.0] and f["ni"] == [-56.4, 69.8, 62.1]
    assert f["nioEv"] == {"m": [-57.3, 69.8, 62.1], "e": [-299.0, 355.0, 327.0], "c": [0.9, 0.0, 0.0], "b": 0.0, "x": 3}
    assert f.get("epsRep") is None                       # 코드 줄이 아니라 예전 규칙(reported_eps)은 못 읽어요 — 새 증거는 이름으로 읽어요
    h = fin_of("376270")
    assert h["nio3"][2] == 0.0 and h["ni"][2] == -116.7 and h["nioEv"] == {"m": [1.2, 0.0, 0.0], "e": [-3389.0, -1203.0, -1938.0], "c": [1.2, 0.0, 0.0], "b": 0.0, "x": 3}
    k = fin_of("120110")                                 # 코오롱인더: 신종자본증권 분배 (자본변동표) 와 함께
    assert k["hyb"]["dist3"] == [313.5, 192.4, 38.0] and k["nioEv"]["e"] == [225.0, 2616.0, 1281.0]


@pytest.mark.parametrize("t, bad", [
    ("478560", {0: "eps", 1: "eps", 2: "eps"}),   # 블랙야크아이앤씨: 세 해 모두 (지배주주 0.9 · 0.0 · 0.0, 주당이익 −299 · 355 · 327원)
    ("376270", {2: "sum+eps"}),                    # HEM파마 2023: 지배주주 0 + 비지배지분 0 ≠ 당기순이익 −116.7억 · 주당이익 −1,938원
    ("067290", {2: "sum"}),                        # JW신약 2023: 지배주주 14.0억 + 비지배지분 −0.2억 ≠ 당기순이익 −374.0억 (주당이익 −702원)
    ("009320", {2: "eps"}),                        # 아진전자부품 2023: 지배주주 줄 = 포괄이익 줄 (−4.6억) · 주당이익 +5원 · 당기순이익 2.3억
    ("075180", {0: "eps"}),                        # 새론오토모티브 2025: 지배주주 줄 = 포괄이익 줄 (27.7억) · 주당이익 −27원 · 당기순이익 −5.2억
])
def test_the_wrong_years_are_caught(t, bad):
    assert F.nio_check(fin_of(t), SH[t])["bad"] == bad


@pytest.mark.parametrize("t", ["002220", "120110", "004170", "282880", "000670", "003670", "017810", "064240", "067920", "038290",
                               "024720", "001740"])
def test_right_reports_with_big_minority_interests_pass(t):
    r = F.nio_check(fin_of(t), SH[t])
    assert r["bad"] == {}, r
    assert len(r["sum"]) + len(r["eps"]) > 0             # 본 해가 있어요 (아무것도 보지 않아서 통과한 게 아니에요)


def test_hanil_steel_2023_zero_is_right():
    # 한일철강 2023: 지배주주 740,696원 → 0.0억 (반올림), 비지배지분 4.3억, 당기순이익 4.3억, 기본주당이익 0원 — 맞아요
    r = F.nio_check(fin_of("002220"), SH["002220"])
    assert r["bad"] == {} and 2 in r["sum"] and 2 not in r["eps"]


# ── 2. 규칙 (만든 숫자) ─────────────────────────────────────────
def fin(nio3, ni, m=None, e=None, hyb=None, ev=True, rep=None):
    f = {"nio3": list(nio3), "ni": list(ni)}
    if ev:
        f["nioEv"] = {"m": m, "e": e}
    if hyb is not None:
        f["hyb"] = hyb
    if rep is not None:
        f["epsRep"] = rep
    return f


SH1 = 10_000_000          # 주당이익 1,000원 × 1천만 주 = 100억


def test_sum_rule_allows_rounding_only():
    assert F.nio_check(fin([10.0, 1, 1], [12.2, 1, 1], m=[2.0, 0, 0]), SH1)["bad"] == {}        # 0.2억까지 (0.1억 단위 세 값)
    assert F.nio_check(fin([10.0, 1, 1], [12.3, 1, 1], m=[2.0, 0, 0]), SH1)["bad"] == {0: "sum"}
    assert F.nio_check(fin([0.0, 1, 1], [0.1, 1, 1], m=[0.0, 0, 0]), SH1)["bad"] == {}          # 0.0 근처의 반올림


def test_sum_rule_tolerance_is_exactly_point_two():
    # (리뷰 #262 NIT 1) 0.2억과 0.3억 사이: 0.25억 어긋나면 걸려요 (한도를 0.25 로 넓히면 이 시험이 깨져요)
    assert F.nio_check(fin([10.0, 1, 1], [10.75, 1, 1], m=[1.0, 0, 0]), SH1)["bad"] == {0: "sum"}
    assert F.nio_check(fin([10.0, 1, 1], [10.8, 1, 1], m=[1.0, 0, 0]), SH1)["bad"] == {}        # 0.2억은 반올림 폭 안


def test_comprehensive_income_eps_rows_are_not_basic_eps():
    # (리뷰 #262 NIT 1) 코드 없는 줄의 이름: 기본주당이익은 맞고, 포괄 · 계속 · 중단 · 희석만 인 줄은 아니에요
    assert F._eps_name_ok("기본주당이익(손실)") and F._eps_name_ok("기본및희석주당순이익(손실)")
    assert not F._eps_name_ok("기본포괄주당이익") and not F._eps_name_ok("총포괄손익기본주당이익")
    assert not F._eps_name_ok("계속영업기본주당이익") and not F._eps_name_ok("희석주당이익")


def test_eps_rule_needs_a_clearly_non_zero_eps():
    # 주당이익 × 주식 수가 1억 미만이면 부호를 보지 않아요 (반올림 · 우선주 배당으로 흔들리는 작은 값)
    assert F.nio_check(fin([-0.4, 1, 1], [5, 1, 1], e=[9, 1, 1]), SH1)["bad"] == {}             # 9원 × 1천만 주 = 0.9억
    assert F.nio_check(fin([-0.4, 1, 1], [5, 1, 1], e=[10, 1, 1]), SH1)["bad"] == {0: "eps"}    # 1억
    assert F.nio_check(fin([0.0, 1, 1], [5, 1, 1], e=[0, 1, 1]), SH1)["bad"] == {}              # 주당이익 0 이면 안 봐요
    assert F.nio_check(fin([-30.0, 1, 1], [5, 1, 1], e=[100, 1, 1]), None)["bad"] == {}         # 주식 수를 모르면 안 봐요
    r = F.nio_check(fin([0.04, 1, 1], [5, 1, 1], e=[100, 1, 1]), SH1)                            # 0.0 으로 보이는 이익 + 주당이익 이익
    assert r["bad"] == {0: "eps"}
    assert F.nio_check(fin([-0.04, 1, 1], [5, 1, 1], e=[-100, 1, 1]), SH1)["bad"] == {0: "eps"}  # 0.0 으로 보이는 손실 + 주당이익 손실


def test_hybrid_payouts_are_taken_off_before_the_loss_side():
    # 주당이익은 신종자본증권 분배를 뺀 주주 몫으로 계산해요: 지배주주 24.2억 − 분배 65.1억 = −40.9억 → 주당이익 손실이 맞아요 (에어부산 2024 꼴)
    h = {"ok": True, "eq": 1000.0, "dist": 45.7, "dist3": [45.7, 65.1, 96.3]}
    assert F.nio_check(fin([24.2, 24.2, 24.2], [24.2, 24.2, 24.2], e=[-150, -150, -150], hyb=h), SH1)["bad"] == {}
    # 분배가 작아 빼도 이익이면 손실 주당이익과 어긋나요
    small = {**h, "dist3": [5.0, 5.0, 5.0]}
    assert F.nio_check(fin([24.2, 24.2, 24.2], [24.2, 24.2, 24.2], e=[-150, -150, -150], hyb=small), SH1)["bad"] == {0: "eps", 1: "eps", 2: "eps"}
    # 이익 주당이익 쪽은 분배와 상관없이 봐요 (분배는 주주 몫을 줄이기만 해요)
    assert F.nio_check(fin([-1.0, 1, 1], [5, 1, 1], e=[100, 1, 1], hyb=h), SH1)["bad"] == {0: "eps"}


def test_unknown_hybrid_payouts_skip_only_the_loss_side():
    unplaced = {"ok": False, "eq": 1000.0}                             # 어디 몫인지 모르는 신종자본증권
    r = F.nio_check(fin([24.2, 24.2, 24.2], [24.2, 24.2, 24.2], e=[-150, -150, 150]), SH1)
    assert r["bad"] == {0: "eps", 1: "eps"}                            # 신종자본증권이 없으면 봐요
    r = F.nio_check(fin([24.2, 24.2, -3.0], [24.2, 24.2, 24.2], e=[-150, -150, 150], hyb=unplaced), SH1)
    assert r["bad"] == {2: "eps"} and r["none"] == [0, 1]              # 손실 쪽은 못 봐요 · 이익 쪽은 봐요
    year = {"ok": True, "eq": 1000.0, "dist3": [None, 5.0, 5.0]}         # 그해 분배를 몰라요
    r = F.nio_check(fin([24.2, 24.2, 24.2], [24.2, 24.2, 24.2], e=[-150, -150, -150], hyb=year), SH1)
    assert r["bad"] == {1: "eps", 2: "eps"} and r["none"] == [0]


def test_blank_cells_are_not_checked():
    r = F.nio_check(fin([None, 5.0, None], [3.0, None, 2.0], m=[1.0, 1.0, None], e=[None, None, 100]), SH1)
    assert r["bad"] == {} and r["sum"] == [] and r["eps"] == [] and r["none"] == [1]    # 0 · 2 는 지배주주가 빈 칸이라 안 봐요
    r = F.nio_check(fin([5.0, 5.0, 5.0], [9.0, 9.0, 9.0], m=None, e=None), SH1)
    assert r == {"bad": {}, "sum": [], "eps": [], "none": [0, 1, 2]}
    assert F.nio_check({"ni": [1, 2, 3]}, SH1) == {"bad": {}, "sum": [], "eps": [], "none": []}
    assert F.nio_check({"nio3": "x", "ni": None, "nioEv": "y"}, SH1) == {"bad": {}, "sum": [], "eps": [], "none": []}


def test_old_cache_entries_use_this_years_reported_eps_only():
    # nioEv 가 없는 (이 검사 전에 읽은) 캐시 항목: 올해 재무제표 기본주당이익(epsRep)만
    r = F.nio_check(fin([27.7, 172.5, 30.2], [-5.2, 96.9, 33.3], ev=False, rep=-27.0), 19200000)
    assert r["bad"] == {0: "eps"} and r["none"] == [1, 2]
    r = F.nio_check(fin([0.9, 0.0, 0.0], [-56.4, 69.8, 62.1], ev=False), 25830298)        # 블랙야크: epsRep 이 없어요 → 못 봐요
    assert r["bad"] == {} and r["none"] == [0, 1, 2]


# ── 3. 다시 받기 (예전 캐시 항목에 증거가 없어요) ─────────────────────────
def test_suspect_cache_entries_are_read_again_once():
    old = lambda f: {"_inc": {}, "_fin": {k: v for k, v in f.items() if k != "nioEv"}}      # noqa: E731
    assert F.needs_nio_ev(old(fin_of("478560")))                     # 지배주주 0.0 · 전체 −56.4
    assert F.needs_nio_ev(old(fin_of("376270")))                     # 2023 지배주주 0.0 · 전체 −116.7
    assert F.needs_nio_ev(old(fin_of("067290")))                     # 부호가 다른 해
    assert F.needs_nio_ev(old(fin_of("075180")))                     # 부호가 다른 해 · 올해 주당이익과도
    assert F.needs_nio_ev(old(fin_of("002220")))                     # 한일철강 2023 0.0 — 다시 받아 증거로 보면 맞아요 (위 시험)
    assert not F.needs_nio_ev(old({"nio3": [10.0, 9.0, 8.0], "ni": [11.0, 9.5, 8.2], "epsRep": 100}))
    assert not F.needs_nio_ev({"_inc": {}, "_fin": fin_of("478560")})  # 새로 읽은 항목 (nioEv 가 있어요): 다시 받지 않아요
    assert not F.needs_nio_ev({"_fin": {"nio3": [0.0, 1, 1], "ni": [5, 1, 1]}})   # v19.1f 전 해석은 own1 이 맡아요
    today = dt.date(2026, 12, 16)
    e = {"st": "000", "at": "2026-11-01", "d": old(fin_of("478560"))}
    assert F.redo_due(e, (F.NIO_REDO_TAG, F.needs_nio_ev), today)
    entries = {"00000001|2025|11011|CFS": e, "00000001|2025|11011|OFS": e, "00000001|2023|11011|CFS": e,
               "00000002|2025|11011|CFS": {"st": "000", "at": "2026-11-01", "d": {"_inc": {}, "_fin": fin_of("478560")}}}
    assert F.nio_backlog(entries, (2025, 2024), today) == 1        # 연결 · 그 해들 · 증거가 없는 항목만
    assert F.NIO_REDO_TAG in F.REDO_LABEL and F.NIO_REDO_TAG not in F.RP_MARK_TAGS     # 표시는 nioEv 칸 (own1 처럼)


def test_this_years_reported_eps_alone_makes_a_suspect():
    # (리뷰 #262 NIT 1) 세 해 모두 지배주주 = 전체 순이익 (같은 부호) 이어도 올해 재무제표 기본주당이익(epsRep)과 부호가 다르면 다시 받아요
    f = {"nio3": [27.7, 30.0, 33.0], "ni": [27.7, 30.0, 33.0]}
    assert not F.nio_suspect(f) and not F.nio_suspect({**f, "epsRep": 120.0})
    assert F.nio_suspect({**f, "epsRep": -27.0})
    assert F.nio_suspect({"nio3": [0.0, 1.0, 1.0], "ni": [0.0, 1.0, 1.0], "epsRep": 50.0})       # 0.0 + 이익 주당이익
    assert not F.nio_suspect({"nio3": [0.0, 1.0, 1.0], "ni": [0.0, 1.0, 1.0], "epsRep": 0.0})


def test_reread_log_is_loud_only_at_the_run_limit():
    # (리뷰 #262 NIT 2) 자본금 다시 읽기와 같은 말: 실행이 쓰지 않는 항목(상장 폐지 · 지난해 항목)은 늘 남으니 한도에 닿았을 때만 '!!'
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    i = src.index("DART 지배주주 순이익 검사용 다시 읽기: 대상")
    blk = src[src.rindex("    if nio0:", 0, i):src.index("    if sum(own0):", i)]
    assert "capped = client.redo_left <= 0" in blk and "{'  !! ' if capped else '· '}" in blk
    assert "이번 실행에서 쓰지 않은 항목" in blk and "if left else" in blk and "'  !! ' if left" not in blk


def test_the_annual_read_asks_for_the_redo():
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    i = src.index("def dart_financials(")
    body = src[i:src.index("\ndef ", i + 10)]
    assert "(NIO_REDO_TAG, needs_nio_ev if fs == \"CFS\" else _never)" in body
    assert "fin[NIO_EV_KEY] = nio_evidence(rows, tri)" in src


# ── 4. nio_guard: 걸린 해를 비워요 ───────────────────────────────
def stock(t, fy=2025, cls="kr", shr=None):
    return {"t": t, "nk": f"회사{t}", "cls": cls, "fy": fy, "shr": shr or SH.get(t, SH1), "price": 3350.0}


def guard_case():
    fm = {"478560": fin_of("478560"), "376270": fin_of("376270"), "004170": fin_of("004170")}
    fm["478560"]["ttm"] = {"ni": 99.4, "nio": 156.2, "nioHow": "code+sum"}
    fm["478560"]["nio"] = 0.9
    return [stock("478560"), stock("376270"), stock("004170")], fm


def test_guard_blanks_the_wrong_years_and_moves_eps_off_the_owners_figure():
    kr, fm = guard_case()
    rec = F.nio_guard(kr, fm, {}, must=())
    b, h = fm["478560"], fm["376270"]
    assert b["nio3"] == [None, None, None] and b["nio"] is None and b["ttm"]["nio"] is None and "nioHow" not in b["ttm"]
    assert b["nioBad"] == [0, 1, 2] and b["ni"] == [-56.4, 69.8, 62.1]          # 회사 전체 순이익은 그대로
    assert h["nio3"] == [-238.4, -76.5, None] and h["nioBad"] == [2] and h["nio"] == -238.4
    assert "nioBad" not in fm["004170"] and fm["004170"]["nio3"] == [139.4, 1077.8, 2251.1]
    assert rec["bad"] == {"376270": [2023], "478560": [2023, 2024, 2025]} and rec["hit"] == ["376270", "478560"]
    assert rec["co"] == 3 and rec["ev3"] == 3 and rec["on"] is True and rec["capped"] is False and rec["kept"] == []
    # EPS: 올해를 비운 회사는 회사 전체 순이익 (how chk — '지배주주 몫을 따로 공시하지 않아' 줄의 how total 이 아니에요) · ROE 는 예전 값
    es = F.eps_source(b)
    assert es[:4] == (99.4, "t", "ttm", "chk")
    assert F.roe_source(b) is None
    assert F.eps_source(h)[1] == "o"                                             # 2023 만 비운 회사는 그대로 지배주주
    json.dumps(rec, allow_nan=False)


def test_must_have_stocks_keep_this_years_figure():
    kr, fm = guard_case()
    rec = F.nio_guard(kr, fm, {}, must=("478560",))
    b = fm["478560"]
    assert b["nio3"] == [0.9, None, None] and b["nio"] == 0.9 and b["nioBad"] == [1, 2]   # 올해만 남겨요 (발행이 멈추지 않게 · 관문 경고)
    assert rec["kept"] == ["478560"] and rec["bad"]["478560"] == [2023, 2024]
    assert F.eps_source(b)[1] == "o"
    # 기본은 관문의 필수 종목 (DIV_RANK_MUST = validate_data MUST 의 국내 종목)
    assert set(F.DIV_RANK_MUST) == {t for t in V.MUST if len(t) == 6 and t.isdigit()}


def test_too_many_hits_blank_nothing(monkeypatch):
    kr, fm = guard_case()
    before = copy.deepcopy(fm)
    monkeypatch.setattr(F, "NIO_CHK_MAX", 1)
    rec = F.nio_guard(kr, fm, {}, must=())
    assert fm == before and rec["capped"] is True and rec["bad"] == {} and rec["hit"] == ["376270", "478560"]


def test_switched_off_blanks_nothing():
    kr, fm = guard_case()
    before = copy.deepcopy(fm)
    rec = F.nio_guard(kr, fm, {}, must=(), blank=False)
    assert fm == before and rec["on"] is False and rec["bad"] == {} and len(rec["hit"]) == 2


def ofs_fin():
    # 별도 재무제표 회사 (fs OFS): 지배주주 순이익 = 회사 전체 순이익 · 올해 주당이익과 부호가 달라요
    return {"fs": "OFS", "nio3": [-30.0, 5.0, 5.0], "ni": [-30.0, 5.0, 5.0], "nio": -30.0, "nioEv": {"m": None, "e": [100.0, 1.0, 1.0]}}


def test_separate_statement_companies_are_found_but_not_blanked(capsys):
    # (리뷰 #262 S2) 별도 재무제표는 nio3 = ni 라 비워도 EPS(epsIn.b s · how ofs) · ROE 가 그대로예요 — 비우지 않고 noBlank 로 크게
    kr, fm = guard_case()
    fm["111110"] = ofs_fin()
    kr.append(stock("111110", shr=SH1))
    before = copy.deepcopy(fm["111110"])
    rec = F.nio_guard(kr, fm, {}, must=())
    out = capsys.readouterr().out
    assert fm["111110"] == before and "nioBad" not in fm["111110"]
    assert F.eps_source(fm["111110"])[1:4] == ("s", "fy", "ofs")
    assert rec["noBlank"] == {"111110": [2025]} and "111110" in rec["hit"] and "111110" not in rec["bad"]
    assert rec["bad"] == {"376270": [2023], "478560": [2023, 2024, 2025]}
    line = [x for x in out.splitlines() if "별도 재무제표 회사라" in x]
    assert len(line) == 1 and line[0].startswith("  !! ") and "111110" in line[0]
    chk = [x for x in out.splitlines() if "how chk" in x]                  # 'how chk' 는 올해를 비운 연결 회사에만
    assert len(chk) == 1 and "478560" in chk[0] and "111110" not in chk[0] and "376270" not in chk[0].split("올해를 비운")[1]
    json.dumps(rec, allow_nan=False)
    # 별도 재무제표 회사만 걸리면 '비운 회사' 줄도 'how chk' 도 없어요
    rec = F.nio_guard([stock("111110", shr=SH1)], {"111110": ofs_fin()}, {}, must=())
    out = capsys.readouterr().out
    assert rec["bad"] == {} and rec["noBlank"] == {"111110": [2025]} and "how chk" not in out and "비운 회사" not in out
    # 관문: 비우지 못한 곳은 경고 (틀릴 수 있는 값이 나가요)
    w = V.nio_chk_problems({"nioChk": rec}, [co("111110", nio3=[-30.0, 5.0, 5.0], epsIn={"b": "s", "how": "ofs", "sh": SH1, "ni": -30.0})])[1]
    assert any("별도 재무제표라 비우지 못함" in x and "111110 2025" in x for x in w), w


def test_cap_counts_only_hits_that_are_new_against_the_last_publish(monkeypatch):
    # (리뷰 #262 S3) 한도는 지난 발행본 기록(data.json nioChk = corp.json nioChk 의 비운 해)에 없던 새로 걸린 회사만 세요
    monkeypatch.setattr(F, "NIO_CHK_MAX", 1)
    B3, H1 = {"478560": [2023, 2024, 2025]}, {"376270": [2023]}
    # 지난 발행본에 478560 만: 새로 1 (376270) + 지난번 1 → 한도 1 안 → 둘 다 비워요
    kr, fm = guard_case()
    rec = F.nio_guard(kr, fm, {}, must=(), prev={"v": 1, "bad": B3, "hy": B3, "capped": False})
    assert rec["capped"] is False and rec["new"] == ["376270"] and rec["old"] == 1 and rec["prev"] is True
    assert rec["bad"] == {**B3, **H1} and fm["478560"]["nioBad"] == [0, 1, 2]
    # 둘 다 지난번에 걸렸음: 새로 0 → 비워요
    kr, fm = guard_case()
    rec = F.nio_guard(kr, fm, {}, must=(), prev={"v": 1, "bad": {**B3, **H1}, "hy": {**B3, **H1}})
    assert rec["capped"] is False and rec["new"] == [] and rec["old"] == 2 and len(rec["bad"]) == 2
    # 기록 없음 (첫 실행 · 지난 발행본에 기록이 없음 · 오류로 멈춘 기록) → 모두 새로: 새로 2 > 1 → 하나도 비우지 않아요
    for prev in (None, {}, {"v": 1, "err": "KeyError"}, {"v": 1}):
        kr, fm = guard_case()
        before = copy.deepcopy(fm)
        rec = F.nio_guard(kr, fm, {}, must=(), prev=prev)
        assert rec["capped"] is True and fm == before and rec["new"] == ["376270", "478560"] and rec["prev"] is False, prev
    # 지난 실행이 한도에 걸렸으면 그때 비운 것(bad · 없음)만 지난번 것: 걸린 해(hy)가 있어도 새로 2 → 또 한도
    kr, fm = guard_case()
    rec = F.nio_guard(kr, fm, {}, must=(), prev={"v": 1, "bad": {}, "hy": {**B3, **H1}, "capped": True})
    assert rec["capped"] is True and rec["new"] == ["376270", "478560"] and rec["prev"] is True
    # 지난번에 없던 해가 걸리면 새로 걸린 것: 478560 은 2025 만 걸렸었어요 → 새로 2 → 한도
    kr, fm = guard_case()
    rec = F.nio_guard(kr, fm, {}, must=(), prev={"v": 1, "bad": {"478560": [2025], **H1}, "hy": {"478560": [2025], **H1}})
    assert rec["new"] == ["478560"] and rec["old"] == 1 and rec["capped"] is False
    monkeypatch.setattr(F, "NIO_CHK_MAX", 0)
    kr, fm = guard_case()
    rec = F.nio_guard(kr, fm, {}, must=(), prev={"v": 1, "bad": {"478560": [2025], **H1}, "hy": {"478560": [2025], **H1}})
    # (2026-12-29) 한도에 걸린 실행도 지난 발행본에 이미 걸린 해(376270 2023 · 478560 2025)는 보통 날처럼 비워요 · 새로 걸린 해(478560 2023 · 2024)만 남겨요
    assert rec["capped"] is True and rec["bad"] == {"376270": [2023], "478560": [2025]}
    assert fm["478560"]["nio3"] == [None, 0.0, 0.0] and fm["478560"]["nioBad"] == [0] and fm["376270"]["nio3"][2] is None
    assert rec["knownCarry"] == {"v": 1, "known": {"376270": [2023], "478560": [2025]}}
    json.dumps(rec, allow_nan=False)
    assert F.nio_known({"v": 1, "bad": {"478560": [2025, "x"], 5: [1]}}) == {"478560": {2025}}


def test_companies_without_a_fiscal_year_are_skipped_and_logged(capsys):
    # (리뷰 #262 NIT 5) 사업연도(fy)를 모르면 비운 해를 corp.json 에 적을 수 없어요: 보지 않고 크게 남겨요
    kr, fm = guard_case()
    kr[0]["fy"] = None
    before = copy.deepcopy(fm["478560"])
    rec = F.nio_guard(kr, fm, {}, must=())
    out = capsys.readouterr().out
    assert fm["478560"] == before and rec["nofy"] == 1 and "478560" not in rec["hit"] and rec["co"] == 2
    assert rec["bad"] == {"376270": [2023]}
    assert any(x.startswith("  !! ") and "사업연도(fy)를 몰라 보지 않은 곳 1 (478560" in x for x in out.splitlines()), out
    w = V.nio_chk_problems({"nioChk": {**rec}}, [co("376270", nio3=[-238.4, -76.5, None], nioChk=[2023])])[1]
    assert any("사업연도를 몰라 보지 않은 회사 1" in x for x in w), w


def test_main_hands_the_last_publish_record_to_the_guard():
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    m = src[src.index("\ndef main("):]
    assert m.index("prev = read_prev_data()") < m.index('nio_guard(kr, fin_map, kmeta.get("_prefShares") or {}, prev=(prev or {}).get("nioChk"), '
                                                        'px=px_date, hol=hol)')


def test_guard_skips_foreign_and_not_won_statements():
    # 해외 기업(9…) · 원화가 아닌 재무제표는 금액을 모두 비우는 회사라 보지 않아요 (blank_non_won · build_corp)
    fm = {"950999": fin_of("478560"), "376270": fin_of("376270")}
    fm["376270"]["cur"] = "USD"
    kr = [stock("950999", shr=SH["478560"]), stock("376270"), stock("478560", cls="us")]
    fm["478560"] = fin_of("478560")
    before = copy.deepcopy(fm)
    rec = F.nio_guard(kr, fm, {}, must=())
    assert fm == before and rec["co"] == 0 and rec["hit"] == []


def test_fill_multiples_writes_the_check_basis_without_the_minority_mark():
    kr, fm = guard_case()
    F.nio_guard(kr, fm, {}, must=())
    fm["478560"].update({"nciBs": 92184907, "nciPl": -5734306793})                # 비지배지분이 있어도 nci 표시는 how total 에만
    extra = F.fill_multiples(kr[:1], fm, {})
    e = extra["478560"]["epsIn"]
    assert e["b"] == "t" and e["how"] == "chk" and "nci" not in e and e["ni"] == 99.4
    assert kr[0]["eps"] == round(99.4e8 / SH["478560"]) and "roeIn" not in extra["478560"]
    assert "nio3" not in extra["478560"] and "epsFy" not in extra["478560"]


def test_corp_json_says_which_years_were_blanked():
    kr, fm = guard_case()
    F.nio_guard(kr, fm, {}, must=())
    corp = F.build_corp(kr, fm, "2026-12-16")
    rows = {c["t"]: c for c in corp["companies"]}
    assert rows["478560"]["nioChk"] == [2023, 2024, 2025] and rows["478560"]["nio3"] == [None, None, None]
    assert rows["376270"]["nioChk"] == [2023] and rows["376270"]["nio3"] == [-238.4, -76.5, None]
    assert "nioChk" not in rows["004170"]
    json.dumps(corp, allow_nan=False)


def test_main_runs_the_guard_before_eps_and_records_it():
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    m = src[src.index("\ndef main("):]
    a, b, c = m.index("blank_non_won(kr, fin_map)"), m.index("nio_chk = nio_guard(kr, fin_map"), m.index("mult_extra = fill_multiples(")
    assert a < b < c < m.index("corp = build_corp(")
    assert '**({"nioChk": nio_chk} if nio_chk else {})' in m
    assert "nioChk" in F.UNITS and not V.BAD_WORD.search(F.UNITS["nioChk"])


# ── 5. 관문 (경고만) ───────────────────────────────────────────
def co(t, **k):
    return {"t": t, "nk": f"회사{t}", "fy": 2025, **k}


REC = {"v": 1, "on": True, "co": 3, "ev3": 3, "ev1": 0, "yrs": {"sum": 6, "eps": 6, "none": 0}, "hit": ["478560"],
       "bad": {"478560": [2023, 2024, 2025]}, "kept": [], "capped": False, "max": 25}


def test_gate_row_reports_and_checks_the_record():
    good = [co("478560", nio3=[None, None, None], nioChk=[2023, 2024, 2025], epsIn={"b": "t", "how": "chk", "sh": 25830298, "ni": 99.4},
               nioMin={"ok": True, "nci": 0.9, "base": 56.4, "pct": 1.6, "why": "small"}),
            co("005930", nio3=[452068.0, 1, 1], epsRep=6000.0, epsIn={"b": "o", "sh": 5969782550, "ni": 1})]
    head, warns, det = V.nio_chk_problems({"nioChk": REC}, good)
    assert "어긋남 1" in head and "478560 2023·2024·2025" in head
    assert warns == ["새로 걸린 회사 1: 478560"] and det == []                  # 기록에 new 가 없으면 (예전 모양) 모두 새로 걸린 것
    bad = copy.deepcopy(good)
    bad[0]["nio3"] = [0.9, None, None]
    bad[0]["epsIn"]["b"] = "o"
    bad.append(co("075180", nio3=[27.7, 1, 1], epsRep=-27.0, epsIn={"b": "o", "sh": 19200000, "ni": -9.0}))
    head, warns, det = V.nio_chk_problems({"nioChk": REC}, bad)
    assert any("비운 해의 nio3 가 차 있음" in w for w in warns) and any("epsIn.b o" in w for w in warns)
    assert any("부호가 다른 회사 1" in w for w in warns) and det == ["075180 회사075180 지배주주 27.7억 · 기본주당이익 -27원"]
    # 기록이 없는데 표시가 있음 · 기록과 표시가 다름 · 멈춤 · 한도 · 꺼짐 · 필수 종목
    assert any("기록은 없는데" in w for w in V.nio_chk_problems({}, good)[1])
    assert any("≠ corp.json nioChk" in w for w in V.nio_chk_problems({"nioChk": {**REC, "bad": {}}}, good)[1])
    assert V.nio_chk_problems({"nioChk": {"v": 1, "err": "KeyError"}}, [])[1] == ["검사가 오류로 멈춤 (KeyError) — 아무것도 비우지 않았어요"]
    w = V.nio_chk_problems({"nioChk": {**REC, "capped": True, "on": False, "kept": ["005930"], "hit": [], "bad": {}}}, [])[1]
    assert len(w) == 3
    # 작은 주당이익 (× 주식 수 1억 미만) · 0 근처는 안 봐요
    small = [co("064240", nio3=[0.2, 1, 1], epsRep=1.0, epsIn={"b": "o", "sh": 34694251, "ni": 0.2})]
    assert V.nio_chk_problems({"nioChk": {**REC, "hit": [], "bad": {}}}, small)[1] == []


def test_gate_names_new_hits_and_counts_old_ones():
    # (리뷰 #262 NIT 4) 새로 걸린 회사는 이름으로, 지난 발행본에도 걸린 회사는 수만 · 비운 채 그대로인 지난번 것은 경고하지 않아요
    rows = [co("478560", nio3=[None, None, None], nioChk=[2023, 2024, 2025], epsIn={"b": "t", "how": "chk", "sh": 25830298, "ni": 99.4},
               nioMin={"ok": True, "nci": 0.9, "base": 56.4, "pct": 1.6, "why": "small"}),
            co("376270", nio3=[-238.4, -76.5, None], nioChk=[2023], epsIn={"b": "o", "sh": 7253247, "ni": -134.9})]
    rec = {**REC, "hit": ["376270", "478560"], "new": ["376270"], "old": 1, "prev": True,
           "bad": {"376270": [2023], "478560": [2023, 2024, 2025]}, "noBlank": {}, "nofy": 0}
    head, warns, det = V.nio_chk_problems({"nioChk": rec}, rows)
    assert "새로 걸린 곳 1: 376270" in head and "지난 발행본에도 걸린 곳 1" in head and warns == ["새로 걸린 회사 1: 376270"]
    head, warns, det = V.nio_chk_problems({"nioChk": {**rec, "new": [], "old": 2}}, rows)
    assert "새로 걸린 곳 0" in head and "지난 발행본에도 걸린 곳 2" in head and warns == [] and det == []
    rep = _Rep()
    V.check_nio_guard(rep, {"nioChk": {**rec, "new": [], "old": 2}}, rows, {"nioChk": rec})
    assert rep.rows[-1][1] is True and rep.rows[-1][3] is False                        # 지난번 것만: 경고 없음
    rep = _Rep()
    V.check_nio_guard(rep, {"nioChk": rec}, rows, {"nioChk": rec})
    assert rep.rows[-1][1] is True and rep.rows[-1][3] is True and "376270" in rep.rows[-1][2]


class _Rep:
    def __init__(self):
        self.rows, self.details = [], []

    def add(self, name, ok, value, threshold, warn=False):
        self.rows.append((name, ok, value, warn))

    def detail(self, title, items):
        self.details.append((title, items))


def test_gate_row_never_fails():
    rep = _Rep()
    V.check_nio_guard(rep, {"nioChk": REC}, [co("478560", nio3=[None, None, None], nioChk=[2023, 2024, 2025])], {})
    assert rep.rows[-1][0] == V.NIO_CHK_ROW and rep.rows[-1][1] is True and rep.rows[-1][3] is True
    rep = _Rep()
    V.check_nio_guard(rep, {}, [], {"nioChk": REC})                         # 직전 발행본에는 있었는데 없음: 경고
    assert rep.rows[-1][1] is True and rep.rows[-1][3] is True and "직전 발행본" in rep.rows[-1][2]
    rep = _Rep()
    V.check_nio_guard(rep, {}, [], {})                                      # 이 검사 전 데이터 · DART 를 읽지 않은 실행
    assert rep.rows[-1][1] is True and rep.rows[-1][3] is False
    rep = _Rep()
    V.check_nio_guard(rep, {"nioChk": REC}, None, {})                       # 오류여도 실패하지 않아요
    assert rep.rows[-1][1] is True and rep.rows[-1][3] is True and "오류" in rep.rows[-1][2]
    src = open(os.path.join(ROOT, "validate_data.py"), encoding="utf-8").read()
    assert "    check_nio_guard(rep, data, comps, pdata)" in src


# ── 6. 소수주주 몫 (Jack, 2026-12-16 E1): 회사 전체 순이익으로 계산할지, PER · EPS · ROE 를 비울지 ─────────────────
def test_minority_part_of_the_two_this_year_cases_is_small():
    # 블랙야크아이앤씨: 2025 재무상태표 비지배지분 0.9억 ÷ 2025 회사 전체 순이익 −56.4억 = 1.6% · 2026 3분기 1.5억 ÷ 최근 4개 분기 99.4억 = 1.5%
    b = fin_of("478560")
    assert F.nio_minority(b, "eps") == {"ok": True, "nci": 0.9, "base": 56.4, "pct": 1.6, "why": "small"}
    b["ttm"], b["bs2"] = {"ni": 99.4}, {"eq": 433.9, "eqo": 432.4, "nciBs": 1.5}
    assert F.nio_minority(b, "eps") == {"ok": True, "nci": 0.9, "base": 56.4, "pct": 1.6, "why": "small"}
    # 새론오토모티브: 비지배지분 줄이 없고 자본총계 = 지배기업 소유주지분 (2025 · 2026 3분기 모두) — 소수주주가 없어요
    s = fin_of("075180")
    assert s["nciBs"] is None and s["eq"] == s["eqo"] == 2449.5
    s["ttm"], s["bs2"] = {"ni": -45.9}, {"eq": 2369.5, "eqo": 2369.5}
    assert F.nio_minority(s, "eps") == {"ok": True, "nci": 0.0, "base": 5.2, "pct": 0.0, "why": "small"}


def test_minority_part_takes_the_bigger_period_and_needs_both_measures():
    ev = {"m": [1.0, 0, 0], "e": None, "c": [1.0, 0, 0], "b": 1.0, "x": 3}    # 포괄손익의 비지배지분 몫 1억 (1%) · 지난해 말 비지배지분 1억
    f = {"ni": [100.0, 1, 1], "eq": 1000.0, "eqo": 999.0, "nciBs": 1.0, F.NIO_EV_KEY: ev}
    assert F.nio_minority(f)["ok"] is True                                   # 1%
    assert F.nio_minority({**f, "nciBs": 2.0})["why"] == "big"               # 정확히 2% 는 작지 않아요
    assert F.nio_minority({**f, "nciBs": 1.94})["ok"] is True                # 0.1억 단위로 재요 (1.99 → 2.0 은 큼)
    # 최신 분기: 그 분기 재무상태표의 비지배지분 ÷ 최근 4개 분기 순이익 — 더 큰 쪽
    q = {**f, "ttm": {"ni": 50.0}, "bs2": {"eq": 1000.0, "eqo": 998.5}}
    assert F.nio_minority(q) == {"ok": False, "nci": 1.5, "base": 50.0, "pct": 3.0, "why": "big"}
    q2 = {**f, "ttm": {"ni": 50.0}, "bs2": {"eq": 1000.0}}                    # 분기 비지배지분을 모르면 사업보고서 것 (1.0 ÷ 50 = 2%)
    assert F.nio_minority(q2)["why"] == "big"
    # 자본총계가 순이익보다 작으면 자본총계로 (지분이 크면 이익보다 몫이 클 수 있어요)
    assert F.nio_minority({"ni": [1000.0, 1, 1], "eq": 40.0, "eqo": 39.0, F.NIO_EV_KEY: ev})["why"] == "big"
    # 잴 값이 없으면 작다고 보지 않아요 (ok 가 False — why 만이 아니라)
    for g, why in (({"ni": [100.0, 1, 1], "eq": 1000.0, F.NIO_EV_KEY: ev}, "noNci"),
                   ({"ni": [None, 1, 1], "eq": 1000.0, "eqo": 1000.0, F.NIO_EV_KEY: ev}, "noNi"),
                   ({"ni": [0.0, 1, 1], "eq": 1000.0, "eqo": 1000.0, F.NIO_EV_KEY: ev}, "noNi"),
                   ({**f, "ttm": {"ni": 0.0}}, "noNi"),
                   ({**f, "eq": 0.0, "eqo": -1.0}, "noEq")):                  # 자본총계 0: 이유는 '순이익이 없어요'가 아니에요 (리뷰 N2)
        r = F.nio_minority(g)
        assert r["ok"] is False and r["why"] == why, (g, r)
    # 합계가 어긋난 해: 지배주주 줄과 따로인 비지배지분 순이익 줄도 2% 미만이어야
    pl = {**f, F.NIO_EV_KEY: {**ev, "m": [-5.0, 0, 0]}}
    assert F.nio_minority(pl, "sum")["why"] == "pl" and F.nio_minority(pl, "eps")["ok"] is True
    assert F.nio_minority({**f, F.NIO_EV_KEY: {**ev, "m": [-1.0, 0, 0]}}, "sum+eps")["ok"] is True
    for r in (F.nio_minority(q), F.nio_minority(pl, "sum")):
        json.dumps(r, allow_nan=False)


def test_minority_that_left_during_the_year_is_not_small():
    """(리뷰 B1) 해 중간에 소수주주가 나가면 해 말 비지배지분은 0 이지만 그해 순이익에는 그들 몫이 있어요. 실제 2025 사업보고서 세 곳
    (합계가 맞는 회사): 지난해 말 비지배지분과 포괄손익의 비지배지분 몫이 각각 잡아요."""
    cases = {"300720": (811.4, 69.0, 1193.6), "009160": (223.5, 20.6, 2344.6), "064240": (-21.7, -21.7, 117.8)}
    for t, (ni0, ci0, start) in cases.items():
        f = fin_of(t)
        ev = f[F.NIO_EV_KEY]
        assert f["ni"][0] == ni0 and ev["c"][0] == ci0 and ev["b"] == start and ev["x"] > 0, (t, f["ni"], ev)
        assert abs((f.get("nciBs") or 0) + 0) < 0.1 and abs(f["eq"] - f["eqo"]) < 0.1, t   # 해 말 비지배지분은 0
        r = F.nio_minority(f, "eps")
        assert r["ok"] is False and r["why"] == "big", (t, r)                  # 지난해 말 비지배지분으로
        f[F.NIO_EV_KEY] = {**ev, "b": None}
        r = F.nio_minority(f, "eps")
        assert r["ok"] is False and r["why"] == "ci", (t, r)                   # 그것을 몰라도 포괄손익의 비지배지분 몫으로
        f[F.NIO_EV_KEY] = {**ev, "b": None, "c": None}
        r = F.nio_minority(f, "eps")
        assert r["ok"] is False and r["why"] == "noCi", (t, r)                 # 둘 다 모르면 잴 수 없어요 (소수주주 줄이 있어요)


def test_comprehensive_income_share_decides_and_its_absence_blanks_unless_no_minority_at_all():
    # 블랙야크아이앤씨: 포괄손익의 비지배지분 몫 0.9억 ÷ 56.4억 = 1.6% — 그대로 작아요
    b = fin_of("478560")
    assert F.nio_minority(b, "eps")["ok"] is True
    b[F.NIO_EV_KEY] = {**b[F.NIO_EV_KEY], "c": [1.2, 0.0, 0.0]}               # 1.2 ÷ 56.4 = 2.1%
    assert F.nio_minority(b, "eps")["why"] == "ci"
    b[F.NIO_EV_KEY] = {**b[F.NIO_EV_KEY], "c": None}                         # 그 줄이 없어요 (소수주주 줄은 있어요)
    assert F.nio_minority(b, "eps")["why"] == "noCi"
    del b[F.NIO_EV_KEY]                                                      # 3년 증거가 없는 예전 캐시 항목 (ev1)
    assert F.nio_minority(b, "eps")["why"] == "noCi"
    # 새론오토모티브: 소수주주 줄이 아예 없고 지난해 말 · 올해 말 자본총계 = 지배기업 소유주지분 — 포괄손익 줄이 없어도 작아요
    s = fin_of("075180")
    assert s[F.NIO_EV_KEY]["c"] is None and s[F.NIO_EV_KEY]["x"] == 0 and s[F.NIO_EV_KEY]["b"] == 0.0
    assert F.nio_minority(s, "eps")["ok"] is True
    for ev in ({**s[F.NIO_EV_KEY], "b": None}, {**s[F.NIO_EV_KEY], "b": 0.5}, {**s[F.NIO_EV_KEY], "x": 1}):
        r = F.nio_minority({**s, F.NIO_EV_KEY: ev}, "eps")
        assert r["ok"] is False, (ev, r)


def big_case():
    kr, fm = guard_case()
    b = fm["478560"]
    b["nciBs"], b["eqo"] = 30.0, 353.6                                       # 비지배지분 30억 ÷ 56.4억 = 53%
    return kr, fm


def test_big_minority_blanks_per_eps_roe_instead_of_using_the_whole_profit(capsys):
    kr, fm = big_case()
    kr[0]["roe"] = -14.7                                                     # parse_dart_list 의 예전 값 (전체 ÷ 전체)
    rec = F.nio_guard(kr, fm, {}, must=())
    b = fm["478560"]
    assert b["nioNa"] is True and b["nioMin"]["ok"] is False and b["nioMin"]["why"] == "big"
    assert rec["na"] == ["478560"] and rec["min"] == {"478560": b["nioMin"]["pct"]} and rec["nciMax"] == 0.02
    out = capsys.readouterr().out
    assert "회사 전체 순이익으로 계산 0 · PER·EPS·ROE 비움 1" in out and "478560 53.19%" in out
    assert F.eps_source(b) is None and F.roe_source(b) is None
    extra = F.fill_multiples(kr[:1], fm, {})
    assert kr[0]["eps"] is None and kr[0]["per"] is None and kr[0]["roe"] is None
    assert "epsIn" not in extra.get("478560", {}) and "roeIn" not in extra.get("478560", {})
    assert "PER · EPS · ROE 를 비운 곳 1" in capsys.readouterr().out
    corp = F.build_corp(kr, fm, "2026-12-16", extra=extra)
    row = {c["t"]: c for c in corp["companies"]}["478560"]
    assert row["nioMin"]["ok"] is False and row["nioChk"] == [2023, 2024, 2025] and "epsIn" not in row
    assert row.get("eps") is None and row.get("per") is None and row.get("roe") is None
    json.dumps(corp, allow_nan=False)
    json.dumps(rec, allow_nan=False)
    # 관문: 이름은 요약에만 (경고 아님) · 남은 숫자는 경고
    head, warns, _ = V.nio_chk_problems({"nioChk": {**REC, "new": []}}, [row])
    assert "PER·EPS·ROE 를 비운 곳 1 (478560 big" in head and warns == [], (head, warns)
    head, warns, _ = V.nio_chk_problems({"nioChk": {**REC, "new": []}}, [{**row, "per": 8.7}])
    assert any("비웠어야 하는데 남아 있음" in w for w in warns)


def test_small_minority_keeps_the_whole_profit_basis_and_corp_json_carries_the_receipt():
    kr, fm = guard_case()
    F.nio_guard(kr, fm, {}, must=())
    b = fm["478560"]
    assert "nioNa" not in b and b["nioMin"] == {"ok": True, "nci": 0.9, "base": 56.4, "pct": 1.6, "why": "small"}
    assert "nioMin" not in fm["376270"]                                      # 2년 전만 비운 회사는 재지 않아요
    extra = F.fill_multiples(kr[:2], fm, {})
    corp = F.build_corp(kr, fm, "2026-12-16", extra=extra)
    rows = {c["t"]: c for c in corp["companies"]}
    assert rows["478560"]["nioMin"]["ok"] is True and rows["478560"]["epsIn"]["how"] == "chk"
    assert "nioMin" not in rows["376270"]
    assert "nioMin" in F.UNITS and not V.BAD_WORD.search(F.UNITS["nioMin"])


def test_gate_wants_the_minority_receipt_where_this_year_was_blanked():
    rows = [co("478560", nio3=[None, None, None], nioChk=[2023, 2024, 2025], epsIn={"b": "t", "how": "chk", "sh": 25830298, "ni": 99.4})]
    warns = V.nio_chk_problems({"nioChk": {**REC, "new": []}}, rows)[1]
    assert any("소수주주 몫(nioMin) 없음" in w for w in warns)
    rows2 = [co("376270", nio3=[-238.4, -76.5, None], nioChk=[2023], nioMin={"ok": True}, epsIn={"b": "o", "sh": 7253247, "ni": -134.9})]
    warns = V.nio_chk_problems({"nioChk": {**REC, "bad": {"376270": [2023]}, "hit": ["376270"], "new": []}}, rows2)[1]
    assert any("올해를 비우지 않았는데 nioMin" in w for w in warns)
    warns = V.nio_chk_problems({"nioChk": {**REC, "hit": [], "bad": {}}}, [co("1", nioMin={"ok": True})])[1]
    assert any("nioChk 없이 nioMin" in w for w in warns)
