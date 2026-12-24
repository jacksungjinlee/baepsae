# -*- coding: utf-8 -*-
"""(2026-12-24) 사업보고서의 부채총계 · 자본총계는 재무상태표의 표준 계정 코드 줄 먼저, 없으면 이름 (네트워크 없음).

2026-12-23 발행본의 종목 순위 바탕 회사 중 부채비율(debt = 부채총계 ÷ 자본총계 × 100)이 빈 회사가 많았어요: 사업보고서를 읽는 규칙이
이름이 정확히 '부채총계' · '자본총계'인 줄만 찾았는데, 회사마다 이름이 달라요 ('부채 합계' · '총부채' · '합계' · '부채' · '기말자본' · '자본').
줄의 표준 계정 코드(ifrs-full_Liabilities · ifrs-full_Equity)는 그대로예요.

픽스처 tests/fixtures/dart_bs_totals_samples.json 은 2026-12-24 에 받은 실제 2025년 연결 사업보고서(fnlttSinglAcntAll) 응답에서
재무상태표의 합계 줄 · 손익 줄 · 자본변동표의 '자본총계' 줄(처음 셋)만 옮긴 거예요. 인증키는 응답에 없어요.
"""
import copy
import datetime as dt
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402

with open(os.path.join(ROOT, "tests", "fixtures", "dart_bs_totals_samples.json"), encoding="utf-8") as _f:
    ST = json.load(_f)["statements"]

NO_ID = "-표준계정코드 미사용-"


def rows(t):
    return copy.deepcopy(ST[f"{t}|2025|11011|CFS"]["rows"])


def row_of(rs, aid, sj="BS"):
    return next(r for r in rs if r["sj_div"] == sj and r["account_id"] == aid)


def eok(won):
    return round(won / 1e8, 1)


# ── 1. 실제 재무제표: 이름이 달라도 표준 코드 줄로 읽어요 ─────────────────
# (코드, 부채 줄 이름, 자본 줄 이름, 부채총계 억원, 자본총계 억원, 부채비율 %) — 값은 응답의 thstrm_amount 그대로 (원 → 억원)
REAL = [
    ("006400", "부채 합계", "자본총계", 186852.3, 235701.1, 79.0),      # 삼성SDI
    ("101360", "합계", "자본총계", 2510.6, 2136.9, 117.0),              # 에코앤드림
    ("066970", "부채총계", "기말자본", 24572.8, 6768.2, 363.0),         # 엘앤에프
    ("004170", "총부채", "자본총계", 92609.8, 65723.7, 141.0),          # 신세계
    ("005440", "부채", "자본", 31836.7, 73064.6, 44.0),                 # 현대지에프홀딩스
    ("005930", "부채총계", "자본총계", 1306217.7, 4363203.4, 30.0),     # 삼성전자 (이름이 표준: 예전과 같아요)
]


@pytest.mark.parametrize("t,li_nm,eq_nm,li,eq,debt", REAL)
def test_real_statements_read_both_totals_by_the_standard_code(t, li_nm, eq_nm, li, eq, debt):
    rs = rows(t)
    assert row_of(rs, "ifrs-full_Liabilities")["account_nm"] == li_nm and row_of(rs, "ifrs-full_Equity")["account_nm"] == eq_nm
    out = F.parse_dart_list(rs)
    assert out["_fin"]["li"] == li and out["_fin"]["eq"] == eq
    assert out["debt"] == debt == round(li * 1e8 / (eq * 1e8) * 100, 0)          # 뜻은 그대로: 부채총계 ÷ 자본총계 × 100
    assert out["_inc"]["bs"] == {"li": "id", "eq": "id"}                          # 늘 써요 (다시 받기 표시)


def test_the_old_rule_missed_exactly_the_renamed_lines():
    """예전 규칙(이름이 정확히 '부채총계' · '자본총계')이 못 읽던 줄 — 이 회사들의 부채비율이 비었어요. 이름이 표준인 회사는 같은 값이에요."""
    for t, li_nm, eq_nm, li, eq, _ in REAL:
        rs = rows(t)
        old_li, old_eq = F.bs_total_old(rs, "li"), F.bs_total_old(rs, "eq")
        assert (old_li is None) == (li_nm != "부채총계"), t
        if old_li is not None:
            assert eok(old_li) == li
        if eq_nm == "자본총계":
            assert eok(old_eq) == eq, t                     # BS 의 자본총계 줄이 자본변동표 줄보다 먼저 와요
        else:
            assert old_eq is None, t
        assert "old" not in F.parse_dart_list(rs)["_inc"]["bs"]


