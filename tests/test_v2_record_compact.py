# -*- coding: utf-8 -*-
"""기록 시트의 주식배당 · 무상증자 줄을 짧게 (Jack 2026-12-17 · 새 시험 파일) — src/v2/reccompact.js 를 Node 로 돌려봐요.

Jack (그대로, 12-17 midday update 의 답 "For the design chat: the lines" 1): "when a holding has two or more 주식배당 or 무상증자 lines, show them
compactly. One line on top, with {k} = the whole shares added in total: 「주식배당과 무상증자로 {k}주가 늘었어요.」 「주식배당으로 {k}주가 늘었어요.」 or
「무상증자로 {k}주가 늘었어요.」 when only one kind applies. One short row per event: 「{date} · 주식배당 · 1주당 {x}주 · +{n}주」 (무상증자 the same way).
Once under the rows, only if a part of a share was dropped anywhere: 「1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는 넣지 않았어요.」 With one event
only, today's full line stays. 셀트리온 100주 would read 「주식배당과 무상증자로 33주가 늘었어요.」, nine short rows, and the reason once."
여기서 보는 것 (모두 이 파일의 고정 값 · data 브랜치를 읽지 않아요):
 1. 셀트리온 100주 (2016): 머리줄 33주 · 아홉 줄 (+5 +2 +2 +5 +2 +2 +4 +6 +5) · 현금 줄 한 번 · {k} = 줄의 +n 합 = 주식 수가 늘어난 만큼 (100 → 133)
 2. 사건 하나: 짧은 꼴이 없고 오늘의 줄 그대로
 3. 한 종류만: 주식배당만 · 무상증자만의 머리줄
 4. 현금 줄: 어느 사건에서도 몫을 빼지 않았으면 없어요
 5. 되돌린 주식배당 ('out' 줄): 오늘 시트처럼 — 뺀 것은 줄에도 수에도 없고, 기록이 필요해 남긴 것은 줄에도 수에도 있어요
 6. 짧은 꼴이 맞지 않으면 오늘의 줄 그대로 (console 이 왜인지): × r 로 읽는 무상증자 · 빼낸 종목 (history) 이 그날 주식을 가졌을 때 ·
    첫 사건 뒤의 분할 · 늘어난 온주가 0 (서린바이오 10주)
 7. 사건들보다 앞선 분할은 그대로 두고 짧은 꼴
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_kr_sdiv_whole as W  # noqa: E402  (같은 도우미 글: deckOf · buy · sell · view · dataOf · appView · 셀트리온 · 서린바이오 · HLB 의 x)

ROOT = W.ROOT
NODE = W.NODE
ESBUILD = W.ESBUILD
pytestmark = W.pytestmark
MODS = (("Sd", "sdiv.js"), ("H", "held.js"), ("L", "lots.js"), ("S", "splitline.js"), ("Fm", "format.js"), ("Cp", "reccompact.js"))
_B = {}
TODAY = "2026-12-17"

BOTH = "주식배당과 무상증자로 {k}주가 늘었어요."
SDIV_ONLY = "주식배당으로 {k}주가 늘었어요."
BONUS_ONLY = "무상증자로 {k}주가 늘었어요."
ROW_S = "{date} · 주식배당 · 1주당 {x}주 · +{n}주"
ROW_B = "{date} · 무상증자 · 1주당 {x}주 · +{n}주"
CASH = "1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는 넣지 않았어요."
CEL_BONUS = ("2025-06-09", 1.04)          # data branch: ['068270', '2025-06-09', 1.04] · 영수증 bonus
HLB_BONUS = ("2023-08-02", 1.05)          # ['028300', '2023-08-02', 1.05] · 영수증 bonus

# data.json 의 모양 (test_kr_bonus_whole 과 같아요): 주식배당 줄 (영수증 sdiv) · 무상증자 줄 (영수증 bonus) · 그 밖의 분할 줄 (영수증 없음)
CHELP = """
const sdRow = (e) => [e.t, e.date, Math.round((1 + e.x) * 1e9) / 1e9];
const sdRc = (e) => [e.t, e.date, Math.round((1 + e.x) * 1e9) / 1e9, 'sdiv', '20161201000001', 'seed', { rule: 'sdiv', dx: e.date, x: e.x }];
const bRc = (b) => [b.t, b.date, b.r, 'bonus', '20250528000411', 'dart', { rule: 'bonus', dx: b.date, x: Number((b.r - 1).toFixed(12)) }];
const dataB = (sd, bon, other = [], more = {}) => ({ splits: [...sd.map(sdRow), ...bon.map((b) => [b.t, b.date, b.r]), ...other.map((s) => [s.t, s.date, s.r])],
  splitsKr: { rows: [...sd.map(sdRc), ...bon.map(bRc)] }, ...more });
