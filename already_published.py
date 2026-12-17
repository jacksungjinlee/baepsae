# -*- coding: utf-8 -*-
"""정해진 시각 실행(schedule)의 첫 단계: 아침 데이터가 이미 다 들어와 있는지, 미국 종가 확정 전인지 보고 실행을 정해요 (v17.5.3).

왜: GitHub 의 정해진 시각 실행은 10월 내내 2시간 15분 ~ 5시간 30분 늦게 시작했어요 (06:30 예정 → 08:44 ~ 12:00 시작).
그래서 같은 매일 실행을 새벽부터 여러 번 걸어 두고:
- 미국 장이 열린 날, 종가 확정(뉴욕 16:30 = 겨울 06:30 · 여름 05:30 KST) 전에 시작한 실행은 확정 + 3분까지 기다렸다가 실행해요
  (최대 MAX_WAIT). 미국 휴장일에는 기다리지 않아요.
- 데이터가 이미 다 들어와 있으면 DART·캐시·데이터 수집 전에 끝나요.
수동 실행(workflow_dispatch)은 이 단계를 쓰지 않아요 (사람이 일부러 누른 실행이에요). 바깥 타이머(cron-job.org, timer=true)
실행은 정해진 시각 실행과 똑같이 이 단계를 거쳐요 (v17.5.5).

'다 들어와 있음' = 발행본(data 브랜치, v17.6)의 data.json 이
  pxDate   == 한국 거래일 달력에서 오늘(KST) 전의 마지막 거래일 (그날 종가 최종본은 전날 저녁에 나와요), 그리고
  usPxDate ≥ 종가가 확정된(뉴욕 16:30 이 지난) 마지막 미국 거래일 (그리고 평일 규칙의 그날보다 뒤가 아님).
한국 달력은 발행 관문과 같은 출처예요: 네이버 KOSPI 일봉 + 야후 ^KS11 일봉. 그래서 한국 휴장일에는 그 전 거래일을 기대해요.
미국 (2026-12-17): 휴장일 표 (data/market_holidays.csv · fetch_data 가 nextPub 과 S&P 500 종가 빈 칸 판단에 쓰는 표) 가 기대 날짜를 정하고,
야후 ^GSPC 일봉 (종가가 있는 날) 은 맞춰 보는 데만 써요 — 야후가 표보다 늦은 날에 종가가 있으면 그날을 기대해요 (더 자주 실행할 뿐 덜 하지 않아요).
예전에는 야후 ^GSPC 의 종가가 있는 날만 봐서, 마지막 거래일 종가가 비면 (12-16 저녁 다섯 번) 기대가 하루 앞으로 가 쓸모없는 전체 실행을 했고,
새 거래일의 종가가 비면 미국이 하루 늦은 발행본을 '다 들어옴' 으로 보고 건너뛸 수 있었어요. 발행본의 미국 날짜가 기대보다 새 날짜면 (표나 야후가
하루 늦게 본 것) 다시 돌아도 바뀌지 않으니 다 들어온 것으로 봐요.
달력을 받지 못하면 평일 규칙으로 판단해요 (크게 남겨요): 휴장일이면 같은 데이터를 다시 발행할 수 있지만 건너뛰지는 않아요. 미국은 휴장일 표를
읽지 못하거나 야후 ^GSPC 달력을 받지 못해 표를 맞춰 볼 수 없을 때 평일 규칙이에요 (두 출처가 있어야 건너뛰어요 · 한국과 같은 생각).
어떤 경우에도 읽을 수 없거나 이상하면 '실행'이에요 — 조용히 건너뛰지 않아요. 표준 라이브러리만 써요 (설치 전에 돌아요).

2026-11-21 (#161 · Jack: "Later runs update that day's data when more closes are confirmed."): 날짜가 다 들어와 있어도, 발행본이 2차 출처 날
(pxSrc.px daum+yahoo) 이고 확인 못 한 국내 종가가 남아 있으면 (마지막 확인 종가로 실었거나 · 빠졌거나 — open_closes) 건너뛰지 않고 끝까지 돌아요.
그 실행은 더 나을 때만 같은 날 데이터를 고쳐 발행해요 (tools/publish_hold.py). 확인 못 한 종가가 없는 날 (1차 출처 날 · 모두 확인된 날) 은
예전처럼 건너뛰어요. 같은 날 다시 하는 실행은 국내 종가만 채워요 (#161 리뷰 S4 결정): 미국 마지막 확인 종가 (US carry · pxc) 는 다시 돌 까닭이
아니에요 (open_closes 의 미국 칸은 늘 0) — 다음 새 미국 기준일 발행에서 채워져요. 국내 때문에 다시 돈 실행도 미국 종가를 새로 받아, 그 실행이 발행하면
그사이 채워진 미국 종가가 함께 실려요 (미국만 나아진 것으로는 발행하지 않아요).

발행본 (v17.6 Part 3b): 매일 실행은 검사를 통과한 네 파일을 data 브랜치에만 올려요 (main 에는 데이터 파일이 없어요). 사이트 배포
(deploy.yml)가 data 브랜치에서 가져가니, 여기서도 data 브랜치만 봐요. data 브랜치가 없거나, 있는지조차 확인하지 못하거나, 읽지
못하면 '발행 안 됨'(= 실행)이에요 — 크게 남겨요. 그 뒤는 까닭에 따라 달라요: data 브랜치가 없으면 update job 의 '직전 발행본 받기' 가
bootstrap 이 아닌 한 멈춰요. 확인하지 못했거나 읽지 못한 것이면 (망 · GitHub 장애) 그 단계가 따로 다시 받아 봐요 — 받으면 실행이
여느 때처럼 이어지고 (발행은 뒤의 발행 판단 · 관문 · 화면 검사가 정해요), 세 번 다 받지 못하면 멈춰요.
(3a 때는 data 브랜치가 없으면 main 의 data.json 을 봤어요. 3b 부터 main 에는 데이터가 없어서 그 길을 없앴어요.)

쓰는 법:  python3 already_published.py   → GITHUB_OUTPUT 에 skip=true|false, 이유는 로그와 실행 요약에
"""
import csv
import datetime as dt
import json
import os
import re
import subprocess
import time
import urllib.request
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
KST = ZoneInfo("Asia/Seoul")
US_CLOSE_FINAL = dt.time(16, 30)           # fetch_data.us_last_complete_day 와 같은 값 (테스트가 맞춰 봐요)
WAIT_FROM = dt.time(12, 0)                 # 미국 거래일 뉴욕 12:00 이후(= 한국 새벽)에 시작한 실행만 확정까지 기다려요
AFTER_CLOSE = dt.timedelta(minutes=3)      # 확정 시각 + 3분에 시작해요
MAX_WAIT = dt.timedelta(minutes=170)       # 이보다 오래 기다려야 하면 기다리지 않고 끝내요 (뒤의 실행이 해요). job 한도 안
NAVER_KOSPI = "https://fchart.stock.naver.com/sise.nhn?symbol=KOSPI&timeframe=day&count=30&requestType=0"
YAHOO = "https://query{n}.finance.yahoo.com/v8/finance/chart/{sym}?range=1mo&interval=1d"
UA = {"User-Agent": "Mozilla/5.0"}
# 2026-12-17: 미국 기대 날짜의 출처 — fetch_data.MARKET_HOLIDAYS_PATH 와 같은 표 · 같은 규칙으로 읽어요 (테스트가 맞춰 봐요)
HOLIDAYS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "market_holidays.csv")
HOLIDAYS_HEAD = ["date", "market", "name", "source"]
HOLIDAYS_MIN_PER_YEAR = 8                  # fetch_data.HOLIDAYS_MIN_PER_YEAR 와 같은 값 (반쯤 적은 해는 읽지 않아요)
_READ = object()                           # decide 의 hol 기본값: 표를 여기서 읽어요


