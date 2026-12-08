# -*- coding: utf-8 -*-
"""공시로 확인하지 못한 분할 (splitsKr.nofile) 은 나이와 상관없이 이어요 (#219 리뷰 · 2026-12-07).

#219 부터 2.0 은 nofile 의 어느 날이든 그 전에 산 한국 보유 종목을 합계에서 빼요 (src/v2/spheld.js). 그런데 파이프라인은 3년 40일
(KR_SPLIT_NOFILE_KEEP_DAYS · 1,135일) 보다 오래된 줄을, 그날 실행이 DART 보관본으로 다시 판정할 때만 이었어요. 판정하지 못한 날 (한국 분할 단계가
멈추고 이은 날 · DART 보관본을 잃은 날 · KR_SPLIT_TAG 를 바꾼 날 · 오늘 목록에 없는 종목) 에는 그 줄이 빠지고, 관문 '이어짐' 줄은 그것을 '오래됨'
까닭으로 보아 경고하지 않았어요 — 그 발행본부터 2015년에 산 HMM 이 7배 적은 주식 수로 다시 세어졌어요. 12-05 발행본의 15줄 중 13줄이 그만큼 오래됐어요.
단계가 지난 발행본마저 잇지 못한 날 (kr_splits_step_carry 의 마지막 길) 에는 목록이 통째로 빠졌어요. 이제:
(a) 판정하지 않은 보통 날 · (b) kr_splits_carry · (c) 마지막 길 · (d) 오늘 목록에 없는 종목 — 오래된 줄도 그대로 이어요
(e) 확인된 사건 (실린 줄 · 고정 표) 은 예전처럼 빠져요
(f) 비우기 (mark_split_nofile · 쓰기 앞 다시 보기) 는 바꾸지 않았어요 — 창을 아는 종목에서 오래된 줄은 표시하거나 비우는 것이 없어요 (창을 모르는
    종목은 다시 판정하는 보통 날처럼 통째로 비워요: 그날 목록에도 같은 줄이 있어요)
(g) 관문 '이어짐' 줄 (경고만): 오래된 줄이 까닭 없이 사라지면 이제 경고해요 (실패 줄이 아니에요) · 확인돼 빠지면 통과
(h) 지난 발행본에 없는 오래된 사건은 보관본의 판정으로 실려요 (예전 그대로)
(i) 앱까지: 이은 날의 data.json 으로도 2.0 이 그 분할 전에 산 보유 종목을 빼요
회사 · 숫자는 시험용으로 지어냈어요 (저장소의 data.json 을 읽는 마지막 시험만 빼고 — 종목 이름 없이 줄마다).
"""
import datetime as dt
import json
import os
import shutil
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import test_kr_splits as K  # noqa: E402
import test_v196a_fxhist_splits as T196  # noqa: E402

TODAY = dt.date(2026, 12, 8)
OLD = ["000010", "2019-03-04", 5.0, "nodoc"]                 # 3년 40일보다 오래됨 (시계열 앞)
OLD2 = ["000020", "2017-06-12", 0.2, "gone", "2017-06-14"]   # 오래된 두 날 사건 (기준가의 날)
YOUNG = ["000020", "2026-11-02", 5.0, "nodoc"]               # 시계열 안
AWAY = ["000099", "2018-01-15", 5.0, "unread"]               # 오늘 목록에 없는 종목의 오래된 줄
STAY = ["000099", "2026-10-01", 5.0, "unread"]               # 오늘 목록에 없는 종목의 최근 줄 (main 도 이어요 — 아래 (e) 의 '남는 줄')
CUT = {"y": "2025-11-20", "q": "2026-08-25", "m": "2026-10-23", "s": "2023-10-10"}


def seed_split(t, d, r=5.0):
    return F._kr_cand(t, d, 5000.0 * r, 5000.0, 1_000_000.0, 1_000_000.0 * r, "seed")


def prev_of(*nofile, splits=(), rows=()):
    return {"splits": [list(x) for x in splits], "splitsKr": {"v": 2, "rows": [list(x) for x in rows], "nofile": [list(x) for x in nofile],
                                                              "nofileN": len(nofile), "runNew": []}}


