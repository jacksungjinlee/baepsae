# -*- coding: utf-8 -*-
"""지배주주 순이익 검사의 한도에 걸린 날 (2026-12-29 · fetch_data.py nio_guard · nio_known · nio_carry_*).

예전에는 새로 걸린 회사가 한도(NIO_CHK_MAX 25곳)를 넘으면 손 목록의 해만 비웠어요: 전날까지 비우던 회사의 틀린 지배주주 순이익이 그날 화면에
다시 나갔고, 그 기록(bad = 손 목록의 해)으로 다음 날도 모두 '새로 걸림'이 되어 한도가 계속 걸렸어요 (오류로 멈춘 날의 기록 err 도 같아요).
이제 한도는 새로 걸린 해만 붙잡아요: 지난 발행본에 이미 걸린 해는 그날도 보통 날처럼 비우고, 한도에 걸린 날 · 오류로 멈춘 날의 기록이
'이미 걸림'을 knownCarry 로 이어 가요 (오류 기록은 NIO_CARRY_MAX_DAYS 거래일까지). 한도 25곳 · 세는 법 · 관문(validate_data.py)은 그대로예요.

비교 기준: 아래 '고정한 예전 코드'는 origin/main 7eb89c72 의 fetch_data.py nio_known · nio_guard 를 한 글자도 바꾸지 않고 옮긴 것이에요
(test_the_frozen_copy_is_unchanged 가 sha256 으로 지켜요). 이 파일의 시험은 새 코드가
  - 한도에 걸리지 않은 날(capped · wide.capped 모두 아님)에는 예전 코드와 똑같이 비우고 (fin · 기록 모두),
  - 한도에 걸린 날에는 예전 코드가 비운 해를 모두 비우고, 그보다 더 비운 해는 모두 지난 기록에 이미 걸린 해이며 (새로 걸린 해는 비우지 않아요),
  - 더 비운 해는 보통 날과 같은 길로 비운다는 것 (E1 · nioMin · nioNa · 필수 종목 · 별도 재무제표)을 여러 만든 경우로 봐요."""
import copy
import datetime as dt
import hashlib
import json
import os
import random
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402

THIS = sys.modules[__name__]

# 고정한 예전 코드가 읽는 이름 (fetch_data 의 것 그대로 · 한도 둘은 cap() 이 F 와 이 모듈에 함께 넣어요)
from fetch_data import (DIV_RANK_MUST, NIO_CHK_BLANK, NIO_CHK_MAX, NIO_CHK_NCI_MAX, NIO_EV_KEY, NIO_HAND_KEY,  # noqa: E402,F401
                        NIO_HAND_WHY, NIO_WIDE_MAX, NIO_WIDE_WHY, _fin, _nio_rule262, collections, log, nio_check,
                        nio_check_wide, nio_minority, nio_wide_suspect, not_won, per_share_count)

FROZEN_SHA256 = "6b79b54b7d4ecebefd76e1236b95ed2224c826587ef086279facb659cd66840e"
FROZEN_FROM = "origin/main 7eb89c72 fetch_data.py: 'def nio_known(prev):' 부터 'def fill_multiples(' 앞까지 (끝의 빈 줄은 빼고)"


# ═══ 고정한 예전 코드 (FROZEN COPY · origin/main 7eb89c72 · 비교 기준이라 고치지 않아요) — 시작 ═══
def nio_known(prev):
    """지난 발행본의 지배주주 순이익 검사 기록(data.json nioChk) → 그때 이미 걸린 해 {종목: {해}} · 기록이 없으면 None (모두 새로 걸린 것으로 세요).
    지난 실행이 한도에 걸렸으면 (capped) 비운 해(bad = corp.json nioChk)만 · 아니면 걸린 해 모두(hy — 비운 해 · 필수 종목이라 남긴 해 · 별도
    재무제표라 비우지 못한 해). (2026-12-17) 더 넓은 검사의 한도에 걸려 비우지 않은 해(wide.held)는 빼요 — 다음 실행에서도 새로 걸린 것으로 세어
    한도에 걸린 채로 남아요 (#262 의 한도처럼 · 검사 쪽 문제가 하루 만에 화면으로 나가지 않게). (순수 함수)"""
    if not isinstance(prev, dict) or prev.get("v") != 1 or prev.get("err") or not isinstance(prev.get("bad"), dict):
        return None
    src = prev["bad"] if prev.get("capped") or not isinstance(prev.get("hy"), dict) else prev["hy"]
    out = {t: {y for y in ys if isinstance(y, int)} for t, ys in src.items() if isinstance(t, str) and isinstance(ys, list)}
    held = prev["wide"].get("held") if isinstance(prev.get("wide"), dict) else None
    for t, ys in (held.items() if isinstance(held, dict) else ()):
        if t in out and isinstance(ys, list):
            out[t] -= {y for y in ys if isinstance(y, int)}
    return out


