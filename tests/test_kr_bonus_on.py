# -*- coding: utf-8 -*-
"""한국 무상증자 줄을 켬 (#205 · 2026-12-03 · 새 시험 파일).

Jack, 2026-12-03 (그대로):
- 답 3: "yes" — 물은 것: "may the '주식 분할 목록 (splits)' FAIL row accept an exact 무상증자 ratio that the three checks confirm, e.g. 대한제강
  ×1.6616554, 폰드그룹 ×1.780175?"
- 답 8 (기록 시트의 줄): "{날짜} 무상증자로 1주당 {x}주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요." — {날짜} = 줄의 날짜 (권리락 날) ·
  {x} = r − 1 (소수 둘째 자리까지는 #205 의 표시 선택이었고 Jack 의 말이 아니에요 · #257 부터 줄의 수 그대로).

여기서 보는 것:
1. 관문 '주식 분할 목록 (splits)' (실패 줄) 이 깨끗한 분수가 아닌 배율을 받는 단 한 경우: 한국 코드 · splitsKr.rows 에 그 줄 (같은 코드 · 날짜) 의
   영수증이 하나 · 종류 bonus · 무상증자의 세 확인 (kr_bonus_receipt_ok · 자동 확인의 자기주식 몫 5% 까지) 을 지남 · 배율이 같음. 그 밖은 모두 예전처럼
   실패 (분할 영수증 · 영수증 없음 · 배율 다름 · 세 확인이 틀림 · 자기주식 몫이 큼 · 영수증 둘 · bonus.rec 에만 · 다른 날짜 · 미국 코드 · 읽다 멈춤).
2. #211 (분할 검사가 그 종목을 스스로 비움) 과 함께: 파이프라인의 다시 보기 kr_split_rc_pass 와 관문 kr_split_receipt_ok · kr_split_new_bad 가 무상증자
   영수증을 무상증자 규칙으로 봐요 (분할 규칙으로 보면 모든 무상증자 줄이 'rc' 로 빠지고 그 종목이 비워졌어요 — main 을 합친 뒤 실제로 그렇게
   실패했어요). 관문과 맞지 않는 무상증자 영수증은 #211 그대로 싣지 않고 그 종목을 비워요.
3. 2.0 기록 시트의 줄 (src/v2/splitline.js): 무상증자 줄은 답 8 의 줄 그대로 · 분할 · 병합 줄은 그대로 · 진짜 공시 15건 → 줄 14 + 사람이 볼 1.
4. 파이프라인의 줄 → 앱의 주식 수: 권리락 날 앞에 산 주식은 새 주식 수 (원화 그대로) · 그날 · 뒤는 그대로 · 몫은 1/10,000주.
"""
import datetime as dt
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import test_kr_bonus as B  # noqa: E402  (진짜 DART 응답 · 다음 줄 · 시드 · 단계 픽스처를 그대로 써요)
import test_kr_splits as K  # noqa: E402  (한국 분할이 실린 관문 픽스처)
import test_v196a_fxhist_splits as T196  # noqa: E402

SPL, SPC = T196.SPL, T196.SPC
D = "2026-10-01"                      # 관문 픽스처 (오늘 2026-10-31 · 기준일 2026-10-30) 안의 권리락 날
R_ODD = 1.6616554                     # 대한제강의 r (깨끗한 분수가 아니에요)
ODD = "깨끗한 분수가 아니에요"
LINE = "{date} 무상증자로 1주당 {x}주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요."


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    B.Log(monkeypatch)


def kr_code():
    """관문 픽스처의 필수 종목이 아닌 국내 종목 하나 (변동성 · 52주 · corp.json 에 있는 종목)."""
    cur, _p, _f = K.gate_pair()
    corp = {c["t"] for c in cur["corp"]["companies"]}
    out = [s["t"] for s in cur["data"]["stocks"] if s.get("cls") == "kr" and s["t"] not in V.KR_SPLIT_MUST and s.get("vol") is not None
           and s.get("hi") is not None and s["t"] in corp]
    assert out
    return out[0]


def bonus_rc(t, d=D, r=R_ODD, tau=0.0002, **change):
    """세 확인을 지나는 무상증자 영수증 [코드, 권리락 날, r, "bonus", 접수번호, "fric", {…}] (x = r − 1 · m = 1 + x (1 − τ) · px = shr = m)."""
    x = round(r - 1, 7)
    m = round(1 + x * (1 - tau), 6)
    c = {"rule": "bonus", "dx": d, "dl": "2026-10-22", "dr": "2026-10-05", "x": x, "m": m, "tau": round(1 - (m - 1) / x, 6), "px": m, "shr": m}
    c.update(change)
    return [t, d, r, "bonus", "20260915000001", "fric", c]


def split_rc(t, d=D, r=R_ODD):
    return [t, d, r, "split", "20260915000002", "doc", {"dl": d, "shr": r, "px": r, "rule": "split"}]


def gate(t, row_r=R_ODD, receipts=(), new=True, bonus_rec=(), row_d=D):
    """관문 픽스처에 오늘 새 한국 줄 [t, row_d, row_r] 와 splitsKr.rows 의 영수증 (receipts) 을 넣고 관문을 돌려요 → (보고서, SPL 줄)."""
    cur, prev, final = K.gate_pair(new_kr=(("005930", "2018-05-04", 50.0), (t, row_d, row_r)))
    info = cur["data"]["splitsKr"]
    info["rows"] = [x for x in info["rows"] if x[0] != t] + [list(x) for x in receipts]
    if new:
        info["new"] = [[t, row_d, row_r]]
    info["bonus"] = {"on": True, "rec": [list(x) for x in bonus_rec], "held": [], "out": [], "fail": []}
    rep = T196.check(cur, prev, final)
    return rep, T196.row(rep, SPL)


# ── 1. 관문 '주식 분할 목록 (splits)': 좁게 받는 한 경우 ─────────────────────────────────────────────────────────────

def test_fail_row_accepts_an_exact_bonus_ratio_with_its_bonus_receipt():
    """대한제강 꼴의 r 1.6616554 (자기주식 몫 0.02% 로 지어서 세 확인을 지나요) · 폰드그룹 1.780175: 영수증 bonus · 같은 배율 → 실패 줄이 지나요.
    '주식 분할 목록 변화' 는 새 줄의 정수 아닌 배율로 노랗게 (경고만 · 켠 뒤 첫 발행에 예상한 경고)."""
    t = kr_code()
    assert not V.simple_ratio(R_ODD) and not V.simple_ratio(1.780175)
    for r in (R_ODD, 1.780175):
        rc = bonus_rc(t, r=r)
        assert V.kr_bonus_receipt_ok(rc) and V.kr_split_receipt_ok(rc) and F.kr_split_rc_pass(rc), rc
        rep, row = gate(t, row_r=r, receipts=[rc])
        assert not rep.failed, rep.table()
        assert row[3] == "PASS", row
        assert T196.row(rep, SPC)[3] == "WARN" and f"새 줄 정수 아닌 배율 1: {t} {D}" in T196.row(rep, SPC)[1], T196.row(rep, SPC)
    # 지난 발행본에서 이어 온 줄 (오늘 새 줄이 아님) 도 같은 규칙: 영수증이 있으면 지나요
    rep, row = gate(t, receipts=[bonus_rc(t)], new=False)
    assert row[3] == "PASS", row


