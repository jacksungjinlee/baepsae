# -*- coding: utf-8 -*-
"""12개월보다 짧은 회계기간 종목의 실적 숨김 (Jack, 2026-12-30 답 4 · 옵션 a 줄 4a → 옵션 b 줄 4c).

리츠 대부분은 한 해에 사업보고서를 두 번 넘게 내요 (6개월 · 3개월 회계기간). 보고서 하나의 순이익 · 매출을 1년 치로 계산해서 PER 이 몇 배로
부풀었어요 (신한알파리츠 PER 275.5배 · 1년 치로는 약 48배 · SK리츠 매출 703.6억 = 한 분기). #287 과 같은 규칙 (divCheck.per.T · 손으로 고른
목록 없음) 으로 걸린 종목의 PER · EPS · ROE · 매출 (corp.json rev 세 해) · 매출 증가율 (g3) · 수익성 점수 (qz) 를 점수 매기기 전에 비우고
perShort 1 을 달아요 (fetch_data.kr_short_hide · build_corp). 기록은 data.json perHide, 관문은 경고 줄 하나 (발행을 막는 줄은 Jack 이 정해요).
줄 4c (같은 날 저녁, 안 b): corp.json 의 영업이익 · 순이익 세 기간 (op · ni) · 지배주주 순이익 (nio3) · EV/EBITDA · EV/매출 · P/CF 와 DCF 자동 채움
(dcfReady) 도 비우고, 3년 연속 순손실 검사 (fl.l3 · flRan 의 l3) 는 켜졌든 꺼졌든 돌리지 않은 것으로 둬요 (#310 리뷰 S4). EPS · ROE 영수증은 빼요
(줄 4a 때의 epsInHeld 도 없어요).
같은 기간끼리 나눈 비율 (영업이익률 · 이자보상배율) 과 재무상태표 숫자 (부채비율 · PBR · BPS · 유동비율 · 자본잠식) 는 그대로예요.
"""
import copy
import inspect
import json
import math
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
from fixture_data import good_pair  # noqa: E402

LINE_4C = "보고서 하나에 담긴 기간이 1년보다 짧은데 1년 치로 계산하고 있었어요. 고치는 동안 매출과 이익, 그리고 이 숫자로 계산하는 지표를 비워 두었어요."   # Jack, 2026-12-30 (답 4 · 안 b · 줄 4c), 글자 그대로
NAMED = ("per", "eps", "roe", "g3", "qz")
PER = {"v": 1, "on": True, "src": "dart", "T": ["100001", "100002", "100009"]}     # 100009: 걸렸지만 이 실행의 종목이 아니에요 (154030 처럼)


def rows():
    """걸린 종목 둘 (숫자가 있는 리츠 · 비울 숫자가 없는 회사 = 이엠티의 꼴) 과 걸리지 않은 종목 둘. 숫자는 2026-12-29 종가 발행본의 신한알파리츠 ·
    SK리츠 · 삼성전자 꼴."""
    kr = [
        dict(t="100001", nk="가짜알파리츠", cls="kr", price=5630.0, cap=0.68, shr=120940123, per=275.5, eps=21.0, roe=1.1, g3=19.2, qz=39, pbr=1.07,
             bps=5254.0, dyt=None, opm=61.7, debt=120.0, fy=2025, mz=40, lz=70, pz=80, vz=55),
        dict(t="100002", nk="가짜이엠티", cls="kr", price=1000.0, cap=0.01, shr=10000000, pbr=0.5, fy=2025, mz=10, lz=20, pz=95, vz=90),
        dict(t="100003", nk="가짜전자", cls="kr", price=55000.0, cap=330.0, shr=5969782550, per=8.7, eps=25780.0, roe=10.4, g3=13.5, qz=82,
             pbr=1.1, bps=50000.0, opm=10.9, debt=30.0, fy=2025, mz=60, lz=50, pz=1, vz=40),
        dict(t="100004", nk="가짜화학", cls="kr", price=300000.0, cap=21.0, shr=70000000, per=30.0, eps=10000.0, roe=4.0, g3=-3.0, qz=55,
             pbr=0.9, bps=330000.0, opm=3.0, debt=80.0, fy=2025, mz=30, lz=40, pz=20, vz=60),
    ]
    extra = {
        "100001": {"epsIn": {"ni": 25.2, "b": "o", "p": "ttm", "sh": 120940123}, "bpsIn": {"eq": 6353.8, "p": "fy"},
                   "roeIn": {"ni": 67.5, "eq": 6353.8, "b": "o", "p": "fy"}, "cash3": [200.0, 190.0, 180.0]},
        "100003": {"epsIn": {"ni": 345000.0, "b": "o", "p": "ttm", "sh": 5969782550}, "bpsIn": {"eq": 3000000.0, "p": "fy"},
                   "roeIn": {"ni": 345000.0, "eq": 3000000.0, "b": "o", "p": "fy"}},
        "100004": {"epsIn": {"ni": 7000.0, "b": "o", "p": "fy", "sh": 70000000}, "roeIn": {"ni": 7000.0, "eq": 175000.0, "b": "o", "p": "fy"}},
    }
    fin = {
        "100001": {"rev": [828.5, 686.3, 583.1], "op": [510.9, 450.9, 337.8], "ni": [113.1, 124.3, 46.5]},
        "100002": {"rev": [None, None, None], "op": [None, None, None], "ni": [None, None, None]},
        "100003": {"rev": [3336059.4, 3008709.0, 2589354.9], "op": [327260.0, 65670.0, 433766.0], "ni": [344514.0, 154871.0, 556541.0]},
        "100004": {"rev": [480000.0, 495000.0, 500000.0], "op": [14400.0, 20000.0, 30000.0], "ni": [7000.0, 9000.0, 15000.0]},
    }
    return kr, extra, fin