def nio_guard(kr_stocks, fin_map, pref_shares=None, must=None, blank=None, prev=None):
    """지배주주 순이익 검사 (위 '지배주주 순이익 검사' 설명) — DART 단계 뒤, fill_multiples(EPS · ROE) · unit_guard · build_corp 보다 먼저.
    걸린 해의 fin nio3 를 비우고 (올해면 fin nio · TTM nio 도) fin nioBad = [비운 해의 i] 를 남겨요 (build_corp → corp.json nioChk = 비운 해).
    원화가 아닌 재무제표 · 해외 기업(not_won — 금액을 모두 비우는 회사)은 보지 않아요. 사업연도(fy)를 모르는 회사는 보지 않고 크게 남겨요.
    별도 재무제표 회사(fs OFS)는 걸려도 비우지 않아요: 그 회사의 지배주주 순이익은 회사 전체 순이익(ni) 그대로라 비워도 EPS · ROE 가 바뀌지
    않아요 — noBlank 로 크게 남기고 관문 경고. 한도(NIO_CHK_MAX)는 지난 발행본 기록(prev = 지난 data.json nioChk)에 없던, 새로 걸린 회사만
    세요 (기록이 없으면 모두). 먼저 모두 맞춰 본 뒤에 비워요 (맞춰 보다 멈추면 아무것도 바꾸지 않았어요). 반환: data.json nioChk 기록.
    (2026-12-16 · Jack 12-16 저녁 답 A1) 손 목록: nio_hand_mark 가 fin nioHand {i: 줄} 로 표시한 해는 검사가 잡지 않았어도 '걸린 해'예요 (까닭
    "hand" · 같은 길로 비워요: 올해면 소수주주 몫으로 E1 · 비움, 지난 해면 그 해만). 검사가 스스로 잡은 해는 줄에 st "self" 를 적어요 (목록에
    그대로 둬요 · nio_hand_report 가 '·' 줄로 알려요). 사람이 DART 와 맞춰 본 줄이라 한도(NIO_CHK_MAX)에 세지 않고, 한도에 걸린 실행에서도 비워요.
    (2026-12-17 · Jack 12-16 저녁 답 4) 더 넓은 검사(nio_check_wide)가 잡은 해도 '걸린 해'예요 (까닭 NIO_WIDE_WHY · #262 규칙도 잡았으면
    "sum+nomin" 처럼 · 같은 길로 비워요). 이 검사로만 잡은 해는 #262 의 한도에 세지 않고 NIO_WIDE_MAX 에 세요 (넘으면 그 해들만 비우지 않아요 —
    기록 wide.capped · wide.held · 관문 경고 · #262 의 한도와 비우기는 예전과 같아요). 기록 wide = 이 검사의 수 (본 해 · 잡은 해 · #262 규칙은 못 잡은
    해 · 별도 재무제표 · 올해 · 증거가 없어 못 본 곳 · 소수주주 순이익 줄이 0 이라 E1 인 곳).
    (fin_map 을 바꿔요 + 로그)"""
    must = set(DIV_RANK_MUST if must is None else must)
    blank = NIO_CHK_BLANK if blank is None else blank
    known = nio_known(prev)
    cnt = collections.Counter()
    wcnt = collections.Counter()              # (2026-12-17) 더 넓은 검사의 수
    wide_noev = []
    hits, nofy = {}, []
    for s in kr_stocks:
        t = s.get("t")
        fin = fin_map.get(t)
        if s.get("cls") != "kr" or not isinstance(fin, dict) or not isinstance(fin.get("nio3"), list) or not_won(s, fin):
            continue
        fy = s.get("fy")
        if not isinstance(fy, int) or isinstance(fy, bool):
            nofy.append(f"{t} {s.get('nk', '')}".strip())     # 어느 해인지 몰라 비운 해를 corp.json 에 적을 수 없어요 — 보지 않아요
            continue
        r = nio_check(fin, per_share_count(s, pref_shares))
        w = nio_check_wide(fin)               # (2026-12-17) 더 넓은 검사 — #262 규칙과 겹치면 까닭을 '+' 로 이어요
        wcnt["seen"] += len(w["seen"])
        wcnt["skip"] += len(w["skip"])
        ev_x = fin[NIO_EV_KEY].get("x") if isinstance(fin.get(NIO_EV_KEY), dict) else None     # (리뷰 #274 N1) dict 가 아닌 nioEv 에도 멈추지 않게
        if not w["seen"] and nio_wide_suspect(fin) and (not isinstance(ev_x, int) or isinstance(ev_x, bool)):
            wide_noev.append(f"{t} {s.get('nk', '')}".strip())     # 볼 만한데 증거(nioEv · x)가 없어 못 봤어요 (다시 받기 전 · 실패)
        for i, why in w["bad"].items():
            wcnt["hit"] += 1
            wcnt["hitOfs" if fin.get("fs") == "OFS" else "hitCfs"] += 1
            wcnt["hit0" if i == 0 else "hitOld"] += 1
            if i not in r["bad"]:
                wcnt["only"] += 1             # #262 규칙(합계 · 주당이익 부호)은 못 잡은 해
            r["bad"][i] = why if i not in r["bad"] else f"{r['bad'][i]}+{why}"
        hd = fin.get(NIO_HAND_KEY) if isinstance(fin.get(NIO_HAND_KEY), dict) else {}
        for i, row in hd.items():            # (2026-12-16) 손 목록의 해: 검사가 이미 잡았으면 self · 아니면 까닭 hand 로 더해요
            row["st"] = "self" if i in r["bad"] else "hand"
            r["bad"].setdefault(i, NIO_HAND_WHY)
        cnt["co"] += 1
        cnt["ev3" if isinstance(fin.get(NIO_EV_KEY), dict) else "ev1"] += 1
        for k in ("sum", "eps", "none"):
            cnt[k] += len(r[k])
        if r["bad"]:
            ni = fin.get("ni") if isinstance(fin.get("ni"), list) else []
            idx = sorted(r["bad"])
            name = f"{t} {s.get('nk', '')} " + " · ".join(
                f"{fy - i} {r['bad'][i]} (지배주주 {_fin(fin['nio3'][i]):g}억 · 전체 "
                + (f"{_fin(ni[i]):g}억" if i < len(ni) and _fin(ni[i]) is not None else "–") + ")" for i in idx)
            ofs = fin.get("fs") == "OFS"             # 별도 재무제표: nio3 = ni 라 비워도 EPS · ROE 가 그대로예요 — 비우지 않고 크게 남겨요
            keep = 0 in idx and t in must and not ofs   # 필수 종목의 올해는 비우지 않아요 (EPS 기준이 바뀌면 발행이 멈춰요 — 관문 경고)
            do = [] if ofs else [i for i in idx if not (keep and i == 0)]
            new = known is None or not {fy - i for i in idx} <= known.get(t, set())
            # (2026-12-17) 더 넓은 검사로만 잡은 해 (#262 규칙도 손 목록도 아닌 해) — 한도와 비우기에서 #262 를 그대로 두려고 따로 세요
            wonly = [i for i in idx if NIO_WIDE_WHY in r["bad"][i].split("+") and not _nio_rule262(r["bad"][i]) and i not in hd]
            ys_old = {fy - i for i in idx if i not in wonly}
            hits[t] = {"fin": fin, "do": do, "ys": sorted(fy - i for i in do), "keep": keep, "ofs": ofs,
                       "all": sorted(fy - i for i in idx), "new": new, "name": name, "fy": fy,
                       "hand": [i for i in do if i in hd],    # (2026-12-16) 손 목록의 해 (검사도 잡았든 아니든 · 한도와 상관없이 비워요)
                       "wonly": [i for i in do if i in wonly],
                       # #262 의 한도가 보는 '새로 걸림' (더 넓은 검사로만 잡은 해를 빼고 · 예전과 같아요) · 더 넓은 검사의 한도가 보는 것
                       "new262": known is None or not ys_old <= known.get(t, set()),
                       "newWide": bool(wonly) and (known is None or not {fy - i for i in wonly} <= known.get(t, set())),
                       "why": dict(r["bad"]),
                       # (2026-12-16 · Jack E1) 올해를 비울 회사의 소수주주 몫 — 다 본 뒤에 비워요 (리뷰 N1: 비우기 전에 재요)
                       "mm": nio_minority(fin, r["bad"].get(0)) if 0 in do else None}
    new_hits = sorted(t for t, h in hits.items() if h["new"])
    # (2026-12-16) 한도는 검사가 잡은 해가 있는 회사만 세요 — 손 목록으로만 걸린 회사는 사람이 DART 와 맞춰 본 줄이라 검사 쪽 문제의 신호가 아니에요
    # (2026-12-17) #262 의 한도는 #262 규칙(합계 · 주당이익 부호)으로 잡은 해가 있는 회사만 (예전과 같아요) · 더 넓은 검사로만 걸린 회사는 NIO_WIDE_MAX
    n_cap = sum(1 for t, h in hits.items() if h["new262"] and any(_nio_rule262(w) for w in h["why"].values()))
    n_wide = sum(1 for h in hits.values() if h["newWide"])
    capped = n_cap > NIO_CHK_MAX
    wide_capped = n_wide > NIO_WIDE_MAX
    bad_out, mins = {}, {}
    if blank:
        for t, h in sorted(hits.items()):
            # 한도에 걸린 실행: 손 목록의 해만 비워요 · 더 넓은 검사의 한도에만 걸리면 그 검사로만 잡은 해만 남겨요 (#262 는 그대로)
            fin = h["fin"]
            idx = h["hand"] if capped else [i for i in h["do"] if i not in h["wonly"]] if wide_capped else h["do"]
            if not idx:
                continue
            for i in idx:
                fin["nio3"][i] = None
            if 0 in idx:
                fin["nio"] = None             # EPS · ROE 가 이 값을 쓰지 않게 (eps_source · roe_source)
                if isinstance(fin.get("ttm"), dict):
                    fin["ttm"]["nio"] = None  # TTM = 올해 + 올해 누적 − 지난해 같은 분기 누적 (compute_ttm) 이라 함께 비워요
                    fin["ttm"].pop("nioHow", None)
            if idx:
                fin["nioBad"] = idx
                bad_out[t] = sorted(h["fy"] - i for i in idx)
            if 0 in idx:              # (2026-12-16 · Jack E1) 소수주주 몫이 작으면 회사 전체 순이익으로 · 아니면(잴 수 없어도) PER·EPS·ROE 를 비워요
                mm = h["mm"]
                fin["nioMin"] = mm
                if not mm["ok"]:
                    fin["nioNa"] = True       # eps_source · fill_multiples: EPS · PER · ROE 빈 칸 (corp.json nioMin.ok false)
                mins[t] = mm
    kept = sorted(t for t, h in hits.items() if h["keep"]) if blank and not capped else []
    no_blank = {t: h["all"] for t, h in sorted(hits.items()) if h["ofs"]}
    rec = {"v": 1, "on": bool(blank), "co": cnt["co"], "ev3": cnt["ev3"], "ev1": cnt["ev1"],
           "yrs": {"sum": cnt["sum"], "eps": cnt["eps"], "none": cnt["none"]},
           "hit": sorted(hits), "hy": {t: h["all"] for t, h in sorted(hits.items())},
           "new": new_hits, "old": len(hits) - len(new_hits), "prev": known is not None,
           "bad": dict(sorted(bad_out.items())), "kept": kept, "noBlank": no_blank, "nofy": len(nofy),
           "capped": capped, "max": NIO_CHK_MAX,
           "min": {t: mm["pct"] for t, mm in sorted(mins.items())}, "na": sorted(t for t, mm in mins.items() if not mm["ok"]),
           "nciMax": NIO_CHK_NCI_MAX,
           # (2026-12-17) 더 넓은 검사: 본 해 · 잡은 해 (연결 · 별도 · 올해 · 지난 해) · #262 규칙은 못 잡은 해 · 이 검사로만 새로 걸린 회사 · 한도 ·
           # 증거가 없어 못 본 곳 · 소수주주 순이익 줄이 0 이라 E1 인 곳 (pl0)
           "wide": {"v": 1, "seen": wcnt["seen"], "hit": wcnt["hit"], "cfs": wcnt["hitCfs"], "ofs": wcnt["hitOfs"], "fy": wcnt["hit0"],
                    "old": wcnt["hitOld"], "only": wcnt["only"], "new": n_wide, "max": NIO_WIDE_MAX, "capped": wide_capped,
                    "noEv": len(wide_noev), "pl0": sorted(t for t, mm in mins.items() if mm.get("pl0")),
                    # 한도에 걸려 비우지 않은 해 (다음 실행의 nio_known 이 '이미 걸림'으로 세지 않게 — #262 의 한도처럼 걸린 채로 남아요)
                    "held": {t: sorted(h["fy"] - i for i in h["wonly"]) for t, h in sorted(hits.items()) if wide_capped and h["wonly"] and blank}}}
    log(f"{'  !! ' if hits else '· '}지배주주 순이익 검사: {cnt['co']:,}곳 중 어긋남 {len(hits)}"
        + (f" ({', '.join(hits[t]['name'] for t in sorted(hits))})" if hits else "")
        + (f" — 새로 걸린 곳 {len(new_hits)} · 지난 발행본에도 걸린 곳 {len(hits) - len(new_hits)}" if known is not None and hits
           else " — 지난 발행본에 검사 기록이 없어 모두 새로 걸린 것으로 세요" if hits else "")
        + f" · 3년 증거(nioEv) {cnt['ev3']:,}곳 · 예전 캐시라 올해 기본주당이익만 {cnt['ev1']:,}곳 · 본 해: 합계 {cnt['sum']:,} · "
        f"주당이익 부호 {cnt['eps']:,} · 증거가 없어 못 본 해 {cnt['none']:,}")
    if nofy:
        log(f"  !! 지배주주 순이익 검사: 사업연도(fy)를 몰라 보지 않은 곳 {len(nofy)} ({', '.join(nofy[:20])}{'…' if len(nofy) > 20 else ''})")
    # (2026-12-17) 더 넓은 검사 — 늘 한 줄 (잡은 해가 있으면 크게) · 길마다 센 수
    pl0 = sorted(t for t, mm in mins.items() if mm.get("pl0"))
    log(f"{'  !! ' if wcnt['hit'] else '· '}더 넓은 지배주주 순이익 검사 (소수주주를 보이지 않는 해의 지배주주 순이익 = 당기순이익 · 연결 · 별도): "
        f"본 해 {wcnt['seen']:,} · 잡은 해 {wcnt['hit']} (연결 {wcnt['hitCfs']} · 별도 {wcnt['hitOfs']} · 올해 {wcnt['hit0']} · 지난 해 "
        f"{wcnt['hitOld']}) · 그중 #262 규칙(합계 · 주당이익 부호)은 못 잡은 해 {wcnt['only']} · 이 검사로만 새로 걸린 회사 {n_wide} "
        f"(한도 {NIO_WIDE_MAX}) · 어디 몫인지 모르는 신종자본증권이 있어 안 본 해 {wcnt['skip']} · 소수주주 순이익 줄이 0 이라 회사 전체 순이익으로 "
        f"(12-17 규칙) {len(pl0)}" + (f" ({', '.join(pl0)})" if pl0 else ""))
    if wide_noev:
        log(f"  !! 더 넓은 지배주주 순이익 검사: 볼 만한데 3년 증거(nioEv)가 없어 보지 못한 곳 {len(wide_noev)} (다시 받기 전이거나 다시 받지 못했어요 · "
            f"다음 실행에서 이어서 받아요): {', '.join(wide_noev[:20])}{'…' if len(wide_noev) > 20 else ''}")
    if wide_capped:
        log(f"  !! 더 넓은 지배주주 순이익 검사: 이 검사로만 새로 걸린 곳이 {n_wide}곳으로 한도({NIO_WIDE_MAX})를 넘었어요 — 검사 쪽 문제일 수 있어 "
            "이 검사로만 잡은 해는 하나도 비우지 않았어요 (틀린 값이 그대로 나갈 수 있어요 · 관문 경고 · #262 규칙과 손 목록으로 잡은 해는 그대로 "
            "비웠어요): " + ", ".join(f"{t} {' · '.join(str(y) for y in ys)}" for t, ys in rec["wide"]["held"].items()))
    if capped:
        log(f"  !! 지배주주 순이익 검사: 새로 걸린 곳이 {n_cap}곳으로 한도({NIO_CHK_MAX})를 넘었어요 — 검사 쪽 문제일 수 있어 하나도 "
            "비우지 않았어요 (틀린 값이 그대로 나갈 수 있어요 · 관문 경고)"
            + (f" — 손 목록(data/nio_known_wrong.csv)의 해만 비웠어요: {', '.join(t for t in bad_out)}" if bad_out else ""))
    elif not blank and hits:
        log("  !! 지배주주 순이익 검사가 꺼져 있어(NIO_CHK_BLANK) 비우지 않았어요 — 틀린 값이 그대로 나가요 (관문 경고)")
    elif bad_out:
        chk = [t for t in bad_out if 0 in hits[t]["do"]]
        log(f"  !! 지배주주 순이익을 비운 회사 {len(bad_out)}: "
            + ", ".join(f"{t} {' · '.join(str(y) for y in ys)}" for t, ys in bad_out.items())
            + " (corp.json nioChk)"
            + (f" — 올해를 비운 {', '.join(chk)}: EPS 는 회사 전체 순이익(epsIn how chk) · ROE 는 전체 ÷ 전체" if chk else ""))
    if mins:
        why_ko = {"small": "작음", "big": "큼", "ci": "포괄손익의 비지배지분 몫이 큼", "pl": "비지배지분 순이익 줄이 큼",
                  "noNci": "재무상태표 비지배지분을 몰라요", "noNi": "회사 전체 순이익이 없어요", "noEq": "자본총계가 0 이에요",
                  "noCi": "포괄손익의 비지배지분 몫을 몰라요"}
        na = [t for t, mm in mins.items() if not mm["ok"]]
        log(f"{'  !! ' if na else '· '}올해 지배주주 순이익을 비운 곳의 소수주주 몫 (재무상태표 비지배지분 ÷ 회사 전체 순이익 · 자본총계 중 작은 값, "
            f"· 포괄손익의 비지배지분 몫 ÷ 회사 전체 순이익, 모두 {NIO_CHK_NCI_MAX:.0%} 미만이면 회사 전체 순이익으로): 회사 전체 순이익으로 계산 {len(mins) - len(na)} · PER·EPS·ROE 비움 {len(na)} — "
            + ", ".join(f"{t} " + (f"{mm['pct']:g}%" if mm["pct"] is not None else "–")
                        + f" (비지배지분 {'–' if mm['nci'] is None else format(mm['nci'], 'g') + '억'} ÷ "
                        + f"{'–' if mm['base'] is None else format(mm['base'], 'g') + '억'} · {why_ko.get(mm['why'], mm['why'])}"
                        + (" · 소수주주 순이익 줄이 0 (12-17)" if mm.get("pl0") else "") + ")"
                        for t, mm in sorted(mins.items())))
    if no_blank:
        log(f"  !! 별도 재무제표 회사라 지배주주 순이익을 비우지 못한 곳 {len(no_blank)} (지배주주 순이익이 회사 전체 순이익 그대로라 비워도 "
            "EPS · ROE 가 바뀌지 않아요 · 회사 전체 순이익이 틀렸을 수 있어요 · 관문 경고): "
            + ", ".join(hits[t]["name"] for t in no_blank))
    if kept:
        log(f"  !! 필수 종목이라 올해 지배주주 순이익을 비우지 않은 곳 (EPS 기준이 바뀌면 발행이 멈춰서 · 틀릴 수 있는 값이 나가요 · 관문 경고): "
            f"{', '.join(kept)}")
    return rec
