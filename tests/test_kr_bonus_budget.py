# -*- coding: utf-8 -*-
"""무상증자의 자기 DART 한도 (2026-12-09 · Jack 의 Q1 · 새 시험 파일).

예전 (#205 리뷰 B1): 무상증자 확인은 분할 루프가 남긴 호출만 썼어요 (분할 KR_SPLIT_DART_PER_RUN 50 중 40 ~ 41 → 무상증자 6 ~ 8회 · 판정 3 ~ 4건).
이제: 분할 루프는 한 글자도 바뀌지 않고 먼저 돌아요 (같은 호출 · 같은 차례 · 같은 멈춤) · 그 뒤 무상증자는 자기 한도 KR_BONUS_DART_PER_RUN (100) 을 0 부터
세요 (splitsKr.bonus.cap). 여기서 보는 것:
1. 분할 루프는 무상증자 후보가 있든 없든 호출 하나하나가 같아요 (차례 · 멈추는 곳 · splitsKr 의 분할 칸).
2. 분할이 50 을 다 써도 무상증자는 자기 100 을 써요 (후보 하나에 KR_BONUS_ONE_MAX 4 가 남아야 물어요) · 로그에 두 한도 · 쓴 호출이 한 줄로.
3. DART 가 멈추면 (상태 020 하루 한도 · 011 키 · 연결 끊김) 무상증자 루프도 분할 루프처럼 그 뒤로 묻지 않아요 (진짜 DartClient · HTTP 만 가짜).
4. 무상증자 루프는 예전처럼 DART 를 켠 보관본 실행에서만 (DART 꺼짐 · dart=full · 빈 보관본으로 시작 · 같은 날 다시 도는 실행은 0회).
5. 무상증자의 '없음' · '맞지 않음' 판정은 몇 건이든 nofile · runNew ('한 실행에 새로 생긴 … 16건 이상이면 실패' 줄) 에 들지 않아요.
6. (#228 1차 리뷰 M1) 오늘 이 보관본의 DART 호출이 DART_LATE_DAY_STOP (10,000) 을 넘었으면 무상증자는 예전 몫만 (분할이 남긴 호출) · 수를 읽지 못해도
   그 쪽으로 · 크게. 같거나 아래면 자기 100. 분할 루프는 그대로.
7. (#228 1차 리뷰 M4) 무상증자 루프는 시작부터 KR_BONUS_DART_MAX_SEC (600초) 가 지나면 그 뒤 후보를 묻지 않고 기다림으로 (가짜 시계 · 기다리지 않아요).
"""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import test_kr_bonus as B  # noqa: E402  (진짜 DART 응답 · 시드 · FakeDart · 단계 픽스처를 그대로 써요)

TODAY = B.TODAY
PX = "2026-11-27"
BONUS_EPS = ("fricDecsn.json", "pifricDecsn.json")


@pytest.fixture(autouse=True)
def _split_budget_of_these_scenes(monkeypatch):
    """2026-12-13 (Jack 의 Q9 답): 진짜 분할 한도는 이제 75 예요. 이 파일의 장면은 '분할이 한도 50 중 40 을 쓰고 10 개가 기다리는 날' 로 짜여 있고
    보는 것은 무상증자 한도예요 (분할 한도가 아니에요). 장면과 기대값을 한 글자도 바꾸지 않으려고 여기서만 50 으로 둬요. 진짜 75 는
    tests/test_kr_split_budget75.py 가 봐요."""
    monkeypatch.setattr(F, "KR_SPLIT_DART_PER_RUN", 50)


def is_bonus_call(call):
    ep, p = call
    return ep in BONUS_EPS or (ep == "list.json" and p.get("pblntf_detail_ty") == "B001")


def split_seed(n):
    """분할 시드 후보 n 개 (×5 · 주식 수가 정확한 배율이라 '없음' 이면 nofile · runNew 에 들어요) — 코드 1xxxxx."""
    return [F._kr_cand(f"1{i:05d}", "2024-03-04", 10000, 2000, 1000, 5000, "seed") for i in range(n)]


def bonus_seed(n):
    """무상증자 시드 후보 n 개 (코미코 2026-05-26 의 시세 숫자 그대로 · 코드만 2xxxxx · 같은 시가총액이라 차례는 이 순서)."""
    base = B.seed_of("183300", "2026-05-26")
    return [{**base, "t": f"2{i:05d}"} for i in range(n)]


