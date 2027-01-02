"""(2027-01-02) Quarterly reports of a company whose fiscal year does not end in December are matched to its own fiscal year.

DART names every report by the calendar year its period ends in: 신영증권 (March year end) filed '사업보고서 (2026.03)' as 2026 and
the half-year report after it, '반기보고서 (2026.09)', as 2026 too. The DART step used to pair a company's annual report of year yr
with the quarterly reports of year yr + 1, which is right for a December year end only. For a March year end it mixed the annual
report with the quarters of the fiscal year after the next one (2025.03 사업보고서 + 2026.09 반기 누적 − 2025.09 반기 누적: not twelve
months). On the 2027-01-02 live data this put a profit on 기신정기 (its year to 2026-03 was a loss) and a loss on 이지케어텍 (a profit).
These tests pin the pairing by fiscal year (nondec_q_order), the fiscal-month record it reads (kr_q_fy_month), the DART step's use of
both, and that December companies are untouched.
"""
import collections
import datetime as dt
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402

D = dt.date
ANNUAL = "11011"


# ── nondec_q_order: the quarters of the fiscal year right after the annual report, newest period end first ──

def test_a_march_year_end_takes_the_quarters_named_by_the_same_year():
    # 사업보고서 (2025.03) → its next fiscal year's quarters end 2025-06 · 2025-09 · 2025-12, all named 2025 by DART
    assert F.nondec_q_order(2025, 3, D(2027, 1, 2)) == [(2025, "11014"), (2025, "11012"), (2025, "11013")]
    # 사업보고서 (2026.03) on the first new-year publish: 3Q (to 2026-12) can be asked, the half (to 2026-09) is the one filed
    assert F.nondec_q_order(2026, 3, D(2027, 1, 5)) == [(2026, "11014"), (2026, "11012"), (2026, "11013")]
    # a quarter whose period has not ended is never asked
    assert F.nondec_q_order(2026, 3, D(2026, 12, 31)) == [(2026, "11012"), (2026, "11013")]


def test_a_june_year_end_mixes_two_dart_years():
    # 사업보고서 (2025.06): 1Q to 2025-09 and the half to 2025-12 are named 2025, 3Q to 2026-03 is named 2026
    assert F.nondec_q_order(2025, 6, D(2027, 1, 2)) == [(2026, "11014"), (2025, "11012"), (2025, "11013")]
    # 사업보고서 (2026.06) on 2027-01-05: 3Q (to 2027-03) has not ended
    assert F.nondec_q_order(2026, 6, D(2027, 1, 5)) == [(2026, "11012"), (2026, "11013")]


def test_the_other_months_and_december_itself():
    assert F.nondec_q_order(2025, 9, D(2027, 1, 2)) == [(2026, "11014"), (2026, "11012"), (2025, "11013")]
    assert F.nondec_q_order(2025, 11, D(2027, 1, 2)) == [(2026, "11014"), (2026, "11012"), (2026, "11013")]
    assert F.nondec_q_order(2025, 1, D(2027, 1, 2)) == [(2025, "11014"), (2025, "11012"), (2025, "11013")]
    # m = 12 gives what the December rule gives (report_period_end of yr + 1)
    today = D(2026, 12, 31)
    assert F.nondec_q_order(2025, 12, today) == [(2026, r) for r in F.Q_NEWEST_FIRST if F.report_period_end(2026, r) < today]
    # the period ends are true month ends (a short month, a leap year)
    assert F.nondec_q_order(2027, 11, D(2028, 3, 1)) == [(2028, "11013")]          # 1Q to 2028-02-29 (leap year)
    assert F.nondec_q_order(2027, 11, D(2028, 2, 29)) == []


# ── kr_q_fy_month: the fiscal month from the published record of 사업보고서 period ends ──

def test_the_fiscal_month_is_written_only_when_it_is_one_month_that_is_not_december():
    prev = {"divCheck": {"per": {"ends": {
        "2025.03": ["000001", "000005"], "2026.03": ["000001"],      # March, twice
        "2025.06": ["000002"],                                      # June
        "2025.12": ["000003", "000004"], "2026.06": ["000004"],     # December only · changed its year end (two months)
        "2025.09": ["000005"],                                      # a REIT that closes twice a year (03 and 09)
        "2025.13": ["000006"], "bad": ["000007"], "2025.08": "000008"}}}}   # shapes that cannot be read are dropped
    one, many = F.kr_q_fy_month(prev)
    assert one == {"000001": 3, "000002": 6}
    assert many == ["000004", "000005"]
    assert F.kr_q_fy_month(None) == ({}, []) and F.kr_q_fy_month({"divCheck": {"per": {"ends": []}}}) == ({}, [])


# ── the DART step ──

