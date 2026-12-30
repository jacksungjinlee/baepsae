# -*- coding: utf-8 -*-
"""2026-12-30 (틀린 숫자 10): 분기의 재무제표 종류가 바뀐 회사 (종속회사가 없어져 2026 분기 보고서에 별도만 있는 12월 결산 회사).

여기서 보는 것 (네트워크 없음 · 더한 시험만):
- 스위치가 꺼져 있으면 (KR_Q_OTHER_KIND = False): 예전처럼 연결이 있던 마지막 분기에 머물고, 이름 붙은 로그 줄이 그 회사와 까닭을 적고, corp.json
  bqLag 에 DART 에 있는 더 새 분기를 적어요. 별도는 그 분기의 마감 뒤 매일 다시 묻기 창이 끝난 뒤에만, 회사마다 한 번 물어요 (창 안에서는 묻지
  않아요 · 12월 결산이 아닌 회사는 묻지 않아요 · 실행당 한도).
- 켜면: TTM 이 모두 별도 (별도 사업보고서 + 별도 2026 누적 − 별도 2025 같은 분기 누적) · bq 는 그 분기 · fsQ "OFS" · EPS · BPS · 유동비율이 별도 ·
  ROE 는 사업보고서 그대로 · 로그 '분기 연결→별도 전환'.
- 연결로 잘 내는 회사는 꺼도 켜도 같아요. 별도의 지난해 같은 분기가 없으면 예전처럼 연결 분기로 돌아가고 까닭을 적어요.
- dart_late_want 의 예외 (켜졌을 때만 별도도) · kr_q_nondec · q_lag_line 의 크게/조용히.
"""
import collections
import copy
import datetime as dt
import inspect
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402

D = dt.date
ANN, Q1, Q2, Q3 = "11011", "11013", "11012", "11014"
N = 150
SW = 140          # 연결 사업보고서 · 2026 2Q · 3Q 는 별도만 (경동도시가스 · 세종메디칼 같은 회사)
SW_NOPREV = 141   # 같지만 별도 2025 3Q 가 없어요 → 별도 TTM 을 만들 수 없음
PREV = 142        # 연결 2026 3Q 는 있지만 연결 2025 3Q 가 없어요 (쿼드메디슨 같은 회사)
NOFILE = 143      # 2026 3Q 를 아직 내지 않았어요 (두 재무제표 모두)
OFS_CO = 144      # 별도만 내는 회사 (늘 같아요)
NONDEC = 145      # 12월 결산이 아닌 회사 (3Q 가 아직 없어요 — 예상된 차이 · 묻지 않아요)

# 보고서마다 '몇 단위'인지 (연간 · 누적) — 연결과 별도는 단위 금액이 달라 TTM 이 어느 재무제표로 만들어졌는지 보여요
UNITS = {(2025, ANN): 4.0, (2024, ANN): 3.6, (2023, ANN): 3.2,
         (2026, Q1): 1.1, (2026, Q2): 2.2, (2026, Q3): 3.3,
         (2025, Q1): 1.0, (2025, Q2): 2.0, (2025, Q3): 3.0}
BASE = {"CFS": 100e8, "OFS": 60e8}


def rows(fs, y, r):
    u = BASE[fs] * UNITS[(y, r)]
    prev_u = BASE[fs] * UNITS.get((y - 1, r), UNITS[(y, r)])
    is_rows = [{"account_nm": "매출액", "sj_div": "IS", "thstrm_amount": str(u), "frmtrm_amount": str(prev_u),
                "bfefrmtrm_amount": str(prev_u * 0.9), "thstrm_add_amount": str(u)},
               {"account_nm": "영업이익", "sj_div": "IS", "thstrm_amount": str(u / 5), "frmtrm_amount": str(prev_u / 5),
                "bfefrmtrm_amount": str(prev_u / 6), "thstrm_add_amount": str(u / 5)},
               {"account_nm": "당기순이익", "sj_div": "IS", "thstrm_amount": str(u / 10), "frmtrm_amount": str(prev_u / 10),
                "bfefrmtrm_amount": str(prev_u / 12), "thstrm_add_amount": str(u / 10)}]
    # 재무상태표: 연결은 유동비율 50% (경고) · 별도는 300% — 어느 재무제표의 분기 재무상태표인지 보여요
    ca, cl = (1.0, 2.0) if fs == "CFS" else (3.0, 1.0)
    bs = [{"account_nm": "자본총계", "sj_div": "BS", "thstrm_amount": str(BASE[fs] * 5)},
          {"account_nm": "부채총계", "sj_div": "BS", "thstrm_amount": str(BASE[fs] * 2)},
          {"account_nm": "유동자산", "sj_div": "BS", "thstrm_amount": str(BASE[fs] * ca)},
          {"account_nm": "유동부채", "sj_div": "BS", "thstrm_amount": str(BASE[fs] * cl)},
          {"account_nm": "자본금", "sj_div": "BS", "thstrm_amount": str(5e8)}]
    return is_rows + bs


