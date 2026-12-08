# -*- coding: utf-8 -*-
"""2016 ~ 2023-10 의 무상증자 시드 (data/kr_bonus_seed_2016.csv · tools/kr_bonus_seed.py · 2026-12-09 · 새 시험 파일).

data/kr_bonus_seed.csv (144줄) 는 권리락 날 2023-10-19 (시계열의 첫날) 부터라, 그 앞 무상증자 (예: 270660 에브리봇 2021-02-17 · 2022-09-06) 전에 산 보유
종목은 2.0 이 옛 주식 수로 줄도 없이 셌어요 (#223 의 끝에서 짚은 270660). 이제 2016-01-01 ~ 2023-10-18 의 권리락을 같은 규칙 (kr_bonus_pairs) 으로 다음
일별 시세에서 한 번 읽은 시드가 더해져요: 매일 실행이 두 파일을 함께 읽고 (load_kr_bonus_seeds), 후보마다 DART 무상증자 결정과 세 확인을 해요. 확인을
기다리는 동안은 보유 종목 빼기 목록 (splitsKr.hold 의 bwait) 이 그 전에 산 보유 종목을 빼요.
- 1. 시드 줄이 로더의 확인을 모두 지나요 · 두 파일이 겹치지 않아요 · 한 줄이라도 틀린 파일은 크게 남기고 그 파일만 빼요
- 2. 시드 파일을 읽지 못한 날: 보유 종목 빼기 목록이 지난 발행본의 무상증자 줄을 이어요 (holdErr · 크게) — 예전에는 그 bwait 가 조용히 빠졌어요
- 3. 진짜 공시: 2026-12-09 에 DART 로 물은 옛 무상증자 10건 (2016 ~ 2023) 이 시드 줄로 세 확인을 모두 지나요 (9건 줄 · 060250 은 자기주식 몫 6.0% 로 사람에게)
- 4. 도구 (tools/kr_bonus_seed.py) 의 읽기 · 쓰기 · 받기 — 네트워크 없이 (진짜 다음 줄을 줄인 픽스처)
- 5. 1차 리뷰 (2026-12-09): DART 차례는 첫 시드의 사건 먼저 · 이어 둔 무상증자 쪽 줄은 그 날만 (002900) · 400 · 404 만 '다음에 없음' (403 은 실패) ·
  권리락과 상장일이 30 거래일 넘게 떨어진 짝은 빼요 (090370) · 발행본 여럿의 합집합 · 다음 줄이 늦게 시작하는 종목을 크게
픽스처: tests/fixtures/kr_bonus_2016 (다음 일별 시세 270660 2021-01 ~ 04 · 095610 2016-03 ~ 06 · 그 날들의 005930 거래일 · DART 응답 21개 — 키 없음).
"""
import collections
import datetime as dt
import gzip
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_data as F  # noqa: E402
import kr_bonus_seed as T  # noqa: E402
import test_kr_splits as K  # noqa: E402  (Log · kr_rows)

FIX = os.path.join(ROOT, "tests", "fixtures", "kr_bonus_2016")
SEED = F.load_kr_bonus_seed()
SEED16 = F.load_kr_bonus_seed(F.KR_BONUS_SEED_2016_PATH)
N16, CODES16 = 438, 393                # 2026-12-09 에 읽은 줄 · 종목 수 (아래 1 이 고정해요 · 1차 리뷰 뒤: 발행본 15개의 합집합 · 090370 뺌)
TODAY = dt.date(2026, 12, 9)
PX = "2026-12-08"
# 2026-12-09 에 DART 로 물은 옛 무상증자 10건 (매일 실행의 _kr_bonus_fields 그대로 · 21회 호출): (코드, 권리락 날) → (DART 기업코드, 줄의 배율 · 'tau' 면 사람에게)
REAL = {("095610", "2016-04-14"): ("00524421", 1.5), ("263720", "2017-11-29"): ("01186404", 3.0), ("196170", "2017-12-07"): ("00989619", 2.0),
        ("141080", "2020-06-16"): ("00842619", 2.0), ("290650", "2020-10-12"): ("01181515", 3.0), ("270660", "2021-02-17"): ("01201590", 4.0),
        ("060250", "2021-11-25"): ("00357740", "tau"), ("270660", "2022-09-06"): ("01201590", 2.0), ("247540", "2022-06-27"): ("01160363", 4.0),
        ("403870", "2023-03-16"): ("01288827", 4.0)}


def fx(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return json.load(f)


DAUM = fx("daum_rows.json")
CAL = DAUM["cal005930"]


@pytest.fixture
def log(monkeypatch):
    return K.Log(monkeypatch)


def seed_lines(path):
    return [ln for ln in open(path, encoding="utf-8").read().splitlines() if ln.strip() and not ln.startswith("#")]


def line_of(path, code, d):
    xs = [ln for ln in seed_lines(path)[1:] if ln.startswith(f"{code},{d},")]
    assert len(xs) == 1, (code, d)
    return xs[0]


def tampered(tmp_path, src, code, d, name):
    """src 의 (code, d) 줄의 기준가를 앞날 종가로 (기준가가 움직이지 않은 날 — 시세 규칙을 지나지 않아요) 바꾼 사본."""
    lines = open(src, encoding="utf-8").read().splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith(f"{code},{d},"))
    p = lines[i].split(",")
    p[3] = p[2]
    lines[i] = ",".join(p)
    out = tmp_path / name
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(out)