const v1 = (deck, data) => appView({ v: 2, decks: [deck] }, data, TODAY).decks[0];
// the split lines records.jsx shows: splitsFor's, less a 무상증자 still read × r on a day the records held no shares (#276 리뷰 S1 의 뒤)
const shownSplits = (v, t, bonus) => L.splitsFor(v, t).filter((s) => !S.isBonus(bonus, t, s) || L.heldBeforeFor(v, t, s.date));
// what the sheet lists today (records.jsx): split lines, 주식배당 lines, 무상증자 lines, by date
const full = (v, t, data) => {
  const bonus = S.bonusRows(data);
  return [...shownSplits(v, t, bonus).map((s) => [s.date, S.splitLine(s, t, bonus, TODAY)]), ...L.sdivsFor(v, t).map((e) => [e.date, S.sdivLine(e, TODAY)]),
    ...L.bonusFor(v, t).map((e) => [e.date, S.bonusWholeLine(e, TODAY)])].sort((a, b) => (a[0] < b[0] ? -1 : 1)).map((x) => x[1]);
};
// the compact form as records.jsx builds it, its words, and the full lines it would replace
const sheet = (v, t, data) => {
  const bonus = S.bonusRows(data);
  const lines = { splits: L.splitsFor(v, t), sdivs: L.sdivsFor(v, t), bonuses: L.bonusFor(v, t), bonus };
  const w = Cp.compactWhy(v, t, lines);
  return { why: w.why, cp: w.cp, text: Cp.compactText(w.cp, TODAY), full: full(v, t, data), held: (H.heldUnits(v).get(t) || 0) / UNIT,
           splitLines: shownSplits(v, t, bonus).map((s) => S.splitLine(s, t, bonus, TODAY)), listed: [...lines.sdivs, ...lines.bonuses].map((e) => e.date).sort() };
};
"""


def run(body, data=None):
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-reccompact-")
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            for name, mod in MODS:
                f.write(f"export * as {name} from {json.dumps(os.path.join(ROOT, 'src', 'v2', mod))};\n")
        r = subprocess.run([ESBUILD, entry, "--bundle", "--format=esm", "--platform=node", f"--outfile={tmp}/m.mjs", "--log-level=error", "--loader:.js=jsx",
                            "--charset=utf8", "--external:react", "--external:react-dom"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        _B["p"] = tmp
    names = ", ".join(n for n, _ in MODS)
    code = (f"import {{ {names} }} from './m.mjs';\nconsole.warn = () => {{}}; console.info = () => {{}};\n" + W.HELP
            + f"const CEL = {json.dumps(W.CEL)}, CEL_X = {json.dumps(W.CEL_X)}, SRB = {json.dumps(W.SRB)}, SRB_X = {json.dumps(W.SRB_X)}, HLB = {json.dumps(W.HLB)},"
            f" HLB_X = {json.dumps(W.HLB_X)}, TODAY = {json.dumps(TODAY)};\n"
            f"const CEL_B = {{ t: CEL, date: {json.dumps(CEL_BONUS[0])}, r: {CEL_BONUS[1]} }}, HLB_B = {{ t: HLB, date: {json.dumps(HLB_BONUS[0])}, r: {HLB_BONUS[1]} }};\n"
            + CHELP + f"const data = {json.dumps(data, ensure_ascii=False)};\nlet out;\n{{\n" + body + "\n}\nprocess.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=_B["p"], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B.pop("p"), ignore_errors=True)


def f(tpl, **kw):
    for k, v in kw.items():
        tpl = tpl.replace("{" + k + "}", str(v))
    return tpl


def ymd(iso):
    y, m, d = iso.split("-")
    return f"{y}년 {int(m)}월 {int(d)}일" if y != TODAY[:4] else f"{int(m)}월 {int(d)}일"


def test_the_copy_keys_are_jacks_lines_word_for_word():
    """src/copy/v2.js 의 여섯 키가 Jack 의 12-17 줄 그대로예요."""
    got = run("out = { both: Fm.C.rec.compactBoth, s: Fm.C.rec.compactSdiv, b: Fm.C.rec.compactBonus, rs: Fm.C.rec.compactRowSdiv, rb: Fm.C.rec.compactRowBonus,"
              " cash: Fm.C.rec.compactCash };")
    assert got == {"both": BOTH, "s": SDIV_ONLY, "b": BONUS_ONLY, "rs": ROW_S, "rb": ROW_B, "cash": CASH}


def test_celltrion_100_shares_from_2016_read_33_nine_rows_and_the_reason_once():
    """셀트리온 100주 (2016-03-02): 주식배당 여덟 번 + 2025-06-09 무상증자 ×1.04 → 133주. 머리줄 「주식배당과 무상증자로 33주가 늘었어요.」 · 아홉 줄 ·
    현금 줄 한 번 (105 × 0.02 = 2.1 등에서 몫을 뺐어요). {k} = 줄의 +n 합 = 133 − 100. 줄의 {x} 는 공시 그대로 (0.05 · 0.02 · 0.04)."""
    data = None
    got = run("""
      const data = dataB(ev(CEL, CEL_X), [CEL_B]);
      const v = v1(deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)]), data);
      out = sheet(v, CEL, data);
    """, data)
    assert got["why"] is None and got["held"] == 133
    cp, text = got["cp"], got["text"]
    ns = [5, 2, 2, 5, 2, 2, 4, 6, 5]
    assert cp["kind"] == "both" and cp["k"] == 33 == sum(ns) == got["held"] - 100 and cp["part"] is True
    assert [r["n"] for r in cp["rows"]] == ns and [r["bonus"] for r in cp["rows"]] == [False] * 8 + [True]
    assert text["head"] == f(BOTH, k=33) == "주식배당과 무상증자로 33주가 늘었어요."
    want = [f(ROW_S, date=ymd(d), x=str(x).rstrip("0"), n=n) for (d, x), n in zip(W.CEL_X, ns)] + [f(ROW_B, date=ymd(CEL_BONUS[0]), x="0.04", n=5)]
    assert text["rows"] == want, text["rows"]
    assert text["rows"][0] == "2016년 12월 28일 · 주식배당 · 1주당 0.05주 · +5주"
    assert text["rows"][-1] == "2025년 6월 9일 · 무상증자 · 1주당 0.04주 · +5주"
    assert text["cash"] == CASH
    assert len(got["full"]) == 9 and got["listed"] == [d for d, _ in W.CEL_X] + [CEL_BONUS[0]]   # 오늘 시트의 아홉 줄을 대신해요


def test_one_event_keeps_todays_full_line():
    """사건 하나뿐이면 짧은 꼴이 없어요 (cp null · 왜도 없음): HLB 100주 (2022-06-02) 에 주식배당 하나 → 오늘의 rec.sdiv 줄 하나 그대로 · 무상증자
    하나만 (셀트리온 2025 에 산 100주) → rec.bonus 줄 하나 그대로."""
    got = run("""
      const d1 = dataB(ev(HLB, HLB_X), []);
      const a = sheet(v1(deckOf(HLB, [buy(HLB, '2022-06-02', 100, 50000)]), d1), HLB, d1);
      const d2 = dataB(ev(CEL, CEL_X), [CEL_B]);
      const b = sheet(v1(deckOf(CEL, [buy(CEL, '2025-03-04', 100, 170000)]), d2), CEL, d2);
      out = { a, b };
    """)
    for k in ("a", "b"):
        assert got[k]["cp"] is None and got[k]["why"] is None and got[k]["text"] is None and len(got[k]["full"]) == 1
    assert got["a"]["held"] == 104 and got["a"]["full"][0].startswith("2022년 12월 28일 전에 갖고 있던 주식은 주식배당으로 1주당 0.0429778주를")
    assert got["b"]["held"] == 104 and got["b"]["full"][0] == "2025년 6월 9일 무상증자로 1주당 0.04주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요."


def test_one_kind_only_gets_its_own_head_line():
    """주식배당만 (셀트리온 여덟 번, 무상증자 없음) → 「주식배당으로 28주가 늘었어요.」 · 무상증자만 (HLB 100주: 2023-08-02 ×1.05 와 시험용 2024-08-01 ×1.1)
    → 「무상증자로 15주가 늘었어요.」 (100 → 105 → 115 · 10.5 의 0.5 는 빼요)."""
    got = run("""
      const d1 = dataB(ev(CEL, CEL_X), []);
      const a = sheet(v1(deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)]), d1), CEL, d1);
      const d2 = dataB([], [HLB_B, { t: HLB, date: '2024-08-01', r: 1.1 }]);
      const b = sheet(v1(deckOf(HLB, [buy(HLB, '2023-06-02', 100, 50000)]), d2), HLB, d2);
      out = { a, b };
    """)
    a, b = got["a"], got["b"]
    assert a["cp"]["kind"] == "sdiv" and a["cp"]["k"] == 28 == a["held"] - 100 and a["text"]["head"] == "주식배당으로 28주가 늘었어요."
    assert len(a["text"]["rows"]) == 8 and all(" · 주식배당 · " in r for r in a["text"]["rows"]) and a["text"]["cash"] == CASH
    assert b["cp"]["kind"] == "bonus" and b["cp"]["k"] == 15 == b["held"] - 100 and b["text"]["head"] == "무상증자로 15주가 늘었어요."
    assert b["text"]["rows"] == ["2023년 8월 2일 · 무상증자 · 1주당 0.05주 · +5주", "2024년 8월 1일 · 무상증자 · 1주당 0.1주 · +10주"]
    assert b["cp"]["part"] is True and b["text"]["cash"] == CASH                        # 105 × 0.1 = 10.5 → 10 (0.5 를 뺐어요)
    assert b["full"] == ["2023년 8월 2일 무상증자로 1주당 0.05주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요.",
                         "2024년 8월 1일 전에 갖고 있던 주식은 무상증자로 1주당 0.1주를 더 받았어요. 1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는 넣지 않았어요."]


def test_the_cash_line_only_where_a_part_was_dropped():
    """현금 줄은 어느 사건에서 1주가 안 되는 몫을 뺐을 때만: 100주 · 주식배당 0.1 (→ 10주, 110) · 무상증자 ×1.5 (→ 55주, 165) 는 모두 온주라 현금 줄이
    없어요 (머리줄 「주식배당과 무상증자로 65주가 늘었어요.」). 같은 사건에 101주면 (10.1 → 10 · 111 × 0.5 = 55.5 → 55) 현금 줄이 한 번."""
    got = run("""
      const sd = [{ t: CEL, date: '2020-12-29', x: 0.1 }], bon = [{ t: CEL, date: '2021-06-01', r: 1.5 }];
      const data = dataB(sd, bon);
      const a = sheet(v1(deckOf(CEL, [buy(CEL, '2019-03-02', 100, 100000)]), data), CEL, data);
      const b = sheet(v1(deckOf(CEL, [buy(CEL, '2019-03-02', 101, 100000)]), data), CEL, data);
      out = { a, b };
    """)
    a, b = got["a"], got["b"]
    assert a["cp"]["k"] == 65 == a["held"] - 100 and a["cp"]["part"] is False and a["text"]["cash"] is None
    assert a["text"]["head"] == "주식배당과 무상증자로 65주가 늘었어요."
    assert a["text"]["rows"] == ["2020년 12월 29일 · 주식배당 · 1주당 0.1주 · +10주", "2021년 6월 1일 · 무상증자 · 1주당 0.5주 · +55주"]
    assert b["cp"]["k"] == 65 == b["held"] - 101 and b["cp"]["part"] is True and b["text"]["cash"] == CASH


def test_a_row_can_add_no_whole_share_when_the_total_is_above_zero():
    """한 사건의 몫이 1주가 안 되면 그 줄은 +0주 (그날 늘어난 온주가 없어요), 다른 사건이 늘렸으면 짧은 꼴 그대로: 서린바이오 30주 (2016-03-02) →
    줄마다 내림 · {k} = 줄의 합 = 늘어난 주식 수."""
    got = run("""
      const data = dataB(ev(SRB, SRB_X), []);
      out = sheet(v1(deckOf(SRB, [buy(SRB, '2016-03-02', 30, 10000)]), data), SRB, data);
    """)
    ns = [r["n"] for r in got["cp"]["rows"]]
    assert got["why"] is None and len(ns) == 10 and got["cp"]["k"] == sum(ns) == got["held"] - 30 > 0 and 0 in ns
    assert got["text"]["head"] == f(SDIV_ONLY, k=sum(ns)) and got["text"]["cash"] == CASH
    assert all(r.endswith(f"+{n}주") for r, n in zip(got["text"]["rows"], ns))


def test_a_stock_dividend_taken_back_follows_todays_sheet():
    """되돌린 주식배당 ('out' 줄, splitsInfo.fixed): 오늘 시트처럼.
    (a) 기록이 그것 없이도 읽히면 저장한 것에서 빠지고 (lots.withoutOutSdivs) 줄에도 수에도 없어요: 셀트리온의 2018 주식배당을 되돌리면 여덟 줄 ·
        주식 수와 {k} 가 함께 바뀌어요.
    (b) 그 주식까지 판 기록이 있어 남긴 것은 (kept) 줄에도 수에도 있어요: 오늘의 줄과 같은 사건들."""
    got = run("""
      const out18 = CEL_X.filter(([d]) => d !== '2018-12-27');
      const data = dataB(ev(CEL, out18), [CEL_B], [], { splitsInfo: { fixed: [[CEL, '2018-12-27', null, 'test']] } });
      const stored = ev(CEL, CEL_X);
      const deckA = deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)], [], { sdivs: stored });
      const ra = L.withoutOutSdivs({ v: 2, decks: [deckA] }, [{ t: CEL, date: '2018-12-27' }], TODAY);
      const a = sheet(v1(ra.data.decks[0], data), CEL, data);
      const deckB = deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)], [sell(CEL, '2025-01-10', 128, 150000)], { sdivs: stored });
      const rb = L.withoutOutSdivs({ v: 2, decks: [deckB] }, [{ t: CEL, date: '2018-12-27' }], TODAY);
      const b = sheet(v1(rb.data.decks[0], data), CEL, data);
      out = { a, b, aRemoved: ra.removed.length, bKept: rb.kept.length };
    """)
    a, b = got["a"], got["b"]
    assert got["aRemoved"] == 1 and got["bKept"] == 1
    assert "2018-12-27" not in a["listed"] and len(a["cp"]["rows"]) == 8 and a["cp"]["k"] == a["held"] - 100
    assert all("2018년 12월 27일" not in r for r in a["text"]["rows"])
    # 128 을 다 팔았어요 · 무상증자 날 (2025-06-09) 엔 0주라 그 줄은 없어요 (#276 리뷰 S1 의 뒤 · 2026-12-18: 받지 않은 주식을 받았다고 하던 줄)
    assert b["listed"] == [d for d, _ in W.CEL_X] and b["held"] == 0
    assert len(b["full"]) == 8 and not any("무상증자" in x for x in b["full"])
    assert b["cp"] is None and b["why"] == "unheld" and b["text"] is None                 # '+0주' 줄은 맞지 않아요 → 오늘의 줄 그대로 (#276 리뷰 S1)
    assert sorted(r["date"] for r in a["cp"]["rows"]) == a["listed"]                      # 오늘의 줄과 같은 사건들


def test_the_head_names_only_kinds_that_added_a_whole_share():
    """머리줄은 온주를 더한 종류만 말해요 (#276 리뷰 S2): HLB 10주 (2022-06-02) · 주식배당 2022-12-28 (0.43주 → +0주) · 무상증자 2023-08-02 ×1.05
    (0.5주 → +0주) · 시험용 2024-08-01 ×1.5 (+5주) → 「무상증자로 5주가 늘었어요.」 (주식배당은 온주를 더하지 않았어요) · 세 줄 · 현금 줄 한 번."""
    got = run("""
      const d = dataB(ev(HLB, HLB_X), [HLB_B, { t: HLB, date: '2024-08-01', r: 1.5 }]);
      out = sheet(v1(deckOf(HLB, [buy(HLB, '2022-06-02', 10, 50000)]), d), HLB, d);
    """)
    ns = [r["n"] for r in got["cp"]["rows"]]
    assert got["why"] is None and ns == [0, 0, 5] and got["cp"]["k"] == 5 == got["held"] - 10
    assert got["cp"]["kind"] == "bonus" and got["text"]["head"] == f(BONUS_ONLY, k=5) and got["text"]["cash"] == CASH
    assert " · 주식배당 · " in got["text"]["rows"][0] and got["text"]["rows"][0].endswith("+0주")


def test_a_bonus_issue_read_times_r_keeps_the_full_lines():
    """× r 로 읽는 무상증자 (#269 의 예외: 온주로 읽으면 되읽히지 않는 기록 · 109.2주를 판 HLB) 는 온주를 더하지 않아 '+{n}주' 가 맞지 않아요 → 오늘의 줄
    그대로 (주식배당 rec.sdiv · 무상증자 rec.bonus), why 'xr'."""
    got = run("""
      const data = dataB(ev(HLB, HLB_X), [HLB_B]);
      const v = v1(deckOf(HLB, [buy(HLB, '2022-06-02', 100, 50000)], [sell(HLB, '2024-01-02', 109.2, 60000)]), data);
      out = sheet(v, HLB, data);
    """)
    assert got["cp"] is None and got["why"] == "xr" and got["text"] is None and len(got["full"]) == 2
    assert got["full"][1] == "2023년 8월 2일 무상증자로 1주당 0.05주를 더 받았어요. 그 전 기록은 늘어난 주식 수에 맞춰 계산했어요."


def test_a_history_entry_that_held_shares_keeps_the_full_lines():
    """빼낸 종목 (history) 의 기록이 그날 주식을 가졌으면 (2016 에 산 100주를 2025-01-10 에 다 팔고 뺐어요 · 다시 산 10주) 줄은 그 기록도 말하지만 '+{n}주'
    는 포트폴리오의 기록만 세요 → 오늘의 줄 그대로, why 'history'."""
    got = run("""
      const data = dataB(ev(CEL, CEL_X), [CEL_B]);
      const hist = [{ t: CEL, out: '2025-01-15', purchases: [buy(CEL, '2016-03-02', 100, 100000)], sales: [sell(CEL, '2025-01-10', 128, 150000)] }];
      const v = v1(deckOf(CEL, [buy(CEL, '2025-03-04', 10, 170000)], [], { history: hist }), data);
      out = sheet(v, CEL, data);
    """)
    assert got["cp"] is None and got["why"] == "history" and len(got["full"]) == 9 and got["held"] == 10


def test_a_split_after_the_first_event_keeps_the_full_lines():
    """첫 사건 뒤의 분할 (시험용 2:1, 2021-06-01): 그 전 사건의 온주는 옛 주식 기준이라 {k} 가 오늘 주식으로 늘어난 수가 아니에요 → 오늘의 줄 그대로
    (분할 줄 포함), why 'split'."""
    got = run("""
      const sd = [{ t: CEL, date: '2019-12-27', x: 0.05 }, { t: CEL, date: '2020-12-29', x: 0.02 }];
      const data = dataB(sd, [], [{ t: CEL, date: '2021-06-01', r: 2 }]);
      out = sheet(v1(deckOf(CEL, [buy(CEL, '2019-03-02', 100, 100000)]), data), CEL, data);
    """)
    assert got["cp"] is None and got["why"] == "split" and len(got["full"]) == 3 and got["held"] == 214     # (100 + 5 + 2) × 2


def test_no_whole_share_added_keeps_the_full_lines():
    """늘어난 온주가 0 이면 (서린바이오 10주: 해마다 1주가 안 돼요) 「주식배당으로 0주가 늘었어요.」 는 맞지 않아요 → 오늘의 열 줄 그대로 (줄마다 왜인지 말해요),
    why 'none'."""
    got = run("""
      const data = dataB(ev(SRB, SRB_X), []);
      out = sheet(v1(deckOf(SRB, [buy(SRB, '2016-03-02', 10, 10000)]), data), SRB, data);
    """)
    assert got["cp"] is None and got["why"] == "none" and len(got["full"]) == 10 and got["held"] == 10


def test_a_split_before_every_event_stays_and_the_rest_is_compact():
    """사건들보다 앞선 분할 (시험용 2:1, 2015-06-01 · 2015-01-05 에 산 50주 → 100주): 분할 줄은 그대로, 그 뒤 셀트리온의 아홉 사건은 짧은 꼴 (33주)."""
    got = run("""
      const data = dataB(ev(CEL, CEL_X), [CEL_B], [{ t: CEL, date: '2015-06-01', r: 2 }]);
      out = sheet(v1(deckOf(CEL, [buy(CEL, '2015-01-05', 50, 200000)], [], { createdAt: '2015-01-02' }), data), CEL, data);
    """)
    assert got["why"] is None and got["cp"]["k"] == 33 and got["held"] == 133 and len(got["cp"]["rows"]) == 9
    assert got["splitLines"] == ["2015년 6월 1일에 주식 1주가 2주로 나뉘었어요. 그 전 기록은 나뉜 기준으로 맞춰 계산했어요."]