def has(i, fs, y, r):
    """가짜 DART: 회사 i 가 (y, r) 보고서를 재무제표 fs 로 냈는지 (오늘 2026-12-30 기준 · 모든 마감이 지났어요)."""
    if i == OFS_CO:
        return fs == "OFS" and r in (ANN, Q1, Q2, Q3)
    if i in (SW, SW_NOPREV):
        if fs == "CFS":
            return not (y == 2026 and r in (Q2, Q3))
        if i == SW_NOPREV and y == 2025 and r in (Q2, Q3):
            return False
        return True
    if i == PREV:
        return fs == "CFS" and not (y == 2025 and r == Q3)
    if i in (NOFILE, NONDEC):
        return fs == "CFS" and not (y == 2026 and r == Q3)
    return fs == "CFS"


def fake_dart(calls):
    def get(self, endpoint, params, timeout=25):
        i = int(params["corp_code"][1:])
        y, r, fs = int(params["bsns_year"]), params["reprt_code"], params.get("fs_div")
        calls.append((i, y, r, fs))
        ok = endpoint.startswith("fnltt") and (y, r) in UNITS and has(i, fs, y, r)
        st = "000" if ok else "013"
        with self.lock:
            self.status[st] += 1
        return {"status": st, "list": rows(fs, y, r) if ok else []}
    return get


def run(monkeypatch, tmp_path, on, today=D(2026, 12, 30), name="c.json.gz", nondec=(f"{NONDEC:06d}",), via_client=False):
    calls = []
    monkeypatch.setattr(F, "KR_Q_OTHER_KIND", on)
    monkeypatch.setattr(F.DartClient, "get", fake_dart(calls))
    monkeypatch.setattr(F, "dart_corp_map", lambda client: {f"{i:06d}": f"C{i}" for i in range(N)})
    logs = []
    monkeypatch.setattr(F, "log", lambda m, *a, **k: logs.append(m))
    stocks = [{"t": f"{i:06d}", "nk": f"회사{i}", "cls": "kr", "cap": float(N - i), "shr": 1_000_000, "price": 10000.0}
              for i in range(N)]
    c = F.DartClient("k", today=today, path=str(tmp_path / name))
    if via_client:
        c.q_nondec = frozenset(nondec)               # main 이 직전 발행본으로 넣는 길
        _, fin = F.enrich_with_dart(stocks, c)
    else:
        _, fin = F.enrich_with_dart(stocks, c, nondec=nondec)
    return fin, c, calls, logs, stocks


def lag_line(logs):
    got = [m for m in logs if "최신 분기가 시장 분기(" in m]
    assert len(got) == 1, got
    return got[0]


def t_(i):
    return f"{i:06d}"


def test_switch_is_off_and_cap_is_bounded():
    assert F.KR_Q_OTHER_KIND is False                  # 켜려면 화면 한 줄(새 문구 · Jack 의 답)과 함께
    assert 0 < F.KR_Q_OTHER_PER_RUN <= F.DART_LATE_PER_RUN


