# -*- coding: utf-8 -*-
"""작은 무상증자의 새 주식을 기다리는 보유 종목 줄 (Jack 2026-12-30 답 18 의 둘째 줄 · 틀린 숫자 11 · 2026-12-31 · 새 시험 파일) — src/v2/sdivwait.js ·
sdiv.js · held.js · lots.js · splitline.js · spheld.js 를 Node 로 돌려봐요 (tests/test_v2_sdiv_wait.py 의 주식배당 줄과 같은 틀).

Jack, 2026-12-30 (그대로): "18. Option b, line below, on holdings bought before the 배당락, until the new shares are counted. If 무상증자 has the
same wait in 2.0, use the second version there." 둘째 줄: 「{date}부터 주가에는 무상증자(1주당 {x}주)가 미리 반영됐어요. 새 주식은 상장되면 주식 수에
넣을게요.」 — 작은 무상증자 (DART 결정이 있는 1주당 0.12주 이하) 는 권리락 날 A 부터 주가가 새 주식 수 기준인데, 파이프라인은 새 주식이 상장된 뒤에야 그
사건 줄 (splits · bonus 영수증) 을 실어요 (그때까지 결정은 splitsKr.bonus.small.dec 에서 기다려요 · 그 옆 ex 에 공시의 x 와 A). 그 사이 A 전에 산 보유 종목은
옛 주식 수 × 내린 주가.
여기서 보는 것 (모두 이 파일의 고정 값 · data 브랜치를 읽지 않아요):
 1. 글: Jack 의 줄 그대로 (rec.bonusWait) · {date} 는 rec.sdivWait 처럼 (recDate) · {x} 는 공시의 x 그대로 (sdivText)
 2. A 전에 산 것: 줄 · A 날 · 그 뒤에 산 것: 줄 없음 · 섞이면 A 전의 것만 세요 · 주식 수는 그대로 (줄이 까닭을 말해요)
 3. 새 주식이 세어지면 (data.json 의 줄과 bonus 영수증 · 저장한 같은 배율의 분할 · 같은 날의 표시 없는 줄) 줄은 사라져요 (이 사건만)
 4. 1주가 안 되는 몫만 받는 보유 종목 · 주가 날짜가 A 전: 줄 없음
 5. ex 가 없거나 x · A 가 null · bonus.on 이 꺼진 파일 · dec 가 목록이 아닌 파일 · 읽을 수 없는 칸: 줄 없음 (콘솔에 말해요 · bonus 가 없는 파일은 조용히)
 6. 상장 뒤 확인을 기다리는 후보 (bonus.pend 의 열 칸 줄 · 같은 접수번호 · 같은 날): 줄이 이어져요 · dec 에도 pend 에도 없는 ex: 줄 없음
 7. 파이프라인이 그 줄을 싣지 않을 때 (그 종목의 다른 줄 · 주식배당이 A 날이나 뒤 · 실린 주식배당의 창 안): 줄 없음
 8. hold 목록 (기준가가 10% 넘게 내린 무상증자 · 'reset'): 줄 없음 (co.spNo)
 9. 미국 종목 · 오늘 데이터에 없는 종목 · A 전에 다 판 것: 줄 없음 · 가진 종목 넣기는 A 전에 만들었을 때만
10. 한 종목에 주식배당과 무상증자가 함께 기다리면: 무상증자의 권리락 A 가 주식배당의 배당락 D 보다 뒤면 둘 다 (뒤의 것의 S 는 앞의 것이 더할 새
    주식까지) · D ≤ A 거나 D 가 결정의 신주배정기준일보다 앞이면 둘 다 없어요 (#316 리뷰 S1 · 2차 S1 · S2: 파이프라인이 둘 중 하나를 붙잡을 수 있고
    ('near' · 'sdiv' · 'dup') 데이터로는 어느 쪽인지 몰라요) — ex 가 없거나 A 가 null 인 결정도 · 주식배당만 기다리는 종목은 #314 의 줄 그대로
11. 파이프라인이 x 를 적지 않은 결정 ([코드, 접수번호, null, A, 까닭] · 'tau' · 'diff': 상장 뒤 줄이 스스로 실리지 않아요 · #316 리뷰 B1): 줄 없음 · 콘솔
"""
import json
import os
import re
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
ESBUILD = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
pytestmark = pytest.mark.skipif(NODE is None or not os.path.exists(ESBUILD), reason="node · esbuild 가 없어요")
MODS = (("W", "sdivwait.js"), ("Sd", "sdiv.js"), ("H", "held.js"), ("L", "lots.js"), ("S", "splitline.js"), ("Sp", "spheld.js"), ("Fm", "format.js"))
_B = {}

