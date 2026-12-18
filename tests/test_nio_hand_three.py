# -*- coding: utf-8 -*-
"""손 목록(data/nio_known_wrong.csv)에 2026-12-18 더한 세 회사 다섯 줄 (Jack 12-16 저녁 규칙: 이미 찾은 틀린 지배주주 순이익은 더 넓은 검사를
기다리지 않고 이름으로 화면에서 빼요 · #262 와 같은 줄로).

#278 을 만들며 사업보고서의 모든 줄로 검사를 다시 돌려 보니 058110 멕아이씨에스 2023 · 2024 · 2025, 348340 뉴로메카 2024, 360350 코셈 2023 의
지배주주 (+ 비지배지분) 순이익 줄이 총포괄손익의 몫이라 당기순이익과 맞지 않았어요 (두 줄의 합이 총포괄손익과 원 단위까지 같아요). 매일 실행은
이 세 회사의 캐시 항목에 3년 증거(nioEv)가 없고 캐시 값도 의심스럽지 않아 다시 받지 않아서 검사가 보지 못해요. 이 시험은
  - 실제 사업보고서(픽스처 tests/fixtures/dart_nio_hand_three.json · 네트워크 없음)로 다섯 해가 틀린 것과, 증거가 없으면 검사가 못 보는 것,
  - 목록의 줄이 그 다섯 해를 #262 와 같은 길로 비우는 것 (멕아이씨에스 올해: 소수주주 몫을 2% 미만이라 할 수 없어 비움 줄 · 지난 해: 그 해만),
  - 멕아이씨에스의 올해 줄이 다시 읽기(nio2)를 부르고, 그 뒤에는 #262 의 합계 검사가 같은 해를 같은 길로 스스로 잡는 것,
  - 목록에 이 회사들의 줄이 있으면 그 값이 사업보고서와 맞는 것을 지켜요.
줄 수나 회사를 묶어 두지 않아요 (더 넓은 검사가 목록을 대신해 줄을 빼도 시험을 고치지 않게 · 리뷰 #268 N4)."""
import copy
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402

with open(os.path.join(ROOT, "tests", "fixtures", "dart_nio_hand_three.json"), encoding="utf-8") as _f:
    ST = json.load(_f)["statements"]
# 2026-12-18 발행본의 주식 수 (corp.json epsIn.sh)
SH = {"058110": 16237254, "348340": 23408424, "360350": 5447447}
# (코드, 해, 사업보고서의 지배주주 순이익 = 발행본의 틀린 값, 바른 값 = 당기순이익 − 비지배지분 순이익 줄, 화면) — 억원
FIVE = [("058110", 2023, -171.1, -161.2, "e2"), ("058110", 2024, -102.6, -101.7, "e2"), ("058110", 2025, -25.9, -25.3, "na"),
        ("348340", 2024, -166.7, -167.5, "e2"), ("360350", 2023, 16.0, 16.8, "e2")]


def fin_of(t):
    return F.parse_dart_list(copy.deepcopy(ST[t]["rows"]))["_fin"]


def old_cache(f):
    """매일 실행의 캐시 항목처럼 (증거 nioEv 없이)"""
    return {k: v for k, v in f.items() if k != F.NIO_EV_KEY}


def stock(t):
    return {"t": t, "nk": ST[t]["name"], "cls": "kr", "fy": 2025, "shr": SH[t], "price": 5000.0}


def row(t, y, shown, line=9):
    return {"t": t, "nk": ST[t]["name"], "y": y, "f": "nio3", "shown": shown, "right": None, "cause": "까닭", "rc": ST[t]["rcept"],
            "line": line}


def run(fm):
    """손 목록의 다섯 줄 → nio_hand_mark → nio_guard → nio_hand_report (매일 실행의 순서)"""
    kr = [stock(t) for t in sorted(fm)]
    rows = [row(t, y, shown) for t, y, shown, _, _ in FIVE]
    mark = F.nio_hand_mark(kr, fm, rows, ())
    rec = F.nio_guard(kr, fm, {}, must=())
    return kr, mark, rec, F.nio_hand_report(mark, rec, fm)


# ── 1. 사업보고서: 다섯 해가 틀렸고, 증거가 없으면 검사가 못 봐요 ─────────────────
@pytest.mark.parametrize("t, y, shown, right, screen", FIVE)
def test_the_filing_does_not_add_up_in_those_years(t, y, shown, right, screen):
    f = fin_of(t)
    i = 2025 - y
    m = f[F.NIO_EV_KEY]["m"][i]
    assert f["nio3"][i] == shown and abs(f["ni"][i] - m - right) < 0.05 + 1e-9
    assert abs(shown + m - f["ni"][i]) > F.NIO_CHK_SUM_TOL                     # 지배주주 + 비지배지분 ≠ 당기순이익
    assert i in F.nio_check(f, SH[t])["bad"]                                    # 증거가 있으면 #262 의 합계 검사가 잡아요
    if t != "058110":                                                           # 그해 소수주주가 없어 더 넓은 검사도 잡아요
        assert F.nio_check_wide(f)["bad"].get(i) == F.NIO_WIDE_WHY


def test_the_other_years_add_up_and_are_left_alone():
    assert set(F.nio_check(fin_of("058110"), SH["058110"])["bad"]) == {0, 1, 2}
    assert set(F.nio_check(fin_of("348340"), SH["348340"])["bad"]) == {1}      # 2023 은 0.07억 (반올림 폭 안) · 2025 는 맞아요
    assert set(F.nio_check(fin_of("360350"), SH["360350"])["bad"]) == {2}