def keys(nf):
    return sorted((x[0], x[1]) for x in nf)


def test_the_age_cut_is_gone_from_the_nofile_carry():
    """가드: 세 곳 (kr_splits_carry · _kr_splits_fields 가 지난 발행본의 줄을 잇는 곳 · 마지막 길) 어디에도 nofile 을 나이로 자르는 식이 없어요."""
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    carry = src[src.index("def kr_splits_carry("):src.index("def _kr_splits_fields(")]
    assert "timedelta(days=KR_SPLIT_NOFILE_KEEP_DAYS)" not in carry and "nf = kr_prev_nofile(prev)" in carry
    fields = src[src.index("def _kr_splits_fields("):src.index("def kr_splits_step(")]
    i = fields.index("for x in kr_prev_nofile(prev):")
    assert "keep_from" not in fields[i:i + 700] and "if k in nofile or k in judged:" in fields[i:i + 700]


# ── (a) 판정하지 않은 보통 날 ──────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("how", ["lost_cache", "dart_off", "tag_bump", "no_seed"])
def test_a_run_that_does_not_judge_an_old_entry_keeps_it(monkeypatch, how):
    """DART 보관본을 잃은 실행 (빈 보관본으로 시작 → 묻지 않아요) · DART 꺼짐 · KR_SPLIT_TAG 를 바꾼 날 (보관본에 새 꼬리표의 판정이 없고 한도가
    찼어요) · 시드에 없는 사건: 오래된 줄이 그대로 남아요 (main 은 빼고 '이어짐' 줄도 경고하지 않았어요)."""
    log = K.Log(monkeypatch)
    prev = prev_of(OLD, YOUNG, OLD2)
    kr = K.kr_rows("000010", "000020")
    seed = [seed_split("000010", "2019-03-04")] if how != "no_seed" else []
    cmap = {"000010": "C1", "000020": "C2"}
    client, per_run = None, None
    if how == "lost_cache":
        client = K.FakeDart(empty=True)
    elif how == "tag_bump":
        client = K.FakeDart()
        client.entries["C1|krsplit|v1|2019-03-04"] = {"st": "000", "at": "2026-11-01", "d": {"v": "no", "code": "nodoc", "note": "x"}}
        per_run = 0
    elif how == "no_seed":
        client = K.FakeDart()
    rows, info = F.kr_splits_fields(prev, kr, [], client, TODAY, seed=seed, cmap=cmap, per_run=per_run)
    assert keys(info["nofile"]) == keys([OLD, YOUNG, OLD2]) and info["nofileN"] == 3
    assert [x for x in info["nofile"] if x[0] == "000020" and x[1] == "2017-06-12"] == [OLD2]          # 두 날 사건의 기준가의 날도 그대로
    assert info["runNew"] == [] and rows == []
    assert log.has("한국 주식 분할")


# ── (b) kr_splits_carry ─────────────────────────────────────────────────────────────────────────────────────

def test_the_stopped_step_carries_old_entries(monkeypatch):
    log = K.Log(monkeypatch)
    prev = prev_of(OLD, YOUNG, OLD2, AWAY, ["bad"], ["000030", "2019-01-02", -5.0, "nodoc"])
    _rows, info = F.kr_splits_carry(prev, TODAY)
    assert info["src"] == "err" and info["nofile"] == [OLD, YOUNG, OLD2, AWAY] and info["nofileN"] == 4 and info["runNew"] == []
    assert log.has("!! 한국 주식 분할: 지난 발행본에서 그대로 이었어요", "공시로 확인하지 못한 분할 4")
    assert log.has("!! 한국 주식 분할: 지난 발행본의 '공시로 확인하지 못한 분할' 중 모양이 틀린 2줄은 버렸어요")
    # 안쪽이 멈춘 길 (kr_splits_fields → kr_splits_carry) 도 같아요
    monkeypatch.setattr(F, "_kr_splits_fields", lambda *a, **k: 1 / 0)
    _rows, info = F.kr_splits_fields(prev, K.kr_rows("000010"), [], None, TODAY, seed=[])
    assert info["src"] == "err" and info["nofile"] == [OLD, YOUNG, OLD2, AWAY]


