"""2026-12-30: KRX 가 기준가를 새로 정한 날의 국내 d1 (fetch_data.kr_d1_reset · kr_d1_reset_step · d1_reset_final · c1w_pub_rows).

사고 (12-29 발행 · 12-30 에 찾음): 국내 d1 은 오늘 공식 종가 ÷ 직전 거래일 공식 종가 − 1 이었어요. 권리락 · 배당락 (주식배당 · 무상증자) 날에는
KRX 가 기준가를 앞날 종가보다 낮게 정해요 — KRX · 네이버 · 증권사는 그 기준가 대비로 보여 줘서, 사이트는 거짓 하락을 보였어요
(094170 동운아나텍 −7.29% · KRX +1.77%). 같은 날 c1w (이번 주 정리) 는 이미 비웠어요 (「c1w KRX 기준가가 그 사이 새로 정해져 비움 … 10 / 2,471」).

fixtures/d1_reset (FinanceData/fdr_krx_data_cache data/listing/krx/ 의 최종본에서 이 시험에 필요한 행만 그대로 옮겼어요 · 2026-12-30):
- krx_2026-12-28.csv · krx_2026-12-29.csv: 12-29 에 기준가가 새로 정해진 10종목 (주식배당 9 · 고려제강 무상증자) + 083660 CSA 코스믹 (병합 ·
  처리하는 2,500종목 밖) + 필수 종목 7 + 001470 (12-29 거래 없음) + 232530 이엠티 (코넥스)
- krx_2026-12-10.csv · krx_2026-12-11.csv: 293580 나우IB (12-11 병합 · 그날 발행본에 splits 줄 0.25 · d1 빈 칸 range) · 114810 한솔아이원스
  (12-11 · 발행본 d1 −10.36) · 005930
- krx_2026-12-22.csv · krx_2026-12-23.csv: 065570 (12-23 기준가가 새로 정해졌는데 거래 없음 — 발행본 noTrade) · 005930
진짜 파일 전체로 다시 돌린 결과 (main 의 코드 ↔ 이 코드 · 처리하는 2,500종목): 12-29 다른 d1 은 정확히 이 10종목 (모두 KRX 등락률 ChagesRatio 와
같음) · 11-30 ~ 12-29 19거래일: 다른 d1 22 · 보이던 값이 빈 칸이 된 종목 0 · 빈 칸 (range) 이 값이 된 종목 8 (분할 · 병합 날)."""
import copy
import datetime as dt
import inspect
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402

FX = os.path.join(ROOT, "tests", "fixtures", "d1_reset")
D = {k: dt.date.fromisoformat(f"2026-12-{k}") for k in ("10", "11", "22", "23", "28", "29")}
RESET10 = ["001530", "002240", "012280", "036810", "038070", "045300", "094170", "111110", "200780", "282880"]
# 12-29 의 [앞날 공식 종가, KRX 기준가, 오늘 공식 종가, 발행한 d1 (main), KRX 등락률] — 발행본 data.json (pxDate 12-29) · 목록 파일 그대로
DEC29 = {"001530": (26000, 24800, 25350, -2.5, 2.22), "002240": (16600, 14940, 14670, -11.63, -1.81),
         "012280": (3345, 3190, 3180, -4.93, -0.31), "036810": (29500, 29250, 28550, -3.22, -2.39),
         "038070": (4230, 4140, 4590, 8.51, 10.87), "045300": (2800, 2750, 2810, 0.36, 2.18),
         "094170": (19900, 18130, 18450, -7.29, 1.77), "111110": (6500, 6380, 6060, -6.77, -5.02),
         "200780": (3275, 2990, 3040, -7.18, 1.67), "282880": (10900, 10590, 10600, -2.75, 0.09)}


def csv_day(k):
    return F.parse_listing_csv(open(os.path.join(FX, f"krx_2026-12-{k}.csv"), encoding="utf-8").read())


def main_d1(cur, prv, prev_day):
    """main 의 순서 그대로 (fetch_korea): kr_d1_val20 → kr_no_trade_plan → kr_d1_split. 시험 파일은 행이 적어 '10% 넘음' 보호만 풀어요."""
    sessions = [(prev_day, prv)]
    d1, _v20, _ = F.kr_d1_val20(cur, sessions, True)
    nt, unseen, _odd, _must = F.kr_no_trade_plan(cur, max_share=1.0)
    assert unseen is None
    out, why, ntm, _cnt = F.kr_d1_split(cur, sessions, True, d1, nt)
    return sessions, out, why, ntm, nt