class Both(B.FakeDart):
    """분할 목록 (I001) 은 늘 '없음' (013 · 분할 후보 하나에 1회) · 무상증자는 B.FakeDart 그대로 (진짜 결정 픽스처 · 없으면 013)."""

    def get(self, ep, params):
        if ep == "list.json" and params.get("pblntf_detail_ty") == "I001":
            self.calls.append((ep, dict(params)))
            self.status["013"] += 1
            return {"status": "013"}
        return super().get(ep, params)


def client(n_split=0, n_bonus=0, real=()):
    cl = Both(lists={B.CORP[t]: B.fx(B.REAL[t][0]) for t in real},
              api={(B.CORP[t], ep): B.fx(f) for t in real for ep, f in B.REAL[t][1].items()})
    cl.meta["corpMap"] = {**B.CORP, **{f"1{i:05d}": f"9{i:07d}" for i in range(n_split)}, **{f"2{i:05d}": f"7{i:07d}" for i in range(n_bonus)}}
    return cl


def two_calls(codes=("nodoc",)):
    """kr_bonus_dart 대신: 후보 하나에 DART 2회 (목록 + 결정 · 2026-12-09 발행의 실제 비율 8회 ÷ 4건) 를 부르고 '없음' 판정 (codes 를 차례로)."""
    seen = []

    def fake(cl, corp, c, today, pref=False):
        cl.get("list.json", {"corp_code": corp, "pblntf_detail_ty": "B001"})
        cl.get("fricDecsn.json", {"corp_code": corp})
        seen.append(c["t"])
        return {"v": "no", "code": codes[(len(seen) - 1) % len(codes)], "note": ""}, None
    fake.seen = seen
    return fake


SPLIT_KEYS = ("calls", "cap", "wait", "waitT", "out", "outN", "fail", "failN", "held", "heldN", "diffNew", "pend", "dq", "nofile", "nofileN",
              "runNew", "read", "seed", "cand", "src", "prev")   # n (줄 수) 은 무상증자 줄도 세요


# ── 1. 분할 루프는 호출 하나하나가 같아요 ────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("bonus", ["none", "many", "real"])
def test_the_split_loop_is_call_for_call_the_same_with_its_own_bonus_budget(monkeypatch, bonus):
    """분할 시드 50 (한도 50 · 후보 하나에 KR_SPLIT_ONE_MAX 11 이 남아야 물어요 → 40 개 묻고 10 개 기다림) — 무상증자 후보가 없을 때 · 60 개 · 진짜 결정
    둘일 때 모두: 분할의 호출 목록이 그대로 맨 앞이고 (같은 호출 · 같은 차례), 무상증자 호출은 모두 그 뒤예요 · 분할 칸 (호출 수 · 기다림 · 판정 ·
    nofile · runNew …) 이 같아요."""
    B.Log(monkeypatch)
    sp = split_seed(50)
    real = ("183300", "196170") if bonus == "real" else ()
    bs = {"none": [], "many": bonus_seed(60), "real": [B.seed_of("183300", "2026-05-26"), B.seed_of("196170", "2026-08-05")]}[bonus]
    if bonus == "many":
        monkeypatch.setattr(F, "kr_bonus_dart", two_calls())
    kr = B.kr_rows(*[x["t"] for x in sp], *[c["t"] for c in bs])

    def run(bseed):
        cl = client(50, 60, real)
        _rows, info = F.kr_splits_fields(None, kr, [], cl, TODAY, seed=sp, px_date=PX, bseed=bseed)
        return cl, info
    cl0, info0 = run([])
    cl1, info1 = run(bs)
    n = len(cl0.calls)
    assert n == info0["calls"] == info1["calls"] == 40 and info0["wait"] == info1["wait"] == 10 and info1["cap"] == 50      # 멈추는 곳 그대로
    assert not any(is_bonus_call(x) for x in cl0.calls)
    assert cl1.calls[:n] == cl0.calls                                                   # 같은 호출 · 같은 차례 (분할이 먼저)
    assert all(is_bonus_call(x) for x in cl1.calls[n:])                                 # 그 뒤는 무상증자 호출뿐
    assert [p["corp_code"] for _ep, p in cl1.calls[:n]] == [f"9{i:07d}" for i in range(40)]   # 시드 차례 (시가총액 같으면 날짜 · 시드 순)
    assert {k: info1[k] for k in SPLIT_KEYS} == {k: info0[k] for k in SPLIT_KEYS}
    assert info1["bonus"]["calls"] == len(cl1.calls) - n and info1["bonus"]["cap"] == 100
    if bonus == "many":
        assert info1["bonus"]["calls"] == 98                                           # 분할이 남긴 10 이 아니라 자기 100 (아래 2)
    if bonus == "real":
        assert info1["bonus"]["new"] == [["183300", "2026-05-26", 2.0], ["196170", "2026-08-05", 1.3]]