def hide(per=PER, kr=None, extra=None, fin=None):
    if kr is None:
        kr, extra, fin = rows()
    rec = F.kr_short_hide(kr, extra, fin, copy.deepcopy(per))
    return rec, {s["t"]: s for s in kr}, extra, fin


# ── 파이프라인 ──

def test_the_gate_and_the_pipeline_blank_the_same_figures():
    assert F.KR_SHORT_DATA == V.SHORT_DATA == NAMED


def test_a_caught_stock_loses_exactly_the_named_figures_and_gets_one_mark(capsys):
    before = {s["t"]: dict(s) for s in rows()[0]}
    rec, by, extra, fin = hide()
    a = by["100001"]
    assert rec == {"v": 1, "src": "dart", "hid": ["100001"], "nil": ["100002"]}
    assert all(k not in a for k in NAMED) and a["perShort"] == 1
    # 나머지 칸은 그대로 (PBR · BPS · 영업이익률 · 부채비율 · 다른 점수 — 기간 길이가 바꾸지 않는 숫자예요)
    assert {k: v for k, v in a.items() if k != "perShort"} == {k: v for k, v in before["100001"].items() if k not in NAMED}
    out = capsys.readouterr().out
    assert "!! 짧은 회계기간 실적 숨김: 1종목 (100001 가짜알파리츠)" in out and "그대로 1: 100002 가짜이엠티" in out


def test_the_eps_and_roe_receipts_are_dropped():
    # 줄 4c: 그 영수증으로 읽던 DCF · 배당성향도 비워요 — 줄 4a 때처럼 epsInHeld 로 옮기지 않아요
    kr, extra, fin = rows()
    was = copy.deepcopy(extra["100001"])
    rec, by, extra, fin = hide(kr=kr, extra=extra, fin=fin)
    e = extra["100001"]
    assert "epsIn" not in e and "epsInHeld" not in e and "roeIn" not in e
    assert e["bpsIn"] == was["bpsIn"] and e["cash3"] == was["cash3"]          # BPS (PBR) 와 배당 원값은 그대로


def test_a_caught_stock_with_nothing_to_blank_stays_as_it_is():
    before = rows()[0][1]
    rec, by, extra, fin = hide()
    assert by["100002"] == before and "100002" not in extra                    # 이엠티의 꼴: 표시도 없어요 (기록의 nil)


def test_stocks_not_caught_are_byte_identical():
    kr0, extra0, fin0 = rows()
    rec, by, extra, fin = hide()
    for t in ("100003", "100004"):
        assert json.dumps(by[t], sort_keys=True) == json.dumps(next(s for s in kr0 if s["t"] == t), sort_keys=True)
        assert json.dumps(extra[t], sort_keys=True) == json.dumps(extra0[t], sort_keys=True)
    assert fin == fin0                                                          # 재무제표 자체는 바꾸지 않아요 (매출은 build_corp 가 행에서)


@pytest.mark.parametrize("src", ["prev", "prevT"])
def test_the_caught_list_is_used_whatever_its_source_and_said_loudly(src, capsys):
    rec, by, extra, fin = hide(per={**PER, "src": src})
    assert rec["hid"] == ["100001"] and rec["src"] == src and by["100001"]["perShort"] == 1
    assert f"걸린 종목 출처 {src}" in capsys.readouterr().out


