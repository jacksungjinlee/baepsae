"""2026-12-30: KRX 가 기준가를 새로 정한 날의 국내 d1 (fetch_data.kr_d1_reset · kr_d1_reset_plan · kr_d1_reset_known · kr_d1_reset_apply ·
kr_d1_reset_main · d1_reset_final · d1_reset_publish · c1w_pub_rows).

사고 (12-29 발행 · 12-30 에 찾음): 국내 d1 은 오늘 공식 종가 ÷ 직전 거래일 공식 종가 − 1 이었어요. 권리락 · 배당락 (주식배당 · 무상증자) 날에는
KRX 가 기준가를 앞날 종가보다 낮게 정해요 — KRX · 네이버 · 증권사는 그 기준가 대비로 보여 줘서, 사이트는 거짓 하락을 보였어요
(094170 동운아나텍 −7.29% · KRX +1.77%). 같은 날 c1w (이번 주 정리) 는 이미 비웠어요 (「c1w KRX 기준가가 그 사이 새로 정해져 비움 … 10 / 2,471」).

이제: 기준가가 새로 정해진 종목 중 그날 이 실행이 아는 주식 수 변화 (발행할 splits 의 그날 줄 — 분할 · 병합 · 무상증자 · 주식배당 · 주식배당 결정
splitsKr.sdiv.dec 의 배당락 날 · 작은 무상증자 결정 splitsKr.bonus.small.dec 의 권리락 날) 가 있는 종목만 기준가 대비 (KRX 의 등락률). 나머지
(유상증자 권리락 · 감자 · 까닭을 모름 · 사건 기록이 없는 실행) 는 예전 그대로 — 관문의 '필수 종목 d1 (야후)' 는 야후 종가 (분할만 고친 값) 대비라,
야후가 분할로 적지 않는 사건 (012450 한화에어로스페이스 2025-05-22 유상증자 권리락: 앞날 850,000 · 기준가 837,000 · 종가 833,000 → KRX −0.48% ·
야후 −2.00%) 에 KRX 값을 실으면 그 줄이 실패해 발행이 멈춰요. 같은 까닭으로 관문의 필수 종목 (validate_data.MUST) 은 사건이 있어도 언제나 예전
그대로예요 (리뷰 1차 · 야후가 그날 아직 고치지 않았을 수 있어요). 싣는 값은 KRX 의 반올림 (kr_change_ratio) 이고 그 행의 ChagesRatio 와 0.01 안이에요.

fixtures/d1_reset (FinanceData/fdr_krx_data_cache data/listing/krx/ 의 최종본에서 이 시험에 필요한 행만 그대로 옮겼어요 · 2026-12-30):
- krx_2026-12-28.csv · krx_2026-12-29.csv: 12-29 에 기준가가 새로 정해진 10종목 (주식배당 9 · 고려제강 작은 무상증자) + 083660 CSA 코스믹 (병합 ·
  처리하는 2,500종목 밖 · splits 줄 없음) + 필수 종목 7 + 001470 (12-29 거래 없음) + 232530 이엠티 (코넥스)
- krx_2026-12-04.csv · krx_2026-12-07.csv: 206560 덱스터 · 317240 TS트릴리온 (12-07 병합 · 그날 발행본에 splits 줄 · d1 빈 칸 range) · 005930
- krx_2026-12-10.csv · krx_2026-12-11.csv: 293580 나우IB (12-11 감자 · 그날 발행본에 splits 줄 0.25 reduce · d1 빈 칸 range) · 114810 한솔아이원스
  (12-11 · 발행본 d1 −10.36 · 그날 주식배당 기록이 아직 없었어요) · 005930
- krx_2026-12-22.csv · krx_2026-12-23.csv: 065570 (12-23 기준가가 새로 정해졌는데 거래 없음 — 발행본 noTrade) · 005930
- events_<날>.json: 그날 발행본 (origin/data) 의 splits · splitsKr 중 시험 파일의 종목 줄 (그대로)
진짜 파일 전체로 다시 돌린 결과 (main 의 코드 ↔ 이 코드 · 처리하는 2,500종목 · 그날 발행본이 알던 사건): 12-29 다른 d1 은 정확히 이 10종목 (모두
KRX 등락률 ChagesRatio 와 같음) · 11-30 ~ 12-29: 기준가가 새로 정해진 22 중 15 가 KRX 값 (보이던 값이 빈 칸이 된 종목 0) · 7 은 예전 그대로
(감자 2 · 그날 사건 기록이 없던 실행 4 · 주식배당 확인을 미룬 1)."""
import copy
import datetime as dt
import inspect
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402

FX = os.path.join(ROOT, "tests", "fixtures", "d1_reset")
D = {k: dt.date.fromisoformat(f"2026-12-{k}") for k in ("04", "07", "10", "11", "22", "23", "28", "29")}
HOL = F.load_market_holidays()
RESET10 = ["001530", "002240", "012280", "036810", "038070", "045300", "094170", "111110", "200780", "282880"]
SDIV9 = [c for c in RESET10 if c != "002240"]
# 12-29 의 [앞날 공식 종가, KRX 기준가, 오늘 공식 종가, 발행한 d1 (main), KRX 등락률] — 발행본 data.json (pxDate 12-29) · 목록 파일 그대로
DEC29 = {"001530": (26000, 24800, 25350, -2.5, 2.22), "002240": (16600, 14940, 14670, -11.63, -1.81),
         "012280": (3345, 3190, 3180, -4.93, -0.31), "036810": (29500, 29250, 28550, -3.22, -2.39),
         "038070": (4230, 4140, 4590, 8.51, 10.87), "045300": (2800, 2750, 2810, 0.36, 2.18),
         "094170": (19900, 18130, 18450, -7.29, 1.77), "111110": (6500, 6380, 6060, -6.77, -5.02),
         "200780": (3275, 2990, 3040, -7.18, 1.67), "282880": (10900, 10590, 10600, -2.75, 0.09)}


def csv_day(k):
    return F.parse_listing_csv(open(os.path.join(FX, f"krx_2026-12-{k}.csv"), encoding="utf-8").read())


def events(k):
    ev = json.load(open(os.path.join(FX, f"events_2026-12-{k}.json"), encoding="utf-8"))
    return {k2: v for k2, v in ev.items() if not k2.startswith("_")}


def main_d1(cur, prv, prev_day):
    """main 의 순서 그대로 (fetch_korea): kr_d1_val20 → kr_no_trade_plan → kr_d1_split. 시험 파일은 행이 적어 '10% 넘음' 보호만 풀어요."""
    sessions = [(prev_day, prv)]
    d1, _v20, _ = F.kr_d1_val20(cur, sessions, True)
    nt, unseen, _odd, _must = F.kr_no_trade_plan(cur, max_share=1.0)
    assert unseen is None
    out, why, ntm, _cnt = F.kr_d1_split(cur, sessions, True, d1, nt)
    return sessions, out, why, ntm, nt


def run(k_cur, k_prv, cur=None, prv=None, **kw):
    """제안만 (kr_d1_reset · 순수 함수 · 바꾸지 않았어요)."""
    cur = csv_day(k_cur) if cur is None else cur
    prv = csv_day(k_prv) if prv is None else prv
    sessions, d1, why, ntm, nt = main_d1(cur, prv, D[k_prv])
    nd1, nwhy, rec, ex = F.kr_d1_reset(cur, prv, D[k_cur], D[k_prv], d1, why, nt, [D[k_prv], D[k_cur]], **kw)
    return {"cur": cur, "d1": d1, "why": why, "nt": ntm, "nd1": nd1, "nwhy": nwhy, "rec": rec, "ex": ex}


