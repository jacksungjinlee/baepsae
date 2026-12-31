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


def _asked(monkeypatch, tmp_path, today, px_date, capsys):
    asked = collections.Counter()

    def get(self, endpoint, params, timeout=25):
        if "bsns_year" in params:
            asked[(int(params["bsns_year"]), params.get("reprt_code"))] += 1
        with self.lock:
            self.status["013"] += 1
        return {"status": "013", "list": []}

    monkeypatch.setattr(F.DartClient, "get", get)
    monkeypatch.setattr(F, "dart_corp_map", lambda client: {f"{i:06d}": f"C{i:07d}" for i in range(3)})
    stocks = [{"t": f"{i:06d}", "cls": "kr", "cap": float(3 - i), "shr": 1_000_000, "price": 10000.0} for i in range(3)]
    c = F.DartClient("k", today=today, path=str(tmp_path / f"c{today.isoformat()}.json.gz"))
    c.px_date = px_date
    F.enrich_with_dart(stocks, c)
    return asked, capsys.readouterr().out


def test_new_years_day_with_last_years_prices_asks_what_new_years_eve_asked(monkeypatch, tmp_path, capsys):
    jan1, log = _asked(monkeypatch, tmp_path, D(2027, 1, 1), D(2026, 12, 30), capsys)
    dec31, log31 = _asked(monkeypatch, tmp_path, D(2026, 12, 31), D(2026, 12, 30), capsys)
    annual_years = {y for (y, r) in jan1 if r == ANNUAL}
    assert annual_years and max(annual_years) == 2025, jan1
    assert not any(y == 2027 for (y, r) in jan1), jan1               # no new-year quarter that cannot exist yet
    assert set(jan1) == set(dec31), (sorted(jan1), sorted(dec31))     # the same reports as on 12-31
    assert "· 사업보고서 연도: 가격 기준일 2026-12-30 의 해를 따라 2025년 사업보고서부터 물어요 (달력은 2027년" in log
    assert "2025년 사업보고서, 없으면 2024년" in log
    assert "사업보고서 연도:" not in log31                              # an ordinary day says nothing new


def test_the_first_new_year_price_date_moves_to_the_new_year(monkeypatch, tmp_path, capsys):
    asked, log = _asked(monkeypatch, tmp_path, D(2027, 1, 5), D(2027, 1, 4), capsys)
    assert max(y for (y, r) in asked if r == ANNUAL) == 2026, asked
    assert "사업보고서 연도:" not in log and "2026년 사업보고서, 없으면 2025년" in log


def test_the_gate_range_and_the_pipeline_year_agree():
    # the gate reads fy against pxDate's year − 2 … − 1; the pipeline asks pxDate's year − 1 first, then − 2
    for today, px in ((D(2027, 1, 1), D(2026, 12, 30)), (D(2027, 1, 5), D(2027, 1, 4)), (D(2026, 6, 1), D(2026, 5, 29))):
        y = F.dart_annual_year(today, px)
        assert (px.year - 2) <= y - 1 and y <= px.year - 1


def test_main_gives_the_dart_client_the_price_date():
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    i = src.index("client = DartClient(DART_KEY, mode=dart_mode, today=today)")
    assert "client.px_date = px_date" in src[i:i + 400]
    assert src.index("px_date = dt.date.fromisoformat(kmeta[\"pxDate\"])") < i
