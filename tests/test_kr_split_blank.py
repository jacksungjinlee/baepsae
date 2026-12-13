# -*- coding: utf-8 -*-
"""한국 주식 분할: 분할 검사가 그 종목을 스스로 비워요 (2026-12-03 · #186 후속 A · 새 시험 파일).

Jack, 2026-12-03 (그대로) — 물은 것: "three split problems only warn today: (a) a new split row that fails its three-way check; (b) a stock that
should have been blanked but wasn't; (c) a record of an unconfirmed split that vanished overnight. Should they stop the publish?"
- 답 4: "(a) and (b): the check blanks that stock itself and warns. Stop the publish only for a must-have stock or more than 5 in one run. (c) warns."
- 한화 (12-03): "Make #186 treat a share-count change as a split only when the price also jumps on that date; a change without a jump is a cancellation."

파이프라인 (fetch_data.py kr_split_rc_pass · _kr_splits_fields 의 마지막 확인 · kr_split_hide_guard · kr_split_blank_rec) 과 관문 (validate_data.py
check_kr_split_blank · '공시로 확인하지 못한 분할의 숫자 비움' 줄) 을 봐요:
1. (a) 오늘 새 줄의 영수증이 관문의 세 확인과 맞지 않으면 싣지 않고 nofile (부호 rc) 로 그 종목의 숫자를 비워요 → 경고 · 필수 종목이거나 6종목 이상이면 실패.
2. (b) 비웠어야 할 종목이 남았으면 쓰기 앞에 표시하고 비워요 → 경고 (필수 종목이거나 6종목 이상이면 실패).
3. 발행을 막는 것은 Jack 의 둘 (필수 종목 · 6종목 이상) 과 검사 자체가 멈춘 것 (2026-12-07 답 5: "Only the check itself failing stops the publish."):
   파일에 남은 숫자 · 실린 나쁜 새 줄 · nofile 에 없는 rc 줄 · 모양이 틀린 기록 줄은 그 종목을 함께 세어 경고 · 읽을 수 없는 기록 · 오류 (err) · 이 줄이
   읽다 멈춤은 발행을 막아요 (사이트 점검은 경고 · 자세히는 test_kr_split_rare).
4. (c) '이어짐' 줄은 그대로 경고만 · 기록이 없는 예전 파일은 예전 규칙 (실패하지 않아요 · 멈추지 않아요).
5. 같은 선 · 따로 쓴 코드가 같은 답을 내는지 (무작위로 많이).
6. 한화: 주식 수만 바뀌고 기준가가 움직이지 않은 날은 어느 길로도 분할이 아니에요 (후보 · nofile · spNo 모두 없음).
"""
import copy
import datetime as dt
import inspect
import os
import random
import sys

import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import test_kr_splits as K  # noqa: E402  (가짜 DART · 판정 · 관문 픽스처를 그대로 써요)
import test_v196a_fxhist_splits as T196  # noqa: E402

D = "2026-10-27"                 # 관문 픽스처의 기준일 (2026-10-30) 사흘 앞 — 모든 창 안
ROW = V.KR_SPLIT_BLANK_ROW
HIDE = V.KR_NOFILE_HIDE_ROW


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    K.Log(monkeypatch)


def kr_codes(n):
    """관문 픽스처의 필수 종목이 아닌 국내 종목 n 개 (변동성 · 52주가 있고 corp.json 에도 있는 종목)."""
    cur, _p, _f = K.gate_pair()
    corp = {c["t"] for c in cur["corp"]["companies"]}
    out = [s["t"] for s in cur["data"]["stocks"] if s.get("cls") == "kr" and s["t"] not in V.KR_SPLIT_MUST and s.get("vol") is not None
           and s.get("hi") is not None and s["t"] in corp]
    assert len(out) >= n
    return out[:n]


def corp_like_build_corp(cur):
    """main 에서는 build_corp 가 data.json 행 (표시 · 비운 칸) 을 corp.json 회사 줄로 베껴요 — 시험에서는 그 몫만 똑같이."""
    by = {s["t"]: s for s in cur["data"]["stocks"]}
    for c in cur["corp"]["companies"]:
        s = by.get(c["t"])
        if s is not None and "spNo" in s:
            c.update({k: None for k in V.PX_BAD_CORP if k in s["spNoF"]}, spNo=s["spNo"], spNoF=list(s["spNoF"]))


def published(nofile, rc=(), mark=True, guard=True, record=True, err=False, after=None):
    """main 의 차례 그대로: splitsKr.nofile → mark_split_nofile → (after: 그 사이에 무엇이 숫자를 되살린 날) → kr_split_hide_guard → splitBlank →
    corp.json (build_corp 처럼). → (cur, prev, final, 지킴이가 비운 줄)."""
    cur, prev, final = K.gate_pair()
    info = cur["data"]["splitsKr"]
    info.update(nofile=[list(x) for x in nofile], nofileN=len(nofile))
    prev["data"]["splitsKr"] = {"nofile": []}
    stocks = cur["data"]["stocks"]
    if mark:
        F.mark_split_nofile(stocks, info["nofile"], {})
    if after:
        after(stocks)
    hide = F.kr_split_hide_guard(stocks, info, {}, cur["data"]["pxDate"]) if guard else []
    if record:
        cur["data"][V.KR_SPLIT_BLANK_REC] = F.kr_split_blank_rec(rc, hide, err=err)
    corp_like_build_corp(cur)
    return cur, prev, final, hide


def status(rep, name):
    r = T196.row(rep, name)
    assert r is not None, (name, rep.table())
    return r[3]


def seed_split(t, d, r=5.0):
    """주식 수 ×r 정확히 · 기준가 ÷ r 정확히인 분할 후보 (시드 모양)."""
    return F._kr_cand(t, d, 5000.0 * r, 5000.0, 1_000_000.0, 1_000_000.0 * r, "seed")


def run_ok_row(t, d=D, src="seed"):
    """DART 가 '확인' 이라고 답한 사건 하나로 kr_splits_fields (보관본의 판정 · 호출 없음)."""
    c = K.FakeDart()
    c.entries[f"C1|krsplit|v2|{d}"] = K.ok_verdict(5.0, "20261001000001", "split", d)
    cand = {**seed_split(t, d), "src": src}
    return F.kr_splits_fields(None, K.kr_rows(t), [], c, K.TODAY, seed=[cand], cmap={t: "C1"})


