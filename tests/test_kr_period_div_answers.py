# -*- coding: utf-8 -*-
"""짧은 회계기간 리츠의 1년 치 배당수익률 — Jack 의 12-30 답 6a · 6b · 6c · 6d (2026-12-31).

6c: 창 안 배당이 모자란 까닭이 아직 공시되지 않은 배당결정뿐이면 줄 1a 대신 줄 6c (fetch_data.per_yr_wait · data.json dvWait 1) — 종목마다 규칙으로,
    실행마다. 결정은 나왔고 기준일이 아직인 회사 · 기준일을 옮긴 회사 (코람코라이프인프라리츠) · 마감이 지나도 결정이 없는 회사 (제이알글로벌리츠) 는
    줄 1a 그대로.
6d: 1년 치 기록의 가장 최근 배당이 그 전 배당의 절반이 안 되면 dvCut [가장 최근, 그 전] (fetch_data.per_yr_cut · 관문 validate_data.per_yr_cut 과 같은 셈).
6b: 쓰기 앞에 관문과 같은 셈으로 다시 봐요 (fetch_data.kr_per_year_recheck): 기록과 맞지 않는 리츠는 배당수익률을 비우고 줄 1a · 크게 · 발행은 그대로.
    관문의 'dyt' 줄은 그대로: 틀린 1년 치 dyt 가 보이면 실패해요.
화면 (2.0 · 예전 앱) 은 tests/test_kr_period_div_answers_app.py.
"""
import copy
import datetime as dt
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
from test_v191b_data import check, rows_of  # noqa: E402
from test_kr_period_div import with_per  # noqa: E402
from test_kr_period_div_year import (Client, form, item, kr_world, mirror, run_like_main, with_year, DYT_ROW, SHR,  # noqa: E402
                                     dec, m)
from fixture_data import good_pair  # noqa: E402

OLD_1B = "최근 1년 동안 준 배당 {n}번을 합쳐서 계산했어요."      # 12-23 의 줄 1b — 6a 로 바뀌어 어디에도 없어야 해요


def rule(ends, decs, px, price=4000.0, shr=SHR):
    return F.per_yr_rule([m(e) for e in ends], copy.deepcopy(decs), px, price, shr, "2020-01-02", set())


# ── 6c · 규칙 ──

HALF = ["2025.06", "2025.12", "2026.06"]
D_2512 = dec("20260227000001", "2026-02-27", "2025-12-31", 176.0)
D_2606 = dec("20260828000001", "2026-08-28", "2026-06-30", 173.0)


def test_a_period_just_ended_without_its_decision_is_waiting():
    # 이리츠코크렙 꼴 (6 · 12월 결산 · 기준일은 기간 끝 그날): 2027-01-04 에는 2026-12-31 의 배당이 창 안인데 그 결정은 2월에 나와요
    kind, out = rule(HALF, [D_2512, D_2606], dt.date(2027, 1, 4))
    assert kind == "no" and out[0] == "wait", out
    assert "1 / 2" in out[1] and "2026.12 기" in out[1] and "4일 전" in out[1] and "기간 끝 뒤 0일" in out[1]
    # 그 결정이 나오면 1년 치 (줄 1b)
    d = [D_2512, D_2606, dec("20270226000001", "2027-02-26", "2026-12-31", 180.0)]
    kind, out = rule(HALF + ["2026.12"], d, dt.date(2027, 3, 2))
    assert kind == "ok" and out["n"] == 2 and out["s"] == 353.0


def test_waiting_stops_ninety_days_after_the_period_ends():
    ends = HALF + ["2026.12"]                                              # 사업보고서는 냈는데 배당결정이 없어요
    assert rule(ends, [D_2512, D_2606], dt.date(2027, 3, 31))[1][0] == "wait"      # 90일
    assert rule(ends, [D_2512, D_2606], dt.date(2027, 4, 1))[1][0] == "count"      # 91일: 기다리는 것이 아니에요 → 줄 1a
    assert F.KR_PER_YR_WAIT == 90 == F.KR_PER_YR_DUE