def kr_rows(cur, d1, why, nt, ntm=None):
    """fetch_korea 의 국내 행 (d1 · d1Why · noTrade · ntD1 · 값이 없는 칸은 빼요) — 이 시험에 필요한 칸만."""
    names = dict(zip(cur["Code"].astype(str).str.strip(), cur["Name"].astype(str)))
    off = F._official_map(cur)
    out = []
    for c in names:
        r = {"t": c, "cls": "kr", "nk": names[c], "price": off.get(c), "d1": d1.get(c), "d1Why": why.get(c),
             "noTrade": True if c in nt and c in why else None, "ntD1": (ntm or {}).get(c)}
        out.append({k: v for k, v in r.items() if v is not None})
    return out


def apply_day(capsys, k_cur, k_prv, ev, cur=None, prv=None, hol=HOL, edit=None, **kw):
    """fetch_korea 의 제안 (kr_d1_reset_plan) → main 의 kr_d1_reset_main (그날 발행본이 알던 사건 ev) 그대로. edit(kr) 은 그 사이 단계 흉내."""
    cur = csv_day(k_cur) if cur is None else cur
    prv = csv_day(k_prv) if prv is None else prv
    sessions, d1, why, ntm, nt = main_d1(cur, prv, D[k_prv])
    capsys.readouterr()
    plan = F.kr_d1_reset_plan(cur, sessions, True, D[k_cur], [D[k_prv], D[k_cur]], d1, why, nt)
    assert d1 == main_d1(cur, prv, D[k_prv])[1]                     # 제안은 d1 을 바꾸지 않아요
    kr = kr_rows(cur, d1, why, nt, ntm)
    if edit:
        edit(kr)
    before = copy.deepcopy(kr)
    rec, undo = F.kr_d1_reset_main(kr, plan, ev, D[k_cur], hol, **kw)
    log = capsys.readouterr().out
    by = {s["t"]: s for s in kr}
    assert set(undo) == {r[0] for r in (rec or {}).get("rows") or []}          # 실은 종목마다 바꾸기 앞의 값
    return {"cur": cur, "d1": d1, "why": why, "plan": plan, "rec": rec, "undo": undo, "log": log, "kr": kr, "by": by,
            "before": {s["t"]: s for s in before}}


def krx_ratio(df):
    return dict(zip(df["Code"].astype(str).str.strip(), df["ChagesRatio"]))


def _with(df, code, **cols):
    df = df.copy()
    for k, v in cols.items():
        df.loc[df["Code"] == code, k] = v
    return df


def unchanged(r, codes):
    return all(r["by"][c] == r["before"][c] for c in codes)


# ── 12-29: 주식배당 9 (sdiv.dec 의 배당락 날) · 고려제강 작은 무상증자 (bonus.small.dec 의 신주배정기준일 2027-01-01 → 권리락 12-29) ──────────

def test_dec29_ten_known_events_now_match_krx(capsys):
    r = apply_day(capsys, "29", "28", events("29"))
    kr = krx_ratio(r["cur"])
    for c, (p, b, close, old, new) in DEC29.items():
        assert r["d1"][c] == old, c                                   # main 이 발행한 값 그대로 (재현)
        assert r["by"][c]["d1"] == new == kr[c], c                    # 이제 KRX 의 등락률
        assert "d1Why" not in r["by"][c]
        assert [c, float(p), float(b), float(close), old, new] in r["rec"]["rows"]
    rec = r["rec"]
    assert {k: rec[k] for k in ("n", "ok", "range", "kept", "keptWhy", "keptT", "miss")} == {
        "n": 10, "ok": 10, "range": 0, "kept": 1, "keptWhy": {"none": 1}, "keptT": [["083660", "none"]], "miss": []}
    # 083660 (병합 · 그날 splits 줄이 없어요 — 처리하는 2,500종목 밖) 은 예전 그대로 (앞날 대비 +75% → 빈 칸 range)
    assert "d1" not in r["by"]["083660"] and r["by"]["083660"]["d1Why"] == "range"
    known = F.kr_d1_reset_known(events("29"), D["29"], HOL)
    assert known["ev"] == {**{c: "sdiv" for c in SDIV9}, "002240": "bonus"} and known["miss"] == []


def test_dec29_everything_else_is_unchanged(capsys):
    r = apply_day(capsys, "29", "28", events("29"))
    others = [c for c in r["by"] if c not in RESET10]
    assert unchanged(r, others)
    for c in V.MUST:
        assert r["by"][c]["d1"] == r["d1"][c]
    assert r["by"]["001470"]["d1Why"] == "noTrade" and "d1" not in r["by"]["001470"]
    assert r["by"]["232530"]["d1"] == r["d1"]["232530"]               # 코넥스 · 기준가 그대로인 날


def test_same_set_as_the_c1w_rule():
    """같은 검사 (kr_ref_links 의 'break' · c1w 의 '그 사이 KRX 기준가가 새로 정해짐') 의 그날 연결 — 12-29 실행 로그의 c1w 10종목과 같아요."""
    cur, prv = csv_day("29"), csv_day("28")
    by_day, events_ = F.kr_ref_links([(D["29"], cur), (D["28"], prv)], [D["28"], D["29"]], set(cur["Code"]))
    brk = {c for c, st in by_day[pd.Timestamp(D["28"])].items() if st == "break"}
    r = run("29", "28")
    assert {row[0] for row in r["rec"]["rows"]} == brk == set(RESET10) | {"083660"}
    log_c1w = "036810, 001530, 002240, 094170, 282880, 111110, 038070, 200780, 012280, 045300"   # $S/run1230/update.log (c1w 비움 줄)
    assert set(log_c1w.split(", ")) == set(RESET10)


def test_small_bonus_ex_day_from_the_record_date():
    """작은 무상증자 결정의 권리락 날 = 신주배정기준일 (휴장일이면 그 앞 거래일) 의 앞 거래일 (kr_bonus_small_day · 휴장일 표의 거래일): 002240 은
    기준일 2027-01-01 (휴장) → 12-30 → 권리락 12-29. 024850 (기준일 12-18 → 권리락 12-17) · 348210 (기준일 2027-01-04 → 권리락 12-30) 은 12-29 가
    아니에요."""
    ev = events("29")
    for day, want in ((D["29"], {"002240"}), (dt.date(2026, 12, 17), {"024850"}), (dt.date(2026, 12, 30), {"348210"})):
        k = F.kr_d1_reset_known(ev, day, HOL)
        assert {c for c, s in k["ev"].items() if s == "bonus"} == want, day


# ── 알려진 주식 수 변화가 없는 기준가 재설정은 예전 그대로 ─────────────────────────────────────────────────────────────────────────────────────

