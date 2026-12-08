# -*- coding: utf-8 -*-
"""한국 주식 분할: 드문 문제도 그 종목을 비우고 경고 · 검사 자체가 멈추면 발행하지 않아요 (2026-12-07 · #211 후속 · 새 시험 파일).

Jack, 2026-12-07 — 물은 것: "#211: should the rarer split problems (a number left behind, a bad row left in the file, a broken record, the check
itself erroring) also stop the publish, not just warn?"
- 답 5 (그대로): "Only the check itself failing stops the publish. A number left behind, a bad row or a broken record: the check blanks or drops
  that stock, warns loudly, and stops only above 5 in one run or for a must-have."

파이프라인 (fetch_data.py kr_split_last_rows · kr_split_blank_rec · _kr_splits_fields 의 _rcErr · main) 과 관문 (validate_data.py
check_kr_split_blank · kr_split_blank_codes · kr_split_hide_items) 을 봐요:
1. 쓰기 앞 마지막 확인: 아직 실린 나쁜 새 줄은 빼고 그 사건을 nofile (rc) 로 · 그 종목을 비워요 (row) · nofile 에 없는 rc 줄의 종목을 비워요 (link) ·
   모양이 틀린 기록 줄은 다시 적어요 (rec) · 종목 코드가 없는 줄은 빼고 drop 에 수를 적어요 (Jack 2026-12-08 답 2). 모두 크게 남기고 기록에 적어요.
2. 관문: 기록의 종목 + 파일에 남은 숫자 · 실린 나쁜 새 줄 · 모양이 틀린 기록 줄의 종목을 함께 세어 필수 종목이거나 6종목 이상이면 실패 · 그 밖은 경고.
3. 검사 자체가 멈추면 실패 (기록의 err · 이 줄이 읽다 멈춤 · 읽을 수 없는 기록 · (a) 의 검사가 줄을 보다 멈춤) · 종목 코드가 없는 줄은 빼고 크게
   경고하며 한 줄을 1종목으로 세요 (Jack 2026-12-08 답 2) · 사이트 점검은 경고.
4. 기록이 없는 예전 파일은 예전 그대로 (통과) · 자료를 받는 단계가 멈춘 날 (splitsKr.src err) 은 그대로 경고 · '비움' 줄은 그대로 경고만.
5. main 에서 실패하던 것은 모두 그대로 실패해요 (무작위로 많이 · main 의 규칙을 이 파일에 그대로 옮겨 견줘요).
"""
import copy
import datetime as dt
import inspect
import os
import random
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import test_kr_splits as K  # noqa: E402  (가짜 DART · 관문 픽스처)
import test_kr_split_blank as B  # noqa: E402  (main 의 차례 · 종목 고르기)
import test_kr_bonus_on as BO  # noqa: E402  (#205 무상증자 영수증)
import test_v196a_fxhist_splits as T196  # noqa: E402

D = B.D
ROW = V.KR_SPLIT_BLANK_ROW
HIDE = V.KR_NOFILE_HIDE_ROW
BAD_RC = {"dl": D, "shr": 5.0, "px": 5.2, "rule": "split"}          # 기준가 비 ×5.2 (배율 5 ± 1% 밖) — 세 확인이 맞지 않는 영수증


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    K.Log(monkeypatch)


def status(rep, name=ROW):
    return B.status(rep, name)


def said(rep, name=ROW):
    return T196.row(rep, name)[1]


def bad_new(codes, d=D, ratio=5.0, rc=BAD_RC, prev_too=()):
    """오늘 새 한국 줄이 영수증이 맞지 않는 채 실린 파일 (파이프라인의 (a) 가 놓친 날) → (cur, prev, final). prev_too: 지난 발행본에도 있던 줄."""
    cur, prev, final = K.gate_pair()
    info = cur["data"]["splitsKr"]
    rows = [[t, d, ratio] for t in codes]
    cur["data"]["splits"] = sorted(cur["data"]["splits"] + rows)
    prev["data"]["splits"] = sorted(prev["data"]["splits"] + [[t, d, ratio] for t in prev_too])
    info["new"] = [x for x in rows if x[0] not in prev_too]
    info["rows"] = info["rows"] + [[t, d, ratio, "split", "20261001000001", "doc", dict(rc)] for t in codes]
    info["n"] = len(info["rows"])
    info["nofile"], info["nofileN"] = [], 0
    prev["data"]["splitsKr"] = {"nofile": []}
    return cur, prev, final


def last_check(cur, prev, rc=()):
    """main 의 차례 그대로: kr_split_last_rows → kr_split_hide_guard → kr_split_blank_rec → corp.json (build_corp 처럼). → (rc 남은 것, 마지막 확인의 줄)."""
    sp = {"splits": cur["data"]["splits"], "splitsKr": cur["data"]["splitsKr"]}
    keep, extra = F.kr_split_last_rows(sp, list(rc), cur["data"]["stocks"], {}, cur["data"]["pxDate"], prev=prev["data"])
    cur["data"]["splits"] = sp["splits"]
    hide = F.kr_split_hide_guard(cur["data"]["stocks"], cur["data"]["splitsKr"], {}, cur["data"]["pxDate"])
    cur["data"][V.KR_SPLIT_BLANK_REC] = F.kr_split_blank_rec(keep, extra + hide)
    B.corp_like_build_corp(cur)
    return keep, extra


def main_order(sp, stocks, px, prev):
    """main 의 차례 그대로 (test_main_wiring_marks_every_stopped_check_as_err_... 이 그 글자를 지켜요): _rc · _rcErr 꺼내기 → 쓰기 앞 마지막 확인 →
    지킴이 → 기록 (어느 것이 멈추면 err). → splitBlank 기록."""
    err, rc, last, hide = False, [], [], []
    try:
        kinfo = sp.get("splitsKr") if isinstance(sp, dict) else None
        rc = list(kinfo.pop("_rc", None) or []) if isinstance(kinfo, dict) else []
        err = bool(kinfo.pop("_rcErr", None)) if isinstance(kinfo, dict) else False
    except Exception:
        err = True
    try:
        rc, last = F.kr_split_last_rows(sp, rc, stocks, {}, px, prev=prev)
    except Exception:
        err = True
    try:
        hide = F.kr_split_hide_guard(stocks, sp.get("splitsKr") if isinstance(sp, dict) else None, {}, px)
    except Exception:
        err = True
    return F.kr_split_blank_rec(rc, last + hide, err=err)


def stock(cur, t):
    return next(x for x in cur["data"]["stocks"] if x["t"] == t)