# ═══ 고정한 예전 코드 — 끝 ═══
OLD_KNOWN, OLD_GUARD = nio_known, nio_guard      # 예전 코드 (고정한 nio_guard 는 이 모듈의 nio_known 을 불러요 — 이름을 지우지 않아요)

PX = dt.date(2026, 12, 29)
HOL0 = {"KR": {}, "US": {}, "start": None, "end": None}


def cap(monkeypatch, chk=None, wide=None):
    """한도를 새 코드(F)와 고정한 예전 코드(이 모듈) 모두에 같게 (시험에서만)"""
    for k, v in (("NIO_CHK_MAX", chk), ("NIO_WIDE_MAX", wide)):
        if v is not None:
            monkeypatch.setattr(F, k, v)
            monkeypatch.setattr(THIS, k, v)


def frozen_body():
    src = open(os.path.abspath(__file__), encoding="utf-8").read()
    a = src.index("\n", src.index("# ═══ 고정한 예전 코드 (FROZEN COPY")) + 1
    return src[a:src.index("# ═══ 고정한 예전 코드 — 끝 ═══")].rstrip() + "\n"


def test_the_frozen_copy_is_unchanged():
    body = frozen_body()
    assert hashlib.sha256(body.encode("utf-8")).hexdigest() == FROZEN_SHA256, FROZEN_FROM
    assert body.startswith("def nio_known(prev):\n") and "\ndef nio_guard(kr_stocks, fin_map, pref_shares=None, must=None, blank=None, prev=None):" in body


def test_the_caps_and_how_they_count_are_unchanged():
    # 한도 셋은 그대로 (Jack 의 상시 규칙) — 세는 줄(n_cap · n_wide · capped · wide_capped)도 예전 코드와 한 글자도 같아요
    assert (F.NIO_CHK_MAX, F.NIO_WIDE_MAX, F.NIO_CHK_NCI_MAX) == (25, 25, 0.02)
    new, old = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read(), frozen_body()
    for line in ('    n_cap = sum(1 for t, h in hits.items() if h["new262"] and any(_nio_rule262(w) for w in h["why"].values()))\n',
                 '    n_wide = sum(1 for h in hits.values() if h["newWide"])\n',
                 "    capped = n_cap > NIO_CHK_MAX\n", "    wide_capped = n_wide > NIO_WIDE_MAX\n",
                 '                       "new262": known is None or not ys_old <= known.get(t, set()),\n',
                 '                       "newWide": bool(wonly) and (known is None or not {fy - i for i in wonly} <= known.get(t, set())),\n',
                 "            new = known is None or not {fy - i for i in idx} <= known.get(t, set())\n"):
        assert new.count(line) == 1 and old.count(line) == 1, line