# ── 달력 ─────────────────────────────────────────────────────
def _get(url, timeout=20):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def _yahoo_chart(sym, tz, get=_get):
    """야후 일봉의 (날짜들, 정규장 날짜). 날짜는 그 시장 시간대 기준이고, 장중이면 오늘 봉도 들어 있어요.
    정규장 날짜 = meta.currentTradingPeriod.regular 의 시작 날짜 (장 시작 전에도 오늘이 거래일이면 오늘이에요)."""
    last = None
    for n in (2, 1):
        try:
            res = json.loads(get(YAHOO.format(n=n, sym=sym)))["chart"]["result"][0]
            closes = res["indicators"]["quote"][0]["close"]
            days = sorted({dt.datetime.fromtimestamp(t, tz).date() for t, c in zip(res["timestamp"], closes) if c is not None})
            reg = ((res.get("meta") or {}).get("currentTradingPeriod") or {}).get("regular") or {}
            reg_day = dt.datetime.fromtimestamp(reg["start"], tz).date() if isinstance(reg.get("start"), (int, float)) else None
            return days, reg_day
        except Exception as e:
            last = e
    raise RuntimeError(f"야후 {sym}: {type(last).__name__}")


def _yahoo_dates(sym, tz, get=_get):
    return _yahoo_chart(sym, tz, get)[0]


