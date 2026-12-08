# -*- coding: utf-8 -*-
"""2026-12-08 (Jack, #216 답 그대로): "#216: (a), with limits. A crash on one stock counts as that stock unconfirmed: it carries with its
date and line, and the crash is logged loudly. The publish stops if more than 5 stocks crash in one run or a must-have stock crashes; the 97%
floor still applies. Also fix the root cause of the random crash." (네트워크 없음 · 더한 시험만)

'멈춤' = 종목마다 종가를 묻는 일하는 함수 자체가 예외로 끝남 (우리 코드의 오류 — 출처 · 네트워크 오류는 예전 그대로 '받지 못함').
여기서 보는 것:
- 관문 (validate_data.http_px_alt): 모두 맡기고 모두 기다려요 — 한 종목이 멈춰도 다른 종목은 늘 모두 물어요 (스레드 수 · 순서와 상관없이) ·
  멈춘 종목은 확인 못 한 종목 (다른 칸에서 지우고 crash 칸에) · 종목마다 !! 줄 · 오류는 err 맨 앞에 '코드: 오류'.
- 관문 줄 '가격 확인 중 멈춘 종목': 필수 종목이 아닌 1종목 → 경고 (다른 검사가 모두 맞으면 발행) · 5종목 → 경고 · 6종목 → 실패 · 필수 종목 →
  실패 · 파이프라인 기록 (pxSrc.crash) 과 관문의 확인을 합쳐 세요 (한 실행) · 사이트 점검은 관문만 · 기록 모양이 이상하면 실패.
- 파이프라인 (fetch_data.fb_run_all · 다음 · 야후 · 다시 읽기 · 네이버): 멈춘 종목은 받지 못한 종목 (다른 종목은 끝까지) · 크게 남기고 ·
  pxSrc.crash 에 적어요 · 2차 출처 날에는 마지막 확인 종가와 그 날짜로 실려요 (앱이 그 종목에 Jack 의 줄을 붙여요 — test_kr_own_close).
"""
import datetime as dt
import functools
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import test_gate_time_limit as G  # noqa: E402  (관문 시험의 2차 출처 날 파일 · 가짜 시계 · run_checks 그대로)
import test_kr_own_close as K  # noqa: E402  (11-16 진짜 다음 · 야후 응답 픽스처 · 지난 발행본 모양)

ROW = V.PX_CRASH_ROW
FX2 = os.path.join(ROOT, "tests", "fixtures", "kr_two_source")


def plain_codes(cur, n):
    """필수 종목이 아닌 표본 종목 n 개 (관문이 묻는 차례 — 코드 순)."""
    return [c for c in sorted(V.px_alt_pick(cur["data"])) if c not in V.MUST][:n]


def crashing_daum(cur, victims):
    """가짜 다음: victims 의 답은 세 칸이라 일하는 함수(one) 자체가 멈춰요 (출처 오류가 아니에요 — test_review3 와 같은 꼴)."""
    px = G.prices(cur)

    def fd(code, d):
        if code in victims:
            return px[code], "daum", "extra"
        return px[code], "daum"
    return fd


def gate_once(cur, victims, workers=4, said=None):
    """발행 관문 (main 과 같은 꼴 · 시간 한도 안에 한 번에 끝나요)."""
    px = G.prices(cur)
    lines = [] if said is None else said
    return V.px_alt_publish_gate(lambda: V.http_px_alt(cur["data"], G.PX, fetch=lambda sym, d, close_time=None: (px[sym.split(".")[0]], "bar"),
                                                       fetch_daum=crashing_daum(cur, victims), workers=workers, clock=G.Clock(),
                                                       sleep=lambda s: None, say=lines.append), say=lines.append)


def row(rep):
    return G.rows(rep)[ROW]


# ── 1. 관문: 멈춘 종목만 확인 못 함 · 크게 · 다른 종목은 늘 모두 ───────────────────────────────────────
@pytest.mark.parametrize("workers", [1, 4])
def test_one_non_must_crash_is_only_that_stock_unconfirmed_and_the_gate_passes_with_a_warning(workers):
    cur, prev, old = G.fb_files()
    victim = plain_codes(cur, 1)[0]
    said = []
    alt = gate_once(cur, {victim}, workers=workers, said=said)
    assert alt["asked"] == 207 and alt["got"] == 206 and alt["mustMissing"] == [] and alt["cut"] == 0 and "tries" not in alt
    assert victim not in alt["closes"] and len(alt["closes"]) == 206                    # 다른 종목은 모두 물어 확인했어요
    assert alt["crash"] == 1 and alt["crashT"] == [victim] and alt["crashMust"] == [] and alt["crashEx"] == [f"{victim} ValueError"]
    assert alt["err"][0].startswith(f"{victim}: ValueError: too many values to unpack")
    loud = [s for s in said if s.startswith(f"!! 관문의 두 출처 확인: {victim} 종목을 확인하던 일하는 함수가 멈췄어요 (ValueError")]
    assert len(loud) == 1 and "이 종목은 확인하지 못한 것으로 세요" in loud[0] and f"'{ROW}' 줄" in loud[0]
    ok, why = V.px_alt_confirms(cur["data"], alt, G.PX, old, "publish", today=G.TODAY, now=G.NOW, special={})
    assert ok, why
    rep = G.check(cur, alt, final=old, prev=prev)
    assert not rep.failed                                                                 # 다른 검사가 모두 맞으면 발행해요
    r = row(rep)
    assert r[3] == "WARN" and r[1].startswith("1종목 (파이프라인 기록 없음 · 관문 1)") and f"{victim} ValueError (관문)" in r[1]
    assert any(a.startswith("::warning title=발행 관문 경고::" + ROW) for a in V.annotations(rep))     # GitHub 경고 알림 (매일 아침 점검)


