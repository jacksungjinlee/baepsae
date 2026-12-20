# -*- coding: utf-8 -*-
"""분할 시드 (data/kr_splits_seed.csv) 를 읽지 못한 날의 보유 종목 빼기 목록 (splitsKr.hold) — 2026-12-09.

시드는 한 줄이라도 틀리면 통째로 받지 않아요 (load_kr_split_seed). 그날 파이프라인은 크게 남기고 (seedErr · 관문 '시드를 읽지 못함') 오늘 찾은 · 이어 둔
후보만 봤는데, 보유 종목 빼기 목록은 오늘의 후보로 다시 만들어 시드에서만 온 줄 (DART 확인을 기다리는 wait — 12-08 발행본에 367줄 …) 이 조용히 빠졌어요:
2.0 이 그 사건 전에 산 보유 종목을 옛 주식 수로 줄도 없이 셌어요 (CLAUDE.md 재앙 1). 이제 지난 발행본의 그 출처 줄 (KR_HOLD_SEED) 을 오늘 목록의 종목만
이어요 (오늘 확인된 사건 · 오늘 줄과 같은 사건은 빼요 · holdErr · 관문이 경고해요 · 크게). 시드를 읽은 날은 예전과 똑같아요.
"""
import datetime as dt
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import test_kr_splits as K  # noqa: E402  (가짜 DART · 로그)
import test_v196a_fxhist_splits as T196  # noqa: E402

TODAY = dt.date(2026, 12, 9)
PX = "2026-12-08"
# 시드의 진짜 사건이 있는 종목 (고정 표 · 사람이 확인한 표 · 주식 수가 바뀌지 않은 사건의 종목이 아니에요): 000040 넷 (2026-07-28 은 가격 날짜 뒤 · late) ·
# 000180 둘 · 000300 두 날로 짝지은 사건 하나 (주식 수의 날 2026-01-14 · 기준가의 날 2026-01-15) · 000050 하나 (2026-12-13: 000440 의 사건이 사람이
# 확인한 표에 들어가 (넷째 묶음) 같은 조건 (시드 한 줄 · 어느 표에도 없음 · odd 시드에 없음) 의 000050 으로 바꿨어요). 1000x0 은 시드에 없는 시험 종목이에요
CODES = ("000040", "000180", "000300", "000050")
PXD = {"000040": "2026-07-01"}
MANUAL = sorted([t, d, "manual"] for t, d in F.KR_HOLD_MANUAL)
SEED_PATH = F.KR_SPLIT_SEED_PATH                       # 진짜 시드 (시험이 경로를 바꾸기 전에)


@pytest.fixture
def log(monkeypatch):
    return K.Log(monkeypatch)


@pytest.fixture
def broken_seed(tmp_path, monkeypatch):
    """진짜 시드를 옮겨 한 줄 (000440) 의 배율만 틀리게 — 로더가 파일 전체를 받지 않아요 (그날의 시드 후보는 하나도 없어요). 돌려주는 것: 진짜 시드의
    경로 (시드를 고친 날을 시험할 때)."""
    lines = open(F.KR_SPLIT_SEED_PATH, encoding="utf-8").read().splitlines()
    i = next(i for i, ln in enumerate(lines) if ln.startswith("000440,"))
    parts = lines[i].split(",")
    parts[2] = "7/3"
    lines[i] = ",".join(parts)
    p = tmp_path / "kr_splits_seed.csv"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(RuntimeError):
        F.load_kr_split_seed(str(p))
    good = F.KR_SPLIT_SEED_PATH
    monkeypatch.setattr(F, "KR_SPLIT_SEED_PATH", str(p))
    return good


def kr_of(*codes):
    return [{"t": t, "nk": t, "cls": "kr", "cap": 1.0, "shr": 1000, **({"pxd": PXD[t]} if t in PXD else {})} for t in codes]


def seed_rows(codes=CODES):
    """시드를 읽은 날 DART 없이 (client None) 그 종목들의 줄: 가격 날짜 (pxd) 뒤면 late · 아니면 wait · 날은 주식 수의 날과 기준가의 날 중 늦은 날."""
    out = []
    for c in F.load_kr_split_seed(SEED_PATH):
        if c["t"] in codes:
            late = c["d"] > PXD.get(c["t"], PX)
            out.append([c["t"], max(c["d"], c.get("dp") or c["d"]), "late" if late else "wait"])
    return sorted(out)


def without_manual(hold):
    return [x for x in hold if x[2] != "manual"]