# ── 1. 시드 줄 · 로더 ──────────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_2016_seed_passes_the_loader_and_does_not_overlap_the_first_seed():
    """모든 줄이 시세 규칙 (_kr_bonus_cand) 을 다시 지나고, 권리락 날은 2016-01-01 ~ 2023-10-18 (첫 시드의 첫날 앞) · 두 파일에 같은 사건이 없어요 ·
    매일 실행의 로더 (load_kr_bonus_seeds) 는 두 파일을 함께 읽어요 · 2026-12-09 에 DART 로 확인한 10건이 모두 들어 있어요."""
    assert F.KR_BONUS_SEED_PATHS == (F.KR_BONUS_SEED_PATH, F.KR_BONUS_SEED_2016_PATH)
    assert len(SEED16) == N16 and len({c["t"] for c in SEED16}) == CODES16
    assert all(c["src"] == "seed" and F.SPLITS_FROM <= c["d"] <= "2023-10-18" < min(x["d"] for x in SEED) for c in SEED16)
    assert not {(c["t"], c["d"]) for c in SEED16} & {(c["t"], c["d"]) for c in SEED}
    both, bad = F.load_kr_bonus_seeds()
    assert bad == [] and len(both) == len(SEED) + N16 == 144 + N16
    assert set(REAL) <= {(c["t"], c["d"]) for c in SEED16}
    head = open(F.KR_BONUS_SEED_2016_PATH, encoding="utf-8").read().splitlines()
    assert head[0].startswith("# ") and "tools/kr_bonus_seed.py" in head[0] and F.KR_BONUS_SEED_HEAD in head


def test_one_bad_line_in_either_file_is_loud_and_only_that_file_is_left_out(tmp_path, log):
    """한 줄이라도 틀린 파일은 통째로 받지 않고 (load_kr_bonus_seed 그대로) 크게 남겨요 — 다른 파일의 후보는 그대로 · 읽지 못한 파일 이름을 돌려줘요
    (부르는 쪽이 보유 종목 빼기 목록에 지난 발행본의 무상증자 줄을 이어요). 앞 파일과 같은 사건이 있는 파일 · 없는 파일도 같아요."""
    bad16 = tampered(tmp_path, F.KR_BONUS_SEED_2016_PATH, "270660", "2021-02-17", "kr_bonus_seed_2016.csv")
    got, bad = F.load_kr_bonus_seeds((F.KR_BONUS_SEED_PATH, bad16))
    assert bad == ["kr_bonus_seed_2016.csv"] and len(got) == 144 and all(c["d"] >= "2023-10-19" for c in got)
    assert log.has("!! 한국 무상증자 시드(data/kr_bonus_seed_2016.csv)를 읽지 못했어요", "그 파일의 후보 없이", "지난 발행본의 무상증자 줄을 이어요")
    bad1 = tampered(tmp_path, F.KR_BONUS_SEED_PATH, "084010", "2026-01-05", "kr_bonus_seed.csv")
    got, bad = F.load_kr_bonus_seeds((bad1, F.KR_BONUS_SEED_2016_PATH))
    assert bad == ["kr_bonus_seed.csv"] and len(got) == N16
    dup = tmp_path / "dup.csv"
    dup.write_text("\n".join(seed_lines(F.KR_BONUS_SEED_2016_PATH) + [line_of(F.KR_BONUS_SEED_PATH, "084010", "2026-01-05")]) + "\n", encoding="utf-8")
    got, bad = F.load_kr_bonus_seeds((F.KR_BONUS_SEED_PATH, str(dup)))
    assert bad == ["dup.csv"] and len(got) == 144 and log.has("!! 한국 무상증자 시드(data/dup.csv)", "앞 시드 파일과 같은 (종목, 권리락 날)", "084010 2026-01-05")
    got, bad = F.load_kr_bonus_seeds((F.KR_BONUS_SEED_PATH, str(tmp_path / "none.csv")))
    assert bad == ["none.csv"] and len(got) == 144 and log.has("!! 한국 무상증자 시드(data/none.csv)", "FileNotFoundError")


# ── 2. 시드를 읽지 못한 날 — 지난 발행본의 무상증자 줄을 이어요 ────────────────────────────────────────────────────────────────────

PREV = {"splitsKr": {"hold": [["270660", "2021-02-17", "bwait"], ["270660", "2022-09-06", "bwait"], ["060250", "2021-11-25", "bheld"],
                              ["196170", "2017-12-07", "bout"], ["000100", "2026-01-05", "wait"]]}}


def build(b_hold=(), rows=(), bseed_bad=None, prev=PREV):
    hold, err = F.kr_hold_build(prev, TODAY, [], [], list(b_hold), [], {}, list(rows), [], None, PX, bseed_bad=bseed_bad)
    return [x for x in hold if x[2] != "manual"], err