def test_five_crashes_warn_only_and_six_fail():
    cur, prev, old = G.fb_files()
    five = plain_codes(cur, 6)
    alt5 = gate_once(cur, set(five[:5]))
    assert alt5["crash"] == 5 and alt5["got"] == 202 and alt5["crashT"] == sorted(five[:5])
    rep5 = G.check(cur, alt5, final=old, prev=prev)
    assert not rep5.failed and row(rep5)[3] == "WARN" and row(rep5)[1].startswith("5종목")
    alt6 = gate_once(cur, set(five))
    assert alt6["crash"] == 6 and alt6["got"] == 201 and alt6["mustMissing"] == []
    assert V.px_alt_confirms(cur["data"], alt6, G.PX, old, "publish", today=G.TODAY, now=G.NOW, special={})[0]   # 표본 기준은 채웠어요
    rep6 = G.check(cur, alt6, final=old, prev=prev)
    assert G.failed(rep6) == {ROW}                                                        # 6종목: 이 줄만으로 멈춰요
    assert row(rep6)[1].startswith("6종목") and "외" not in row(rep6)[1]


def test_a_must_have_crash_fails():
    cur, prev, old = G.fb_files()
    alt = gate_once(cur, {"005930"})
    assert alt["crashMust"] == ["005930"] and alt["mustMissing"] == ["005930"] and alt["got"] == 206
    rep = G.check(cur, alt, final=old, prev=prev)
    assert ROW in G.failed(rep) and "pxDate = 최종본 날짜" in G.failed(rep)
    assert "필수 종목 005930" in row(rep)[1]


def test_a_crash_after_the_stock_was_counted_is_still_unconfirmed():
    """일하는 함수가 확인을 적은 뒤 멈춰도 (발행 관문의 종목별 기록에 쓰다가) 그 종목은 확인으로 치지 않아요 — 확인 · 종가 · 기록에서 지워요."""
    cur, prev, old = G.fb_files()
    victim = plain_codes(cur, 1)[0]

    class Sink(dict):
        def __setitem__(self, k, v):
            if k == victim:
                raise RuntimeError("시험: 기록에 쓰다 멈춤")
            super().__setitem__(k, v)
    px = G.prices(cur)
    sink = Sink()
    tok, tok2 = V._PX_ALT_GATE_S.set(600.0), V._PX_ALT_GATE_SINK.set(sink)
    try:
        alt = V.http_px_alt(cur["data"], G.PX, fetch=lambda sym, d, close_time=None: (px[sym.split(".")[0]], "bar"),
                            fetch_daum=crashing_daum(cur, set()), workers=4, clock=G.Clock(), sleep=lambda s: None, say=lambda s: None)
    finally:
        V._PX_ALT_GATE_SINK.reset(tok2)
        V._PX_ALT_GATE_S.reset(tok)
    assert alt["crashT"] == [victim] and alt["got"] == 206 and victim not in alt["closes"] and victim not in sink and len(sink) == 206


def test_a_crash_in_a_retried_check_is_counted_and_the_merge_rule_still_refuses_it():
    """첫 확인이 한도에 걸리고 그 안에서 한 종목이 멈췄으면 (리뷰 #198 3차): 기록이 모자라 다시 물은 확인을 쓰지 않아요 (예전 그대로 · 더 엄격) ·
    멈춘 종목은 두 확인을 합쳐 세요."""
    cur, prev, old = G.fb_files()
    victim = plain_codes(cur, 1)[0]
    alt = V.px_alt_publish_gate(G.crash_ask(cur, 0, victim), say=lambda s: None)
    assert alt["tries"] == 2 and alt["gateMergeErr"] == "종목별 기록 1번째 206 · 2번째 207 / 대상 207"
    assert alt["crash"] == 1 and alt["crashT"] == [victim] and alt["crashMust"] == []
    rep = G.check(cur, alt, final=old, prev=prev)
    assert row(rep)[3] == "WARN" and "pxDate = 최종본 날짜" in G.failed(rep)


