# -*- coding: utf-8 -*-
"""한국 무상증자 줄을 켬 (#205 · 2026-12-03 · 새 시험 파일).

Jack, 2026-12-03 (그대로):
- 답 3: "yes" — 물은 것: "may the '주식 분할 목록 (splits)' FAIL row accept an exact 무상증자 ratio that the three checks confirm, e.g. 대한제강
  ×1.6616554, 폰드그룹 ×1.780175?"
- 답 8 (기록 시트의 줄): "{날짜} 무상증자로 1주당 {x}주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요." — {날짜} = 줄의 날짜 (권리락 날) ·
  {x} = r − 1 (소수 둘째 자리까지).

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
    # 그 줄을 싣지 않고 필수 종목을 비우지 못한 날 (splitBlank 에 rc) 은 발행을 막아요 (Jack 답 4 의 둘 · 이 PR 은 그 규칙을 바꾸지 않아요)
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
        assert not rep.failed and (bad_say in row[1]) == bad, (bad, row)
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


def test_211_pipeline_publishes_good_bonus_rows_and_blanks_a_stock_whose_receipt_fails(monkeypatch):
    """파이프라인 (#211 의 마지막 확인 kr_split_rc_pass): 맞는 무상증자 줄은 그대로 실려요 (rc 없음 · 비움 없음). 영수증이 관문과 맞지 않으면 그 줄은
    싣지 않고 nofile (부호 rc · 날짜 = 권리락 날) → mark_split_nofile 이 그 종목을 비워요 · _rc 로 splitBlank 에 · 크게 남겨요."""
    log = B.Log(monkeypatch)
    assert F.KR_BONUS_ROWS_ON is True
    seeds = [B.seed_of("183300", "2026-05-26"), B.seed_of("196170", "2026-08-05")]
    rows, info = B._fields(B.real_dart("183300", "196170"), seeds)
    assert rows == [["183300", "2026-05-26", 2.0], ["196170", "2026-08-05", 1.3]] and info["nofile"] == [] and info["_rc"] == []
    drift_bonus_px(monkeypatch)
    rows, info = B._fields(B.real_dart("183300", "196170"), seeds)
    assert rows == [] and info["new"] == [] and info["rows"] == []                  # 둘 다 어긋났어요 (by 1.03): 줄도 영수증도 싣지 않아요
    assert info["nofile"] == [["196170", "2026-08-05", 1.3, "rc"], ["183300", "2026-05-26", 2.0, "rc"]]
    assert sorted(info["_rc"]) == [["183300", "2026-05-26"], ["196170", "2026-08-05"]]
    assert ["196170", "2026-08-05", "rc"] in info["out"] and ["183300", "2026-05-26", "rc"] in info["out"]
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
    (소수 둘째 자리까지) · {date} 는 rec.split 의 {date} 와 같은 꼴 (올해는 'M월 D일', 다른 해는 'Y년 M월 D일'). 분할 · 병합 줄은 그대로. 영수증이 분할이거나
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
    assert got["pond"] == fill(LINE, date="1월 2일", x="0.78") and got["odd"] == fill(LINE, date="1월 5일", x="0.66")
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
    assert by[("472850", "2026-01-02")] == fill(LINE, date="1월 2일", x="0.78")
    assert by[("480370", "2026-02-27")] == fill(LINE, date="2월 27일", x="2")
    assert by[("086280", "2024-07-12")] == fill(LINE, date="2024년 7월 12일", x="1")
    assert got["before"] == 130 and got["on"] == 100 and got["after"] == 100
    assert got["wonBefore"] == got["wonOn"] == 39000000                               # 넣은 돈 그대로
    assert got["pond"] == 12.4612 and got["pondWon"] == 140000 and got["pondFrac"] is True
    assert got["pondSellAll"] == {"ok": True, "qty": 12.4612} and got["pondSellMore"] == {"ok": False}