def test_off_falls_back_as_today_names_the_company_and_marks_the_row(monkeypatch, tmp_path):
    fin, c, calls, logs, _ = run(monkeypatch, tmp_path, on=False)
    assert c.q_pick["cur"] == "2026.3Q"
    sw = fin[t_(SW)]
    assert sw["bq"] == "2026.1Q" and sw["fs"] == "CFS"        # 예전처럼 연결이 있던 마지막 분기
    assert sw["bqLag"] == "2026.3Q" and "fsQ" not in sw and "fyQ" not in sw
    assert sw["ttm"]["rev"] == round((400 + 110 - 100), 1)   # 연결끼리 (사업보고서 400 + 1Q 110 − 지난해 1Q 100 · 억원)
    assert fin[t_(SW_NOPREV)]["bqLag"] == "2026.3Q"          # 꺼져 있으면 별도 3Q 가 있는지만 봐요
    assert fin[t_(PREV)]["bq"] == "2026.2Q" and fin[t_(PREV)]["bqLag"] == "2026.3Q"
    assert fin[t_(NOFILE)]["bq"] == "2026.2Q" and "bqLag" not in fin[t_(NOFILE)]
    assert fin[t_(NONDEC)]["bq"] == "2026.2Q" and "bqLag" not in fin[t_(NONDEC)]
    assert fin[t_(OFS_CO)]["bq"] == "2026.3Q" and "bqLag" not in fin[t_(OFS_CO)]
    assert all("bqLag" not in fin[t_(i)] and fin[t_(i)]["bq"] == "2026.3Q" for i in range(SW))
    line = lag_line(logs)
    assert line.startswith("  !! 최신 분기가 시장 분기(2026.3Q)보다 앞선 회사: 5곳 (fs 2 · prev 1 · nofile 1 · fy 1 · ")
    assert "000140 회사140 2026.1Q (연결 3Q 없음 · 별도 3Q 있음)" in line
    assert "000142 회사142 2026.2Q (3Q 보고서는 있지만 지난해 같은 분기 보고서가 없음)" in line
    assert "000143 회사143 2026.2Q (3Q 보고서가 아직 없음 (연결 · 별도 모두))" in line
    assert "000145 회사145 2026.2Q (12월 결산이 아님" in line
    assert "더 새 분기 보고서가 DART 에 있는 곳 3 = corp.json bqLag" in line
    # 별도는 회사마다 '현재' 분기 하나만 (12월 결산이 아닌 회사 · 다른 분기는 묻지 않아요) · 한도 안
    ofs_q = sorted((i, y, r) for i, y, r, fs in calls if fs == "OFS" and r != ANN and i != OFS_CO)
    assert ofs_q == [(SW, 2026, Q3), (SW_NOPREV, 2026, Q3), (NOFILE, 2026, Q3)]
    assert c.q_other_n["ask"] == 3 and c.q_other_n["found"] == 2 and c.q_other_n["still"] == 1
    assert not any("분기 연결→별도 전환" in m for m in logs)


def test_off_numbers_equal_a_run_that_never_asks_the_other_kind(monkeypatch, tmp_path):
    # 꺼져 있으면 별도를 묻는 일이 숫자를 바꾸지 않아요: 묻지 않는 실행(dart_q_other 를 막은 실행)과 bqLag 말고 모두 같아요
    fin, *_ = run(monkeypatch, tmp_path, on=False, name="a.json.gz")
    monkeypatch.setattr(F, "dart_q_other", lambda *a, **k: (None, "unasked"))
    fin0, *_ = run(monkeypatch, tmp_path, on=False, name="b.json.gz")
    strip = (lambda m: {t: {k: v for k, v in f.items() if k != "bqLag"} for t, f in m.items()})
    assert strip(fin) == strip(fin0)
    assert sorted(t for t, f in fin.items() if "bqLag" in f) == [t_(SW), t_(SW_NOPREV), t_(PREV)]
    assert sorted(t for t, f in fin0.items() if "bqLag" in f) == [t_(PREV)]     # 묻지 않으면 별도에 있는지 몰라요


def test_off_inside_the_late_window_does_not_ask(monkeypatch, tmp_path):
    # 3Q 마감 11-14 (토) → 11-16 · 창은 12-07 까지: 11-25 실행은 별도를 묻지 않고 까닭을 적어요 (늘어난 창의 계획이 main 과 같게)
    fin, c, calls, logs, _ = run(monkeypatch, tmp_path, on=False, today=D(2026, 11, 25))
    assert not [x for x in calls if x[3] == "OFS" and x[2] == Q3 and x[1] == 2026 and x[0] != OFS_CO]
    assert "bqLag" not in fin[t_(SW)] and fin[t_(SW)]["bq"] == "2026.1Q"
    assert "000140 회사140 2026.1Q (3Q 연결 없음 · 별도는 아직 묻지 않음 (마감 뒤 매일 다시 묻기 창 안" in lag_line(logs)