def _rights_issue():
    """012450 한화에어로스페이스 2025-05-22 유상증자 권리락 (Daum 일별 시세 · 조정자의 증거 daum_012450.jsonl): 앞날 850,000 · 기준가 837,000 ·
    종가 833,000 · 상장주식수 그대로 47,296,201. 시험 파일의 012450 행에 그 숫자를 넣어요 (Marcap = 종가 × 주식 수 · 공식 종가 그대로)."""
    shr = 47296201
    prv = _with(csv_day("28"), "012450", Close=850000, Changes=35000, Marcap=850000 * shr, Stocks=shr)
    cur = _with(csv_day("29"), "012450", Close=833000, Changes=-4000, ChagesRatio=-0.48, Marcap=833000 * shr, Stocks=shr)
    return cur, prv


def test_rights_issue_keeps_the_old_value_and_the_yahoo_row(capsys):
    cur, prv = _rights_issue()
    p = run("29", "28", cur=cur, prv=prv)
    assert p["d1"]["012450"] == -2.0 and p["nd1"]["012450"] == -0.48     # 제안 (KRX 값) — 실으면 야후 줄과 1.52%p
    yahoo = (833000 / 850000 - 1) * 100                                  # 야후는 분할로 적지 않았어요 (range=2y · events=split|div)
    # 필수 종목이라 먼저 'must' (크게) · 필수 종목 보호가 없어도 알려진 사건이 없어 'none' — 둘 다 예전 값 (야후 줄 그대로 통과)
    for kw, why_, loud in (({}, "must", True), ({"must": ()}, "none", False)):
        r = apply_day(capsys, "29", "28", events("29"), cur=cur, prv=prv, **kw)
        assert r["by"]["012450"]["d1"] == -2.0 and "d1Why" not in r["by"]["012450"]
        assert ["012450", why_] in r["rec"]["keptT"] and "012450" not in {x[0] for x in r["rec"]["rows"]}
        assert abs(r["by"]["012450"]["d1"] - yahoo) <= V.D1_YAHOO_TOL < abs(p["nd1"]["012450"] - yahoo)
        assert ("  !! " in r["log"]) is loud
        assert all(r["by"][c]["d1"] == DEC29[c][4] for c in RESET10)   # 그날의 다른 종목은 그대로 고쳐요
    assert "알려진 주식 수 변화가 없어 예전처럼 전일 종가 대비: 2종목 (012450 한화에어로스페이스 850,000→837,000, 083660" in r["log"]


def test_must_stock_reset_with_only_a_price_guess_is_unchanged(capsys):
    """005930 에 기준가 재설정 (앞날 ÷ 기준가 1.2 · 주식 수 그대로) + splitsKr.hold 의 'reset' 줄 (시세만으로 본 짝 없는 권리락 — 큰 유상증자도
    그렇게 보여요) 만 있으면 알려진 주식 수 변화가 아니에요 — 예전 그대로 (필수 종목 보호를 빼고 봐도 'none')."""
    prv = csv_day("28")
    p0 = float(F._official_map(prv)["005930"])
    cur = _with(csv_day("29"), "005930", Changes=round(F._official_map(csv_day("29"))["005930"] - p0 / 1.2))
    ev = events("29")
    ev["splitsKr"]["hold"].append(["005930", "2026-12-29", "reset"])
    r = apply_day(capsys, "29", "28", ev, cur=cur, prv=prv, must=())
    assert ["005930", "none"] in r["rec"]["keptT"]
    assert r["by"]["005930"] == r["before"]["005930"] and r["by"]["005930"]["d1"] == r["d1"]["005930"]
    assert all(r["by"][c]["d1"] == DEC29[c][4] for c in RESET10)
    r = apply_day(capsys, "29", "28", ev, cur=cur, prv=prv)                # 관문의 필수 종목 목록으로는 먼저 'must'
    assert ["005930", "must"] in r["rec"]["keptT"] and r["by"]["005930"] == r["before"]["005930"]


def test_event_source_missing_keeps_the_old_value_and_logs(capsys):
    """사건 기록이 이 실행에 없으면 (분할 단계가 멈춤 · DART 끔 · 기록이 아직 없음 · 휴장일 표 없음) 그 종목은 예전 그대로 · 크게."""
    r = apply_day(capsys, "29", "28", {})
    assert unchanged(r, r["by"]) and r["rec"]["n"] == 0 and r["rec"]["rows"] == []
    assert r["rec"]["keptWhy"] == {"src": 11} and r["rec"]["miss"] == ["splitsKr"]
    assert "  !! 한국 d1 (전일 대비)" in r["log"] and "이 실행에 없는 사건 기록: splitsKr" in r["log"] and "이 실행에 사건 기록이 없음" in r["log"]
    # 주식배당 기록이 없거나 꺼져 있으면 주식배당 9종목만 예전 그대로 (고려제강은 작은 무상증자 결정으로)
    for sd in (None, {"v": 1, "on": False, "dec": []}):
        ev = events("29")
        if sd is None:
            ev["splitsKr"].pop("sdiv")
        else:
            ev["splitsKr"]["sdiv"] = sd
        r = apply_day(capsys, "29", "28", ev)
        assert unchanged(r, SDIV9) and r["by"]["002240"]["d1"] == -1.81
        assert r["rec"]["miss"] == ["sdiv"] and r["rec"]["keptWhy"] == {"src": 10} and "  !! " in r["log"]
    # 작은 무상증자 기록이나 휴장일 표가 없으면 고려제강만 예전 그대로
    ev = events("29")
    ev["splitsKr"].pop("bonus")
    for e, hol, miss in ((ev, HOL, ["bonus"]), (events("29"), None, ["hol"]), (events("29"), {"KR": {}, "US": {}, "end": None}, ["hol"])):
        r = apply_day(capsys, "29", "28", e, hol=hol)
        assert r["by"]["002240"]["d1"] == -11.63 and all(r["by"][c]["d1"] == DEC29[c][4] for c in SDIV9)
        assert r["rec"]["miss"] == miss and ["002240", "src"] in r["rec"]["keptT"]


def test_waiting_stock_dividend_is_unchanged_and_loud(capsys):
    """주식배당 후보를 DART 에 아직 묻지 못한 종목 (sdiv.wq · 12-17 014130 한익스프레스 처럼) 은 예전 그대로 · 크게 ('wait')."""
    ev = events("29")
    sd = ev["splitsKr"]["sdiv"]
    row = next(x for x in sd["dec"] if x[0] == "094170")
    sd["dec"].remove(row)
    sd["wq"] = [["094170", "2026-12-29", 19900.0, 18130.0]]
    r = apply_day(capsys, "29", "28", ev)
    assert r["by"]["094170"]["d1"] == -7.29 and ["094170", "wait"] in r["rec"]["keptT"] and "  !! " in r["log"]
    assert "주식배당 결정 확인을 다음 실행으로 미룸" in r["log"]


def test_stock_dividend_record_with_other_prices_is_not_the_event(capsys):
    """주식배당 결정의 앞날 종가 · 기준가가 오늘 파일과 1원 넘게 다르면 그 사건이 아니에요 — 예전 그대로 · 크게 ('pb')."""
    ev = events("29")
    next(x for x in ev["splitsKr"]["sdiv"]["dec"] if x[0] == "094170")[9] = 18000.0
    r = apply_day(capsys, "29", "28", ev)
    assert r["by"]["094170"]["d1"] == -7.29 and ["094170", "pb"] in r["rec"]["keptT"] and "  !! " in r["log"]
    assert r["by"]["200780"]["d1"] == 1.67


