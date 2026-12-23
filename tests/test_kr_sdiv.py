# -*- coding: utf-8 -*-
"""한국 주식배당을 공시의 정확한 배율로 (12c · 2026-12-14 · 새 시험 파일).

Jack, 2026-12-13 (그대로): "12a no. 12b yes. 12c yes, after b." — 12c 로 물은 것: "Convert 주식배당 by the exact ratio in the company's filing?"
#243 은 두 스위치를 꺼서 실었어요 (#243 리뷰 B1). #256 (읽는 쪽) 은 2.0 이 주식배당 줄을 온주로만 세게 했어요 (Jack 2026-12-15 답 20: "Yes. Count whole shares
only, and keep it off until it's built."). 켜는 PR (claude/kr-sdiv-switch-on · 범주 2) 이 둘 다 켜요 — test_switches_are_on_after_jacks_yes 만 실리는 값을 봐요. 이 파일의 다른 시험은 스위치를 직접 정해요 (아래 _switches_on · _off_tests_switch_off): 이름이 test_off_ 로 시작하면 둘 다 끄고, 나머지는 둘 다 켜고:
- Q1 = 질문 8a (범주 1): 기록 시트의 줄 rec.sdiv — Jack 2026-12-15 답 20 의 줄 「{date} 전에 갖고 있던 주식은 주식배당으로 1주당 {x}주를 더 받았어요. 1주가 안 되는 몫은
  현금으로 주기 때문에 주식 수에는 넣지 않았어요.」 (12-14 에 물은 「{date} 주식배당으로 1주당 {x}주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요.」 대신)
  (KR_SDIV_ROWS_ON: 파이프라인이 주식배당 줄을 싣고, 관문 · 다시 보기가 "sdiv" 영수증을 주식배당의 확인으로 봐요).
- Q2 = 질문 8b (범주 2): 관문 '주식 분할 목록 (splits)' 이 깨끗한 분수가 아닌 주식배당 배율을 그 줄의 주식배당 영수증 하나로 받아요 (KR_SDIV_EXACT_ON).

여기서 보는 것:
1. 공시 원문 읽기 (parse_kr_sdiv_doc): 진짜 원문 7개 (tests/fixtures/kr_sdiv · cp949 · utf-8 · 정정본) — x · D · N · B (자기주식을 뺀 대상) · 배당기준일 ·
   CJ 2018 (보통주 '-' · 신형우선주로 줌) nox · 기가레인 2017 (x 0.03 이 D 와 맞지 않음) tie.
2. 영수증의 확인: 파이프라인 kr_sdiv_rc_pass 와 관문 kr_sdiv_receipt_ok 가 많은 영수증에서 같은 답 · 확인마다 거절 · 시드 282줄이 모두 지나요.
3. 시드 data/kr_sdiv_seed.csv: 282줄 · 93종목 · 줄 하나라도 틀리면 파일 전체를 받지 않아요 · 다른 시드 · 고정 표의 사건과 배당락 ~ 상장 사이에 겹치지 않아요 ·
   남겨 둔 18건은 없어요.
4. 매일 실행: 시드의 줄 · 영수증 · 다음 실행에 그대로 (영수증 칸이 지워지지 않게) · 스위치 · 같은 날 · 사이의 다른 줄 · 다시 보기 거절 · 보유 종목 빼기 목록의
   주식배당 줄 셋이 빠짐 · 목록 파일의 배당락 후보 → DART (014 는 앞 판) → 적어 둔 결정 → 다음 일별 시세의 상장일 → 줄 · 한도 · 시간 · 보관본.
5. 관문: 실패 줄이 받는 단 한 경우 · 경고 줄.
6. 2.0 (splitline.js · lots.js · sdiv.js): 주식배당 줄은 분할 · 무상증자 줄이 아니고 rec.sdiv 줄 ({x} 는 공시의 x 그대로 · sdivText) · ratioText (줄의 수 그대로 ·
   2026-12-14 부터) · 주식 수는 온주만 (Jack 2026-12-15 답 20: floor(가진 주식 × x) 를 더해요 · tests/test_kr_sdiv_whole.py 가 자세히 봐요).
"""
import collections
import copy
import datetime as dt
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading

import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import test_kr_splits as K  # noqa: E402  (한국 분할이 실린 관문 픽스처)
import test_v196a_fxhist_splits as T196  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "kr_sdiv")
TODAY = dt.date(2026, 12, 14)
SEED = F.load_kr_sdiv_seed()
SEED_BY = {(e["t"], e["d"]): e for e in SEED}
SPL, SPC = T196.SPL, T196.SPC
ODD = "깨끗한 분수가 아니에요"


class Log:
    def __init__(self, monkeypatch):
        self.lines = []
        monkeypatch.setattr(F, "log", lambda *a: self.lines.append(" ".join(str(x) for x in a)))

    def has(self, *words):
        return any(all(w in ln for w in words) for ln in self.lines)


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    return Log(monkeypatch)


PIN = "test_switches_are_on_after_jacks_yes"


@pytest.fixture(autouse=True)
def _switches_on(request, monkeypatch):
    """이 파일의 시험은 Jack 의 "yes" 뒤처럼 두 스위치를 켜고 봐요 (fetch_data 는 validate_data 에서 값을 불러 둘 다 바꿔요) — 꺼진 것을 지키는 시험만 빼요."""
    if request.node.name == PIN or request.node.name.startswith("test_off_"):
        return
    for mod in (F, V):
        monkeypatch.setattr(mod, "KR_SDIV_ROWS_ON", True)
        monkeypatch.setattr(mod, "KR_SDIV_EXACT_ON", True)


@pytest.fixture(autouse=True)
def _off_tests_switch_off(request, monkeypatch):
    """#256: test_off_ 로 시작하는 시험은 실리는 값에 기대지 않고 둘 다 끄고 봐요 (끈 길이 #243 앞의 main 과 같은지) — 꺼져 실리는 동안은 아무것도 바꾸지 않고,
    켠 뒤 (claude/kr-sdiv-switch-on) 에는 나중에 끈 날처럼."""
    if request.node.name.startswith("test_off_"):
        for mod in (F, V):
            monkeypatch.setattr(mod, "KR_SDIV_ROWS_ON", False)
            monkeypatch.setattr(mod, "KR_SDIV_EXACT_ON", False)


def test_switches_are_on_after_jacks_yes():
    # #243 은 둘 다 꺼서 실었어요 (리뷰 B1). 켜는 PR (claude/kr-sdiv-switch-on) 이 둘 다 켜요 — 질문 8a (기록 시트의 주식배당 줄 rec.sdiv — 범주 1) 와 8b (관문이
    # 깨끗하지 않은 주식배당 배율을 그 줄의 영수증으로 받음 — 범주 2) 에 Jack 이 "yes" 라고 한 뒤에만 머지해요 (Jack 2026-12-15 답 20 · 질문 8 은 "8. Covered under
    # 20"), 읽는 쪽 #256 이 실리고 하루 넘게 지난 뒤에 (#256 리뷰 S1). 실린 줄은 2.0 이 사용자 포트폴리오에 저장해요 (lots.js withStoredSdivsChecked · deck.sdivs) —
    # 이 PR 만 되돌리는 것은 괜찮아요 (test_off_rows_published_while_on_stay_counted_after_the_switches_go_off) · 줄이 실린 뒤 읽는 쪽은 되돌리지 않아요 (RUNBOOK '주식배당')
    assert V.KR_SDIV_ROWS_ON is True and V.KR_SDIV_EXACT_ON is True
    assert F.KR_SDIV_ROWS_ON is True and F.KR_SDIV_EXACT_ON is True


def doc(rc):
    with open(os.path.join(FIX, f"{rc}.xml"), "rb") as f:
        return F.dvwhy_doc_text({f"{rc}.xml": f.read()}, rc)


# ── 1. 공시 원문 읽기 ───────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("rc, x, D, N, B, dr", [
    ("20181219800160", 0.05, 512291, 10490296, 10245820, "2018-12-31"),          # 일동홀딩스 2018 (cp949 · 자기주식 244,476주를 뺀 대상)
    ("20221230900441", 0.05, 301772, 6662071, 6035456, "2022-12-31"),            # 메디톡스 2022 [기재정정] (정정 표 뒤의 고친 양식)
    ("20211217900485", 0.05, 255055, 5213207, 5101114, "2021-12-31"),            # 비나텍 2021 (cp949)
    ("20221230900628", 0.0516983, 5000000, 96714952, 96714952, "2022-12-31"),    # HLB생명과학 2022 [기재정정] (x 0.0517008 → 0.0516983 · B = N)
    ("20241213800042", 0.05, 10251543, 217078554, 205030873, "2024-12-31"),      # 셀트리온 2024
])
def test_parser_reads_the_filed_numbers(rc, x, D, N, B, dr):
    p, why = F.parse_kr_sdiv_doc(doc(rc), rc)
    assert why is None, why
    assert (p["rc"], p["x"], p["D"], p["N"], p["B"], p["dr"]) == (rc, x, D, N, B, dr), p
    assert abs(p["x"] * p["B"] - p["D"]) <= F.KR_SDIV_RC_TIE + p["D"] * 1e-6


def test_parser_refuses_what_it_cannot_confirm():
    assert F.parse_kr_sdiv_doc(doc("20181220800750"), "20181220800750") == (None, "nox")     # CJ 2018: 보통주 '-' (신형우선주로 줌)
    assert F.parse_kr_sdiv_doc(doc("20171214900316"), "20171214900316") == (None, "tie")     # 기가레인 2017: x 0.03 × B ≠ D
    assert F.parse_kr_sdiv_doc("", "x") == (None, "unread") and F.parse_kr_sdiv_doc(None, "x") == (None, "unread")
    assert F.parse_kr_sdiv_doc("<body>주식배당결정 1. 1주당 배당주식수 보통주식 0.05</body>", "x") == (None, "unread")
    # 숫자 칸이 망가지면 읽지 못함 (지어내지 않아요)
    t = doc("20181219800160").replace("512,291", "51x,291")
    assert F.parse_kr_sdiv_doc(t, "x")[0] is None


# ── 2. 영수증의 확인 (파이프라인 · 관문 같은 수 · 코드는 따로) ──────────────────────────────────────────────────────────

def sdiv_rc(t, d="2026-03-26", x=0.0644504, N=10_000_000, treas=0, src="seed", rc="20260310000001", **change):
    """확인을 지나는 주식배당 영수증 (배당락 d · 기준일 = d 다음 평일 (T+2 의 배당락 날이 d · 2026-12-16 Jack F1 — 예전 d + 5 는 날짜가 정확히 맞지 않아요) ·
    상장 d + 25 · 시세 = m)."""
    d0 = dt.date.fromisoformat(d)
    r0 = d0 + dt.timedelta(days=1)
    while r0.weekday() >= 5:
        r0 += dt.timedelta(days=1)
    B = N - treas
    D = round(x * B)
    m = 1 + D / N
    c = {"rule": "sdiv", "dx": d, "dr": r0.isoformat(), "dl": (d0 + dt.timedelta(days=25)).isoformat(), "x": x,
         "D": float(D), "N": float(N), "B": float(B), "m": round(m, 9), "tau": round(1 - (m - 1) / x, 6), "px": round(m, 6), "shr": round(m, 6), "dD": 1.0}
    c.update(change)
    return [t, d, round(1 + x, 9), "sdiv", rc, src, c]


def both(rc):
    a, b = F.kr_sdiv_rc_pass(rc), V.kr_sdiv_receipt_ok(rc)
    assert a == b == F.kr_split_rc_pass(rc) == V.kr_split_receipt_ok(rc), (a, b, rc)
    return a


def test_every_seed_receipt_passes_both_checks():
    assert len(SEED) == 282 and len({e["t"] for e in SEED}) == 93
    assert all(both(e["rec"]) for e in SEED)
    assert sum(1 for e in SEED if not V.simple_ratio(e["rec"][2])) == 178           # 깨끗한 분수가 아닌 배율 (Q2 가 없으면 실패 줄이 거절해요)


@pytest.mark.parametrize("change, ok", [
    ({}, True), ({"treas": 2_000_000}, True),                                       # 자기주식 20% (τ 0.2)
    ({"dD": 1.025}, True), ({"dD": 1.035}, False),                                   # 상장일에 늘어난 주식 수 ÷ D: ± 3%
    ({"shr_off": 1.009}, True), ({"shr_off": 1.011}, False),                         # 상장일 주식 수의 비: m ± 1%
    ({"px_off": 1.009}, True), ({"px_off": 1.012}, False),                           # 배당락 기준가의 비: m ± min(1%, 움직임의 반)
    ({"x": 1.01}, False), ({"treas": 6_000_000}, False),                            # x > 1 · τ > 50%
    ({"dr": "2026-03-26"}, False), ({"dr": "2026-04-10"}, False), ({"dr": "2026-04-11"}, False),  # 기준일: 배당락 뒤 15일 안이어도 그 배당락 날이 아니면 (Jack F1)
    ({"dr": "2026-03-28"}, True), ({"dr": "2026-03-29"}, True), ({"dr": "2026-03-30"}, False),    # 토 · 일인 기준일 (그 앞 거래일 금 3-27 의 앞 거래일이 3-26) · 월이면 3-27
    ({"dl": "2026-09-02"}, True), ({"dl": "2026-09-03"}, False),                    # 상장: 배당락 뒤 160일 안
    ({"rc": "20251226000001"}, True), ({"rc": "20251225000001"}, False),            # 접수번호의 날: 배당락 앞 90일 ~ 상장일
    ({"rc": "20260421000001"}, False), ({"rc": "2026031000001"}, False),
    ({"rule": "bonus"}, False), ({"src": "doc"}, True), ({"src": "fric"}, False), ({"m": 1.07}, False), ({"D": 650000.0}, False),
    ({"B": 10_000_001.0}, False), ({"r": 1.0644505}, False), ({"dx": "2026-03-27"}, False), ({"kind": "Sdiv"}, False),
])
def test_receipt_checks_agree_and_refuse_each_way(change, ok):
    change = dict(change)
    rc = sdiv_rc("123450", treas=change.pop("treas", 0), rc=change.pop("rc", "20260310000001"), src=change.pop("src", "seed"))
    if "shr_off" in change:
        rc[6]["shr"] = round(rc[6]["m"] * change.pop("shr_off"), 6)
    if "px_off" in change:
        rc[6]["px"] = round(rc[6]["m"] * change.pop("px_off"), 6)
    if "r" in change:
        rc[2] = change.pop("r")
    if "kind" in change:
        rc[3] = change.pop("kind")
    rc[6].update(change)
    got = F.kr_sdiv_rc_pass(rc)
    assert got == V.kr_sdiv_receipt_ok(rc) == ok, (change, rc)


def test_the_pipelines_receipt_check_agrees_with_the_gates_on_many_receipts():
    rnd = random.Random(1214)
    n_ok = 0
    for _ in range(3000):
        e = SEED[rnd.randrange(len(SEED))]["rec"]
        rc = copy.deepcopy(e)
        for _k in range(rnd.randint(1, 2)):
            k = rnd.choice(["x", "D", "N", "B", "m", "px", "shr", "dD", "dr", "dl", "dx", "r", "rc"])
            if k == "r":
                rc[2] = rc[2] * rnd.choice([1, 1 + 1e-10, 1.001, 0.999])
            elif k == "rc":
                rc[4] = (dt.date.fromisoformat(rc[1]) + dt.timedelta(days=rnd.randint(-100, 170))).strftime("%Y%m%d") + "000001"
            elif k in ("dr", "dl", "dx"):
                rc[6][k] = (dt.date.fromisoformat(rc[6][k]) + dt.timedelta(days=rnd.randint(-20, 20))).isoformat()
            else:
                rc[6][k] = rc[6][k] * rnd.choice([1, 1.0005, 0.995, 1.02, 0.97, 1.2])
        n_ok += both(rc)
    assert 100 < n_ok < 3000


def test_check_names_the_failing_rule():
    e = dict(SEED_BY[("068270", "2024-12-27")])                                      # 셀트리온 2024 ×1.05
    assert F.kr_sdiv_check(e, "doc")[0][5] == "doc"
    for change, why in (({"base": e["base"] * 0.98}, "px"), ({"sa": e["sb"] + e["D"] * 1.05}, "list"), ({"dl": "2025-12-01"}, "list"),
                        ({"dr": e["d"]}, "date"), ({"x": 1.2}, "x"), ({"B": e["B"] + 1000}, "tie"), ({"rc": "bad"}, "unread"),
                        ({"sa": None}, "unread"), ({"rc": "20230101000001"}, "date")):
        assert F.kr_sdiv_check({**e, **change}, "doc") == (None, why), change


# ── 3. 시드 ─────────────────────────────────────────────────────────────────────────────────────────────────────