def test_on_builds_the_whole_ttm_from_separate_statements(monkeypatch, tmp_path):
    fin, c, calls, logs, stocks = run(monkeypatch, tmp_path, on=True)
    sw = fin[t_(SW)]
    assert sw["bq"] == "2026.3Q" and sw["fsQ"] == "OFS" and sw["fs"] == "CFS" and "bqLag" not in sw
    # 모두 별도: 별도 사업보고서 240 + 별도 3Q 누적 198 − 별도 2025 3Q 누적 180 = 258 억원 (연결 연간과 섞으면 418)
    assert sw["ttm"]["rev"] == 258.0 and sw["ttm"]["ni"] == 25.8
    assert sw["bs2"]["ca"] == 180.0 and sw["bs2"]["cl"] == 60.0 and sw["bs2"]["eq"] == 300.0   # 별도 3Q 재무상태표
    assert sw["rev"][0] == 400.0 and sw["eq"] == 500.0         # 사업보고서(연결) 숫자는 그대로 (ROE · 3년)
    assert sw["fyQ"]["rev"][0] == 240.0
    nop = fin[t_(SW_NOPREV)]
    assert nop["bq"] == "2026.1Q" and "fsQ" not in nop and nop["bqLag"] == "2026.3Q"   # 별도 2025 3Q 가 없어 예전처럼
    line = lag_line(logs)
    assert line.startswith("  !! 최신 분기가 시장 분기(2026.3Q)보다 앞선 회사: 4곳 (fsTtm 1 · prev 1 · nofile 1 · fy 1 · ")
    assert "000141 회사141 2026.1Q (연결 3Q 없음 · 별도 3Q 는 있지만 별도 TTM 을 만들 수 없음" in line
    assert "000140" not in line and "다른 재무제표로 만들어 시장 분기에 맞춘 곳 1" in line
    sw_line = [m for m in logs if m.startswith("· 분기 연결→별도 전환")]
    assert len(sw_line) == 1 and sw_line[0].startswith("· 분기 연결→별도 전환: 1곳 (000140 회사140 2026.3Q)")
    # 별도의 사업보고서 · 지난해 같은 분기는 찾은 회사만 (한 번씩)
    ofs = collections.Counter((i, y, r) for i, y, r, fs in calls if fs == "OFS" and i in (SW, SW_NOPREV))
    assert ofs[(SW, 2025, ANN)] == 1 and ofs[(SW, 2025, Q3)] == 1 and ofs[(SW, 2026, Q3)] == 1
    assert ofs[(SW_NOPREV, 2025, Q3)] == 1


def test_company_on_consolidated_statements_is_unchanged_either_way(monkeypatch, tmp_path):
    off, *_ = run(monkeypatch, tmp_path, on=False, name="off.json.gz")
    on, *_ = run(monkeypatch, tmp_path, on=True, name="on.json.gz")
    for i in list(range(SW)) + [OFS_CO, NONDEC, PREV, NOFILE]:
        assert off[t_(i)] == on[t_(i)], i


def test_on_multiples_and_corp_row_use_the_separate_quarter(monkeypatch, tmp_path):
    fin, c, calls, logs, stocks = run(monkeypatch, tmp_path, on=True)
    by = {s["t"]: s for s in stocks}
    kr = [copy.deepcopy(by[t_(SW)]), copy.deepcopy(by[t_(0)])]
    fm = {t_(SW): fin[t_(SW)], t_(0): fin[t_(0)]}
    extra = F.fill_multiples(kr, fm)
    e, b = extra[t_(SW)]["epsIn"], extra[t_(SW)]["bpsIn"]
    assert (e["ni"], e["b"], e["p"]) == (25.8, "s", "ttm")       # 별도 TTM 순이익
    assert (b["eq"], b["b"], b["p"]) == (300.0, "s", "ttm")      # 별도 3Q 자본
    assert extra[t_(SW)]["roeIn"]["p"] == "fy"                   # ROE 는 사업보고서 그대로
    assert extra[t_(0)]["epsIn"] == {"ni": 43.0, "b": "o", "p": "ttm", "sh": 1_000_000, "how": "nci0"}   # 연결 회사는 그대로
    corp = F.build_corp(kr, fm, "2026-12-30")
    row = next(r for r in corp["companies"] if r["t"] == t_(SW))
    assert row["fsQ"] == "OFS" and row["bq"] == "2026.3Q" and "bqLag" not in row
    assert "cr" not in (row.get("fl") or {}) and "cr" in row["flRan"]   # 별도 유동비율 300% (연결 50% 였으면 경고)
    row0 = next(r for r in corp["companies"] if r["t"] == t_(0))
    assert "fsQ" not in row0 and "bqLag" not in row0