# ── (c) kr_splits_step_carry 의 마지막 길 ─────────────────────────────────────────────────────────────────────

def _n2_pair():
    """#205 리뷰 N2 의 모양: 오늘 splits 에 한국 줄 (삼성전자 고정 줄) · 지난 발행본에 그 영수증과 nofile."""
    cur, prev, final = K.gate_pair()
    prev["data"]["splitsKr"] = {**cur["data"]["splitsKr"], "nofile": [list(x) for x in (YOUNG, OLD, AWAY)], "nofileN": 3}
    sp = {k: v for k, v in cur["data"].items() if k.startswith("splits") and k != "splitsKr"}
    return cur, prev, final, sp


def test_the_last_fallback_carries_the_list(monkeypatch):
    log = K.Log(monkeypatch)
    cur, prev, final, sp = _n2_pair()
    monkeypatch.setattr(F, "kr_splits_carry", lambda *a, **k: 1 / 0)
    out = F.kr_splits_step_carry(sp, prev["data"], TODAY)
    info = out["splitsKr"]
    assert out["splits"] == sp["splits"]
    assert info == {"v": 2, "src": "err", "rows": [["005930", "2018-05-04", 50.0, "fixed", "SPLIT_OVERRIDES", "fixed"]],
                    "nofile": [YOUNG, OLD, AWAY], "nofileN": 3, "runNew": [], "read": {"n": 0, "no": 0, "doc": 0}}
    assert info["nofile"] == F.kr_prev_nofile(prev["data"])            # main 이 숫자를 비우는 목록과 같아요 (예전에도 지난 발행본의 이 목록)
    assert log.has("!! 한국 주식 분할: 지난 발행본의 splitsKr 을 잇지도 못했어요", "영수증 1건만 실어요", "nofile 은 지난 발행본의 목록 3건 그대로")
    assert log.has("!! 한국 주식 분할: 지난 발행본의 '공시로 확인하지 못한 분할' 3건을 그대로 이어요")
    # 관문: '오류로 멈춤' 경고는 그대로 · nofile 실패 줄 둘은 통과 (지난 발행본이 통과한 목록 · 이 실행은 새로 판정하지 않았어요) · '이어짐' 줄은
    # 사라진 줄이 없어 통과 (main: '오늘 파일에 splitsKr.nofile 이 없어요 · 까닭 없이 사라진 줄 3' 경고)
    cur["data"]["splitsKr"] = info
    rep = T196.check(cur, prev, final)
    assert not rep.failed, rep.table()
    assert T196.row(rep, V.KR_SPLITS_ROW)[3] == "WARN" and "오류로 멈춰" in T196.row(rep, V.KR_SPLITS_ROW)[1]
    assert T196.row(rep, V.KR_NOFILE_MUST_ROW)[3] == "PASS" and T196.row(rep, V.KR_NOFILE_RUN_ROW)[3] == "PASS"
    assert T196.row(rep, V.KR_NOFILE_KEEP_ROW)[3] == "PASS"
    assert F.kr_split_hide_guard(cur["data"]["stocks"], info, {}, cur["data"]["pxDate"]) == []


def test_the_last_fallback_with_no_receipts_still_carries_the_list(monkeypatch):
    K.Log(monkeypatch)
    prev = prev_of(OLD, AWAY)
    sp = {"splits": [["AAPL", "2020-08-31", 4.0]], "splitsFrom": V.SPLITS_FROM}
    monkeypatch.setattr(F, "kr_splits_carry", lambda *a, **k: 1 / 0)
    out = F.kr_splits_step_carry(sp, prev, TODAY)
    assert out["splitsKr"] == {"v": 2, "src": "err", "rows": [], "nofile": [OLD, AWAY], "nofileN": 2, "runNew": [], "read": {"n": 0, "no": 0, "doc": 0}}