@pytest.mark.parametrize("per", [None, {**PER, "on": False}, {"v": 1, "on": True, "src": "none", "T": []}])
def test_no_record_or_the_switch_off_hides_nothing(per, capsys):
    kr0 = rows()[0]
    rec, by, extra, fin = hide(per=per)
    assert rec["hid"] == [] and rec["nil"] == []
    assert [by[s["t"]] for s in kr0] == kr0
    assert "짧은 회계기간 실적 숨김: 0종목" in capsys.readouterr().out


def test_old_marks_never_survive_a_run():
    kr, extra, fin = rows()
    kr[2]["perShort"] = 1                                                        # 지난 실행의 표시가 남은 행 (걸리지 않은 종목)
    rec, by, extra, fin = hide(kr=kr, extra=extra, fin=fin)
    assert "perShort" not in by["100003"] and by["100001"]["perShort"] == 1


def test_a_caught_stock_with_only_sales_is_still_marked_so_its_sales_go():
    kr, extra, fin = rows()
    s = kr[1]
    fin["100002"]["rev"] = [12.0, None, None]
    rec, by, extra, fin = hide(kr=kr, extra=extra, fin=fin)
    assert rec["hid"] == ["100001", "100002"] and s["perShort"] == 1


def test_nan_inputs_never_reach_the_files(tmp_path):
    kr, extra, fin = rows()
    kr[0]["per"] = float("nan")
    kr[0]["roe"] = float("inf")
    rec, by, extra, fin = hide(kr=kr, extra=extra, fin=fin)
    assert by["100001"]["perShort"] == 1 and "per" not in by["100001"] and "roe" not in by["100001"]
    json.dumps({"perHide": rec, "stocks": list(by.values())}, allow_nan=False)
    F.write_json(str(tmp_path / "x.json"), {"perHide": rec, "stocks": list(by.values())})


# ── 점수: 비운 종목은 순위에 들어가지 않아요 (0 으로 매기지 않아요) ──

def test_the_profit_score_ranks_without_the_blanked_stocks():
    rec, by, extra, fin = hide()
    kr = list(by.values())
    F.add_percentiles(kr)
    assert "qz" not in by["100001"] and "qz" not in by["100002"]
    # ROE 가 있는 두 회사끼리만 (pandas rank pct: 빈 칸은 순위에도 분모에도 없어요): 4.0 → 50 · 10.4 → 100
    assert (by["100004"]["qz"], by["100003"]["qz"]) == (50, 100)
    # 걸린 종목이 처음부터 ROE 가 없던 것과 같은 점수 (가장 높은 ROE 였어도 남의 점수를 밀어내지 않아요)
    kr2 = [dict(s) for s in rows()[0] if s["t"] != "100001"]
    F.add_percentiles(kr2)
    assert {s["t"]: s.get("qz") for s in kr2 if s["t"] != "100002"} == {"100003": 100, "100004": 50}


# ── corp.json ──

def test_corp_json_blanks_every_year_of_sales_and_carries_the_mark():
    rec, by, extra, fin = hide()
    corp = F.build_corp(list(by.values()), fin, "2026-12-30", extra=extra)
    c = {x["t"]: x for x in corp["companies"]}
    a = c["100001"]
    assert a["rev"] == [None, None, None] and a["perShort"] == 1
    assert all(a.get(k) is None for k in NAMED)
    assert a["op"] == [None, None, None] and a["ni"] == [None, None, None]                # 줄 4c: 영업이익 · 순이익 세 기간도
    assert "epsInHeld" not in a and "epsIn" not in a and "roeIn" not in a and a["dcfReady"] is False
    assert fin["100001"]["rev"] == [828.5, 686.3, 583.1]                                  # 재무제표의 목록은 그대로 (새 목록)
    for t in ("100002", "100003", "100004"):
        assert "perShort" not in c[t] and "epsInHeld" not in c[t]
    assert c["100003"]["rev"] == fin["100003"]["rev"] and c["100003"]["epsIn"] == extra["100003"]["epsIn"]


@pytest.mark.parametrize("how", ["unit", "foreign"])
def test_a_company_whose_amounts_are_all_blank_keeps_no_held_receipt(how):
    kr, extra, fin = rows()
    if how == "unit":
        kr[0]["unitChk"] = ["scale"]
    else:
        fin["100001"]["cur"] = "USD"                                              # 재무제표 통화가 원화가 아님 (두산밥캣의 꼴)
    rec, by, extra, fin = hide(kr=kr, extra=extra, fin=fin)
    assert how == "unit" or F.stmt_cur_of(fin["100001"]) == "USD"
    a = next(x for x in F.build_corp(list(by.values()), fin, "2026-12-30", extra=extra)["companies"] if x["t"] == "100001")
    assert a["perShort"] == 1 and "epsInHeld" not in a and a["rev"] == [None, None, None]