def drift_px(monkeypatch, by=1.03):
    """파이프라인의 시세 확인 (kr_split_checks) 이 관문의 세 확인과 어긋난 날을 만들어요: 영수증의 기준가 비를 by 배로 (관문은 배율 ± 1%)."""
    real = F.kr_split_checks

    def drifted(r, c, dl):
        ok, bad = real(r, c, dl)
        return ({**ok, "px": round(ok["px"] * by, 6)}, None) if ok else (ok, bad)
    monkeypatch.setattr(F, "kr_split_checks", drifted)


# ── 1. (a) 세 확인이 맞지 않는 새 줄: 싣지 않고 그 종목을 비워요 ─────────────────────────────────────────────

def test_a_new_row_whose_receipt_fails_the_gate_check_is_not_published_and_its_stock_is_blanked(monkeypatch):
    log = K.Log(monkeypatch)
    t = kr_codes(1)[0]
    rows, info = run_ok_row(t)                                                        # 대조: 맞으면 실려요
    assert rows == [[t, D, 5.0]] and info["new"] == rows and info["nofile"] == [] and info["_rc"] == []
    assert V.kr_split_receipt_ok(info["rows"][0]) and F.kr_split_rc_pass(info["rows"][0])
    drift_px(monkeypatch)
    rows, info = run_ok_row(t)
    assert rows == [] and info["new"] == [] and info["rows"] == []                    # 줄도 영수증도 싣지 않아요 (앱이 분할을 적용하지 않아요)
    assert [t, D, "rc"] in info["out"] and info["nofile"] == [[t, D, 5.0, "rc"]] and info["_rc"] == [[t, D]]
    assert log.has("!! 한국 주식 분할 — 세 확인이 관문의 확인과 맞지 않아 싣지 않은 새 줄 1", t)
    assert "rc" in F.KR_SPLIT_OUT_WHY and "rc" in V.KR_NOFILE_WHY_KO and "rc" in V.KR_SPLIT_BLANK_WHY
    # main 의 차례: nofile 로 mark_split_nofile 이 비우고 splitBlank 에 적어요 → 관문: 경고 (그 종목의 이름) · 실패 없음
    cur, prev, final, hide = published(info["nofile"], rc=info["_rc"])
    s = next(x for x in cur["data"]["stocks"] if x["t"] == t)
    assert s["spNo"] == D and s["spNoF"] == list(V.PX_BAD_DATA) and all(k not in s for k in V.PX_BAD_DATA) and hide == []
    assert cur["data"]["splitBlank"] == {"v": 1, "n": 1, "rows": [[t, "rc", D]]}
    rep = T196.check(cur, prev, final)
    assert not rep.failed, rep.table()
    assert status(rep, ROW) == "WARN" and f"이 실행 1종목: {t}" in T196.row(rep, ROW)[1] and "세 확인이 맞지 않는 새 분할 줄" in T196.row(rep, ROW)[1]
    assert status(rep, HIDE) == "PASS"


def test_a_recent_market_candidate_that_fails_the_receipt_is_kept_for_the_next_run(monkeypatch):
    """시드가 아닌 최근 후보 (목록 파일 · 다음): 싣지 않은 날에도 이어 둬요 (다음 실행에 다시 봐요 · 공시를 고치면 그때 실려요)."""
    drift_px(monkeypatch)
    t = kr_codes(1)[0]
    d = (K.TODAY - dt.timedelta(days=10)).isoformat()
    _rows, info = run_ok_row(t, d, src="krx")
    assert info["nofile"] == [[t, d, 5.0, "rc"]] and [p[:2] for p in info["pend"]] == [[t, d]]


def test_a_a_refused_fixed_table_row_is_blanked_and_recorded_too(monkeypatch):
    """#211 리뷰 S3 (A): 고정 표 (KR_SPLIT_OVERRIDES) 의 오늘 새 줄도 세 확인이 맞지 않으면 싣지 않고 nofile (rc) · _rc 에 남아 그 종목을 비워요 —
    고정 표의 사건이라고 nofile 에서 빼지 않아요 (`not rc_row`)."""
    t = kr_codes(1)[0]
    ev = {"r": 5.0, "close": 25000.0, "base": 5000.0, "sa": 1_000_000.0, "sb": 5_000_000.0, "dl": D, "rc": "20261001000001"}
    monkeypatch.setattr(F, "KR_SPLIT_OVERRIDES", {**F.KR_SPLIT_OVERRIDES, (t, D): (5.0, "시험 줄")})
    monkeypatch.setattr(F, "KR_SPLIT_OVERRIDE_EVIDENCE", {**F.KR_SPLIT_OVERRIDE_EVIDENCE, (t, D): ev})
    run = lambda: F.kr_splits_fields(None, K.kr_rows(t), [], K.FakeDart(), K.TODAY, seed=[], cmap={t: "C1"})   # noqa: E731
    rows, info = run()                                                                # 대조: 맞으면 고정 줄로 실려요
    assert [t, D, 5.0] in rows and [t, D, 5.0] in info["new"] and info["nofile"] == [] and info["_rc"] == []
    assert any(x[:5] == [t, D, 5.0, "fixed", "KR_SPLIT_OVERRIDES"] for x in info["rows"])
    drift_px(monkeypatch)
    rows, info = run()
    assert [t, D, 5.0] not in rows and [t, D, 5.0] not in info["new"] and not any(x[0] == t for x in info["rows"])
    assert info["nofile"] == [[t, D, 5.0, "rc"]] and info["_rc"] == [[t, D]]
    cur, prev, final, hide = published(info["nofile"], rc=info["_rc"])
    s = next(x for x in cur["data"]["stocks"] if x["t"] == t)
    assert s["spNo"] == D and all(k not in s for k in V.PX_BAD_DATA) and hide == []
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep, ROW) == "WARN", rep.table()