# ── 분할 · 병합 날 (splits 줄) · 감자 날 ──────────────────────────────────────────────────────────────────────────────────────────────────

def test_merge_day_with_a_published_splits_row(capsys):
    """12-07 206560 덱스터 (2:1 병합) · 317240 TS트릴리온 (5:1 병합) — 그날 발행본: d1 빈 칸 range · splits 줄. 이제 KRX 등락률 (기준가 대비).
    그날은 주식배당 · 작은 무상증자 기록이 아직 없었지만 (miss) 두 종목은 splits 줄로 알아요."""
    r = apply_day(capsys, "07", "04", events("07"))
    kr = krx_ratio(r["cur"])
    for c, v in (("206560", 29.84), ("317240", -10.66)):
        assert "d1" not in r["before"][c] and r["before"][c]["d1Why"] == "range"
        assert r["by"][c]["d1"] == kr[c] == v and "d1Why" not in r["by"][c]
    assert r["by"]["005930"] == r["before"]["005930"]
    assert r["rec"]["n"] == 2 and r["rec"]["kept"] == 0 and r["rec"]["miss"] == ["sdiv", "bonus"]
    assert "(splits:merge)" in r["log"]


def test_reduce_and_unknown_resets_on_dec11_stay(capsys):
    """12-11 293580 나우IB 감자 (splits 줄 0.25 · reduce — KRX 가 기준가를 단일가로 정해요) · 114810 한솔아이원스 (그날 주식배당 기록이 아직 없었어요)
    는 예전 그대로 (빈 칸 range · −10.36)."""
    r = apply_day(capsys, "11", "10", events("11"))
    assert "d1" not in r["by"]["293580"] and r["by"]["293580"]["d1Why"] == "range"
    assert r["by"]["114810"]["d1"] == -10.36
    assert unchanged(r, r["by"]) and r["rec"]["n"] == 0
    assert sorted(r["rec"]["keptT"]) == [["114810", "src"], ["293580", "reduce"]] and "  !! " in r["log"]
    # 그날 사건 기록이 있었다면 (주식배당 결정 · 가정) 114810 만 KRX 값 — 감자는 그래도 예전 그대로
    ev = events("11")
    ev["splitsKr"]["sdiv"] = {"v": 1, "on": True, "dec": [["114810", "2026-12-11", "20261201000001", "2026-12-14", 0.05, 1, 1, 1, 8780.0, 8390.0,
                                                          None, None, None]], "wq": []}
    ev["splitsKr"]["bonus"] = {"small": {"dec": []}}
    r2 = apply_day(capsys, "11", "10", ev)
    assert r2["by"]["114810"]["d1"] == krx_ratio(r2["cur"])["114810"] == -6.2 and r2["rec"]["keptT"] == [["293580", "reduce"]]


def test_other_kind_of_splits_row_is_not_counted(capsys):
    """그날 splits 줄이 분할 · 병합 · 무상증자 · 주식배당이 아니면 (손으로 고친 줄 'fixed' 등) 예전 그대로 ('kind')."""
    ev = events("07")
    for x in ev["splitsKr"]["rows"]:
        if x[0] == "317240":
            x[3] = "fixed"
    r = apply_day(capsys, "07", "04", ev)
    assert r["by"]["206560"]["d1"] == 29.84 and "d1" not in r["by"]["317240"] and r["rec"]["keptT"] == [["317240", "kind"]]


# ── 다른 날 · 손대지 않는 날 ───────────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_no_trade_reset_is_unchanged(capsys):
    """12-23 065570: 기준가가 새로 정해졌는데 거래 없음 — 예전 그대로 (d1 빈 칸 · noTrade · ntD1 = 기준가 변화 · 포트폴리오 평가 금액에만)."""
    r = run("23", "22")
    assert r["why"]["065570"] == "noTrade" and r["nwhy"]["065570"] == "noTrade" and "065570" not in r["nd1"]
    assert r["rec"]["nt"] == 1 and r["rec"]["n"] == 0 and r["rec"]["rows"] == []
    assert [x[0] for x in r["ex"]["nt"]] == ["065570"]
    a = apply_day(capsys, "23", "22", events("29"))
    assert unchanged(a, a["by"]) and a["rec"]["n"] == 0 and a["rec"]["kept"] == 0 and a["rec"]["nt"] == 1


def test_normal_day_identical_to_main(capsys):
    """기준가가 새로 정해진 종목이 없는 날: d1 · d1Why 가 main 과 같아요 (줄 없음)."""
    keep = lambda df: df[df["Code"] == "005930"].copy()   # noqa: E731
    cur, prv = keep(csv_day("23")), keep(csv_day("22"))
    r = apply_day(capsys, "23", "22", events("29"), cur=cur, prv=prv)
    assert unchanged(r, r["by"]) and r["rec"]["n"] == 0 and r["rec"]["rows"] == [] and r["rec"]["kept"] == 0
    # 12-29 파일에서 기준가가 그대로인 종목만 남겨도 같아요
    cur = csv_day("29")
    cur = cur[~cur["Code"].isin(RESET10 + ["083660"])].copy()
    r = apply_day(capsys, "29", "28", events("29"), cur=cur)
    assert unchanged(r, r["by"]) and r["rec"]["n"] == 0 and r["rec"]["kept"] == 0


def test_step_only_on_days_with_the_previous_final_file():
    """직전 거래일 최종본을 쓰지 않는 날 (ok_prev 아님 · kr_d1_base_day 가 정해요) 은 손대지 않아요 · d1Reset 재료 없음."""
    cur, prv = csv_day("29"), csv_day("28")
    d1, why = {"094170": -7.29}, {}
    assert F.kr_d1_reset_plan(cur, [(D["28"], prv)], False, D["29"], [], d1, why, set()) is None
    assert F.kr_d1_reset_plan(cur, [], True, D["29"], [], d1, why, set()) is None
    assert F.kr_d1_reset_plan(cur, [(D["28"], prv)], True, None, [], d1, why, set()) is None
    kr = [{"t": "094170", "cls": "kr", "price": 18450.0, "d1": -7.29}]
    assert F.kr_d1_reset_main(kr, None, events("29"), D["29"], HOL) == (None, {}) and kr[0]["d1"] == -7.29


def test_missing_base_keeps_the_old_value(capsys):
    """기준가 (Close − Changes) 를 읽을 수 없으면 기준가가 바뀌었는지 몰라요 — 예전 그대로 (앞날 공식 종가 대비)."""
    cur = csv_day("29")
    cur["Changes"] = cur["Changes"].astype(float)
    cur = _with(cur, "094170", Changes=np.nan)
    r = apply_day(capsys, "29", "28", events("29"), cur=cur)
    assert r["by"]["094170"]["d1"] == -7.29 and "d1Why" not in r["by"]["094170"]
    assert "094170" not in {x[0] for x in r["rec"]["rows"]} and r["rec"]["n"] == 9
    assert r["by"]["200780"]["d1"] == 1.67                             # 다른 종목은 그대로 고쳐요