def test_off_corp_row_carries_bq_lag(monkeypatch, tmp_path):
    fin, c, calls, logs, stocks = run(monkeypatch, tmp_path, on=False)
    by = {s["t"]: s for s in stocks}
    kr = [copy.deepcopy(by[t_(SW)])]
    corp = F.build_corp(kr, {t_(SW): fin[t_(SW)]}, "2026-12-30")
    row = corp["companies"][0]
    assert row["bq"] == "2026.1Q" and row["bqLag"] == "2026.3Q" and "fsQ" not in row
    assert row["fl"]["cr"] == 50.0                                # 꺼져 있으면 예전처럼 (연결 1Q 재무상태표)


def test_eps_and_bps_fall_back_to_the_annual_rules_without_separate_quarter_lines():
    fin = {"fs": "CFS", "fsQ": "OFS", "nio": 30.0, "ni": [40.0, 1.0, 1.0], "eq": 500.0, "eqo": 450.0,
           "ttm": {"rev": 10.0, "ni": None}, "bs2": {"ca": 1.0}}
    assert F.eps_source(fin)[:3] == (30.0, "o", "fy")
    assert F.bps_source(fin)[:4] == (450.0, "o", "code", "fy")
    assert F.annual_only({"fs": "CFS", "fsQ": "OFS", "fyQ": {}, "ttm": {}, "bs2": {}, "ni": [1]}) == {"fs": "CFS", "ni": [1]}
    assert F.fin_q_base({"fsQ": "OFS", "fyQ": {"eq": 3.0}, "eq": 5.0})["eq"] == 3.0
    assert F.fin_q_base({"eq": 5.0})["eq"] == 5.0


def test_late_want_asks_the_separate_quarter_only_when_switched_on():
    fs_of = {"A": "CFS", "B": "OFS"}.get
    off = F.dart_late_want(2026, (Q3, Q2), (), frozenset(), fs_of)
    on = F.dart_late_want(2026, (Q3, Q2), (), frozenset(), fs_of, other=True)
    assert off("A", 2026, Q3, "CFS") and not off("A", 2026, Q3, "OFS")
    assert on("A", 2026, Q3, "CFS") and on("A", 2026, Q3, "OFS")
    assert on("B", 2026, Q3, "OFS") and not on("B", 2026, Q3, "CFS")     # 별도 회사에 연결을 묻지 않아요
    assert not on("A", 2025, Q3, "OFS") and not on("A", 2026, Q1, "OFS")


def test_nondec_from_the_previous_publish():
    prev = {"divCheck": {"per": {"ends": {"2025.12": ["000001", "000002"], "2026.03": ["000002"], "2025.06": ["000003"],
                                          "bad": ["000004"], "2025.09": "x"}}}}
    assert F.kr_q_nondec(prev) == frozenset({"000002", "000003"})
    assert F.kr_q_nondec(None) == frozenset() and F.kr_q_nondec({"divCheck": []}) == frozenset()


def test_lag_line_is_quiet_only_for_expected_differences():
    quiet = F.q_lag_line({"000001": ("가", "2026.2Q", "fy", "12월 결산이 아님")}, "2026.3Q")
    assert quiet.startswith("· 최신 분기가 시장 분기(2026.3Q)보다 앞선 회사: 1곳")
    loud = F.q_lag_line({"000001": ("가", "2026.2Q", "fy", "x"), "000002": ("나", None, "prev", "y")}, "2026.3Q")
    assert loud.startswith("  !! ") and "000002 나 연간만 (y)" in loud
    assert F.q_lag_line({}, "2026.3Q") == "· 최신 분기가 시장 분기(2026.3Q)보다 앞선 회사: 0곳"


def test_other_kind_asks_respect_the_run_cap(monkeypatch, tmp_path):
    monkeypatch.setattr(F, "KR_Q_OTHER_PER_RUN", 1)
    fin, c, calls, logs, _ = run(monkeypatch, tmp_path, on=False, name="cap.json.gz")
    # DartClient 는 만들 때 한도를 읽어요
    assert c.q_other_n["ask"] == 1 and c.q_other_n["cap"] == 2
    assert "한도" in lag_line(logs)


def test_main_feeds_the_non_december_set_through_the_client(monkeypatch, tmp_path):
    src = inspect.getsource(F.main)
    assert "client.q_nondec = kr_q_nondec(prev)" in src
    assert src.index("client.q_nondec = kr_q_nondec(prev)") < src.index('ph.run("DART", enrich_with_dart')
    fin, c, calls, logs, _ = run(monkeypatch, tmp_path, on=False, name="vc.json.gz", via_client=True)
    assert "000145 회사145 2026.2Q (12월 결산이 아님" in lag_line(logs)
    assert not [x for x in calls if x[0] == NONDEC and x[3] == "OFS"]