# ── 2. 무상증자는 자기 100 을 써요 ─────────────────────────────────────────────────────────────────────────────────────────
def test_bonus_gets_up_to_100_calls_of_its_own_after_the_splits_used_theirs(monkeypatch):
    """분할이 40 을 쓰고 10 개가 기다려도 (예전: 무상증자는 남은 10 에서 후보 하나에 4 가 남을 때만 → 2건 · 4회) 무상증자는 0 부터 100 까지: 후보 하나에
    2회면 남은 한도가 KR_BONUS_ONE_MAX (4) 보다 적어질 때까지 49건 · 98회 · 나머지 11건은 기다림 (다음 실행) · splitsKr.bonus.cap 100 · splitsKr.cap 50."""
    log = B.Log(monkeypatch)
    assert F.KR_BONUS_DART_PER_RUN == 100 and F.KR_SPLIT_DART_PER_RUN == 50 and F.KR_BONUS_ONE_MAX == 4
    fake = two_calls()
    monkeypatch.setattr(F, "kr_bonus_dart", fake)
    sp, bs = split_seed(50), bonus_seed(60)
    cl = client(50, 60)
    _rows, info = F.kr_splits_fields(None, B.kr_rows(*[x["t"] for x in sp], *[c["t"] for c in bs]), [], cl, TODAY, seed=sp, px_date=PX, bseed=bs)
    b = info["bonus"]
    assert info["calls"] == 40 and info["cap"] == 50 and info["wait"] == 10
    assert b["calls"] == 98 and b["cap"] == 100 and b["wait"] == 11 and b["read"] == {"n": 49, "no": 49} and b["outN"] == 49
    assert fake.seen == [f"2{i:05d}" for i in range(49)]                               # 시드 차례 그대로
    assert sum(cl.status.values()) == 40 + 98
    assert log.has("한국 무상증자:", "DART 새 호출 98회 (무상증자 한도 100 · 분할 한도와 따로)", "확인 기다림 11")
    assert log.has("· 한국 분할 · 무상증자 DART 새 호출 (두 한도는 따로 세요): 분할 40 / 한도 50회 · 무상증자 98 / 한도 100회 · 합 138 / 150회")
    # 한도를 넘기는 일은 없어요: 후보 하나가 많아야 4회 (목록 2쪽 + 결정 둘) — 남은 한도가 4 보다 적으면 묻지 않아요
    fake2 = two_calls()

    def three_calls(cl_, corp, c, today, pref=False):          # 목록 2쪽 + 결정 1
        cl_.get("list.json", {"corp_code": corp, "pblntf_detail_ty": "B001", "page_no": 2})
        return fake2(cl_, corp, c, today, pref)
    monkeypatch.setattr(F, "kr_bonus_dart", three_calls)
    _rows, info2 = F.kr_splits_fields(None, B.kr_rows(*[c["t"] for c in bs]), [], client(0, 60), TODAY, seed=[], px_date=PX, bseed=bs)
    assert info2["bonus"]["calls"] == 99 and len(fake2.seen) == 33 and info2["calls"] == 0            # 3회씩: 0, 3, … , 96 → 33건 · 99회 ≤ 100