def test_the_last_fallback_is_as_before_when_the_list_cannot_be_carried(monkeypatch):
    """지난 발행본에 목록이 없거나 (예전 파일) 목록을 읽다 멈추면 예전 그대로 (영수증만 · 없으면 splitsKr 없이) — 읽다 멈춘 것은 크게."""
    log = K.Log(monkeypatch)
    cur, prev, final, sp = _n2_pair()
    monkeypatch.setattr(F, "kr_splits_carry", lambda *a, **k: 1 / 0)
    no_list = {**prev["data"], "splitsKr": {k: v for k, v in prev["data"]["splitsKr"].items() if k not in ("nofile", "nofileN")}}
    assert F.kr_splits_step_carry(sp, no_list, TODAY)["splitsKr"] == {"v": 2, "src": "err",
                                                                     "rows": [["005930", "2018-05-04", 50.0, "fixed", "SPLIT_OVERRIDES", "fixed"]]}
    us_only = {"splits": [["AAPL", "2020-08-31", 4.0]], "splitsFrom": V.SPLITS_FROM}
    assert F.kr_splits_step_carry(us_only, {"splits": [], "splitsKr": {"nofile": []}}, TODAY) == us_only     # 실을 것이 없어요
    monkeypatch.setattr(F, "kr_prev_nofile", lambda p: 1 / 0)
    out = F.kr_splits_step_carry(sp, prev["data"], TODAY)
    assert out["splitsKr"] == {"v": 2, "src": "err", "rows": [["005930", "2018-05-04", 50.0, "fixed", "SPLIT_OVERRIDES", "fixed"]]}
    assert log.has("!! 한국 주식 분할: 지난 발행본의 '공시로 확인하지 못한 분할'도 읽지 못했어요 (ZeroDivisionError")
    assert log.has("!! 한국 주식 분할: 지난 발행본의 splitsKr 을 잇지도 못했어요", "지난 발행본 영수증 1건만 실어요", "nofile 칸 없음")


# ── (d) 오늘 목록에 없는 종목 ─────────────────────────────────────────────────────────────────────────────────

def test_a_stock_missing_from_todays_list_keeps_its_old_entry(monkeypatch):
    K.Log(monkeypatch)
    c = K.FakeDart()
    prev = prev_of(AWAY, OLD)
    _rows, info = F.kr_splits_fields(prev, K.kr_rows("000010"), [], c, TODAY, seed=[], cmap={"000010": "C1"})
    assert keys(info["nofile"]) == keys([AWAY, OLD])
    # 다시 들어오면 그대로 (판정하지 못해도)
    _rows, info2 = F.kr_splits_fields({"splits": [], "splitsKr": info}, K.kr_rows("000010", "000099"), [], c, TODAY + dt.timedelta(days=1), seed=[],
                                      cmap={"000010": "C1"})
    assert keys(info2["nofile"]) == keys([AWAY, OLD]) and info2["runNew"] == []


# ── (e) 확인되거나 고정 표가 정한 사건은 예전처럼 빠져요 (main 에서도 통과 — 빠지는 길은 그대로예요) ─────────────────

def test_a_confirmed_old_event_still_leaves(monkeypatch):
    K.Log(monkeypatch)
    c = K.FakeDart()
    c.entries["C1|krsplit|v2|2019-03-04"] = K.ok_verdict(5.0, "20190101000001", "split", "2019-03-04")
    prev = prev_of(OLD, STAY)
    rows, info = F.kr_splits_fields(prev, K.kr_rows("000010"), [], c, TODAY, seed=[seed_split("000010", "2019-03-04")], cmap={"000010": "C1"})
    assert rows == [["000010", "2019-03-04", 5.0]] and info["nofile"] == [STAY]
    assert V.kr_split_new_bad({"splitsKr": info}) == []                     # 실린 새 줄의 영수증은 관문의 세 확인을 지나요 (rc 로 빠지지 않았어요)


