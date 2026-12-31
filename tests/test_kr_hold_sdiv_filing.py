# -*- coding: utf-8 -*-
"""시세로 확인하지 못한 주식배당 (보유 종목 빼기 목록 splitsKr.hold 의 sdiv_filing · data/kr_hold_sdiv_filing.csv · 2026-12-31 · 새 시험 파일).

#286 의 표의 주식배당 10건 (145270 케이탑리츠 다섯 · 900110 딥커머스 둘 · 900120 씨엑스아이 · 900140 엘브이엠씨홀딩스 · 900250 크리스탈신소재) 과 006800
미래에셋증권 2026-03-16 (×1.0073206) 은 주식배당결정 공시는 있는데 배당락 날의 KRX 기준가를 시세로 확인하지 못했어요 (다음 · 야후 모두). 어느 목록에도 없어
그 배당락 전에 산 2.0 보유 종목이 옛 주식 수로 줄도 없이 세어졌어요. Jack 3a (2026-12-31, 그대로): "A row the price doesn't confirm needs the filing
number, the ratio and the record date from the filing. It may only leave a holding out, never count as confirmed. Name these rows in the
log every day. One bad row must reject that row only, not the whole file". 3b: "Leave out only holdings that would gain at least one share."
- 1. 시드 파일과 로더: 11줄 · 줄마다 공시 원문과 맞아요 · 틀린 줄은 그 줄만 (까닭마다)
- 2. 목록에 더하기: 오늘 목록의 종목만 · 배당락 날 · 주식 수를 바꾸지 않아요 (splits · rows 그대로) · holdWhole · 매 실행 로그 · 틀린 줄 · 파일이 없는 날
- 3. odd 시드의 틀린 줄도 그 줄만 (Jack 3a) · 관문은 예전처럼 경고해요
- 4. 관문의 이름 · holdWhole 경고 (경고만)
- 5. 2.0 (Node): 미래에셋증권 136주 · 137주 · 그 뒤에 산 것 · 기록 묶음마다 · 케이탑리츠 두 사건 사이 · 파이프라인의 목록 그대로 · 예전 뱁새는 읽지 않아요
새 문구는 없어요 (2.0 은 #213 의 두 줄 그대로). 시험의 가격은 지어냈어요 (코드 · 날짜 · 비율 · 접수번호는 진짜).
"""
import datetime as dt
import os
import re
import shutil
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402
import test_kr_splits as K  # noqa: E402  (Log · 관문 픽스처)
import test_v196a_fxhist_splits as T196  # noqa: E402
import test_kr_hold_odd as KO  # noqa: E402  (odd 시드의 줄 고치기)
import test_kr_split_hold_app as A  # noqa: E402  (2.0 을 Node 로 · #213 의 두 줄)

TODAY = dt.date(2026, 12, 31)
PX = "2026-12-30"
WANT = [("006800", "2026-03-16", "2026-03-17", 0.0073206, "20260313800897", True, "미래에셋증권"),
        ("145270", "2016-12-28", "2016-12-31", 0.02, "20161215801168", False, "케이탑리츠"),
        ("145270", "2017-12-27", "2017-12-31", 0.02, "20171213800688", False, "케이탑리츠"),
        ("145270", "2018-12-27", "2018-12-31", 0.02, "20181207800671", False, "케이탑리츠"),
        ("145270", "2019-12-27", "2019-12-31", 0.025, "20191127800354", False, "케이탑리츠"),
        ("145270", "2021-12-29", "2021-12-31", 0.04, "20211215801230", False, "케이탑리츠"),
        ("900110", "2016-12-28", "2016-12-31", 0.1, "20161221900191", False, "이스트아시아홀딩스"),
        ("900110", "2017-12-27", "2017-12-31", 0.1, "20171221900213", False, "이스트아시아홀딩스"),
        ("900120", "2016-06-29", "2016-06-30", 0.05, "20160620900375", False, "씨케이에이치"),
        ("900140", "2018-12-27", "2018-12-31", 0.07, "20181219800084", False, "엘브이엠씨"),
        ("900250", "2016-12-28", "2016-12-31", 0.1, "20161213900256", False, "크리스탈신소재")]
NAMES = {"006800": "미래에셋증권", "145270": "케이탑리츠", "900110": "딥커머스", "900120": "씨엑스아이", "900140": "엘브이엠씨홀딩스",
         "900250": "크리스탈신소재"}
KR = [{"t": t, "nk": nk, "cls": "kr", "cap": 1.0} for t, nk in NAMES.items()]
SDF = [["006800", "2026-03-16"], ["145270", "2016-12-28"], ["145270", "2017-12-27"], ["145270", "2018-12-27"], ["145270", "2019-12-27"],
       ["145270", "2021-12-29"], ["900110", "2016-12-28"], ["900110", "2017-12-27"], ["900120", "2016-06-29"], ["900140", "2018-12-27"],
       ["900250", "2016-12-28"]]
LINE_6800 = "006800,2026-03-16,2026-03-17,0.0073206,20260313800897,1,미래에셋증권"
LINE_KT16 = "145270,2016-12-28,2016-12-31,0.02,20161215801168,0,케이탑리츠"


@pytest.fixture
def log(monkeypatch):
    return K.Log(monkeypatch)


def rows_of(sdf):
    return [(c["t"], c["d"], c["dr"], c["x"], c["rc"], c["whole"], c["filer"]) for c in sdf]


def sd_of(hold):
    return [x for x in hold if x[2] == "sdiv_filing"]