def leave_numbers(cur, codes):
    """'비움' 줄이 '남은 칸' 으로 볼 종목을 만들어요: nofile 사건과 표시는 맞는데 한 칸 (vol) 이 남았어요 (기록에는 없어요 — 지킴이가 놓친 날)."""
    info = cur["data"]["splitsKr"]
    info["nofile"] = list(info.get("nofile") or []) + [[t, D, 5.0, "nodoc"] for t in codes]
    for t in codes:
        s = stock(cur, t)
        for k in V.PX_BAD_DATA:
            if k != "vol":
                s.pop(k, None)
        s.update(spNo=D, spNoF=list(V.PX_BAD_DATA), vol=33.3)
    B.corp_like_build_corp(cur)


# ── 1. 파이프라인: 쓰기 앞 마지막 확인 ───────────────────────────────────────────────────────────────

def test_row_a_bad_new_row_left_in_the_file_is_dropped_its_event_goes_to_nofile_and_its_stock_is_blanked(monkeypatch):
    log = K.Log(monkeypatch)
    t = B.kr_codes(1)[0]
    cur, prev, final = bad_new([t])
    assert V.kr_split_new_bad(cur["data"]) == [f"{t} {D}"]
    keep, extra = last_check(cur, prev)
    info = cur["data"]["splitsKr"]
    assert extra == [[t, "row", D]] and keep == []
    assert [t, D, 5.0] not in cur["data"]["splits"] and info["new"] == [] and not any(x[0] == t for x in info["rows"])
    assert info["nofile"] == [[t, D, 5.0, "rc"]] and info["nofileN"] == 1 and [t, D, "rc"] in info["out"] and info["outN"] == 1
    assert info["n"] == sum(1 for x in cur["data"]["splits"] if F.kr_split_code(x[0]))
    s = stock(cur, t)
    assert s["spNo"] == D and all(k not in s for k in V.PX_BAD_DATA)
    assert cur["data"]["splitBlank"] == {"v": 1, "n": 1, "rows": [[t, "row", D]]}
    assert log.has("!! 분할 검사 — 쓰기 앞 마지막 확인: 세 확인이 맞지 않아 뺀 새 줄 1", t, "Jack 2026-12-07 답 5")
    assert V.kr_split_new_bad(cur["data"]) == []
    rep = T196.check(cur, prev, final)
    assert not rep.failed, rep.table()
    assert status(rep) == "WARN" and f"이 실행 1종목: {t}" in said(rep) and "남아 있어 쓰기 앞에 뺐어요" in said(rep)
    assert status(rep, HIDE) == "PASS" and "nofile 에 없어요" not in said(rep)


def test_row_the_ratio_comes_from_the_row_and_a_paired_receipt_keeps_both_days():
    t = B.kr_codes(1)[0]
    dp = "2026-10-29"
    rc = {"dl": dp, "shr": 0.2, "px": 0.2 * 0.4, "rule": "auction", "dShr": D, "dPx": dp, "dlOn": "px"}       # 기준가 비가 ½ 밖
    cur, prev, final = bad_new([t], d=dp, ratio=0.2, rc=rc)
    _keep, extra = last_check(cur, prev)
    assert extra == [[t, "row", D]] and cur["data"]["splitsKr"]["nofile"] == [[t, D, 0.2, "rc", dp]]
    assert stock(cur, t)["spNo"] == dp                                                  # 창은 기준가의 날로 (mark_split_nofile 과 같이)
    assert not T196.check(cur, prev, final).failed


def test_row_a_row_without_a_numeric_ratio_is_blanked_but_no_ratio_is_invented():
    t = B.kr_codes(1)[0]
    cur, prev, final = bad_new([t])
    cur["data"]["splitsKr"]["new"] = [[t, D, "5"]]                                      # 배율이 글자 — 관문도 나쁜 새 줄로 봐요
    assert V.kr_split_new_bad(cur["data"]) == [f"{t} {D}"]
    _keep, extra = last_check(cur, prev)
    assert extra == [[t, "row", D]] and cur["data"]["splitsKr"]["nofile"] == []      # 배율을 지어내지 않아요
    assert stock(cur, t)["spNo"] == D and "vol" not in stock(cur, t)                   # 이 실행은 비워요
    # #218 리뷰 N1: 관문의 글이 맞아요 — 그 종목은 비웠어요 ('숫자가 비지 않았을 수 있어요' 가 아니에요) · 세는 수는 그대로 (1종목)
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep) == "WARN" and f"이 실행 1종목: {t}" in said(rep), rep.table()
    assert f"!! nofile 에 없는 줄 1: {t} {D} (그 종목은 그 날짜로 표시하고 비웠어요" in said(rep) and "숫자가 비지 않았을 수 있어요" not in said(rep)
    # 표시가 없는 종목 (비우지 못했을 수 있어요) 은 #211 의 글 그대로
    stock(cur, t).pop("spNo")
    rep = T196.check(cur, prev, final)
    assert f"!! 싣지 않은 새 줄이 nofile 에 없어요 1: {t} {D} (그 종목의 숫자가 비지 않았을 수 있어요)" in said(rep) and "nofile 에 없는 줄" not in said(rep)
    assert status(rep) == "WARN" and f"이 실행 1종목: {t}" in said(rep), rep.table()


def test_row_a_row_already_published_is_never_taken_out_and_the_gate_still_counts_it(monkeypatch):
    log = K.Log(monkeypatch)
    t = B.kr_codes(1)[0]
    cur, prev, final = bad_new([t], prev_too=[t])
    cur["data"]["splitsKr"]["new"] = [[t, D, 5.0]]                                      # 기록은 새 줄이라는데 지난 발행본에 있던 줄
    _keep, extra = last_check(cur, prev)
    assert extra == [] and [t, D, 5.0] in cur["data"]["splits"]
    assert log.has("지난 발행본에 있어 빼지 않은 나쁜 새 줄 1", t)
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep) == "WARN" and "세 확인이 맞지 않는 새 줄이 실렸어요 1" in said(rep), rep.table()


def test_row_a_must_have_bad_row_is_dropped_not_blanked_and_stops_the_publish():
    t = "000660"
    cur, prev, final = bad_new([t])
    _keep, extra = last_check(cur, prev)
    assert extra == [[t, "row", D]] and cur["data"]["splitsKr"]["nofile"] == [[t, D, 5.0, "rc"]]
    assert "spNo" not in stock(cur, t) and stock(cur, t).get("vol") is not None        # 필수 종목은 비우지 않아요 (관문이 발행을 막아요)
    rep = T196.check(cur, prev, final)
    assert status(rep) == "FAIL" and f"필수 종목 1: {t}" in said(rep), rep.table()
    assert status(T196.check(cur, None, final, mode="live")) == "WARN"