def run(k_cur, k_prv, cur=None, **kw):
    cur = csv_day(k_cur) if cur is None else cur
    prv = csv_day(k_prv)
    sessions, d1, why, ntm, nt = main_d1(cur, prv, D[k_prv])
    nd1, nwhy, rec, ex = F.kr_d1_reset(cur, prv, D[k_cur], D[k_prv], d1, why, nt, [D[k_prv], D[k_cur]], **kw)
    return {"cur": cur, "d1": d1, "why": why, "nt": ntm, "nd1": nd1, "nwhy": nwhy, "rec": rec, "ex": ex}


def krx_ratio(df):
    return dict(zip(df["Code"].astype(str).str.strip(), df["ChagesRatio"]))


def test_dec29_ten_resets_now_match_krx():
    r = run("29", "28")
    kr = krx_ratio(r["cur"])
    for c, (p, b, close, old, new) in DEC29.items():
        assert r["d1"][c] == old, c                                   # main 이 발행한 값 그대로 (재현)
        assert r["nd1"][c] == new == kr[c], c                         # 이제 KRX 의 등락률
        assert c not in r["nwhy"]
        assert [c, float(p), float(b), float(close), old, new] in r["rec"]["rows"]
    # 083660 (병합 · 앞날 대비 +75% 라 main 은 빈 칸 range) → 기준가 대비 −12.49% (KRX 그대로) · 까닭 칸이 빠져요
    assert "083660" not in r["d1"] and r["why"]["083660"] == "range"
    assert r["nd1"]["083660"] == kr["083660"] == -12.49 and "083660" not in r["nwhy"]
    assert {k: r["rec"][k] for k in ("n", "ok", "range", "nt", "bad")} == {"n": 11, "ok": 11, "range": 0, "nt": 0, "bad": 0}
    assert "big" not in r["rec"]


def test_dec29_everything_else_is_unchanged():
    r = run("29", "28")
    moved = set(RESET10) | {"083660"}
    assert {c: v for c, v in r["nd1"].items() if c not in moved} == {c: v for c, v in r["d1"].items() if c not in moved}
    assert {c: v for c, v in r["nwhy"].items() if c not in moved} == {c: v for c, v in r["why"].items() if c not in moved}
    for c in V.MUST:
        assert r["nd1"][c] == r["d1"][c]
    assert r["why"]["001470"] == "noTrade" and r["nwhy"]["001470"] == "noTrade" and "001470" not in r["nd1"]
    assert r["nd1"]["232530"] == r["d1"]["232530"]                    # 코넥스 · 기준가 그대로인 날


def test_same_set_as_the_c1w_rule():
    """같은 검사 (kr_ref_links 의 'break' · c1w 의 '그 사이 KRX 기준가가 새로 정해짐') 의 그날 연결 — 12-29 실행 로그의 c1w 10종목과 같아요."""
    cur, prv = csv_day("29"), csv_day("28")
    by_day, events = F.kr_ref_links([(D["29"], cur), (D["28"], prv)], [D["28"], D["29"]], set(cur["Code"]))
    brk = {c for c, st in by_day[pd.Timestamp(D["28"])].items() if st == "break"}
    r = run("29", "28")
    assert {row[0] for row in r["rec"]["rows"]} == brk == set(RESET10) | {"083660"}
    log_c1w = "036810, 001530, 002240, 094170, 282880, 111110, 038070, 200780, 012280, 045300"   # $S/run1230/update.log (c1w 비움 줄)
    assert set(log_c1w.split(", ")) == set(RESET10)


def test_normal_day_identical_to_main():
    """기준가가 새로 정해진 종목이 없는 날: d1 · d1Why 가 main 과 같아요 (줄 없음)."""
    keep = lambda df: df[df["Code"] == "005930"].copy()   # noqa: E731
    cur, prv = keep(csv_day("23")), keep(csv_day("22"))
    sessions, d1, why, ntm, nt = main_d1(cur, prv, D["22"])
    nd1, nwhy, rec, ex = F.kr_d1_reset(cur, prv, D["23"], D["22"], d1, why, nt, [D["22"], D["23"]])
    assert nd1 == d1 and nwhy == why and rec["n"] == 0 and rec["rows"] == [] and not ex.get("ok")
    # 12-29 파일에서 기준가가 그대로인 종목만 남겨도 같아요
    cur, prv = csv_day("29"), csv_day("28")
    cur = cur[~cur["Code"].isin(RESET10 + ["083660"])].copy()
    sessions, d1, why, ntm, nt = main_d1(cur, prv, D["28"])
    nd1, nwhy, rec, _ = F.kr_d1_reset(cur, prv, D["29"], D["28"], d1, why, nt, [D["28"], D["29"]])
    assert nd1 == d1 and nwhy == why and rec["n"] == 0


