# -*- coding: utf-8 -*-
"""어느 목록에도 없는 주식 수 사건 (보유 종목 빼기 목록 splitsKr.hold 의 odd · data/kr_hold_seed.csv · tools/kr_hold_seed.py · 2026-12-09 · 새 시험 파일).

감사 (2026-12-09): 다음(Daum) 일별 시세로 오늘 목록의 종목을 모두 보니 주주의 주식 수가 바뀐 사건 131건 (인적분할 63 · 회생 · 워크아웃 감자 37 · 깨끗하지
않은 배율의 감자 · 병합 24 · 다른 일과 겹친 분할 7) 이 어느 목록에도 없었어요. 그 전에 산 2.0 보유 종목은 옛 주식 수로 줄도 없이 세어졌어요 (오리온홀딩스
−97%). 이제 사람이 판정한 시드의 사건을 출처 odd 로 늘 실어요 (2.0 은 다른 출처와 똑같이 그 전에 산 보유 종목을 빼요 · spheld.js). 리뷰 (2026-12-09):
기준가가 움직이지 않은 분할 · 감자 (flat) 4 · 주식배당 6 을 더했고, odd 줄은 그 사건의 날 그대로만 다른 목록과 견줘요 (며칠 떨어진 줄로는 빠지지 않아요).
- 1. 시세 규칙 (fetch_data.kr_hold_odd_find · 순수 함수 · 2단계의 매일 찾기가 다시 써요): 진짜 다음 줄을 줄인 픽스처로 찾는 것 · 찾지 않는 것
- 2. 시드 파일: 줄 수 · 종류 · 다른 목록과 겹치지 않음 · 로더가 틀린 줄 하나로 파일 전체를 받지 않아요
- 3. 목록에 더하기: 오늘 목록의 종목만 · 그 사건의 날 그대로의 실린 줄 · nofile · 고정 표 · 주식 수가 바뀌지 않은 사건이면 빠지고 이름이 남아요 · 같은
  (코드, 날짜) 는 한 줄
- 4. 시드를 읽지 못한 날 · 더하다 멈춘 날: 지난 발행본의 odd 줄을 잇고 holdErr (크게)
- 5. 관문의 이름 · 도구 (tools/kr_hold_seed.py) 의 쓰기 · 받기 · 후보 보여 주기 — 네트워크 없이
- 6. 관문의 holdErr 줄 (경고만 · 실패 없음 · 2026-12-09 리뷰)
픽스처: tests/fixtures/kr_hold_odd/daum_rows.json (다음 일별 시세 열 종목 · 사건 날 앞 거래정지 줄과 앞뒤 몇 줄만 · 2026-12-09 에 받은 것).
"""
import collections
import datetime as dt
import gzip
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import kr_hold_seed as T  # noqa: E402
import test_kr_splits as K  # noqa: E402  (Log · kr_rows · 관문 픽스처)
import test_v196a_fxhist_splits as T196  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "kr_hold_odd")
TODAY = dt.date(2026, 12, 9)
PX = "2026-12-08"
with open(os.path.join(FIX, "daum_rows.json"), encoding="utf-8") as _f:
    DAUM = json.load(_f)
SEED = F.load_kr_hold_odd(today=TODAY)
LG = "003550,2021-05-27,,126500,119500,172557131,157300993,spin,20210311000768"


@pytest.fixture
def log(monkeypatch):
    return K.Log(monkeypatch)


def find(code, **kw):
    return F.kr_hold_odd_find(F.kr_hold_odd_seq(F.daum_rows_by_day(DAUM[code])), **kw)


def one(code, d, **kw):
    xs = [e for e in find(code, **kw) if e["d"] == d]
    assert len(xs) == 1, (code, d, find(code, **kw))
    return xs[0]


def seed_rows(path=F.KR_HOLD_ODD_PATH):
    with open(path, encoding="utf-8") as f:
        return f.read().splitlines()


def odd_of(hold):
    return [x for x in hold if x[2] == "odd"]


def entry(t, d, dp=None):
    return {"t": t, "d": d, "dp": dp, "day": max(d, dp or d)}