@pytest.mark.parametrize("n, want", [(5, "WARN"), (6, "FAIL")])
def test_row_bad_rows_count_toward_the_five(n, want):
    codes = B.kr_codes(n)
    cur, prev, final = bad_new(codes)
    _keep, extra = last_check(cur, prev)
    assert [x[0] for x in extra] == sorted(codes)
    rep = T196.check(cur, prev, final)
    assert status(rep) == want and [r[0] for r in rep.failed] == ([ROW] if want == "FAIL" else []), rep.table()


def test_row_a_bonus_row_is_judged_by_its_own_rule_and_a_dropped_one_is_written_to_the_bonus_record_too(monkeypatch):
    """#205 (무상증자 줄): 무상증자의 세 확인을 지난 줄은 그대로 실려요 (분할 규칙으로 보면 늘 맞지 않아요) · 맞지 않는 줄은 빼고 (row) splitsKr.bonus 에도
    적어요 — new 에서 빼고 held 'rc' · 영수증 ((a) 와 같게 · 기록이 실린 것과 같게)."""
    log = K.Log(monkeypatch)
    good_t, bad_t = B.kr_codes(2)
    d, r = BO.D, BO.R_ODD
    good, bad = BO.bonus_rc(good_t, d, r), BO.bonus_rc(bad_t, d, r, px=round(r * 1.5, 6))
    assert F.kr_split_rc_pass(good) and V.kr_split_receipt_ok(good) and not F.kr_split_rc_pass(bad) and not V.kr_split_receipt_ok(bad)
    cur, prev, final = K.gate_pair()
    info = cur["data"]["splitsKr"]
    cur["data"]["splits"] = sorted(cur["data"]["splits"] + [[good_t, d, r], [bad_t, d, r]])
    info["new"] = [[good_t, d, r], [bad_t, d, r]]
    info["rows"] = info["rows"] + [good, bad]
    info["n"] = sum(1 for x in cur["data"]["splits"] if F.kr_split_code(x[0]))
    info["nofile"], info["nofileN"] = [], 0
    info["bonus"] = {"on": True, "new": [[good_t, d, r], [bad_t, d, r]], "held": [], "rec": [], "heldN": 0, "pend": []}
    prev["data"]["splitsKr"] = {"nofile": []}
    assert V.kr_split_new_bad(cur["data"]) == [f"{bad_t} {d}"]
    keep, extra = last_check(cur, prev)
    assert keep == [] and extra == [[bad_t, "row", d]]
    assert [good_t, d, r] in cur["data"]["splits"] and [bad_t, d, r] not in cur["data"]["splits"] and info["new"] == [[good_t, d, r]]
    assert good in info["rows"] and bad not in info["rows"] and info["nofile"] == [[bad_t, d, r, "rc"]]
    b = info["bonus"]
    assert b["new"] == [[good_t, d, r]] and b["held"] == [[bad_t, d, r, "rc"]] and b["rec"] == [bad] and b["heldN"] == 1
    assert log.has("!! 한국 무상증자 — 쓰기 앞 마지막 확인이 뺀 무상증자 줄 1", f"{bad_t} {d}")
    assert stock(cur, bad_t)["spNo"] == d and stock(cur, good_t).get("spNo") is None
    assert V.kr_split_new_bad(cur["data"]) == []
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep) == "WARN" and f"이 실행 1종목: {bad_t}" in said(rep), rep.table()


def test_link_an_rc_row_whose_event_is_not_in_nofile_blanks_the_stock(monkeypatch):
    log = K.Log(monkeypatch)
    t, u = B.kr_codes(2)
    cur, prev, final = K.gate_pair()
    cur["data"]["splitsKr"].update(nofile=[[u, D, 5.0, "rc"]], nofileN=1)
    prev["data"]["splitsKr"] = {"nofile": []}
    F.mark_split_nofile(cur["data"]["stocks"], cur["data"]["splitsKr"]["nofile"], {})
    keep, extra = last_check(cur, prev, rc=[[t, D], [u, D]])
    assert keep == [[u, D]] and extra == [[t, "link", D]] and cur["data"]["splitsKr"]["nofile"] == [[u, D, 5.0, "rc"]]   # 배율을 모르니 nofile 에는 적지 않아요
    s = stock(cur, t)
    assert s["spNo"] == D and all(k not in s for k in V.PX_BAD_DATA)
    assert cur["data"]["splitBlank"]["rows"] == sorted([[t, "link", D], [u, "rc", D]])
    assert log.has("nofile 에 없어 비운 rc 줄 1", t)
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep) == "WARN" and "nofile 에 없어요" not in said(rep), rep.table()
    assert "이 실행 2종목" in said(rep) and "nofile 에 없어 쓰기 앞에 비웠어요" in said(rep)


def test_link_an_rc_row_near_a_published_row_of_the_same_stock_is_still_blanked_and_counted(monkeypatch):
    """#218 리뷰 S2: 같은 종목의 실린 줄이 10일 안에 있어도 기록에서 빼지 않아요 (배율까지 같은 사건인지 여기서는 몰라요) — 비우고 link 로 세요."""
    log = K.Log(monkeypatch)
    t = B.kr_codes(1)[0]
    cur, prev, final = K.gate_pair(new_kr=(("005930", "2018-05-04", 50.0), (t, "2026-10-23", 5.0)))
    cur["data"]["splitsKr"].update(nofile=[], nofileN=0)
    keep, extra = last_check(cur, prev, rc=[[t, D]])
    assert keep == [] and extra == [[t, "link", D]] and stock(cur, t)["spNo"] == D
    assert cur["data"]["splitBlank"]["rows"] == [[t, "link", D]]
    assert log.has("nofile 에 없어 비운 rc 줄 1", t)
    rep = T196.check(cur, prev, final)
    assert [x[0] for x in rep.failed if "분할" in x[0]] == [] and status(rep) == "WARN" and f"이 실행 1종목: {t}" in said(rep), rep.table()