def test_an_unreadable_seed_carries_the_last_publishs_bonus_entries(log):
    """시드 파일을 읽지 못하면 그 파일의 확인을 기다리는 사건 (bwait) 이 오늘 목록에 없어요. 예전에는 그 줄이 조용히 빠져 (bout 만 이어져요) 그 전에 산
    보유 종목이 옛 주식 수로 세어졌어요. 이제 지난 발행본의 무상증자 쪽 줄 (KR_HOLD_BONUS) 을 오늘 줄에 더해 이어요 · holdErr · 크게. 분할 쪽 (wait) 은
    오늘 것 그대로 · 오늘 실린 줄이 된 사건은 빠져요 · 오늘 같은 사건이 있으면 하나만."""
    hold, err = build()
    assert hold == [["196170", "2017-12-07", "bout"]] and err is False                       # 예전 그대로 (시드를 읽은 날 · 오늘 목록이 비었어요)
    hold, err = build(b_hold=[["bwait", "270660", "2021-02-17"]], rows=[["270660", "2022-09-06", 2.0]], bseed_bad=["kr_bonus_seed_2016.csv"])
    assert err is True and hold == [["060250", "2021-11-25", "bheld"], ["196170", "2017-12-07", "bout"], ["270660", "2021-02-17", "bwait"]]
    assert log.has("!! 보유 종목 빼기 목록: 무상증자 시드 (kr_bonus_seed_2016.csv) 를 읽지 못해 지난 발행본의 무상증자 쪽 4줄을 오늘 줄에 더해 이어요", "holdErr")
    assert log.has("!! 보유 종목 빼기 목록 (splitsKr.hold", "무상증자 시드 (kr_bonus_seed_2016.csv) 를 읽지 못해 그 몫은 지난 발행본에서")
    # 지난 발행본의 목록도 읽지 못하면: 이을 줄 없이 오늘 것만 (크게 · holdErr)
    hold, err = build(b_hold=[["bwait", "270660", "2021-02-17"]], bseed_bad=["kr_bonus_seed.csv"], prev={"splitsKr": {"hold": "x"}})
    assert err is True and hold == [["270660", "2021-02-17", "bwait"]] and log.has("무상증자 쪽 0줄을")


def test_the_daily_step_reads_both_seeds_and_carries_when_one_cannot_be_read(tmp_path, log, monkeypatch):
    """kr_splits_step (매일 실행 · bonus=True · 시드를 넘기지 않으면 읽어요): 두 파일을 읽으면 옛 무상증자도 확인을 기다리는 bwait 로 목록에 (DART 없음).
    2016 시드를 읽지 못한 다음 날: 그 사건들은 지난 발행본에서 이어 남고 holdErr · 첫 시드를 읽지 못해도 같아요. 둘 다 읽으면 holdErr 없이."""
    kr = K.kr_rows("270660", "095610", "084010")
    sp = {"splits": [], "splitsFrom": F.SPLITS_FROM}

    def step(prev):
        return F.kr_splits_step(dict(sp), prev, kr, None, TODAY, [], px_date=PX, daum=lambda c, n: 1 / 0, bonus=True)["splitsKr"]
    sk = step(None)
    want = [["084010", "2026-01-05", "bwait"], ["095610", "2016-04-14", "bwait"], ["270660", "2021-02-17", "bwait"], ["270660", "2022-09-06", "bwait"]]
    assert [x for x in sk["hold"] if x[2] == "bwait"] == want and "holdErr" not in sk
    assert sk["bonus"]["seed"] == sum(1 for c in SEED + SEED16 if c["t"] in {"270660", "095610", "084010"})
    prev = {"splitsKr": sk}
    for name in ("kr_bonus_seed_2016.csv", "kr_bonus_seed.csv"):
        src = F.KR_BONUS_SEED_2016_PATH if name.endswith("2016.csv") else F.KR_BONUS_SEED_PATH
        broken = tampered(tmp_path, src, *(("270660", "2021-02-17") if name.endswith("2016.csv") else ("084010", "2026-01-05")), name)
        paths = (F.KR_BONUS_SEED_PATH, broken) if name.endswith("2016.csv") else (broken, F.KR_BONUS_SEED_2016_PATH)
        monkeypatch.setattr(F, "KR_BONUS_SEED_PATHS", paths)
        sk2 = step(prev)
        assert [x for x in sk2["hold"] if x[2] == "bwait"] == want and sk2["holdErr"] is True, name
        assert log.has(f"!! 한국 무상증자 시드(data/{name})를 읽지 못했어요") and log.has(f"무상증자 시드 ({name}) 를 읽지 못해")
    monkeypatch.setattr(F, "KR_BONUS_SEED_PATHS", (F.KR_BONUS_SEED_PATH, F.KR_BONUS_SEED_2016_PATH))
    assert "holdErr" not in step(prev)


# ── 3. 진짜 공시: 옛 무상증자 10건 ────────────────────────────────────────────────────────────────────────────────────────────

class OldDart(K.FakeDart):
    """2026-12-09 에 받은 진짜 응답 (tests/fixtures/kr_bonus_2016/dart) 을 (기업코드, 목록의 시작일) 로 돌려줘요."""

    def __init__(self):
        super().__init__()
        self.meta = {"corpMap": {t: corp for (t, _d), (corp, _r) in REAL.items()}}
        self.resp = {}
        for (t, d), (corp, _r) in REAL.items():
            bgn = (dt.date.fromisoformat(d) - dt.timedelta(days=F.KR_BONUS_LIST_BACK)).strftime("%Y%m%d")
            for ep in ("list", "fricDecsn", "pifricDecsn"):
                p = os.path.join(FIX, "dart", f"{t}_{d}_{ep}.json")
                if os.path.exists(p):
                    self.resp[(f"{ep}.json", corp, bgn)] = fx(os.path.join("dart", f"{t}_{d}_{ep}.json"))

    def get(self, ep, params):
        self.calls.append((ep, dict(params)))
        j = self.resp.get((ep, params["corp_code"], params["bgn_de"]))
        if j is None:
            self.status["013"] += 1
            return {"status": "013", "message": "조회된 데이타가 없습니다."}
        self.status[str(j.get("status"))] += 1
        return j