BONUS_LINE = "{date}부터 주가에는 무상증자(1주당 {x}주)가 미리 반영됐어요. 새 주식은 상장되면 주식 수에 넣을게요."
SDIV_LINE = "{date}부터 주가에는 주식배당(1주당 {x}주)이 미리 반영됐어요. 새 주식은 주주총회를 거쳐 상장되면 주식 수에 넣을게요."
T = "123450"                 # 고정 값의 종목 코드 (실제 종목의 데이터를 읽지 않아요)
A = "2026-12-29"             # 권리락 날 (고정 값)
RC = "20261201000100"        # 그 결정의 접수번호 (고정 값)
TODAY = "2026-12-31"

HELP = """
const UNIT = H.UNIT;
const buy = (t, date, qty, price, id) => ({ id: id || ('p' + t + date.replace(/-/g, '') + qty), t, date, qty, price, ccy: 'KRW' });
const sell = (t, date, qty, price, id) => ({ id: id || ('s' + t + date.replace(/-/g, '') + qty), t, date, qty, price, ccy: 'KRW' });
const deckOf = (t, purchases, sales = [], more = {}) => ({ id: more.id || 'd1', name: more.name || 'p', createdAt: '2026-01-05',
  holdings: [{ t, nk: t, cls: 'kr', target: 1 }], purchases, sales, ...more });
// splitsKr.bonus.small.dec 의 한 항목 [코드, 접수번호, 신주배정기준일, 상장예정일] · ex 의 한 항목 [코드, 접수번호, x, 권리락 날]
const bdec = (t, rc, dr) => [t, rc || RC, dr || '2026-12-30', '2027-01-20'];
const bex = (t, x, a, rc) => [t, rc || RC, x, a === undefined ? A : a];
const bonusOf = (decs, exs, more = {}) => ({ v: 1, on: true, src: 'dart', pend: more.pend || [],
  small: { to: '2026-12-30', since: '2026-12-15', dec: decs, seen: [], ...(exs ? { ex: exs } : {}) }, ...(more.bonus || {}) });
const fileOf = (decs, exs, more = {}) => ({ pxDate: more.pxDate || '2026-12-30', splits: more.splits || [],
  splitsKr: { rows: more.rows || [], hold: more.hold || [], nofile: [], ...(more.sdiv ? { sdiv: more.sdiv } : {}), bonus: bonusOf(decs, exs, more) } });
const row = (t, more = {}) => ({ t, nk: t, cls: 'kr', price: 9500, d1: -4.76, ...more });
const appView = (store, data, today) => {
  const sd = L.dataSdivs(data);
  return L.withDataSdivs(L.withDataSplits(store, sd.splits, today), sd.sdivs, today);
};
const waits = (recs, t, s, co) => W.sdivWaitFor(recs, t, s, co || null).map((e) => [e.kind, e.date, e.x, e.n]);
const lines = (recs, t, s) => W.sdivWaitFor(recs, t, s, null).map((e) => (e.kind === 'bonus' ? S.bonusWaitLine(e, TODAY) : S.sdivWaitLine(e, TODAY)));
const at = (t, n, date) => deckOf(t, [buy(t, date || '2026-12-01', n, 10000)]);
"""