def test_the_bonus_budget_argument_and_the_published_cap_follow_each_other(monkeypatch):
    """bonus_per_run 을 주면 그 한도로 (시험 · 예전 4 와 같은 시나리오) · splitsKr.bonus.cap 이 그 값을 그대로 실어요 · 분할의 per_run 은 무상증자를 바꾸지
    않아요 (예전에는 per_run 하나를 둘이 나눴어요)."""
    B.Log(monkeypatch)
    monkeypatch.setattr(F, "kr_bonus_dart", two_calls())
    bs = bonus_seed(10)
    kr = B.kr_rows(*[c["t"] for c in bs])
    for kw, calls, cap in (({"bonus_per_run": 10}, 8, 10), ({"per_run": 4}, 20, 100), ({}, 20, 100)):
        _rows, info = F.kr_splits_fields(None, kr, [], client(0, 10), TODAY, seed=[], px_date=PX, bseed=bs, **kw)
        assert info["bonus"]["calls"] == calls and info["bonus"]["cap"] == cap, (kw, info["bonus"]["calls"])
        assert info["cap"] == kw.get("per_run", 50)
    # 무상증자 단계가 오류로 멈춘 날 (kr_bonus_carry) 도 그 실행의 한도를 실어요
    monkeypatch.setattr(F, "_kr_bonus_fields", lambda *a, **k: 1 / 0)
    _rows, info = F.kr_splits_fields(None, kr, [], client(0, 10), TODAY, seed=[], px_date=PX, bseed=bs)
    assert info["bonus"]["src"] == "err" and info["bonus"]["cap"] == 100 and info["bonus"]["calls"] == 0
    assert F.kr_splits_carry({}, TODAY)[1]["bonus"]["cap"] == 100 and F.kr_bonus_carry({}, cap=7)["cap"] == 7


# ── 3. DART 가 멈추면 무상증자도 분할처럼 멈춰요 (진짜 DartClient) ─────────────────────────────────────────────────────────────
class Resp:
    def __init__(self, j):
        self._j = j
        self.content = json.dumps(j, ensure_ascii=False).encode()

    def json(self):
        return self._j


def real_client(tmp_path, monkeypatch, stop_at, kind, n_split=0):
    """진짜 DartClient (상태 집계 · fatal · down 그대로) · requests.get 만 픽스처로: stop_at 번째 요청이 kind (DART 상태 부호, 또는 'down' = 연결 오류)."""
    monkeypatch.setattr(F, "DART_DOWN_AFTER", 1)                    # 연결 오류 한 번이면 '연결 안 됨' (실제 30번)
    cl = F.DartClient("k", today=TODAY, path=str(tmp_path / "c.json.gz"))
    cl.started_empty, cl.mode, cl.no_call = False, "cache", None
    cl.meta["corpMap"] = {**B.CORP, **{f"1{i:05d}": f"9{i:07d}" for i in range(n_split)}}
    lists = {B.CORP[t]: B.fx(B.REAL[t][0]) for t in B.REAL}
    api = {(B.CORP[t], ep): B.fx(f) for t in B.REAL for ep, f in B.REAL[t][1].items()}
    sent = []

    def get(url, params=None, timeout=None):
        sent.append((url.rsplit("/", 1)[1], {k: v for k, v in (params or {}).items() if k != "crtfc_key"}))
        if len(sent) == stop_at:
            if kind == "down":
                raise F.requests.exceptions.ConnectionError("연결 안 됨 (시험)")
            return Resp({"status": kind, "message": "시험"})
        ep, p = sent[-1]
        j = lists.get(p.get("corp_code")) if ep == "list.json" and p.get("pblntf_detail_ty") == "B001" else api.get((p.get("corp_code"), ep))
        return Resp(j if j is not None else {"status": "013", "message": "조회된 데이타가 없습니다."})
    monkeypatch.setattr(F.requests, "get", get)
    return cl, sent


REAL4 = [("472850", "2026-01-02"), ("020400", "2026-04-10"), ("183300", "2026-05-26"), ("196170", "2026-08-05")]   # 같은 시가총액 → 날짜 차례


