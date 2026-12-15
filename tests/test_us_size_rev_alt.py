# -*- coding: utf-8 -*-
"""2026-12-13 (claude/us-qrev-fix) — 야후가 2026-12-08 무렵부터 분기 매출 줄 TotalRevenue 를 주지 않아요 (분기 · 연간 · 최근 12개월 모두 ·
자본 줄 CommonStockEquity 는 그대로). 그래서 다시 받은 회사마다 qrev 가 줄 없음(noRow)으로 지워져, 12-07 발행본의 719곳이 12-11 발행본에는
4곳이 됐어요 — 소리 없이 (관문 경고 한 줄뿐).

여기서 보는 것 (네트워크 없음 · 더한 시험만):
- 같은 요청에 OperatingRevenue 를 더 물어 TotalRevenue 가 없거나 더 낡았을 때 대신 써요 (같은 분기면 TotalRevenue) · 쓴 줄을 항목에 적어요 (rs)
- 받지 못하면 예전 값과 함께 그 줄 이름도 그대로
- 채운 qrev 가 어느 줄에서 왔는지 수를 로그와 usSize.qrevSrc 에 (대신 쓴 수가 있으면 그 수를 말해요)
- 답은 왔는데 그 줄이 없어 보관본의 좋은 값을 지우면 크게 (!! 줄 · 수 · 이름 · usSize.lost) — 12-08 같은 날이 다시 소리 없이 지나가지 않게
- 관문 줄은 그대로 (경고만 · 새 칸이 있어도 통과 · 낱말 검사)
"""
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
from test_us_min_sizes import TODAY, US_PX, gate, data_of, rec, step, stmt, table  # noqa: E402


def yahoo_now(op=(1.15e9, 1.1e9, 1.0e9), eq=(5.0e9, 4.9e9, 4.8e9)):
    """2026-12-08 뒤의 야후 답: TotalRevenue 줄 없이 OperatingRevenue · CommonStockEquity (probe 2026-12-13 · 60곳 모두 이 모양)."""
    rows = {}
    if op is not None:
        rows["OperatingRevenue"] = list(op)
    if eq is not None:
        rows["CommonStockEquity"] = list(eq)
    return table(rows)


def test_the_request_asks_the_old_rows_and_the_one_stand_in_row():
    assert F.US_SIZE_ROWS == (("qrev", "TotalRevenue"), ("qeq", "CommonStockEquity"))   # 칸과 앞 줄은 그대로
    assert F.US_SIZE_ALT == {"qrev": ("OperatingRevenue",)}                             # 자본은 대신 쓰는 줄이 없어요
    assert F.US_SIZE_ASK == ("TotalRevenue", "CommonStockEquity", "OperatingRevenue")


def test_entry_uses_operating_revenue_when_total_revenue_is_gone_and_says_so():
    e = F.us_size_entry(yahoo_now(), None, TODAY)
    assert e == {"at": "2026-11-23", "seen": True, "qrev": ["2026-09-30", 1150000000], "qeq": ["2026-09-30", 5000000000],
                 "rs": {"qrev": "OperatingRevenue"}}, e
    both = table({"TotalRevenue": [1.2e9, 1.1e9, 1.0e9], "OperatingRevenue": [1.15e9, 1.0e9, 0.9e9], "CommonStockEquity": [5e9, 5e9, 5e9]})
    e = F.us_size_entry(both, None, TODAY)
    assert e["qrev"] == ["2026-09-30", 1200000000] and "rs" not in e                          # 같은 분기면 TotalRevenue (예전과 같은 값)
    nan_tr = table({"TotalRevenue": [np.nan, np.nan, np.nan], "OperatingRevenue": [7e8, 6e8, 5e8], "CommonStockEquity": [5e9, 5e9, 5e9]})
    assert F.us_size_entry(nan_tr, None, TODAY)["rs"] == {"qrev": "OperatingRevenue"}        # 줄은 있는데 숫자가 없어도
    stale_tr = table({"TotalRevenue": [np.nan, 1.1e9, 1.0e9], "OperatingRevenue": [1.15e9, 1.0e9, 0.9e9], "CommonStockEquity": [5e9, 5e9, 5e9]})
    e = F.us_size_entry(stale_tr, None, TODAY)
    assert e["qrev"] == ["2026-09-30", 1150000000] and e["rs"] == {"qrev": "OperatingRevenue"}   # TotalRevenue 가 한 분기 낡았으면 새 분기
    newer_tr = table({"TotalRevenue": [1.2e9, 1.1e9, 1.0e9], "OperatingRevenue": [np.nan, 1.0e9, 0.9e9], "CommonStockEquity": [5e9, 5e9, 5e9]})
    e = F.us_size_entry(newer_tr, None, TODAY)
    assert e["qrev"] == ["2026-09-30", 1200000000] and "rs" not in e
    e = F.us_size_entry(yahoo_now(op=None), None, TODAY)                                      # 둘 다 없음: 예전처럼 줄 없음
    assert e == {"at": "2026-11-23", "seen": True, "qrev": None, "qeq": ["2026-09-30", 5000000000], "no": {"qrev": "noRow"}}, e