def test_blank_amounts_stay_blank():
    """제너셈 (2025년 사업보고서 · 연결 · 별도 모두): 올해 · 지난해 재무상태표 값이 응답에서 빈 칸이에요. 지어내지 않아요."""
    rs = rows("217190")
    assert row_of(rs, "ifrs-full_Liabilities")["thstrm_amount"] == "" and row_of(rs, "ifrs-full_Equity")["thstrm_amount"] == ""
    out = F.parse_dart_list(rs)
    assert out["_fin"]["li"] is None and out["_fin"]["eq"] is None and "debt" not in out
    assert out["_inc"]["bs"] == {"li": None, "eq": None}


# ── 2. 이름 규칙 (코드 줄이 없을 때) ─────────────────────────────────────
def test_without_the_code_the_name_is_read_with_spaces_removed():
    rs = rows("006400")
    row_of(rs, "ifrs-full_Liabilities")["account_id"] = NO_ID                    # '부채 합계' → 띄어쓰기 빼면 '부채합계'
    assert F.bs_total(rs, "li") == (18685225421089.0, "부채합계")
    out = F.parse_dart_list(rs)
    assert out["_fin"]["li"] == 186852.3 and out["debt"] == 79.0 and out["_inc"]["bs"]["li"] == "부채합계"


def test_without_the_code_the_plain_names_are_read():
    rs = rows("006400")
    r = row_of(rs, "ifrs-full_Liabilities")
    r["account_id"], r["account_nm"] = NO_ID, "부채합계"
    assert F.bs_total(rs, "li") == (18685225421089.0, "부채합계")
    r["account_nm"] = "부채총계"
    assert F.bs_total(rs, "li") == (18685225421089.0, "부채총계")
    e = row_of(rs, "ifrs-full_Equity")
    e["account_id"], e["account_nm"] = NO_ID, "자본 합계"
    assert F.bs_total(rs, "eq") == (23570113159830.0, "자본합계")
    r["account_nm"] = "총부채"                                                    # 코드도 없고 이름도 다르면 찾지 않아요 (지어내지 않음)
    assert F.bs_total(rs, "li") == (None, None) and "debt" not in F.parse_dart_list(rs)


def test_the_code_comes_before_the_name():
    """코드 줄과 이름 줄이 다르면 코드 줄 (앞에 오는 이름 줄이 있어도)."""
    rs = rows("004170")                                                          # 신세계: 코드 줄 이름 '총부채'
    fake = dict(row_of(rs, "ifrs-full_CurrentLiabilities"), account_nm="부채총계")  # 코드 없는 듯 이름만 '부채총계' 인 줄을 앞에
    fake["account_id"] = NO_ID
    rs.insert(0, fake)
    assert F.bs_total(rs, "li") == (9260975386061.0, "id")
    assert F.parse_dart_list(rs)["_inc"]["bs"]["old"] == ["li"]                  # 예전 규칙은 그 이름 줄을 읽었을 거예요 → 로그


def test_a_blank_code_row_is_passed_over_like_the_old_rule_did():
    rs = rows("066970")                                                          # 엘앤에프: 자본 코드 줄 '기말자본'
    blank = dict(row_of(rs, "ifrs-full_Equity"), thstrm_amount="")
    rs.insert(0, blank)
    assert F.bs_total(rs, "eq") == (676823890646.0, "id")