def test_the_gate_warns_on_a_bad_new_row_left_in_a_file_with_the_record():
    """splitBlank 기록이 있는 파일에 세 확인이 맞지 않는 오늘 새 줄이 실렸으면 이 줄도 경고 (파이프라인이 싣지 않았어야 해요 · 발행을 막을지는 Jack 이
    따로 정해요) · 기록이 없는 예전 파일은 예전처럼 '한국 주식 분할' 줄의 경고만."""
    t = kr_codes(1)[0]
    for record, want in ((True, "WARN"), (False, "PASS")):
        cur, prev, final = K.gate_pair(new_kr=(("005930", "2018-05-04", 50.0), (t, D, 5.0)))
        info = cur["data"]["splitsKr"]
        info["new"] = [[t, D, 5.0]]
        info["rows"] = [x for x in info["rows"] if x[0] != t] + [[t, D, 5.0, "split", "20261001000001", "doc",
                                                                   {"dl": D, "shr": 5.0, "px": 5.2, "rule": "split"}]]   # 기준가 비 ×5.2 (± 1% 밖)
        if record:
            cur["data"]["splitBlank"] = F.kr_split_blank_rec([], [])
        rep = T196.check(cur, prev, final)
        assert status(rep, ROW) == want, rep.table()
        assert not rep.failed, rep.table()
        assert status(rep, V.KR_SPLITS_ROW) == "WARN" and "세 확인(공시 상장일 · 주식 수 · 기준가)이 없거나 맞지 않는 영수증 1" in T196.row(rep, V.KR_SPLITS_ROW)[1]
        if record:
            assert f"세 확인이 맞지 않는 새 줄이 실렸어요 1: {t} {D}" in T196.row(rep, ROW)[1]
            assert status(T196.check(cur, None, final, mode="live"), ROW) == "WARN"
        else:
            assert "splitBlank 없음" in T196.row(rep, ROW)[1]
    assert V.kr_split_new_bad({"splitsKr": {"new": [[t, D, 5.0]], "rows": []}}) == [f"{t} {D}"]                 # 영수증이 없어도
    assert V.kr_split_new_bad({"splitsKr": {"new": [[t, D, 5.0]], "rows": [[t, D, 2.0, "fixed", "SPLIT_OVERRIDES", "fixed"]]}}) == [f"{t} {D}"]   # 배율이 달라도


def test_the_gate_warns_on_a_recorded_row_whose_event_is_not_in_nofile():
    t = kr_codes(1)[0]
    cur, prev, final, _h = published([], rc=[[t, D]])
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep, ROW) == "WARN", rep.table()
    assert f"싣지 않은 새 줄이 nofile 에 없어요 1: {t} {D}" in T196.row(rep, ROW)[1]


@pytest.mark.parametrize("t", ["005930", "000660", "005380"])
def test_a_must_have_stock_stops_the_publish_and_only_warns_on_the_site_check(t):
    cur, prev, final, hide = published([[t, D, 5.0, "rc"]], rc=[[t, D]])
    s = next(x for x in cur["data"]["stocks"] if x["t"] == t)
    assert "spNo" not in s and s.get("vol") is not None and hide == []              # 필수 종목은 비우지 않아요 (관문이 발행을 막아요)
    rep = T196.check(cur, prev, final)
    assert status(rep, ROW) == "FAIL" and f"필수 종목 1: {t}" in T196.row(rep, ROW)[1], rep.table()
    assert {r[0] for r in rep.failed} == {ROW, V.KR_NOFILE_MUST_ROW}
    live = T196.check(cur, None, final, mode="live")
    assert status(live, ROW) == "WARN"


@pytest.mark.parametrize("n, want", [(1, "WARN"), (5, "WARN"), (6, "FAIL")])
def test_more_than_five_in_one_run_stops_the_publish(n, want):
    codes = kr_codes(n)
    cur, prev, final, _h = published([[t, D, 5.0, "rc"] for t in codes], rc=[[t, D] for t in codes])
    assert cur["data"]["splitBlank"]["n"] == n
    rep = T196.check(cur, prev, final)
    assert status(rep, ROW) == want, rep.table()
    assert [r[0] for r in rep.failed] == ([ROW] if want == "FAIL" else []), rep.table()
    assert T196.row(rep, ROW)[1].startswith(f"이 실행 {n}종목: ") and status(rep, HIDE) == "PASS"
    if want == "FAIL":
        assert f"{n}종목 > {V.KR_SPLIT_BLANK_MAX}" in T196.row(rep, ROW)[1]
        assert status(T196.check(cur, None, final, mode="live"), ROW) == "WARN"            # 사이트 점검은 경고 (이미 발행한 파일)
    assert V.KR_SPLIT_BLANK_MAX == 5


def test_one_stock_counts_once_and_the_count_comes_from_this_runs_record():
    """서로 다른 종목 수로 세요 (한 종목의 rc · left 는 하나) · 지난 발행본의 비운 종목은 세지 않아요 (이 실행의 기록만)."""
    codes = kr_codes(6)
    rec = F.kr_split_blank_rec([[codes[0], D]], [[codes[0], "left", D]])
    assert rec["n"] == 1 and len(rec["rows"]) == 2
    # 지난 발행본에 6종목의 nofile 줄과 표시가 있어도 이 실행의 기록이 비어 있으면 통과
    cur, prev, final, _h = published([[t, D, 5.0, "nodoc"] for t in codes])
    prev["data"]["splitsKr"] = {"nofile": [[t, D, 5.0, "nodoc"] for t in codes]}
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep, ROW) == "PASS" and T196.row(rep, ROW)[1] == "이 실행 0종목 (없음)", rep.table()


@pytest.mark.parametrize("n, extra, want", [(3, 3, "WARN"), (5, 1, "WARN"), (6, 2, "FAIL")])
def test_the_gate_counts_stocks_not_rows(n, extra, want):
    """#211 리뷰 S3 (E): 관문도 서로 다른 종목 수로 세요 — 한 종목에 rc 와 left 두 줄이 있어도 하나 (3종목 · 6줄은 경고 · 5종목 · 6줄도 경고)."""
    codes = kr_codes(n)
    cur, prev, final, _h = published([[t, D, 5.0, "rc"] for t in codes], rc=[[t, D] for t in codes])
    cur["data"]["splitBlank"] = {"v": 1, "n": n, "rows": [[t, "rc", D] for t in codes] + [[t, "left", D] for t in codes[:extra]]}
    assert len(cur["data"]["splitBlank"]["rows"]) == n + extra
    rep = T196.check(cur, prev, final)
    assert status(rep, ROW) == want and T196.row(rep, ROW)[1].startswith(f"이 실행 {n}종목: "), rep.table()
    assert [r[0] for r in rep.failed] == ([ROW] if want == "FAIL" else []), rep.table()


