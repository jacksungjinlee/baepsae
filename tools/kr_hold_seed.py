# -*- coding: utf-8 -*-
"""어느 목록에도 없는 한국 주식 수 사건 찾기 — tools/kr_hold_seed.py (2026-12-09 · RUNBOOK '한국 주식 분할' Holdings 의 odd)
──────────────────────────────────────────────────────────────
다음(Daum) 일별 시세 (수정하지 않은 값: 공식 종가 · KRX 기준가 · 상장주식수 · 거래량) 를 종목마다 한 번 받아, 파이프라인의 규칙 그대로
(fetch_data.kr_hold_odd_find — 규칙의 두 번째 사본은 없어요: 받기는 fetch_data._fetch_daum_days, 읽기는 daum_rows_by_day → kr_hold_odd_seq) 주주의
주식 수가 바뀌었을 사건 후보를 찾고, 이미 어느 목록에 있는 것 (같은 종목 ± KR_HOLD_NEAR_DAYS 일: 발행본의 splits · splitsKr 의 줄 · 영수증의 날 · 고정 표 ·
nofile · hold · out · 무상증자 목록, 분할 시드 · 무상증자 시드, KR_HOLD_MANUAL · KR_HOLD_NO_EFFECT · 고정 표, 이 시드 data/kr_hold_seed.csv, 사람이 이미
'사건이 아님' 으로 판정한 tools/kr_hold_seed_no.csv) 을 빼고 남은 것을 사람이 판정하도록 보여 줘요.

사람이 판정하는 법 (RUNBOOK): DART 공시 목록 (그 날 앞 200일 ~ 뒤 30일 · 주요사항보고서 · 거래소 공시) 에서 회사분할결정 · 분할합병결정 (인적분할이면
spin) · 감자결정 (회생 · 워크아웃이면 restructure · 아니면 reduce — 자기주식 소각 · 액면가만 줄인 감자는 주주의 주식 수가 그대로예요) · 주식병합결정 (merge)
· 주식분할결정 (split) · 무상증자결정 · 주식배당결정 (bonus) 을 찾아요. 주주의 주식 수가 바뀌었으면 --accept 로 시드에 적고, 그대로면 (코넥스 → 코스닥 이전상장
공모 · 유상증자 권리락 + 신주 상장 · 거래 재개) tools/kr_hold_seed_no.csv 에 한 줄 적어요. 모르겠으면 unclear 로 시드에 (안전한 쪽).

규칙이 잡는 것과 사람이 봐야 하는 것 (2026-12-09 리뷰):
- 잡아요: 상장주식수가 3% 이상 바뀌고 KRX 기준가가 앞 종가에서 0.5% 이상 움직인 날 (같은 날 · 5줄 안의 두 날 · 기준가를 숨긴 날) 중 그 앞이 거래정지
  (3줄 이상) 인 것 · 거래정지 뒤 주식 수만 3% 이상 줄고 기준가는 그대로인 날 (flat · 분할합병 · 인적분할 · 유상감자에서 KRX 가 기준가를 거의 바꾸지 않았어요).
- flat 후보 중 차등감자 (최대주주 · 특수관계인의 주식만 줄여요 — 진흥기업 2017 · 케이에스피 2017 · 시큐레터 2025) 는 주주의 사건이 아니에요: 감자결정의
  감자방법 (cr_mth) 을 읽고 사람이 판정해요 (모든 주주가 같은 비율이면 시드 · 최대주주만이면 판정 목록).
- 못 잡아요 (사람이 따로): 주식배당 — 배당락 (12월) 에 기준가만 내려가고 새 주식은 주총 뒤 (3 ~ 4월) 에 상장돼요. 두 날이 5줄보다 멀어 규칙이 짝짓지
  못해요 (영풍 2024-12-27 → 2025-04-25 · 시드에 bonus 로 손으로 적어요 · 두 날은 KR_HOLD_ODD_BONUS_DAYS 안). 거래정지 없이 일어난 사건 · 코넥스 시절의
  사건 · 다음 줄이 시작하기 전의 사건 · 3% 미만의 사건도 이 도구가 보지 못해요.

크게 남기는 것 (수와 함께): 읽은 종목 · 다음에 없는 종목 · 받지 못한 종목 · 다음 줄이 시작일 뒤에야 시작하는 종목 · 후보 (거래정지 조건을 지난 것 · 그 밖)
· 목록에 있는 것의 출처별 수 · 시드 줄 중 시세 규칙이 다시 찾지 못한 줄 · 숫자가 다음과 다른 줄.
멈추는 것 (쓰지 않아요): 받지 못한 종목이 남음 · --accept 의 사건이 오늘 찾은 후보가 아님 · 기준가를 읽을 수 없음 · 다시 읽은 시드가 다름.

쓰는 법 (세션에서 · 받아 둔 것이 없는 종목만 네트워크 · 초당 2회 이하 · 받은 파일은 저장소 밖 폴더에):
  python tools/kr_hold_seed.py --data DIR/data.json --cache DIR/daum                 # 사람이 판정할 후보 (거래정지 조건을 지난 것)
  python tools/kr_hold_seed.py --data DIR/data.json --cache DIR/daum --all           # 거래정지 조건 밖의 후보도 (감사의 197건 꼴)
  python tools/kr_hold_seed.py --data DIR/data.json --cache DIR/daum --accept 003550:2021-05-27:spin:20210311000768
--end: 사건 날의 끝 (기본: 발행본의 pxDate) · --halt 0: 거래정지 조건 없이 · --ignore-seed: 이 시드와 판정 목록을 목록으로 치지 않아요 (감사 다시 하기) ·
--bonus-seed: 무상증자 시드를 더 (머지 전 파일 · 여럿).
종료 코드: 0 · 2 멈췄어요 (쓰지 않았어요) · 1 쓰는 법이 틀렸어요.
"""
import argparse
import collections
import csv
import datetime as dt
import gzip
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402