@pytest.mark.parametrize("case", ["split", "none", "ratio_near", "ratio_other", "px", "shr", "dl_is_row_date", "rule", "x", "tau_big", "tau_neg",
                                  "two", "rec_only", "other_date", "kind_case"])
def test_fail_row_still_refuses_every_other_non_clean_ratio(case):
    """깨끗하지 않은 배율은 예전처럼 실패해요 — 받는 것은 위의 한 경우뿐."""
    t = kr_code()
    good = bonus_rc(t)
    receipts, bonus_rec, row_r = {
        "split": ([split_rc(t)], [], R_ODD),                                         # 분할 영수증 (분할 규칙으로는 맞아요) — 무상증자가 아니에요
        "none": ([], [], R_ODD),                                                     # 영수증 없음
        "ratio_near": ([good], [], 1.66166),                                         # 영수증 1.6616554 · 줄 1.66166
        "ratio_other": ([bonus_rc(t, r=1.780175)], [], R_ODD),                       # 다른 무상증자의 배율
        "px": ([bonus_rc(t, px=round(good[6]["m"] * 1.02, 6))], [], R_ODD),          # 권리락 기준가의 비가 m 과 2% 달라요
        "shr": ([bonus_rc(t, shr=round(good[6]["m"] * 0.98, 6))], [], R_ODD),        # 상장일 주식 수의 비가 m 과 2% 달라요
        "dl_is_row_date": ([bonus_rc(t, dl=D)], [], R_ODD),                          # 상장일 = 권리락 날 (dr ≤ dl 이 깨져요)
        "rule": ([bonus_rc(t, rule="split")], [], R_ODD),
        "x": ([bonus_rc(t, x=0.5)], [], R_ODD),                                      # r ≠ 1 + x
        "tau_big": ([bonus_rc(t, tau=0.244)], [], R_ODD),                            # 대한제강 (τ 24.4%): 사람이 볼 줄 — 자동으로는 받지 않아요
        "tau_neg": ([bonus_rc(t, tau=-0.001)], [], R_ODD),                           # τ < 0 (m > r)
        "two": ([good, list(good)], [], R_ODD),                                      # 같은 줄의 영수증이 둘
        "rec_only": ([], [good], R_ODD),                                             # splitsKr.bonus.rec (싣지 않은 확인) 에만
        "other_date": ([bonus_rc(t, d="2026-10-02")], [], R_ODD),                    # 다른 날짜의 영수증
        "kind_case": ([good[:3] + ["Bonus"] + good[4:]], [], R_ODD),
    }[case]
    if case == "tau_big":
        assert V.kr_bonus_receipt_ok(receipts[0], tau_max=1.0) and not V.kr_bonus_receipt_ok(receipts[0])
    rep, row = gate(t, row_r=row_r, receipts=receipts, bonus_rec=bonus_rec)
    assert row[3] == "FAIL" and ODD in row[1] and t in row[1], (case, row)


def test_fail_row_refuses_a_us_code_with_a_bonus_receipt():
    """무상증자 영수증은 한국 코드에만: 미국 줄의 깨끗하지 않은 배율은 영수증이 있어도 실패해요."""
    cur, prev, final = K.gate_pair()
    cur["data"]["splits"] = sorted(cur["data"]["splits"] + [["MSFT", D, R_ODD]])
    rc = bonus_rc("MSFT")
    assert V.kr_bonus_receipt_ok(rc)
    cur["data"]["splitsKr"]["rows"].append(rc)
    row = T196.row(T196.check(cur, prev, final), SPL)
    assert row[3] == "FAIL" and f"MSFT {D} 배율 {R_ODD:g} ({ODD}" in row[1], row


@pytest.mark.parametrize("hurt", ["str", "list", "rows_str", "rows_none", "short"])
def test_fail_row_refuses_when_the_receipts_are_unreadable(hurt):
    t = kr_code()
    cur, prev, final = K.gate_pair(new_kr=(("005930", "2018-05-04", 50.0), (t, D, R_ODD)))
    info = cur["data"]["splitsKr"]
    if hurt == "str":
        cur["data"]["splitsKr"] = "x"
    elif hurt == "list":
        cur["data"]["splitsKr"] = [bonus_rc(t)]
    elif hurt == "rows_str":
        info["rows"] = "x"
    elif hurt == "rows_none":
        info["rows"] = None
    else:
        info["rows"] = [bonus_rc(t)[:6]]                                           # 세 확인 칸이 없는 영수증
    row = T196.row(T196.check(cur, prev, final), SPL)
    assert row[3] == "FAIL" and ODD in row[1], (hurt, row)


def test_fail_row_fails_as_before_when_reading_the_receipts_stops(monkeypatch):
    """kr_bonus_exact 가 멈추면 빈 표 — 깨끗하지 않은 배율은 예전처럼 실패해요 (읽다 멈춤이 받는 쪽으로 가지 않아요)."""
    t = kr_code()

    def boom(data):
        raise RuntimeError("시험")
    monkeypatch.setattr(V, "kr_bonus_exact", boom)
    rep, row = gate(t, receipts=[bonus_rc(t)])
    assert row[3] == "FAIL" and ODD in row[1], row


def test_clean_ratios_and_the_fixed_table_are_unchanged():
    """깨끗한 배율은 예전처럼 영수증 없이도 이 줄을 지나요 (이 줄의 규칙 그대로) · 고정 표 (splitsInfo.fixed) 의 줄도 그대로."""
    t = kr_code()
    for r in (1.3, 2.0, 1.5):
        rep, row = gate(t, row_r=r, receipts=[], new=False)
        assert row[3] == "PASS", (r, row)
    cur, prev, final = T196.pair()
    cur["data"]["splits"].append(["MSFT", "2016-01-05", 1 / 2.649])
    prev["data"]["splits"].append(["MSFT", "2016-01-05", 1 / 2.649])
    cur["data"]["splitsInfo"]["fixed"].append(["MSFT", "2016-01-05", 1 / 2.649, "시험: 2.649 → 1 병합 (근거)"])
    assert T196.row(T196.check(cur, prev, final), SPL)[3] == "PASS"


def test_kr_bonus_exact_reads_only_one_good_bonus_receipt_per_row():
    t = kr_code()
    good = bonus_rc(t)
    ex = lambda rows: V.kr_bonus_exact({"splitsKr": {"rows": rows}})                 # noqa: E731
    assert ex([good]) == {(t, D): R_ODD}
    assert ex([good, list(good)]) == {} and ex([split_rc(t)]) == {} and ex([bonus_rc(t, tau=0.2)]) == {} and ex([bonus_rc("MSFT")]) == {}
    assert ex([good, split_rc(t, d="2026-10-02")]) == {(t, D): R_ODD}             # 다른 줄의 영수증은 상관없어요
    assert V.kr_bonus_exact({}) == {} and V.kr_bonus_exact(None) == {} and V.kr_bonus_exact({"splitsKr": {"rows": [None, 5, "x", []]}}) == {}


# ── 2. #211 과 함께 ─────────────────────────────────────────────────────────────────────────────────────────

