# -*- coding: utf-8 -*-
"""손으로 확인한 틀린 지배주주 순이익 목록 (2026-12-16 · Jack 12-16 저녁 답 A1 · data/nio_known_wrong.csv · fetch_data.py load_nio_hand ·
nio_hand_mark · nio_guard 의 까닭 "hand" · nio_hand_report · 다시 읽기 nio2 · validate_data.py 지배주주 순이익 검사 줄).

2026-12-16 점검(발행본 pxDate 2026-12-15)이 회사 자신의 DART 사업보고서와 맞춰 틀렸다고 확인한 32개 회사-해 중 지배주주 순이익 검사(#262)가
그날 잡지 못하는 24줄을 이름으로 #262 와 같은 길로 비워요: 올해면 소수주주 몫이 작을 때 Jack 의 E1 줄 (PER·EPS·ROE 를 회사 전체 순이익으로)
· 아니면 비움 줄 (셋을 비워요), 지난 해면 그 해만 (E2 줄). 발행을 멈추지 않고, 오늘 데이터와 맞지 않는 줄은 크게 남겨요.
픽스처 tests/fixtures/dart_nio_hand_samples.json 은 올해 줄이 있는 다섯 회사의 실제 2025 사업보고서 줄이에요 (네트워크 없음)."""
import copy
import datetime as dt
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fetch_data as F  # noqa: E402
import validate_data as V  # noqa: E402

with open(os.path.join(ROOT, "tests", "fixtures", "dart_nio_hand_samples.json"), encoding="utf-8") as _f:
    ST = json.load(_f)["statements"]
# 2026-12-15 발행본의 주식 수 (corp.json epsIn.sh)
SH = {"019990": 9756088, "049630": 23365139, "080160": 18900000, "080520": 11322417, "182400": 72342431}
HEAD = "code,name,year,field,shown,right,cause,report\n"


def fin_of(t):
    return F.parse_dart_list(copy.deepcopy(ST[t]["rows"]))["_fin"]


def old_cache(f):
    """#262 전에 저장된 캐시 항목처럼 (증거 nioEv 없이)"""
    return {k: v for k, v in f.items() if k != F.NIO_EV_KEY}


def stock(t, fy=2025, cls="kr", shr=None):
    return {"t": t, "nk": f"회사{t}", "cls": cls, "fy": fy, "shr": shr or SH.get(t, 10_000_000), "price": 5000.0}


def row(t, y, shown, right=None, line=9):
    return {"t": t, "nk": f"회사{t}", "y": y, "f": "nio3", "shown": shown, "right": right, "cause": "까닭", "rc": "1", "line": line}


def write(tmp_path, body, head=HEAD):
    p = tmp_path / "hand.csv"
    p.write_text("# 설명 줄\n" + head + body, encoding="utf-8")
    return str(p)