def test_an_overdue_decision_is_line_1a_like_jr_global_reit():
    # 제이알글로벌리츠 (12-30): 2026.06 기 결정이 183일 지나도 없어요 (마감 · 정기주주총회 뒤) — 줄 6c 는 맞지 않아요
    d = [dec("20250915000001", "2025-09-15", "2025-06-30", 115.0), dec("20260430000001", "2026-04-30", "2025-12-31", 115.0)]
    kind, out = rule(HALF, d, dt.date(2026, 12, 30))
    assert kind == "no" and out[0] == "count"


def test_a_moved_record_date_is_line_1a_like_koramco():
    # 코람코라이프인프라리츠 (12-30): 5 · 11월 결산인데 2026.05 기의 기준일을 2026-08-31 (기간 끝 뒤 92일) 로 옮겼어요 — 다음 기준일도 그만큼 뒤라
    # 창 밖 (2027-03-02) 이에요: 공시를 기다리는 것이 아니라 창 안에 하나뿐 → 줄 1a
    ends = ["2025.05", "2025.11", "2026.05"]
    d = [dec("20250715000001", "2025-07-15", "2025-05-31", 163.0), dec("20260115000001", "2026-01-15", "2025-11-30", 164.0),
         dec("20260731000001", "2026-07-31", "2026-08-31", 163.0)]
    kind, out = rule(ends, d, dt.date(2026, 12, 30))
    assert kind == "no" and out[0] == "count", out
    # 같은 회사가 기준일을 기간 끝 그날로 두었다면 공시를 기다리는 것이에요
    d[2] = dec("20260715000001", "2026-07-15", "2026-05-31", 163.0)
    assert rule(ends, d, dt.date(2026, 12, 30))[1][0] == "wait"


def test_a_decision_filed_before_its_record_date_is_not_waiting():
    # 롯데리츠 꼴: 결정을 기준일 앞에 내요 — 결정이 나왔고 기준일만 아직이면 '공시가 나오지 않음' 이 아니에요 (줄 1a)
    ends = ["2025.06", "2025.12", "2026.06"]
    d = [dec("20260301000001", "2026-03-01", "2026-03-25", 123.0), dec("20260914000001", "2026-09-14", "2026-10-06", 139.0)]
    kind, out = rule(ends, d, dt.date(2026, 9, 30))
    assert kind == "no" and out[0] == "count"


def test_waiting_needs_a_dividend_in_the_window_and_every_other_check():
    assert rule(HALF, [], dt.date(2027, 1, 4))[1][0] == "count"                       # 창 안 배당이 없으면 기다릴 것도 몰라요
    assert rule(HALF, [D_2512, D_2606], dt.date(2027, 1, 4), shr=None)[1][0] == "totna"
    assert rule(HALF, [D_2512, D_2606], dt.date(2027, 1, 4), price=None)[1][0] == "price"
    bad = copy.deepcopy(D_2606)
    bad["f"]["tot"] = 173.0 * SHR * 0.5
    assert rule(HALF, [D_2512, bad], dt.date(2027, 1, 4))[1][0] == "tot"
    assert rule(["2026.06", "2026.12"], [D_2512, D_2606], dt.date(2027, 1, 4))[1][0] == "first"      # 2026.06 기 앞 기간을 몰라요


def test_two_missing_periods_still_wait_only_when_both_are_recent():
    q = ["2025.06", "2025.09", "2025.12", "2026.03", "2026.06", "2026.09"]
    d = [dec(f"2026{i:02d}01000001", f"2026-{i:02d}-01", r, 68.0) for i, r in ((2, "2025-12-31"), (5, "2026-03-31"), (8, "2026-06-30"), (11, "2026-09-30"))]
    assert rule(q, d, dt.date(2026, 12, 23), price=5290.0)[0] == "ok"
    # 분기 회사가 2026-12-31 이 지나면 창 안 배당 3 + 2026.12 기 (막 끝남) = 4 — 기다려요
    assert rule(q + ["2026.12"], d, dt.date(2027, 1, 4), price=5290.0)[1][0] == "wait"
    # 2026.09 기 결정도 없다면 그 기간은 끝난 지 96일 — 기다리는 것이 아니에요
    assert rule(q + ["2026.12"], d[:3], dt.date(2027, 1, 4), price=5290.0)[1][0] == "count"


