# -*- coding: utf-8 -*-
"""작은 무상증자가 상장을 기다리는 동안 2.0 의 줄에 필요한 두 값 (틀린 숫자 11 · 2026-12-31 · 새 시험 파일) — fetch_data.py 의 splitsKr.bonus.small.ex.

Jack, 2026-12-30 (답 18, 그대로): "Option b, line below, on holdings bought before the 배당락, until the new shares are counted. If 무상증자 has the
same wait in 2.0, use the second version there." 둘째 줄: 「{date}부터 주가에는 무상증자(1주당 {x}주)가 미리 반영됐어요. 새 주식은 상장되면 주식 수에
넣을게요.」 — {date} = 권리락 날 · {x} = 공시의 1주당 신주배정 주식수. 작은 무상증자의 결정 (splitsKr.bonus.small.dec [코드, 접수번호, 신주배정기준일,
상장예정일]) 에는 두 값이 없어서, 매일 실행이 그 옆 칸 ex [[코드, 접수번호, x 또는 null, 권리락 날 또는 null]] 에 적어요 (dec 는 네 칸 그대로).
여기서 보는 것 (모두 이 파일의 고정 값 · 가짜 DART · 진짜 DART 를 부르지 않아요):
 1. 공시 찾기 (kr_bonus_scan) 가 결정을 적을 때 그 결정의 x 도 · 정정 · 철회로 지운 결정의 것은 남지 않아요
 2. 권리락 날 = kr_bonus_small_day (세 확인 · d1 기준가와 같은 규칙) 를 휴장일 표의 거래일로 · 연말 휴장 (12-31 · 01-01) · 표 밖이면 null · 표를 읽지
    못하면 이어 온 날 그대로
 3. 그 전에 적은 결정 (ex 가 없는 지난 발행본 · 네 칸 dec) 은 그대로 읽고 이어요 · 그 결정의 x 는 같은 공시를 한 번 다시 읽어서 (fricDecsn → pifricDecsn ·
    무상증자 한도 안 · 실행당 상한) · DART 가 답했는데 그 결정이 없으면 null (다시 묻지 않아요 · 크게) · 연결이 끊기면 다음 실행에
 4. 지난 발행본의 ex 는 적어 둔 결정이나 상장 뒤 확인을 기다리는 후보 (bonus.pend 의 열 칸 줄) 의 것만 · 모양이 틀린 칸 (NaN · 1 넘는 x · 틀린 날) 은
    세어 버려요 · ex 가 없으면 그 칸도 없어요 (그 전 파일과 같은 모양)
 5. 실행마다 수를 한 줄로 (기다리는 결정 · x 가 있는 것 · 권리락 날이 있는 것) · 없는 것이 있으면 크게 · 분할 단계가 멈춘 날도
 6. 매일 단계 그대로 (kr_splits_fields): 새 결정 → ex · 다음 실행이 이어요 · JSON 에 NaN 없이
 7. #316 리뷰 B1: 상장 뒤 그 줄이 스스로 실리지 않을 사건에는 줄이 없어요 — 공시의 수만으로 알 때 (자기주식 몫 τ: 유한양행 2023 의 진짜 결정 6.8%) x 는
    null · 까닭 'tau' (크게) · 상장 뒤 사람에게 남긴 후보 ('tau') · DART 가 맞지 않다고 한 후보 ('px') 의 ex 는 pend 에 남아도 버려요 (30일 뒤에도) · 판정
    없이 기다리는 후보의 ex 는 이어요 (2.0 이 줄을 보여요). 결정의 칸을 읽지 못한 답은 'unread' 로 다음 실행에 다시 읽어요 (리뷰 N1)
"""
import datetime as dt
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_data as F  # noqa: E402
import test_kr_splits as K  # noqa: E402  (Log · kr_rows)
import test_kr_bonus_small as SM  # noqa: E402  (가짜 DART · 결정 줄 · 공시 목록 · 유한양행 · 셀트리온의 진짜 DART 응답)
import test_v2_bonus_wait as BW  # noqa: E402  (2.0 의 sdivwait.js 를 Node 로)

TODAY = dt.date(2026, 12, 13)
HOL = F.load_market_holidays()
A1, RC1 = ("111110", "20261201000100")
A2, RC2 = ("222220", "20261202000200")


@pytest.fixture
def log(monkeypatch):
    return K.Log(monkeypatch)


def small(dec, ex=None, **more):
    sm = {"to": "2026-12-12", "since": "2026-12-01", "dec": dec, "seen": [], **more}
    if ex is not None:
        sm["ex"] = ex
    return sm


def prev_of(sm, pend=None):
    b = {"small": sm}
    if pend is not None:
        b["pend"] = pend
    return {"splitsKr": {"bonus": b}}


# ── 1. 공시 찾기가 결정을 적을 때 ─────────────────────────────────────────────────────────────────────────────────────────

def test_the_scan_writes_each_new_decisions_ratio_beside_it():
    """scan_world (tests/test_kr_bonus_small.py): C1 의 결정 (0.05) 은 정정 (0.06) 이 바꾸고 · C6 의 유무상증자는 보통주 · 우선주 둘 다 0.03 · C7 의 결정은
    철회로 지워요. ex 는 적어 둔 결정마다 하나 (x · 권리락 날은 아직 null) · 지운 결정의 것은 없어요. dec 는 네 칸 그대로."""
    corp_of, fl, decs = SM.scan_world()
    st = {"to": "2026-12-01", "since": "2026-11-20", "dec": [], "seen": []}
    _u, st2, _r = F.kr_bonus_scan(SM.Dart(filings=fl, decs=decs), corp_of, TODAY, st, 100)
    assert all(len(x) == 4 for x in st2["dec"])
    assert st2["ex"] == [["111110", "20261205000300", 0.06, None], ["555550", "20261210000500", 0.03, None], ["555555", "20261210000500", 0.03, None]]
    assert {(x[0], x[1]) for x in st2["ex"]} == {(x[0], x[1]) for x in st2["dec"]}