# ── 3. '부채및자본총계' · 자본변동표는 쓰지 않아요 ────────────────────────────
@pytest.mark.parametrize("name", ["부채 및 자본총계", "부채및자본총계"])
def test_liabilities_and_equity_is_never_read_as_liabilities(name):
    rs = [r for r in rows("006400") if r["account_id"] != "ifrs-full_Liabilities"]   # 부채 합계 줄이 없는 응답
    tot = row_of(rs, "ifrs-full_EquityAndLiabilities")
    assert tot["account_nm"] == "부채 및 자본총계"
    tot["account_nm"] = name
    assert F.bs_total(rs, "li") == (None, None)
    tot["account_id"] = NO_ID
    assert F.bs_total(rs, "li") == (None, None)
    tot["account_id"] = "ifrs-full_Liabilities"                                  # 코드를 잘못 단 줄이어도 이름에 '자본'이 들면 빼요
    assert F.bs_total(rs, "li") == (None, None)
    out = F.parse_dart_list(rs)
    assert out["_fin"]["li"] is None and "debt" not in out


def test_equity_and_liabilities_is_never_read_as_equity():
    rs = [r for r in rows("005440") if r["account_id"] != "ifrs-full_Equity"]   # 현대지에프홀딩스: '자본과 부채'
    tot = row_of(rs, "ifrs-full_EquityAndLiabilities")
    assert tot["account_nm"] == "자본과 부채"
    tot["account_id"] = "ifrs-full_Equity"
    assert F.bs_total(rs, "eq") == (None, None)


def test_the_equity_changes_statement_is_never_read_as_equity():
    """자본변동표(SCE)의 '자본총계' 줄은 자본 구성 요소별 값이에요 (삼성SDI 의 첫 줄은 지배기업 소유주 몫 21조 4,429억). 예전 규칙은 이름만 보고
    어느 표든 첫 줄을 읽었어요: 재무상태표의 자본 줄 이름이 다르면 그 줄을 읽었을 거예요."""
    rs = [r for r in rows("006400") if not (r["sj_div"] == "BS" and r["account_id"] == "ifrs-full_Equity")]
    sce = [r for r in rs if r["sj_div"] == "SCE"]
    assert sce and sce[0]["account_nm"] == "자본총계" and sce[0]["thstrm_amount"] == "21442873795141"
    assert F.bs_total(rs, "eq") == (None, None)
    out = F.parse_dart_list(rs)
    assert out["_fin"]["eq"] is None and "debt" not in out
    assert F.bs_total_old(rs, "eq") == 21442873795141.0 and out["_inc"]["bs"]["old"] == ["eq"]   # 로그가 크게 말해요


def test_a_liabilities_name_outside_the_balance_sheet_is_not_read():
    rs = [r for r in rows("006400") if r["account_id"] != "ifrs-full_Liabilities"]
    other = dict(row_of(rs, "ifrs-full_CurrentLiabilities"), sj_div="SCE", account_nm="부채총계", account_id=NO_ID)
    rs.append(other)
    assert F.bs_total(rs, "li") == (None, None)


# ── 4. 캐시: 그 전 해석으로 부채총계나 자본총계 없이 저장된 항목만 한 번 다시 받기 ───────────
def old_cache(d, drop=("li",)):
    """새 해석 결과를 2026-12-24 전 해석처럼 (bs 칸 없음 · 그 값 없음)."""
    d = copy.deepcopy(d)
    d["_inc"].pop("bs")
    for k in drop:
        d["_fin"][k] = None
    d.pop("debt", None)
    return d


def test_needs_bs_totals_picks_only_old_entries_without_a_total():
    new = F.parse_dart_list(rows("006400"))
    assert F.needs_bs_totals(old_cache(new)) and F.needs_bs_totals(old_cache(new, ("eq",)))
    assert not F.needs_bs_totals(old_cache(new, ()))                             # 둘 다 있었어요
    assert not F.needs_bs_totals(new)                                            # 새 해석
    blank = F.parse_dart_list(rows("217190"))
    assert blank["_fin"]["li"] is None and not F.needs_bs_totals(blank)          # 새 해석으로도 빈 칸: 다시 받지 않아요
    assert not F.needs_bs_totals({"_inc": {"src": {}}, "_cap": {"cs3": [1.0, 1.0, 1.0]}})   # 재무제표 값이 없던 항목 (연결 → 별도 그대로)
    assert not F.needs_bs_totals(None) and not F.needs_bs_totals({"_fin": {"li": None}})