@pytest.mark.parametrize("case", ["must", "many"])
def test_jacks_two_still_stop_the_publish_when_a_warning_check_stops(monkeypatch, case):
    """#211 리뷰 (작은 것 1): Jack 의 둘 (필수 종목 · 6종목 이상) 은 경고만 하는 확인 (새 줄 · nofile) 보다 먼저 세요 — 그 확인이 멈춰도 실패가 경고로
    바뀌지 않아요 (2026-12-07 답 5 부터는 그 확인이 멈춘 것도 실패예요 · test_kr_split_rare)."""
    codes = ["005930"] if case == "must" else kr_codes(6)

    def boom(_data):
        raise RuntimeError("시험")
    monkeypatch.setattr(V, "kr_split_new_bad", boom)
    cur, prev, final, _h = published([[t, D, 5.0, "rc"] for t in codes], rc=[[t, D] for t in codes])
    rep = T196.check(cur, prev, final)
    assert status(rep, ROW) == "FAIL", rep.table()
    said = T196.row(rep, ROW)[1]
    assert "확인하다 멈췄어요 (RuntimeError)" in said and (("필수 종목 1: 005930" in said) if case == "must" else ("6종목 > 5" in said)), said
    assert status(T196.check(cur, None, final, mode="live"), ROW) == "WARN"


def test_a_broken_record_warns_and_an_unreadable_record_or_an_error_stops_the_publish():
    """2026-12-07 (Jack 답 5: "Only the check itself failing stops the publish."): 모양이 틀린 기록은 읽을 수 있는 종목을 세고 경고 (그 수가 Jack 의 둘에
    걸리면 실패) · 읽을 수 없는 기록 (객체가 아님) 과 비우는 단계의 오류 (err) 는 검사가 멈춘 것이라 발행을 막아요 (사이트 점검은 경고). 예전 (#211): 모두 경고."""
    t = kr_codes(1)[0]
    for bad, said in (({"v": 1, "n": 2, "rows": [[t, "rc", D]]}, "n 2 ≠ rows 의 종목 수 1"),
                      ({"v": 2, "n": 0, "rows": []}, "v 가 1 이 아니에요"),
                      ({"v": 1, "n": 1, "rows": [[t, "why", D]]}, "rows 모양이 잘못됐어요"),
                      ({"v": 1, "n": 0, "rows": [], "x": 1}, "모르는 칸 x")):
        cur, prev, final, _h = published([[t, D, 5.0, "rc"]], rc=[[t, D]])
        cur["data"]["splitBlank"] = bad
        for rep in (T196.check(cur, prev, final), T196.check(cur, None, final, mode="live")):
            assert not rep.failed and status(rep, ROW) == "WARN", (bad, rep.table())
            assert "기록 모양이 잘못됐어요" in T196.row(rep, ROW)[1] and said in T196.row(rep, ROW)[1], (bad, rep.table())
    # 읽을 수 없는 기록: 발행은 실패 · 사이트 점검은 경고
    cur, prev, final, _h = published([[t, D, 5.0, "rc"]], rc=[[t, D]])
    cur["data"]["splitBlank"] = []
    rep = T196.check(cur, prev, final)
    assert [r[0] for r in rep.failed] == [ROW] and "기록을 읽을 수 없어요 (객체가 아니에요)" in T196.row(rep, ROW)[1], rep.table()
    rep = T196.check(cur, None, final, mode="live")
    assert not rep.failed and status(rep, ROW) == "WARN" and "기록을 읽을 수 없어요" in T196.row(rep, ROW)[1], rep.table()
    # 비우는 단계가 오류로 멈춘 날: 기록에 err → 발행은 실패 · 사이트 점검은 경고 (남은 숫자는 '비움' 줄도 경고해요)
    cur, prev, final, _h = published([], err=True)
    rep = T196.check(cur, prev, final)
    assert [r[0] for r in rep.failed] == [ROW] and "비우는 단계가 오류로 멈췄어요" in T196.row(rep, ROW)[1], rep.table()
    rep = T196.check(cur, None, final, mode="live")
    assert not rep.failed and status(rep, ROW) == "WARN" and "비우는 단계가 오류로 멈췄어요" in T196.row(rep, ROW)[1], rep.table()


# ── 2. (b) 비웠어야 할 종목이 남았으면: 쓰기 앞에 표시하고 비워요 ─────────────────────────────────────────────

def test_b_an_unblanked_stock_is_marked_and_blanked_before_writing_and_warns():
    t = kr_codes(1)[0]
    cur, prev, final, hide = published([[t, D, 5.0, "nodoc"]], mark=False)          # mark_split_nofile 이 그 종목을 빠뜨린 날
    assert hide == [[t, "nf", D]]
    s = next(x for x in cur["data"]["stocks"] if x["t"] == t)
    assert s["spNo"] == D and s["spNoF"] == list(V.PX_BAD_DATA) and all(k not in s for k in V.PX_BAD_DATA)
    assert not V.px_bad_fields_problems(t, s["spNoF"], s["spNo"], dt.date(2026, 10, 30))
    rep = T196.check(cur, prev, final)
    assert not rep.failed, rep.table()
    assert status(rep, ROW) == "WARN" and "공시로 확인하지 못한 분할인데 숫자를 비우지 않았어요" in T196.row(rep, ROW)[1]
    assert status(rep, HIDE) == "PASS"


def test_b_a_number_left_after_blanking_is_blanked_before_writing_and_warns():
    t = kr_codes(1)[0]

    def revive(stocks):                                                              # 그 사이 무엇이 한 칸을 되살린 날
        next(x for x in stocks if x["t"] == t)["vol"] = 33.3
    cur, prev, final, hide = published([[t, D, 5.0, "nodoc"]], after=revive)
    assert hide == [[t, "left", D]]
    s = next(x for x in cur["data"]["stocks"] if x["t"] == t)
    assert "vol" not in s and s["spNo"] == D and s["spNoF"] == list(V.PX_BAD_DATA)
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep, ROW) == "WARN" and "공시로 확인하지 못한 분할의 숫자가 남았어요" in T196.row(rep, ROW)[1], rep.table()


