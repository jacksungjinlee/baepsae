# -*- coding: utf-8 -*-
"""한국 무상증자 시드 다시 만들기 — tools/kr_bonus_seed.py (2026-12-09 · RUNBOOK '한국 주식 분할' 의 무상증자 · '2016 시드')
──────────────────────────────────────────────────────────────
다음(Daum) 일별 시세 (수정하지 않은 값: 공식 종가 · 전일 종가 칸 = KRX 기준가 · 전일 대비 · 상장주식수) 를 종목마다 한 번 받아, 파이프라인의
규칙 그대로 무상증자 두 날 (권리락 날 · 신주 상장일) 을 찾아 시드 파일 (data/kr_bonus_seed.csv 와 같은 줄 모양) 에 적어요.
규칙의 두 번째 사본은 없어요: 받기는 fetch_data._fetch_daum_days, 읽기는 daum_rows_by_day → daum_base → kr_bonus_pairs (거래일은 삼성전자
005930 의 날짜 · 시드 data/kr_bonus_seed.csv 와 같아요), 줄은 kr_bonus_row_of 예요. 쓴 파일은 fetch_data.load_kr_bonus_seed 로 다시 읽어 줄 수와
(종목, 권리락 날) 이 같은지 보고 나서야 제자리에 놓아요 (다르면 쓰지 않고 멈춰요).

이 파일은 시세 쪽 후보일 뿐이에요: 매일 실행이 후보마다 DART 무상증자 결정과 세 확인을 하고 (_kr_bonus_fields), 확인을 기다리는 동안은 그 전에 산
보유 종목을 2.0 이 합계에서 빼요 (splitsKr.hold 의 bwait).

크게 남기는 것 (수와 함께): 읽은 종목 · 다음에 없는 종목 (HTTP 400 · 404 만 · 코넥스) · 받지 못한 종목 · 시작일까지 줄이 닿지 않은 종목 · 다음 줄이
시작일 뒤에야 시작하는 종목 (그 앞 해는 이 파일이 보지 못해요: 상장 전 · 코넥스 시절 · 다음에 옛 줄이 없음 — 목록 모두 · 1차 리뷰 6b) · 해마다 기준가 칸
(전일 종가) 이 빈 줄 (2024-06 앞의 다음 줄은 모두 비어 있어 종가 − 전일 대비로 읽어요: daum_base) · 해마다 기준가를 읽을 수 없는 줄 · 해마다 찾은
무상증자 · 권리락과 상장일이 MAX_GAP 거래일 넘게 떨어져 빼는 짝 (종목과 두 날 · 1차 리뷰 4) · 짝이 없는 권리락 · 상장일 주식 수 증가
(kr_bonus_miss_log 와 같은 갈래).
멈추는 것: 연달아 STOP_STREAK 번 받지 못함 · 429 (너무 많이 물음) 가 STOP_429 번 · 받지 못한 종목이 하나라도 남음 (400 · 404 가 아닌 4xx — 403 같은 막힘 —
도 받지 못한 것이에요 · 1차 리뷰 5) · 다시 읽은 줄이 다름 — 그때는 파일을 쓰지 않아요 (빠진 종목의 무상증자가 조용히 빠지지 않게). 받은 것은 --cache
폴더에 남아 다시 돌리면 받지 못한 종목만 다시 받아요.

쓰는 법 (한 번 · 세션에서 · 네트워크 필요 · 약 2,500회 요청, 초당 2회 이하 · 받은 파일은 저장소 밖 폴더에):
  python tools/kr_bonus_seed.py --data DIR/data.json [DIR2/data.json …] --cache DIR/daum --start 2016-01-01 --end 2023-10-18 --out data/kr_bonus_seed_2016.csv
--data: 발행본의 data.json 하나 이상 (국내 종목 코드 · asOf · pxDate · 읽기만 · 여럿이면 국내 종목의 합집합 — 시가총액 경계의 종목이 날마다 들고 나서
요 · 1차 리뷰 6a) · --end: 권리락 날의 끝 (data/kr_bonus_seed.csv 의 첫날 앞날 · 두 파일은 겹치면 안 돼요 — 파이프라인이 겹친 줄을 보면 뒤 파일을
받지 않아요).
작은 무상증자 (2026-12-13 Jack 답 12b · --small): 공시 목록 CSV (code,date,list_date,rcept_no — DART 무상증자 결정이 말하는 권리락 날 · 상장일 · 접수번호)
의 두 날마다 다음 일별 시세로 후보를 만들어 data/kr_bonus_seed_small.csv (열째 칸 rcept_no) 를 써요 (kr_bonus_small_at · 하나라도 만들지 못하면 쓰지 않아요):
  python tools/kr_bonus_seed.py --small RECEIPTS.csv --cache DIR/daum --out data/kr_bonus_seed_small.csv
종료 코드: 0 썼어요 · 2 멈췄어요 (쓰지 않았어요) · 1 쓰는 법이 틀렸어요.
"""
import argparse
import bisect
import collections
import datetime as dt
import gzip
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402

