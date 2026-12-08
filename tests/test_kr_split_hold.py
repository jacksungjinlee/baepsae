# -*- coding: utf-8 -*-
"""보유 종목 빼기 목록 (data.json splitsKr.hold [[코드, 날짜, 출처]]) — 파이프라인 (fetch_data.kr_hold_*) 과 관문의 경고 줄 (validate_data.check_kr_split_hold).

2.0 은 splits 줄 (주식 수를 바꿔요) 과 splitsKr.nofile (그 전에 산 보유 종목을 빼요) 만 읽었어요. 그 밖의 확인하지 못한 주식 수 사건 — DART 확인을
기다리는 분할 · 병합 후보 (wait: data.json 에는 수와 10줄만), 무상증자 후보 (bonus.wait: 수만), 주식 수의 비가 깨끗하지 않아 nofile 에 들지 않은 사건
(out: 최근 30줄만), 무상증자 보류 (bonus.held), 다음 대기 (dq), 상장을 기다리는 권리락, 어느 목록에도 없는 인적분할 — 전에 산 보유 종목은 옛 주식 수로
줄도 없이 세어졌어요 (감사 2026-12-08). 이제 파이프라인이 그 전체 목록으로 hold 를 싣고, 2.0 은 nofile 과 똑같이 빼요 (tests/test_kr_split_hold_app.py).
hold 는 종목 자체의 숫자를 비우지 않아요 (표시 spNo 는 nofile 에서만). 관문 줄은 경고만 (실패 줄을 더하는 것은 범주 2 — Jack 이 정해요).
"""
import datetime as dt
import inspect
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import test_kr_splits as K  # noqa: E402  (가짜 DART · 관문 픽스처)
import test_kr_bonus as B  # noqa: E402  (무상증자 시드 · 진짜 공시 픽스처 · 다음 줄)
import test_v196a_fxhist_splits as T196  # noqa: E402

TODAY = dt.date(2026, 12, 8)
PX = "2026-12-07"
MANUAL = sorted([t, d, "manual"] for t, d in F.KR_HOLD_MANUAL)


@pytest.fixture
def log(monkeypatch):
    return K.Log(monkeypatch)


def seed_of(t, d):
    xs = [c for c in F.load_kr_split_seed() if c["t"] == t and c["d"] == d]
    assert xs, (t, d)
    return dict(xs[0])


def no_dart(seed, codes):
    """보관본에 '확인하지 못함' 판정이 있는 가짜 DART (codes {(코드, 날짜): 부호}) — 호출 없이 out 으로."""
    c = K.FakeDart()
    for x in seed:
        c.entries[f"C{x['t']}|krsplit|v2|{x['d']}"] = {"st": "000", "at": "2026-11-20", "d": {"v": "no", "code": codes[(x["t"], x["d"])], "note": "x"}}
    return c, {x["t"]: f"C{x['t']}" for x in seed}


def without_manual(hold):
    return [x for x in hold if x[2] != "manual"]


# ── 1. 파이프라인의 전체 목록으로 (data.json 의 10줄 · 30줄 · 수가 아니라) ────────────────────────────────────────────────────────────

def test_every_waiting_candidate_is_on_the_list_not_only_the_ten_published(log):
    """DART 확인을 기다리는 분할 후보 13 (data.json 은 수와 10줄 waitT) · 무상증자 후보 1 (data.json 은 수만): 모두 hold 에. 감사의 예 056090 2026-10-07
    (1:5 병합 · 기다림) · 328130 2026-05-04 (무상증자 · 기다림). 무상증자 쪽 목록 (_hold) 은 splitsKr.bonus 에 실리지 않아요."""
    seed = [F._kr_cand(f"1{i:05d}", "2024-03-04", 10000, 2000, 1000, 5000, "seed") for i in range(12)] + [seed_of("056090", "2026-10-07")]
    kr = K.kr_rows(*[c["t"] for c in seed], "328130")
    rows, info = F.kr_splits_fields(None, kr, [], None, TODAY, seed=seed, px_date=PX, bseed=[B.seed_of("328130", "2026-05-04")])
    assert rows == [] and info["wait"] == 13 and len(info["waitT"]) == 10 and info["bonus"]["wait"] == 1
    hold = info["hold"]
    assert without_manual(hold) == sorted([[c["t"], c["d"], "wait"] for c in seed] + [["328130", "2026-05-04", "bwait"]]), hold
    assert [x for x in hold if x[2] == "manual"] == MANUAL and "holdErr" not in info
    assert "_hold" not in info["bonus"] and "hold" not in info["bonus"]
    assert log.has("· 보유 종목 빼기 목록 (splitsKr.hold", "18 (wait 13 · bwait 1 · manual 4)", "종목 18")