def test_a_non_exception_in_a_worker_is_raised_after_every_stock_was_asked():
    cur, _, _ = G.fb_files()
    px, asked = G.prices(cur), []

    def fd(code, d):
        asked.append(code)
        if code == "005930":
            raise SystemExit(3)
        return px[code], "daum"
    with pytest.raises(SystemExit):
        V.http_px_alt(cur["data"], G.PX, fetch=lambda sym, d, close_time=None: (px[sym.split(".")[0]], "bar"), fetch_daum=fd, workers=4,
                      clock=G.Clock(), sleep=lambda s: None, say=lambda s: None)
    assert sorted(asked) == sorted(V.px_alt_pick(cur["data"]))


@pytest.mark.parametrize("workers", [1, 4])
def test_a_crash_right_after_the_two_sources_disagreed_keeps_the_difference_and_the_price_row_fails(workers):
    """리뷰 #216 SHOULD 1: 일하는 함수가 두 출처가 다르다고 적은 바로 뒤에 멈춰도 (발행 관문의 종목별 기록에 'dis' 를 쓰다가) 본 다름은 그대로
    남아요 — disagree · 종가 (다음 값 + 0.5) 그대로, 가격 줄 '한국 가격 = 공식 종가' 가 그 종목을 다른 종가로 세요 (멈추지 않은 다름과 똑같이).
    세 종목이면 204 / 207 = 98.6% 로 실패해요 (다름을 지우면 204 / 204 = 100% 로 통과했어요) · 멈춤도 세요 (3종목 → 경고)."""
    cur, prev, old = G.fb_files()
    victims = plain_codes(cur, 3)
    px, said = G.prices(cur), []

    class Sink(dict):
        def __setitem__(self, k, v):
            if k in victims and v[0] == "dis":
                raise RuntimeError("시험: 다름을 적은 뒤 기록에 쓰다 멈춤")
            super().__setitem__(k, v)
    sink = Sink()
    tok, tok2 = V._PX_ALT_GATE_S.set(600.0), V._PX_ALT_GATE_SINK.set(sink)
    try:
        alt = V.http_px_alt(cur["data"], G.PX, fetch=lambda sym, d, close_time=None: (px[sym.split(".")[0]] + (5 if sym.split(".")[0] in victims
                                                                                                                  else 0), "bar"),
                            fetch_daum=lambda code, d: (px[code], "daum"), workers=workers, clock=G.Clock(), sleep=lambda s: None,
                            say=said.append)
    finally:
        V._PX_ALT_GATE_SINK.reset(tok2)
        V._PX_ALT_GATE_S.reset(tok)
    assert alt["crash"] == 3 and alt["crashT"] == sorted(victims) and alt["crashMust"] == []             # 멈춤으로 세요
    assert alt["got"] == 204 and alt["mustMissing"] == [] and alt["cut"] == 0
    assert alt["disagree"] == sorted(f"{c} 다음 {px[c]:,.0f} · 야후 {px[c] + 5:,.2f}" for c in victims)  # 본 다름은 그대로
    assert all(alt["closes"][c] == px[c] + 0.5 for c in victims) and len(alt["closes"]) == 207
    assert all(c not in sink for c in victims) and len(sink) == 204                                     # 종목별 기록에는 없어요 (예전 그대로)
    loud = [s for s in said if s.startswith("!! 관문의 두 출처 확인: ") and "멈추기 전에 두 출처가 다르다고 적었어요" in s]
    assert len(loud) == 3 and all(any(f": {c} 종목을 확인하던" in s for s in loud) for c in victims)
    rep = G.check(cur, alt, final=old, prev=prev)
    assert "한국 가격 = 공식 종가" in G.failed(rep) and G.rows(rep)["한국 가격 = 공식 종가"][1] == "98.6%"
    assert row(rep)[3] == "WARN" and row(rep)[1].startswith("3종목 (파이프라인 기록 없음 · 관문 3)")