PACE_S = 0.5            # 요청 사이 최소 초 (tools/kr_bonus_seed.py 와 같아요)
STOP_STREAK = 5         # 연달아 이만큼 받지 못하면 멈춰요
STOP_429 = 3            # 429 로 받지 못한 종목이 이만큼이면 멈춰요
BACK_DAYS = 45          # 시작일 앞 이 날수부터 받아요 (시작일의 사건에 앞 거래일 · 거래정지 줄이 있게)
DEAD_HTTP = ("HTTP 400", "HTTP 404")   # 다음에 없는 종목 (코넥스 등)
NO_PATH = os.path.join(ROOT, "tools", "kr_hold_seed_no.csv")
NO_HEAD = ["code", "date", "verdict", "note"]


def say(line):
    print(line, flush=True)


def codes_of(data):
    """발행본 data.json → (다음에서 읽을 국내 종목 코드 [정렬], 코넥스 코드 [정렬]) (tools/kr_bonus_seed.py 와 같아요)."""
    kr = [s for s in (data or {}).get("stocks") or [] if isinstance(s, dict) and s.get("cls") == "kr" and F.kr_split_code(s.get("t"))]
    knx = sorted({s["t"] for s in kr if F.kr_split_konex(s)})
    return sorted({s["t"] for s in kr} - set(knx)), knx


def rows_needed(start, today):
    """한 번에 받을 줄 수: 시작일 앞 BACK_DAYS 일부터 오늘까지의 평일 수."""
    a = dt.date.fromisoformat(start) - dt.timedelta(days=BACK_DAYS)
    n = (today - a).days + 1
    weeks, rest = divmod(n, 7)
    return weeks * 5 + sum(1 for k in range(rest) if (a + dt.timedelta(days=weeks * 7 + k)).weekday() < 5)


def cache_path(cache, code):
    return os.path.join(cache, f"{code}.json.gz")


def read_cached(cache, code):
    """받아 둔 응답 (JSON) 또는 None (없거나 읽지 못함 — 다시 받아요). tools/kr_bonus_seed.py (#229) 의 캐시와 같은 모양이에요."""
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
    """종목마다 다음 일별 시세 한 번 (받아 둔 것은 다시 받지 않아요) → (got {코드: JSON}, st {read, cached, dead, bad, n429, stop, left}).
    tools/kr_bonus_seed.py (#229) 의 fetch_all 과 같아요."""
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
                st["dead"].append(c)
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


