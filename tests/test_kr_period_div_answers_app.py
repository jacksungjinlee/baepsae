# -*- coding: utf-8 -*-
"""짧은 회계기간 리츠의 화면 — Jack 의 12-30 답 6a · 6c · 6d (2026-12-31) · run in Node.

줄 6c (data.json · corp.json dvWait 1 · dvPer 1 · dvLine 5): 줄 1a 가 서던 곳 모두 (요약의 배당 칸 · 배당 탭 · 후보 고르기 근거 수치 · 관심 종목 카드 ·
두 종목 비교 칸 · 예전 앱 기업분석 배당수익률 칸) 에서 줄 1a 대신. 줄 6d (dvCut [가장 최근, 그 전]): 1년 치 배당수익률이 보이는 곳에서 줄 1b 다음
(배당 탭은 배당수익률 밑) · 배당수익률이 없으면 없어요. 금액은 1주당 배당 숫자처럼 (쉼표). 시험 데이터는 test_kr_period_div_year_app 의 틀 (삼성전자 줄에
칸을 넣은 회사들) 에 이 시험의 회사를 더한 것이에요.
"""
import os
import shutil
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_kr_period_div_year_app as Y  # noqa: E402

pytestmark = Y.pytestmark
LINE_1A, LINE_1B2, LINE_1C = Y.LINE_1A, Y.LINE_1B2, Y.LINE_1C
LINE_6C = "1년 치 배당 공시가 아직 다 나오지 않아 배당수익률을 비워 두었어요."
CUT = "가장 최근 배당은 1주당 {a}원으로, 그 전 배당 {b}원의 절반이 안 돼요."
LINE_6D = CUT.format(a="56", b="130")
HID = Y.HID
MORE = {
    "900040": dict(nk="공시 기다리는 리츠", dps=120.0, dps3=[120.0, 110.0, 100.0], **HID, dvLine=5, dvPer=1, dvWait=1, price=4000.0),
    "900050": dict(nk="배당이 줄어든 리츠", dps=56.0, dps3=[56.0, 130.0, 130.0], **HID, dvPer=2, dpsY=186.0, dvYn=2, dyt=26.27, dz=95, price=708.0,
                   dvCut=[56.0, 130.0]),
    "900060": dict(nk="꼭 절반", dps=65.0, dps3=[65.0, 130.0, 130.0], **HID, dvPer=2, dpsY=195.0, dvYn=2, dyt=19.5, dz=90, price=1000.0,
                   dvCut=[65.0, 130.0]),
    "900070": dict(nk="수익률 없는 리츠", dps=56.0, dps3=[56.0, 130.0, 130.0], **HID, dvLine=5, dvPer=1, dvCut=[56.0, 130.0], price=708.0),
    "900080": dict(nk="새 리츠 2", dps=120.0, dps3=[120.0, None, None], **HID, dvLine=5, dvPer=3, dvWait=1, price=5000.0),
    "900090": dict(nk="1년 치인데 표시가 남은 리츠", dps=173.0, dps3=[173.0, 175.0, 642.0], **HID, dvPer=2, dpsY=366.0, dvYn=2, dyt=6.43, dz=80,
                   price=5690.0, dvWait=1),
    "900100": dict(nk="비싼 리츠", dps=400.0, dps3=[400.0, 1250.0, 1250.0], **HID, dvPer=2, dpsY=1650.0, dvYn=2, dyt=8.25, dz=70, price=20000.0,
                   dvCut=[400.0, 1250.0]),
}
T_ALL = sorted(MORE)


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in Y._B:
        shutil.rmtree(Y._B.pop("p"), ignore_errors=True)


def run(body):
    was = Y.CASES
    Y.CASES = {**was, **MORE}
    try:
        return Y.run(body)
    finally:
        Y.CASES = was