PACE_S = 0.5            # 요청 사이 최소 초 (초당 2번 넘게 묻지 않아요 · _fetch_daum_days 가 실패하면 1 · 2초 쉬고 두 번 더)
STOP_STREAK = 5         # 연달아 이만큼 받지 못하면 멈춰요 (막혔을 수 있어요)
STOP_429 = 3            # 429 (너무 많이 물음) 로 받지 못한 종목이 이만큼이면 멈춰요
CAL_CODE = "005930"     # 거래일 = 삼성전자의 날짜 (data/kr_bonus_seed.csv 와 같아요 · 다음 거래일 둘 n1 · n2 를 이 날짜로 정해요)
BACK_DAYS = 45          # 시작일 앞 이 날수부터 받아요 (시작일의 권리락에 앞 거래일 종가가 있게 · 연휴)
# 1차 리뷰 4: 권리락 날과 신주 상장일 사이 거래일 (삼성전자 005930 의 날짜로 셈) 이 이만큼 넘으면 무상증자로 보지 않아요 (크게 · 종목과 두 날). 파이프라인의
# kr_bonus_pairs 는 KR_BONUS_LIST_DAYS (60) 거래일 안이면 짝지어요 — 매일 실행은 오늘 찾은 후보를 DART 로 바로 확인하지만, 이 파일은 8년치를 한 번에 읽어
# 먼 짝이 다른 일 (유상증자 · 전환 상장) 과 우연히 맞을 수 있어요 (090370 메타랩스 2016-11-01 → 2017-01-03: 44 거래일 · 그 사이 짝이 없는 주식 수 증가 셋 ·
# 야후 기록 없음). 2016 ~ 2023 의 무상증자 438건은 9 ~ 24 거래일이에요 (첫 시드 144건은 11 ~ 22 · 외국 회사 900290 하나만 57)
MAX_GAP = 30
DEAD_HTTP = ("HTTP 400", "HTTP 404")   # 다음에 없는 종목의 답 (코넥스는 400) — 다른 4xx (403 막힘 등) 는 받지 못한 것으로 세요 (1차 리뷰 5 · 쓰지 않아요)


def say(line):
    print(line, flush=True)


def codes_of(data):
    """발행본 data.json → (다음에서 읽을 국내 종목 코드 [정렬], 코넥스 코드 [정렬]). 코넥스는 다음에 없어요 (400 · kr_split_konex)."""
    kr = [s for s in (data or {}).get("stocks") or [] if isinstance(s, dict) and s.get("cls") == "kr" and F.kr_split_code(s.get("t"))]
    knx = sorted({s["t"] for s in kr if F.kr_split_konex(s)})
    return sorted({s["t"] for s in kr} - set(knx)), knx


def codes_union(datas):
    """발행본 여럿 → (다음에서 읽을 국내 종목 코드 [정렬], 코넥스 코드 [정렬], 앞 발행본에만 있는 코드 [정렬]) (1차 리뷰 6a: 시가총액 경계의 종목은 날마다
    목록에 들고 나서 한 발행본만 읽으면 빠져요). 어느 발행본에서든 코넥스가 아니면 다음에서 읽어요 (코넥스에서 옮긴 종목). 맨 앞 발행본이 기준이에요."""
    codes, knx = set(), set()
    for d in datas:
        c, k = codes_of(d)
        codes |= set(c)
        knx |= set(k)
    first = set(codes_of(datas[0])[0]) if datas else set()
    return sorted(codes), sorted(knx - codes), sorted(codes - first)


def rows_needed(start, today):
    """한 번에 받을 줄 수: 시작일 앞 BACK_DAYS 일부터 오늘까지의 평일 수 (휴장일만큼 거래일보다 넉넉해요)."""
    a = dt.date.fromisoformat(start) - dt.timedelta(days=BACK_DAYS)
    n = (today - a).days + 1
    weeks, rest = divmod(n, 7)
    return weeks * 5 + sum(1 for k in range(rest) if (a + dt.timedelta(days=weeks * 7 + k)).weekday() < 5)


