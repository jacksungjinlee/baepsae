# -*- coding: utf-8 -*-
"""2026-12-17: already_published.py 의 미국 기대 날짜는 휴장일 표로 (야후 ^GSPC 는 맞춰 보는 데만).

예전에는 야후 ^GSPC 의 종가가 있는 날만 봐서:
- 12-16 저녁 (12-15 종가 빈 칸): 기대가 12-14 가 되어 발행본 (미국 12-15) 과 같지 않다며 다섯 번 쓸모없는 전체 실행을 했고,
- 새 거래일의 종가가 비면 미국이 하루 늦은 발행본을 '다 들어옴' 으로 보고 필요한 실행을 건너뛸 수 있었어요 (앱은 16:47 부터 '갱신이 멈췄어요').
여기서 보는 것 (네트워크 없음 · 더한 시험만): 표를 fetch_data 와 같은 규칙으로 읽음 · 빈 칸 두 모양 · 발행본이 기대보다 새 날짜 · 이상한 날짜 ·
표를 읽지 못하면 평일 규칙 · 어떤 경우에도 발행본의 미국 날짜가 마지막 끝난 미국 거래일보다 앞이면 건너뛰지 않음 · 한국은 예전 그대로.
"""
import datetime as dt
import os
import random
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import already_published as A          # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
D = dt.date
HOL = A.load_us_holidays()


def kst(y, m, d, hh, mm):
    return dt.datetime(y, m, d, hh, mm, tzinfo=KST)


def sessions(start, end, us=True, skip=()):
    """표의 미국 휴장일 (us) 과 skip 을 뺀 평일."""
    d, out = start, []
    while d <= end:
        if d.weekday() < 5 and not (us and d in HOL["US"]) and d not in skip:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


KR = sessions(D(2026, 11, 1), D(2026, 12, 31), us=False)


def cal(us_last, skip=()):
    """야후 ^GSPC 의 종가가 있는 날 (us_last 까지 · skip 은 빈 칸) · 한국은 두 출처."""
    return {"kr": KR, "us": sessions(D(2026, 11, 1), us_last, skip=skip), "usToday": None, "krSources": 2}


def pub(px, us):
    return {"pxDate": px, "usPxDate": us, "publishedAt": "2026-12-16T06:33:12+09:00"}


# ── 표 ─────────────────────────────────────────────────────────
def test_the_table_is_read_like_the_pipeline_reads_it():
    import fetch_data as F
    hol = F.load_market_holidays()
    assert HOL == {"US": frozenset(hol["US"]), "start": hol["start"], "end": hol["end"]}
    assert os.path.samefile(A.HOLIDAYS, F.MARKET_HOLIDAYS_PATH) and A.HOLIDAYS_MIN_PER_YEAR == F.HOLIDAYS_MIN_PER_YEAR
    assert A.HOLIDAYS_HEAD == F.MARKET_HOLIDAYS_HEAD


@pytest.mark.parametrize("edit, why", [
    (lambda t: t.replace("date,market,name,source", "date,market,name"), "머리줄"),
    (lambda t: t + "2026-12-19,US,Saturday,x\n", "번째 줄이 이상해요"),                   # 주말
    (lambda t: t + "2026-12-25,US,Christmas again,x\n", "번째 줄이 이상해요"),           # 같은 날 두 번
    (lambda t: t + "2026-12-28,JP,Other,x\n", "번째 줄이 이상해요"),                     # 다른 시장
    (lambda t: t + "2026-12-28,US,,x\n", "번째 줄이 이상해요"),                          # 이름 없음
    (lambda t: t + "2026-12-28,US,Odd,x,y\n", "번째 줄이 이상해요"),                     # 칸 5개
    (lambda t: t + "2029-01-01,US,New Year's Day,x\n", "이어서"),                       # 2028 이 빠짐
    (lambda t: "\n".join(x for x in t.splitlines() if not (x.startswith("2027-") and ",US," in x)) + "\n2027-01-01,US,New Year's Day,x\n",
     "이어서"),                                                                         # 반쯤 적은 해
])
def test_a_broken_table_is_not_used_and_says_why(tmp_path, edit, why):
    p = tmp_path / "market_holidays.csv"
    p.write_text(edit(open(A.HOLIDAYS, encoding="utf-8").read()), encoding="utf-8")
    hol, err = A.us_holidays(str(p))
    assert hol is None and why in err, err
    assert A.us_holidays(str(tmp_path / "none.csv"))[0] is None


def test_expected_us_day_from_the_table():
    assert A.expected_us_table(kst(2026, 12, 16, 18, 11), HOL) == D(2026, 12, 15)            # 뉴욕 12-16 04:11 → 12-15
    assert A.expected_us_table(kst(2026, 12, 16, 6, 29), HOL) == D(2026, 12, 14)             # 12-15 16:29 ET: 아직 확정 전
    assert A.expected_us_table(kst(2026, 12, 16, 6, 31), HOL) == D(2026, 12, 15)
    assert A.expected_us_table(kst(2026, 11, 27, 8, 17), HOL) == D(2026, 11, 25)             # 추수감사절 다음 날
    assert A.expected_us_table(kst(2026, 12, 26, 8, 17), HOL) == D(2026, 12, 24)             # 성탄절 다음 날 (토)
    assert A.expected_us_table(kst(2028, 12, 26, 8, 17), HOL) == D(2028, 12, 25)             # 표 밖: 평일 규칙 (휴장일을 몰라요)
    assert A.expected_us_table(kst(2026, 12, 16, 18, 11), None) is None