def test_step_only_on_days_with_the_previous_final_file():
    """직전 거래일 최종본을 쓰지 않는 날 (ok_prev 아님 · kr_d1_base_day 가 정해요) 은 손대지 않아요 · d1Reset 재료 없음."""
    cur, prv = csv_day("29"), csv_day("28")
    d1, why = {"094170": -7.29}, {}
    assert F.kr_d1_reset_step(cur, [(D["28"], prv)], False, D["29"], [], d1, why, set()) == (d1, why, None)
    assert F.kr_d1_reset_step(cur, [], True, D["29"], [], d1, why, set()) == (d1, why, None)
    assert F.kr_d1_reset_step(cur, [(D["28"], prv)], True, None, [], d1, why, set()) == (d1, why, None)


def test_split_day_with_a_published_splits_row():
    """12-11 293580 나우IB 병합 (그날 발행본: d1 빈 칸 range · splits 줄 [293580, 2026-12-11, 0.25]): 이제 KRX 등락률 (기준가 대비)."""
    r = run("11", "10")
    kr = krx_ratio(r["cur"])
    assert "293580" not in r["d1"] and r["why"]["293580"] == "range"
    assert r["nd1"]["293580"] == kr["293580"] == -4.78 and "293580" not in r["nwhy"]
    row = next(x for x in r["rec"]["rows"] if x[0] == "293580")
    assert row[4] is None and row[5] == -4.78 and row[2] / row[1] > 3.9   # 기준가 ≈ 앞날 종가 × 4 (4:1 병합)
    assert r["d1"]["114810"] == -10.36 and r["nd1"]["114810"] == kr["114810"] == -6.2
    assert r["nd1"]["005930"] == r["d1"]["005930"]


def test_no_trade_reset_is_unchanged():
    """12-23 065570: 기준가가 새로 정해졌는데 거래 없음 — 예전 그대로 (d1 빈 칸 · noTrade · ntD1 = 기준가 변화 · 포트폴리오 평가 금액에만)."""
    r = run("23", "22")
    assert r["why"]["065570"] == "noTrade" and r["nwhy"]["065570"] == "noTrade" and "065570" not in r["nd1"]
    assert r["rec"]["nt"] == 1 and r["rec"]["n"] == 0 and r["rec"]["rows"] == []
    assert [x[0] for x in r["ex"]["nt"]] == ["065570"]


def _with(df, code, **cols):
    df = df.copy()
    for k, v in cols.items():
        df.loc[df["Code"] == code, k] = v
    return df


def test_missing_base_keeps_the_old_value():
    """기준가 (Close − Changes) 를 읽을 수 없으면 기준가가 바뀌었는지 몰라요 — 예전 그대로 (앞날 공식 종가 대비)."""
    cur = csv_day("29")
    cur["Changes"] = cur["Changes"].astype(float)
    cur = _with(cur, "094170", Changes=np.nan)
    r = run("29", "28", cur=cur)
    assert r["nd1"]["094170"] == r["d1"]["094170"] == -7.29 and "094170" not in r["nwhy"]
    assert "094170" not in {x[0] for x in r["rec"]["rows"]} and r["rec"]["n"] == 10
    assert r["nd1"]["200780"] == 1.67                                  # 다른 종목은 그대로 고쳐요


def test_inconsistent_base_blanks_with_the_existing_reason():
    """기준가 대비가 ±30% 밖이면 (KRX 의 하루 가격 제한폭은 기준가에서 정해져 종가가 그 밖일 수 없어요 — 기준가가 맞지 않아요) 빈 칸 · d1Why range
    (관문의 D1_WHY 그대로 · 앱의 '오늘 등락률은 받지 못했어요.')."""
    cur = csv_day("29")
    cur = _with(cur, "094170", Changes=18450 - 10000)                 # 기준가 10,000 → +84.5%
    r = run("29", "28", cur=cur)
    assert "094170" not in r["nd1"] and r["nwhy"]["094170"] == "range"
    assert r["rec"]["range"] == 1 and ["094170", 19900.0, 10000.0, 18450.0, -7.29, None] in r["rec"]["rows"]
    assert set(r["nwhy"].values()) <= set(V.D1_WHY)
    # 읽을 수 없는 기준가 (0 이하 · 원 단위가 아님): 예전 그대로 · bad 로 세요 (크게)
    for chg in (18450, 18450 + 5, 320.5):                              # 기준가 0 · −5 · 18,129.5
        cur2 = _with(csv_day("29").astype({"Changes": float}), "094170", Changes=chg)
        r2 = run("29", "28", cur=cur2)
        assert r2["nd1"]["094170"] == -7.29 and "094170" not in r2["nwhy"] and r2["rec"]["bad"] == 1, chg
        loud, txt = F.kr_d1_reset_note(r2["rec"], r2["ex"])
        assert loud and "기준가를 읽을 수 없음 1" in txt and "094170" in txt