def test_out_entries_outside_nofile_are_on_the_list_and_nofile_ones_are_not(log):
    """'확인하지 못함' 판정 (out) 중 nofile 에 드는 것 (깨끗한 배율 · 앱이 이미 빼요 · 종목 숫자도 비워요) 은 빼고, 나머지는 hold 에: 036630 세종텔레콤
    2022-05-25 (2:1 병합 + 6.77% 유상소각 · 주주 ×0.46617 · 공시와 주식 수가 달라요 shr) · 207940 2025-11-24 (인적분할 · 결정 공시 없음). 056090 은
    1:5 깨끗한 배율이라 nofile 로."""
    want = {("036630", "2022-05-25"): "shr", ("207940", "2025-11-24"): "nodoc", ("056090", "2026-10-07"): "nodoc"}
    seed = [seed_of(t, d) for t, d in want]
    c, cmap = no_dart(seed, want)
    rows, info = F.kr_splits_fields(None, K.kr_rows(*[x["t"] for x in seed]), [], c, TODAY, seed=seed, cmap=cmap, px_date=PX, bseed=[])
    assert sorted(info["out"]) == sorted([t, d, w] for (t, d), w in want.items()) and [x[:2] for x in info["nofile"]] == [["056090", "2026-10-07"]]
    assert without_manual(info["hold"]) == [["036630", "2022-05-25", "out"], ["207940", "2025-11-24", "out"]]
    assert log.has("보유 종목 빼기 목록", "out 2", "뺀 것: nofile 1")


def test_more_than_thirty_out_entries_are_all_on_the_list(log):
    """out 은 data.json 에 최근 30줄 (outN 은 전체) — hold 는 전체 (깨끗하지 않은 배율 17/25 · nofile 에 들지 않아요)."""
    seed = [F._kr_cand(f"2{i:05d}", f"2020-{1 + i % 12:02d}-{1 + i % 27:02d}", 1221000, 1797000, 71174000, 46290951, "seed") for i in range(40)]
    seed = [x for x in seed if x]
    assert len(seed) == 40
    c, cmap = no_dart(seed, {(x["t"], x["d"]): "nodoc" for x in seed})
    _rows, info = F.kr_splits_fields(None, K.kr_rows(*[x["t"] for x in seed]), [], c, TODAY, seed=seed, cmap=cmap, px_date=PX, bseed=[], per_run=200)
    assert info["outN"] == 40 and len(info["out"]) == F.KR_SPLIT_KEEP and info["nofile"] == []
    assert without_manual(info["hold"]) == sorted([x["t"], x["d"], "out"] for x in seed)


def test_a_held_bonus_issue_is_on_the_list(log):
    """세 확인은 맞는데 τ (주주가 받는 비와 시세의 비의 차이) 가 커서 사람이 보도록 보류한 무상증자 (대한제강 084010 2026-01-05 · τ 24.4%) → bheld."""
    rows, info = B._fields(B.real_dart("084010"), [B.seed_of("084010", "2026-01-05")], today=TODAY, px=PX)
    assert rows == [] and [(x[0], x[1], x[3]) for x in info["bonus"]["held"]] == [("084010", "2026-01-05", "tau")]
    assert without_manual(info["hold"]) == [["084010", "2026-01-05", "bheld"]]


# ── 2. kr_hold_build: 출처마다 · 빼는 것 · 이어 두는 것 ────────────────────────────────────────────────────────────────────

def build(prev=None, cands=(), lists=(), b_hold=(), dq=(), day_of=None, rows=(), nofile=(), resets=None, today=TODAY):
    return F.kr_hold_build(prev, today, list(cands), list(lists), None if b_hold is None else list(b_hold), list(dq), day_of or {}, list(rows),
                           list(nofile), resets, PX)