def step(prev, kr, today=TODAY, px=PX):
    """kr_splits_step 그대로 (main 의 길 · DART 없음 · 다음은 부르지 않아요: 주식 수가 지난 발행본과 같아요 · 무상증자 시드 없음 · 어느 목록에도 없는
    사건의 시드 (data/kr_hold_seed.csv · odd · #232) 없음 — 이 파일은 분할 시드만 봐요. 분할 시드를 읽지 못한 날 진짜 odd 시드와 함께 도는 길은
    tests/test_kr_hold_odd.py 가 봐요)."""
    sp = {"splits": [], "splitsFrom": V.SPLITS_FROM}
    return F.kr_splits_step(sp, prev, kr, None, today, [], px_date=px, daum=lambda *a, **k: 1 / 0, bonus=True, bseed=[], oseed=[])


def prev_of(out, px):
    return {"pxDate": px, "splits": out["splits"], "stocks": kr_of(*CODES), "splitsKr": out["splitsKr"]}


# ── 1. 시드를 읽지 못한 날: 지난 발행본의 시드 쪽 줄을 이어요 (holdErr · 크게) ─────────────────────────────────────────────

def test_an_unreadable_seed_carries_the_last_seed_entries_and_says_so(log, broken_seed, monkeypatch):
    """어제 (시드를 읽음) 의 wait · late 8줄이 오늘 (시드를 읽지 못함) 도 그대로 · holdErr · seedErr · 크게 (몇 줄을 이었는지). 예전에는 오늘 목록이 사람이
    확인한 표만 남아 그 8줄이 조용히 빠졌어요. 이튿날도 읽지 못하면 또 이어요 (지난 발행본의 holdErr 와 상관없이) · 시드를 고친 날은 시드로 다시 만들고
    holdErr 가 없어요."""
    want = seed_rows()
    assert len(want) == 8 and sum(x[2] == "late" for x in want) == 1 and ["000300", "2026-01-15", "wait"] in want, want
    good_path = broken_seed
    with monkeypatch.context() as m:                                       # 어제: 시드를 읽었어요
        m.setattr(F, "KR_SPLIT_SEED_PATH", good_path)
        day1 = step({"pxDate": "2026-12-07", "splits": [], "stocks": kr_of(*CODES), "splitsKr": {"hold": []}}, kr_of(*CODES), dt.date(2026, 12, 8),
                    "2026-12-07")
    h1 = day1["splitsKr"]["hold"]
    assert without_manual(h1) == want and [x for x in h1 if x[2] == "manual"] == MANUAL and "holdErr" not in day1["splitsKr"]
    log.lines.clear()
    day2 = step(prev_of(day1, "2026-12-07"), kr_of(*CODES))                 # 오늘: 시드를 읽지 못해요
    sk = day2["splitsKr"]
    assert sk["hold"] == h1 and sk["holdErr"] is True and sk["seedErr"] is True and sk["seed"] == 0 and sk["wait"] == 0
    assert log.has("!! 한국 주식 분할 시드(data/kr_splits_seed.csv)를 읽지 못했어요", "오늘 찾은 · 이어 둔 후보만 봐요 (지난 줄은 그대로)",
                   "보유 종목 빼기 목록은 지난 발행본의 분할 쪽 줄을 이어요")
    assert log.has("!! 보유 종목 빼기 목록: 분할 시드를 읽지 못해 지난 발행본의 분할 쪽 줄", "8 중 오늘 목록의 종목 8", "이어 둠 8건", "splitsKr.holdErr",
                   f"{len(h1)} (wait 7 · late 1 · manual {len(MANUAL)})")
    log.lines.clear()
    day3 = step(prev_of(day2, PX), kr_of(*CODES), dt.date(2026, 12, 10), "2026-12-09")    # 이튿날도 읽지 못해요
    assert day3["splitsKr"]["hold"] == h1 and day3["splitsKr"]["holdErr"] is True and log.has("이어 둠 8건")
    monkeypatch.setattr(F, "KR_SPLIT_SEED_PATH", good_path)                 # 시드를 고친 날
    log.lines.clear()
    day4 = step(prev_of(day3, "2026-12-09"), kr_of(*CODES), dt.date(2026, 12, 11), "2026-12-10")
    assert day4["splitsKr"]["hold"] == h1 and "holdErr" not in day4["splitsKr"] and "seedErr" not in day4["splitsKr"]
    assert not log.has("분할 시드를 읽지 못해")