def test_ten_old_bonus_issues_pass_the_three_checks_from_the_seed_lines():
    """매일 실행의 길 그대로 (_kr_bonus_fields · DART 응답은 2026-12-09 에 받은 진짜): 2016 시드의 줄 10개가 모두 결정을 찾고 세 확인을 지나요 — 9건은 새 줄,
    060250 NHN KCP 2021-11-25 (x 0.5 · m 1.46989) 는 자기주식 몫 6.0% 라 사람에게 ('tau' · 보유 종목 빼기 목록의 bheld). 호출 21회 (후보마다 4회 이하)."""
    cands = [c for c in SEED16 if (c["t"], c["d"]) in REAL]
    cl = OldDart()
    used, new, recs, info, _c = F._kr_bonus_fields(cands, [], cl, cl.meta["corpMap"], TODAY, True, 200, 0, {c["t"]: PX for c in cands},
                                                   lambda x: f"{x[0]} {x[1]}", "2000-01-01")
    assert used == len(cl.calls) == 21 and info["out"] == [] and info["fail"] == [] and info["wait"] == 0
    assert sorted(new) == sorted([t, d, r] for (t, d), (_c2, r) in REAL.items() if r != "tau")
    assert info["held"] == [["060250", "2021-11-25", 1.5, "tau"]]
    assert all(F.kr_bonus_rc_pass(x) for x in recs) and {x[5] for x in recs} == {"fric", "pifric"}
    tau = [x for x in info["rec"] if x[0] == "060250"][0][6]["tau"]
    assert 0.059 < tau < 0.061
    hold = info["_hold"]
    assert hold == [["bheld", "060250", "2021-11-25"]]


# ── 4. 도구: 읽기 · 쓰기 · 받기 (네트워크 없음) ────────────────────────────────────────────────────────────────────────────────

def test_the_tool_reads_daum_rows_with_the_pipelines_rule():
    """진짜 다음 줄 (2016 · 2021 · 전일 종가 칸이 모두 비어 기준가는 종가 − 전일 대비): 270660 2021-02-17 ÷ 3.997 → 03-11 × 4 · 095610 2016-04-14 (유무상증자의
    무상 몫) — 도구가 쓰는 줄이 커밋한 시드의 줄과 글자까지 같아요. 270660 의 2021-01-13 주식 수 증가 (× 1.16 · 짝이 없음) 는 miss 로. 창 밖은 빼요."""
    stats, miss = T.new_stats(), []
    got = T.seed_events("270660", DAUM["270660"], CAL, "2016-01-01", "2023-10-18", stats, miss)
    assert [T.seed_line(c) for c in got] == [line_of(F.KR_BONUS_SEED_2016_PATH, "270660", "2021-02-17")]
    assert [(m["k"], m["d"]) for m in miss] == [("jump", "2021-01-13")]
    assert stats["rows"] == stats["noPrev"] == collections.Counter({2021: 82}) and not stats["noBase"] and not stats["noShr"]
    got = T.seed_events("095610", DAUM["095610"], CAL, "2016-01-01", "2023-10-18", stats, [])
    assert [T.seed_line(c) for c in got] == [line_of(F.KR_BONUS_SEED_2016_PATH, "095610", "2016-04-14")]
    assert stats["noPrev"][2016] == stats["rows"][2016] == 63
    assert T.seed_events("270660", DAUM["270660"], CAL, "2016-01-01", "2021-02-16", T.new_stats(), []) == []
    # 기준가를 읽을 수 없는 줄 (전일 종가도 전일 대비도 없음) 은 세요
    js = json.loads(json.dumps(DAUM["270660"]))
    js["data"][0]["changePrice"] = None
    st = T.new_stats()
    T.daum_seq(js, st)
    assert st["noBase"] == collections.Counter({2021: 1})


def test_the_tool_writes_only_what_the_loader_reads_back(tmp_path):
    """write_seed: 머리말 · 머리줄 · 줄 (종목 · 날짜 순) 을 임시 파일에 쓰고 load_kr_bonus_seed 로 다시 읽어 같을 때만 제자리에. 규칙을 지나지 않는 줄이
    있으면 RuntimeError 이고 아무 파일도 남지 않아요."""
    cands = T.seed_events("270660", DAUM["270660"], CAL, "2016-01-01", "2023-10-18", T.new_stats(), []) + \
        T.seed_events("095610", DAUM["095610"], CAL, "2016-01-01", "2023-10-18", T.new_stats(), [])
    out = str(tmp_path / "s.csv")
    assert T.write_seed(out, cands, ["시험"]) == 2
    text = open(out, encoding="utf-8").read().splitlines()
    assert text[0] == "# 시험" and text[1] == F.KR_BONUS_SEED_HEAD and [ln[:17] for ln in text[2:]] == ["095610,2016-04-14", "270660,2021-02-17"]
    bad = [dict(cands[0], base=cands[0]["close"])]
    out2 = str(tmp_path / "t.csv")
    with pytest.raises(RuntimeError):
        T.write_seed(out2, bad, [])
    assert os.listdir(tmp_path) == ["s.csv"]