def load_no(path):
    """사람이 '사건이 아님' 으로 판정한 줄 (tools/kr_hold_seed_no.csv) → [{code, date, verdict, note}]. 모양이 틀린 줄이 있으면 RuntimeError."""
    if not path or not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        lines = [ln for ln in f if ln.strip() and not ln.startswith("#")]
    rows = list(csv.reader(lines))
    if not rows or rows[0] != NO_HEAD:
        raise RuntimeError(f"{os.path.basename(path)} 머리줄이 {','.join(NO_HEAD)} 가 아니에요")
    out = []
    for i, r in enumerate(rows[1:], 2):
        if len(r) != 4 or not F.kr_split_code(r[0]) or not F._kr_day(r[1]) or not r[2]:
            raise RuntimeError(f"{os.path.basename(path)} {i}번째 줄: {','.join(r)[:60]}")
        out.append(dict(zip(NO_HEAD, r)))
    return out


HOLD_PASSING = ("dq", "reset")      # 발행본 hold 중 하루 이틀 머무는 출처 (다음 대기 · 상장을 기다리는 권리락): 목록으로 치지 않아요 (그 사건이 아직 판정 전이에요)


def known_lists(data, extra_bonus=(), seed=None, no=None, ignore_seed=False):
    """같은 종목 ± KR_HOLD_NEAR_DAYS 일 안이면 '이미 목록에 있음' 으로 볼 날들 → {코드: [(날짜, 출처)]}. 발행본 · 파이프라인의 표 · 시드 파일들.
    발행본 hold 중 HOLD_PASSING (dq · reset) 은 치지 않아요 · ignore_seed 면 발행본의 hold:odd (이 시드에서 온 줄) 도 치지 않아요 (2026-12-09 리뷰)."""
    sk = (data or {}).get("splitsKr") or {}
    known = collections.defaultdict(list)

    def add(t, d, src):
        if F.kr_split_code(t) and F._kr_day(d):
            known[t].append((d, src))

    for x in sk.get("rows") or []:
        add(x[0], x[1], "row")
        rc = x[6] if len(x) > 6 and isinstance(x[6], dict) else {}
        for k in ("dl", "dShr", "dPx", "dx", "dr"):
            add(x[0], rc.get(k), "row")
    for x in (data or {}).get("splits") or []:
        add(x[0], x[1], "splits")
    for x in sk.get("fixed") or []:
        add(x[0], x[1], "fixed")
    for x in sk.get("nofile") or []:
        add(x[0], x[1], "nofile")
        if len(x) > 4:
            add(x[0], x[4], "nofile")
    for x in sk.get("hold") or []:
        if isinstance(x, list) and len(x) >= 3 and x[2] not in HOLD_PASSING and not (ignore_seed and x[2] == "odd"):
            add(x[0], x[1], f"hold:{x[2]}")
    for x in sk.get("out") or []:
        add(x[0], x[1], "out")
    bon = sk.get("bonus") or {}
    for key in ("new", "held", "rec", "out", "fail"):
        for x in bon.get(key) or []:
            if isinstance(x, list) and len(x) >= 2:
                add(x[0], x[1], f"bonus.{key}")
                rc = x[6] if len(x) > 6 and isinstance(x[6], dict) else {}
                for k in ("dx", "dl", "dr"):
                    add(x[0], rc.get(k), f"bonus.{key}")
    for c in F.load_kr_split_seed():
        add(c["t"], c["d"], "splitSeed")
        add(c["t"], c.get("dp"), "splitSeed")
    for path in [F.KR_BONUS_SEED_PATH] + list(extra_bonus or ()):
        for c in F.load_kr_bonus_seed(path):
            add(c["t"], c["d"], "bonusSeed")
            add(c["t"], c.get("dl"), "bonusSeed")
    for t, d in F.KR_HOLD_MANUAL:
        add(t, d, "manual")
    for t, d in F.KR_HOLD_NO_EFFECT:
        add(t, d, "noEffect")
    for t, d in list(F.KR_SPLIT_OVERRIDES) + [k for k in F.SPLIT_OVERRIDES if isinstance(k, tuple)]:
        add(t, d, "override")
    for c in seed or []:
        add(c["t"], c["d"], "oddSeed")
        add(c["t"], c.get("dp"), "oddSeed")
    for r in no or []:
        add(r["code"], r["date"], "judgedNo")
    return known