def test_b_a_leftover_in_a_file_warns_the_same_with_or_without_the_record():
    """파일에 남은 숫자는 기록이 있어도 없어도 '비움' 줄의 경고 (그 줄은 예전과 글자까지 같아요). 2026-12-07 (Jack 답 5): 기록이 있는 파일에서는
    '분할 검사로 비운 종목' 줄이 그 종목을 함께 세어 경고해요 (필수 종목이거나 6종목 이상이면 실패 · test_kr_split_rare) · 기록이 없는 예전 파일은 그대로 통과."""
    t = kr_codes(1)[0]
    seen = {}
    for record in (True, False):
        cur, prev, final, _h = published([[t, D, 5.0, "nodoc"]], mark=False, guard=False, record=record)
        rep = T196.check(cur, prev, final)
        assert status(rep, HIDE) == "WARN" and not rep.failed, rep.table()
        assert f"{t} {D} 비우지 않음" in T196.row(rep, HIDE)[1]
        assert status(T196.check(cur, None, final, mode="live"), HIDE) == "WARN"          # 사이트 점검도 같은 줄
        seen[record] = T196.row(rep, HIDE)
        if record:                                                                         # 기록이 있는 파일: 남은 숫자를 함께 세어 경고 (12-07 답 5)
            assert status(rep, ROW) == "WARN" and f"!! 분할 숫자가 남았어요 1: {t}" in T196.row(rep, ROW)[1], rep.table()
        else:                                                                              # 기록이 없는 예전 파일: 예전 그대로
            assert status(rep, ROW) == "PASS" and "splitBlank 없음" in T196.row(rep, ROW)[1], rep.table()
    assert seen[True] == seen[False]
    assert V.KR_NOFILE_HIDE_ROW == "공시로 확인하지 못한 분할의 숫자 비움 (spNo · 경고만)"
    # 한 칸만 남아도 · corp.json 에만 남아도 (기록이 있는 파일): 경고
    cur, prev, final, _h = published([[t, D, 5.0, "nodoc"]], guard=False)
    next(x for x in cur["data"]["stocks"] if x["t"] == t)["r1"] = 1.5
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep, HIDE) == "WARN" and f"{t} 남은 칸 r1" in T196.row(rep, HIDE)[1], rep.table()
    cur, prev, final, _h = published([[t, D, 5.0, "nodoc"]], guard=False)
    next(c for c in cur["corp"]["companies"] if c["t"] == t)["vol"] = 33.3
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep, HIDE) == "WARN" and f"corp {t} 남은 칸 vol" in T196.row(rep, HIDE)[1], rep.table()
    # 남은 것이 아닌 문제 (표시의 날짜 · 칸 목록 모양) 도 경고
    cur, prev, final, _h = published([], guard=False)
    s = next(x for x in cur["data"]["stocks"] if x["t"] == t)
    for k in V.PX_BAD_DATA:
        s.pop(k, None)
    s.update(spNo=D, spNoF=list(V.PX_BAD_DATA))
    corp_like_build_corp(cur)
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep, HIDE) == "WARN" and "문제 1" in T196.row(rep, HIDE)[1], rep.table()
    assert f"{t} spNo '{D}' 가 nofile 의 날짜가 아니에요" in T196.row(rep, HIDE)[1]


def test_b_the_guard_error_is_recorded_and_stops_the_publish_and_the_hide_row_stopping_warns(monkeypatch):
    """2026-12-07 (Jack 답 5: "Only the check itself failing stops the publish."): 비우는 단계의 오류 (err) 와 이 줄 (splitBlank) 이 읽다 멈춘 것은
    검사가 멈춘 것이라 발행을 막아요 (사이트 점검은 경고) · '비움' 줄이 읽다 멈추면 그대로 경고 (그 줄의 남은 숫자는 이 줄이 함께 세요). 예전 (#211): 모두 경고."""
    t = kr_codes(1)[0]
    cur, prev, final, _h = published([[t, D, 5.0, "nodoc"]], mark=False, guard=False, err=True)
    rep = T196.check(cur, prev, final)
    assert [r[0] for r in rep.failed] == [ROW] and status(rep, HIDE) == "WARN", rep.table()
    assert "비우는 단계가 오류로 멈췄어요" in T196.row(rep, ROW)[1] and f"{t} {D} 비우지 않음" in T196.row(rep, HIDE)[1]
    rep = T196.check(cur, None, final, mode="live")
    assert not rep.failed and status(rep, ROW) == "WARN" and status(rep, HIDE) == "WARN", rep.table()
    # '비움' 줄이 읽다 멈추면: 기록이 있어도 없어도 예전처럼 경고
    with monkeypatch.context() as m:
        m.setattr(V, "kr_split_hide_problems", lambda *a: 1 / 0)
        for record in (True, False):
            cur, prev, final, _h = published([[t, D, 5.0, "nodoc"]], record=record)
            rep = T196.check(cur, prev, final)
            assert not rep.failed and status(rep, HIDE) == "WARN", rep.table()
            assert "읽다 멈췄어요 (ZeroDivisionError)" in T196.row(rep, HIDE)[1]
    # 이 줄 (splitBlank) 이 읽다 멈추면: 발행은 실패 · 사이트 점검은 경고
    monkeypatch.setattr(V, "_check_kr_split_blank", lambda *a: 1 / 0)
    cur, prev, final, _h = published([[t, D, 5.0, "rc"]], rc=[[t, D]])
    rep = T196.check(cur, prev, final)
    assert [r[0] for r in rep.failed] == [ROW] and "확인하다 멈췄어요 (ZeroDivisionError)" in T196.row(rep, ROW)[1], rep.table()
    rep = T196.check(cur, None, final, mode="live")
    assert not rep.failed and status(rep, ROW) == "WARN" and "확인하다 멈췄어요 (ZeroDivisionError)" in T196.row(rep, ROW)[1], rep.table()


# ── 3. (c) 그대로 · 기록이 없는 파일 ─────────────────────────────────────────────────────────────────────

def test_c_a_vanished_record_still_only_warns_with_the_new_record():
    t = kr_codes(1)[0]
    cur, prev, final, _h = published([])
    prev["data"]["splitsKr"] = {"nofile": [[t, D, 5.0, "nodoc"]]}                       # 직전 발행본의 줄이 까닭 없이 사라졌어요
    rep = T196.check(cur, prev, final)
    assert not rep.failed, rep.table()
    assert status(rep, V.KR_NOFILE_KEEP_ROW) == "WARN" and status(rep, ROW) == "PASS"
    assert V.KR_NOFILE_KEEP_ROW == "공시로 확인하지 못한 분할 기록 이어짐 (경고만)"