def test_seed_refuses_the_whole_file_on_one_bad_line(tmp_path):
    src = open(F.KR_SDIV_SEED_PATH, encoding="utf-8").read().splitlines()
    head = [i for i, ln in enumerate(src) if ln == F.KR_SDIV_SEED_HEAD][0]
    first = src[head + 1].split(",")

    def write(lines):
        p = tmp_path / "s.csv"
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return str(p)
    assert len(F.load_kr_sdiv_seed(write(src))) == 282
    bad = [",".join(first[:4] + ["0.06"] + first[5:])]                                # x 가 D 와 맞지 않아요
    for lines in (src[:head + 1] + bad + src[head + 2:], src + [src[head + 1]],          # 틀린 줄 · 같은 사건 두 번
                  src[:head] + ["code,date"] + src[head + 1:], src + [",".join(["000235"] + first[1:])],   # 머리줄 · 우선주
                  src + [",".join(first[:-1])]):                                         # 칸 수
        with pytest.raises(RuntimeError):
            F.load_kr_sdiv_seed(write(lines))


def test_seed_leaves_out_the_events_it_cannot_confirm_and_any_other_row_in_the_window():
    """남겨 둔 18건 (확인하지 못함 · 사이에 다른 사건) 은 시드에 없어요 (그 보유 종목은 예전처럼 옛 주식 수) · 시드 사건의 배당락 ~ 상장일 사이에 같은 종목의
    분할 · 무상증자 시드 · 고정 표 사건이 없어요 (곱하면 넘쳐요)."""
    left = [("000670", "2024-12-27"), ("001040", "2018-12-27"), ("032960", "2018-12-27"), ("036810", "2024-12-27"), ("045300", "2021-12-29"),
            ("049080", "2017-12-27"), ("068760", "2025-12-29"), ("078890", "2022-12-28"), ("084670", "2017-12-27"), ("090150", "2021-12-29"),
            ("115450", "2022-12-28"), ("115450", "2023-12-27"), ("189690", "2016-06-29"), ("189690", "2017-06-29"), ("189690", "2018-06-28"),
            ("225220", "2022-12-28"), ("357230", "2023-12-27"), ("238090", "2018-12-27")]
    assert len(set(left)) == 18 and not set(left) & set(SEED_BY)
    other = collections.defaultdict(list)
    bseed, _bad = F.load_kr_bonus_seeds(F.KR_BONUS_SEED_PATHS + (F.KR_BONUS_SEED_SMALL_PATH,))
    for c in list(bseed) + list(F.load_kr_split_seed()):
        other[c["t"]] += [c["d"], c.get("dp") or c["d"], c.get("dl") or c["d"]]
    for (t, d) in list(F.SPLIT_OVERRIDES) + list(F.KR_SPLIT_OVERRIDES):
        other[t].append(d)
    for e in SEED:
        hit = [x for x in other.get(e["t"], []) if e["d"] <= x <= e["rec"][6]["dl"]]
        assert not hit, (e["t"], e["d"], hit)


NHN, NHN_D = "060250", "2021-12-29"
NHN_LINE = "060250,2021-12-29,2021-12-31,2022-04-22,0.12,4144196,36016415,34534967,20211220900417,36750,33000,36016415,40160611"


def test_nhn_kcp_2021_stock_dividend_is_in_the_seed_from_its_own_filing():
    """2026-12-23: NHN KCP 060250 의 2021-12-29 주식배당 (1주당 0.12주) 이 12c 의 시드에 빠져 있었어요 — 12a 의 후보 찾기가 같은 종목의 다른 사건 (2021-11-25
    무상증자 ×1.5 · 새 주식 상장 2021-12-20) 에서 10일 (KR_HOLD_NEAR_DAYS) 안의 날을 '이미 목록에 있음' 으로 뺐어요. 줄은 다른 시드 줄과 같은 길로 만들었어요:
    공시 주식배당결정 20211220900417 (DART · 정정 없음 · 2021-10-30 ~ 2022-01-28 의 거래소 수시공시 목록에 이것 하나) — 1주당 0.12 · 배당주식총수 4,144,196 ·
    발행주식총수 36,016,415 (무상증자 뒤 24,502,769 + 11,513,646) · 자기주식 1,481,448 을 뺀 34,534,967 주 대상 · 배당기준일 2021-12-31 · 다음(Daum) 일별 시세:
    2021-12-28 종가 36,750 → 2021-12-29 기준가 33,000 · 2022-04-22 에 상장주식수 36,016,415 → 40,160,611 (+4,144,196). 무상증자의 두 날 (2021-11-25 ·
    2021-12-20) 은 이 주식배당의 배당락 ~ 상장 (2021-12-29 ~ 2022-04-22) 밖이라 곱해지지 않아요. 2.0: 2021-11-25 ~ 12-28 에 산 100주는 112주, 그 뒤에 산 것은 그대로."""
    with open(F.KR_SDIV_SEED_PATH, encoding="utf-8") as f:
        assert [ln.rstrip("\n") for ln in f].count(NHN_LINE) == 1
    e = SEED_BY[(NHN, NHN_D)]
    assert e["rec"] == [NHN, NHN_D, 1.12, "sdiv", "20211220900417", "seed",
                        {"rule": "sdiv", "dx": NHN_D, "dr": "2021-12-31", "dl": "2022-04-22", "x": 0.12, "D": 4144196.0, "N": 36016415.0,
                         "B": 34534967.0, "m": 1.11506409, "tau": 0.041133, "px": 1.113636, "shr": 1.115064, "dD": 1.0}]
    assert both(e["rec"]) and V.kr_sdiv_day_ok(D_(NHN_D), D_("2021-12-31"))
    assert e["B"] == e["N"] - 1481448 and abs(e["x"] * e["B"] - e["D"]) <= F.KR_SDIV_RC_TIE and e["N"] == 24502769 + 11513646
    assert e["sa"] - e["sb"] == e["D"]
    for d in ("2021-11-25", "2021-12-20"):                                                    # 무상증자 (bonus.held 'tau' · 보유 종목 빼기 bheld) 의 두 날
        assert not (NHN_D <= d <= e["dl"])
    assert sorted(k[1] for k in SEED_BY if k[0] == NHN) == ["2016-12-28", "2017-12-27", "2018-12-27", "2020-12-29", NHN_D]


SEOBU, SEOBU_D = "006730", "2017-12-27"
SEOBU_LINE = "006730,2017-12-27,2017-12-31,2018-04-26,0.1,4701753,47169454,47017536,20171204900032,14600,13300,47169454,51871207"


def test_seobu_td_2017_stock_dividend_is_in_the_seed_from_its_own_filing():
    """2026-12-23: 서부T&D 006730 의 2017-12-27 주식배당 (1주당 0.1주) 도 NHN KCP 와 같은 까닭으로 시드에 빠져 있었어요 — 같은 종목의 2017-11-20 무상증자
    (×1.25 · 새 주식 상장 2017-12-19) 가 배당락 8일 앞이라 12a 의 후보 찾기가 '이미 목록에 있음' 으로 뺐어요 (KR_HOLD_NEAR_DAYS 10일). 줄은 다른 시드 줄과 같은 길:
    공시 주식배당결정 20171204900032 (DART · 정정 없음) — 1주당 0.1 · 배당주식총수 4,701,753 · 발행주식총수 47,169,454 (무상증자 상장 뒤 그대로) · 자기주식
    151,918 을 뺀 47,017,536 주 대상 · 배당기준일 2017-12-31 · 다음(Daum) 일별 시세: 2017-12-26 종가 14,600 → 2017-12-27 기준가 13,300 · 2018-04-26 에
    상장주식수 47,169,454 → 51,871,207 (+4,701,753 · 다음 줄 2018-12-27 의 shares_before 와 같아요). 무상증자의 두 날 (2017-11-20 · 2017-12-19) 은 이 주식배당의
    배당락 ~ 상장 (2017-12-27 ~ 2018-04-26) 밖이라 곱해지지 않아요. 무상증자 줄은 이미 실려 있어 (fric) 2017-12-27 앞에 산 보유 종목은 모두 이 줄로 고쳐져요."""
    with open(F.KR_SDIV_SEED_PATH, encoding="utf-8") as f:
        assert [ln.rstrip("\n") for ln in f].count(SEOBU_LINE) == 1
    e = SEED_BY[(SEOBU, SEOBU_D)]
    assert e["rec"] == [SEOBU, SEOBU_D, 1.1, "sdiv", "20171204900032", "seed",
                        {"rule": "sdiv", "dx": SEOBU_D, "dr": "2017-12-31", "dl": "2018-04-26", "x": 0.1, "D": 4701753.0, "N": 47169454.0,
                         "B": 47017536.0, "m": 1.099677919, "tau": 0.003221, "px": 1.097744, "shr": 1.099678, "dD": 1.0}]
    assert both(e["rec"]) and V.kr_sdiv_day_ok(D_(SEOBU_D), D_("2017-12-31"))
    assert e["B"] == e["N"] - 151918 and abs(e["x"] * e["B"] - e["D"]) <= F.KR_SDIV_RC_TIE
    assert e["sa"] - e["sb"] == e["D"] and e["sa"] == SEED_BY[(SEOBU, "2018-12-27")]["sb"]
    for d in ("2017-11-20", "2017-12-19"):                                                    # 무상증자 (실린 줄 fric) 의 권리락 · 상장 날
        assert not (SEOBU_D <= d <= e["dl"])
    assert sorted(k[1] for k in SEED_BY if k[0] == SEOBU) == [SEOBU_D, "2018-12-27", "2019-12-27", "2020-12-29", "2021-12-29", "2022-12-28",
                                                              "2023-12-27"]

# ── 4. 매일 실행 ────────────────────────────────────────────────────────────────────────────────────────────────

CEL, CEL_D = "068270", "2024-12-27"


def kr_rows(*codes, pxd=None):
    return [{"t": t, "nk": t, "cls": "kr", "cap": 1.0, **({"pxd": pxd} if pxd else {})} for t in codes]


def bundle(seed=(), dec=(), trig=(), held=(), gone=(), seed_err=None):
    return {"seed": [dict(e) for e in seed], "seedErr": seed_err, "trig": [list(x) for x in trig],
            "st": {"dec": [list(x) for x in dec], "held": [list(x) for x in held], "gone": [list(x) for x in gone]}}


def run(sdiv, kr=None, prev=None, client=None, px="2026-12-11", today=TODAY, bonus_clock=None):
    codes = {e["t"] for e in sdiv.get("seed") or []} | {x[0] for x in sdiv["st"]["dec"]} | {x[0] for x in sdiv.get("trig") or []}
    return F.kr_splits_fields(prev, kr or kr_rows(*sorted(codes)), [], client, today, seed=[], px_date=px, bseed=[], sdiv=sdiv,
                              bonus_clock=bonus_clock)


def test_the_run_log_names_a_new_sdiv_row_a_sdiv_not_a_split(_quiet):
    """#256 리뷰 NIT 4: 실행 로그의 '한국 주식 분할: … 새 줄' 이 주식배당 줄을 '1.05:1 분할' 이 아니라 '주식배당 ×1.05' 로 적어요 (로그만 · 줄 · 영수증은 그대로)."""
    rows, info = run(bundle([SEED_BY[(CEL, CEL_D)], SEED_BY[("028300", "2022-12-28")]]))
    assert sorted(rows) == sorted([[CEL, CEL_D, 1.05], ["028300", "2022-12-28", SEED_BY[("028300", "2022-12-28")]["rec"][2]]])
    assert _quiet.has("한국 주식 분할: 2건 (새로 2", "068270", "2024-12-27 주식배당 ×1.05", "028300", "2022-12-28 주식배당 ×1.0429778")
    assert not _quiet.has("한국 주식 분할:", "1.05:1 분할")


def next_prev(rows, info):
    info = {k: v for k, v in info.items() if not k.startswith("_")}
    return json.loads(json.dumps({"splits": rows, "splitsKr": info}, allow_nan=False))


def test_seed_rows_publish_with_their_receipts_and_stay_the_next_day():
    seed = [SEED_BY[(CEL, CEL_D)], SEED_BY[("001530", "2024-12-27")], SEED_BY[("028300", "2022-12-28")]]
    rows, info = run(bundle(seed))
    assert sorted(rows) == sorted([e["t"], e["d"], e["rec"][2]] for e in seed)
    sd = info["sdiv"]
    assert sd["new"] == sorted([e["t"], e["d"], e["rec"][2]] for e in seed) and info["new"] == sd["new"]
    rec = {(x[0], x[1]): x for x in info["rows"]}
    assert all(rec[(e["t"], e["d"])] == e["rec"] for e in seed)
    data = {"splits": rows, "splitsKr": info}
    assert V.kr_split_new_bad(data) == [] and V.kr_sdiv_exact(data) == {(e["t"], e["d"]): e["rec"][2] for e in seed}
    # 다음 날: 같은 줄 · 영수증의 모든 칸이 그대로 (kr_split_chk_clean 이 주식배당 칸을 남겨요) · 새 줄 없음
    prev = next_prev(rows, info)
    rows2, info2 = run(bundle(seed), prev=prev)
    assert sorted(rows2) == sorted(rows) and info2["sdiv"]["new"] == [] and info2["new"] == []
    rec2 = {(x[0], x[1]): x for x in info2["rows"]}
    assert all(rec2[(e["t"], e["d"])] == e["rec"] for e in seed)
    assert V.kr_sdiv_exact({"splits": rows2, "splitsKr": info2}) == V.kr_sdiv_exact(data)
    # 시드를 읽지 못한 날도 실린 줄 · 영수증은 그대로 (지난 발행본에서) · 경고
    rows3, info3 = run(bundle([], seed_err="RuntimeError: x"), kr=kr_rows(*[e["t"] for e in seed]), prev=prev)
    assert sorted(rows3) == sorted(rows) and info3["sdiv"]["seedErr"] is True
    assert {(x[0], x[1]): x for x in info3["rows"]} == rec2


def test_off_a_published_row_without_its_receipt_is_left_alone_as_on_main(_quiet):
    """#243 2차 리뷰 N1: 스위치가 꺼져 있으면 시드의 주식배당과 같은 (코드, 날짜, 배율) 의 실린 줄에 영수증이 없어도 다시 붙이지 않아요 — main 처럼
    (그 줄 · 영수증 · 다른 칸이 시드 없이 돌린 것과 같아요 · splitsKr.sdiv 만 더해요)."""
    e = SEED_BY[("000230", "2018-12-27")]
    assert e["rec"][2] == 1.05
    for rec_rows in ([], [["000230", "2018-12-27", 1.05, "fixed", "SPLIT_OVERRIDES"]]):    # 영수증이 없거나 깨짐 (여섯 칸이 아님)
        prev = {"splits": [["000230", "2018-12-27", 1.05]], "splitsKr": {"rows": rec_rows}}
        rows, info = run(bundle([e]), prev=copy.deepcopy(prev))
        rows0, info0 = run(bundle(), kr=kr_rows("000230"), prev=copy.deepcopy(prev))
        assert rows == rows0 == [["000230", "2018-12-27", 1.05]]
        assert not any(len(x) > 3 and x[3] == "sdiv" for x in info["rows"])
        assert {k: v for k, v in info.items() if k != "sdiv"} == {k: v for k, v in info0.items() if k != "sdiv"}
        assert not _quiet.has("영수증을 다시 붙임")


def test_a_published_row_whose_receipt_was_lost_gets_the_seeds_receipt_back():
    e = SEED_BY[(CEL, CEL_D)]
    rows, info = run(bundle([e]))
    prev = next_prev(rows, info)
    prev["splitsKr"]["rows"] = [x[:6] for x in prev["splitsKr"]["rows"]]               # 세 확인 칸을 잃은 영수증
    rows2, info2 = run(bundle([e]), prev=prev)
    assert info2["sdiv"]["new"] == [] and [x for x in info2["rows"] if x[0] == CEL] == [e["rec"]]


def test_switches_hold_rows_back_but_keep_the_decisions(monkeypatch):
    seed = [SEED_BY[(CEL, CEL_D)], SEED_BY[("000230", "2018-12-27")]]
    dec_ok = dec_row(listed=True)
    monkeypatch.setattr(F, "KR_SDIV_ROWS_ON", False)
    rows, info = run(bundle(seed, dec=[dec_ok]), px="2027-04-12", today=dt.date(2027, 4, 13))          # 결정의 상장일 뒤
    assert rows == [] and info["sdiv"]["new"] == [] and {x[3] for x in info["sdiv"]["held"]} == {"off"} and info["sdiv"]["heldN"] == 3
    assert info["sdiv"]["dec"] == [dec_ok] and info["sdiv"]["on"] is False                # 켜면 실리게 결정은 그대로
    monkeypatch.setattr(F, "KR_SDIV_ROWS_ON", True)
    monkeypatch.setattr(F, "KR_SDIV_EXACT_ON", False)                                   # Q2 가 "no" 면: 깨끗한 분수 (21:20) 만
    e3 = SEED_BY[("001530", "2016-12-28")]                                              # DI동일 ×1.025 (41:40 — 깨끗하지 않아요)
    rows, info = run(bundle(seed + [e3]))
    assert sorted(rows) == sorted([e["t"], e["d"], e["rec"][2]] for e in seed)
    assert [x[:2] + [x[3]] for x in info["sdiv"]["held"]] == [["001530", "2016-12-28", "exact"]]