def test_too_many_resets_keeps_everything():
    """하루에 끊긴 종목이 상한 (D1_RESET_MAX) 을 넘으면 그 칸을 믿지 않고 모두 예전 그대로 (크게)."""
    r = run("29", "28", cap=5)
    assert r["nd1"] == r["d1"] and r["nwhy"] == r["why"] and r["rec"]["big"] == 11 and r["rec"]["rows"] == []
    loud, txt = F.kr_d1_reset_note(r["rec"], r["ex"])
    assert loud and "11개로" in txt and "예전 그대로" in txt
    assert F.D1_RESET_MAX == 100


def test_log_line_names_and_counts():
    r = run("29", "28")
    names = dict(zip(r["cur"]["Code"], r["cur"]["Name"]))
    loud, txt = F.kr_d1_reset_note(r["rec"], r["ex"], names)
    assert not loud
    assert txt.startswith("한국 d1 (전일 대비): KRX 기준가가 새로 정해진 11종목은 KRX 처럼 그 기준가 대비로 셌어요 (실음 11 · ")
    assert "094170 동운아나텍 19,900→18,130 -7.29%→+1.77%" in txt and "083660 CSA 코스믹 973→1,946 빈 칸→-12.49%" in txt
    assert "외 " not in txt or len(r["ex"]["ok"]) > F.D1_RESET_EX


def test_step_survives_an_error(monkeypatch):
    """어떤 오류도 발행을 멈추지 않아요: 모든 종목 예전 그대로 · d1Reset 은 err 만 (관문의 낱말을 가린 글)."""
    def boom(*a, **k):
        raise KeyError(None)
    monkeypatch.setattr(F, "kr_d1_reset", boom)
    d1, why = {"094170": -7.29}, {"001470": "noTrade"}
    nd1, nwhy, rec = F.kr_d1_reset_step(csv_day("29"), [(D["28"], csv_day("28"))], True, D["29"], [], d1, why, {"001470"})
    assert nd1 == d1 and nwhy == why and rec["rows"] == [] and rec["err"].startswith("KeyError")
    assert not V.BAD_WORD.search(rec["err"])


def _pub(px="2026-12-29", d1r=True, stocks=None):
    r = run("29", "28")
    rows = stocks if stocks is not None else [
        {"t": c, "cls": "kr", "nk": c, "price": float(DEC29[c][2]), "shr": 1000, "d1": DEC29[c][4]} for c in RESET10]
    doc = {"pxDate": px, "listSrc": F.KR_LIST_SRC_CACHE, "pxSrc": {"px": F.PX_SRC_LISTING, "date": px}, "stocks": rows}
    if d1r:
        doc["d1Reset"] = F.d1_reset_final(rows, r["rec"], None, dt.date.fromisoformat(px))
    return doc


def test_d1_reset_final_keeps_only_matching_rows():
    doc = _pub()
    rec = doc["d1Reset"]
    assert rec["n"] == 10 and rec["ok"] == 10 and rec["range"] == 0 and rec["dropped"] == 1    # 083660 은 발행하지 않아요
    assert [r[0] for r in rec["rows"]] == sorted(RESET10) and "carried" not in rec
    # 가격이나 d1 이 줄과 다른 종목 (그 종목의 d1 은 기준가 대비가 아니에요) 은 싣지 않아요
    rows = copy.deepcopy(doc["stocks"])
    rows[0]["d1"] = -2.5
    rows[1]["price"] = 14000.0
    rec2 = F.d1_reset_final(rows, run("29", "28")["rec"], None, D["29"])
    assert {r[0] for r in rec2["rows"]} == set(RESET10) - {rows[0]["t"], rows[1]["t"]} and rec2["dropped"] == 3
    # 재료가 없고 (직전 거래일 최종본을 쓰지 않는 날) 이어 실을 줄도 없으면 칸 없음
    assert F.d1_reset_final(rows, None, None, D["29"]) is None
    assert F.d1_reset_final(rows, None, doc, D["28"] + dt.timedelta(days=2)) is None      # 다른 기준일 발행본은 잇지 않아요