def test_inconsistent_base_blanks_with_the_existing_reason(capsys):
    """알려진 사건의 종목인데 기준가 대비가 ±30% 밖이면 (KRX 의 하루 가격 제한폭은 기준가에서 정해져 종가가 그 밖일 수 없어요 — 기준가가 맞지 않아요)
    — 그 행의 ChagesRatio 와 다르면 예전 그대로 ('ratio'), 그 칸이 없을 때만 빈 칸 · d1Why range (관문의 D1_WHY 그대로 · 앱의 '오늘 등락률은 받지
    못했어요.'). 11-30 ~ 12-29 진짜 파일에서는 0번."""
    cur = _with(csv_day("29"), "002240", Changes=14670 - 10000)         # 기준가 10,000 → +46.7% · 그 행의 ChagesRatio −1.81 은 그대로
    r = apply_day(capsys, "29", "28", events("29"), cur=cur)
    assert r["by"]["002240"]["d1"] == -11.63 and ["002240", "ratio"] in r["rec"]["keptT"] and "  !! " in r["log"]   # 같은 파일 안에서 맞지 않아요
    cur = _with(cur.astype({"ChagesRatio": float}), "002240", ChagesRatio=np.nan)   # 등락률 칸이 없으면 (다음 행 · 코넥스) 맞춰 볼 수 없어요
    r = apply_day(capsys, "29", "28", events("29"), cur=cur)
    assert "d1" not in r["by"]["002240"] and r["by"]["002240"]["d1Why"] == "range"
    assert r["rec"]["range"] == 1 and ["002240", 16600.0, 10000.0, 14670.0, -11.63, None] in r["rec"]["rows"]
    assert {s.get("d1Why") for s in r["kr"]} - {None} <= set(V.D1_WHY) and "  !! " in r["log"]
    # 읽을 수 없는 기준가 (0 이하 · 원 단위가 아님): 예전 그대로 · bad 로 세요 (크게)
    for chg in (18450, 18450 + 5, 320.5):                              # 기준가 0 · −5 · 18,129.5
        cur2 = _with(csv_day("29").astype({"Changes": float}), "094170", Changes=chg)
        r2 = apply_day(capsys, "29", "28", events("29"), cur=cur2)
        assert r2["by"]["094170"]["d1"] == -7.29 and "d1Why" not in r2["by"]["094170"] and r2["rec"]["bad"] == 1, chg
        assert "  !! " in r2["log"] and "기준가를 읽을 수 없음 1" in r2["log"] and "094170" in r2["log"]


def test_row_changed_after_the_plan_keeps_it(capsys):
    """제안 뒤 단계가 그 종목의 가격이나 d1 을 바꿨으면 (마지막 확인 종가 · 다시 쓴 행) 예전 그대로 · 크게 ('row')."""
    def edit(kr):
        for s in kr:
            if s["t"] == "094170":
                s["price"] = 18000.0
            if s["t"] == "200780":
                s["pxd"] = "2026-12-28"
    r = apply_day(capsys, "29", "28", events("29"), edit=edit)
    assert r["by"]["094170"]["d1"] == -7.29 and r["by"]["200780"]["d1"] == -7.18
    assert sorted(x for x in r["rec"]["keptT"] if x[1] == "row") == [["094170", "row"], ["200780", "row"]] and "  !! " in r["log"]
    assert r["rec"]["n"] == 8


def test_too_many_resets_keeps_everything(capsys):
    """하루에 끊긴 종목이 상한 (D1_RESET_MAX) 을 넘으면 그 칸을 믿지 않고 모두 예전 그대로 (크게)."""
    r = run("29", "28", cap=5)
    assert r["nd1"] == r["d1"] and r["nwhy"] == r["why"] and r["rec"]["big"] == 11 and r["rec"]["rows"] == []
    loud, txt = F.kr_d1_reset_note(r["rec"], r["ex"])
    assert loud and "11개로" in txt and "예전 그대로" in txt
    assert F.D1_RESET_MAX == 100
    plan = {"rec": r["rec"], "ex": r["ex"]}
    kr = kr_rows(r["cur"], r["d1"], r["why"], set())
    before = copy.deepcopy(kr)
    rec, undo = F.kr_d1_reset_main(kr, plan, events("29"), D["29"], HOL)
    assert kr == before and rec["big"] == 11 and rec["rows"] == [] and undo == {} and "  !! " in capsys.readouterr().out


def test_log_line_names_and_counts(capsys):
    r = apply_day(capsys, "29", "28", events("29"))
    txt = r["log"]
    assert txt.startswith("· 한국 d1 (전일 대비): KRX 기준가가 새로 정해진 11종목 중 그날 알려진 주식 수 변화 (분할 · 병합 · 무상증자 · 주식배당) 가 있는 "
                          "10종목은 KRX 처럼 그 기준가 대비로 셌어요 (실음 10 · ")
    assert "094170 동운아나텍 19,900→18,130 -7.29%→+1.77% (sdiv)" in txt and "002240 고려제강 16,600→14,940 -11.63%→-1.81% (bonus)" in txt
    assert "기준가가 바뀌었지만 알려진 주식 수 변화가 없어 예전처럼 전일 종가 대비: 1종목 (083660 CSA 코스믹 973→1,946)" in txt
    assert txt.count("\n") == 1 and "  !! " not in txt
    for w, ko in F.D1_RESET_KEPT_KO.items():                           # 다른 까닭은 그날 없으면 글도 없어요
        assert w == "none" or ko not in txt


def test_step_survives_an_error(capsys, monkeypatch):
    """어떤 오류도 발행을 멈추지 않아요: 모든 종목 예전 그대로 · d1Reset 은 err 만 (관문의 낱말을 가린 글)."""
    def boom(*a, **k):
        raise KeyError(None)
    cur, prv = csv_day("29"), csv_day("28")
    sessions, d1, why, ntm, nt = main_d1(cur, prv, D["28"])
    good = F.kr_d1_reset_plan(cur, sessions, True, D["29"], [D["28"], D["29"]], d1, why, nt)
    monkeypatch.setattr(F, "kr_d1_reset", boom)
    capsys.readouterr()
    plan = F.kr_d1_reset_plan(cur, sessions, True, D["29"], [D["28"], D["29"]], d1, why, nt)
    assert set(plan) == {"err"} and plan["err"].startswith("KeyError") and not V.BAD_WORD.search(plan["err"])
    assert "  !! 한국 d1 (전일 대비)" in capsys.readouterr().out
    kr = kr_rows(cur, d1, why, nt)
    before = copy.deepcopy(kr)
    rec, undo = F.kr_d1_reset_main(kr, plan, events("29"), D["29"], HOL)
    assert kr == before and rec["rows"] == [] and rec["err"] == plan["err"] and undo == {}
    # 싣다가 멈추면 (반쯤 바꾼 행) 되돌려요

    def half(kr_, plan_, known_, **k):
        for s in kr_:
            if s["t"] == "094170":
                s["d1"] = 1.77
        raise ValueError("x")
    monkeypatch.setattr(F, "kr_d1_reset_apply", half)
    rec, undo = F.kr_d1_reset_main(kr, good, events("29"), D["29"], HOL)
    assert kr == before and rec["rows"] == [] and rec["err"].startswith("ValueError") and undo == {} and "  !! " in capsys.readouterr().out
    # 로그 글을 만들다 멈춰도 (리뷰 1차 4) 되돌리고 크게 — main() 은 이어가요
    monkeypatch.undo()

    def bad_note(*a, **k):
        raise TypeError("fmt")
    monkeypatch.setattr(F, "kr_d1_reset_note", bad_note)
    kr = kr_rows(cur, d1, why, nt)
    before = copy.deepcopy(kr)
    rec, undo = F.kr_d1_reset_main(kr, good, events("29"), D["29"], HOL)
    assert kr == before and rec["err"].startswith("TypeError") and undo == {} and "  !! " in capsys.readouterr().out