# ── 6d · 규칙 ──

@pytest.mark.parametrize("d, cut", [
    ([["2026-03-31", 130.0], ["2026-09-30", 56.0]], [56.0, 130.0]),        # 미래에셋글로벌리츠 12-23
    ([["2026-02-28", 130.0], ["2026-08-31", 34.0]], [34.0, 130.0]),        # 신한글로벌액티브리츠 12-23
    ([["2026-03-31", 130.0], ["2026-09-30", 65.0]], None),                 # 꼭 절반은 '절반이 안 돼요' 가 아니에요
    ([["2026-03-31", 130.0], ["2026-09-30", 64.99]], [64.99, 130.0]),
    ([["2026-03-31", 56.0], ["2026-09-30", 130.0]], None),                 # 늘어난 배당
    ([["2026-09-30", 56.0]], None), ([], None), (None, None),
    ([["2026-03-31", 0.0], ["2026-09-30", 0.0]], None),
    ([["a", 66.0], ["b", 66.0], ["c", 68.0], ["d", 20.0]], [20.0, 68.0]),  # 분기: 가장 최근과 바로 그 전
])
def test_the_cut_is_the_latest_under_half_of_the_one_before(d, cut):
    assert F.per_yr_cut(d) == cut and V.per_yr_cut(d) == cut


def test_on_the_real_filings_two_reits_get_line_6d():
    f = json.load(open(os.path.join(ROOT, "tests", "fixtures", "kr_period", "year_2026-12-23.json"), encoding="utf-8"))
    px = dt.date(2026, 12, 23)
    cuts = {}
    for t, s in f["stocks"].items():
        decs = [{"rc": x["rc"], "at": x["at"], "f": x["f"], "why": None if x["f"] else ("nf", "읽지 못함")} for x in s["decs"]]
        kind, out = F.per_yr_rule([m(e) for e in s["ends"]], decs, px, s["price"], s["shr"], "2020-01-02", set())
        if kind == "ok" and F.per_yr_cut(out["d"]):
            cuts[t] = F.per_yr_cut(out["d"])
    assert cuts == {"396690": [56.0, 130.0], "481850": [34.0, 130.0]}


# ── 단계: dvWait · dvCut 을 적고 되돌려요 ──

def test_the_step_writes_dv_wait_only_on_the_waiting_stock_and_dv_cut_only_on_a_cut_year():
    kr, counts, lists, docs, sp = kr_world()
    docs["20261026000001"] = form("20261026000001", "2026-12-14", 60, 60_000_000)          # 신한알파리츠의 가장 최근 배당을 60원으로 (182 → 60)
    rec = F.kr_per_year_step(kr, Client(lists, docs), counts, sp, {}, dt.date(2026, 12, 23), dt.date(2026, 12, 24))
    a, b, c = kr
    assert a["dvPer"] == 2 and a["dvCut"] == [60.0, 182.0] and "dvWait" not in a
    assert b["dvWait"] == 1 and "dvCut" not in b and b["dvLine"] == 5 and b["dvPer"] == 1
    assert "dvWait" not in c and "dvCut" not in c and c == {"t": "005930", "nk": "삼성전자", "cls": "kr", "price": 100000.0, "dyt": 1.67}
    assert rec["no"]["338100"][0] == "wait"
    json.dumps(kr, allow_nan=False)


def test_a_crash_and_the_next_run_clear_dv_wait_and_dv_cut():
    kr, counts, lists, docs, sp = kr_world()
    docs["20261026000001"] = form("20261026000001", "2026-12-14", 60, 60_000_000)
    F.kr_per_year_step(kr, Client(lists, docs), counts, sp, {}, dt.date(2026, 12, 23), dt.date(2026, 12, 24))
    F.kr_per_year_fail(counts, RuntimeError("x"), kr)
    for s in kr[:2]:
        assert "dvWait" not in s and "dvCut" not in s and s["dvPer"] == 1 and s["dvLine"] == 5
    s = {"t": "293940", "nk": "x", "cls": "kr", "price": 5000.0, "dps3": [100.0, 100.0, 100.0], "dps": 100.0, "shr": 1, "dvWait": 1, "dvCut": [1.0, 3.0]}
    F.apply_div_basis([s], {"293940": {"cs3": [1.0] * 3}}, {}, why=None, per=None)
    assert "dvWait" not in s and "dvCut" not in s
    assert {"dvWait", "dvCut"} <= set(F.PER_YR_KEYS) and {"dvWait", "dvCut"} <= set(F.CORP_DIV_KEYS)
    assert "dvWait" in F.UNITS and "dvCut" in F.UNITS and "6c" in F.UNITS["dvWait"] and "6d" in F.UNITS["dvCut"]
    assert [p for p, v in V.text_values(F.UNITS) if V.BAD_WORD.search(v)] == []