# ── 만든 회사 ───────────────────────────────────────────────
# 해마다 지배주주 순이익 − 회사 전체 순이익 (gap): 0 맞음 · 0.15 더 넓은 검사로만 (nomin) · ±10 합계 규칙(sum) (x 가 있으면 sum+nomin)
def mkfin(gaps, x=True, nci=None, ofs=False, hand=(), fy=2025):
    ni = [50.0, 40.0, 30.0]
    n3 = [round(ni[i] + gaps[i], 2) for i in range(3)]
    ev = {"m": [0.0, 0.0, 0.0], "e": [1.0, 1.0, 1.0], "c": None, "b": 0.0}
    if x:
        ev["x"] = 0
    f = {"nio3": n3, "ni": ni, "nio": n3[0], "eq": 500.0, "eqo": 500.0, "nciBs": nci, "nciPl": None, NIO_EV_KEY: ev,
         "ttm": {"ni": 50.0, "nio": n3[0], "nioHow": "code"}}
    if ofs:
        f["fs"] = "OFS"
    if hand:
        f[NIO_HAND_KEY] = {i: {"y": fy - i, "line": 10 + i} for i in hand}
    return f


def stock(t, fy=2025):
    return {"t": t, "nk": f"회사{t}", "cls": "kr", "fy": fy, "shr": 10_000_000, "price": 5000.0}


def code(n):
    return f"{100000 + n:06d}"


def run_both(kr, fm, prev, must=(), blank=None, px=PX, hol=HOL0):
    fo, fn = copy.deepcopy(fm), copy.deepcopy(fm)
    ro = OLD_GUARD(copy.deepcopy(kr), fo, {}, must=must, blank=blank, prev=copy.deepcopy(prev))
    rn = F.nio_guard(copy.deepcopy(kr), fn, {}, must=must, blank=blank, prev=copy.deepcopy(prev), px=px, hol=hol)
    json.dumps(rn, allow_nan=False)
    json.dumps(ro, allow_nan=False)
    return ro, fo, rn, fn


def blanked(fm, fys):
    """비운 해 {(종목, 해)} — fin nioBad (i) 와 그 회사의 fy 로"""
    return {(t, fys[t] - i) for t, f in fm.items() for i in f.get("nioBad", [])}


def known_pairs(known):
    return set() if known is None else {(t, y) for t, ys in known.items() for y in ys}


def kinds(fm, kr):
    """만든 회사의 (더 넓은 검사로만 잡은 해 {(종목, 해)}, 손 목록의 해 {(종목, 해)}) — nio_guard 와 같은 규칙으로 (원본 fin 에서)"""
    wonly, hand = set(), set()
    for s in kr:
        t, fy, f = s["t"], s["fy"], copy.deepcopy(fm[s["t"]])
        r, w = F.nio_check(f, F.per_share_count(s, {}))["bad"], F.nio_check_wide(f)["bad"]
        hd = set(f.get(NIO_HAND_KEY) or {})
        wonly |= {(t, fy - i) for i in w if i not in r and i not in hd}
        hand |= {(t, fy - i) for i in hd}
    return wonly, hand


def uncapped(monkeypatch, kr, fm, must):
    """한도가 없는 보통 날이면 비울 해 (U · 예전 코드와 새 코드 모두 이 해를 비워요) 와 그날의 fin (nioMin · nioNa 의 기준)"""
    with monkeypatch.context() as mp:
        cap(mp, 10 ** 6, 10 ** 6)
        fu = copy.deepcopy(fm)
        ro = OLD_GUARD(copy.deepcopy(kr), copy.deepcopy(fm), {}, must=must, prev=None)
        ru = F.nio_guard(copy.deepcopy(kr), fu, {}, must=must, prev=None)
    assert not ro["capped"] and not ru["capped"]
    return fu


def check_run(which, kr, fm, must, blank, prev, rec, out, fu, px=PX, hol=HOL0):
    """한 실행의 결과(rec · out)가 그 코드의 규칙대로인지 — 비운 해 · fin · 기록. 새 코드면 known 은 F.nio_known(prev, px, hol)."""
    fys = {s["t"]: s["fy"] for s in kr}
    known = F.nio_known(prev, px, hol) if which == "new" else OLD_KNOWN(prev)
    kp = known_pairs(known)
    U = blanked(fu, fys)
    wonly, hand = kinds(fm, kr)
    wU = wonly & U
    capped, wcap = rec["capped"], rec["wide"]["capped"]
    if blank is False:
        exp = set()
    elif which == "old":
        exp = U & hand if capped else U - wonly if wcap else U
    else:
        exp = {p for p in U if p in hand or p in kp} if capped else {p for p in U if p not in wonly or p in kp} if wcap else U
    got = blanked(out, fys)
    assert got == exp, (which, capped, wcap)
    # 비운 해는 보통 날과 같은 길로 (그 해 nio3 빈 칸 · 올해면 nio · TTM nio 도 · 소수주주 몫 nioMin · 크면 nioNa)
    for t, f in fm.items():
        e = copy.deepcopy(f)
        if NIO_HAND_KEY in fu[t]:
            e[NIO_HAND_KEY] = copy.deepcopy(fu[t][NIO_HAND_KEY])
        idx = [i for i in fu[t].get("nioBad", []) if (t, fys[t] - i) in got]
        for i in idx:
            e["nio3"][i] = None
        if 0 in idx:
            e["nio"] = None
            e["ttm"]["nio"] = None
            e["ttm"].pop("nioHow", None)
            e["nioMin"] = fu[t]["nioMin"]
            if fu[t].get("nioNa"):
                e["nioNa"] = True
        if idx:
            e["nioBad"] = idx
        assert out[t] == e, (which, t)
    # 기록
    assert rec["bad"] == {t: sorted(y for u, y in got if u == t) for t in sorted({u for u, _ in got})}
    # 올해를 비운 회사의 소수주주 몫 (min · na · wide.pl0) 은 올해를 비운 회사 그대로 (보통 날과 같은 nioMin)
    y0 = sorted(t for t, y in got if y == fys[t])
    assert rec["min"] == {t: fu[t]["nioMin"]["pct"] for t in y0}
    assert rec["na"] == [t for t in y0 if not fu[t]["nioMin"]["ok"]]
    assert rec["wide"]["pl0"] == [t for t in y0 if fu[t]["nioMin"].get("pl0")]
    held = {(t, y) for t, ys in rec["wide"]["held"].items() for y in ys}
    if blank is False or not wcap:
        assert held == set()
    else:
        assert held == (wU if which == "old" else {p for p in wU if p not in kp})
    must_fy = {t for t in must if (t, fys[t]) in {(u, y) for u, ys in rec["hy"].items() for y in ys} and t not in rec["noBlank"]}
    if blank is False or (which == "old" and capped):
        assert rec["kept"] == []
    elif not capped:
        assert rec["kept"] == sorted(must_fy)
    else:
        assert rec["kept"] == sorted(t for t in must_fy if (t, fys[t]) in kp or (t, fys[t]) in hand)
    if which == "new":
        assert ("knownCarry" in rec) == capped
        if capped:
            kc = {(t, y) for t, ys in rec["knownCarry"]["known"].items() for y in ys}
            hy = {(t, y) for t, ys in rec["hy"].items() for y in ys}
            assert kc == ((hy & kp) | got) - held
            nxt = known_pairs(F.nio_known(rec, px, hol))
            # 다음 실행: 오늘 비운 해와 이미 걸린 해는 '이미 걸림' · 한도 때문에 비우지 않은 새로 걸린 해는 다음 실행에서도 새로 걸린 것
            assert got - held <= nxt and not (nxt & ((U - got) - kp))
    return got, known


def gen_day(rng, n, base=0):
    kr, fm, must = [], {}, []
    for k in range(n):
        t, fy = code(base + k), rng.choice((2025, 2025, 2025, 2024))
        gaps = [rng.choice((0, 0, 0, 0.15, 10, -10)) for _ in range(3)]
        fm[t] = mkfin(gaps, x=rng.random() < 0.7, nci=30.0 if rng.random() < 0.25 else None, ofs=rng.random() < 0.08,
                      hand=tuple(i for i in range(3) if rng.random() < 0.08), fy=fy)
        kr.append(stock(t, fy))
        if rng.random() < 0.15:
            must.append(t)
    return kr, fm, tuple(must)


def trading_back(px, n):
    d = px
    while n:
        d -= dt.timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def gen_prev(rng, kr, px=PX):
    univ = [(s["t"], s["fy"]) for s in kr] + [(code(900 + k), 2025) for k in range(3)]
    pick = lambda p: {t: sorted(y for y in (fy - 2, fy - 1, fy) if rng.random() < p) for t, fy in univ}     # noqa: E731
    H = {t: ys for t, ys in pick(0.35).items() if ys}
    B = {t: [y for y in ys if rng.random() < 0.8] for t, ys in H.items()}
    B = {t: ys for t, ys in B.items() if ys}
    W = {t: [y for y in ys if rng.random() < 0.15] for t, ys in H.items()}
    W = {t: ys for t, ys in W.items() if ys}
    K = {t: ys for t, ys in pick(0.3).items() if ys}
    kind = rng.choice(("none", "empty", "v1", "normal", "normal", "normal", "oldcap", "newcap", "err", "errcarry", "errstale"))
    base = {"v": 1, "bad": B, "hy": H, "wide": {"v": 1, "held": W}}
    return {"none": None, "empty": {}, "v1": {"v": 1}, "normal": {**base, "capped": False}, "oldcap": {**base, "capped": True},
            "newcap": {**base, "capped": True, "knownCarry": {"v": 1, "known": K}},
            "err": {"v": 1, "err": "KeyError"},
            "errcarry": {"v": 1, "err": "KeyError", "knownCarry": {"v": 1, "d": trading_back(px, rng.randint(0, 5)).isoformat(),
                                                                   "hops": rng.randint(1, 3), "known": K}},
            "errstale": {"v": 1, "err": "KeyError", "knownCarry": {"v": 1, "d": trading_back(px, rng.randint(6, 12)).isoformat(),
                                                                   "hops": 1, "known": K}}}[kind]