def test_211_gate_reads_a_new_bonus_row_by_the_bonus_rule():
    """관문 kr_split_new_bad (#211 · 필수 종목이거나 6종목 넘으면 실패): 오늘 새 무상증자 줄은 무상증자 영수증의 세 확인으로 — 맞으면 걸리지 않고,
    틀리거나 없거나 배율이 다르면 걸려요 (분할 규칙으로 보던 때는 맞는 줄도 모두 걸렸어요)."""
    t = kr_code()
    nb = lambda rows, r=R_ODD: V.kr_split_new_bad({"splitsKr": {"new": [[t, D, r]], "rows": rows}})    # noqa: E731
    good = bonus_rc(t)
    assert nb([good]) == []
    assert not (good[6]["dl"] == D)                                                  # 분할 규칙이면 dl ≠ 줄의 날짜라 틀렸을 거예요
    for bad in ([bonus_rc(t, px=1.7)], [], [bonus_rc(t, tau=0.244)], [bonus_rc(t, rule="split")]):
        assert nb(bad) == [f"{t} {D}"], bad
    assert nb([good], r=1.66166) == [f"{t} {D}"]
    # 관문 '분할 검사로 비운 종목' 줄 (#211 그대로): 틀린 영수증의 새 무상증자 줄이 파일에 실렸으면 큰 경고 · 맞으면 그 경고가 없어요. 파이프라인이
    # 그 줄을 싣지 않고 필수 종목을 비우지 못한 날 (splitBlank 에 rc) 은 발행을 막아요 (Jack 답 4 의 둘 · 이 PR 은 그 규칙을 바꾸지 않아요).
    # 2026-12-07 (Jack 답 5: "A number left behind, a bad row or a broken record: … stops only above 5 in one run or for a must-have."): 틀린 영수증의
    # 새 줄이 필수 종목 (000660) 으로 파일에 남았으면 그 줄도 발행을 막아요 (예전: 경고만)
    must = "000660"
    assert must in V.KR_SPLIT_MUST
    bad_say = f"!! 세 확인이 맞지 않는 새 줄이 실렸어요 1: {must} {D}"
    for rc, bad in ((bonus_rc(must, r=1.5), False), (bonus_rc(must, r=1.5, px=1.6), True)):
        cur, prev, final = K.gate_pair(new_kr=(("005930", "2018-05-04", 50.0), (must, D, 1.5)))
        info = cur["data"]["splitsKr"]
        info["rows"] = [x for x in info["rows"] if x[0] != must] + [rc]
        info["new"] = [[must, D, 1.5]]
        info["bonus"] = {"on": True, "rec": [], "held": [], "out": [], "fail": []}
        cur["data"][V.KR_SPLIT_BLANK_REC] = F.kr_split_blank_rec([], [])
        rep = T196.check(cur, prev, final)
        row = T196.row(rep, V.KR_SPLIT_BLANK_ROW)
        if bad:
            assert [r[0] for r in rep.failed] == [V.KR_SPLIT_BLANK_ROW] and bad_say in row[1] and f"필수 종목 1: {must}" in row[1], (bad, row)
        else:
            assert not rep.failed and bad_say not in row[1], (bad, row)
    cur, prev, final = K.gate_pair()
    info = cur["data"]["splitsKr"]
    info.update(nofile=[[must, D, 1.5, "rc"]], nofileN=1, bonus={"on": True, "rec": [], "held": [], "out": [], "fail": []})
    cur["data"][V.KR_SPLIT_BLANK_REC] = F.kr_split_blank_rec([[must, D]], [])
    rep = T196.check(cur, prev, final)
    assert T196.row(rep, V.KR_SPLIT_BLANK_ROW)[3] == "FAIL" and f"필수 종목 1: {must}" in T196.row(rep, V.KR_SPLIT_BLANK_ROW)[1], rep.table()


def drift_bonus_px(monkeypatch, by=1.03):
    """파이프라인의 무상증자 세 확인 (kr_bonus_checks) 이 관문과 어긋난 날: 영수증의 기준가 비를 by 배로 (관문은 m ± 1%)."""
    real = F.kr_bonus_checks

    def drifted(ev, c):
        ok, bad = real(ev, c)
        return ({**ok, "px": round(ok["px"] * by, 6)}, None) if ok else (ok, bad)
    monkeypatch.setattr(F, "kr_bonus_checks", drifted)


def refuse_bonus_at_the_recheck(monkeypatch):
    """#211 의 마지막 다시 보기 (kr_split_rc_pass · _kr_splits_fields) 만 무상증자 영수증을 거절하는 날 (무상증자 루프의 kr_bonus_rc_pass 는 그대로 —
    지금은 둘이 같은 선이라 이 길은 지키는 길이에요 · #205 리뷰 S1)."""
    real = F.kr_split_rc_pass
    monkeypatch.setattr(F, "kr_split_rc_pass", lambda x: False if len(x) >= 4 and x[3] == "bonus" else real(x))


def test_211_pipeline_publishes_good_bonus_rows_holds_a_drifted_one_and_blanks_one_the_recheck_refuses(monkeypatch):
    """파이프라인: 맞는 무상증자 줄은 그대로 실려요 (rc 없음 · 비움 없음). #205 리뷰 N1: 싣는 영수증이 관문의 세 확인과 맞지 않으면 (여기서는 기준가 비가
    3% 어긋남) 무상증자 루프가 'rc' 로 싣지 않고 크게 남겨요 — 줄 · nofile · 비움 없이 (관문이 거절할 줄은 새 줄이 되지 않아요 · 다른 '싣지 않음' 과 같아요).
    그래도 #211 의 마지막 다시 보기가 무상증자 줄을 거절하면 (지키는 길) 예전처럼 싣지 않고 nofile (부호 rc · 날짜 = 권리락 날) → mark_split_nofile 이 그
    종목을 비워요 · _rc 로 splitBlank 에 · splitsKr.bonus 에도 'rc' 로 (리뷰 S1 · new 에 남지 않아요)."""
    log = B.Log(monkeypatch)
    assert F.KR_BONUS_ROWS_ON is True
    seeds = [B.seed_of("183300", "2026-05-26"), B.seed_of("196170", "2026-08-05")]
    rows, info = B._fields(B.real_dart("183300", "196170"), seeds)
    assert rows == [["183300", "2026-05-26", 2.0], ["196170", "2026-08-05", 1.3]] and info["nofile"] == [] and info["_rc"] == []
    with monkeypatch.context() as mp:
        drift_bonus_px(mp)
        rows, info = B._fields(B.real_dart("183300", "196170"), seeds)
    b = info["bonus"]
    assert rows == [] and info["new"] == [] and info["rows"] == [] and info["nofile"] == [] and info["_rc"] == [] and info["runNew"] == []
    assert sorted(b["held"]) == [["183300", "2026-05-26", 2.0, "rc"], ["196170", "2026-08-05", 1.3, "rc"]] and b["new"] == [] and b["heldN"] == 2
    assert len(b["rec"]) == 2 and not any(V.kr_bonus_receipt_ok(x) for x in b["rec"]) and b["pend"] == []       # 시드는 시드가 다시 줘요
    assert log.has("!! 한국 무상증자 — 세 확인은 맞았는데 싣는 영수증", "관문의 세 확인과 맞지 않아 싣지 않은 것 2", "196170")
    assert not log.has("세 확인이 관문의 확인과 맞지 않아 싣지 않은 새 줄")
    rep = B.Rep()
    V.check_kr_splits(rep, {"splits": rows, "splitsKr": info}, B.TODAY)
    row = [x for x in rep.rows if x[0] == V.KR_SPLITS_ROW][0]
    assert row[1] is True and row[2] is True and "세 확인이 없거나 맞지 않는 무상증자 영수증 2" in row[3] and "rc 2" in row[3], row
    # 지키는 길: #211 의 다시 보기가 거절하면 그 종목을 비워요 (예전 그대로)
    refuse_bonus_at_the_recheck(monkeypatch)
    rows, info = B._fields(B.real_dart("183300", "196170"), seeds)
    b = info["bonus"]
    assert rows == [] and info["new"] == [] and info["rows"] == []
    assert info["nofile"] == [["196170", "2026-08-05", 1.3, "rc"], ["183300", "2026-05-26", 2.0, "rc"]]
    assert sorted(info["_rc"]) == [["183300", "2026-05-26"], ["196170", "2026-08-05"]]
    assert ["196170", "2026-08-05", "rc"] in info["out"] and ["183300", "2026-05-26", "rc"] in info["out"]
    assert b["new"] == [] and sorted(b["held"]) == [["183300", "2026-05-26", 2.0, "rc"], ["196170", "2026-08-05", 1.3, "rc"]] and len(b["rec"]) == 2
    assert log.has("!! 한국 주식 분할 — 세 확인이 관문의 확인과 맞지 않아 싣지 않은 새 줄 2", "196170")
    stocks = [{"t": t, "cls": "kr", **{k: 1.0 for k in V.PX_BAD_DATA}} for t in ("183300", "196170", "005930")]
    F.mark_split_nofile(stocks, info["nofile"], {})
    by = {s["t"]: s for s in stocks}
    assert by["196170"]["spNo"] == "2026-08-05" and by["183300"]["spNo"] == "2026-05-26" and "spNo" not in by["005930"]
    assert all(k not in by["196170"] for k in V.PX_BAD_ALWAYS)
    assert F.kr_split_blank_rec(info["_rc"], [])["rows"] == [["183300", "rc", "2026-05-26"], ["196170", "rc", "2026-08-05"]]


