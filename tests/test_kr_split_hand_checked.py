# -*- coding: utf-8 -*-
"""사람이 확인한 한국 고정 줄 19건 (2026-12-09 · 새 시험 파일).

공시로 확인하지 못한 분할 (data.json splitsKr.nofile) 중 19건은 DART 가 결정 원문을 주지 않거나 (014 · gone) 자동 판정이 공시를 찾지 못했거나
(nodoc · unread) 감자를 '차등'으로 잘못 읽은 (cr) 사건이에요. 2026-12-08 에 사람이 결정 원문 (OpenDART · DART 웹 뷰어) 과 다음(Daum) 일별 시세
(수정하지 않은 값) · 야후의 분할 기록을 맞춰 봤어요: 모두 주주마다 같은 배율로 주식 수가 바뀐 사건이에요. RUNBOOK 의 정해 둔 절차 그대로
("confirm the filing and add it to KR_SPLIT_OVERRIDES with its evidence" · 근거는 Jack 2026-11-27 답 4: "yes, as long as the filing text is cross-checked against the change in share count and the price jump on the effective date") fetch_data.KR_SPLIT_OVERRIDES 와
KR_SPLIT_OVERRIDE_EVIDENCE 에 넣었어요. 이 파일이 보는 것:
- 19줄 모두 표에 있고, 근거의 접수번호가 손으로 확인한 표의 그 번호예요 (근거 글에도 적혀 있어요).
- 근거의 시세 숫자가 시드 data/kr_splits_seed.csv 의 그 줄과 같고, 실을 때마다 보는 세 확인 (kr_split_override_checks) 과 관문의 영수증
  확인 (validate_data.kr_split_receipt_ok) 을 지나요.
- 빼 둔 셋 (한화 인적분할 · 엔케이젠바이오텍코리아 회생 감자 · 에브리봇 이전상장) 은 표에 없고 nofile 에 그대로 남아요.
- 한 실행이 19줄을 싣고 nofile 에서 빼요 · 다음 실행은 그 줄을 그대로 이어요 (배율을 바꾸지 않아요).
"""
import datetime as dt
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import test_kr_splits as K  # noqa: E402

TODAY = dt.date(2026, 12, 9)
# (코드, 날짜): (배율, 결정의 접수번호, 이름, 12-08 발행본 nofile 의 까닭) — 2026-12-08 손으로 확인한 보고서의 표 그대로
HAND = {
    ("260970", "2021-02-01"): (10.0, "20201229600485", "에스앤디", "nodoc"),
    ("020560", "2021-01-15"): (1 / 3, "20201103000245", "아시아나항공", "cr"),
    ("353810", "2021-01-07"): (5.0, "20201029900525", "이지바이오", "gone"),
    ("284740", "2019-05-07"): (5.0, "20190402800119", "쿠쿠홈시스", "gone"),
    ("017810", "2019-05-07"): (10.0, "20190402801024", "풀무원", "gone"),
    ("066410", "2019-01-10"): (0.2, "20181012000643", "버킷스튜디오", "cr"),
    ("215200", "2018-08-29"): (5.0, "20180822900132", "메가스터디교육", "gone"),
    ("118990", "2018-08-22"): (5.0, "20180809900559", "모트렉스", "gone"),
    ("011040", "2018-05-15"): (2.0, "20180221900260", "경동제약", "gone"),
    ("081660", "2018-05-09"): (5.0, "20180322800717", "미스토홀딩스", "gone"),
    ("204320", "2018-05-08"): (5.0, "20180322800759", "HL만도", "gone"),
    ("104700", "2018-05-04"): (5.0, "20180321800344", "한국철강", "gone"),
    ("001940", "2018-05-04"): (5.0, "20180321800347", "KISCO홀딩스", "gone"),
    ("003850", "2018-04-30"): (5.0, "20180320800738", "보령", "gone"),
    ("234080", "2018-04-25"): (2.0, "20180319800613", "JW생명과학", "gone"),
    ("042700", "2017-05-11"): (2.5, "20170316800775", "한미반도체", "gone"),
    ("024840", "2017-01-11"): (0.2, "20161017000313", "KBI메탈", "unread"),
    ("011200", "2016-05-09"): (1 / 7, "20160303000666", "HMM", "cr"),
    ("018880", "2016-02-16"): (5.0, "20151116800463", "한온시스템", "gone"),
}
# 빼 둔 셋 (12-08 발행본 nofile 의 줄 그대로): 주주의 주식 수가 같은 배율로 바뀐 사건이 아니에요
LEFT_OUT = [["000880", "2026-08-25", 0.75, "unread"], ["182400", "2025-07-22", 5 / 6, "cr", "2025-07-23"], ["270660", "2021-07-28", 7 / 6, "nodoc"]]