def test_a_stock_not_on_line_1a_never_gets_dv_wait():
    kr, counts, lists, docs, sp = kr_world()
    kr[1]["dyt"] = 3.0                                                                  # 줄 1a 자리가 아니에요 (dyt 가 남은 종목)
    F.kr_per_year_step(kr, Client(lists, docs), counts, sp, {}, dt.date(2026, 12, 23), dt.date(2026, 12, 24))
    assert "dvWait" not in kr[1]


# ── 6b · 쓰기 앞 다시 보기 ──

def world(dps=((50, 60), (50, 60)), drop_last=()):
    """test_kr_period_div_year.step_world 와 같은 세상 (좋은 픽스처 · 숨긴 두 종목 · 두 반기 배당결정) — 금액을 고르고, drop_last 의 종목은 마지막 결정을
    빼요 (그 기간은 지난달 끝 · 공시를 기다려요)."""
    cur, prev, _ = good_pair()
    files, hid, kept = with_per(cur, n=2)
    d = files["data"]
    px = dt.date.fromisoformat(d["pxDate"])
    mm = px.year * 12 + px.month
    e = lambda k: f"{(k - 1) // 12}.{(k - 1) % 12 + 1:02d}"         # noqa: E731
    per = d["divCheck"]["per"]
    per["ends"] = {e(mm - 13): list(per["T"]), e(mm - 7): list(per["T"]), e(mm - 1): list(per["T"])}
    lists, docs = {}, {}
    for i, st in enumerate(hid):
        st["shr"] = float(round(st["cap"] * 1e8 / st["price"]))
        rows = []
        for j, (k, back) in enumerate(((mm - 7, 100), (mm - 1, 5))):
            if j == 1 and i in drop_last:
                continue
            rc = (px - dt.timedelta(days=back)).strftime("%Y%m%d") + f"8{i}{j}001"
            amt = dps[i][j]
            docs[rc] = form(rc, F.per_yr_last_day(k).isoformat(), amt, int(amt * st["shr"]))
            rows.append(item(rc))
        lists[st["t"]] = rows
    return files, prev, hid, lists, docs, px


def recheck(files, px):
    d = files["data"]
    try:
        return F.kr_per_year_recheck(d["stocks"], d["divCheck"], px)
    except Exception as e:                       # noqa: BLE001 — main 과 같아요
        F.kr_per_year_fail(d["divCheck"], e, d["stocks"])
        return e


def test_a_matching_year_passes_the_recheck_untouched_and_every_gate_row(capsys):
    files, prev, hid, lists, docs, px = world(dps=((130, 56), (50, 60)))
    assert run_like_main(files, Client(lists, docs), px) is None
    before = copy.deepcopy(files["data"])
    assert recheck(files, px) == []
    assert files["data"] == before
    assert "모두 기록과 맞아요" in capsys.readouterr().out
    assert hid[0]["dvCut"] == [56.0, 130.0] and "dvCut" not in hid[1]
    mirror(files, hid)
    rep = check(files, prev)
    assert not rep.failed, rep.table()
    r = rows_of(rep)
    assert r[DYT_ROW][3] == "PASS" and r[V.PER_YR_ROW][3] == "PASS" and "줄 6d" in r[V.PER_YR_ROW][1], r[V.PER_YR_ROW]