def test_codes_rows_and_coverage():
    """코넥스는 다음에 없어 읽지 않아요 (400) · 미국 종목도 · 한 번에 받는 줄 수는 시작일 앞 45일부터 오늘까지의 평일 수 (2,887 > 거래일 2,7xx) ·
    시작일 앞까지 닿았거나 그 종목의 줄을 모두 받았을 때만 덮었다고 봐요."""
    data = {"stocks": [{"t": "005930", "cls": "kr", "dk": "KOSPI 상장"}, {"t": "270660", "cls": "kr", "dk": "KOSDAQ 상장"},
                       {"t": "0203K0", "cls": "kr", "dk": "KONEX 상장"}, {"t": "AAPL", "cls": "us"}]}
    assert T.codes_of(data) == (["005930", "270660"], ["0203K0"])
    assert T.rows_needed("2016-01-01", TODAY) == 2887
    js = DAUM["270660"]
    assert T.covers(js, "2021-01-05", 2887) and T.covers(js, "2021-01-01", 2887)              # 82줄 < 2,887 (줄을 모두 받았어요)
    assert T.covers(js, "2021-01-05", 82) and not T.covers(js, "2021-01-04", 82)              # 82줄을 꽉 채워 받았는데 시작일 앞에 닿지 않았어요


class Clock:
    def __init__(self):
        self.t, self.slept = 0.0, []

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.slept.append(round(s, 3))
        self.t += s


def test_fetch_paces_reuses_the_cache_and_stops_on_blocks(tmp_path):
    """받아 둔 응답은 다시 받지 않아요 · 요청 사이 0.5초 이상 · 4xx (429 빼고) 는 다음에 없는 종목 (실패로 세지 않아요) · 연달아 5번 받지 못하거나
    429 가 3번이면 멈추고 묻지 못한 종목을 남겨요 (부르는 쪽은 시드를 쓰지 않아요)."""
    cache = str(tmp_path / "c")
    os.makedirs(cache)
    with gzip.open(os.path.join(cache, "000010.json.gz"), "wb") as f:
        f.write(json.dumps({"data": []}).encode())
    ck, asked = Clock(), []

    def fetch(c, n):
        asked.append((c, n))
        if c == "000030":
            raise RuntimeError("HTTP 400")
        if c.startswith("0009"):
            raise RuntimeError("HTTP 429")
        return {"data": [{"date": "2026-01-02 00:00:00"}]}
    got, st = T.fetch_all(["000010", "000020", "000030", "000040"], cache, 77, fetch=fetch, sleep=ck.sleep, clock=ck)
    assert sorted(got) == ["000010", "000020", "000040"] and st["cached"] == 1 and st["read"] == 2 and st["dead"] == ["000030"] and st["stop"] is None
    assert asked == [("000020", 77), ("000030", 77), ("000040", 77)] and ck.slept == [0.5, 0.5]
    assert sorted(os.listdir(cache)) == ["000010.json.gz", "000020.json.gz", "000040.json.gz"]
    got, st = T.fetch_all(["000010", "000901", "000902", "000903", "000904"], cache, 77, fetch=fetch, sleep=ck.sleep, clock=ck)
    assert st["n429"] == 3 and st["stop"] == "429 (너무 많이 물음) 3번" and st["left"] == ["000904"] and len(st["bad"]) == 3

    def down(c, n):
        raise RuntimeError("ConnectionError")
    got, st = T.fetch_all([f"00100{i}" for i in range(8)], cache, 77, fetch=down, sleep=ck.sleep, clock=ck)
    assert st["stop"] == "연달아 5번 받지 못함" and len(st["bad"]) == 5 and st["left"] == ["001005", "001006", "001007"]