# ── main · 기록 · UNITS ──

def test_main_hides_after_the_dividend_step_and_before_the_checks_scores_and_corp_json():
    src = inspect.getsource(F.main)
    i = src.index("per_hide = kr_short_hide(kr, mult_extra, fin_map, per_rec)")
    assert src.index("div_counts, corp_extra = apply_div_basis(") < i < src.index("for t, e in mult_extra.items():")
    assert i < src.index("inc_check = income_check(kr, fin_map, mult_extra)") < src.index("add_percentiles(kr)") < src.index("corp = build_corp(kr, fin_map")
    assert src.count("kr_short_hide(") == 1
    # 멈추면 아무것도 비우지 않고 크게 말해요 (관문이 경고해요)
    j = src.index("except Exception as e:", i)
    assert src.index('per_hide = {"v": 1, "src": None, "hid": [], "nil": [], "err":', j) < src.index("짧은 회계기간 실적 숨김이 오류로 멈췄어요", j)
    assert '"perHide": per_hide,' in src and src.index('"perHide": per_hide,') < src.index("write_json(OUT, payload)")


def test_units_describe_the_new_fields_without_banned_words():
    assert "perShort" in F.UNITS and "perHide" in F.UNITS
    assert [p for p, v in V.text_values({k: F.UNITS[k] for k in ("perShort", "perHide")}) if V.BAD_WORD.search(v)] == []


def test_the_line_is_jacks_line_byte_for_byte():
    src = open(os.path.join(ROOT, "src", "copy", "v2.js"), encoding="utf-8").read()
    assert f'perShort: "{LINE_4C}",   // chat (Jack, 2026-12-30, answer 4, line 4c)' in src
    old = open(os.path.join(ROOT, "src", "fixnote.jsx"), encoding="utf-8").read()
    assert f'export const FIX_PER_SHORT = "{LINE_4C}";' in old
    doc = open(os.path.join(ROOT, "docs", "tasks", "v18.3-approved-in-chat.md"), encoding="utf-8").read()
    assert f"| `fix.perShort` | {LINE_4C} |" in doc


# ── 관문 (경고만) ──

def with_short(files, ts, nil=(), src="dart"):
    """좋은 픽스처의 종목 ts 를 파이프라인처럼 숨겨요 (data.json 칸 없음 · corp.json 칸 null · 매출 · 영업이익 · 순이익 세 기간 null · perShort 1 ·
    줄 4c: epsIn · roeIn · KR_SHORT_CORP 칸 없음 · dcfReady false · 3년 연속 순손실 검사 (fl.l3 · flRan 의 l3) 없음 — 켜졌든 꺼졌든, #310 리뷰 S4)."""
    kr = [s for s in files["data"]["stocks"] if s.get("cls") == "kr"]
    by = {s["t"]: s for s in kr}
    cby = {c["t"]: c for c in files["corp"]["companies"]}
    for t in ts:
        s, c = by[t], cby[t]
        for k in NAMED:
            s.pop(k, None)
            c[k] = None
        s["perShort"] = 1
        c["perShort"] = 1
        c["rev"], c["op"], c["ni"] = [None, None, None], [None, None, None], [None, None, None]
        for k in ("epsIn", "roeIn") + F.KR_SHORT_CORP:
            c.pop(k, None)
        c["dcfReady"] = False
        if isinstance(c.get("fl"), dict) and c["fl"].get("l3"):
            c["fl"] = {k: v for k, v in c["fl"].items() if k != "l3"}
            if not c["fl"]:
                c.pop("fl")
        if isinstance(c.get("flRan"), list):
            c["flRan"] = [k for k in c["flRan"] if k != "l3"]
    files["data"]["perHide"] = {"v": 1, "src": src, "hid": sorted(ts), "nil": sorted(nil)}
    return files


@pytest.fixture
def short_pair():
    cur, prev, _ = good_pair()
    files, hid, kept = with_per(cur, n=2, kept=1)
    T = files["data"]["divCheck"]["per"]["T"]
    return with_short(files, T), prev, T


def test_hidden_stocks_pass_every_row(short_pair):
    cur, prev, T = short_pair
    rep = check(cur, prev)
    assert not rep.failed, rep.table()
    r = rows_of(rep)[V.SHORT_ROW]
    assert r[3] == "PASS" and f"표시 {len(T)} · 걸렸지만 비울 숫자 없음 0 · dart" in r[1], r