def _naver_kospi_dates(get=_get):
    return sorted({dt.date(int(m[:4]), int(m[4:6]), int(m[6:8])) for m in re.findall(r'data="(\d{8})\|', get(NAVER_KOSPI))})


def calendars(get=_get, sleep=time.sleep):
    """({"kr": [한국 거래일], "us": [미국 거래일]}, 출처 설명). 한쪽이라도 못 받으면 그 시장은 None (평일 규칙으로)."""
    out, notes = {"kr": None, "us": None, "usToday": None, "krSources": 0}, []
    kr = set()
    for name, fn in (("네이버 KOSPI", lambda: _naver_kospi_dates(get)), ("야후 ^KS11", lambda: _yahoo_dates("%5EKS11", KST, get))):
        for i in range(3):
            try:
                ds = fn()
                if len(ds) >= 10:
                    kr |= set(ds)
                    notes.append(name)
                    out["krSources"] += 1
                    break
            except Exception:
                pass
            if i < 2:
                sleep(i + 1)
    out["kr"] = sorted(kr) or None
    for i in range(3):
        try:
            ds, reg_day = _yahoo_chart("%5EGSPC", NY, get)
            if len(ds) >= 10:
                out["us"], out["usToday"] = ds, reg_day
                notes.append("야후 ^GSPC")
                break
        except Exception:
            pass
        if i < 2:
            sleep(i + 1)
    return out, " + ".join(notes) or "없음"


# ── 휴장일 표 (2026-12-17) ─────────────────────────────────────
def load_us_holidays(path=None):
    """data/market_holidays.csv → {"US": {미국 평일 휴장일…}, "start": 표가 덮는 첫날, "end": 마지막 날}. fetch_data.load_market_holidays 와 같은
    규칙이에요: 머리줄 · 칸 4개 · YYYY-MM-DD · KR 또는 US · 주말 없음 · 같은 날 두 번 없음 · 이름과 출처 · 해마다 한국 · 미국 줄이 다 있고 이어짐 ·
    한 해 한 시장 HOLIDAYS_MIN_PER_YEAR 일 이상. 이상한 줄이 하나라도 있으면 예외 (줄 번호와 함께) — 부르는 쪽이 평일 규칙으로 (크게)."""
    path = path or HOLIDAYS
    name = os.path.basename(path)
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows or [c.strip() for c in rows[0]] != HOLIDAYS_HEAD:
        raise RuntimeError(f"{name} 머리줄이 {','.join(HOLIDAYS_HEAD)} 이 아니에요")
    out = {"KR": set(), "US": set()}
    for n, row in enumerate(rows[1:], start=2):
        if not any(c.strip() for c in row):
            continue
        r = dict(zip(HOLIDAYS_HEAD, (c.strip() for c in row)))
        try:
            if len(row) != len(HOLIDAYS_HEAD) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["date"]):
                raise ValueError("칸 수 · 날짜")
            d = dt.date.fromisoformat(r["date"])
            if r["market"] not in out or d.weekday() >= 5 or d in out[r["market"]] or not r["name"] or not r["source"]:
                raise ValueError("시장 · 주말 · 두 번 · 이름 · 출처")
        except ValueError as e:
            raise RuntimeError(f"{name} {n}번째 줄이 이상해요 ({e})") from None
        out[r["market"]].add(d)
    years = sorted({d.year for m in ("KR", "US") for d in out[m]})
    if not years or years != list(range(years[0], years[-1] + 1)) or any(
            sum(1 for d in out[m] if d.year == y) < HOLIDAYS_MIN_PER_YEAR for m in ("KR", "US") for y in years):
        raise RuntimeError(f"{name}: 해마다 한국 · 미국 휴장일이 {HOLIDAYS_MIN_PER_YEAR}일 이상 이어서 있어야 해요 (적힌 해: {years})")
    return {"US": frozenset(out["US"]), "start": dt.date(years[0], 1, 1), "end": dt.date(years[-1], 12, 31)}