def plus(d, n):
    return (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()


# ── 1. 시세 규칙: 찾는 것 · 찾지 않는 것 ────────────────────────────────────────────────────────────────────────────────

def test_the_rule_finds_spin_offs_after_a_halt():
    """인적분할 셋 (같은 날 주식 수와 기준가가 함께 움직이고 그 앞 거래정지): SK텔레콤 2021-11-29 (5:1 분할 + SK스퀘어 인적분할 · 사람이 확인한 표
    KR_HOLD_MANUAL 의 상수와 같아요 · 그래서 시드에는 없어요) · LG 2021-05-27 (LX홀딩스 · 시드 줄과 숫자가 같아요) · 한화 2026-08-25 (오늘 nofile 에 있어
    시드에는 보통주 대신 우선주 00088K 줄만)."""
    skt = one("017670", "2021-11-29")
    assert skt["how"] == "same" and skt["hit"] and skt["z"] >= F.KR_HOLD_ODD_HALT and not skt["kx"]
    assert (skt["close"], skt["base"], skt["sa"], skt["sb"]) == F.KR_HOLD_MANUAL[("017670", "2021-11-29")][:4]
    lg = one("003550", "2021-05-27")
    assert lg["how"] == "same" and lg["hit"] and lg["z"] == 18 and lg["dp"] is None
    assert T.seed_line("003550", lg, "spin", "20210311000768") == LG and LG in seed_rows()
    hw = one("000880", "2026-08-25")
    assert hw["how"] == "same" and hw["hit"] and hw["sb"] / hw["sa"] < 0.97
    assert not [c for c in SEED if c["t"] == "000880"] and [c["d"] for c in SEED if c["t"] == "00088K"] == ["2026-08-25"]


def test_the_rule_pairs_rows_and_reads_a_hidden_base():
    """두 날 (043220 2025-12-09 · 거래정지 중인 1:10 병합 — 주식 수는 그날, 기준가는 거래 재개 날 12-10) · 기준가를 숨긴 날 (101140 2023-10-23 · 20:1
    병합 · 종가가 가격제한폭 밖이고 그날 거래가 없어 종가가 기준가 · 사람이 확인한 표와 같아요)."""
    p = one("043220", "2025-12-09")
    assert p["how"] == "pair" and p["dp"] == "2025-12-10" and (p["close"], p["base"]) == (171, 1710) and p["z"] == 169 and p["hit"]
    assert round(p["sb"] / p["sa"], 3) == 0.1
    h = one("101140", "2023-10-23")
    assert h["how"] == "hidden" and h["base"] == 9340 and h["z"] == 135 and h["hit"]
    assert (h["close"], h["base"], h["sa"], h["sb"]) == F.KR_HOLD_MANUAL[("101140", "2023-10-23")][:4]


def test_the_rule_leaves_out_a_konex_move_and_a_rights_coincidence():
    """비나텍 126340 2020-09-23 (코넥스 → 코스닥 이전상장 공모 · 거래정지 없이 거래량이 크게 뛰어요 · kx) · 이루온 065440 2016-08-31 (유상증자 권리락 다음
    날 신주인수권 행사 상장 · 거래정지 없음): 규칙을 지나지 않아요. 거래정지 조건 없이 (zmin 0 · 감사의 197건) 는 이루온도 후보예요 — 사람이 아니라고
    판정해 tools/kr_hold_seed_no.csv 에 있어요."""
    kx = one("126340", "2020-09-23")
    assert kx["kx"] and kx["z"] == 0 and not kx["hit"] and ("126340", "2020-09-23") in F.KR_HOLD_NO_EFFECT
    assert not one("126340", "2020-09-23", zmin=0)["hit"]                                          # 코넥스처럼 보이면 zmin 0 에서도
    ru = one("065440", "2016-08-31")
    assert ru["z"] == 0 and not ru["hit"] and one("065440", "2016-08-31", zmin=0)["hit"]
    no = {(r["code"], r["date"]): r for r in T.load_no(T.NO_PATH)}
    assert no[("065440", "2016-08-31")]["verdict"] == "FP"


def test_the_rule_finds_a_flat_reduction_after_a_halt_and_a_person_judges_it():
    """flat (2026-12-09 리뷰): 거래정지 뒤 주식 수만 3% 이상 줄고 기준가는 (0.5% 넘게) 움직이지 않은 날. 이지홀딩스 035810 2020-06-05 (이지바이오 인적분할
    · 모든 주주가 지분율에 비례 · 회사분할결정 20191107000035 · 기준가 −0.2%) 는 시드에 spin 으로 · 진흥기업 002780 2017-03-31 (차등감자 — 최대주주 ·
    채권단 주식만 2:1 · 소액주주 제외) 은 규칙이 똑같이 찾지만 주주의 사건이 아니라 사람이 판정 목록에 적었어요. 주식 수가 늘었거나 거래정지가 없으면
    flat 이 아니에요."""
    ez = one("035810", "2020-06-05")
    assert ez["how"] == "flat" and ez["hit"] and ez["z"] == 25 and (ez["close"], ez["base"], ez["sa"], ez["sb"]) == (4260, 4250, 57927351, 55640623)
    assert T.seed_line("035810", ez, "spin", "20191107000035") in seed_rows()
    jh = one("002780", "2017-03-31")
    assert jh["how"] == "flat" and jh["hit"] and jh["base"] == jh["close"]
    no = {(r["code"], r["date"]): r for r in T.load_no(T.NO_PATH)}
    assert no[("002780", "2017-03-31")]["verdict"] == "FP" and "차등감자" in no[("002780", "2017-03-31")]["note"]
    assert not [c for c in SEED if c["t"] == "002780"]
    assert one("035810", "2020-06-05", zmin=0)["how"] == "flat"                                      # zmin 0 이어도 flat 은 늘 거래정지 조건
    halt = [{"d": f"2021-01-0{i}", "c": 1000, "b": 1000, "s": 1000, "v": 0 if i > 1 else 10} for i in range(1, 6)]
    assert [e["how"] for e in F.kr_hold_odd_find(halt + [{"d": "2021-01-06", "c": 1000, "b": 1000, "s": 900, "v": 10}])] == ["flat"]
    assert F.kr_hold_odd_find(halt + [{"d": "2021-01-06", "c": 1000, "b": 1000, "s": 1100, "v": 10}]) == []          # 늘었어요
    assert F.kr_hold_odd_find(halt[:2] + [{"d": "2021-01-03", "c": 1000, "b": 1000, "s": 900, "v": 10}], zmin=0) == []   # 거래정지 1줄


def test_a_treasury_only_capital_reduction_needs_a_person():
    """한솔홀딩스 004150 2020-05-22 (자기주식만 소각한 감자 + 액면 감액 · 주주의 주식 수는 그대로): 다음 시세로는 진짜 감자와 같아 보여요 (주식 수 ×0.89 ·
    기준가가 움직임 · 거래정지 14줄) — 규칙은 후보로 보여 주고 사람이 판정해요. 그래서 시드에 없고 판정 목록에 있어 · 오늘 목록에 있어도 odd 줄이 생기지
    않아요 · 도구도 새 후보로 보이지 않아요 (judgedNo)."""
    e = one("004150", "2020-05-22")
    assert e["hit"] and e["z"] == 14 and 0.85 < e["sb"] / e["sa"] < 0.9
    no = {(r["code"], r["date"]): r for r in T.load_no(T.NO_PATH)}
    assert no[("004150", "2020-05-22")]["verdict"] == "FP" and "자기주식" in no[("004150", "2020-05-22")]["note"]
    assert not [c for c in SEED if c["t"] == "004150"]
    hold, _carried, _n, _g = F.kr_hold_odd_add([], None, {"004150": 1.0, "003550": 1.0}, [], [], SEED)
    assert odd_of(hold) == [["003550", "2021-05-27", "odd"]]
    known = T.known_lists({}, (), SEED, T.load_no(T.NO_PATH))
    assert T.match(known, "004150", ["2020-05-22"]) == ["judgedNo"]


def test_the_rule_is_pure_bounded_and_never_stops_on_junk():
    seq = F.kr_hold_odd_seq(F.daum_rows_by_day(DAUM["003550"]))
    snap = json.dumps(seq)
    assert [e["d"] for e in F.kr_hold_odd_find(seq)] == ["2021-05-27"] and json.dumps(seq) == snap
    assert F.kr_hold_odd_find(seq, start="2021-05-28") == [] and F.kr_hold_odd_find(seq, end="2021-05-26") == []
    assert [e["d"] for e in F.kr_hold_odd_find(seq, start="2021-05-27", end="2021-05-27")] == ["2021-05-27"]
    for junk in (None, [], [None, 5, "x"], [{"d": "2021-01-04"}], [{"d": "2021-01-04", "c": 1, "s": 1}, {"d": "2021-01-05", "c": "x", "s": None}],
                 [{"d": "2021-01-04", "c": 100, "s": 100, "v": 0}, {"d": "2021-01-05", "c": 0, "s": 50, "b": 100, "v": 0}]):
        assert F.kr_hold_odd_find(junk) == [], junk
    # 기준가를 읽을 수 없는 날 (다음이 숨기고 그날 거래가 있음): base None — 도구가 시드 줄을 만들지 않아요
    rows = [{"d": "2021-01-04", "c": 1000, "b": 1000, "s": 1000, "v": 0}, {"d": "2021-01-05", "c": 1000, "b": 1000, "s": 1000, "v": 0},
            {"d": "2021-01-06", "c": 1000, "b": 1000, "s": 1000, "v": 0}, {"d": "2021-01-07", "c": 1000, "b": 1000, "s": 1000, "v": 10},
            {"d": "2021-01-08", "c": 5000, "b": None, "s": 200, "v": 10}]
    rows[3]["v"] = 0
    e = F.kr_hold_odd_find(rows)
    assert len(e) == 1 and e[0]["how"] == "hidden" and e[0]["base"] is None and T.seed_line("000100", e[0], "merge") is None


def test_the_seed_numbers_check_is_the_rule_on_one_line():
    assert F.kr_hold_odd_ok(126500, 119500, 172557131, 157300993)
    assert F.kr_hold_odd_ok(1000, 995, 1000, 1030) and not F.kr_hold_odd_ok(1000, 996, 1000, 1030)       # 0.5% 이상 · 3% 이상
    assert not F.kr_hold_odd_ok(1000, 995, 1000, 1029) and F.kr_hold_odd_ok(1000, 1005, 1030, 1000)
    # flat (2026-12-09 리뷰): 기준가가 그대로여도 주식 수가 3% 이상 줄고 종류가 spin · restructure · reduce 면 받아요 (늘었거나 다른 종류면 아니에요)
    for kind in F.KR_HOLD_ODD_FLAT_KINDS:
        assert F.kr_hold_odd_ok(599, 599, 270000000, 220000000, kind) and F.kr_hold_odd_ok(1000, 996, 1000, 970, kind)
        assert not F.kr_hold_odd_ok(1000, 1000, 1000, 1030, kind) and not F.kr_hold_odd_ok(1000, 1000, 1000, 971, kind)
    for kind in (None, "merge", "split", "bonus", "unclear"):
        assert not F.kr_hold_odd_ok(599, 599, 270000000, 220000000, kind), kind
    assert set(F.KR_HOLD_ODD_FLAT_KINDS) == {"spin", "restructure", "reduce"}
    for bad in ((0, 995, 1000, 1030), (1000, 995.5, 1000, 1030), (None, 1, 1, 2), (float("nan"), 1, 1, 2), (1000, 995, -1000, 1030), (2e8, 1, 1, 2),
                (1000, 995, 1000, 2e11), ("x", 1, 1, 2)):
        assert not F.kr_hold_odd_ok(*bad), bad


# ── 2. 시드 파일 ──────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_seed_file_loads_whole_with_the_counts_its_header_names():
    kinds = collections.Counter(c["kind"] for c in SEED)
    assert len(SEED) == 170 and len({c["t"] for c in SEED}) == 137                                 # 2026-12-14: + 090150 아이윈 (bonus) · 2026-12-15: − 156100 2020-05-06 unclear (Jack) · 2026-12-23: + 018620 우진비앤지 (bonus 3 · merge 1) · + 9종목 18줄 (#290)
    assert kinds == {"spin": 66, "restructure": 37, "reduce": 24, "merge": 15, "split": 10, "bonus": 15, "unclear": 3}
    head = [ln for ln in seed_rows() if ln.startswith("# 줄 ")]
    assert head == [f"# 줄 {len(SEED)} · 종목 {len({c['t'] for c in SEED})} — " + " · ".join(f"{k} {kinds[k]}" for k in F.KR_HOLD_ODD_KINDS) + "."]
    # 빼는 날: 두 날 중 늦은 날 · bonus (무상증자 · 주식배당) 는 권리락 · 배당락의 날 (기준가의 날 — 그 전에 산 주식만 새 주식을 받아요)
    assert all(c["day"] == (c["dp"] if c["kind"] == "bonus" and c["dp"] else max(c["d"], c["dp"] or c["d"])) for c in SEED)
    assert sum(1 for c in SEED if c["dp"]) == 20                                                    # 2026-12-15: − 156100 2020-05-06 (dp 2020-05-04) · 2026-12-23: + 018620 bonus 셋 · + 009620 · 196700 (#290)
    assert sorted(c["t"] for c in SEED if c["day"] != max(c["d"], c["dp"] or c["d"])) == ["000670", "009620", "018620", "018620", "018620", "090150", "109610", "196700", "415380"]
    assert all(F.kr_hold_odd_ok(c["close"], c["base"], c["sa"], c["sb"], c["kind"]) for c in SEED)
    flat = sorted(c["t"] for c in SEED if not F.kr_hold_odd_ok(c["close"], c["base"], c["sa"], c["sb"]))
    assert flat == ["005300", "008060", "035810", "036630"]                                         # 기준가가 그대로인 넷 (리뷰 2026-12-09)
    assert F.load_kr_hold_odd() == SEED                                                            # 오늘 날짜 (KST) 로도


def test_the_review_lines_are_in_the_seed():
    """리뷰 (2026-12-09) 로 더하고 고친 줄: 기준가가 그대로인 분할 · 감자 넷 · 주식배당 다섯 (영풍은 새 주식이 ×10 분할 날 상장 · 배당락 2024-12-27) · 에스와이의
    무상 몫 · 한울앤제주 주식분할 접수번호. 에스와이 2020-09-10 (유상 권리락) · 위즈코프 2024-12-20 (주식배당 아님) 은 판정 목록에."""
    by = {(c["t"], c["d"]): c for c in SEED}
    for t, d, kind, rc in (("005300", "2017-10-30", "spin", "20170426000671"), ("008060", "2020-05-21", "spin", "20200408002622"),
                           ("035810", "2020-06-05", "spin", "20191107000035"), ("036630", "2023-09-08", "reduce", "20230613000353"),
                           ("028300", "2022-12-23", "bonus", "20221215900546"), ("038620", "2017-12-27", "bonus", "20171219900292"),
                           ("067990", "2020-12-24", "bonus", "20201214900640"), ("238090", "2018-12-27", "bonus", "20181218900552"),
                           ("000670", "2025-04-25", "bonus", "20241220800454"), ("109610", "2020-11-13", "bonus", "20200730000285"),
                           ("276730", "2026-08-21", "split", "20260701900721")):
        assert by[(t, d)]["kind"] == kind and by[(t, d)]["rc"] == rc, (t, d)
    yp = by[("000670", "2025-04-25")]
    assert (yp["dp"], yp["day"], yp["close"], yp["base"], yp["sa"], yp["sb"]) == ("2024-12-27", "2024-12-27", 414000, 401000, 1842040, 19108450)
    assert by[("028300", "2022-12-23")]["day"] == "2022-12-28" and ("109610", "2020-09-10") not in by
    no = {(r["code"], r["date"]): r for r in T.load_no(T.NO_PATH)}
    assert no[("109610", "2020-09-10")]["verdict"] == no[("038620", "2024-12-20")]["verdict"] == "FP"
    assert not [r for r in no.values() if r["verdict"] == "SD"]


def test_the_seed_does_not_repeat_another_list():
    """시드의 사건은 같은 종목 ± KR_HOLD_NEAR_DAYS 안에 분할 시드 · 무상증자 시드 · KR_HOLD_MANUAL · KR_HOLD_NO_EFFECT · 고정 표 · 판정 목록 (사건이 아님)
    의 날이 없어요 (감사가 그렇게 골랐어요 · 겹치면 사람이 둘 중 하나를 정해야 해요)."""
    known = T.known_lists({}, (), [], T.load_no(T.NO_PATH))
    clash = [(c["t"], c["d"], T.match(known, c["t"], F.kr_hold_odd_keys(c))) for c in SEED if T.match(known, c["t"], F.kr_hold_odd_keys(c))]
    assert clash == []
    # 견주는 날 (kr_hold_odd_keys) 밖의 겹침은 영풍 하나 — 주식배당 새 주식이 ×10 분할 (분할 시드) 과 같은 날 상장 (그 줄은 배당 몫을 몰라요)
    more = [(c["t"], c["d"], T.match(known, c["t"], [c["d"], c["dp"]])) for c in SEED if T.match(known, c["t"], [c["d"], c["dp"]])]
    assert more == [("000670", "2025-04-25", ["splitSeed"])]


# 2026-12-23 (#286 의 표): 주식배당 시드 (kr_sdiv_seed) 와 어느 목록에도 없는 주식배당 11건 중 이 시드가 받을 수 있는 것은 우진비앤지 하나예요.
WOOJIN = "018620,2017-04-21,2016-12-28,7150,6810,10725897,11262169,bonus,20161212900115"
# 나머지 열 (#286 의 표 · 다음 일별 시세 2026-12-08 까지 받은 것): (코드, 새 주식 상장 날, 배당락, 배당락 앞 거래일 종가, 그날 KRX 기준가, 상장주식수 전, 후)
NO_BASE_MOVE = [("145270", "2017-04-12", "2016-12-28", 2340, 2340, 41333150, 42145804), ("145270", "2018-04-04", "2017-12-27", 1045, 1045, 43345804, 44212673),
                ("145270", "2019-04-12", "2018-12-27", 1150, 1150, 44212673, 45096847), ("145270", "2020-04-10", "2019-12-27", 970, 970, 45096847, 46224127),
                ("145270", "2022-04-15", "2021-12-29", 1510, 1510, 46224127, 48060774), ("900110", "2017-06-01", "2016-12-28", 1145, 1145, 77879660, 85665330),
                ("900110", "2018-05-21", "2017-12-27", 578, 578, 99746445, 109000686), ("900120", "2016-11-15", "2016-06-29", 3000, 3000, 105150173, 110404457),
                ("900140", "2019-05-08", "2018-12-27", 2550, 2550, 47869508, 51120439), ("900250", "2017-05-24", "2016-12-28", 3720, 3720, 61622771, 67783852)]


def test_woojin_bng_2016_stock_dividend_is_a_bonus_line_that_matches_its_filing():
    """018620 우진비앤지 주식배당 (1주당 0.05주 · 주식배당결정 20161212900115 · 배당락 2016-12-28 · 새 주식 상장 2017-04-21): 12c 는 공시의 자기주식 457 (세
    자리) 을 읽지 못해 'tie' 로 남겼어요 (#286). 숫자는 다음 일별 시세 그대로 — 새 주식 536,272 = 0.05 × (10,725,897 − 457) · 기준가 6,810 ≈ 7,150 ÷ 1.05
    (10원 호가 단위). 빼는 날은 배당락 (그 전에 산 주식만 새 주식을 받아요) · 견주는 날도 그날 하나 (bonus)."""
    assert WOOJIN in seed_rows()
    c = [c for c in SEED if c["t"] == "018620" and c["day"] == "2016-12-28"]
    assert c == [{"t": "018620", "d": "2017-04-21", "dp": "2016-12-28", "day": "2016-12-28", "close": 7150, "base": 6810, "sa": 10725897,
                  "sb": 11262169, "kind": "bonus", "rc": "20161212900115"}]
    c = c[0]
    assert c["sb"] - c["sa"] == round(0.05 * (10725897 - 457)) == 536272
    assert abs(c["close"] / 1.05 - c["base"]) <= 5 and F.kr_hold_odd_ok(c["close"], c["base"], c["sa"], c["sb"], "bonus")
    assert (dt.date.fromisoformat(c["d"]) - dt.date.fromisoformat(c["dp"])).days == 114 <= F.KR_HOLD_ODD_BONUS_DAYS
    assert F.kr_hold_odd_keys(c) == ["2016-12-28"]
    assert not [x for x in F.load_kr_sdiv_seed() if x["t"] == "018620"]                     # 주식배당 시드에 없어요 (있으면 줄로 실려 이 줄은 빠져요)


WOOJIN_MORE = ["018620,2018-02-28,2018-02-06,5120,4655,14389555,15828396,bonus,20171120000529",
               "018620,2026-05-21,,746,3730,28889293,5777858,merge,20260311900646",
               "018620,2026-07-06,2026-06-12,3135,2615,5777858,6932982,bonus,20260529000302"]


def test_woojin_bng_other_three_events_match_their_filings_and_daum_rows():
    """우진비앤지의 다른 셋 (리뷰 2026-12-23 · 12-09 의 감사는 12-09 발행본에 처음 들어온 이 종목을 보지 않았어요): 2018 유무상증자의 무상 몫 (1주당 0.1주 ·
    20171120000529 · 권리락 2018-02-06 · 새 주식 상장 2018-02-28 — 2018-02-20 의 ×1.2 는 유상 몫이라 쓰지 않아요) · 2026 주식병합 5주 → 1주 (20260311900646 ·
    거래 재개 2026-05-21 · 기준가 = 746 × 5) · 2026 무상증자 1주당 0.2주 (20260529000302 · 권리락 2026-06-12 · 상장 2026-07-06). 숫자는 다음 일별 시세 그대로.
    넷 모두 있으니 2026-06-12 전에 산 우진비앤지는 빠져요."""
    for ln in WOOJIN_MORE:
        assert ln in seed_rows(), ln
    c = {x["day"]: x for x in SEED if x["t"] == "018620"}
    assert sorted(c) == ["2016-12-28", "2018-02-06", "2026-05-21", "2026-06-12"]
    b18, m26, b26 = c["2018-02-06"], c["2026-05-21"], c["2026-06-12"]
    assert (b18["kind"], b18["d"], b18["dp"], b18["rc"]) == ("bonus", "2018-02-28", "2018-02-06", "20171120000529")
    assert abs(b18["close"] / 1.1 - b18["base"]) <= 5 and abs(b18["sb"] / b18["sa"] - 1.1) < 0.0005
    assert (m26["kind"], m26["d"], m26["dp"], m26["rc"]) == ("merge", "2026-05-21", None, "20260311900646")
    assert m26["base"] == m26["close"] * 5 and m26["sa"] == m26["sb"] * 5 + 3                      # 5주 → 1주 (단주 3주)
    assert (b26["kind"], b26["d"], b26["dp"], b26["rc"]) == ("bonus", "2026-07-06", "2026-06-12", "20260529000302")
    assert abs(b26["close"] / 1.2 - b26["base"]) <= 5 and abs(b26["sb"] / b26["sa"] - 1.2) < 0.0005
    for x in (b18, m26, b26):
        assert F.kr_hold_odd_ok(x["close"], x["base"], x["sa"], x["sb"], x["kind"])
        assert not x["dp"] or (dt.date.fromisoformat(x["d"]) - dt.date.fromisoformat(x["dp"])).days <= F.KR_HOLD_ODD_BONUS_DAYS
    assert F.kr_hold_odd_keys(b18) == ["2018-02-06"] and F.kr_hold_odd_keys(b26) == ["2026-06-12"] and F.kr_hold_odd_keys(m26) == ["2026-05-21"]


JOINED_1209 = [  # 2026-12-23 (#290): 12-08 발행본에 없던 국내 종목 21 의 감사 — (줄, DART 처음 결정)
    "009620,2018-01-08,2017-12-14,15500,10350,2750000,4125000,bonus,20170928000372",
    "009620,2019-05-20,,7640,1530,4125000,20625000,split,20190227901325",
    "009620,2024-12-06,,238,1309,73785902,14757180,reduce,20241004000282",
    "009620,2026-09-17,,870,4350,17473048,3494609,merge,20260615900516",
    "011090,2026-05-20,,428,2140,59991641,11998328,merge,20260305801188",
    "018700,2026-05-12,,561,1686,35119757,11706586,reduce,20260312001173",
    "032080,2026-10-13,,1010,2020,21491029,10745514,merge,20260708900804",
    "065060,2025-05-20,,128,1403,108008044,10800804,reduce,20250314001363",
    "065060,2026-05-07,,574,2870,23800804,4760160,merge,20260311901330",
    "078860,2016-05-25,,5290,1060,16553475,82767375,split,20160315901347",
    "078860,2018-05-25,,459,2295,132870070,26574014,merge,20180312900779",
    "078860,2023-12-27,,197,4200,96126472,4806323,reduce,20231016000292",
    "078860,2025-02-20,,7630,1526,10531054,52655270,split,20240920900312",
    "078860,2026-04-30,,436,4800,59362257,5936225,reduce,20260312000814",
    "118000,2026-05-18,,208,2080,171777364,17177736,reduce,20260306000577",
    "123840,2024-12-20,,175,1750,292370108,29237010,merge,20241007900217",
    "123840,2026-05-08,,555,6000,63654307,6365430,reduce,20260313000955",
    "196700,2018-09-28,2018-09-10,6000,3000,6849238,13698476,bonus,20180827000119"]


def test_the_stocks_that_joined_after_the_audit_have_their_events_on_the_hold_list():
    """2026-12-23 (#290): 12-09 감사 (12-08 발행본의 종목) 뒤에 들어온 9종목의 사건 18 — 그 전에 산 2.0 보유 종목을 빼요 (그전에는 산 주식 수 그대로 · 줄 없이
    · 예: 078860 2016-05-25 ~ 2018-05-24 에 산 100주는 지금 0주). 줄마다 숫자가 사건의 배율과 맞고 (분할 ×5 · 병합 · 감자 ÷2 ~ ÷20 · 무상증자 ×1.5 · ×2) · 접수번호가
    있고 · 그날 오늘 목록의 종목이면 [코드, 날짜, odd] 로 실려요."""
    rows = seed_rows()
    for ln in JOINED_1209:
        assert ln in rows, ln
    got = [c for c in SEED if c["t"] in {ln[:6] for ln in JOINED_1209}]
    assert len(got) == 18 and len({c["t"] for c in got}) == 9 and all(c["rc"] for c in got)
    assert collections.Counter(c["kind"] for c in got) == {"reduce": 7, "merge": 6, "split": 3, "bonus": 2}
    ratio = {(c["t"], c["day"]): round(c["sb"] / c["sa"], 2) for c in got}
    assert ratio[("078860", "2016-05-25")] == 5.0 and ratio[("078860", "2023-12-27")] == 0.05 and ratio[("123840", "2024-12-20")] == 0.1
    assert ratio[("009620", "2017-12-14")] == 1.5 and ratio[("196700", "2018-09-10")] == 2.0 and ratio[("032080", "2026-10-13")] == 0.5
    for c in got:
        assert F.kr_hold_odd_ok(c["close"], c["base"], c["sa"], c["sb"], c["kind"]), c
    hold, err = F.kr_hold_odd_step([], None, {t: 1.0 for t in {c["t"] for c in got}}, [], [], SEED)
    assert err is False and hold == sorted([c["t"], c["day"], "odd"] for c in got)
    no = {(r["code"], r["date"]) for r in T.load_no(T.NO_PATH)}
    assert {("154030", "2018-02-12"), ("019570", "2026-05-29")} <= no                          # 판정에서 사건이 아니었던 둘


def test_the_loader_still_refuses_a_stock_dividend_line_whose_base_did_not_move():
    """#286 의 표의 나머지 열 (케이탑리츠 다섯 · 딥커머스 둘 · 씨엑스아이 · 엘브이엠씨홀딩스 · 크리스탈신소재): 다음 일별 시세로는 배당락에 기준가가 그대로예요
    (그날 전일 대비가 앞 거래일 종가에서 잰 값 · 등락 표시는 적어도 여섯 날에 기준가가 내려갔다고 해요 · 리뷰 2026-12-23). 로더의 확인 (kr_hold_odd_ok) 은 그대로라 그런 줄은 bonus 로도 받지 않고, 하나라도 넣으면 파일 전체를 받지 않아요 (이 PR 은
    그 확인을 바꾸지 않아요 · 케이탑리츠의 넷은 상장주식수도 3% 아래)."""
    for t, d, dp, close, base, sa, sb in NO_BASE_MOVE:
        assert close == base and not F.kr_hold_odd_ok(close, base, sa, sb, "bonus") and not F.kr_hold_manual_ok(close, base, sa, sb), (t, dp)
    assert sorted(t for t, _d, _dp, _c, _b, sa, sb in NO_BASE_MOVE if sb / sa < F.KR_HOLD_ODD_SHR) == ["145270"] * 4
    assert not {t for t, *_ in NO_BASE_MOVE} & {c["t"] for c in SEED}


def test_a_line_without_a_base_move_refuses_the_whole_seed_file(tmp_path):
    t, d, dp, close, base, sa, sb = NO_BASE_MOVE[5]
    p = tmp_path / "seed.csv"
    p.write_text("\n".join(seed_rows() + [f"{t},{d},{dp},{close},{base},{sa},{sb},bonus,20161221900191"]) + "\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="900110,2017-06-01"):
        F.load_kr_hold_odd(str(p), today=TODAY)


def test_the_woojin_line_joins_the_hold_list_until_its_row_publishes(log):
    """오늘 목록의 종목이면 [018620, 2016-12-28, odd] 와 다른 셋 (2018-02-06 · 2026-05-21 · 2026-06-12) 으로 실리고, 로그가 bonus 줄의 수와 이름을 남겨요.
    같은 날의 줄이 실리면 (주식배당 줄 ×1.05) 빠지고 '!!' 줄에 이름이 남아요. 며칠 떨어진 줄 (2017-12-22 유상 권리락 같은 다른 날) 로는 빠지지 않아요."""
    listed = {"018620": 1.0, "090150": 1.0, "003550": 1.0}
    hold, err = F.kr_hold_odd_step([], None, listed, [], [], SEED)
    assert err is False and hold == [["003550", "2021-05-27", "odd"], ["018620", "2016-12-28", "odd"], ["018620", "2018-02-06", "odd"],
                                     ["018620", "2026-05-21", "odd"], ["018620", "2026-06-12", "odd"], ["090150", "2021-12-29", "odd"]]
    assert log.has("· 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd · data/kr_hold_seed.csv) 170 중 6줄을 더했어요",
                   "· 그중 bonus (무상증자 · 주식배당) 4: 018620 2016-12-28, 018620 2018-02-06, 018620 2026-06-12, 090150 2021-12-29")
    hold, _c, n, gone = F.kr_hold_odd_add([], None, listed, [["018620", "2016-12-28", 1.05]], [], SEED)
    assert ["018620", "2016-12-28", "odd"] not in hold and n["row"] == 1 and gone == ["018620 2016-12-28 (row)"]
    hold, _c, n, gone = F.kr_hold_odd_add([], None, listed, [["018620", "2017-12-22", 1.1]], [], SEED)
    assert ["018620", "2016-12-28", "odd"] in hold and ["018620", "2018-02-06", "odd"] in hold and gone == []


def test_the_bonus_names_stop_at_the_show_limit(log):
    """bonus 줄이 KR_SPLIT_SHOW 넘게 오늘 목록에 들면 이름은 그만큼만 · 모두 몇인지 적어요 (다른 '!!' 줄과 같아요)."""
    bon = [c for c in SEED if c["kind"] == "bonus"]
    assert len(bon) == 15 > F.KR_SPLIT_SHOW
    hold, err = F.kr_hold_odd_step([], None, {c["t"]: 1.0 for c in bon}, [], [], SEED)
    names = sorted(f"{c['t']} {c['day']}" for c in bon)
    assert err is False and len(hold) == 19                                                        # bonus 15 + 같은 종목의 다른 줄: 018620 merge 1 · 009620 split · reduce · merge 3
    assert log.has(f"· 그중 bonus (무상증자 · 주식배당) 15: {', '.join(names[:F.KR_SPLIT_SHOW])} … (모두 15)")


def tampered(tmp_path, fn, name="seed.csv"):
    lines = seed_rows()
    i = lines.index(LG)
    lines[i] = fn(lines[i])
    p = tmp_path / name
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(p)


def cols(ln, **kw):
    p = ln.split(",")
    for k, v in kw.items():
        p[F.KR_HOLD_ODD_HEAD.split(",").index(k)] = v
    return ",".join(p)


@pytest.mark.parametrize("fn, why", [
    (lambda ln: cols(ln, kind="spinoff"), "모르는 종류"),
    (lambda ln: cols(ln, code="03550"), "코드 모양"),
    (lambda ln: cols(ln, code="003550", date="2015-12-30"), "2016 앞"),
    (lambda ln: cols(ln, date="2026-12-10"), "오늘 뒤"),
    (lambda ln: cols(ln, date="2021-5-27"), "날짜 모양"),
    (lambda ln: cols(ln, price_date="2021-05-27"), "두 날이 같음"),
    (lambda ln: cols(ln, price_date="2021-07-01"), "두 날이 31일 넘게 떨어짐"),
    (lambda ln: cols(ln, kind="bonus", price_date="2020-11-01"), "bonus 의 두 날이 160일 넘게 떨어짐"),
    (lambda ln: cols(ln, shares_after="175000000"), "주식 수가 3% 미만으로 바뀜"),
    (lambda ln: cols(ln, base="126500", kind="merge"), "기준가가 그대로 (merge)"),
    (lambda ln: cols(ln, base="126000", kind="split"), "기준가가 0.5% 미만으로 움직임 (split)"),
    (lambda ln: cols(ln, base="126500", kind="unclear"), "기준가가 그대로 (unclear)"),
    (lambda ln: cols(ln, base="126500", kind="bonus"), "기준가가 그대로 (bonus)"),
    (lambda ln: cols(ln, base="126500", shares_after="180000000"), "기준가가 그대로인데 주식 수가 늘어남 (spin)"),
    (lambda ln: cols(ln, close="126500.5"), "정수가 아님"),
    (lambda ln: cols(ln, base="0"), "0"),
    (lambda ln: cols(ln, base="nan"), "숫자가 아님"),
    (lambda ln: cols(ln, base=""), "빈 칸"),
    (lambda ln: ln + ",x", "칸이 열"),
    (lambda ln: ",".join(ln.split(",")[:8]), "칸이 여덟"),
    (lambda ln: cols(ln, rcept_no="2021031100076"), "접수번호 13자리"),
    (lambda ln: cols(ln, rcept_no="20261210000001"), "접수번호가 오늘 뒤"),
    (lambda ln: cols(ln, rcept_no="20211331000001"), "접수번호 날짜가 틀림"),
    (lambda ln: ln + "\n" + ln, "같은 줄 두 번"),
])
def test_the_loader_rejects_the_whole_file_on_one_bad_line(tmp_path, fn, why):
    p = tampered(tmp_path, fn)
    with pytest.raises(RuntimeError, match=r"seed\.csv \d+번째 줄: 0?03550,"):
        F.load_kr_hold_odd(p, today=TODAY)


def test_the_loader_rejects_a_wrong_header_and_a_missing_file(tmp_path):
    p = tmp_path / "seed.csv"
    p.write_text("\n".join(seed_rows()).replace(F.KR_HOLD_ODD_HEAD, "code,date,close,base") + "\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="머리줄"):
        F.load_kr_hold_odd(str(p), today=TODAY)
    p.write_text("# 머리말만\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="머리줄"):
        F.load_kr_hold_odd(str(p), today=TODAY)
    with pytest.raises(OSError):
        F.load_kr_hold_odd(str(tmp_path / "없음.csv"), today=TODAY)
    good = tampered(tmp_path, lambda ln: ln, "same.csv")                                            # 그대로 옮긴 사본은 받아요
    assert F.load_kr_hold_odd(good, today=TODAY) == SEED


def test_the_loader_takes_a_flat_spin_and_a_far_bonus_pair(tmp_path):
    """기준가가 그대로인 인적분할 (주식 수가 줄어요 · flat) 과 160일 안의 bonus 두 날 (주식배당: 배당락 → 새 주식 상장) 은 받아요 · bonus 의 빼는 날은
    기준가의 날."""
    p = tampered(tmp_path, lambda ln: cols(ln, base="126500"), "flat.csv")
    assert [c["base"] for c in F.load_kr_hold_odd(p, today=TODAY) if c["t"] == "003550"] == [126500]
    p = tampered(tmp_path, lambda ln: cols(ln, kind="bonus", price_date="2021-01-27"), "bonus.csv")
    c = [c for c in F.load_kr_hold_odd(p, today=TODAY) if c["t"] == "003550"][0]
    assert (c["d"], c["dp"], c["day"]) == ("2021-05-27", "2021-01-27", "2021-01-27")
    assert F.kr_hold_odd_day("2021-05-27", "2021-01-27", "spin") == "2021-05-27" and F.kr_hold_odd_day("2021-05-27", None, "bonus") == "2021-05-27"
    assert F.kr_hold_odd_keys(c) == ["2021-01-27"] and F.kr_hold_odd_keys(entry("000300", "2024-10-25", "2024-10-28")) == ["2024-10-25", "2024-10-28"]


# ── 3. 목록에 더하기 ────────────────────────────────────────────────────────────────────────────────────────────────

def test_only_stocks_in_todays_list_get_odd_entries_and_a_pair_uses_the_later_day():
    pair = [c for c in SEED if c["t"] == "000300"][0]
    assert (pair["d"], pair["dp"], pair["day"]) == ("2024-10-25", "2024-10-28", "2024-10-28")
    listed = {"003550": 1.0, "012450": 1.0, "000300": 1.0}
    hold, carried, n, gone = F.kr_hold_odd_add([], None, listed, [], [], SEED)
    assert hold == [["000300", "2024-10-28", "odd"], ["003550", "2021-05-27", "odd"], ["012450", "2024-09-27", "odd"]]
    assert carried is None and n == {"odd": 3, "unlisted": len(SEED) - 3} and gone == []                # 오늘 목록에 없는 종목은 수만


def test_an_entry_drops_only_on_its_own_days(monkeypatch, log):
    """같은 종목의 실린 줄 · nofile (기준가의 날 칸 포함) · 고정 표 · 주식 수가 바뀌지 않은 사건 (KR_HOLD_NO_EFFECT) 이 그 사건의 날 (주식 수의 날 · 기준가의
    날 · 빼는 날) 그대로일 때만 빠져요 (앱이 이미 그 줄로 주식 수를 바꾸거나 빼요 · 리뷰 2026-12-09 SHOULD 2 · near 아님). 하루라도 떨어진 것은 다른 사건일
    수 있어 남아요. 뺀 줄은 코드 · 날짜 · 까닭이 '!!' 줄로 남아요."""
    odd = [entry("000100", "2020-03-02"), entry("000200", "2020-03-02"), entry("000300", "2020-03-02", "2020-03-04"), entry("000400", "2020-03-02"),
           entry("126340", "2020-09-23"), entry("000500", "2020-03-02"), entry("000600", "2020-03-02"), entry("000700", "2020-03-02", "2020-03-04")]
    rows = [["000100", "2020-03-02", 0.5], ["000500", plus("2020-03-02", 1), 0.5], ["000600", plus("2020-03-02", -1), 0.5]]
    nofile = [["000200", "2019-01-01", 0.2, "nodoc", "2020-03-02"], ["000300", "2020-03-04", 0.2, "nodoc"], ["000700", plus("2020-03-04", 1), 0.2, "nodoc"]]
    monkeypatch.setitem(F.KR_SPLIT_OVERRIDES, ("000400", "2020-03-02"), 2.0)
    monkeypatch.setitem(F.KR_SPLIT_OVERRIDES, ("000500", plus("2020-03-02", 3)), 2.0)
    listed = {x["t"]: 1.0 for x in odd}
    hold, _c, cnt, gone = F.kr_hold_odd_add([], None, listed, rows, nofile, odd)
    assert hold == [["000500", "2020-03-02", "odd"], ["000600", "2020-03-02", "odd"], ["000700", "2020-03-04", "odd"]]
    assert cnt == {"row": 1, "nofile": 2, "fixed": 1, "noeffect": 1, "odd": 3}
    assert gone == ["000100 2020-03-02 (row)", "000200 2020-03-02 (nofile)", "000300 2020-03-04 (nofile)", "000400 2020-03-02 (fixed)",
                    "126340 2020-09-23 (noeffect)"]
    hold2, err = F.kr_hold_odd_step([], None, listed, rows, nofile, odd)
    assert hold2 == hold and err is False
    assert log.has("!! 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd) 중 뺀 줄 5", "000100 2020-03-02 (row)", "126340 2020-09-23 (noeffect)")
    assert log.has("· 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd · data/kr_hold_seed.csv) 8 중 3줄을 더했어요")


def test_the_orion_spin_off_stays_when_a_row_comes_days_later(log):
    """오리온홀딩스 001800 2017-07-07 (인적분할 + 분할 · 시드): 7일 뒤 같은 종목의 ×2 줄 (다른 사건) 이 실려도 odd 줄은 남아요 (예전 ± 10일 규칙이면 빠졌어요) ·
    그날 그대로의 줄이면 빠지고 이름이 남아요."""
    orion = [c for c in SEED if c["t"] == "001800"]
    assert [(c["d"], c["dp"], c["kind"]) for c in orion] == [("2017-07-07", None, "spin")]
    hold, _c, n, gone = F.kr_hold_odd_add([], None, {"001800": 1.0}, [["001800", "2017-07-14", 2.0]], [], orion)
    assert hold == [["001800", "2017-07-07", "odd"]] and n == {"odd": 1} and gone == []
    hold, _c, n, gone = F.kr_hold_odd_add([], None, {"001800": 1.0}, [["001800", "2017-07-07", 10.0]], [], orion)
    assert hold == [] and n == {"row": 1, "odd": 0} and gone == ["001800 2017-07-07 (row)"]
    _rows, info = F.kr_splits_fields(None, K.kr_rows("001800"), [], None, TODAY, seed=[], px_date=PX, bseed=[], oseed=orion)
    assert odd_of(info["hold"]) == [["001800", "2017-07-07", "odd"]]


def test_a_stock_dividend_drops_only_on_its_ex_day():
    """영풍 000670 주식배당 (배당락 2024-12-27 · 새 주식은 2025-04-25 ×10 분할과 같은 날 상장): odd 줄은 배당락 날 · 분할 줄 (2025-04-25) 로는 빠지지 않아요
    (그 줄은 배당 몫을 몰라요) · 배당락 날 그대로의 줄이면 빠져요."""
    yp = [c for c in SEED if c["t"] == "000670"]
    hold, _c, n, gone = F.kr_hold_odd_add([], None, {"000670": 1.0}, [["000670", "2025-04-25", 10.0]], [], yp)
    assert hold == [["000670", "2024-12-27", "odd"]] and gone == []
    hold, _c, n, gone = F.kr_hold_odd_add([], None, {"000670": 1.0}, [], [["000670", "2024-12-27", 1.03, "nodoc"]], yp)
    assert hold == [] and gone == ["000670 2024-12-27 (nofile)"]


# 아이윈 090150 (2026-12-14 · #256 리뷰가 찾음): 무상증자와 주식배당의 권리락 · 배당락이 같은 날 (2021-12-29). 출처 —
#   DART fricDecsn (주요사항보고서(무상증자결정) 20211217000406): 1주당 1주 · 증자 전 보통주 17,358,393 · 새 주식 16,677,159 (자기주식 681,234 빼고)
#     · 신주배정기준일 2022-01-01 · 상장 예정 2022-01-20
#   주식배당결정 20211206900457 ([기재정정] 20211224900781 · 자기주식 추가 매수로 배당주식총수 1,668,515 → 1,667,715): 1주당 0.1주 · 배당기준일 2021-12-31
#   거래소 '권배락(무상증자 및 배당)' 20211228900755
#   다음 일별 시세 (2026-12-14 에 받은 것): 2021-12-28 종가 10,200 · 2021-12-29 종가 5,500 · 전일 대비 +540 (기준가 4,960) · 상장주식수 2022-01-19
#     17,358,393 → 2022-01-20 34,035,552 (무상증자) · 2022-04-25 38,958,615 → 2022-04-26 40,626,330 (주식배당 1,667,715)
AIWIN = "090150,2022-01-20,2021-12-29,10200,4960,17358393,34035552,bonus,20211217000406"
AIWIN_ROWS = {dt.date(2021, 12, 28): {"tradePrice": 10200.0, "changePrice": 0.0, "listedSharesCount": 17358393, "accTradeVolume": 693835},
              dt.date(2021, 12, 29): {"tradePrice": 5500.0, "changePrice": 540.0, "listedSharesCount": 17358393, "accTradeVolume": 6597306},
              dt.date(2022, 1, 19): {"tradePrice": 3245.0, "changePrice": -110.0, "listedSharesCount": 17358393, "accTradeVolume": 416449},
              dt.date(2022, 1, 20): {"tradePrice": 3200.0, "changePrice": -45.0, "listedSharesCount": 34035552, "accTradeVolume": 1457108}}


def test_aiwin_shared_ex_day_is_one_bonus_line_with_the_filings_numbers():
    """아이윈: 같은 날의 무상증자 + 주식배당은 한 줄 (빼는 날이 하나 · 보유 종목 빼기 목록은 (코드, 날짜) 마다 한 줄) — date · 주식 수 · 접수번호는 무상증자의
    것, 기준가는 둘을 합친 몫. 줄의 숫자는 다음 시세 그대로 (도구의 두 날 확인) 이고 공시의 수와 맞아요: 늘어난 상장주식수 = 무상증자 새 주식 · KRX 기준가 =
    앞날 종가 × 증자 전 주식 수 ÷ (증자 전 + 무상증자 + 주식배당 새 주식) 의 호가 단위 (5원) 안. 12c 의 주식배당 시드에도 무상증자 시드에도 없어요."""
    assert AIWIN in seed_rows()
    c = {(x["t"], x["d"]): x for x in SEED}[("090150", "2022-01-20")]
    assert (c["dp"], c["day"], c["kind"], c["rc"]) == ("2021-12-29", "2021-12-29", "bonus", "20211217000406")
    assert F.kr_hold_odd_keys(c) == ["2021-12-29"] and [x["d"] for x in SEED if x["t"] == "090150"] == ["2022-01-20"]
    assert T.paired_ok(AIWIN_ROWS, c)
    assert not T.paired_ok(AIWIN_ROWS, {**c, "base": 4955}) and not T.paired_ok(AIWIN_ROWS, {**c, "sb": 40626330})
    assert c["sb"] - c["sa"] == 16677159                                                           # fricDecsn nstk_ostk_cnt
    assert abs(c["close"] * c["sa"] / (c["sa"] + 16677159 + 1667715) - c["base"]) < 5                # 4,959.1 → 4,960
    assert round(c["close"] / c["base"], 3) == 2.056                                               # 시장은 ×2.06 (자기주식은 받지 않아요)
    assert c["sa"] - 681234 == 16677159 and int(0.1 * (c["sa"] - 681234)) == 1667715                # 주주는 1주당 1 + 0.1 (×2.1): 줄의 증자 전 주식 수에서
    #   공시의 자기주식 681,234 를 뺀 수 = 무상증자 새 주식 (1주당 1주) · 그 0.1 의 끝수 버림 = 주식배당 새 주식 (정정 20211224900781 의 배당주식총수)
    assert not [x for x in F.load_kr_sdiv_seed() if x["t"] == "090150"]
    bseed, _bad = F.load_kr_bonus_seeds(F.KR_BONUS_SEED_PATHS + (F.KR_BONUS_SEED_SMALL_PATH,))
    assert not [x for x in bseed if x["t"] == "090150"]


def test_aiwin_entry_is_added_beside_todays_wait_and_stays_when_the_2026_merge_publishes(log):
    """아이윈의 줄 → 목록 [090150, 2021-12-29, odd] (빼는 날 = 권리락 · 배당락: 그 전에 산 보유 종목만 빠지고 그날 · 그 뒤에 산 것은 세어요). 오늘은
    2026-08-18 병합 (분할 시드 · DART 를 기다려요 · wait) 이 더 뒤의 날이라 그날까지 가진 것을 빼요 (2.0 은 산 것과 판 것을 예전 주식 수로 더해서, 그날까지 판 수가 산 수에 닿은 기록 — 다 팔았거나 ×2.1 뒤 반쯤 넘게 판 것 — 은 이 줄로만 빠져요) · 병합이 줄로 실려도 (wait 이 빠져요) 이 줄은 남아요
    (그 줄은 2021 의 몫을 몰라요 — 이 줄이 없으면 2021-12-29 전에 산 보유 종목이 실제의 절반쯤으로 줄도 없이 세어졌어요). 2021-12-29 그날의 줄 · nofile 이면
    빠지고 이름이 남아요."""
    aw = [x for x in SEED if x["t"] == "090150"]
    hold, _c, n, gone = F.kr_hold_odd_add([["090150", "2026-08-18", "wait"]], None, {"090150": 1.0}, [], [], aw)
    assert hold == [["090150", "2021-12-29", "odd"], ["090150", "2026-08-18", "wait"]] and n == {"odd": 1} and gone == []
    hold, _c, n, gone = F.kr_hold_odd_add([], None, {"090150": 1.0}, [["090150", "2026-08-18", 0.1]], [], aw)
    assert hold == [["090150", "2021-12-29", "odd"]] and gone == []
    for d in ("2022-01-20", "2022-04-26", "2021-12-28", "2021-12-30"):                               # 다른 날의 줄로는 빠지지 않아요
        assert F.kr_hold_odd_add([], None, {"090150": 1.0}, [["090150", d, 2.0]], [], aw)[0] == [["090150", "2021-12-29", "odd"]], d
    hold, _c, n, gone = F.kr_hold_odd_add([], None, {"090150": 1.0}, [["090150", "2021-12-29", 2.1]], [], aw)
    assert hold == [] and gone == ["090150 2021-12-29 (row)"]
    hold, _c, n, gone = F.kr_hold_odd_add([], None, {"090150": 1.0}, [], [["090150", "2021-12-29", 2.0, "nodoc"]], aw)
    assert hold == [] and gone == ["090150 2021-12-29 (nofile)"]
    _rows, info = F.kr_splits_fields(None, K.kr_rows("090150", "003550"), [], None, TODAY, seed=[], px_date=PX, bseed=[], oseed=SEED)
    assert odd_of(info["hold"]) == [["003550", "2021-05-27", "odd"], ["090150", "2021-12-29", "odd"]] and "holdErr" not in info


def test_hanwha_on_nofile_is_not_listed_twice():
    """한화 000880 2026-08-25 (인적분할 · 오늘 nofile 에 있어요): 규칙이 찾아도 (도구가 시드에 적어도) nofile 이 이겨요 — odd 줄이 생기지 않아요."""
    e = one("000880", "2026-08-25")
    c = {"t": "000880", "d": e["d"], "dp": None, "day": e["d"]}
    hold, _c, n, gone = F.kr_hold_odd_add([], None, {"000880": 1.0}, [], [["000880", "2026-08-25", 0.756, "nodoc"]], [c])
    assert hold == [] and n == {"nofile": 1, "odd": 0} and gone == ["000880 2026-08-25 (nofile)"]


def test_the_same_code_and_day_keeps_the_other_source_and_other_days_stay():
    """오늘 목록에 같은 (코드, 날짜) 가 다른 출처로 있으면 그 줄 그대로 (dup · 한 줄만) · 같은 종목의 다른 날 줄과는 견주지 않아요 (다른 사건일 수 있어요)."""
    base = [["003550", "2021-05-27", "manual"], ["012450", "2024-09-30", "wait"]]
    hold, _c, n, _g = F.kr_hold_odd_add(base, None, {"003550": 1.0, "012450": 1.0}, [], [], SEED)
    assert hold == [["003550", "2021-05-27", "manual"], ["012450", "2024-09-27", "odd"], ["012450", "2024-09-30", "wait"]]
    assert n["dup"] == 1 and n["odd"] == 1


def test_the_pipeline_adds_the_seed_entries_and_logs_the_count(log):
    """kr_splits_fields (oseed) · kr_splits_step (bonus · 시드를 스스로 읽어요 · main 그대로): LG · 한화에어로스페이스 · 한화3우B 의 odd 줄 · 사람이 확인한
    표 (manual) 는 그대로 · 시드를 주지 않은 부름 (시험의 예전 길) 은 odd 줄 없이."""
    kr = K.kr_rows("003550", "012450", "00088K", "005930")
    _rows, info = F.kr_splits_fields(None, kr, [], None, TODAY, seed=[], px_date=PX, bseed=[], oseed=SEED)
    assert odd_of(info["hold"]) == [["00088K", "2026-08-25", "odd"], ["003550", "2021-05-27", "odd"], ["012450", "2024-09-27", "odd"]]
    assert [x for x in info["hold"] if x[2] == "manual"] == sorted([t, d, "manual"] for t, d in F.KR_HOLD_MANUAL) and "holdErr" not in info
    assert log.has("· 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd · data/kr_hold_seed.csv) 170 중 3줄을 더했어요", "unlisted 167")
    _rows, info = F.kr_splits_fields(None, kr, [], None, TODAY, seed=[], px_date=PX, bseed=[])
    assert odd_of(info["hold"]) == []
    sp = {"splits": [], "splitsFrom": V.SPLITS_FROM}
    out = F.kr_splits_step(sp, None, kr, None, TODAY, [], px_date=PX, daum=lambda c, n: 1 / 0, bonus=True, bseed=[])
    assert odd_of(out["splitsKr"]["hold"]) == [["00088K", "2026-08-25", "odd"], ["003550", "2021-05-27", "odd"], ["012450", "2024-09-27", "odd"]]
    assert not out["splitsKr"].get("holdErr")


def test_the_published_entries_are_codes_dates_and_a_known_source():
    _rows, info = F.kr_splits_fields(None, K.kr_rows(*{c["t"] for c in SEED}), [], None, TODAY, seed=[], px_date=PX, bseed=[], oseed=SEED)
    odd = odd_of(info["hold"])
    assert len(odd) == len(SEED) and sorted(x[:2] for x in odd) == sorted([c["t"], c["day"]] for c in SEED)
    for x in info["hold"]:
        assert len(x) == 3 and F.kr_split_code(x[0]) and F._kr_day(x[1]) and x[2] in F.KR_HOLD_SRC, x
    assert V.kr_hold_list(info) == (info["hold"], 0, 0, None)


# ── 4. 시드를 읽지 못한 날 · 더하다 멈춘 날 ─────────────────────────────────────────────────────────────────────────────

PREV = {"splitsKr": {"hold": [["003550", "2021-05-27", "odd"], ["999990", "2020-01-02", "odd"], ["000100", "2026-01-05", "wait"],
                              ["000300", "2024-10-28", "odd"]]}}


def step(prev, kr, monkeypatch=None):
    sp = {"splits": [], "splitsFrom": V.SPLITS_FROM}
    return F.kr_splits_step(sp, prev, kr, None, TODAY, [], px_date=PX, daum=lambda c, n: 1 / 0, bonus=True, bseed=[])["splitsKr"]


def test_an_unreadable_seed_carries_the_last_odd_entries_and_sets_holderr(log, monkeypatch, tmp_path):
    """시드를 읽지 못한 날 (파일이 없음): 지난 발행본의 odd 줄을 이어요 (오늘 목록의 종목만 · 실린 줄 등은 빠져요) · holdErr (관문 경고) ·
    크게 (수와 함께). 지난 발행본의 다른 출처 줄은 오늘 만든 것 그대로. 틀린 줄 하나 (2026-12-31 · Jack 3a): 그 줄만 받지 않고 그 종목의 지난 발행본 odd
    줄을 이어요 (나머지 줄은 오늘 시드에서 · holdErr · 크게)."""
    monkeypatch.setattr(F, "KR_HOLD_ODD_PATH", str(tmp_path / "없음.csv"))
    sk = step(PREV, K.kr_rows("003550", "000300", "005930"))
    assert odd_of(sk["hold"]) == [["000300", "2024-10-28", "odd"], ["003550", "2021-05-27", "odd"]] and sk["holdErr"] is True
    assert log.has("!! 보유 종목 빼기 목록의 시드 (data/kr_hold_seed.csv", "FileNotFoundError", "지난 발행본의 odd 줄을 이어요")
    assert log.has("!! 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd) — 시드를 읽지 못했어요", "이어 2줄", "unlisted 1", "holdErr")
    log.lines.clear()
    monkeypatch.setattr(F, "KR_HOLD_ODD_PATH", tampered(tmp_path, lambda ln: cols(ln, kind="spinoff")))
    sk = step(PREV, K.kr_rows("003550", "012450"))
    # 2026-12-31 (Jack 3a, 그대로: "One bad row must reject that row only, not the whole file"): 틀린 줄 (003550) 만 받지 않아요 — 012450 의 줄은 오늘
    # 시드에서 (예전에는 파일 전체를 받지 않아 012450 은 오늘 줄이 없었어요) · 003550 은 지난 발행본에서 이어요 · holdErr (관문이 예전처럼 경고해요)
    assert odd_of(sk["hold"]) == [["003550", "2021-05-27", "odd"], ["012450", "2024-09-27", "odd"]] and sk["holdErr"] is True
    assert log.has("!! 보유 종목 빼기 목록: 어느 목록에도 없는 사건의 시드 (data/kr_hold_seed.csv) 의 틀린 줄 1", "그 줄만 받지 않았어요", "번째 줄 003550,",
                   "지난 발행본 odd 줄 1을 이어요", "holdErr")
    assert not log.has("RuntimeError")
    # 지난 발행본에 목록이 없으면 이을 것 없이 (그래도 holdErr · 크게) — 틀린 줄이 있는 날 (2026-12-31: 그 줄만) · 파일이 없는 날 모두
    log.lines.clear()
    sk = step(None, K.kr_rows("003550"))
    assert odd_of(sk["hold"]) == [] and sk["holdErr"] is True and log.has("!! 보유 종목 빼기 목록: 어느 목록에도 없는 사건의 시드", "틀린 줄 1",
                                                                         "지난 발행본 odd 줄 0을 이어요")
    log.lines.clear()
    monkeypatch.setattr(F, "KR_HOLD_ODD_PATH", str(tmp_path / "없음.csv"))
    sk = step(None, K.kr_rows("003550"))
    assert odd_of(sk["hold"]) == [] and sk["holdErr"] is True and log.has("!! 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd)", "이어 0줄")


def test_carried_entries_drop_only_on_their_own_day():
    """이은 odd 줄 (지난 발행본 · 날 하나만 알아요): 그 날 그대로의 실린 줄이면 빠지고 이름이 남아요 · 사흘 떨어진 줄로는 빠지지 않아요."""
    hold, carried, n, gone = F.kr_hold_odd_add([], PREV, {"003550": 1.0, "000300": 1.0}, [["003550", "2021-05-27", 0.9]], [], None)
    assert hold == [["000300", "2024-10-28", "odd"]] and carried and n == {"row": 1, "unlisted": 1, "odd": 1} and gone == ["003550 2021-05-27 (row)"]
    hold, carried, n, gone = F.kr_hold_odd_add([], PREV, {"003550": 1.0, "000300": 1.0}, [["003550", "2021-05-30", 0.9]], [], None)
    assert hold == [["000300", "2024-10-28", "odd"], ["003550", "2021-05-27", "odd"]] and n == {"unlisted": 1, "odd": 2} and gone == []


def test_a_carried_list_keeps_odd_entries_beside_other_sources_days_away(log):
    """목록을 오늘 만들지 못한 날 (kr_hold_carry): 지난 발행본의 odd 줄은 manual 처럼 그 날 그대로만 견줘요 — 사흘 떨어진 다른 출처 줄 (wait) 때문에 dup 으로
    빠지지 않고, 그 줄을 빼지도 않아요 (다른 사건일 수 있어요) · 같은 (코드, 날짜) 는 한 줄 (다른 출처가 남아요) · 그날 그대로의 실린 줄이면 빠지고 이름이
    남아요."""
    prev = {"splitsKr": {"hold": [["001800", "2017-07-07", "odd"], ["001800", "2017-07-10", "wait"], ["000300", "2024-10-28", "odd"],
                                  ["000300", "2024-10-28", "out"], ["003550", "2021-05-27", "odd"], ["000100", "2026-01-05", "wait"],
                                  ["000100", "2026-01-08", "out"]]}}
    hold = F.kr_hold_carry(prev, [["003550", "2021-05-27", 0.9]], [], "시험")
    got = without_manual(hold)
    assert ["001800", "2017-07-07", "odd"] in got and ["001800", "2017-07-10", "wait"] in got          # 둘 다 남아요
    assert ["000300", "2024-10-28", "out"] in got and ["000300", "2024-10-28", "odd"] not in got         # 같은 (코드, 날짜) 는 한 줄
    assert not [x for x in got if x[0] == "003550"]                                                      # 그날의 실린 줄 → 빠져요
    assert [x for x in got if x[0] == "000100"] == [["000100", "2026-01-05", "wait"]]                    # 다른 출처끼리는 예전처럼 (± 10일)
    assert log.has("!! 보유 종목 빼기 목록: 이은 odd 줄 중 뺀 줄 1", "003550 2021-05-27")
    assert log.has("!! 보유 종목 빼기 목록: 오늘 만들지 못해 지난 발행본의 줄을 이었어요 (시험")


def without_manual(hold):
    return [x for x in hold if x[2] != "manual"]


def test_a_stop_while_adding_carries_and_a_second_stop_adds_nothing(log, monkeypatch):
    real = F.kr_hold_odd_add
    calls = []

    def once(*a):
        calls.append(a[-1])
        if len(calls) == 1:
            raise KeyError("x")
        return real(*a)
    monkeypatch.setattr(F, "kr_hold_odd_add", once)
    hold, err = F.kr_hold_odd_step([["000100", "2026-01-05", "wait"]], PREV, {"003550": 1.0, "000100": 1.0}, [], [], SEED)
    assert err is True and calls[1] is None and hold == [["000100", "2026-01-05", "wait"], ["003550", "2021-05-27", "odd"]]
    assert log.has("!! 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd) — 시드의 줄을 더하다 멈췄어요 (KeyError", "이어 1줄")
    monkeypatch.setattr(F, "kr_hold_odd_add", lambda *a: 1 / 0)
    hold, err = F.kr_hold_odd_step([["000100", "2026-01-05", "wait"]], PREV, {"003550": 1.0}, [], [], SEED)
    assert err is True and hold == [["000100", "2026-01-05", "wait"]]
    assert log.has("!! 보유 종목 빼기 목록: 어느 목록에도 없는 사건 (odd)", "잇지 못했어요 (ZeroDivisionError)", "splitsKr.holdErr")
    # 파이프라인 전체: 멈춰도 오늘 목록은 싣고 holdErr
    _rows, info = F.kr_splits_fields(None, K.kr_rows("003550"), [], None, TODAY, seed=[], px_date=PX, bseed=[], oseed=SEED)
    assert info["holdErr"] is True and odd_of(info["hold"]) == []


def test_when_the_whole_step_stops_the_last_odd_entries_are_carried(log, monkeypatch):
    """한국 분할 단계 전체가 멈춘 날 (kr_splits_carry): 지난 발행본의 목록을 그대로 (odd 줄 포함) · holdErr."""
    seen = []

    def stop(*a, **k):
        seen.append(sorted(k))
        return 1 / 0
    monkeypatch.setattr(F, "_kr_splits_fields", stop)
    _rows, info = F.kr_splits_fields(PREV, K.kr_rows("003550"), [], None, TODAY, seed=[], px_date=PX, bseed=[], oseed=SEED)
    assert info["holdErr"] is True and ["003550", "2021-05-27", "odd"] in info["hold"] and ["000300", "2024-10-28", "odd"] in info["hold"]
    assert seen == [["oseed"]] and log.has("!! 한국 주식 분할: 확인하다 오류로 멈췄어요", "ZeroDivisionError")    # 시드 칸은 이름으로 (리뷰 NIT)


# ── 5. 관문의 이름 · 파일 설명 · 도구 ──────────────────────────────────────────────────────────────────────────────────

def test_the_gate_names_the_source_and_only_warns():
    """관문 줄 (경고만): odd 줄은 '목록 밖 사건 (시드)' 로 세요 · 필수 종목 (012450 한화에어로스페이스 2024-09-27 인적분할) 은 예전처럼 경고 줄에 이름이
    나와요 (그 전에 산 보유를 빼요 · 사람이 볼 일)."""
    assert V.KR_HOLD_SRC_KO["odd"] == "목록 밖 사건 (시드)" and set(F.KR_HOLD_SRC) == set(V.KR_HOLD_SRC_KO)
    cur, _p, _f = K.gate_pair()
    cur["data"]["splitsKr"]["hold"] = [["003550", "2021-05-27", "odd"]]
    rep = V.Report()
    V.check_kr_split_hold(rep, cur["data"])
    r = T196.row(rep, V.KR_HOLD_ROW)
    assert r[3] == "PASS" and "목록 밖 사건 (시드) 1" in r[1], r
    cur["data"]["splitsKr"]["hold"] = [["012450", "2024-09-27", "odd"]]
    rep = V.Report()
    V.check_kr_split_hold(rep, cur["data"])
    r = T196.row(rep, V.KR_HOLD_ROW)
    assert r[3] == "WARN" and "필수 종목 1: 012450" in r[1], r
    assert "012450" in V.KR_SPLIT_MUST and [c["d"] for c in SEED if c["t"] == "012450"] == ["2024-09-27"]


# ── 6. 관문의 holdErr 줄 (2026-12-09 리뷰 SHOULD 3) ────────────────────────────────────────────────────────────────────

def test_hold_err_has_its_own_warn_row_beside_the_must_have_warning():
    """012450 (필수 종목) 의 odd 줄 때문에 목록 줄은 매일 노래요 — holdErr 는 따로 줄이 있어 묻히지 않아요 (경고만). 목록 줄의 holdErr 글도 그대로."""
    cur, _p, _f = K.gate_pair()
    cur["data"]["splitsKr"]["hold"] = [["012450", "2024-09-27", "odd"]]
    rep = V.Report()
    V.check_kr_split_hold(rep, cur["data"])
    assert T196.row(rep, V.KR_HOLD_ROW)[3] == "WARN" and T196.row(rep, V.KR_HOLD_ERR_ROW)[3] == "PASS"
    assert "holdErr 없음" in T196.row(rep, V.KR_HOLD_ERR_ROW)[1]
    cur["data"]["splitsKr"]["holdErr"] = True
    rep = V.Report()
    V.check_kr_split_hold(rep, cur["data"])
    e, h = T196.row(rep, V.KR_HOLD_ERR_ROW), T196.row(rep, V.KR_HOLD_ROW)
    assert e[3] == "WARN" and "holdErr" in e[1] and h[3] == "WARN" and "holdErr" in h[1] and "필수 종목 1: 012450" in h[1]
    assert not rep.failed


@pytest.mark.parametrize("data", [
    None, [], "x", {}, {"splitsKr": None}, {"splitsKr": []}, {"splitsKr": {}}, {"splitsKr": {"holdErr": True}}, {"splitsKr": {"holdErr": "x"}},
    {"splitsKr": {"hold": "x", "holdErr": 1}}, {"splitsKr": {"hold": [None, 5], "holdErr": False}}, {"splitsKr": {"hold": [], "holdErr": None}},
    {"splitsKr": {"hold": [["012450", "2024-09-27", "odd"]], "holdErr": [1]}},
])
def test_the_hold_err_row_never_fails(data):
    rep = V.Report()
    V.check_kr_split_hold(rep, data)
    assert T196.row(rep, V.KR_HOLD_ERR_ROW)[3] in ("PASS", "WARN") and T196.row(rep, V.KR_HOLD_ROW)[3] in ("PASS", "WARN")
    assert not rep.failed and all(r[3] != "FAIL" for r in rep.rows), rep.rows


def test_the_hold_err_row_never_fails_even_when_it_stops(monkeypatch):
    class Odd(dict):
        def get(self, k, d=None):
            raise KeyError(k)
    rep = V.Report()
    V.check_kr_split_hold(rep, {"splitsKr": Odd(hold=[])})
    r = T196.row(rep, V.KR_HOLD_ERR_ROW)
    assert r[3] == "WARN" and "확인하다 멈췄어요" in r[1] and not rep.failed
    src = open(os.path.join(ROOT, "validate_data.py"), encoding="utf-8").read()
    body = src[src.index("def _check_kr_hold_err("):src.index("# ── v19.6b (Part B.1")]
    assert "rep.add(KR_HOLD_ERR_ROW, False" not in body and body.count("rep.add(KR_HOLD_ERR_ROW, True") == 3


def test_the_file_description_names_the_source():
    u = F.UNITS["splitsKr"]
    assert "odd 어느 목록에도 없어" in u and "data/kr_hold_seed.csv" in u
    assert not [p for p, v in V.text_values({"splitsKr": u}) if V.BAD_WORD.search(v)]
    assert "odd" in F.KR_HOLD_SRC and list(F.KR_HOLD_SRC).index("odd") == list(F.KR_HOLD_SRC).index("manual") + 1


def test_the_tool_writes_a_line_only_when_the_file_reads_back(tmp_path):
    p = tmp_path / "seed.csv"
    p.write_text("\n".join(seed_rows()) + "\n", encoding="utf-8")
    e = one("000880", "2026-08-25")
    ln = T.seed_line("000880", e, "spin", "20260514000430")
    assert ln == "000880,2026-08-25,,%d,%d,%d,%d,spin,20260514000430" % (e["close"], e["base"], e["sa"], e["sb"])
    assert T.write_seed(str(p), [ln], TODAY) == len(SEED) + 1
    back = F.load_kr_hold_odd(str(p), today=TODAY)
    assert [c["t"] for c in back].count("000880") == 1 and [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("#")] == \
        [ln for ln in seed_rows() if ln.startswith("#")]
    before = p.read_text(encoding="utf-8")
    with pytest.raises(RuntimeError):
        T.write_seed(str(p), [cols(ln, code="000990", base=str(int(e["close"])), kind="merge")], TODAY)   # 병합인데 기준가가 그대로 — 받지 않아요
    assert p.read_text(encoding="utf-8") == before and not os.path.exists(str(p) + ".tmp")


def test_the_tool_reads_accept_arguments():
    assert T.parse_accept(["003550:2021-05-27:spin:20210311000768", "000880:2026-08-25:unclear"]) == [
        ("003550", "2021-05-27", "spin", "20210311000768"), ("000880", "2026-08-25", "unclear", "")]
    for bad in ("003550:2021-05-27", "003550:2021-05-27:spinoff", "3550:2021-05-27:spin", "003550:2021-05-27:spin:123", "003550:어제:spin"):
        with pytest.raises(ValueError):
            T.parse_accept([bad])


def run_tool(tmp_path, capsys, data, *more):
    cache = tmp_path / "daum"
    cache.mkdir(exist_ok=True)
    for c, js in DAUM.items():
        with gzip.open(cache / f"{c}.json.gz", "wb") as f:
            f.write(json.dumps(js).encode("utf-8"))
    dp = tmp_path / "data.json"
    dp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    code = T.main(["--data", str(dp), "--cache", str(cache), *more])
    return code, capsys.readouterr().out


def test_the_tool_shows_only_new_candidates_without_the_network(tmp_path, capsys, monkeypatch):
    """받아 둔 다음 줄 (픽스처) 로만 (받지 않아요): 열 종목의 후보 10 이 모두 이미 목록에 있어 사람이 판정할 새 후보 0 (SK텔레콤 · 101140 은 사람이 확인한
    표 · 043220 · 한화 · 비나텍은 분할 시드 · 비나텍은 KR_HOLD_NO_EFFECT 도 · LG · 이지홀딩스는 이 시드 · 한솔 · 이루온 · 진흥기업은 판정 목록). 시드 줄을 다음
    시세로 다시 봐요 (LG · 이지홀딩스: 규칙이 다시 찾고 숫자가 같아요). 감사 다시 하기 (--ignore-seed: 이 시드와 판정 목록 · 발행본의 hold:odd 를 목록으로
    치지 않아요) 는 LG · 한솔 · 이지홀딩스 · 진흥기업이 새 후보 · --all 은 규칙 밖의 이루온도."""
    monkeypatch.setattr(F, "_fetch_daum_days", lambda *a: pytest.fail("네트워크"))
    data = {"asOf": "2026-12-09", "pxDate": PX, "stocks": [{"t": c, "nk": c, "cls": "kr"} for c in DAUM], "splitsKr": {}}
    code, out = run_tool(tmp_path, capsys, data)
    assert code == 0, out
    assert "· 후보 10 (종목 10 · 같은 날 6 · 두 날 1 · 기준가를 숨긴 날 1) · 규칙을 지남 (거래정지 · 코넥스 이전상장 아님) 8 · 이미 목록에 있음 10 " \
        "(출처별: judgedNo 3 · manual 2 · noEffect 1 · oddSeed 2 · splitSeed 3)" in out, out
    assert "· 사람이 판정할 새 후보 (어느 목록에도 없고 규칙을 지남) 0" in out
    assert "!! 다음 줄이 시작일 2016-01-01 뒤에야 시작하는 종목 10" in out                                # 픽스처는 사건 앞뒤만
    assert "시드 170줄을 다음 시세로 다시 봤어요 (규칙이 짝짓지 못하는 bonus 0줄은 두 날의 줄을 그대로 봤어요): 규칙이 다시 찾지 못함 0 · 숫자가 다름 0 · " \
        "오늘 다음에서 읽지 않은 종목 135" in out, out
    # 발행본의 hold 중 odd 는 감사 다시 하기에서 · dq · reset 은 늘 목록으로 치지 않아요
    data["splitsKr"] = {"hold": [["003550", "2021-05-27", "odd"], ["004150", "2020-05-22", "dq"], ["035810", "2020-06-05", "reset"]]}
    code, out = run_tool(tmp_path, capsys, data, "--ignore-seed", "--all")
    assert code == 0, out
    new = out.split("새 후보 (어느 목록에도 없고 규칙을 지남) ")[1].split("\n· 규칙 밖")[0]
    assert new.startswith("4:") and all(t in new for t in ("003550", "004150", "035810", "002780")) and "LG" not in new, new
    rest = out.split("어느 목록에도 없는 후보 ")[1]
    assert rest.startswith("1:") and "065440" in rest and "거래정지 0줄" in rest, rest
    code, out = run_tool(tmp_path, capsys, data)                                                    # 감사가 아니면 hold:odd 는 목록이에요
    assert code == 0 and "hold 1" in out and "새 후보 (어느 목록에도 없고 규칙을 지남) 0" in out, out


def test_the_tool_known_lists_skip_passing_hold_sources():
    data = {"splitsKr": {"hold": [["003550", "2021-05-27", "odd"], ["004150", "2020-05-22", "dq"], ["036630", "2023-09-08", "reset"],
                                  ["000100", "2026-01-05", "wait"], ["bad"], None]}}
    k = T.known_lists(data)
    assert T.match(k, "003550", ["2021-05-27"]) == ["hold:odd"] and T.match(k, "000100", ["2026-01-05"]) == ["hold:wait"]
    assert T.match(k, "004150", ["2020-05-22"]) == [] and T.match(k, "036630", ["2023-09-08"]) == []
    assert T.match(T.known_lists(data, ignore_seed=True), "003550", ["2021-05-27"]) == [] and T.HOLD_PASSING == ("dq", "reset")


def test_the_tool_refuses_a_cache_inside_the_repo(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(F, "_fetch_daum_days", lambda *a: pytest.fail("네트워크"))
    dp = tmp_path / "data.json"
    dp.write_text(json.dumps({"asOf": "2026-12-09", "pxDate": PX, "stocks": []}), encoding="utf-8")
    for inside in (os.path.join(ROOT, "tools", "daum_cache_test"), ROOT, os.path.join(ROOT, "tests", "..", "x")):           # 받기 전에 멈춰요
        assert T.main(["--data", str(dp), "--cache", inside]) == 1
        assert "!! --cache 는 저장소 밖 폴더여야 해요" in capsys.readouterr().out
        assert not os.path.exists(os.path.join(ROOT, "tools", "daum_cache_test")) and not os.path.exists(os.path.join(ROOT, "x"))


def test_the_tool_checks_a_hand_paired_bonus_line_on_both_days():
    """규칙이 짝짓지 못하는 bonus 줄 (주식배당: 배당락 → 몇 달 뒤 새 주식 상장): 두 날의 다음 줄과 숫자가 같으면 맞아요 (도구가 '다시 찾지 못함' 으로 세지
    않아요) · 하나라도 다르면 아니에요."""
    rows = {dt.date(2024, 12, 26): {"tradePrice": 414000, "listedSharesCount": 1842040, "prevClosingPrice": 410000, "accTradeVolume": 5},
            dt.date(2024, 12, 27): {"tradePrice": 405000, "listedSharesCount": 1842040, "prevClosingPrice": 401000, "accTradeVolume": 5},
            dt.date(2025, 4, 24): {"tradePrice": 367500, "listedSharesCount": 1842040, "prevClosingPrice": 367000, "accTradeVolume": 5},
            dt.date(2025, 4, 25): {"tradePrice": 37000, "listedSharesCount": 19108450, "prevClosingPrice": 36750, "accTradeVolume": 5}}
    c = [c for c in SEED if c["t"] == "000670"][0]
    assert T.paired_ok(rows, c)
    assert not T.paired_ok(rows, {**c, "base": 400000}) and not T.paired_ok(rows, {**c, "sb": 19108451}) and not T.paired_ok(rows, {**c, "dp": "2024-12-26"})


def test_the_tool_writes_only_todays_unlisted_candidates(tmp_path, capsys, monkeypatch):
    """--accept: 오늘 찾은 후보 (주식 수가 바뀐 날) 이고 어느 목록에도 없을 때만 · 하나라도 틀리면 아무것도 쓰지 않아요 · 이미 시드에 있는 사건을 감사 다시
    하기로 또 적으면 다시 읽기가 받지 않아 쓰지 않아요 (종료 코드 2). 시드에서 LG 줄을 뺀 사본에 다시 적으면 그 줄과 똑같아요."""
    monkeypatch.setattr(F, "_fetch_daum_days", lambda *a: pytest.fail("네트워크"))
    seed = tmp_path / "seed.csv"
    seed.write_text("\n".join(ln for ln in seed_rows() if ln != LG) + "\n", encoding="utf-8")
    data = {"asOf": "2026-12-09", "pxDate": PX, "stocks": [{"t": c, "nk": c, "cls": "kr"} for c in DAUM], "splitsKr": {}}
    before = seed.read_text(encoding="utf-8")
    code, out = run_tool(tmp_path, capsys, data, "--seed", str(seed), "--accept", "017670:2021-11-29:spin", "003550:2021-05-28:spin")
    assert code == 2 and "017670 2021-11-29 (이미 목록에 있어요: manual)" in out and "003550 2021-05-28 (오늘 찾은 후보가 아니에요" in out, out
    assert seed.read_text(encoding="utf-8") == before
    code, out = run_tool(tmp_path, capsys, data, "--seed", str(seed), "--accept", "003550:2021-05-27:spin:20210311000768")
    assert code == 0 and "· 시드에 1줄을 더했어요" in out, out
    assert seed.read_text(encoding="utf-8").splitlines() == seed_rows() and F.load_kr_hold_odd(str(seed), today=TODAY) == SEED
    code, out = run_tool(tmp_path, capsys, data, "--seed", str(seed), "--ignore-seed", "--accept", "003550:2021-05-27:spin")
    assert code == 2 and "!! 시드에 적지 않았어요" in out and seed.read_text(encoding="utf-8").splitlines() == seed_rows()
    assert T.main(["--data", str(tmp_path / "data.json"), "--cache", str(tmp_path / "daum"), "--accept", "003550:2021-05-27"]) == 1


def test_an_unreadable_split_seed_keeps_todays_odd_entries_beside_the_carried_split_entries(monkeypatch, tmp_path):
    """#230 (분할 시드를 읽지 못한 날 지난 발행본의 분할 쪽 줄을 이어요) 와 이 PR 이 함께 도는 길 (main 을 합친 뒤 · 2026-12-09): 분할 시드가 깨진 날에도
    odd 시드는 따로 읽혀 오늘의 odd 줄이 그대로 실리고, 이은 분할 쪽 줄 (wait · late) 도 그대로예요 · holdErr · odd 줄은 분할 시드를 읽은 날과 같아요.
    test_kr_split_seed_carry.py 는 odd 시드 없이 (oseed=[]) 분할 시드만 봐요."""
    import test_kr_split_seed_carry as SC
    codes = SC.CODES
    want_odd = sorted([c["t"], c["day"], "odd"] for c in SEED if c["t"] in codes)
    assert want_odd == [["000300", "2024-10-28", "odd"]], want_odd

    def step(prev, today, px):
        sp = {"splits": [], "splitsFrom": V.SPLITS_FROM}
        return F.kr_splits_step(sp, prev, SC.kr_of(*codes), None, today, [], px_date=px, daum=lambda *a, **k: 1 / 0, bonus=True, bseed=[])

    good = F.KR_SPLIT_SEED_PATH
    day1 = step({"pxDate": "2026-12-07", "splits": [], "stocks": SC.kr_of(*codes), "splitsKr": {"hold": []}}, dt.date(2026, 12, 8), "2026-12-07")
    h1 = day1["splitsKr"]["hold"]
    assert odd_of(h1) == want_odd and "holdErr" not in day1["splitsKr"]
    split_side = [x for x in h1 if x[2] in F.KR_HOLD_SEED]
    assert len(split_side) == 8, split_side
    lines = open(good, encoding="utf-8").read().splitlines()                # 분할 시드의 한 줄 (000440) 배율만 틀리게 — 파일 전체를 받지 않아요
    i = next(i for i, ln in enumerate(lines) if ln.startswith("000440,"))
    parts = lines[i].split(",")
    parts[2] = "7/3"
    lines[i] = ",".join(parts)
    bad = tmp_path / "kr_splits_seed.csv"
    bad.write_text("\n".join(lines) + "\n", encoding="utf-8")
    monkeypatch.setattr(F, "KR_SPLIT_SEED_PATH", str(bad))
    day2 = step(SC.prev_of(day1, "2026-12-07"), TODAY, PX)
    sk = day2["splitsKr"]
    assert sk["seedErr"] is True and sk["holdErr"] is True
    assert odd_of(sk["hold"]) == want_odd
    assert [x for x in sk["hold"] if x[2] in F.KR_HOLD_SEED] == split_side
    assert sk["hold"] == h1


# ── 7. 코넥스 → 코스닥 이전상장 일곱 (wait · out 으로 남았던 것 · KR_HOLD_NO_EFFECT · Jack 2026-12-13 답: 12-10 질문 13 yes) ─────────────────

KONEX7 = {("063760", "2017-04-06"): 800000, ("123010", "2016-07-20"): 700000, ("186230", "2019-08-07"): 700000, ("197140", "2018-09-07"): 360000,
          ("225220", "2020-07-24"): 800000, ("277880", "2020-07-22"): 1385000, ("393210", "2023-04-27"): 860000}


def test_the_seven_konex_moves_waiting_for_dart_leave_the_list(log):
    """분할 시드 후보로 DART 확인을 기다리던 (wait) 코넥스 → 코스닥 이전상장 일곱: 공모 신주는 새 투자자의 것이라 주주의 주식 수는 그대로예요 (DART
    유상증자결정 [기재정정] · 증권발행실적보고서 · 코넥스 상장폐지결정). 표의 주식 수는 분할 시드의 줄과 같고 공모 수가 늘어난 주식의 90% 넘게 · 그 이하.
    목록에서 빠져요 (noeffect) · 같은 종목의 다른 날 wait 줄 (123010 의 셋) 은 남아요."""
    seed = {(c["t"], c["d"]): c for c in F.load_kr_split_seed()}
    for k, n in KONEX7.items():
        sa, sb, n2, why = F.KR_HOLD_NO_EFFECT[k]
        assert (seed[k]["sa"], seed[k]["sb"]) == (sa, sb) and n2 == n and F.kr_hold_no_effect_ok(sa, sb, n), k
        assert "코넥스 → 코스닥 이전상장" in why and "유상증자결정 [기재정정]" in why and "증권발행실적보고서" in why and "상장폐지결정" in why, k
    assert set(KONEX7) <= F.kr_hold_no_effect()[0]
    # 2026-12-14 (리뷰): KR_HOLD_NO_EFFECT 는 보유 종목 빼기 목록만 고쳐요. 시드의 줄이 깨끗한 배율이면 DART 의 nodoc 판정이 그 사건을 nofile 에 넣어
    # 2.0 이 다시 빼니, 그런 줄 (197140 2018-09-07 · 9/8) 은 SPLIT_OVERRIDES 의 None 줄도 있어야 해요 — 표의 모든 줄
    for k in F.KR_HOLD_NO_EFFECT:
        assert F.kr_split_market_whole(seed.get(k)) is None or (k in F.SPLIT_OVERRIDES and F.SPLIT_OVERRIDES[k][0] is None), k
    cands = [seed[k] for k in KONEX7] + [c for c in seed.values() if c["t"] == "123010" and c["d"] != "2016-07-20"]
    _rows, info = F.kr_splits_fields(None, K.kr_rows(*{t for t, _ in KONEX7}), [], None, TODAY, seed=cands, px_date=PX, bseed=[])
    left = [x for x in info["hold"] if x[2] == "wait"]
    assert not [x for x in left if (x[0], x[1]) in KONEX7] and [x[0] for x in left] == ["123010"] * (len(cands) - 7)
    # 여섯은 이 표로 (noeffect) · 197140 은 SPLIT_OVERRIDES 의 None 줄이라 후보에서 먼저 빠져요 (2026-12-14 리뷰 · 위 확인)
    assert log.has("보유 종목 빼기 목록", "noeffect 6") and (KONEX7.keys() - F.SPLIT_OVERRIDES.keys()) == KONEX7.keys() - {("197140", "2018-09-07")}