def same(a, b):
    return abs(a - b) <= 1e-12 * max(1.0, abs(b))


def test_the_19_rows_are_in_the_table_with_the_receipt_numbers_checked_by_hand():
    assert len(HAND) == 19
    for (t, d), (r, rc, name, _why) in HAND.items():
        fr, note = F.KR_SPLIT_OVERRIDES[(t, d)]
        ev = F.KR_SPLIT_OVERRIDE_EVIDENCE[(t, d)]
        assert same(fr, r) and same(ev["r"], r), (t, d)
        assert ev["rc"] == rc and rc in note and note.startswith(name), (t, d)       # 근거 글에도 그 접수번호 · 그 회사
        assert ev["doc"] == "copy" and ev["dl"] == d, (t, d)
        assert len(rc) == 14 and rc.isdigit() and dt.date(int(rc[:4]), int(rc[4:6]), int(rc[6:8])) < dt.date.fromisoformat(d), (t, d)  # 사건 전의 공시
        assert (t, d) not in F.SPLIT_OVERRIDES and F.kr_split_code(t)
    # 2026-11 의 네 줄은 그대로 · 표에는 23줄 (배율이 없는 줄 없음)
    assert set(F.KR_SPLIT_OVERRIDES) == set(HAND) | {("005930", "2018-05-04"), ("005935", "2018-05-04"), ("035420", "2018-10-12"), ("035720", "2021-04-15")}
    assert set(F.KR_SPLIT_OVERRIDE_EVIDENCE) == set(F.KR_SPLIT_OVERRIDES)


def test_the_evidence_is_the_seeds_market_line_and_passes_the_three_checks_and_the_gates_receipt_check():
    seed = {(x["t"], x["d"]): x for x in F.load_kr_split_seed()}
    for (t, d), (r, rc, _name, _why) in HAND.items():
        ev = F.KR_SPLIT_OVERRIDE_EVIDENCE[(t, d)]
        x = seed[(t, d)]
        assert (ev["close"], ev["base"], ev["sa"], ev["sb"]) == (x["close"], x["base"], x["sa"], x["sb"]) and same(x["r"], r), (t, d)
        chk, bad = F.kr_split_override_checks(t, d, r)
        assert bad is None and chk["dl"] == d and chk["rule"] == ("split" if r > 1 else "auction") and chk["doc"] == "copy" and chk["rc"] == rc, (t, d, bad)
        rec = [t, d, r, "fixed", "KR_SPLIT_OVERRIDES", "fixed", chk]
        assert F.kr_split_rc_pass(rec) and V.kr_split_receipt_ok(rec), (t, d)
        assert V.simple_ratio(r) and V.SPLIT_R[0] <= r <= V.SPLIT_R[1]                 # 관문 '주식 분할 목록' 이 받는 배율
        # 다른 배율이면 지나지 못해요 (근거의 r 이 원문의 배율)
        assert F.kr_split_override_checks(t, d, r * 2)[0] is None


def test_the_three_left_out_events_are_not_in_any_table():
    for x in LEFT_OUT:
        k = (x[0], x[1])
        assert k not in F.KR_SPLIT_OVERRIDES and k not in F.KR_SPLIT_OVERRIDE_EVIDENCE and k not in F.SPLIT_OVERRIDES, k
        assert not any(t == x[0] for t, _d in F.KR_SPLIT_OVERRIDES), k