def test_the_scan_keeps_what_it_did_not_read_and_drops_what_it_replaced():
    """찾기 전의 ex: 적어 둔 결정의 것은 그대로 · 이 찾기가 더 늦은 결정으로 바꾼 결정의 것은 버려요 · 적어 둔 결정에 없는 것 (오늘 후보가 된 결정 · 상장
    뒤 확인을 기다리는 것) 은 그대로 이어요. 새 결정이 없으면 ex 는 손대지 않아요."""
    corp_of = {"C1": ["111110"]}
    fl = [SM.filing("20261204000400", "C1", "[기재정정]주요사항보고서(무상증자결정)")]
    decs = {"20261204000400": ("fricDecsn.json", SM.dec_row("20261204000400", "C1", 0.03, 3e4, 1e6, "2026-12-24", "2027-01-15"))}
    st = {"to": "2026-12-01", "dec": [["111110", "20261202000100", "2026-12-24", "2027-01-15"], ["333330", "20261120000001", "2026-12-20", "2027-01-10"]],
          "seen": [], "ex": [["111110", "20261202000100", 0.05, "2026-12-23"], ["333330", "20261120000001", 0.04, "2026-12-17"],
                             ["444440", "20261101000009", 0.02, "2026-11-20"]]}
    _u, st2, _r = F.kr_bonus_scan(SM.Dart(filings=fl, decs=decs), corp_of, TODAY, st, 100)
    assert st2["dec"] == [["333330", "20261120000001", "2026-12-20", "2027-01-10"], ["111110", "20261204000400", "2026-12-24", "2027-01-15"]]
    assert st2["ex"] == [["444440", "20261101000009", 0.02, "2026-11-20"], ["333330", "20261120000001", 0.04, "2026-12-17"],
                         ["111110", "20261204000400", 0.03, None]]
    _u, st3, _r = F.kr_bonus_scan(SM.Dart(), corp_of, TODAY + dt.timedelta(days=1), st2, 100)
    assert st3["ex"] == st2["ex"] and st3["dec"] == st2["dec"]


# ── 2. 권리락 날 ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_ex_rights_day_comes_from_the_holiday_table():
    """권리락 날 = 신주배정기준일 (휴장일이면 그 앞 거래일) 의 앞 거래일 (kr_bonus_small_day · T+2): 금요일 기준일 12-18 → 12-17 · 월요일 기준일
    2027-01-04 → 2026-12-30 (12-31 · 01-01 휴장) · 휴장일 기준일 2027-01-01 → 2026-12-29 · 12-28 (월) → 12-24 (12-25 휴장). 표 밖 (2025 · 2028) 이나
    표 끝에 걸린 기준일 (다음 거래일이 없음) 은 null."""
    dec = [["111110", RC1, "2026-12-18", "2027-01-08"], ["222220", RC2, "2027-01-04", "2027-01-27"], ["333330", "20261106000213", "2027-01-01", "2027-01-20"],
           ["444440", "20261110000001", "2026-12-28", "2027-01-15"], ["555550", "20250501000001", "2025-06-10", "2025-07-25"],
           ["666660", "20261201000002", "2027-12-31", "2028-01-20"], ["777770", "20261201000003", "2028-01-05", "2028-01-25"]]
    st = {**small(dec), "ex": [[x[0], x[1], 0.05, None] for x in dec]}
    got = F.kr_bonus_small_ex(st, HOL)["ex"]
    assert [x[3] for x in got] == ["2026-12-17", "2026-12-30", "2026-12-29", "2026-12-24", None, None, None]
    assert [x[2] for x in got] == [0.05] * 7 and all(len(x) == 4 for x in got)
    assert F.kr_bonus_small_cal(None, "2026-12-18") is None and F.kr_bonus_small_cal(HOL, "not a day") is None


def test_without_the_holiday_table_the_carried_day_stays_and_entries_off_the_decisions_are_kept():
    """표를 읽지 못한 날 (hol None): 이어 온 권리락 날 그대로. 적어 둔 결정에 없는 ex (오늘 후보가 된 결정) 는 권리락 날도 그대로 · 모양이 틀린 칸 · 같은
    결정이 두 번이면 처음 것만."""
    dec = [["111110", RC1, "2026-12-18", "2027-01-08"]]
    ex = [["111110", RC1, 0.05, "2026-12-17"], ["111110", RC1, 0.07, "2026-12-16"], ["222220", RC2, 0.04, "2026-12-29"], ["333330", RC2, float("nan"), None]]
    got = F.kr_bonus_small_ex({**small(dec), "ex": ex}, None)
    assert got["ex"] == [["111110", RC1, 0.05, "2026-12-17"], ["222220", RC2, 0.04, "2026-12-29"]]
    got = F.kr_bonus_small_ex({**small(dec), "ex": [["111110", RC1, 0.05, "2026-12-01"]]}, HOL)
    assert got["ex"] == [["111110", RC1, 0.05, "2026-12-17"]]                  # 표가 있으면 다시 정해요
    assert "ex" not in F.kr_bonus_small_ex(small(dec), HOL)                     # ex 가 없으면 칸도 없어요


# ── 3. 그 전에 적은 결정 · x 다시 읽기 ───────────────────────────────────────────────────────────────────────────────────