def match(known, t, days):
    """그 종목의 목록 날 중 days 의 어느 날과 ± KR_HOLD_NEAR_DAYS 안인 것의 출처 [정렬]."""
    out = set()
    for d in days:
        if not F._kr_day(d):
            continue
        a = dt.date.fromisoformat(d)
        for k, src in known.get(t, ()):
            if abs((dt.date.fromisoformat(k) - a).days) <= F.KR_HOLD_NEAR_DAYS:
                out.add(src)
    return sorted(out)


def find_all(got, codes, start, end, halt):
    """받은 응답 → ({코드: [후보]}, 멈춘 종목 [글]). 종목마다 kr_hold_odd_find (규칙은 파이프라인의 것)."""
    out, err = {}, []
    for c in codes:
        if c not in got:
            continue
        try:
            out[c] = F.kr_hold_odd_find(F.kr_hold_odd_seq(F.daum_rows_by_day(got[c])), start, end, zmin=halt)
        except Exception as e:
            err.append(f"{c} ({type(e).__name__}: {str(e)[:40]})")
    return out, err


def paired_ok(rows, c):
    """손으로 짝지은 시드 줄 (주식배당: 배당락의 날 dp · 새 주식이 상장된 날 d) 이 다음 줄과 맞는지 (순수 함수): dp 의 기준가 = base · dp 앞 거래일 종가 = close ·
    d 앞 거래일 · d 의 상장주식수 = sa · sb."""
    ks = sorted(rows)
    day = {k.isoformat(): i for i, k in enumerate(ks)}
    i, j = day.get(c["d"]), day.get(c["dp"])
    if not i or not j:
        return False
    a, b, p, q = rows[ks[i - 1]], rows[ks[i]], rows[ks[j - 1]], rows[ks[j]]
    return (F._fin(a.get("listedSharesCount")), F._fin(b.get("listedSharesCount")), F._fin(p.get("tradePrice")), F.daum_base(q)) \
        == (c["sa"], c["sb"], c["close"], c["base"])


def _num(v):
    return str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)


def seed_line(t, e, kind, rc=""):
    """후보 → 시드 파일 한 줄 (KR_HOLD_ODD_HEAD 의 아홉 칸). 기준가를 읽을 수 없으면 None."""
    if e.get("base") is None:
        return None
    return ",".join([t, e["d"], e.get("dp") or "", _num(e["close"]), _num(e["base"]), _num(e["sa"]), _num(e["sb"]), kind, rc or ""])


