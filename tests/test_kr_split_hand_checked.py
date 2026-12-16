# -*- coding: utf-8 -*-
"""사람이 확인한 한국 고정 줄 40건 (2026-12-09 · 새 시험 파일 · 같은 날 둘째 묶음 6건 · 셋째 묶음 4건 · 2026-12-13 넷째 묶음 4건 · 2026-12-14 다섯째 묶음 3건 · 여섯째 묶음 1건 · 일곱째 묶음 3건을 더함).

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
둘째 묶음 (2026-12-09): 12-09 발행본 (pxDate 12-08) 의 nofile 에 남은 줄 중 첫 묶음에 들지 않았던 8건을 같은 방법으로 봤어요. 6건 (오가닉티코스메틱
900300 의 50:1 · 10:1 주식병합 · 차AI헬스케어 025620 의 20:1 무상감자 · 한국무브넥스 010100 5:1 · 화승코퍼레이션 013520 10:1 · 엠에스씨 009780 10:1
액면분할) 은 주주마다 같은 배율이라 HAND 에 더했고, 둘 (상상인증권 001290 강제 유상소각 · 엘앤케이바이오 156100 코넥스 → 코스닥 이전상장 공모) 은
LEFT_OUT 에 더했어요 (위 네 가지를 그대로 봐요 · HAND 는 표의 줄을 정확히 고정해요).
셋째 묶음 (2026-12-09): 둘째 묶음의 시험 실행 (dry run 48185395292 · DART 켬) 이 nofile 에 새로 넣은 4건 (12-09 발행본에서는 DART 확인을 기다리던
사건 · splitsKr.hold 'wait') 을 같은 방법으로 봤어요. 4건 모두 (까뮤이앤씨 013700 10:1 · 한국가구 004590 2:1 · 셀루메드 049180 5:1 액면분할 ·
오성첨단소재 052420 7:1 무상감자 — 감자완료의 대주주 · 소액주주 비율이 같고 같은 날의 회사분할은 단순물적분할) 주주마다 같은 배율이라 HAND 에
더했고, 빼 둔 것은 없어요 (LEFT_OUT 그대로). 그 시험 실행의 까닭 (gone 셋 · cr 하나) 을 HAND 의 넷째 칸에 적어요.
넷째 묶음 (2026-12-13 · Jack 2026-12-13 "keep confirming them from the filings under the 11-27 procedure"): 12-11 과 12-12 발행본의 DART 켠
실행이 nofile 에 새로 넣은 5건 (그 전에는 splitsKr.hold 'wait') 을 같은 방법으로 봤어요. 4건 (중앙에너비스 000440 5:1 · 와이어블 065530
10:1 · 보락 002760 5:1 액면분할 · 페이퍼코리아 001020 10:1 무상감자 — 최대주주도 ×0.1) 은 주주마다 같은 배율이라 HAND 에 더했어요
(LEFT_OUT 그대로). 12-12 발행본 nofile 의 까닭 (gone 셋 · cr 하나) 을 HAND 의 넷째 칸에 적어요. 다섯째 나노 187790 2018-03-06 (5:1 주식병합과
1주당 1주 무상증자를 같은 날 상장 · 주주마다 ×2/5) 도 주주마다 같은 배율이지만, 한 줄이면 2.0 의 줄이 일어난 일과 달라 (2.5주가 1주로
합쳐졌다고 써요) 문구를 Jack 에게 묻는 동안 표에 넣지 않았어요 (2026-12-14 · nofile 에 남아요 · HAND 에도 LEFT_OUT 에도 없어요).
다섯째 묶음 (2026-12-14 · Jack 2026-12-13 "old splits by hand: yes"): 12-14 시험 실행이 새로 판정한 3건 (이 실행이 새로 판정 3건 · 다음 발행본의
nofile 에 들어갈 사건 · 그 전에는 splitsKr.hold 'wait') 을 같은 방법으로 봤어요. 3건 모두 (서울식품공업 004410 25:1 · 대창솔루션 096350 5:1
액면분할 · 네오이뮨텍 950220 5:1 주식병합 — 코스닥에 상장한 증권예탁증권 KDR 도 같은 5:1) 주주마다 같은 배율이고 같은 날 다른 결정이 섞이지
않아 HAND 에 더했어요 (LEFT_OUT 그대로). 그 시험 실행의 까닭 (gone 둘 · unread 하나) 을 HAND 의 넷째 칸에 적어요.
여섯째 묶음 (2026-12-14 · 같은 근거): 같은 시험 실행 (49152438277) 이 새로 판정한 1건 (이 실행이 새로 판정 1건: 경남스틸 039240 2018-05-02 5:1
액면분할 · 그 전에는 splitsKr.hold 'wait') 을 같은 방법으로 봤어요. 주주마다 같은 배율이고 같은 날 다른 결정이 섞이지 않아 HAND 에 더했어요
(LEFT_OUT 그대로 · 2022-01-25 의 주식 수 변화는 전환사채 전환이라 기존 주주의 주식 수와 상관없어요). 그 시험 실행의 까닭 (gone) 을 HAND 의 넷째 칸에 적어요.
일곱째 묶음 (2026-12-14 · 같은 근거): 12-14 시험 실행 (49164534390) 이 새로 판정한 3건 (이 실행이 새로 판정 3건 · 그 전에는 splitsKr.hold 'wait')
을 같은 방법으로 봤어요. 3건 모두 (흥국에프엔비 189980 5:1 액면분할 · 헝셩그룹 900270 의 10:1 · 5:1 주식병합 — 홍콩 법인의 무액면 보통주 상장이라
DR 배율은 상관없고, 두 병합은 따로 결정 · 승인 · 상장한 두 사건) 주주마다 같은 배율이고 같은 날 다른 결정이 섞이지 않아 HAND 에 더했어요
(LEFT_OUT 그대로). 그 시험 실행의 까닭 (gone 하나 · unread 둘: 1주당 가액 칸이 원화로 바꾼 1주당 자본금이라 비가 깨끗하지 않음) 을 HAND 의 넷째 칸에 적어요.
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
# (코드, 날짜): (배율, 결정의 접수번호, 이름, 12-08 발행본 nofile 의 까닭) — 2026-12-08 손으로 확인한 보고서의 표 그대로 · 둘째 묶음은 12-09
# 발행본 nofile 의 까닭과 2026-12-09 에 확인한 보고서의 표 (접수번호는 정정 후 값을 담은 마지막 결정) · 셋째 묶음은 시험 실행 48185395292 의 nofile
# 까닭과 2026-12-09 에 확인한 보고서의 표 (접수번호는 같은 규칙) · 넷째 묶음은 12-12 발행본 (pxDate 12-11) nofile 의 까닭과 2026-12-13 에 확인한
# 보고서의 표 (접수번호는 같은 규칙) · 다섯째 묶음은 12-14 시험 실행이 새로 판정한 까닭과 2026-12-14 에 확인한 보고서의 표 (접수번호는 같은 규칙 ·
# 950220 은 상장예정일을 담은 주식병합결정의 마지막 정정) · 여섯째 묶음은 같은 시험 실행 (49152438277) 이 새로 판정한 까닭과 2026-12-14 에 확인한
# 보고서의 표 (접수번호는 같은 규칙) · 일곱째 묶음은 시험 실행 49164534390 이 새로 판정한 까닭과 2026-12-14 에 확인한 보고서의 표 (접수번호는 같은 규칙)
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
    # 둘째 묶음 (2026-12-09)
    ("900300", "2026-06-24"): (0.02, "20260423900849", "오가닉티코스메틱", "unread"),
    ("900300", "2024-12-04"): (0.1, "20241004900184", "오가닉티코스메틱", "unread"),
    ("025620", "2022-12-19"): (0.05, "20221011000378", "차AI헬스케어", "nodoc"),
    ("010100", "2018-05-04"): (5.0, "20180418800210", "한국무브넥스", "gone"),
    ("013520", "2017-05-18"): (10.0, "20170308801132", "화승코퍼레이션", "gone"),
    ("009780", "2016-05-18"): (10.0, "20160215900387", "엠에스씨", "gone"),
    # 셋째 묶음 (2026-12-09)
    ("013700", "2018-05-08"): (10.0, "20180409800542", "까뮤이앤씨", "gone"),
    ("004590", "2018-04-27"): (2.0, "20180402901734", "한국가구", "gone"),
    ("052420", "2018-02-27"): (1 / 7, "20180109000279", "오성첨단소재", "cr"),
    ("049180", "2016-03-04"): (5.0, "20151214900653", "셀루메드", "gone"),
    # 넷째 묶음 (2026-12-13)
    ("000440", "2018-12-06"): (5.0, "20181030900833", "중앙에너비스", "gone"),
    ("065530", "2018-05-08"): (10.0, "20180330902101", "와이어블", "gone"),
    ("001020", "2017-09-27"): (0.1, "20170705000398", "페이퍼코리아", "cr"),
    ("002760", "2017-05-11"): (5.0, "20170410800252", "보락", "gone"),
    # 다섯째 묶음 (2026-12-14)
    ("004410", "2017-10-25"): (25.0, "20170728800103", "서울식품공업", "gone"),
    ("096350", "2018-08-24"): (5.0, "20180731900652", "대창솔루션", "gone"),
    ("950220", "2026-06-10"): (0.2, "20260423900624", "네오이뮨텍", "unread"),
    # 여섯째 묶음 (2026-12-14)
    ("039240", "2018-05-02"): (5.0, "20180329900104", "경남스틸", "gone"),
    # 일곱째 묶음 (2026-12-14)
    ("189980", "2019-10-18"): (5.0, "20190916900248", "흥국에프엔비", "gone"),
    ("900270", "2026-03-20"): (0.1, "20260123900339", "헝셩그룹", "unread"),
    ("900270", "2026-08-25"): (0.2, "20260824900226", "헝셩그룹", "unread"),
}
# 빼 둔 셋 (12-08 발행본 nofile 의 줄 그대로): 주주의 주식 수가 같은 배율로 바뀐 사건이 아니에요 · 둘째 묶음의 둘 (12-09 발행본 nofile 의 줄 그대로:
# 001290 강제 유상소각 — 주주의 주식 수 ×0.788492 과 1주당 2,300원 · 156100 코넥스 → 코스닥 이전상장 공모 — 주주의 주식 수는 그대로)
# 2026-12-13 (Jack 답 · 12-10 질문 14 "엘앤케이바이오 yes, after your check"): 156100 은 그 뒤의 주식 수 사건을 DART 로 확인한 뒤 SPLIT_OVERRIDES 의
# None 줄로 nofile 에서 빼요 (CLEARED) — 빼 둔 것은 넷
LEFT_OUT = [["000880", "2026-08-25", 0.75, "unread"], ["182400", "2025-07-22", 5 / 6, "cr", "2025-07-23"], ["270660", "2021-07-28", 7 / 6, "nodoc"],
            ["001290", "2018-02-20", 0.8, "unread"]]
CLEARED = [["156100", "2016-11-30", 1.125, "nodoc"]]


def same(a, b):
    return abs(a - b) <= 1e-12 * max(1.0, abs(b))


def test_the_hand_checked_rows_are_in_the_table_with_the_receipt_numbers_checked_by_hand():
    assert len(HAND) == 40           # 첫 묶음 19 + 둘째 묶음 6 + 셋째 묶음 4 (2026-12-09) + 넷째 묶음 4 (2026-12-13) + 다섯째 묶음 3 · 여섯째 묶음 1 · 일곱째 묶음 3 (2026-12-14)
    for (t, d), (r, rc, name, _why) in HAND.items():
        fr, note = F.KR_SPLIT_OVERRIDES[(t, d)]
        ev = F.KR_SPLIT_OVERRIDE_EVIDENCE[(t, d)]
        assert same(fr, r) and same(ev["r"], r), (t, d)
        assert ev["rc"] == rc and rc in note and note.startswith(name), (t, d)       # 근거 글에도 그 접수번호 · 그 회사
        assert ev["doc"] == "copy" and ev["dl"] == d, (t, d)
        assert len(rc) == 14 and rc.isdigit() and dt.date(int(rc[:4]), int(rc[4:6]), int(rc[6:8])) < dt.date.fromisoformat(d), (t, d)  # 사건 전의 공시
        assert (t, d) not in F.SPLIT_OVERRIDES and F.kr_split_code(t)
    # 2026-11 의 네 줄은 그대로 · 표에는 44줄 (배율이 없는 줄 없음)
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


def test_a_wrong_ratio_in_the_evidence_itself_fails_the_market_check(monkeypatch):
    # 위 시험의 두 배 배율은 근거의 r 과 달라 'ratio' 에서 먼저 막혀요 (#233 리뷰 N1). 근거의 r 까지 두 배 · 절반으로 바꿔도 시세 확인
    # (주식 수 배율 'shr') 이 그 줄을 막는지 봐요: 손으로 적은 배율이 틀리면 근거의 시세 숫자가 받아 주지 않아요.
    for (t, d), (r, _rc, _name, _why) in HAND.items():
        ev = F.KR_SPLIT_OVERRIDE_EVIDENCE[(t, d)]
        for m in (2.0, 0.5):
            monkeypatch.setitem(F.KR_SPLIT_OVERRIDE_EVIDENCE, (t, d), {**ev, "r": r * m})
            chk, bad = F.kr_split_override_checks(t, d, r * m)
            assert chk is None and bad == "shr", (t, d, m, bad)
        monkeypatch.setitem(F.KR_SPLIT_OVERRIDE_EVIDENCE, (t, d), ev)


def test_the_left_out_events_are_not_in_any_table():
    for x in LEFT_OUT:
        k = (x[0], x[1])
        assert k not in F.KR_SPLIT_OVERRIDES and k not in F.KR_SPLIT_OVERRIDE_EVIDENCE and k not in F.SPLIT_OVERRIDES, k
        assert not any(t == x[0] for t, _d in F.KR_SPLIT_OVERRIDES), k


def test_one_run_publishes_the_hand_checked_rows_and_takes_them_out_of_nofile_and_the_left_out_stay(monkeypatch):
    log = K.Log(monkeypatch)
    nofile = LEFT_OUT + CLEARED + [[t, d, r, why] for (t, d), (r, _rc, _n, why) in HAND.items()]
    prev = {"splits": [], "splitsKr": {"v": 2, "rows": [], "nofile": nofile}}
    codes = sorted({x[0] for x in nofile})
    rows, info = F.kr_splits_fields(prev, K.kr_rows(*codes), [], None, TODAY, seed=[])
    want = sorted([t, d, r] for (t, d), (r, _rc, _n, _w) in HAND.items())
    assert rows == want and info["new"] == want, rows
    # 2026-12-13: 빼 둔 넷만 남아요 (156100 은 SPLIT_OVERRIDES 의 None 줄이 빼요 · 줄은 싣지 않아요)
    assert info["nofile"] == sorted(LEFT_OUT, key=lambda x: (x[1], x[0]), reverse=True) and info["nofileN"] == len(LEFT_OUT) == 4, info["nofile"]
    got = {(x[0], x[1]): x for x in info["rows"]}
    for (t, d), (r, rc, _n, _w) in HAND.items():
        x = got[(t, d)]
        assert x[3:6] == ["fixed", "KR_SPLIT_OVERRIDES", "fixed"] and x[6]["rc"] == rc and x[6]["doc"] == "copy" and V.kr_split_receipt_ok(x), x
    assert sorted(info["fixed"]) == sorted([t, d, v[0]] for (t, d), v in F.KR_SPLIT_OVERRIDES.items())
    assert V.kr_split_new_bad({"splitsKr": info}) == [] and info["_rc"] == []
    # #223 의 보유 종목 빼기 목록: 줄이 된 사건도 nofile 에 남은 사건도 그 목록에 없어요 (앱이 줄로 바꿔 세거나 nofile 로 빼요)
    assert isinstance(info.get("hold"), list) and not any(x[0] in codes for x in info["hold"]), info.get("hold")
    assert not log.has("세 확인을 지나지 못해요") and not log.has("실은 줄을 그대로 둬요")
    # 다음 실행: 지난 발행본의 줄을 그대로 이어요 (새 줄 없음 · 배율 그대로 · 빼 둔 사건은 그대로 nofile)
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