def test_backlog_and_targets_count_both_statements_of_both_years():
    new = F.parse_dart_list(rows("006400"))
    e = lambda d, **x: {"st": "000", "at": "2026-11-08", "d": d, **x}       # noqa: E731
    entries = {"C1|2025|11011|CFS": e(old_cache(new)), "C2|2025|11011|OFS": e(old_cache(new, ("eq",))),
               "C3|2024|11011|CFS": e(old_cache(new)), "C4|2025|11011|CFS": e(old_cache(new, ())), "C5|2025|11011|CFS": e(new),
               "C6|2023|11011|CFS": e(old_cache(new)), "C7|2026|11012|CFS": e(old_cache(new)), "C8|2025|11011|CFS": {"st": "013", "at": "2026-11-08", "d": None}}
    today = dt.date(2026, 12, 24)
    assert F.bs_totals_backlog(entries, (2025, 2024), today) == 3
    assert F.bs_totals_targets(entries, (2025, 2024), today) == frozenset({("C1", 2025), ("C2", 2025), ("C3", 2024)})
    entries["C1|2025|11011|CFS"]["rpTry"] = "2026-12-20"                         # 지난번 다시 받기에 '없음' 답: 7일 뒤에
    assert F.bs_totals_backlog(entries, (2025, 2024), today) == 2


class FakeDart:
    """client.report 를 흉내 내요: 받은 redo 목록을 적어 두고 저장된 항목을 돌려줘요."""
    def __init__(self, bal=None, cfs=True):
        self.redos, self.cfs = [], cfs
        if bal is not None:
            self.bs_redo_ev = bal

    def report(self, endpoint, corp, year, reprt, tag, parse, extra=None, redo=None):
        self.redos.append((corp, year, tag, [t for t, _ in redo]))
        if tag == "CFS" and not self.cfs:
            return None
        return {"_fin": {"li": 1.0, "eq": 1.0}, "_inc": {}}


def test_the_annual_read_asks_again_only_for_picked_statements():
    base = [F.CAP_REDO_TAG, F.OWN_REDO_TAG, F.NIO_REDO_TAG]
    c = FakeDart(frozenset({("00000001", 2025)}))
    F.dart_financials(c, "00000001", 2025)
    F.dart_financials(c, "00000001", 2024)
    F.dart_financials(c, "00000002", 2025)
    assert [r[3] for r in c.redos] == [base + [F.BS_REDO_TAG], base, base]
    c = FakeDart(frozenset({("00000001", 2025)}), cfs=False)                     # 별도 재무제표 회사: 별도 항목도
    F.dart_financials(c, "00000001", 2025)
    assert [(r[2], r[3][-1]) for r in c.redos] == [("CFS", F.BS_REDO_TAG), ("OFS", F.BS_REDO_TAG)]
    c = FakeDart()                                                               # 대상이 없는 실행: 예전과 같아요
    F.dart_financials(c, "00000001", 2025)
    assert c.redos[0][3] == base


def test_an_old_entry_without_total_liabilities_is_fetched_once(tmp_path, monkeypatch):
    monkeypatch.delenv("BAEPSAE_AUTO_RUN", raising=False)
    calls = []

    def get(self, endpoint, params, timeout=25):
        calls.append((params["corp_code"], params["bsns_year"], params.get("fs_div")))
        with self.lock:
            self.status["000"] += 1
        return {"status": "000", "list": rows("006400")}
    monkeypatch.setattr(F.DartClient, "get", get)
    path = str(tmp_path / "c.json.gz")
    c = F.DartClient("k", today=dt.date(2026, 12, 24), path=path)
    new = F.parse_dart_list(rows("006400"))
    c.entries["C1|2025|11011|CFS"] = {"st": "000", "at": "2026-11-08", "d": old_cache(new), "rp": F.CAP_REDO_TAG}      # 삼성SDI 처럼
    c.entries["C2|2025|11011|CFS"] = {"st": "000", "at": "2026-11-08", "d": old_cache(new, ()), "rp": F.CAP_REDO_TAG}  # 둘 다 있었어요
    c.entries["C3|2025|11011|CFS"] = {"st": "000", "at": "2026-11-08", "d": old_cache(new), "rp": F.CAP_REDO_TAG}      # 이번 실행이 쓰지 않음
    assert F.bs_totals_backlog(c.entries, (2025, 2024), c.today) == 2
    c.bs_redo_ev = F.bs_totals_targets(c.entries, (2025, 2024), c.today)
    d1, d2 = F.dart_financials(c, "C1", 2025), F.dart_financials(c, "C2", 2025)
    assert calls == [("C1", "2025", "CFS")]
    assert d1["debt"] == 79.0 and d1["_fin"]["li"] == 186852.3 and d1["_inc"]["bs"] == {"li": "id", "eq": "id"}
    assert "debt" not in d2 and "bs" not in d2["_inc"]                           # 캐시 그대로 (90일 재확인 때 새 해석으로)
    assert c.redo_tags[F.BS_REDO_TAG] == 1 and c.redone_tags[F.BS_REDO_TAG] == 1
    assert "부채총계 · 자본총계 다시 읽기 1건 시도 (실행당 최대 800): 새로 읽음 1" in c.summary()
    assert F.bs_totals_backlog(c.entries, (2025, 2024), c.today) == 1            # C3 (쓰지 않은 항목)
    c.save()
    c2 = F.DartClient("k", today=dt.date(2026, 12, 25), path=path)
    c2.bs_redo_ev = F.bs_totals_targets(c2.entries, (2025, 2024), c2.today)
    assert F.dart_financials(c2, "C1", 2025)["debt"] == 79.0 and len(calls) == 1   # 한 번만