def test_an_old_file_without_ex_reads_and_writes_as_before(log):
    """ex 가 없는 지난 발행본 (2026-12-30 까지의 모양 · 네 칸 dec): 상태에도 · 다시 쓴 칸에도 ex 가 없어요 (예전과 같은 모양) · 결정은 그대로."""
    dec = [["024850", "20261203000107", "2026-12-18", "2027-01-08"], ["348210", "20261214000468", "2027-01-04", "2027-01-27"]]
    st = F.kr_prev_bonus_small(prev_of(small(dec)))
    assert st == {"to": "2026-12-12", "since": "2026-12-01", "dec": dec, "seen": []}
    out = F.kr_bonus_small_out(st, None, TODAY)
    assert "ex" not in out and out["dec"] == sorted(dec, key=lambda x: (x[3], x[0], x[1]))
    assert not log.has("모양이 틀린")


def test_the_ratio_of_an_older_decision_is_read_once_from_the_same_filing(log):
    """ex 가 없는 결정: 그 공시의 접수일 하루로 fricDecsn (공시 찾기가 읽는 그대로) · 없으면 pifricDecsn 의 무상 몫 · 접수번호 · 두 날이 같은 결정만.
    읽으면 ex 에 x (권리락 날은 kr_bonus_small_ex) · 다음 실행은 다시 묻지 않아요. 우선주는 보통주의 기업코드로 · 기타주식 칸."""
    dec = [["111110", RC1, "2026-12-18", "2027-01-08"], ["222225", RC2, "2026-12-24", "2027-01-15"]]
    decs = {RC1: ("fricDecsn.json", SM.dec_row(RC1, "C1", 0.05, 5e4, 1e6, "2026-12-18", "2027-01-08")),
            RC2: ("pifricDecsn.json", SM.dec_row(RC2, "C2", 0.0333, 3.33e4, 1e6, "2026-12-24", "2027-01-15", pre="fric_", pref=True))}
    cl = SM.Dart(decs=decs)
    used, st2, n = F.kr_bonus_small_x_fill(cl, {"111110": "C1", "222220": "C2"}, small(dec), 100)
    assert [(ep, p) for ep, p in cl.calls] == [("fricDecsn.json", {"corp_code": "C1", "bgn_de": "20261201", "end_de": "20261201"}),
                                               ("fricDecsn.json", {"corp_code": "C2", "bgn_de": "20261202", "end_de": "20261202"}),
                                               ("pifricDecsn.json", {"corp_code": "C2", "bgn_de": "20261202", "end_de": "20261202"})]
    assert used == 3 and n["xAsk"] == 3 and n["xGot"] == 2 and n["note"] is None
    assert st2["ex"] == [["111110", RC1, 0.05, None], ["222225", RC2, 0.0333, None]] and st2["dec"] == dec
    assert log.has("1주당 신주 수 다시 읽기", "x 가 없던 2", "읽음 2", "111110 1주당 0.05주", "DART 3회")
    cl2 = SM.Dart(decs=decs)
    used2, st3, n2 = F.kr_bonus_small_x_fill(cl2, {"111110": "C1", "222220": "C2"}, st2, 100)
    assert cl2.calls == [] and used2 == 0 and st3 is st2 and n2 == {}


def test_a_filing_dart_does_not_have_gets_no_ratio_and_is_not_asked_again(log):
    """DART 가 두 곳 모두 그 결정이 없다고 답하면 (013 · 다른 결정만) x 는 null 로 적고 다시 묻지 않아요 (크게 · 그 결정에는 2.0 이 줄을 보이지 않아요)."""
    dec = [["111110", RC1, "2026-12-18", "2027-01-08"]]
    other = {"20261201000999": ("fricDecsn.json", SM.dec_row("20261201000999", "C1", 0.05, 5e4, 1e6, "2026-12-18", "2027-01-08"))}
    cl = SM.Dart(decs=other)
    used, st2, n = F.kr_bonus_small_x_fill(cl, {"111110": "C1"}, small(dec), 100)
    assert used == 2 and st2["ex"] == [["111110", RC1, None, None, "nodoc"]] and n["xNo"] == 1
    assert log.has("!!", "그 결정이 없어 다시 묻지 않음 1", "111110 (20261201000100 · 두 곳 모두 그 결정이 없음)")
    cl2 = SM.Dart(decs=other)
    assert F.kr_bonus_small_x_fill(cl2, {"111110": "C1"}, st2, 100)[0] == 0 and cl2.calls == []