def test_link_a_must_have_refused_row_near_a_published_row_still_stops_the_publish_as_on_main():
    """#218 리뷰 S2 (그 입력 그대로): splits [005930 2026-10-25 ×2] · nofile 없음 · rc [005930 2026-10-30] — main 의 기록은 005930 을 적어 발행을 막아요.
    배율이 다를 수 있으니 같은 사건으로 보지 않고 기록에 남겨요 (필수 종목은 비우지 않아요) → 그대로 실패."""
    cur, prev, final = K.gate_pair()
    before = copy.deepcopy(stock(cur, "005930"))
    sp = {"splits": [["005930", "2026-10-25", 2.0]], "splitsKr": {"nofile": []}}
    keep, extra = F.kr_split_last_rows(sp, [["005930", "2026-10-30"]], cur["data"]["stocks"], {}, cur["data"]["pxDate"])
    assert keep == [] and extra == [["005930", "link", "2026-10-30"]] and stock(cur, "005930") == before
    assert sp["splits"] == [["005930", "2026-10-25", 2.0]]
    for rec in (F.kr_split_blank_rec(keep, extra), F.kr_split_blank_rec([["005930", "2026-10-30"]], [])):   # 이 가지 · main (#211)
        c = copy.deepcopy(cur)
        c["data"][V.KR_SPLIT_BLANK_REC] = rec
        rep = T196.check(c, prev, final)
        assert [x[0] for x in rep.failed] == [ROW] and "필수 종목 1: 005930" in said(rep), (rec, rep.table())


def test_a_clean_day_changes_nothing(monkeypatch):
    log = K.Log(monkeypatch)
    cur, prev, final = K.gate_pair()
    cur["data"]["splitsKr"].update(nofile=[], nofileN=0)
    before = copy.deepcopy(cur)
    keep, extra = F.kr_split_last_rows({"splits": cur["data"]["splits"], "splitsKr": cur["data"]["splitsKr"]}, [], cur["data"]["stocks"], {},
                                       cur["data"]["pxDate"], prev=prev["data"])
    assert keep == [] and extra == [] and cur == before
    assert log.has("· 분할 검사 — 쓰기 앞 마지막 확인: 고칠 것 없음")
    assert F.kr_split_last_rows({"splits": []}, [["000010", D]], [], {}, "2026-10-30") == ([["000010", D]], [])   # splitsKr 없음: 할 일이 없어요
    with pytest.raises(ValueError):
        F.kr_split_last_rows({"splits": [], "splitsKr": {"nofile": "x"}}, [], [], {}, "2026-10-30")   # 읽을 수 없으면 멈춰요 (main 이 err 로)


def test_rec_a_broken_record_row_is_rewritten_and_an_unnamed_one_is_dropped_and_counted(monkeypatch):
    log = K.Log(monkeypatch)
    today = F.today_kst().isoformat()
    rec = F.kr_split_blank_rec([["000010", "2026-02-30"], ["000020", D]], [["000030", "why", D], ["000040", "left", None], [None, "nf", D]])
    assert rec["rows"] == sorted([["000010", "rec", today], ["000020", "rc", D], ["000030", "rec", today], ["000040", "rec", today]])
    assert rec["n"] == 4 and "err" not in rec and rec["drop"] == 1                       # 코드가 없는 줄: 빼고 수를 적어요 (Jack 2026-12-08 답 2)
    assert log.has("!! 분할 검사로 비운 종목: 기록 줄 4 의 모양이 관문의 규칙에 맞지 않아요", "000010", "종목 코드가 없는 1 은 빼고 적었어요",
                   "[None, 'nf', '" + D + "']")                                       # 뺀 줄을 로그에 보여요 (#218 리뷰 NIT)
    assert V._blank_rec({"splitBlank": rec})[1] == []
    # #218 리뷰 B1 · S1: 코드를 읽을 수 있는 줄은 빼지 않고 rec 로 다시 적어 그 종목을 세요 (필수 종목이면 관문이 발행을 막아요)
    for raw in ([[5930, D]], ["005930"], [{"t": "005930"}], [[["005930"], D]], [[5930.0, D]], ["5930"], [["5930", D]], [" 005930 "]):
        assert F.kr_split_blank_rec(raw, []) == {"v": 1, "n": 1, "rows": [["005930", "rec", today]]}, raw
    assert F.kr_split_blank_rec([[0, D], [True, D], [1234567, D], [[], D]], []) == {"v": 1, "n": 0, "rows": [], "drop": 4}
    # #218 2차 리뷰 S-1: 코드 꼴이 아닌 글자 ("None" · 빈칸 · "rec" · "²") 는 종목이 아니에요 — 한 줄씩 셉니다 (하나로 합치지 않아요)
    assert F.kr_split_blank_rec(["None", "   ", "rec", "²", {"t": "x"}, [5930.5, D]], []) == {"v": 1, "n": 0, "rows": [], "drop": 6}
    assert "err" not in F.kr_split_blank_rec([["000010", D + "T00:00"]], [["000020", "row", D], ["000030", "link", D]])


def _six(s):
    return "0" * (6 - len(s)) + s if s and len(s) < 6 and all(ch in "0123456789" for ch in s) else s


def _strict(x, depth):
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, str):
        s = _six(x.strip())
        return s if len(s) == 6 and s[0] in "0123456789" and all(ch in "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ" for ch in s) else None
    if isinstance(x, float) and x == x and x not in (float("inf"), float("-inf")) and x == int(x):
        x = int(x)
    if isinstance(x, int):
        return str(x).zfill(6) if 0 < x < 10 ** 6 else None
    if depth >= 2:
        return None
    if isinstance(x, (list, tuple)):
        return _strict(x[0], depth + 1) if len(x) else None
    return _strict(x.get("t"), depth + 1) if isinstance(x, dict) else None


def _code(x):
    """시험 쪽 코드 읽기 (파이프라인 · 관문과 따로 적어요 · #218 리뷰 B1 · S1 · 2차 S-1): 목록 줄의 첫 칸이 빈칸이 아닌 글자면 그 글자 (1 ~ 5자리 숫자는
    0 을 채워 6자리) · 그 밖의 모양 (줄 자체 · {"t"} · 겹친 목록 · 숫자) 은 한국 종목 코드 꼴일 때만 · 두 겹까지."""
    if isinstance(x, (list, tuple)) and x and isinstance(x[0], str) and x[0]:
        return _six(x[0])
    return _strict(x, 0)