def test_before_the_first_publish_the_record_is_only_a_warning():
    cur, prev, _ = good_pair()
    rep = check(cur, prev)
    r = rows_of(rep)[V.SHORT_ROW]
    assert r[3] == "WARN" and "기록 없음" in r[1]
    assert not [x for x in rep.rows if x[0] == V.SHORT_ROW and x[3] == "FAIL"]


def _stock(files, t):
    return next(s for s in files["data"]["stocks"] if s["t"] == t)


def _co(files, t):
    return next(c for c in files["corp"]["companies"] if c["t"] == t)


def _other(files, T):
    return next(s["t"] for s in files["data"]["stocks"] if s.get("cls") == "kr" and s["t"] not in T and s["t"] not in V.MUST)


@pytest.mark.parametrize("change, says", [
    (lambda f, T: _stock(f, T[0]).pop("perShort"), "perShort 표시와 기록"),
    (lambda f, T: _stock(f, _other(f, T)).update(perShort=1), "perShort 표시와 기록"),
    (lambda f, T: _stock(f, T[0]).update(perShort=True), "perShort 표시와 기록"),
    (lambda f, T: _co(f, T[0]).pop("perShort"), "corp.json perShort"),
    (lambda f, T: _stock(f, T[0]).update(per=275.5), "보여요 (data.json)"),
    (lambda f, T: _co(f, T[0]).update(roe=1.1), "남았어요 (corp.json)"),
    (lambda f, T: _co(f, T[0]).update(rev=[703.6, None, None]), "매출 (corp.json rev)"),
    (lambda f, T: _co(f, T[0]).update(epsIn={"ni": 1.0, "b": "o", "p": "fy", "sh": 1}), "영수증"),
    (lambda f, T: _co(f, T[0]).update(roeIn={"ni": 1.0, "eq": 2.0, "b": "o", "p": "fy"}), "영수증"),
    (lambda f, T: _co(f, _other(f, T)).update(epsInHeld={"ni": 1.0}), "epsInHeld"),
    (lambda f, T: f["data"]["perHide"]["hid"].append(_other(f, T)), "T) 밖"),
    (lambda f, T: f["data"]["perHide"]["hid"].remove(T[0]), "기록에 없어요"),
    (lambda f, T: f["data"]["perHide"].update(nil=[T[0]]), "겹쳐요"),
    (lambda f, T: f["data"]["perHide"].update(v=2), "모양"),
    (lambda f, T: f["data"]["perHide"].update(hid="x"), "모양"),
    (lambda f, T: f["data"]["perHide"].update(src="what"), "모양"),
    (lambda f, T: f["data"]["perHide"].update(err="KeyError: 'x'"), "오류로 멈춰"),
    (lambda f, T: f["data"]["perHide"].update(src="prev"), "지난 발행본"),
    (lambda f, T: f["data"].pop("perHide"), "기록 없음"),
])
def test_record_problems_are_warnings_never_failures(short_pair, change, says):
    cur, prev, T = short_pair
    change(cur, T)
    rep = check(cur, prev)
    r = rows_of(rep)[V.SHORT_ROW]
    assert r[3] == "WARN" and says in r[1], r
    assert not [x for x in rep.rows if x[0] == V.SHORT_ROW and x[3] == "FAIL"]


def test_a_nil_stock_that_still_shows_a_number_is_a_warning():
    cur, prev, _ = good_pair()
    files, hid, kept = with_per(cur, n=2, kept=1)
    T = files["data"]["divCheck"]["per"]["T"]
    files = with_short(files, T[:-1], nil=T[-1:])                   # 마지막 종목은 '비울 숫자가 없었다' 는데 PER 이 있어요
    rep = check(files, prev)
    r = rows_of(rep)[V.SHORT_ROW]
    assert r[3] == "WARN" and "nil" in r[1], r


def test_a_crashing_check_is_a_warning(monkeypatch):
    class Rep:
        rows = []

        def add(self, name, ok, val, want, warn=False):
            self.rows.append((name, ok, val, warn))

    def boom(*a, **k):
        raise RuntimeError("테스트로 일부러 멈춤")
    monkeypatch.setattr(V, "_check_per_short", boom)          # #307 review S3: really reach the error branch
    rep = Rep()
    V.check_per_short(rep, {"perHide": {"v": 1, "src": "dart", "hid": ["1"], "nil": []}, "divCheck": {"per": {"v": 1}}}, [None], [None])
    assert len(rep.rows) == 1 and rep.rows[0][0] == V.SHORT_ROW and rep.rows[0][1] is True and rep.rows[0][3] is True, rep.rows
    assert "오류로 멈췄어요" in rep.rows[0][2] and "RuntimeError" in rep.rows[0][2], rep.rows