def test_same_day_and_in_between_rows_are_held_for_a_person():
    e = SEED_BY[(CEL, CEL_D)]
    prev = {"splits": [[CEL, CEL_D, 2.0], [CEL, "2025-02-03", 1.5]], "splitsKr": {"rows": []}}
    rows, info = run(bundle([e]), prev=prev)
    assert [x[3] for x in info["sdiv"]["held"]] == ["dup"] and not info["sdiv"]["new"]
    prev = {"splits": [[CEL, "2025-02-03", 1.5]], "splitsKr": {"rows": []}}            # 배당락 2024-12-27 ~ 상장 2025-04-16 사이
    rows, info = run(bundle([e]), prev=prev)
    assert [x[3] for x in info["sdiv"]["held"]] == ["near"] and not info["sdiv"]["new"]
    prev = {"splits": [[CEL, "2025-04-17", 1.5]], "splitsKr": {"rows": []}}            # 상장 뒤의 줄은 상관없어요
    rows, info = run(bundle([e]), prev=prev)
    assert info["sdiv"]["new"] == [[CEL, CEL_D, 1.05]]
    rows, info = run(bundle([e]), prev=next_prev(rows, info))
    assert info["sdiv"]["held"] == [] and info["sdiv"]["new"] == []
    # 오늘 목록에 없는 종목 · 그 종목의 가격 날짜 앞 사건은 싣지 않아요
    rows, info = run(bundle([e]), kr=kr_rows("005930"))
    assert CEL not in {x[0] for x in rows} and info["sdiv"]["new"] == []


def test_off_with_both_switches_off_no_sdiv_row_publishes_and_the_hold_list_keeps_its_lines():
    """#243 리뷰 B1: 실리는 그대로 (둘 다 꺼짐) — 주식배당 줄 · 영수증 없음 · 결정은 'off' 로 남고 · 보유 종목 빼기 목록의 시드 셋은 그대로 (main 과 같아요)."""
    keys = [("028300", "2022-12-28"), ("067990", "2020-12-29"), ("038620", "2017-12-27")]
    codes = [k[0] for k in keys] + [CEL]
    seed = [SEED_BY[k] for k in keys] + [SEED_BY[(CEL, CEL_D)]]
    rows, info = F.kr_splits_fields(None, kr_rows(*codes), [], None, TODAY, seed=[], px_date="2026-12-11", bseed=[],
                                    oseed=F.load_kr_hold_odd(today=TODAY), sdiv=bundle(seed))
    assert rows == [] and info["new"] == [] and info["rows"] == [] and info["sdiv"]["new"] == [] and info["sdiv"]["on"] is False
    assert {x[3] for x in info["sdiv"]["held"]} == {"off"} and info["sdiv"]["heldWhy"] == {"off": 4}
    assert set(keys) <= {(x[0], x[1]) for x in info["hold"]}


def test_off_sdiv_receipts_pass_only_while_rows_are_on(monkeypatch):
    """#243 리뷰 S2: 종류 "sdiv" 영수증은 KR_SDIV_ROWS_ON 일 때만 주식배당의 확인으로 (꺼져 있으면 main 처럼 받지 않아요 · 관문 · 다시 보기 같은 값)."""
    good = SEED_BY[(CEL, CEL_D)]["rec"]
    assert V.kr_sdiv_receipt_ok(good) and F.kr_sdiv_rc_pass(good)                       # 주식배당의 확인 자체는 스위치와 상관없어요
    assert not V.kr_split_receipt_ok(good) and not F.kr_split_rc_pass(good)
    for mod in (F, V):
        monkeypatch.setattr(mod, "KR_SDIV_ROWS_ON", True)
    assert V.kr_split_receipt_ok(good) and F.kr_split_rc_pass(good)


def test_off_exact_switch_keeps_only_rows_already_published():
    """#243 리뷰 S1: KR_SDIV_EXACT_ON 이 꺼져도 이미 실린 줄 (오늘 새 줄이 아니고 · 직전 발행본에 같은 배율) 은 그 영수증으로 받아요 — 2.0 이 이미
    저장했어요 · 끈 뒤에도 발행이 멈추지 않게. 새 줄 · 직전 발행본에 없거나 배율이 다른 줄은 예전처럼 실패."""
    t = kr_code()
    good = sdiv_rc(t)
    rep, row = gate(t, [good])                                                                 # 오늘 새 줄
    assert row[3] == "FAIL" and ODD in row[1]
    cur, prev, final = K.gate_pair(new_kr=(("005930", "2018-05-04", 50.0), (t, "2026-03-26", 1.0644504)),
                                   prev_kr=(("005930", "2018-05-04", 50.0), (t, "2026-03-26", 1.0644504)))
    cur["data"]["splitsKr"]["rows"] = [x for x in cur["data"]["splitsKr"]["rows"] if x[0] != t] + [good]
    assert T196.row(T196.check(cur, prev, final), SPL)[3] == "PASS"                          # 이미 실린 줄
    prev["data"]["splits"] = [x if x[0] != t else [t, x[1], 1.0644] for x in prev["data"]["splits"]]
    assert T196.row(T196.check(cur, prev, final), SPL)[3] == "FAIL"                          # 직전 발행본의 배율과 달라요
    data = {"splitsKr": {"rows": [good], "new": []}}
    assert V.kr_sdiv_exact(data, {"splits": [[t, "2026-03-26", 1.0644504]]}) == {(t, "2026-03-26"): 1.0644504}
    assert V.kr_sdiv_exact(data, {"splits": []}) == {} and V.kr_sdiv_exact(data, {}) == {}
    assert V.kr_sdiv_exact(data) == {(t, "2026-03-26"): 1.0644504}                           # 사이트 점검 · bootstrap (직전 발행본 없음): 새 줄이 아니면
    assert V.kr_sdiv_exact({"splitsKr": {"rows": [good], "new": [[t, "2026-03-26", 1.0644504]]}}) == {}
    assert V.kr_sdiv_exact({"splitsKr": {"rows": [good]}}) == {}                               # new 가 없으면 받지 않아요


def test_sdiv_windows_read_only_published_rows_with_an_sdiv_receipt():
    w = sdiv_rc(CEL, d="2024-12-27")
    rows = [[CEL, "2024-12-27", w[2]], ["005930", "2018-05-04", 50.0]]
    rec = {(CEL, "2024-12-27"): w, ("005930", "2018-05-04"): ["005930", "2018-05-04", 50.0, "fixed", "SPLIT_OVERRIDES", "fixed"]}
    win = F.kr_sdiv_windows(rows, rec)
    assert win == {CEL: [("2024-12-27", "2025-01-21")]}
    assert F.kr_sdiv_windows(rows[1:], rec) == {} and F.kr_sdiv_windows(rows, {}) == {}
    bad = list(w[:6]) + [{**w[6], "dl": "2024-12-01"}]
    assert F.kr_sdiv_windows(rows, {(CEL, "2024-12-27"): bad}) == {}
    xs = [[CEL, "2024-12-27", 2.0], [CEL, "2024-12-28", 2.0], [CEL, "2025-01-21", 1.5], [CEL, "2025-01-22", 1.5], ["000020", "2025-01-02", 2.0]]
    assert F.kr_sdiv_in_window(xs, win) == [[CEL, "2024-12-28", 2.0], [CEL, "2025-01-21", 1.5]]
    assert F.kr_sdiv_in_window(xs, {}) == []


def test_a_new_split_inside_a_published_sdiv_window_is_held_for_a_person(monkeypatch, _quiet):
    """#243 리뷰 S3: '사이의 다른 줄' 의 반대쪽 — 실린 주식배당 줄의 배당락 ~ 상장 사이에 오늘 새 분할 줄이 오면 싣지 않고 (두 배율이 겹칠 수 있어요)
    보유 종목 빼기 목록 'held' · 후보는 이어 둬요 · splitsKr.sdiv.block · 크게. 창 밖이면 예전 그대로 실려요."""
    monkeypatch.setattr(F, "KR_SPLIT_OVERRIDES", {k: v for k, v in F.KR_SPLIT_OVERRIDES.items() if k[0] != "035720"})
    t = "035720"                                                                              # 카카오 2021-04-15 5:1 (진짜 원문 픽스처)
    for d0, inside in (("2021-03-30", True), ("2021-03-01", False)):                          # 창 (배당락, 배당락 + 25일]
        w = sdiv_rc(t, d=d0)
        prev = {"splits": [[t, d0, w[2]]], "splitsKr": {"rows": [w]}}
        rows, info = F.kr_splits_fields(prev, K.kr_rows(t), [K.cand(t, "krx")], K.kakao_dart(), K.TODAY, seed=[], bseed=[], sdiv=bundle())
        if inside:
            assert rows == [[t, d0, w[2]]] and info["new"] == [] and info["held"] == []
            assert info["sdiv"]["block"] == [[t, "2021-04-15", 5.0, "split"]] and info["sdiv"]["blockN"] == 1
            assert any(x[0] == t and x[2] == "held" for x in info["hold"])
            assert any(x[0] == t and x[1] == "2021-04-15" for x in info["pend"])
            assert _quiet.has("실린 주식배당 줄의 배당락 ~ 상장 사이라 싣지 않은 새 줄 1", "분할 1")
            name, ok, warn, val = kr_row(info, rows)
            assert ok and warn and "실린 주식배당의 배당락 ~ 상장 사이라 싣지 않은 새 줄 1" in val, val
        else:
            assert sorted(rows) == sorted([[t, d0, w[2]], [t, "2021-04-15", 5.0]]) and info["sdiv"]["block"] == []
    # 실린 줄이 주식배당이 아니면 (영수증 종류 split) 예전 그대로 — 이 규칙은 주식배당 창만
    prev = {"splits": [[t, "2021-03-30", 2.0]], "splitsKr": {"rows": [[t, "2021-03-30", 2.0, "fixed", "SPLIT_OVERRIDES", "fixed"]]}}
    rows, info = F.kr_splits_fields(prev, K.kr_rows(t), [K.cand(t, "krx")], K.kakao_dart(), K.TODAY, seed=[], bseed=[], sdiv=bundle())
    assert [t, "2021-04-15", 5.0] in rows


def bonus_in_window(monkeypatch):
    """실린 주식배당 창 안의 무상증자 둘 (셀트리온 큰 것 · 000020 작은 것) 과 창 밖 하나를 주는 가짜 무상증자 단계 → 지난 발행본 (주식배당 줄 둘)."""
    e = SEED_BY[(CEL, CEL_D)]                                                                  # 배당락 2024-12-27 ~ 상장 2025-04-16
    rows0, info0 = run(bundle([e]))
    prev = next_prev(rows0, info0)
    big = {"t": CEL, "d": "2025-02-03", "close": 30000.0, "base": 20000.0, "dl": "2025-02-20", "sa": 1000.0, "sb": 1000.0, "n1": "2025-02-04",
           "n2": "2025-02-05", "src": "krx"}
    small = {**big, "t": "000020", "d": "2025-02-03", "base": 29000.0, "sm": "20250110000001"}
    out = {"t": "000020", "d": "2025-06-02", "src": "krx"}
    b_rows = [[CEL, "2025-02-03", 1.5], ["000020", "2025-02-03", 1.03], ["000020", "2025-06-02", 2.0]]
    sm_w = sdiv_rc("000020", d="2025-01-20", rc="20250105000001")                              # 000020 의 실린 주식배당 창 (2025-01-20, 2025-02-14]
    prev["splits"].append(["000020", "2025-01-20", sm_w[2]])
    prev["splitsKr"]["rows"].append(sm_w)
    assert F.kr_bonus_is_small(small) and not F.kr_bonus_is_small(big)

    def fake_bonus(btodo, baway, client, cmap, today, can_call, per_run, used, upto, show, keep_from, clock=None, max_sec=None):
        recs = [[x[0], x[1], x[2], "bonus", "20250115000001", "fric", {"rule": "bonus", "dx": x[1]}] for x in b_rows]
        info = {"v": 1, "on": True, "src": "dart", "new": sorted(b_rows), "held": [], "heldN": 0, "rec": [], "out": [], "outN": 0, "fail": [],
                "failN": 0, "wait": 0, "calls": 0, "cap": per_run, "pend": [], "_hold": []}
        return 0, [list(x) for x in b_rows], recs, info, {(c["t"], c["d"]): c for c in (big, small, out)}
    monkeypatch.setattr(F, "_kr_bonus_fields", fake_bonus)
    real = F.kr_split_rc_pass
    monkeypatch.setattr(F, "kr_split_rc_pass", lambda x: True if len(x) > 3 and x[3] == "bonus" else real(x))   # 가짜 무상증자 영수증 (확인은 다른 시험)
    return e, prev, b_rows


def test_a_new_bonus_inside_a_published_sdiv_window_is_held_for_a_person(monkeypatch):
    e, prev, b_rows = bonus_in_window(monkeypatch)
    rows, info = run(bundle([e]), kr=kr_rows(CEL, "000020"), prev=prev)
    assert ["000020", "2025-06-02", 2.0] in rows and [CEL, "2025-02-03", 1.5] not in rows and ["000020", "2025-02-03", 1.03] not in rows
    b = info["bonus"]
    assert sorted(x[:2] + [x[3]] for x in b["held"]) == [["000020", "2025-02-03", "sdiv"], [CEL, "2025-02-03", "sdiv"]] and b["heldN"] == 2
    assert b["new"] == [["000020", "2025-06-02", 2.0]]
    assert {(x[0], x[1]) for x in b["pend"]} == {(CEL, "2025-02-03"), ("000020", "2025-02-03")}    # 날수와 상관없이 이어 둬요
    hold = {(x[0], x[1], x[2]) for x in info["hold"]}
    assert (CEL, "2025-02-03", "bheld") in hold and not any(x[0] == "000020" and x[2] == "bheld" for x in hold)   # 작은 것은 12a "no"
    assert sorted(info["sdiv"]["block"]) == [["000020", "2025-02-03", 1.03, "bonus"], [CEL, "2025-02-03", 1.5, "bonus"]]
    assert {(x[0], x[1]) for x in info["rows"]} >= {(CEL, CEL_D), ("000020", "2025-06-02")}
    assert not {(x[0], x[1]) for x in info["rows"]} & {(CEL, "2025-02-03"), ("000020", "2025-02-03")}
    assert "sdiv" in F.KR_BONUS_HELD_WHY and "sdiv" in F.KR_BONUS_PEOPLE and "blockErr" not in info["sdiv"]


@pytest.mark.parametrize("where", ["windows", "unload"])
def test_the_between_rule_failing_holds_nothing_that_day_and_says_so(monkeypatch, _quiet, where):
    """#243 2차 리뷰 N3: 실린 주식배당 창 확인이 오류로 멈추면 그날은 아무것도 막지 않아요 — 바꾸던 것은 모두 되돌리고 (무상증자 상태 · 후보 · 영수증)
    크게 남겨요 · 한국 분할 단계 전체가 지난 발행본 잇기 (kr_splits_carry) 로 넘어가지 않아요 · 관문이 경고해요."""
    e, prev, b_rows = bonus_in_window(monkeypatch)

    def boom(*a, **k):
        raise RuntimeError("시험")
    monkeypatch.setattr(F, "kr_sdiv_windows" if where == "windows" else "_kr_bonus_unload", boom)
    rows, info = run(bundle([e]), kr=kr_rows(CEL, "000020"), prev=prev)
    assert info["src"] != "err" and not info.get("holdErr")
    assert all(x in rows for x in b_rows) and sorted(info["bonus"]["new"]) == sorted(b_rows)                  # 그대로 실어요
    assert info["bonus"]["held"] == [] and info["bonus"]["pend"] == [] and not any(x[2] == "bheld" for x in info["hold"])
    assert {(x[0], x[1]) for x in info["rows"]} >= {(x[0], x[1]) for x in b_rows}
    assert info["sdiv"]["block"] == [] and info["sdiv"]["blockErr"] is True
    assert _quiet.has("!!", "실린 주식배당 창 확인", "오류로 멈췄어요", "새 줄 3 중 하나도 막지 않고")
    name, ok, warn, val = kr_row(info, rows)
    assert ok and warn and "실린 주식배당 창 확인 (사이의 다른 줄) 이 오류로 멈춰" in val, val


def test_a_row_the_recheck_refuses_is_held_rc_and_blanks_that_stock(monkeypatch):
    e = SEED_BY[(CEL, CEL_D)]
    real = F.kr_split_rc_pass
    monkeypatch.setattr(F, "kr_split_rc_pass", lambda x: False if len(x) > 3 and x[3] == "sdiv" else real(x))
    rows, info = run(bundle([e]))
    assert rows == [] and info["sdiv"]["new"] == [] and [x[3] for x in info["sdiv"]["held"]] == ["rc"]
    assert [x[:2] + [x[3]] for x in info["nofile"]] == [[CEL, CEL_D, "rc"]] and info["_rc"] == [[CEL, CEL_D]]