def test_an_old_event_the_override_table_settles_still_leaves(monkeypatch):
    K.Log(monkeypatch)
    table = dict(F.SPLIT_OVERRIDES)
    table[("000010", "2019-03-04")] = (None, "시험: 사람이 확인해 줄을 두지 않기로 한 사건")
    monkeypatch.setattr(F, "SPLIT_OVERRIDES", table)
    _rows, info = F.kr_splits_fields(prev_of(OLD, STAY), K.kr_rows("000010"), [], None, TODAY, seed=[])
    assert info["nofile"] == [STAY]


def test_an_old_event_judged_again_takes_todays_verdict(monkeypatch):
    """오늘 다시 판정하면 그 답이 이겨요 (같은 사건 · 오늘의 부호) — 지난 줄을 덧붙이지 않아요."""
    K.Log(monkeypatch)
    c = K.FakeDart()
    c.entries["C1|krsplit|v2|2019-03-04"] = {"st": "000", "at": "2026-11-01", "d": {"v": "no", "code": "unread", "note": "x"}}
    _rows, info = F.kr_splits_fields(prev_of(OLD), K.kr_rows("000010"), [], c, TODAY, seed=[seed_split("000010", "2019-03-04")],
                                     cmap={"000010": "C1"}, per_run=0)
    assert info["nofile"] == [["000010", "2019-03-04", 5.0, "unread"]]


# ── (f) 비우기는 그대로 시계열 안의 사건만 (main 에서도 통과 — mark_split_nofile 은 바꾸지 않았어요) ─────────────────

def _stocks():
    full = {k: 1.0 for k in V.PX_BAD_DATA}
    return [{"t": t, "nk": t, "cls": "kr", "price": 1000.0, **full} for t in ("000010", "000020", "000030")]


def test_old_entries_mark_and_blank_nothing_new(monkeypatch):
    """같은 창의 종목: 이은 날의 목록 (오래된 줄까지 · 이 PR) 으로 비운 결과 = main 이 이은 날의 목록 (3년 40일보다 오래된 줄 없음) 으로 비운 결과.
    오래된 줄뿐인 종목은 표시도 빈 칸도 없어요 ('시계열보다 앞'). 쓰기 앞 다시 보기 (kr_split_hide_guard) 도 오래된 줄로는 아무것도 비우지 않아요.
    (이 PR 이 이은 날에 오래된 줄을 남기는 것은 위 (b).)"""
    K.Log(monkeypatch)
    info = {"nofile": [OLD, YOUNG, OLD2]}
    main_like = [x for x in info["nofile"] if x[1] >= (TODAY - dt.timedelta(days=F.KR_SPLIT_NOFILE_KEEP_DAYS)).isoformat()]
    assert main_like == [YOUNG]
    cuts = {t: dict(CUT) for t in ("000010", "000020", "000030")}
    a, b = _stocks(), _stocks()
    got_a = F.mark_split_nofile(a, info["nofile"], cuts)
    got_b = F.mark_split_nofile(b, main_like, cuts)
    assert a == b and {k: v for k, v in got_a.items() if k != "before"} == {k: v for k, v in got_b.items() if k != "before"}
    assert got_a["hidden"] == ["000020"] and got_a["before"] == ["000010"]
    by = {s["t"]: s for s in a}
    assert "spNo" not in by["000010"] and all(by["000010"][k] == 1.0 for k in V.PX_BAD_DATA)                 # 오래된 줄뿐: 그대로
    assert by["000020"]["spNo"] == "2026-11-02"                                                                # 표시는 시계열 안의 날
    assert F.kr_split_hide_guard(a, info, cuts, "2026-12-04") == []
    # 관문의 '비움' 줄도 오래된 줄을 '비우지 않음' 으로 세지 않아요 (시계열 안의 날 KR_SPLIT_NOFILE_SERIES_DAYS 만)
    probs, _n = V.kr_split_hide_problems({"pxDate": "2026-12-04", "stocks": a}, [], info["nofile"])
    assert [p for p, left in probs if left] == []
    # 창을 모르는 종목 (마지막 확인 종가로 실은 종목): 오래된 줄이어도 통째로 비워요 — 다시 판정하는 보통 날 (그날 목록에도 이 줄이 있어요) 과 같아요
    c = _stocks()[:1]
    got = F.mark_split_nofile(c, [OLD], {})
    assert got["noCut"] == ["000010"] and c[0]["spNo"] == OLD[1] and c[0]["spNoF"] == list(V.PX_BAD_DATA)