def test_a_failed_call_a_missing_code_the_limit_and_the_clock_leave_it_for_the_next_run(log):
    """연결 실패 · 그 밖의 상태 (020 한도 넘음): 적지 않고 멈춰요 (다음 실행에 다시 · 크게). DART 기업코드가 오늘 없는 종목은 묻지 않고 다음 실행에. 한도
    (min(cap, 실행당 KR_BONUS_SMALL_X_MAX 결정)) · 시간 상한에서 멈춰요."""
    dec = [["111110", RC1, "2026-12-18", "2027-01-08"], ["222220", RC2, "2026-12-24", "2027-01-15"]]
    decs = {RC1: ("fricDecsn.json", SM.dec_row(RC1, "C1", 0.05, 5e4, 1e6, "2026-12-18", "2027-01-08")),
            RC2: ("fricDecsn.json", SM.dec_row(RC2, "C2", 0.04, 4e4, 1e6, "2026-12-24", "2027-01-15"))}
    cmap = {"111110": "C1", "222220": "C2"}
    cl = SM.Dart(decs=decs, fail=lambda ep, p: True)
    used, st2, n = F.kr_bonus_small_x_fill(cl, cmap, small(dec), 100)
    assert used == 1 and "ex" not in st2 and n["note"] == "fricDecsn.json 조회 실패"
    assert log.has("!!", "1주당 신주 수 다시 읽기", "다음 실행에 2", "멈춤: fricDecsn.json 조회 실패")
    used, st2, n = F.kr_bonus_small_x_fill(SM.Dart(decs=decs), {"222220": "C2"}, small(dec), 100)
    assert used == 1 and st2["ex"] == [["222220", RC2, 0.04, None]] and log.has("오늘 DART 기업코드가 없는 것 1: 111110")
    cl = SM.Dart(decs=decs)
    used, st2, n = F.kr_bonus_small_x_fill(cl, cmap, small(dec), 1)
    assert used == 1 and st2["ex"] == [["111110", RC1, 0.05, None]] and n["note"] == "limit" and log.has("이 실행의 한도 1회")
    used, st2, n = F.kr_bonus_small_x_fill(SM.Dart(decs=decs), cmap, small(dec), 0)
    assert used == 0 and "ex" not in st2 and n["note"] == "limit"
    ticks = iter(range(0, 10 ** 6, 400))
    used, st2, n = F.kr_bonus_small_x_fill(SM.Dart(decs=decs), cmap, small(dec), 100, clock=lambda: next(ticks), max_sec=600)
    assert used == 1 and n["note"] == "time"
    many = [[f"{i}{i}{i}{i}{i}0", f"2026120100{i:04d}", "2026-12-18", "2027-01-08"] for i in range(1, 10)]
    cl = SM.Dart()
    _u, st2, n = F.kr_bonus_small_x_fill(cl, {x[0]: "C1" for x in many}, small(many), 100)
    assert len(cl.calls) == 2 * F.KR_BONUS_SMALL_X_MAX and n["xNo"] == F.KR_BONUS_SMALL_X_MAX == len(st2["ex"]) and log.has("다음 실행에 3")


# ── 4. 지난 발행본의 ex ────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_carried_ex_keeps_only_waiting_events_and_drops_bad_cells(log):
    """지난 발행본의 ex: 적어 둔 결정의 것 · 상장 뒤 확인을 기다리는 후보 (bonus.pend 의 열 칸 줄 · 열째 칸 접수번호) 의 것만 이어요 (줄이 실렸거나 빠진
    사건의 것은 조용히 버려요). NaN · 0 · 1 넘는 x · 참/거짓 · 틀린 날 · 틀린 접수번호 · 세 칸은 세어 크게 버려요. 다시 쓴 칸은 코드 순."""
    dec = [["222220", RC2, "2027-01-04", "2027-01-27"], ["111110", RC1, "2026-12-18", "2027-01-08"]]
    pend = [["333330", "2026-12-17", 10000, 9524, "2027-01-08", 1e6, 1.05e6, "2026-12-18", "2026-12-21", "20261120000003"],
            ["444440", "2026-12-17", 10000, 9524, "2027-01-08", 1e6, 1.05e6, "2026-12-18", "2026-12-21"]]
    ex = [["111110", RC1, 0.05, "2026-12-17"], ["222220", RC2, 0.0644504, "2026-12-30"], ["333330", "20261120000003", 0.05, "2026-12-17"],
          ["444440", "20261120000004", 0.05, "2026-12-17"], ["555550", "20261120000005", 0.05, "2026-12-17"],
          ["111110", "20261201000101", float("nan"), None], ["111110", "20261201000102", 0, None], ["111110", "20261201000103", 1.5, None],
          ["111110", "20261201000104", True, None], ["111110", "20261201000105", 0.05, "2026-13-01"], ["111110", "2026120100010", 0.05, None],
          ["111110", RC1, 0.05]]
    st = F.kr_prev_bonus_small(prev_of(small(dec, ex), pend))
    assert st["ex"] == [["111110", RC1, 0.05, "2026-12-17"], ["222220", RC2, 0.0644504, "2026-12-30"], ["333330", "20261120000003", 0.05, "2026-12-17"]]
    assert log.has("!!", "모양이 틀린 칸 7개를 버렸어요")
    out = F.kr_bonus_small_out(st, None, TODAY)
    assert out["ex"] == st["ex"] and json.loads(json.dumps(out, allow_nan=False)) == out
    st2 = F.kr_prev_bonus_small(prev_of(small(dec, "not a list")))
    assert "ex" not in st2 and log.has("모양이 틀린 칸 1개")


def test_a_bonus_issue_counts_the_same_through_the_carry_day(log):
    """분할 단계가 멈춘 날 (kr_bonus_carry): 지난 발행본의 ex 를 그대로 (기다리는 사건의 것만) · 수 한 줄도 남겨요 (지난 발행본 그대로)."""
    dec = [["111110", RC1, "2026-12-18", "2027-01-08"]]
    prev = prev_of(small(dec, [["111110", RC1, 0.05, "2026-12-17"], ["999990", "20261101000001", 0.05, "2026-11-20"]]))
    _rows, info = F.kr_splits_carry(prev, TODAY)
    assert info["bonus"]["small"]["ex"] == [["111110", RC1, 0.05, "2026-12-17"]]
    assert log.has("한국 무상증자 (작은 · 기다리는 사건 · 지난 발행본 그대로)", "적어 둔 결정 1", "둘 다 있는 것 1", "111110 권리락 2026-12-17 1주당 0.05주")


# ── 5. 실행마다의 수 ───────────────────────────────────────────────────────────────────────────────────────────────────