# ── 1. 하루: 한도에 걸리지 않은 날은 예전과 똑같이 · 걸린 날은 예전이 비운 해에 이미 걸린 해만 더 ──────────────
def test_one_day_is_identical_or_a_superset_that_adds_only_known_years(monkeypatch):
    rng = random.Random(1229)
    tally = {"same": 0, "capped": 0, "wide": 0, "more": 0, "knownBigger": 0}
    for _ in range(600):
        cap(monkeypatch, rng.choice((0, 1, 2, 3, 5, 25)), rng.choice((0, 1, 2, 25)))
        kr, fm, must = gen_day(rng, rng.randint(1, 10))
        prev = gen_prev(rng, kr)
        blank = False if rng.random() < 0.08 else None
        fu = uncapped(monkeypatch, kr, fm, must)
        ro, fo, rn, fn = run_both(kr, fm, prev, must=must, blank=blank)
        bo, ko = check_run("old", kr, fm, must, blank, prev, ro, fo, fu)
        bn, kn = check_run("new", kr, fm, must, blank, prev, rn, fn, fu)
        assert ko is None or (kn is not None and known_pairs(ko) <= known_pairs(kn))
        assert bo <= bn                                          # 예전이 비운 해는 모두 비워요
        assert rn["capped"] <= ro["capped"] and rn["wide"]["capped"] <= ro["wide"]["capped"]
        if rn["capped"]:
            assert bn - bo <= known_pairs(kn)                     # 한도에 걸린 날 더 비운 해는 모두 지난 기록에 이미 걸린 해
        lim = ro["capped"] or ro["wide"]["capped"]
        if kn == ko and not lim:
            assert rn == ro and fn == fo                          # 한도에 걸리지 않은 날: 기록 · fin 모두 한 글자도 같아요
            tally["same"] += 1
        elif kn == ko:
            # 한도에 걸린 날: 비운 해 · 그 소수주주 몫 · kept · knownCarry · wide.held 밖의 기록은 같아요
            skip, wskip = {"bad", "kept", "knownCarry", "wide", "min", "na"}, {"held", "pl0"}    # (check_run 이 그 값들을 봐요)
            assert {k: v for k, v in rn.items() if k not in skip} == {k: v for k, v in ro.items() if k not in skip}
            assert {k: v for k, v in rn["wide"].items() if k not in wskip} == {k: v for k, v in ro["wide"].items() if k not in wskip}
            tally["capped" if ro["capped"] else "wide"] += 1
        else:
            tally["knownBigger"] += 1
        tally["more"] += bool(bn - bo)
    assert all(tally.values()), tally                              # 만든 경우가 모든 갈래를 지나요


# ── 2. 여러 날: 한도에 걸린 날 · 오류로 멈춘 날이 섞여도 늘 예전보다 더 (이미 걸린 해만) ──────────────────
def make_err(prev_rec, prev_px, px, hol, which):
    """main 의 except 길 그대로 (nio_guard 가 멈춘 날의 기록) — 예전: err 만 · 새: err + knownCarry (nio_carry_make)"""
    rec = {"v": 1, "err": "KeyError"}
    if which == "new":
        carry, _ = F.nio_carry_make(prev_rec, prev_px, px, hol)
        if carry is not None:
            rec[F.NIO_CARRY_KEY] = carry
    return rec


def many_days(seed, monkeypatch):
    rng = random.Random(2026 + seed)
    cap(monkeypatch, rng.choice((1, 2, 3)), rng.choice((1, 2)))
    n = rng.randint(6, 14)
    kr, fm0, must = gen_day(rng, n)
    state = {t: copy.deepcopy(f) for t, f in fm0.items()}
    po = pn = None
    ppx, px = None, dt.date(2026, 11, 2)
    seen = {"capped": 0, "err": 0, "carryUsed": 0, "latchOld": 0, "more": 0}
    for day in range(10):
        px += dt.timedelta(days=1)
        while px.weekday() >= 5:
            px += dt.timedelta(days=1)
        if rng.random() < 0.12:                                   # 며칠 건너뛴 발행 (나이 재기)
            for _ in range(rng.randint(2, 6)):
                px += dt.timedelta(days=1)
                while px.weekday() >= 5:
                    px += dt.timedelta(days=1)
        # 오늘의 회사: 대개 어제와 같고 몇 곳이 바뀌어요 · 가끔 한꺼번에 새로 걸리는 날 (검사 쪽 문제처럼)
        burst = rng.random() < 0.25
        fm = {}
        for s in kr:
            t = s["t"]
            f = state[t]
            if rng.random() < 0.15:
                g = [rng.choice((0, 0, 0.15, 10)) for _ in range(3)]
                f = state[t] = mkfin(g, x=NIO_EV_KEY in f and "x" in f[NIO_EV_KEY], nci=f["nciBs"], ofs=f.get("fs") == "OFS",
                                     hand=tuple(f.get(NIO_HAND_KEY) or ()), fy=s["fy"])
            fm[t] = copy.deepcopy(f)
            if burst and rng.random() < 0.5:
                fm[t] = mkfin([10, 10, 0.15], x=True, fy=s["fy"])
        if rng.random() < 0.15:                                   # nio_guard 가 오류로 멈춘 날
            po, pn = make_err(po, ppx and ppx.isoformat(), px, HOL0, "old"), make_err(pn, ppx and ppx.isoformat(), px, HOL0, "new")
            seen["err"] += 1
            ppx = px
            continue
        fu = uncapped(monkeypatch, kr, fm, must)
        fo, fn = copy.deepcopy(fm), copy.deepcopy(fm)
        ro = OLD_GUARD(copy.deepcopy(kr), fo, {}, must=must, prev=copy.deepcopy(po))
        rn = F.nio_guard(copy.deepcopy(kr), fn, {}, must=must, prev=copy.deepcopy(pn), px=px, hol=HOL0)
        json.dumps(rn, allow_nan=False)
        bo, ko = check_run("old", kr, fm, must, None, po, ro, fo, fu)
        bn, kn = check_run("new", kr, fm, must, None, pn, rn, fn, fu, px=px)
        assert ko is None or (kn is not None and known_pairs(ko) <= known_pairs(kn)), day
        assert bo <= bn, day
        if rn["capped"]:
            assert bn - bo <= known_pairs(kn), day
        seen["capped"] += rn["capped"] or rn["wide"]["capped"]
        seen["carryUsed"] += bool(isinstance(pn, dict) and pn.get("err") and kn is not None)
        seen["latchOld"] += ro["capped"] and not rn["capped"]
        seen["more"] += bool(bn - bo)
        po, pn, ppx = ro, rn, px
    return seen


def test_many_days_with_capped_and_error_days_stay_a_superset(monkeypatch):
    tot = collections.Counter()
    for seed in range(40):
        tot.update(many_days(seed, monkeypatch))
    assert all(tot[k] > 0 for k in ("capped", "err", "carryUsed", "latchOld", "more")), tot


# ── 3. 갇힌 한도 (latch): 이미 비우던 40곳 + 새로 26곳 → 한도 · 다음 날 26곳이 사라지면 보통 날 ─────────────
def latch_case(new_on=True):
    kr, fm = [], {}
    for k in range(40):                                          # 이미 비우던 40곳 (지난 발행본의 기록에 있어요)
        t = code(k)
        fm[t] = mkfin([10, 0, 0] if k % 2 else [0, 10, 0], x=k % 3 != 0, nci=30.0 if k % 5 == 0 else None)
        kr.append(stock(t))
    for k in range(26):                                          # 새로 걸린 26곳 (합계 규칙)
        t = code(100 + k)
        fm[t] = mkfin([10, 0, 0] if new_on else [0, 0, 0], x=False)
        kr.append(stock(t))
    return kr, fm


def known40():
    return {code(k): [2024 if k % 2 == 0 else 2025] for k in range(40)}