def test_a_failed_refresh_keeps_the_value_and_the_row_it_came_from():
    e = F.us_size_entry(yahoo_now(), None, TODAY)
    later = TODAY + dt.timedelta(days=8)
    for nothing in (None, pd.DataFrame()):
        k = F.us_size_entry(nothing, e, later)
        assert k["qrev"] == ["2026-09-30", 1150000000] and k["rs"] == {"qrev": "OperatingRevenue"} and k["old"] == ["qrev", "qeq"], k
    k = F.us_size_entry(stmt(), e, later)                                                     # TotalRevenue 가 돌아오면 그 줄 · rs 없어요
    assert k["qrev"] == ["2026-09-30", 1200000000] and "rs" not in k
    assert "rs" not in F.us_size_entry(None, {"at": "2026-11-01", "qrev": None, "qeq": None, "rs": {"qrev": "OperatingRevenue"}}, later)


def test_step_fills_from_the_stand_in_row_and_counts_where_each_value_came_from(tmp_path):
    names = ["AAA", "BBB", "CCC"]
    curs = {t: "USD" for t in names}
    r, lines, calls = step(tmp_path, [rec(t) for t in names], curs, lambda t: stmt() if t == "AAA" else yahoo_now(), workers=1)
    assert sorted(calls) == names and r["qrev"] == 3 and r["qeq"] == 3, r
    assert r["qrevSrc"] == {"TotalRevenue": 1, "OperatingRevenue": 2} and r["lost"] == {"qrev": 0, "qeq": 0}, r
    assert "OperatingRevenue" in r["src"] and "CommonStockEquity" in r["src"]
    src_line = [x for x in lines if "미국 qrev 출처" in x]
    assert len(src_line) == 1 and src_line[0].startswith("· ") and "OperatingRevenue 2" in src_line[0] and "TotalRevenue 1" in src_line[0], lines
    assert "2곳은 TotalRevenue 줄이 없거나 더 낡아 대신 쓴 줄" in src_line[0]
    assert not any("보관본의 값을 지운" in x for x in lines)
    out = [rec(t) for t in names]
    r, lines, calls = step(tmp_path, out, curs, lambda t: stmt(), today=TODAY + dt.timedelta(days=1))   # 7일 안: 보관본 · 출처 수 그대로
    assert calls == [] and r["qrevSrc"] == {"TotalRevenue": 1, "OperatingRevenue": 2}
    assert {x["t"]: x["qrev"] for x in out} == {"AAA": 1200000000, "BBB": 1150000000, "CCC": 1150000000}
    json.dumps(r, allow_nan=False)