@pytest.mark.parametrize("mode", ["publish", "live"])
def test_an_old_file_without_the_record_neither_fails_nor_stops(mode):
    """머지 직후의 배포 · 감시가 보는 사이트 파일 (splitBlank 없음): 새 줄은 통과 ('확인할 기록이 없어요') · '비움' 줄은 예전처럼 경고만."""
    t = kr_codes(1)[0]
    for cur, prev, final in (K.gate_pair(), K.gate_pair(info=False), published([[t, D, 5.0, "nodoc"]], mark=False, guard=False, record=False)[:3]):
        rep = T196.check(cur, prev if mode == "publish" else None, final, mode=mode)
        assert not [r for r in rep.failed if "분할" in r[0]], rep.table()
        assert status(rep, ROW) == "PASS" and "splitBlank 없음" in T196.row(rep, ROW)[1]
    assert status(rep, HIDE) == "WARN"
    for odd in (None, [], "x", {"splitsKr": "x"}, {"stocks": "x", "splitBlank": {"v": 1, "n": 0, "rows": []}}):
        r = V.Report()
        V.check_kr_split_blank(r, odd, mode)
        assert T196.row(r, ROW) is not None


# ── 4. 같은 선 · 따로 쓴 코드 ─────────────────────────────────────────────────────────────────────────

def test_the_pipeline_and_the_gate_share_the_numbers():
    assert F.KR_SPLIT_PX_TOL == V.KR_SPLIT_RC_PX_TOL and F.KR_SPLIT_SHR_TOL == V.KR_SPLIT_RC_SHR_TOL
    assert F.KR_SPLIT_EXACT_TOL == V.KR_SPLIT_RC_EXACT_TOL and tuple(F.KR_SPLIT_AUCTION_BAND) == tuple(V.KR_SPLIT_RC_AUCTION)
    assert F.SHARE_SAME == V.KR_SPLIT_RC_MOVE == 0.10 and F.KR_SPLIT_RC_PAIR_SPAN == V.KR_SPLIT_RC_PAIR_SPAN == 14
    assert F.KR_SPLIT_BLANK_REC == "splitBlank" and F.KR_SPLIT_BLANK_MAX == V.KR_SPLIT_BLANK_MAX == 5
    assert F.KR_SPLIT_MUST == V.KR_SPLIT_MUST and F.KR_SPLIT_NOFILE_SERIES_DAYS == V.KR_SPLIT_NOFILE_SERIES_DAYS
    assert F.PX_BAD_WIN_IN == V.PX_BAD_WIN_IN and V.KR_SPLIT_NOFILE_RUN_FAIL == 16
    assert "splitBlank" in F.UNITS and not [p for p, v in V.text_values({"u": F.UNITS["splitBlank"]}) if V.BAD_WORD.search(v)]
    assert not [p for p, v in V.text_values({"w": V.KR_SPLIT_BLANK_WHY, "o": F.KR_SPLIT_OUT_WHY}) if V.BAD_WORD.search(v)]


def _rand_receipt(rnd):
    t, d = "123450", "2026-10-27"
    r = rnd.choice([5.0, 10.0, 2.5, 50.0, 2.0, 1.25, 0.1, 0.2, 1 / 7, 0.5, 0.4, 0.75, 1.0])
    if rnd.random() < 0.05:
        return [t, d, r, "fixed", "SPLIT_OVERRIDES", "fixed"]
    if rnd.random() < 0.03:
        return [t, d, r, "split", "x", "doc"] + ([{}, 1] if rnd.random() < 0.5 else [])
    merge = r < 1
    shr = r * (1 + rnd.uniform(-0.03, 0.03) if merge else 1 + rnd.uniform(-0.14, 0.14))
    px = r * rnd.uniform(0.3, 2.4) if merge else r * (1 + rnd.uniform(-0.03, 0.03))
    if merge and rnd.random() < 0.2:
        px = 1 + rnd.uniform(-0.15, 0.15)
    c = {"dl": d, "shr": shr, "px": px, "rule": ("split" if r > 1 else "auction") if rnd.random() > 0.1 else rnd.choice(["split", "auction", "x"])}
    if rnd.random() < 0.35:
        span = rnd.randint(0, 20)
        ds = dt.date(2026, 10, 27) - dt.timedelta(days=rnd.choice([0, span]))
        dp = ds + dt.timedelta(days=span)
        c.update(dShr=ds.isoformat(), dPx=dp.isoformat(), dlOn=rnd.choice(["shr", "px", "x"]))
        if rnd.random() < 0.15:
            c[rnd.choice(["dShr", "dPx"])] = rnd.choice(["2026-02-30", "2026-1-5", 20261027, None])
        if rnd.random() < 0.1:
            c.pop(rnd.choice(["dShr", "dPx"]))
    junk = [None, "5", True, False, float("nan"), float("inf"), 0, -5.0, "2026-10-27"]
    if rnd.random() < 0.08:
        c[rnd.choice(["shr", "px"])] = rnd.choice(junk)
    if rnd.random() < 0.05:
        c["dl"] = rnd.choice(["2026-10-26", None, 5])
    if rnd.random() < 0.05:
        r = rnd.choice(junk)
    return [t, d, r, "split", "20261001000001", "doc", c if rnd.random() > 0.03 else rnd.choice([None, "x", []])]


def test_the_pipelines_receipt_check_agrees_with_the_gates_on_many_receipts():
    rnd = random.Random(20261203)
    seen = {True: 0, False: 0}
    for _ in range(20000):
        x = _rand_receipt(rnd)
        want = V.kr_split_receipt_ok(x)
        assert F.kr_split_rc_pass(x) == want, x
        seen[want] += 1
    assert min(seen.values()) > 2000, seen                                             # 둘 다 많이 봤어요
    assert not F.kr_split_rc_pass(None) and not F.kr_split_rc_pass(["1", "2"])


def _rand_fields(rnd):
    if rnd.random() < 0.05:
        return rnd.choice([None, "hi", ("hi",), {"hi": 1}])
    f = set(V.PX_BAD_ALWAYS) if rnd.random() > 0.1 else set(rnd.sample(V.PX_BAD_ALWAYS, k=len(V.PX_BAD_ALWAYS) - 1))
    for w, ks in V.PX_BAD_WIN.items():
        if rnd.random() < 0.5:
            f |= set(ks) if rnd.random() > 0.1 else {ks[0]}
    out = [k for k in V.PX_BAD_DATA if k in f]
    rnd.shuffle(out)
    if rnd.random() < 0.05:
        out.append(rnd.choice(out + ["zz", 5]) if out else "zz")
    return out