@pytest.mark.parametrize("workers", [1, 4])
@pytest.mark.parametrize("where", ["before", "after"])
def test_the_gate_logs_an_ordinary_crash_before_it_raises_a_non_exception(workers, where):
    """리뷰 #216 NIT 1 (관문): 한 종목 (005930) 의 일하는 함수는 SystemExit 으로, 다른 종목은 보통 오류로 멈추면 — 보통 멈춤의 !! 줄을 남긴 뒤에
    올려요 (예전에는 먼저 올려서 그 멈춤이 로그에 남지 않았어요). 보통 멈춤이 묻는 차례 (코드 순) 에서 005930 앞이든 뒤든 같아요."""
    cur, _, _ = G.fb_files()
    px, said = G.prices(cur), []
    plain = [c for c in sorted(V.px_alt_pick(cur["data"])) if c not in V.MUST]
    victim = plain[0] if where == "before" else plain[-1]
    assert (victim < "005930") == (where == "before")

    def fd(code, d):
        if code == "005930":
            raise SystemExit(3)
        if code == victim:
            return px[code], "daum", "extra"
        return px[code], "daum"
    with pytest.raises(SystemExit):
        V.http_px_alt(cur["data"], G.PX, fetch=lambda sym, d, close_time=None: (px[sym.split(".")[0]], "bar"), fetch_daum=fd,
                      workers=workers, clock=G.Clock(), sleep=lambda s: None, say=said.append)
    loud = [s for s in said if s.startswith(f"!! 관문의 두 출처 확인: {victim} 종목을 확인하던 일하는 함수가 멈췄어요 (ValueError")]
    assert len(loud) == 1 and f"'{ROW}' 줄" in loud[0]
    assert not any("005930 종목을 확인하던" in s for s in said)                                       # SystemExit 은 멈춤으로 세지 않고 올려요


# ── 2. 관문 줄: 파이프라인 기록과 합쳐 한 실행으로 세요 ─────────────────────────────────────────────
def crash_rec(codes, ex=None):
    return {"v": 1, "n": len(codes), "t": sorted(codes), "must": [c for c in V.MUST if c in codes],
            "ex": ex if ex is not None else [f"{c} 다음 일별 시세 ValueError" for c in sorted(codes)]}


def report(data, alt=None, mode="publish"):
    rep = V.Report()
    V.check_px_crash(rep, data, alt, mode)
    return G.rows(rep)[ROW]


def test_the_row_counts_the_pipeline_and_the_gate_together_once_per_stock():
    alt = {"date": "2026-10-30", "asked": 207, "crashT": ["000020", "000040"], "crashEx": ["000020 ValueError", "000040 ValueError"]}
    data = {"pxSrc": {"v": 1, "crash": crash_rec(["000010", "000020", "000030"])}}
    r = report(data, alt)
    assert r[3] == "WARN" and r[1].startswith("4종목 (파이프라인 3 · 관문 2):")            # 000020 은 한 번만
    data["pxSrc"]["crash"] = crash_rec(["000010", "000030", "000050", "000060"])
    assert report(data, alt)[3] == "FAIL"                                                # 4 + 2 = 6종목
    assert report({"pxSrc": {"v": 1, "crash": crash_rec(["000660"])}})[3] == "FAIL"     # 파이프라인의 필수 종목 하나 (관문 확인 없음)
    one = report({"pxSrc": {"v": 1, "crash": crash_rec(["000010"])}})
    assert one[3] == "WARN" and one[1] == "1종목 (파이프라인 1 · 관문 확인 안 함): 000010 다음 일별 시세 ValueError"
    assert report({"pxSrc": {"v": 1, "crash": crash_rec([])}})[1] == "없음 (파이프라인 0 · 관문 확인 안 함)"
    assert report({"pxSrc": {"v": 1, "crash": crash_rec([])}})[3] == "PASS"


def test_live_counts_only_its_own_check_and_old_files_are_skipped():
    data = {"pxSrc": {"v": 1, "crash": crash_rec(["000010", "000030", "000050", "000060"])}}
    alt = {"date": "2026-10-30", "mode": "live", "asked": 207, "crashT": ["000020", "000040"], "crashEx": []}
    r = report(data, alt, mode="live")
    assert r[3] == "WARN" and r[1].startswith("2종목 (사이트 점검: 관문만 · 관문 2)")      # 파이프라인 기록은 그 실행의 발행 관문이 봤어요
    assert report({"pxSrc": {"v": 1}})[3] == "SKIP" and report({})[3] == "SKIP"         # 이 기록 전 발행본 · 관문 확인 없음
    err_alt = {"date": None, "mode": None, "closes": {}, "asked": 0, "got": 0, "mustMissing": list(V.MUST), "err": ["x"]}
    assert report({}, err_alt)[3] == "SKIP"                                              # main 이 확인 자체를 못 한 기록 (날짜 줄이 실패해요)


@pytest.mark.parametrize("bad", [
    "x", {"v": 2, "n": 0, "t": [], "must": [], "ex": []}, {"v": 1, "n": 1, "t": [], "must": [], "ex": []},
    {"v": 1, "n": 1, "t": ["005930"], "must": [], "ex": []}, {"v": 1, "n": 2, "t": ["000010", "000010"], "must": [], "ex": []},
    {"v": 1, "n": 0, "t": [], "must": [], "ex": None}, {"v": 1, "n": True, "t": ["000010"], "must": [], "ex": []}])