def test_the_gate_warns_on_that_day_and_never_fails(log, broken_seed):
    """관문: 보유 종목 빼기 목록 줄은 holdErr 로 경고 (실패 없음 · 그대로) — 이은 줄도 모양이 맞아요."""
    prev = {"pxDate": "2026-12-07", "splits": [], "stocks": kr_of(*CODES), "splitsKr": {"hold": seed_rows()}}
    sk = step(prev, kr_of(*CODES))["splitsKr"]
    assert without_manual(sk["hold"]) == seed_rows() and sk["holdErr"] is True
    assert V.kr_hold_list(sk) == (sk["hold"], 0, 0, None)
    rep = V.Report()
    V.check_kr_split_hold(rep, {"splitsKr": sk, "splits": [], "stocks": []})
    r = T196.row(rep, V.KR_HOLD_ROW)
    assert r[3] == "WARN" and "holdErr" in r[1] and "분할 확인 기다림 7 · 분할 가격 날짜 뒤 1" in r[1], r


# ── 2. 시드를 읽은 날은 예전 그대로 ─────────────────────────────────────────────────────────────────────────────────

def test_a_readable_seed_changes_nothing(log, monkeypatch):
    """시드를 읽은 날: 이어 쓰기를 부르지 않아요 · 파일을 읽은 결과와 시드를 넘겨준 결과가 같아요 · holdErr · seedErr 없음 · 오늘 시드가 정해요 (지난 발행본의
    wait 중 시드에 없는 사건 · 그 종목의 다른 날 줄은 이어지지 않아요 — 예전 그대로)."""
    calls = []
    monkeypatch.setattr(F, "kr_hold_seed_carry", lambda *a: calls.append(a) or 1 / 0)
    prev = {"splits": [], "splitsKr": {"hold": [["000050", "2019-01-02", "wait"], ["100010", "2025-05-05", "wait"], ["000180", "2016-05-11", "fail"]]}}
    rows_a, a = F.kr_splits_fields(prev, kr_of(*CODES, "100010"), [], None, TODAY, px_date=PX, bseed=[])
    log.lines.clear()
    rows_b, b = F.kr_splits_fields(prev, kr_of(*CODES, "100010"), [], None, TODAY, seed=F.load_kr_split_seed(), px_date=PX, bseed=[])
    assert calls == [] and a == b and rows_a == rows_b == []
    assert "holdErr" not in a and "seedErr" not in a and a["seed"] == len(F.load_kr_split_seed())
    assert without_manual(a["hold"]) == seed_rows()                         # 000180 2016-05-11 은 오늘 wait (시드가 정해요 · 지난 fail 이 아니라)
    assert not log.has("분할 시드를 읽지 못해")


# ── 3. 오늘 확인된 사건 · 오늘 줄과 같은 사건은 잇지 않아요 ────────────────────────────────────────────────────────────

def test_an_event_settled_today_is_not_carried(log, broken_seed):
    """시드를 읽지 못한 날에도: 오늘 실린 줄 (284740 2019-05-07 · 고정 표 KR_SPLIT_OVERRIDES 가 오늘 실어요 · 같은 날) · 오늘 nofile (목록 파일의 후보 100010 · 보관본의 '공시 없음' 판정 · 깨끗한 ×5 분할) 이 된 사건은 이어지지 않아요. 오늘 목록 파일의 후보가
    같은 날을 다른 출처로 실으면 (100020 · 가격 날짜 뒤 late) 오늘 줄 하나만. 오늘 줄의 다른 날 줄 (100030: 지난 fail 2026-11-25 · 오늘 권리락 11-28)
    은 시드를 읽은 날처럼 둘 다 · 오늘 목록의 다른 줄 (000050) 은 이어요."""
    fixed = ("284740", "2019-05-07")
    assert F.KR_SPLIT_OVERRIDES[fixed][0] == 5.0
    c1 = F._kr_cand("100010", "2024-03-04", 10000, 2000, 1000, 5000, "krx")
    c2 = F._kr_cand("100020", "2026-12-08", 10000, 2000, 1000, 5000, "krx")
    assert c1 and c2 and c1["r"] == 5.0
    dart = K.FakeDart()
    dart.entries["C100010|krsplit|v2|2024-03-04"] = {"st": "000", "at": "2026-11-20", "d": {"v": "no", "code": "nodoc", "note": "x"}}
    d050 = seed_rows(("000050",))[0][1]
    prev = {"splits": [], "splitsKr": {"hold": [["284740", "2019-05-07", "wait"], ["100010", "2024-03-04", "wait"], ["100020", "2026-12-08", "wait"], ["100030", "2026-11-25", "fail"],
                                                ["000050", d050, "wait"]]}}
    kr = kr_of("284740", "100010", "100020", "100030", "000050")
    kr[2]["pxd"] = "2026-12-05"
    rows, info = F.kr_splits_fields(prev, kr, [c1, c2], dart, TODAY, px_date=PX, bseed=[], cmap={"100010": "C100010", "100020": "C100020"},
                                    resets=[["100030", "2026-11-28"]])
    assert [x[:2] for x in rows] == [list(fixed)] and [x[:2] for x in info["nofile"]] == [["100010", "2024-03-04"]] and info["late"] == [["100020", "2026-12-08"]]
    assert without_manual(info["hold"]) == [["000050", d050, "wait"], ["100020", "2026-12-08", "late"], ["100030", "2026-11-25", "fail"],
                                            ["100030", "2026-11-28", "reset"]], info["hold"]
    assert info["holdErr"] is True and info["seedErr"] is True
    assert log.has("!! 보유 종목 빼기 목록: 분할 시드를 읽지 못해", "5 중 오늘 목록의 종목 5", "이어 둠 2건", "오늘 확인돼 이어 두지 않은 줄 2: 284740 2019-05-07, 100010 2024-03-04",
                   "뺀 것: nofile 1 · row 1")