def test_the_gate_row_runs_in_the_checks():
    src = inspect.getsource(V.run_checks)
    assert src.count("check_per_short(rep, data, kr, comps)") == 1
    assert src.index("check_div_per(rep, data, kr)") < src.index("check_per_short(rep, data, kr, comps)")


# ── 줄 4c (Jack, 2026-12-30 답 4 · 안 b): 그 한 기간의 숫자로 만든 것을 모두 비워요 · 같은 기간끼리의 비율과 재무상태표 숫자는 그대로 ──

def _rich():
    """rows() 에 EV · P/CF · 지배주주 순이익 · 이자보상배율 · 유동비율을 만들 재료를 더해요 (걸린 100001 과 걸리지 않은 100003 에 같은 모양)."""
    kr, extra, fin = rows()
    for t, ocf in (("100001", 300.0), ("100003", 400000.0)):
        f = fin[t]
        f.update(nio3=[x * 0.9 for x in f["ni"]], dep=50.0, ocf=ocf, bor=100.0, cash=20.0, eq=6353.8, cs=1000.0, ca=50.0, cl=100.0,
                 ie=600.0)
        extra.setdefault(t, {})["nio3Hyb"] = {"y": [1.0, 1.0, 1.0]}
    return kr, extra, fin


def _corp(kr, extra, fin):
    rec = F.kr_short_hide(kr, extra, fin, copy.deepcopy(PER))
    return rec, {x["t"]: x for x in F.build_corp(kr, fin, "2026-12-30", extra=extra)["companies"]}


def test_the_pipeline_the_gate_and_both_apps_leave_out_the_same_corp_fields():
    assert F.KR_SHORT_CORP == V.SHORT_CORP
    src = open(os.path.join(ROOT, "src", "repair.js"), encoding="utf-8").read()
    i = src.index("export const PER_SHORT_CORP = [")
    js = json.loads(src[src.index("[", i):src.index("]", i) + 1])
    assert tuple(js) == F.KR_SHORT_CORP
    assert F.KR_SHORT_FIN == ("rev", "op", "ni")


def test_corp_json_blanks_every_figure_built_on_the_one_period(capsys):
    kr, extra, fin = _rich()
    rec, c = _corp(kr, extra, fin)
    a, b = c["100001"], c["100003"]
    # 걸리지 않은 회사는 같은 재료로 그 숫자들이 생겨요 (이 시험이 정말 그 칸을 만드는지)
    assert all(k in b for k in ("nio3", "nio3Hyb", "evE", "evR", "pcf")) and b["dcfReady"] is True, b
    assert b["rev"] == fin["100003"]["rev"] and b["op"] == fin["100003"]["op"] and b["ni"] == fin["100003"]["ni"]
    # 걸린 회사: 세 기간의 매출 · 영업이익 · 순이익 · 지배주주 순이익 · EV 배수 · P/CF · DCF 자동 채움이 없어요
    assert a["rev"] == a["op"] == a["ni"] == [None, None, None] and a["dcfReady"] is False and a["perShort"] == 1
    assert [k for k in F.KR_SHORT_CORP + ("epsIn", "roeIn") if k in a] == []
    # 그대로: 영업이익률 · 부채비율 (같은 기간 · 재무상태표) · PBR · BPS · 자본 · BPS 영수증 · 배당 원값
    for k in ("opm", "debt", "pbr", "bps", "eq", "bpsIn", "cash3"):
        assert a.get(k) is not None and a[k] == (kr[0].get(k) if k in kr[0] else a[k]), k
    assert a["eq"] == fin["100001"]["eq"] and a["bpsIn"] == extra["100001"]["bpsIn"]
    out = capsys.readouterr().out
    assert "!! 짧은 회계기간 종목 1곳: corp.json 의 매출 · 영업이익 · 순이익" in out and "(줄 4c)" in out


def test_the_ratios_of_one_period_and_the_balance_sheet_checks_stay():
    kr, extra, fin = _rich()
    rec, c = _corp(kr, extra, fin)
    a = c["100001"]
    # 유동비율 50% (재무상태표) · 이자보상배율 = 같은 기간의 영업이익 ÷ 이자 (510.9 ÷ 600 → 0.8) 는 그대로 돌고 남아요
    assert a["fl"].get("cr") == 50 and "cr" in a["flRan"]
    assert F.ICR_OFF or (a["fl"].get("icr") == 0.8 and "icr" in a["flRan"]), a
    assert "imp" in a["flRan"]