# ── data.json d1Reset · 같은 기준일 다시 발행 · c1w ────────────────────────────────────────────────────────────────────────────────────

def _pub(capsys, px="2026-12-29", d1r=True, stocks=None):
    r = apply_day(capsys, "29", "28", events("29"))
    rows = stocks if stocks is not None else [
        {"t": c, "cls": "kr", "nk": c, "price": float(DEC29[c][2]), "shr": 1000, "d1": DEC29[c][4]} for c in RESET10]
    doc = {"pxDate": px, "listSrc": F.KR_LIST_SRC_CACHE, "pxSrc": {"px": F.PX_SRC_LISTING, "date": px}, "stocks": rows}
    if d1r:
        doc["d1Reset"] = F.d1_reset_final(rows, r["rec"], None, dt.date.fromisoformat(px))
    return doc, r["rec"]


def test_d1_reset_final_keeps_only_matching_rows(capsys):
    doc, rec0 = _pub(capsys)
    rec = doc["d1Reset"]
    assert rec["n"] == 10 and rec["ok"] == 10 and rec["range"] == 0 and "dropped" not in rec and rec["kept"] == 1
    assert [r[0] for r in rec["rows"]] == sorted(RESET10) and "carried" not in rec
    assert json.loads(json.dumps(rec, allow_nan=False)) == rec            # 파일에 쓸 수 있어요
    # 가격이나 d1 이 줄과 다른 종목 (그 종목의 d1 은 기준가 대비가 아니에요) 은 싣지 않아요
    rows = copy.deepcopy(doc["stocks"])
    rows[0]["d1"] = -2.5
    rows[1]["price"] = 14000.0
    rec2 = F.d1_reset_final(rows, rec0, None, D["29"])
    assert {r[0] for r in rec2["rows"]} == set(RESET10) - {rows[0]["t"], rows[1]["t"]} and rec2["dropped"] == 2
    assert rec2["droppedT"] == sorted([rows[0]["t"], rows[1]["t"]])
    # 재료가 없고 (직전 거래일 최종본을 쓰지 않는 날) 이어 실을 줄도 없으면 칸 없음
    assert F.d1_reset_final(rows, None, None, D["29"]) is None
    assert F.d1_reset_final(rows, None, doc, D["28"] + dt.timedelta(days=2)) is None      # 다른 기준일 발행본은 잇지 않아요


def test_same_day_republish_carries_the_rows(capsys):
    """같은 기준일 다시 발행: 그 발행본의 d1 을 다시 쓴 종목 (kr_same_day_reuse · kr_d1_same_day) 의 줄을 이어 실어요 (같은 가격 · 같은 d1 만)."""
    prev, rec0 = _pub(capsys)
    rows = copy.deepcopy(prev["stocks"])
    rows[2]["d1"] = 0.0                                                   # 이 실행에서 다른 d1 — 잇지 않아요
    out = F.d1_reset_final(rows, None, prev, D["29"])
    assert out["carried"] == 9 and {r[0] for r in out["rows"]} == set(RESET10) - {rows[2]["t"]}
    # 이 실행의 줄이 있으면 그 줄이 먼저 (같은 코드를 두 번 싣지 않아요)
    out2 = F.d1_reset_final(prev["stocks"], rec0, prev, D["29"])
    assert sorted(r[0] for r in out2["rows"]) == sorted(RESET10) and "carried" not in out2


def test_same_day_d1_check_accepts_the_krx_value(capsys):
    """kr_d1_same_day (바꾸지 않았어요): 같은 기준일 지난 발행본의 d1 은 오늘 파일의 KRX 기준가로 본 등락률과 0.01 안일 때만 다시 써요 — 이제 그
    발행본이 KRX 등락률이라 같아요 (main 의 값이면 'krx' 로 빈 칸 · 알려진 사건이 없는 종목은 예전처럼)."""
    cur = csv_day("29")
    new, _ = _pub(capsys, d1r=False)
    d1, base_ok, rec = F.kr_d1_same_day(cur, new, D["29"], D["28"])
    assert all(d1[c] == DEC29[c][4] for c in RESET10)
    old, _ = _pub(capsys, d1r=False, stocks=[{"t": c, "cls": "kr", "nk": c, "price": float(DEC29[c][2]), "shr": 1000, "d1": DEC29[c][3]}
                                             for c in RESET10])
    d1o, _, _ = F.kr_d1_same_day(cur, old, D["29"], D["28"])
    assert not any(c in d1o for c in RESET10)


def test_c1w_reads_the_old_value_from_the_record(capsys):
    """c1w 의 지난 발행본 확인 (c1w_pub_rows → kr_c1w_rescue 의 '그 발행본의 d1 = 그날 종가 ÷ 앞날 종가 − 1') 은 d1Reset 줄의 예전 값을 읽어요 —
    c1w 는 예전과 같아요. 줄이 없는 종목 (예전 그대로 둔 종목) 은 실은 d1 그대로."""
    doc, _ = _pub(capsys)
    got, why = F.c1w_pub_rows(doc, D["29"])
    assert why is None and got["d1"] == {c: DEC29[c][3] for c in RESET10}
    # 줄이 없는 발행본 (이 PR 전 · 또는 그날 알려진 사건이 없어 예전 그대로) 은 실은 d1
    doc0, _ = _pub(capsys, d1r=False)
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


# ── 리뷰 1차 (2026-12-30): 필수 종목 · 등락률 칸 · 우선주 · 발행하지 않는 종목 · 휴장일 표 끝 · 기록에서 빠진 종목 ─────────────────────────────

def _must_event(cur, prv, code="005930", far=False):
    """필수 종목에 알려진 사건 (주식배당 결정 · 앞날 종가 · 기준가가 오늘 파일과 같아요) — far: 기준가가 종가와 ±30% 넘게 떨어짐 (맞지 않는 기준가)."""
    p0 = float(F._official_map(prv)[code])
    close = float(F._official_map(cur)[code])
    b = round(close / 1.5) if far else round(p0 / 1.1)
    cur = _with(cur, code, Changes=close - b, ChagesRatio=F.kr_change_ratio(close - b, b))
    ev = events("29")
    ev["splitsKr"]["sdiv"]["dec"].append([code, "2026-12-29", "20261224000000", "2026-12-31", 0.1, 1.0, 10.0, 9.0, p0, float(b), None, None, None])
    return cur, ev