def test_a_capped_day_keeps_the_40_already_blanked_and_holds_back_only_the_26_new(capsys):
    assert F.NIO_CHK_MAX == 25                                   # 실제 한도 그대로
    prev0 = {"v": 1, "on": True, "bad": known40(), "hy": known40(), "capped": False, "wide": {"v": 1, "held": {}}}
    kr, fm = latch_case()
    ro, fo, rn, fn = run_both(kr, fm, prev0)
    out = capsys.readouterr().out
    K, N = [code(k) for k in range(40)], [code(100 + k) for k in range(26)]
    # 예전: 한도에 걸려 아무것도 비우지 않았어요 — 어제까지 비우던 40곳의 틀린 값이 화면에 다시 나가요
    assert ro["capped"] is True and ro["bad"] == {} and fo == fm
    # 새: 40곳은 그대로 비우고 (보통 날과 같은 길) · 새로 걸린 26곳만 남겨요
    assert rn["capped"] is True and rn["new"] == N and rn["old"] == 40
    assert rn["bad"] == known40() and all("nioBad" in fn[t] for t in K) and not any("nioBad" in fn[t] for t in N)
    assert all(fn[t] == fm[t] for t in N)
    for k, t in enumerate(K):
        i = 1 if k % 2 == 0 else 0
        assert fn[t]["nio3"][i] is None and fn[t]["nioBad"] == [i]
        if i == 0:
            assert fn[t]["nio"] is None and fn[t]["ttm"]["nio"] is None and "nioMin" in fn[t]
            assert fn[t].get("nioNa", False) is (not fn[t]["nioMin"]["ok"])
    assert rn["knownCarry"] == {"v": 1, "known": known40()}
    line = [x for x in out.splitlines() if x.startswith("  !! 한도에 걸려 새로 걸린 ")]
    assert len(line) == 1 and line[0].startswith("  !! 한도에 걸려 새로 걸린 26곳(100100 회사100100 2025, ")
    assert "…)은 비우지 않았고, 이미 걸려 있던 40곳은 계속 비웠어요 (" in line[0] and line[0].endswith(" — #262 의 한도")
    assert "새로 걸린 곳이 26곳으로 한도(25)를 넘었어요" in out
    # 다음 날: 새로 걸린 26곳이 사라졌어요 (검사 쪽 문제가 고쳐짐) — 새: 보통 날 (새로 걸린 곳 0 · 40곳 그대로 비움)
    kr2, fm2 = latch_case(new_on=False)
    fn2 = copy.deepcopy(fm2)
    rn2 = F.nio_guard(copy.deepcopy(kr2), fn2, {}, must=(), prev=copy.deepcopy(rn), px=PX + dt.timedelta(days=1), hol=HOL0)
    assert rn2["capped"] is False and rn2["new"] == [] and rn2["old"] == 40 and rn2["bad"] == known40() and "knownCarry" not in rn2
    # 예전: 한도에 걸린 기록(bad 없음)이라 40곳이 모두 '새로 걸림' → 또 한도 → 또 아무것도 비우지 않아요 (갇힌 한도)
    fo2 = copy.deepcopy(fm2)
    ro2 = OLD_GUARD(copy.deepcopy(kr2), fo2, {}, must=(), prev=copy.deepcopy(ro))
    assert ro2["capped"] is True and len(ro2["new"]) == 40 and ro2["bad"] == {} and fo2 == fm2
    ro3 = OLD_GUARD(copy.deepcopy(kr2), copy.deepcopy(fm2), {}, must=(), prev=copy.deepcopy(ro2))
    assert ro3["capped"] is True                                  # 코드를 고치기 전까지 날마다


# ── 4. 오류로 멈춘 날: 지난 기록의 '이미 걸림'을 이어 받아요 (5거래일까지) ───────────────────────────
HOL = F.load_market_holidays()


def test_an_error_day_carries_the_known_set_and_the_next_day_is_not_capped(monkeypatch, capsys):
    prev0 = {"v": 1, "on": True, "bad": known40(), "hy": known40(), "capped": False, "wide": {"v": 1, "held": {}}}
    d0, d1, d2 = dt.date(2026, 12, 24), dt.date(2026, 12, 28), dt.date(2026, 12, 29)      # 12-25 휴장 · 주말
    carry, line = F.nio_carry_make(prev0, d0.isoformat(), d1, HOL)
    assert carry == {"v": 1, "d": "2026-12-24", "hops": 1, "known": known40()}
    assert "(2026-12-24 · 1거래일 전)" in line and "40곳" in line
    assert F.nio_carry_make(prev0, d0, d1, HOL)[0] == carry                # 날짜로 받아도 기록에는 'YYYY-MM-DD' (JSON)
    err1 = {"v": 1, "err": "KeyError", "knownCarry": carry}
    json.dumps(err1, allow_nan=False)
    # 다음 날: 40곳은 그대로 + 새로 3곳 → 한도 안 (새 3) → 43곳 모두 비워요
    kr, fm = latch_case(new_on=False)
    for k in range(3):
        fm[code(100 + k)] = mkfin([10, 0, 0], x=False)
    capsys.readouterr()
    fn = copy.deepcopy(fm)
    rn = F.nio_guard(copy.deepcopy(kr), fn, {}, must=(), prev=err1, px=d2, hol=HOL)
    out = capsys.readouterr().out
    assert rn["capped"] is False and rn["new"] == [code(100), code(101), code(102)] and rn["old"] == 40 and rn["prev"] is True
    assert len(rn["bad"]) == 43
    assert any(x.startswith("  !! 지배주주 순이익 검사: 지난 발행본의 검사가 오류로 멈춘 기록이라 그 기록이 이어 받은 2026-12-24 발행본의 "
                            "'이미 걸림' 목록 (40곳)으로 새로 걸린 곳을 세요 (2거래일 전 · 오류로 멈춘 실행 1번 건넘") for x in out.splitlines()), out
    # (리뷰 N1) 오류로 멈춘 발행본이 비운 것처럼 말하지 않아요: 그 전, 오류 없이 검사한 발행본의 목록이라고
    assert " — 새로 걸린 곳 3 · 오류 없이 검사한 마지막 발행본(2026-12-24)까지 걸린 곳 40 · " in out and "지난 발행본에도 걸린 곳" not in out, out
    # 오류 다음 날 한도에 걸려도 같은 말 (로그 · 관문 경고)
    with monkeypatch.context() as m:
        m.setattr(F, "NIO_CHK_MAX", 2)
        rc = F.nio_guard(copy.deepcopy(kr), copy.deepcopy(fm), {}, must=(), prev=err1, px=d2, hol=HOL)
    out = capsys.readouterr().out
    assert rc["capped"] is True and len(rc["bad"]) == 40 and not set(rc["bad"]) & {code(100), code(101), code(102)}
    assert "— 오류 없이 검사한 마지막 발행본까지 걸린 해와 손 목록(data/nio_known_wrong.csv)의 해는 비웠어요: " in out
    assert "  !! 한도에 걸려 새로 걸린 3곳(" in out and "이미 걸려 있던 40곳은 계속 비웠어요 (" in out and "지난 발행본에도" not in out, out
    # 예전: 오류 기록이라 모두 새로 (43 > 25) → 한도 → 아무것도 비우지 않아요
    ro = OLD_GUARD(copy.deepcopy(kr), copy.deepcopy(fm), {}, must=(), prev={"v": 1, "err": "KeyError"})
    assert ro["capped"] is True and ro["bad"] == {}
    # 이틀 잇달아 오류: 목록과 날짜(d)는 그대로 · hops 2 · 로그가 나이를 말해요
    carry2, line2 = F.nio_carry_make(err1, d1.isoformat(), d2, HOL)
    assert carry2 == {**carry, "hops": 2} and "2026-12-24 발행본의 '이미 걸림' 목록 (40곳)을 한 번 더 이어 가요 (2거래일 전 · 오류로 멈춘 실행 2번째" in line2
    rn3 = F.nio_guard(copy.deepcopy(kr), copy.deepcopy(fm), {}, must=(), prev={"v": 1, "err": "KeyError", "knownCarry": carry2},
                      px=dt.date(2026, 12, 30), hol=HOL)
    assert rn3["capped"] is False and rn3["old"] == 40


@pytest.mark.parametrize("d, px, ok, age", [
    ("2026-12-21", dt.date(2026, 12, 29), True, 5),    # 22 · 23 · 24 · 28 · 29 (25 휴장 · 주말) — 5거래일은 써요
    ("2026-12-18", dt.date(2026, 12, 29), False, 6),   # 6거래일 — 쓰지 않아요
    ("2026-12-17", dt.date(2026, 12, 29), False, 7),
    ("2026-12-29", dt.date(2026, 12, 29), True, 0),
])
def test_a_carried_list_older_than_five_trading_days_is_not_used(d, px, ok, age, capsys):
    rec = {"v": 1, "err": "KeyError", "knownCarry": {"v": 1, "d": d, "hops": 1, "known": known40()}}
    r = F.nio_carry_read(rec, px, HOL)
    assert r["ok"] is ok and r["age"] == age and r["why"] == ("" if ok else "old")
    kr, fm = latch_case(new_on=False)
    capsys.readouterr()
    rn = F.nio_guard(copy.deepcopy(kr), copy.deepcopy(fm), {}, must=(), prev=rec, px=px, hol=HOL)
    out = capsys.readouterr().out
    if ok:
        assert rn["capped"] is False and rn["new"] == [] and rn["prev"] is True
    else:
        # 오래된 목록: 기록이 없는 것처럼 (예전 코드와 같아요) — 40곳 모두 새로 → 한도 · 크게 남겨요
        assert rn["capped"] is True and len(rn["new"]) == 40 and rn["prev"] is False and rn["bad"] == {}
        assert any(x.startswith("  !! 지배주주 순이익 검사: 지난 발행본의 검사가 오류로 멈춘 기록인데 이어 받은 ") and f"{age}거래일 지나 5거래일을 넘었어요" in x
                   for x in out.splitlines()), out
        c, line = F.nio_carry_make(rec, px.isoformat(), px, HOL)       # 다음 오류 날도 이어 가지 않아요
        assert c is None and "5거래일을 넘었어요" in line