SEED_PATH = F.KR_HOLD_SDIV_PATH      # 저장소의 파일 (시험이 F.KR_HOLD_SDIV_PATH 를 바꿔도)


def lines():
    with open(SEED_PATH, encoding="utf-8") as f:
        return f.read().splitlines()


def tampered(tmp_path, old, new, name="sdiv.csv"):
    ls = lines()
    assert ls.count(old) == 1, old
    ls = [new if x == old else x for x in ls] if new is not None else [x for x in ls if x != old]
    p = tmp_path / name
    p.write_text("\n".join(ls) + "\n", encoding="utf-8")
    return str(p)


def doc_bytes(rc):
    with open(os.path.join(F.KR_HOLD_SDIV_DOCS, f"{rc}.xml"), "rb") as f:
        return f.read()


def step(prev=None, kr=KR, **kw):
    sp = {"splits": [], "splitsFrom": V.SPLITS_FROM}
    return F.kr_splits_step(sp, prev, kr, None, TODAY, [], px_date=PX, daum=lambda c, n: 1 / 0, bonus=True, bseed=[], **kw)


# ── 1. 시드 파일과 로더 ─────────────────────────────────────────────────────────────────────────────────────────────

def test_the_file_has_the_eleven_events_and_each_matches_its_filing():
    """11줄 (#286 의 10건 + 미래에셋증권) · whole 은 006800 만 · 줄마다 배당락 날이 그 배당기준일의 배당락 날 (관문의 kr_sdiv_day_ok) · 공시 원문 (제목의
    회사 · 주식배당결정 · 1주당 배당주식수 · 배당기준일) 과 맞아요. 원문 폴더에는 그 11개만."""
    sdf, bad = F.load_kr_hold_sdiv(today=TODAY)
    assert bad == [] and rows_of(sdf) == WANT
    assert sorted(os.listdir(F.KR_HOLD_SDIV_DOCS)) == sorted(f"{w[4]}.xml" for w in WANT)
    for c in sdf:
        assert V.kr_sdiv_day_ok(dt.date.fromisoformat(c["d"]), dt.date.fromisoformat(c["dr"])), c
        text = F.dvwhy_doc_text({f"{c['rc']}.xml": doc_bytes(c["rc"])}, c["rc"])
        assert F.kr_hold_sdiv_doc_why(text, c) is None, c
        f, _why = F._kr_sdiv_form(F._kr_sdiv_plain(text))
        assert f["x"] == c["x"] and f["dr"] == c["dr"], (c, f)
    # 모두 3% 시드 규칙에 걸리지 않는 것만이 아니에요 — 시세가 기준가를 보여 주지 못한 것 (그래서 odd 시드에는 없어요)
    odd = {(c["t"], c["day"]) for c in F.load_kr_hold_odd(today=TODAY)}
    assert not odd & {(w[0], w[1]) for w in WANT}


@pytest.mark.parametrize("old, new, why", [
    (LINE_KT16, LINE_KT16.replace(",0.02,", ",0.03,"), "1주당 배당주식수가 공시 (0.02) 와 달라요"),
    (LINE_6800, LINE_6800.replace("0.0073206", "0.00732"), "1주당 배당주식수가 공시 (0.0073206) 와 달라요"),
    (LINE_KT16, LINE_KT16.replace("2016-12-31", "2016-12-30"), "배당기준일이 공시 (2016-12-31) 와 달라요"),
    (LINE_KT16, LINE_KT16.replace("2016-12-28", "2016-12-27"), "배당락 날이 그 배당기준일의 배당락 날이 아니에요"),
    (LINE_6800, LINE_6800.replace("2026-03-16", "2026-03-13"), "배당락 날이 그 배당기준일의 배당락 날이 아니에요"),
    (LINE_KT16, LINE_KT16.replace("20161215801168", "20161215801169"), "공시 원문 파일이 없어요"),
    (LINE_KT16, LINE_KT16.replace("20161215801168", "20161229801168"), "접수번호"),
    (LINE_KT16, LINE_KT16.replace("20161215801168", "2016121580116"), "접수번호"),
    (LINE_KT16, LINE_KT16.replace(",케이탑리츠", ",케이티비리츠"), "공시를 낸 회사가 케이탑리츠 이에요"),
    (LINE_KT16, LINE_KT16.replace(",케이탑리츠", ","), "filer"),
    (LINE_KT16, LINE_KT16.replace(",0,케이", ",2,케이"), "whole (0 · 1)"),
    (LINE_KT16, LINE_KT16.replace(",0.02,", ",0.0200000000001,"), "1주당 배당주식수 (0 < x ≤ 1"),
    (LINE_KT16, LINE_KT16.replace(",0.02,", ",1.02,"), "1주당 배당주식수 (0 < x ≤ 1"),
    (LINE_KT16, LINE_KT16.replace("145270", "14527"), "코드 모양"),
    (LINE_KT16, LINE_KT16.rsplit(",", 1)[0], "칸이 6개"),
    (LINE_6800, LINE_6800.replace("2026-03-16,2026-03-17", "2027-03-16,2027-03-17"), "배당락 날 (2016-01-01 ~ 오늘)"),
])
def test_a_line_that_disagrees_with_its_filing_is_refused_alone(tmp_path, old, new, why):
    """틀린 줄 하나 (Jack 3a "One bad row must reject that row only, not the whole file"): 그 줄만 bad (까닭 · 파일의 줄 번호 · 그 줄) · 나머지 10줄은
    그대로 읽어요."""
    sdf, bad = F.load_kr_hold_sdiv(tampered(tmp_path, old, new), today=TODAY)
    assert len(bad) == 1 and why in bad[0]["why"], bad
    assert bad[0]["ln"] == new[:80] and lines()[bad[0]["i"] - 1] == old
    assert bad[0]["t"] == (None if new.startswith("14527,") else old[:6])
    assert rows_of(sdf) == [w for w in WANT if ",".join([w[0], w[1]]) != ",".join(old.split(",")[:2])]