def test_a_full_run_never_counts_a_backlog():
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    i = src.index("def enrich_with_dart(")
    body = src[i:src.index("\ndef ", i + 10)]
    assert 'bal0 = bs_totals_backlog(client.entries, (year, year - 1), today) if client.mode != "full" else 0' in body
    assert "client.bs_redo_ev = bs_totals_targets(client.entries, (year, year - 1), today)" in body
    assert "bs_totals_log(bs_by)" in body


# ── 5. 로그: 어떻게 읽었는지 회사 수로 ─────────────────────────────────────
def test_the_log_counts_each_source(monkeypatch):
    lines = []
    monkeypatch.setattr(F, "log", lambda *a: lines.append(" ".join(str(x) for x in a)))
    new = F.parse_dart_list(rows("006400"))
    rs = rows("006400")
    row_of(rs, "ifrs-full_Liabilities")["account_id"] = NO_ID
    by_name = F.parse_dart_list(rs)
    blank = F.parse_dart_list(rows("217190"))
    rs = [r for r in rows("006400") if not (r["sj_div"] == "BS" and r["account_id"] == "ifrs-full_Equity")]
    sce = F.parse_dart_list(rs)
    bs_by = {"006400": ("삼성SDI", new["_inc"]["bs"], True, True),
             "A00001": ("가", by_name["_inc"]["bs"], True, True),
             "217190": ("제너셈", blank["_inc"]["bs"], False, False),
             "A00002": ("나", sce["_inc"]["bs"], True, False),
             "A00003": ("다", None, True, True),                                 # 캐시의 예전 해석 (둘 다 이름으로 읽었어요)
             "A00004": ("라", None, False, True)}                                # 예전 해석에 부채총계 없음 (다시 받기 대상)
    cnt = F.bs_totals_log(bs_by)
    assert (cnt["li:id"], cnt["li:부채합계"], cnt["li:부채총계"], cnt["li:none"], cnt["li:old"], cnt["li:oldNone"]) == (2, 1, 0, 1, 1, 1)
    assert (cnt["eq:id"], cnt["eq:none"], cnt["eq:old"], cnt["eq:oldNone"]) == (2, 2, 2, 0)
    head = lines[0]
    assert head.startswith("· 부채총계 · 자본총계 줄 (사업보고서 6곳")
    assert "부채총계 — 표준 코드 2 · 이름 '부채총계' 0 · 이름 '부채합계' 1 · 없음 1 · 캐시의 예전 해석(이름 '부채총계'만) 1 · 예전 해석에 없음(다시 받기 대상) 1" in head
    assert "자본총계 — 표준 코드 2 · 이름 '자본총계' 0 · 이름 '자본합계' 0 · 없음 2" in head
    assert lines[1].startswith("· 새 해석으로도") and "217190 제너셈" in lines[1] and "A00002 나" in lines[1]
    assert lines[2].startswith("  !! 예전 이름 규칙") and "자본총계 1곳 (A00002 나)" in lines[2]
    lines.clear()
    F.bs_totals_log({"006400": ("삼성SDI", new["_inc"]["bs"], True, True)})
    assert lines[2].startswith("· 예전 이름 규칙") and lines[2].endswith(": 0")