def test_each_source_and_the_day_it_uses(log):
    """감사의 예: 003690 무상증자 둘 (τ 보류 · 2023-11-20 · 2024-11-06) · 다음 대기 (dq) 의 날은 그 종목의 가격 날짜 (없으면 오늘 기준일) · 거래정지 중인
    병합 후보 (주식 수의 날 d · 기준가의 날 dp) 는 늦은 날 (mark_split_nofile 이 표시에 주는 날과 같아요) · 017670 은 사람이 확인한 표."""
    halt = {"t": "043220", "d": "2025-12-09", "dp": "2025-12-10", "r": 0.1}
    hold, err = build(cands=[halt], lists=[("wait", [["043220", "2025-12-09"]]), ("late", [["000100", "2026-12-08"]]), ("fail", [["000200", "2026-11-02", "net"]]),
                                             ("held", [["000300", "2026-10-01", 2.0]]), ("pend", [["000400", "2026-11-20"]])],
                      b_hold=[["bheld", "003690", "2023-11-20"], ["bheld", "003690", "2024-11-06"], ["bwait", "328130", "2026-05-04"], ["bout", "000500", "2025-03-03"],
                              ["blate", "000600", "2026-12-08"], ["bfail", "000700", "2026-09-09"], ["bpend", "000800", "2026-08-08"]],
                      dq=[["000900", "2026-11-30"], ["001000", "2026-11-30"]], day_of={"000900": "2026-12-04"})
    assert err is False
    assert without_manual(hold) == [["000100", "2026-12-08", "late"], ["000200", "2026-11-02", "fail"], ["000300", "2026-10-01", "held"],
                                    ["000400", "2026-11-20", "pend"], ["000500", "2025-03-03", "bout"], ["000600", "2026-12-08", "blate"],
                                    ["000700", "2026-09-09", "bfail"], ["000800", "2026-08-08", "bpend"], ["000900", "2026-12-04", "dq"], ["001000", PX, "dq"],
                                    ["003690", "2023-11-20", "bheld"], ["003690", "2024-11-06", "bheld"], ["043220", "2025-12-10", "wait"],
                                    ["328130", "2026-05-04", "bwait"]], hold
    assert ["017670", "2021-11-29", "manual"] in hold
    assert hold == sorted(hold) and len({(x[0], x[1]) for x in hold}) == len(hold)


def test_events_already_on_a_row_in_nofile_or_in_a_fixed_table_are_not_listed(log):
    """실린 줄 (앱이 주식 수를 바꿔요) · nofile (앱이 이미 빼요 · 기준가의 날 다섯째 칸도) · 고정 표 (SPLIT_OVERRIDES · KR_SPLIT_OVERRIDES) 의 사건은 빼요 ·
    같은 (코드, 날짜) 는 한 번 (KR_HOLD_SRC 의 앞 출처) · 권리락 · 이어 둔 줄은 같은 종목의 다른 줄 ± KR_HOLD_NEAR_DAYS 안이면 같은 사건."""
    fixed = next(iter(F.KR_SPLIT_OVERRIDES))
    hold, _ = build(lists=[("wait", [["000100", "2026-01-05"], ["000200", "2026-02-02"], ["000300", "2026-03-03"], list(fixed), ["000500", "2026-05-05"]]),
                           ("out", [["000500", "2026-05-05", "shr"], ["000600", "2026-06-01", "px"]])],
                    rows=[["000100", "2026-01-05", 2.0]], nofile=[["000200", "2026-02-02", 5.0, "nodoc"], ["000300", "2026-02-27", 0.2, "cr", "2026-03-03"]],
                    resets=[["000600", "2026-06-05"], ["000700", "2026-07-07"], ["000100", "2026-01-09"]])
    assert without_manual(hold) == [["000500", "2026-05-05", "wait"], ["000600", "2026-06-01", "out"], ["000700", "2026-07-07", "reset"]], hold
    assert log.has("뺀 것:", "dup 2", "fixed 1", "nofile 2", "row 2")