# ── 4. 오늘 목록에 없는 종목은 잇지 않아요 (시드를 읽은 날도 그 종목의 시드 후보는 보지 않아요) ─────────────────────────────

def test_a_stock_no_longer_listed_is_not_carried(log, broken_seed):
    """오늘 목록에 없는 종목 (100050 · 100070) 의 시드 쪽 줄은 잇지 않아요 — 시드를 읽은 날에도 그 종목의 시드 후보는 차례에 들지 않아요 (예전 그대로).
    out 은 KR_HOLD_KEEP 으로 예전처럼 늘 이어요 (100060 · 오늘 목록에 없어도)."""
    prev = {"splits": [], "splitsKr": {"hold": [["100050", "2025-05-05", "wait"], ["100060", "2025-06-06", "out"], ["100070", "2025-07-07", "held"],
                                                ["000180", "2016-05-11", "wait"]]}}
    _rows, info = F.kr_splits_fields(prev, kr_of("000180"), [], None, TODAY, px_date=PX, bseed=[])
    assert without_manual(info["hold"]) == [["000180", "2016-05-11", "wait"], ["100060", "2025-06-06", "out"]], info["hold"]
    assert info["holdErr"] is True
    assert log.has("!! 보유 종목 빼기 목록: 분할 시드를 읽지 못해", "4 중 오늘 목록의 종목 1", "이어 둠 1건")


# ── 5. 무엇을 잇는지 (순수 함수) · 멈춘 날 ───────────────────────────────────────────────────────────────────────────

def test_only_the_seed_sources_are_carried_and_todays_entries_stay():
    """kr_hold_seed_carry: KR_HOLD_SEED (wait · late · fail · held · out) 만 · 무상증자 쪽 · dq · reset · pend · manual 은 잇지 않아요 (시드와 상관없어요 —
    그것들은 kr_hold_build 가 정해요) · 오늘 줄은 하나도 빠지거나 바뀌지 않아요 · 실린 줄 · nofile 의 사건 ± 10일 안의 줄은 빼요 · 오늘 줄의 다른 날 줄과는
    견주지 않아요 (12-08 발행본의 210120: 분할 쪽 2025-01-24 · 무상증자 쪽 2025-01-31 — 시드를 읽은 날처럼 둘 다) · 모양이 틀린 지난 줄은 버려요 (조용히 ·
    kr_hold_build 가 이미 크게). 실린 줄 · nofile 과는 같은 날로만 견줘요 (1차 리뷰 S1 · 아래 다음 시험)."""
    assert F.KR_HOLD_SEED == ("wait", "late", "fail", "held", "out") and set(F.KR_HOLD_SEED) <= set(F.KR_HOLD_SRC)
    assert not set(F.KR_HOLD_SEED) & set(F.KR_HOLD_BONUS)
    srcs = list(F.KR_HOLD_SRC)
    prev = {"splitsKr": {"hold": [[f"1{i:04d}0", "2025-01-02", s] for i, s in enumerate(srcs)] + [["bad"], ["100000", "2025-01-02", ["wait"]]]}}
    listed = {f"1{i:04d}0" for i in range(len(srcs))}
    today = [["100000", "2025-01-09", "bwait"], ["199990", "2026-01-05", "wait"], ["100010", "2025-01-02", "dq"]]
    # fail (100020) · held (100030) 의 사건이 오늘 확인됐어요 — 같은 날의 줄 · nofile 의 기준가의 날 (다섯째 칸)
    rows, nofile = [["100020", "2025-01-02", 2.0]], [["100030", "2024-12-30", 5.0, "nodoc", "2025-01-02"]]
    hold, n_old, n_mine, added, drop, gone = F.kr_hold_seed_carry(prev, today, listed, rows, nofile)
    assert hold == sorted(today + [["100000", "2025-01-02", "wait"], ["100040", "2025-01-02", "out"]]), hold     # 100010 late 는 오늘 dq 와 같은 날
    assert (n_old, n_mine, added) == (5, 5, 2) and drop == {"row": 1, "nofile": 1} and gone == ["100020 2025-01-02", "100030 2025-01-02"]
    assert F.kr_hold_seed_carry(prev, today, {"100000"}, rows, nofile)[1:4] == (5, 1, 1)