def test_main_writes_the_seed_offline_and_refuses_a_partial_read(tmp_path, monkeypatch, capsys):
    """도구 전체 (받아 둔 응답만 · 네트워크 없음): 두 종목의 줄이 커밋한 시드의 줄과 같아요 · 코넥스는 세기만 · 크게 남기는 줄 (해마다 전일 종가가 빈 줄 ·
    찾은 무상증자). 받지 못한 종목이 하나라도 있으면 쓰지 않고 2 로 끝나요."""
    cache = tmp_path / "cache"
    cache.mkdir()
    cal_js = {"data": [{"date": f"{d} 00:00:00", "tradePrice": 50000.0, "changePrice": 0.0, "prevClosingPrice": 50000.0, "listedSharesCount": 5969782550}
                       for d in reversed(CAL)]}
    for c, js in (("005930", cal_js), ("270660", DAUM["270660"]), ("095610", DAUM["095610"])):
        with gzip.open(cache / f"{c}.json.gz", "wb") as f:
            f.write(json.dumps(js).encode())
    data = {"asOf": "2026-12-09", "pxDate": PX, "stocks": [{"t": "005930", "cls": "kr", "dk": "KOSPI 상장"}, {"t": "270660", "cls": "kr", "dk": "KOSDAQ 상장"},
                                                            {"t": "095610", "cls": "kr", "dk": "KOSDAQ 상장"}, {"t": "0203K0", "cls": "kr", "dk": "KONEX 상장"}]}
    dp = tmp_path / "data.json"
    dp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "seed.csv"
    assert T.main(["--data", str(dp), "--cache", str(cache), "--end", "2023-10-18", "--out", str(out)]) == 0
    assert seed_lines(str(out))[1:] == [line_of(F.KR_BONUS_SEED_2016_PATH, "095610", "2016-04-14"), line_of(F.KR_BONUS_SEED_2016_PATH, "270660", "2021-02-17")]
    said = capsys.readouterr().out
    assert "다음에서 읽을 3 (코넥스 1은 다음에 없어요)" in said and "찾은 무상증자 2 (종목 2) — 권리락 해마다: 2016 1 · 2021 1" in said
    assert "전일 종가 칸이 빈 줄 (해마다" in said and "2016 63" in said and "시드를 썼어요" in said
    os.remove(cache / "095610.json.gz")
    os.remove(out)
    monkeypatch.setattr(F, "_fetch_daum_days", lambda c, n: (_ for _ in ()).throw(RuntimeError("HTTP 503")))
    assert T.main(["--data", str(dp), "--cache", str(cache), "--end", "2023-10-18", "--out", str(out)]) == 2
    said = capsys.readouterr().out
    assert not out.exists() and "!! 받지 못한 종목이 있어 시드를 쓰지 않아요" in said and "095610 (RuntimeError: HTTP 503)" in said
    assert T.main(["--data", str(dp), "--cache", str(cache), "--start", "2015-01-01", "--end", "2023-10-18", "--out", str(out)]) == 1


# ── 5. 1차 리뷰 (2026-12-09) ─────────────────────────────────────────────────────────────────────────────────────────────

def test_the_first_seeds_events_queue_before_the_2016_seeds():
    """1차 리뷰 2: DART 차례 (_kr_bonus_todo) — 오늘 찾은 · 이어 둔 후보와 30일 안의 사건 먼저, 그다음 첫 시드 (2023-10-19 ~) 의 사건 모두, 그다음 2016
    시드의 사건 (load_kr_bonus_seeds 가 붙인 파일 차례 sf) · 그 안에서는 예전처럼 시가총액 큰 종목부터. 2016 시드 종목의 시가총액이 모두 더 커도 첫 시드가
    먼저예요 (2026-12-09 발행본에서는 시가총액 차례만이라 첫 시드의 사건이 562 중 가운데 243째였어요 — 최근 사건을 가진 사람이 더 많아요). sf 가 없는
    후보 (load_kr_bonus_seed 하나 · 예전 모양) 는 예전 차례 그대로예요."""
    both, bad = F.load_kr_bonus_seeds()
    s1 = {(c["t"], c["d"]) for c in SEED}
    assert bad == [] and [c["sf"] for c in both] == [0] * len(SEED) + [1] * N16
    assert all((c["t"], c["d"]) in s1 for c in both[:len(SEED)])
    codes1, codes16 = sorted({c["t"] for c in SEED}), sorted({c["t"] for c in SEED16} - {c["t"] for c in SEED})
    cap_of = {**{t: 1.0 + i for i, t in enumerate(codes1)}, **{t: 1e6 + i for i, t in enumerate(codes16)}}   # 2016 시드만의 종목이 더 커요
    today_c = dict(SEED16[-1], src="krx")                       # 오늘 찾은 후보 (시드와 같은 사건이면 하나만 · 시드가 아니라 맨 앞)
    soon = (TODAY - dt.timedelta(days=F.KR_SPLIT_RECENT_DAYS)).isoformat()
    todo, away = F._kr_bonus_todo([today_c], [], both, [], cap_of, "2026-09-01", TODAY)
    assert away == [] and todo[0] is today_c and len(todo) == len(SEED) + N16
    tier = [0 if c.get("src") != "seed" or c["d"] >= soon else 1 if (c["t"], c["d"]) in s1 else 2 for c in todo]
    assert tier == sorted(tier) and tier.count(2) == N16 - 1 and tier.count(1) > 100
    for k in (1, 2):
        caps = [cap_of[c["t"]] for c, x in zip(todo, tier) if x == k]
        assert caps == sorted(caps, reverse=True), k
    old, _ = F._kr_bonus_todo([], [], SEED + SEED16, [], cap_of, "2026-09-01", TODAY)
    old_tier = [1 if (c["t"], c["d"]) in s1 else 2 for c in old if c["d"] < soon]
    assert old_tier[0] == 2 and old_tier != sorted(old_tier)    # sf 없이 (예전): 시가총액만 — 2016 시드의 큰 종목이 앞