def test_out_and_reset_entries_are_carried_from_the_last_publish(log):
    """시드가 아닌 out 후보는 사건 뒤 120일이 지나면 out 에서 빠져요 — 그 전에 산 보유 종목은 계속 옛 주식 수라 지난 발행본의 hold 에서 이어요 (실린 줄 ·
    nofile 이 되면 빠져요). 권리락은 KR_HOLD_RESET_DAYS (120일) 까지 이어요. 다른 출처는 오늘의 목록이 정해요 (지난 wait 가 오늘 확인되면 빠져요)."""
    prev = {"splitsKr": {"hold": [["000100", "2024-01-02", "out"], ["000200", "2024-02-02", "bout"], ["000300", "2026-10-01", "reset"],
                                  ["000400", "2026-07-01", "reset"], ["000500", "2026-06-01", "wait"], ["000600", "2025-06-01", "out"],
                                  ["000700", "2025-07-01", "out"], ["bad"], ["000800", "2026-01-01", "zzz"]]}}
    hold, err = build(prev=prev, rows=[["000600", "2025-06-01", 2.0]], nofile=[["000700", "2025-07-03", 5.0, "nodoc"]])
    assert err is False
    assert without_manual(hold) == [["000100", "2024-01-02", "out"], ["000200", "2024-02-02", "bout"], ["000300", "2026-10-01", "reset"]], hold
    assert log.has("!! 보유 종목 빼기 목록: 지난 발행본의 줄 중 모양이 틀린 2줄은 버렸어요")


def test_the_manual_table_is_real_evidence_and_is_checked_every_run(log, monkeypatch):
    """KR_HOLD_MANUAL: 017670 2021-11-29 (SK텔레콤 5:1 액면분할 + 인적분할 · 다음 일별 시세로 확인) 이 있어요 · 숫자마다 주식 수와 기준가가 실제로 움직였어요
    (kr_hold_manual_ok) · 근거 글이 있어요. 맞지 않는 줄도 싣고 크게 남겨요 (빼는 쪽이 안전해요)."""
    assert ("017670", "2021-11-29") in F.KR_HOLD_MANUAL
    for (t, d), (c, b, sa, sb, why) in F.KR_HOLD_MANUAL.items():
        assert F.kr_split_code(t) and F._kr_day(d) and F.kr_hold_manual_ok(c, b, sa, sb) and len(why) > 40 and "다음 일별 시세" in why, (t, d)
    c, b, sa, sb, _w = F.KR_HOLD_MANUAL[("017670", "2021-11-29")]
    assert (c, b, sa, sb) == (309500.0, 53400.0, 72060143.0, 218833144.0) and 72060143 * 5 == 218833144 + 141467571
    assert not F.kr_hold_manual_ok(10000, 10000, 100, 500) and not F.kr_hold_manual_ok(10000, 2000, 100, 100) and not F.kr_hold_manual_ok(None, 1, 1, 2)
    monkeypatch.setattr(F, "KR_HOLD_MANUAL", {**F.KR_HOLD_MANUAL, ("000100", "2026-01-05"): (1000.0, 1000.0, 1.0, 1.0, "시험")})
    hold, _ = build()
    assert ["000100", "2026-01-05", "manual"] in hold and log.has("!! 보유 종목 빼기 목록: KR_HOLD_MANUAL 의 시세 근거가", "000100 2026-01-05")


# ── 3. 멈춘 날: 크게 남기고 지난 발행본을 이어요 (holdErr) ─────────────────────────────────────────────────────────────────

PREV = {"splits": [["005930", "2018-05-04", 50.0]],
        "splitsKr": {"rows": [["005930", "2018-05-04", 50.0, "fixed", "KR_SPLIT_OVERRIDES", "fixed"]],
                     "hold": [["000100", "2026-01-05", "wait"], ["000200", "2026-02-02", "bwait"], ["000300", "2025-03-03", "out"]]}}


def test_when_the_bonus_side_stops_its_entries_are_carried_and_marked(log, monkeypatch):
    """무상증자 단계가 멈춘 날 (b_hold 없음): 지난 발행본의 무상증자 쪽 줄을 이어요 (분할 쪽은 오늘 것) · holdErr (관문 경고)."""
    hold, err = build(prev=PREV, b_hold=None, lists=[("wait", [["000400", "2026-04-04"]])])
    assert err is True and without_manual(hold) == [["000200", "2026-02-02", "bwait"], ["000300", "2025-03-03", "out"], ["000400", "2026-04-04", "wait"]]
    assert log.has("!! 보유 종목 빼기 목록", "무상증자 확인이 멈춰")
    monkeypatch.setattr(F, "_kr_bonus_fields", lambda *a, **k: 1 / 0)
    _rows, info = F.kr_splits_fields(PREV, K.kr_rows("000500"), [], None, TODAY, seed=[F._kr_cand("000500", "2024-03-04", 10000, 2000, 1000, 5000, "seed")],
                                     px_date=PX, bseed=[])
    assert info["holdErr"] is True and ["000200", "2026-02-02", "bwait"] in info["hold"] and ["000500", "2024-03-04", "wait"] in info["hold"]