# ── (g) 관문 '이어짐' 줄 (경고만) ──────────────────────────────────────────────────────────────────────────────

def keep_gate(today_nofile, prev_nofile, kr=(), prev_kr=None):
    kept = (("005930", "2018-05-04", 50.0),) + tuple(kr)
    cur, prev, final = K.gate_pair(new_kr=kept, prev_kr=kept if prev_kr is None else prev_kr)
    cur["data"]["splitsKr"]["nofile"] = today_nofile
    prev["data"]["splitsKr"] = {"nofile": prev_nofile}
    return T196.check(cur, prev, final)


def test_the_gate_warns_when_an_old_entry_vanishes_and_passes_when_it_was_confirmed():
    old = ["000660", "2022-01-03", 5.0, "nodoc"]                                   # 관문의 오늘 (2026-10-31) 에서 3년 40일보다 오래됨
    rep = keep_gate([], [old])
    row = T196.row(rep, V.KR_NOFILE_KEEP_ROW)
    assert row[3] == "WARN" and "까닭 없이 사라진 줄 1: 000660 2022-01-03" in row[1]
    assert not [r for r in rep.failed if r[0] == V.KR_NOFILE_KEEP_ROW]           # 경고만 (실패 줄이 아니에요)
    assert ("공시로 확인하지 못한 분할 — 까닭 없이 사라진 줄", ["000660 2022-01-03"]) in rep.details
    # 확인돼 splits 에 실렸어요 → 통과
    rep = keep_gate([], [old], kr=(("000660", "2022-01-03", 5.0),))
    assert T196.row(rep, V.KR_NOFILE_KEEP_ROW)[3] == "PASS"
    # 이어졌어요 → 통과
    assert T196.row(keep_gate([old], [old]), V.KR_NOFILE_KEEP_ROW)[3] == "PASS"
    assert "나이와 상관없이" in T196.row(rep, V.KR_NOFILE_KEEP_ROW)[2] and not hasattr(V, "KR_NOFILE_KEEP_DAYS")


def test_keeping_old_entries_changes_no_fail_row():
    """이은 날의 목록에 오래된 줄이 더 있어도 실패 줄 (필수 종목 · 한 실행) 은 그대로 통과해요 — 그 줄은 지난 발행본이 이미 통과한 목록이고
    (필수 종목 없음), 이 실행이 새로 판정한 것 (runNew) 이 아니에요."""
    old_rows = [["0001%d0" % i, "201%d-03-04" % i, 5.0, "nodoc"] for i in range(10)] + [OLD2]
    rep = keep_gate(old_rows + [YOUNG], old_rows + [YOUNG])
    assert not rep.failed, rep.table()
    for name in (V.KR_NOFILE_MUST_ROW, V.KR_NOFILE_RUN_ROW, V.KR_NOFILE_KEEP_ROW):
        assert T196.row(rep, name)[3] == "PASS", T196.row(rep, name)
    assert T196.row(rep, V.KR_NOFILE_SUM_ROW)[3] == "PASS"


# ── (h) 지난 발행본에 없는 오래된 사건: 보관본의 판정으로 (예전 그대로) ───────────────────────────────────────────

@pytest.mark.parametrize("how", ["down", "fails"])
def test_an_old_event_not_in_the_last_publish_is_listed_from_the_cache(monkeypatch, how):
    """tests/test_kr_split_round3.py 의 '다시 묻지 못한 판정' 짝: 지난 발행본에 그 줄이 없어도 (이어서가 아니라) 보관본의 판정으로 실려요."""
    K.Log(monkeypatch)
    client = K.FakeDart()
    client.entries["C000010|krsplit|v2|2022-03-04"] = {"st": "000", "at": "2026-09-01", "d": {"v": "no", "code": "unread", "note": "x"}}
    if how == "down":
        client.down = "ConnectionError"
    else:
        monkeypatch.setattr(F, "kr_split_dart", lambda client, corp, cand, today: (None, ("net", "x")))
    _rows, info = F.kr_splits_fields({"splits": [], "splitsKr": {"nofile": []}}, K.kr_rows("000010"), [], client, TODAY,
                                     seed=[seed_split("000010", "2022-03-04")], cmap={"000010": "C000010"})
    assert info["nofile"] == [["000010", "2022-03-04", 5.0, "unread"]] and info["runNew"] == []