def test_carried_bonus_entries_match_only_their_own_day(log):
    """1차 리뷰 3: 지난 발행본에서 이어 둔 무상증자 쪽 줄은 그 날 (권리락 날 = 확인되면 실릴 줄의 날) 의 줄 · nofile 만 같은 사건으로 봐요 (오늘 만든
    무상증자 쪽 줄처럼 · kr_hold_prev_part). 002900 TYM: 병합 줄 2023-05-22 (×0.2) 이 실려 있고 무상증자 2023-05-31 (×1.48) 은 확인을 기다려요 — 예전에는
    이어 둔 줄이 ± 10일 안의 병합 줄에 빠져 (near) 05-31 전에 산 보유 종목이 ×1.48 없이 줄도 없이 세어졌어요. 네 길 모두: 무상증자 단계가 멈춘 날 ·
    시드를 읽지 못한 날 · bout 를 잇는 날 · 목록을 만들다 멈춘 날 (kr_hold_carry). 분할 쪽 이어 둔 줄은 예전처럼 ± 10일 (그 사건의 다른 날을 몰라요)."""
    ev = ["002900", "2023-05-31"]
    assert ("002900", "2023-05-31") in {(c["t"], c["d"]) for c in SEED16}
    assert F.kr_hold_prev_part(ev + ["bwait"])["near"] is False and F.kr_hold_prev_part(["000100", "2026-01-05", "out"])["near"] is True
    merge = [["002900", "2023-05-22", 0.2], ["000100", "2026-01-05", 2.0]]
    for src in ("bwait", "bheld", "bout"):
        prev = {"splitsKr": {"hold": [ev + [src], ["000100", "2026-01-12", "out"]]}}
        for rows, want in ((merge, [ev + [src]]), (merge + [ev + [1.4785]], [])):
            paths = {"stopped": F.kr_hold_build(prev, TODAY, [], [], None, [], {}, rows, [], None, PX)[0],
                     "seed": build(b_hold=[], rows=rows, bseed_bad=["kr_bonus_seed_2016.csv"], prev=prev)[0],
                     "carry": F.kr_hold_carry(prev, rows, [], "시험")}
            if src == "bout":
                paths["keep"] = build(b_hold=[], rows=rows, prev=prev)[0]
            for name, hold in paths.items():
                got = [x for x in hold if x[2] != "manual"]
                assert got == want, (src, name, rows, got)                  # 000100 out (분할 쪽) 은 ± 10일 안의 줄에 빠져요 (예전 그대로)


class _Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def offline(tmp_path, *datas):
    """도구를 네트워크 없이: 받아 둔 응답 (005930 · 270660 · 095610) 과 발행본 data.json 들 → (cache, [data 경로])."""
    cache = tmp_path / "cache"
    cache.mkdir(exist_ok=True)
    cal_js = {"data": [{"date": f"{d} 00:00:00", "tradePrice": 50000.0, "changePrice": 0.0, "prevClosingPrice": 50000.0, "listedSharesCount": 5969782550}
                       for d in reversed(CAL)]}
    for c, js in (("005930", cal_js), ("270660", DAUM["270660"]), ("095610", DAUM["095610"])):
        with gzip.open(cache / f"{c}.json.gz", "wb") as f:
            f.write(json.dumps(js).encode())
    paths = []
    for i, (as_of, codes) in enumerate(datas):
        stocks = [{"t": c, "cls": "kr", "dk": "KONEX 상장" if c == "0203K0" else "KOSDAQ 상장"} for c in codes]
        p = tmp_path / f"data{i}.json"
        p.write_text(json.dumps({"asOf": as_of, "pxDate": PX if i == 0 else "2026-12-07", "stocks": stocks}, ensure_ascii=False), encoding="utf-8")
        paths.append(str(p))
    return cache, paths


def test_only_400_and_404_mean_not_on_daum(tmp_path, monkeypatch, capsys):
    """1차 리뷰 5: '다음에 없는 종목' 은 HTTP 400 (코넥스) · 404 만이에요. 403 (막힘) · 451 같은 다른 4xx 는 받지 못한 것 (bad · 연달아 세요) 이라 도구는
    시드를 쓰지 않아요 (2 · RUNBOOK 대로 — 막힌 종목의 무상증자가 조용히 빠지지 않게). 404 인 종목은 '다음에 없음' 으로 세고 그 종목 없이 써요."""
    reply = {"000020": "HTTP 400", "000030": "HTTP 404", "000040": "HTTP 403", "000050": "HTTP 451", "000060": "HTTP 500"}

    def fetch(c, n):
        raise RuntimeError(reply[c])
    ck = _Clock()
    got, st = T.fetch_all(sorted(reply), str(tmp_path / "c"), 77, fetch=fetch, sleep=ck.sleep, clock=ck)
    assert got == {} and st["dead"] == ["000020", "000030"] and [c for c, _w in st["bad"]] == ["000040", "000050", "000060"]
    assert st["n429"] == 0 and st["stop"] is None and T.DEAD_HTTP == ("HTTP 400", "HTTP 404")
    cache, (dp,) = offline(tmp_path, ("2026-12-09", ["005930", "270660", "095610"]))
    os.remove(cache / "095610.json.gz")
    out = tmp_path / "seed.csv"
    monkeypatch.setattr(F, "_fetch_daum_days", lambda c, n: (_ for _ in ()).throw(RuntimeError("HTTP 403")))
    assert T.main(["--data", dp, "--cache", str(cache), "--end", "2023-10-18", "--out", str(out)]) == 2
    said = capsys.readouterr().out
    assert not out.exists() and "받지 못함 1: 095610 (RuntimeError: HTTP 403)" in said and "!! 받지 못한 종목이 있어 시드를 쓰지 않아요" in said
    monkeypatch.setattr(F, "_fetch_daum_days", lambda c, n: (_ for _ in ()).throw(RuntimeError("HTTP 404")))
    assert T.main(["--data", dp, "--cache", str(cache), "--end", "2023-10-18", "--out", str(out)]) == 0
    said = capsys.readouterr().out
    assert "다음에 없음 (HTTP 400 · 404) 1: 095610" in said and seed_lines(str(out))[1:] == [line_of(F.KR_BONUS_SEED_2016_PATH, "270660", "2021-02-17")]