def write_seed(path, new_lines, today):
    """시드 파일에 줄을 더해요 (머리말 '#' 줄은 그대로 · 줄은 코드 · 날짜 순). 임시 파일을 load_kr_hold_odd 로 다시 읽어 (코드, 날짜) 가 앞 + 새 것과 같을
    때만 제자리에 놓아요 → 다시 읽은 줄 수. 다르면 RuntimeError (쓰지 않아요)."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    head = [ln for ln in lines if ln.startswith("#")]
    body = [ln for ln in lines if ln.strip() and not ln.startswith("#")]
    if not body or body[0].strip() != F.KR_HOLD_ODD_HEAD:
        raise RuntimeError(f"{path} 머리줄이 {F.KR_HOLD_ODD_HEAD} 가 아니에요")
    old = F.load_kr_hold_odd(path, today=today)
    rows = sorted(body[1:] + list(new_lines), key=lambda ln: tuple(ln.split(",")[:2]))
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(head + [F.KR_HOLD_ODD_HEAD] + rows) + "\n")
    try:
        back = F.load_kr_hold_odd(tmp, today=today)
        want = sorted([(c["t"], c["d"]) for c in old] + [tuple(ln.split(",")[:2]) for ln in new_lines])
        if sorted((c["t"], c["d"]) for c in back) != want:
            raise RuntimeError(f"다시 읽은 줄이 달라요 ({len(back):,} ≠ {len(want):,})")
    except Exception:
        os.remove(tmp)
        raise
    os.replace(tmp, path)
    return len(back)


def show(t, e, name, known=None):
    X = e["sb"] / e["sa"]
    P = (e["base"] / e["close"]) if e.get("base") and e.get("close") else float("nan")
    return (f"{t} {name[:10]:<10} {e['d']}" + (f" (기준가 {e['dp']})" if e.get("dp") else "") + f" {e['how']:<6} 주식 수 ×{X:.4f} · 기준가 ÷ 앞 종가 "
            f"{P:.4f} · 거래정지 {e['z']}줄" + (" · 코넥스 이전상장처럼" if e.get("kx") else "") + f" · 종가 {_num(e['close'])} → 기준가 "
            f"{_num(e['base']) if e.get('base') is not None else '(읽을 수 없음)'} · 주식 수 {_num(e['sa'])} → {_num(e['sb'])}"
            + (f" · 목록: {', '.join(known)}" if known else ""))


def parse_accept(xs):
    """--accept 코드:날짜:종류[:접수번호] → [(코드, 날짜, 종류, 접수번호)] (틀리면 ValueError)."""
    out = []
    for x in xs or []:
        p = x.split(":")
        if len(p) not in (3, 4) or not F.kr_split_code(p[0]) or not F._kr_day(p[1]) or p[2] not in F.KR_HOLD_ODD_KINDS \
                or (len(p) == 4 and p[3] and not F._RCPT.match(p[3])):
            raise ValueError(x)
        out.append((p[0], p[1], p[2], p[3] if len(p) == 4 else ""))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="어느 목록에도 없는 한국 주식 수 사건 후보를 다음 일별 시세로 찾아요 (파이프라인의 규칙 그대로)")
    ap.add_argument("--data", required=True, help="발행본의 data.json (국내 종목 · 목록 · 읽기만)")
    ap.add_argument("--cache", required=True, help="받은 응답을 둘 폴더 (저장소 밖 · tools/kr_bonus_seed.py 와 같은 모양)")
    ap.add_argument("--start", default=F.SPLITS_FROM, help="사건 날의 처음 (기본 2016-01-01)")
    ap.add_argument("--end", default=None, help="사건 날의 끝 (기본: 발행본의 pxDate)")
    ap.add_argument("--halt", type=int, default=F.KR_HOLD_ODD_HALT, help=f"그 앞 거래정지 줄 수 하한 (기본 {F.KR_HOLD_ODD_HALT} · 0 이면 조건 없이)")
    ap.add_argument("--all", action="store_true", help="거래정지 조건 밖의 후보 · 코넥스 이전상장처럼 보이는 것도 보여요")
    ap.add_argument("--ignore-seed", action="store_true", help="이 시드와 판정 목록을 목록으로 치지 않아요 (감사 다시 하기)")
    ap.add_argument("--bonus-seed", nargs="*", default=[], help="무상증자 시드 파일을 더 (data/kr_bonus_seed.csv 밖 · 예: 머지 전 2016 시드)")
    ap.add_argument("--seed", default=F.KR_HOLD_ODD_PATH, help="시드 파일 (기본 data/kr_hold_seed.csv)")
    ap.add_argument("--no", default=NO_PATH, help="사람이 '사건이 아님' 으로 판정한 줄 (기본 tools/kr_hold_seed_no.csv)")
    ap.add_argument("--accept", nargs="*", default=[], help="시드에 적을 후보 코드:날짜:종류[:접수번호] (오늘 찾은 후보만)")
    ap.add_argument("--json", default=None, help="찾은 후보를 모두 이 파일에 (사람이 볼 표 · 감사 다시 하기)")
    ap.add_argument("--pace", type=float, default=PACE_S, help="요청 사이 최소 초 (기본 0.5)")
    a = ap.parse_args(argv)
    try:
        accept = parse_accept(a.accept)
    except ValueError as e:
        say(f"!! --accept 는 코드:날짜:종류[:접수번호] (종류 {' · '.join(F.KR_HOLD_ODD_KINDS)}) 여야 해요: {e}")
        return 1
    with open(a.data, encoding="utf-8") as f:
        data = json.load(f)
    end = a.end or str(data.get("pxDate") or "")
    if not (F._kr_day(a.start) and F._kr_day(end) and F.SPLITS_FROM <= a.start <= end) or a.pace < PACE_S or a.halt < 0:
        say(f"!! --start · --end 는 {F.SPLITS_FROM} 부터의 날짜 (start ≤ end) · --pace 는 {PACE_S} 초 이상 · --halt 는 0 이상이어야 해요")
        return 1
    cache = os.path.realpath(a.cache)
    if cache == ROOT or cache.startswith(os.path.realpath(ROOT) + os.sep):
        say(f"!! --cache 는 저장소 밖 폴더여야 해요 (받은 시세가 커밋되지 않게): {a.cache}")
        return 1
    today = F.today_kst()
    codes, knx = codes_of(data)
    names = {s.get("t"): s.get("nk") or s.get("n") or "" for s in data.get("stocks") or [] if isinstance(s, dict)}
    rows = rows_needed(a.start, today)
    say(f"· 어느 목록에도 없는 주식 수 사건: 발행본 {data.get('asOf')} (pxDate {data.get('pxDate')}) 의 국내 종목 {len(codes) + len(knx):,} 중 다음에서 읽을 "
        f"{len(codes):,} (코넥스 {len(knx):,}은 다음에 없어요) · 사건 날 {a.start} ~ {end} · 거래정지 {a.halt}줄 이상")
    got, st = fetch_all(codes, a.cache, rows, pace=a.pace)
    say(f"{'  !! ' if st['dead'] or st['bad'] or st['stop'] else '· '}다음 일별 시세: 종목 {len(codes):,} 중 읽음 {len(got):,} (새로 받음 {st['read']:,} · 받아 둔 것 "
        f"{st['cached']:,}) · 다음에 없음 {len(st['dead']):,}" + (f": {', '.join(st['dead'][:20])}" if st["dead"] else "")
        + f" · 받지 못함 {len(st['bad']):,}" + (": " + ", ".join(f"{c} ({w})" for c, w in st["bad"][:10]) if st["bad"] else "")
        + (f" · 멈춤: {st['stop']} (묻지 못한 {len(st['left']):,})" if st["stop"] else ""))
    if st["stop"] or st["bad"]:
        say("  !! 받지 못한 종목이 있어 멈춰요 (그 종목의 사건이 조용히 빠지지 않게) — 같은 명령으로 다시 돌리면 받지 못한 종목만 다시 받아요")
        return 2
    first = {c: min(F.daum_rows_by_day(got[c]), default=None) for c in got}
    late = sorted((c, d.isoformat() if d else None) for c, d in first.items() if d is None or d.isoformat() > a.start)
    if late:
        say(f"  !! 다음 줄이 시작일 {a.start} 뒤에야 시작하는 종목 {len(late):,} — 그 앞 (상장 전 · 코넥스 시절) 의 사건은 이 도구가 보지 못해요: "
            + ", ".join(f"{c} {d or '줄 없음'}" for c, d in late[:30]) + (" …" if len(late) > 30 else ""))
    found, err = find_all(got, codes, a.start, end, a.halt)
    if err:
        say(f"  !! 후보를 찾다 멈춘 종목 {len(err):,} — 멈춰요: " + ", ".join(err[:10]))
        return 2
    seed = [] if a.ignore_seed else F.load_kr_hold_odd(a.seed, today=today)
    no = [] if a.ignore_seed else load_no(a.no)
    known = known_lists(data, a.bonus_seed, seed, no, ignore_seed=a.ignore_seed)
    allc = [(t, e) for t in sorted(found) for e in found[t]]
    by_src, new, rest = collections.Counter(), [], []
    for t, e in allc:
        k = match(known, t, [e["d"], e.get("dp")])
        e["known"] = k
        for s in k:
            by_src[s.split(":")[0]] += 1
        if not k:
            (new if e["hit"] else rest).append((t, e))
    say(f"· 후보 {len(allc):,} (종목 {len({t for t, _ in allc}):,} · 같은 날 {sum(1 for _, e in allc if e['how'] == 'same'):,} · 두 날 "
        f"{sum(1 for _, e in allc if e['how'] == 'pair'):,} · 기준가를 숨긴 날 {sum(1 for _, e in allc if e['how'] == 'hidden'):,}) · 규칙을 지남 (거래정지 · 코넥스 "
        f"이전상장 아님) {sum(1 for _, e in allc if e['hit']):,} · 이미 목록에 있음 {sum(1 for _, e in allc if e['known']):,} (출처별: "
        + " · ".join(f"{k} {n:,}" for k, n in sorted(by_src.items())) + ")")
    say(f"{'  !! ' if new else '· '}사람이 판정할 새 후보 (어느 목록에도 없고 규칙을 지남) {len(new):,}" + (":" if new else ""))
    for t, e in new:
        say("    " + show(t, e, names.get(t, "")))
    if a.all:
        say(f"· 규칙 밖 (거래정지 {a.halt}줄 미만 · 코넥스 이전상장처럼 보임) 이고 어느 목록에도 없는 후보 {len(rest):,}" + (":" if rest else ""))
        for t, e in rest:
            say("    " + show(t, e, names.get(t, "")))
    # 시드 줄을 시세로 다시 봐요: 규칙이 다시 찾는지 (거래정지 조건과 상관없이) · 숫자가 같은지
    if seed:
        any_of = {}
        for t in {c["t"] for c in seed}:
            if t in got:
                for e in F.kr_hold_odd_find(F.kr_hold_odd_seq(F.daum_rows_by_day(got[t])), F.SPLITS_FROM, end, zmin=0):
                    any_of[(t, e["d"])] = e
        gone, diff, hand = [], [], 0
        for c in seed:
            e = any_of.get((c["t"], c["d"]))
            if c["t"] not in got:
                continue
            if e is not None and ((e.get("dp") or None), e["close"], e.get("base"), e["sa"], e["sb"]) == (c["dp"], c["close"], c["base"], c["sa"], c["sb"]):
                continue
            if c["kind"] == "bonus" and c["dp"] and paired_ok(F.daum_rows_by_day(got[c["t"]]), c):
                hand += 1                   # 손으로 짝지은 bonus (권리락 · 배당락의 날과 새 주식 상장 날이 5줄보다 멀어요): 두 날의 줄이 숫자와 같아요
            elif e is None:
                gone.append(f"{c['t']} {c['d']}")
            else:
                diff.append(f"{c['t']} {c['d']}")
        unread = sorted({c["t"] for c in seed} - set(got))
        say(f"{'  !! ' if gone or diff or unread else '· '}시드 {len(seed):,}줄을 다음 시세로 다시 봤어요 (규칙이 짝짓지 못하는 bonus {hand:,}줄은 두 날의 줄을 "
            f"그대로 봤어요): 규칙이 다시 찾지 못함 {len(gone):,}"
            + (f" ({', '.join(gone[:20])})" if gone else "") + f" · 숫자가 다름 {len(diff):,}" + (f" ({', '.join(diff[:20])})" if diff else "")
            + f" · 오늘 다음에서 읽지 않은 종목 {len(unread):,}" + (f" ({', '.join(unread[:20])} — 오늘 목록에 없으면 파이프라인도 싣지 않아요)" if unread else ""))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump([{"t": t, **e} for t, e in allc], f, ensure_ascii=False, indent=0)
        say(f"· 찾은 후보를 모두 썼어요: {a.json} ({len(allc):,})")
    if accept:
        pool = {(t, e["d"]): e for t, e in allc}
        lines, bad = [], []
        for t, d, kind, rc in accept:
            e = pool.get((t, d))
            if e is None:
                bad.append(f"{t} {d} (오늘 찾은 후보가 아니에요 — 날짜 = 주식 수가 바뀐 날)")
            elif e["known"] and e["known"] != ["judgedNo"]:
                bad.append(f"{t} {d} (이미 목록에 있어요: {', '.join(e['known'])})")
            elif seed_line(t, e, kind, rc) is None:
                bad.append(f"{t} {d} (기준가를 읽을 수 없어요 — 다음 줄에 기준가 칸이 없고 그날 거래가 있었어요: KR_HOLD_MANUAL 로 사람이 적어요)")
            else:
                lines.append(seed_line(t, e, kind, rc))
        if bad:
            say("  !! 시드에 적지 않아요 (하나라도 틀리면 아무것도 쓰지 않아요): " + " · ".join(bad))
            return 2
        try:
            n = write_seed(a.seed, lines, today)
        except Exception as e:
            say(f"  !! 시드에 적지 않았어요 (다시 읽은 파일이 틀려요 — 같은 사건이 이미 있거나 줄이 틀려요): {type(e).__name__}: {str(e)[:160]}")
            return 2
        say(f"· 시드에 {len(lines):,}줄을 더했어요: {a.seed} (모두 {n:,}줄 · 다시 읽어 같아요) — 판정 목록 (tools/kr_hold_seed_no.csv) 에 같은 사건이 있으면 지우세요")
    return 0


if __name__ == "__main__":
    sys.exit(main())