def test_rec_the_record_always_fits_the_gates_shape_on_many_inputs():
    rnd = random.Random(20261207)
    junk = [None, 5, "", "x", "2026-02-30", D, D + "T09:00", ["005930"], "000010"]
    whole = [None, "005930", "", 5930, 0, True, {"t": "000020"}, {"x": 1}, [], [["000660"], D], [[[]], D], 1.5,   # 줄 전체가 틀린 모양 (#218 리뷰 S4)
             "None", "   ", "rec", "5930", 5930.0, "²", " 005930 ", ["5930", D], {"t": "None"}, [" ", D]]              # 2차 리뷰 S-1 · NIT 1
    for v in whole + junk:
        assert F._kr_blank_code(v) == V.blank_row_code(v) == _code(v), v             # 파이프라인 · 관문 · 시험이 같은 코드를 읽어요
    for _ in range(3000):
        rc = [[rnd.choice(["000010", "005930", 5, None, ""]), rnd.choice(junk)][:rnd.choice([1, 2, 2, 2])] for _ in range(rnd.randint(0, 4))]
        hide = [[rnd.choice(["000020", "000660", None]), rnd.choice(list(V.KR_SPLIT_BLANK_WHY) + ["x", None]), rnd.choice(junk)]
                for _ in range(rnd.randint(0, 4))]
        rc += [rnd.choice(whole) for _ in range(rnd.choice([0, 0, 1, 2]))]
        hide += [rnd.choice(whole) for _ in range(rnd.choice([0, 0, 1]))]
        err = rnd.random() < 0.1
        rec = F.kr_split_blank_rec(rc, hide, err=err)
        assert V._blank_rec({"splitBlank": rec})[1] == [], rec                          # 관문의 모양 규칙에 늘 맞아요
        named = [c for c in map(_code, rc + hide) if c is not None]
        assert {x[0] for x in rec["rows"]} == set(named)                                # 코드를 읽을 수 있는 종목은 모두 남아요
        assert rec.get("err", False) is err                                             # 코드가 없는 줄은 err 가 아니에요 (Jack 2026-12-08 답 2)
        assert rec.get("drop", 0) == len(rc + hide) - len(named)                       # 뺀 줄의 수를 늘 적어요 (관문이 세요)
        codes, un, _n, ok = V.kr_split_blank_codes({"splitBlank": rec})                # 관문 쪽: 같은 종목 · 같은 수 (#218 리뷰 S4)
        assert ok and set(codes) == set(named) and un == len(rc + hide) - len(named), rec


# ── 2. 검사 자체가 멈추면: 파이프라인이 err 로 적어요 ───────────────────────────────────────────────

def test_the_a_check_erroring_on_a_row_drops_it_blanks_the_stock_and_marks_the_run(monkeypatch):
    log = K.Log(monkeypatch)
    t = B.kr_codes(1)[0]
    _rows, info = B.run_ok_row(t)
    assert "_rcErr" not in info                                                         # 대조: 맞는 날에는 없어요

    def boom(_x):
        raise ZeroDivisionError("시험")
    monkeypatch.setattr(F, "kr_split_rc_pass", boom)
    rows, info = B.run_ok_row(t)
    assert rows == [] and info["nofile"] == [[t, D, 5.0, "rc"]] and info["_rc"] == [[t, D]] and info["_rcErr"] == 1
    assert log.has("!! 한국 주식 분할 — 새 줄의 영수증을 보다 검사가 오류로 멈춘 줄 1", t, "ZeroDivisionError", "관문이 발행을 막아요")
    assert "_rcErr" not in F.UNITS["splitsKr"]


def test_main_wiring_marks_every_stopped_check_as_err_and_the_last_check_runs_before_the_guard():
    main = inspect.getsource(F.main)
    i_pop = main.index('split_rc = list(kinfo.pop("_rc", None) or [])')
    i_err = main.index('split_blank_err = bool(kinfo.pop("_rcErr", None)) if isinstance(kinfo, dict) else False')
    i_mark = main.index('mark_split_nofile(kr, nf, kmeta.get("_winAll") or {})')
    i_last = main.index('split_rc, split_last = kr_split_last_rows(sp_fields, split_rc, kr + us + bonds + funds, kmeta.get("_winAll") or {}, '
                        'kmeta["pxDate"], prev=prev)')
    i_guard = main.index('split_hide = kr_split_hide_guard(kr + us + bonds + funds, kinfo, kmeta.get("_winAll") or {}, kmeta["pxDate"])')
    i_rec = main.index("split_blank = kr_split_blank_rec(split_rc, split_last + split_hide, err=split_blank_err)")
    assert i_pop < i_err < i_mark < i_last < i_guard < i_rec < main.index("add_percentiles(kr)") < main.index("corp = build_corp(")
    body = main[i_pop - 300:i_rec]
    assert body.count("split_blank_err = True") == 3 and "except Exception:\n" not in body   # 꺼내기 · 마지막 확인 · 지킴이 — 모두 err
    assert body.count("관문이 발행을 막아요") >= 3


# ── 3. 관문: 함께 세요 ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("rec_n, left_n, want", [(0, 1, "WARN"), (4, 1, "WARN"), (5, 1, "FAIL"), (0, 6, "FAIL")])
def test_numbers_left_behind_count_with_the_record(rec_n, left_n, want):
    codes = B.kr_codes(rec_n + left_n)
    rc, left = codes[:rec_n], codes[rec_n:]
    cur, prev, final, _h = B.published([[t, D, 5.0, "rc"] for t in rc], rc=[[t, D] for t in rc])
    leave_numbers(cur, left)
    rep = T196.check(cur, prev, final)
    assert status(rep) == want, rep.table()
    assert status(rep, HIDE) == "WARN" and [r[0] for r in rep.failed] == ([ROW] if want == "FAIL" else []), rep.table()   # '비움' 줄은 그대로 경고만
    assert f"분할 숫자가 남았어요 {left_n}" in said(rep) and said(rep).startswith(f"이 실행 {rec_n}종목")
    if want == "FAIL":
        assert f"{rec_n + left_n}종목 > {V.KR_SPLIT_BLANK_MAX}" in said(rep)
        assert status(T196.check(cur, None, final, mode="live")) == "WARN"


def test_a_number_left_in_corp_json_only_counts_too():
    t = B.kr_codes(1)[0]
    cur, prev, final, _h = B.published([[t, D, 5.0, "nodoc"]])
    next(c for c in cur["corp"]["companies"] if c["t"] == t)["vol"] = 33.3
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep) == "WARN" and f"분할 숫자가 남았어요 1: {t}" in said(rep), rep.table()


def test_a_must_have_with_a_number_left_behind_stops_the_publish():
    t = "005380"
    cur, prev, final, _h = B.published([])
    s = stock(cur, t)
    s.update(spNo=D, spNoF=list(V.PX_BAD_DATA))                                         # 표시는 있는데 숫자가 남았어요 (필수 종목 · nofile 에는 없어요)
    rep = T196.check(cur, prev, final)
    assert [r[0] for r in rep.failed] == [ROW], rep.table()                            # main: '비움' 줄의 경고뿐이라 발행했어요
    assert status(rep) == "FAIL" and f"필수 종목 1: {t}" in said(rep), rep.table()
    assert status(rep, HIDE) == "WARN"
    assert status(T196.check(cur, None, final, mode="live")) == "WARN"