def test_one_run_publishes_the_19_rows_and_takes_them_out_of_nofile_and_the_three_stay(monkeypatch):
    log = K.Log(monkeypatch)
    nofile = LEFT_OUT + [[t, d, r, why] for (t, d), (r, _rc, _n, why) in HAND.items()]
    prev = {"splits": [], "splitsKr": {"v": 2, "rows": [], "nofile": nofile}}
    codes = sorted({x[0] for x in nofile})
    rows, info = F.kr_splits_fields(prev, K.kr_rows(*codes), [], None, TODAY, seed=[])
    want = sorted([t, d, r] for (t, d), (r, _rc, _n, _w) in HAND.items())
    assert rows == want and info["new"] == want, rows
    assert info["nofile"] == sorted(LEFT_OUT, key=lambda x: (x[1], x[0]), reverse=True) and info["nofileN"] == 3, info["nofile"]
    got = {(x[0], x[1]): x for x in info["rows"]}
    for (t, d), (r, rc, _n, _w) in HAND.items():
        x = got[(t, d)]
        assert x[3:6] == ["fixed", "KR_SPLIT_OVERRIDES", "fixed"] and x[6]["rc"] == rc and x[6]["doc"] == "copy" and V.kr_split_receipt_ok(x), x
    assert sorted(info["fixed"]) == sorted([t, d, v[0]] for (t, d), v in F.KR_SPLIT_OVERRIDES.items())
    assert V.kr_split_new_bad({"splitsKr": info}) == [] and info["_rc"] == []
    # #223 의 보유 종목 빼기 목록: 줄이 된 19 사건도 nofile 에 남은 셋도 그 목록에 없어요 (앱이 줄로 바꿔 세거나 nofile 로 빼요)
    assert isinstance(info.get("hold"), list) and not any(x[0] in codes for x in info["hold"]), info.get("hold")
    assert not log.has("세 확인을 지나지 못해요") and not log.has("실은 줄을 그대로 둬요")
    # 다음 실행: 지난 발행본의 줄을 그대로 이어요 (새 줄 없음 · 배율 그대로 · 빼 둔 셋은 그대로 nofile)
    prev2 = {"splits": rows, "splitsKr": {**info, "rows": info["rows"]}}
    rows2, info2 = F.kr_splits_fields(prev2, K.kr_rows(*codes), [], None, TODAY + dt.timedelta(days=1), seed=[])
    assert rows2 == rows and info2["new"] == [] and info2["nofile"] == info["nofile"]


def test_a_stock_missing_from_todays_list_gets_no_new_row_until_it_is_back(monkeypatch):
    """오늘 목록에 없는 종목에는 새 줄을 싣지 않아요 (관문 '새 줄은 오늘 목록의 종목' · 고정 표의 예전 규칙 그대로). 다시 목록에 들면 그날 줄이 실려요."""
    K.Log(monkeypatch)
    t, d = "011200", "2016-05-09"
    prev = {"splits": [], "splitsKr": {"v": 2, "rows": [], "nofile": [[t, d, 1 / 7, "cr"]]}}
    rows, info = F.kr_splits_fields(prev, K.kr_rows("005380"), [], None, TODAY, seed=[])
    assert rows == [] and info["new"] == []
    # 그날은 nofile 에도 없어요 (고정 표의 사건은 목록에 남기지 않아요 · 리뷰 #227 NIT 5): 오늘 목록에 없는 종목은 2.0 이 이미 데이터 없는
    # 종목으로 빼고 계산하니 줄 없이 옛 주식 수로 세는 일은 없어요. 다시 목록에 들면 아래처럼 그날 줄이 실려요.
    assert info["nofile"] == []
    rows, info = F.kr_splits_fields(prev, K.kr_rows(t), [], None, TODAY, seed=[])
    assert rows == [[t, d, 1 / 7]] and info["nofile"] == []