# ── 12-16 의 두 모양 ─────────────────────────────────────────────
def test_the_12_16_evening_blank_no_longer_starts_a_useless_full_run():
    """12-16 17:50 ~ 22:22 KST 다섯 실행: 야후 12-15 종가 빈 칸 · 발행본 한국 12-15 · 미국 12-15 → 예전엔 '아직이에요' (기대 미국 12-14)."""
    c = cal(D(2026, 12, 15), skip={D(2026, 12, 15)})
    for hh, mm in ((17, 50), (18, 11), (18, 37), (19, 12), (21, 54)):
        skip, why = A.decide(pub("2026-12-15", "2026-12-15"), kst(2026, 12, 16, hh, mm), c, HOL)
        assert skip is True and "이미 다 들어와 있어요: 한국 2026-12-15 · 미국 2026-12-15" in why, why
        assert "야후 ^GSPC 의 마지막 종가는 2026-12-14 — 휴장일 표의 마지막 거래일 2026-12-15 종가가 비었거나 표에 없는 휴장 → 표를 따라요" in why
    # 예전 규칙 (야후 날짜만) 이었다면 실행했어요 — 이 시험이 그 차이를 보여요
    assert A.expected_us(kst(2026, 12, 16, 18, 11), c["us"]) == D(2026, 12, 14)


def test_a_blank_newest_day_is_never_read_as_published():
    """아침 06:40 실행이 새 거래일 (12-15) 종가가 빈 야후를 보고 미국 12-14 로 발행했으면, 뒤의 실행은 건너뛰지 않아요 (예전에는 건너뛰었어요)."""
    c = cal(D(2026, 12, 15), skip={D(2026, 12, 15)})
    for hh, mm in ((6, 43), (8, 17), (10, 53), (13, 37), (14, 47)):
        skip, why = A.decide(pub("2026-12-15", "2026-12-14"), kst(2026, 12, 16, hh, mm), c, HOL)
        assert skip is False and "아직이에요" in why and "기대는 한국 2026-12-15 · 미국 2026-12-15" in why, why
    assert A.expected_us(kst(2026, 12, 16, 8, 17), c["us"]) == D(2026, 12, 14)             # 예전 규칙이면 '다 들어옴' 이었어요


def test_a_published_date_newer_than_the_estimate_is_not_a_reason_to_run():
    """표가 거래일을 휴장일로 적었고 야후도 그날 종가가 비었는데 파이프라인이 그날을 발행한 경우 (기대 12-14 < 발행본 12-15): 다시 돌아도 바뀌지 않아요."""
    odd = dict(HOL, US=HOL["US"] | {D(2026, 12, 15)})
    c = cal(D(2026, 12, 15), skip={D(2026, 12, 15)})
    skip, why = A.decide(pub("2026-12-15", "2026-12-15"), kst(2026, 12, 16, 18, 11), c, odd)
    assert skip is True and "미국 2026-12-15 (기대 2026-12-14 보다 새 날짜 — 다시 돌아도 바뀌지 않아요)" in why, why


def test_yahoo_ahead_of_the_table_raises_the_expectation():
    """표가 거래일을 휴장일로 잘못 적었는데 야후에 그날 종가가 있으면 그날을 기대해요 (더 자주 실행할 뿐)."""
    odd = dict(HOL, US=HOL["US"] | {D(2026, 12, 15)})
    c = cal(D(2026, 12, 15))
    skip, why = A.decide(pub("2026-12-15", "2026-12-14"), kst(2026, 12, 16, 8, 17), c, odd)
    assert skip is False and "기대는 한국 2026-12-15 · 미국 2026-12-15" in why and "표를 확인해 주세요" in why, why
    assert A.decide(pub("2026-12-15", "2026-12-15"), kst(2026, 12, 16, 8, 17), c, odd)[0] is True


def test_a_published_us_date_after_the_last_finished_weekday_runs():
    c = cal(D(2026, 12, 15))
    for usd in ("2026-12-16", "2027-01-04"):
        skip, why = A.decide(pub("2026-12-15", usd), kst(2026, 12, 16, 8, 17), c, HOL)
        assert skip is False and "평일 규칙의 마지막 끝난 날 2026-12-15 보다 뒤예요" in why, why
    for usd in ("20261215", "2026-12-15T00:00", "", None, 20261215):
        assert A.decide(pub("2026-12-15", usd), kst(2026, 12, 16, 8, 17), c, HOL)[0] is False, usd