# ── 6. (#294 리뷰 S2) 두 번째 눈: 자산 = 부채 + 자본 (로그만) ─────────────────────────
@pytest.mark.parametrize("t", [x[0] for x in REAL])
def test_every_real_statement_balances(t):
    out = F.parse_dart_list(rows(t))
    assert out["_inc"]["bsSum"] == {"st": "ok"}
    a = F._num(row_of(rows(t), "ifrs-full_Assets")["thstrm_amount"])
    assert abs(a - out["_fin"]["li"] * 1e8 - out["_fin"]["eq"] * 1e8) < 2e7       # 억원으로 반올림한 값으로도 맞아요


def test_blank_totals_skip_the_check():
    assert F.parse_dart_list(rows("217190"))["_inc"]["bsSum"]["st"] == "na"          # 제너셈: 셋 다 빈 칸
    rs = [r for r in rows("006400") if r["account_id"] != "ifrs-full_Assets"]
    assert F.parse_dart_list(rs)["_inc"]["bsSum"]["st"] == "na"                       # 자산총계 줄이 없으면 건너뛰어요 (지어내지 않음)
    rs = [r for r in rows("006400") if r["account_id"] != "ifrs-full_Liabilities"]
    assert F.parse_dart_list(rs)["_inc"]["bsSum"]["st"] == "na"


def test_assets_are_read_code_first_then_by_name():
    rs = rows("006400")
    a = row_of(rs, "ifrs-full_Assets")
    assert a["account_nm"] == "자산 합계"
    assert F.bs_total(rs, "as") == (42255338580919.0, "id")
    a["account_id"] = NO_ID                                                       # 코드가 없어도 이름 '자산 합계' → '자산합계'
    assert F.bs_total(rs, "as") == (42255338580919.0, "자산합계")
    assert F.parse_dart_list(rs)["_inc"]["bsSum"]["st"] == "ok"


def test_equity_read_from_the_owners_row_is_caught_but_not_changed():
    """코드를 지배기업 소유주지분 줄에 잘못 달면 자본총계가 그 값이 돼요: 차이 = 비지배지분. 크게 알리지만 실리는 값은 읽은 그대로예요 (로그만)."""
    rs = rows("006400")
    tot, own = row_of(rs, "ifrs-full_Equity"), row_of(rs, "ifrs-full_EquityAttributableToOwnersOfParent")
    tot["account_id"], own["account_id"] = NO_ID, "ifrs-full_Equity"
    tot["account_nm"] = "자본 총액"                                                # 이름으로도 걸리지 않게
    out = F.parse_dart_list(rs)
    a, li, eo, e = (F._num(row_of(rows("006400"), k)["thstrm_amount"])
                    for k in ("ifrs-full_Assets", "ifrs-full_Liabilities", "ifrs-full_EquityAttributableToOwnersOfParent", "ifrs-full_Equity"))
    assert out["_fin"]["eq"] == eok(eo) and out["debt"] == round(li / eo * 100, 0)    # 값은 그대로 (관문 · 발행은 바뀌지 않아요)
    bs = out["_inc"]["bsSum"]
    assert bs["st"] == "miss" and bs["gap"] == int(e - eo) and bs["gap"] > 0
    assert bs["gapP"] == round((a - li - eo) / a * 100, 3)


def test_liabilities_read_from_a_subtotal_is_caught():
    rs = rows("004170")                                                          # 신세계: 코드 줄 '총부채'
    tot, cur = row_of(rs, "ifrs-full_Liabilities"), row_of(rs, "ifrs-full_CurrentLiabilities")
    tot["account_id"], cur["account_id"] = NO_ID, "ifrs-full_Liabilities"         # 유동부채(소계)에 코드가 잘못 달림
    rs.remove(cur)
    rs.insert(0, cur)
    out = F.parse_dart_list(rs)
    assert out["_inc"]["bsSum"]["st"] == "miss" and out["_inc"]["bsSum"]["gap"] > 0