def test_the_three_year_loss_check_is_left_out_fired_or_not(capsys):
    # 세 기간은 3년이 아니에요 (6개월 보고서 셋이면 약 18개월): 켜진 경고도, 꺼진 검사도 맞는지 알 수 없어 돌리지 않은 것으로 둬요 (#310 리뷰 S4 —
    # 꺼진 검사를 남기면 2.0 이 「3년 연속 적자 아님」 칩을 달 수 있는데, 18개월 안의 한 반기 이익은 3년의 나머지를 말해 주지 않아요)
    kr, extra, fin = _rich()
    fin["100001"]["ni"] = [-1.0, -2.0, -3.0]                  # 세 기간 모두 손실
    fin["100003"]["ni"] = [-1.0, -2.0, -3.0]                  # 걸리지 않은 회사는 예전 그대로 경고
    rec, c = _corp(kr, extra, fin)
    a, b = c["100001"], c["100003"]
    assert "l3" not in (a.get("fl") or {}) and "l3" not in a["flRan"] and a["fl"].get("cr") == 50
    assert [k for k in ("cr", "imp") if k in a["flRan"]] == ["cr", "imp"], a["flRan"]        # 다른 검사는 그대로 돌아요
    assert b["fl"].get("l3") == 1 and "l3" in b["flRan"]
    assert "3년 연속 순손실 검사를 확인할 수 없어 돌리지 않은 것으로 둔 곳 1 (그중 경고가 켜져 있던 곳 1: 100001)" in capsys.readouterr().out
    kr, extra, fin = _rich()
    fin["100001"]["ni"] = [-60.9, 13.3, -7.7]                 # 한 반기만 이익 (396690 의 모양): 그래도 3년을 말해 주지 않아요
    rec, c = _corp(kr, extra, fin)
    a, b = c["100001"], c["100003"]
    assert "l3" not in (a.get("fl") or {}) and "l3" not in a["flRan"], a
    assert "l3" in b["flRan"] and "l3" not in (b.get("fl") or {})                            # 걸리지 않은 회사: 돌린 검사 · 경고 없음
    assert "3년 연속 순손실 검사를 확인할 수 없어 돌리지 않은 것으로 둔 곳 1 (그중 경고가 켜져 있던 곳 0)" in capsys.readouterr().out


def test_a_caught_stock_with_only_profit_is_marked_now():
    kr, extra, fin = rows()
    fin["100002"]["op"] = [3.0, None, None]                    # 줄 4c: 영업이익 · 순이익도 비울 숫자예요
    rec, by, extra, fin = hide(kr=kr, extra=extra, fin=fin)
    assert rec["hid"] == ["100001", "100002"] and rec["nil"] == [] and by["100002"]["perShort"] == 1