VIEWS = ("const tile2 = (t) => { const v = CO.tileViews(LOAD, S(t)).find((x) => x.topic === 'div'); return v ? { number: v.number || null,"
         " note: v.note || null, ui: v.noteUi || null, note2: v.note2 || null, ui2: v.note2Ui || null } : null; };\n"
         "const tab2 = (t) => { const html = renderToStaticMarkup(h(CT.DivTab, { load: LOAD, s: S(t) }));"
         " const pick = (k) => [...html.matchAll(new RegExp('data-ui-v2=\"' + k + '\"[^>]*>([^<]*)<', 'g'))].map((m) => ent(m[1]));"
         " return { wait: pick('co-div-period-wait'), hidden: pick('co-div-period-hidden'), year: pick('co-div-period-year'), cut: pick('co-div-period-cut'),"
         " short: pick('co-div-period-short'), text: text(html) }; };\n"
         "const old2 = (t) => { const t0 = tileOf(renderToStaticMarkup(h(OLD.CompanyView, { data: CORP, t, heldInfo: null, onBack() {}, onOpen() {},"
         " onCompare() {}, setExplain() {} }))); const m = /data-div-line=\"(per[A-Za-z]+)\"[^>]*>([^<]*)</.exec(t0);"
         " const c = /data-div-cut=\"1\"[^>]*>([^<]*(?:<!-- -->)?[^<]*)</.exec(t0);"
         " return { ui: m ? m[1] : null, line: m ? ent(m[2]) : null, cut: c ? ent(c[1].replace(/<!-- -->/g, '')).trim() : null, text: text(t0) }; };\n")


def test_the_new_lines_are_jacks_lines_in_both_apps():
    got = run("out = { w: C2.co.div.periodWait, c: C2.co.div.periodCut, y: C2.co.div.periodYear, ow: D.OLD_DIV_PER_WAIT, oc: D.OLD_DIV_PER_CUT,"
              " oy: D.OLD_DIV_PER_YEAR, ui: K.DIV_HIDDEN_UI.periodWait };")
    assert got == {"w": LINE_6C, "c": "가장 최근 배당은 1주당 {latest}원으로, 그 전 배당 {prev}원의 절반이 안 돼요.", "y": "최근 1년 배당 {n}번을 합쳐서 계산했어요.",
                   "ow": LINE_6C, "oc": "가장 최근 배당은 1주당 {latest}원으로, 그 전 배당 {prev}원의 절반이 안 돼요.", "oy": "최근 1년 배당 {n}번을 합쳐서 계산했어요.",
                   "ui": "div-period-wait"}


def test_the_engine_carries_the_cut_only_when_it_is_under_half_and_the_year_shows():
    got = run("out = {}; for (const t of " + str(T_ALL) + ") out[t] = { yr: E.krDivYear(S(t)), key: K.divHiddenLine(S(t), O(t)), old: OLD ? D.oldDivPer(O(t)) : null };")
    assert got["900050"]["yr"] == {"y": 26.27, "n": 2, "sum": 186, "cut": [56, 130]}
    assert got["900100"]["yr"]["cut"] == [400, 1250]
    assert got["900060"]["yr"] == {"y": 19.5, "n": 2, "sum": 195}                      # 꼭 절반은 줄 6d 가 아니에요
    assert got["900070"]["yr"] is None and got["900070"]["key"] == "periodHidden"      # 수익률이 없으면 줄 6d 도 없어요 (줄 1a)
    assert got["900040"]["yr"] is None and got["900040"]["key"] == "periodWait"
    assert got["900080"]["key"] == "periodShort"                                       # 상장 1년이 안 된 회사는 줄 1c 그대로
    assert got["900090"]["key"] is None and got["900090"]["yr"]["n"] == 2              # 수익률이 보이면 줄 6c 는 없어요
    assert got["900040"]["old"] == {"y": None, "line": LINE_6C, "ui": "perWait"}
    assert got["900050"]["old"]["cut"] == LINE_6D and got["900100"]["old"]["cut"] == CUT.format(a="400", b="1,250")
    assert "cut" not in got["900060"]["old"] and got["900070"]["old"]["ui"] == "perHidden"