def test_a_pair_too_far_apart_is_not_a_bonus_issue(monkeypatch, capsys):
    """1차 리뷰 4: 권리락 날과 상장일이 MAX_GAP (30) 거래일 (005930 의 날짜로 셈) 을 넘게 떨어진 짝은 무상증자로 보지 않고 크게 남겨요 (090370 메타랩스
    2016-11-01 → 2017-01-03: 44 거래일 · 그 사이 짝이 없는 주식 수 증가 셋 · 야후 기록 없음 — 2016 시드에서 빠졌어요). 270660 2021-02-17 → 03-11 (15
    거래일) 은 그대로 · MAX_GAP 을 10 으로 줄이면 빠지고 far 에 (종목, 두 날, 거래일) · far 를 주지 않으면 바로 크게."""
    assert T.MAX_GAP == 30 and ("090370", "2016-11-01") not in {(c["t"], c["d"]) for c in SEED16}
    assert T.trade_gap(CAL, "2021-02-17", "2021-03-11") == 15
    far = []
    got = T.seed_events("270660", DAUM["270660"], CAL, "2016-01-01", "2023-10-18", T.new_stats(), [], far)
    assert [c["d"] for c in got] == ["2021-02-17"] and far == []
    monkeypatch.setattr(T, "MAX_GAP", 10)
    assert T.seed_events("270660", DAUM["270660"], CAL, "2016-01-01", "2023-10-18", T.new_stats(), [], far) == []
    assert far == [("270660", "2021-02-17", "2021-03-11", 15)]
    assert T.seed_events("270660", DAUM["270660"], CAL, "2016-01-01", "2023-10-18", T.new_stats(), []) == []
    assert "!! 권리락 날과 상장일이 10 거래일 넘게 떨어져 무상증자로 보지 않아요: 270660 2021-02-17 → 2021-03-11 (15 거래일)" in capsys.readouterr().out


def test_main_reads_the_union_of_publishes_and_names_late_starting_stocks(tmp_path, capsys):
    """1차 리뷰 6: --data 여럿 → 국내 종목의 합집합 (시가총액 경계의 종목은 날마다 들고 나요 · 맨 앞 발행본이 기준 · 다른 발행본에만 있는 종목을 이름으로) ·
    코넥스는 어느 발행본에서든 코넥스가 아닌 적이 있으면 읽어요. 다음 줄이 시작일 뒤에야 시작하는 종목 (covers 는 '줄을 모두 받았어요' 로 덮었다고 봐요) 은
    수와 목록 모두 크게 · 머리말에도 (그 앞 해 — 상장 전 · 코넥스 시절 — 는 이 파일이 보지 못해요)."""
    cache, (d1, d2) = offline(tmp_path, ("2026-12-09", ["005930", "270660"]), ("2026-12-08", ["005930", "095610", "0203K0"]))
    datas = [json.load(open(p, encoding="utf-8")) for p in (d1, d2)]
    assert T.codes_union(datas) == (["005930", "095610", "270660"], ["0203K0"], ["095610"])
    moved = json.loads(json.dumps(datas[1]))
    moved["stocks"][2]["dk"] = "KOSDAQ 상장"
    assert T.codes_union([datas[0], moved, datas[1]])[:2] == (["005930", "0203K0", "095610", "270660"], [])
    assert T.late_starts({"270660": DAUM["270660"]}, ["270660", "999990"], "2016-01-01") == [("270660", "2021-01-04")]
    assert T.late_starts({"270660": DAUM["270660"]}, ["270660"], "2021-01-04") == []
    out = tmp_path / "seed.csv"
    assert T.main(["--data", d1, d2, "--cache", str(cache), "--end", "2023-10-18", "--out", str(out)]) == 0
    assert seed_lines(str(out))[1:] == [line_of(F.KR_BONUS_SEED_2016_PATH, "095610", "2016-04-14"), line_of(F.KR_BONUS_SEED_2016_PATH, "270660", "2021-02-17")]
    said = capsys.readouterr().out
    assert "발행본 2개 (2026-12-08 ~ 2026-12-09 · 기준 2026-12-09 pxDate 2026-12-08) 의 국내 종목 합집합 4 중 다음에서 읽을 3 (코넥스 1은 다음에 없어요)" in said
    assert "기준 발행본 2026-12-09 에 없고 다른 발행본에만 있는 종목 1 (시가총액 경계에서 들고 난 종목 · 함께 읽어요): 095610" in said
    assert ("!! 다음 줄이 시작일 2016-01-01 뒤에야 시작하는 종목 3 — " in said and "(코드 첫날): 005930 2016-03-15, 095610 2016-03-15, 270660 2021-01-04"
            in said)
    assert "· 권리락 날과 상장일이 30 거래일 넘게 떨어져 무상증자로 보지 않은 짝 0" in said
    head = open(out, encoding="utf-8").read().splitlines()[1]
    assert "발행본 2개" in head and "국내 종목 합집합 3개" in head and "다음 줄이 시작일 뒤에야 시작하는 종목 3개는 그 앞 해를 보지 못했어요" in head
