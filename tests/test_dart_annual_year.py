"""(2027-01-01) The annual-report year the DART step asks for first follows the price date (pxDate), not the calendar.

On 2027-01-01 the 06:40 run asked for 2026 사업보고서 because the calendar said 2027, while the data's price date was still
2026-12-30. Companies whose fiscal year does not end in December had filed 2026 reports, so their fy came back as 2026 and
the gate's '사업보고서 연도 범위' row (pxDate's year − 2 to − 1) stopped the publish. The quarter choice also looked for 2027
quarters that cannot exist yet. These tests pin the fix: until the first close of the new year, the step asks exactly what it
asked on 12-31; from the first new-year price date on, it moves to the new year, and the gate's range moves with it.
"""
import collections
import datetime as dt
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402

D = dt.date
ANNUAL = "11011"


def test_the_year_follows_the_price_date_when_it_is_in_an_earlier_year():
    assert F.dart_annual_year(D(2027, 1, 1), D(2026, 12, 30)) == 2025
    assert F.dart_annual_year(D(2027, 1, 3), D(2026, 12, 30)) == 2025
    # from the first close of the new year on, the new year
    assert F.dart_annual_year(D(2027, 1, 5), D(2027, 1, 4)) == 2026
    # an ordinary day, and no price date (as before the fix)
    assert F.dart_annual_year(D(2026, 12, 31), D(2026, 12, 30)) == 2025
    assert F.dart_annual_year(D(2027, 1, 1), None) == 2026
    # a price date later than today never moves the year forward
    assert F.dart_annual_year(D(2026, 12, 31), D(2027, 1, 4)) == 2025


N = 3
NONDEC = 2          # this company's fiscal year doesn't end in December: it filed its 2026 사업보고서 on 12-15, as some did


def _rows(amount):
    return [{"account_nm": "매출액", "sj_div": "IS", "thstrm_amount": str(amount), "frmtrm_amount": str(amount * 0.9),
             "bfefrmtrm_amount": str(amount * 0.8), "thstrm_add_amount": str(amount)},
            {"account_nm": "당기순이익", "sj_div": "IS", "thstrm_amount": str(amount / 10), "frmtrm_amount": "1",
             "bfefrmtrm_amount": "1", "thstrm_add_amount": str(amount / 10)},
            {"account_nm": "자본총계", "sj_div": "BS", "thstrm_amount": str(amount * 5)},
            {"account_nm": "부채총계", "sj_div": "BS", "thstrm_amount": str(amount * 2)}]


def _asked(monkeypatch, tmp_path, today, px_date, capsys):
    """One DART step on `today` with prices from `px_date` → (reports asked, log, fy per stock, bq per stock).
    Fake DART: every company has its 2025 사업보고서 and its 2026 quarters up to 3Q; the non-December company also has a 2026 사업보고서."""
    asked = collections.Counter()

    def get(self, endpoint, params, timeout=25):
        i = int(params["corp_code"][1:]) if params.get("corp_code") else 0
        y = int(params["bsns_year"]) if "bsns_year" in params else None
        r, fs = params.get("reprt_code"), params.get("fs_div")
        if y is not None:
            asked[(y, r)] += 1
        filed = False
        if endpoint.startswith("fnltt") and fs == "CFS" and y is not None:
            if r == ANNUAL:
                filed = y <= 2025 or (y == 2026 and i == NONDEC)
            else:
                filed = y <= 2025 or (y == 2026 and r in ("11013", "11012", "11014"))
        st = "000" if filed else "013"
        with self.lock:
            self.status[st] += 1
        return {"status": st, "list": _rows(1e11) if filed else []}

    monkeypatch.setattr(F.DartClient, "get", get)
    monkeypatch.setattr(F, "dart_corp_map", lambda client: {f"{i:06d}": f"C{i:07d}" for i in range(N)})
    stocks = [{"t": f"{i:06d}", "cls": "kr", "cap": float(N - i), "shr": 1_000_000, "price": 10000.0} for i in range(N)]
    c = F.DartClient("k", today=today, path=str(tmp_path / f"c{today.isoformat()}.json.gz"))
    c.px_date = px_date
    c.q_nondec, c.q_nondec_why = frozenset({f"{NONDEC:06d}"}), None
    _, fin = F.enrich_with_dart(stocks, c)
    fy = {s["t"]: s.get("fy") for s in stocks}
    bq = {t: (v or {}).get("bq") for t, v in fin.items()}
    return asked, capsys.readouterr().out, fy, bq