def test_the_tolerance_is_one_unit_of_a_million_won_filer():
    assert F.BS_SUM_TOL == 1_000_000
    assert F.bs_sum_check(10_000_000_000, 4_000_000_000, 6_000_000_000) == ("ok", 0)
    assert F.bs_sum_check(10_000_000_000, 4_000_000_000, 5_999_999_000) == ("ok", 1_000)            # 천원 단위 회사의 반올림 (038110)
    assert F.bs_sum_check(10_000_000_000, 4_000_000_000, 5_999_000_000) == ("ok", 1_000_000)        # 백만원 단위의 한 단위
    assert F.bs_sum_check(10_000_000_000, 4_000_000_000, 5_998_999_999) == ("miss", 1_000_001)
    assert F.bs_sum_check(10_000_000_000, 4_000_000_000, 6_001_000_001) == ("miss", -1_000_001)
    assert F.bs_sum_check(None, 1.0, 1.0) == ("na", None) and F.bs_sum_check(1.0, None, 1.0)[0] == "na"
    assert F.bs_sum_check(1.0, 1.0, None)[0] == "na"


def test_the_log_counts_and_names_each_statement_that_misses(monkeypatch):
    lines = []
    monkeypatch.setattr(F, "log", lambda *a: lines.append(" ".join(str(x) for x in a)))
    ok = F.parse_dart_list(rows("006400"))["_inc"]
    rs = rows("006400")
    tot, own = row_of(rs, "ifrs-full_Equity"), row_of(rs, "ifrs-full_EquityAttributableToOwnersOfParent")
    tot["account_id"], tot["account_nm"], own["account_id"] = NO_ID, "자본 총액", "ifrs-full_Equity"
    bad = F.parse_dart_list(rs)["_inc"]
    na = F.parse_dart_list(rows("217190"))["_inc"]
    cnt = F.bs_totals_log({"006400": ("삼성SDI", ok["bs"], True, True, 2025, ok["bsSum"]), "A00001": ("가", bad["bs"], True, True, 2025, bad["bsSum"]),
                           "217190": ("제너셈", na["bs"], False, False, 2025, na["bsSum"]), "A00002": ("나", None, True, True, 2024, None),
                           "A00003": ("다", {"li": "id", "eq": "id"}, True, True)})        # bsSum 없는 해석 · 해 없는 4칸
    assert (cnt["sum:ok"], cnt["sum:miss"], cnt["sum:na"], cnt["sum:old"]) == (1, 1, 1, 2)
    assert "자산 = 부채 + 자본 (±100만원) — 맞음 1 · 어긋남 1 · 셋 중 빈 칸이 있어 건너뜀 1 · 확인하지 않은 해석(캐시) 2" in lines[0]
    loud = [x for x in lines if x.startswith("  !! 자산총계 ≠ 부채총계 + 자본총계")]
    assert len(loud) == 1 and "사업보고서 1곳: A00001 가 2025년 (자산 − 부채 − 자본 +" in loud[0] and "원 · 자산의 +" in loud[0]
    assert "006400" not in loud[0] and "217190" not in loud[0]
    lines.clear()
    F.bs_totals_log({"006400": ("삼성SDI", ok["bs"], True, True, 2025, ok["bsSum"])})
    assert not any("!! 자산총계" in x for x in lines)                              # 다 맞으면 큰 줄 없음


def test_the_run_passes_the_report_year_to_the_log():
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    assert 'fin_d.get("li") is not None, fin_d.get("eq") is not None, yr,\n                                 (inc or {}).get("bsSum"))' in src


# ── 7. (#294 리뷰 S3) 자본잠식 검사의 자본은 자본금과 같은 분기로 ─────────────────────────
with open(os.path.join(ROOT, "tests", "fixtures", "dart_q_equity_samples.json"), encoding="utf-8") as _f:
    QST = json.load(_f)["statements"]


def lnf_q3():
    """엘앤에프 2026 3분기 (실제 응답의 재무상태표 합계 줄): 자본 줄 이름이 '기말자본' → 분기 해석의 eq 는 빈 칸, bal 은 표준 코드로 있어요."""
    return F.parse_dart_quarter(copy.deepcopy(QST["066970|2026|11014|CFS"]["rows"]))