@pytest.mark.parametrize("kind", ["020", "011", "down"])
def test_a_daily_limit_or_fatal_status_stops_the_bonus_loop(monkeypatch, tmp_path, kind):
    """무상증자 루프 안에서 셋째 요청 (둘째 후보의 목록) 이 '일일 한도 초과' (020) · 키 오류 (011) · 연결 끊김이면: 첫 후보는 판정 (폰드그룹 줄) · 둘째는
    조회 실패 (판정이 아니에요 · 보관하지 않아요) · 나머지 둘은 기다림 — 한도 100 이 남아도 그 뒤로 DART 에 한 번도 묻지 않아요 · 로그가 크게 · 020 · 011
    은 실행이 발행 전에 멈춰요 (raise_if_fatal)."""
    log = B.Log(monkeypatch)
    cl, sent = real_client(tmp_path, monkeypatch, 3, kind)
    bs = [B.seed_of(t, d) for t, d in REAL4]
    rows, info = F.kr_splits_fields(None, B.kr_rows(*[t for t, _d in REAL4]), [], cl, TODAY, seed=[], px_date=PX, bseed=bs)
    b = info["bonus"]
    assert len(sent) == 3 and [ep for ep, _p in sent] == ["list.json", "fricDecsn.json", "list.json"]
    assert b["new"] == [["472850", "2026-01-02", 1.780175]] and b["fail"] == [["020400", "2026-04-10", "net"]] and b["wait"] == 2
    assert b["calls"] == 3 and b["cap"] == 100 and info["calls"] == 0
    assert [k for k in cl.entries if "krbonus" in k] == [f"{B.CORP['472850']}|{F.KR_BONUS_TAG}|2026-01-02"]
    if kind == "down":
        assert cl.down and not cl.fatal
        assert log.has("!! 한국 분할 · 무상증자 DART 새 호출", "무상증자 3 / 한도 100회", "DART 가 이 실행 중 멈췄어요 (연결 안 됨 ConnectionError)")
    else:
        assert cl.fatal[0] == kind
        assert log.has("!! 한국 분할 · 무상증자 DART 새 호출", "무상증자 3 / 한도 100회", f"DART 가 이 실행 중 멈췄어요 (상태 {kind} {F.DART_FATAL[kind]})")
        with pytest.raises(RuntimeError, match=kind):
            cl.raise_if_fatal()


@pytest.mark.parametrize("kind", ["020", "down"])
def test_a_stop_inside_the_split_loop_leaves_the_bonus_loop_without_a_single_call(monkeypatch, tmp_path, kind):
    """분할 루프 안에서 (둘째 분할 후보) DART 가 멈추면 분할의 나머지가 기다리고, 무상증자 루프는 자기 한도 100 이 있어도 한 번도 묻지 않아요 (모두
    기다림) — 같은 client.fatal · client.down 을 봐요."""
    B.Log(monkeypatch)
    cl, sent = real_client(tmp_path, monkeypatch, 2, kind, n_split=5)
    sp = split_seed(5)
    bs = [B.seed_of(t, d) for t, d in REAL4]
    _rows, info = F.kr_splits_fields(None, B.kr_rows(*[x["t"] for x in sp], *[t for t, _d in REAL4]), [], cl, TODAY, seed=sp, px_date=PX, bseed=bs)
    assert len(sent) == 2 and all(p.get("pblntf_detail_ty") != "B001" for _ep, p in sent)
    assert info["calls"] == 2 and info["failN"] == 1 and info["wait"] == 3
    assert info["bonus"]["calls"] == 0 and info["bonus"]["wait"] == 4 and info["bonus"]["new"] == [] and not any("krbonus" in k for k in cl.entries)


# ── 4. 무상증자 루프는 예전처럼 DART 를 켠 보관본 실행에서만 ─────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("how, src", [("off", "off"), ("full", "cache"), ("empty", "cache"), ("same", "cache")])
def test_no_bonus_calls_when_dart_is_off_full_empty_or_a_same_day_rerun(monkeypatch, how, src):
    """한도가 100 이어도: DART 꺼짐 (키 없음) · dart=full (전체 DART 실행) · 빈 보관본으로 시작 (전체 DART 실행이 돼요) · 같은 기준일을 다시 도는 실행
    (no_call) 은 무상증자 DART 호출 0회 · 후보는 기다림 (분할과 같은 can_call · 보관본으로 바꾸지 않아요)."""
    log = B.Log(monkeypatch)
    cl = None if how == "off" else B.real_dart("183300", "196170", mode="full" if how == "full" else "cache", empty=how == "empty",
                                                 no_call="같은 날 다시" if how == "same" else None)
    bs = [B.seed_of("183300", "2026-05-26"), B.seed_of("196170", "2026-08-05")]
    _rows, info = F.kr_splits_fields(None, B.kr_rows("183300", "196170"), [], cl, TODAY, seed=[], px_date=PX, bseed=bs)
    b = info["bonus"]
    assert cl is None or cl.calls == []
    assert b["src"] == src and b["calls"] == 0 and b["cap"] == 100 and b["wait"] == 2 and b["new"] == []
    assert log.has("한국 분할 · 무상증자 DART 새 호출 (두 한도는 따로 세요): 분할 0 / 한도 50회 · 무상증자 0 / 한도 100회",
                   {"off": "DART 꺼짐", "cache": "이번 실행은 새로 묻지 않아요"}[src])