def test_a_nearby_row_of_another_event_does_not_drop_a_carried_entry():
    """1차 리뷰 S1: 이은 줄은 실린 줄 · nofile 과 같은 날로만 견줘요. 210120 (12-08 발행본): 분할 쪽 wait 2025-01-24 · 그 뒤 무상증자 2025-01-31 이 오늘 줄이
    돼도 wait 는 남아요 (± 10일로 견주면 빠져 01-24 전에 산 보유 종목이 무상증자로만 바뀌고 줄도 없었어요). 다른 날로 확인된 같은 사건이면 하루 더 빼요
    (안전한 쪽)."""
    prev = {"splitsKr": {"hold": [["210120", "2025-01-24", "wait"], ["100010", "2024-03-06", "fail"]]}}
    rows = [["210120", "2025-01-31", 1.5], ["100010", "2024-03-04", 5.0]]
    hold, _o, _m, added, drop, gone = F.kr_hold_seed_carry(prev, [], {"210120", "100010"}, rows, [["100010", "2024-03-01", 5.0, "nodoc"]])
    assert hold == [["100010", "2024-03-06", "fail"], ["210120", "2025-01-24", "wait"]] and added == 2 and drop == {} and gone == [], hold


def test_a_stopped_carry_adds_the_old_entries_unchecked_and_is_loud(log, broken_seed, monkeypatch):
    """견주기가 멈춰도 (1차 리뷰 N4): 지난 발행본의 분할 쪽 줄 (오늘 목록의 종목 · 오늘 줄에 없는 날) 을 견주지 않고 그대로 더해요 (안전한 쪽) · holdErr ·
    크게. 그것도 멈추면 오늘 만든 줄은 그대로 · 크게 (그 몫 없이 실었다고 · 몇 줄인지)."""
    monkeypatch.setattr(F, "kr_hold_seed_carry", lambda *a: 1 / 0)
    prev = {"splits": [], "splitsKr": {"hold": [["000180", "2016-05-11", "wait"], ["100090", "2020-01-02", "fail"]]}}
    _rows, info = F.kr_splits_fields(prev, kr_of("000180"), [], None, TODAY, px_date=PX, bseed=[])
    assert info["hold"] == sorted(MANUAL + [["000180", "2016-05-11", "wait"]]) and info["holdErr"] is True and info["seedErr"] is True
    assert log.has("!! 보유 종목 빼기 목록: 분할 시드를 읽지 못한 날 지난 발행본의 분할 쪽 줄을 견주다 멈췄어요 (ZeroDivisionError", "1건을 견주지 않고 그대로 더했어요")
    monkeypatch.setattr(F, "kr_hold_seed_add", lambda *a: 1 / 0)
    _rows, info = F.kr_splits_fields(prev, kr_of("000180"), [], None, TODAY, px_date=PX, bseed=[])
    assert info["hold"] == MANUAL and info["holdErr"] is True and info["seedErr"] is True
    assert log.has("!! 보유 종목 빼기 목록: 분할 시드를 읽지 못한 날 지난 발행본의 분할 쪽 줄을 잇다 멈췄어요 (ZeroDivisionError",
                   f"그 몫 없이 오늘 줄 {len(MANUAL)}만 실어요")