def test_every_run_says_how_many_wait_and_how_many_can_get_the_line(log):
    """kr_bonus_small_ex_say: 기다리는 결정 · 상장 뒤 확인을 기다리는 후보 · 그중 x 가 있는 것 · 권리락 날이 있는 것 · 둘 다 있는 것. 다 있으면 조용한 줄
    ('· ') · 하나라도 없으면 크게 ('!!') 그 결정을 적어요 (그 결정에는 2.0 이 줄을 보이지 않아요)."""
    dec = [["111110", RC1, "2026-12-18", "2027-01-08"]]
    n = F.kr_bonus_small_ex_say({**small(dec), "ex": [["111110", RC1, 0.05, "2026-12-17"]]})
    assert n == {"n": 1, "pend": 0, "x": 1, "a": 1, "both": 1} and log.has("· 한국 무상증자 (작은 · 기다리는 사건)", "둘 다 있는 것 1")
    assert not log.has("!!")
    dec3 = dec + [["222220", RC2, "2027-01-04", "2027-01-27"], ["333330", "20261106000213", "2028-01-05", "2028-01-25"]]
    pend = [["444440", "2026-12-17", 10000, 9524, "2027-01-08", 1e6, 1.05e6, "2026-12-18", "2026-12-21", "20261120000004"]]
    ex = [["111110", RC1, 0.05, "2026-12-17"], ["333330", "20261106000213", 0.05, None], ["444440", "20261120000004", 0.05, "2026-12-17"]]
    n = F.kr_bonus_small_ex_say({**small(dec3), "ex": ex}, pend)
    assert n == {"n": 3, "pend": 1, "x": 3, "a": 2, "both": 2}
    assert log.has("!!", "적어 둔 결정 3", "상장 뒤 확인을 기다리는 후보 1", "1주당 신주 수가 없는 것 1", "222220 (20261202000200 · 다시 읽을 차례)",
                   "권리락 날을 모르는 것 1", "333330 기준일 2028-01-05")
    assert F.kr_bonus_small_ex_say(small([])) == {"n": 0, "pend": 0, "x": 0, "a": 0, "both": 0}


# ── 6. 매일 단계 그대로 ────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_daily_fields_write_the_ratio_and_the_day_and_the_next_run_keeps_them(log):
    """kr_splits_fields (매일 단계의 상태): 공시 찾기가 새 결정을 적으면 small.ex 에 그 결정의 x 와 권리락 날 (휴장일 표) · 적어 둔 그 전 결정 (ex 없음) 은
    같은 실행에 x 를 다시 읽어요 (무상증자 한도 안 · 호출은 splitsKr.bonus.calls 에 세요). 다음 실행은 ex 를 그대로 이어요 (다시 묻지 않아요). NaN 없이."""
    fl = [SM.filing("20261210000001", "C1", "주요사항보고서(무상증자결정)")]
    decs = {"20261210000001": ("fricDecsn.json", SM.dec_row("20261210000001", "C1", 0.05, 5e4, 1e6, "2026-12-24", "2027-01-15")),
            "20261203000107": ("fricDecsn.json", SM.dec_row("20261203000107", "C2", 0.04, 4e4, 1e6, "2026-12-18", "2027-01-08"))}
    kr = K.kr_rows("111110", "222220")
    cmap = {"111110": "C1", "222220": "C2"}
    prev = prev_of(small([["222220", "20261203000107", "2026-12-18", "2027-01-08"]], to="2026-12-09"))
    cl = SM.Dart(filings=fl, decs=decs)
    _rows, info = F.kr_splits_fields(prev, kr, [], cl, TODAY, seed=[], cmap=cmap, px_date="2026-12-11", bseed=[], bsmall=F.kr_prev_bonus_small(prev))
    sm = info["bonus"]["small"]
    assert sm["dec"] == [["222220", "20261203000107", "2026-12-18", "2027-01-08"], ["111110", "20261210000001", "2026-12-24", "2027-01-15"]]
    assert sm["ex"] == [["111110", "20261210000001", 0.05, "2026-12-23"], ["222220", "20261203000107", 0.04, "2026-12-17"]]
    assert sm["xAsk"] == 1 and sm["xGot"] == 1 and info["bonus"]["calls"] == len(cl.calls) == sum(cl.status.values())
    assert log.has("· 한국 무상증자 (작은 · 기다리는 사건)", "둘 다 있는 것 2")
    assert json.loads(json.dumps(info, allow_nan=False)) == info
    nxt = {"splitsKr": {"bonus": info["bonus"]}}
    cl2 = SM.Dart(filings=fl, decs=decs)
    _rows, info2 = F.kr_splits_fields(nxt, kr, [], cl2, TODAY + dt.timedelta(days=1), seed=[], cmap=cmap, px_date="2026-12-11", bseed=[],
                                      bsmall=F.kr_prev_bonus_small(nxt))
    assert info2["bonus"]["small"]["ex"] == sm["ex"] and not [p for ep, p in cl2.calls if ep != "list.json"]
    _rows, info3 = F.kr_splits_fields(nxt, kr, [], SM.Dart(), TODAY, seed=[], cmap=cmap, px_date="2026-12-11", bseed=[])
    assert info3["bonus"]["small"]["ex"] == sm["ex"]                          # 공시를 찾지 않는 부름도 이어요


def test_a_broken_holiday_table_keeps_the_carried_days(log, monkeypatch):
    """휴장일 표를 읽지 못한 날: 크게 남기고 이어 온 권리락 날 그대로 (적어 둔 결정 · ex 모두 그대로 · 공시 찾기는 그대로)."""
    def boom(*a, **k):
        raise RuntimeError("bad table")
    monkeypatch.setattr(F, "load_market_holidays", boom)
    prev = prev_of(small([["222220", "20261203000107", "2026-12-18", "2027-01-08"]], [["222220", "20261203000107", 0.04, "2026-12-17"]]))
    _rows, info = F.kr_splits_fields(prev, K.kr_rows("222220"), [], SM.Dart(), TODAY, seed=[], cmap={"222220": "C2"}, px_date="2026-12-11", bseed=[])
    assert info["bonus"]["small"]["ex"] == [["222220", "20261203000107", 0.04, "2026-12-17"]]
    assert log.has("!!", "휴장일 표를 읽지 못해 권리락 날을 다시 정하지 못했어요", "이어 온 날 그대로")