def test_same_day_republish_carries_the_rows():
    """같은 기준일 다시 발행: 그 발행본의 d1 을 다시 쓴 종목 (kr_same_day_reuse · kr_d1_same_day) 의 줄을 이어 실어요 (같은 가격 · 같은 d1 만)."""
    prev = _pub()
    rows = copy.deepcopy(prev["stocks"])
    rows[2]["d1"] = 0.0                                                   # 이 실행에서 다른 d1 — 잇지 않아요
    out = F.d1_reset_final(rows, None, prev, D["29"])
    assert out["carried"] == 9 and {r[0] for r in out["rows"]} == set(RESET10) - {rows[2]["t"]}
    # 이 실행의 줄이 있으면 그 줄이 먼저 (같은 코드를 두 번 싣지 않아요)
    out2 = F.d1_reset_final(prev["stocks"], run("29", "28")["rec"], prev, D["29"])
    assert sorted(r[0] for r in out2["rows"]) == sorted(RESET10) and "carried" not in out2


def test_same_day_d1_check_accepts_the_krx_value():
    """kr_d1_same_day (바꾸지 않았어요): 같은 기준일 지난 발행본의 d1 은 오늘 파일의 KRX 기준가로 본 등락률과 0.01 안일 때만 다시 써요 — 이제 그
    발행본이 KRX 등락률이라 같아요 (main 의 값이면 'krx' 로 빈 칸)."""
    cur = csv_day("29")
    new = _pub(d1r=False)
    d1, base_ok, rec = F.kr_d1_same_day(cur, new, D["29"], D["28"])
    assert all(d1[c] == DEC29[c][4] for c in RESET10)
    old = _pub(d1r=False, stocks=[{"t": c, "cls": "kr", "nk": c, "price": float(DEC29[c][2]), "shr": 1000, "d1": DEC29[c][3]}
                                  for c in RESET10])
    d1o, _, _ = F.kr_d1_same_day(cur, old, D["29"], D["28"])
    assert not any(c in d1o for c in RESET10)


def test_c1w_reads_the_old_value_from_the_record():
    """c1w 의 지난 발행본 확인 (c1w_pub_rows → kr_c1w_rescue 의 '그 발행본의 d1 = 그날 종가 ÷ 앞날 종가 − 1') 은 d1Reset 줄의 예전 값을 읽어요 —
    c1w 는 예전과 같아요."""
    doc = _pub()
    got, why = F.c1w_pub_rows(doc, D["29"])
    assert why is None and got["d1"] == {c: DEC29[c][3] for c in RESET10}
    # 줄이 없는 발행본 (이 PR 전) 은 예전 그대로 (실은 d1)
    doc0 = _pub(d1r=False)
    got0, _ = F.c1w_pub_rows(doc0, D["29"])
    assert got0["d1"] == {c: DEC29[c][4] for c in RESET10}
    # 줄과 실은 d1 이 다르면 그 종목의 d1 은 쓰지 않아요 (뜻을 몰라요)
    doc2 = copy.deepcopy(doc)
    doc2["stocks"][0]["d1"] = 5.0
    got2, _ = F.c1w_pub_rows(doc2, D["29"])
    assert doc2["stocks"][0]["t"] not in got2["d1"] and len(got2["d1"]) == 9
    # 모양이 틀린 줄 · 다른 판 (v) 은 없는 것으로
    doc3 = copy.deepcopy(doc)
    doc3["d1Reset"]["v"] = 2
    assert F.d1_reset_rows(doc3) == {} and F.d1_reset_rows({"d1Reset": {"v": 1, "rows": [["x", 1]]}}) == {}


def test_wiring_and_record_text():
    src = inspect.getsource(F.fetch_korea)
    i, j = src.index("kr_d1_split(listing, sessions, ok_prev"), src.index("kr_d1_reset_step(listing, sessions, ok_prev")
    assert i < j and 'meta["d1Reset"] = d1_reset' in src
    assert 'payload["d1Reset"] = d1r' in inspect.getsource(F.main)
    assert "d1Reset" in F.UNITS and "d1Reset" in F.UNITS["d1"] and "d1Reset" in F.UNITS["d1Why"]
    assert [p for p, v in V.text_values(F.UNITS) if V.BAD_WORD.search(v)] == []
    assert V.D1_WHY == ("noTrade", "range", "new", "prev")               # 관문의 d1Why 목록은 그대로
    assert "rs = d1_reset_rows(pub)" in inspect.getsource(F.c1w_pub_rows)