@pytest.mark.parametrize("n, want", [(1, "WARN"), (6, "FAIL")])
def test_bad_new_rows_left_in_the_file_count(n, want):
    codes = B.kr_codes(n)
    cur, prev, final = bad_new(codes)
    cur["data"][V.KR_SPLIT_BLANK_REC] = F.kr_split_blank_rec([], [])                    # 마지막 확인을 건너뛴 날
    rep = T196.check(cur, prev, final)
    assert status(rep) == want and [r[0] for r in rep.failed] == ([ROW] if want == "FAIL" else []), rep.table()
    assert f"세 확인이 맞지 않는 새 줄이 실렸어요 {n}" in said(rep)


def test_a_must_have_bad_new_row_left_in_the_file_stops_the_publish():
    cur, prev, final = bad_new(["000660"])
    cur["data"][V.KR_SPLIT_BLANK_REC] = F.kr_split_blank_rec([], [])
    rep = T196.check(cur, prev, final)
    assert status(rep) == "FAIL" and "필수 종목 1: 000660" in said(rep), rep.table()


@pytest.mark.parametrize("rows, n, want, why", [
    ([["T", "why", D]], 1, "WARN", "rows 모양이 잘못됐어요"),                              # 모르는 까닭 — 그 종목은 세요
    ([["T", "rc", "2026-02-30"]] * 1, 1, "WARN", "rows 모양이 잘못됐어요"),
    ([["005930", "x", D]], 1, "FAIL", "필수 종목 1: 005930"),                             # main: 모양이 틀린 줄이라 세지 않아 경고였어요
    ("six", 6, "FAIL", "6종목 > 5"),
    ([["T", "rc", D]], 6, "FAIL", "6종목 > 5"),                                            # 기록의 n 이 더 크면 n
])
def test_broken_record_rows_are_counted(rows, n, want, why):
    codes = B.kr_codes(6)
    if rows == "six":
        rows = [[t, "why", D] for t in codes]
    rows = [[codes[0] if x[0] == "T" else x[0]] + list(x[1:]) for x in rows]
    cur, prev, final, _h = B.published([])
    cur["data"][V.KR_SPLIT_BLANK_REC] = {"v": 1, "n": n, "rows": rows}
    rep = T196.check(cur, prev, final)
    assert status(rep) == want and why in said(rep) and "기록 모양이 잘못됐어요" in said(rep), rep.table()
    assert status(T196.check(cur, None, final, mode="live")) == "WARN"


# ── 4. 관문: 검사 자체가 멈추면 실패 (사이트 점검은 경고) ───────────────────────────────────────────

@pytest.mark.parametrize("rec, why", [
    ([], "기록을 읽을 수 없어요 (객체가 아니에요)"),
    ({"v": 1, "n": 0, "rows": "x"}, "기록을 읽을 수 없어요"),
    ({"v": 1, "n": 0}, "기록을 읽을 수 없어요"),
    ({"v": 1, "n": 0, "rows": [], "err": True}, "비우는 단계가 오류로 멈췄어요"),
])
def test_an_unreadable_record_or_a_stopped_check_stops_the_publish(rec, why):
    cur, prev, final, _h = B.published([])
    cur["data"][V.KR_SPLIT_BLANK_REC] = rec
    rep = T196.check(cur, prev, final)
    assert status(rep) == "FAIL" and why in said(rep) and "Jack 2026-12-07 답 5" in said(rep), rep.table()
    assert [r[0] for r in rep.failed] == [ROW], rep.table()
    live = T196.check(cur, None, final, mode="live")
    assert status(live) == "WARN" and why in said(live)



@pytest.mark.parametrize("rec, unnamed", [
    ({"v": 1, "n": 1, "rows": [[None, "rc", D]]}, 1),
    ({"v": 1, "n": 1, "rows": [None]}, 1),
    ({"v": 1, "n": 1, "rows": [{"x": "005930"}, [True, "rc", D]]}, 2),
    ({"v": 1, "n": 0, "rows": [], "drop": 1}, 1),
    ({"v": 1, "n": 0, "rows": [], "drop": 5}, 5),
])
def test_a_record_row_with_no_stock_code_is_dropped_with_a_loud_warning_under_the_standing_rule(rec, unnamed):
    """Jack 2026-12-08 답 2: "A single row naming a stock with no code is dropped with a loud warning, under the standing rule." 멈추지 않고
    크게 경고 · 한 줄을 1종목으로 세요 (5종목 이하면 경고)."""
    cur, prev, final, _h = B.published([])
    cur["data"][V.KR_SPLIT_BLANK_REC] = rec
    rep = T196.check(cur, prev, final)
    assert status(rep) == "WARN" and f"!! 종목 코드가 없는 기록 줄 {unnamed} — 어느 종목인지 몰라 한 줄을 1종목으로 셌어요" in said(rep), rep.table()
    assert ROW not in [r[0] for r in rep.failed], rep.table()


@pytest.mark.parametrize("row", ["005930", [5930, "rc", D], {"t": "005930"}, [["005930"], "rc", D], [{"t": 5930}],
                                 [5930.0, "rc", D], ["5930", "rc", D], "5930"])                    # 2차 리뷰 NIT 1
def test_a_record_row_whose_code_can_be_read_still_counts_that_stock_and_a_must_have_stops_the_publish(row):
    """#218 리뷰 B1 · S1: 코드 글자만인 줄 · 0 을 잃은 정수 코드 · {"t"} · 한 겹 더 싼 코드는 '코드가 없는 줄' 이 아니에요 — 그 종목으로 세어 필수 종목이면
    실패 (Jack 2026-12-07 답 5: 망가진 기록도 필수 종목이면 멈춰요). 필수 종목이 아니면 이름과 경고."""
    cur, prev, final, _h = B.published([])
    cur["data"][V.KR_SPLIT_BLANK_REC] = {"v": 1, "n": 1, "rows": [row]}
    rep = T196.check(cur, prev, final)
    assert status(rep) == "FAIL" and "필수 종목 1: 005930" in said(rep) and "종목 코드가 없는" not in said(rep), rep.table()
    assert [r[0] for r in rep.failed] == [ROW], rep.table()
    cur["data"][V.KR_SPLIT_BLANK_REC] = {"v": 1, "n": 1, "rows": ["000010"]}
    rep = T196.check(cur, prev, final)
    assert status(rep) == "WARN" and "000010" in said(rep) and "종목 코드가 없는" not in said(rep), rep.table()