# ── 5. 무상증자의 '없음' 은 몇 건이든 nofile · runNew 에 들지 않아요 ─────────────────────────────────────────────────────────
def test_bonus_no_verdicts_never_reach_nofile_or_runnew_with_the_bigger_budget(monkeypatch):
    """분할이 이 실행에 새로 '공시로 확인하지 못한 분할' 15건 (실패 줄 16건 바로 아래) 을 만들고, 무상증자는 자기 한도로 49건을 새로 물어 모두 '없음' ·
    '맞지 않음' (nodoc · unread · diff · px · shr · pages) 이고, 기업코드가 없는 후보 (nocorp) 도 있어요: nofile · runNew 는 무상증자 후보가 없을 때와
    같아요 (15건 · 무상증자 종목 0) · 관문의 '한 실행에 새로 생긴 …' 줄은 그대로 통과 · 분할의 '대부분 확인하지 못함' (read) 도 그대로."""
    B.Log(monkeypatch)
    fake = two_calls(("nodoc", "unread", "diff", "px", "shr", "pages"))
    monkeypatch.setattr(F, "kr_bonus_dart", fake)
    sp, bs = split_seed(15), bonus_seed(60) + [{**B.seed_of("183300", "2026-05-26"), "t": "300000"}]   # 300000: 기업코드 없음
    kr = B.kr_rows(*[x["t"] for x in sp], *[c["t"] for c in bs])

    def run(bseed):
        cl = client(15, 60)
        return F.kr_splits_fields(None, kr, [], cl, TODAY, seed=sp, px_date=PX, bseed=bseed)[1]
    without, with_b = run([]), run(bs)
    b = with_b["bonus"]
    assert len(fake.seen) == 49 and b["read"] == {"n": 49, "no": 49} and b["outN"] == 50 and b["calls"] == 98
    assert {x[2] for x in b["out"]} <= {"nodoc", "unread", "diff", "px", "shr", "pages", "nocorp"}
    assert with_b["runNew"] == without["runNew"] and len(with_b["runNew"]) == 15 == V.KR_SPLIT_NOFILE_RUN_FAIL - 1
    assert with_b["nofile"] == without["nofile"] and with_b["nofileN"] == 15 and with_b["read"] == without["read"]
    assert not any(x[0].startswith(("2", "3")) for x in with_b["nofile"] + with_b["runNew"] + with_b["out"])
    for info in (without, with_b):
        rep = B.Rep()
        V.check_kr_split_nofile(rep, {"splits": [], "splitsKr": info, "stocks": kr}, [], TODAY, None)
        assert {x[0]: x for x in rep.rows}[V.KR_NOFILE_RUN_ROW][1] is True                 # 15건: 통과 (무상증자 49건이 더해지지 않아요)


# ── 6. 오늘 DART 호출이 많은 날: 무상증자는 예전 몫만 (#228 1차 리뷰 M1) ───────────────────────────────────────────────────────────
BUSY = "!! 한국 무상증자: 오늘 DART 호출이 많아 무상증자는 분할이 남긴 만큼만 물어요"