def test_when_the_build_or_the_whole_step_stops_the_last_list_is_carried(log, monkeypatch):
    """목록을 만들다 멈춤 · 한국 분할 단계 전체가 멈춤 (kr_splits_carry) · 그 잇기도 멈춤 (kr_splits_step_carry): 지난 발행본의 목록 + 사람이 확인한 표 ·
    holdErr · 크게. 지난 발행본에 목록이 없던 날의 마지막 길 (잇기도 멈춤) 은 예전 모양 그대로 (splitsKr 없이)."""
    monkeypatch.setattr(F, "kr_hold_build", lambda *a, **k: 1 / 0)
    _rows, info = F.kr_splits_fields(PREV, K.kr_rows("000100"), [], None, TODAY, seed=[], px_date=PX, bseed=[])
    assert info["holdErr"] is True and without_manual(info["hold"]) == PREV["splitsKr"]["hold"] and [x for x in info["hold"] if x[2] == "manual"] == MANUAL
    assert log.has("!! 보유 종목 빼기 목록: 오늘 만들지 못해 지난 발행본의 줄을 이었어요", "만들다 오류로 멈췄어요")
    monkeypatch.undo()
    log = K.Log(monkeypatch)
    monkeypatch.setattr(F, "_kr_splits_fields", lambda *a: 1 / 0)
    _rows, info = F.kr_splits_fields(PREV, K.kr_rows("000100"), [], None, TODAY, seed=[], px_date=PX, bseed=[])
    assert info["src"] == "err" and info["holdErr"] is True and without_manual(info["hold"]) == PREV["splitsKr"]["hold"]
    monkeypatch.setattr(F, "kr_splits_carry", lambda *a, **k: 1 / 0)
    sp = {"splits": [["005930", "2018-05-04", 50.0]], "splitsFrom": "2016-01-01"}
    out = F.kr_splits_step_carry(sp, PREV, TODAY)
    assert out["splitsKr"]["holdErr"] is True and without_manual(out["splitsKr"]["hold"]) == PREV["splitsKr"]["hold"]
    assert out["splitsKr"]["rows"] == PREV["splitsKr"]["rows"]
    no_hold = {**PREV, "splitsKr": {k: v for k, v in PREV["splitsKr"].items() if k != "hold"}}
    assert "hold" not in F.kr_splits_step_carry(sp, no_hold, TODAY)["splitsKr"]
    assert F.kr_splits_step_carry(sp, {"splits": []}, TODAY) == sp                                 # 둘 다 없으면 예전처럼 splitsKr 없이


# ── 4. 상장을 기다리는 권리락 (다음 일별 시세 · 목록 파일) ─────────────────────────────────────────────────────────────────

def test_an_unpaired_reset_from_daum_is_listed(log):
    """다음 일별 시세에서 짝이 없는 권리락 (폰드그룹 183300 2026-05-26 · 신주 상장 전): 무상증자라면 상장일까지 옛 주식 수 기록이 틀려요 → reset."""
    rows = [r for r in B.DAUM["183300"] if r[0] <= "2026-06-01"]
    fetch = B._daum_fetch(rows)
    resets = []
    F.kr_split_daum_cands([("183300", "2026-05-20")], "2026-06-01", fetch=fetch, bonus=True, resets=resets)
    assert resets == [["183300", "2026-05-26"]]
    prev = {"pxDate": "2026-05-29", "stocks": [{"t": "000010", "cls": "kr", "shr": 1}], "splits": []}
    kr = [{"t": "183300", "nk": "폰드그룹", "cls": "kr", "cap": 1.0, "shr": rows[-1][4]}]
    out = F.kr_splits_step({"splits": [], "splitsFrom": "2016-01-01"}, prev, kr, None, dt.date(2026, 6, 2), [], px_date="2026-06-01", daum=fetch,
                           bonus=True, bseed=[])
    assert ["183300", "2026-05-26", "reset"] in out["splitsKr"]["hold"]