@pytest.mark.parametrize("rec", [
    {"v": 1, "n": 0, "rows": [], "drop": 6},                                                   # 코드 없는 줄 6 = 6종목
    {"v": 1, "n": 5, "rows": [[c, "rc", D] for c in ("000010", "000020", "000030", "000040", "000050")], "drop": 1},   # 5종목 + 코드 없는 줄 1
    {"v": 1, "n": 5, "rows": [[c, "rc", D] for c in ("000010", "000020", "000030", "000040", "000050")] + [[None, "rc", D]]},
    {"v": 1, "n": 0, "rows": ["rec"] * 6},                                                     # 2차 리뷰 S-1: 코드 꼴이 아닌 글자 6줄 = 6종목 ("None" 은 글자 점검 줄이 따로 막아요)
    {"v": 1, "n": 0, "rows": ["   "] * 3 + [{"t": "rec"}] * 3},
])
def test_rows_with_no_stock_code_count_toward_more_than_5_in_one_run(rec):
    cur, prev, final, _h = B.published([])
    cur["data"][V.KR_SPLIT_BLANK_REC] = rec
    rep = T196.check(cur, prev, final)
    assert status(rep) == "FAIL" and f"> {V.KR_SPLIT_BLANK_MAX}" in said(rep), rep.table()
    assert [r[0] for r in rep.failed] == [ROW], rep.table()


def test_a_drop_count_of_the_wrong_shape_is_a_shape_warning_and_still_counts():
    """#218 리뷰 S2: 파이프라인은 뺀 줄이 있을 때만 drop 을 적어요 — 모양이 틀린 drop 도 줄여 세지 않아요 (적어도 1)."""
    for bad, n in ((0, 1), (-1, 1), (True, 1), (False, 1), ("2", 2), ("x", 1), (1.5, 2), (1.0, 1), (float("inf"), V.KR_SPLIT_BLANK_MAX + 1),
                   (float("nan"), 1), ([], 1), (None, 1), ({}, 1), ("0", 1), ("²", 1), ("1" * 5000, 1)):   # 2차 리뷰 NIT 2: 멈추지 않아요
        assert "drop 모양이 잘못됐어요" in V._blank_rec({V.KR_SPLIT_BLANK_REC: {"v": 1, "n": 0, "rows": [], "drop": bad}})[1], bad
        assert V.blank_drop_count(bad) == n, bad
        assert V.kr_split_blank_codes({V.KR_SPLIT_BLANK_REC: {"v": 1, "n": 0, "rows": [], "drop": bad}})[1] == n, bad
    cur, prev, final, _h = B.published([])
    cur["data"][V.KR_SPLIT_BLANK_REC] = {"v": 1, "n": 5, "rows": [[c, "rc", D] for c in ("000010", "000020", "000030", "000040", "000050")],
                                         "drop": 1.0}                               # 5종목 + 모양이 틀린 drop 1 = 6종목 (리뷰어의 입력)
    rep = T196.check(cur, prev, final)
    assert status(rep) == "FAIL" and f"> {V.KR_SPLIT_BLANK_MAX}" in said(rep), rep.table()


def test_the_runs_summary_line_counts_the_dropped_rows():
    """#218 리뷰 S3: 실행 기록의 요약 줄도 뺀 줄을 세요 (관문과 같은 수 · 6종목부터 '발행을 막아요')."""
    rec = F.kr_split_blank_rec([], [[None, "nf", D]] * 6)
    line = F.kr_split_blank_line(rec, [])
    assert line.startswith("  !! 분할 검사로 비운 종목: 6") and "종목 코드가 없어 뺀 줄 6" in line and "5종목을 넘어 관문이 발행을 막아요" in line, line
    line = F.kr_split_blank_line(F.kr_split_blank_rec([], [[None, "nf", D]]), [])
    assert line.startswith("  !! 분할 검사로 비운 종목: 1") and "넘어 관문이 발행을 막아요" not in line, line          # 2차 리뷰 NIT 3
    assert F.kr_split_blank_line(F.kr_split_blank_rec([], []), []) == "· 분할 검사로 비운 종목: 0"

@pytest.mark.parametrize("target", ["_check_kr_split_blank", "kr_split_blank_codes", "kr_split_new_bad", "kr_split_hide_items"])
def test_the_row_stopping_while_it_reads_stops_the_publish(monkeypatch, target):
    cur, prev, final, _h = B.published([])                                              # 깨끗한 기록 (main: 통과)

    def boom(*a):
        raise RuntimeError("시험")
    monkeypatch.setattr(V, target, boom)
    rep = T196.check(cur, prev, final)
    assert status(rep) == "FAIL" and "확인하다 멈췄어요 (RuntimeError)" in said(rep), rep.table()
    assert status(T196.check(cur, None, final, mode="live")) == "WARN"


def test_what_stays_a_warning(monkeypatch):
    """'비움' 줄 · 한국 주식 분할 줄 (src err 인 파일 포함) 은 그대로 경고만 — 그 줄이 읽다 멈춰도. (자료를 받는 단계가 멈춘 날을 main 의 차례로 돌려
    보는 것은 아래 test_a_failed_download_step_still_only_warns_through_mains_order — #218 리뷰 B1)"""
    t = B.kr_codes(1)[0]
    cur, prev, final, _h = B.published([[t, D, 5.0, "nodoc"]])
    cur["data"]["splitsKr"]["src"] = "err"                                             # 한국 분할 단계가 멈춰 지난 줄을 이은 날 (자료 쪽)
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep, V.KR_SPLITS_ROW) == "WARN" and status(rep) == "PASS", rep.table()
    assert "확인하다 오류로 멈춰 지난 줄만 이었어요" in said(rep, V.KR_SPLITS_ROW)
    monkeypatch.setattr(V, "kr_split_hide_problems", lambda *a: 1 / 0)
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep, HIDE) == "WARN" and "읽다 멈췄어요 (ZeroDivisionError)" in said(rep, HIDE), rep.table()
    monkeypatch.setattr(V, "_check_kr_splits", lambda *a: 1 / 0)
    rep = T196.check(cur, prev, final)
    assert not rep.failed and status(rep, V.KR_SPLITS_ROW) == "WARN", rep.table()