# ── 7. #316 리뷰 B1: 스스로 실리지 않을 사건에는 줄이 없어요 ───────────────────────────────────────────────────────────

YH_X, YH_N, YH_B = 0.05, 3570407, 76638657          # 유한양행 2023 의 진짜 결정 (tests/fixtures/kr_bonus_small/000100_fricDecsn.json · τ 6.8%)


def test_the_filing_alone_tells_a_treasury_hold_so_no_ratio_is_written(log):
    """kr_bonus_small_self: 유한양행 2023 (x 0.05 · 새 주식 3,570,407 ÷ 증자 전 76,638,657 → m 1.04659 · τ 6.8% > 5%) 은 상장 뒤 'tau' 로 사람에게
    남을 사건 — 공시 찾기는 결정은 적되 (상장 뒤 확인이 그 판정을 내려요) x 는 null · 까닭 'tau' (크게). 새 주식이 x × 증자 전보다 많으면 (τ < 0 ·
    반올림만큼 넘게) 'diff' · τ 가 음수지만 반올림 안이면 'tau' (세 확인과 _kr_bonus_fields 그대로) · 0 ~ 5% 면 x 그대로."""
    yh = F.parse_kr_bonus([SM.fx("000100_fricDecsn.json")["list"][0]])[0][0]
    assert F.kr_bonus_small_self(yh)[0] == "tau" and "6.8%" in F.kr_bonus_small_self(yh)[1]
    ev = lambda x, n, b, xp=7: {"x": x, "n": n, "b": b, "xp": xp}                 # noqa: E731
    assert F.kr_bonus_small_self(ev(0.05, 5e4, 1e6)) is None and F.kr_bonus_small_self(ev(0.05, 4.8e4, 1e6)) is None     # τ 0 · 4%
    assert F.kr_bonus_small_self(ev(0.05, 6e4, 1e6))[0] == "diff"               # τ −20%: 공시의 수가 서로 맞지 않아요
    assert F.kr_bonus_small_self(ev(0.05, 1e4, 1e6))[0] == "diff"               # m 1.01 ≤ 1.015
    assert F.kr_bonus_small_self(ev(0.03, 3.00002e4, 1e6, 2))[0] == "tau"       # τ 반올림 안의 음수: 'tau' (사람에게)
    corp_of = {"C1": ["111110"], "C2": ["222220"]}
    fl = [SM.filing("20261201000100", "C1", "주요사항보고서(무상증자결정)"), SM.filing("20261202000200", "C2", "주요사항보고서(무상증자결정)")]
    decs = {"20261201000100": ("fricDecsn.json", SM.dec_row("20261201000100", "C1", YH_X, YH_N, YH_B, "2026-12-17", "2027-01-07")),
            "20261202000200": ("fricDecsn.json", SM.dec_row("20261202000200", "C2", 0.04, 4e4, 1e6, "2026-12-18", "2027-01-08"))}
    _u, st2, _r = F.kr_bonus_scan(SM.Dart(filings=fl, decs=decs), corp_of, TODAY, {"to": "2026-12-01", "dec": [], "seen": []}, 100)
    assert [x[0] for x in st2["dec"]] == ["111110", "222220"]
    assert st2["ex"] == [["111110", "20261201000100", None, None, "tau"], ["222220", "20261202000200", 0.04, None]]
    assert log.has("!!", "공시의 수만으로도 상장 뒤 줄이 자동으로 실리지 않는 것 1", "111110 (20261201000100 · tau:", "τ 6.8%")
    st3 = F.kr_bonus_small_ex(st2, HOL)
    assert st3["ex"][0] == ["111110", "20261201000100", None, "2026-12-16", "tau"]          # 권리락 날은 적어요 (2.0 이 주식배당 줄과 견줘요)
    n = F.kr_bonus_small_ex_say(st3)
    assert n["both"] == 1 and log.has("!!", "1주당 신주 수가 없는 것 1", "자기주식 몫 τ 가 0 ~ 5% 밖이라 상장 뒤 줄이 자동으로 실리지 않아요")


def test_the_re_read_writes_no_ratio_for_a_treasury_hold_and_retries_a_filing_it_could_not_read(log):
    """kr_bonus_small_x_fill: 다시 읽은 결정이 유한양행 꼴 (τ 6.8%) 이면 x null · 'tau' (다시 묻지 않아요 · 크게). DART 가 결정을 줬는데 칸을 읽지 못하고
    (신주배정기준일이 날짜가 아님) pifric 은 013 이면 null · 'unread' (리뷰 N1: '없음' 으로 굳히지 않아요) — 다음 실행이 다시 읽고, 읽히면 x."""
    dec = [["111110", RC1, "2026-12-18", "2027-01-08"], ["222220", RC2, "2026-12-24", "2027-01-15"]]
    bad_row = dict(SM.dec_row(RC2, "C2", 0.04, 4e4, 1e6, "2026-12-24", "2027-01-15"), nstk_asstd="-")
    decs = {RC1: ("fricDecsn.json", SM.dec_row(RC1, "C1", YH_X, YH_N, YH_B, "2026-12-18", "2027-01-08")), RC2: ("fricDecsn.json", bad_row)}
    cmap = {"111110": "C1", "222220": "C2"}
    cl = SM.Dart(decs=decs)
    used, st2, n = F.kr_bonus_small_x_fill(cl, cmap, small(dec), 100)
    assert used == 3 and n["xTau"] == 1 and n["xUnread"] == 1 and "xGot" not in n
    assert st2["ex"] == [["111110", RC1, None, None, "tau"], ["222220", RC2, None, None, "unread"]]
    assert log.has("!!", "상장 뒤 줄이 자동으로 실리지 않아 x 를 적지 않음 1", "111110 (20261201000100 · tau:", "결정의 칸을 읽지 못함 1", "다음 실행에 1")
    out = F.kr_bonus_small_out(st2, n, TODAY)
    assert out["xTau"] == 1 and out["xUnread"] == 1 and json.loads(json.dumps(out, allow_nan=False)) == out
    st_n = F.kr_prev_bonus_small(prev_of(out))
    assert st_n["ex"] == st2["ex"]                                             # 다섯째 칸도 이어요
    decs[RC2] = ("fricDecsn.json", SM.dec_row(RC2, "C2", 0.04, 4e4, 1e6, "2026-12-24", "2027-01-15"))
    cl2 = SM.Dart(decs=decs)
    used2, st3, n2 = F.kr_bonus_small_x_fill(cl2, cmap, st_n, 100)
    assert [p["corp_code"] for _ep, p in cl2.calls] == ["C2"] and used2 == 1 and n2["xGot"] == 1
    assert st3["ex"] == [["111110", RC1, None, None, "tau"], ["222220", RC2, 0.04, None]]
    assert F.kr_bonus_small_x_fill(SM.Dart(decs=decs), cmap, st3, 100)[0] == 0