def test_a_non_reit_is_untouched_by_the_recheck():
    files, prev, hid, lists, docs, px = world()
    run_like_main(files, Client(lists, docs), px)
    others = copy.deepcopy([s for s in files["data"]["stocks"] if s.get("t") not in {x["t"] for x in hid}])
    dyt0 = files["data"]["divCheck"]["dyt"]
    hid[0]["dyt"] = round(hid[0]["dyt"] + 0.5, 2)                     # 리츠 하나가 틀려도
    recheck(files, px)
    assert [s for s in files["data"]["stocks"] if s.get("t") not in {x["t"] for x in hid}] == others
    assert files["data"]["divCheck"]["dyt"] == dyt0 - 1


def _pop_dyt(st, dc):                         # 뒤 단계가 그 dyt 만 비운 셈 (집계도 맞게)
    st.pop("dyt")
    dc["dyt"] -= 1


@pytest.mark.parametrize("change, says", [
    (lambda st, dc: st.update(dyt=round(st["dyt"] + 0.5, 2)), "기록의 합 ÷ 종가"),
    (lambda st, dc: st.update(dpsY=st["dpsY"] + 1), "기록과 종목 칸이 달라요"),
    (lambda st, dc: st.update(dvYn=3), "기록과 종목 칸이 달라요"),
    (lambda st, dc: st.update(dvLine=5), "기록과 종목 칸이 달라요"),
    (_pop_dyt, "배당수익률 (dyt) 이 비었어요"),
])
def test_a_mismatched_reit_is_blanked_logged_and_the_publish_goes_on(change, says, capsys):
    files, prev, hid, lists, docs, px = world(dps=((130, 56), (50, 60)))
    run_like_main(files, Client(lists, docs), px)
    change(hid[0], files["data"]["divCheck"])
    dyt0 = files["data"]["divCheck"]["dyt"]
    had = V.num(hid[0].get("dyt")) is not None                                      # 비우기 전에 dyt 가 있던 종목만 집계에서 빼요
    capsys.readouterr()
    bad = recheck(files, px)
    assert [t for t, _ in bad] == [hid[0]["t"]] and says in bad[0][1]
    s = hid[0]
    assert s["dvLine"] == 5 and s["dvPer"] == 1 and not any(k in s for k in ("dyt", "dz", "dpsY", "dvYn", "dvCut", "dvWait"))
    yr = files["data"]["divCheck"]["per"]["yr"]
    assert s["t"] not in yr["ok"] and yr["no"][s["t"]][0] == "match" and says in yr["no"][s["t"]][1]
    assert hid[1]["dvPer"] == 2 and hid[1]["t"] in yr["ok"]                       # 맞는 리츠는 그대로
    assert files["data"]["divCheck"]["dyt"] == dyt0 - (1 if had else 0)
    out = capsys.readouterr().out
    line = [x for x in out.splitlines() if "쓰기 앞 다시 보기" in x and "비운" in x]
    assert len(line) == 1 and line[0].lstrip().startswith("!!") and s["t"] in line[0] and says in line[0] and "발행은 그대로" in line[0]
    mirror(files, hid)
    rep = check(files, prev)
    assert not rep.failed, rep.table()                                              # 발행은 그대로
    r = rows_of(rep)
    assert r[DYT_ROW][3] == "PASS" and r[V.PER_ROW][3] == "PASS", r[V.PER_ROW]
    assert r[V.PER_YR_ROW][3] == "WARN" and "쓰기 앞 다시 보기에서 기록과 맞지 않아 배당수익률을 비운 종목" in r[V.PER_YR_ROW][1]
    json.dumps(files["data"], allow_nan=False)


@pytest.mark.parametrize("change", [
    lambda st: st.update(dyt=round(st["dyt"] + 0.5, 2)),
    lambda st: st.update(dpsY=st["dpsY"] + 1),
    lambda st: st.update(dvLine=5),
])
def test_a_mismatched_yield_that_would_be_shown_still_fails_the_check(change):
    files, prev, hid, lists, docs, px = world()
    run_like_main(files, Client(lists, docs), px)
    change(hid[0])                                                                  # 다시 보기 없이 (또는 다시 보기가 놓친 채) 쓰면
    mirror(files, hid)
    rep = check(files, prev)
    assert rep.failed and rows_of(rep)[DYT_ROW][3] == "FAIL", rep.table()