def us_holidays(path=None):
    """(표 또는 None, 읽지 못한 까닭 또는 None) — 읽지 못해도 멈추지 않아요 (부르는 쪽이 평일 규칙으로 · 크게)."""
    try:
        return load_us_holidays(path), None
    except Exception as e:
        return None, f"{type(e).__name__}: {str(e)[:160]}"


# ── 규칙 (순수 함수) ─────────────────────────────────────────
def _weekdays_before(d, n=40):
    return [d - dt.timedelta(days=i) for i in range(n, 0, -1) if (d - dt.timedelta(days=i)).weekday() < 5]


def expected_kr(now, kr_days):
    """한국 종가 최종본이 있어야 할 날 = 오늘(KST) 전의 마지막 한국 거래일. 달력이 없으면 전 평일."""
    today = now.astimezone(KST).date()
    days = kr_days if kr_days else _weekdays_before(today)
    past = [d for d in days if d < today]
    return past[-1] if past else None


def expected_us(now, us_days):
    """종가가 확정된(뉴욕 16:30 이 지난) 마지막 미국 거래일. 달력이 없으면 평일로."""
    t = now.astimezone(NY)
    days = us_days if us_days else _weekdays_before(t.date() + dt.timedelta(days=1))
    done = [d for d in days if dt.datetime.combine(d, US_CLOSE_FINAL, tzinfo=NY) <= t]
    return done[-1] if done else None


def expected_us_table(now, hol):
    """종가가 확정된(뉴욕 16:30 이 지난) 마지막 미국 거래일 — 휴장일 표로 (주말 · 표의 미국 휴장일 빼고 · 표가 덮지 않는 날은 평일 규칙 ·
    fetch_data.next_session 과 같은 생각). 표가 없으면 None. (순수 함수)"""
    if not isinstance(hol, dict) or not all(k in hol for k in ("US", "start", "end")):
        return None
    t = now.astimezone(NY)
    d = t.date()
    for _ in range(31):
        closed = hol["start"] <= d <= hol["end"] and d in hol["US"]
        if d.weekday() < 5 and not closed and dt.datetime.combine(d, US_CLOSE_FINAL, tzinfo=NY) <= t:
            return d
        d -= dt.timedelta(days=1)
    return None


def _iso_day(v):
    """정확히 YYYY-MM-DD 인 글자 → 날짜, 아니면 None."""
    if not (isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v)):
        return None
    try:
        return dt.date.fromisoformat(v)
    except ValueError:
        return None


def us_expect(now, cal, hol):
    """미국 기대 날짜와 설명 → (기대 날짜, 평일 규칙의 그날, 설명 또는 ""). (순수 함수)
    휴장일 표가 정해요. 야후 ^GSPC (종가가 있는 날) 는 맞춰 보는 데만: 표보다 늦은 날에 종가가 있으면 그날을 기대해요 (표가 거래일을 휴장일로 적었을
    때 · 더 자주 실행할 뿐). 표보다 앞이면 (그날 종가가 비었거나 표에 없는 휴장) 표를 따라요. 표를 읽지 못했거나 야후 달력이 없어 맞춰 볼 수 없으면
    평일 규칙 (휴장일에도 실행해요 · 건너뛰지는 않아요)."""
    wk = expected_us(now, None)
    tab = expected_us_table(now, hol)
    yh = expected_us(now, cal.get("us")) if cal.get("us") else None
    if tab is None:
        return wk, wk, "미국은 평일 규칙 (휴장일 표를 읽지 못함)"
    if yh is None:
        return wk, wk, f"미국은 평일 규칙 (휴장일 표로는 {tab} · 야후 ^GSPC 달력이 없어 맞춰 보지 못함)"
    if yh > tab:
        return yh, wk, f"야후 ^GSPC 에 휴장일 표가 휴장으로 적은 {yh} 종가가 있어요 → 그날을 기대해요 (표를 확인해 주세요)"
    if yh < tab:
        return tab, wk, f"야후 ^GSPC 의 마지막 종가는 {yh} — 휴장일 표의 마지막 거래일 {tab} 종가가 비었거나 표에 없는 휴장 → 표를 따라요"
    return tab, wk, ""