def test_the_last_check_before_writing_also_unloads_an_sdiv_row():
    """main 의 쓰기 앞 마지막 확인 (kr_split_last_rows) 이 영수증이 맞지 않는 새 주식배당 줄을 빼면 splitsKr.sdiv 에도 held 'rc' (무상증자와 같아요)."""
    e = SEED_BY[(CEL, CEL_D)]
    rows, info = run(bundle([e]))
    sp = json.loads(json.dumps({"splits": rows, "splitsKr": info}))
    for y in sp["splitsKr"]["rows"]:
        if y[0] == CEL:
            y[6]["px"] = 1.2                                                              # 배당락 기준가의 비가 m 과 멀어요
    keep, extra = F.kr_split_last_rows(sp, [], [{"t": CEL, "nk": CEL, "cls": "kr", "cap": 1.0}], {}, "2026-12-11")
    assert extra == [[CEL, "row", CEL_D]] and sp["splits"] == [] and sp["splitsKr"]["new"] == []
    assert sp["splitsKr"]["sdiv"]["new"] == [] and [x[:2] + [x[3]] for x in sp["splitsKr"]["sdiv"]["held"]] == [[CEL, CEL_D, "rc"]]


def test_hold_seed_sdiv_lines_drop_once_their_rows_publish():
    """보유 종목 빼기 목록의 시드 (data/kr_hold_seed.csv) 에 사람이 넣은 주식배당 셋 (HLB 2022 · 도이치모터스 2020 · 위즈코프 2017) 은 그 줄이 실리면 빠져요
    (보유 종목은 빼지 않고 새 주식 수로) · 영풍 2024 · 앤디포스 2018 (확인하지 못함) 은 그대로 남아요."""
    keys = [("028300", "2022-12-28"), ("067990", "2020-12-29"), ("038620", "2017-12-27")]
    odd = F.load_kr_hold_odd(today=TODAY)
    codes = ["028300", "067990", "038620", "000670", "238090"]
    rows, info = F.kr_splits_fields(None, kr_rows(*codes), [], None, TODAY, seed=[], px_date="2026-12-11", bseed=[], oseed=odd,
                                    sdiv=bundle([SEED_BY[k] for k in keys]))
    assert sorted((x[0], x[1]) for x in info["sdiv"]["new"]) == sorted(keys)
    hold = {(x[0], x[1]) for x in info["hold"]}
    assert not hold & set(keys)
    assert ("000670", "2024-12-27") in hold and ("238090", "2018-12-27") in hold
    rows0, info0 = F.kr_splits_fields(None, kr_rows(*codes), [], None, TODAY, seed=[], px_date="2026-12-11", bseed=[], oseed=odd, sdiv=bundle())
    assert set(keys) <= {(x[0], x[1]) for x in info0["hold"]}                              # 줄이 없으면 예전처럼 빼요


# 목록 파일의 배당락 후보 → DART → 적어 둔 결정 → 상장일 → 줄
SD_T, SD_D, SD_CORP = "123450", "2026-12-29", "00999001"
T2 = dt.date(2026, 12, 30)                                                                    # 배당락 다음 날 (목록 파일이 그 배당락을 처음 준 실행)
ORIG, CORR = "20261210000101", "20261231000102"


def dec_row(listed=False):
    """123450 의 결정: x 0.05 · N 10,000,000 · 자기주식 없음 · 앞날 종가 10,500 · 기준가 10,000 (m 1.05) · 상장 2027-04-12 (월)."""
    tail = ["2027-04-12", 10_000_000.0, 10_500_000.0] if listed else [None, None, None]
    return [SD_T, SD_D, ORIG, "2026-12-31", 0.05, 500000.0, 10_000_000.0, 10_000_000.0, 10500.0, 10000.0] + tail


def sd_doc(x="0.05"):
    return ("<body>주식배당결정 1. 1주당 배당주식수 (주) 보통주식 " + x + " 종류주식 - 2. 배당주식총수 (주) 보통주식 500,000 종류주식 - "
            "3. 발행주식총수 (주) 보통주식 10,000,000 종류주식 - 4. 배당기준일 2026-12-31 5. 이사회결의일 2026-12-10 6. 기타 -</body>").encode("utf-8")


class FakeDart:
    def __init__(self, lst=None, docs=None, no_doc=(), fail=False):
        self.lst = lst if lst is not None else [{"rcept_no": ORIG, "report_nm": "주식배당결정", "rcept_dt": ORIG[:8]},
                                                {"rcept_no": CORR, "report_nm": "[기재정정]주식배당결정", "rcept_dt": CORR[:8]}]
        self.docs, self.no_doc, self.fail = (dict(docs) if docs is not None else {ORIG: sd_doc()}), set(no_doc), fail
        self.status, self.entries, self.lock = collections.Counter(), {}, threading.Lock()
        self.mode, self.started_empty, self.no_call, self.fatal, self.down = "cache", False, None, None, None
        self.meta = {"corpMap": {SD_T: SD_CORP}}
        self.calls = []

    def get(self, ep, params):
        self.calls.append((ep, dict(params)))
        if self.fail:
            self.status["예외"] += 1
            return None
        self.status["000"] += 1
        return {"status": "000", "total_page": 1, "list": list(self.lst)}

    def get_zip(self, ep, params):
        rc = params["rcept_no"]
        self.calls.append((ep, rc))
        if rc in self.docs and rc not in self.no_doc:
            self.status["000"] += 1
            return {f"{rc}.xml": self.docs[rc]}
        self.status["014"] += 1
        return None


TRIG = [SD_T, SD_D, 10500.0, 10000.0]


def test_dart_reads_the_newest_readable_version():
    c = FakeDart()                                                                       # 정정본 원문은 014 → 앞 판
    v, why = F.kr_sdiv_dart(c, SD_CORP, SD_T, SD_D, TODAY + dt.timedelta(days=20))
    assert why is None and v["v"] == "ok" and v["rc"] == ORIG and v["x"] == 0.05 and v["B"] == 10_000_000
    assert [x[0] for x in c.calls] == ["list.json", "document.xml", "document.xml"] and c.calls[1][1] == CORR
    lp = c.calls[0][1]
    assert lp["pblntf_detail_ty"] == "I001" and lp["last_reprt_at"] == "N" and lp["bgn_de"] == "20261030" and lp["end_de"] == "20270103"
    c = FakeDart(docs={ORIG: sd_doc(), CORR: sd_doc("0.0500")})                          # 정정본을 읽을 수 있으면 그것
    assert F.kr_sdiv_dart(c, SD_CORP, SD_T, SD_D, TODAY + dt.timedelta(days=20))[0]["rc"] == CORR
    assert F.kr_sdiv_dart(FakeDart(lst=[]), SD_CORP, SD_T, SD_D, TODAY)[0] is None          # 상태 000 인데 빈 목록: 판정 아님
    assert F.kr_sdiv_dart(FakeDart(lst=[{"rcept_no": ORIG, "report_nm": "유상증자결정", "rcept_dt": ORIG[:8]}]), SD_CORP, SD_T, SD_D, TODAY)[0] \
        == {"v": "no", "code": "none"}
    assert F.kr_sdiv_dart(FakeDart(no_doc={ORIG, CORR}), SD_CORP, SD_T, SD_D, TODAY)[0]["code"] == "gone"
    assert F.kr_sdiv_dart(FakeDart(fail=True), SD_CORP, SD_T, SD_D, TODAY) == (None, ("net", "공시 목록(I001) 조회 실패"))
    assert F.kr_sdiv_dart(FakeDart(docs={ORIG: sd_doc().replace(b"2026-12-31", b"2027-01-31")}), SD_CORP, SD_T, SD_D, TODAY)[0]["code"] == "date"


def test_trigger_to_decision_to_listing_to_row():
    c = FakeDart()
    rows, info = run(bundle(trig=[TRIG]), client=c, today=T2)
    sd = info["sdiv"]
    assert rows == [] and sd["dec"] == [dec_row()] and sd["calls"] == 3 and sd["read"] == {"n": 1, "no": 0}
    assert c.entries[f"{SD_CORP}|{F.KR_SDIV_TAG}|{SD_D}"]["d"]["v"] == "ok"
    # 다음 실행: 같은 후보 (목록 파일에 아직 있어요) 는 다시 묻지 않아요 (적어 둔 결정)
    n0 = len(c.calls)
    prev = next_prev(rows, info)
    st = F.kr_prev_sdiv(prev)
    assert st["dec"] == [dec_row()]
    rows, info = run({**bundle(trig=[TRIG]), "st": st}, client=c, prev=prev, today=T2 + dt.timedelta(days=5))
    assert len(c.calls) == n0 and info["sdiv"]["dec"] == [dec_row()]
    # 다음 일별 시세가 상장일을 찾으면 (kr_sdiv_daum_step) 확인해 줄로 (src doc)
    st2, n = F.kr_sdiv_daum_step(st, "2027-04-20", dt.date(2027, 4, 20), fetch=lambda t, k: daum_js(), clock=lambda: 0)
    assert n["found"] == 1 and st2["dec"] == [dec_row(listed=True)]
    rows, info = run({**bundle(), "st": st2}, client=c, prev=prev, px="2027-04-19", today=dt.date(2027, 4, 20))
    assert rows == [[SD_T, SD_D, 1.05]] and info["sdiv"]["new"] == rows and info["sdiv"]["dec"] == []
    rec = [x for x in info["rows"] if x[0] == SD_T][0]
    assert rec[3:6] == ["sdiv", ORIG, "doc"] and rec[6]["dl"] == "2027-04-12" and V.kr_split_receipt_ok(rec)


def daum_js(listed="2027-04-12", base=10000, shares_after=10_500_000):
    """123450 의 다음 일별 시세 (2026-11-02 ~ 2027-04-20 의 평일 · 배당락 2026-12-29 기준가 10,000 · 상장일 주식 수 + D)."""
    out, d, px = [], dt.date(2026, 11, 2), 10500
    while d <= dt.date(2027, 4, 20):
        if d.weekday() < 5 and d not in (dt.date(2026, 12, 25), dt.date(2026, 12, 31), dt.date(2027, 1, 1)):      # 연말 휴장
            iso = d.isoformat()
            prev_close = px
            if iso == SD_D:
                prev_close, px = 10500, base
            out.append({"date": iso + " 00:00:00", "tradePrice": px, "prevClosingPrice": prev_close,
                        "listedSharesCount": shares_after if iso >= listed else 10_000_000})
        d += dt.timedelta(days=1)
    return {"data": list(reversed(out))}


def test_daum_step_drops_a_wrong_date_or_a_listing_never_found():
    st = {"dec": [dec_row()], "held": [], "gone": []}
    early, n = F.kr_sdiv_daum_step(st, "2027-01-05", dt.date(2027, 1, 5), fetch=lambda t, k: 1 / 0, clock=lambda: 0)
    assert n == {"early": 1} and early["dec"] == [dec_row()]                                 # 배당락 뒤 20일 전: 다음을 부르지 않아요
    wrong = dec_row()
    wrong[3] = "2027-01-04"                                                                   # 시세의 거래일로 본 배당락 날이 그 날이 아니에요
    got, n = F.kr_sdiv_daum_step({"dec": [wrong], "held": [], "gone": []}, "2027-04-20", dt.date(2027, 4, 20), fetch=lambda t, k: daum_js(),
                                 clock=lambda: 0)
    assert got["dec"] == [] and got["gone"][0][:3] == [SD_T, SD_D, "date"]
    got, n = F.kr_sdiv_daum_step(st, "2027-04-20", dt.date(2027, 4, 20), fetch=lambda t, k: daum_js(shares_after=10_400_000), clock=lambda: 0)
    assert got["dec"] == [dec_row()] and n["wait"] == 1                                       # D ± 3% 가 아니면 기다려요
    got, n = F.kr_sdiv_daum_step(st, "2027-06-30", dt.date(2027, 6, 30), fetch=lambda t, k: 1 / 0, clock=lambda: 0)
    assert got["dec"] == [] and got["gone"][0][:3] == [SD_T, SD_D, "list"]                    # 170일이 지나도 상장을 못 찾음
    got, n = F.kr_sdiv_daum_step(st, "2027-04-20", dt.date(2027, 4, 20), fetch=lambda t, k: 1 / 0, clock=lambda: 0)
    assert got["dec"] == [dec_row()] and n["bad"] == 1                                       # 받지 못함: 그대로 (다음 실행에)


def test_a_decision_whose_listing_does_not_tie_out_is_dropped_loudly(_quiet):
    bad = dec_row(listed=True)
    bad[12] = 10_600_000.0                                                                    # 상장일 주식 수가 D 의 120%
    rows, info = run({**bundle(), "st": {"dec": [bad], "held": [], "gone": []}}, px="2027-04-19", today=dt.date(2027, 4, 20))
    assert rows == [] and info["sdiv"]["dec"] == [] and info["sdiv"]["gone"][0][:3] == [SD_T, SD_D, "list"]
    assert _quiet.has("!!", "한국 주식배당", "확인이 맞지 않아 버린 결정 1")


def test_budget_time_and_cache():
    # 한도: 후보 하나에 KR_SDIV_ONE_MAX (5) 회가 남아야 물어요 · 무상증자 한도의 남은 몫 (여기서는 무상증자가 쓰지 않았어요) 과 30 중 작은 것
    trig = [[f"12345{i}", SD_D, 10500.0, 10000.0] for i in range(9)]
    c = FakeDart()
    c.meta["corpMap"] = {t: f"0099900{i}" for i, (t, *_r) in enumerate(trig)}
    rows, info = run(bundle(trig=trig), client=c, today=T2)
    sd = info["sdiv"]
    assert sd["cap"] == F.KR_SDIV_DART_PER_RUN == 30 and sd["calls"] == 27 and sd["read"]["n"] == 9 and sd["wait"] == 0     # 후보마다 3 회
    c = FakeDart(lst=FakeDart().lst + [{"rcept_no": "20261231000103", "report_nm": "[기재정정]주식배당결정", "rcept_dt": "20261231"}], docs={})
    c.meta["corpMap"] = {t: f"0099900{i}" for i, (t, *_r) in enumerate(trig)}                 # 원문 셋이 모두 014: 후보 하나에 1 + 3 회
    rows, info = run(bundle(trig=trig), client=c, today=T2)
    sd = info["sdiv"]
    assert sd["calls"] == 28 and sd["read"]["n"] == 7 and sd["wait"] == 2 and sd["dec"] == []
    assert {v["d"]["code"] for v in c.entries.values()} == {"gone"}
    # 시간: 무상증자 루프와 같은 시작 (b_t0) 에서 KR_BONUS_DART_MAX_SEC 가 지나면 묻지 않아요 (기다림 · 판정 아님)
    ticks = []

    def clock():
        ticks.append(1)
        return 0.0 if len(ticks) == 1 else F.KR_BONUS_DART_MAX_SEC + 1.0
    c = FakeDart()
    rows, info = run(bundle(trig=[TRIG]), client=c, bonus_clock=clock, today=T2)
    assert info["sdiv"]["wait"] == 1 and info["sdiv"]["calls"] == 0 and c.calls == []
    # DART 가 멈춘 실행 · 묻지 않는 실행: 기다림
    c = FakeDart()
    c.fatal = ("020", "x")
    rows, info = run(bundle(trig=[TRIG]), client=c, today=T2)
    assert info["sdiv"]["wait"] == 1 and c.calls == []
    c = FakeDart()
    c.mode = "full"                                                                           # dart=full · 빈 보관본: 새로 묻지 않아요
    rows, info = run(bundle(trig=[TRIG]), client=c, today=T2)
    assert info["sdiv"]["wait"] == 1 and c.calls == [] and info["sdiv"]["src"] == "cache"
    c = FakeDart(fail=True)                                                                   # 연결 실패: 판정이 아니에요 (보관하지 않아요)
    rows, info = run(bundle(trig=[TRIG]), client=c, today=T2)
    assert info["sdiv"]["fail"] == [[SD_T, SD_D, "net"]] and not c.entries
    # 보관본의 '없음' 판정은 다시 묻지 않아요 · 모양이 틀린 보관본은 다시 물어요
    c = FakeDart()
    c.entries[f"{SD_CORP}|{F.KR_SDIV_TAG}|{SD_D}"] = {"st": "000", "at": "2026-12-30", "d": {"v": "no", "code": "none"}}
    rows, info = run(bundle(trig=[TRIG]), client=c, today=T2)
    assert c.calls == [] and info["sdiv"]["dec"] == []
    c.entries[f"{SD_CORP}|{F.KR_SDIV_TAG}|{SD_D}"] = {"st": "000", "at": "2026-12-30", "d": {"v": "ok", "rc": ORIG}}
    rows, info = run(bundle(trig=[TRIG]), client=c, today=T2)
    assert len(c.calls) == 3 and info["sdiv"]["dec"] == [dec_row()]


def test_the_sdiv_budget_is_what_the_bonus_budget_leaves(monkeypatch):
    c = FakeDart()
    monkeypatch.setattr(F, "kr_bonus_day_cap", lambda *a, **k: 4)                           # 무상증자 한도가 4 뿐인 날 → 주식배당 4 (한 후보 5 회가 안 돼요)
    rows, info = run(bundle(trig=[TRIG]), client=c, today=T2)
    assert info["sdiv"]["cap"] == 4 and info["sdiv"]["wait"] == 1 and c.calls == []