# ── (i) 앱까지 ───────────────────────────────────────────────────────────────────────────────────────────────

NODE = shutil.which("node")
APP = pytest.mark.skipif(NODE is None or not os.path.exists(os.path.join(ROOT, "node_modules", ".bin", "esbuild")), reason="node · esbuild 가 없어요")


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    """(i) 는 tests/test_kr_split_old_holdings.py 의 묶음 (esbuild) 을 빌려 써요 — 이 파일이 끝나면 지워요 (그 파일은 필요하면 다시 묶어요)."""
    yield
    oh = sys.modules.get("test_kr_split_old_holdings")
    if oh is not None and "p" in oh._B:
        shutil.rmtree(oh._B.pop("p"), ignore_errors=True)


@APP
def test_the_app_still_leaves_out_a_holding_bought_before_an_old_split_after_a_carry_day(monkeypatch):
    """가나전자 (099990 · 표시 없음 · 2019-05-07 사건) 를 2019-05-06 에 샀어요. 이은 날 (kr_splits_carry) · 마지막 길 (kr_splits_step_carry) 의
    data.json 으로도 2.0 이 그 보유 종목을 빼요 (main: 이은 날 목록에서 줄이 빠져 옛 주식 수로 세었어요). 그 뒤에만 산 기록은 세요."""
    import test_kr_split_old_holdings as OH
    K.Log(monkeypatch)
    entry = ["099990", "2019-05-07", 5.0, "gone"]
    prev = prev_of(entry)
    _rows, carried = F.kr_splits_carry(prev, TODAY)
    monkeypatch.setattr(F, "kr_splits_carry", lambda *a, **k: 1 / 0)
    last = F.kr_splits_step_carry({"splits": [], "splitsFrom": V.SPLITS_FROM}, prev, TODAY).get("splitsKr")    # main: 없음 (목록이 통째로 빠져요)
    main_like = {**carried, "nofile": []}
    got = OH.run("""
      out = INFOS.map((info) => { loadOf(dataOf(info)); return [held(GA, [buy(GA.t, 10, 6000, '2019-05-06')]), held(GA, [buy(GA.t, 10, 6000, '2019-05-07')])]; });""",
                 INFOS=[carried, last, main_like])
    assert got == [[True, False], [True, False], [False, False]], got


# ── 저장소의 data.json ───────────────────────────────────────────────────────────────────────────────────────

def test_every_entry_of_the_repositorys_data_json_is_carried(monkeypatch):
    """저장소의 data.json (매일 발행본) 을 지난 발행본으로: 이은 날 · 마지막 길 모두 모양이 맞는 nofile 줄을 하나도 빼지 않아요 (나이와 상관없이).
    목록이 없는 파일이면 이을 것이 없어요."""
    K.Log(monkeypatch)
    path = os.path.join(ROOT, "data.json")
    if not os.path.exists(path):
        pytest.skip("저장소에 data.json 이 없어요")
    with open(path, encoding="utf-8") as fh:
        prev = json.load(fh)
    want = F.kr_prev_nofile(prev)
    _rows, info = F.kr_splits_carry(prev, TODAY)
    assert info["nofile"] == want
    monkeypatch.setattr(F, "kr_splits_carry", lambda *a, **k: 1 / 0)
    out = F.kr_splits_step_carry({"splits": [list(x) for x in prev.get("splits") or [] if isinstance(x, list)]}, prev, TODAY)
    got = (out.get("splitsKr") or {}).get("nofile")
    has_list = isinstance((prev.get("splitsKr") or {}).get("nofile"), list)
    assert got in (None, want) and (got == want if has_list and want else True)
    if not has_list:
        assert got is None