def wait_until(now, us_days, us_today=None):
    """미국 장이 열린 날, 종가 확정 직전(뉴욕 12:00 ~ 16:30)에 시작했으면 기다릴 시각, 아니면 None.
    달력이 있으면 오늘이 거래일일 때만(오늘 봉이 있거나 야후의 정규장 날짜가 오늘), 없으면 평일만. 휴장일에는 기다리지 않아요."""
    t = now.astimezone(NY)
    if not (WAIT_FROM <= t.time() < US_CLOSE_FINAL):
        return None
    is_session = (t.date() in us_days or us_today == t.date()) if us_days else t.weekday() < 5
    if not is_session:
        return None
    return dt.datetime.combine(t.date(), US_CLOSE_FINAL, tzinfo=NY) + AFTER_CLOSE


def open_closes(data):
    """발행본에서 아직 확인 못 한 종가 수 {"kr": n, "us": n} (2026-11-21 · #161 · 순수 함수). 0 이면 그날이 다 찼어요.
    kr: 2차 출처 날 (pxSrc.px daum+yahoo) 에 다시 물으면 바뀔 수 있는 확인 못 한 국내 종목 (pxSrc.fb.open + fb.knx.open — 두 출처가 다른 종목 ·
    야후가 싣지 않는 종목은 빼요 · #161 리뷰 6) 에서 같은 날 다시 쓴 종목 (pxSrc.own.reuse.n) 을 뺀 수. 그 기록이 없는 예전 파일은 확인 못 한 종목
    모두 (pxSrc.own.unconf), 그것도 없으면 fb 로 (목록 − 확인).
    1차 출처 날 · pxSrc 가 없는 예전 파일은 0. 읽을 수 없는 2차 출처 기록은 1 (모르면 다시 돌아요 — 조용히 건너뛰지 않아요).
    us: 늘 0 — 같은 날 다시 하는 실행은 국내 종가만 채워요 (#161 리뷰 S4 결정 · 미국 마지막 확인 종가 pxc 는 다음 새 미국 기준일 발행에서 채워져요).
    세면 미국 마지막 확인 종가가 남은 날 (최대 5 미국 거래일 · 1차 출처 날 포함) 마다 하루 종일 다시 돌고, '더 나음' 판단에 미국 수까지 넣어야 해요."""
    out = {"kr": 0, "us": 0}
    src = data.get("pxSrc") if isinstance(data, dict) else None
    if not isinstance(src, dict) or src.get("px") != "daum+yahoo":
        return out
    own, fb = src.get("own"), src.get("fb")

    def n(v):
        return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else None
    rr = own.get("reuse") if isinstance(own, dict) and isinstance(own.get("reuse"), dict) else {}
    fbk = fb.get("knx") if isinstance(fb, dict) and isinstance(fb.get("knx"), dict) else None
    if isinstance(fb, dict) and n(fb.get("open")) is not None and (fbk is None or n(fbk.get("open")) is not None):
        # #161 리뷰 6: 다시 물으면 바뀔 수 있는 종목만 (다음 행 없음 · 값 못 믿음 · 야후 종가 빈 칸 · 코넥스도 같게) — 두 출처가 다른 종목과 야후가 싣지
        # 않는 종목은 하루 종일 그대로라 세지 않아요. 같은 날 지난 발행본에서 다시 쓴 종목은 빼요
        out["kr"] = max(fb["open"] + (fbk["open"] if fbk is not None else 0) - (n(rr.get("n")) or 0), 0)
    elif isinstance(own, dict) and n(own.get("unconf")) is not None:
        out["kr"] = max(own["unconf"] - (n(rr.get("n")) or 0), 0)
    elif isinstance(fb, dict) and n(fb.get("n")) is not None and n(fb.get("conf")) is not None:
        out["kr"] = max(fb["n"] - fb["conf"], 0)
    else:
        out["kr"] = 1
    return out