def test_an_unreadable_pipeline_record_fails(bad):
    r = report({"pxSrc": {"v": 1, "crash": bad}})
    assert r[3] == "FAIL" and r[1].startswith("pxSrc.crash 기록 모양이 이상해요")


def test_the_row_runs_in_run_checks_right_after_the_price_source_rows():
    cur, prev, old = G.fb_files()
    cur["data"]["pxSrc"]["crash"] = crash_rec(["000010"])
    names = [r[0] for r in G.check(cur, None, final=old, prev=prev).rows]
    assert ROW in names and names.index(ROW) > names.index("국내 가격 출처 (pxSrc)")
    assert V.PX_CRASH_MAX == 5 and V.MUST == ("005930", "000660", "005380", "015760", "105560", "035420", "012450")



@pytest.mark.parametrize("mode", ["publish", "bootstrap"])
def test_a_missing_pipeline_record_warns_loudly_when_the_gate_checked(mode, capsys):
    """리뷰 #216 NIT 3: 발행 · bootstrap 에서 관문은 두 출처 확인을 했는데 pxSrc.crash 가 없으면 (#216 뒤에는 같은 실행의 파이프라인이 늘 적어요 —
    없으면 코드 오류) 통과가 아니라 경고예요 · !! 줄로 '관문의 확인만 셌어요' (실패는 아니에요 — 발행을 멈추는 새 규칙은 Jack 이 정해요).
    관문 확인 없는 옛 파일 (SKIP) · 기록이 있는 파일 · 사이트 점검 (파이프라인 기록을 읽지 않아요) 은 예전 그대로예요."""
    loud = "!! 가격 확인 중 멈춘 종목: 파이프라인의 멈춘 종목 기록 (data.json pxSrc.crash) 이 없어요"
    alt = {"date": "2026-10-30", "asked": 207, "crashT": [], "crashEx": []}
    r = report({"pxSrc": {"v": 1, "px": V.PX_SRC_FB}}, alt, mode=mode)
    assert r[3] == "WARN" and r[1].startswith("없음 (파이프라인 기록 없음 · 관문 0) — ") and "pxSrc.crash" in r[1] and "관문의 확인만 셌어요" in r[1]
    out = capsys.readouterr().out
    assert out.count(loud) == 1 and "관문의 두 출처 확인에서 멈춘 종목만 셌어요" in out
    one = report({"pxSrc": {"v": 1}}, dict(alt, crashT=["000020"], crashEx=["000020 ValueError"]), mode=mode)
    assert one[3] == "WARN" and one[1].startswith("1종목 (파이프라인 기록 없음 · 관문 1): 000020 ValueError (관문) — ")
    six = [f"00{i}0{i}0" for i in range(1, 7)]
    assert report({"pxSrc": {"v": 1}}, dict(alt, crashT=six, crashEx=[]), mode=mode)[3] == "FAIL"      # 실패 규칙은 그대로
    assert report({"pxSrc": {"v": 1}}, dict(alt, crashT=["005930"], crashEx=[]), mode=mode)[3] == "FAIL"
    capsys.readouterr()
    ok = report({"pxSrc": {"v": 1, "crash": crash_rec([])}}, alt, mode=mode)                           # 기록이 있으면 예전 그대로 통과 · 조용히
    assert ok[3] == "PASS" and ok[1] == "없음 (파이프라인 0 · 관문 0)" and loud not in capsys.readouterr().out
    assert report({"pxSrc": {"v": 1}}, mode=mode)[3] == "SKIP" and loud not in capsys.readouterr().out   # 관문 확인 없음 (예전 그대로)
    live = report({"pxSrc": {"v": 1}}, dict(alt, mode="live"), mode="live")                            # 사이트 점검: 그대로
    assert live[3] == "PASS" and live[1] == "없음 (사이트 점검: 관문만 · 관문 0)" and loud not in capsys.readouterr().out


def test_a_missing_pipeline_record_on_a_gate_checked_day_warns_but_does_not_stop_the_publish():
    cur, prev, old = G.fb_files()
    assert "crash" not in cur["data"]["pxSrc"]
    rep = G.check(cur, gate_once(cur, set()), final=old, prev=prev)
    assert not rep.failed and row(rep)[3] == "WARN" and "관문의 확인만 셌어요" in row(rep)[1]
    cur["data"]["pxSrc"]["crash"] = crash_rec([])
    rep = G.check(cur, gate_once(cur, set()), final=old, prev=prev)
    assert not rep.failed and row(rep)[3] == "PASS"