def test_listing_file_resets_are_added_after_the_step(log, monkeypatch):
    """main: 목록 파일의 짝이 없는 권리락 (fetch_korea 의 _krBonusReset) 을 단계 뒤에 더해요 — 같은 종목의 줄이 ± 10일 안이면 같은 사건 · None (그 확인이
    멈춘 날) · 목록이 없는 날은 그대로 · 더하다 멈추면 holdErr."""
    sp = {"splits": [["000100", "2026-01-05", 2.0]], "splitsKr": {"nofile": [], "hold": [["000200", "2026-05-26", "bwait"]]}}
    got = F.kr_hold_add_resets(sp, [["000200", "2026-05-28"], ["000300", "2026-06-01"], ["000100", "2026-01-06"]])
    assert got["splitsKr"]["hold"] == [["000200", "2026-05-26", "bwait"], ["000300", "2026-06-01", "reset"]] and "holdErr" not in got["splitsKr"]
    assert log.has("목록 파일의 짝이 없는 권리락 3 중 1줄을 더했어요", "dup 1", "row 1")
    for r in (None, []):
        assert F.kr_hold_add_resets({"splits": [], "splitsKr": {"hold": []}}, r) == {"splits": [], "splitsKr": {"hold": []}}
    assert F.kr_hold_add_resets({"splits": []}, [["000300", "2026-06-01"]]) == {"splits": []}
    monkeypatch.setattr(F, "kr_hold_rows", lambda *a: 1 / 0)
    bad = F.kr_hold_add_resets({"splits": [], "splitsKr": {"hold": [["000200", "2026-05-26", "bwait"]]}}, [["000300", "2026-06-01"]])
    assert bad["splitsKr"]["holdErr"] is True and bad["splitsKr"]["hold"] == [["000200", "2026-05-26", "bwait"]]
    assert log.has("!! 보유 종목 빼기 목록: 목록 파일의 권리락을 더하다 멈췄어요")


# ── 5. main · 파일 설명 · 종목 숫자는 그대로 ────────────────────────────────────────────────────────────────────────────

def test_main_wiring_and_the_stocks_own_numbers_are_not_blanked():
    main = inspect.getsource(F.main)
    i_step = main.index("sp_fields = kr_splits_step(sp_fields, prev, kr, client")
    i_carry = main.index("sp_fields = kr_splits_step_carry(sp_fields, prev, today)")
    i_add = main.index('sp_fields = kr_hold_add_resets(sp_fields, kmeta.get("_krBonusReset"))')
    assert i_step < i_carry < i_add < main.index('split_rc = list(kinfo.pop("_rc", None) or [])') < main.index("payload.update(sp_fields)")
    kr = inspect.getsource(F.fetch_korea)
    assert 'meta["_krBonusReset"] = kr_bonus_reset' in kr and 'kr_bonus_reset = [[x["t"], x["d"]] for x in bmiss if x.get("k") == "reset"]' in kr
    # 종목 자체의 숫자를 비우는 길 (mark_split_nofile · kr_split_hide_guard) 은 nofile 만 읽어요
    for fn in (F.mark_split_nofile, F.kr_split_hide_guard):
        assert "hold" not in inspect.getsource(fn), fn.__name__
    u = F.UNITS["splitsKr"]
    assert "hold 보유 종목 빼기 목록" in u and "holdErr" in u and "KR_HOLD_MANUAL" in u
    assert not [p for p, v in V.text_values({"splitsKr": u}) if V.BAD_WORD.search(v)]
    assert set(F.KR_HOLD_SRC) == set(V.KR_HOLD_SRC_KO)                                             # 관문의 출처 이름과 같아요


def test_the_published_list_is_numbers_dates_and_fixed_codes_only(log):
    """data.json 에는 [코드, 날짜, 정해진 출처] 만 (근거 글 · 까닭 글 없음 · #186 B1 처럼)."""
    seed = [seed_of("056090", "2026-10-07")]
    _rows, info = F.kr_splits_fields(None, K.kr_rows("056090"), [], None, TODAY, seed=seed, px_date=PX, bseed=[])
    for x in info["hold"]:
        assert len(x) == 3 and F.kr_split_code(x[0]) and F._kr_day(x[1]) and x[2] in F.KR_HOLD_SRC, x
    assert V.kr_hold_list(info) == (info["hold"], 0, 0, None)