def cache_path(cache, code):
    return os.path.join(cache, f"{code}.json.gz")


def read_cached(cache, code):
    """받아 둔 응답 (JSON) 또는 None (없거나 읽지 못함 — 다시 받아요)."""
    p = cache_path(cache, code)
    if not os.path.exists(p):
        return None
    try:
        with gzip.open(p, "rb") as f:
            js = json.loads(f.read())
        return js if isinstance(js, dict) and isinstance(js.get("data"), list) else None
    except Exception:
        return None


def fetch_all(codes, cache, rows, fetch=None, pace=PACE_S, sleep=time.sleep, clock=time.monotonic):
    """종목마다 다음 일별 시세 한 번 (rows 줄 · 받아 둔 것은 다시 받지 않아요) → (got {코드: JSON}, st). st: read (새로 받음) · cached ·
    dead [HTTP 400 · 404 의 코드 — 다음에 없는 종목 (DEAD_HTTP)] · bad [(코드, 까닭) — 다른 4xx (403 막힘 · 429) · 5xx · 연결 오류 · 모양이 틀린 답:
    부르는 쪽은 쓰지 않아요 (1차 리뷰 5)] · n429 · stop (멈춘 까닭 또는 None) · left [묻지 못한 코드]."""
    fetch = fetch or F._fetch_daum_days
    os.makedirs(cache, exist_ok=True)
    got, st = {}, {"read": 0, "cached": 0, "dead": [], "bad": [], "n429": 0, "stop": None, "left": []}
    streak, last = 0, None
    for i, c in enumerate(codes):
        js = read_cached(cache, c)
        if js is not None:
            got[c] = js
            st["cached"] += 1
            continue
        if streak >= STOP_STREAK or st["n429"] >= STOP_429:
            st["stop"] = f"연달아 {streak}번 받지 못함" if streak >= STOP_STREAK else f"429 (너무 많이 물음) {st['n429']}번"
            st["left"] = [x for x in codes[i:] if x not in got]
            break
        if last is not None:
            wait = pace - (clock() - last)
            if wait > 0:
                sleep(wait)
        last = clock()
        try:
            js = fetch(c, rows)
            if not (isinstance(js, dict) and isinstance(js.get("data"), list)):
                raise RuntimeError("응답에 data 목록이 없어요")
        except Exception as e:
            msg = str(e)
            if msg in DEAD_HTTP:
                st["dead"].append(c)                    # 다음에 없는 종목 (400 · 404) — 다시 물어도 같아요
                streak = 0
                continue
            st["n429"] += msg == "HTTP 429"
            st["bad"].append((c, f"{type(e).__name__}: {msg[:60]}"))
            streak += 1
            continue
        streak = 0
        tmp = cache_path(cache, c) + ".tmp"
        with gzip.open(tmp, "wb") as f:
            f.write(json.dumps(js, ensure_ascii=False).encode("utf-8"))
        os.replace(tmp, cache_path(cache, c))
        got[c] = js
        st["read"] += 1
        if st["read"] % 200 == 0:
            say(f"· 다음 일별 시세: 새로 받음 {st['read']:,} · 받아 둔 것 {st['cached']:,} · 남음 {len(codes) - i - 1:,}")
    return got, st


def new_stats():
    return {k: collections.Counter() for k in ("rows", "noPrev", "noBase", "noShr")}


def daum_seq(js, stats):
    """다음 응답 → kr_bonus_pairs 의 [(날짜, 종가, 기준가, 상장주식수)] (오래된 것부터 · 매일 실행의 kr_split_daum_cands 와 같은 줄). stats 에 해마다 줄 수 ·
    전일 종가 칸이 빈 줄 (daum_base 가 종가 − 전일 대비로 읽어요) · 기준가를 읽을 수 없는 줄 · 상장주식수가 없는 줄을 더해요."""
    rows = F.daum_rows_by_day(js)
    seq = []
    for d in sorted(rows):
        r, y = rows[d], d.year
        base, shr = F.daum_base(r), F._fin(r.get("listedSharesCount"))
        stats["rows"][y] += 1
        if not F._fin(r.get("prevClosingPrice")):
            stats["noPrev"][y] += 1
        if not (base and base > 0):
            stats["noBase"][y] += 1
        if not (shr and shr > 0):
            stats["noShr"][y] += 1
        seq.append((d.isoformat(), F._fin(r.get("tradePrice")), base, shr))
    return seq