def test_the_12_08_day_again_good_values_wiped_by_a_reply_without_the_row_are_loud(tmp_path):
    """2026-12-08 다시 보기: 보관본의 좋은 qrev 가 있는 회사에 매출 줄이 하나도 없는 답이 오면, 예전처럼 줄 없음으로 지우되 (반기 보고 회사가
    분기 매출을 내지 않게 된 것일 수도 있어요) 그 수와 이름을 !! 줄과 usSize.lost 에 남겨요."""
    names = [f"T{i:02d}" for i in range(35)]
    curs = {t: "USD" for t in names}
    step(tmp_path, [rec(t) for t in names], curs, lambda t: stmt())
    r, lines, calls = step(tmp_path, [rec(t) for t in names], curs, lambda t: yahoo_now(op=None), today=TODAY + dt.timedelta(days=8))
    assert sorted(calls) == names and r["qrev"] == 0 and r["qeq"] == 35 and r["lost"] == {"qrev": 35, "qeq": 0}, r
    assert r["qrevSrc"] == {} and r["why"]["qrev"] == {"noRow": 35}
    head = [x for x in lines if "미국 회사 크기 (" in x]
    assert len(head) == 1 and head[0].startswith("  !! "), head
    lost = [x for x in lines if "보관본의 값을 지운 회사" in x]
    assert len(lost) == 1 and lost[0].startswith("  !! ") and "qrev 35곳 (T00, T01" in lost[0] and "외 5곳" in lost[0], lost
    assert "qeq" not in lost[0].split("—")[1].split("·")[0]
    assert any(x.startswith("· 미국 qrev 출처 (채운 0곳): 없음") for x in lines), lines
    r, lines, calls = step(tmp_path, [rec(t) for t in names], curs, lambda t: yahoo_now(op=None), today=TODAY + dt.timedelta(days=16))
    assert r["lost"] == {"qrev": 0, "qeq": 0} and not any("보관본의 값을 지운" in x for x in lines)   # 이미 빈 칸은 다시 세지 않아요


def test_the_12_08_day_with_the_fix_keeps_qrev_filled(tmp_path):
    names = ["AAA", "BBB"]
    curs = {t: "USD" for t in names}
    step(tmp_path, [rec(t) for t in names], curs, lambda t: stmt())
    out = [rec(t) for t in names]
    r, lines, calls = step(tmp_path, out, curs, lambda t: yahoo_now(), today=TODAY + dt.timedelta(days=8))
    assert sorted(calls) == names and r["qrev"] == 2 and r["lost"] == {"qrev": 0, "qeq": 0} and r["qrevSrc"] == {"OperatingRevenue": 2}, r
    assert all(x["qrev"] == 1150000000 and x["qrevD"] == "2026-09-30" for x in out)


def test_a_failed_refresh_is_not_counted_as_lost(tmp_path):
    names = ["AAA", "BBB"]
    curs = {t: "USD" for t in names}
    step(tmp_path, [rec(t) for t in names], curs, lambda t: stmt())
    r, lines, calls = step(tmp_path, [rec(t) for t in names], curs, lambda t: (_ for _ in ()).throw(OSError("down")),
                           today=TODAY + dt.timedelta(days=8), workers=1)
    assert r["err"] == 2 and r["kept"] == 2 and r["qrev"] == 2 and r["lost"] == {"qrev": 0, "qeq": 0}, r


def test_the_record_passes_the_gate_and_its_word_check():
    bad = [p for p, v in V.text_values({k: F.UNITS[k] for k in ("qrev", "usSize")}) if V.BAD_WORD.search(v)]
    assert bad == []
    assert "OperatingRevenue" in F.UNITS["qrev"] and "qrevSrc" in F.UNITS["usSize"] and "lost" in F.UNITS["usSize"]
    r = {"v": 1, "unit": "USD", "src": "yahoo quarterly statements (TotalRevenue, else OperatingRevenue; CommonStockEquity)", "n": 2, "usd": 2,
         "qrev": 2, "qeq": 2, "noData": {"qrev": 0, "qeq": 0}, "pending": 0, "why": {"qrev": {}, "qeq": {}}, "cached": 2, "perRun": 300, "asked": 2,
         "req": 2, "ok": 2, "empty": 0, "err": 0, "time": 0, "stop": None, "kept": 0, "qrevSrc": {"OperatingRevenue": 2}, "lost": {"qrev": 0, "qeq": 0}}
    assert [p for p, v in V.text_values(r) if V.BAD_WORD.search(v)] == []
    good = [rec(t, qrev=10, qrevD="2026-09-30", qeq=20, qeqD="2026-09-30") for t in ("AAA", "BBB")]
    assert gate(data_of(good, r))[0] == "PASS"
    assert US_PX < TODAY