def decide(data, now, cal, hol=_READ):
    """발행본 data.json(dict 또는 None) 과 달력으로 (건너뛸지, 이유).
    hol (2026-12-17): 휴장일 표 (load_us_holidays 꼴 · None = 읽지 못함 → 미국은 평일 규칙) — 주지 않으면 여기서 data/market_holidays.csv 를 읽어요.
    미국은 발행본의 usPxDate 가 기대 날짜 이상 · 평일 규칙의 그날 이하면 들어온 거예요 (기대보다 새 날짜는 다시 돌아도 바뀌지 않아요). 한국은 예전 그대로
    (pxDate == 기대 날짜)."""
    if hol is _READ:
        hol = us_holidays()[0]
    kr_want = expected_kr(now, cal.get("kr"))
    us_want, us_wk, us_note = us_expect(now, cal, hol)
    basis = "거래일 달력" if cal.get("kr") and cal.get("us") else "평일 규칙(달력 일부를 받지 못함)"
    note = f" · {us_note}" if us_note else ""
    if not isinstance(data, dict):
        return False, "발행본 data.json 을 읽지 못했어요 → 실행해요"
    px, usd = data.get("pxDate"), data.get("usPxDate")
    if not (kr_want and us_want):
        return False, f"기대 날짜를 정하지 못했어요 ({basis}{note}) → 실행해요"
    if cal.get("kr") and cal.get("krSources", 2) < 2:
        return False, f"한국 달력을 한 출처에서만 받았어요 (하루 늦을 수 있어요) → 건너뛰지 않고 실행해요 · 기대 한국 {kr_want} · 미국 {us_want}{note}"
    us_d = _iso_day(usd)
    if px == kr_want.isoformat() and us_d is not None and us_want <= us_d <= us_wk:
        newer = (f" (기대 {us_want} 보다 새 날짜 — 다시 돌아도 바뀌지 않아요)" if us_d > us_want else "")
        left = open_closes(data)
        if left["kr"] or left["us"]:
            return False, (f"날짜는 다 들어와 있지만 (한국 {px} · 미국 {usd}{newer} · {basis}{note}) 2차 출처 날 발행본에 확인 못 한 종가가 남아 있어요 "
                           f"(국내 {left['kr']:,}" + (f" · 미국 {left['us']:,}" if left["us"] else "") + ") → 끝까지 돌아요: 더 확인되면 같은 날 "
                           "데이터를 고쳐 발행하고, 아니면 발행 없이 끝나요 (#161)")
        return True, (f"이미 다 들어와 있어요: 한국 {px} · 미국 {usd}{newer} = 기대하는 마지막 거래일 ({basis}{note}) "
                      "→ 데이터 수집 전에 끝내요")
    late = (f" — 발행본의 미국 날짜가 평일 규칙의 마지막 끝난 날 {us_wk} 보다 뒤예요 (이상한 날짜)" if us_d is not None and us_d > us_wk else "")
    return False, (f"아직이에요: 발행본은 한국 {px!r} · 미국 {usd!r}, 기대는 한국 {kr_want} · 미국 {us_want} ({basis}{note}){late} → 실행해요")


# ── 실행 ─────────────────────────────────────────────────────
DATA_BRANCH = "data"


