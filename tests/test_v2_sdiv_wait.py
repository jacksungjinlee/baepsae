# -*- coding: utf-8 -*-
"""주식배당의 새 주식을 기다리는 보유 종목 줄 (Jack 2026-12-30 답 18 · 틀린 숫자 9 · 새 시험 파일) — src/v2/sdivwait.js · sdiv.js · held.js · lots.js ·
splitline.js · spheld.js 를 Node 로 돌려봐요.

Jack, 2026-12-30 (그대로): "18. Option b, line below, on holdings bought before the 배당락, until the new shares are counted. If 무상증자 has the
same wait in 2.0, use the second version there." 줄: 「{date}부터 주가에는 주식배당(1주당 {x}주)이 미리 반영됐어요. 새 주식은 주주총회를 거쳐 상장되면
주식 수에 넣을게요.」 — 배당락 날 D 부터 주가는 새 주식 수 기준인데, 파이프라인은 새 주식이 상장된 뒤에야 그 사건 줄 (splits · sdiv 영수증) 을 실어요 (그때까지
splitsKr.sdiv.dec 에서 기다려요). 그 사이 D 전에 산 보유 종목은 옛 주식 수 × 내린 주가.
여기서 보는 것 (모두 이 파일의 고정 값 · data 브랜치를 읽지 않아요):
 1. D 전에 산 것: 줄 · D 날 · 그 뒤에 산 것: 줄 없음 · 섞이면 D 전의 것만 세요
 2. 새 주식이 세어지면 (data.json 의 줄 · 저장한 주식배당 · 같은 사건의 분할 줄) 줄은 사라지고 rec.sdiv 가 이어받아요
 3. 1주가 안 되는 몫만 받는 보유 종목 (10주 × 0.05): 줄 없음 (새 주식이 0주라 '주식 수에 넣을게요' 가 맞지 않아요)
 4. 주가 날짜가 D 전 (pxDate · 그 종목의 pxd): 줄 없음
 5. 스위치 (sdiv.on · sdiv.exact) 가 꺼진 파일 · dec 이 목록이 아닌 파일 · 읽을 수 없는 항목: 줄 없음 (콘솔에 말해요)
 6. 공시로 확인하지 못한 분할 위에 있는 보유 종목 (hold 목록): 줄 없음 (co.spNo 가 말해요)
 7. 미국 종목 · 오늘 데이터에 없는 종목 · D 전에 다 판 것 · 빼낸 종목 (history) 만: 줄 없음
 8. 가진 종목 넣기 (imported): 만든 날이 D 전이면 줄
 9. 무상증자 (둘째 줄): 2026-12-31 (틀린 숫자 11) 부터 rec.bonusWait 로 (tests/test_v2_bonus_wait.py) — 여기서는 그 칸 (ex) 이 없는 결정만 있는 종목은 줄 없음
10. 글: {date} 는 rec.sdiv 처럼 (recDate) · {x} 는 공시의 x 그대로 (sdivText)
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

LINE = "{date}부터 주가에는 주식배당(1주당 {x}주)이 미리 반영됐어요. 새 주식은 주주총회를 거쳐 상장되면 주식 수에 넣을게요."
BONUS_LINE = "{date}부터 주가에는 무상증자(1주당 {x}주)가 미리 반영됐어요. 새 주식은 상장되면 주식 수에 넣을게요."
T = "094170"                 # 고정 값의 종목 코드 (실제 종목의 데이터를 읽지 않아요)
D = "2026-12-29"             # 배당락 날 (고정 값)
TODAY = "2026-12-31"

HELP = """
const UNIT = H.UNIT;
const buy = (t, date, qty, price, id) => ({ id: id || ('p' + t + date.replace(/-/g, '') + qty), t, date, qty, price, ccy: 'KRW' });
const sell = (t, date, qty, price, id) => ({ id: id || ('s' + t + date.replace(/-/g, '') + qty), t, date, qty, price, ccy: 'KRW' });
const deckOf = (t, purchases, sales = [], more = {}) => ({ id: more.id || 'd1', name: more.name || 'p', createdAt: '2026-01-05',
  holdings: [{ t, nk: t, cls: 'kr', target: 1 }], purchases, sales, ...more });