def test_must_stocks_stay_byte_identical_to_main(capsys):
    """관문의 필수 종목 (validate_data.MUST 그대로) 은 알려진 사건이 있어도 · 기준가가 맞지 않아도 d1 · d1Why · ntD1 이 main 과 같아요 ('must' · 크게 ·
    이름과 함께) — '필수 종목 d1 (야후)' 줄은 야후 종가 대비라, 야후가 그날 아직 고치지 않았으면 KRX 값이 그 줄을 실패시켜요."""
    prv = csv_day("28")
    for far in (False, True):
        cur, ev = _must_event(csv_day("29"), prv, far=far)
        r0 = apply_day(capsys, "29", "28", ev, cur=cur, prv=prv, must=())        # 보호가 없으면 바뀌어요 (이 시험이 진짜 경우를 보는지)
        if far:
            assert "d1" not in r0["by"]["005930"] and r0["by"]["005930"]["d1Why"] == "range"
        else:
            assert r0["by"]["005930"]["d1"] != r0["before"]["005930"]["d1"] and "005930" in {x[0] for x in r0["rec"]["rows"]}
        r = apply_day(capsys, "29", "28", ev, cur=cur, prv=prv)
        assert all(r["by"][c] == r["before"][c] for c in V.MUST)              # 행 전체 (d1 · d1Why · ntD1 · 가격) 가 main 과 같아요
        assert ["005930", "must"] in r["rec"]["keptT"] and r["rec"]["keptWhy"]["must"] == 1 and "005930" not in r["undo"]
        assert "  !! " in r["log"] and f"{F.D1_RESET_KEPT_KO['must']} — 예전처럼 전일 종가 대비: 1종목 (005930 삼성전자" in r["log"]
        assert all(r["by"][c]["d1"] == DEC29[c][4] for c in RESET10)
    # 진짜 날들 (사건 기록 그대로 · 없는 날도): 필수 종목은 언제나 main 과 같아요 · 기준가가 바뀌지 않은 날은 로그에 없어요
    for k_cur, k_prv, ev in (("29", "28", events("29")), ("07", "04", events("07")), ("11", "10", events("11")), ("23", "22", {})):
        r = apply_day(capsys, k_cur, k_prv, ev)
        assert all(r["by"][c] == r["before"][c] for c in V.MUST if c in r["by"]) and "must" not in r["rec"]["keptWhy"]
        assert F.D1_RESET_KEPT_KO["must"] not in r["log"]


def test_value_must_match_the_rows_own_ratio(capsys):
    """싣는 값은 그 행의 등락률 칸 ChagesRatio 와 0.01 안이어야 해요 (같은 파일 안의 맞춤 확인 · 12-08 캐시는 Close − Changes 가 그 칸과 1,858 / 2,316
    에서 달랐어요) — 다르면 예전 그대로 · 크게 ('ratio'). 칸이 비면 맞춰 보지 않아요."""
    base = csv_day("29").astype({"ChagesRatio": float})
    for v, ok in ((1.79, False), (1.78, True), (1.76, True), (-7.29, False), (np.nan, True)):
        r = apply_day(capsys, "29", "28", events("29"), cur=_with(base, "094170", ChagesRatio=v))
        if ok:
            assert r["by"]["094170"]["d1"] == 1.77 and "ratio" not in r["rec"]["keptWhy"]
        else:
            assert r["by"]["094170"] == r["before"]["094170"] and ["094170", "ratio"] in r["rec"]["keptT"]
            assert "  !! " in r["log"] and F.D1_RESET_KEPT_KO["ratio"] + " — 예전처럼 전일 종가 대비: 1종목 (094170 동운아나텍" in r["log"]
        assert all(r["by"][c]["d1"] == DEC29[c][4] for c in RESET10 if c != "094170")
    # 12-29 진짜 파일: 열 종목 모두 KRX 의 반올림 그대로 그 칸과 같아요
    r = apply_day(capsys, "29", "28", events("29"))
    k = krx_ratio(r["cur"])
    assert all(r["by"][c]["d1"] == F._fin(k[c]) for c in RESET10)


def test_krx_rounding():
    """값은 KRX 와 같은 반올림 (kr_change_ratio · 0.5 는 0 에서 먼 쪽): 기준가 800 · 종가 795 → −0.625 → −0.63 (파이썬 round 는 −0.62)."""
    assert F.kr_change_ratio(795 - 800, 800) == -0.63 and round((795 / 800 - 1) * 100, 2) == -0.62
    cur, prv = csv_day("29"), csv_day("28")
    cur = _with(cur, "094170", Close=795, Changes=-5, ChagesRatio=-0.63, Marcap=795 * 20214445)
    p = run("29", "28", cur=cur, prv=prv)
    assert p["nd1"]["094170"] == -0.63


def _pref_day():
    """001530 DI동국 (12-29 주식배당) 의 우선주를 흉내 (001535 · 같은 날 기준가가 새로 정해짐 · 자기 사건 기록 없음)."""
    cur, prv = csv_day("29"), csv_day("28")
    cur = pd.concat([cur, cur[cur["Code"] == "001530"].assign(Code="001535", ISU_CD="KR7001531005", Name="DI동일우")], ignore_index=True)
    prv = pd.concat([prv, prv[prv["Code"] == "001530"].assign(Code="001535", ISU_CD="KR7001531005", Name="DI동일우")], ignore_index=True)
    return cur, prv


def test_preferred_share_of_an_event_company_has_its_own_reason(capsys):
    """보통주에 그날 사건이 있는 우선주는 (우선주 몫을 이 실행이 몰라요) 예전 그대로 · 'pref' (조용히 · 이름과 함께) — 'none' 이 아니에요."""
    cur, prv = _pref_day()
    r = apply_day(capsys, "29", "28", events("29"), cur=cur, prv=prv)
    assert "001535" in {x[0] for x in r["plan"]["rec"]["rows"]}
    assert r["by"]["001535"] == r["before"]["001535"] and ["001535", "pref"] in r["rec"]["keptT"] and r["by"]["001530"]["d1"] == 2.22
    assert f"{F.D1_RESET_KEPT_KO['pref']} — 예전처럼 전일 종가 대비: 1종목 (001535 DI동일우" in r["log"] and "  !! " not in r["log"]
    # 보통주에 사건이 없으면 우선주도 'none'
    ev = events("29")
    ev["splitsKr"]["sdiv"]["dec"] = [x for x in ev["splitsKr"]["sdiv"]["dec"] if x[0] != "001530"]
    r = apply_day(capsys, "29", "28", ev, cur=cur, prv=prv)
    assert ["001535", "none"] in r["rec"]["keptT"] and ["001530", "none"] in r["rec"]["keptT"]


def test_stock_not_published_is_gone_and_quiet(capsys):
    """제안의 종목이 국내 행에 없으면 (그 뒤 단계가 뺐어요) 'gone' — 조용히 ('row' 는 값이 바뀐 행만)."""
    def edit(kr):
        kr[:] = [s for s in kr if s["t"] != "094170"]
    r = apply_day(capsys, "29", "28", events("29"), edit=edit)
    assert ["094170", "gone"] in r["rec"]["keptT"] and "row" not in r["rec"]["keptWhy"] and "  !! " not in r["log"]
    assert r["rec"]["n"] == 9 and f"{F.D1_RESET_KEPT_KO['gone']} — 예전처럼 전일 종가 대비: 1종목 (094170" in r["log"]