def covers(js, start, rows):
    """받은 줄이 시작일 앞까지 닿았는지 (가장 오래된 줄 < 시작일) 또는 그 종목의 줄을 모두 받았는지 (rows 보다 적게 왔어요 · 다음의 줄이 시작일 뒤부터 —
    그 종목의 앞 해는 first_day 로 골라 크게 남겨요: late_starts)."""
    days = sorted(F.daum_rows_by_day(js))
    return bool(days) and (days[0].isoformat() < start or len(js.get("data") or []) < rows)


def first_day(js):
    """다음 줄의 첫날 (ISO) 또는 None."""
    days = F.daum_rows_by_day(js)
    return min(days).isoformat() if days else None


def late_starts(got, codes, start):
    """1차 리뷰 6b: 다음 줄이 시작일 뒤에야 시작하는 종목 [(코드, 첫날)] (코드 순) — covers 는 '줄을 모두 받았어요' 로 덮었다고 보지만, 그 종목의 시작일 ~
    첫날 앞 (상장 전 · 코넥스 시절 · 다음에 옛 줄이 없음) 의 무상증자는 이 파일이 보지 못해요. 부르는 쪽이 수와 목록을 모두 크게 남겨요."""
    out = []
    for c in codes:
        if c in got:
            f = first_day(got[c])
            if f is None or f > start:
                out.append((c, f))
    return out


def trade_gap(cal, a, b):
    """거래일 목록 cal (정렬) 에서 a 뒤 ~ b 까지의 거래일 수 (a < b · 권리락 날 → 신주 상장일)."""
    return bisect.bisect_right(cal, b) - bisect.bisect_right(cal, a)


def seed_events(code, js, cal, start, end, stats, miss, far=None):
    """한 종목의 무상증자 후보 (권리락 날 start ≤ A ≤ end) — kr_bonus_pairs 그대로 (src "daum"). miss 에 그 창 안의 짝이 없는 권리락 (A) ·
    상장일 주식 수 증가 (B) 를 더해요. 권리락 날과 상장일 사이가 MAX_GAP 거래일 (cal 로 셈) 을 넘는 짝은 빼고 far 에 (코드, A, B, 거래일) 로 더해요
    (far 를 주지 않으면 바로 크게 남겨요 · 1차 리뷰 4)."""
    m = []
    got = F.kr_bonus_pairs(code, daum_seq(js, stats), "daum", cal=cal, miss=m)
    miss += [x for x in m if start <= x["d"] <= end]
    keep = []
    for c in got:
        if not (start <= c["d"] <= end):
            continue
        g = trade_gap(cal, c["d"], c["dl"])
        if g > MAX_GAP:
            if far is None:
                say(f"  !! 권리락 날과 상장일이 {MAX_GAP} 거래일 넘게 떨어져 무상증자로 보지 않아요: {code} {c['d']} → {c['dl']} ({g} 거래일)")
            else:
                far.append((code, c["d"], c["dl"], g))
            continue
        keep.append(c)
    return keep


def _num(v):
    return str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)


def seed_line(c):
    """후보 → 시드 파일 한 줄 (KR_BONUS_SEED_HEAD 의 아홉 칸 · 작은 무상증자 후보 (sm) 는 열째 칸 접수번호 · kr_bonus_row_of)."""
    return ",".join(_num(v) for v in F.kr_bonus_row_of(c))


def write_seed(path, cands, head, small=False):
    """시드 파일을 써요: 머리말 (head: '#' 줄들) · KR_BONUS_SEED_HEAD (small 이면 KR_BONUS_SEED_SMALL_HEAD) · 줄 (종목 · 날짜 순). 임시 파일을
    load_kr_bonus_seed 로 다시 읽어 (종목, 권리락 날) 이 같을 때만 제자리에 놓아요 → 다시 읽은 후보 수. 다르면 RuntimeError (쓰지 않아요)."""
    cands = sorted(cands, key=lambda c: (c["t"], c["d"]))
    if any((c.get("sm") is not None) != small for c in cands):
        raise RuntimeError("작은 무상증자 시드에는 접수번호 (sm) 가 있는 후보만 · 다른 시드에는 없는 후보만 써요")
    body = ([ln if ln.startswith("#") else "# " + ln for ln in head] + [F.KR_BONUS_SEED_SMALL_HEAD if small else F.KR_BONUS_SEED_HEAD]
            + [seed_line(c) for c in cands])
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(body) + "\n")
    try:
        back = F.load_kr_bonus_seed(tmp)
        if sorted((c["t"], c["d"]) for c in back) != [(c["t"], c["d"]) for c in cands]:
            raise RuntimeError(f"다시 읽은 줄이 달라요 ({len(back):,} ≠ {len(cands):,})")
    except Exception:
        os.remove(tmp)
        raise
    os.replace(tmp, path)
    return len(back)