def run_yh(prev, today, px, client):
    """유한양행 2023 (×1.05 · τ 6.8%) 의 매일 단계 (kr_splits_step · 진짜 DART 응답 · 다음 시세 픽스처)."""
    sp = {"splits": [], "splitsFrom": F.SPLITS_FROM}
    return F.kr_splits_step(dict(sp), prev, K.kr_rows("000100", cap=50.0), client, today, [], px_date=px, daum=lambda c, n: SM.daum(c), bonus=True,
                            bseed=[], oseed=[], sdseed=[])


def app_waits(cases):
    """2.0 (src/v2/sdivwait.js · Node): cases {이름: (data.json 의 splits · splitsKr, pxDate, 코드, 산 날)} → {이름: sdivWaitFor 의 [kind, date, x, n]}
    (100주 · 줄의 글은 test_v2_bonus_wait.py)."""
    body = "const cases = " + json.dumps(cases, ensure_ascii=False) + """;
      out = {};
      for (const [k, [data, t, day]] of Object.entries(cases)) {
        W.setSdivWait(data, { quiet: true }); Sp.setNofile(data, { quiet: true });
        out[k] = waits(deckOf(t, [buy(t, day, 100, 50000)]), t, row(t));
      }
    """
    if "p" in BW._B and not os.path.isdir(BW._B["p"]):
        BW._B.pop("p")
    try:
        return BW.run(body)
    finally:
        if "p" in BW._B:
            import shutil
            shutil.rmtree(BW._B.pop("p"), ignore_errors=True)


def test_a_treasury_hold_after_listing_loses_its_line_and_still_has_none_thirty_days_later(log):
    """상장 뒤 (2024-01-22): 적어 둔 유한양행 결정이 후보가 되어 DART 세 확인 → 맞지만 자기주식 몫 6.8% 라 'tau' 로 사람에게 (bonus.held · pend 에 열 칸
    줄로 남아요). 그 줄은 스스로 실리지 않아요 — 지난 발행본의 ex (x 0.05 가 적혀 있었다고 해도) 를 버려요 · 30일 뒤 (2024-02-21) 에도 pend · 'tau' 그대로 ·
    ex 없음. 2.0: 2023-12-01 에 산 100주에 줄 없음 (ex 를 되살리면 줄이 나와요: 버린 것이 줄을 막아요). _smallWait 는 data.json 에 없어요."""
    prev = {"pxDate": "2024-01-19", "splitsKr": {"bonus": {"small": {"to": "2024-01-19", "since": "2023-11-20", "seen": [],
                                                                     "dec": [["000100", SM.YH_RC, "2024-01-01", "2024-01-19"]],
                                                                     "ex": [["000100", SM.YH_RC, 0.05, "2023-12-27"]]}}}}
    cl = SM.Dart(corp=SM.real_corp("000100"))
    out = run_yh(prev, dt.date(2024, 1, 22), "2024-01-19", cl)
    b = out["splitsKr"]["bonus"]
    assert ["000100", "2023-12-27", 1.05, "tau"] in b["held"] and ["000100", "2023-12-27", 1.05] not in out["splits"]
    assert [x for x in b["pend"] if x[0] == "000100" and len(x) == 10 and x[9] == SM.YH_RC]
    assert b["small"]["dec"] == [] and "ex" not in b["small"] and "_smallWait" not in b
    assert json.loads(json.dumps(out["splitsKr"], allow_nan=False)) == out["splitsKr"]
    out2 = run_yh({"pxDate": "2024-01-19", "splitsKr": out["splitsKr"]}, dt.date(2024, 2, 21), "2024-02-20", cl)
    b2 = out2["splitsKr"]["bonus"]
    assert ["000100", "2023-12-27", 1.05, "tau"] in b2["held"] and [x for x in b2["pend"] if len(x) == 10 and x[9] == SM.YH_RC]
    assert "ex" not in b2["small"] and "_smallWait" not in b2
    back = json.loads(json.dumps(out2["splitsKr"]))
    back["bonus"]["small"]["ex"] = [["000100", SM.YH_RC, 0.05, "2023-12-27"]]
    got = app_waits({"after": [{"pxDate": "2024-01-19", "splits": out["splits"], "splitsKr": out["splitsKr"]}, "000100", "2023-12-01"],
                     "month": [{"pxDate": "2024-02-20", "splits": out2["splits"], "splitsKr": out2["splitsKr"]}, "000100", "2023-12-01"],
                     "kept": [{"pxDate": "2024-02-20", "splits": out2["splits"], "splitsKr": back}, "000100", "2023-12-01"]})
    assert got == {"after": [], "month": [], "kept": [["bonus", "2023-12-27", 0.05, 5]]}