def test_the_pipelines_field_list_check_agrees_with_the_gates():
    rnd = random.Random(7)
    px = dt.date(2026, 10, 30)
    days = [None, "x", 5, "2026-02-30", "2026-10-27", "2026-10-03", "2026-08-20", "2026-06-01", "2025-12-01", "2025-11-20", "2023-01-02",
            "2026-10-27T00:00"]
    seen = {True: 0, False: 0}
    for _ in range(20000):
        f, d, p = _rand_fields(rnd), rnd.choice(days), rnd.choice([px, px, None])
        want = not V.px_bad_fields_problems("t", f, d if isinstance(d, str) and V.is_day(d) else None, p)
        assert F.kr_split_fields_ok(f, d, p) == want, (f, d, p)
        seen[want] += 1
    assert min(seen.values()) > 1000, seen


def _rand_world(rnd):
    px_date = rnd.choice(["2026-10-30"] * 8 + [None, "x"])
    px = dt.date(2026, 10, 30)
    codes = [f"10{i:03d}0" for i in range(10)] + ["005930"]
    stocks, nofile, cuts = [], [], {}
    for t in codes:
        s = {"t": t, "nk": t, "cls": rnd.choice(["kr"] * 9 + ["us"]), "price": 1000.0}
        s.update({k: rnd.choice([1.0, 1.0, None]) for k in V.PX_BAD_DATA if rnd.random() < 0.85})
        if rnd.random() < 0.4:
            s["spNo"] = rnd.choice(["2026-10-27", "2026-08-20", "2024-01-02", "2020-05-05", "x", None, 7, "2026-10-27T00:00"])
        if rnd.random() < 0.4:
            s["spNoF"] = _rand_fields(rnd)
        if rnd.random() < 0.1:
            s["pxBad"], s["pxBadF"] = "2026-09-01", [k for k in V.PX_BAD_DATA if k in V.PX_BAD_ALWAYS]
        stocks.append(s)
        for _ in range(rnd.choice([0, 0, 1, 1, 2])):
            d = (px - dt.timedelta(days=rnd.choice([0, 3, 20, 60, 200, 400, 1000, 1094, 1095, 1096, 1300, -2]))).isoformat()
            row = [t, d, 5.0, "nodoc"]
            if rnd.random() < 0.2:
                row.append((dt.date.fromisoformat(d) + dt.timedelta(days=rnd.choice([1, 2, 4]))).isoformat())
            nofile.append(row)
        if rnd.random() < 0.6:
            cuts[t] = {"y": "2025-11-01", "q": "2026-07-30", "m": "2026-09-30", "s": "2023-09-01"}
    nofile += rnd.choice([[], [None, "x", ["005930"], [1, 2], ["10" + "0" * 4, "bad", 5.0, "nodoc"]]])
    return {"pxDate": px_date, "stocks": stocks, "splitsKr": {"nofile": nofile}}, cuts


def _leftovers(data):
    rows = V._nofile_rows(data["splitsKr"])[0]
    probs, _n = V.kr_split_hide_problems(data, [], rows)
    return {p.split(" ")[0] for p, left in probs if left}


def test_the_guard_finds_exactly_the_gates_leftovers_and_leaves_none():
    rnd = random.Random(1203)
    hit = 0
    for _ in range(3000):
        data, cuts = _rand_world(rnd)
        want = _leftovers(data)
        got = F.kr_split_hide_guard(data["stocks"], data["splitsKr"], cuts, data["pxDate"])
        assert {x[0] for x in got} == want, (want, got)
        assert all(V._iso_day(x[2]) and x[1] in ("nf", "left") for x in got)
        assert _leftovers(data) == set(), data                                            # 지킴이 뒤에는 관문의 남은 것이 없어요
        rows = V._nofile_rows(data["splitsKr"])[0]
        probs, _n = V.kr_split_hide_problems(data, [], rows)
        nf = {x[0] for x in got if x[1] == "nf"}
        assert not [p for p, _l in probs if p.split(" ")[0] in nf], probs                  # 새로 표시한 종목은 표시의 날짜 · 칸 목록도 맞아요
        hit += bool(got)
    assert hit > 1000
    assert F.kr_split_hide_guard([{"t": "100000", "cls": "kr", "vol": 1.0}], None, {}, "2026-10-30") == []         # splitsKr 없음: 관문도 보지 않아요
    assert F.kr_split_hide_guard([{"t": "100000", "cls": "kr", "vol": 1.0}], {"v": 2}, {}, "2026-10-30") == []      # nofile 칸 없음


def test_the_guard_blanks_like_mark_split_nofile_and_never_touches_must_have_or_us_stocks():
    full = {k: 1.0 for k in V.PX_BAD_DATA}
    cut = {"y": "2025-11-20", "q": "2026-08-25", "m": "2026-10-23", "s": "2023-10-10"}
    nofile = [["000020", "2026-05-08", 5.0, "nodoc"], ["000030", "2024-01-19", 5.0, "diff"], ["005930", "2026-10-27", 5.0, "nodoc"],
              ["AAPL", "2026-10-27", 5.0, "nodoc"]]
    a = [{"t": t, "nk": t, "cls": "us" if t == "AAPL" else "kr", **full} for t in ("000020", "000030", "005930", "AAPL")]
    b = copy.deepcopy(a)
    F.mark_split_nofile(a, nofile, {t: cut for t in ("000020", "000030")})
    got = F.kr_split_hide_guard(b, {"nofile": nofile}, {t: cut for t in ("000020", "000030")}, "2026-11-20")
    assert got == [["000020", "nf", "2026-05-08"], ["000030", "nf", "2024-01-19"]]
    assert a == b                                                                       # 같은 칸 · 같은 표시 (11-20 기준: 달력 창도 같아요)
    assert "spNo" not in b[2] and "spNo" not in b[3] and b[2]["vol"] == 1.0
    # 한 번 더 보면 할 일이 없어요
    assert F.kr_split_hide_guard(b, {"nofile": nofile}, {}, "2026-11-20") == []