def by_year(cnt):
    return " · ".join(f"{y} {n:,}" for y, n in sorted(cnt.items())) or "없음"


def build(got, codes, cal, start, end, far=None):
    """받은 응답 → (후보 [정렬], stats, miss, 기준가를 읽을 수 없는 종목). 종목마다 한 번이 멈추면 (응답 모양) 그 종목을 크게 남겨요. far: seed_events 의
    MAX_GAP 넘는 짝 (부르는 쪽이 크게 남겨요)."""
    stats, miss, cands, err = new_stats(), [], [], []
    for c in codes:
        if c not in got:
            continue
        try:
            cands += seed_events(c, got[c], cal, start, end, stats, miss, far)
        except Exception as e:
            err.append(f"{c} ({type(e).__name__}: {str(e)[:40]})")
    return sorted(cands, key=lambda x: (x["t"], x["d"])), stats, miss, err


SMALL_RC_HEAD = "code,date,list_date,rcept_no"


def read_receipts(path):
    """작은 무상증자의 공시 목록 (--small · 머리줄 SMALL_RC_HEAD: 종목 · 권리락 날 · 신주 상장일 · DART 무상증자 결정 접수번호) → [(코드, A, B, 접수번호)].
    모양이 틀린 줄이 하나라도 있으면 RuntimeError (쓰지 않아요). 같은 (종목, 권리락 날) 이 두 번이어도 RuntimeError."""
    with open(path, encoding="utf-8") as f:
        lines = [ln.strip() for ln in f.read().splitlines() if ln.strip() and not ln.startswith("#")]
    if not lines or lines[0] != SMALL_RC_HEAD:
        raise RuntimeError(f"{os.path.basename(path)} 머리줄이 {SMALL_RC_HEAD} 가 아니에요")
    out, seen = [], set()
    for i, ln in enumerate(lines[1:], 2):
        p = [x.strip() for x in ln.split(",")]
        if len(p) != 4 or not (F.kr_split_code(p[0]) and F._kr_day(p[1]) and F._kr_day(p[2]) and p[1] < p[2] and F._RCPT.match(p[3])) or (p[0], p[1]) in seen:
            raise RuntimeError(f"{os.path.basename(path)} {i}번째 줄: {ln[:60]}")
        seen.add((p[0], p[1]))
        out.append(tuple(p))
    return out


def small_cands(got, recs, cal):
    """작은 무상증자 (2026-12-13 Jack 답 12b): 공시 목록의 두 날 (권리락 날 A · 상장일 B) 마다 다음 일별 시세로 후보 (kr_bonus_small_at · 파이프라인의
    규칙 그대로 · 선 1.5% · 두 비가 ± 2% 안 · 접수번호가 그 사건 앞뒤) → (후보 [정렬], 만들지 못한 것 [(코드, A, B, 까닭)])."""
    out, bad = [], []
    for t, a, b, rc in recs:
        if t not in got:
            bad.append((t, a, b, "다음 일별 시세 없음"))
            continue
        c = F.kr_bonus_small_at(t, daum_seq(got[t], new_stats()), a, b, rc, "seed", cal=cal)
        if c is None:
            bad.append((t, a, b, "그 두 날의 시세가 작은 무상증자 규칙에 맞지 않거나 줄이 없어요"))
        else:
            out.append(c)
    return sorted(out, key=lambda x: (x["t"], x["d"])), bad