def read_published(run=None):
    """발행본 data.json: data 브랜치(v17.6)에서만. 그 브랜치가 없거나 못 읽으면 None (= 실행 · 크게 남겨요). main 은 보지 않아요 (3b)."""
    run = run or subprocess.run
    ref = f"refs/heads/{DATA_BRANCH}"
    try:
        r = run(["git", "ls-remote", "origin", ref], capture_output=True, timeout=60)
    except Exception as e:
        print(f"!! data 브랜치를 확인하지 못했어요 ({type(e).__name__}) → 발행 안 됨으로 봐요", flush=True)
        return None
    if r.returncode != 0:
        print(f"!! data 브랜치를 확인하지 못했어요 (git ls-remote 종료 코드 {r.returncode}) → 발행 안 됨으로 봐요", flush=True)
        return None
    # 정확히 refs/heads/data 만 (ls-remote 의 이름 맞추기는 끝부분이라 refs/heads/누구/data 도 걸려요)
    lines = (r.stdout or b"").decode("utf-8", "replace").splitlines()
    if not any(ln.split("\t")[-1].strip() == ref for ln in lines):
        print("!! data 브랜치가 없어요 → 발행 안 됨으로 봐요 (main 에는 데이터가 없어요 · v17.6 3b · 실행은 bootstrap 이 아니면 '직전 발행본 받기' 에서 멈춰요)",
              flush=True)
        return None
    try:
        run(["git", "fetch", "--depth=1", "origin", f"+refs/heads/{DATA_BRANCH}:refs/remotes/origin/{DATA_BRANCH}"],
            check=True, capture_output=True, timeout=120)
        out = run(["git", "show", f"origin/{DATA_BRANCH}:data.json"], check=True, capture_output=True, timeout=60)
        data = json.loads(out.stdout.decode("utf-8"))
        print(f"· 발행본: data 브랜치의 data.json (한국 {data.get('pxDate')} · 미국 {data.get('usPxDate')})", flush=True)
        return data
    except Exception as e:
        print(f"!! data 브랜치의 data.json 을 받지 못했어요 ({type(e).__name__}) → 발행 안 됨으로 봐요", flush=True)
        return None


def main(now_fn=None, read=read_published, cals=calendars, sleep=time.sleep):
    now_fn = now_fn or (lambda: dt.datetime.now(dt.timezone.utc))
    hol, hol_err = us_holidays()               # 2026-12-17: 미국 기대 날짜는 휴장일 표로 (야후 ^GSPC 는 맞춰 보는 데만)
    if hol is None:
        print(f"!! 휴장일 표(data/market_holidays.csv)를 읽지 못했어요 ({hol_err}) → 미국은 평일 규칙으로 판단해요 (휴장일에도 실행해요 · "
              "건너뛰지는 않아요)", flush=True)
    else:
        print(f"· 미국 휴장일 표: {hol['start']} ~ {hol['end']} · 휴장일 {len(hol['US'])}일 (그 뒤는 평일 규칙)", flush=True)
    cal, src = cals()
    if not (cal.get("kr") and cal.get("us")):
        print(f"!! 거래일 달력을 다 받지 못했어요 (받은 것: {src}) → 못 받은 시장은 평일 규칙으로 판단해요", flush=True)
    else:
        print(f"· 거래일 달력: {src}", flush=True)
    now = now_fn()
    until = wait_until(now, cal.get("us"), cal.get("usToday"))
    if until is not None:
        left = until - now
        u_kst = until.astimezone(KST).strftime("%H:%M KST")
        if left > MAX_WAIT:
            return finish(True, f"미국 종가 확정({u_kst})까지 {int(left.total_seconds() // 60)}분 남아 너무 일러요 → 끝내요 (뒤의 실행이 해요)")
        print(f"· 미국 종가가 아직 확정 전이에요 → {u_kst} 까지 {int(left.total_seconds() // 60)}분 기다렸다가 확인해요", flush=True)
        sleep(max(left.total_seconds(), 0))
        now = now_fn()
        cal, src = cals()                     # 기다리는 동안 오늘 봉이 생겼을 수 있어요 (확정된 미국 거래일)
    return finish(*decide(read(), now, cal, hol))


def finish(skip, why):
    print(("· [건너뜀] " if skip else "· ") + why, flush=True)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"skip={'true' if skip else 'false'}\n")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(("**건너뜀** · " if skip else "**실행** · ") + why + "\n")
    return skip


if __name__ == "__main__":
    main()