def test_a_trigger_the_budget_cannot_reach_is_carried_past_the_list_file_window(monkeypatch):
    """무상증자가 한도를 다 쓴 실행: 묻지 못한 배당락 후보는 splitsKr.sdiv.wq 로 이어 둬요 — 목록 파일의 창 (19거래일) 이 지나 오늘 후보에 없어도
    다음에 한도가 남는 실행이 물어요. 오류도 이어 둬요 · 배당락 뒤 KR_SDIV_KEEP_DAYS 일이 지나면 버려요 (크게 · 관문 경고)."""
    monkeypatch.setattr(F, "kr_bonus_day_cap", lambda *a, **k: 0)                           # 무상증자 확인이 한도를 다 쓴 날
    c = FakeDart()
    rows, info = run(bundle(trig=[TRIG]), client=c, today=T2)
    sd = info["sdiv"]
    assert c.calls == [] and sd["wait"] == 1 and sd["wq"] == [TRIG] and sd["dec"] == []
    prev = next_prev(rows, info)
    st = F.kr_prev_sdiv(prev)
    assert st["wq"] == [TRIG]
    later = dt.date(2027, 2, 15)                                                              # 목록 파일에 그 배당락이 더는 없어요
    rows, info = run({**bundle(), "st": st}, kr=kr_rows(SD_T), client=c, prev=prev, today=later)
    assert c.calls == [] and info["sdiv"]["wq"] == [TRIG] and info["sdiv"]["trig"] == 0     # 아직 한도 없음: 그대로 이어요
    monkeypatch.undo()
    rows, info = run({**bundle(), "st": st}, kr=kr_rows(SD_T), client=c, prev=prev, today=later)
    sd = info["sdiv"]
    assert len(c.calls) == 3 and sd["dec"] == [dec_row()] and sd["wq"] == [] and sd["read"]["n"] == 1
    # 오류: 이어 둬요 (판정이 아니에요)
    c = FakeDart(fail=True)
    rows, info = run(bundle(trig=[TRIG]), client=c, today=T2)
    assert info["sdiv"]["fail"] == [[SD_T, SD_D, "net"]] and info["sdiv"]["wq"] == [TRIG]
    # 배당락 뒤 KR_SDIV_KEEP_DAYS 일이 지나면 묻지 않고 버려요 (wqDrop · 관문 경고)
    c = FakeDart()
    old = dt.date.fromisoformat(SD_D) + dt.timedelta(days=F.KR_SDIV_KEEP_DAYS + 1)
    rows, info = run({**bundle(), "st": {"dec": [], "held": [], "gone": [], "wq": [TRIG]}}, kr=kr_rows(SD_T), client=c, today=old)
    assert c.calls == [] and info["sdiv"]["wq"] == [] and info["sdiv"]["wqDrop"] == 1
    name, ok, warn, val = kr_row(info, rows)
    assert ok and warn and "DART 에 묻지 못하고 버린 주식배당 배당락 후보 1" in val, val
    # 이어 둔 것이 오늘 목록 파일에도 있으면 한 번만 · 모양이 틀린 줄은 읽을 때 버려요 · 묶음 없이 멈춘 날도 이어요
    c = FakeDart()
    rows, info = run({**bundle(trig=[TRIG]), "st": {"dec": [], "held": [], "gone": [], "wq": [TRIG]}}, client=c, today=T2)
    assert len(c.calls) == 3 and info["sdiv"]["read"]["n"] == 1
    bad = {"splitsKr": {"sdiv": {"wq": [TRIG, [SD_T, SD_D, None, 1.0], ["x", SD_D, 1.0, 1.0], [SD_T, SD_D, 1.0]]}}}
    assert F.kr_prev_sdiv(bad)["wq"] == [TRIG]
    assert F.kr_sdiv_carry({"splitsKr": {"sdiv": {"wq": [TRIG]}}})["wq"] == [TRIG]
    rows, info = run({**bundle(), "st": {"dec": [], "held": [], "gone": [], "wq": [TRIG]}}, kr=kr_rows(CEL), client=c, today=T2)
    assert info["sdiv"]["wq"] == [TRIG] and len(c.calls) == 3                               # 오늘 발행하지 않는 종목: 묻지 않고 이어 둬요


def test_triggers_skip_bonus_candidates_published_rows_and_known_events():
    c = FakeDart()
    e = SEED_BY[(CEL, CEL_D)]
    rows, info = run({**bundle([e], trig=[[CEL, CEL_D, 191500.0, 182900.0]]), "st": {"dec": [], "held": [], "gone": [[SD_T, SD_D, "list", "2026-12-01"]]}},
                     kr=kr_rows(CEL, SD_T), client=c, today=T2)
    assert c.calls == [] and info["sdiv"]["new"] == [[CEL, CEL_D, 1.05]]
    rows, info = F.kr_splits_fields(None, kr_rows(SD_T), [{"k": "bonus", "t": SD_T, "d": SD_D, "dl": "2027-01-10", "r": 1.05, "close": 10500,
                                                            "base": 10000, "sa": 1, "sb": 1, "src": "krx"}],
                                    FakeDart(), T2, seed=[], px_date="2026-12-29", bseed=[], sdiv=bundle(trig=[TRIG]))
    assert info["sdiv"]["dec"] == [] and info["sdiv"]["read"]["n"] == 0


def test_list_file_triggers():
    def day(d, rows):
        return (d, pd.DataFrame([{"Code": c, "Stocks": s} for c, s in rows]))
    files = [day("2026-12-29", [("123450", 10_000_000), ("123460", 10_000_000), ("123470", 12_000_000), ("123475", 1_000_000)]),
             day("2026-12-26", [("123450", 10_000_000), ("123460", 10_000_000), ("123470", 10_000_000), ("123475", 1_000_000)])]
    ev = [("123450", "2026-12-29", 10500, 10000), ("123460", "2026-12-29", 10040, 10000), ("123470", "2026-12-29", 10500, 10000),
          ("123475", "2026-12-29", 10500, 10000), ("123450", "2026-12-26", 10500, 10000)]
    assert F.kr_sdiv_triggers(files, ev) == [["123450", "2026-12-29", 10500, 10000]]          # 0.4% · 주식 수 바뀜 · 우선주 · 앞 파일 없음은 빼요


def test_step_takes_sdiv_candidates_out_before_the_split_stage(monkeypatch):
    seen = {}

    def fake_fields(prev, kr, cands, client, today, **kw):
        seen["cands"], seen["sdiv"] = cands, kw.get("sdiv")
        return [], {"v": 2}
    monkeypatch.setattr(F, "kr_splits_fields", fake_fields)
    monkeypatch.setattr(F, "load_kr_bonus_seeds", lambda *a: ([], []))
    monkeypatch.setattr(F, "load_kr_hold_odd", lambda **k: [])
    cands = [{"k": "sdiv", "t": SD_T, "d": SD_D, "close": 10500.0, "base": 10000.0}, {"k": "bonus", "t": "000001", "d": "2026-12-01"}]
    F.kr_splits_step({"splits": []}, None, kr_rows(SD_T), None, TODAY, cands, px_date=None, bonus=True)
    assert seen["cands"] == [cands[1]] and seen["sdiv"]["trig"] == [TRIG] and len(seen["sdiv"]["seed"]) == 282 and seen["sdiv"]["seedErr"] is None
    F.kr_splits_step({"splits": []}, None, kr_rows(SD_T), None, TODAY, cands, px_date=None, bonus=False)
    assert seen["cands"] == [] and seen["sdiv"] is None
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    assert "kr_split_cand = list(kr_split_cand) + [{\"k\": \"sdiv\", \"t\": x[0], \"d\": x[1], \"close\": x[2], \"base\": x[3]} for x in sd_trig]" in src
    assert src.index("kr_split_cand = list(kr_split_cand) + [{\"k\": \"sdiv\"") < src.index('meta["_krSplitCand"] = kr_split_cand')


def test_carry_keeps_the_decisions_when_the_stage_stops(monkeypatch):
    prev = {"splits": [], "splitsKr": {"sdiv": {"dec": [dec_row()], "held": [[CEL, CEL_D, 1.05, "near"]], "gone": []}}}
    rows, info = F.kr_splits_carry(prev, TODAY)
    assert info["sdiv"]["src"] == "err" and info["sdiv"]["dec"] == [dec_row()] and info["sdiv"]["held"] == [[CEL, CEL_D, 1.05, "near"]]

    def boom(*a, **k):
        raise RuntimeError("시험")
    monkeypatch.setattr(F, "_kr_sdiv_fields", boom)
    rows, info = run(bundle([SEED_BY[(CEL, CEL_D)]]), prev=prev, kr=kr_rows(CEL))
    assert rows == [] and info["sdiv"]["src"] == "err" and info["sdiv"]["dec"] == [dec_row()]
    rows, info = F.kr_splits_fields(prev, kr_rows(CEL), [], None, TODAY, seed=[], px_date="2026-12-11", bseed=[])
    assert info["sdiv"]["src"] == "carry" and info["sdiv"]["dec"] == [dec_row()]           # 묶음 없는 부름: 상태만 그대로


# ── 5. 관문 ─────────────────────────────────────────────────────────────────────────────────────────────────────

def kr_code():
    cur, _p, _f = K.gate_pair()
    corp = {c["t"] for c in cur["corp"]["companies"]}
    out = [s["t"] for s in cur["data"]["stocks"] if s.get("cls") == "kr" and s["t"] not in V.KR_SPLIT_MUST and s.get("vol") is not None
           and s.get("hi") is not None and s["t"] in corp]
    return out[0]


def gate(t, receipts, row_r=1.0644504, d="2026-03-26"):
    cur, prev, final = K.gate_pair(new_kr=(("005930", "2018-05-04", 50.0), (t, d, row_r)))
    info = cur["data"]["splitsKr"]
    info["rows"] = [x for x in info["rows"] if x[0] != t] + [list(x) for x in receipts]
    info["new"] = [[t, d, row_r]]
    rep = T196.check(cur, prev, final)
    return rep, T196.row(rep, SPL)


def test_fail_row_accepts_an_exact_sdiv_ratio_only_with_its_one_good_receipt(monkeypatch):
    t = kr_code()
    good = sdiv_rc(t)
    assert not V.simple_ratio(1.0644504)
    rep, row = gate(t, [good])
    assert not rep.failed and row[3] == "PASS", rep.table()
    bad_px = sdiv_rc(t)
    bad_px[6]["px"] = round(bad_px[6]["m"] * 1.03, 6)
    for receipts in ([], [good, list(good)], [bad_px], [sdiv_rc(t, d="2026-03-27")], [good[:3] + ["bonus"] + good[4:]]):
        rep, row = gate(t, receipts)
        assert row[3] == "FAIL" and ODD in row[1], (receipts, row)
    rep, row = gate(t, [good], row_r=1.06445)                                                 # 배율이 영수증과 달라요
    assert row[3] == "FAIL"
    monkeypatch.setattr(V, "KR_SDIV_EXACT_ON", False)                                         # Jack 이 Q2 에 "no" 라면: 예전처럼 실패
    rep, row = gate(t, [good])
    assert row[3] == "FAIL" and ODD in row[1]
    assert V.kr_sdiv_exact({"splitsKr": {"rows": [good]}}) == {}


def test_fail_row_refuses_a_us_code_and_unreadable_receipts():
    cur, prev, final = K.gate_pair()
    cur["data"]["splits"] = sorted(cur["data"]["splits"] + [["MSFT", "2026-03-26", 1.0644504]])
    cur["data"]["splitsKr"]["rows"].append(sdiv_rc("MSFT"))
    row = T196.row(T196.check(cur, prev, final), SPL)
    assert row[3] == "FAIL" and ODD in row[1]
    assert V.kr_sdiv_exact({}) == {} and V.kr_sdiv_exact(None) == {} and V.kr_sdiv_exact({"splitsKr": {"rows": [None, 5, "x", []]}}) == {}


class Rep:
    def __init__(self):
        self.rows, self.details = [], []

    def add(self, name, ok, val, rule, warn=False):
        self.rows.append((name, ok, warn, val))

    def skip(self, name, why):
        self.rows.append((name, True, False, why))

    def detail(self, title, items):
        self.details.append((title, items))


def kr_row(info, rows=()):
    rep = Rep()
    V.check_kr_splits(rep, {"splits": [list(x) for x in rows], "splitsKr": info}, TODAY)
    return [x for x in rep.rows if x[0] == V.KR_SPLITS_ROW][0]


def test_off_the_gate_lists_no_off_items_and_reads_sdiv_receipts_with_their_own_checks(monkeypatch):
    """#243 2차 리뷰 N4 · N2: 스위치가 꺼져 있으면 'off' 로 싣지 않은 주식배당을 '확인할 것' 에 하나씩 늘어놓지 않아요 (알림의 수 한 줄만). 실린 주식배당 줄의
    영수증은 스위치와 상관없이 주식배당의 확인으로 봐요 — 나중에 끈 날 '맞지 않는 영수증' 으로 부르지 않아요 (깨진 것은 그대로 불러요)."""
    seed = [SEED_BY[(CEL, CEL_D)], SEED_BY[("000230", "2018-12-27")]]
    rows, info = run(bundle(seed))
    rep = Rep()
    V.check_kr_splits(rep, {"splits": rows, "splitsKr": info}, TODAY)
    val = [x for x in rep.rows if x[0] == V.KR_SPLITS_ROW][0][3]
    items = [it for _t, its in rep.details for it in its]
    assert "확인했지만 싣지 않은 주식배당 2 (off 2" in val and not any("(off)" in it for it in items), (val, items)
    for mod in (F, V):
        monkeypatch.setattr(mod, "KR_SDIV_ROWS_ON", True)
        monkeypatch.setattr(mod, "KR_SDIV_EXACT_ON", True)
    rows, info = run(bundle(seed))
    prev = next_prev(rows, info)
    for mod in (F, V):
        monkeypatch.setattr(mod, "KR_SDIV_ROWS_ON", False)                                         # 실린 뒤에 끈 날
    rows2, info2 = run(bundle(seed), prev=prev)
    assert rows2 == rows
    name, ok, warn, val = kr_row(info2, rows2)
    assert ok and warn and "스위치 KR_SDIV_ROWS_ON 이 꺼졌는데 실린 주식배당 줄 2" in val and "맞지 않는 영수증" not in val, val
    info3 = copy.deepcopy(info2)
    for x in info3["rows"]:
        if x[0] == CEL:
            x[6]["px"] = round(x[6]["m"] * 1.03, 6)                                                    # 깨진 주식배당 영수증
    name, ok, warn, val = kr_row(info3, rows2)
    assert f"맞지 않는 영수증 1: {CEL} {CEL_D}" in val, val


def test_gate_kr_row_warns_never_fails():
    e = SEED_BY[(CEL, CEL_D)]
    rows, info = run(bundle([e]))
    name, ok, warn, val = kr_row(info, rows)
    assert ok and "오늘 새 주식배당 줄 1: 068270" in val, val
    for hurt, said in ((lambda s: s.update(src="err"), "주식배당 확인이 오류로 멈춰"), (lambda s: s.update(seedErr=True), "주식배당 시드"),
                       (lambda s: s.update(fail=[[SD_T, SD_D, "net"]]), "주식배당 조회 실패 1"),
                       (lambda s: s.update(held=[[CEL, CEL_D, 1.05, "near"]]), "상장까지 다른 줄이 있거나"),
                       (lambda s: s.update(gone=[[SD_T, SD_D, "list", "2026-12-10"]]), "공시를 읽고도 싣지 못한 주식배당 1"),
                       (lambda s: s.update(on=False), "스위치 KR_SDIV_ROWS_ON 이 꺼졌는데 실린 주식배당 줄 1"),
                       (lambda s: s.update(new=[["x"]]), "모양이 틀린")):
        i2 = copy.deepcopy(info)
        hurt(i2["sdiv"])
        name, ok, warn, val = kr_row(i2, rows)
        assert ok and warn and said in val, (said, val)
    i2 = copy.deepcopy(info)
    i2["sdiv"] = "x"
    assert kr_row(i2, rows)[2] is True
    i2.pop("sdiv")                                                                            # 12c 전 파일: 그대로
    assert kr_row(i2, rows)[1] is True


# ── 6. 2.0 기록 시트 (splitline.js) · 주식 수 ───────────────────────────────────────────────────────────────────────

NODE = shutil.which("node")
ESBUILD = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
MODS = (("S", "src/v2/splitline.js"), ("L", "src/v2/lots.js"), ("H", "src/v2/held.js"), ("Fm", "src/v2/format.js"), ("Sd", "src/v2/sdiv.js"))
_B = {}
need_node = pytest.mark.skipif(NODE is None or not os.path.exists(ESBUILD), reason="node · esbuild 가 없어요")