N = 10              # enough companies that one missing report does not move the market quarter (70% of the largest filed)
MARCH = 9           # a March year end: 2024 · 2025 · 2026 사업보고서 filed, 2026 quarters up to the half (to 2026-09)
A = {2024: 50, 2025: 100, 2026: 300}                              # 사업보고서 net income (억) of MARCH, by DART year
Q = {(2024, "11013"): 10, (2024, "11012"): 20, (2024, "11014"): 30,
     (2025, "11013"): 40, (2025, "11012"): 80, (2025, "11014"): 120,
     (2026, "11013"): 5, (2026, "11012"): 10}                     # its cumulative net income (억) in each quarterly report
JUNE = 7            # a June year end (#322 review): its quarters straddle two DART years (1Q to 09 and the half to 12 of yr, 3Q to 03 of yr + 1)
AJ = {2024: 70, 2025: 200, 2026: 400}                             # 사업보고서 (2024.06 · 2025.06 · 2026.06)
QJ = {(2024, "11013"): 11, (2024, "11012"): 22, (2025, "11014"): 33,      # fiscal year to 2025-06: 1Q to 2024-09, half to 2024-12, 3Q to 2025-03
      (2025, "11013"): 44, (2025, "11012"): 88, (2026, "11014"): 132,     # fiscal year to 2026-06
      (2026, "11013"): 60}                                                # fiscal year to 2027-06: 1Q to 2026-09


def _rows(ni, rev):
    w = lambda v: str(v * 1e8)      # noqa: E731
    return [{"account_nm": "매출액", "sj_div": "IS", "thstrm_amount": w(rev), "frmtrm_amount": w(rev * 0.9),
             "bfefrmtrm_amount": w(rev * 0.8), "thstrm_add_amount": w(rev)},
            {"account_nm": "당기순이익", "sj_div": "IS", "thstrm_amount": w(ni), "frmtrm_amount": "1",
             "bfefrmtrm_amount": "1", "thstrm_add_amount": w(ni)},
            {"account_nm": "자본총계", "sj_div": "BS", "thstrm_amount": w(5000)},
            {"account_nm": "부채총계", "sj_div": "BS", "thstrm_amount": w(2000)}]


def _step(monkeypatch, tmp_path, today, px_date, capsys, fy_m=True, june=False):
    """One DART step → (fin per stock, fy per stock, log, reports asked). Fake DART: the December companies have their 2025
    사업보고서 and 2025 · 2026 quarters (2026 up to 3Q); MARCH has the reports in A and Q."""
    asked = collections.Counter()

    def get(self, endpoint, params, timeout=25):
        i = int(params["corp_code"][1:]) if params.get("corp_code") else 0
        y = int(params["bsns_year"]) if "bsns_year" in params else None
        r, fs = params.get("reprt_code"), params.get("fs_div")
        rows = None
        if endpoint.startswith("fnltt") and fs == "CFS" and y is not None:
            asked[(i, y, r)] += 1
            if i == MARCH or (june and i == JUNE):
                a, q = (A, Q) if i == MARCH else (AJ, QJ)
                v = a.get(y) if r == ANNUAL else q.get((y, r))
                rows = _rows(v, v * 10) if v is not None else None
            elif (r == ANNUAL and y <= 2025) or (r != ANNUAL and y in (2025, 2026)):
                rows = _rows(100 + y % 10 + int(r) % 10, 1000)
        st = "000" if rows else "013"
        with self.lock:
            self.status[st] += 1
        return {"status": st, "list": rows or []}

    monkeypatch.setattr(F.DartClient, "get", get)
    monkeypatch.setattr(F, "dart_corp_map", lambda client: {f"{i:06d}": f"C{i:07d}" for i in range(N)})
    stocks = [{"t": f"{i:06d}", "cls": "kr", "cap": float(N - i), "shr": 1_000_000, "price": 10000.0} for i in range(N)]
    c = F.DartClient("k", today=today, path=str(tmp_path / f"c{today.isoformat()}{fy_m}.json.gz"))
    c.px_date = px_date
    c.q_nondec, c.q_nondec_why = frozenset({f"{MARCH:06d}"} | ({f"{JUNE:06d}"} if june else set())), None
    if fy_m:
        c.q_fy_m = ({f"{MARCH:06d}": 3, **({f"{JUNE:06d}": 6} if june else {})}, [])
    _, fin = F.enrich_with_dart(stocks, c)
    return fin, {s["t"]: s.get("fy") for s in stocks}, capsys.readouterr().out, asked


M = f"{MARCH:06d}"
DEC = [f"{i:06d}" for i in range(N) if i != MARCH]


def test_on_the_last_2026_price_date_the_march_company_gets_twelve_months_to_2025_12(monkeypatch, tmp_path, capsys):
    fin, fy, log, asked = _step(monkeypatch, tmp_path, D(2026, 12, 31), D(2026, 12, 30), capsys)
    assert fy[M] == 2025 and fin[M]["bq"] == "2025.3Q", (fy, fin[M].get("bq"))
    # 사업보고서 (2025.03) + 3Q to 2025-12 − 3Q to 2024-12: the twelve months to 2025-12
    assert fin[M]["ttm"]["ni"] == A[2025] + Q[(2025, "11014")] - Q[(2024, "11014")] == 190
    # (the quarter judgment may still ask the 2026 quarters of the largest companies: the numbers above do not use them)
    assert "· 결산월에 맞춰 분기를 고르는 회사 1곳 (3월 1)" in log
    assert f"· 결산월에 맞춘 분기 (TTM): 1/1곳 — 2025.3Q 1 (예: {M} (3월 결산 · 2025.3Q))" in log
    # the December companies are untouched: 2025 사업보고서 + 2026 3Q
    for t in DEC:
        assert fy[t] == 2025 and fin[t]["bq"] == "2026.3Q", (t, fin[t].get("bq"))