# ── 1. 목록 파일 ─────────────────────────────────────────────
def test_the_shipped_list_is_well_formed():
    """줄 수나 회사를 묶어 두지 않아요 (줄을 빼거나 더 넓은 검사가 목록을 대신해도 시험을 고치지 않게 · 리뷰 #268 N4): 읽지 못한 줄이 없고,
    줄마다 칸이 다 있어요 — 지배주주 순이익(nio3) · 까닭 · 사업보고서 접수번호 14자리 · 바른 값은 틀린 값과 달라요 (모르면 빈 칸)."""
    rows, errs = F.load_nio_hand()
    assert errs == [] and rows
    with open(F.NIO_HAND_PATH, encoding="utf-8-sig") as fh:          # 머리줄 · 설명 줄 말고는 모두 줄이에요 (조용히 빠진 줄이 없어요)
        body = [ln for ln in fh.read().splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    assert body[0] == ",".join(F.NIO_HAND_COLS) and len(body) - 1 == len(rows)
    assert len({(r["t"], r["y"], r["f"]) for r in rows}) == len(rows)
    for r in rows:
        assert r["f"] in F.NIO_HAND_FIELDS and r["nk"] and r["cause"], r
        assert len(r["rc"]) == 14 and r["rc"].isdigit(), r
        assert r["right"] is None or abs(r["right"] - r["shown"]) > F.NIO_HAND_TOL, r


def test_the_shipped_list_matches_the_published_data_where_present():
    """저장소의 corp.json (매일 발행본 · CI 는 data 브랜치의 것을 받아요)에 그 회사 · 그 해 값이 있으면 목록의 틀린 값과 같아요 (비운 해 = 빈 칸이면
    넘어가요). 다르면 공시가 고쳐졌거나 새 사업보고서라 그 줄은 더 이상 쓰이지 않아요 (실행 로그 '!!' · 관문 경고) — 목록을 다시 봐야 해요.
    첫 발행 뒤에는 목록의 해가 모두 비어 있어 이 시험은 알림용이에요 (비교할 값이 남은 줄 = 더 이상 맞지 않는 줄만 봐요)."""
    path = os.path.join(ROOT, "corp.json")
    if not os.path.exists(path):
        pytest.skip("저장소에 corp.json 이 없어요")
    with open(path, encoding="utf-8") as fh:
        cby = {c.get("t"): c for c in (json.load(fh).get("companies") or []) if isinstance(c, dict)}
    rows, _ = F.load_nio_hand()
    seen, off = 0, []
    for r in rows:
        c = cby.get(r["t"]) or {}
        fy, n3 = c.get("fy"), c.get("nio3")
        if not (isinstance(fy, int) and isinstance(n3, list) and 0 <= fy - r["y"] < min(len(n3), 3)):
            continue
        v = n3[fy - r["y"]]
        if not isinstance(v, (int, float)):
            continue
        seen += 1
        if abs(v - r["shown"]) > F.NIO_HAND_TOL + 1e-9:
            off.append(f"{r['t']} {r['nk']} {r['y']}: 발행본 {v} ≠ 목록 {r['shown']}")
    print(f"발행본과 맞춰 본 줄 {seen} / {len(rows)}")
    if off:
        # 발행본이 목록에서 벗어난 건 코드 잘못이 아니라 공시가 고쳐졌거나 새 사업보고서가 나온 것 — 매일 실행 로그 '!!' 와 관문 경고가
        # 그날 바로 알려요. 여기서 실패시키면 상관없는 PR 의 CI 가 모두 막혀요 (#260 의 교훈). 그래서 이유와 줄을 이름 붙여 건너뛰어요.
        pytest.skip(f"발행본이 목록과 달라요 — 목록을 다시 볼 때예요 ({len(off)}줄): " + " · ".join(off))


def test_the_loader_never_raises_and_names_what_it_skips(tmp_path):
    assert F.load_nio_hand(str(tmp_path / "없음.csv"))[0] == []
    rows, errs = F.load_nio_hand(str(tmp_path / "없음.csv"))
    assert len(errs) == 1 and "읽지 못했어요" in errs[0]
    rows, errs = F.load_nio_hand(write(tmp_path, "019990,에너토크,2025,nio3,-44.3,-41.3,까닭,1\n", head="code,name,year\n"))
    assert rows == [] and len(errs) == 1 and "머리줄" in errs[0]
    body = ("019990,에너토크,2025,nio3,-44.3,-41.3,까닭,20260318000417\n"
            "19990,짧은 코드,2025,nio3,1,2,까닭,1\n"
            "019991,해,20x5,nio3,1,2,까닭,1\n"
            "019992,칸,2025,ni,1,2,까닭,1\n"
            "019993,숫자,2025,nio3,abc,2,까닭,1\n"
            "019994,무한,2025,nio3,inf,2,까닭,1\n"
            "019995,까닭 없음,2025,nio3,1,2,,1\n"
            "019996,칸 수,2025,nio3,1,2,까,닭,1\n"
            "019990,두 번,2025,nio3,-44.3,-41.3,까닭,1\n"
            "080520,오디텍,2025,nio3,13.2,,바른 값을 몰라요,20260319000430\n")
    rows, errs = F.load_nio_hand(write(tmp_path, body))
    assert [(r["t"], r["y"], r["shown"], r["right"]) for r in rows] == [("019990", 2025, -44.3, -41.3), ("080520", 2025, 13.2, None)]
    assert len(errs) == 8 and all("쓰지 않아요" in e for e in errs)
    assert rows[0]["line"] == 3                                       # 파일의 줄 번호 (설명 줄 · 머리줄 다음)
    # 쉼표가 든 까닭은 따옴표로 · 엑셀로 다시 저장해 BOM 이 붙어도 읽어요 (리뷰 #268 N2: 첫 설명 줄을 머리줄로 읽어 줄이 모두 빠지지 않게)
    p = tmp_path / "bom.csv"
    p.write_text("\ufeff# 설명 줄\n" + HEAD + '0007C0,아크릴,2023,nio3,-496.3,-49.6,"자릿수 실수 (−49,633,444,377원)",20260318001538\n',
                 encoding="utf-8")
    rows, errs = F.load_nio_hand(str(p))
    assert errs == [] and len(rows) == 1 and rows[0]["cause"] == "자릿수 실수 (−49,633,444,377원)" and rows[0]["right"] == -49.6
    p = tmp_path / "nul.csv"
    p.write_text("code,name\0,year\n", encoding="utf-8")                   # 이상한 머리줄 (NUL): 멈추지 않고 까닭 하나
    rows, errs = F.load_nio_hand(str(p))
    assert rows == [] and len(errs) == 1 and "머리줄" in errs[0]


# ── 2. 표시 (nio_hand_mark): 오늘 데이터와 맞는 줄만 ─────────────────────
def test_mark_only_rows_that_match_todays_figure():
    fm = {"019990": fin_of("019990"), "080160": fin_of("080160"), "111110": {"nio3": [1.0, None, 3.0], "ni": [1.0, 2.0, 3.0]},
          "222220": {"nio3": [1.0, 2.0, 3.0], "ni": [1.0, 2.0, 3.0], "cur": "USD"}, "333330": {"nio3": [1.0, 2.0, 3.0]}}
    kr = [stock("019990"), stock("080160"), stock("111110"), stock("222220"), stock("333330", fy=None), stock("444440", cls="us")]
    rows = [row("019990", 2025, -44.3), row("080160", 2023, 74.9), row("080160", 2024, 120.0), row("080160", 2022, 1.0),
            row("111110", 2024, 2.0), row("222220", 2025, 1.0), row("333330", 2025, 1.0), row("444440", 2025, 1.0), row("555550", 2025, 1.0),
            row("666660", 2025, 1.0)]
    fm["666660"] = None
    kr.append(stock("666660"))
    rec = F.nio_hand_mark(kr, fm, rows, ["7번째 줄 (…) — 쓰지 않아요"])
    assert rec["rows"] == 10 and rec["marked"] == [["019990", 2025], ["080160", 2023]] and rec["err"] == ["7번째 줄 (…) — 쓰지 않아요"]
    assert fm["019990"][F.NIO_HAND_KEY] == {0: {"y": 2025, "line": 9}} and fm["080160"][F.NIO_HAND_KEY] == {2: {"y": 2023, "line": 9}}
    why = {(x["t"], x["y"]): x["why"] for x in rec["stale"]}
    assert "목록의 120억과 달라요" in why[("080160", 2024)] and "123억" in why[("080160", 2024)]    # 공시가 고쳐졌거나 다른 보고서
    assert "3년 밖" in why[("080160", 2022)]
    assert why[("111110", 2024)] == "그 해가 이미 빈 칸이에요"
    assert "원화가 아니거나" in why[("222220", 2025)]
    assert why[("333330", 2025)] == "사업연도(fy)를 몰라요"
    assert why[("444440", 2025)] == why[("555550", 2025)] == "오늘 국내 목록에 없는 회사"
    assert why[("666660", 2025)] == "재무(지배주주 순이익)가 없어요"
    assert len(rec["stale"]) == 8
    json.dumps(rec, allow_nan=False)


def test_the_match_is_to_the_tenth():
    fm = {"019990": fin_of("019990")}
    rec = F.nio_hand_mark([stock("019990")], fm, [row("019990", 2025, -44.35)], ())
    assert rec["marked"] == [["019990", 2025]]
    fm = {"019990": fin_of("019990")}
    rec = F.nio_hand_mark([stock("019990")], fm, [row("019990", 2025, -44.4)], ())
    assert rec["marked"] == [] and F.NIO_HAND_KEY not in fm["019990"]


# ── 3. 비우기 (nio_guard 가 #262 와 같은 길로) ─────────────────────────────
def guard(kr, fm, rows, **k):
    mark = F.nio_hand_mark(kr, fm, rows, ())
    rec = F.nio_guard(kr, fm, {}, must=k.pop("must", ()), **k)
    return mark, rec, F.nio_hand_report(mark, rec, fm)


def test_this_year_with_a_small_minority_part_gets_e1():
    # 에너토크 2025: 지배주주 −44.3억 · 당기순이익 −41.3억 · 비지배지분 0 — 새로 읽은 사업보고서 (증거가 있어 소수주주 몫 0%)
    f = fin_of("019990")
    f["ttm"] = {"ni": -14.7, "nio": -17.7, "nioHow": "code"}
    f["nio"] = -44.3
    kr, fm = [stock("019990")], {"019990": f}
    mark, rec, hand = guard(kr, fm, [row("019990", 2025, -44.3)])
    assert f["nio3"] == [None, 5.3, -8.7] and f["nio"] is None and f["ttm"]["nio"] is None and f["nioBad"] == [0]
    assert f["nioMin"]["ok"] is True and not f.get("nioNa")
    assert F.eps_source(f)[:4] == (-14.7, "t", "ttm", "chk")             # 회사 전체 순이익 · Jack 의 E1 줄 (how chk)
    assert rec["bad"] == {"019990": [2025]} and rec["hy"] == {"019990": [2025]}
    assert hand["e1"] == ["019990 2025"] and hand["self"] == ["019990 2025"]      # 증거가 있으면 검사도 잡아요 (합계)
    corp = F.build_corp(kr, fm, "2026-12-17")["companies"][0]
    assert corp["nioChk"] == [2025] and corp["nioMin"]["ok"] is True and F.NIO_HAND_KEY not in corp


def test_this_year_without_evidence_is_left_to_the_blank_line():
    # 같은 회사, #262 전에 저장된 캐시 (증거 없음): 검사는 못 잡지만 목록이 잡아요 · 소수주주 몫을 잴 수 없어 PER·EPS·ROE 를 비워요 (#262 규칙)
    f = old_cache(fin_of("019990"))
    kr, fm = [stock("019990")], {"019990": f}
    mark, rec, hand = guard(kr, fm, [row("019990", 2025, -44.3)])
    assert F.nio_check(old_cache(fin_of("019990")), SH["019990"])["bad"] == {}
    assert f["nioBad"] == [0] and f["nioMin"] == {"ok": False, "nci": 0.0, "base": 41.3, "pct": 0.0, "why": "noCi"} and f["nioNa"] is True
    assert F.eps_source(f) is None
    assert hand["na"] == ["019990 2025"] and hand["self"] == [] and hand["e1"] == []
    s = stock("019990")
    s.update({"eps": 1.0, "per": 2.0, "roe": 3.0})
    F.fill_multiples([s], fm, {})
    assert s["eps"] is None and s["per"] is None and s["roe"] is None


# (2026-12-30 · Jack 12-23 답 2) 오디텍(080520)의 최신 분기 (2026 3분기) 모양 — 2026-12-18 발행부터 corp.json nioMin nci 6.0 · base 38.5 · big
# (픽스처는 2025 사업보고서뿐이라 분기 자료가 없어요 · tests/test_nio_wide.py ODT_Q3 와 같아요)
ODT_Q3 = {"ttm": {"ni": 38.5}, "bs2": {"eq": 1244.3, "eqo": 1238.3}}


@pytest.mark.parametrize("t, q, e1", [("080520", ODT_Q3, False), ("182400", None, True)])
def test_this_year_with_no_written_minority_profit_is_e1_unless_a_minority_shows(t, q, e1):
    # 예전 이름 test_this_year_with_no_minority_profit_line_and_no_comprehensive_share_is_blanked — 오디텍 2025 (13.2억 · 당기순이익 8.9억) ·
    # 엔케이젠바이오텍코리아 2025 (−99.9억 · −73.4억): 비지배지분 순이익 줄이 없거나 칸이 비어 #262 의 합계 검사는 못 잡아요 (더 넓은 검사는
    # 잡아요 · 손 목록 줄은 self) · 포괄손익의 비지배지분 몫이 없어요. (2026-12-30 · Jack 12-23 답 2) 사업보고서가 그해 소수주주를 하나도 보이지
    # 않으면 그 칸을 0 으로 봐 E1 (엔케이젠바이오텍코리아) · 최신 분기 비지배지분이 2% 선을 넘으면 그대로 비움 줄 (오디텍 6.0억 ÷ 38.5억 = 15.6%)
    f = fin_of(t) if q is None else {**fin_of(t), **copy.deepcopy(q)}
    shown = f["nio3"][0]
    assert F.nio_check(f, SH[t])["bad"].get(0) is None
    mark, rec, hand = guard([stock(t)], {t: f}, [row(t, 2025, shown)])
    assert f["nio3"][0] is None and 0 in f["nioBad"] and f["nio"] is None     # 오디텍은 증거가 있으면 2023·2024 를 검사가 스스로 잡아요
    if e1:
        assert f["nioMin"]["ok"] is True and f["nioMin"]["plBlank"] is True and not f.get("nioNa")
        assert F.eps_source(f)[1] == "t" and F.eps_source(f)[3] == "chk"
        assert hand["e1"] == [f"{t} 2025"] and hand["na"] == []
    else:
        assert f["nioMin"]["ok"] is False and f["nioMin"]["why"] == "big" and f["nioNa"] is True
        assert hand["na"] == [f"{t} 2025"]


def test_this_year_e1_for_the_three_continuing_operations_companies():
    # 재영솔루텍 · 모두투어: 지배주주 줄이 계속영업 몫만 — 검사가 세 해 모두 잡아요 (증거가 있을 때) · 소수주주 몫이 작아 E1
    for t, rows in (("049630", [row("049630", 2025, 105.7), row("049630", 2024, 85.3), row("049630", 2023, 35.8)]),
                    ("080160", [row("080160", 2025, 88.1), row("080160", 2024, 123.0), row("080160", 2023, 74.9)])):
        f = fin_of(t)
        mark, rec, hand = guard([stock(t)], {t: f}, rows)
        assert f["nio3"] == [None, None, None] and f["nioBad"] == [0, 1, 2] and f["nioMin"]["ok"] is True
        assert hand["e1"] == [f"{t} 2025"] and sorted(hand["e2"]) == [f"{t} 2023", f"{t} 2024"] and len(hand["self"]) == 3


def test_an_older_year_is_blanked_alone_and_eps_stays_on_the_owners_figure():
    # 아크릴 2023 처럼: 지난 해만 — EPS · PER · ROE 는 그대로 지배주주 (올해는 맞아요) · 그 해가 필요한 카드에 E2 줄 (앱: repair.js nioYear)
    f = {"nio3": [-28.1, -54.7, -496.3], "ni": [-28.1, -54.7, -49.6], "nio": -28.1, "epsRep": -350.0,
         "nioEv": {"m": None, "e": [-585.0, -2039.0, -1853.0], "c": None, "b": 0.0, "x": 0}}
    kr, fm = [stock("0007C0", shr=8030324)], {"0007C0": f}
    mark, rec, hand = guard(kr, fm, [row("0007C0", 2023, -496.3, -49.6)])
    assert f["nio3"] == [-28.1, -54.7, None] and f["nioBad"] == [2] and f["nio"] == -28.1 and "nioMin" not in f
    assert F.eps_source(f)[1] == "o"
    assert hand["e2"] == ["0007C0 2023"] and hand["e1"] == hand["na"] == [] and hand["self"] == ["0007C0 2023"]   # #274: 더 넓은 검사도 스스로 잡아요 (비지배지분 없음)
    corp = F.build_corp(kr, fm, "2026-12-17")["companies"][0]
    assert corp["nioChk"] == [2023] and corp["nio3"] == [-28.1, -54.7, None] and "nioMin" not in corp


def test_separate_statement_rows_are_not_blanked_like_262():
    # 디지캡 (별도 재무제표): #262 처럼 비우지 않고 noBlank 로 크게 남겨요 (화면은 회사 전체 순이익 ni 를 써요 · repair.js epsNiSeries)
    f = {"fs": "OFS", "nio3": [-5.3, 6.8, -8.2], "ni": [-5.3, 11.5, -33.3], "nio": -5.3}
    before = copy.deepcopy(f)
    mark, rec, hand = guard([stock("197140")], {"197140": f}, [row("197140", 2023, -8.2), row("197140", 2024, 6.8)])
    assert {k: v for k, v in f.items() if k != F.NIO_HAND_KEY} == before and "nioBad" not in f
    assert rec["noBlank"] == {"197140": [2023, 2024]} and rec["bad"] == {}
    assert hand["ofs"] == ["197140 2023", "197140 2024"] and hand["e2"] == []


def test_must_have_stocks_keep_this_year_like_262():
    f = old_cache(fin_of("019990"))
    mark, rec, hand = guard([stock("019990")], {"019990": f}, [row("019990", 2025, -44.3)], must=("019990",))
    assert f["nio3"][0] == -44.3 and "nioBad" not in f and rec["kept"] == ["019990"]
    assert hand["left"] == ["019990 2025"]


def test_switched_off_blanks_nothing_and_says_so(capsys):
    f = old_cache(fin_of("019990"))
    before = copy.deepcopy(f)
    mark, rec, hand = guard([stock("019990")], {"019990": f}, [row("019990", 2025, -44.3)], blank=False)
    assert {k: v for k, v in f.items() if k != F.NIO_HAND_KEY} == before and hand["left"] == ["019990 2025"]
    assert any(x.startswith("  !! ") and "비우지 못한 줄 1" in x for x in capsys.readouterr().out.splitlines())


def test_hand_rows_do_not_count_toward_the_cap_and_are_blanked_even_when_capped(monkeypatch):
    # 한도(NIO_CHK_MAX)는 검사 쪽 문제의 신호 — 사람이 DART 와 맞춰 본 손 목록의 해는 세지 않고, 한도에 걸린 실행에서도 비워요
    monkeypatch.setattr(F, "NIO_CHK_MAX", 1)
    a = old_cache(fin_of("019990"))
    b = {"nio3": [-28.1, -54.7, -496.3], "ni": [-28.1, -54.7, -49.6], "nio": -28.1}
    kr, fm = [stock("019990"), stock("0007C0")], {"019990": a, "0007C0": b}
    mark, rec, hand = guard(kr, fm, [row("019990", 2025, -44.3), row("0007C0", 2023, -496.3)])
    assert rec["capped"] is False and rec["bad"] == {"0007C0": [2023], "019990": [2025]}          # 손 목록만 두 곳: 한도 1 이어도 비워요
    # 검사가 잡은 회사 둘 (한도 1 을 넘어요) + 손 목록 한 곳: 검사가 잡은 해는 비우지 않고 손 목록의 해만 비워요
    c = {"nio3": [5.0, 1.0, 1.0], "ni": [5.0, 1.0, 1.0], "nioEv": {"m": [3.0, 0.0, 0.0], "e": [1.0, 1.0, 1.0]}}
    d = {"nio3": [7.0, 1.0, 1.0], "ni": [7.0, 1.0, 1.0], "nioEv": {"m": [3.0, 0.0, 0.0], "e": [1.0, 1.0, 1.0]}}
    b = {"nio3": [-28.1, -54.7, -496.3], "ni": [-28.1, -54.7, -49.6], "nio": -28.1}
    kr = [stock("111110"), stock("222220"), stock("0007C0")]
    fm = {"111110": c, "222220": d, "0007C0": b}
    mark, rec, hand = guard(kr, fm, [row("0007C0", 2023, -496.3)])
    assert rec["capped"] is True and rec["bad"] == {"0007C0": [2023]} and c["nio3"][0] == 5.0 and d["nio3"][0] == 7.0
    assert b["nio3"] == [-28.1, -54.7, None] and hand["e2"] == ["0007C0 2023"]
    # 한도에 걸린 실행에서 손 목록의 해를 검사도 잡았으면 (self): 그래도 비워요 (목록의 줄은 모두 화면에서 내려요)
    c = {"nio3": [5.0, 1.0, 1.0], "ni": [5.0, 1.0, 1.0], "nioEv": {"m": [3.0, 0.0, 0.0], "e": [1.0, 1.0, 1.0]}}
    d = {"nio3": [7.0, 1.0, 1.0], "ni": [7.0, 1.0, 1.0], "nioEv": {"m": [3.0, 0.0, 0.0], "e": [1.0, 1.0, 1.0]}}
    fm = {"111110": c, "222220": d}
    mark, rec, hand = guard(kr[:2], fm, [row("222220", 2025, 7.0)])
    assert rec["capped"] is True and rec["bad"] == {"222220": [2025]} and c["nio3"][0] == 5.0 and d["nio3"][0] is None
    assert hand["self"] == ["222220 2025"] and hand["na"] == ["222220 2025"] and hand["left"] == []


def test_a_hand_year_already_caught_by_the_check_is_named_but_not_loud(capsys):
    f = fin_of("080160")
    guard([stock("080160")], {"080160": f}, [row("080160", 2024, 123.0)])
    out = capsys.readouterr().out.splitlines()
    # 목록에 그대로 두는 줄이라 알리기만 해요 ('·' · 리뷰 #268): 날마다 같은 '!!' 는 진짜 문제를 묻어요
    line = [x for x in out if "스스로도 잡은 줄 1 (목록에 그대로 둬요" in x]
    assert len(line) == 1 and line[0].startswith("  · ") and "080160 2024" in line[0]
    head = [x for x in out if "손으로 확인한 틀린 지배주주 순이익 (data/nio_known_wrong.csv)" in x]
    assert len(head) == 1 and head[0].startswith("· ") and "그중 검사가 스스로 잡은 줄 1" in head[0]
    assert not any(x.startswith("  !! ") and "손" in x for x in out)


# ── 4. 기록과 로그 (nio_hand_report) ─────────────────────────────────
def test_report_counts_every_run_and_is_loud_only_when_something_needs_a_look(capsys):
    b = {"nio3": [-28.1, -54.7, -496.3], "ni": [-28.1, -54.7, -49.6], "nio": -28.1}
    mark, rec, hand = guard([stock("0007C0")], {"0007C0": b}, [row("0007C0", 2023, -496.3)])
    out = capsys.readouterr().out.splitlines()
    line = [x for x in out if "손으로 확인한 틀린 지배주주 순이익 (data/nio_known_wrong.csv)" in x]
    assert len(line) == 1 and line[0].startswith("· ")
    assert "목록 1줄 → 비움 1건 (E1 0 · 비움 0 · E2 1)" in line[0] and "목록에 있지만 오늘 데이터에 없는 줄 0" in line[0]
    assert rec["hand"] == hand and hand["v"] == 1 and hand["rows"] == 1 and hand["stale"] == [] and hand["err"] == []
    json.dumps(rec, allow_nan=False)
    # 오늘 데이터에 없는 줄 · 읽지 못한 줄: 크게 · 이름과 까닭
    b = {"nio3": [-28.1, -54.7, -496.3], "ni": [-28.1, -54.7, -49.6], "nio": -28.1}
    fm = {"0007C0": b}
    mark = F.nio_hand_mark([stock("0007C0")], fm, [row("0007C0", 2023, -496.3), row("999990", 2025, 1.0)], ["5번째 줄 (ValueError: 해 20x5) — 쓰지 않아요"])
    rec = F.nio_guard([stock("0007C0")], fm, {}, must=())
    hand = F.nio_hand_report(mark, rec, fm)
    out = capsys.readouterr().out.splitlines()
    line = [x for x in out if "손으로 확인한 틀린 지배주주 순이익 (data/nio_known_wrong.csv)" in x]
    assert line[0].startswith("  !! ") and "목록에 있지만 오늘 데이터에 없는 줄 1" in line[0] and "읽지 못한 줄 1" in line[0]
    assert any(x.startswith("  !! ") and "999990" in x and "오늘 국내 목록에 없는 회사" in x for x in out)
    assert any(x.startswith("  !! ") and "5번째 줄" in x for x in out)
    assert hand["stale"] == ["999990 2025"]


def test_report_when_the_guard_stopped_or_the_run_had_no_dart(capsys):
    b = {"nio3": [-28.1, -54.7, -496.3], "ni": [-28.1, -54.7, -49.6], "nio": -28.1}
    fm = {"0007C0": b}
    mark = F.nio_hand_mark([stock("0007C0")], fm, [row("0007C0", 2023, -496.3)], ())
    chk = {"v": 1, "err": "KeyError"}
    hand = F.nio_hand_report(mark, chk, fm)
    assert hand["left"] == ["0007C0 2023"] and chk["hand"] == hand
    assert any(x.startswith("  !! ") and "비우지 못한 줄 1" in x for x in capsys.readouterr().out.splitlines())
    assert F.nio_hand_report(None, None, {}) is None
    assert "DART 재무가 없는 실행" in capsys.readouterr().out


def test_main_marks_before_the_guard_and_reports_after_it_without_stopping_the_publish():
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    m = src[src.index("\ndef main("):]
    a = m.index("nio_hand = nio_hand_mark(kr, fin_map, *load_nio_hand()) if fin_map else None")
    b = m.index('nio_chk = nio_guard(kr, fin_map, kmeta.get("_prefShares") or {}, prev=(prev or {}).get("nioChk"))')
    c = m.index("nio_hand_report(nio_hand, nio_chk, fin_map or {})")
    assert m.index("blank_non_won(kr, fin_map)") < a < b < c < m.index("mult_extra = fill_multiples(")
    for k in (a, c):                                    # 둘 다 try 안 (무엇이 멈춰도 발행은 이어가요)
        blk = m[m.rindex("    try:", 0, k):k]
        assert blk.count("\n") <= 2
    assert "hand" in F.UNITS["nioChk"] and not V.BAD_WORD.search(F.UNITS["nioChk"])


# ── 5. 증거 다시 읽기 (nio2): 올해 줄이 있는 목록 회사 ─────────────────────
def test_listed_this_year_statements_are_read_again_once_for_the_evidence():
    old = {"_inc": {}, "_fin": old_cache(fin_of("019990"))}
    assert F.needs_nio_ev_any(old) and not F.needs_nio_ev(old)        # 의심스럽지 않아 #262 의 다시 읽기(nio1)는 안 받아요
    assert not F.needs_nio_ev_any({"_inc": {}, "_fin": fin_of("019990")})   # 새 해석 (증거가 있어요)
    assert not F.needs_nio_ev_any({"_fin": {"nio3": [1, 1, 1]}})       # v19.1f 전 해석은 own1 이 맡아요
    assert F.NIO_HAND_REDO_TAG in F.REDO_LABEL and F.NIO_HAND_REDO_TAG not in F.RP_MARK_TAGS
    today = dt.date(2026, 12, 17)
    e = {"st": "000", "at": "2026-11-01", "d": old}
    assert F.redo_due(e, (F.NIO_HAND_REDO_TAG, F.needs_nio_ev_any), today)


class FakeDart:
    """client.report 를 흉내 내요: 받은 redo 목록을 적어 두고 저장된 항목을 돌려줘요."""
    def __init__(self, ev=None):
        self.redos = []
        if ev is not None:
            self.nio_hand_ev = ev

    def report(self, endpoint, corp, year, reprt, tag, parse, extra=None, redo=None):
        self.redos.append((corp, year, tag, [t for t, _ in redo]))
        return {"_fin": {"nio3": [1.0, 1.0, 1.0], "ni": [1.0, 1.0, 1.0]}, "_inc": {}} if tag == "CFS" else None


def test_the_annual_read_asks_for_the_evidence_only_for_listed_companies():
    c = FakeDart(frozenset({("00169215", 2025)}))
    F.dart_financials(c, "00169215", 2025)
    F.dart_financials(c, "00169215", 2024)
    F.dart_financials(c, "00000001", 2025)
    assert [r[3] for r in c.redos] == [[F.CAP_REDO_TAG, F.OWN_REDO_TAG, F.NIO_REDO_TAG, F.NIO_HAND_REDO_TAG],
                                       [F.CAP_REDO_TAG, F.OWN_REDO_TAG, F.NIO_REDO_TAG],
                                       [F.CAP_REDO_TAG, F.OWN_REDO_TAG, F.NIO_REDO_TAG]]
    c = FakeDart()                                                     # 목록이 없는 클라이언트 (시험용 가짜 · 예전 호출): 그대로
    F.dart_financials(c, "00169215", 2025)
    assert c.redos[0][3] == [F.CAP_REDO_TAG, F.OWN_REDO_TAG, F.NIO_REDO_TAG]
    src = open(os.path.join(ROOT, "fetch_data.py"), encoding="utf-8").read()
    i = src.index("def enrich_with_dart(")
    body = src[i:src.index("\ndef ", i + 10)]
    assert "nio_hand = load_nio_hand()[0]" in body and "client.nio_hand_ev = frozenset((cmap[t], y) for t, y in hand_ev if t in cmap)" in body


# ── 6. 관문 (경고만 · 실패하지 않아요) ──────────────────────────────────
def test_gate_shows_the_list_and_warns_when_a_row_needs_a_look():
    rec = {"v": 1, "on": True, "co": 1, "ev3": 0, "ev1": 1, "hit": ["0007C0"], "new": [], "old": 1, "prev": True,
           "bad": {"0007C0": [2023]}, "kept": [], "noBlank": {}, "nofy": 0, "capped": False, "max": 25,
           "hand": {"v": 1, "rows": 24, "e1": ["019990 2025"], "na": ["080520 2025"], "e2": ["0007C0 2023"], "self": ["019990 2025"],
                    "ofs": ["197140 2023"], "left": [], "stale": [], "err": []}}
    rows = [{"t": "0007C0", "nk": "아크릴", "fy": 2025, "nio3": [-28.1, -54.7, None], "nioChk": [2023],
             "epsIn": {"b": "o", "sh": 8030324, "ni": -28.1}}]
    head, warns, det = V.nio_chk_problems({"nioChk": rec}, rows)
    assert "손 목록 24줄: 비움 3 (E1 1 · 비움 1 · E2 1) · 검사가 스스로 잡음 1 · 오늘 데이터와 맞지 않음 0" in head and warns == []
    rec["hand"].update({"stale": ["999990 2025"], "err": ["5번째 줄"], "left": ["019990 2025"]})
    head, warns, det = V.nio_chk_problems({"nioChk": rec}, rows)
    assert warns == ["손 목록의 줄이 오늘 데이터와 맞지 않아 쓰지 않음 1: 999990 2025", "손 목록을 읽지 못한 줄 1",
                     "손 목록의 줄을 비우지 못함 (틀린 값이 나가요): 019990 2025"]
    rep = []

    class R:
        def add(self, name, ok, value, threshold, warn=False):
            rep.append((name, ok, warn))

        def detail(self, *a):
            pass
    V.check_nio_guard(R(), {"nioChk": rec}, rows, {})
    assert rep == [(V.NIO_CHK_ROW, True, True)]
    rec["hand"] = "이상한 값"
    assert V.nio_chk_problems({"nioChk": rec}, rows)[1] == []          # 모양이 이상하면 보지 않아요 (멈추지 않아요)