def test_carry_without_a_usable_last_record_stays_as_before(capsys):
    # 지난 기록이 없거나 · 예전 모양의 오류 기록이거나 · 지난 발행본이 너무 오래됐으면 이어 가지 않아요 (오늘처럼 모두 새로)
    assert F.nio_carry_make(None, None, PX, HOL)[0] is None
    assert F.nio_carry_make({}, "2026-12-28", PX, HOL)[0] is None
    c, line = F.nio_carry_make({"v": 1, "err": "KeyError"}, "2026-12-28", PX, HOL)
    assert c is None and "이어 받은 목록이 없어요" in line
    old = {"v": 1, "bad": known40(), "hy": known40()}
    assert F.nio_carry_make(old, "2026-12-15", PX, HOL)[0] is None                   # 9거래일 전 발행본
    assert F.nio_carry_make(old, None, PX, HOL)[0] is None and F.nio_carry_make(old, "2026-12-28", None, HOL)[0] is None
    for kc in ({"v": 2, "d": "2026-12-28", "hops": 1, "known": {}}, {"v": 1, "d": "2026-12-28", "hops": 0, "known": {}},
               {"v": 1, "d": "2026-12-28", "hops": True, "known": {}}, {"v": 1, "d": "2026-12-28", "hops": 1, "known": []},
               {"v": 1, "d": "12/28", "hops": 1, "known": {}}, {"v": 1, "d": "2026-12-30", "hops": 1, "known": {}}, "x"):
        rec = {"v": 1, "err": "KeyError", "knownCarry": kc}
        assert F.nio_known(rec, PX, HOL) is None and F.nio_carry_read(rec, PX, HOL)["ok"] is False
    assert F.nio_known({"v": 1, "err": "KeyError", "knownCarry": {"v": 1, "d": "2026-12-28", "hops": 1, "known": known40()}}) is None   # 오늘 날짜 모름
    # 예전 모양의 기록은 예전처럼 읽어요
    for prev in (None, {}, {"v": 1}, {"v": 1, "err": "KeyError"}, old, {**old, "capped": True}, {"v": 2, "bad": {}}):
        assert F.nio_known(prev, PX, HOL) == OLD_KNOWN(prev), prev
    # 이어 받은 목록의 해는 int 만 (bool · 글자는 빼요)
    rec = {"v": 1, "err": "KeyError", "knownCarry": {"v": 1, "d": "2026-12-28", "hops": 1, "known": {"111111": [2025, True, "2024"], 5: [1]}}}
    assert F.nio_known(rec, PX, HOL) == {"111111": {2025}}


def test_trading_day_age_uses_the_holiday_table():
    assert F.nio_carry_age("2026-12-24", "2026-12-28", HOL) == 1          # 12-25 휴장 · 주말
    assert F.nio_carry_age("2026-12-24", "2026-12-28") == 2               # 표가 없으면 평일 규칙
    assert F.nio_carry_age("2026-12-30", "2027-01-04", HOL) == 1          # 12-31 · 1-1 휴장
    assert F.nio_carry_age("2026-12-28", dt.date(2026, 12, 28), HOL) == 0
    assert F.nio_carry_age("2026-12-29", "2026-12-28", HOL) is None and F.nio_carry_age("x", PX, HOL) is None
    assert F.nio_carry_age(None, PX, HOL) is None and F.nio_carry_age("2026-02-30", PX, HOL) is None
    assert F.nio_carry_age("2026-09-01", "2026-12-29", HOL) == 119         # 두 달이 넘으면 날 수 (어차피 5거래일 밖)


# ── 5. 한도에 걸린 기록이 별도 재무제표 · 필수 종목이라 남긴 해도 '이미 걸림'으로 이어 가요 ─────────────────
def test_a_capped_record_carries_years_it_could_not_blank(monkeypatch):
    cap(monkeypatch, chk=0)
    kr = [stock("200001"), stock("200002"), stock("200003"), stock("200004")]
    fm = {"200001": mkfin([10, 0, 0], ofs=True, x=False),       # 별도 재무제표 (비우지 못해요 · noBlank)
          "200002": mkfin([10, 0, 0], x=False),                 # 필수 종목의 올해 (비우지 않아요 · kept)
          "200003": mkfin([0, 10, 0], x=False),                 # 지난 기록에 있던 회사
          "200004": mkfin([0, 0, 10], x=False)}                 # 새로 걸린 회사 → 한도 0 을 넘어요
    hy = {"200001": [2025], "200002": [2025], "200003": [2024]}
    prev = {"v": 1, "bad": {"200003": [2024]}, "hy": hy, "noBlank": {"200001": [2025]}, "kept": ["200002"], "capped": False}
    ro, fo, rn, fn = run_both(kr, fm, prev, must=("200002",))
    assert ro["capped"] and rn["capped"] and rn["new"] == ["200004"]
    assert ro["bad"] == {} and ro["kept"] == []
    assert rn["bad"] == {"200003": [2024]} and rn["kept"] == ["200002"] and rn["noBlank"] == {"200001": [2025]}
    assert "nioBad" not in fn["200001"] and "nioBad" not in fn["200002"] and "nioBad" not in fn["200004"]
    assert rn["knownCarry"]["known"] == hy
    # 다음 날 (새로 걸린 회사가 사라짐): 새 코드는 보통 날 · 예전 코드는 bad 만 알아 별도 재무제표 · 필수 종목 회사가 '새로 걸림' → 또 한도
    del fm["200004"], kr[3]
    ro2, _, rn2, _ = run_both(kr, fm, rn, must=("200002",))
    assert rn2["capped"] is False and rn2["new"] == []
    ro2 = OLD_GUARD(copy.deepcopy(kr), copy.deepcopy(fm), {}, must=("200002",), prev=ro)
    assert ro2["capped"] is True and ro2["new"] == ["200001", "200002", "200003"]


# ── 6. 더 넓은 검사의 한도: 이미 걸린 해는 비우고 새로 잡은 해만 남겨요 (wide.held · 다음 날도 새로 걸린 것) ────
def test_the_wider_cap_keeps_known_years_blanked_and_holds_only_new_ones(monkeypatch, capsys):
    cap(monkeypatch, wide=0)
    kr = [stock("300001"), stock("300002"), stock("300003")]
    fm = {"300001": mkfin([0, 0.15, 0]),                         # 이 검사로만 · 지난 기록에 있음 (2024)
          "300002": mkfin([0.15, 0, 0]),                         # 이 검사로만 · 새로 (2025)
          "300003": mkfin([0, 0, 10])}                           # #262 규칙 (sum+nomin) · 새로
    prev = {"v": 1, "bad": {"300001": [2024]}, "hy": {"300001": [2024]}, "capped": False, "wide": {"v": 1, "held": {}}}
    capsys.readouterr()
    ro, fo, rn, fn = run_both(kr, fm, prev)
    out = capsys.readouterr().out
    assert ro["wide"]["capped"] and rn["wide"]["capped"] and not rn["capped"]
    assert ro["bad"] == {"300003": [2023]} and ro["wide"]["held"] == {"300001": [2024], "300002": [2025]}
    assert rn["bad"] == {"300001": [2024], "300003": [2023]} and rn["wide"]["held"] == {"300002": [2025]}
    assert fn["300001"]["nio3"][1] is None and fn["300002"] == fm["300002"] and "knownCarry" not in rn
    nxt = F.nio_known(rn)
    assert nxt["300001"] == {2024} and nxt["300002"] == set() and nxt["300003"] == {2023}
    line = [x for x in out.splitlines() if x.startswith("  !! 한도에 걸려 새로 걸린 ")]
    assert line == ["  !! 한도에 걸려 새로 걸린 1곳(300002 회사300002 2025)은 비우지 않았고, 이미 걸려 있던 1곳은 계속 비웠어요 (300001 2024)"
                    " — 더 넓은 검사의 한도"]
    assert "이 검사로만 새로 걸린 곳이 1곳으로 한도(0)를 넘었어요" in out and "300002 2025" in out
    assert "#262 규칙과 손 목록으로 잡은 해, 오류 없이 검사한 마지막 발행본까지 걸린 해는 그대로 비웠어요): 300002 2025" in out
    # (리뷰 N1) 비우기가 꺼져 있으면 '비웠어요'라고 하지 않아요 (로그 글만)
    F.nio_guard(copy.deepcopy(kr), copy.deepcopy(fm), {}, must=(), blank=False, prev=prev, px=PX, hol=HOL0)
    off = [x for x in capsys.readouterr().out.splitlines() if "이 검사로만 새로 걸린 곳이" in x]
    assert len(off) == 1 and off[0].endswith("(틀린 값이 그대로 나갈 수 있어요 · 관문 경고 · 비우기가 꺼져 있어(NIO_CHK_BLANK) 아무것도 비우지 않았어요): "), off