def test_on_the_first_new_year_price_date_the_march_company_gets_twelve_months_to_2026_09(monkeypatch, tmp_path, capsys):
    fin, fy, log, asked = _step(monkeypatch, tmp_path, D(2027, 1, 5), D(2027, 1, 4), capsys)
    assert fy[M] == 2026 and fin[M]["bq"] == "2026.2Q", (fy, fin[M].get("bq"))
    # 사업보고서 (2026.03) + the half to 2026-09 − the half to 2025-09 (3Q to 2026-12 is not filed yet)
    assert fin[M]["ttm"]["ni"] == A[2026] + Q[(2026, "11012")] - Q[(2025, "11012")] == 230
    assert asked[(MARCH, 2026, "11014")] >= 1 and not any(y == 2027 for (i, y, r) in asked if i == MARCH)
    assert "· 결산월에 맞춘 분기 (TTM): 1/1곳 — 2026.2Q 1" in log
    for t in DEC:
        assert fy[t] == 2025 and fin[t]["bq"] == "2026.3Q", (t, fin[t].get("bq"))


def test_without_the_fiscal_month_record_the_old_choice_stays_and_says_so(monkeypatch, tmp_path, capsys):
    fin, fy, log, _ = _step(monkeypatch, tmp_path, D(2026, 12, 31), D(2026, 12, 30), capsys, fy_m=False)
    # the old pairing (what the live site showed): 사업보고서 (2025.03) + the half to 2026-09 − the half to 2025-09
    assert fin[M]["bq"] == "2026.2Q" and fin[M]["ttm"]["ni"] == A[2025] + Q[(2026, "11012")] - Q[(2025, "11012")] == 30
    assert "  !! 결산월 기록 (직전 발행본 divCheck.per.ends) 을 읽지 못했어요 (main 이 넘기지 않았어요)" in log
    assert "결산월에 맞춘 분기 (TTM)" not in log


def test_the_december_companies_are_the_same_with_or_without_the_record(monkeypatch, tmp_path, capsys):
    for today, px in ((D(2026, 12, 31), D(2026, 12, 30)), (D(2027, 1, 5), D(2027, 1, 4))):
        with_m, fy1, _, _ = _step(monkeypatch, tmp_path, today, px, capsys)
        without, fy0, _, _ = _step(monkeypatch, tmp_path, today, px, capsys, fy_m=False)
        for t in DEC:
            assert with_m[t] == without[t] and fy1[t] == fy0[t], (today, t)


def test_main_hands_the_fiscal_months_to_the_dart_client():
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    i = src.index("client.q_nondec, client.q_nondec_why = kr_q_nondec_read(prev)")
    j = src.index("client.q_fy_m = kr_q_fy_month(prev)")
    k = src.index('kr, fin_map = ph.run("DART", enrich_with_dart, kr, client')
    assert i < j < k


def test_a_june_company_pairs_each_quarter_with_the_same_quarter_a_year_before(monkeypatch, tmp_path, capsys):
    J = f"{JUNE:06d}"
    fin, fy, log, _ = _step(monkeypatch, tmp_path, D(2026, 12, 31), D(2026, 12, 30), capsys, june=True)
    # 사업보고서 (2025.06) + 3Q to 2026-03 (named 2026) − 3Q to 2025-03 (named 2025): the twelve months to 2026-03
    assert fy[J] == 2025 and fin[J]["bq"] == "2026.3Q", (fy[J], fin[J].get("bq"))
    assert fin[J]["ttm"]["ni"] == AJ[2025] + QJ[(2026, "11014")] - QJ[(2025, "11014")] == 299
    assert "· 결산월에 맞춰 분기를 고르는 회사 2곳 (3월 1 · 6월 1)" in log, log
    fin, fy, log, _ = _step(monkeypatch, tmp_path, D(2027, 1, 5), D(2027, 1, 4), capsys, june=True)
    # 사업보고서 (2026.06) + 1Q to 2026-09 − 1Q to 2025-09: the twelve months to 2026-09
    assert fy[J] == 2026 and fin[J]["bq"] == "2026.1Q", (fy[J], fin[J].get("bq"))
    assert fin[J]["ttm"]["ni"] == AJ[2026] + QJ[(2026, "11013")] - QJ[(2025, "11013")] == 416
    for t in DEC:
        if t != J:
            assert fy[t] == 2025 and fin[t]["bq"] == "2026.3Q", (t, fin[t].get("bq"))