@pytest.mark.parametrize("n, cap", [(F.DART_LATE_DAY_STOP + 1, 10), (F.DART_LATE_DAY_STOP, 100), (0, 100), (None, 100)])
def test_a_busy_dart_day_gives_the_bonus_loop_exactly_mains_leftover(monkeypatch, n, cap):
    """보관본 meta.dartDay 에 적힌 오늘의 DART 호출 (늘어난 창이 쉬는 것과 같은 수) 이 10,001 이면: 분할은 그대로 40 / 50 · 무상증자는 main 처럼 분할이
    남긴 10 에서 (후보 하나에 4 가 남아야 물어요) 4건 · 8회 · 56건 기다림 · splitsKr.bonus.cap 10 · 로그가 크게 (수와 함께). 10,000 · 0 · 적힌 것 없음은
    자기 100 (49건 · 98회 · 그 줄 없음)."""
    log = B.Log(monkeypatch)
    sp, bs = split_seed(50), bonus_seed(60)
    kr = B.kr_rows(*[x["t"] for x in sp], *[c["t"] for c in bs])

    def run(day_n):
        fake = two_calls()
        monkeypatch.setattr(F, "kr_bonus_dart", fake)
        cl = client(50, 60)
        if day_n is not None:
            cl.meta["dartDay"] = {"d": TODAY.isoformat(), "n": day_n}
        return cl, F.kr_splits_fields(None, kr, [], cl, TODAY, seed=sp, px_date=PX, bseed=bs)[1], fake
    cl0, info0, _f0 = run(None)
    log.lines.clear()
    cl, info, fake = run(n)
    b = info["bonus"]
    assert cl.calls[:40] == cl0.calls[:40] and not any(is_bonus_call(x) for x in cl.calls[:40])     # 분할 루프는 그대로
    assert {k: info[k] for k in SPLIT_KEYS} == {k: info0[k] for k in SPLIT_KEYS} and info["calls"] == 40 and info["cap"] == 50
    assert b["cap"] == cap
    if cap == 10:
        # main (#205 리뷰 B1): used 40 부터 한도 50 → 40 · 42 · 44 · 46 에서 묻고 48 에서 멈춰요 = 0 부터 한도 10 과 같은 4건 · 8회
        assert b["calls"] == 8 and fake.seen == [f"2{i:05d}" for i in range(4)] and b["read"] == {"n": 4, "no": 4} and b["wait"] == 56
        assert log.has(BUSY, f"DART 호출 {n:,}회", f"기준 {F.DART_LATE_DAY_STOP:,}", "분할 40 / 한도 50회 → 무상증자 한도 10회 (평소 100)")
        assert log.has("한국 분할 · 무상증자 DART 새 호출 (두 한도는 따로 세요): 분할 40 / 한도 50회 · 무상증자 8 / 한도 10회 · 합 48 / 60회")
    else:
        assert b["calls"] == 98 and len(fake.seen) == 49 and b["wait"] == 11 and not log.has("오늘 DART 호출")


@pytest.mark.parametrize("stored, cap, calls", [(F.DART_LATE_DAY_STOP - 5, 100, 98), (F.DART_LATE_DAY_STOP - 4, 45, 42)])
def test_the_day_count_is_the_real_clients_day_calls_including_this_runs_calls(monkeypatch, tmp_path, stored, cap, calls):
    """진짜 DartClient (HTTP 만 가짜): 오늘의 수 = 보관본에 적힌 수 + 이 실행이 이미 부른 수 (분할 5회) — DART_LATE_DAY_STOP 이 보는 day_calls() 그대로.
    9,995 + 5 = 10,000 이면 자기 100 (49건 · 98회) · 9,996 + 5 = 10,001 이면 분할이 남긴 45 (21건 · 42회)."""
    log = B.Log(monkeypatch)
    cl, _sent = real_client(tmp_path, monkeypatch, 10 ** 9, "020", n_split=5)
    cl.meta["corpMap"].update({f"2{i:05d}": f"7{i:07d}" for i in range(60)})
    cl.meta["dartDay"] = {"d": TODAY.isoformat(), "n": stored}
    fake = two_calls()
    monkeypatch.setattr(F, "kr_bonus_dart", fake)
    sp, bs = split_seed(5), bonus_seed(60)
    _rows, info = F.kr_splits_fields(None, B.kr_rows(*[x["t"] for x in sp], *[c["t"] for c in bs]), [], cl, TODAY, seed=sp, px_date=PX, bseed=bs)
    assert info["calls"] == 5 and info["bonus"]["cap"] == cap and info["bonus"]["calls"] == calls and len(fake.seen) == calls // 2
    assert log.has(BUSY, f"DART 호출 {F.DART_LATE_DAY_STOP + 1:,}회") == (cap == 45)
    assert cl.day_calls()["n"] == stored + 5 + calls and not cl.fatal