def test_a_corp_json_published_before_line_4c_is_read_as_the_next_publish_writes_it():
    """앱 (repair.js perShortHold) 은 줄 4a 때 발행한 corp.json 의 짧은 회계기간 회사를 다음 발행처럼 비워 읽어요 — 같은 칸, 같은 규칙."""
    import shutil
    import subprocess
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    code = ("import('" + os.path.join(ROOT, "src", "repair.js").replace("\\", "/") + "').then((R) => {"
            " const cos = [{ t: '1', perShort: 1, rev: [1, 2, 3], op: [1, null, 3], ni: [1, 2, 3], nio3: [1, 2, 3], nio3Hyb: {}, evE: 9, evR: 2, pcf: 8,"
            " epsInHeld: { ni: 1 }, dcfReady: true, fl: { cr: 50, l3: 1 }, flRan: ['cr', 'l3'], opm: 61.7, debt: 120, pbr: 1.07 },"
            " { t: '2', rev: [1, 2, 3], op: [1, 2, 3], ni: [1, 2, 3], evE: 9, dcfReady: true, fl: { l3: 1 }, flRan: ['l3'] },"
            " { t: '3', perShort: 1, rev: [null, null, null], op: [null, null, null], ni: [null, null, null], dcfReady: false, flRan: ['l3'] }];"
            " const held = R.perShortHold(cos); console.log(JSON.stringify({ held, cos })); });")
    r = subprocess.run([node, "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60, cwd=ROOT)
    assert r.returncode == 0, r.stderr[-2000:]
    got = json.loads(r.stdout.strip().splitlines()[-1])
    assert got["held"] == ["1", "3"]                           # 3: 꺼진 3년 연속 순손실 검사 (flRan 의 l3) 도 빼요 (#310 리뷰 S4)
    a, b, c = got["cos"]
    assert a == {"t": "1", "perShort": 1, "rev": [None] * 3, "op": [None] * 3, "ni": [None] * 3, "dcfReady": False, "fl": {"cr": 50},
                 "flRan": ["cr"], "opm": 61.7, "debt": 120, "pbr": 1.07}
    assert b["evE"] == 9 and b["fl"] == {"l3": 1} and b["dcfReady"] is True     # 표시가 없는 회사는 그대로
    assert c["flRan"] == []                                                    # 켜지지 않은 검사도 돌리지 않은 것으로 둬요


@pytest.mark.parametrize("change, says", [
    (lambda f, T: _co(f, T[0]).update(op=[510.9, None, None]), "영업이익 · 순이익 (corp.json op · ni)"),
    (lambda f, T: _co(f, T[0]).update(ni=[None, 124.3, None]), "영업이익 · 순이익 (corp.json op · ni)"),
    (lambda f, T: _co(f, T[0]).update(op=7.0), "영업이익 · 순이익 (corp.json op · ni)"),
    (lambda f, T: _co(f, T[0]).update(nio3=[67.5, 97.8, 31.2]), "중 남은 칸이 있어요"),
    (lambda f, T: _co(f, T[0]).update(evE=37.8), "중 남은 칸이 있어요"),
    (lambda f, T: _co(f, T[0]).update(evR=25.82), "중 남은 칸이 있어요"),
    (lambda f, T: _co(f, T[0]).update(pcf=24.5), "중 남은 칸이 있어요"),
    (lambda f, T: _co(f, T[0]).update(nio3Hyb={"y": [1.0]}), "중 남은 칸이 있어요"),
    (lambda f, T: _co(f, T[0]).update(epsInHeld={"ni": 25.2, "b": "o", "p": "ttm", "sh": 1}), "중 남은 칸이 있어요"),
    (lambda f, T: _co(f, T[0]).update(dcfReady=True), "DCF 자동 채움"),
    (lambda f, T: _co(f, T[0]).update(dcfReady=1), "DCF 자동 채움"),
    (lambda f, T: _co(f, T[0]).update(fl={"l3": 1}), "3년 연속 순손실 검사"),
    (lambda f, T: _co(f, T[0]).update(flRan=["cr", "l3", "imp"]), "3년 연속 순손실 검사"),     # #310 리뷰 S4: 꺼진 검사도 남으면 안 돼요
])
def test_line_4c_leftovers_are_warnings_never_failures(short_pair, change, says):
    cur, prev, T = short_pair
    change(cur, T)
    rep = check(cur, prev)
    r = rows_of(rep)[V.SHORT_ROW]
    assert r[3] == "WARN" and says in r[1], r
    assert not [x for x in rep.rows if x[0] == V.SHORT_ROW and x[3] == "FAIL"]


def test_a_nil_stock_that_still_shows_a_profit_is_a_warning():
    cur, prev, _ = good_pair()
    files, hid, kept = with_per(cur, n=2, kept=1)
    T = files["data"]["divCheck"]["per"]["T"]
    files = with_short(files, T[:-1], nil=T[-1:])
    last = _co(files, T[-1])
    for k in V.SHORT_DATA:                       # 마지막 종목은 PER · 매출이 정말 없고 영업이익만 남았어요
        last[k] = None
        _stock(files, T[-1]).pop(k, None)
    last["rev"], last["ni"], last["op"] = [None] * 3, [None] * 3, [12.0, None, None]
    rep = check(files, prev)
    r = rows_of(rep)[V.SHORT_ROW]
    assert r[3] == "WARN" and "nil" in r[1], r


def test_the_no_income_row_still_warns_and_names_the_unread_companies_first():
    """줄 4c 로 일부러 비운 회사도 '손익 줄을 하나도 못 읽은 회사' 줄에 그대로 들어가요 (경고는 그대로) — 다만 뒤로 가고 몇 곳인지 적어요."""
    from test_v191f_income import with_income          # 이 줄은 손익 영수증이 실린 파일에서만 돌아요 (check_v191f)
    cur, prev, _ = good_pair()
    files, hid, kept = with_per(with_income(cur), n=2, kept=1)
    T = files["data"]["divCheck"]["per"]["T"]
    files = with_short(files, T[:-1], nil=T[-1:])
    plain = next(c for c in files["corp"]["companies"] if c["t"] not in T and c["t"][0] != "9" and isinstance(c.get("fy"), int)
                 and (c.get("eq") is not None or c.get("debt") is not None))
    plain.update(rev=[None] * 3, op=[None] * 3, ni=[None] * 3)
    rep = check(files, prev)
    r = rows_of(rep)["재무제표는 있는데 손익 줄을 하나도 못 읽은 회사"]
    n_short = len(T) - 1
    assert r[3] == "WARN" and f"{n_short + 1}곳 (그중 짧은 회계기간으로 비운 곳 {n_short} · perShort): {plain['t']} " in r[1], r