def main_small(a):
    """--small: 작은 무상증자 시드 (data/kr_bonus_seed_small.csv · 열째 칸 rcept_no) 를 공시 목록 (--small 파일) 과 다음 일별 시세로 써요. 받지 못한 종목 ·
    만들지 못한 줄이 하나라도 있으면 쓰지 않아요 (종료 코드 2)."""
    recs = read_receipts(a.small)
    codes = sorted({r[0] for r in recs})
    today = F.today_kst()
    rows = a.rows or rows_needed(min(r[1] for r in recs), today)
    say(f"· 작은 무상증자 시드: 공시 {len(recs):,}건 · 종목 {len(codes):,} · 권리락 날 {min(r[1] for r in recs)} ~ {max(r[1] for r in recs)} · 종목마다 {rows:,}줄 한 번")
    got, st = fetch_all([CAL_CODE] + [c for c in codes if c != CAL_CODE], a.cache, rows, pace=a.pace)
    if st["stop"] or st["bad"] or st["dead"] or CAL_CODE not in got:
        say(f"  !! 받지 못한 종목이 있어 시드를 쓰지 않아요: 다음에 없음 {st['dead']} · 받지 못함 {st['bad'][:10]} · 멈춤 {st['stop']}")
        return 2
    cal = sorted(d.isoformat() for d in F.daum_rows_by_day(got[CAL_CODE]))
    cands, bad = small_cands(got, recs, cal)
    if bad:
        say(f"  !! 만들지 못한 줄 {len(bad):,} — 시드를 쓰지 않아요 (공시 목록을 고치세요): " + " · ".join(f"{t} {x} → {y} ({w})" for t, x, y, w in bad))
        return 2
    by_t = collections.Counter(c["t"] for c in cands)
    head = [f"# 한국 작은 무상증자 후보 (회사 배율 10% 이하 · DART 무상증자 결정이 있는 것만 · 2026-12-13 Jack 답 12b) — {today.isoformat()} 에 tools/kr_bonus_seed.py "
            "--small 로 한 번 읽었어요 (RUNBOOK '한국 주식 분할' 의 무상증자 · '작은 무상증자').",
            "# 두 날 (권리락 날 date · 신주 상장일 list_date) 과 열째 칸 rcept_no 는 그 사건의 DART 무상증자 결정 (fricDecsn · 유무상증자는 pifricDecsn 의 무상 몫) 에서 "
            "왔어요 (신주배정기준일의 권리락 날 · 상장예정일 · 접수번호). 시세는 다음(Daum) 일별 시세 (수정하지 않은 값 · 전일 종가 칸 = KRX 기준가 · 빈 칸은 종가 − "
            "전일 대비) · 거래일은 삼성전자 005930 의 날짜.",
            "# 규칙 = 파이프라인의 kr_bonus_small_at 그대로 (선 1.5% · 기준가의 비와 주식 수의 비가 ± 2% 안 · 접수번호의 날짜가 그 사건 앞뒤). 이 파일은 시세 후보일 "
            "뿐이에요 — 줄은 매일 실행이 DART 무상증자 결정과 세 확인 (회사 배율 m 이 1.5% 넘게) 이 맞을 때만. 확인을 기다리는 동안 그 전에 산 보유 종목은 "
            "예전처럼 옛 주식 수예요 (Jack 답 12a · 보유 종목 빼기 목록에 넣지 않아요).",
            f"# 줄 {len(cands):,} · 종목 {len(by_t):,}. 다른 두 시드와 겹치는 (종목, 권리락 날) 이 있으면 파이프라인이 이 파일을 받지 않아요."]
    n = write_seed(a.out, cands, head, small=True)
    say(f"· 작은 무상증자 시드를 썼어요: {a.out} ({n:,}줄 · 종목 {len(by_t):,} · 다시 읽어 같아요)")
    return 0


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if "--small" in argv:
        sp = argparse.ArgumentParser(description="한국 작은 무상증자 시드 (Jack 답 12b) 를 공시 목록과 다음 일별 시세로 써요")
        sp.add_argument("--small", required=True, help=f"공시 목록 CSV ({SMALL_RC_HEAD})")
        sp.add_argument("--cache", required=True, help="받은 응답을 둘 폴더 (저장소 밖)")
        sp.add_argument("--out", required=True, help="쓸 시드 파일 (data/kr_bonus_seed_small.csv)")
        sp.add_argument("--rows", type=int, default=None)
        sp.add_argument("--pace", type=float, default=PACE_S)
        a = sp.parse_args(argv)
        if a.pace < PACE_S:
            say(f"!! --pace 는 {PACE_S} 초 이상이어야 해요")
            return 1
        return main_small(a)
    ap = argparse.ArgumentParser(description="한국 무상증자 시드를 다음 일별 시세로 다시 만들어요 (파이프라인의 규칙 그대로)")
    ap.add_argument("--data", required=True, nargs="+", action="extend",
                    help="발행본의 data.json 하나 이상 (국내 종목 코드 · 읽기만 · 여럿이면 국내 종목의 합집합 · 맨 앞이 기준)")
    ap.add_argument("--cache", required=True, help="받은 응답을 둘 폴더 (저장소 밖 · 다시 돌리면 받아 둔 것은 다시 받지 않아요)")
    ap.add_argument("--start", default=F.SPLITS_FROM, help="권리락 날의 처음 (기본 2016-01-01 · SPLITS_FROM 앞은 로더가 받지 않아요)")
    ap.add_argument("--end", required=True, help="권리락 날의 끝 (data/kr_bonus_seed.csv 의 첫날 앞날)")
    ap.add_argument("--out", required=True, help="쓸 시드 파일")
    ap.add_argument("--rows", type=int, default=None, help="한 번에 받을 줄 수 (기본: 시작일 앞 45일부터 오늘까지의 평일 수)")
    ap.add_argument("--pace", type=float, default=PACE_S, help="요청 사이 최소 초 (기본 0.5)")
    a = ap.parse_args(argv)
    if not (F._kr_day(a.start) and F._kr_day(a.end) and F.SPLITS_FROM <= a.start <= a.end) or a.pace < PACE_S:
        say(f"!! --start · --end 는 {F.SPLITS_FROM} 부터의 날짜 (start ≤ end) · --pace 는 {PACE_S} 초 이상이어야 해요")
        return 1
    datas = []
    for p in a.data:
        with open(p, encoding="utf-8") as f:
            datas.append(json.load(f))
    data = datas[0]
    codes, knx, extra = codes_union(datas)
    if CAL_CODE not in codes:
        say(f"!! 거래일을 정할 {CAL_CODE} 이 발행본에 없어요 — 멈춰요")
        return 2
    today = F.today_kst()
    rows = a.rows or rows_needed(a.start, today)
    pubs = sorted({str(d.get("asOf")) for d in datas})
    src = (f"발행본 {data.get('asOf')} (pxDate {data.get('pxDate')})" if len(datas) == 1 else
           f"발행본 {len(datas)}개 ({pubs[0]} ~ {pubs[-1]} · 기준 {data.get('asOf')} pxDate {data.get('pxDate')})")
    uni = " 합집합" if len(datas) > 1 else ""
    say(f"· 한국 무상증자 시드: {src} 의 국내 종목{uni} {len(codes) + len(knx):,} 중 다음에서 읽을 "
        f"{len(codes):,} (코넥스 {len(knx):,}은 다음에 없어요) · 권리락 날 {a.start} ~ {a.end} · 종목마다 {rows:,}줄 한 번")
    if len(datas) > 1:
        say(f"· 기준 발행본 {data.get('asOf')} 에 없고 다른 발행본에만 있는 종목 {len(extra):,} (시가총액 경계에서 들고 난 종목 · 함께 읽어요): "
            + (", ".join(extra) if extra else "없음"))
    order = [CAL_CODE] + [c for c in codes if c != CAL_CODE]
    got, st = fetch_all(order, a.cache, rows, pace=a.pace)
    say(f"{'  !! ' if st['dead'] or st['bad'] or st['stop'] else '· '}다음 일별 시세: 종목 {len(codes):,} 중 읽음 {len(got):,} (새로 받음 {st['read']:,} · 받아 둔 것 "
        f"{st['cached']:,}) · 다음에 없음 (HTTP 400 · 404) {len(st['dead']):,}" + (f": {', '.join(st['dead'][:20])}" if st["dead"] else "")
        + f" · 받지 못함 {len(st['bad']):,}" + (": " + ", ".join(f"{c} ({w})" for c, w in st["bad"][:10]) if st["bad"] else "")
        + (f" · 멈춤: {st['stop']} (묻지 못한 {len(st['left']):,})" if st["stop"] else ""))
    if st["stop"] or st["bad"]:
        say("  !! 받지 못한 종목이 있어 시드를 쓰지 않아요 (빠진 종목의 무상증자가 조용히 빠지지 않게) — 잠시 뒤 같은 명령으로 다시 돌리면 받지 못한 종목만 다시 받아요")
        return 2
    short = [c for c in codes if c in got and not covers(got[c], a.start, rows)]
    if short:
        say(f"  !! 시작일 {a.start} 앞까지 줄이 닿지 않은 종목 {len(short):,} (그 앞 무상증자는 이 파일에 없어요 — --rows 를 늘려 다시 돌리세요): "
            + ", ".join(short[:20]))
        return 2
    late = late_starts(got, codes, a.start)
    if late:
        say(f"  !! 다음 줄이 시작일 {a.start} 뒤에야 시작하는 종목 {len(late):,} — 그 종목의 {a.start} ~ 첫날 앞 (상장 전 · 코넥스 시절 · 다음에 옛 줄이 "
            "없음) 의 무상증자는 이 파일이 보지 못해요 (코드 첫날): " + ", ".join(f"{c} {f}" for c, f in late))
    cal = sorted(d.isoformat() for d in F.daum_rows_by_day(got[CAL_CODE]))
    far = []
    cands, stats, miss, err = build(got, codes, cal, a.start, a.end, far)
    if err:
        say(f"  !! 무상증자 두 날을 짝짓다 멈춘 종목 {len(err):,} — 시드를 쓰지 않아요: " + ", ".join(err[:10]))
        return 2
    y0, y1 = a.start[:4], a.end[:4]
    win = lambda cnt: collections.Counter({y: n for y, n in cnt.items() if y0 <= str(y) <= y1})   # noqa: E731
    say(f"· 줄 (해마다 · {y0} ~ {y1}): {by_year(win(stats['rows']))}")
    say(f"· 전일 종가 칸이 빈 줄 (해마다 · 기준가는 종가 − 전일 대비로 읽어요 · daum_base): {by_year(win(stats['noPrev']))}")
    nb = win(stats["noBase"]) + win(stats["noShr"])
    say(f"{'  !! ' if nb else '· '}기준가를 읽을 수 없는 줄 (해마다 · 그 날의 권리락은 찾지 못해요): {by_year(win(stats['noBase']))} · 상장주식수가 없는 줄: "
        f"{by_year(win(stats['noShr']))}")
    ys = collections.Counter(c["d"][:4] for c in cands)
    say(f"· 찾은 무상증자 {len(cands):,} (종목 {len({c['t'] for c in cands}):,}) — 권리락 해마다: {by_year(ys)}")
    say(f"{'  !! ' if far else '· '}권리락 날과 상장일이 {MAX_GAP} 거래일 넘게 떨어져 무상증자로 보지 않은 짝 {len(far):,}"
        + (" (다른 일과 우연히 맞았을 수 있어요 — 공시를 보세요): " + ", ".join(f"{t} {d} → {dl} ({g} 거래일)" for t, d, dl, g in far) if far else ""))
    F.kr_bonus_miss_log(miss, f"시드 {a.start} ~ {a.end}")
    head = [f"# 한국 무상증자 후보 (시세 쪽 증거) — 권리락 날 {a.start} ~ {a.end} · {today.isoformat()} 에 tools/kr_bonus_seed.py 로 한 번 읽었어요 (RUNBOOK "
            "'한국 주식 분할' 의 무상증자 · '2016 시드').",
            f"# 출처: 다음(Daum) 일별 시세 finance.daum.net/api/quote/A{{코드}}/days (수정하지 않은 값 · 공식 종가 · 전일 종가(=KRX 기준가) · 전일 대비 · "
            f"상장주식수), {src} 의 국내 종목{uni} {len(codes):,}개 (다음에 없는 코넥스 {len(knx):,}개 빼고) · 종목마다 "
            f"{rows:,}줄 · 거래일은 삼성전자 {CAL_CODE} 의 날짜. 전일 종가 칸이 빈 줄 (2024-06 앞의 다음 줄은 모두) 의 기준가는 종가 − 전일 대비 (daum_base). "
            f"권리락 날과 상장일이 {MAX_GAP} 거래일 넘게 떨어진 짝은 빼요 ({len(far):,}). 다음 줄이 시작일 뒤에야 시작하는 종목 {len(late):,}개는 그 앞 해를 보지 "
            "못했어요 (상장 전 · 코넥스 시절).",
            "# 규칙 = 파이프라인의 kr_bonus_pairs 그대로 (data/kr_bonus_seed.csv 와 같아요). 이 파일은 시세 후보일 뿐이에요 — 줄은 DART 무상증자 결정과 세 확인이 "
            "맞을 때만. 확인을 기다리는 동안 그 전에 산 보유 종목은 2.0 이 합계에서 빼요 (splitsKr.hold 의 bwait).",
            f"# 줄 {len(cands):,} · 종목 {len({c['t'] for c in cands}):,}. data/kr_bonus_seed.csv 와 겹치는 (종목, 권리락 날) 이 있으면 파이프라인이 이 파일을 받지 않아요."]
    n = write_seed(a.out, cands, head)
    say(f"· 시드를 썼어요: {a.out} ({n:,}줄 · 다시 읽어 같아요)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