# ── 3. 파이프라인: 멈춘 종목만 받지 못함 · 크게 · pxSrc.crash ─────────────────────────────────────────
def crash_clock(victims):
    """가짜 시계: 일하는 함수(one)가 victims 의 종목을 시작할 때 부르면 멈춰요 (그 함수 안의 오류 — 출처 오류가 아니에요).
    부른 곳의 지역 변수 c (그 종목) 를 봐요 — 스레드 수 · 순서와 상관없이 같은 종목이 멈춰요."""
    def clk():
        c = sys._getframe(1).f_locals.get("c")
        if c in victims:
            raise ValueError(f"시험: {c} 에서 멈춤")
        return 0.0
    return clk


def test_fb_run_all_asks_everyone_logs_each_crash_and_records_it():
    done, said = [], []

    def one(c):
        if c in ("B", "D"):
            raise KeyError(c)
        done.append(c)
    with F.fb_crash_watch() as sink:
        crashed = F.fb_run_all(one, ["A", "B", "C", "D", "E"], 2, said.append, "시험 단계")
    assert sorted(done) == ["A", "C", "E"] and crashed == {"B": "KeyError: 'B'", "D": "KeyError: 'D'"}
    assert sink == [("B", "시험 단계", "KeyError"), ("D", "시험 단계", "KeyError")]
    assert said[0].startswith("  !! 시험 단계: B 종목을 묻던 일하는 함수가 멈췄어요 (KeyError: 'B') — 이 종목은 받지 못한 종목이에요")
    assert said[-1] == "  !! 시험 단계: 일하는 함수가 멈춘 종목 2 / 대상 5 — 받지 못한 종목으로 세요" and len(said) == 3
    assert F.fb_run_all(lambda c: None, ["A"], 1, said.append) == {} and len(said) == 3      # 멈추지 않으면 조용해요
    assert F._FB_CRASH.get() is None                                                         # 감싼 곳 밖에서는 적지 않아요
    done.clear()

    def boom(c):
        if c == "A":
            raise SystemExit(2)
        done.append(c)
    with pytest.raises(SystemExit):
        F.fb_run_all(boom, ["A", "B", "C"], 1, said.append)
    assert done == ["B", "C"]                                                                # 그래도 모두 끝난 뒤에 올려요


@pytest.mark.parametrize("workers", [1, 2])
@pytest.mark.parametrize("codes", [["A", "B", "C"], ["B", "A", "C"]])
def test_fb_run_all_logs_and_records_an_ordinary_crash_before_it_raises_a_non_exception(workers, codes):
    """리뷰 #216 NIT 1 (파이프라인): 한 종목은 SystemExit, 다른 종목은 보통 오류 — 보통 멈춤의 !! 줄과 기록 (fb_crash_watch) 을 남긴 뒤에 올려요
    (예전에는 먼저 올려서 그 멈춤이 로그에도 기록에도 남지 않았어요). 차례 · 스레드 수와 상관없이 같아요."""
    done, said = [], []

    def one(c):
        if c == "A":
            raise SystemExit(2)
        if c == "B":
            raise KeyError(c)
        done.append(c)
    with F.fb_crash_watch() as sink:
        with pytest.raises(SystemExit):
            F.fb_run_all(one, codes, workers, said.append, "시험 단계")
    assert done == ["C"] and sink == [("B", "시험 단계", "KeyError")]
    assert len(said) == 2 and said[0].startswith("  !! 시험 단계: B 종목을 묻던 일하는 함수가 멈췄어요 (KeyError: 'B') — 이 종목은 받지 못한 종목이에요")
    assert said[1] == "  !! 시험 단계: 일하는 함수가 멈춘 종목 1 / 대상 3 — 받지 못한 종목으로 세요"


@pytest.mark.parametrize("workers", [1, 4])
def test_each_price_phase_treats_a_crashed_stock_as_not_received_and_asks_the_rest(workers):
    raw = json.load(open(os.path.join(FX2, "daum_days.json"), encoding="utf-8"))
    codes = sorted(raw)
    victim, said = "090460", []
    with F.fb_crash_watch() as sink:
        out, failed, cut = F.fetch_daum_all(codes, 5, fetch=lambda c, n: raw[c], workers=workers, clock=crash_clock({victim}), say=said.append)
    assert victim not in out and failed == [victim] and cut == [] and sorted(out) == [c for c in codes if c != victim]
    assert sink == [(victim, "다음 일별 시세", "ValueError")] and any(f"!! 다음 일별 시세: {victim} 종목을 묻던" in s for s in said)
    d18 = dt.date(2026, 11, 18)
    cm = {"005930": "KOSPI", victim: "KOSDAQ", "000660": "KOSPI"}
    chart = {"timestamp": [int(dt.datetime.combine(d18, dt.time(9), F.KST).timestamp())], "indicators": {"quote": [{"close": [100.0]}]}}
    with F.fb_crash_watch() as sink:
        ych, yfail, ycut = F.fetch_yahoo_kr_closes(cm, d18, d18 + dt.timedelta(days=1), fetch=lambda s, a, b: chart, workers=workers,
                                                   clock=crash_clock({victim}), say=said.append)
    assert sorted(ych) == ["000660", "005930"] and yfail == 1 and ycut == 0 and victim not in ych.empty
    assert sink == [(victim, "야후 일봉 종가", "ValueError")]
    yahoo = {"005930": {}, victim: {}, "000660": {}}
    with F.fb_crash_watch() as sink:
        fill = F.yahoo_fill_day(yahoo, cm, d18, dt.time(15, 30), fetch=lambda s: chart, workers=workers, clock=crash_clock({victim}),
                                say=said.append)
    assert fill["fail"] == 1 and fill["bar"] == 2 and d18 not in yahoo[victim] and yahoo["005930"] == {d18: 100.0}
    assert sink == [(victim, "야후 차트 다시 읽기", "ValueError")]
    with F.fb_crash_watch() as sink:
        nv, nfail, ncut = F.fetch_naver_all(["496320", "0126Z0"], d18, d18, fetch=lambda c, a, b: [], workers=workers,
                                            clock=crash_clock({"496320"}), say=said.append)
    assert "496320" not in nv and nfail == ["496320"] and ncut == [] and sink == [("496320", "코넥스 네이버 일봉", "ValueError")]