@pytest.mark.parametrize("bad", ["text", "raises"])
def test_an_unreadable_day_count_takes_the_safe_side(monkeypatch, bad):
    """오늘의 수를 읽지 못하면 (이상한 값 · day_calls 가 오류) 안전한 쪽: 예전 몫 (분할이 남긴 10 → 8회) · 크게. 무상증자 단계가 오류로 멈춘 날의
    splitsKr.bonus.cap 도 그 실행의 한도 (10). DART 를 묻지 않는 실행 (같은 날 다시) 은 수를 보지 않고 한도 그대로 (0회)."""
    log = B.Log(monkeypatch)
    monkeypatch.setattr(F, "kr_bonus_dart", two_calls())
    sp, bs = split_seed(50), bonus_seed(60)
    kr = B.kr_rows(*[x["t"] for x in sp], *[c["t"] for c in bs])

    def busy():
        cl = client(50, 60)
        if bad == "text":
            cl.meta["dartDay"] = {"d": TODAY.isoformat(), "n": "많이"}
        else:
            cl.day_calls = lambda: 1 / 0
        return cl
    info = F.kr_splits_fields(None, kr, [], busy(), TODAY, seed=sp, px_date=PX, bseed=bs)[1]
    assert info["calls"] == 40 and info["bonus"]["cap"] == 10 and info["bonus"]["calls"] == 8
    assert log.has("!! 한국 무상증자: 오늘 DART 호출 수를 읽지 못해 (" + ("ValueError" if bad == "text" else "ZeroDivisionError"),
                   "분할 40 / 한도 50회 → 무상증자 한도 10회 (평소 100)")
    monkeypatch.setattr(F, "_kr_bonus_fields", lambda *a, **k: 1 / 0)
    info = F.kr_splits_fields(None, kr, [], busy(), TODAY, seed=sp, px_date=PX, bseed=bs)[1]
    assert info["bonus"]["src"] == "err" and info["bonus"]["cap"] == 10
    log.lines.clear()
    same = busy()
    same.no_call = "같은 날 다시"
    info = F.kr_splits_fields(None, kr, [], same, TODAY, seed=sp, px_date=PX, bseed=bs)[1]
    assert info["bonus"]["cap"] == 100 and same.calls == [] and not log.has("오늘 DART 호출")


# ── 7. 무상증자 루프의 시간 상한 (#228 1차 리뷰 M4) ─────────────────────────────────────────────────────────────────────────────
def slow_lookups(step):
    """(가짜 시계, kr_bonus_dart 대신) — 후보 하나를 물을 때마다 시계가 step 초 가요 (DART 2회 · '없음')."""
    now = [0.0]
    inner = two_calls()

    def slow(cl, corp, c, today, pref=False):
        now[0] += step
        return inner(cl, corp, c, today, pref)
    slow.seen = inner.seen
    return (lambda: now[0]), slow


@pytest.mark.parametrize("step", [30, 10])
def test_the_bonus_loop_stops_asking_after_its_time_limit(monkeypatch, step):
    """후보 하나에 30초면: 0 · 30 · … · 600초에 물은 21건 (42회) 뒤 630초 > 600 이라 그 뒤 39건은 묻지 않고 기다림 (한도 100 이 남아도 · 판정이 아니에요) ·
    로그가 크게 (지난 시간 · 센 수). 10초면 490초에 한도가 먼저 (49건 · 98회 · 그 줄 없음). 분할은 그대로 40 / 50 (시간 상한이 없어요)."""
    log = B.Log(monkeypatch)
    assert F.KR_BONUS_DART_MAX_SEC == 600
    clk, slow = slow_lookups(step)
    monkeypatch.setattr(F, "kr_bonus_dart", slow)
    sp, bs = split_seed(50), bonus_seed(60)
    cl = client(50, 60)
    _rows, info = F.kr_splits_fields(None, B.kr_rows(*[x["t"] for x in sp], *[c["t"] for c in bs]), [], cl, TODAY, seed=sp, px_date=PX, bseed=bs,
                                     bonus_clock=clk)
    b = info["bonus"]
    assert info["calls"] == 40 and info["wait"] == 10 and b["cap"] == 100
    if step == 30:
        assert slow.seen == [f"2{i:05d}" for i in range(21)] and b["calls"] == 42 and b["read"] == {"n": 21, "no": 21} and b["wait"] == 39
        assert sorted(x[0] for x in info["hold"] if x[2] == "bwait") == [f"2{i:05d}" for i in range(21, 60)]   # 보유 종목 빼기 목록에 그대로
        assert log.has("!! 한국 무상증자 — DART 확인이 시간 상한 600초를 넘어 (630초)", "새로 물은 판정 21", "DART 새 호출 42 / 한도 100회",
                       "묻지 못한 후보 39개는 기다림으로 다음 실행에")
        assert log.has("분할 40 / 한도 50회 · 무상증자 42 / 한도 100회")
    else:
        assert len(slow.seen) == 49 and b["calls"] == 98 and b["wait"] == 11 and not log.has("시간 상한")