// splitsKr.sdiv.dec 의 한 항목 (fetch_data.py kr_prev_sdiv 의 13칸: 코드 · 배당락 · 접수번호 · 배당기준일 · x · D · N · B · 전일 종가 · 기준가 · 상장일 · …)
const dec = (t, d, x) => [t, d, '20261224900211', '2026-12-31', x, 1980401.0, 20214445.0, 19804015.0, 19900.0, 18130.0, null, null, null];
const sdivOf = (decs, more = {}) => ({ v: 1, on: true, exact: true, src: 'dart', dec: decs, ...more });
const fileOf = (decs, more = {}) => ({ pxDate: more.pxDate || '2026-12-30', splits: more.splits || [],
  splitsKr: { rows: more.rows || [], hold: more.hold || [], nofile: [], sdiv: sdivOf(decs, more.sdiv || {}), ...(more.bonus ? { bonus: more.bonus } : {}) } });
const row = (t, more = {}) => ({ t, nk: t, cls: 'kr', price: 20200, d1: 9.49, ...more });
// app.jsx 의 길: dataSplits → dataSdivs → withDataSplits · withDataSdivs (data.json 의 줄이 실린 뒤)
const appView = (store, data, today) => {
  const sd = L.dataSdivs(data);
  return L.withDataSdivs(L.withDataSplits(store, sd.splits, today), sd.sdivs, today);
};
const waits = (recs, t, s, co) => W.sdivWaitFor(recs, t, s, co || null).map((e) => [e.date, e.x, e.n]);
const lines = (recs, t, s) => W.sdivWaitFor(recs, t, s, null).map((e) => S.sdivWaitLine(e, TODAY));
"""


def run(body):
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-sdivwait-")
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
            + HELP + f"const T = {json.dumps(T)}, D = {json.dumps(D)}, TODAY = {json.dumps(TODAY)};\nlet out;\n"
            + body + "\nprocess.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=_B["p"], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B.pop("p"), ignore_errors=True)


def fill(date, x, line=LINE):
    return line.replace("{date}", date).replace("{x}", x)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def test_the_copy_holds_jacks_line_word_for_word_and_the_bonus_line_beside_it():
    """rec.sdivWait 는 Jack 의 줄 그대로 · 승인 표에 두 줄 모두. 무상증자 줄 (둘째 줄) 은 2026-12-31 (틀린 숫자 11) 부터 rec.bonusWait 로 실려요 (그 전에는
    '승인했지만 싣지 않은' 칸, 키 없음 · 그 줄의 시험은 tests/test_v2_bonus_wait.py)."""
    copy = read("src/copy/v2.js")
    assert f'    sdivWait: "{LINE}",   // chat (Jack, 2026-12-30, answer 18)' in copy
    assert f'    bonusWait: "{BONUS_LINE}",   // chat (Jack, 2026-12-30, answer 18)' in copy
    doc = read("docs/tasks/v18.3-approved-in-chat.md")
    assert f"| `rec.sdivWait` | {LINE} |" in doc and f"| `rec.bonusWait` | {BONUS_LINE} |" in doc
    assert not re.search(r"## Approved but not shipped \(Jack, 2026-12-30\)", doc), "무상증자 줄은 이제 승인 표에 (키와 함께)"


def test_bought_before_on_and_after_the_exdate():
    """D 전날 산 100주 (x 0.1): 줄 하나 · 새 주식 10주. D 날 산 것 · D 와 상장 사이에 산 것: 줄 없음. 섞이면 D 전의 것만 (100 + D 날 50 → 10주)."""
    got = run("""
      W.setSdivWait(fileOf([dec(T, D, 0.1)]));
      const one = (date) => deckOf(T, [buy(T, date, 100, 19000)]);
      const mix = deckOf(T, [buy(T, '2026-12-01', 100, 19000, 'a'), buy(T, D, 50, 18500, 'b')]);
      out = { days: ['2026-12-26', '2026-12-28', D, '2026-12-30'].map((d) => waits(one(d), T, row(T))), mix: waits(mix, T, row(T)),
              count: (H.heldUnits(one('2026-12-28')).get(T) || 0) / UNIT };
    """)
    assert got["days"] == [[[D, 0.1, 10]], [[D, 0.1, 10]], [], []]
    assert got["mix"] == [[D, 0.1, 10]]
    assert got["count"] == 100                                                     # 기다리는 동안 주식 수는 옛 수 그대로 (줄이 그 까닭을 말해요)


def test_the_line_goes_once_the_new_shares_are_counted():
    """data.json 에 그 사건 줄 (splits [t, D, 1 + x] · sdiv 영수증) 이 실리면 그 보유 종목은 110주 · 기다리는 줄은 없고 rec.sdiv 가 이어받아요 (dec 에 남아 있어도).
    저장한 주식배당 (deck.sdivs) · 같은 사건의 분할 줄 (10일 안) 도 세어진 것으로 봐요. 아직 실리지 않은 다른 종목은 줄이 남아요."""
    got = run("""
      W.setSdivWait(fileOf([dec(T, D, 0.1), dec('200780', D, 0.1)]));
      const store = { v: 2, decks: [{ ...deckOf(T, [buy(T, '2026-12-01', 100, 19000)]), holdings: [{ t: T, nk: T, cls: 'kr', target: 0.5 }, { t: '200780', nk: '200780', cls: 'kr', target: 0.5 }],
        purchases: [buy(T, '2026-12-01', 100, 19000), buy('200780', '2026-12-01', 100, 3000)] }] };
      const data = { splits: [[T, D, 1.1]], splitsKr: { rows: [[T, D, 1.1, 'sdiv', '20261224900211', 'doc', { rule: 'sdiv', dx: D, x: 0.1 }]] } };
      const v = appView(store, data, TODAY).decks[0];
      const stored = deckOf(T, [buy(T, '2026-12-01', 100, 19000)], [], { sdivs: [{ t: T, date: D, x: 0.1 }] });
      const split = deckOf(T, [buy(T, '2026-12-01', 100, 19000)], [], { splits: [{ t: T, date: '2026-12-31', r: 1.1 }] });
      out = { before: waits(store.decks[0], T, row(T)), after: waits(v, T, row(T)), other: waits(v, '200780', row('200780')),
              count: (H.heldUnits(v).get(T) || 0) / UNIT, recSdiv: L.sdivsFor(v, T).map((e) => [e.date, e.n]),
              stored: waits(stored, T, row(T)), split: waits(split, T, row(T)) };
    """)
    assert got["before"] == [[D, 0.1, 10]]
    assert got["after"] == [] and got["count"] == 110 and got["recSdiv"] == [[D, 10]]
    assert got["other"] == [[D, 0.1, 10]]
    assert got["stored"] == [] and got["split"] == []


def test_a_holding_too_small_for_one_new_share_gets_no_line():
    """10주 × 0.05 = 0.5주: 새 주식이 0주라 (1주가 안 되는 몫은 현금) 주식 수가 바뀌지 않아요 — '새 주식은 … 주식 수에 넣을게요' 가 맞지 않아 줄 없음.
    20주 × 0.05 = 1주: 줄. 21주 × 0.0226545 = 0.48주: 줄 없음 · 45주 → 1.02주: 줄."""
    got = run("""
      W.setSdivWait(fileOf([dec(T, D, 0.05), dec('038070', D, 0.0226545)]));
      const at = (t, n) => waits(deckOf(t, [buy(t, '2026-12-01', n, 4000)]), t, row(t));
      out = [at(T, 10), at(T, 20), at('038070', 21), at('038070', 45)];
    """)
    assert got == [[], [[D, 0.05, 1]], [], [[D, 0.0226545, 1]]]


def test_a_price_from_before_the_exdate_gets_no_line():
    """'{date}부터 주가에는 … 미리 반영됐어요' 는 보이는 주가에 대한 말: pxDate 가 D 전인 파일, 그 종목만 D 전의 확인된 종가 (pxd) 를 쓰는 날: 줄 없음.
    pxd 가 D 이후면 줄."""
    got = run("""
      const d = deckOf(T, [buy(T, '2026-12-01', 100, 19000)]);
      W.setSdivWait(fileOf([dec(T, D, 0.1)], { pxDate: '2026-12-26' }));
      const early = waits(d, T, row(T));
      W.setSdivWait(fileOf([dec(T, D, 0.1)]));
      out = { early, pxdOld: waits(d, T, row(T, { pxd: '2026-12-26' })), pxdNew: waits(d, T, row(T, { pxd: D })), plain: waits(d, T, row(T)) };
    """)
    assert got == {"early": [], "pxdOld": [], "pxdNew": [[D, 0.1, 10]], "plain": [[D, 0.1, 10]]}


def test_switches_off_or_a_list_that_cannot_be_read():
    """sdiv.on · sdiv.exact 중 하나라도 꺼진 파일: 실리지 않을 수 있어 줄 없음 (콘솔에 크게) · dec 이 목록이 아니면 줄 없음 (콘솔) · 읽을 수 없는 항목은 건너뛰고 (콘솔에 수)
    나머지는 줄 · splitsKr.sdiv 가 없는 파일은 조용히 줄 없음. quiet (keepGlobals) · preview 는 콘솔에 말하지 않아요."""
    got = run("""
      const d = deckOf(T, [buy(T, '2026-12-01', 100, 19000)]);
      const res = [];
      for (const more of [{ sdiv: { on: false } }, { sdiv: { exact: false } }, { sdiv: { on: false, exact: false } }]) {
        WARN.length = 0; W.setSdivWait(fileOf([dec(T, D, 0.1)], more)); res.push([waits(d, T, row(T)), WARN.slice()]);
      }
      WARN.length = 0; W.setSdivWait({ pxDate: '2026-12-30', splitsKr: { sdiv: { on: true, exact: true, dec: 'x' } } }); res.push([waits(d, T, row(T)), WARN.slice()]);
      WARN.length = 0; INFO.length = 0; W.setSdivWait(fileOf([['', D, 'r', 'd', 0.1], [T, '2026-13-01', 'r', 'd', 0.1], [T, D, 'r', 'd', 2], [T, D, 'r', 'd', 0.1]]));
      res.push([waits(d, T, row(T)), WARN.slice(), INFO.slice()]);
      WARN.length = 0; INFO.length = 0; W.setSdivWait({ pxDate: '2026-12-30', splitsKr: {} }); res.push([waits(d, T, row(T)), WARN.slice(), INFO.slice()]);
      WARN.length = 0; INFO.length = 0; W.setSdivWait(fileOf([dec(T, D, 0.1)], { sdiv: { on: false } }), { quiet: true });
      W.setSdivWait(fileOf([dec(T, D, 0.1)], { sdiv: { on: false } }), { preview: true }); res.push([WARN.slice(), INFO.slice()]);
      out = res;
    """)
    for w, said in got[:3]:
        assert w == [] and len(said) == 1 and "switch" in said[0] and "no waiting line" in said[0], said
    assert "on is off" in got[0][1][0] and "exact is off" in got[1][1][0] and "on and exact are off" in got[2][1][0]
    assert got[3][0] == [] and len(got[3][1]) == 1 and "not a list" in got[3][1][0]
    assert got[4][0] == [[D, 0.1, 10]] and len(got[4][1]) == 1 and "3 entries that cannot be read" in got[4][1][0]
    assert len(got[4][2]) == 1 and f"{T} {D} x0.1" in got[4][2][0]
    assert got[5] == [[], [], []]
    assert got[6] == [[], []]


def test_a_holding_left_out_for_an_unconfirmed_split_gets_no_line():
    """그 종목이 hold 목록에 있고 (공시로 확인하지 못한 주식 수 변화) 보유 종목이 그날을 넘겨 가졌으면 spheld.js 가 빼요 (co.spNo 줄): 기다리는 줄은 없어요.
    hold 의 날 뒤에만 산 것은 빠지지 않아 줄."""
    got = run("""
      const data = fileOf([dec(T, D, 0.1)], { hold: [[T, D, 'reset']] });
      W.setSdivWait(data); Sp.setNofile(data, { quiet: true });
      const before = deckOf(T, [buy(T, '2026-12-01', 100, 19000)]);
      out = { before: waits(before, T, row(T)), held: Sp.spHeld(before, T, row(T), null) };
      Sp.setNofile(null, { quiet: true });
      out.after = waits(before, T, row(T));
    """)
    assert got == {"before": [], "held": True, "after": [[D, 0.1, 10]]}


def test_no_line_for_us_missing_sold_out_or_taken_out_stocks():
    """미국 종목 (cls us) · 오늘 데이터에 없는 종목 (s 없음) · 다른 종목의 줄 · D 전에 다 판 것: 줄 없음. D 뒤에 판 것은 D 전에 가졌으니 줄 (새 주식은 받아요).
    포트폴리오에서 빼낸 종목 (history) 만 있는 곳: 그 포트폴리오의 기록으로는 줄 없음."""
    got = run("""
      W.setSdivWait(fileOf([dec(T, D, 0.1)]));
      const d = deckOf(T, [buy(T, '2026-12-01', 100, 19000)]);
      const soldBefore = deckOf(T, [buy(T, '2026-12-01', 100, 19000)], [sell(T, '2026-12-26', 100, 19500)]);
      const soldAfter = deckOf(T, [buy(T, '2026-12-01', 100, 19000)], [sell(T, '2026-12-30', 100, 20000)]);
      const out_ = { ...deckOf('005930', [buy('005930', '2026-12-01', 1, 100000)]), history: [{ t: T, out: '2026-12-30', purchases: [buy(T, '2026-12-01', 100, 19000)], sales: [] }] };
      out = { us: waits(d, T, row(T, { cls: 'us' })), none: waits(d, T, null), other: waits(d, T, row('000660')), soldBefore: waits(soldBefore, T, row(T)),
              soldAfter: waits(soldAfter, T, row(T)), history: waits(out_, T, row(T)) };
    """)
    assert got == {"us": [], "none": [], "other": [], "soldBefore": [], "soldAfter": [[D, 0.1, 10]], "history": []}


def test_an_imported_portfolio_counts_from_the_day_it_was_made():
    """가진 종목 넣기: 날짜 없는 줄은 포트폴리오를 만든 날 기준 (held.splitDateOf) — D 전에 만들었으면 줄 · D 날이나 그 뒤에 만들었으면 줄 없음 (sdiv.js 는 그 날
    뒤에 만든 줄에 새 주식을 더하지 않아요: 아래 test_an_imported_portfolio_made_while_waiting_never_gets_the_line)."""
    got = run("""
      W.setSdivWait(fileOf([dec(T, D, 0.1)]));
      const imp = (createdAt) => ({ id: 'di', name: 'i', createdAt, kind: 'imported', settings: { points: {} }, holdings: [{ t: T, nk: T, cls: 'kr' }],
        purchases: [], imported: [{ t: T, nk: T, ccy: 'KRW', qty: 100 }] });
      out = [waits(imp('2026-12-01'), T, row(T)), waits(imp(D), T, row(T)), waits(imp('2026-12-30'), T, row(T))];
    """)
    assert got == [[[D, 0.1, 10]], [], []]


def test_bonus_issues_get_no_waiting_line():
    """무상증자 (Jack 의 둘째 줄): 작은 무상증자의 결정 (splitsKr.bonus.small.dec [코드, 접수번호, 신주배정기준일, 상장예정일]) 에는 비율 {x} 도 권리락 날 {date} 도
    없어요 — 그 옆 칸 ex (2026-12-31 부터 · tests/test_v2_bonus_wait.py) 가 없는 결정만 있는 종목은 줄 없음. 큰 무상증자는 hold 목록 ('reset') 으로 빠져요 (co.spNo). D 닷새 전에 실린
    무상증자 (bonus 영수증 · 다른 사건) 는 이 주식배당을 센 것이 아니에요 (#314 리뷰 S3): 줄은 남고, n 은 그 무상증자의 새 주식까지 센 S 로 (110 × 0.1 = 11주)."""
    got = run("""
      const bonus = { v: 1, on: true, small: { dec: [['024850', '20261203000107', '2026-12-18', '2027-01-08']] } };
      W.setSdivWait(fileOf([], { bonus }));
      const b = deckOf('024850', [buy('024850', '2026-12-01', 100, 18000)]);
      const store = { v: 2, decks: [deckOf(T, [buy(T, '2026-12-01', 100, 19000)])] };
      const data = { splits: [[T, '2026-12-24', 1.1]], splitsKr: { rows: [[T, '2026-12-24', 1.1, 'bonus', '20261203000107', 'doc', { rule: 'bonus', dx: '2026-12-24', x: 0.1 }]] } };
      const v = appView(store, data, TODAY).decks[0];
      W.setSdivWait(fileOf([dec(T, D, 0.1)]));
      out = { small: [], bonusNear: waits(v, T, row(T)), bonusLines: L.bonusFor(v, T).length };
      W.setSdivWait(fileOf([], { bonus }));
      out.small = waits(b, '024850', row('024850'));
    """)
    assert got == {"small": [], "bonusNear": [[D, 0.1, 11]], "bonusLines": 1}


def test_only_this_event_counted_takes_the_line_away():
    """#314 리뷰 S3: 이 주식배당 자체가 세어졌을 때만 줄이 없어요 (같은 x · 10일 안의 저장한 주식배당 · 같은 날 실린 1 + x 의 분할 줄). 그 종목의 다른 분할 ·
    주식배당이 D 근처에 있어도 줄은 남고, n 은 그것들을 센 S 로: D−5 의 5:1 분할 (실린 줄 · 저장한 줄) 이면 500 × 0.1 = 50주, D−3 의 다른 주식배당 (x 0.05,
    저장) 이면 105 × 0.1 = 10주. 다른 x 의 주식배당은 같은 사건이 아니에요."""
    got = run("""
      W.setSdivWait(fileOf([dec(T, D, 0.1)]));
      const base = () => deckOf(T, [buy(T, '2026-12-01', 100, 19000)]);
      const store = { v: 2, decks: [base()] };
      const split5 = appView(store, { splits: [[T, '2026-12-24', 5]], splitsKr: { rows: [] } }, TODAY).decks[0];
      const stored5 = deckOf(T, [buy(T, '2026-12-01', 100, 19000)], [], { splits: [{ t: T, date: '2026-12-24', r: 5 }] });
      const otherSdiv = deckOf(T, [buy(T, '2026-12-01', 100, 19000)], [], { sdivs: [{ t: T, date: '2026-12-26', x: 0.05 }] });
      const sameStored = deckOf(T, [buy(T, '2026-12-01', 100, 19000)], [], { sdivs: [{ t: T, date: '2026-12-22', x: 0.1 }] });
      const asSplitSameDay = appView(store, { splits: [[T, D, 1.1]], splitsKr: { rows: [] } }, TODAY).decks[0];
      out = { split5: waits(split5, T, row(T)), count5: (H.heldUnits(split5).get(T) || 0) / UNIT, stored5: waits(stored5, T, row(T)),
              otherSdiv: waits(otherSdiv, T, row(T)), sameStored: waits(sameStored, T, row(T)),
              asSplitSameDay: waits(asSplitSameDay, T, row(T)), countAsSplit: (H.heldUnits(asSplitSameDay).get(T) || 0) / UNIT };
    """)
    assert got["split5"] == [[D, 0.1, 50]] and got["count5"] == 500
    assert got["stored5"] == [[D, 0.1, 50]]
    assert got["otherSdiv"] == [[D, 0.1, 10]]
    assert got["sameStored"] == []
    assert got["asSplitSameDay"] == [] and got["countAsSplit"] == 110


def test_no_line_when_the_daily_run_will_hold_the_row_back():
    """#314 리뷰 N2: data.json 에 그 종목의 다른 줄이 D 뒤에 있거나 (파이프라인의 'near') D 날에 다른 배율 · 다른 종류로 있으면 ('dup') 그 주식배당 줄은 실리지 않아
    새 주식이 들어오지 않아요 — 「상장되면 주식 수에 넣을게요」 가 참이 아니니 줄 없음. 그 보유 종목은 그 줄을 읽은 주식 수 그대로 (D 뒤 2:1 분할이면 200주)."""
    got = run("""
      W.setSdivWait(fileOf([dec(T, D, 0.1)]));
      const store = { v: 2, decks: [deckOf(T, [buy(T, '2026-12-01', 100, 19000)])] };
      const later = appView(store, { splits: [[T, '2026-12-30', 2]], splitsKr: { rows: [] } }, TODAY).decks[0];
      const laterBonus = appView(store, { splits: [[T, '2026-12-30', 1.05]], splitsKr: { rows: [[T, '2026-12-30', 1.05, 'bonus', '20261203000107', 'doc', { rule: 'bonus', dx: '2026-12-30', x: 0.05 }]] } }, TODAY).decks[0];
      const sameDayOther = appView(store, { splits: [[T, D, 2]], splitsKr: { rows: [] } }, TODAY).decks[0];
      const before = appView(store, { splits: [[T, '2026-12-28', 2]], splitsKr: { rows: [] } }, TODAY).decks[0];
      out = { later: waits(later, T, row(T)), countLater: (H.heldUnits(later).get(T) || 0) / UNIT, laterBonus: waits(laterBonus, T, row(T)),
              sameDayOther: waits(sameDayOther, T, row(T)), before: waits(before, T, row(T)) };
    """)
    assert got["later"] == [] and got["countLater"] == 200
    assert got["laterBonus"] == [] and got["sameDayOther"] == []
    assert got["before"] == [[D, 0.1, 20]]                                        # D 전의 줄은 막지 않아요 (200주 × 0.1)


def test_two_waiting_events_of_one_stock_each_get_their_line():
    """#314 리뷰 N1: 한 종목에 기다리는 주식배당이 둘이면 둘을 함께 읽어요 — 뒤의 것의 S 는 앞의 것이 더할 새 주식까지 (9주: 12-20 의 0.12 → 1주, 12-29 의
    0.1 → 10주 × 0.1 = 1주). 하나씩 읽으면 뒤의 것이 빠졌어요."""
    got = run("""
      W.setSdivWait(fileOf([dec(T, '2026-12-20', 0.12), dec(T, D, 0.1)]));
      out = waits(deckOf(T, [buy(T, '2026-12-01', 9, 19000)]), T, row(T));
    """)
    assert got == [["2026-12-20", 0.12, 1], [D, 0.1, 1]]


def test_an_imported_portfolio_made_while_waiting_never_gets_the_line():
    """#314 리뷰 N6 (확인): 배당락과 상장 사이에 만든 가진 종목 넣기 포트폴리오는 증권 계좌의 (옛) 주식 수를 적어요. sdiv.js 는 그 날짜 뒤에 만든 줄에 새 주식을
    더하지 않으니, 상장 뒤에도 그 수 그대로예요 — 「상장되면 주식 수에 넣을게요」 가 참이 아니라 줄 없음 (기다리는 동안도 · 줄이 실린 뒤에도). 기록 시트의 rec.sdiv 도
    없어요 (새 주식 0)."""
    got = run("""
      W.setSdivWait(fileOf([dec(T, D, 0.1)]));
      const imp = { id: 'di', name: 'i', createdAt: '2026-12-30', kind: 'imported', settings: { points: {} }, holdings: [{ t: T, nk: T, cls: 'kr' }],
        purchases: [], imported: [{ t: T, nk: T, ccy: 'KRW', qty: 100 }] };
      const data = { splits: [[T, D, 1.1]], splitsKr: { rows: [[T, D, 1.1, 'sdiv', '20261224900211', 'doc', { rule: 'sdiv', dx: D, x: 0.1 }]] } };
      const after = appView({ v: 2, decks: [imp] }, data, '2027-01-20').decks[0];
      out = { waiting: waits(imp, T, row(T)), after: waits(after, T, row(T)), count: (H.heldUnits(after).get(T) || 0) / UNIT,
              recSdiv: L.sdivsFor(after, T).filter((e) => e.n > 0).length };
    """)
    assert got == {"waiting": [], "after": [], "count": 100, "recSdiv": 0}


def test_the_line_text_date_and_ratio():
    """{date}: rec.sdiv 처럼 올해면 '12월 29일', 다른 해면 '2026년 12월 29일' (recDate) · {x}: 공시의 x 그대로, 끝의 0 없이 (0.1 · 0.0226545 · 0.03)."""
    got = run("""
      W.setSdivWait(fileOf([dec(T, D, 0.1), dec('038070', D, 0.0226545), dec('282880', D, 0.03)]));
      const at = (t) => lines(deckOf(t, [buy(t, '2026-12-01', 1000, 4000)]), t, row(t));
      out = { a: at(T), b: at('038070'), c: at('282880'), next: S.sdivWaitLine({ date: D, x: 0.1 }, '2027-01-02') };
    """)
    assert got["a"] == [fill("12월 29일", "0.1")]
    assert got["b"] == [fill("12월 29일", "0.0226545")] and got["c"] == [fill("12월 29일", "0.03")]
    assert got["next"] == fill("2026년 12월 29일", "0.1")


def test_the_load_sets_the_list_for_every_load_and_the_screen_on_load():
    """load.js 는 setNofile 옆에서 setSdivWait 를 불러요: 읽은 파일마다 (resolveLoad) · 화면의 파일로 다시 (keepGlobals, 조용히)."""
    src = read("src/v2/load.js")
    assert 'import { setSdivWait } from "./sdivwait.js";' in src
    assert "setSdivWait(load && load.data, { quiet: true });" in src and "setSdivWait(d, { preview: !!opts.preview });" in src


def test_every_screen_that_shows_the_holding_renders_the_line():
    """홈 가진 종목 · 포트폴리오 (만든 것 · 가진 종목 넣기 · 다 판 줄) · 회사 페이지의 내 포트폴리오 줄 · 기록 시트 · 왜 움직였나 (비중을 보이는 곳 하나 옆:
    #314 리뷰 S1): SdivWaitNote (data-ui-v2 sdiv-wait). 빠진 줄 (absent · spl) 에는 없어요."""
    for f, needle in (("src/v2/home2.jsx", "!r.absent && !r.spl && r.t && block.byT && ("), ("src/v2/portfolio.jsx", "const wait = !gone && !(x && x.spl)"),
                      ("src/v2/pfview.jsx", "!r.absent && !r.spl && r.t && r.s && <SdivWaitNote"), ("src/v2/company.jsx", "!x.spl && deck && s && <SdivWaitNote"),
                      ("src/v2/records.jsx", "<SdivWaitNote recs={deck} t={t}"),
                      ("src/v2/why.jsx", "<SdivWaitNote recs={deck} t={x.t} s={s}"), ("src/v2/why.jsx", "wait={bandInVerdict ? waitNote : null}"),
                      ("src/v2/why.jsx", "{!bandInVerdict && bandInRules && waitNote}"), ("src/v2/portfolio.jsx", "const zwait = !(zx && zx.spl)")):
        assert needle in read(f), f
    assert 'data-ui-v2="sdiv-wait"' in read("src/v2/fixnote.jsx")