def test_a_line_twice_and_a_file_without_its_header(tmp_path):
    """같은 (코드, 배당락 날) 두 번: 둘째 줄만 받지 않아요. 머리줄이 틀리거나 파일이 없으면 멈춰요 (부르는 쪽이 지난 발행본의 줄을 모두 이어요)."""
    ls = lines()
    i = ls.index(LINE_KT16)
    twice = tmp_path / "twice.csv"
    twice.write_text("\n".join(ls[:i + 1] + [LINE_KT16] + ls[i + 1:]) + "\n", encoding="utf-8")
    sdf, bad = F.load_kr_hold_sdiv(str(twice), today=TODAY)
    assert rows_of(sdf) == WANT and [(b["why"], b["i"]) for b in bad] == [("같은 (코드, 배당락 날) 두 번", i + 2)]
    nohead = tmp_path / "nohead.csv"
    nohead.write_text("\n".join(x for x in ls if not x.startswith("code,")) + "\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="머리줄"):
        F.load_kr_hold_sdiv(str(nohead), today=TODAY)
    with pytest.raises(FileNotFoundError):
        F.load_kr_hold_sdiv(str(tmp_path / "없음.csv"), today=TODAY)


def _docs_with(tmp_path, rc, data):
    d = tmp_path / "docs"
    shutil.copytree(F.KR_HOLD_SDIV_DOCS, d)
    (d / f"{rc}.xml").write_bytes(data)
    return str(d)


@pytest.mark.parametrize("make, why", [
    (lambda: open(os.path.join(ROOT, "tests", "fixtures", "kr_splits", "doc_20210225800978.xml"), "rb").read(), "공시의 제목이 주식배당결정이 아니에요"),
    (lambda: open(os.path.join(ROOT, "tests", "fixtures", "kr_sdiv", "20181219800160.xml"), "rb").read(), "공시를 낸 회사가 일동홀딩스 이에요"),
    (lambda: doc_bytes("20161215801168").decode("cp949").replace(">0.02<", ">0.03<", 1).encode("cp949"), "1주당 배당주식수가 공시 (0.03) 와 달라요"),
    (lambda: doc_bytes("20161215801168").decode("cp949").replace("2016-12-31", "2016-12-30").encode("cp949"), "배당기준일이 공시 (2016-12-30) 와 달라요"),
    (lambda: doc_bytes("20161215801168").decode("cp949").replace("주식배당 결정", "주식분할 결정").encode("cp949"), "주식배당 결정 공시가 아니에요"),
    (lambda: b"", "공시의 제목이 주식배당결정이 아니에요"),
])
def test_a_document_that_does_not_say_the_line_refuses_that_line_alone(tmp_path, make, why):
    """공시 원문 쪽이 틀린 날 (다른 공시 · 다른 회사의 주식배당 · 비율 · 기준일 · 본문이 주식배당 결정이 아님 · 빈 파일): 그 줄만 받지 않아요."""
    sdf, bad = F.load_kr_hold_sdiv(today=TODAY, docs=_docs_with(tmp_path, "20161215801168", make()))
    assert [(b["t"], b["i"]) for b in bad] == [("145270", lines().index(LINE_KT16) + 1)] and why in bad[0]["why"], bad
    assert len(sdf) == 10 and ("145270", "2016-12-28") not in {(c["t"], c["d"]) for c in sdf}


def test_the_reader_of_the_form_reads_every_stock_dividend_filing_as_before():
    """_kr_sdiv_form 으로 나눈 parse_kr_sdiv_doc (12c) 은 그대로: 저장소의 주식배당 픽스처마다 같은 판정 (tests/test_kr_sdiv.py 가 값을 봐요) · 이 파일의
    공시 원문도 읽어요 (006800 · 145270 2017 은 배당주식총수가 x × 보통주 수와 맞지 않아 'tie' — 12c 가 남긴 까닭)."""
    fx = os.path.join(ROOT, "tests", "fixtures", "kr_sdiv")
    for name in sorted(os.listdir(fx)):
        if not name.endswith(".xml"):
            continue
        rc = name[:-4]
        with open(os.path.join(fx, name), "rb") as f:
            text = F.dvwhy_doc_text({name: f.read()}, rc)
        got = F.parse_kr_sdiv_doc(text, rc)
        f2, why = F._kr_sdiv_form(F._kr_sdiv_plain(text))
        assert f2 is not None or got[0] is None, (name, got)
        if f2 is not None and got[0] is not None:
            assert got[0]["x"] == f2["x"] and got[0]["dr"] == f2["dr"], (name, got, f2)
    for w in WANT:
        got = F.parse_kr_sdiv_doc(F.dvwhy_doc_text({f"{w[4]}.xml": doc_bytes(w[4])}, w[4]), w[4])
        assert got[0] is None or (got[0]["x"] == w[3] and got[0]["dr"] == w[2]), (w, got)


# ── 2. 목록에 더하기 ──────────────────────────────────────────────────────────────────────────────────────────────

def test_each_line_leaves_holdings_out_on_its_ex_day_and_never_changes_a_count(log):
    """오늘 목록의 종목마다 [코드, 배당락 날, "sdiv_filing"] 한 줄 · holdWhole 은 006800 만 · splits · splitsKr.rows · sdiv 는 이 파일이 없는 날과 같아요
    (주식 수를 바꾸지 않아요 · 확인한 것으로 세지 않아요) · 매 실행 줄마다 이름이 '!!' 로."""
    out = step()
    sk = out["splitsKr"]
    assert sd_of(sk["hold"]) == [x + ["sdiv_filing"] for x in SDF]
    assert sk["holdWhole"] == [["006800", "2026-03-16", 0.0073206]] and "holdErr" not in sk
    assert log.has("!! 시세로 확인하지 못한 주식배당 11건 — 보유 종목만 합계에서 빼요 (공시 번호 · 비율 · 기준일): ",
                   "006800 미래에셋증권 2026-03-16 (20260313800897 · ×1.0073206 · 기준일 2026-03-17 · 한 주 이상 받는 보유만)",
                   "145270 케이탑리츠 2021-12-29 (20211215801230 · ×1.04 · 기준일 2021-12-31)",
                   "900140 엘브이엠씨홀딩스 2018-12-27 (20181219800084 · ×1.07 · 기준일 2018-12-31)",
                   "→ 더한 줄 11 (그중 한 주 이상 받는 보유만 빼는 줄 1 · splitsKr.holdWhole)")
    none = step(sfile=[])
    for k in ("splits", "splitsFrom"):
        assert out.get(k) == none.get(k)
    sk0 = none["splitsKr"]
    assert sd_of(sk0["hold"]) == [] and sk0.get("holdWhole") == []
    assert {k: v for k, v in sk.items() if k not in ("hold", "holdWhole")} == {k: v for k, v in sk0.items() if k not in ("hold", "holdWhole")}
    assert [x for x in sk["hold"] if x[2] != "sdiv_filing"] == sk0["hold"]
    assert not any(r[0] in NAMES for r in out["splits"]) and not any(r[0] in NAMES for r in sk.get("rows") or [])


def test_only_stocks_in_todays_list_and_the_exact_day_drops():
    """오늘 목록에 없는 종목은 세기만 (unlisted) · 같은 날의 실린 줄 · nofile 이면 빠지고 (holdWhole 도) · 같은 날의 다른 출처 줄이 있으면 그 줄이 남아요
    (dup · holdWhole 없음 → 2.0 이 그 전에 산 보유를 모두 빼요) · 며칠 떨어진 줄로는 빠지지 않아요."""
    sdf, _ = F.load_kr_hold_sdiv(today=TODAY)
    listed = {"006800": 1.0, "145270": 1.0}
    hold, whole, n, state = F.kr_hold_sdiv_add([], None, listed, [], [], sdf)
    assert sd_of(hold) == [["006800", "2026-03-16", "sdiv_filing"]] + [x + ["sdiv_filing"] for x in SDF if x[0] == "145270"]
    assert whole == [["006800", "2026-03-16", 0.0073206]] and n["unlisted"] == 5 and n["sdiv"] == 6
    hold, whole, n, state = F.kr_hold_sdiv_add([], None, listed, [["006800", "2026-03-16", 1.0073206]], [["145270", "2021-12-29", 1.04, "nodoc"]], sdf)
    assert ["006800", "2026-03-16", "sdiv_filing"] not in hold and ["145270", "2021-12-29", "sdiv_filing"] not in hold and whole == []
    assert n["row"] == 1 and n["nofile"] == 1 and state[("006800", "2026-03-16")] == "row"
    hold, whole, n, state = F.kr_hold_sdiv_add([["006800", "2026-03-16", "bwait"]], None, listed, [["145270", "2021-12-30", 1.04]], [], sdf)
    assert ["006800", "2026-03-16", "bwait"] in hold and ["006800", "2026-03-16", "sdiv_filing"] not in hold and whole == [] and n["dup"] == 1
    assert ["145270", "2021-12-29", "sdiv_filing"] in hold                                      # 하루 떨어진 줄로는 빠지지 않아요


PREV = {"splitsKr": {"hold": [["145270", "2016-12-28", "sdiv_filing"], ["145270", "2015-06-01", "sdiv_filing"], ["006800", "2026-03-16", "sdiv_filing"],
                              ["999990", "2020-01-02", "sdiv_filing"], ["000100", "2026-01-05", "wait"]],
                     "holdWhole": [["006800", "2026-03-16", 0.0073206]]}}


def test_one_bad_line_carries_that_stocks_last_lines_and_the_gate_warns(log, monkeypatch, tmp_path):
    """틀린 줄 하나: 그 줄만 받지 않고, 그 종목의 지난 발행본 sdiv_filing 줄 중 오늘 파일에 없는 것을 이어요 (holdWhole 없이 — 2.0 이 그 날 전에 산 보유를
    모두 빼요) · 나머지 10줄은 오늘 파일 그대로 · holdErr · 관문의 두 hold 줄이 노래요 (예전 odd 시드의 틀린 줄처럼) · 실패는 없어요."""
    monkeypatch.setattr(F, "KR_HOLD_SDIV_PATH", tampered(tmp_path, LINE_6800, LINE_6800.replace("0.0073206", "0.00732")))
    sk = step(PREV)["splitsKr"]
    # 006800 2026-03-16 은 지난 발행본에서 (같은 날 · 출처 그대로) · 다른 종목의 지난 줄 (145270 2015-06-01) 은 오늘 파일이 정해요 (없으니 빠져요)
    assert sd_of(sk["hold"]) == [x + ["sdiv_filing"] for x in SDF] and ["145270", "2015-06-01", "sdiv_filing"] not in sk["hold"]
    assert sk["holdWhole"] == [] and sk["holdErr"] is True
    assert log.has("!! 시세로 확인하지 못한 주식배당 (data/kr_hold_sdiv_filing.csv) 의 틀린 줄 1 — 그 줄만 받지 않았어요 (나머지 10줄은 읽었어요)",
                   "그 종목의 지난 발행본 sdiv_filing 줄 1을 이어요", "1주당 배당주식수가 공시 (0.0073206) 와 달라요", "holdErr")
    assert log.has("!! 시세로 확인하지 못한 주식배당 10건", "지난 발행본에서 이은 줄: 006800 미래에셋증권 2026-03-16 · 지난 발행본에서 이음", "더한 줄 11",
                   "한 주 이상 받는 보유만 빼는 줄 0")
    rep = V.Report()
    V.check_kr_split_hold(rep, {"splitsKr": sk})
    assert T196.row(rep, V.KR_HOLD_ERR_ROW)[3] == "WARN" and T196.row(rep, V.KR_HOLD_ROW)[3] == "WARN" and not rep.failed
    # 코드를 읽지 못한 줄: 모든 종목의 지난 줄 중 오늘 파일에 없는 것 (145270 2015-06-01 · 오늘 목록에 없는 999990 은 세기만)
    log.lines.clear()
    monkeypatch.setattr(F, "KR_HOLD_SDIV_PATH", tampered(tmp_path, LINE_KT16, "14527" + LINE_KT16[6:], "b.csv"))
    sk = step(PREV)["splitsKr"]
    assert ["145270", "2015-06-01", "sdiv_filing"] in sk["hold"] and ["145270", "2016-12-28", "sdiv_filing"] in sk["hold"]
    assert sk["holdWhole"] == [["006800", "2026-03-16", 0.0073206]] and sk["holdErr"] is True
    assert log.has("그 종목 (코드를 읽지 못한 줄이 있어 모든 종목)의 지난 발행본 sdiv_filing 줄 2을 이어요", "코드 모양")
    assert log.has("지난 발행본에서 이은 줄: 145270 케이탑리츠 2015-06-01 · 지난 발행본에서 이음, 145270 케이탑리츠 2016-12-28 · 지난 발행본에서 이음, "
                   "999990 2020-01-02 · 오늘 목록에 없는 종목")


def test_a_file_that_cannot_be_read_carries_every_last_line_without_hold_whole(log, monkeypatch, tmp_path):
    """파일이 없는 날 (머리줄이 틀린 날도): 지난 발행본의 sdiv_filing 줄을 모두 이어요 (오늘 목록의 종목만) · holdWhole 없이 (2.0 이 006800 의 136주도 빼요 ·
    안전한 쪽) · holdErr · 크게."""
    monkeypatch.setattr(F, "KR_HOLD_SDIV_PATH", str(tmp_path / "없음.csv"))
    sk = step(PREV)["splitsKr"]
    assert sd_of(sk["hold"]) == [["006800", "2026-03-16", "sdiv_filing"], ["145270", "2015-06-01", "sdiv_filing"], ["145270", "2016-12-28", "sdiv_filing"]]
    assert sk["holdWhole"] == [] and sk["holdErr"] is True
    assert log.has("!! 시세로 확인하지 못한 주식배당 (data/kr_hold_sdiv_filing.csv) 을 읽지 못했어요 (FileNotFoundError", "지난 발행본의 sdiv_filing 줄을 이어요")
    assert log.has("!! 시세로 확인하지 못한 주식배당 — 파일을 읽지 못했어요", "지난 발행본의 sdiv_filing 줄 4 중 3줄을 이었어요", "unlisted 1", "holdWhole 없이")


def test_a_stop_while_adding_carries_and_a_second_stop_adds_nothing(log, monkeypatch):
    real = F.kr_hold_sdiv_add
    calls = []

    def once(*a):
        calls.append(a[5])
        if len(calls) == 1:
            raise KeyError("x")
        return real(*a)
    monkeypatch.setattr(F, "kr_hold_sdiv_add", once)
    sdf, _ = F.load_kr_hold_sdiv(today=TODAY)
    hold, whole, err = F.kr_hold_sdiv_step([["000100", "2026-01-05", "wait"]], PREV, {"145270": 1.0}, [], [], sdf)
    assert err is True and calls[1] is None and whole == [] and sd_of(hold) == [["145270", "2015-06-01", "sdiv_filing"], ["145270", "2016-12-28", "sdiv_filing"]]
    assert log.has("!! 시세로 확인하지 못한 주식배당 — 줄을 더하다 멈췄어요 (KeyError", "holdWhole 없이")
    monkeypatch.setattr(F, "kr_hold_sdiv_add", lambda *a: 1 / 0)
    hold, whole, err = F.kr_hold_sdiv_step([["000100", "2026-01-05", "wait"]], PREV, {"145270": 1.0}, [], [], sdf)
    assert err is True and whole == [] and hold == [["000100", "2026-01-05", "wait"]]
    assert log.has("!! 보유 종목 빼기 목록: 시세로 확인하지 못한 주식배당 (sdiv_filing)", "잇지 못했어요 (ZeroDivisionError)", "splitsKr.holdErr")


def test_a_day_the_list_is_carried_keeps_the_lines_but_not_hold_whole(log, monkeypatch):
    """목록을 오늘 만들지 못한 날 (kr_hold_carry · 단계 전체가 멈춘 날): 지난 발행본의 sdiv_filing 줄은 출처 그대로 · 그 날 그대로만 견줘요 · holdWhole
    은 없어요 (2.0 이 그 날 전에 산 보유를 모두 빼요 · 안전한 쪽)."""
    hold = F.kr_hold_carry(PREV, [["145270", "2016-12-29", 1.02]], [], "시험")
    assert ["145270", "2016-12-28", "sdiv_filing"] in hold and ["006800", "2026-03-16", "sdiv_filing"] in hold
    monkeypatch.setattr(F, "_kr_splits_fields", lambda *a, **k: 1 / 0)
    _rows, info = F.kr_splits_fields(PREV, KR, [], None, TODAY, seed=[], px_date=PX, bseed=[], oseed=[], sfile=[])
    assert ["006800", "2026-03-16", "sdiv_filing"] in info["hold"] and "holdWhole" not in info and info["holdErr"] is True


# ── 3. odd 시드의 틀린 줄도 그 줄만 (Jack 3a) ──────────────────────────────────────────────────────────────────────

def test_one_bad_odd_seed_line_is_refused_alone_and_the_gate_still_warns(log, monkeypatch, tmp_path):
    """odd 시드 (data/kr_hold_seed.csv) 의 틀린 줄 하나: 2026-12-30 까지는 파일 전체를 받지 않았어요 (지난 발행본의 odd 줄을 모두). 이제 그 줄만 (Jack 3a) —
    다른 종목의 줄은 오늘 시드에서 · 그 종목은 지난 발행본의 odd 줄을 이어요 · holdErr · 관문의 두 hold 줄이 노래요 (예전과 같은 경고). 엄격한 로더
    (load_kr_hold_odd · 도구 · 로더 시험) 는 그대로 파일 전체를 받지 않아요."""
    path = KO.tampered(tmp_path, lambda ln: KO.cols(ln, kind="spinoff"))
    monkeypatch.setattr(F, "KR_HOLD_ODD_PATH", path)
    with pytest.raises(RuntimeError, match="번째 줄: 003550"):
        F.load_kr_hold_odd(path, today=KO.TODAY)
    rows, bad = F.load_kr_hold_odd_rows(path, today=KO.TODAY)
    assert len(rows) == len(KO.SEED) - 1 and [(b["t"], b["ln"][:6]) for b in bad] == [("003550", "003550")]
    sk = KO.step(KO.PREV, K.kr_rows("003550", "012450", "000300"))
    assert KO.odd_of(sk["hold"]) == [["000300", "2024-10-28", "odd"], ["003550", "2021-05-27", "odd"], ["012450", "2024-09-27", "odd"]]
    assert sk["holdErr"] is True
    rep = V.Report()
    V.check_kr_split_hold(rep, {"splitsKr": sk})
    assert T196.row(rep, V.KR_HOLD_ERR_ROW)[3] == "WARN" and "holdErr" in T196.row(rep, V.KR_HOLD_ROW)[1] and not rep.failed
    # 그 종목이 지난 발행본에 없으면 오늘은 그 줄 없이 (크게 · holdErr) — 예전에는 모든 odd 줄이 지난 발행본 것이었어요
    log.lines.clear()
    sk = KO.step({"splitsKr": {"hold": [["000300", "2024-10-28", "odd"]]}}, K.kr_rows("003550", "012450"))
    assert KO.odd_of(sk["hold"]) == [["012450", "2024-09-27", "odd"]] and sk["holdErr"] is True
    assert log.has("틀린 줄 1", "지난 발행본 odd 줄 0을 이어요", "003550")


# ── 4. 관문 (경고만) ─────────────────────────────────────────────────────────────────────────────────────────────

def test_the_gate_names_the_source_and_warns_on_a_hold_whole_that_does_not_match():
    assert V.KR_HOLD_SRC_KO["sdiv_filing"] == "시세로 확인 못한 주식배당 (공시)" and set(F.KR_HOLD_SRC) == set(V.KR_HOLD_SRC_KO)
    good = {"splitsKr": {"hold": [x + ["sdiv_filing"] for x in SDF], "holdWhole": [["006800", "2026-03-16", 0.0073206]]}}
    rep = V.Report()
    V.check_kr_split_hold(rep, good)
    r = T196.row(rep, V.KR_HOLD_ROW)
    assert r[3] == "PASS" and "시세로 확인 못한 주식배당 (공시) 11" in r[1] and "한 주 이상 받는 보유만 빼는 주식배당 1" in r[1], r
    for hw in ([["006800", "2026-03-17", 0.0073206]], [["006800", "2026-03-16", 1.5]], [["006800", "2026-03-16", "0.0073206"]], "x",
               [["006800", "2026-03-16", 0.0073206]] * 2, [["006800", "2026-03-16", float("nan")]], [["006800", "2026-03-16", True]], [None]):
        bad = {"splitsKr": {"hold": good["splitsKr"]["hold"], "holdWhole": hw}}
        rep = V.Report()
        V.check_kr_split_hold(rep, bad)
        r = T196.row(rep, V.KR_HOLD_ROW)
        assert r[3] == "WARN" and "holdWhole 의 줄" in r[1] and not rep.failed, (hw, r)


# ── 5. 2.0 (Node) ─────────────────────────────────────────────────────────────────────────────────────────────

NODE_ONLY = A.pytestmark
_SK = {"v": 2, "nofile": [], "hold": [x + ["sdiv_filing"] for x in SDF], "holdWhole": [["006800", "2026-03-16", 0.0073206]]}
APP = """
const MI = kr('006800', '미래에셋증권', 20000, { ind: 'fin' });
const KT = kr('145270', '케이탑리츠', 1000, { ind: 'reit' });
const ST2 = STOCKS.concat([MI, KT]);
const ctx2 = ctxOf(ST2);
const load = (sk) => loadOf(dataOf(sk, ST2));
const hMI = (p, s = []) => held(MI, p, s);
const hKT = (p, s = []) => held(KT, p, s);
const money = (deck) => { const de = R.evaluateDeck(deck, ctx2); const m = T.deckMoney(deck, de, ctx2);
  return { spl: m.spl ? m.spl.map((x) => x.t) : null, value: m.value ?? null,
    line: m.spl ? text(renderToStaticMarkup(h(TR.SpNote, { spl: m.spl, deckId: deck.id }))) : null }; };
"""


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in A._B:
        shutil.rmtree(A._B.pop("p"), ignore_errors=True)


@NODE_ONLY
def test_mirae_asset_holdings_stay_unless_they_would_gain_a_whole_share():
    """Jack 3b: 2026-03-16 (배당락) 전에 136주 — 0.996주라 한 주도 받지 못해 주식 수가 맞아요 → 합계에 그대로 · 137주 — 1주를 받아요 → #213 의 줄로 빠져요.
    기록 묶음 (#256): 70 + 67 = 137 은 빠지고 · 137 산 뒤 1주 팔면 136 이라 남아요 · 03-16 에 산 것은 그대로 · 날짜 없이 넣은 포트폴리오는 만든 날로.
    주식 수는 바꾸지 않아요: 136주는 136주 그대로 셉니다."""
    got = A.run(A.HOLD_ONLY + APP + """
      const ld = load(SK);
      const imp = (createdAt, qty) => { const d = imported([{ t: MI.t, nk: MI.nk, qty }], createdAt); const v = P.pfRows(d, ctx2);
        return v.rows.map((r) => [r.t, !!r.spl]); };
      out = { status: ld.status, warns: warns.filter((w) => w.includes('splitsKr')),
        b136: hMI([buy(MI.t, 136, 20000, '2026-01-05')]), b137: hMI([buy(MI.t, 137, 20000, '2026-01-05')]),
        b137fri: hMI([buy(MI.t, 137, 20000, '2026-03-13')]), on137: hMI([buy(MI.t, 137, 20000, '2026-03-16')]),
        after: hMI([buy(MI.t, 1000, 20000, '2026-04-01')]),
        two: hMI([buy(MI.t, 70, 20000, '2025-06-02'), buy(MI.t, 67, 20000, '2026-02-02')]),
        soldOne: hMI([buy(MI.t, 137, 20000, '2025-06-02')], [sell(MI.t, 1, 20000, '2026-03-12')]),
        soldAfter: hMI([buy(MI.t, 137, 20000, '2025-06-02')], [sell(MI.t, 137, 20000, '2026-04-01')]),
        big: hMI([buy(MI.t, 5000, 20000, '2024-01-02')]),
        saleCard136: S.spSaleOver(recs([buy(MI.t, 136, 20000, '2026-01-05')]), MI.t, MI, null, '2026-05-01'),
        saleCard137: S.spSaleOver(recs([buy(MI.t, 137, 20000, '2026-01-05')]), MI.t, MI, null, '2026-05-01'),
        impOld136: imp('2026-01-02', 136), impOld137: imp('2026-01-02', 137), impNew137: imp('2026-03-20', 137),
        m136: money(built([DA, MI], [buy(DA.t, 1, 90000, '2026-10-01'), buy(MI.t, 136, 20000, '2026-01-05')])),
        m137: money(built([DA, MI], [buy(DA.t, 1, 90000, '2026-10-01'), buy(MI.t, 137, 20000, '2026-01-05')])),
        days: S.spDays(MI.t, MI, null) };""", SK=_SK)
    assert got["status"] == "ok" and got["warns"] == []
    assert got["b136"] is False and got["b137"] is True and got["b137fri"] is True and got["on137"] is False and got["after"] is False
    assert got["two"] is True and got["soldOne"] is False and got["soldAfter"] is True and got["big"] is True
    assert got["saleCard136"] is False and got["saleCard137"] is True
    assert got["impOld136"] == [["006800", False]] and got["impOld137"] == [["006800", True]] and got["impNew137"] == [["006800", False]]
    assert got["m136"] == {"spl": None, "value": 100000 + 136 * 20000, "line": None}                # 136주 그대로 (주식 수를 바꾸지 않아요)
    m = got["m137"]
    assert m["spl"] == ["006800"] and m["value"] == 100000 and m["line"].startswith(A.LEFT.split("{n}")[0] + "1개(미래에셋증권 ")
    assert m["line"].endswith(")는 빼고 계산했어요.")
    assert got["days"] == ["2026-03-16"]


@NODE_ONLY
def test_without_a_matching_hold_whole_every_holding_over_the_day_is_left_out():
    """holdWhole 이 없거나 (예전 파일 · 이은 날) hold 의 sdiv_filing 줄과 맞지 않으면: 그 날 전에 산 보유를 모두 빼요 (안전한 쪽) · 맞지 않는 줄은 console 에."""
    got = A.run(A.HOLD_ONLY + APP + """
      const r = {};
      const one = (name, sk) => { warns.length = 0; load(sk); r[name] = { b136: hMI([buy(MI.t, 136, 20000, '2026-01-05')]),
        b137: hMI([buy(MI.t, 137, 20000, '2026-01-05')]), warns: warns.filter((w) => w.includes('holdWhole')) }; };
      const { holdWhole: _hw, ...noWhole } = SK;
      one('none', noWhole);
      one('wrongDay', { ...SK, holdWhole: [['006800', '2026-03-17', 0.0073206]] });
      one('otherSrc', { ...SK, hold: SK.hold.map((x) => (x[0] === '006800' ? ['006800', '2026-03-16', 'bwait'] : x)) });
      one('alsoOther', { ...SK, hold: SK.hold.concat([['006800', '2026-03-16', 'odd']]) });
      one('nofileDay', { ...SK, nofile: [['006800', '2026-03-16', 1.0073206, 'nodoc']] });
      one('badX', { ...SK, holdWhole: [['006800', '2026-03-16', 2]] });
      one('notList', { ...SK, holdWhole: 'x' });
      one('good', SK);
      out = r;""", SK=_SK)
    for k in ("none", "wrongDay", "otherSrc", "alsoOther", "nofileDay", "badX", "notList"):
        assert got[k]["b136"] is True and got[k]["b137"] is True, (k, got[k])
    assert got["none"]["warns"] == [] and all(got[k]["warns"] for k in ("wrongDay", "otherSrc", "alsoOther", "nofileDay", "badX", "notList")), got
    assert got["good"] == {"b136": False, "b137": True, "warns": []}


@NODE_ONLY
def test_k_top_reit_holdings_between_two_of_its_events():
    """케이탑리츠 (whole 0 · 모두 빼요): 2019-12-27 과 2021-12-29 사이에 산 것은 2021-12-29 를 넘겨 가져 빠지고 · 그 사이에 사고 다 판 것은 남아요 ·
    2018 사건을 넘겨 가지고 2019 에 판 것은 빠져요 (판 뒤에도 옛 주식 수) · 2021-12-29 에 산 것은 그대로 · 1주도 빠져요 (한 주를 받지 못해도 — whole 0)."""
    got = A.run(A.HOLD_ONLY + APP + """
      load(SK);
      out = { between: hKT([buy(KT.t, 100, 1000, '2020-01-02')]), betweenSold: hKT([buy(KT.t, 100, 1000, '2020-01-02')], [sell(KT.t, 100, 1000, '2021-06-01')]),
        overOld: hKT([buy(KT.t, 100, 1000, '2018-06-01')], [sell(KT.t, 100, 1000, '2019-01-02')]),
        soldBefore: hKT([buy(KT.t, 100, 1000, '2018-06-01')], [sell(KT.t, 100, 1000, '2018-12-20')]),
        onDay: hKT([buy(KT.t, 100, 1000, '2021-12-29')]), one: hKT([buy(KT.t, 1, 1000, '2021-01-04')]),
        heldDays: S.spHeldDays(recs([buy(KT.t, 100, 1000, '2017-01-02')]), KT.t, KT, null),
        m: money(built([DA, KT], [buy(DA.t, 1, 90000, '2026-10-01'), buy(KT.t, 100, 1000, '2020-01-02')])) };""", SK=_SK)
    assert got["between"] is True and got["betweenSold"] is False and got["overOld"] is True and got["soldBefore"] is False
    assert got["onDay"] is False and got["one"] is True
    assert got["heldDays"] == ["2017-12-27", "2018-12-27", "2019-12-27", "2021-12-29"]
    assert got["m"]["spl"] == ["145270"] and got["m"]["line"].startswith(A.LEFT.split("{n}")[0] + "1개(케이탑리츠 ")


@NODE_ONLY
def test_the_pipelines_own_list_reaches_2_0_as_is():
    """파이프라인이 만든 목록 그대로 (step · 저장소의 파일): 2.0 의 판정이 위와 같아요."""
    sk = step()["splitsKr"]
    got = A.run(A.HOLD_ONLY + APP + """
      load(SK);
      out = { b136: hMI([buy(MI.t, 136, 20000, '2026-01-05')]), b137: hMI([buy(MI.t, 137, 20000, '2026-01-05')]),
        kt: hKT([buy(KT.t, 100, 1000, '2020-01-02')]), ktAfter: hKT([buy(KT.t, 100, 1000, '2022-01-03')]),
        warns: warns.filter((w) => w.includes('splitsKr')) };""", SK=sk)
    assert got == {"b136": False, "b137": True, "kt": True, "ktAfter": False, "warns": []}, got


def test_the_old_app_never_reads_the_list_and_2_0_has_no_new_wording():
    """예전 뱁새 (baepsae.html) 는 splitsKr 도 holdWhole 도 읽지 않아요 · 2.0 (app.html) 은 holdWhole 을 읽고, 새 한국어 없이 #213 의 두 줄만."""
    with open(os.path.join(ROOT, "baepsae.html"), encoding="utf-8") as f:
        old = f.read()
    with open(os.path.join(ROOT, "app.html"), encoding="utf-8") as f:
        app = f.read()
    assert "splitsKr" not in old and "holdWhole" not in old and "sdiv_filing" not in old
    assert "holdWhole" in app and "sdiv_filing" in app
    with open(os.path.join(ROOT, "src", "v2", "spheld.js"), encoding="utf-8") as f:
        code = "\n".join(ln for ln in f.read().splitlines() if not ln.lstrip().startswith("//"))
    assert not re.search(r"[\uac00-\ud7a3]", code)