def run(body):
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-bonuswait-")
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            for name, mod in MODS:
                f.write(f"export * as {name} from {json.dumps(os.path.join(ROOT, 'src', 'v2', mod))};\n")
        r = subprocess.run([ESBUILD, entry, "--bundle", "--format=esm", "--platform=node", f"--outfile={tmp}/m.mjs", "--log-level=error", "--loader:.js=jsx",
                            "--charset=utf8", "--external:react", "--external:react-dom"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        _B["p"] = tmp
    names = ", ".join(n for n, _ in MODS)
    code = (f"import {{ {names} }} from './m.mjs';\nconst WARN = [], INFO = [];\nconsole.warn = (m) => WARN.push(String(m)); console.info = (m) => INFO.push(String(m));\n"
            + f"const T = {json.dumps(T)}, A = {json.dumps(A)}, RC = {json.dumps(RC)}, TODAY = {json.dumps(TODAY)};\n" + HELP + "let out;\n"
            + body + "\nprocess.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=_B["p"], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B.pop("p"), ignore_errors=True)


def fill(date, x, line=BONUS_LINE):
    return line.replace("{date}", date).replace("{x}", x)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


# ── 1. 글 ─────────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_copy_holds_jacks_bonus_line_word_for_word():
    """rec.bonusWait 는 Jack 의 둘째 줄 그대로 (rec.sdivWait 옆) · 승인 표에 그 키로 · 만든 두 페이지에 한 번씩."""
    copy = read("src/copy/v2.js")
    assert f'    bonusWait: "{BONUS_LINE}",   // chat (Jack, 2026-12-30, answer 18)' in copy
    assert copy.index("    sdivWait: ") < copy.index("    bonusWait: ") and copy.count(BONUS_LINE) == 1
    doc = read("docs/tasks/v18.3-approved-in-chat.md")
    assert f"| `rec.bonusWait` | {BONUS_LINE} | Jack, 2026-12-30 (" in doc
    for name in ("app.html", "app-preview.html"):
        assert read(name).count(json.dumps(BONUS_LINE, ensure_ascii=False)[1:-1]) == 1, name


def test_the_line_text_date_and_ratio():
    """{date}: rec.sdivWait 처럼 올해면 '12월 29일', 다른 해면 '2026년 12월 29일' (recDate) · {x}: 공시의 x 그대로, 끝의 0 없이 (0.05 · 0.0644504 · 0.1)."""
    got = run("""
      W.setSdivWait(fileOf([bdec(T), bdec('234560'), bdec('345670')], [bex(T, 0.05), bex('234560', 0.0644504), bex('345670', 0.1)]));
      const one = (t) => lines(at(t, 1000), t, row(t));
      out = { a: one(T), b: one('234560'), c: one('345670'), next: S.bonusWaitLine({ date: A, x: 0.05 }, '2027-01-02') };
    """)
    assert got["a"] == [fill("12월 29일", "0.05")]
    assert got["b"] == [fill("12월 29일", "0.0644504")] and got["c"] == [fill("12월 29일", "0.1")]
    assert got["next"] == fill("2026년 12월 29일", "0.05")


# ── 2. 언제 산 것인가 ─────────────────────────────────────────────────────────────────────────────────────────────────

def test_bought_before_on_and_after_the_ex_rights_day():
    """A 전날 산 100주 (x 0.05): 줄 하나 · 새 주식 5주 (kind bonus). A 날 · A 와 상장 사이에 산 것: 줄 없음. 섞이면 A 전의 것만 (100 + A 날 50 → 5주).
    기다리는 동안 주식 수는 옛 수 그대로."""
    got = run("""
      W.setSdivWait(fileOf([bdec(T)], [bex(T, 0.05)]));
      const mix = deckOf(T, [buy(T, '2026-12-01', 100, 10000, 'a'), buy(T, A, 50, 9500, 'b')]);
      out = { days: ['2026-12-24', '2026-12-28', A, '2026-12-30'].map((d) => waits(at(T, 100, d), T, row(T))), mix: waits(mix, T, row(T)),
              count: (H.heldUnits(at(T, 100, '2026-12-28')).get(T) || 0) / UNIT };
    """)
    assert got["days"] == [[["bonus", A, 0.05, 5]], [["bonus", A, 0.05, 5]], [], []]
    assert got["mix"] == [["bonus", A, 0.05, 5]]
    assert got["count"] == 100


# ── 3. 세어지면 ───────────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_line_goes_once_this_bonus_issue_is_counted():
    """data.json 에 그 사건 줄 (splits [t, A, 1 + x] · bonus 영수증) 이 실리면 105주 · 줄 없음 (dec 에 남아 있어도). 저장한 같은 배율의 분할 (10일 안) ·
    같은 날 실린 표시 없는 줄도 세어진 것으로 봐요. 다른 배율이거나 10일 밖의 저장한 분할은 이 사건이 아니에요 (줄은 남고 n 은 그것을 센 S 로)."""
    got = run("""
      W.setSdivWait(fileOf([bdec(T)], [bex(T, 0.05)]));
      const store = { v: 2, decks: [at(T, 100)] };
      const data = { splits: [[T, A, 1.05]], splitsKr: { rows: [[T, A, 1.05, 'bonus', RC, 'daum', { rule: 'bonus', dx: A, x: 0.05 }]] } };
      const pub = appView(store, data, TODAY).decks[0];
      const plain = appView(store, { splits: [[T, A, 1.05]], splitsKr: { rows: [] } }, TODAY).decks[0];
      const stored = deckOf(T, [buy(T, '2026-12-01', 100, 10000)], [], { splits: [{ t: T, date: '2027-01-05', r: 1.05 }] });
      const far = deckOf(T, [buy(T, '2026-12-01', 100, 10000)], [], { splits: [{ t: T, date: '2026-12-10', r: 1.05 }] });
      const other = deckOf(T, [buy(T, '2026-12-01', 100, 10000)], [], { splits: [{ t: T, date: '2026-12-26', r: 2 }] });
      out = { pub: waits(pub, T, row(T)), count: (H.heldUnits(pub).get(T) || 0) / UNIT, plain: waits(plain, T, row(T)), stored: waits(stored, T, row(T)),
              far: waits(far, T, row(T)), other: waits(other, T, row(T)) };
    """)
    assert got["pub"] == [] and got["count"] == 105
    assert got["plain"] == [] and got["stored"] == []
    assert got["far"] == [["bonus", A, 0.05, 5]]                                   # 12-10 의 ×1.05 (10일 밖) 는 다른 사건 · 그 전 기록 × 1.05 = 105 → 5주
    assert got["other"] == [["bonus", A, 0.05, 10]]                                # 12-26 의 2:1 분할 뒤 200주 × 0.05


# ── 4. 1주가 안 되는 몫 · 주가 날짜 ───────────────────────────────────────────────────────────────────────────────────

def test_a_part_under_one_share_or_a_price_before_the_day_gets_no_line():
    """10주 × 0.05 = 0.5주: 새 주식 0주라 줄 없음 · 20주: 1주 · 줄. pxDate 가 A 전 · 그 종목의 pxd 가 A 전: 줄 없음 · pxd 가 A 이후: 줄."""
    got = run("""
      W.setSdivWait(fileOf([bdec(T)], [bex(T, 0.05)]));
      const small = [waits(at(T, 10), T, row(T)), waits(at(T, 20), T, row(T))];
      const pxdOld = waits(at(T, 100), T, row(T, { pxd: '2026-12-28' })), pxdNew = waits(at(T, 100), T, row(T, { pxd: A }));
      W.setSdivWait(fileOf([bdec(T)], [bex(T, 0.05)], { pxDate: '2026-12-28' }));
      out = { small, early: waits(at(T, 100), T, row(T)), pxdOld, pxdNew };
    """)
    assert got == {"small": [[], [["bonus", A, 0.05, 1]]], "early": [], "pxdOld": [], "pxdNew": [["bonus", A, 0.05, 5]]}


# ── 5. 읽을 수 없는 칸 · 스위치 ──────────────────────────────────────────────────────────────────────────────────────

def test_no_ratio_no_day_no_switch_or_a_bad_file_gets_no_line_and_says_so():
    """ex 가 없는 결정 (그 전 파일) · x 가 null (DART 에 그 결정이 없음) · 권리락 날이 null (휴장일 표 밖) · bonus.on 이 꺼진 파일 · dec 가 목록이 아닌 파일 ·
    모양이 틀린 칸 (x 1.5 · NaN 자리의 문자열 · 틀린 날): 줄 없음 · 콘솔에 말해요. bonus 가 없는 파일 · 조용히 (quiet · preview) 는 말하지 않아요."""
    got = run("""
      const d = at(T, 100);
      const cases = {
        noEx: fileOf([bdec(T)], null), nullX: fileOf([bdec(T)], [bex(T, null)]), nullDay: fileOf([bdec(T)], [bex(T, 0.05, null)]),
        off: fileOf([bdec(T)], [bex(T, 0.05)], { bonus: { on: false } }), notList: fileOf('x', null),
        big: fileOf([bdec(T)], [bex(T, 1.5)]), str: fileOf([bdec(T)], [bex(T, '0.05')]), badDay: fileOf([bdec(T)], [bex(T, 0.05, '2026-13-01')]),
        exNotList: fileOf([bdec(T)], 'x') };
      out = {};
      for (const [k, f] of Object.entries(cases)) {
        WARN.length = 0;
        W.setSdivWait(f);
        out[k] = { w: waits(d, T, row(T)), warn: WARN.join(' | ') };
      }
      WARN.length = 0; INFO.length = 0;
      W.setSdivWait({ pxDate: '2026-12-30', splits: [], splitsKr: { rows: [] } });
      out.none = { w: waits(d, T, row(T)), warn: WARN.length, info: INFO.length };
      W.setSdivWait(cases.noEx, { quiet: true }); W.setSdivWait(cases.noEx, { preview: true });
      out.quiet = WARN.length;
      INFO.length = 0;
      W.setSdivWait(fileOf([bdec(T)], [bex(T, 0.05)]));
      out.info = INFO.join(' | ');
    """)
    for k in ("noEx", "nullX", "nullDay", "off", "notList", "big", "str", "badDay", "exNotList"):
        assert got[k]["w"] == [], k
    assert "without the filing's ratio (123450)" in got["noEx"]["warn"] and "without the filing's ratio (123450)" in got["nullX"]["warn"]
    assert "without an ex-rights day (123450)" in got["nullDay"]["warn"]
    assert "switch on is off" in got["off"]["warn"] and "not a list" in got["notList"]["warn"]
    for k in ("big", "str", "badDay", "exNotList"):
        assert "cannot be read" in got[k]["warn"] and "without the filing's ratio (123450)" in got[k]["warn"], k
    assert got["none"] == {"w": [], "warn": 0, "info": 0} and got["quiet"] == 0
    assert "splitsKr.bonus.small: 1 small bonus issue the prices show" in got["info"] and f"{T} {A} x0.05" in got["info"]


# ── 6. 상장 뒤 확인을 기다리는 후보 ───────────────────────────────────────────────────────────────────────────────────

def test_the_line_stays_while_the_listed_event_waits_for_its_check():
    """상장예정일이 지나 결정이 후보가 되면 dec 에서 빠지고 bonus.pend 에 (열 칸 · 열째 칸 = 접수번호) 들어가요 — 그 줄이 실릴 때까지 줄은 이어져요 (같은
    접수번호 · 후보의 권리락 날 = ex 의 날). 접수번호가 없는 아홉 칸 후보 · 날이 다른 후보 · dec 에도 pend 에도 없는 ex (줄이 실렸거나 빠진 사건): 줄 없음."""
    got = run("""
      const p = (d, rc) => [T, d, 10000, 9524, '2027-01-20', 1e6, 1.05e6, '2026-12-30', '2026-12-31', ...(rc ? [rc] : [])];
      const d = at(T, 100);
      const one = (pend) => { W.setSdivWait(fileOf([], [bex(T, 0.05)], { pend })); return waits(d, T, row(T)); };
      out = { pend: one([p(A, RC)]), nine: one([p(A)]), otherDay: one([p('2026-12-28', RC)]), otherRc: one([p(A, '20261201000999')]), none: one([]) };
    """)
    assert got == {"pend": [["bonus", A, 0.05, 5]], "nine": [], "otherDay": [], "otherRc": [], "none": []}


# ── 7. 파이프라인이 줄을 싣지 않을 때 ─────────────────────────────────────────────────────────────────────────────────

def test_no_line_when_the_daily_run_will_hold_the_row_back():
    """data.json 에 그 종목의 다른 줄이 A 날이나 뒤에 있으면 ('dup' · 'near') · 그 종목의 주식배당이 A 날이나 뒤에 실려 있으면 · A 가 실린 주식배당의
    배당락 < A ≤ 상장 창 안이면 (kr_sdiv_in_window 'sdiv') 그 무상증자 줄은 실리지 않아요 — 「상장되면 주식 수에 넣을게요」 가 참이 아니니 줄 없음. A 전의
    줄은 막지 않아요 (그 줄을 센 S 로)."""
    got = run("""
      const store = { v: 2, decks: [at(T, 100)] };
      W.setSdivWait(fileOf([bdec(T)], [bex(T, 0.05)]));
      const later = appView(store, { splits: [[T, '2026-12-30', 2]], splitsKr: { rows: [] } }, TODAY).decks[0];
      const sameDay = appView(store, { splits: [[T, A, 2]], splitsKr: { rows: [] } }, TODAY).decks[0];
      const before = appView(store, { splits: [[T, '2026-12-28', 2]], splitsKr: { rows: [] } }, TODAY).decks[0];
      const sd = appView(store, { splits: [[T, A, 1.1]], splitsKr: { rows: [[T, A, 1.1, 'sdiv', '20261224900211', 'doc', { rule: 'sdiv', dx: A, x: 0.1 }]] } }, TODAY).decks[0];
      out = { later: waits(later, T, row(T)), sameDay: waits(sameDay, T, row(T)), before: waits(before, T, row(T)), sdivSameDay: waits(sd, T, row(T)) };
      const win = [T, '2026-12-22', 1.1, 'sdiv', '20261210900211', 'doc', { rule: 'sdiv', dx: '2026-12-22', dl: '2027-01-15', x: 0.1 }];
      W.setSdivWait(fileOf([bdec(T)], [bex(T, 0.05)], { rows: [win] }));
      out.window = waits(at(T, 100), T, row(T));
      W.setSdivWait(fileOf([bdec(T)], [bex(T, 0.05)], { rows: [[...win.slice(0, 6), { ...win[6], dl: '2026-12-28' }]] }));
      out.windowShut = waits(at(T, 100), T, row(T));
    """)
    assert got["later"] == [] and got["sameDay"] == [] and got["sdivSameDay"] == []
    assert got["before"] == [["bonus", A, 0.05, 10]]                               # 12-28 의 2:1 분할 뒤 200주 × 0.05
    assert got["window"] == [] and got["windowShut"] == [["bonus", A, 0.05, 5]]


# ── 8. hold 목록 ─────────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_holding_left_out_for_a_reset_gets_no_line():
    """기준가가 10% 넘게 내린 무상증자는 상장까지 hold 목록 ('reset') 에 있어요: 그날을 넘겨 가진 보유 종목은 spheld.js 가 빼요 (co.spNo) · 기다리는 줄은
    없어요. hold 목록을 지우면 줄."""
    got = run("""
      const data = fileOf([bdec(T)], [bex(T, 0.05)], { hold: [[T, A, 'reset']] });
      W.setSdivWait(data); Sp.setNofile(data, { quiet: true });
      const d = at(T, 100);
      out = { held: waits(d, T, row(T)), left: Sp.spHeld(d, T, row(T), null) };
      Sp.setNofile(null, { quiet: true });
      out.after = waits(d, T, row(T));
    """)
    assert got == {"held": [], "left": True, "after": [["bonus", A, 0.05, 5]]}


# ── 9. 그 밖의 보유 종목 ────────────────────────────────────────────────────────────────────────────────────────────

def test_no_line_for_us_missing_sold_out_or_late_imported_portfolios():
    """미국 종목 · 오늘 데이터에 없는 종목 · 다른 종목의 줄 · A 전에 다 판 것: 줄 없음. A 뒤에 판 것은 A 전에 가졌으니 줄. 가진 종목 넣기: A 전에 만들었으면
    줄 · A 날이나 그 뒤에 만들었으면 줄 없음 (증권 계좌의 옛 수를 적었고 2.0 은 그 날짜 뒤에 만든 줄에 새 주식을 더하지 않아요)."""
    got = run("""
      W.setSdivWait(fileOf([bdec(T)], [bex(T, 0.05)]));
      const d = at(T, 100);
      const soldBefore = deckOf(T, [buy(T, '2026-12-01', 100, 10000)], [sell(T, '2026-12-24', 100, 10500)]);
      const soldAfter = deckOf(T, [buy(T, '2026-12-01', 100, 10000)], [sell(T, '2026-12-30', 100, 9600)]);
      const imp = (createdAt) => ({ id: 'di', name: 'i', createdAt, kind: 'imported', settings: { points: {} }, holdings: [{ t: T, nk: T, cls: 'kr' }],
        purchases: [], imported: [{ t: T, nk: T, ccy: 'KRW', qty: 100 }] });
      out = { us: waits(d, T, row(T, { cls: 'us' })), none: waits(d, T, null), other: waits(d, T, row('999990')), soldBefore: waits(soldBefore, T, row(T)),
              soldAfter: waits(soldAfter, T, row(T)), imp: [waits(imp('2026-12-01'), T, row(T)), waits(imp(A), T, row(T)), waits(imp('2026-12-30'), T, row(T))] };
    """)
    assert got == {"us": [], "none": [], "other": [], "soldBefore": [], "soldAfter": [["bonus", A, 0.05, 5]],
                   "imp": [[["bonus", A, 0.05, 5]], [], []]}


# ── 10. 주식배당과 함께 ─────────────────────────────────────────────────────────────────────────────────────────────

def test_a_stock_dividend_and_a_bonus_issue_waiting_together():
    """한 종목에 기다리는 주식배당 (배당락 D · x 0.1) 과 무상증자 (권리락 A · x 0.05):
    - D ≤ A (12-22 · 12-29 · 같은 날 12-29): 둘 다 없어요 (#316 리뷰 S1). 무상증자가 먼저 상장되면 주식배당 줄은 'near' 로 · 주식배당이 먼저면 무상증자
      줄은 'sdiv' 로 (같은 날은 'dup') 붙잡힐 수 있어요 — 그러면 둘 중 하나의 「상장되면 주식 수에 넣을게요」 가 참이 아니고, 데이터로는 어느 쪽인지 몰라요
      (2차 리뷰 S2). 콘솔에 말해요. x 를 적지 않은 무상증자 (null · 'tau') 도 같아요 (주식배당 줄 없음).
    - 2차 리뷰 S1: ex 가 없는 결정 · 권리락 날이 null 인 결정 (휴장일 표 밖) 도 그 신주배정기준일 dr (12-30) 로 견줘요 — D 가 dr 보다 앞이면 (12-22) 둘
      다 없어요 · D = dr (12-30) 이면 막지 않아요 (A 는 dr 앞의 거래일). 상장 뒤 pend 의 사건은 A 로 (D ≤ A).
    - A < D (A · 2027-01-05): 둘 다 실려요 — 둘 다 (날짜 순) · 뒤의 주식배당의 S 는 무상증자가 더할 새 주식까지 (100 + 5 = 105주 × 0.1 = 10.5 → 10주).
      글은 kind 마다 그 줄 (주식배당은 rec.sdivWait).
    - 주식배당만 기다리는 종목 (무상증자 결정은 다른 종목) · 주식배당만 있는 파일 (small 없음): #314 의 줄 그대로."""
    got = run("""
      const sd = (d) => ({ v: 1, on: true, exact: true, src: 'dart',
        dec: [[T, d, '20261210900211', '2026-12-24', 0.1, 1e5, 1e6, 1e6, 10000, 9091, null, null, null]] });
      const one = (d, exs, more = {}) => { WARN.length = 0; W.setSdivWait(fileOf([bdec(T)], exs, { sdiv: sd(d), pxDate: '2027-01-06', ...more }));
        return { w: waits(at(T, 100), T, row(T)), lines: lines(at(T, 100), T, row(T)), warn: WARN.join(' | ') }; };
      const pendRow = (d, rc) => [T, d, 10000, 9524, '2027-01-20', 1e6, 1.05e6, '2026-12-30', '2026-12-31', rc];   // 상장 뒤 후보 (열 칸)
      const file = (f) => { WARN.length = 0; W.setSdivWait(f);
        return { w: waits(at(T, 100), T, row(T)), lines: lines(at(T, 100), T, row(T)), warn: WARN.join(' | ') }; };
      const more = (d, m = {}) => ({ sdiv: sd(d), pxDate: '2027-01-06', ...m });
      out = { before: one('2026-12-22', [bex(T, 0.05)]), same: one(A, [bex(T, 0.05)]), after: one('2027-01-05', [bex(T, 0.05)]),
              tau: one('2026-12-22', [[T, RC, null, A, 'tau']]), noEx: one('2026-12-22', null), nullA: one('2026-12-22', [bex(T, 0.05, null)]),
              onDr: one('2026-12-30', null), onDrA: one('2026-12-30', [bex(T, 0.05)]),
              other: file(fileOf([bdec('234560')], null, more('2026-12-22'))),
              noSmall: file({ pxDate: '2027-01-06', splits: [], splitsKr: { rows: [], hold: [], nofile: [], sdiv: sd('2026-12-22') } }),
              pendBefore: file(fileOf([], [bex(T, 0.05)], more('2026-12-22', { pend: [pendRow(A, RC)] }))),
              pendAfter: file(fileOf([], [bex(T, 0.05)], more('2026-12-30', { pend: [pendRow(A, RC)] }))) };
    """)
    for k in ("before", "same", "tau", "noEx", "nullA", "pendBefore"):
        assert got[k]["w"] == [] and got[k]["lines"] == [], k
        assert "stock dividend and a small bonus issue both waiting" in got[k]["warn"] and "(123450)" in got[k]["warn"], k
        assert "may hold one of the two rows back" in got[k]["warn"], k
    assert got["after"]["w"] == [["bonus", A, 0.05, 5], ["sdiv", "2027-01-05", 0.1, 10]] and "both waiting" not in got["after"]["warn"]
    assert got["after"]["lines"] == [fill("12월 29일", "0.05"), fill("2027년 1월 5일", "0.1", SDIV_LINE)]       # 글의 오늘은 TODAY (12-31)
    assert got["onDr"]["w"] == [["sdiv", "2026-12-30", 0.1, 10]] and "both waiting" not in got["onDr"]["warn"]      # D = dr: 막지 않아요
    assert got["onDrA"]["w"] == [["bonus", A, 0.05, 5], ["sdiv", "2026-12-30", 0.1, 10]]                              # A < D = dr: 둘 다
    assert got["pendAfter"]["w"] == [["bonus", A, 0.05, 5], ["sdiv", "2026-12-30", 0.1, 10]]                          # 상장 뒤 · A < D: 둘 다
    for k in ("other", "noSmall"):                                                                                     # 주식배당만: #314 의 줄
        assert got[k]["w"] == [["sdiv", "2026-12-22", 0.1, 10]] and "both waiting" not in got[k]["warn"], k


def test_no_line_where_the_daily_run_wrote_no_ratio_and_the_five_cell_entry_is_read():
    """ex 의 다섯 칸 꼴 [코드, 접수번호, null, A, 까닭] (#316 리뷰 B1 · N1): 'tau' · 'diff' (공시의 수만으로 상장 뒤 줄이 스스로 실리지 않을 것을 알아요) ·
    'nodoc' · 'unread': 줄 없음 · 콘솔 ('tau' · 'diff' 는 'will not publish by itself' · 나머지는 'without the filing's ratio'). x 가 있는데 다섯 칸 · 모르는
    까닭: 읽을 수 없는 칸."""
    got = run("""
      const d = at(T, 100);
      const cases = { tau: [T, RC, null, A, 'tau'], diff: [T, RC, null, A, 'diff'], nodoc: [T, RC, null, A, 'nodoc'], unread: [T, RC, null, A, 'unread'],
                      xFive: [T, RC, 0.05, A, 'tau'], odd: [T, RC, null, A, 'other'] };
      out = {};
      for (const [k, e] of Object.entries(cases)) {
        WARN.length = 0;
        W.setSdivWait(fileOf([bdec(T)], [e]));
        out[k] = { w: waits(d, T, row(T)), warn: WARN.join(' | ') };
      }
    """)
    for k in ("tau", "diff", "nodoc", "unread", "xFive", "odd"):
        assert got[k]["w"] == [], k
    for k in ("tau", "diff"):
        assert "will not publish by itself" in got[k]["warn"] and "without the filing's ratio" not in got[k]["warn"], k
    for k in ("nodoc", "unread"):
        assert "without the filing's ratio (123450)" in got[k]["warn"] and "cannot be read" not in got[k]["warn"], k
    for k in ("xFive", "odd"):
        assert "cannot be read" in got[k]["warn"], k


def test_the_note_picks_the_line_by_kind_and_the_load_sets_both():
    """SdivWaitNote 는 kind 마다 그 줄 (bonusWaitLine · sdivWaitLine) · data-kind 를 달아요 (같은 sdiv-wait 자리라 #314 의 모든 곳에 그대로 나와요). load.js 는
    setSdivWait 하나로 둘 다 읽어요 (readSdivWait · readBonusWait)."""
    fx = read("src/v2/fixnote.jsx")
    assert "e.kind === \"bonus\" ? bonusWaitLine(e, today) : sdivWaitLine(e, today)" in fx and "data-kind={e.kind}" in fx
    sw = read("src/v2/sdivwait.js")
    assert re.search(r"export function setSdivWait\(data[^\n]*\n  const r = readSdivWait\(data\);\n  const b = readBonusWait\(data\);", sw)
    assert "export const bonusWaitLine = (e, today) => (C.rec.bonusWait ? fill(C.rec.bonusWait," in read("src/v2/splitline.js")