def test_bal_triple_order_is_assets_liabilities_equity():
    assert [aid for aid, _ in F._BAL_LINES] == ["ifrs-full_Assets", "ifrs-full_Liabilities", "ifrs-full_Equity"] and F._BAL_EQ == 2


def test_the_quarter_equity_of_a_renamed_row_is_used_for_capital_impairment():
    q = lnf_q3()
    assert q["eq"] is None and q["cs"] == 203.4 and q["bal"][2] == 747692094260.0
    fy = F.parse_dart_list(rows("066970"))["_fin"]
    assert fy["eq"] == 6768.2
    b = {k: q[k] for k in ("cs", "bal", "eqo", "ca", "cl") if q.get(k) is not None}
    assert F.imp_equity(b, fy) == (7476.9, "qbal")                                 # 2025 말 6,768.2억 대신 2026-09-30 의 7,476.9억
    assert F.imp_equity(dict(b, eq=7000.0), fy) == (7000.0, "q")                    # 분기 이름 줄이 있으면 예전 그대로
    assert F.imp_equity({"cs": 203.4}, fy) == (6768.2, "fy")                        # 분기 bal 이 없으면 사업보고서 (예전 그대로)
    assert F.imp_equity(dict(b, bal=[1.0, 1.0, float("nan")]), fy) == (6768.2, "fy")   # 유한한 값만
    assert F.imp_equity(dict(b, bal=[1.0, 1.0, None]), fy) == (6768.2, "fy")
    assert F.imp_equity(dict(b, bal=[1.0, 1.0]), fy) == (6768.2, "fy")             # 세 칸이 아니면 쓰지 않아요
    assert F.imp_equity({}, {}) == (None, None) and F.imp_equity(None, None) == (None, None)


def corp_of(fin, monkeypatch=None, t="000100", nk="가"):
    base = {"cls": "kr", "price": 1000.0, "cap": 1.0, "shr": 1_000_000, "t": t, "nk": nk, "s": "chem", "ind": "chem"}
    return F.build_corp([base], {t: fin}, "2026-12-24")["companies"][0]


def test_capital_impairment_compares_the_same_quarter(monkeypatch):
    lines = []
    monkeypatch.setattr(F, "log", lambda *a: lines.append(" ".join(str(x) for x in a)))
    q = lnf_q3()
    lnf = {"ni": [1.0, 1.0, 1.0], "cs": 201.2, "eq": 6768.2, "bs2": {k: q[k] for k in ("cs", "bal", "ca", "cl") if q.get(k) is not None}}
    c = corp_of(lnf, t="066970", nk="엘앤에프")
    assert "imp" in c["flRan"] and "imp" not in (c.get("fl") or {})               # 엘앤에프: 자본잠식 아님 (7,476.9억 > 203.4억)
    line = next(x for x in lines if x.startswith("· 자본잠식 검사의 자본총계"))
    assert "그 분기의 표준 코드 줄(bs2.bal · 이름이 달라서) 1곳 (066970 엘앤에프)" in line and "사업보고서 0곳" in line
    # 분기 자본이 자본금 아래로 내려갔는데 그 줄 이름만 다르면: 사업보고서의 좋은 값이 아니라 그 분기 값으로 경고해요
    sink = {"ni": [1.0, 1.0, 1.0], "cs": 100.0, "eq": 500.0, "bs2": {"cs": 100.0, "bal": [900e8, 850e8, 50e8]}}
    c = corp_of(sink)
    assert c["fl"]["imp"] == 1 and "imp" in c["flRan"]
    c = corp_of(dict(sink, bs2={"cs": 100.0}))                                     # 분기 bal 이 없으면 사업보고서 (예전 그대로)
    assert "imp" in c["flRan"] and "imp" not in (c.get("fl") or {})
    c = corp_of(dict(sink, bs2={"cs": 100.0, "eq": 80.0, "bal": [900e8, 850e8, 50e8]}))   # 분기 이름 줄이 있으면 그 값 (예전 그대로)
    assert c["fl"]["imp"] == 1