def test_new_years_day_with_last_years_prices_asks_what_new_years_eve_asked(monkeypatch, tmp_path, capsys):
    jan1, log, fy1, bq1 = _asked(monkeypatch, tmp_path, D(2027, 1, 1), D(2026, 12, 30), capsys)
    dec31, log31, fy31, bq31 = _asked(monkeypatch, tmp_path, D(2026, 12, 31), D(2026, 12, 30), capsys)
    annual_years = {y for (y, r) in jan1 if r == ANNUAL}
    assert annual_years and max(annual_years) == 2025, jan1
    assert not any(y == 2027 for (y, r) in jan1), jan1               # no new-year quarter that cannot exist yet
    assert set(jan1) == set(dec31), (sorted(jan1), sorted(dec31))     # the same reports as on 12-31
    # the 2027-01-01 failure: the non-December company came back with fy 2026, which the publish check rejects while prices are from 2026
    assert fy1 == fy31 and set(fy1.values()) == {2025}, fy1
    assert bq1 == bq31 and set(bq1.values()) == {"2026.3Q"}, bq1
    assert "· 사업보고서 연도: 가격 기준일 2026-12-30 의 해를 따라 2025년 사업보고서부터 물어요 (달력은 2027년" in log
    assert "2025년 사업보고서, 없으면 2024년" in log
    assert "사업보고서 연도:" not in log31                              # an ordinary day says nothing new


def test_the_first_new_year_price_date_moves_to_the_new_year(monkeypatch, tmp_path, capsys):
    asked, log, fy, bq = _asked(monkeypatch, tmp_path, D(2027, 1, 5), D(2027, 1, 4), capsys)
    assert max(y for (y, r) in asked if r == ANNUAL) == 2026, asked
    assert "사업보고서 연도:" not in log and "2026년 사업보고서, 없으면 2025년" in log
    assert fy[f"{NONDEC:06d}"] == 2026 and {y for t, y in fy.items() if t != f"{NONDEC:06d}"} == {2025}, fy


def _gate_fy_row(fy, px_date, today):
    """The publish check's own '사업보고서 연도 범위' row (validate_data.check_v1751) on these fy years → (verdict, detail)."""
    rep = V.Report()
    V.check_v1751(rep, {"data": {}, "macro": {}}, [], [], {}, [{"t": t, "fy": y} for t, y in fy.items()], px_date, today, None)
    row = next(r for r in rep.rows if r[0] == "사업보고서 연도 범위")
    return row[3], row[1]


def test_the_publish_check_accepts_what_the_step_now_produces(monkeypatch, tmp_path, capsys):
    # the gate's own row, not a copy of its formula
    for today, px in ((D(2027, 1, 1), D(2026, 12, 30)), (D(2027, 1, 5), D(2027, 1, 4)), (D(2026, 12, 31), D(2026, 12, 30))):
        _, _, fy, _ = _asked(monkeypatch, tmp_path, today, px, capsys)
        assert _gate_fy_row(fy, px, today) == ("PASS", "모두 범위 안"), (today, px, fy)
    # and the row still rejects what the old calendar-year choice produced on 2027-01-01
    assert _gate_fy_row({"000000": 2025, f"{NONDEC:06d}": 2026}, D(2026, 12, 30), D(2027, 1, 1)) == ("FAIL", "범위 밖: [2026]")


def test_main_gives_the_dart_client_the_price_date():
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    i = src.index("client = DartClient(DART_KEY, mode=dart_mode, today=today)")
    assert 'client.px_date = px_date if kmeta.get("pxDate") else None' in src[i:i + 600]
    assert src.index("px_date = dt.date.fromisoformat(kmeta[\"pxDate\"])") < i