def test_a_refused_candidate_loses_its_line_and_a_waiting_one_keeps_it(log):
    """셀트리온 2025 (×1.04 · τ 4.5%) 가 상장 뒤 후보로: 그날 기준가가 공시의 배율과 5% 다르면 DART 는 'px' (맞지 않음 · 120일 안이라 pend 에 남아요) —
    그 줄은 스스로 실리지 않아요: _smallWait 에 없고 kr_bonus_small_ex 가 ex 를 버려요 (2.0 줄 없음). 한도가 0 이라 판정 없이 기다린 후보는 _smallWait 에
    있고 ex 를 이어요 (2.0 이 줄을 보여요 · 104주 → 4주). 무상증자 확인이 돌지 않은 날 (waiting None) 은 이어 온 그대로."""
    cel = dict(SM.seed_of(SM.CEL), src="daum")
    upto = {"068270": "2025-07-25"}
    show = lambda x: f"{x[0]} {x[1]}"      # noqa: E731
    day = dt.date(2025, 7, 28)
    px = dict(cel, close=cel["close"] * 1.05)
    _u, new, _r, info, _c = F._kr_bonus_fields([px], [], SM.Dart(corp=SM.real_corp("068270")), SM.CMAP, day, True, 20, 0, upto, show, "2000-01-01")
    assert new == [] and [x[2] for x in info["out"]] == ["px"] and info["_smallWait"] == []
    assert [x for x in info["pend"] if len(x) == 10 and x[9] == SM.CEL_RC]
    _u, new_w, _r, info_w, _c = F._kr_bonus_fields([cel], [], SM.Dart(corp=SM.real_corp("068270")), SM.CMAP, day, True, 0, 0, upto, show, "2000-01-01")
    assert new_w == [] and info_w["wait"] == 1 and info_w["_smallWait"] == [("068270", SM.CEL_RC)]
    st = small([], [["068270", SM.CEL_RC, 0.04, "2025-06-09"]])
    gone = F.kr_bonus_small_ex(st, HOL, {(x[0], x[1]) for x in info["_smallWait"]})
    kept = F.kr_bonus_small_ex(st, HOL, {(x[0], x[1]) for x in info_w["_smallWait"]})
    assert "ex" not in gone and kept["ex"] == [["068270", SM.CEL_RC, 0.04, "2025-06-09"]]
    assert F.kr_bonus_small_ex(st, HOL, None)["ex"] == st["ex"]
    F.kr_bonus_small_ex_say(kept, info_w["pend"], waiting={(x[0], x[1]) for x in info_w["_smallWait"]})
    assert log.has("· 한국 무상증자 (작은 · 기다리는 사건)", "상장 뒤 확인을 기다리는 후보 1", "둘 다 있는 것 1")
    bonus = lambda inf, sm: {"v": 1, "on": True, "src": "dart", "pend": inf["pend"], "held": inf["held"], "out": inf["out"], "small": sm}   # noqa: E731
    got = app_waits({"px": [{"pxDate": "2025-07-25", "splits": [], "splitsKr": {"rows": [], "bonus": bonus(info, F.kr_bonus_small_out(gone, None, day))}},
                            "068270", "2025-06-05"],
                     "wait": [{"pxDate": "2025-07-25", "splits": [], "splitsKr": {"rows": [], "bonus": bonus(info_w, F.kr_bonus_small_out(kept, None, day))}},
                              "068270", "2025-06-05"]})
    assert got == {"px": [], "wait": [["bonus", "2025-06-09", 0.04, 4]]}


def test_when_writing_the_entries_stops_a_judged_event_still_loses_its_entry(log, monkeypatch):
    """#316 2차 리뷰 N1: ex 를 적는 단계 (kr_bonus_small_ex) 가 오류로 멈춘 날에도, 이 실행의 무상증자 확인이 돌았으면 (_smallWait 가 있으면) 이어 온 ex
    는 적어 둔 결정과 판정 없이 기다린 후보의 것만 남아요 — 상장 뒤 'tau' 로 사람에게 남긴 유한양행 2023 의 ex 는 버려요 (크게) · 아직 상장 전인 결정의
    ex 는 그대로 (고정 값의 두 번째 결정)."""
    rc2 = "20240110000999"
    prev = {"pxDate": "2024-01-19", "splitsKr": {"bonus": {"small": {"to": "2024-01-19", "since": "2023-11-20", "seen": [rc2],
                                                                     "dec": [["000100", SM.YH_RC, "2024-01-01", "2024-01-19"],
                                                                             ["000100", rc2, "2024-02-01", "2024-02-20"]],
                                                                     "ex": [["000100", SM.YH_RC, 0.05, "2023-12-27"], ["000100", rc2, 0.03, "2024-01-30"]]}}}}

    def boom(*a, **k):
        raise RuntimeError("시험: ex 를 적다 멈춤")
    monkeypatch.setattr(F, "kr_bonus_small_ex", boom)
    out = run_yh(prev, dt.date(2024, 1, 22), "2024-01-19", SM.Dart(corp=SM.real_corp("000100")))
    b = out["splitsKr"]["bonus"]
    assert ["000100", "2023-12-27", 1.05, "tau"] in b["held"]
    assert [x[1] for x in b["small"]["dec"]] == [rc2] and b["small"]["ex"] == [["000100", rc2, 0.03, "2024-01-30"]] and "_smallWait" not in b
    assert log.has("!!", "1주당 신주 수 · 권리락 날을 적다 멈췄어요", "RuntimeError", "적어 둔 결정이나 기다리는 후보에 있는 것만")
