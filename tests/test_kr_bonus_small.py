# -*- coding: utf-8 -*-
"""작은 무상증자 (회사 배율 10% 이하) — DART 무상증자 공시가 있는 것만 정확한 줄로 (2026-12-13 Jack 답 12b · 새 시험 파일).

Jack 의 답 12b (그대로): "yes, including the daily run" — 물은 것: "Small 무상증자 (10% or less): may DART-confirmed ones become exact rows, so those
holdings are converted? That means lowering the 10% line in three places (the record loader, DART's three checks and the publish check's receipt rule),
only for events with a 무상증자 filing on DART, and changing two tests that pin it. 113 events; DART confirms 104 today. It would cover the daily run too,
so new ones like 셀트리온 2025 convert as they happen."

예전에는 권리락 기준가의 비 · 상장일 주식 수의 비 · 공시의 회사 배율 m 이 모두 10% (SHARE_SAME) 넘게 움직여야 무상증자로 봤어요. 이제 그 사건의 DART
무상증자 결정 접수번호 (sm) 가 있는 후보만 1.5% (KR_BONUS_SMALL_MOVE) 예요. 공시가 없는 사건은 어디서나 예전 10% 그대로예요.
- 1. 선: 새 선과 예전 선의 수 · 시세 규칙은 sm 이 있을 때만 1.5% · 접수번호의 날짜가 그 사건 앞뒤
- 2. 기록: 작은 무상증자 시드 (data/kr_bonus_seed_small.csv · 108줄 · 40종목) · 틀린 줄은 그 파일만 빼요 · 이어 둔 후보 (pend) 의 열째 칸
- 3. DART 의 세 확인 (m 이 1.5% 넘게) · 관문의 영수증 규칙 (접수번호가 DART 접수번호일 때만 1.5% · 파이프라인과 같은 판정)
- 4. 보유 종목 빼기 목록: 작은 사건은 기다리는 동안도 · 자기주식 몫 5% 넘어 사람이 볼 것이어도 넣지 않아요 (Jack 답 12a "no" · 2026-12-14) · 큰 사건은
  예전 그대로 (bwait · bheld — Jack 12-03)
- 5. 매일 실행: 공시 목록에서 새 작은 무상증자를 찾고 (kr_bonus_scan) · 상장일이 지나면 다음 일별 시세로 후보로 (kr_bonus_small_cands) · 셀트리온 2025 를
  두 실행으로 (찾기 → 줄) · 관문은 찾기가 멈추면 경고만
픽스처: tests/fixtures/kr_bonus_small (2026-12-13 에 받은 진짜 DART 응답 · 키 없음: 셀트리온 068270 · 유한양행 000100 의 B001 목록과 무상증자 결정 ·
다음 일별 시세 068270 2025-03 ~ 08 · 000100 2023-10 ~ 2024-02).
"""
import collections
import datetime as dt
import json
import os
import random
import shutil
import sys
import threading
from decimal import Decimal

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import test_kr_splits as K  # noqa: E402  (Log · kr_rows)
import test_kr_bonus_on as ON  # noqa: E402  (node: 2.0 의 모듈을 Node 로)
import test_kr_bonus_seed_2016 as S16  # noqa: E402  (큰 'tau' 060250 의 진짜 DART 응답 · OldDart)

FIX = os.path.join(ROOT, "tests", "fixtures", "kr_bonus_small")
SMALL = F.load_kr_bonus_seed(F.KR_BONUS_SEED_SMALL_PATH)
N_SMALL, CODES_SMALL = 108, 40           # 2026-12-13 에 읽은 줄 · 종목 수 (아래 2 가 고정해요)
CEL, CEL_CORP, CEL_RC = ("068270", "2025-06-09"), "00413046", "20250528000411"       # 셀트리온 2025 (×1.04 · m 1.03819 · 자기주식 몫 4.5%)
YH, YH_CORP, YH_RC = ("000100", "2023-12-27"), "00145109", "20231124000264"          # 유한양행 2023 (×1.05 · m 1.04659 · 자기주식 몫 6.8% → 사람에게)
CMAP = {"068270": CEL_CORP, "000100": YH_CORP}
TODAY = dt.date(2026, 12, 13)