def test_the_summary_tile_says_6c_in_line_1as_place_and_6d_after_line_1b():
    got = run(VIEWS + "out = {}; for (const t of " + str(T_ALL) + ") out[t] = tile2(t);")
    assert got["900040"] == {"number": None, "note": LINE_6C, "ui": "div-period-wait", "note2": None, "ui2": None}
    a = got["900050"]
    assert a["number"] == "배당수익률 26.3%" and a["note"] == LINE_1B2 and a["note2"] == LINE_6D and a["ui2"] == "div-period-cut"
    assert got["900100"]["note2"] == CUT.format(a="400", b="1,250")
    assert got["900060"]["note2"] is None and got["900060"]["note"] == LINE_1B2
    assert got["900070"]["note"] == LINE_1A and got["900070"]["note2"] is None
    assert got["900080"]["note"] == LINE_1C and got["900090"]["note"] == LINE_1B2 and got["900090"]["note2"] is None


def test_the_div_tab_says_6c_once_and_6d_under_the_yield():
    got = run(VIEWS + "out = {}; for (const t of " + str(T_ALL) + ") out[t] = tab2(t);")
    w = got["900040"]
    assert w["wait"] == [LINE_6C] and w["hidden"] == [] and w["cut"] == [] and w["text"].count(LINE_6C) == 1
    a = got["900050"]
    assert a["year"] == [LINE_1B2] and a["cut"] == [LINE_6D] and a["text"].count(LINE_6D) == 1
    assert a["text"].index("26.3%") < a["text"].index(LINE_6D)                       # 배당수익률 다음
    for t in ("900060", "900070", "900080", "900090"):
        assert got[t]["cut"] == [] and "절반이 안 돼요" not in got[t]["text"], t
    assert got["900070"]["hidden"] == [LINE_1A] and got["900080"]["short"] == [LINE_1C] and got["900090"]["wait"] == []


def test_receipts_compare_and_watch_say_6c_and_6d():
    got = run(VIEWS + "out = {}; for (const t of ['900040', '900050', '900070']) out[t] = { rec: rec(t), cmp: cmp(t), w: watch(t) };")
    w = got["900040"]
    assert w["rec"].count(LINE_6C) == 1 and LINE_1A not in w["rec"]
    assert w["cmp"] == {"text": "–", "note": LINE_6C, "blank": "div-period-wait"}
    assert w["w"].count(LINE_6C) == 1
    a = got["900050"]
    assert a["rec"].count(LINE_1B2) == 1 and a["rec"].count(LINE_6D) == 1 and a["rec"].index(LINE_1B2) < a["rec"].index(LINE_6D)
    assert a["cmp"] == {"text": "26.3%", "note": f"{LINE_1B2} {LINE_6D}", "blank": None}
    assert a["w"].count(LINE_1B2) == 1 and a["w"].count(LINE_6D) == 1
    n = got["900070"]
    assert "절반이 안 돼요" not in n["rec"] and "절반이 안 돼요" not in (n["cmp"]["note"] or "") and "절반이 안 돼요" not in n["w"]


def test_the_old_app_tile_says_6c_and_6d():
    got = run(VIEWS + "out = {}; for (const t of " + str(T_ALL) + ") out[t] = old2(t);")
    assert got["900040"]["ui"] == "perWait" and got["900040"]["line"] == LINE_6C and got["900040"]["cut"] is None
    a = got["900050"]
    assert a["ui"] == "perYear" and a["line"] == LINE_1B2 and a["cut"] == LINE_6D and "26.3%" in a["text"]
    assert got["900100"]["cut"] == CUT.format(a="400", b="1,250")
    for t in ("900060", "900070", "900080", "900090"):
        assert got[t]["cut"] is None and "절반이 안 돼요" not in got[t]["text"], t
    assert got["900070"]["line"] == LINE_1A and got["900080"]["line"] == LINE_1C and got["900090"]["ui"] == "perYear"


def test_the_plan_still_counts_the_twelve_months_for_a_cut_year_and_leaves_out_a_waiting_one():
    got = run("out = { c: E.annualDividend([{ s: S('900050'), shares: 10 }], 1400, LOAD.coByT),"
              " w: E.annualDividend([{ s: S('900040'), shares: 10 }], 1400, LOAD.coByT) };")
    assert got["c"] == {"won": 1860, "unknown": 0, "unchecked": []}
    assert got["w"]["unchecked"] == [{"t": "900040", "nk": "공시 기다리는 리츠"}]