def test_a_crash_in_the_fill_after_the_close_was_written_leaves_no_close_behind(monkeypatch):
    d18 = dt.date(2026, 11, 18)
    chart = {"timestamp": [int(dt.datetime.combine(d18, dt.time(9), F.KST).timestamp())], "indicators": {"quote": [{"close": [100.0]}]}}
    yahoo = {"005930": {dt.date(2026, 11, 17): 99.0}}
    monkeypatch.setattr(F, "yahoo_chart_close", lambda res, d, t: (100.0, "odd"))           # out['odd'] 에서 멈춰요 — 그날 값을 쓴 뒤
    fill = F.yahoo_fill_day(yahoo, {"005930": "KOSPI"}, d18, dt.time(15, 30), fetch=lambda s: chart, workers=1, say=lambda s: None)
    assert yahoo == {"005930": {dt.date(2026, 11, 17): 99.0}} and fill["fail"] == 1 and fill["bar"] == fill["meta"] == 0


def test_a_backup_day_carries_the_crashed_stock_with_its_date_and_records_the_crash(capsys):
    """2차 출처 날 (11-16 진짜 응답): 다음 단계에서 비에이치 (090460 · 필수 종목 아님) 의 일하는 함수가 멈춰요 → 그날 확인한 종목에서 빠지고
    (다른 종목은 모두 확인) · 확인 못 한 종목 ('conf') 으로 마지막 확인 종가와 그 날짜 (pxd) 로 실려요 — 앱은 pxd 가 있는 국내 종목에 Jack 의 줄
    ("오늘 종가를 확인하지 못해서 {date} 종가를 보여 드려요.") 을 붙여요 (test_kr_own_close.test_app_copy_is_jacks_line_in_both_apps) ·
    pxSrc.crash 에 적고 관문 줄이 경고해요 (다른 종목은 그대로 · 97% 바닥은 publish_hold 가 그대로 세요: 확인 못 한 종목은 noDaum)."""
    raw = json.load(open(os.path.join(FX2, "daum_days.json"), encoding="utf-8"))
    victim, said = "090460", []
    uni = K.fx_listing("2026-11-16_0545")
    no_fill = lambda *a: {"need": 0, "bar": 0, "meta": 0, "none": 0, "fail": 0, "metaCodes": set()}     # noqa: E731
    fd = functools.partial(F.fetch_daum_all, fetch=lambda c, n: raw[c], workers=4, clock=crash_clock({victim}), say=said.append)
    fb = lambda days, universe_of, now, special: F.kr_fallback_days(days, universe_of, now, special, fetch_daum=fd,    # noqa: E731
                                                                     fetch_yahoo=lambda cm, a, b: (K.fx_yahoo(), 0), fill_day=no_fill,
                                                                     say=said.append)
    with F.fb_crash_watch() as sink:
        px, lst, known, src, logs, (full, dshr) = F.kr_second_source(
            dt.date(2026, 11, 13), K.fx_listing("2026-11-13_2158"), [dt.date(2026, 11, 16)], dt.datetime(2026, 11, 19, 4, 0, tzinfo=F.KST), {},
            lambda d: (uni, "시험"), fallback=fb)
    conf = set(lst["Code"].astype(str))
    assert px == dt.date(2026, 11, 16) and src["px"] == V.PX_SRC_FB and src["must"] == []
    assert victim not in conf and conf == {"000660", "001570", "005380", "005930", "012450", "0126Z0", "015760", "035420", "047400", "105560"}
    fbr = src["fb"]
    assert fbr["noDaum"] == 1 and fbr["n"] == fbr["conf"] + fbr["mkt"] + fbr["noDaum"] + fbr["bad"] + fbr["noYahoo"] + fbr["diff"]   # 바닥의 셈이 맞아요
    src["crash"] = F.fb_crash_record(sink)
    assert src["crash"] == {"v": 1, "n": 1, "t": [victim], "must": [], "ex": [f"{victim} 다음 일별 시세 ValueError"]}
    prev = K.prev_file([K.kr(victim, "비에이치", price=21450.0), K.kr("011810", "STX", price=18360.0),
                        K.kr("496320", "본시스템즈", price=1176000.0)], px="2026-11-13")
    out = [{"t": c, "cls": "kr", "price": 1.0} for c in sorted(conf)]
    days = [dt.date(2026, 11, 12), dt.date(2026, 11, 13), dt.date(2026, 11, 16), dt.date(2026, 11, 17)]
    n = F.kr_own_close_step(prev, full, conf, src, px, days, out, {"jump": [], "hidden": []}, {})
    carried = {r["t"]: r for r in out if r.get("pxd")}
    assert n == 3 and carried[victim]["pxd"] == "2026-11-13" and carried[victim]["price"] == 21450.0 and "d1" not in carried[victim]
    assert src["own"]["unconfWhy"]["conf"] == 2 and victim in src["own"]["codes"]       # 다음 × 야후로 확인 못 한 종목 (STX 와 함께)
    assert any(s.startswith(f"  !! 다음 일별 시세: {victim} 종목을 묻던 일하는 함수가 멈췄어요") for s in said)
    assert "!! 국내 종가 미확인" in capsys.readouterr().out
    pipe = V.px_crash_pipe(src)
    assert pipe == ({victim}, [f"{victim} 다음 일별 시세 ValueError"])
    r = report({"pxSrc": src})
    assert r[3] == "WARN" and r[1] == f"1종목 (파이프라인 1 · 관문 확인 안 함): {victim} 다음 일별 시세 ValueError"
    json.dumps(src["crash"], allow_nan=False)