@pytest.mark.parametrize("salvage", [False, True])
def test_a_failed_download_step_still_only_warns_through_mains_order(monkeypatch, salvage):
    """#218 리뷰 B1: 한국 분할 단계가 오류로 멈춘 날은 자료를 받는 단계가 멈춘 것 (Jack 답 5 의 '검사' 가 아니에요) — main 의 차례 그대로 돌려도 기록에
    err 가 없고 분할 줄은 실패하지 않아요 ('한국 주식 분할' 줄이 경고해요). salvage False: 지난 발행본을 이은 날 (kr_splits_carry · nofile 있음) ·
    True: 그것마저 멈춰 영수증만 이은 날 (#205 리뷰 N2 의 kr_splits_salvage · {v, src err, rows} · nofile 칸 없음 — 지킴이처럼 할 일이 없어요).
    test_kr_bonus_on.test_n2_when_the_carry_also_stops_the_published_bonus_receipts_still_go_out 의 픽스처 그대로."""
    K.Log(monkeypatch)
    t, r = BO.kr_code(), 1.780175
    rc = BO.bonus_rc(t, r=r)
    kept = (("005930", "2018-05-04", 50.0), (t, BO.D, r))
    cur, prev, final = K.gate_pair(new_kr=kept, prev_kr=kept)
    prev["data"]["splitsKr"] = {**cur["data"]["splitsKr"], "rows": [["005930", "2018-05-04", 50.0, "fixed", "SPLIT_OVERRIDES", "fixed"], rc]}
    sp = {k: v for k, v in cur["data"].items() if k.startswith("splits") and k != "splitsKr"}
    if salvage:
        monkeypatch.setattr(F, "kr_splits_carry", lambda *a, **k: 1 / 0)
    out = F.kr_splits_step_carry(sp, prev["data"], dt.date(2026, 10, 31))
    assert out["splitsKr"]["src"] == "err" and ("nofile" in out["splitsKr"]) is not salvage
    rec = main_order(out, cur["data"]["stocks"], cur["data"]["pxDate"], prev["data"])
    assert rec == {"v": 1, "n": 0, "rows": []}, rec                                     # err 없음 (round 1 의 이 PR: salvage 날 err → 발행하지 않았어요 · main 은 경고만)
    cur["data"].update(splits=out["splits"], splitsKr=out["splitsKr"])
    cur["data"][V.KR_SPLIT_BLANK_REC] = rec
    for mode, pv in (("publish", prev), ("live", None)):
        rep = T196.check(cur, pv, final, mode=mode)
        assert not [x for x in rep.failed if "분할" in x[0]] and status(rep) == "PASS", rep.table()
        assert status(rep, V.KR_SPLITS_ROW) == "WARN" and "오류로 멈춰" in said(rep, V.KR_SPLITS_ROW), rep.table()
    # nofile 이 있는데 목록이 아니면 검사가 멈춘 것 (main 이 err 로 · 관문이 발행을 막아요)
    bad = {"splits": list(out["splits"]), "splitsKr": {**out["splitsKr"], "nofile": "x"}}
    assert main_order(bad, cur["data"]["stocks"], cur["data"]["pxDate"], prev["data"]).get("err") is True
    # splits 칸이 없어도 멈추지 않아요 (칸을 만들지도 않아요)
    none = {"splitsKr": {"nofile": [], "new": []}}
    assert F.kr_split_last_rows(none, [], [], {}, cur["data"]["pxDate"]) == ([], []) and "splits" not in none


@pytest.mark.parametrize("mode", ["publish", "live"])
def test_an_old_file_without_the_record_still_passes(mode):
    """머지 직후의 배포 · 감시가 보는 사이트 파일 (splitBlank 없음): 남은 숫자 · 나쁜 새 줄이 있어도 이 줄은 예전처럼 통과 (그 둘은 다른 줄이 경고해요)."""
    t, u = B.kr_codes(2)
    cur, prev, final = bad_new([u])
    leave_numbers(cur, [t])
    rep = T196.check(cur, prev if mode == "publish" else None, final, mode=mode)
    assert status(rep) == "PASS" and "splitBlank 없음" in said(rep), rep.table()
    assert not [r for r in rep.failed if "분할" in r[0]], rep.table()
    assert status(rep, HIDE) == "WARN"


# ── 5. main 에서 실패하던 것은 그대로 실패해요 ─────────────────────────────────────────────────────

def _main_rule_fails(data, mode):
    """main (13009e1b) 의 '분할 검사로 비운 종목' 줄이 실패하던 조건 그대로: 발행 때 (사이트 점검이 아닐 때) 기록의 읽을 수 있는 줄 (모양 · 까닭 rc · nf ·
    left · 날짜) 의 종목에 필수 종목이 있거나 6종목 이상 (그 밖에는 실패가 없었어요 — 멈춰도 경고)."""
    if mode == "live" or not isinstance(data, dict) or "splitBlank" not in data or not isinstance(data["splitBlank"], dict):
        return False
    rows = data["splitBlank"].get("rows")
    ok = [x for x in rows if isinstance(x, list) and len(x) == 3 and isinstance(x[0], str) and x[0] and x[1] in ("rc", "nf", "left")
          and isinstance(x[2], str) and V._iso_day(x[2])] if isinstance(rows, list) else []
    codes = {x[0] for x in ok}
    return bool(codes & set(V.KR_SPLIT_MUST)) or len(codes) > 5


def test_nothing_that_failed_on_main_passes_now():
    rnd = random.Random(1207)
    pool = B.kr_codes(8) + ["005930", "000660"]
    seen = {"both": 0, "new only": 0, "neither": 0}
    for _ in range(400):
        cur, prev, final, _h = B.published([])
        rows = []
        for _ in range(rnd.randint(0, 8)):
            rows.append(rnd.choice([[rnd.choice(pool), rnd.choice(["rc", "nf", "left", "row", "x"]), rnd.choice([D, "2026-02-30"])],
                                    [rnd.choice(pool), "rc", D], [None, "rc", D], "x"]))
        rec = rnd.choice([{"v": 1, "n": len({x[0] for x in rows if isinstance(x, list)}), "rows": rows}, {"v": 1, "n": rnd.randint(0, 9), "rows": rows},
                          {"v": 2, "n": 0, "rows": rows}, [], {"v": 1, "n": 0, "rows": rows, "err": rnd.choice([True, 1])}])
        cur["data"][V.KR_SPLIT_BLANK_REC] = rec
        mode = rnd.choice(["publish", "publish", "live"])
        rep = T196.check(cur, prev if mode == "publish" else None, final, mode=mode)
        old, new = _main_rule_fails(cur["data"], mode), status(rep) == "FAIL"
        assert new or not old, (rec, mode, rep.table())
        seen["both" if old and new else "new only" if new else "neither"] += 1
    assert min(seen.values()) > 20, seen