def test_no_cap_line_on_a_normal_day_and_no_blanking_when_switched_off(monkeypatch, capsys):
    kr, fm = latch_case(new_on=False)
    capsys.readouterr()
    F.nio_guard(copy.deepcopy(kr), copy.deepcopy(fm), {}, must=(), prev={"v": 1, "bad": known40(), "hy": known40()}, px=PX, hol=HOL0)
    assert "한도에 걸려 새로 걸린" not in capsys.readouterr().out
    # 비우기가 꺼져 있으면 한도에 걸려도 아무것도 비우지 않아요 (예전처럼) · '이미 걸림'은 이어 가요
    cap(monkeypatch, chk=0)
    kr, fm = latch_case()
    before = copy.deepcopy(fm)
    rn = F.nio_guard(copy.deepcopy(kr), fm, {}, must=(), blank=False, prev={"v": 1, "bad": known40(), "hy": known40()}, px=PX, hol=HOL0)
    assert fm == before and rn["capped"] and rn["bad"] == {} and rn["kept"] == [] and rn["knownCarry"]["known"] == known40()
    assert "한도에 걸려 새로 걸린" not in capsys.readouterr().out


# ── 7. main · 설명 ─────────────────────────────────────────
def test_main_gives_the_guard_todays_date_and_carries_the_known_set_on_an_error():
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    m = src[src.index("\ndef main("):]
    a = m.index('nio_chk = nio_guard(kr, fin_map, kmeta.get("_prefShares") or {}, prev=(prev or {}).get("nioChk"), px=px_date, hol=hol)')
    assert m.index("px_date = ") < a and m.index("hol = load_market_holidays()") < a
    e = m.index('        nio_chk = {"v": 1, "err": type(e).__name__}\n', a)
    blk = m[e:m.index("nio_hand_report(nio_hand, nio_chk, fin_map or {})", e)]
    # (리뷰 N2) main() 의 다른 carry (옛 DART 캐시의 업종 코드) 와 이름이 겹치지 않게 nio_carry
    assert '            nio_carry, why_carry = nio_carry_make((prev or {}).get("nioChk"), (prev or {}).get("pxDate"), px_date, hol)\n' in blk
    assert "nio_chk[NIO_CARRY_KEY] = nio_carry\n" in blk and "    carry, why_carry" not in blk and blk.count("        try:\n") == 1 and "except Exception as e2:" in blk
    assert blk.count('log(f"  !! ') == 3                                  # 멈춤 · 이어 둠 · 이어 두다 멈춤 — 모두 크게


def test_the_record_description_names_the_new_field_without_banned_words():
    u = F.UNITS["nioChk"]
    assert "knownCarry" in u and "새로 걸린 해는 비우지 않음" in u and not V.BAD_WORD.search(u)
    # (리뷰 N4) prev 는 지난 기록이 오류여도 쓸 수 있는 knownCarry 가 있으면 참이에요
    assert "prev 새로 걸린 곳을 셀 지난 기록이 있었음 (2026-12-29: 지난 발행본의 기록이 오류로 멈춘 기록이면 그 knownCarry 가 쓸 수 있을 때" in u
    assert "prev 지난 발행본 기록이 있었음" not in u
    assert F.NIO_CARRY_KEY == "knownCarry" and F.NIO_CARRY_MAX_DAYS == 5


def test_the_summary_line_has_no_empty_name_list_when_nothing_new_is_held(monkeypatch, capsys):
    # #262 의 한도에 걸렸는데 새로 걸린 해가 모두 필수 종목의 올해 · 별도 재무제표 · 손 목록의 해라 남긴 곳이 없으면: 빈 목록 「0곳()」 대신 그렇다고
    cap(monkeypatch, chk=0)
    kr = [stock("400001"), stock("400002"), stock("400003"), stock("400004")]
    fm = {"400001": mkfin([10, 0, 0], x=False),                  # 필수 종목의 올해 (새로 · 비우지 않아요)
          "400002": mkfin([10, 0, 0], x=False, ofs=True),        # 별도 재무제표 (새로 · 비우지 않아요)
          "400003": mkfin([0, 10, 0], x=False, hand=(1,)),       # 손 목록의 해 (새로 · 검사도 잡음 · 한도와 상관없이 비워요)
          "400004": mkfin([0, 0, 10], x=False)}                  # 지난 발행본에도 걸린 해 (계속 비워요)
    prev = {"v": 1, "bad": {"400004": [2023]}, "hy": {"400004": [2023]}, "capped": False}
    capsys.readouterr()
    rn = F.nio_guard(copy.deepcopy(kr), copy.deepcopy(fm), {}, must=("400001",), prev=prev, px=PX, hol=HOL0)
    out = capsys.readouterr().out
    assert rn["capped"] is True and rn["new"] == ["400001", "400002", "400003"]
    assert rn["bad"] == {"400003": [2024], "400004": [2023]} and rn["kept"] == [] and rn["noBlank"] == {"400002": [2025]}
    line = [x for x in out.splitlines() if x.startswith("  !! 한도에 걸려 ")]
    assert line == ["  !! 한도에 걸려 비우지 않고 남긴 새로 걸린 해는 없고 (별도 재무제표 · 필수 종목의 올해 · 손 목록의 해뿐이에요), "
                    "이미 걸려 있던 1곳은 계속 비웠어요 (400004 2023) — #262 의 한도"], out
    assert "0곳(" not in out and "곳()" not in out
    # 남긴 곳이 있으면 예전 모양 그대로 (이름 목록)
    fm["400005"] = mkfin([10, 0, 0], x=False)
    kr.append(stock("400005"))
    F.nio_guard(copy.deepcopy(kr), copy.deepcopy(fm), {}, must=("400001",), prev=prev, px=PX, hol=HOL0)
    out = capsys.readouterr().out
    assert [x for x in out.splitlines() if x.startswith("  !! 한도에 걸려 ")] == [
        "  !! 한도에 걸려 새로 걸린 1곳(400005 회사400005 2025)은 비우지 않았고, 이미 걸려 있던 1곳은 계속 비웠어요 (400004 2023)"
        " — #262 의 한도"]                                       # 손 목록의 해(400003 2024)는 '이미 걸려 있던' 곳이 아니에요 (새로 · 한도와 상관없이 비움)


def test_the_gate_warnings_say_new_catches_were_held_and_known_years_blanked(monkeypatch):
    # 관문(validate_data.nio_chk_problems)의 두 한도 경고는 글만 바뀌었어요: 언제 나오는지 (capped · wide.capped) · 경고만인 것은 그대로
    cap(monkeypatch, chk=0)
    kr, fm = latch_case()
    prev0 = {"v": 1, "on": True, "bad": known40(), "hy": known40(), "capped": False, "wide": {"v": 1, "held": {}}}
    rec = F.nio_guard(copy.deepcopy(kr), fm, {}, must=(), prev=prev0, px=PX, hol=HOL0)
    comps = F.build_corp(kr, fm, PX.isoformat())["companies"]
    w = V.nio_chk_problems({"nioChk": rec}, comps)[1]
    assert "새로 걸린 회사가 한도(0)를 넘어 검사가 새로 잡은 해는 비우지 않았어요 (오류 없이 검사한 마지막 발행본까지 걸린 해 · 손 목록의 해만 비웠어요)" in w
    assert not any("손 목록의 해만 비웠어요)" in x and "마지막 발행본까지" not in x for x in w)
    assert not any("≠ corp.json nioChk" in x for x in w)                       # 기록의 비운 회사 = corp.json nioChk (40곳)
    # 비운 해가 없으면 괄호 없이 · 한도에 걸리지 않았으면 경고 없음 (예전과 같은 때)
    base = {"v": 1, "on": True, "co": 1, "hit": [], "bad": {}, "new": [], "kept": [], "max": 25}
    assert "새로 걸린 회사가 한도(25)를 넘어 검사가 새로 잡은 해는 비우지 않았어요" in V.nio_chk_problems({"nioChk": {**base, "capped": True}}, [])[1]
    assert not any("한도" in x for x in V.nio_chk_problems({"nioChk": {**base, "capped": False}}, [])[1])
    wd = {"v": 1, "hit": 0, "only": 0, "ofs": 0, "noEv": 0, "max": 25, "held": {"300002": [2025]}}
    assert V.nio_chk_problems({"nioChk": {**base, "wide": {**wd, "capped": True}}}, [])[1] == [
        "더 넓은 검사로만 새로 걸린 회사가 한도(25)를 넘어 그 검사로만 새로 잡은 해는 비우지 않았어요 (오류 없이 검사한 마지막 발행본까지 걸린 해는 "
        "비웠어요 · 틀린 값이 나갈 수 있어요 · 1곳)"]
    assert V.nio_chk_problems({"nioChk": {**base, "wide": {**wd, "capped": False}}}, [])[1] == []
    # (리뷰 N1) 비우기가 꺼져 있으면 '비웠어요'라고 하지 않아요 (언제 나오는지 · 경고만인 것은 그대로)
    assert V.nio_chk_problems({"nioChk": {**base, "on": False, "wide": {**wd, "capped": True}}}, [])[1] == [
        "더 넓은 검사로만 새로 걸린 회사가 한도(25)를 넘어 그 검사로만 새로 잡은 해는 비우지 않았어요 (틀린 값이 나갈 수 있어요 · 1곳)",
        "비우기가 꺼져 있어요 (NIO_CHK_BLANK)"]
    # 관문 줄은 늘 통과 (경고만)
    rep = type("R", (), {"rows": [], "add": lambda self, *a, **k: self.rows.append((a, k)), "detail": lambda self, *a: None})()
    V.check_nio_guard(rep, {"nioChk": rec}, comps, {"nioChk": prev0})
    assert rep.rows[0][0][1] is True and rep.rows[0][1] == {"warn": True}