def test_the_log_line_names_the_stocks_and_the_reason():
    stocks = [{"t": "000010", "nk": "가나"}, {"t": "005930", "nk": "삼성전자"}]
    line = F.kr_split_blank_line(F.kr_split_blank_rec([["000010", D]], []), stocks)
    assert line.startswith("  !! 분할 검사로 비운 종목: 1 — 000010 가나 (세 확인이 맞지 않는 새 분할 줄 (싣지 않았어요) · 2026-10-27)")
    line = F.kr_split_blank_line(F.kr_split_blank_rec([], [["005930", "nf", D]]), stocks)
    assert "필수 종목 005930 — 관문이 발행을 막아요" in line
    assert F.kr_split_blank_line(F.kr_split_blank_rec([], []), stocks) == "· 분할 검사로 비운 종목: 0"
    rec = F.kr_split_blank_rec([[f"00{i}000", D] for i in range(6)], [], err=True)
    line = F.kr_split_blank_line(rec, stocks)
    assert "5종목을 넘어 관문이 발행을 막아요" in line and "오류로 멈췄어요" in line and rec["err"] is True
    for x in (F.kr_split_blank_rec([["000010", D]], [["000020", "left", D]]), rec):
        assert not [p for p, v in V.text_values(x) if V.BAD_WORD.search(v)] and V._blank_rec({"splitBlank": x})[1] == []


def test_main_wiring_and_order():
    main = inspect.getsource(F.main)
    i_step = main.index("sp_fields = kr_splits_step(sp_fields, prev, kr, client")
    i_pop = main.index('split_rc = list(kinfo.pop("_rc", None) or [])')
    i_mark = main.index('mark_split_nofile(kr, nf, kmeta.get("_winAll") or {})')
    i_funds = main.index("funds = ph.run(")
    i_rcerr = main.index('split_blank_err = bool(kinfo.pop("_rcErr", None)) if isinstance(kinfo, dict) else False')
    i_last = main.index('split_rc, split_last = kr_split_last_rows(sp_fields, split_rc, kr + us + bonds + funds, kmeta.get("_winAll") or {}, '
                        'kmeta["pxDate"], prev=prev)')
    i_guard = main.index('split_hide = kr_split_hide_guard(kr + us + bonds + funds, kinfo, kmeta.get("_winAll") or {}, kmeta["pxDate"])')
    i_rec = main.index("split_blank = kr_split_blank_rec(split_rc, split_last + split_hide, err=split_blank_err)")
    assert i_step < i_pop < i_rcerr < i_mark < i_funds < i_last < i_guard < i_rec < main.index("add_percentiles(kr)") < main.index("payload = {")
    assert main.index("KR_SPLIT_BLANK_REC: split_blank,") < main.index("payload.update(sp_fields)") < main.index("write_json(OUT, payload)") \
        < main.index("corp = build_corp(")
    assert main.index("log(kr_split_blank_line(split_blank, ") > i_rec
    # 멈춰도 크게 남기고 err 로 적어요 (조용히 넘기지 않아요 · 12-07: _rc 꺼내기 · 쓰기 앞 마지막 확인 · 지킴이의 셋)
    body = main[i_pop - 300:i_rec]
    assert body.count("split_blank_err = True") == 3 and "except Exception:\n" not in body
    # _rc 는 data.json 에 실리지 않아요 (main 이 꺼내요)
    assert "_rc" not in F.UNITS["splitsKr"]


# ── 5. 한화: 주식 수만 바뀌고 기준가가 움직이지 않으면 분할이 아니에요 ─────────────────────────────────────────

def test_hanwha_a_share_count_change_without_a_price_jump_is_never_a_split():
    """한화 (000880) 2026-08-25 의 주식 수 70,507,919 → 53,328,897 (×0.7563 · 3/4) 에 기준가가 움직이지 않았다면 (자기주식 소각) 어느 길로도 분할이
    아니에요: 하루짜리 사건 · 시세 두 확인 · 공시로 확인하지 못한 분할 · 두 날로 짝지은 사건 · 후보 · 목록 파일 · nofile · spNo · 지킴이. (실제 한화는
    83,800원 → 기준가 100,600원으로 움직였어요 — 회사 분할과 감자 — 그래서 그 숫자는 비운 그대로예요: 맨 아래 대조.)"""
    t, d, close, sa, sb = "000880", "2026-08-25", 83800.0, 70507919.0, 53328897.0
    assert F.kr_split_event(close, close, sa, sb) == (None, None)
    assert F.kr_split_market_checks(0.75, close, close, sa, sb) == (None, "px")
    assert F.kr_split_market_whole({"t": t, "d": d, "close": close, "base": close, "sa": sa, "sb": sb}) is None
    assert F._kr_cand(t, d, close, close, sa, sb, "krx") is None
    seq = [("2026-08-22", close, close, sa), (d, close, close, sb)] + [(f"2026-08-{x}", close, close, sb) for x in (26, 27, 28, 29, 31)]
    assert F.kr_split_pairs(t, seq, "daum") == [] and F.kr_split_pair_open(seq) is None
    # 목록 파일의 두 날 (주식 수만 바뀜 · 기준가 = 앞날 종가): 후보 없음
    def df(stocks, changes=0.0):
        return pd.DataFrame({"Code": [t], "Close": [close], "Changes": [changes], "Marcap": [close * stocks], "Stocks": [stocks]})
    files = [(dt.date(2026, 8, 25), df(sb)), (dt.date(2026, 8, 22), df(sa))]
    _by, events = F.kr_ref_links(files, [pd.Timestamp(x) for x, _ in files])
    assert F.kr_split_cands(files, events) == []
    # 오늘 판정할 것이 없어요 → nofile 없음 → 표시 · 비움 없음 (이전 nofile 이 없는 날)
    rows, info = F.kr_splits_fields(None, K.kr_rows(t), [], K.FakeDart(), K.TODAY, seed=[], cmap={t: "C9"})
    assert rows == [] and info["nofile"] == [] and info["_rc"] == []
    s = {"t": t, "nk": "한화", "cls": "kr", **{k: 1.0 for k in V.PX_BAD_DATA}}
    F.mark_split_nofile([s], info["nofile"], {})
    assert "spNo" not in s and F.kr_split_hide_guard([s], info, {}, "2026-12-02") == [] and all(s[k] == 1.0 for k in V.PX_BAD_DATA)
    # 대조: 실제 한화 (기준가 100,600원) 는 시세가 말하는 사건이에요 (3/4 · 공시를 읽지 못해 nofile · 숫자는 비워요)
    assert F.kr_split_market_whole({"t": t, "d": d, "close": close, "base": 100600.0, "sa": sa, "sb": sb}) == 0.75