def fx(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return json.load(f)


def daum(code):
    return fx(f"daum_{code}.json")


def seq_of(code):
    """다음 일별 시세 픽스처 → [(날짜, 종가, KRX 기준가, 상장주식수)] (kr_bonus_small_cands 와 같은 모양)."""
    rows = F.daum_rows_by_day(daum(code))
    return [(d.isoformat(), F._fin(rows[d].get("tradePrice")), F.daum_base(rows[d]), F._fin(rows[d].get("listedSharesCount"))) for d in sorted(rows)]


def seed_of(key):
    xs = [c for c in SMALL if (c["t"], c["d"]) == key]
    assert len(xs) == 1, key
    return dict(xs[0])


@pytest.fixture
def log(monkeypatch):
    return K.Log(monkeypatch)


def dec_row(rc, corp, x, n, b, dr, dl, pre="", pref=False):
    """fricDecsn (pre "") · pifricDecsn (pre "fric_") 의 한 줄 — 보통주 (pref 면 기타주식 칸도)."""
    k = lambda s: pre + s       # noqa: E731
    dd = lambda d: f"{d[:4]}년 {d[5:7]}월 {d[8:]}일"     # noqa: E731
    row = {"rcept_no": rc, "corp_code": corp, k("nstk_ascnt_ps_ostk"): f"{x}", k("nstk_ostk_cnt"): f"{n:,.0f}", k("bfic_tisstk_ostk"): f"{b:,.0f}",
           k("nstk_ascnt_ps_estk"): "-", k("nstk_estk_cnt"): "-", k("bfic_tisstk_estk"): "-", k("nstk_asstd"): dd(dr), k("nstk_lstprd"): dd(dl)}
    if pref:
        row.update({k("nstk_ascnt_ps_estk"): f"{x}", k("nstk_estk_cnt"): f"{n / 10:,.0f}", k("bfic_tisstk_estk"): f"{b / 10:,.0f}"})
    return row


class Dart:
    """DartClient 처럼 (get · status · mode · started_empty · no_call · fatal · down · meta). 회사별 B001 목록 · 결정 (corp {기업코드: {끝점: 응답}} ·
    진짜 픽스처) 과 모든 회사의 B001 목록 (기업코드 없이 · 날짜 창 · 100건씩 쪽 · 최신 먼저) · 결정 (decs {접수번호: (끝점, 줄)} · 접수일 창) 을 줘요.
    fail(끝점, 인자) 가 참이면 연결 실패 (None)."""

    def __init__(self, corp=None, filings=(), decs=None, fail=None):
        self.corp, self.filings, self.decs, self.fail = dict(corp or {}), list(filings), dict(decs or {}), fail
        self.status, self.entries, self.lock = collections.Counter(), {}, threading.Lock()
        self.mode, self.started_empty, self.no_call, self.fatal, self.down = "cache", False, None, None, None
        self.meta = {"corpMap": dict(CMAP)}
        self.calls = []

    def _ret(self, j):
        if j is None:
            self.status["013"] += 1
            return {"status": "013", "message": "조회된 데이타가 없습니다."}
        self.status[str(j.get("status"))] += 1
        return j

    def get(self, ep, params):
        self.calls.append((ep, dict(params)))
        if self.fail and self.fail(ep, params):
            self.status["예외"] += 1
            return None
        corp = params.get("corp_code")
        if corp in self.corp:
            return self._ret(self.corp[corp].get(ep))
        if ep == "list.json":
            rows = sorted((f for f in self.filings if params["bgn_de"] <= f["rcept_no"][:8] <= params["end_de"]), key=lambda f: f["rcept_no"], reverse=True)
            size, page = int(params["page_count"]), int(params["page_no"])
            if not rows:
                return self._ret(None)
            return self._ret({"status": "000", "total_count": len(rows), "page_no": page, "list": rows[(page - 1) * size:page * size]})
        rows = [r for rc, (e, r) in self.decs.items() if e == ep and r["corp_code"] == corp and params["bgn_de"] <= rc[:8] <= params["end_de"]]
        return self._ret({"status": "000", "list": rows} if rows else None)


def real_corp(*codes):
    return {CMAP[t]: {"list.json": fx(f"{t}_list.json"), "fricDecsn.json": fx(f"{t}_fricDecsn.json")} for t in codes}


def filing(rc, corp, nm, rm=""):
    return {"rcept_no": rc, "corp_code": corp, "corp_name": corp, "report_nm": nm, "rm": rm}


# ── 1. 선 ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_new_small_line_and_the_old_ten_percent_line_are_both_pinned():
    """새 선 1.5% (파이프라인 = 관문) · 예전 10% 는 그대로 (공시가 없는 사건 · 시세만 보는 규칙) · 공시 찾기의 상한은 무상증자 한도 안 · 오래된 읽은 끝의
    날수는 파이프라인 = 관문."""
    assert F.KR_BONUS_SMALL_MOVE == V.KR_BONUS_RC_SMALL_MOVE == 0.015
    assert F.SHARE_SAME == V.KR_BONUS_RC_MOVE == 0.10
    assert F.KR_BONUS_SCAN_STALE == V.KR_BONUS_SMALL_STALE == 7
    assert 0 < F.KR_BONUS_SCAN_MAX <= F.KR_BONUS_DART_PER_RUN and F.KR_BONUS_SMALL_TOP > F.SHARE_SAME


def test_the_market_rule_takes_the_small_line_only_with_a_filing():
    """시세 규칙 (kr_bonus_market · _kr_bonus_cand): sm 없이는 예전 10% · sm (그 사건의 DART 무상증자 결정 접수번호 · 날짜가 권리락 200일 앞 ~ 상장 30일
    뒤) 이 있으면 1.5%. 1.5% 이하는 sm 이 있어도 아니에요 · 두 비가 ± 2% 밖이면 아니에요."""
    assert F.kr_bonus_market(1040, 1000, 100, 104) is None
    assert F.kr_bonus_market(1040, 1000, 100, 104, move=F.KR_BONUS_SMALL_MOVE) is not None
    assert F.kr_bonus_market(1014, 1000, 100, 101.4, move=F.KR_BONUS_SMALL_MOVE) is None
    assert F.kr_bonus_market(1040, 1000, 100, 107, move=F.KR_BONUS_SMALL_MOVE) is None
    s = seed_of(CEL)
    args = ("068270", s["d"], s["close"], s["base"], s["dl"], s["sa"], s["sb"], s["n1"], s["n2"], "krx")
    assert F._kr_bonus_cand(*args) is None                                       # 예전 선 (×1.038)
    c = F._kr_bonus_cand(*args, sm=CEL_RC)
    assert c is not None and c["sm"] == CEL_RC and 1.03 < c["r"] < 1.05
    for bad in ("-", "", "2025052800041", "２０２５０５２８０００４１１", "20250231000001", "20241120000001", "20250825000001", 20250528000411):
        assert F._kr_bonus_cand(*args, sm=bad) is None, bad
    assert F.kr_bonus_sm_ok("20241121000001", s["d"], s["dl"]) and F.kr_bonus_sm_ok("20250824999999", s["d"], s["dl"])   # 200일 앞 · 30일 뒤까지
    assert not F.kr_bonus_is_small(dict(c, sm=None)) and F.kr_bonus_is_small(c)


def test_the_ex_day_comes_from_the_filings_record_date():
    """kr_bonus_small_day: 신주배정기준일 dr → n1 (dr 이거나 그 앞 마지막 거래일) 의 앞 거래일 = 권리락 날. n2 (n1 다음 거래일) 가 있어야 해요 — 세 확인의
    n1 ≤ dr < n2 와 같아요 (유한양행 2023: 기준일 2024-01-01 휴장 → n1 2023-12-28 · 권리락 12-27)."""
    cal = ["2023-12-26", "2023-12-27", "2023-12-28", "2024-01-02", "2024-01-03"]
    assert F.kr_bonus_small_day(cal, "2024-01-01") == "2023-12-27"
    assert F.kr_bonus_small_day(cal, "2023-12-28") == "2023-12-27"
    assert F.kr_bonus_small_day(cal, "2024-01-02") == "2023-12-28"
    assert F.kr_bonus_small_day(cal, "2024-01-03") is None                    # n2 가 아직 없어요
    assert F.kr_bonus_small_day(cal, "2023-12-26") is None and F.kr_bonus_small_day(cal, "2023-12-01") is None
    assert F.kr_bonus_small_day(cal, "x") is None and F.kr_bonus_small_day([], "2024-01-01") is None
    n1, n2 = F._kr_next2(cal, "2023-12-27")
    assert n1 <= "2024-01-01" < n2


def test_celltrion_and_yuhan_are_built_from_daum_rows_exactly_like_their_seed_lines():
    """매일 실행의 길 (kr_bonus_small_at · 공시의 두 날 · 다음 일별 시세) 이 시드 줄과 같은 후보를 만들어요. sm 없이는 (예전 10%) 후보가 아니에요."""
    for key, rc, dr, dl in ((CEL, CEL_RC, "2025-06-10", "2025-07-25"), (YH, YH_RC, "2024-01-01", "2024-01-19")):
        s = seq_of(key[0])
        cal = [x[0] for x in s]
        a = F.kr_bonus_small_day(cal, dr)
        assert a == key[1]
        c = F.kr_bonus_small_at(key[0], s, a, dl, rc, "daum", cal=cal)
        want = seed_of(key)
        assert {k: c[k] for k in ("d", "dl", "close", "base", "sa", "sb", "n1", "n2", "sm")} == {k: want[k] for k in ("d", "dl", "close", "base", "sa", "sb", "n1", "n2", "sm")}
        assert c["src"] == "daum" and F.kr_bonus_is_small(c)
        assert F.kr_bonus_small_at(key[0], s, a, dl, None, "daum", cal=cal) is None
        assert F.kr_bonus_small_at(key[0], [x for x in s if x[0] != dl], a, dl, rc, "daum") is None      # 상장일 줄이 없으면 아니에요


# ── 2. 기록 ───────────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_small_seed_loads_every_line_and_does_not_overlap_the_other_seeds():
    """data/kr_bonus_seed_small.csv: 108줄 · 40종목 · 모두 sm (그 사건 앞뒤의 접수번호) · 1.5% 시세 규칙 · 앞 두 시드와 겹치지 않아요 (겹치면 매일 실행이
    그 파일을 통째로 받지 않아요). 셋을 함께 읽으면 108줄이 sf 2 · sm 으로."""
    assert len(SMALL) == N_SMALL and len({c["t"] for c in SMALL}) == CODES_SMALL
    assert all(c["src"] == "seed" and F.kr_bonus_sm_ok(c["sm"], c["d"], c["dl"]) for c in SMALL)
    assert all(F.kr_bonus_market(c["close"], c["base"], c["sa"], c["sb"], move=F.KR_BONUS_SMALL_MOVE) for c in SMALL)
    assert sum(1 for c in SMALL if F.kr_bonus_is_small(c)) >= N_SMALL - 5           # 거의 모두 예전 10% 규칙 밖 (그래서 줄이 없었어요)
    big, bad = F.load_kr_bonus_seeds(F.KR_BONUS_SEED_PATHS)
    assert bad == [] and not ({(c["t"], c["d"]) for c in big} & {(c["t"], c["d"]) for c in SMALL})
    every, bad = F.load_kr_bonus_seeds(F.KR_BONUS_SEED_PATHS + (F.KR_BONUS_SEED_SMALL_PATH,))
    assert bad == [] and [c for c in every if c.get("sm")] == [dict(c, sf=2) for c in SMALL]


def test_one_bad_small_seed_line_refuses_the_file(tmp_path):
    """한 줄이라도 틀리면 RuntimeError (매일 실행은 그 파일만 빼고 크게 · holdErr): 칸이 아홉 · 빈 접수번호 · 그 사건 앞뒤가 아닌 접수번호. 예전 머리줄 (아홉
    칸) 에 작은 사건을 넣으면 예전 10% 라 틀린 줄이에요."""
    lines = [ln for ln in open(F.KR_BONUS_SEED_SMALL_PATH, encoding="utf-8").read().splitlines() if ln.strip() and not ln.startswith("#")]
    head, body = lines[0], lines[1:]
    assert head == F.KR_BONUS_SEED_SMALL_HEAD
    cel = next(ln for ln in body if ln.startswith("068270,2025-06-09,"))

    def load(*xs):
        p = tmp_path / "s.csv"
        p.write_text("\n".join(xs) + "\n", encoding="utf-8")
        return F.load_kr_bonus_seed(str(p))
    assert [c["sm"] for c in load(head, cel)] == [CEL_RC]
    for bad in (cel.rsplit(",", 1)[0], cel.rsplit(",", 1)[0] + ",", cel.rsplit(",", 1)[0] + ",20260101000001", cel.rsplit(",", 1)[0] + ",-"):
        with pytest.raises(RuntimeError):
            load(head, bad)
    with pytest.raises(RuntimeError):
        load(F.KR_BONUS_SEED_HEAD, cel.rsplit(",", 1)[0])
    with pytest.raises(RuntimeError):
        load(F.KR_BONUS_SEED_HEAD, cel)


def test_a_carried_small_candidate_keeps_its_receipt_number(log):
    """이어 둔 후보 (splitsKr.bonus.pend): 작은 사건은 열째 칸에 sm (다음 실행이 같은 선으로 다시 읽어요) · 큰 사건은 예전 아홉 칸. sm 이 없거나 틀린
    작은 사건 줄은 버리고 크게 세요."""
    c = seed_of(CEL)
    row = F.kr_bonus_row_of(c)
    assert len(row) == 10 and row[9] == CEL_RC
    big = F.load_kr_bonus_seed()[0]
    assert len(F.kr_bonus_row_of(big)) == 9
    got = F.kr_prev_bonus({"splitsKr": {"bonus": {"pend": [row, F.kr_bonus_row_of(big), row[:9], row[:9] + ["-"], row[:9] + ["20300101000001"]]}}})
    assert [(x["t"], x["d"], x.get("sm")) for x in got] == [("068270", "2025-06-09", CEL_RC), (big["t"], big["d"], None)]
    assert any("3" in ln for ln in log.lines)


# ── 3. 세 확인 · 영수증 ───────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_three_checks_take_one_and_a_half_percent_and_no_less():
    """kr_bonus_checks: 셀트리온 2025 의 진짜 결정 (x 0.04 · m 1.03819) 이 시드 후보와 맞아요. m 이 1.5% 이하인 결정은 'diff' (두 비가 m 과 같아도)."""
    ev = F.parse_kr_bonus(fx("068270_fricDecsn.json")["list"])[0][0]
    assert ev["rc"] == CEL_RC and ev["dr"] == "2025-06-10" and ev["dl"] == "2025-07-25"
    chk, why = F.kr_bonus_checks(ev, seed_of(CEL))
    assert why is None and abs(chk["m"] - 1.038190) < 1e-6 and 0.04 < chk["tau"] < 0.05
    c = {"d": "2026-01-05", "dl": "2026-01-26", "n1": "2026-01-06", "n2": "2026-01-07", "close": 1012.0, "base": 1000.0, "sa": 1e6, "sb": 1.012e6}
    small = {"x": 0.012, "xp": 3, "r": 1.012, "n": 12000.0, "b": 1e6, "dr": "2026-01-06", "dl": "2026-01-26"}
    assert F.kr_bonus_checks(small, c) == (None, "diff")
    c2 = dict(c, close=1016.0, sb=1.016e6)
    ok = dict(small, x=0.016, r=1.016, n=16000.0)
    assert F.kr_bonus_checks(ok, c2)[1] is None


def receipt(rc="20250528000411", m=1.03819, x=0.04, px=1.038193, shr=1.038190, dx="2025-06-09"):
    return ["068270", dx, round(1 + x, 7), "bonus", rc, "fric", {"rule": "bonus", "dx": dx, "dl": "2025-07-25", "dr": "2025-06-10", "x": x, "m": m,
                                                                 "tau": round(1 - (m - 1) / x, 6), "px": px, "shr": shr}]


def test_the_receipt_rule_takes_the_small_line_only_with_a_dart_receipt_number():
    """관문 kr_bonus_receipt_ok · 파이프라인 kr_bonus_rc_pass: 다섯째 칸이 DART 접수번호 (ASCII 14자리) 면 m 이 1.5% 넘게 · 아니면 예전 10%. 그래서
    '주식 분할 목록' 실패 줄이 ×1.04 같은 깨끗하지 않은 배율을 받는 것도 접수번호가 있을 때만이에요 (kr_bonus_exact)."""
    ok = receipt()
    assert V.kr_bonus_receipt_ok(ok) and F.kr_bonus_rc_pass(ok) and V.kr_split_receipt_ok(ok) and F.kr_split_rc_pass(ok)
    for rc in ("-", "2025052800041", "202505280004111", "２０２５０５２８０００４１１", None, 20250528000411):
        x = receipt(rc=rc)
        assert not V.kr_bonus_receipt_ok(x) and not F.kr_bonus_rc_pass(x), rc
    assert V.kr_bonus_rc_move(ok) == 0.015 and V.kr_bonus_rc_move(receipt(rc="-")) == 0.10 and V.kr_bonus_rc_move(["x"]) == 0.10
    edge = receipt(m=1.015, x=0.0157, px=1.015, shr=1.015)
    assert not V.kr_bonus_receipt_ok(edge) and not F.kr_bonus_rc_pass(edge)
    over = receipt(m=1.0151, x=0.0157, px=1.0151, shr=1.0151)
    assert V.kr_bonus_receipt_ok(over) and F.kr_bonus_rc_pass(over)
    assert not V.simple_ratio(1.04)
    data = {"splits": [["068270", "2025-06-09", 1.04]], "splitsKr": {"rows": [ok]}}
    assert V.kr_bonus_exact(data) == {CEL: 1.04}
    assert V.kr_bonus_exact({"splits": data["splits"], "splitsKr": {"rows": [receipt(rc="-")]}}) == {}


def test_the_pipeline_and_the_gate_agree_on_many_receipts_with_and_without_a_receipt_number():
    """같은 판정 (같은 수 · 코드는 따로) — 접수번호가 있거나 없거나 틀린 영수증, m 이 1 ~ 1.25 (작은 선 · 예전 선 둘레)."""
    rnd = random.Random(20261213)
    seen = collections.Counter()
    for _ in range(4000):
        m = 1 + rnd.choice([rnd.uniform(0, 0.25), rnd.uniform(0.013, 0.017), rnd.uniform(0.098, 0.102)])
        tau = rnd.choice([rnd.uniform(-0.05, 0.2), 0.0, 0.05])
        x = (m - 1) / (1 - tau) if tau < 1 else 0.1
        rc = rnd.choice(["20260915000001", "20260915000001", "-", "2026091500000", None, "２０２６０９１５０００００１"])
        r = receipt(rc=rc, m=round(m, 6), x=round(x, 7), px=round(m * rnd.uniform(0.985, 1.015), 6), shr=round(m * rnd.uniform(0.985, 1.015), 6))
        a, b = V.kr_bonus_receipt_ok(r), F.kr_bonus_rc_pass(r)
        assert a == b, r
        band = "small" if 1.015 < m <= 1.1 else "big" if m > 1.1 else "none"
        seen[(band, isinstance(rc, str) and len(rc) == 14 and rc.isascii(), a)] += 1
    assert seen[("small", True, True)] > 100 and seen[("small", True, False)] > 100 and seen[("big", False, True)] > 50
    assert seen[("small", False, True)] == 0 and seen[("none", True, True)] == 0 and seen[("none", False, True)] == 0


# ── 4. 보유 종목 빼기 목록 ─────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_small_event_stays_off_the_hold_list_while_waiting_and_a_treasury_hold_is_kept():
    """_kr_bonus_fields (매일 실행의 무상증자 루프 · 진짜 DART 응답): 한도 0 — 작은 사건 둘은 기다려도 보유 종목 빼기 목록에 넣지 않아요 (Jack 답 12a
    "no": 예전처럼 옛 주식 수) · 같은 처지의 큰 시드 사건 (10% 규칙) 은 예전처럼 bwait · sm 이 있어도 10% 규칙에 걸리는 사건은 예전 그대로 bwait.
    한도 20 — 셀트리온은 새 줄 ×1.04 (영수증이 관문을 지나요) · 유한양행은 자기주식 몫 6.8% 라 사람에게 ('tau' · 판정은 held · rec 에) 인데 작은 사건이라
    보유 종목 빼기 목록에는 넣지 않아요 (2026-12-14 · 아래 시험)."""
    cel, yh = seed_of(CEL), seed_of(YH)
    big = dict(F.load_kr_bonus_seed()[0])
    big_sm = dict(big, sm="20250101000001", t="005930", d="2025-03-04", dl="2025-03-25", n1="2025-03-05", n2="2025-03-06")
    cmap = dict(CMAP, **{big["t"]: "00000001", "005930": "00126380"})
    upto = {t: "2026-12-11" for t in cmap}
    show = lambda x: f"{x[0]} {x[1]}"      # noqa: E731
    _u, new, _r, info, _c = F._kr_bonus_fields([cel, yh, big, big_sm], [], Dart(), cmap, TODAY, True, 0, 0, upto, show, "2000-01-01")
    assert new == [] and info["wait"] == 4
    assert sorted(info["_hold"]) == sorted([["bwait", big["t"], big["d"]], ["bwait", "005930", "2025-03-04"]])
    assert not F.kr_bonus_is_small(big_sm) and info["smallN"] == 2
    cl = Dart(corp=real_corp("068270", "000100"))
    used, new, recs, info, _c = F._kr_bonus_fields([cel, yh], [], cl, CMAP, TODAY, True, 20, 0, upto, show, "2000-01-01")
    assert used == len(cl.calls) == 4 and new == [["068270", "2025-06-09", 1.04]]
    assert info["held"] == [["000100", "2023-12-27", 1.05, "tau"]] and info["_hold"] == []
    assert [x[4] for x in recs] == [CEL_RC] and all(V.kr_bonus_receipt_ok(x) and F.kr_bonus_rc_pass(x) for x in recs)
    tau = [x for x in info["rec"] if x[0] == "000100"][0][6]["tau"]
    assert 0.06 < tau < 0.07 and V.kr_bonus_receipt_ok([x for x in info["rec"] if x[0] == "000100"][0], tau_max=1.0)


class BothDart(S16.OldDart):
    """S16.OldDart (옛 무상증자의 진짜 응답) + 유한양행 2023 의 진짜 응답 (이 파일의 픽스처) — 한 실행에 큰 사건 · 작은 사건을 같이 물어요."""

    def __init__(self):
        super().__init__()
        self.meta["corpMap"]["000100"] = YH_CORP
        self.mine = real_corp("000100")[YH_CORP]

    def get(self, ep, params):
        if params.get("corp_code") != YH_CORP:
            return super().get(ep, params)
        self.calls.append((ep, dict(params)))
        j = self.mine.get(ep)
        if j is None:
            self.status["013"] += 1
            return {"status": "013", "message": "조회된 데이타가 없습니다."}
        self.status[str(j.get("status"))] += 1
        return j


def test_a_small_treasury_hold_stays_off_the_hold_list_and_a_big_one_is_still_bheld():
    """2026-12-14 (조정자: 작은 무상증자에는 Jack 답 12a "no" 가 Jack 12-03 의 bheld 보다 나중의 더 좁은 답이에요): 한 실행 (_kr_bonus_fields · 진짜
    DART 응답) 에서 세 확인은 맞는데 자기주식 몫이 5% 를 넘는 두 사건 — 작은 유한양행 2023 (×1.05 · 6.8%) 은 판정 (held · rec · 'tau') 은 그대로 남고
    보유 종목 빼기 목록에는 넣지 않아요 (예전처럼 옛 주식 수) · 큰 060250 NHN KCP 2021 (×1.5 · 6.0%) 은 예전처럼 bheld."""
    yh = seed_of(YH)
    big = [dict(c) for c in S16.SEED16 if (c["t"], c["d"]) == ("060250", "2021-11-25")]
    assert len(big) == 1 and F.kr_bonus_is_small(yh) and not F.kr_bonus_is_small(big[0])
    cl = BothDart()
    cmap = {"000100": YH_CORP, "060250": "00357740"}
    used, new, _r, info, _c = F._kr_bonus_fields([yh] + big, [], cl, cmap, TODAY, True, 20, 0, {t: "2026-12-11" for t in cmap},
                                                  lambda x: f"{x[0]} {x[1]}", "2000-01-01")
    assert used == len(cl.calls) > 0 and new == [] and info["out"] == [] and info["fail"] == [] and info["wait"] == 0
    assert sorted(info["held"]) == [["000100", "2023-12-27", 1.05, "tau"], ["060250", "2021-11-25", 1.5, "tau"]] and info["heldN"] == 2
    assert sorted(x[0] for x in info["rec"]) == ["000100", "060250"] and info["smallN"] == 1
    assert info["_hold"] == [["bheld", "060250", "2021-11-25"]]


def test_the_small_seed_queues_after_the_first_seed_and_before_the_2016_seed():
    """DART 차례 (_kr_bonus_todo): 오늘 찾은 · 30일 안 → 첫 시드 → 작은 무상증자 시드 (기다리는 동안 그 보유 종목이 옛 주식 수로 세어지는 쪽) → 2016 시드
    (기다리는 동안 빼고 계산하는 쪽)."""
    every, bad = F.load_kr_bonus_seeds(F.KR_BONUS_SEED_PATHS + (F.KR_BONUS_SEED_SMALL_PATH,))
    assert bad == []
    cap_of = {c["t"]: 1.0 for c in every}
    soon = (TODAY - dt.timedelta(days=F.KR_SPLIT_RECENT_DAYS)).isoformat()
    todo, _a = F._kr_bonus_todo([], [], every, [], cap_of, "2026-09-01", TODAY)
    tier = [0 if c["d"] >= soon else {0: 1, 2: 2, 1: 3}[c["sf"]] for c in todo]
    assert tier == sorted(tier) and tier.count(2) == N_SMALL


# ── 5. 매일 실행: 공시 찾기 · 후보 · 관문 ─────────────────────────────────────────────────────────────────────────────────

def scan_world():
    """모든 회사의 B001 목록: 2026-11-30 ~ 12-12 · 기업코드 C1 ~ C7 (C3 은 오늘 목록에 없음) · 채움 공시 150건 (쪽이 둘)."""
    corp_of = {"C1": ["111110"], "C2": ["222220"], "C4": ["333330"], "C5": ["444440"], "C6": ["555550", "555555"], "C7": ["666660"]}
    fl = [filing("20261201000100", "C1", "주요사항보고서(무상증자결정)"),
          filing("20261202000200", "C2", "주요사항보고서(무상증자결정)"),
          filing("20261202000250", "C3", "주요사항보고서(무상증자결정)"),
          filing("20261203000400", "C5", "주요사항보고서(무상증자결정)", rm="철"),
          filing("20261203000450", "C4", "주요사항보고서(종속회사의무상증자결정)"),
          filing("20261204000600", "C7", "주요사항보고서(무상증자결정)"),
          filing("20261205000300", "C1", "[기재정정]주요사항보고서(무상증자결정)"),
          filing("20261210000500", "C6", "주요사항보고서(유무상증자결정)"),
          filing("20261211000700", "C7", "[철회]주요사항보고서(무상증자결정)")]
    fl += [filing(f"20261201{i:06d}", "C9", "주요사항보고서(자기주식취득결정)") for i in range(1000, 1150)]
    decs = {"20261201000100": ("fricDecsn.json", dec_row("20261201000100", "C1", 0.05, 5e4, 1e6, "2026-12-17", "2027-01-07")),
            "20261202000200": ("fricDecsn.json", dec_row("20261202000200", "C2", 1, 1e6, 1e6, "2026-12-18", "2027-01-08")),
            "20261204000600": ("fricDecsn.json", dec_row("20261204000600", "C7", 0.03, 3e4, 1e6, "2026-12-20", "2027-01-10")),
            "20261205000300": ("fricDecsn.json", dec_row("20261205000300", "C1", 0.06, 6e4, 1e6, "2026-12-18", "2027-01-08")),
            "20261210000500": ("pifricDecsn.json", dec_row("20261210000500", "C6", 0.03, 3e4, 1e6, "2026-12-24", "2027-01-15", pre="fric_", pref=True))}
    return corp_of, fl, decs


def test_the_scan_reads_the_market_list_in_chunks_and_keeps_small_decisions(log):
    """kr_bonus_scan: 적어 둔 날 12-01 의 2일 앞 (11-30) 부터 10일 토막으로 오늘까지. 오늘 목록 회사의 무상증자 · 유무상증자 결정만 읽어요 (목록에 없는
    회사 · 비고 '철' · 종속회사 · 다른 공시는 읽지 않아요). 큰 결정 (×2) 은 적지 않고 (시세 쪽이 찾아요) · 정정 공시는 앞 결정을 바꾸고 · 철회 공시는 그
    회사의 앞 결정을 지워요 · 유무상증자는 보통주 · 우선주 둘 다. 읽은 끝은 어제 · 읽은 접수번호는 다음 토막에 필요한 것만 남겨요. 다음 날은 읽은 공시를
    다시 읽지 않아요."""
    corp_of, fl, decs = scan_world()
    cl = Dart(filings=fl, decs=decs)
    st = {"to": "2026-12-01", "since": "2026-11-20", "dec": [], "seen": []}
    used, st2, rec = F.kr_bonus_scan(cl, corp_of, TODAY, st, 100)
    lists = [p for ep, p in cl.calls if ep == "list.json"]
    assert [(p["bgn_de"], p["end_de"], p["page_no"]) for p in lists] == [("20261130", "20261209", "1"), ("20261130", "20261209", "2"),
                                                                         ("20261210", "20261213", "1")]
    reads = [(ep, p["corp_code"], p["bgn_de"]) for ep, p in cl.calls if ep != "list.json"]
    assert reads == [("fricDecsn.json", "C1", "20261201"), ("fricDecsn.json", "C2", "20261202"), ("fricDecsn.json", "C7", "20261204"),
                     ("fricDecsn.json", "C1", "20261205"), ("pifricDecsn.json", "C6", "20261210")]
    assert used == len(cl.calls) == 8 and rec["calls"] == 8 and rec["filings"] == 5 and rec["big"] == 1 and rec["note"] is None
    assert st2["to"] == "2026-12-12" and st2["since"] == "2026-11-20"
    assert st2["dec"] == [["111110", "20261205000300", "2026-12-18", "2027-01-08"], ["555550", "20261210000500", "2026-12-24", "2027-01-15"],
                          ["555555", "20261210000500", "2026-12-24", "2027-01-15"]]
    assert st2["seen"] == ["20261210000500"]
    assert log.has("철회 공시 20261211000700", "666660")
    cl2 = Dart(filings=fl, decs=decs)
    used2, st3, rec2 = F.kr_bonus_scan(cl2, corp_of, TODAY + dt.timedelta(days=1), st2, 100)
    assert [ep for ep, _p in cl2.calls] == ["list.json"] and used2 == 1 and st3["to"] == "2026-12-13" and st3["dec"] == st2["dec"]


def test_a_withdrawal_in_the_same_chunk_keeps_the_decision_out():
    """같은 토막에 결정과 그 철회가 함께 있으면 그 결정은 읽지도 적지도 않아요 (철회 뒤의 새 결정은 읽어요)."""
    corp_of = {"C7": ["666660"]}
    fl = [filing("20261204000600", "C7", "주요사항보고서(무상증자결정)"), filing("20261205000700", "C7", "주요사항보고서(무상증자결정)(철회)"),
          filing("20261206000800", "C7", "주요사항보고서(무상증자결정)")]
    decs = {"20261204000600": ("fricDecsn.json", dec_row("20261204000600", "C7", 0.03, 3e4, 1e6, "2026-12-20", "2027-01-10")),
            "20261206000800": ("fricDecsn.json", dec_row("20261206000800", "C7", 0.02, 2e4, 1e6, "2026-12-22", "2027-01-12"))}
    cl = Dart(filings=fl, decs=decs)
    _u, st2, _r = F.kr_bonus_scan(cl, corp_of, TODAY, {"to": "2026-12-05", "dec": [], "seen": []}, 100)
    assert [p["bgn_de"] for ep, p in cl.calls if ep != "list.json"] == ["20261206"]
    assert st2["dec"] == [["666660", "20261206000800", "2026-12-22", "2027-01-12"]]


def test_the_scan_stops_inside_its_limit_and_never_moves_its_mark_past_what_it_read(log):
    """한도 · 연결 실패 · 결정을 읽지 못함 · 쪽 상한에서 그 토막에서 멈춰요 (판정이 아니에요 · 다음 실행에 그 토막부터). 처음 (적어 둔 날 없음) 은
    KR_BONUS_SCAN_BACK 일 앞부터 · 호출은 min(한도, KR_BONUS_SCAN_MAX) 까지."""
    first = TODAY - dt.timedelta(days=F.KR_BONUS_SCAN_BACK)
    cl = Dart()
    used, st, rec = F.kr_bonus_scan(cl, {}, TODAY, {"to": None, "dec": [], "seen": []}, 5)
    assert cl.calls[0][1]["bgn_de"] == first.strftime("%Y%m%d") and used == 5 and rec["note"] == "이 실행의 한도 5회"
    assert st["to"] == (first + dt.timedelta(days=5 * F.KR_BONUS_SCAN_DAYS - 1)).isoformat() and st["dec"] == []
    assert log.has("!!", "읽은 끝이 7일보다 오래예요")
    used, st, rec = F.kr_bonus_scan(Dart(), {}, TODAY, {"to": None, "dec": [], "seen": []}, 1000)     # 150일은 16토막 (상한 20 안)
    assert used == 16 <= F.KR_BONUS_SCAN_MAX and st["to"] == "2026-12-12" and rec["note"] is None
    corp_of, fl, decs = scan_world()
    base = {"to": "2026-12-01", "dec": [["777770", "20261101000001", "2026-12-01", "2026-12-20"]], "seen": []}
    for fail, to, n in ((lambda ep, p: ep == "list.json" and p["page_no"] == "2", "2026-12-01", 2),
                        (lambda ep, p: ep == "fricDecsn.json" and p["corp_code"] == "C7", "2026-12-01", 5),
                        (lambda ep, p: ep == "list.json" and p["bgn_de"] == "20261210", "2026-12-09", 7)):
        cl = Dart(filings=fl, decs=decs, fail=fail)
        used, st, rec = F.kr_bonus_scan(cl, corp_of, TODAY, base, 100)
        assert st["to"] == to and used == n and "조회 실패" in rec["note"] and st["dec"][0] == base["dec"][0], (to, n)
        assert "20261204000600" not in st["seen"]
    cl = Dart(filings=fl, decs=decs)
    used, st, rec = F.kr_bonus_scan(cl, corp_of, TODAY, base, 4)
    assert used == 4 and st["to"] == "2026-12-01" and rec["note"] == "이 실행의 한도 4회"
    many = fl + [filing(f"20261202{i:06d}", "C9", "주요사항보고서(자기주식취득결정)") for i in range(2000, 2800)]
    used, st, rec = F.kr_bonus_scan(Dart(filings=many, decs=decs), corp_of, TODAY, base, 100)
    assert used == F.KR_BONUS_SCAN_PAGES and st["to"] == "2026-12-01" and "쪽을 넘어요" in rec["note"]
    nodoc = {k: v for k, v in decs.items() if k != "20261204000600"}           # DART 가 결정을 주지 않은 공시 (013): 읽은 것으로 · 크게
    used, st, rec = F.kr_bonus_scan(Dart(filings=fl, decs=nodoc), corp_of, TODAY, base, 100)
    assert rec["unread"] == 1 and st["to"] == "2026-12-12" and log.has("!!", "결정을 읽지 못한 공시 1", "C7 20261204000600 (013)")


def test_listed_decisions_become_candidates_from_daum_rows(log, monkeypatch):
    """kr_bonus_small_cands: 상장예정일이 지난 결정 → 다음 일별 시세로 후보 (셀트리온 = 시드 줄) · 상장 전은 그대로 · 두 날을 아직 찾지 못하면 그대로 ·
    다음을 받지 못하면 그대로 (크게) · 상장 뒤 40일이 지나도 못 찾으면 버려요 (크게 · 예전처럼 줄 없음) · 실행당 상한을 넘은 것은 다음 실행에."""
    dec = [["068270", CEL_RC, "2025-06-10", "2025-07-25"], ["444440", "20250701000001", "2025-07-10", "2025-07-24"], ["111110", "20250601000001", "2025-06-12", "2025-07-01"],
           ["222220", "20250501000001", "2025-05-12", "2025-06-10"], ["333330", "20250720000001", "2025-07-28", "2025-08-18"]]

    def fetch(code, n):
        assert n == F.KR_BONUS_SMALL_DAUM_DAYS
        if code == "111110":
            raise ConnectionError("x")
        return daum(code) if code in ("068270", "000100") else {"data": []}
    got, keep, n = F.kr_bonus_small_cands({"dec": dec}, "2025-07-25", dt.date(2025, 7, 28), fetch=fetch)
    assert [(c["t"], c["d"], c["sm"], c["src"]) for c in got] == [("068270", "2025-06-09", CEL_RC, "daum")]
    want = seed_of(CEL)
    assert all(got[0][k] == want[k] for k in ("close", "base", "sa", "sb", "n1", "n2", "dl"))
    assert n == {"built": 1, "early": 1, "bad": 1, "gone": 1, "wait": 1}
    assert sorted(x[0] for x in keep) == ["111110", "333330", "444440"]
    assert log.has("!!", "버림 1", "222220")
    monkeypatch.setattr(F, "KR_BONUS_SMALL_DAUM_MAX", 1)
    got, keep, n = F.kr_bonus_small_cands({"dec": dec[:1] + [["000100", YH_RC, "2024-01-01", "2025-07-20"]]}, "2025-07-25", dt.date(2025, 7, 28), fetch=fetch)
    assert n.get("left") == 1 and len(got) + len(keep) == 2


def step(prev, today, px, client, daum_fn):
    # oseed=[]: 어느 목록에도 없는 사건의 시드 (data/kr_hold_seed.csv) 는 이 2025 년 실행에서는 '오늘 뒤' 접수번호가 있어 읽지 못해요 (그 시험은 test_kr_hold_odd)
    # sdseed=[] (12c · 2026-12-14): 주식배당 시드 (data/kr_sdiv_seed.csv) 의 셀트리온 줄 8 없이 — 이 시험은 작은 무상증자만 봐요 (주식배당은 test_kr_sdiv)
    # sfile=[] (2026-12-31): 시세로 확인하지 못한 주식배당 (data/kr_hold_sdiv_filing.csv) 도 oseed 처럼 — 이 2025 년 실행에서는 006800 의 배당락 날
    # (2026-03-16) 이 '오늘 뒤' 라 그 줄을 받지 않아요 (holdErr · 그 시험은 test_kr_hold_sdiv_filing)
    sp = {"splits": [], "splitsFrom": F.SPLITS_FROM}
    return F.kr_splits_step(dict(sp), prev, K.kr_rows("068270", cap=400.0), client, today, [], px_date=px, daum=daum_fn, bonus=True, bseed=[], oseed=[],
                            sdseed=[], sfile=[])


def two_runs():
    """셀트리온 2025 를 두 실행으로 (아래 시험 둘이 같이 써요): 1) 2025-05-30 공시 찾기 · 2) 2025-07-28 상장 뒤 후보 → 줄."""
    fl = [filing(CEL_RC, CEL_CORP, "[기재정정]주요사항보고서(무상증자결정)"), filing("20250529000001", "00000009", "주요사항보고서(무상증자결정)")]
    decs = {CEL_RC: ("fricDecsn.json", fx("068270_fricDecsn.json")["list"][0])}
    prev = {"splitsKr": {"bonus": {"small": {"to": "2025-05-20", "since": "2025-05-20", "dec": [], "seen": []}}}}
    cl = Dart(filings=fl, decs=decs)
    sk = step(prev, dt.date(2025, 5, 30), "2025-05-29", cl, lambda c, n: 1 / 0)["splitsKr"]
    cl2 = Dart(corp=real_corp("068270"), filings=fl, decs=decs)
    out = step({"splitsKr": sk, "pxDate": "2025-05-29"}, dt.date(2025, 7, 28), "2025-07-25", cl2, lambda c, n: daum(c))
    return cl, sk, cl2, out


def test_the_daily_run_finds_a_new_small_bonus_issue_and_converts_it_after_listing(log):
    """두 실행으로 (셀트리온 2025 · 진짜 결정 · 다음 시세): 1) 2025-05-30 — 공시 목록에서 무상증자 결정 (×1.04) 을 찾아 적어 둬요 (호출은 무상증자 한도
    안 · 줄 없음 · 보유 종목 빼기 목록에 없음). 2) 2025-07-28 (상장 2025-07-25 뒤) — 다음 일별 시세로 후보 → DART 세 확인 → 새 줄 ×1.04 · 영수증이
    관문의 세 확인 · '주식 분할 목록' 의 정확한 배율 · '한국 주식 분할' 줄을 지나요 (경고 없음)."""
    cl, sk, cl2, out = two_runs()
    b = sk["bonus"]
    assert b["small"]["dec"] == [["068270", CEL_RC, "2025-06-10", "2025-07-25"]] and b["small"]["to"] == "2025-05-29"
    assert b["calls"] == len(cl.calls) == 3 and b["calls"] <= b["cap"] and b["new"] == [] and not [x for x in sk.get("hold", []) if x[0] == "068270"]
    sk2 = out["splitsKr"]
    b2 = sk2["bonus"]
    assert "holdErr" not in sk and "holdErr" not in sk2
    assert b2["new"] == [["068270", "2025-06-09", 1.04]] and ["068270", "2025-06-09", 1.04] in out["splits"]
    assert b2["small"]["dec"] == [] and b2["small"]["built"] == 1 and b2["small"]["to"] == "2025-07-27"
    assert b2["calls"] == sum(cl2.status.values()) <= b2["cap"]
    rec = [x for x in sk2["rows"] if x[0] == "068270"]
    assert len(rec) == 1 and rec[0][4] == CEL_RC and V.kr_bonus_receipt_ok(rec[0]) and V.kr_split_receipt_ok(rec[0])
    data = {"splits": out["splits"], "splitsKr": sk2}
    assert V.kr_bonus_exact(data) == {CEL: 1.04}
    rep = V.Report()
    V.check_kr_splits(rep, data, dt.date(2025, 7, 28))
    row = [r for r in rep.rows if r[0] == V.KR_SPLITS_ROW][0]
    assert row[3] == "PASS", row


def test_the_gate_warns_on_a_stale_or_broken_scan_but_never_fails():
    """관문 '한국 주식 분할' (경고만): splitsKr.bonus.small 이 없으면 그대로 (그 전 파일) · 읽은 끝이 7일 안이면 그대로 · 읽은 끝이 아직 없어도 처음 적은 날이
    7일 안이면 그대로 · 그보다 오래거나 모양이 틀리면 경고 (실패는 없어요)."""
    def row(small):
        info = {"src": "dart", "rows": [], "bonus": {"on": True}}
        if small is not None:
            info["bonus"]["small"] = small
        rep = V.Report()
        V.check_kr_splits(rep, {"splits": [], "splitsKr": info}, TODAY)
        r = [x for x in rep.rows if x[0] == V.KR_SPLITS_ROW][0]
        assert r[3] in ("PASS", "WARN"), r
        return r[3] == "WARN", r[1]
    fresh = {"to": "2026-12-12", "since": "2026-12-01", "dec": [], "seen": []}
    assert row(None)[0] is False and row(fresh)[0] is False
    assert row(dict(fresh, to=None, since="2026-12-06"))[0] is False
    for bad in (dict(fresh, to="2026-12-05"), dict(fresh, to=None, since="2026-12-05"), dict(fresh, to=None, since=None), dict(fresh, dec="x"),
                dict(fresh, to="12/12"), "x", dict(fresh, since=5)):
        warn, text = row(bad)
        assert warn is True and "작은 무상증자 공시 찾기" in text, bad


def test_the_small_state_is_carried_as_it_was_and_a_broken_one_starts_over(log):
    """멈춘 날 (kr_bonus_carry) 은 지난 발행본의 상태를 그대로 (없었으면 만들지 않아요). 모양이 틀린 칸은 버리고 크게 (적어 둔 날이 틀리면 처음부터)."""
    small = {"to": "2026-12-12", "since": "2026-12-01", "dec": [["068270", CEL_RC, "2025-06-10", "2025-07-25"]], "seen": [CEL_RC], "calls": 3}
    got = F.kr_bonus_carry({"splitsKr": {"bonus": {"small": small}}})
    assert got["small"] == {"to": "2026-12-12", "since": "2026-12-01", "dec": small["dec"], "seen": [CEL_RC]}
    assert "small" not in F.kr_bonus_carry({"splitsKr": {"bonus": {}}}) and "small" not in F.kr_bonus_carry(None)
    st = F.kr_prev_bonus_small({"splitsKr": {"bonus": {"small": {"to": "12/12", "dec": [["x"], small["dec"][0]], "seen": [1, CEL_RC]}}}})
    assert st == {"to": None, "since": None, "dec": [small["dec"][0]], "seen": [CEL_RC]}
    assert log.has("!!", "모양이 틀린 칸 3개")
    assert F.kr_prev_bonus_small({"splitsKr": {"bonus": {"small": "x"}}}) == {"to": None, "since": None, "dec": [], "seen": []}


def test_the_tool_writes_the_small_seed_from_filings_offline(tmp_path, monkeypatch, capsys):
    """도구 (tools/kr_bonus_seed.py --small · 받아 둔 다음 응답만 · 네트워크 없음): 공시 목록의 두 사건이 커밋한 작은 무상증자 시드의 줄과 글자까지 같아요.
    두 날이 시세와 맞지 않는 줄이 하나라도 있으면 쓰지 않고 2 · 모양이 틀린 목록은 RuntimeError."""
    import gzip
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import kr_bonus_seed as T
    cache = tmp_path / "cache"
    cache.mkdir()
    cal = {"data": sorted(daum("068270")["data"] + daum("000100")["data"], key=lambda r: r["date"], reverse=True)}
    for c, js in ((T.CAL_CODE, cal), ("068270", daum("068270")), ("000100", daum("000100"))):
        with gzip.open(cache / f"{c}.json.gz", "wb") as f:
            f.write(json.dumps(js).encode())
    monkeypatch.setattr(F, "_fetch_daum_days", lambda c, n: (_ for _ in ()).throw(RuntimeError("no network in tests")))
    rc = tmp_path / "rc.csv"
    rc.write_text(f"{T.SMALL_RC_HEAD}\n068270,2025-06-09,2025-07-25,{CEL_RC}\n000100,2023-12-27,2024-01-19,{YH_RC}\n", encoding="utf-8")
    out = tmp_path / "small.csv"
    assert T.main(["--small", str(rc), "--cache", str(cache), "--out", str(out), "--rows", "300"]) == 0
    mine = [ln for ln in out.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
    real = [ln for ln in open(F.KR_BONUS_SEED_SMALL_PATH, encoding="utf-8").read().splitlines() if ln.startswith(("068270,2025-06-09,", "000100,2023-12-27,"))]
    assert mine == [F.KR_BONUS_SEED_SMALL_HEAD] + sorted(real) and "작은 무상증자 시드를 썼어요" in capsys.readouterr().out
    os.remove(out)
    rc.write_text(f"{T.SMALL_RC_HEAD}\n068270,2025-06-10,2025-07-25,{CEL_RC}\n", encoding="utf-8")       # 권리락 날이 하루 늦어요
    assert T.main(["--small", str(rc), "--cache", str(cache), "--out", str(out), "--rows", "300"]) == 2
    assert not out.exists() and "!! 만들지 못한 줄 1" in capsys.readouterr().out
    rc.write_text(f"{T.SMALL_RC_HEAD}\n068270,2025-06-09,2025-07-25,-\n", encoding="utf-8")
    with pytest.raises(RuntimeError):
        T.read_receipts(str(rc))
    with pytest.raises(RuntimeError):
        T.write_seed(str(out), [seed_of(CEL), F.load_kr_bonus_seed()[0]], [], small=True)


@ON.need_node
def test_the_app_converts_a_celltrion_holding_bought_before_the_small_issue():
    """2.0 (src/v2 · Node): 위 두 실행이 실은 줄로 셀트리온 100주를 2025-06-05 에 샀으면 104주 (넣은 돈 그대로) · 권리락 날 06-09 에 샀으면 100주 ·
    기록 시트의 줄은 답 8 의 줄 그대로 ('…1주당 0.04주를 더 받았어요…' · 새 문구 없음)."""
    _cl, _sk, _cl2, out = two_runs()
    data = {"splits": out["splits"], "splitsKr": out["splitsKr"]}
    if "p" in ON._B and not os.path.isdir(ON._B["p"]):      # test_kr_bonus_on 의 모듈 정리가 지운 번들 (그 칸은 남아요) — 새로 만들어요
        ON._B.pop("p")
    try:
        got = ON.node("""
          const bonus = S.bonusRows(data);
          const list = L.dataSplits(data).list;
          const s = list.find((x) => x.t === '068270');
          const band = (t) => [{ id: 'band', kind: 'band', check: 'checked', target: t, bands: [0.75 * t, 1.25 * t, 1.4 * t] }];
          const deckOf = (t, purchases) => ({ id: 'd', name: 'p', createdAt: '2025-01-02', planFx: 1300,
            holdings: [{ t, nk: t, cls: 'kr', target: 1, rules: band(1) }], purchases, sales: [] });
          const view = (d) => L.withDataSplits({ v: 2, decks: [d] }, list, '2026-12-13').decks[0];
          const buy = (t, date, qty, price) => ({ id: 'p' + date.replace(/-/g, ''), t, date, qty, price, ccy: 'KRW' });
          const q = (date) => H.heldQty(view(deckOf('068270', [buy('068270', date, 100, 163100)]))).get('068270');
          const won = (date) => Math.round(L.ledger(view(deckOf('068270', [buy('068270', date, 100, 163100)])), '068270').putIn.won);
          out = { line: S.splitLine(s, '068270', bonus, '2026-12-13'), before: q('2025-06-05'), on: q('2025-06-09'), wonBefore: won('2025-06-05') };
        """, data)
    finally:
        if "p" in ON._B:
            shutil.rmtree(ON._B.pop("p"), ignore_errors=True)
    assert got["line"] == "2025년 6월 9일 무상증자로 1주당 0.04주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요."
    assert abs(got["before"] - 104) < 1e-9 and got["on"] == 100 and got["wonBefore"] == 16310000


def test_the_scan_runs_only_from_the_daily_step_and_skips_konex(log):
    """kr_splits_fields 를 바로 부르면 (bsmall 없음) 공시를 찾지 않고 지난 상태를 그대로 이어요 (DART 0회). 매일 단계의 상태를 주면 찾아요 — 코넥스 종목
    (다음에 시세가 없어 두 날을 찾지 못해요) 의 공시는 읽지 않아요."""
    fl = [filing("20261210000001", "C1", "주요사항보고서(무상증자결정)"), filing("20261210000002", "C2", "주요사항보고서(무상증자결정)")]
    decs = {"20261210000001": ("fricDecsn.json", dec_row("20261210000001", "C1", 0.05, 5e4, 1e6, "2026-12-24", "2027-01-15")),
            "20261210000002": ("fricDecsn.json", dec_row("20261210000002", "C2", 0.05, 5e4, 1e6, "2026-12-24", "2027-01-15"))}
    kr = K.kr_rows("111110", "222220")
    kr[1]["dk"] = "KONEX 상장"
    cmap = {"111110": "C1", "222220": "C2"}
    prev = {"splitsKr": {"bonus": {"small": {"to": "2026-12-09", "since": "2026-12-01", "dec": [], "seen": []}}}}
    cl = Dart(filings=fl, decs=decs)
    _rows, info = F.kr_splits_fields(prev, kr, [], cl, TODAY, seed=[], cmap=cmap, px_date="2026-12-11", bseed=[])
    assert cl.calls == [] and info["bonus"]["small"]["to"] == "2026-12-09" and info["bonus"]["small"]["since"] == "2026-12-01"
    _rows, info = F.kr_splits_fields(prev, kr, [], cl, TODAY, seed=[], cmap=cmap, px_date="2026-12-11", bseed=[], bsmall=F.kr_prev_bonus_small(prev))
    assert [p["corp_code"] for ep, p in cl.calls if ep != "list.json"] == ["C1"]
    assert info["bonus"]["small"]["dec"] == [["111110", "20261210000001", "2026-12-24", "2027-01-15"]] and info["bonus"]["small"]["to"] == "2026-12-12"
    assert info["bonus"]["calls"] == len(cl.calls)


# ── 6. #240 리뷰 (1차): 공시 찾기의 몫 · 시간 · 적지 않는 결정 · 2.0 의 {x} ─────────────────────────────────────────────────────────

def test_on_a_cut_day_the_scan_gets_a_fifth_and_its_time_counts_inside_the_bonus_cap(log, monkeypatch):
    """NIT 2: 오늘 DART 호출이 많아 무상증자 한도가 줄어든 날 (kr_bonus_day_cap) 은 공시 찾기가 그 한도의 1/5 까지만 (10 → 2회 · 4 → 0회, 쉬어요) —
    큰 무상증자 확인이 먼저예요. 공시 찾기의 시간은 무상증자 시간 상한 (600초) 안에서 같이 세요: 한 호출에 250초가 걸리면 공시 찾기는 두 토막에서
    멈추고, 큰 후보의 확인은 남은 시간이 없어 묻지 않고 기다려요."""
    kr = K.kr_rows("111110")
    cmap = {"111110": "C1"}
    prev = {"splitsKr": {"bonus": {"small": {"to": "2026-10-01", "since": "2026-10-01", "dec": [], "seen": []}}}}
    monkeypatch.setattr(F, "kr_bonus_day_cap", lambda *a, **k: 10)
    cl = Dart()
    _rows, info = F.kr_splits_fields(prev, kr, [], cl, TODAY, seed=[], cmap=cmap, px_date="2026-12-11", bseed=[], bsmall=F.kr_prev_bonus_small(prev))
    assert [ep for ep, _p in cl.calls] == ["list.json"] * 2 and info["bonus"]["small"]["calls"] == 2 and info["bonus"]["small"]["to"] == "2026-10-19"
    assert info["bonus"]["cap"] == 10 and log.has("!!", "한도가 10회로 줄어 공시 찾기는 2회까지만")
    monkeypatch.setattr(F, "kr_bonus_day_cap", lambda *a, **k: 4)
    cl = Dart()
    _rows, info = F.kr_splits_fields(prev, kr, [], cl, TODAY, seed=[], cmap=cmap, px_date="2026-12-11", bseed=[], bsmall=F.kr_prev_bonus_small(prev))
    assert cl.calls == [] and info["bonus"]["small"]["to"] == "2026-10-01" and log.has("줄어든 한도 4회는 큰 무상증자 확인에")
    # 시간: 시계가 부를 때마다 250초씩 가요 (보통 날의 한도 100)
    monkeypatch.undo()
    log = K.Log(monkeypatch)
    big = dict(F.load_kr_bonus_seed()[0])
    kr2 = K.kr_rows("111110", big["t"])
    cmap2 = {"111110": "C1", big["t"]: "C9"}
    ticks = iter(range(0, 10 ** 6, 250))
    cl = Dart()
    _rows, info = F.kr_splits_fields(prev, kr2, [], cl, TODAY, seed=[], cmap=cmap2, px_date="2026-12-11", bseed=[big], bsmall=F.kr_prev_bonus_small(prev),
                                     bonus_clock=lambda: next(ticks))
    assert [ep for ep, _p in cl.calls] == ["list.json"] * 2 and all("corp_code" not in p for _ep, p in cl.calls)
    assert info["bonus"]["small"]["to"] == "2026-10-19" and info["bonus"]["wait"] == 1 and info["bonus"]["new"] == []
    assert log.has("멈춤: 무상증자 시간 상한 600초") and log.has("!!", "시간 상한")


def test_the_scan_skips_decisions_it_would_drop_and_logs_a_replaced_one(log):
    """NIT 4: 공시 찾기가 1.5% 이하인 결정 · 상장예정일 뒤 40일이 이미 지난 결정은 적지 않아요 (세어 남겨요 · 다음 실행이 '버림 … 사람이 보세요' 로 크게
    남기지 않게) · 그런 늦은 결정도 같은 종목의 앞 결정은 지워요. NIT 3: 같은 종목의 앞 결정을 더 늦은 결정으로 바꾸면 남겨요."""
    corp_of = {"C1": ["111110"], "C2": ["222220"], "C4": ["333330"]}
    fl = [filing("20261202000100", "C1", "주요사항보고서(무상증자결정)"), filing("20261202000200", "C2", "주요사항보고서(무상증자결정)"),
          filing("20261203000300", "C4", "주요사항보고서(무상증자결정)"), filing("20261204000400", "C1", "[기재정정]주요사항보고서(무상증자결정)")]
    decs = {"20261202000100": ("fricDecsn.json", dec_row("20261202000100", "C1", 0.05, 5e4, 1e6, "2026-12-24", "2027-01-15")),
            "20261202000200": ("fricDecsn.json", dec_row("20261202000200", "C2", 0.01, 1e4, 1e6, "2026-12-24", "2027-01-15")),
            "20261203000300": ("fricDecsn.json", dec_row("20261203000300", "C4", 0.05, 5e4, 1e6, "2026-09-01", "2026-09-20")),
            "20261204000400": ("fricDecsn.json", dec_row("20261204000400", "C1", 0.03, 3e4, 1e6, "2026-12-24", "2027-01-15"))}
    st = {"to": "2026-12-01", "dec": [["222220", "20261120000001", "2026-12-20", "2027-01-10"]], "seen": []}
    used, st2, rec = F.kr_bonus_scan(Dart(filings=fl, decs=decs), corp_of, TODAY, st, 100)
    assert st2["dec"] == [["111110", "20261204000400", "2026-12-24", "2027-01-15"]]
    assert rec["tiny"] == 1 and rec["old"] == 1 and rec["found"] == 2 and used == 2 + 4
    assert log.has("적지 않은 결정 2", "1.5% 이하 1", "상장 뒤 40일 지남 1", "222220 ×1.0100", "333330 ×1.0500 상장 2026-09-20")
    assert log.has("같은 종목의 앞 결정을 더 늦은 결정으로 바꿈 2", "111110 20261202000100 → 20261204000400",
                   "222220 20261120000001 → 20261202000200 (늦은 결정은 적지 않아요)")
    out = F.kr_bonus_small_out(st2, rec, TODAY)
    assert out["tiny"] == 1 and out["old"] == 1
    got, keep, n = F.kr_bonus_small_cands(st2, "2026-12-11", TODAY, fetch=lambda c, k: 1 / 0)
    assert got == [] and keep == st2["dec"] and "gone" not in n and not log.has("버림")


def ratio_texts(xs):
    data = {"xs": xs}
    if "p" in ON._B and not os.path.isdir(ON._B["p"]):
        ON._B.pop("p")
    try:
        return ON.node("""
          const old = (r) => Number(r).toLocaleString('ko-KR', { maximumFractionDigits: 2 });
          out = data.xs.map((x) => [S.ratioText(x), old(x)]);
        """, data)
    finally:
        if "p" in ON._B:
            shutil.rmtree(ON._B.pop("p"), ignore_errors=True)


@ON.need_node
def test_the_app_writes_a_small_x_and_every_other_ratio_exactly_as_the_row_holds_it():
    """#240 리뷰 SHOULD 2 (2.0 · src/v2/splitline.js ratioText · 숫자 꼴이지 새 문구가 아니에요): 작은 x 는 0 으로 반올림하지 않아요 (0.023 은 예전
    '0.02' 대신 '0.023'). 2026-12-14 부터 (tests/test_v2_ratio_text.py): 유효숫자 셋 · 소수 둘째 자리로도 자르지 않고 줄의 수 그대로, 끝의 0 없이
    (0.0217391 은 '0.0217' 대신 '0.0217391', 0.6616554 는 '0.66' 대신 '0.6616554'). 2,000개 (분할 · 병합 · 큰 무상증자의 수) 도 줄의 수 그대로."""
    small = [(0.0217391, "0.0217391"), (0.05, "0.05"), (0.0175, "0.0175"), (0.023, "0.023"), (1.04 - 1, "0.04"), (0.015, "0.015"), (0.0999, "0.0999"),
             (0.0209218, "0.0209218"), (0.0588235, "0.0588235"), (0.0869867, "0.0869867"), (1.0499999 - 1, "0.0499999")]
    rnd = random.Random(240)
    big = [0.1, 1.1 - 1, 0.3, 0.5, 1, 1.5, 2, 4, 10, 0.6616554, 1234.5, 0.1003501, 0.1006894] + [round(rnd.uniform(0.1, 50), rnd.randint(0, 8)) for _ in range(2000)]
    big = [x for x in big if x >= 0.1]
    got = ratio_texts([x for x, _ in small] + big)
    assert [g[0] for g in got[:len(small)]] == [t for _, t in small]
    want = [format(Decimal(f"{x:.10f}").normalize(), ",f") for x in big]       # 줄의 수 그대로 (1.1 − 1 의 0.10000000000000009 는 '0.1')
    assert [g[0] for g in got[len(small):]] == want, [(x, g[0], w) for x, g, w in zip(big, got[len(small):], want) if g[0] != w][:5]
    assert sum(new != old for new, old in got[len(small):]) > 1000                # 예전 (소수 둘째 자리) 과 다른 것이 많아요: 반올림이 사라졌어요
    assert len(got) - len(small) == len(big) >= 2000