def test_a_broken_recheck_puts_every_hidden_stock_on_line_1a_and_the_publish_goes_on(monkeypatch):
    files, prev, hid, lists, docs, px = world()
    run_like_main(files, Client(lists, docs), px)

    def boom(*a, **k):
        raise RuntimeError("다시 보기에서 멈춤")
    monkeypatch.setattr(F, "gate_per_yr_ok", boom)
    assert isinstance(recheck(files, px), RuntimeError)
    for st in hid:
        assert st["dvPer"] == 1 and st["dvLine"] == 5 and V.num(st.get("dyt")) is None
    mirror(files, hid)
    rep = check(files, prev)
    assert not rep.failed, rep.table()
    assert rows_of(rep)[V.PER_YR_ROW][3] == "WARN"


def test_the_recheck_keeps_dv_wait_only_where_the_record_says_wait():
    files, prev, hid, lists, docs, px = world(drop_last=(1,))
    run_like_main(files, Client(lists, docs), px)
    yr = files["data"]["divCheck"]["per"]["yr"]
    assert yr["no"][hid[1]["t"]][0] == "wait" and hid[1]["dvWait"] == 1
    before = copy.deepcopy(files["data"])
    recheck(files, px)
    assert files["data"] == before                                                  # 맞는 표시는 그대로
    mirror(files, hid)
    rep = check(files, prev)
    assert not rep.failed and rows_of(rep)[V.PER_YR_ROW][3] == "PASS", rows_of(rep)[V.PER_YR_ROW]
    assert "공시를 기다림 (줄 6c) 1" in rows_of(rep)[V.PER_YR_ROW][1]
    # 기록이 wait 가 아닌 종목의 dvWait · 줄 1a 자리가 아닌 종목의 dvWait 는 빼요
    yr["no"][hid[1]["t"]] = ["count", "1 / 2"]
    recheck(files, px)
    assert "dvWait" not in hid[1]
    hid[0]["dvWait"] = 1                                                            # 1년 치 종목
    recheck(files, px)
    assert "dvWait" not in hid[0] and hid[0]["dvPer"] == 2


def test_the_recheck_puts_dv_cut_back_to_the_record():
    files, prev, hid, lists, docs, px = world(dps=((130, 56), (50, 60)))
    run_like_main(files, Client(lists, docs), px)
    hid[0].pop("dvCut")
    hid[1]["dvCut"] = [1.0, 9.0]
    recheck(files, px)
    assert hid[0]["dvCut"] == [56.0, 130.0] and "dvCut" not in hid[1] and hid[0]["dvPer"] == 2 and hid[1]["dvPer"] == 2


# ── 관문의 경고 줄 (더 엄격하게만 · 경고) ──

@pytest.mark.parametrize("change, says", [
    (lambda d, hid: hid[2].update(dvWait=1), "공시를 기다림 · 그대로 둔 종목의 표시가 기록과 달라요"),                 # 기록은 count
    (lambda d, hid: (d["divCheck"]["per"]["yr"]["no"].update({hid[2]["t"]: ["wait", "1 / 2"]})), "공시를 기다림 · 그대로 둔"),   # 표시가 없어요
    (lambda d, hid: hid[0].update(dvCut=[1.0, 9.0]), "dvCut (줄 6d)"),
    (lambda d, hid: hid[0].update(dvWait=1), "dvCut (줄 6d) · dvWait"),
    (lambda d, hid: next(s for s in d["stocks"] if s.get("t") == "005930").update(dvWait=1), "기록 밖 종목에 1년 치 표시"),
    (lambda d, hid: d["divCheck"]["per"]["yr"]["no"].update({hid[2]["t"]: ["match", "x"]}), "쓰기 앞 다시 보기에서"),
])
def test_the_year_row_warns_on_wait_and_cut_marks_that_disagree_with_the_record(change, says):
    cur, prev, _ = good_pair()
    files, hid = with_year(cur, n_ok=1, n_short=1)
    change(files["data"], hid)
    rep = check(files, prev)
    r = rows_of(rep)[V.PER_YR_ROW]
    assert r[3] == "WARN" and says in r[1], r
    assert not [x for x in rep.rows if x[0] == V.PER_YR_ROW and x[3] == "FAIL"]