# ── 표나 야후 달력이 없으면 평일 규칙 ─────────────────────────────────
def test_without_the_table_or_the_yahoo_calendar_the_weekday_rule_never_skips_a_late_day():
    c = cal(D(2026, 11, 30), skip={D(2026, 11, 26)})
    # 추수감사절 다음 날: 표가 있으면 수요일을 기대 (건너뜀) · 표를 읽지 못하거나 야후 달력이 없으면 평일 규칙으로 목요일을 기대 (실행)
    assert A.decide(pub("2026-11-26", "2026-11-25"), kst(2026, 11, 27, 8, 17), c, HOL)[0] is True
    skip, why = A.decide(pub("2026-11-26", "2026-11-25"), kst(2026, 11, 27, 8, 17), c, None)
    assert skip is False and "미국은 평일 규칙 (휴장일 표를 읽지 못함)" in why
    skip, why = A.decide(pub("2026-11-26", "2026-11-25"), kst(2026, 11, 27, 8, 17), {**c, "us": None}, HOL)
    assert skip is False and "미국은 평일 규칙 (휴장일 표로는 2026-11-25 · 야후 ^GSPC 달력이 없어 맞춰 보지 못함)" in why
    # 기본값은 표를 여기서 읽어요 (main 이 넘기지 않아도 같은 판단)
    assert A.decide(pub("2026-11-26", "2026-11-25"), kst(2026, 11, 27, 8, 17), c) == A.decide(pub("2026-11-26", "2026-11-25"),
                                                                                                kst(2026, 11, 27, 8, 17), c, HOL)


def test_korea_is_unchanged():
    c = cal(D(2026, 12, 15))
    assert A.decide(pub("2026-12-14", "2026-12-15"), kst(2026, 12, 16, 8, 17), c, HOL)[0] is False       # 한국이 늦음
    assert A.decide(pub("2026-12-16", "2026-12-15"), kst(2026, 12, 16, 8, 17), c, HOL)[0] is False       # 한국이 기대와 다름 (==)
    skip, why = A.decide(pub("2026-12-15", "2026-12-15"), kst(2026, 12, 16, 8, 17), {**c, "krSources": 1}, HOL)
    assert skip is False and "한 출처" in why


def test_never_skips_while_the_published_us_date_is_older_than_the_last_finished_us_session():
    """요구 (a): 어떤 야후 빈 칸 · 시각에서도, 건너뛰면 발행본의 미국 날짜 ≥ 표의 마지막 끝난 미국 거래일. 그리고 그날이면 (야후가 비어도) 건너뛰어요."""
    rnd = random.Random(17)
    start = kst(2026, 11, 20, 0, 0)
    n_skip = 0
    for i in range(0, 40 * 24 * 4, 7):                                            # 11-20 ~ 12-29 · 105분마다
        now = start + dt.timedelta(minutes=15 * i)
        want = A.expected_us_table(now, HOL)
        kr = A.expected_kr(now, KR)
        yahoo_last = now.astimezone(A.NY).date()
        blank = {d for d in sessions(want - dt.timedelta(days=6), want) if rnd.random() < 0.4}
        c = cal(yahoo_last, skip=blank)
        for usd in {want - dt.timedelta(days=k) for k in range(0, 5)}:
            skip, why = A.decide(pub(kr.isoformat(), usd.isoformat()), now, c, HOL)
            if skip:
                n_skip += 1
                assert usd >= want, (now, usd, want, why)
            else:
                assert usd < want, (now, usd, want, why)                         # 그날이면 야후가 비어도 쓸모없는 실행을 하지 않아요
    assert n_skip > 50


def test_main_says_which_table_it_uses(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "out.txt"))
    now = kst(2026, 12, 16, 18, 11)
    c = cal(D(2026, 12, 15), skip={D(2026, 12, 15)})
    assert A.main(lambda: now, lambda: pub("2026-12-15", "2026-12-15"), lambda: (dict(c), "시험 달력"), lambda s: None) is True
    assert "· 미국 휴장일 표: 2026-01-01 ~ 2027-12-31" in capsys.readouterr().out
    monkeypatch.setattr(A, "HOLIDAYS", str(tmp_path / "none.csv"))
    assert A.main(lambda: now, lambda: pub("2026-12-15", "2026-12-15"), lambda: (dict(c), "시험 달력"), lambda s: None) is True   # 평일 규칙도 12-15
    out = capsys.readouterr().out
    assert "!! 휴장일 표(data/market_holidays.csv)를 읽지 못했어요 (FileNotFoundError" in out and "미국은 평일 규칙 (휴장일 표를 읽지 못함)" in out
    # 추수감사절 다음 날: 표 없이는 목요일을 기대해 실행해요 (건너뛰지 않아요)
    later = kst(2026, 11, 27, 8, 17)
    c2 = cal(D(2026, 11, 30), skip={D(2026, 11, 26)})
    assert A.main(lambda: later, lambda: pub("2026-11-26", "2026-11-25"), lambda: (dict(c2), "시험 달력"), lambda s: None) is False