def test_gate_warns_on_a_mass_wipe_and_only_notes_a_few():
    """관문 줄은 경고만 그대로 (gate() 가 PASS · WARN 만 받아요). usSize.lost 가 한 칸에서 10곳 이상이면 경고 · 그보다 적으면 수만 적어요 ·
    이 칸이 없는 예전 기록은 예전처럼."""
    from test_us_min_sizes import REC, good
    rows = [good("AAA"), good("BBB"), rec("CCC", fcur="EUR")]
    assert gate(data_of(rows, REC))[0] == "PASS"
    st, val = gate(data_of(rows, dict(REC, lost={"qrev": 300, "qeq": 0})))
    assert st == "WARN" and val.startswith("답은 왔는데 그 줄이 없어 보관본의 값을 지운 회사 qrev 300 (한꺼번에 많아요"), val
    assert "qeq 0" not in val
    st, val = gate(data_of(rows, dict(REC, lost={"qrev": 3, "qeq": 1}, qrevSrc={"OperatingRevenue": 2})))
    assert st == "PASS" and "보관본의 값을 지운 회사 qrev 3 · qeq 1" in val and "매출 출처 OperatingRevenue 2" in val, val
    for odd in ({"qrev": True}, {"qrev": "300"}, ["qrev"], None):
        assert gate(data_of(rows, dict(REC, lost=odd)))[0] == "PASS"                           # 모양이 이상해도 멈추지 않아요 (세지 않아요)
    assert V.US_SIZE_LOST_WARN == 10


def test_entries_wiped_since_12_08_by_the_old_request_are_asked_again_once():
    """예전 코드가 2026-12-08 부터 qrev 를 줄 없음으로 지운 항목은 7일을 기다리지 않고 ① 에서 다시 (한 번). 새 코드가 받은 항목(alt)과 그 전의
    줄 없음(반기 보고 회사)은 예전처럼 7일마다."""
    today = dt.date(2026, 12, 13)                                                              # W07 (12-07) 은 아직 7일 안
    wiped = lambda at, **kw: {"at": at, "seen": True, "qrev": None, "qeq": ["2026-09-30", 1], "no": {"qrev": "noRow"}, **kw}   # noqa: E731
    cache = {"W09": wiped("2026-12-09"), "W12": wiped("2026-12-12"), "W08": wiped("2026-12-08"), "W07": wiped("2026-12-07"),
             "NEWCODE": wiped("2026-12-12", alt=True), "HALF": wiped("2026-11-20"), "GOOD": {"at": "2026-12-12", "seen": True,
             "qrev": ["2026-09-30", 5], "qeq": ["2026-09-30", 5]}}
    caps = {"W09": 10.0, "W12": 30.0, "W08": 20.0, "W07": 5.0, "HALF": 1.0}
    ask, n1, n2, n3 = F.us_size_order(sorted(cache), cache, caps, today)
    assert ask == ["W12", "W08", "W09", "HALF"] and (n1, n2, n3) == (3, 1, 0), ask     # ① 큰 순 · W07 (12-07) · 새 코드 · 좋은 값은 7일 안
    assert F.US_SIZE_REASK_FROM == dt.date(2026, 12, 8)
    assert not F.us_size_reask(None) and not F.us_size_reask(wiped("x")) and not F.us_size_reask(dict(wiped("2026-12-09"), no={"qeq": "noRow"}))


def test_the_re_ask_fills_from_the_stand_in_row_and_happens_once(tmp_path):
    import gzip
    names = ["AAA", "BBB", "CCC"]
    path = tmp_path / "us-size.json.gz"
    old = {t: {"at": "2026-12-10", "seen": True, "qrev": None, "qeq": ["2026-09-30", 5000000000], "no": {"qrev": "noRow"}} for t in names}
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(old, f)
    curs = {t: "USD" for t in names}
    r, lines, calls = step(tmp_path, [rec(t) for t in names], curs, lambda t: yahoo_now(), today=dt.date(2026, 12, 14), workers=1)
    assert sorted(calls) == names and r["qrev"] == 3 and r["qrevSrc"] == {"OperatingRevenue": 3} and r["lost"] == {"qrev": 0, "qeq": 0}, r
    back = F.load_us_size(str(path))
    assert all(back[t]["alt"] is True and back[t]["rs"] == {"qrev": "OperatingRevenue"} for t in names), back
    r, lines, calls = step(tmp_path, [rec(t) for t in names], curs, lambda t: yahoo_now(op=None), today=dt.date(2026, 12, 15), workers=1)
    assert calls == [] and r["qrev"] == 3                                                       # 한 번만: 다음 실행은 7일 규칙대로