def test_all_fifteen_real_filings_with_the_switch_on():
    """2026-11-28 에 받은 진짜 공시 15건 (14종목): 줄 14 (깨끗한 13 + 폰드그룹 ×1.780175 · Jack 답 3) · 대한제강 ×1.6616554 는 'tau' (자기주식 몫 24.4%
    · 사람이 봐요 · 답 3 의 예였지만 자동으로는 싣지 않아요) · rc 없음 · 비움 없음 · 관문의 세 줄 (새 줄 · 실패 줄의 정확한 배율 · 영수증 경고) 이 모두 받아요."""
    codes = sorted({c for c, d, r in B.REAL_EVENTS})
    rows, info = B._fields(B.real_dart(*codes), [B.seed_of(c, d) for c, d, r in B.REAL_EVENTS])
    want = sorted([c, d, r] for c, d, r in B.REAL_EVENTS if c != "084010")
    assert rows == want and len(rows) == 14 and info["new"] == rows
    assert info["bonus"]["held"] == [["084010", "2026-01-05", 1.6616554, "tau"]]
    assert info["nofile"] == [] and info["_rc"] == [] and info["bonus"]["out"] == [] and info["bonus"]["fail"] == []
    assert V.kr_split_new_bad({"splitsKr": info}) == []
    exact = V.kr_bonus_exact({"splitsKr": info})
    assert exact == {(c, d): r for c, d, r in rows}
    odd = [x for x in rows if not V.simple_ratio(x[2])]
    assert odd == [["472850", "2026-01-02", 1.780175]]                               # 답 3 이 받는 것은 이 줄 (13 줄은 깨끗한 분수)
    for x in rows:
        assert V.simple_ratio(x[2]) or V.same_ratio(exact.get((x[0], x[1])), x[2]), x
    rep = B.Rep()
    V.check_kr_splits(rep, {"splits": rows, "splitsKr": info}, B.TODAY)
    row = [x for x in rep.rows if x[0] == V.KR_SPLITS_ROW][0]
    assert row[1] is True and "세 확인이 없거나 맞지 않는" not in row[3] and "스위치가 꺼졌는데" not in row[3], row


def _rand_bonus(rnd):
    t, d = "123450", "2026-10-01"
    x = rnd.choice([1.0, 0.3, 0.5, 0.2, 2.0, 0.6616554, 0.780175, 0.1, 0.05, 1.5])
    r = 1 + x if rnd.random() > 0.05 else rnd.choice([x, 1 + x + 1e-3, 1 + x + 1e-7, None, "2", True, float("nan"), float("inf"), -2.0])
    pick = lambda good, bad: rnd.choice(good) if rnd.random() < 0.8 else rnd.choice(bad)          # noqa: E731  (맞는 값이 많게 · 선 가까이도)
    tau = pick([0.0, 0.0002, 0.01, 0.049, 0.05], [0.0501, 0.244, -1e-6, -2e-5, -0.5, -1.5, 0.99])
    m = round(1 + x * (1 - tau), 6)
    jit = lambda: m * (1 + (rnd.uniform(-0.0099, 0.0099) if rnd.random() < 0.85 else rnd.choice([-1, 1]) * rnd.uniform(0.0099, 0.02)))   # noqa: E731
    base = dt.date(2026, 10, 1)
    dr = base + dt.timedelta(days=pick([1, 3, 14, 15], [0, 16, -1]))
    dl = dr + dt.timedelta(days=pick([0, 1, 20, 100, 105], [106, 130, -1]))
    c = {"rule": "bonus" if rnd.random() > 0.05 else rnd.choice(["split", "x", None]), "dx": d if rnd.random() > 0.05 else rnd.choice(["2026-10-02", None, 5]),
         "dl": dl.isoformat(), "dr": dr.isoformat(), "x": x, "m": m, "tau": tau, "px": jit(), "shr": jit()}
    junk = [None, "1.5", True, False, float("nan"), float("inf"), 0, -1.3, "2026-10-22"]
    if rnd.random() < 0.08:
        c[rnd.choice(["x", "m", "px", "shr"])] = rnd.choice(junk)
    if rnd.random() < 0.05:
        c[rnd.choice(["dl", "dr", "dx"])] = rnd.choice(["2026-02-30", "2026-1-5", 20261022, None])
    if rnd.random() < 0.05:
        c.pop(rnd.choice(list(c)))
    kind = "bonus" if rnd.random() > 0.03 else rnd.choice(["split", "Bonus"])
    how = "fric" if rnd.random() > 0.5 else ("pifric" if rnd.random() > 0.05 else "doc")
    tail = [c] if rnd.random() > 0.03 else rnd.choice([[None], ["x"], [[]], [c, 1], []])
    return [t, d, r, kind, "20260915000001", how] + tail