@pytest.mark.parametrize("t", sorted(SH))
def test_without_the_evidence_the_daily_run_cannot_see_them(t):
    # 매일 실행의 캐시 항목 (증거 없이 저장됨): 검사가 못 보고, 의심스러운 항목을 다시 받는 규칙(nio1 · nio3)도 이 항목을 다시 받지 않아요 —
    # 그래서 목록에 올려요. 올해 줄이 있는 회사(멕아이씨에스)는 목록이 다시 받게 해요 (nio2 · needs_nio_ev_any).
    o = old_cache(fin_of(t))
    d = {"_inc": {}, "_fin": o}
    assert F.nio_check(o, SH[t])["bad"] == {} and F.nio_check_wide(o)["bad"] == {}
    assert not F.needs_nio_ev(d) and not F.needs_nio_wide(d)
    assert F.needs_nio_ev_any(d)


# ── 2. 목록의 줄: #262 와 같은 길로 비워요 ────────────────────────────────
def test_the_five_rows_blank_those_years_with_the_lines_the_check_gives():
    fm = {t: old_cache(fin_of(t)) for t in SH}                                  # 오늘 캐시처럼 (증거 없이)
    kr, mark, rec, hand = run(fm)
    assert mark["stale"] == [] and len(mark["marked"]) == 5
    assert rec["bad"] == {"058110": [2023, 2024, 2025], "348340": [2024], "360350": [2023]} and not rec["capped"]
    # 멕아이씨에스 올해: 소수주주 몫을 잴 수 없어(포괄손익의 비지배지분 몫이 없어요) 비움 줄 — PER·EPS·ROE 빈 칸
    f = fm["058110"]
    assert f["nio3"] == [None, None, None] and f["nioBad"] == [0, 1, 2] and f["nio"] is None
    assert f["nioMin"]["ok"] is False and f["nioNa"] is True and F.eps_source(f) is None
    # 지난 해: 그 해만 비우고 EPS 는 그대로 지배주주 순이익 (앱: 그 해가 필요한 카드에 E2 줄)
    assert fm["348340"]["nio3"] == [-219.7, None, -176.6] and fm["348340"]["nioBad"] == [1] and "nioMin" not in fm["348340"]
    assert fm["360350"]["nio3"] == [-6.5, 10.0, None] and fm["360350"]["nioBad"] == [2] and "nioMin" not in fm["360350"]
    assert F.eps_source(fm["348340"])[1] == "o" and F.eps_source(fm["360350"])[1] == "o"
    assert hand["na"] == ["058110 2025"] and hand["e1"] == [] and sorted(hand["e2"]) == ["058110 2023", "058110 2024", "348340 2024", "360350 2023"]
    assert hand["self"] == [] and hand["stale"] == hand["ofs"] == hand["left"] == hand["err"] == []
    corp = {c["t"]: c for c in F.build_corp(kr, fm, "2026-12-18")["companies"]}
    assert corp["058110"]["nioChk"] == [2023, 2024, 2025] and corp["058110"]["nioMin"]["ok"] is False
    assert corp["348340"]["nioChk"] == [2024] and corp["360350"]["nioChk"] == [2023]
    s = stock("058110")
    s.update({"eps": 185.0, "per": 7.7, "roe": -7.1})
    F.fill_multiples([s], {"058110": f}, {})
    assert s["eps"] is None and s["per"] is None and s["roe"] is None
    json.dumps(rec, allow_nan=False)


def test_after_the_reread_the_checks_catch_the_same_years_the_same_way():
    # 첫 DART 실행: 멕아이씨에스는 목록의 올해 줄 때문에 증거를 다시 받아요(nio2) → #262 의 합계 검사가 세 해를 스스로 잡아요 (self) ·
    # 소수주주 몫 2.96% (지난해 말 비지배지분 0.8억 ÷ 27억) 라 올해는 그대로 비움 줄. 다른 둘은 증거가 생기면 그때 스스로 잡아요.
    for got in ({"058110": fin_of("058110"), "348340": old_cache(fin_of("348340")), "360350": old_cache(fin_of("360350"))},
                {t: fin_of(t) for t in SH}):
        kr, mark, rec, hand = run(got)
        assert rec["bad"] == {"058110": [2023, 2024, 2025], "348340": [2024], "360350": [2023]}
        assert got["058110"]["nioMin"]["ok"] is False and got["058110"]["nioMin"]["why"] == "big" and got["058110"]["nioNa"] is True
        assert hand["na"] == ["058110 2025"] and len(hand["e2"]) == 4 and hand["e1"] == []
        assert {"058110 2023", "058110 2024", "058110 2025"} <= set(hand["self"])
        evd = {t for t, f in got.items() if F.NIO_EV_KEY in f}
        assert set(hand["self"]) == {f"{t} {y}" for t, y, *_ in FIVE if t in evd}


# ── 3. 목록에 있는 줄은 사업보고서와 맞아요 ─────────────────────────────────
def test_the_shipped_rows_for_these_companies_match_the_filing():
    rows, errs = F.load_nio_hand()
    assert errs == []
    want = {(t, y): (shown, right) for t, y, shown, right, _ in FIVE}
    for r in rows:
        if r["t"] not in ST:
            continue
        assert (r["t"], r["y"]) in want, r
        shown, right = want[(r["t"], r["y"])]
        assert r["shown"] == shown and r["right"] == right and r["rc"] == ST[r["t"]]["rcept"] and r["nk"] == ST[r["t"]]["name"], r