def node(body, data):
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-krsdiv-")
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            for name, mod in MODS:
                f.write(f"export * as {name} from {json.dumps(os.path.join(ROOT, mod))};\n")
        r = subprocess.run([ESBUILD, entry, "--bundle", "--format=esm", "--platform=node", f"--outfile={tmp}/m.mjs", "--log-level=error", "--loader:.js=jsx",
                            "--charset=utf8", "--external:react", "--external:react-dom"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        _B["p"] = tmp
    code = ("import { S, L, H, Fm, Sd } from './m.mjs';\nconsole.warn = () => {}; console.info = () => {};\n"
            f"const data = {json.dumps(data, ensure_ascii=False)};\nlet out;\n" + body + "\nprocess.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=_B["p"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B["p"], ignore_errors=True)


BONUS = ["005380", "2026-10-15", 1.3, "bonus", "20260925000001", "fric", {"rule": "bonus"}]
SDIV_LINE = ("{date} 전에 갖고 있던 주식은 주식배당으로 1주당 {x}주를 더 받았어요. 1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는 넣지 않았어요.")   # Jack 2026-12-15 답 20 의 줄 (질문 8a 의 줄 대신)
# 2.0 이 data.json 의 줄 하나 [t, date, r] 에 다는 기록 시트의 줄 (records.jsx 와 같은 갈래): 주식배당 영수증이 있는 줄 (lots.dataSdivs) 은 주식배당 줄 (splitline.sdivLine),
# 그 밖은 분할 · 병합 · 무상증자 줄 (splitline.splitLine)
LINE_OF = """
  const lineOf = (t, date, r, today) => {
    const d = { splits: [[t, date, r]], splitsKr: data.splitsKr };
    const sd = L.dataSdivs(d).sdivs;
    return sd.length ? S.sdivLine(sd[0], today) : S.splitLine({ date, r }, t, S.bonusRows(data), today);
  };
"""


@need_node
def test_an_sdiv_row_never_gets_the_split_or_bonus_line_and_gets_its_own_line():
    """주식배당 줄 (Jack 2026-12-15 답 20 · 질문 8a 의 줄 대신) 은 주식배당 줄에만 · {x} 는 공시의 1주당 배당주식수 그대로 (영수증의 x · 반올림하지 않아요 — ratioText 는 #257 부터 줄의 수 그대로지만 소수 10자리에서 끊어요: 0.03552017938 을 0.0355201794 로) ·
    배율이 9자리로 줄어든 명문제약 2016 (x 0.03552017938 · r 1.035520179) 도 공시의 수 · 영수증에 x 가 없거나 배율과 다르면 r − 1 (소수의 잡음 없이)."""
    data = {"splitsKr": {"rows": [sdiv_rc("068270", "2024-12-27", 0.05), sdiv_rc("000230", "2026-03-26", 0.0644504), sdiv_rc("001530", "2026-03-27", 0.025),
                                  sdiv_rc("017180", "2016-12-28", 0.03552017938), sdiv_rc("002390", "2018-12-27", 0.3),
                                  ["003000", "2019-12-27", 1.05, "sdiv", "20191210000001", "seed"],                   # 영수증의 일곱째 칸 없음
                                  sdiv_rc("005000", "2020-12-28", 0.05)[:6] + [dict(sdiv_rc("005000", "2020-12-28", 0.05)[6], x=0.06)],   # 영수증의 x 가 배율과 달라요
                                  BONUS, ["000660", "2026-10-20", 2.0, "split", "20261001000001", "doc", {}]]}}
    got = node(LINE_OF + """
      const bonus = S.bonusRows(data), sdiv = S.sdivRows(data);
      const L_ = (t, date, r) => lineOf(t, date, r, '2026-12-14');
      out = { line: Fm.C.rec.sdiv,
              cel: L_('068270', '2024-12-27', 1.05), odd: L_('000230', '2026-03-26', 1.0644504), di: L_('001530', '2026-03-27', 1.025),
              mm: L_('017180', '2016-12-28', 1.035520179), bk: L_('002390', '2018-12-27', 1.3), noC: L_('003000', '2019-12-27', 1.05),
              mis: L_('005000', '2020-12-28', 1.05),
              bonus: L_('005380', '2026-10-15', 1.3), split: L_('000660', '2026-10-20', 2), noRc: L_('068270', '2024-12-28', 1.05),
              otherR: L_('068270', '2024-12-27', 1.1),
              four: S.splitLine({ date: '2026-10-15', r: 1.3 }, '005380', bonus, '2026-12-14'),
              n: sdiv.length, nb: bonus.length, none: S.sdivRows(null).length,
              bad: S.sdivRows({ splitsKr: { rows: [null, ['1', '2026-01-01', 0.9, 'sdiv'], ['1', 'x', 1.05, 'sdiv'], ['', '2026-01-01', 1.05, 'sdiv']] } }).length,
              txt: [0.05, 0.0644504, 0.025, 0.0429778, 0.0516983, 0.1, 0.3, 0.6616554, 0.780175, 1, 2, 0.5].map(S.ratioText),
              sx: [0.05, 0.0644504, 0.025, 0.03552017938, 0.3, 0.5, 1.05 - 1, 1.0644504 - 1, 1.3 - 1, 0.00877193, 1].map(S.sdivText) };
    """, data)
    assert got["line"] == SDIV_LINE                                                          # 실리는 줄 (Jack 2026-12-15 답 20 그대로)
    fill = lambda **kw: SDIV_LINE.replace("{date}", kw["date"]).replace("{x}", kw["x"])  # noqa: E731
    assert got["cel"] == fill(date="2024년 12월 27일", x="0.05") and got["odd"] == fill(date="3월 26일", x="0.0644504")
    assert got["di"] == fill(date="3월 27일", x="0.025") and got["mm"] == fill(date="2016년 12월 28일", x="0.03552017938")
    assert got["bk"] == fill(date="2018년 12월 27일", x="0.3")
    assert got["noC"] == fill(date="2019년 12월 27일", x="0.05") and got["mis"] == fill(date="2020년 12월 28일", x="0.05")
    assert got["bonus"] == got["four"] == "10월 15일 무상증자로 1주당 0.3주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요."
    assert got["split"].startswith("10월 20일에 주식 1주가 2주로") and got["noRc"].startswith("2024년 12월 28일에 주식 1주가 1.05주로")
    assert got["otherR"].startswith("2024년 12월 27일에 주식 1주가 1.1주로")                  # 배율이 다르면 그 주식배당의 줄이 아니에요
    assert got["n"] == 7 and got["nb"] == 1 and got["none"] == 0 and got["bad"] == 0
    # ratioText: 줄의 수 그대로 (2026-12-14 부터 · tests/test_v2_ratio_text.py — 전에는 0.1 아래 세 자리 · 0.1 부터 소수 둘째 자리까지) — 무상증자 · 분할 줄
    assert got["txt"] == ["0.05", "0.0644504", "0.025", "0.0429778", "0.0516983", "0.1", "0.3", "0.6616554", "0.780175", "1", "2", "0.5"]
    assert got["sx"] == ["0.05", "0.0644504", "0.025", "0.03552017938", "0.3", "0.5", "0.05", "0.0644504", "0.3", "0.00877193", "1"]
    src = open(os.path.join(ROOT, "src", "copy", "v2.js"), encoding="utf-8").read()
    assert f'    sdiv: "{SDIV_LINE}",' in src


def test_rec_sdiv_is_in_the_approved_record():
    """기록 시트의 줄 rec.sdiv 는 승인 기록에 있고 (Jack 2026-12-15 답 20 · 디자인 채팅에서 Jack 이 전함) 기다리는 표에는 없어요 (#256 리뷰 B1: 승인 전에는
    적지 않았어요 · 이 시험은 그동안 일부러 빨갰어요). Jack 의 둘째 줄 (주가를 다시 계산한 줄) 은 뱁새가 주식배당으로 주가를 다시 계산하는 곳이 없어 키 없이
    '보이지 않는 승인 문구' 표에 있어요."""
    ap = open(os.path.join(ROOT, "docs", "tasks", "v18.3-approved-in-chat.md"), encoding="utf-8").read()
    assert f"| `rec.sdiv` | {SDIV_LINE} | Jack, 2026-12-15 (" in ap
    assert "| {date}에 주식배당이 있어 그 전 주가는 지금 1주 기준으로 다시 계산했어요. | Jack, 2026-12-15 (" in ap
    assert "| `rec.sdiv` |" not in open(os.path.join(ROOT, "docs", "tasks", "v18.3-new-strings-pending.md"), encoding="utf-8").read()


@need_node
def test_every_seed_event_shows_its_filings_x_exactly():
    """시드 282건 모두: 기록 시트의 줄이 그 공시의 1주당 배당주식수를 시드 파일에 적힌 그대로 보여요 (Jack 답 20 의 줄이 글자 그대로 맞게 · 반올림 없이)."""
    with open(F.KR_SDIV_SEED_PATH, encoding="utf-8") as f:
        lines = [ln.rstrip("\n").split(",") for ln in f if ln.strip() and not ln.startswith("#")]
    head, body = lines[0], lines[1:]
    filed = {(ln[head.index("code")], ln[head.index("date")]): ln[head.index("x")] for ln in body}
    assert len(filed) == len(SEED) == 282
    data = {"splitsKr": {"rows": [e["rec"] for e in SEED]}}
    got = node(LINE_OF + """
      out = data.splitsKr.rows.map((x) => [x[0], x[1], lineOf(x[0], x[1], x[2], '2026-12-14')]);
    """, data)
    assert len(got) == 282
    for t, d, line in got:
        x = filed[(t, d)]
        assert "." in x and not x.endswith("0") and line is not None and f" 전에 갖고 있던 주식은 주식배당으로 1주당 {x}주를 더 받았어요. " in line, (t, d, x, line)



@need_node
def test_off_rows_published_while_on_stay_counted_after_the_switches_go_off(monkeypatch):
    """#256 리뷰 B1 (되돌리기): 켠 PR (claude/kr-sdiv-switch-on) 만 되돌리면 — 켜져 있을 때 실린 주식배당 줄 (깨끗한 배율 ×1.05 와 정확한 배율 ×1.0429778) 은
    다음 실행에도 그 영수증과 함께 그대로 실리고 (파이프라인 place 의 'pub'), 관문은 그 줄을 받아요 (깨끗하지 않은 배율은 kr_sdiv_exact 의 이미 실린 줄 길 ·
    splitBlank 은 오늘 새 줄만 봐요), 앱 (읽는 쪽) 은 그대로 온주로 세요 (2016 에 산 셀트리온 100주 → 105 · HLB 24주 → 25). 새 주식배당 줄은 더 싣지 않아요 ('off')."""
    keys = [(CEL, CEL_D), ("028300", "2022-12-28")]
    seed = [SEED_BY[k] for k in keys]
    for mod in (F, V):
        monkeypatch.setattr(mod, "KR_SDIV_ROWS_ON", True)
        monkeypatch.setattr(mod, "KR_SDIV_EXACT_ON", True)
    rows, info = run(bundle(seed))
    assert sorted((x[0], x[1]) for x in rows) == sorted(keys)
    prev = next_prev(rows, info)
    for mod in (F, V):
        monkeypatch.setattr(mod, "KR_SDIV_ROWS_ON", False)
        monkeypatch.setattr(mod, "KR_SDIV_EXACT_ON", False)
    later = SEED_BY[("001530", "2024-12-27")]                                                    # 켜져 있었다면 새로 실렸을 사건
    rows2, info2 = run(bundle(seed + [later]), prev=copy.deepcopy(prev))
    assert sorted(rows2) == sorted(rows) and info2["new"] == [] and info2["sdiv"]["new"] == []
    assert {(x[0], x[1]): x for x in info2["rows"]} == {(x[0], x[1]): x for x in info["rows"]}   # 영수증 그대로
    assert [x[:2] + [x[3]] for x in info2["sdiv"]["held"] if x[0] == "001530"] == [["001530", "2024-12-27", "off"]]
    data2 = {"splits": rows2, "splitsKr": info2}
    assert V.kr_split_new_bad(data2) == []
    assert V.kr_sdiv_exact(data2, prev) == {(e["t"], e["d"]): e["rec"][2] for e in seed}
    assert not F.split_is_clean(seed[1]["rec"][2])                                              # ×1.0429778: 이미 실린 줄 길로만 받아요
    got = node("""
      const sd = L.dataSdivs(data);
      const deckOf = (t, n) => ({ id: 'd' + t, name: t, createdAt: '2016-01-04', holdings: [{ t, nk: t, target: 1 }],
        purchases: [{ id: 'p' + t + 'flipback', t, date: '2016-01-04', qty: n, price: 10000, ccy: 'KRW' }], sales: [] });
      const st = L.withDataSdivs(L.withDataSplits({ v: 2, decks: [deckOf('068270', 100), deckOf('028300', 24)] }, sd.splits, '2026-12-14'), sd.sdivs, '2026-12-14');
      out = { nsd: sd.sdivs.length, nsp: sd.splits.length, q: st.decks.map((d) => H.heldQty(d).get(d.holdings[0].t)) };
    """, json.loads(json.dumps(data2)))
    assert got == {"nsd": 2, "nsp": 0, "q": [105, 25]}


@need_node
def test_every_seed_row_published_reads_as_whole_shares():
    """시드 282건을 파이프라인으로 실어 (스위치를 켠 길) 앱에 주면: 93종목마다 2016-01-04 에 산 100주가 사건마다 floor(가진 주식 × 공시의 x) 만큼 늘어요 (온주만 ·
    분할로 읽는 줄 없음) — 여기의 정확한 분수 계산과 같아요. 줄마다 영수증의 x 그대로."""
    from fractions import Fraction
    rows, info = run(bundle(SEED))
    data = {"splits": rows, "splitsKr": {k: v for k, v in info.items() if not k.startswith("_")}}
    rc = {(x[0], x[1]): x for x in data["splitsKr"]["rows"] if x[3] == "sdiv"}
    assert len(rows) == len(rc) == 282
    want = {}
    for t, d, r in sorted(rows, key=lambda x: (x[0], x[1])):
        x = Fraction(str(rc[(t, d)][6]["x"]))
        assert abs(1 + float(x) - r) <= 1e-9 * r
        n = want.get(t, Fraction(100))
        want[t] = n + (n * x).__floor__()
    got = node("""
      const sd = L.dataSdivs(data);
      const codes = [...new Set(data.splits.map((x) => x[0]))];
      const deckOf = (t) => ({ id: 'd' + t, name: t, createdAt: '2016-01-04', holdings: [{ t, nk: t, target: 1 }],
        purchases: [{ id: 'p' + t + 'seedall', t, date: '2016-01-04', qty: 100, price: 10000, ccy: 'KRW' }], sales: [] });
      const st = L.withDataSdivs(L.withDataSplits({ v: 2, decks: codes.map(deckOf) }, sd.splits, '2026-12-14'), sd.sdivs, '2026-12-14');
      out = { nsd: sd.sdivs.length, nsp: sd.splits.length, q: Object.fromEntries(st.decks.map((d) => [d.holdings[0].t, H.heldQty(d).get(d.holdings[0].t)])) };
    """, data)
    assert got["nsd"] == 282 and got["nsp"] == 0 and len(got["q"]) == len(want) == 93
    assert {t: Fraction(v) for t, v in got["q"].items()} == want
    assert all(float(v).is_integer() for v in got["q"].values())
    assert got["q"][CEL] == 128

@need_node
def test_pipeline_rows_to_the_app_share_count():
    """셀트리온 2024-12-27 ×1.05 (시드) → 앱 (app.jsx 와 같은 길: dataSdivs → withDataSplits · withDataSdivs): 배당락 날 앞에 산 100주는 105주 (넣은 돈 그대로 ·
    평균 단가 = 넣은 돈 ÷ 105) · 그날 · 뒤에 산 것은 그대로 · 일동홀딩스 ×1.05 의 7주 → 7주 (0.35주는 현금으로 받아 세지 않아요 · Jack 2026-12-15 답 20: 온주만)."""
    rows, info = run(bundle([SEED_BY[(CEL, CEL_D)], SEED_BY[("000230", "2018-12-27")]]))
    data = {"splits": rows, "splitsKr": {k: v for k, v in info.items() if not k.startswith("_")}}
    got = node("""
      const sd = L.dataSdivs(data), list = sd.splits;
      const band = (t) => [{ id: 'band', kind: 'band', check: 'checked', target: t, bands: [0.75 * t, 1.25 * t, 1.4 * t] }];
      const deckOf = (t, purchases) => ({ id: 'd', name: 'p', createdAt: '2016-01-04', planFx: 1300,
        holdings: [{ t, nk: t, cls: 'kr', target: 1, rules: band(1) }], purchases, sales: [] });
      const view = (d) => L.withDataSdivs(L.withDataSplits({ v: 2, decks: [d] }, list, '2026-12-14'), sd.sdivs, '2026-12-14').decks[0];
      const buy = (t, date, qty, price) => ({ id: 'p' + date.replace(/-/g, ''), t, date, qty, price, ccy: 'KRW' });
      const q = (t, date, n, px) => H.heldQty(view(deckOf(t, [buy(t, date, n, px)]))).get(t);
      const won = (t, date, n, px) => Math.round(L.ledger(view(deckOf(t, [buy(t, date, n, px)])), t).putIn.won);
      const avg = (t, date, n, px) => L.ledger(view(deckOf(t, [buy(t, date, n, px)])), t).avgOwn;
      out = { n: L.dataSplits(data).list.length, ns: sd.sdivs.length, nsp: list.length,
              before: q('068270', '2024-12-26', 100, 191500), on: q('068270', '2024-12-27', 100, 182900),
              wonBefore: won('068270', '2024-12-26', 100, 191500), avgBefore: avg('068270', '2024-12-26', 100, 191500),
              ild: q('000230', '2018-12-20', 7, 13900), ild20: q('000230', '2018-12-20', 20, 13900) };
    """, data)
    assert got["n"] == 2 and got["ns"] == 2 and got["nsp"] == 0                               # 두 줄 모두 주식배당 (분할로 읽는 줄 없음)
    assert got["before"] == 105 and got["on"] == 100 and got["wonBefore"] == 19150000
    assert abs(got["avgBefore"] - 19150000 / 105) < 1e-6
    assert got["ild"] == 7 and got["ild20"] == 21                                             # 7 × 0.05 = 0.35 → 0 · 20 × 0.05 = 1


@need_node
def test_nhn_kcp_2021_stock_dividend_publishes_and_counts_whole_shares():
    """NHN KCP 060250 의 다섯 주식배당 (시드) → 줄 다섯 (×1.07 · ×1.1 · ×1.05 · ×1.07 · ×1.12) · 사람에게 미룬 것 없음 → 2.0: 2021-12-01 에 산 100주 → 112주 ·
    2021-12-28 의 100주 → 112 · 배당락 날 2021-12-29 · 그 뒤에 산 100주 → 100 · 7주 → 7 (0.84주는 현금 · 온주만)."""
    seed = [e for e in SEED if e["t"] == NHN]
    rows, info = run(bundle(seed))
    assert sorted(rows) == [[NHN, "2016-12-28", 1.07], [NHN, "2017-12-27", 1.1], [NHN, "2018-12-27", 1.05], [NHN, "2020-12-29", 1.07], [NHN, NHN_D, 1.12]]
    assert info["sdiv"]["held"] == [] and {(x[0], x[1]): x for x in info["rows"]}[(NHN, NHN_D)] == SEED_BY[(NHN, NHN_D)]["rec"]
    data = {"splits": rows, "splitsKr": {k: v for k, v in info.items() if not k.startswith("_")}}
    got = node("""
      const sd = L.dataSdivs(data);
      const deckOf = (date, n) => ({ id: 'd' + date + n, name: 'p', createdAt: '2016-01-04', holdings: [{ t: '060250', nk: 'NHN KCP', target: 1 }],
        purchases: [{ id: 'p' + date.replace(/-/g, '') + n, t: '060250', date, qty: n, price: 36750, ccy: 'KRW' }], sales: [] });
      const q = (date, n) => H.heldQty(L.withDataSdivs(L.withDataSplits({ v: 2, decks: [deckOf(date, n)] }, sd.splits, '2026-12-23'), sd.sdivs, '2026-12-23').decks[0]).get('060250');
      out = { nsd: sd.sdivs.length, nsp: sd.splits.length, dec1: q('2021-12-01', 100), dec28: q('2021-12-28', 100), dec29: q('2021-12-29', 100),
              may: q('2022-05-02', 100), seven: q('2021-12-01', 7) };
    """, data)
    assert got == {"nsd": 5, "nsp": 0, "dec1": 112, "dec28": 112, "dec29": 100, "may": 100, "seven": 7}



@need_node
def test_seobu_td_2017_stock_dividend_publishes_and_counts_whole_shares():
    """서부T&D 006730 의 일곱 주식배당 (시드) → 줄 일곱 · 사람에게 미룬 것 없음 → 2.0 (주식배당 줄만): 2017-12-01 · 2017-12-26 에 산 100주 → 110 → 117 → 122 →
    124 → 126 → 128 → 140주 · 배당락 날 2017-12-27 에 산 100주 → 129주 (이 줄이 없던 때의 수) · 7주 → 7 (온주만)."""
    seed = [e for e in SEED if e["t"] == SEOBU]
    rows, info = run(bundle(seed))
    assert sorted(rows) == [[SEOBU, SEOBU_D, 1.1], [SEOBU, "2018-12-27", 1.07], [SEOBU, "2019-12-27", 1.05], [SEOBU, "2020-12-29", 1.02],
                            [SEOBU, "2021-12-29", 1.02], [SEOBU, "2022-12-28", 1.02], [SEOBU, "2023-12-27", 1.1]]
    assert info["sdiv"]["held"] == [] and {(x[0], x[1]): x for x in info["rows"]}[(SEOBU, SEOBU_D)] == SEED_BY[(SEOBU, SEOBU_D)]["rec"]
    data = {"splits": rows, "splitsKr": {k: v for k, v in info.items() if not k.startswith("_")}}
    got = node("""
      const sd = L.dataSdivs(data);
      const deckOf = (date, n) => ({ id: 'd' + date + n, name: 'p', createdAt: '2016-01-04', holdings: [{ t: '006730', nk: '서부T&D', target: 1 }],
        purchases: [{ id: 'p' + date.replace(/-/g, '') + n, t: '006730', date, qty: n, price: 14600, ccy: 'KRW' }], sales: [] });
      const q = (date, n) => H.heldQty(L.withDataSdivs(L.withDataSplits({ v: 2, decks: [deckOf(date, n)] }, sd.splits, '2026-12-23'), sd.sdivs, '2026-12-23').decks[0]).get('006730');
      out = { nsd: sd.sdivs.length, nsp: sd.splits.length, dec1: q('2017-12-01', 100), dec26: q('2017-12-26', 100), dec27: q('2017-12-27', 100),
              seven: q('2017-12-01', 7) };
    """, data)
    assert got == {"nsd": 7, "nsp": 0, "dec1": 140, "dec26": 140, "dec27": 129, "seven": 7}

# ── 7. Jack 2026-12-16 답 F1: 공시와 날짜 · 배율이 모두 맞아야 · 실행마다 그 수 ─────────────────────────────────────────────────────
# 그대로: "Yes (Jack's decision: this loosens a publish check). Conditions: the DART 주식배당 filing must match on both the date and the ratio; both changes
# are listed by name under 안전 규칙 변경, with two reviewers; every run logs the count, e.g. "· 주식배당으로 설명된 비율 변경: n건"."
# 날짜: 줄의 날짜 = 영수증의 날짜 = 영수증의 배당락 날 dx (예전부터) · 그리고 dx = 공시의 배당기준일 dr 의 T+2 배당락 날 (새로: kr_sdiv_day_ok — 거래일 달력
# 2016 ~ 2027 (data/krx_closed_past.csv + 휴장일 표의 KR) 로 줄마다 정확히 · 달력이 말할 수 없는 날은 관문이 받지 않고 파이프라인이 싣지 않고 다시 봐요 —
# #263 리뷰 S1). 배율: 줄의 배율 = 영수증의 배율 (1e-9 · 소수 아홉째 자리 반올림) = 1 + 공시의 x (1e-9) · x × B = D (± 1.5주 + D 의 백만분의 1) (예전부터).

# 한국거래소가 닫은 평일 2016 ~ 2025 (157일: 네이버 코스피 지수 일봉 · 네이버 005930 일봉 · exchange_calendars 4.13.4 XKRX 가 모두 같아요 · 2026 은 휴장일 표와
# 같아요 · 2026-12-16). 야후 ^KS11 일봉은 거래일 4일 (2017-09-22 · 2017-12-20 · 2022-01-03 · 2022-05-09) 에도 봉이 없어 처음에 잘못 넣었어요 (#263 리뷰 N2 — 뺐어요).
# data/krx_closed_past.csv (관문의 달력) 가 이 표와 같은지 아래 시험이 지켜요.
KRX_CLOSED = {
    2016: "0101 0208 0209 0210 0301 0413 0505 0506 0606 0815 0914 0915 0916 1003 1230",
    2017: "0127 0130 0301 0501 0503 0505 0509 0606 0815 1002 1003 1004 1005 1006 1009 1225 1229",
    2018: "0101 0215 0216 0301 0501 0507 0522 0606 0613 0815 0924 0925 0926 1003 1009 1225 1231",
    2019: "0101 0204 0205 0206 0301 0501 0506 0606 0815 0912 0913 1003 1009 1225 1231",
    2020: "0101 0124 0127 0415 0430 0501 0505 0817 0930 1001 1002 1009 1225 1231",
    2021: "0101 0211 0212 0301 0505 0519 0816 0920 0921 0922 1004 1011 1231",
    2022: "0131 0201 0202 0301 0309 0505 0601 0606 0815 0909 0912 1003 1010 1230",
    2023: "0123 0124 0301 0501 0505 0529 0606 0815 0928 0929 1002 1003 1009 1225 1229",
    2024: "0101 0209 0212 0301 0410 0501 0506 0515 0606 0815 0916 0917 0918 1001 1003 1009 1225 1231",
    2025: "0101 0127 0128 0129 0130 0303 0501 0505 0506 0603 0606 0815 1003 1006 1007 1008 1009 1225 1231",
}


def krx_closed():
    out = {dt.date(y, int(s[:2]), int(s[2:])) for y, v in KRX_CLOSED.items() for s in v.split()}
    hol, _end = V.load_holidays()
    return out | {d for d in hol["KR"] if d.year == 2026}


D_ = dt.date.fromisoformat


def test_f1_every_seed_row_is_the_exact_exdate_of_its_filing_on_the_krx_calendar():
    """시드 282줄 (2016 ~ 2026) 모두: 줄의 날짜 = 배당기준일 (휴장이면 그 앞 마지막 거래일) 의 앞 거래일 — 한국거래소의 실제 거래일로 (위 표 · 2026 은 휴장일 표).
    관문의 규칙 (kr_sdiv_day_ok) 도 그 거래일을 다 알 때 282줄 모두 받고, 한 거래일 앞이나 뒤의 날은 모두 거절해요. 관문의 달력 (data/krx_closed_past.csv +
    휴장일 표 · kr_sdiv_cal) 은 2016 ~ 2026 이 위 표와 같고 2016-01-01 ~ 휴장일 표의 마지막 날을 덮어요 — 그 달력으로도 282줄 모두 받고 앞 · 뒤 거래일은 거절해요."""
    closed = krx_closed()
    assert len(closed) == 157 + 17 and all(len(v.split()) >= 13 for v in KRX_CLOSED.values())
    gate_cal = V.kr_sdiv_cal()
    _hol, hol_end = V.load_holidays()
    assert gate_cal is not None and V.kr_sdiv_cal_err() is None
    assert gate_cal[1] == dt.date(2016, 1, 1) and gate_cal[2] == hol_end and hol_end >= dt.date(2027, 12, 31)
    assert {d for d in gate_cal[0] if d.year <= 2026} == closed and {d for d in gate_cal[0] if d.year > 2026} == {d for d in _hol["KR"] if d.year > 2026}
    past, a, b = V.load_krx_past()
    assert (len(past), a, b) == (157, dt.date(2016, 1, 1), dt.date(2025, 12, 31))
    is_open = lambda d: d.weekday() < 5 and d not in closed          # noqa: E731

    def step(d, k):
        d += dt.timedelta(days=k)
        while not is_open(d):
            d += dt.timedelta(days=k)
        return d
    cal = (frozenset(closed), dt.date(2016, 1, 1), dt.date(2026, 12, 31))
    bad = []
    for e in SEED:
        dx, dr = D_(e["d"]), D_(e["rec"][6]["dr"])
        last = dr if is_open(dr) else step(dr, -1)
        if step(last, -1) != dx or e["rec"][6]["dx"] != e["d"] or e["rec"][1] != e["d"]:
            bad.append((e["t"], e["d"], e["rec"][6]["dr"]))
        if not (V.kr_sdiv_day_ok(dx, dr, cal) and V.kr_sdiv_day_ok(dx, dr)):
            bad.append((e["t"], e["d"], "rule"))
        if V.kr_sdiv_day_ok(step(dx, -1), dr, cal) or V.kr_sdiv_day_ok(step(dx, 1), dr, cal):
            bad.append((e["t"], e["d"], "off by one"))
        if V.kr_sdiv_day_ok(step(dx, -1), dr) or V.kr_sdiv_day_ok(step(dx, 1), dr) or V.kr_sdiv_day_check(dx, dr) is not True:
            bad.append((e["t"], e["d"], "gate calendar"))
    assert len(SEED) == 282 and not bad, bad[:10]


@pytest.mark.parametrize("dx, dr, ok", [
    ("2026-03-26", "2026-03-27", True), ("2026-03-26", "2026-03-28", True), ("2026-03-26", "2026-03-29", True),     # 기준일 금 · 토 · 일
    ("2026-03-26", "2026-03-30", False), ("2026-03-26", "2026-03-31", False), ("2026-03-26", "2026-03-26", False),  # 월 (배당락 3-27) · 화 · 같은 날
    ("2026-03-25", "2026-03-27", False), ("2026-03-27", "2026-03-27", False), ("2026-03-28", "2026-03-31", False),  # 하루 이른 · 늦은 날 · 토요일 배당락
    ("2026-04-29", "2026-05-01", True), ("2026-04-30", "2026-05-01", False),                                        # 기준일이 휴장 (노동절 금)
    ("2026-04-30", "2026-05-04", True), ("2026-04-30", "2026-05-05", True), ("2026-04-30", "2026-05-06", False),    # 5-01 · 5-05 휴장 사이
    ("2026-05-05", "2026-05-07", False),                                                                            # 휴장일 배당락
    ("2026-12-29", "2026-12-31", True), ("2026-12-30", "2026-12-31", False),                                        # 연말 휴장 (12-31)
    ("2024-12-27", "2024-12-31", True), ("2024-12-28", "2024-12-31", False), ("2024-12-27", "2024-12-28", False),   # 지난 해 달력 (krx_closed_past)
    ("2024-12-27", "2024-12-27", False),
    ("2024-12-26", "2024-12-31", False),                                         # #263 리뷰 S1: 예전 (표 밖 · 주말 규칙) 에는 받았어요 — 12-31 휴장 → 배당락 12-27
    ("2025-12-29", "2025-12-31", True), ("2025-12-26", "2025-12-31", False), ("2025-12-30", "2025-12-31", False),   # 2025 연말 (12-31 휴장)
    ("2017-09-21", "2017-09-22", True), ("2021-12-30", "2022-01-03", True), ("2021-12-29", "2022-01-03", False),   # 야후에 봉이 없던 거래일 (리뷰 N2)
    ("2027-12-29", "2027-12-31", True), ("2027-12-30", "2027-12-31", False),                                        # 달력의 마지막 해
    ("2027-12-30", "2028-01-03", False), ("2028-03-08", "2028-03-09", False), ("2015-12-29", "2015-12-30", False),   # 달력 밖: 말할 수 없음 → 받지 않아요
])
def test_f1_the_exdate_rule_on_the_holiday_table(dx, dr, ok):
    assert V.kr_sdiv_day_ok(D_(dx), D_(dr)) is ok
    rc = sdiv_rc("123450", d=dx, dr=dr, rc=(D_(dx) - dt.timedelta(days=10)).strftime("%Y%m%d") + "000001")
    assert both(rc) is ok, (dx, dr)                                         # 파이프라인 · 관문 같은 답 (같은 함수)


def test_f1_a_date_the_calendar_cannot_tell_is_refused_by_the_gate(monkeypatch, capsys):
    """#263 리뷰 S1: 달력 (2016-01-01 ~ 휴장일 표의 마지막 날) 이 말할 수 없는 날 (달력 앞 · 뒤를 알아야 함 · 달력을 읽지 못함) 은 None — 관문은 받지 않아요
    (예전: 표 밖은 주말 규칙만으로 2주 가까이 어긋난 날도 받았어요). 달력을 읽지 못하면 시드 282줄도 받지 않고, 관문은 그 까닭을 크게 남기고, 파이프라인은 시드를
    싣지 않아요 (수와 까닭을 크게)."""
    for dx, dr in (("2027-12-30", "2028-01-03"), ("2028-03-08", "2028-03-20"), ("2015-12-28", "2015-12-30")):
        assert V.kr_sdiv_day_check(D_(dx), D_(dr)) is None and V.kr_sdiv_day_ok(D_(dx), D_(dr)) is False, (dx, dr)
    assert V.kr_sdiv_day_check(D_("2027-12-29"), D_("2027-12-31")) is True                  # 마지막 날 안에서는 답이 정해져요 (n2 는 2028)
    assert V.kr_sdiv_day_check(D_("2024-12-26"), D_("2024-12-31")) is False                 # 예전에는 받았어요 (리뷰 S1 의 예)
    for x in (None, "2026-03-26", 5):
        assert V.kr_sdiv_day_ok(x, D_("2026-03-27")) is False and V.kr_sdiv_day_ok(D_("2026-03-26"), x) is False
    assert V.kr_sdiv_day_check(D_("2026-03-26"), D_("2026-03-27"), None) is None and V.kr_sdiv_day_ok(D_("2026-03-26"), D_("2026-03-27"), None) is False
    real = V.load_krx_past
    for broken in (lambda *a, **k: (_ for _ in ()).throw(RuntimeError("표가 깨졌어요")),
                   lambda *a, **k: (real()[0], dt.date(2016, 1, 1), dt.date(2024, 12, 31)),            # 2025 가 비어 휴장일 표와 이어지지 않아요
                   lambda *a, **k: ({d for d in real()[0] if d.year > 2016}, dt.date(2017, 1, 1), dt.date(2025, 12, 31))):   # SPLITS_FROM 을 덮지 않아요
        monkeypatch.setattr(V, "_KR_SDIV_CAL", {})
        monkeypatch.setattr(V, "_KR_SDIV_CAL_ERR", {})
        monkeypatch.setattr(V, "load_krx_past", broken)
        assert V.kr_sdiv_cal() is None and V.kr_sdiv_cal_err()
        assert V.kr_sdiv_day_ok(D_("2026-03-26"), D_("2026-03-27")) is False
    assert "표가 깨졌어요" not in V.kr_sdiv_cal_err() and "이어지지 않아요" in V.kr_sdiv_cal_err()
    assert not any(both(e["rec"]) for e in SEED)                                            # 시드도 받지 않아요 (파이프라인 · 관문 같은 답)
    with pytest.raises(RuntimeError, match="주식배당 날짜 달력을 읽지 못해 시드 282줄을 싣지 않아요"):
        F.load_kr_sdiv_seed()
    t = kr_code()
    capsys.readouterr()
    rep, row = gate(t, [sdiv_rc(t)])
    out = capsys.readouterr().out
    assert row[3] == "FAIL" and ODD in row[1] and "주식배당 날짜 달력을 읽지 못했어요" in row[1], row
    assert "  !! 주식배당 날짜 달력 (data/krx_closed_past.csv + data/market_holidays.csv 의 KR) 을 읽지 못했어요" in out, out
    monkeypatch.setattr(V, "load_krx_past", real)                                          # 다시 읽으면 달력대로
    monkeypatch.setattr(V, "_KR_SDIV_CAL", {})
    assert V.kr_sdiv_cal_err() is None and V.kr_sdiv_day_ok(D_("2026-03-26"), D_("2026-03-27")) is True
    assert all(both(e["rec"]) for e in SEED) and len(F.load_kr_sdiv_seed()) == 282


def test_f1_the_pipeline_holds_a_decision_the_calendar_cannot_tell_and_retries_a_date_refusal(_quiet, monkeypatch):
    """#263 리뷰 S1 · N3: 공시에서 찾은 결정 (상장일까지 찾음) 을 확인할 때 —
    · 달력이 그 날을 말할 수 없으면 (달력의 마지막 날 뒤 · 달력을 읽지 못함) 싣지 않고 버리지도 않아요: 적어 둔 결정으로 남겨 다음 실행에 다시 (크게 · 수와 함께)
      → 달력이 덮으면 (휴장일 표에 다음 해 줄) 그때 실려요. 그래서 관문이 그런 줄을 판정할 일이 없어요.
    · 배당기준일이 그 배당락 날을 말하지 않으면 ('date') 휴장일 표가 틀렸을 수도 있어 배당락 뒤 KR_SDIV_KEEP_DAYS 일까지 다시 봐요 (크게) — 그 뒤에는 버려요."""
    x = dec_row(listed=True)                                                                  # 123450 배당락 2026-12-29 · 기준일 2026-12-31 · 상장 2027-04-12
    later = {"px": "2027-04-19", "today": dt.date(2027, 4, 20)}
    real_fn = V.kr_sdiv_cal
    real_cal = real_fn()
    monkeypatch.setattr(V, "kr_sdiv_cal", lambda: (real_cal[0], real_cal[1], dt.date(2026, 12, 30)))    # 달력이 12-30 에서 끝나면 n2 를 몰라요
    assert V.kr_sdiv_day_check(D_(SD_D), D_("2026-12-31")) is None
    rows, info = run({**bundle(), "st": {"dec": [x], "held": [], "gone": []}}, **later)
    assert rows == [] and info["sdiv"]["dec"] == [x] and info["sdiv"]["gone"] == [] and info["sdiv"]["new"] == []
    assert _quiet.has("!!", "한국 주식배당", "날짜를 확인할 달력이 없어 싣지 않고 다시 볼 결정 1", "달력의 마지막 날 뒤", f"{SD_T} {SD_D}")
    assert F.kr_sdiv_check({"t": SD_T, "d": SD_D, "rc": ORIG, "dr": "2026-12-31", "x": 0.05, "D": 500000.0, "N": 10_000_000.0, "B": 10_000_000.0,
                            "close": 10500.0, "base": 10000.0, "dl": "2027-04-12", "sb": 10_000_000.0, "sa": 10_500_000.0}, "doc") == (None, "cal")
    monkeypatch.setattr(V, "kr_sdiv_cal", lambda: None)                                     # 달력을 읽지 못함
    rows, info = run({**bundle(), "st": {"dec": [x], "held": [], "gone": []}}, **later)
    assert rows == [] and info["sdiv"]["dec"] == [x] and info["sdiv"]["gone"] == []
    monkeypatch.setattr(V, "kr_sdiv_cal", real_fn)
    _quiet.lines.clear()
    rows, info = run({**bundle(), "st": {"dec": [x], "held": [], "gone": []}}, **later)       # 달력이 덮으면 실려요
    assert rows == [[SD_T, SD_D, 1.05]] and info["sdiv"]["dec"] == [] and not _quiet.has("다시 볼 결정")
    wrong = list(x)
    wrong[3] = "2027-01-04"                                                                   # 기준일 월 1-04 의 배당락은 12-30 — 12-29 가 아니에요
    _quiet.lines.clear()
    rows, info = run({**bundle(), "st": {"dec": [wrong], "held": [], "gone": []}}, **later)
    assert rows == [] and info["sdiv"]["dec"] == [wrong] and info["sdiv"]["gone"] == []
    assert _quiet.has("!!", "배당기준일이 그 배당락 날을 말하지 않아 다시 볼 결정 1", f"{SD_T} {SD_D}")
    gone_day = D_(SD_D) + dt.timedelta(days=F.KR_SDIV_KEEP_DAYS + 1)
    rows, info = run({**bundle(), "st": {"dec": [wrong], "held": [], "gone": []}}, px=(gone_day - dt.timedelta(days=1)).isoformat(), today=gone_day)
    assert rows == [] and info["sdiv"]["dec"] == [] and info["sdiv"]["gone"][0][:3] == [SD_T, SD_D, "date"]
    assert _quiet.has("!!", "확인이 맞지 않아 버린 결정 1")


def test_f1_the_gate_says_so_when_it_cannot_count(monkeypatch, capsys):
    """두 리뷰 (#263): 관문이 주식배당의 정확한 배율을 세다 멈추면 「0건」 이라고 하지 않아요 — 까닭과 함께 크게 (「세지 못했어요」) · 그 줄의 값에도. 그때는 그 영수증을
    하나도 받지 않아 깨끗한 분수가 아닌 주식배당 줄은 실패해요 (안전한 쪽)."""
    t = kr_code()
    monkeypatch.setattr(V, "kr_sdiv_exact", lambda *a, **k: 1 / 0)
    capsys.readouterr()
    rep, row = gate(t, [sdiv_rc(t)])
    out = capsys.readouterr().out.splitlines()
    assert not [ln for ln in out if ln.startswith(LOG_HEAD)], out
    assert [ln for ln in out if ln.startswith("  !! 주식배당으로 설명된 비율 변경: 세지 못했어요 (ZeroDivisionError")], out
    assert row[3] == "FAIL" and ODD in row[1] and "주식배당으로 설명된 비율 변경: 세지 못했어요 (ZeroDivisionError" in row[1] and "0건" not in row[1], row


def test_f1_the_gate_refuses_a_row_whose_date_is_not_the_filings_exdate(monkeypatch):
    """'주식 분할 목록 (splits)' 실패 줄 (느슨하게 한 첫째) 과 빈 숫자 검사 (splitBlank · 둘째) 가 깨끗한 분수가 아닌 주식배당 배율을 받는 것은 영수증의 날짜가 맞을
    때만: 줄 · 영수증 3-26 · 기준일 3-27 은 받아요 · 기준일이 3-31 (배당락 3-27 의 날) 이거나 줄 · 영수증이 3-25 (기준일 3-27 의 배당락은 3-26) 면 실패."""
    monkeypatch.setattr(V, "_KR_SDIV_CAL", {})
    t = kr_code()
    for d, dr, ok in (("2026-03-26", "2026-03-27", True), ("2026-03-26", "2026-03-31", False), ("2026-03-25", "2026-03-27", False),
                      ("2026-03-26", "2026-03-30", False)):
        rc = sdiv_rc(t, d=d, dr=dr)
        rep, row = gate(t, [rc], d=d)
        assert (row[3] == "PASS") is ok and (rep.failed is not ok), (d, dr, row, rep.table())
        if not ok:
            assert ODD in row[1], row
        new = {"splitsKr": {"new": [[t, d, rc[2]]], "rows": [rc]}}
        assert V.kr_split_new_bad(new) == ([] if ok else [f"{t} {d}"]), (d, dr)
        assert V.kr_sdiv_exact(new) == ({(t, d): rc[2]} if ok else {}), (d, dr)
    rc = sdiv_rc(t)                                                                              # 영수증 3-26 · 줄 3-27
    assert V.kr_split_new_bad({"splitsKr": {"new": [[t, "2026-03-27", rc[2]]], "rows": [rc]}}) == [f"{t} 2026-03-27"]
    rep, row = gate(t, [rc], d="2026-03-27")
    assert row[3] == "FAIL" and ODD in row[1]


def test_f1_the_gate_refuses_a_ratio_that_is_not_the_filings():
    """배율: 줄 = 영수증 (1e-9 · round(1 + x, 9) 의 반올림만) · 영수증 = 1 + 공시의 x (1e-9) · x × B = D (± 1.5주 + D 의 백만분의 1). 하나라도 어긋나면 두 검사
    모두 받지 않아요."""
    t = kr_code()
    good = sdiv_rc(t)
    r = good[2]
    for row_r, ok in ((r, True), (r + 4e-10, True), (r + 3e-9, False), (1.06445, False), (1.0644505, False), (1.064, False)):
        rep, row = gate(t, [good], row_r=row_r)
        assert (row[3] == "PASS") is ok, (row_r, row)
        assert V.kr_split_new_bad({"splitsKr": {"new": [[t, "2026-03-26", row_r]], "rows": [good]}}) == ([] if ok else [f"{t} 2026-03-26"])
    off_x = copy.deepcopy(good)
    off_x[6]["x"] = 0.0644514                                                                    # 영수증의 배율 ≠ 1 + 공시의 x
    off_d = copy.deepcopy(good)
    off_d[6]["D"] = good[6]["D"] + 5                                                             # x × B ≠ D (5주 · 허용은 1.5주 + D 의 백만분의 1 = 2.1주)
    ok_d = copy.deepcopy(good)
    ok_d[6]["D"] = good[6]["D"] + 1                                                              # 1주는 반올림 안
    assert not both(off_x) and not both(off_d) and both(ok_d)
    for rc in (off_x, off_d):
        rep, row = gate(t, [rc])
        assert row[3] == "FAIL" and ODD in row[1]
        assert V.kr_split_new_bad({"splitsKr": {"new": [[t, "2026-03-26", r]], "rows": [rc]}}) == [f"{t} 2026-03-26"]


LOG_HEAD = "· 주식배당으로 설명된 비율 변경: "


def test_f1_the_gate_logs_the_count_every_run(capsys):
    """관문은 실행마다 (0건이어도) 한 줄을 남기고 같은 수를 '주식 분할 목록 (splits)' 줄의 값에도 적어요: 받은 영수증 하나 → 1건 (깨끗한 분수가 아닌 배율 1 · 오늘 새 줄 1) ·
    없거나 날짜 · 배율이 어긋나면 0건."""
    t = kr_code()
    cur, prev, final = K.gate_pair()
    capsys.readouterr()
    rep = T196.check(cur, prev, final)
    out = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith(LOG_HEAD)]
    assert out == [LOG_HEAD + "0건 — 깨끗한 분수가 아닌 배율 0건 · 오늘 처음 싣는 줄 0건 (공시와 날짜 · 배율이 모두 맞는 주식배당 영수증 · Jack 2026-12-16 F1)"], out
    assert "· 주식배당으로 설명된 비율 변경 0건 (깨끗한 분수가 아닌 배율 0건 · 오늘 처음 싣는 줄 0건)" in T196.row(rep, SPL)[1]
    for receipts, row_r, n, verdict in (([sdiv_rc(t)], 1.0644504, 1, "PASS"), ([sdiv_rc(t, dr="2026-03-31")], 1.0644504, 0, "FAIL"),
                                        ([sdiv_rc(t)], 1.06445, 0, "FAIL"), ([], 1.0644504, 0, "FAIL")):
        rep, row = gate(t, receipts, row_r=row_r)
        out = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith(LOG_HEAD)]
        assert len(out) == 1 and out[0].startswith(LOG_HEAD + f"{n}건 — 깨끗한 분수가 아닌 배율 {n}건 · 오늘 처음 싣는 줄 {n}건 "), (receipts, out)
        assert row[3] == verdict and f"주식배당으로 설명된 비율 변경 {n}건 (깨끗한 분수가 아닌 배율 {n}건 · 오늘 처음 싣는 줄 {n}건)" in row[1], row


def test_f1_the_pipeline_logs_the_same_count_every_run(monkeypatch):
    """파이프라인 (main 이 쓰기 앞에 한 번 · kr_sdiv_explained_line): 시드 282줄을 처음 싣는 날 282건 (깨끗한 분수가 아닌 배율 178 · 오늘 새 줄 282) · 다음 날 282 · 178 · 0
    · 주식배당이 없으면 0건 · 세다 멈추면 크게."""
    rows, info = run(bundle(SEED))
    line = F.kr_sdiv_explained_line({"splits": rows, "splitsKr": info}, None)
    assert line == LOG_HEAD + "282건 — 깨끗한 분수가 아닌 배율 178건 · 오늘 처음 싣는 줄 282건 (공시와 날짜 · 배율이 모두 맞는 주식배당 영수증 · Jack 2026-12-16 F1)", line
    prev = next_prev(rows, info)
    rows2, info2 = run(bundle(SEED), prev=prev)
    assert F.kr_sdiv_explained_line({"splits": rows2, "splitsKr": info2}, prev).startswith(LOG_HEAD + "282건 — 깨끗한 분수가 아닌 배율 178건 · 오늘 처음 싣는 줄 0건 ")
    assert F.kr_sdiv_explained_line({"splits": [], "splitsKr": {"rows": [], "new": []}}).startswith(LOG_HEAD + "0건 — 깨끗한 분수가 아닌 배율 0건 · 오늘 처음 싣는 줄 0건 ")
    assert F.kr_sdiv_explained_line(None).startswith(LOG_HEAD + "0건 ")
    hurt = copy.deepcopy(info)
    for x in hurt["rows"]:
        if x[3] == "sdiv" and (x[0], x[1]) == (CEL, CEL_D):
            x[6]["dr"] = "2024-12-31"                                                        # 기준일 12-31 (휴장) 의 배당락은 12-27 — 달력으로도 맞아요
            x[6]["dx"] = "2024-12-26"                                                        # 영수증의 배당락이 줄과 달라요 → 그 줄은 빠져요
    assert F.kr_sdiv_explained_line({"splits": rows, "splitsKr": hurt}, None).startswith(LOG_HEAD + "281건 ")
    monkeypatch.setattr(F, "_gate_kr_sdiv_exact", lambda *a: 1 / 0)
    bad = F.kr_sdiv_explained_line({"splits": rows, "splitsKr": info}, None)
    assert bad.startswith("  !! 주식배당으로 설명된 비율 변경: 세지 못했어요 (ZeroDivisionError") and "관문의 '주식 분할 목록 (splits)' 줄이 다시 세요" in bad
    import inspect
    src = inspect.getsource(F.main)
    assert src.count("log(kr_sdiv_explained_line(sp_fields, prev))") == 1
    assert src.index("log(kr_split_blank_line(") < src.index("log(kr_sdiv_explained_line(") < src.index("write_json(")


def test_f1_a_bonus_on_the_same_day_as_an_sdiv_holds_the_sdiv_for_a_person():
    """주식배당 + 무상증자 같은 날 (이미 실린 무상증자 줄 · 영수증 bonus): 주식배당 줄은 싣지 않고 사람에게 ('dup') — 한 날 한 종목에 두 사건을 앱이 어느 순서로 셀지
    정하지 않아요 (같은 날의 분할 줄은 test_same_day_and_in_between_rows_are_held_for_a_person)."""
    e = SEED_BY[(CEL, CEL_D)]
    prev = {"splits": [[CEL, CEL_D, 1.5]], "splitsKr": {"rows": [[CEL, CEL_D, 1.5, "bonus", "20241201000001", "fric", {"rule": "bonus", "dx": CEL_D}]]}}
    rows, info = run(bundle([e]), prev=prev)
    assert [x[3] for x in info["sdiv"]["held"]] == ["dup"] and not info["sdiv"]["new"]
    assert [CEL, CEL_D, 1.05] not in rows and F.kr_sdiv_explained_line({"splits": rows, "splitsKr": info}, prev).startswith(LOG_HEAD + "0건 ")