def test_a_must_have_crash_in_the_pipeline_leaves_the_day_unpublished_and_the_row_fails():
    raw = json.load(open(os.path.join(FX2, "daum_days.json"), encoding="utf-8"))
    uni = K.fx_listing("2026-11-16_0545")
    no_fill = lambda *a: {"need": 0, "bar": 0, "meta": 0, "none": 0, "fail": 0, "metaCodes": set()}     # noqa: E731
    fd = functools.partial(F.fetch_daum_all, fetch=lambda c, n: raw[c], workers=4, clock=crash_clock({"005930"}), say=lambda s: None)
    fb = lambda days, universe_of, now, special: F.kr_fallback_days(days, universe_of, now, special, fetch_daum=fd,    # noqa: E731
                                                                     fetch_yahoo=lambda cm, a, b: (K.fx_yahoo(), 0), fill_day=no_fill,
                                                                     say=lambda s: None)
    with F.fb_crash_watch() as sink:
        px, lst, known, src, logs, _ = F.kr_second_source(
            dt.date(2026, 11, 13), K.fx_listing("2026-11-13_2158"), [dt.date(2026, 11, 16)], dt.datetime(2026, 11, 19, 4, 0, tzinfo=F.KST), {},
            lambda d: (uni, "시험"), fallback=fb)
    assert px == dt.date(2026, 11, 13) and src["px"] == V.PX_SRC_LISTING                 # 필수 종목을 확인하지 못한 날은 쓰지 않아요 (예전 그대로)
    src["crash"] = F.fb_crash_record(sink)
    assert src["crash"]["must"] == ["005930"]
    assert report({"pxSrc": src})[3] == "FAIL"


def test_fetch_korea_records_every_price_phase_into_pxsrc_crash():
    import inspect
    body = inspect.getsource(F.fetch_korea)
    assert body.count("with fb_crash_watch() as crash_log:") == 1 and body.count("with fb_crash_watch(crash_log):") == 2
    assert 'px_src["crash"] = fb_crash_record(crash_log)' in body
    for fn in (F.fetch_daum_all, F.fetch_yahoo_kr_closes, F.yahoo_fill_day, F.fetch_naver_all):
        src = inspect.getsource(fn)
        assert "fb_run_all(one, " in src and "ex.map" not in src, fn.__name__
    rec = F.fb_crash_record([("000020", "a", "KeyError"), ("005930", "b", "ValueError"), ("000020", "c", "TypeError")])
    assert rec == {"v": 1, "n": 2, "t": ["000020", "005930"], "must": ["005930"], "ex": ["000020 a KeyError", "005930 b ValueError"]}
    assert V.px_crash_pipe({"crash": rec}) == ({"000020", "005930"}, rec["ex"])