# ── 6a · 줄 1b 의 새 글자 ──

def test_the_old_line_1b_is_nowhere_in_the_source_copy_or_built_pages():
    hits = []
    for top in ("src",):
        for dp, _dn, fns in os.walk(os.path.join(ROOT, top)):
            for fn in fns:
                p = os.path.join(dp, fn)
                with open(p, encoding="utf-8", errors="ignore") as f:
                    if "최근 1년 동안 준 배당" in f.read():
                        hits.append(os.path.relpath(p, ROOT))
    for fn in ("app.html", "app-preview.html", "baepsae.html", "styleguide.html", "index.html", "docs/tasks/v18.3-approved-in-chat.md"):
        p = os.path.join(ROOT, fn)
        if os.path.exists(p):
            with open(p, encoding="utf-8", errors="ignore") as f:
                if "최근 1년 동안 준 배당" in f.read():
                    hits.append(fn)
    assert not hits, hits
    assert "준 배당" in OLD_1B                                                       # 이 시험이 찾는 글자가 옛 줄 그대로인지

def test_a_broken_recheck_says_it_was_the_recheck_in_the_log_record_and_gate_row(monkeypatch, capsys):
    """#293 리뷰 3 N2: 쓰기 앞 다시 보기가 멈추면 로그 · 기록 · 관문 줄이 단계가 아니라 다시 보기라고 말해요 (되돌리기는 그대로)."""
    files, prev, hid, lists, docs, px = world()
    run_like_main(files, Client(lists, docs), px)
    capsys.readouterr()

    def boom(*a, **k):
        raise RuntimeError("다시 보기에서 멈춤")
    monkeypatch.setattr(F, "gate_per_yr_ok", boom)
    d = files["data"]
    try:
        F.kr_per_year_recheck(d["stocks"], d["divCheck"], px)
    except Exception as e:                       # noqa: BLE001 — main 과 같아요
        F.kr_per_year_fail(d["divCheck"], e, d["stocks"], where="쓰기 앞 다시 보기")
    out = capsys.readouterr().out
    assert "!! 짧은 회계기간 1년 치 배당수익률 쓰기 앞 다시 보기가 오류로 멈췄어요 (RuntimeError" in out, out
    assert "단계가 오류로 멈췄어요" not in out, out
    yr = d["divCheck"]["per"]["yr"]
    assert yr["src"] == "err" and yr["note"] == "오류 RuntimeError · 쓰기 앞 다시 보기", yr
    for st in hid:
        assert st["dvPer"] == 1 and st["dvLine"] == 5 and V.num(st.get("dyt")) is None
    mirror(files, hid)
    rep = check(files, prev)
    assert not rep.failed, rep.table()
    row = rows_of(rep)[V.PER_YR_ROW]
    assert row[3] == "WARN" and "단계가 오류로 멈췄어요 (오류 RuntimeError · 쓰기 앞 다시 보기)" in row[1], row


def test_a_broken_step_keeps_its_old_log_line_and_note(capsys):
    """기본값 (단계) 은 예전 그대로: 로그 줄과 기록의 note 가 바뀌지 않아요."""
    counts = {"per": {"hid": []}}
    F.kr_per_year_fail(counts, RuntimeError("x"))
    out = capsys.readouterr().out
    assert "!! 짧은 회계기간 1년 치 배당수익률 단계가 오류로 멈췄어요 (RuntimeError: x)" in out, out
    assert counts["per"]["yr"]["note"] == "오류 RuntimeError"


def test_main_passes_the_recheck_label():
    """main 의 다시 보기 except 가 where 를 넘겨요 (단계 except 는 기본값 그대로)."""
    src = open(os.path.join(os.path.dirname(os.path.abspath(F.__file__)), "fetch_data.py"), encoding="utf-8").read()
    assert src.count('kr_per_year_fail(div_counts, e, kr, where="쓰기 앞 다시 보기")') == 1
    assert src.count("kr_per_year_fail(div_counts, e, kr)\n") == 1