# ── 6. 관문의 경고 줄 (경고만 · 실패 없음) ────────────────────────────────────────────────────────────────────────────

def gate(hold=None, **more):
    cur, _p, _f = K.gate_pair()
    if hold is not None:
        cur["data"]["splitsKr"]["hold"] = hold
    cur["data"]["splitsKr"].update(more)
    rep = V.Report()
    V.check_kr_split_hold(rep, cur["data"])
    r = T196.row(rep, V.KR_HOLD_ROW)
    assert r is not None and r[3] != "FAIL", rep.table()
    return r, rep


def test_gate_passes_a_good_list_and_a_file_without_one():
    r, _ = gate([["000100", "2026-01-05", "wait"], ["017670", "2021-11-29", "manual"], ["003690", "2023-11-20", "bheld"], ["003690", "2024-11-06", "bheld"]])
    assert r[3] == "PASS" and "4줄 · 3종목" in r[1] and "분할 확인 기다림 1 · 무상증자 보류 2 · 사람이 확인한 표 1" in r[1], r
    r, _ = gate()                                                                                  # 이 PR 전 파일 (칸 없음)
    assert r[3] == "PASS" and "splitsKr.hold 없음" in r[1]
    rep = V.Report()
    V.check_kr_split_hold(rep, {"stocks": []})
    assert T196.row(rep, V.KR_HOLD_ROW)[3] == "PASS"


@pytest.mark.parametrize("hold, more, said", [
    ("x", {}, "목록이 아니에요"),
    ([["000100", "2026-01-05", "wait"], ["bad"], ["000100", "어느 날", "wait"], ["AAPL", "2026-01-05", "wait"]], {}, "모양이 틀린 줄 3"),
    ([["000100", "2026-01-05", "wait"], ["000100", "2026-01-05", "out"]], {}, "두 번 1"),
    ([["005930", "2018-05-04", "wait"]], {}, "실린 분할 줄과 같은 사건 1: 005930 2018-05-04"),
    ([["000100", "2026-01-05", "wait"]], {"holdErr": True}, "holdErr"),
    ([["035720", "2026-01-05", "wait"]], {}, "필수 종목 1: 035720"),
])
def test_gate_only_warns(hold, more, said):
    r, _ = gate(hold, **more)
    assert r[3] == "WARN" and said in r[1], r


def test_gate_never_stops_on_an_odd_file(monkeypatch):
    for data in (None, [], "x", {"splitsKr": []}, {"splitsKr": {"hold": [None, 5, {}]}}, {"splitsKr": {"hold": []}, "splits": "x", "stocks": None}):
        rep = V.Report()
        V.check_kr_split_hold(rep, data)
        assert T196.row(rep, V.KR_HOLD_ROW)[3] in ("PASS", "WARN"), data
    monkeypatch.setattr(V, "kr_split_rows", lambda *a: 1 / 0)
    r, _ = gate([["000100", "2026-01-05", "wait"]])
    assert r[3] == "WARN" and "확인하다 멈췄어요" in r[1]


def test_gate_row_is_in_the_whole_gate_and_never_fails_it():
    """관문 전체 (run_checks) 에 그 줄이 있어요: 목록 없음 · 좋은 목록 → 통과 · 틀린 목록 → 경고 (관문 전체의 실패는 하나도 늘지 않아요)."""
    src = inspect.getsource(V)
    assert src.index("check_kr_split_blank(rep, data, mode)") < src.index("check_kr_split_hold(rep, data)")
    for hold, want in ((None, "PASS"), ([["000100", "2026-01-05", "wait"], ["017670", "2021-11-29", "manual"]], "PASS"), ("x", "WARN"),
                       ([["005930", "2018-05-04", "wait"], ["bad"]], "WARN")):
        cur, prev, final = K.gate_pair()
        if hold is not None:
            cur["data"]["splitsKr"]["hold"] = hold
        rep = T196.check(cur, prev, final)
        assert not rep.failed and T196.row(rep, V.KR_HOLD_ROW)[3] == want, (hold, rep.table())