def test_small_bonus_record_date_past_the_holiday_table_is_loud(capsys):
    """작은 무상증자의 신주배정기준일 (002240: 2027-01-01) 이 휴장일 표 끝 뒤면 권리락 날을 알 수 없어요 — 예전 그대로 · 크게 ('hol')."""
    short = {"KR": HOL["KR"], "US": HOL["US"], "start": HOL.get("start"), "end": dt.date(2026, 12, 31)}
    r = apply_day(capsys, "29", "28", events("29"), hol=short)
    assert r["by"]["002240"]["d1"] == -11.63 and ["002240", "hol"] in r["rec"]["keptT"] and r["rec"]["miss"] == []
    assert "  !! " in r["log"] and F.D1_RESET_KEPT_KO["hol"] in r["log"]
    assert all(r["by"][c]["d1"] == DEC29[c][4] for c in SDIV9)
    k = F.kr_d1_reset_known(events("29"), D["29"], short)
    assert k["hol"] == {"002240", "348210"} and "024850" not in k["hol"]          # 표 안의 기준일 (2026-12-18) 은 그대로 셀 수 있어요
    assert F.kr_d1_reset_known(events("29"), D["29"], HOL)["hol"] == set()


def test_publish_puts_back_rows_without_a_record(capsys, monkeypatch):
    """d1_reset_publish: 실은 종목 중 발행하는 행과 맞지 않아 기록에서 빠진 종목은, d1 이 아직 기준가 대비 값이면 예전 값으로 되돌려요 (기록 없이 기준가
    대비 d1 이 나가지 않게 · 크게) · d1_reset_final 이 멈추면 실은 종목을 모두 되돌려요 (크게)."""
    r = apply_day(capsys, "29", "28", events("29"))
    stocks = copy.deepcopy(r["kr"])
    out = F.d1_reset_publish(stocks, r["rec"], r["undo"], None, D["29"])
    assert out["n"] == 10 and "dropped" not in out and stocks == r["kr"] and capsys.readouterr().out == ""
    by = {s["t"]: s for s in stocks}
    by["094170"]["price"] = 18000.0           # 그 뒤 단계가 가격을 바꿈 (d1 은 기준가 대비 그대로) → 되돌려요
    by["200780"]["d1"] = 5.0                  # 그 뒤 단계가 d1 을 다시 씀 → 그 값 그대로
    out = F.d1_reset_publish(stocks, r["rec"], r["undo"], None, D["29"])
    log = capsys.readouterr().out
    assert out["dropped"] == 2 and out["droppedT"] == ["094170", "200780"] and out["n"] == 8
    assert by["094170"]["d1"] == -7.29 and by["094170"] == {**r["before"]["094170"], "price": 18000.0} and by["200780"]["d1"] == 5.0
    assert "  !! d1Reset: 이 실행이 기준가 대비로 실은 2종목이" in log and "그중 d1 이 아직 기준가 대비 값인 1종목은 예전 값으로 되돌렸어요" in log
    # 기록을 만들다 멈추면 모두 되돌려요
    stocks = copy.deepcopy(r["kr"])

    def boom(*a, **k):
        raise KeyError("x")
    monkeypatch.setattr(F, "d1_reset_final", boom)
    out = F.d1_reset_publish(stocks, r["rec"], r["undo"], None, D["29"])
    assert out["rows"] == [] and out["err"].startswith("KeyError") and {s["t"]: s for s in stocks} == r["before"]
    assert "  !! d1Reset 기록을 만들다 멈췄어요" in capsys.readouterr().out
    monkeypatch.undo()
    # 같은 기준일 다시 발행: 지난 발행본의 줄을 이어 실은 수를 남겨요
    doc, _rec = _pub(capsys)
    out = F.d1_reset_publish(doc["stocks"], None, {}, doc, D["29"])
    assert out["carried"] == 10 and "· d1Reset: 같은 기준일 지난 발행본의 줄 10개를 이어 실었어요" in capsys.readouterr().out


def test_publish_cleanup_error_puts_everything_back(capsys, monkeypatch):
    """d1_reset_publish 의 뒷정리 (빠진 종목 되돌리기 · 로그) 가 멈춰도 main 이 멈추지 않고, 실은 종목을 모두 예전 값으로 되돌려요 (크게 · 리뷰 2차 3)."""
    r = apply_day(capsys, "29", "28", events("29"))
    stocks = copy.deepcopy(r["kr"])
    {s["t"]: s for s in stocks}["094170"]["price"] = 18000.0     # 빠지는 종목 하나 → 되돌리기 길로 들어가요
    real = F.d1_reset_undo
    calls = []

    def flaky(kr, undo):
        calls.append(len(undo or {}))
        if len(calls) == 1:
            raise ValueError("y")          # 뒷정리의 첫 되돌리기에서 멈춤
        return real(kr, undo)
    monkeypatch.setattr(F, "d1_reset_undo", flaky)
    out = F.d1_reset_publish(stocks, r["rec"], r["undo"], None, D["29"])
    log = capsys.readouterr().out
    assert out["rows"] == [] and out["err"].startswith("ValueError") and calls == [1, len(r["undo"])]
    by = {s["t"]: s for s in stocks}
    assert {t: by[t] for t in r["before"] if t != "094170"} == {t: v for t, v in r["before"].items() if t != "094170"}
    assert by["094170"] == {**r["before"]["094170"], "price": 18000.0}
    assert "  !! d1Reset 뒷정리가 멈췄어요" in log


def test_wiring_and_record_text():
    src = inspect.getsource(F.fetch_korea)
    i, j = src.index("kr_d1_split(listing, sessions, ok_prev"), src.index("kr_d1_reset_plan(listing, sessions, ok_prev")
    assert i < j and 'meta["_d1Reset"] = d1_reset' in src and "kr_d1_reset_step" not in src
    assert "d1_map, d1_why, d1_reset = " not in src                      # 제안은 d1 을 바꾸지 않아요
    m = inspect.getsource(F.main)
    a, b, c = (m.index("log(kr_sdiv_explained_line(sp_fields, prev))"), m.index('d1_reset, d1_undo = kr_d1_reset_main(kr, kmeta.get("_d1Reset"), sp_fields'),
               m.index("stocks = kr + us + bonds + funds"))
    assert m.index("sp_fields = kr_splits_step(") < m.index("kr_hold_add_resets(sp_fields") < a < b < c
    p = m.index("d1r = d1_reset_publish(stocks, d1_reset, d1_undo, prev")
    assert c < m.index("c1w_meta = c1w_step(") < p < m.index('"d1Blank": d1_blank_final(stocks') and 'payload["d1Reset"] = d1r' in m
    assert "d1_reset, d1_undo = kr_d1_reset_main(" in m and "d1_reset_final(" not in m
    assert "d1Reset" in F.UNITS and "d1Reset" in F.UNITS["d1"] and "d1Reset" in F.UNITS["d1Why"]
    assert [p for p, v in V.text_values(F.UNITS) if V.BAD_WORD.search(v)] == []
    assert V.D1_WHY == ("noTrade", "range", "new", "prev")               # 관문의 d1Why 목록은 그대로
    assert "rs = d1_reset_rows(pub)" in inspect.getsource(F.c1w_pub_rows)
    assert F.D1_RESET_KINDS == ("split", "merge", "bonus", "sdiv")
    assert F.GATE_MUST is V.MUST                                           # 관문의 필수 종목 목록 그대로 (복사본이 아니에요)
    assert inspect.signature(F.kr_d1_reset_apply).parameters["must"].default is V.MUST
    assert inspect.signature(F.kr_d1_reset_main).parameters["must"].default is V.MUST
    assert set(F.D1_RESET_LOUD) < set(F.D1_RESET_KEPT_KO) and "none" not in F.D1_RESET_LOUD