def test_the_pipelines_bonus_receipt_check_agrees_with_the_gates_on_many_receipts():
    """kr_bonus_rc_pass (파이프라인) = kr_bonus_receipt_ok (관문) · kr_split_rc_pass = kr_split_receipt_ok 가 무상증자 영수증에서도 (같은 수 · 코드는 따로)."""
    assert F.KR_BONUS_TREASURY_MAX == V.KR_BONUS_RC_TAU_AUTO and F.SHARE_SAME == V.KR_BONUS_RC_MOVE == 0.10
    assert F.KR_BONUS_RC_LIST_SPAN == V.KR_BONUS_RC_LIST_SPAN == 120 and F.KR_BONUS_RC_HOLIDAY_DAYS == V.KR_BONUS_RC_HOLIDAY_DAYS == 15
    assert F.KR_BONUS_RC_PX_TOL == V.KR_BONUS_RC_PX_TOL == 0.01 and F.KR_BONUS_RC_SHR_TOL == V.KR_BONUS_RC_SHR_TOL == 0.01
    rnd = random.Random(20261203)
    seen = {True: 0, False: 0}
    for _ in range(20000):
        x = _rand_bonus(rnd)
        want = V.kr_bonus_receipt_ok(x)
        assert F.kr_bonus_rc_pass(x) == want, x
        assert F.kr_split_rc_pass(x) == V.kr_split_receipt_ok(x), x
        if x[3] == "bonus":
            assert V.kr_split_receipt_ok(x) == want, x
        seen[want] += 1
    assert min(seen.values()) > 2000, seen
    for tm in (1.0, 0.05):
        x = bonus_rc("123450", tau=0.244)
        assert F.kr_bonus_rc_pass(x, tau_max=tm) == V.kr_bonus_receipt_ok(x, tau_max=tm) == (tm == 1.0)


# ── 3 · 4. 앱: 기록 시트의 줄 · 주식 수 (Node) ─────────────────────────────────────────────────────────────────
NODE = shutil.which("node")
ESBUILD = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
MODS = (("S", "src/v2/splitline.js"), ("L", "src/v2/lots.js"), ("H", "src/v2/held.js"), ("Rc", "src/v2/records.js"))
_B = {}
need_node = pytest.mark.skipif(NODE is None or not os.path.exists(ESBUILD), reason="node · esbuild 가 없어요")


