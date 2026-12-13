# -*- coding: utf-8 -*-
"""분할 확인의 실행당 새 DART 호출 한도 75 (2026-12-13 · Jack 의 Q9 답 · 새 시험 파일).

예전 50 (브리프 2026-11-23). 기다리는 시드를 더 빨리 묻게 (실행마다 약 19 → 31건) 75 로 올렸어요. 여기서 보는 것:
1. 진짜 한도가 75 이고 무상증자 한도 (100) · 후보 하나의 상한은 그대로예요.
2. 분할 루프가 진짜 한도로 돌아요: 후보 하나에 1회면 쓴 호출 + KR_SPLIT_ONE_MAX (11) 가 75 를 넘지 않을 때까지 물어요 (65회 · 66 + 11 > 75) · splitsKr.cap 75 ·
   로그의 두 한도 줄에 75.
3. 같은 장면에서 무상증자는 여전히 0 부터 자기 100 (분할 한도가 커져도 무상증자 한도는 줄지 않아요).
4. '한 실행에 새로 생긴 … 16건 이상이면 실패' 줄 (관문은 그대로): 실제 발행 (12-07 ~ 12-11) 의 분할 판정은 '없음' 이 약 16% (131건 중 21) · 새
   nofile 은 실행마다 0 ~ 5건 (50 에서). 75 에서 '없음' 이 20% 인 실행들은 모두 지나요 (가장 많아야 14건). 25% 면 첫 실행이 17건으로 실패하고 다음
   실행은 지나요 (판정이 보관돼 그 실행의 것이 아니에요 · RUNBOOK 의 나가는 길) — Jack 이 Q9 에서 받아들인 위험 (약 100번에 1번) 이에요.
test_kr_bonus_budget.py 의 장면은 분할 50 으로 짜여 있어 그 파일 안에서만 50 으로 둬요 (그 파일의 맨 위 픽스처). test_kr_split_round2.py 의
'발행하지 못한 실행의 판정은 쌓이지 않아요' 장면도 50 으로 짰어요 (그 시험 안에서만 50).
"""
import datetime as dt
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import fetch_data as F  # noqa: E402
import test_kr_bonus as B  # noqa: E402
import test_kr_bonus_budget as BB  # noqa: E402  (장면 도우미만 · 그 파일의 픽스처는 이 파일에 들어오지 않아요)
import test_kr_split_round2 as R2  # noqa: E402
import test_kr_splits as K  # noqa: E402
import validate_data as V  # noqa: E402


def test_the_split_budget_is_75_and_the_others_did_not_move():
    assert F.KR_SPLIT_DART_PER_RUN == 75
    assert F.KR_BONUS_DART_PER_RUN == 100 and F.KR_BONUS_ONE_MAX == 4
    assert F.KR_SPLIT_ONE_MAX == 11


def test_the_split_loop_uses_75_and_the_bonus_loop_still_gets_its_own_100(monkeypatch):
    log = B.Log(monkeypatch)
    fake = BB.two_calls()
    monkeypatch.setattr(F, "kr_bonus_dart", fake)
    sp, bs = BB.split_seed(80), BB.bonus_seed(60)
    cl = BB.client(80, 60)
    _rows, info = F.kr_splits_fields(None, B.kr_rows(*[x["t"] for x in sp], *[c["t"] for c in bs]), [], cl, BB.TODAY, seed=sp,
                                     px_date=BB.PX, bseed=bs)
    assert info["calls"] == 65 and info["cap"] == 75 and info["wait"] == 15
    b = info["bonus"]
    assert b["calls"] == 98 and b["cap"] == 100 and b["wait"] == 11
    assert sum(cl.status.values()) == 65 + 98
    assert log.has("· 한국 분할 · 무상증자 DART 새 호출 (두 한도는 따로 세요): 분할 65 / 한도 75회 · 무상증자 98 / 한도 100회 · 합 163 / 175회")


def runs_at_the_real_budget(monkeypatch, share, n=7):
    K.Log(monkeypatch)
    monkeypatch.setattr(F, "kr_split_dart", R2.fake_dart(share))
    client, prev, today, out = K.FakeDart(), None, R2.TODAY, []
    for _ in range(n):
        cur, rows = R2.one_run(prev, client, today)
        ok = rows[V.KR_NOFILE_RUN_ROW][0]
        out.append((ok, len(cur["splitsKr"]["runNew"])))
        if ok != "FAIL":
            prev = cur                         # 실패한 실행은 발행하지 못해요 — 직전 발행본 그대로
        today += dt.timedelta(days=1)
    return out


def test_at_75_a_fifth_without_filings_still_publishes_every_run(monkeypatch):
    assert F.KR_SPLIT_DART_PER_RUN == 75
    out = runs_at_the_real_budget(monkeypatch, 0.2)
    assert all(ok == "PASS" for ok, _n in out), out
    assert max(n for _ok, n in out) == 14


def test_at_75_a_quarter_without_filings_stops_one_run_and_the_next_one_publishes(monkeypatch):
    """Jack 이 받아들인 위험: 실패한 실행 뒤 다음 실행이 스스로 지나요 (판정이 보관돼 다음 실행의 새 판정이 아니에요)."""
    out = runs_at_the_real_budget(monkeypatch, 0.25)
    assert out[0] == ("FAIL", 17) and all(ok == "PASS" for ok, _n in out[1:]), out


def test_on_a_busy_dart_day_the_bonus_loop_gets_what_the_75_left(monkeypatch):
    """#228 1차 리뷰 M1 의 바쁜 날 (오늘 DART 호출 10,000 넘음): 무상증자는 분할이 남긴 몫만 — 진짜 한도 75 에서 분할 65 → 무상증자 한도 10."""
    B.Log(monkeypatch)
    monkeypatch.setattr(F, "kr_bonus_dart", BB.two_calls())
    sp, bs = BB.split_seed(80), BB.bonus_seed(60)
    cl = BB.client(80, 60)
    cl.meta["dartDay"] = {"d": BB.TODAY.isoformat(), "n": F.DART_LATE_DAY_STOP + 1}
    info = F.kr_splits_fields(None, B.kr_rows(*[x["t"] for x in sp], *[c["t"] for c in bs]), [], cl, BB.TODAY, seed=sp, px_date=BB.PX,
                              bseed=bs)[1]
    assert info["calls"] == 65 and info["cap"] == 75 and info["bonus"]["cap"] == 10 and info["bonus"]["calls"] <= 10