def node(body, data):
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-krbonus-on-")
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            for name, mod in MODS:
                f.write(f"export * as {name} from {json.dumps(os.path.join(ROOT, mod))};\n")
        r = subprocess.run([ESBUILD, entry, "--bundle", "--format=esm", "--platform=node", f"--outfile={tmp}/m.mjs", "--log-level=error", "--loader:.js=jsx",
                            "--charset=utf8", "--external:react", "--external:react-dom"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        _B["p"] = tmp
    code = ("import { S, L, H, Rc } from './m.mjs';\nconsole.warn = () => {}; console.info = () => {};\n"
            f"const data = {json.dumps(data, ensure_ascii=False)};\nlet out;\n" + body + "\nprocess.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=_B["p"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B["p"], ignore_errors=True)


def fill(tpl, **kw):
    for k, v in kw.items():
        tpl = tpl.replace("{" + k + "}", v)
    return tpl


@need_node
def test_record_line_is_jacks_words_for_a_bonus_row_and_the_split_line_otherwise():
    """기록 시트의 줄 (splitline.js splitLine): 무상증자 줄 (splitsKr.rows 의 영수증 bonus · 같은 종목 · 날짜 · 배율) 은 답 8 의 줄 그대로 · {x} = r − 1
    (줄의 수 그대로 · 2026-12-14 전에는 소수 둘째 자리까지 · tests/test_v2_ratio_text.py) · {date} 는 rec.split 의 {date} 와 같은 꼴 (올해는 'M월 D일', 다른 해는 'Y년 M월 D일'). 분할 · 병합 줄은 그대로. 영수증이 분할이거나
    없거나 배율 · 날짜가 다르면 분할 줄 (무상증자라고 말하지 않아요)."""
    data = {"splits": [], "splitsKr": {"rows": [
        bonus_rc("196170", "2026-08-05", 1.3), bonus_rc("183300", "2026-05-26", 2.0), bonus_rc("472850", "2026-01-02", 1.780175),
        bonus_rc("084010", "2026-01-05", R_ODD), bonus_rc("462350", "2025-11-20", 1.5), split_rc("000660", "2026-10-20", 2.0),
        bonus_rc("000500", "2026-06-30", 1.8)]}}
    got = node("""
      const bonus = S.bonusRows(data);
      const L_ = (t, date, r) => S.splitLine({ date, r }, t, bonus, '2026-12-03');
      out = { line: L_('196170', '2026-08-05', 1.3), two: L_('183300', '2026-05-26', 2), pond: L_('472850', '2026-01-02', 1.780175),
              odd: L_('084010', '2026-01-05', 1.6616554), lastYear: L_('462350', '2025-11-20', 1.5),
              split: L_('000660', '2026-10-20', 2), merge: L_('000660', '2026-10-20', 0.2), noRc: L_('005930', '2026-08-05', 1.3),
              otherR: L_('000500', '2026-06-30', 1.5), otherDay: L_('196170', '2026-08-06', 1.3), otherT: L_('196171', '2026-08-05', 1.3),
              n: bonus.length, none: S.bonusRows(null).length, bad: S.bonusRows({ splitsKr: { rows: [null, 5, ['1', '2026-01-01', 0.5, 'bonus'], ['1', 'x', 2, 'bonus']] } }).length };
    """, data)
    from_copy = open(os.path.join(ROOT, "src", "copy", "v2.js"), encoding="utf-8").read()
    assert f'bonus: "{LINE}",' in from_copy
    assert got["line"] == "8월 5일 무상증자로 1주당 0.3주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요." == fill(LINE, date="8월 5일", x="0.3")
    assert got["two"] == fill(LINE, date="5월 26일", x="1")
    assert got["pond"] == fill(LINE, date="1월 2일", x="0.780175") and got["odd"] == fill(LINE, date="1월 5일", x="0.6616554")
    assert got["lastYear"] == fill(LINE, date="2025년 11월 20일", x="0.5")
    split = "{date}에 주식 1주가 {r}주로 나뉘었어요. 그 전 기록은 나뉜 기준으로 맞춰 계산했어요."
    merge = "{date}에 주식 {r}주가 1주로 합쳐졌어요. 그 전 기록은 합친 기준으로 맞춰 계산했어요."
    assert got["split"] == fill(split, date="10월 20일", r="2") and got["merge"] == fill(merge, date="10월 20일", r="5")
    assert got["noRc"] == fill(split, date="8월 5일", r="1.3") and got["otherR"] == fill(split, date="6월 30일", r="1.5")
    assert got["otherDay"] == fill(split, date="8월 6일", r="1.3") and got["otherT"] == fill(split, date="8월 5일", r="1.3")
    assert got["n"] == 6 and got["none"] == 0 and got["bad"] == 0
    for k in ("line", "two", "pond", "odd", "lastYear"):
        assert "나뉘었어요" not in got[k] and "합쳐졌어요" not in got[k]


@need_node
def test_pipeline_rows_to_the_app_shares_and_lines_end_to_end():
    """진짜 공시 15건 → 파이프라인 (스위치 켬) 의 splits · splitsKr → 앱: 줄마다 답 8 의 줄 · 알테오젠 196170 (×1.3 · 권리락 08-05) 100주를 08-04 에 샀으면
    130주 (넣은 돈 3,900만원 그대로) · 08-05 · 그 뒤는 100주 · 폰드그룹 472850 (×1.780175) 7주 → 12.4612주 (1/10,000주) · 그 몫을 팔 수 있어요."""
    codes = sorted({c for c, d, r in B.REAL_EVENTS})
    rows, info = B._fields(B.real_dart(*codes), [B.seed_of(c, d) for c, d, r in B.REAL_EVENTS])
    data = {"splits": rows, "splitsKr": info}
    got = node("""
      const bonus = S.bonusRows(data);
      const list = L.dataSplits(data).list;
      const lines = list.map((s) => [s.t, s.date, S.splitLine(s, s.t, bonus, '2026-12-03')]);
      const band = (t) => [{ id: 'band', kind: 'band', check: 'checked', target: t, bands: [0.75 * t, 1.25 * t, 1.4 * t] }];
      const deckOf = (t, purchases) => ({ id: 'd', name: 'p', createdAt: '2024-01-02', planFx: 1300,
        holdings: [{ t, nk: t, cls: 'kr', target: 1, rules: band(1) }], purchases, sales: [] });
      const view = (d) => L.withDataSplits({ v: 2, decks: [d] }, list, '2026-12-03').decks[0];
      const buy = (t, date, qty, price) => ({ id: 'p' + date.replace(/-/g, ''), t, date, qty, price, ccy: 'KRW' });
      const q = (t, date, n, px) => H.heldQty(view(deckOf(t, [buy(t, date, n, px)]))).get(t);
      const won = (t, date, n, px) => Math.round(L.ledger(view(deckOf(t, [buy(t, date, n, px)])), t).putIn.won);
      const p7 = view(deckOf('472850', [buy('472850', '2025-12-30', 7, 20000)]));
      const r = (x) => (x.ok ? { ok: true, qty: x.rec.qty } : { ok: false });
      out = { lines, n: list.length,
              before: q('196170', '2026-08-04', 100, 390000), on: q('196170', '2026-08-05', 100, 390000), after: q('196170', '2026-09-01', 100, 390000),
              wonBefore: won('196170', '2026-08-04', 100, 390000), wonOn: won('196170', '2026-08-05', 100, 390000),
              pond: H.heldQty(p7).get('472850'), pondWon: Math.round(L.ledger(p7, '472850').putIn.won),
              pondFrac: Rc.fracSaleOk(p7, '472850', '2026-12-02'),
              pondSellAll: r(Rc.checkSale(p7, '472850', { qty: '12.4612', price: '11000', date: '2026-12-02' }, { t: '472850', cls: 'kr', price: 11000 }, { today: '2026-12-03' })),
              pondSellMore: r(Rc.checkSale(p7, '472850', { qty: '12.4613', price: '11000', date: '2026-12-02' }, { t: '472850', cls: 'kr', price: 11000 }, { today: '2026-12-03' })) };
    """, data)
    assert got["n"] == 14
    by = {(t, d): s for t, d, s in got["lines"]}
    assert len(by) == 14 and all("무상증자로 1주당" in s and "나뉘었어요" not in s for s in by.values()), got["lines"]
    assert by[("196170", "2026-08-05")] == fill(LINE, date="8월 5일", x="0.3")
    assert by[("472850", "2026-01-02")] == fill(LINE, date="1월 2일", x="0.780175")      # 줄의 수 그대로 (2026-12-14 전: "0.78")
    assert by[("480370", "2026-02-27")] == fill(LINE, date="2월 27일", x="2")
    assert by[("086280", "2024-07-12")] == fill(LINE, date="2024년 7월 12일", x="1")
    assert got["before"] == 130 and got["on"] == 100 and got["after"] == 100
    assert got["wonBefore"] == got["wonOn"] == 39000000                               # 넣은 돈 그대로
    # #269 (무상증자 in whole new shares, Jack 12-16 저녁 답 1): this view is built from L.dataSplits(data).list, rows without the bonus mark,
    # which is no longer the app's path. The app marks 무상증자 rows (lots.dataSdivs) and reads 폰드그룹 7주 as 12주 with a 12.4612 sale refused:
    # tests/test_kr_bonus_whole.py test_pond_group_through_the_app_path_reads_12_and_refuses_the_part. The lines below check the unmarked path only.
    assert got["pond"] == 12.4612 and got["pondWon"] == 140000 and got["pondFrac"] is True
    assert got["pondSellAll"] == {"ok": True, "qty": 12.4612} and got["pondSellMore"] == {"ok": False}


# ── 5. fresh-eyes 리뷰 (2026-12-04 · 막는 것 없음) 뒤에 더한 시험: S1 · N1 · N2 · N3 ──────────────────────────────────────────────────
A196, D196 = "196170", "2026-08-05"


def krx_cand():
    """알테오젠 196170 의 무상증자 (×1.3 · 권리락 08-05) 를 오늘 목록 파일에서 찾은 후보로 (src krx · 시드가 아니라서 이어 두는 쪽)."""
    return {**B.seed_of(A196, D196), "src": "krx"}


def run_day(client, cands, prev=None):
    rows, info = F.kr_splits_fields(prev, B.kr_rows(A196), cands, client, B.TODAY, seed=[], px_date="2026-11-27", bseed=[])
    return rows, info


def next_prev(rows, info):
    """오늘 발행본 → 다음 실행의 지난 발행본 (main 이 _rc 를 꺼내요)."""
    info = {k: v for k, v in info.items() if k != "_rc"}
    return json.loads(json.dumps({"splits": rows, "splitsKr": info}))


@pytest.mark.parametrize("path", ["n1_drift", "s1_recheck"])
def test_s1_a_market_candidate_that_is_refused_is_asked_again_the_next_run(monkeypatch, path):
    """리뷰 S1 (리뷰어의 재현): 목록 파일에서 찾은 196170 (src krx) 의 영수증이 관문의 세 확인과 맞지 않은 날 — n1_drift: 파이프라인의 기준가 비가 3% 어긋남
    (이제 무상증자 루프가 'rc' 로 잡아요 · N1) · s1_recheck: #211 의 마지막 다시 보기만 거절 (지키는 길). 어느 쪽이든 그 후보는 무상증자 대기열
    (splitsKr.bonus.pend · 아홉 칸) 에 남고 splitsKr.bonus.new 에는 없어요 (분할의 pend 에는 들지 않아요 · 줄 모양이 달라요). 다음 날 어긋남이 풀리면 그
    줄이 실려요 (예전에는 nofile 만 남고 대기열이 비어 다시 묻지 않았어요)."""
    c = krx_cand()
    cl = B.real_dart(A196)
    with monkeypatch.context() as mp:
        drift_bonus_px(mp) if path == "n1_drift" else refuse_bonus_at_the_recheck(mp)
        rows, info = run_day(cl, [c])
    b = info["bonus"]
    assert rows == [] and info["new"] == [] and b["new"] == [] and info["pend"] == []
    assert b["held"] == [[A196, D196, 1.3, "rc"]] and b["heldN"] == 1 and len(b["rec"]) == 1
    assert b["pend"] == [F.kr_bonus_row_of(c)]
    if path == "n1_drift":
        assert info["nofile"] == [] and info["_rc"] == []                              # 줄이 된 적이 없어요 (비우지 않아요 · 다른 '싣지 않음' 과 같아요)
    else:
        assert info["nofile"] == [[A196, D196, 1.3, "rc"]] and info["_rc"] == [[A196, D196]]     # 실린 뒤 거절 → 예전처럼 비워요 (안전한 쪽)
    rows2, info2 = run_day(cl, [], prev=next_prev(rows, info))                          # 다음 날: 목록 파일에는 이제 없어요 (대기열에서만)
    assert rows2 == [[A196, D196, 1.3]] and info2["new"] == rows2 and info2["bonus"]["new"] == rows2
    assert info2["nofile"] == [] and info2["bonus"]["pend"] == [] and info2["bonus"]["held"] == []
    assert V.kr_bonus_exact({"splitsKr": info2}) == {(A196, D196): 1.3}


def edge_case(name):
    """#205 리뷰 N1 의 세 가장자리 (공시의 수 · 그날 시세 모두 정수 가격 · 주식 수): 반올림 전의 수로는 세 확인을 지나지만 영수증의 6자리 수로는 관문이 거절해요.
    → (판정 · 시세 후보 · r). tau: x 0.5000001 · τ 정확히 5% (m 1.475000095 → 1.475 · 관문의 τ 5.00002%) · m: x 0.01501 · m 1.0150001 → 1.015 (관문 m > 1.015 —
    2026-12-13 Jack 답 12b: DART 접수번호가 있는 영수증의 선이 10% 에서 1.5% 로 내려가 이 가장자리도 그 선으로 옮겼어요 · 예전 x 0.10001 · m 1.1000001 → 1.1 ·
    후보는 그 공시의 접수번호 sm 으로 1.5% 시세 규칙) · px: x 0.3000005 · m 1.3000004 → 1.3 · 기준가 비 1.313 (반올림 전 0.99996% · 뒤 1.00000%+)."""
    b = 1e7
    x, xp, m, close = {"tau": (0.5000001, 7, 1 + 0.95 * 0.5000001, 147500.0), "m": (0.01501, 5, 1.0150001, 101510.0),
                       "px": (0.3000005, 7, 1.3000004, 131300.0)}[name]
    s = B.seed_of(A196, D196)
    r = round(1 + x, 7)
    ev = {"v": "ok", "k": "bonus", "src": "fric", "rc": "20260720000129", "x": x, "xp": xp, "r": r, "n": b * (m - 1), "b": b, "dr": "2026-08-06", "dl": s["dl"]}
    sb = float(round(b * (close / 100000.0 if name == "m" else m)))
    c = F._kr_bonus_cand(A196, D196, close, 100000.0, s["dl"], b, sb, s["n1"], s["n2"], "krx", sm=ev["rc"] if name == "m" else None)
    assert c, name
    return ev, c, r


@pytest.mark.parametrize("name", ["tau", "m", "px"])
def test_n1_the_pipeline_judges_the_rounded_receipt_it_publishes(monkeypatch, name):
    """리뷰 N1: 세 확인 (kr_bonus_checks) 은 반올림 전의 m · τ · 기준가 비 · 주식 수 비로 보지만 영수증은 6자리로 반올림해 실어요 — 가장자리에서는 관문이
    거절할 영수증이 생겨요. 이제 파이프라인은 싣는 영수증 그대로 kr_bonus_rc_pass (= 관문 kr_bonus_receipt_ok) 로 보고, 맞지 않으면 'rc' 로 싣지 않아요
    (크게 · 숫자와 함께 · 시드가 아닌 후보는 이어 둬요) — 실렸다가 거절돼 그 종목을 비우는 일이 없어요 (예전: 싣고 → #211 이 거절 → nofile rc)."""
    log = B.Log(monkeypatch)
    ev, c, r = edge_case(name)
    chk, bad = F.kr_bonus_checks(ev, c)
    assert bad is None and chk is not None, name                                         # 반올림 전의 수로는 지나요
    rec = [A196, D196, r, "bonus", "20260720000129", "fric", chk]
    assert not F.kr_bonus_rc_pass(rec) and not V.kr_bonus_receipt_ok(rec), (name, chk)      # 싣는 수로는 관문이 거절해요
    cl = B.FakeDart()
    cl.entries[f"{B.CORP[A196]}|{F.KR_BONUS_TAG}|{D196}"] = {"st": "000", "at": B.TODAY.isoformat(), "d": ev}   # 보관본의 판정 (DART 호출 없이)
    rows, info = run_day(cl, [c])
    b = info["bonus"]
    assert cl.calls == [] and rows == [] and info["new"] == [] and info["rows"] == [] and info["nofile"] == [] and info["_rc"] == []
    assert b["held"] == [[A196, D196, r, "rc"]] and b["rec"] == [rec] and b["new"] == [] and b["pend"] == [F.kr_bonus_row_of(c)]
    assert log.has("!! 한국 무상증자 — 세 확인은 맞았는데 싣는 영수증", "관문의 세 확인과 맞지 않아 싣지 않은 것 1", A196, "20260720000129")
    assert log.has("!! 한국 무상증자: 확인 1 (새 줄 0 · 싣지 않음 1: 싣는 영수증이 관문의 세 확인과 맞지 않아 싣지 않아요 1)")
    assert not log.has("세 확인이 관문의 확인과 맞지 않아 싣지 않은 새 줄")
    # 같은 수가 반올림 뒤에도 선 안이면 (가장자리에서 조금 안쪽) 그대로 실려요 — 잡는 것은 관문이 거절할 영수증뿐
    ok_ev = dict(ev, n=ev["b"] * (round(ev["n"] / ev["b"], 6) + (1e-6 if name != "px" else 0)))
    if name == "px":
        c = {**c, "close": 131200.0}
    chk2, _ = F.kr_bonus_checks(ok_ev, c)
    assert chk2 and F.kr_bonus_rc_pass([A196, D196, r, "bonus", "20260720000129", "fric", chk2]), (name, chk2)
    cl.entries[f"{B.CORP[A196]}|{F.KR_BONUS_TAG}|{D196}"]["d"] = ok_ev
    rows, info = run_day(cl, [c])
    assert rows == [[A196, D196, r]] and info["bonus"]["held"] == [] and info["bonus"]["new"] == rows, (name, chk2)


def test_n1_the_people_first_order_keeps_rc_and_dup_in_the_thirty():
    """'rc' · 'dup' 도 사람이 볼 것이라 data.json 의 held · rec 30줄에서 먼저예요 ('tau' 와 같이)."""
    held = [[f"{i:06d}", f"2026-{2 + i % 9:02d}-{1 + i % 27:02d}", 2.0, "off"] for i in range(40)]
    held += [["000001", "2020-01-02", 1.5, "rc"], ["000002", "2020-01-03", 1.5, "dup"], ["084010", "2026-01-05", 1.6616554, "tau"]]
    kept = F._kr_people_first(held, held)
    assert len(kept) == F.KR_SPLIT_KEEP and {x[3] for x in kept[:3]} == {"tau", "rc", "dup"}
    # 2026-12-14 (#243 리뷰 S3 · 12c): 'sdiv' (실린 주식배당의 배당락 ~ 상장 사이라 싣지 않음 · 사람이 볼 것) 가 더해졌어요 — 싣지 않는 까닭이 하나 늘었을 뿐
    # (받는 것은 그대로 · tests/test_kr_sdiv.py 가 그 길을 봐요)
    assert set(F.KR_BONUS_HELD_WHY) == {"off", "tau", "frac", "rc", "dup", "sdiv"} and F.KR_BONUS_PEOPLE == ("tau", "rc", "dup", "sdiv")


def test_n3_a_bonus_row_on_a_split_rows_day_never_replaces_the_split_receipt(monkeypatch):
    """리뷰 N3: 무상증자 영수증은 실제로 더한 무상증자 줄의 것만 더해요 (예전: b_new 로 걸러, 같은 종목 · 같은 날의 분할 줄이 있으면 그 줄의 영수증을
    무상증자 영수증이 덮었어요 → #211 의 다시 보기가 맞는 분할 줄을 거절하고 그 종목을 비웠어요). 이제 분할 줄과 그 영수증은 그대로 · 무상증자 줄은
    splitsKr.bonus 에 'dup' 으로 (new 에 없음 · 크게)."""
    log = B.Log(monkeypatch)
    cl = B.real_dart("183300")
    cl.meta["corpMap"]["131090"] = "00402110"
    cl.entries["00402110|krsplit|v2|2025-05-20"] = K.ok_verdict(0.2, "20250310901128", "merge", "2025-05-20")   # 5:1 병합 (보관본의 판정 · 호출 없이)
    real = F._kr_bonus_fields

    def clash(*a, **k):                    # 무상증자 줄이 131090 의 병합 줄과 같은 종목 · 같은 날이 된 날 (줄 · 영수증 · 후보 모두 옮겨요)
        out = real(*a, **k)
        mv = lambda x: ["131090", "2025-05-20"] + list(x[2:])        # noqa: E731
        new, recs = [mv(x) for x in out[1]], [mv(x) for x in out[2]]
        rest = tuple({("131090", "2025-05-20"): v for v in out[4].values()} for _ in out[4:5])
        return (out[0], new, recs, {**out[3], "new": sorted(new)}) + rest
    monkeypatch.setattr(F, "_kr_bonus_fields", clash)
    kr = B.kr_rows("131090", "183300")
    krx = {**B.seed_of("183300", "2026-05-26"), "src": "krx"}                           # 목록 파일에서 찾은 후보 (시드라면 어차피 잇지 않아요)
    rows, info = F.kr_splits_fields(None, kr, [krx], cl, B.TODAY, seed=[K.cand("131090")], px_date="2026-11-27", bseed=[])
    b = info["bonus"]
    assert rows == [["131090", "2025-05-20", 0.2]] and info["new"] == rows and info["nofile"] == [] and info["_rc"] == []
    assert [x[3] for x in info["rows"]] == ["merge"] and info["rows"][0][:3] == ["131090", "2025-05-20", 0.2]
    assert b["new"] == [] and b["held"] == [["131090", "2025-05-20", 2.0, "dup"]] and b["heldN"] == 1 and [x[3] for x in b["rec"]] == ["bonus"]
    assert b["pend"] == []                                                                  # 같은 날의 줄이 실려 있어 다시 묻지 않아요 (사람이 봐요)
    assert log.has("!! 한국 무상증자 — 같은 종목 · 같은 날의 분할 줄이 있어 싣지 않은 무상증자 1", "131090")
    assert V.kr_split_new_bad({"splitsKr": info}) == []


def test_n2_when_the_carry_also_stops_the_published_bonus_receipts_still_go_out(monkeypatch):
    """리뷰 N2: kr_splits_step 이 멈추고 지난 발행본을 잇는 kr_splits_step_carry 마저 멈춘 날 — 예전에는 splitsKr 없이 썼고, 그러면 관문 '주식 분할 목록
    (splits)' 이 지난 발행본에 있던 폰드그룹 꼴 (×1.780175) 의 줄을 영수증 없이 보아 발행을 막았어요 (#205 전에는 없던 멈춤). 이제 오늘 splits 에 남은 한국
    줄의 지난 발행본 영수증을 splitsKr {v, src err, rows} 로 실어요 — 관문은 바꾸지 않고 그 영수증을 그대로 다시 봐요 · nofile 두 줄은 splitsKr 이 없는
    날처럼 지나요 · '한국 주식 분할' 은 '오류로 멈춤' 을 경고해요."""
    log = B.Log(monkeypatch)
    t, r = kr_code(), 1.780175
    rc = bonus_rc(t, r=r)
    kept = (("005930", "2018-05-04", 50.0), (t, D, r))
    cur, prev, final = K.gate_pair(new_kr=kept, prev_kr=kept)
    prev["data"]["splitsKr"] = {**cur["data"]["splitsKr"], "rows": [["005930", "2018-05-04", 50.0, "fixed", "SPLIT_OVERRIDES", "fixed"], rc,
                                                                  ["000660", "2019-05-03", 2.0, "split", "20190101000001", "doc"]]}   # 오늘 없는 줄
    sp = {k: v for k, v in cur["data"].items() if k.startswith("splits") and k != "splitsKr"}
    monkeypatch.setattr(F, "kr_splits_carry", lambda *a, **k: 1 / 0)
    out = F.kr_splits_step_carry(sp, prev["data"], dt.date(2026, 10, 31))
    assert out["splits"] == sp["splits"]
    assert out["splitsKr"] == {"v": 2, "src": "err", "rows": sorted([["005930", "2018-05-04", 50.0, "fixed", "SPLIT_OVERRIDES", "fixed"], rc])}
    assert log.has("!! 한국 주식 분할: 지난 발행본의 splitsKr 을 잇지도 못했어요", "지난 발행본 영수증 2건만 실어요")
    cur["data"]["splitsKr"] = out["splitsKr"]
    rep = T196.check(cur, prev, final)
    assert not rep.failed, rep.table()
    assert T196.row(rep, SPL)[3] == "PASS"
    assert T196.row(rep, V.KR_SPLITS_ROW)[3] == "WARN" and "오류로 멈춰" in T196.row(rep, V.KR_SPLITS_ROW)[1]
    assert T196.row(rep, V.KR_NOFILE_MUST_ROW)[3] == "PASS" and T196.row(rep, V.KR_NOFILE_RUN_ROW)[3] == "PASS"
    assert F.kr_split_hide_guard(cur["data"]["stocks"], out["splitsKr"], {}, cur["data"]["pxDate"]) == []
    # 예전 (splitsKr 없음) 이면 관문이 막았어요 — 이 시험이 지키는 것
    cur["data"].pop("splitsKr")
    rep = T196.check(cur, prev, final)
    assert any(ODD in x[1] for x in rep.failed), rep.table()
    # 배율이 다르거나 오늘 없는 줄의 영수증은 잇지 않아요 · 지난 발행본을 읽지 못하면 예전처럼 splitsKr 없이 (크게)
    assert F.kr_splits_salvage(prev["data"], [["005930", "2018-05-04", 50.0], [t, D, 1.78]]) == [["005930", "2018-05-04", 50.0, "fixed", "SPLIT_OVERRIDES", "fixed"]]
    assert F.kr_splits_salvage({"splits": 5}, sp["splits"]) == [] and F.kr_splits_step_carry(sp, {"splits": 5}, dt.date(2026, 10, 31)) == sp
    monkeypatch.setattr(F, "kr_prev_splits", lambda p: 1 / 0)
    assert F.kr_splits_salvage(prev["data"], sp["splits"]) == [] and log.has("!! 한국 주식 분할: 지난 발행본의 영수증도 읽지 못했어요")


def test_n2_main_blanks_from_last_publishs_list_when_the_splitskr_has_no_nofile():
    """리뷰 N2: 영수증만 이은 splitsKr (nofile 칸 없음) 이어도 main 은 splitsKr 이 없는 날처럼 지난 발행본의 nofile 로 숫자를 비워요 (다시 보이지 않게)."""
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    m = src[src.index("def main():"):]
    i = m.index("mark_split_nofile(kr, nf, ")
    assert 'nf = kinfo.get("nofile") if isinstance(kinfo, dict) and "nofile" in kinfo else kr_prev_nofile(prev)' in m[i - 400:i]
