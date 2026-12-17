# -*- coding: utf-8 -*-
"""한국 주식배당을 온주로만 세요 (12c · Jack 2026-12-15 답 20 · 새 시험 파일) — src/v2/sdiv.js · held.js · lots.js · store.js · records.js 를 Node 로 돌려봐요.

Jack, 2026-12-15 (그대로): "20. Yes. Count whole shares only, and keep it off until it's built." — 증권사처럼: 배당락 날 D 에 그 전 기록이 가진 주식 S 의
floor(S × x) 주를 더하고, 1주가 안 되는 몫은 (현금으로 받으니) 세지 않아요. 사건마다 날짜 순서로 (앞 주식배당으로 늘어난 주식도 다음 S 에 들어가요). 기록은 그대로
(× r 로 다시 읽지 않아요). 새 주식은 돈이 들지 않은 묶음이라 넣은 돈은 그대로 · 평균 단가 = 넣은 돈 ÷ (산 주식 + 받은 주식).
여기서 보는 것 (모두 이 파일의 고정 값 · data 브랜치를 읽지 않아요 — 셀트리온 · 서린바이오 · HLB 의 x 는 시드 data/kr_sdiv_seed.csv 와 같은지만 맞춰 봐요):
 1. 셀트리온 같은 해마다의 주식배당: 2016 에 산 100주 → 105 · 107 · 109 · 114 · 116 · 118 · 122 · 128 · 평균 단가 1,000만원 ÷ 128
 2. 해마다 몫이 1주가 안 되는 10주 (서린바이오) → 10주 그대로, 줄은 사건마다 · HLB 10주 → 10주
 3. 계좌 전체로 세요: 같은 포트폴리오의 10주 + 10주 → 21주 (묶음마다 내림하면 20)
 4. 배당락 날 · 그 뒤 (상장 전) 에 산 것은 받지 않아요 (줄도 없어요) · 전날 산 것은 받아요
 5. 팔기: 배당락 전에 판 것은 S 에서 빠지고 · 그 뒤에 판 것은 새 수에서 · 받은 주식까지 다 팔 수 있어요 (가게의 검사도) · 판 돈의 수익은 이동평균
 6. 두 포트폴리오는 따로 세요
 7. 되돌리기 · 다시: 기록 지우기 · 다시 넣기 · 'out' 줄로 빼기 · 다시 저장 — 두 번 더해지는 일 없음
 8. 줄이 실리기 전에 저장한 포트폴리오: 한 번만 (저장한 것과 data.json 의 것이 같은 사건) · 옛 탭이 분할로 저장한 같은 사건도 한 번만
 9. 분할과 함께: 분할 뒤의 기준으로 세요
10. 기록 시트의 줄 (lots.sdivsFor · splitline.sdivLine): 그 날 전에 주식이 있던 곳에만 · 빼낸 종목 (history) 은 뺀 날까지만
11. 가게의 검사 (store.js sdivs) · 탭 합치기
12. 내 수익 · 코스피 비교 · 오늘의 변화 (dayshare)
"""
import json
import os
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
ESBUILD = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
pytestmark = pytest.mark.skipif(NODE is None or not os.path.exists(ESBUILD), reason="node · esbuild 가 없어요")
MODS = (("Sd", "sdiv.js"), ("H", "held.js"), ("L", "lots.js"), ("St", "store.js"), ("Rc", "records.js"), ("S", "splitline.js"),
        ("Fm", "format.js"), ("Ds", "dayshare.js"), ("Sp", "spheld.js"))
_B = {}

# 시드의 x 그대로 (data/kr_sdiv_seed.csv · test_the_fixture_ratios_are_the_seeds 가 맞춰 봐요)
CEL = "068270"
CEL_X = [("2016-12-28", 0.05), ("2017-12-27", 0.02), ("2018-12-27", 0.02), ("2019-12-27", 0.05), ("2020-12-29", 0.02), ("2021-12-29", 0.02),
         ("2022-12-28", 0.04), ("2024-12-27", 0.05)]
SRB = "038070"
SRB_X = [("2016-12-28", 0.0502744), ("2017-12-27", 0.0620817), ("2018-12-27", 0.0580462), ("2019-12-27", 0.0692948), ("2020-12-29", 0.0390036),
         ("2021-12-29", 0.0250473), ("2022-12-28", 0.0244707), ("2023-12-27", 0.0239188), ("2024-12-27", 0.023708), ("2025-12-29", 0.0231835)]
HLB = "028300"
HLB_X = [("2022-12-28", 0.0429778)]
LINE = "{date} 전에 갖고 있던 주식은 주식배당으로 1주당 {x}주를 더 받았어요. 1주가 안 되는 몫은 현금으로 주기 때문에 주식 수에는 넣지 않았어요."
TODAY = "2026-12-15"

HELP = """
const UNIT = H.UNIT;
const HH = { UNIT: H.UNIT, importedUnits: H.importedUnits, okUnits: H.okUnits, toUnits: H.toUnits, splitsOf: H.splitsOf, splitFactor: H.splitFactor, splitDateOf: H.splitDateOf };
const ev = (t, xs) => xs.map(([date, x]) => ({ t, date, x }));
const buy = (t, date, qty, price, id) => ({ id: id || ('p' + t + date.replace(/-/g, '') + qty), t, date, qty, price, ccy: 'KRW' });
const sell = (t, date, qty, price, id) => ({ id: id || ('s' + t + date.replace(/-/g, '') + qty), t, date, qty, price, ccy: 'KRW' });
const deckOf = (t, purchases, sales = [], more = {}) => ({ id: more.id || 'd1', name: more.name || 'p', createdAt: '2016-01-04',
  holdings: [{ t, nk: t, target: 1 }], purchases, sales, ...more });
const q = (deck, t) => (H.heldUnits(deck).get(t) || 0) / UNIT;
const view = (deck, sd) => ({ ...deck, [Sd.VIEW_SDIVS]: sd });
// data.json 의 모양: splits [t, date, round(1 + x, 9)] · splitsKr.rows 의 영수증 (종류 sdiv · 일곱째 칸에 x)
const dataOf = (evs, more = []) => ({ splits: [...evs.map((e) => [e.t, e.date, Math.round((1 + e.x) * 1e9) / 1e9]), ...more.map((s) => [s.t, s.date, s.r])],
  splitsKr: { rows: evs.map((e) => [e.t, e.date, Math.round((1 + e.x) * 1e9) / 1e9, 'sdiv', '20161201000001', 'seed', { rule: 'sdiv', dx: e.date, x: e.x }]) } });
// app.jsx 의 길: dataSplits → dataSdivs (분할 · 주식배당) → withDataSplits · withDataSdivs
const appView = (store, data, today) => {
  const sd = L.dataSdivs(data);
  return L.withDataSdivs(L.withDataSplits(store, sd.splits, today), sd.sdivs, today);
};
"""


def run(body, data=None):
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-sdivwhole-")
        entry = os.path.join(tmp, "entry.js")
        with open(entry, "w", encoding="utf-8") as f:
            for name, mod in MODS:
                f.write(f"export * as {name} from {json.dumps(os.path.join(ROOT, 'src', 'v2', mod))};\n")
        r = subprocess.run([ESBUILD, entry, "--bundle", "--format=esm", "--platform=node", f"--outfile={tmp}/m.mjs", "--log-level=error", "--loader:.js=jsx",
                            "--charset=utf8", "--external:react", "--external:react-dom"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        _B["p"] = tmp
    names = ", ".join(n for n, _ in MODS)
    code = (f"import {{ {names} }} from './m.mjs';\nconsole.warn = () => {{}}; console.info = () => {{}};\n" + HELP
            + f"const CEL = {json.dumps(CEL)}, CEL_X = {json.dumps(CEL_X)}, SRB = {json.dumps(SRB)}, SRB_X = {json.dumps(SRB_X)}, HLB = {json.dumps(HLB)},"
            f" HLB_X = {json.dumps(HLB_X)}, TODAY = {json.dumps(TODAY)};\nconst data = {json.dumps(data, ensure_ascii=False)};\nlet out;\n"
            + body + "\nprocess.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=_B["p"], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in _B:                       # pop: a later file that imports this one (test_kr_bonus_whole) builds the bundle again
        shutil.rmtree(_B.pop("p"), ignore_errors=True)


def fill(date, x):
    return LINE.replace("{date}", date).replace("{x}", x)


def test_the_fixture_ratios_are_the_seeds():
    """이 파일의 셀트리온 · 서린바이오 · HLB 의 x 와 날짜가 시드 (data/kr_sdiv_seed.csv) 와 같아요 (공시의 x)."""
    with open(os.path.join(ROOT, "data", "kr_sdiv_seed.csv"), encoding="utf-8") as f:
        lines = [ln.rstrip("\n").split(",") for ln in f if ln.strip() and not ln.startswith("#")]
    head, body = lines[0], lines[1:]
    by = {}
    for ln in body:
        by.setdefault(ln[head.index("code")], []).append((ln[head.index("date")], float(ln[head.index("x")])))
    for t, xs in ((CEL, CEL_X), (SRB, SRB_X), (HLB, HLB_X)):
        assert sorted(by[t]) == xs, t


def test_celltrion_like_yearly_sdivs_count_whole_shares_event_by_event():
    """2016-03 에 산 셀트리온 100주 (주당 10만원): 해마다 floor(가진 주식 × x) → 105 · 107 · 109 · 114 · 116 · 118 · 122 · 128 (증권사와 같아요 · 정확한 배율로는
    130.3173). 넣은 돈 1,000만원 그대로 · 평균 단가 78,125원 (= 1,000만원 ÷ 128) · 받은 주식은 돈이 들지 않은 묶음. data.json 의 줄 (배율이 9자리로 줄어든 것) 로
    받아도 같아요 (영수증의 x 로 세요)."""
    got = run("""
      const d = view(deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)]), ev(CEL, CEL_X));
      const adds = Sd.sdivAdds(d, CEL, HH);
      const Lg = L.ledger(d, CEL);
      const st = appView({ v: 2, decks: [deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)])] }, dataOf(ev(CEL, CEL_X)), TODAY);
      out = { q: q(d, CEL), qty: H.heldQty(d).get(CEL), held: adds.map((a) => a.held), n: adds.map((a) => a.n), avg: Lg.avgOwn, won: Lg.putIn.won,
              lots: Lg.lots.map((l) => [l.kind, l.u / UNIT, l.own, l.won]), app: q(st.decks[0], CEL), appSplits: H.splitsOf(st.decks[0]).get(CEL) || [],
              ev: H.unitEvents(d, CEL).map((e) => [e.kind, e.date, e.u / UNIT]) };
    """)
    assert got["q"] == got["qty"] == 128 == got["app"]
    assert got["held"] == [100, 105, 107, 109, 114, 116, 118, 122] and got["n"] == [5, 2, 2, 5, 2, 2, 4, 6]
    assert got["won"] == 10_000_000 and got["avg"] == 10_000_000 / 128
    assert got["lots"][0] == ["buy", 100, 10_000_000, 10_000_000] and all(k == "sdiv" and o == 0 and w == 0 for k, _, o, w in got["lots"][1:])
    assert sum(u for _, u, _, _ in got["lots"]) == 128 and got["appSplits"] == []                 # 분할로 읽지 않아요
    assert [e for e in got["ev"] if e[0] == 3] == [[3, d, n] for (d, _), n in zip(CEL_X, [5, 2, 2, 5, 2, 2, 4, 6])]


def test_a_holding_whose_part_is_under_one_share_every_year_keeps_its_count_and_gets_each_line():
    """서린바이오 10주: 해마다 10 × x 가 1주가 안 돼요 (0.50 · 0.62 · …) → 10주 그대로 · 평균 단가 그대로 · 기록 시트의 줄은 사건마다 열 줄 (왜 주식 수가 그대로인지
    말해요). HLB 10주 (2022-12-28 · 0.0429778 → 0.43주) → 10주 · 줄 하나. HLB 24주 → 1.03주 → 25주."""
    got = run("""
      const s = view(deckOf(SRB, [buy(SRB, '2016-03-02', 10, 10000)]), ev(SRB, SRB_X));
      const h = view(deckOf(HLB, [buy(HLB, '2022-06-02', 10, 50000)]), ev(HLB, HLB_X));
      const h24 = view(deckOf(HLB, [buy(HLB, '2022-06-02', 24, 50000)]), ev(HLB, HLB_X));
      out = { s: q(s, SRB), sAvg: L.ledger(s, SRB).avgOwn, sLines: L.sdivsFor(s, SRB).map((e) => [e.date, e.n, S.sdivLine(e, TODAY)]),
              h: q(h, HLB), hLines: L.sdivsFor(h, HLB).map((e) => S.sdivLine(e, TODAY)), h24: q(h24, HLB), ev: H.unitEvents(s, SRB).length };
    """)
    assert got["s"] == 10 and got["sAvg"] == 10000 and got["ev"] == 1                              # 0주를 더하는 사건은 없어요
    assert [d for d, _, _ in got["sLines"]] == [d for d, _ in SRB_X] and all(n == 0 for _, n, _ in got["sLines"])
    assert got["sLines"][0][2] == fill("2016년 12월 28일", "0.0502744") and got["sLines"][-1][2] == fill("2025년 12월 29일", "0.0231835")
    assert got["h"] == 10 and got["hLines"] == [fill("2022년 12월 28일", "0.0429778")] and got["h24"] == 25


def test_the_whole_account_counts_not_each_lot():
    """같은 포트폴리오에서 배당락 전에 10주 + 10주 → floor(20 × 0.05) = 1 → 21주 (묶음마다 내림하면 0 + 0). 가져온 종목 (가진 종목 넣기) 줄도 함께 세요.
    100 × 0.05 처럼 딱 떨어지는 곱은 정확히 (부동소수로 4.9999… 가 되어 4 로 내려가지 않게)."""
    got = run("""
      const a = view(deckOf(CEL, [buy(CEL, '2016-03-02', 10, 100000, 'pa'), buy(CEL, '2016-06-02', 10, 90000, 'pb')]), ev(CEL, [CEL_X[0]]));
      const imp = view({ ...deckOf(CEL, [buy(CEL, '2016-06-02', 10, 90000, 'pb')]), kind: 'imported', settings: { points: {} },
        imported: [{ t: CEL, qty: 10, avg: 80000, ccy: 'KRW', date: '2016-02-01' }] }, ev(CEL, [CEL_X[0]]));
      const exact = [[100, 0.05], [300, 0.07], [1000, 0.0429778], [7, 0.3], [3, 0.0644504], [1e6, 0.0231835]].map(([n, x]) =>
        q(view(deckOf('000100', [buy('000100', '2020-01-02', n, 1000)]), [{ t: '000100', date: '2020-12-28', x }]), '000100'));
      out = { a: q(a, CEL), imp: q(imp, CEL), exact };
    """)
    assert got["a"] == 21 and got["imp"] == 21
    assert got["exact"] == [105, 321, 1042, 9, 3, 1_023_183]


def test_a_purchase_on_or_after_the_exdate_gets_nothing_and_no_line():
    """배당락 날 (D) 에 산 것 · D 와 새 주식 상장 사이에 산 것은 받지 않아요 (그 날 전에 가진 주식만) · 그 종목의 줄도 없어요 · 가게에 저장하지도 않아요
    (sdiv.sdivsToStore: D 전에 놓인 기록이 있을 때만). D 전날 산 것은 받아요."""
    got = run("""
      const one = (date) => view(deckOf(CEL, [buy(CEL, date, 100, 180000)]), ev(CEL, [['2024-12-27', 0.05]]));
      out = ['2024-12-26', '2024-12-27', '2025-02-10'].map((d) => [q(one(d), CEL), L.sdivsFor(one(d), CEL).length,
        (Sd.sdivsToStore(one(d), CEL, H.splitDateOf) || []).length]);
    """)
    assert got == [[105, 1, 1], [100, 0, 0], [100, 0, 0]]


def test_sales_before_and_after_the_exdate():
    """배당락 전에 판 3주는 S 에서 빠져요 (97 × 0.05 = 4.85 → 4 → 101주). 그 뒤에 판 것은 새 수에서 (105주를 다 팔면 0 · 가게의 검사도 받아요: 저장한 주식배당으로
    세요 — 저장하지 않으면 '가진 것보다 많이 팔았어요'). 배당락 전에 다 판 것은 받을 것이 없어요 (팔고 빼기의 수: 그 날짜에 가진 100주). 판 돈의 수익은 이동평균: 105주 중
    21주를 12만원에 팔면 넣은 돈의 1/5 (200만원) 이 빠지고 수익 52만원 · 남은 평균 단가는 그대로 (1,000만원 ÷ 105)."""
    got = run("""
      const sd = ev(CEL, [CEL_X[0]]);
      const b = [buy(CEL, '2016-03-02', 100, 100000)];
      const before = view(deckOf(CEL, b, [sell(CEL, '2016-12-27', 3, 110000)]), sd);
      const all = deckOf(CEL, b, [sell(CEL, '2017-03-01', 105, 120000)], { sdivs: sd });
      const allNoStore = deckOf(CEL, b, [sell(CEL, '2017-03-01', 105, 120000)]);
      const onDay = deckOf(CEL, b, [sell(CEL, '2016-12-28', 105, 95000)], { sdivs: sd });       // 배당락 날 그 자리에서 다 판 것 (그날 앞에 가진 100 + 받은 5)
      const part = view(deckOf(CEL, b, [sell(CEL, '2017-03-01', 21, 120000)]), sd);
      const Lp = L.ledger(part, CEL);
      const held = view(deckOf(CEL, b), sd);
      out = { before: q(before, CEL), all: q(all, CEL), store: St.deckProblem(all, TODAY), noStore: St.deckProblem(allNoStore, TODAY),
              onDay: [q(onDay, CEL), St.deckProblem(onDay, TODAY), H.unitEvents(onDay, CEL).map((e) => e.kind)],
              sellAll: H.sellAllUnits(held, CEL, '2017-03-01') / UNIT, sellAllBefore: H.sellAllUnits(held, CEL, '2016-12-01') / UNIT,
              part: q(part, CEL), gain: Lp.sales[0].gain, removed: Lp.sales[0].removedWon, avg: Lp.avgOwn,
              ok: Rc.checkSale(held, CEL, { qty: '105', price: '120000', date: '2017-03-01' }, { price: 180000 }, { today: TODAY }).ok,
              over: Rc.checkSale(held, CEL, { qty: '106', price: '120000', date: '2017-03-01' }, { price: 180000 }, { today: TODAY }).why };
    """)
    assert got["before"] == 101 and got["all"] == 0 and got["store"] is None
    assert got["onDay"] == [0, None, [1, 3, 2]]                                               # 그날의 주식배당이 먼저 (그날 앞에 가진 것만 세요)
    assert got["noStore"] and "sold more than held" in got["noStore"]["why"]
    assert got["sellAll"] == 105 and got["sellAllBefore"] == 100
    assert got["part"] == 84 and abs(got["removed"] - 2_000_000) < 1e-6 and abs(got["gain"] - 520_000) < 1e-6
    assert abs(got["avg"] - 10_000_000 / 105) < 1e-6
    assert got["ok"] is True and got["over"] == "tooMany"


def test_two_portfolios_count_separately():
    """두 포트폴리오에 30주씩: 포트폴리오마다 floor(30 × 0.05) = 1 → 31주 · 31주 (합쳐 세지 않아요: 63 이 아니라 62). 앱의 길 (data.json 의 줄) 로."""
    got = run("""
      const a = deckOf(CEL, [buy(CEL, '2016-03-02', 30, 100000)], [], { id: 'da', name: 'a' });
      const b = deckOf(CEL, [buy(CEL, '2016-05-02', 30, 100000)], [], { id: 'db', name: 'b' });
      const st = appView({ v: 2, decks: [a, b] }, dataOf(ev(CEL, [CEL_X[0]])), TODAY);
      out = st.decks.map((d) => q(d, CEL));
    """)
    assert got == [31, 31]


def test_undo_and_redo_never_count_twice():
    """기록을 넣으면 그 기록이 앞에 놓인 주식배당이 함께 저장돼요 (records.withRecord · sdiv.sdivsToStore). 지우고 (withoutRecord) 다시 넣어도 128 · 저장한 것은
    두 번 더해지지 않아요. 'out' 줄 (data.json 이 줄을 거둔 날): 기록이 허락하면 저장한 것을 빼고 (주식 수가 바뀐 것을 알려요), 받은 주식을 판 기록이 있으면 남겨요.
    줄이 다시 오면 다시 저장해요."""
    got = run("""
      const data0 = dataOf(ev(CEL, CEL_X));
      const base = { v: 2, decks: [deckOf(CEL, [])] };
      const rec = buy(CEL, '2016-03-02', 100, 100000, 'p1sdivwhole');
      const v0 = appView(base, data0, TODAY);
      const s1 = Rc.withRecord(v0, 'd1', 'purchases', rec, TODAY);
      const d1 = s1.decks[0];
      const q1 = q(appView({ v: 2, decks: [d1] }, data0, TODAY).decks[0], CEL), stored1 = (d1.sdivs || []).length, sym1 = JSON.parse(JSON.stringify(d1)).sdivs.length;
      const it = Rc.recordsOf(d1, CEL).find((x) => x.kind === 'buy');
      const s2 = Rc.withoutRecord(appView(s1, data0, TODAY), 'd1', it, TODAY);
      const q2 = q(appView(s2.data, data0, TODAY).decks[0], CEL);
      const s3 = Rc.withRecord(appView(s2.data, data0, TODAY), 'd1', 'purchases', rec, TODAY);
      const d3 = s3.decks[0];
      const q3 = q(appView({ v: 2, decks: [d3] }, data0, TODAY).decks[0], CEL), q3s = q(d3, CEL);
      // 'out' 줄: 2024-12-27 의 줄을 거둬요 (data.json 에서 빠지고 splitsInfo.fixed 에 [code, date, null, src])
      const dataOut = { ...dataOf(ev(CEL, CEL_X.slice(0, 7))), splitsInfo: { fixed: [[CEL, '2024-12-27', null, 'test']] } };
      const outs = L.outSplits(dataOut);
      const d3s = JSON.parse(JSON.stringify(d3));                                  // 저장된 그대로 (화면의 사본 없이)
      const o1 = L.withoutOutSdivs({ v: 2, decks: [d3s] }, outs, TODAY);
      const sold = { ...d3s, sales: [sell(CEL, '2025-03-04', 128, 150000)] };
      const o2 = L.withoutOutSdivs({ v: 2, decks: [sold] }, outs, TODAY);
      const back = L.withStoredSdivsChecked(appView(o1.data, data0, TODAY), TODAY);
      out = { q1, stored1, sym1, q2, ok2: s2.ok, q3, q3s, stored3: d3.sdivs.length,
              o1: o1.removed.map((x) => [x.date, x.held.before / UNIT, x.held.after / UNIT]), o1q: q(appView(o1.data, dataOut, TODAY).decks[0], CEL), o1n: o1.data.decks[0].sdivs.length,
              o2kept: o2.kept.map((x) => x.date), o2removed: o2.removed.length,
              back: back.added.map((x) => x.date), backQ: q(back.data.decks[0], CEL), backN: back.data.decks[0].sdivs.length };
    """)
    assert got["q1"] == 128 and got["stored1"] == 8 and got["sym1"] == 8                       # 저장되는 글 (JSON) 에 여덟 개
    assert got["ok2"] is True and got["q2"] == 0
    assert got["q3"] == got["q3s"] == 128 and got["stored3"] == 8                               # 다시 넣어도 여덟 개 그대로 (두 번 저장하지 않아요)
    assert got["o1"] == [["2024-12-27", 128, 122]] and got["o1q"] == 122 and got["o1n"] == 7
    assert got["o2kept"] == ["2024-12-27"] and got["o2removed"] == 0                              # 128주를 판 기록이 그 6주를 써요: 남겨요
    assert got["back"] == ["2024-12-27"] and got["backQ"] == 128 and got["backN"] == 8


def test_a_portfolio_saved_before_the_rows_counts_each_once():
    """주식배당 줄이 실리기 전에 저장한 포트폴리오 (기록만 · sdivs 없음): data.json 의 줄로 128 · 앱이 저장하면 (withStoredSdivsChecked) 여덟 개 · 그 뒤에도 128
    (저장한 것과 data.json 의 것은 같은 사건 · sameSdiv) · 다시 해도 더 저장하지 않아요. data.json 이 줄을 더 싣지 않아도 저장한 것으로 128 (그리고 그렇다고 말해요).
    옛 탭 (#256 의 코드) 이 같은 사건을 분할 (r = 1 + x) 로 저장했어도 분할로 읽지 않아요: 128 (130.3173 도 · 더한 것도 아님) · 기록 시트의 분할 줄도 없어요 ·
    다시 분할로 저장하지도 않아요."""
    got = run("""
      const data0 = dataOf(ev(CEL, CEL_X));
      const saved = { v: 2, decks: [deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)])] };
      const v1 = appView(saved, data0, TODAY);
      const s1 = L.withStoredSdivsChecked(v1, TODAY);
      const v2 = appView(s1.data, data0, TODAY);
      const s2 = L.withStoredSdivsChecked(v2, TODAY);
      const gone = { v: 2, decks: [s1.data.decks[0]] };
      const old = deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)], [], { splits: CEL_X.map(([date, x]) => ({ t: CEL, date, r: Math.round((1 + x) * 1e9) / 1e9 })) });
      const vo = appView({ v: 2, decks: [old] }, data0, TODAY).decks[0];
      const sd = L.dataSdivs(data0);
      const vs = L.withDataSplits({ v: 2, decks: [old] }, L.dataSplits(data0).list, TODAY).decks[0];   // 분할 목록 그대로 (dataSdivs 를 거치지 않은 길) 이어도
      // 분할을 저장한 적 없는 포트폴리오에 분할 목록 그대로 (주식배당 행이 분할로) 와도: 128 · 그 행을 분할로 저장하지 않아요 (lots.splitsToStore)
      const vf = { ...L.withDataSplits({ v: 2, decks: [deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)])] }, L.dataSplits(data0).list, TODAY).decks[0],
                   [Sd.VIEW_SDIVS]: sd.sdivs };
      out = { before: q(v1.decks[0], CEL), added: s1.added.length, stored: s1.data.decks[0].sdivs, after: q(v2.decks[0], CEL), again: s2.added.length,
              gone: q(gone.decks[0], CEL), notIn: L.storedSdivsNotInData(gone, []).length, inData: L.storedSdivsNotInData(gone, sd.sdivs).length,
              old: q(vo, CEL), oldStored: q(old, CEL), oldSplitLines: L.splitsFor(vo, CEL).length, oldToStore: L.splitsToStore(vo, CEL),
              oldSdivLines: L.sdivsFor(vo, CEL).length, vs: q({ ...vs, [Sd.VIEW_SDIVS]: sd.sdivs }, CEL), store: St.deckProblem(s1.data.decks[0], TODAY),
              vf: q(vf, CEL), vfSplits: (vf[H.VIEW_SPLITS] || []).length, vfToStore: L.splitsToStore(vf, CEL), vfLines: L.splitsFor(vf, CEL).length };
    """)
    assert got["before"] == 128 and got["added"] == 8 and got["after"] == 128 and got["again"] == 0
    assert got["stored"] == [{"t": CEL, "date": d, "x": x} for d, x in CEL_X] and got["store"] is None
    assert got["gone"] == 128 and got["notIn"] == 8 and got["inData"] == 0
    # 옛 탭의 분할 저장본만으로 (data.json 없이) 는 main 처럼 분할로 읽어요 (주식배당을 모르니까): 130.3173 — 앱의 길에서는 128
    assert got["oldStored"] == 130.3173 and got["old"] == 128 and got["vs"] == 128
    assert got["oldSplitLines"] == 0 and got["oldToStore"] is None and got["oldSdivLines"] == 8
    assert got["vf"] == 128 and got["vfSplits"] == 8 and got["vfToStore"] is None and got["vfLines"] == 0


def test_a_split_and_sdivs_together():
    """2016 에 산 100주: 2016-12-28 주식배당 0.05 (+5 → 105) · 2020-01-02 2:1 분할 (→ 210) · 2021-12-29 주식배당 0.02: 그날 기준 210 × 0.02 = 4.2 → 4 → 214.
    분할이 주식배당 앞이면 그 주식배당은 분할 뒤의 기준으로 세요 · 뒤면 받은 주식도 분할돼요. 같은 날의 분할 행과 주식배당 행 (아이윈 같은) 은 파이프라인이 싣지 않아요."""
    got = run("""
      const sp = [{ t: CEL, date: '2020-01-02', r: 2 }];
      const d = { ...deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)]), [H.VIEW_SPLITS]: sp,
                  [Sd.VIEW_SDIVS]: [{ t: CEL, date: '2016-12-28', x: 0.05 }, { t: CEL, date: '2021-12-29', x: 0.02 }] };
      const adds = Sd.sdivAdds(d, CEL, HH);
      out = { q: q(d, CEL), adds: adds.map((a) => [a.held, a.n, a.u / UNIT]), avg: L.ledger(d, CEL).avgOwn };
    """)
    assert got["q"] == 214 and got["adds"] == [[100, 5, 10], [210, 4, 4]] and got["avg"] == 10_000_000 / 214


def test_record_sheet_lines_only_where_true():
    """기록 시트 (records.jsx: lots.splitsFor 의 분할 줄 + lots.sdivsFor 의 주식배당 줄, 날짜 순): 주식배당 줄은 그 날 전에 주식이 있던 곳에만 — 포트폴리오의 기록,
    또는 빼낸 종목 (history) 은 뺀 날까지. 2019-06-01 에 뺀 100주 (2016 에 산 것) 와 2023 에 다시 산 50주 → 2016 · 2017 · 2018 (뺀 것) 과 2024 (다시 산 것) 의 줄,
    2019 · 2020 · 2021 · 2022 는 없어요 (그때 이 포트폴리오에 주식이 없었어요). 같은 날 · 다른 배율의 진짜 분할 줄은 분할 줄 그대로."""
    got = run("""
      const d = { ...deckOf(CEL, [buy(CEL, '2023-03-02', 50, 160000)]),
        history: [{ t: CEL, nk: '셀트리온', out: '2019-06-01', purchases: [buy(CEL, '2016-03-02', 100, 100000)] }],
        [Sd.VIEW_SDIVS]: ev(CEL, CEL_X), [H.VIEW_SPLITS]: [{ t: CEL, date: '2017-12-27', r: 2 }] };
      const lines = L.sdivsFor(d, CEL);
      out = { dates: lines.map((e) => [e.date, e.n]), splits: L.splitsFor(d, CEL).map((s) => s.date), q: q(d, CEL),
              text: S.sdivLine(lines[0], TODAY), thisYear: S.sdivLine({ date: '2026-03-27', x: 0.025 }, TODAY),
              split: S.splitLine({ date: '2017-12-27', r: 2 }, CEL, [], TODAY) };
    """)
    assert got["dates"] == [["2016-12-28", None], ["2017-12-27", None], ["2018-12-27", None], ["2024-12-27", 2]]
    assert got["splits"] == ["2017-12-27"] and got["q"] == 52
    assert got["text"] == fill("2016년 12월 28일", "0.05") and got["thisYear"] == fill("3월 27일", "0.025")
    assert got["split"].startswith("2017년 12월 27일에 주식 1주가 2주로")


def test_the_store_checks_its_sdivs():
    """가게의 검사 (store.js): sdivs 는 [{ t, date, x }] · 0 < x ≤ 1 · 오늘 뒤 아님 · 같은 종목 · 날짜 한 번 · 다른 칸 없음. 버전 1 가게에 있어도 받아요 (sdivs 를 모르는
    main 이 버전 1 로 쓴 가게). 탭 합치기 (mergeTabs) 는 두 사본의 것을 한 번씩."""
    got = run("""
      const d = (sdivs) => ({ ...deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)]), sdivs });
      const ok = { t: CEL, date: '2016-12-28', x: 0.05 };
      const bad = [[{ ...ok, x: 0 }], [{ ...ok, x: 1.5 }], [{ ...ok, date: '2026-12-16' }], [{ ...ok, r: 1.05 }], [ok, { ...ok }], [{ ...ok, t: '' }], 'x'];
      const { sales: _s, ...v1deck } = d([ok]);                                   // 버전 1 의 포트폴리오: 판 기록 칸이 없어요
      const v1 = St.checkStore({ v: 1, decks: [v1deck] }, TODAY);
      const a = { v: 2, decks: [d([ok])] }, b = { v: 2, decks: [{ ...d([ok, { t: CEL, date: '2017-12-27', x: 0.02 }]), purchases: [buy(CEL, '2016-03-02', 100, 100000)] }] };
      const m = St.mergeTabs(b, a, TODAY);
      out = { good: St.deckProblem(d([ok]), TODAY), bad: bad.map((x) => (St.deckProblem(d(x), TODAY) || {}).part), v1: [v1.readable, v1.problems.length],
              parts: St.V2_DECK_PARTS.includes('sdivs'), ver: St.versionFor({ v: 1, decks: [v1deck] }),
              merged: m && m.decks[0].sdivs.map((s) => s.date) };
    """)
    assert got["good"] is None and got["bad"] == ["sdivs"] * 7
    assert got["v1"] == [True, 0] and got["parts"] is True and got["ver"] == 2
    assert got["merged"] == ["2016-12-28", "2017-12-27"]


def test_returns_kospi_and_the_days_change():
    """내 수익: 128주 × 8만원 − 1,000만원 (넣은 돈 그대로) = 24만원 · 수익률 2.4%. 코스피 비교 (같은 돈): 받은 주식은 돈도 코스피 몫도 더하지 않고, 그 뒤의 판매는
    105주 중 21주 = 1/5 의 코스피 몫을 팔아요. 오늘의 변화 (dayshare): 받은 주식은 가진 주식으로 (어제 종가 기준)."""
    got = run("""
      const d = view(deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)]), ev(CEL, CEL_X));
      const r = L.returnsOf(d, { pxOf: () => 80000, fx: 1300 });
      const part = view(deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)], [sell(CEL, '2017-03-01', 21, 120000)]), ev(CEL, [CEL_X[0]]));
      const rows = [['2016-03-01', 2000], ['2017-02-28', 2100], ['2026-12-14', 2500]];
      const closeBefore = (rs, day) => { let o = null; for (const x of rs) if (x[0] < day) o = x; return o; };
      const k = L.kospiMirror(L.recordSets(part).map((s) => ({ ...s })), rows, rows[2], () => 84 * 80000, closeBefore);
      const ds = Ds.dayShare(L.ledger(d, CEL), 80000, 1.5, '2026-12-14');
      // 가격 날짜가 배당락 날이면: 그날 받은 주식도 어제 (기준가로 낮춘 종가) 부터 가진 주식 (돈이 없는 묶음이라 '그날 산 것' 이 아니에요)
      const on = view(deckOf(CEL, [buy(CEL, '2026-03-02', 100, 180000)]), [{ t: CEL, date: '2026-12-14', x: 0.05 }]);
      const dsOn = Ds.dayShare(L.ledger(on, CEL), 170000, -3, '2026-12-14');
      out = { held: r.held, cost: r.cost, n: r.n, k: [k.ok, k.putIn, k.kospi, k.mine], ds, dsOn };
    """)
    assert got["held"] == 128 * 80000 - 10_000_000 and got["cost"] == 10_000_000 and got["n"] == 1
    units = 10_000_000 / 2000
    kospi = (units * 0.8 * 2500 + units * 0.2 * 2100) / 10_000_000 - 1
    mine = (84 * 80000 + 21 * 120000) / 10_000_000 - 1
    assert got["k"][0] is True and got["k"][1] == 10_000_000 and abs(got["k"][2] - kospi) < 1e-12 and abs(got["k"][3] - mine) < 1e-12
    assert got["ds"]["held"] == 1 and got["ds"]["on"] == 0 and got["ds"]["after"] == 0
    assert got["dsOn"]["held"] == 1 and got["dsOn"]["on"] == 0


def test_held_over_an_unconfirmed_split_counts_sdiv_shares():
    """spheld.heldOver (공시로 확인하지 못한 분할 날을 넘겨 가졌는지): 산 100주를 다 팔아도 주식배당으로 받은 5주가 남았으면 가진 거예요."""
    got = run("""
      const d = view(deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)], [sell(CEL, '2017-03-01', 100, 120000)]), ev(CEL, [CEL_X[0]]));
      out = { q: q(d, CEL), over: Sp.heldOver(d, CEL, '2018-01-02'), before: Sp.heldOver(d, CEL, '2016-06-01') };
    """)
    assert got == {"q": 5, "over": True, "before": True}


def test_a_merge_after_an_sdiv_leaves_a_part_the_store_lets_you_sell():
    """주식배당 뒤의 주식병합이 1주가 안 되는 몫을 남기면 (105주 → 1:10 병합 → 10.5주), 그 몫 0.5주를 팔 수 있어요 — 화면 (held.fracHeld · records.fracSaleOk) 과
    가게의 검사 (store.js 의 같은 셈) 가 같은 답 (받은 주식까지 세어서). 주식배당이 없으면 10주라 몫이 없어요."""
    got = run("""
      const sp = [{ t: CEL, date: '2020-01-02', r: 0.1 }];
      const base = { ...deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)]), splits: sp };
      const withSd = { ...base, sdivs: ev(CEL, [CEL_X[0]]) };
      const sale = sell(CEL, '2020-02-03', 0.5, 900000, 'shalfsdiv');
      out = { q: q(withSd, CEL), frac: Rc.fracSaleOk(withSd, CEL, '2020-02-03'), store: St.deckProblem({ ...withSd, sales: [sale] }, TODAY),
              left: q({ ...withSd, sales: [sale] }, CEL), none: Rc.fracSaleOk(base, CEL, '2020-02-03'),
              noneStore: (St.deckProblem({ ...base, sales: [sale] }, TODAY) || {}).part };
    """)
    assert got["q"] == 10.5 and got["frac"] is True and got["store"] is None and got["left"] == 10
    assert got["none"] is False and got["noneStore"] == "sales"


def test_a_row_dated_after_today_counts_from_its_day():
    """data.json 의 주식배당 줄이 오늘보다 뒤 날짜면 (배당락 전) 그 날까지는 세지 않아요 (lots.withDataSdivs 의 today, 분할의 withDataSplits 처럼) · 그 날부터 105."""
    got = run("""
      const d0 = dataOf(ev(CEL, [['2026-12-29', 0.05]]));
      const st = { v: 2, decks: [deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)])] };
      const at = (today) => { const v = appView(st, d0, today).decks[0]; return [q(v, CEL), L.sdivsFor(v, CEL).length]; };
      out = [at(TODAY), at('2026-12-29')];
    """)
    assert got == [[100, 0], [105, 1]]


# ── #256 리뷰 (1차) 가 찾은, 시험이 없던 곳 (N1 · N2 · N4 · S3) ─────────────────────────────────────────────────────────────────

def test_stored_sdivs_out_of_order_still_count_oldest_first():
    """#256 리뷰 N1: 포트폴리오가 저장한 sdivs 는 날짜 순서가 아닐 수 있어요 (2020~2024 의 것을 먼저 저장하고, 나중에 2016 에 산 기록을 더하면 2016~2019 의 것이
    뒤에 붙어요). 그래도 오래된 것부터 세요 (sdiv.js sdivList 의 정렬): 128 · 사건마다 5 · 2 · 2 · 5 · 2 · 2 · 4 · 6."""
    got = run("""
      const stored = [...ev(CEL, CEL_X.slice(3)), ...ev(CEL, CEL_X.slice(0, 3))];
      const d = { ...deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)]), sdivs: stored };
      out = { order: stored.map((s) => s.date), q: q(d, CEL), n: Sd.sdivAdds(d, CEL, HH).map((a) => [a.date, a.n]),
              list: Sd.sdivList(d).map((s) => s.date), store: St.deckProblem(d, TODAY) };
    """)
    assert got["order"][0] == "2019-12-27" and got["list"] == [d for d, _ in CEL_X]
    assert got["q"] == 128 and got["n"] == [[d, n] for (d, _), n in zip(CEL_X, [5, 2, 2, 5, 2, 2, 4, 6])] and got["store"] is None


def test_a_history_entry_before_the_exdate_stores_the_sdiv():
    """#256 리뷰 N1: 빼낸 종목 (history) 의 기록이 배당락 날 앞에 있으면 그 주식배당도 저장해요 (sdiv.js sdivsToStore 가 history 도 읽어요 · 기록 시트의 줄이
    그 기록에 기대요). 포트폴리오의 기록이 모두 그 뒤면 history 없이는 저장할 것이 없어요."""
    got = run("""
      const base = { ...deckOf(CEL, [buy(CEL, '2023-03-02', 50, 160000)]), [Sd.VIEW_SDIVS]: ev(CEL, [['2016-12-28', 0.05], ['2024-12-27', 0.05]]) };
      const withH = { ...base, history: [{ t: CEL, nk: '셀트리온', out: '2019-06-01', purchases: [buy(CEL, '2016-03-02', 100, 100000)] }] };
      const st = L.withStoredSdivsChecked({ v: 2, decks: [withH] }, TODAY);
      out = { h: Sd.sdivsToStore(withH, CEL, H.splitDateOf), none: Sd.sdivsToStore({ ...base, sdivs: [{ t: CEL, date: '2024-12-27', x: 0.05 }] }, CEL, H.splitDateOf),
              added: st.added.map((x) => x.date) };
    """)
    assert got["h"] == [{"t": CEL, "date": "2016-12-28", "x": 0.05}, {"t": CEL, "date": "2024-12-27", "x": 0.05}]
    assert got["none"] is None and got["added"] == ["2016-12-28", "2024-12-27"]


def test_eleven_decimals_of_x_count_exactly():
    """#256 리뷰 N1: 명문제약 017180 2016-12-28 의 x 는 0.03552017938 (소수 11자리 · data.json 의 배율은 9자리로 줄어 1.035520179). 80,405주 × x = 2,856.0000230489
    → 2,856주 (x 를 소수 9자리로 끊으면 2,855). 공시의 x 그대로 세요 (sdiv.js X_SCALE = 1e12)."""
    got = run("""
      const T = '017180', X = 0.03552017938;
      const d = view(deckOf(T, [buy(T, '2016-03-02', 80405, 5000)]), [{ t: T, date: '2016-12-28', x: X }]);
      const st = appView({ v: 2, decks: [deckOf(T, [buy(T, '2016-03-02', 80405, 5000)])] }, dataOf([{ t: T, date: '2016-12-28', x: X }]), TODAY);
      out = { q: q(d, T), app: q(st.decks[0], T), r: dataOf([{ t: T, date: '2016-12-28', x: X }]).splits[0][2], x: L.dataSdivs(dataOf([{ t: T, date: '2016-12-28', x: X }])).sdivs[0].x };
    """)
    assert got["r"] == 1.035520179 and got["x"] == 0.03552017938
    assert got["q"] == got["app"] == 80405 + 2856


def test_a_split_row_near_an_sdiv_stored_or_from_data():
    """#256 리뷰 N1 · N2: 같은 주식배당 (배율 1 + x) 을 옛 탭이 분할로 저장했고 그 날짜가 며칠 다르면 (파이프라인이 날짜를 고친 뒤) 그것도 분할로 읽지 않아요
    (저장한 분할: SAME_DAYS = 10일 안). data.json 의 줄은 영수증으로 나뉘어요 (lots.dataSdivs) — 주식배당 영수증이 없는 진짜 분할 · 무상증자 줄은 주식배당 며칠
    뒤라도 (같은 배율이어도) 그대로 적용하고 저장해요 (그 날 그대로일 때만 같은 사건)."""
    got = run("""
      const sd = [{ t: CEL, date: '2016-12-28', x: 0.05 }];
      const buy100 = [buy(CEL, '2016-03-02', 100, 100000)];
      const stored = { ...deckOf(CEL, buy100, [], { splits: [{ t: CEL, date: '2016-12-30', r: 1.05 }] }), [Sd.VIEW_SDIVS]: sd };
      const dd = dataOf(sd, [{ t: CEL, date: '2017-01-03', r: 1.05 }]);
      const v = appView({ v: 2, decks: [deckOf(CEL, buy100)] }, dd, TODAY).decks[0];
      const same = { ...deckOf(CEL, buy100), [Sd.VIEW_SDIVS]: sd, [H.VIEW_SPLITS]: [{ t: CEL, date: '2016-12-28', r: 1.05 }] };
      out = { stored: q(stored, CEL), storedLines: L.splitsFor(stored, CEL).length, data: q(v, CEL), split: (H.splitsOf(v).get(CEL) || []).map((s) => s.date),
              toStore: L.splitsToStore(v, CEL), same: q(same, CEL), sameToStore: L.splitsToStore(same, CEL),
              kinds: [L.dataSdivs(dd).sdivs.length, L.dataSdivs(dd).splits.length] };
    """)
    assert got["stored"] == 105 and got["storedLines"] == 0                                        # 옛 탭이 저장한 같은 사건: 한 번만 (110.25 아님)
    assert got["kinds"] == [1, 1] and got["split"] == ["2017-01-03"] and got["data"] == 110.25        # 105 × 1.05 (진짜 분할)
    assert got["toStore"] == [{"t": CEL, "date": "2017-01-03", "r": 1.05}]
    assert got["same"] == 105 and got["sameToStore"] is None                                         # 같은 날 · 같은 배율의 data 줄: 같은 사건


def test_a_line_per_sdiv_date_even_with_a_history_entry():
    """#256 리뷰 N1: 기록 시트의 주식배당 줄은 날짜마다 하나 (lots.sdivsFor) — 포트폴리오의 기록과 빼낸 종목 (history) 이 같은 날에 주식을 가졌어도 한 줄이고,
    n 은 포트폴리오의 기록의 것 (40 × 0.05 = 2)."""
    got = run("""
      const d = { ...deckOf(CEL, [buy(CEL, '2016-03-02', 40, 100000)]),
        history: [{ t: CEL, nk: '셀트리온', out: '2017-06-01', purchases: [buy(CEL, '2016-05-02', 100, 100000)] }],
        [Sd.VIEW_SDIVS]: ev(CEL, CEL_X.slice(0, 2)) };
      out = L.sdivsFor(d, CEL).map((e) => [e.date, e.n]);
    """)
    assert got == [["2016-12-28", 2], ["2017-12-27", 0]]


def test_a_split_an_older_tab_stored_for_an_sdiv_is_said_as_such():
    """#256 리뷰 N4: 옛 탭이 주식배당 줄을 분할로 저장했으면 (data.json 의 분할 목록에 없어요) 콘솔은 '기록이 그 분할로 읽혀요' 가 아니라 주식배당이라 분할로
    적용하지 않는다고 말해요 (lots.storedNotInData 의 sdiv) — 진짜 분할은 그대로."""
    got = run("""
      const data0 = dataOf(ev(CEL, [['2016-12-28', 0.05]]));
      const sd = L.dataSdivs(data0);
      const d = deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)], [], { splits: [{ t: CEL, date: '2016-12-28', r: 1.05 }, { t: CEL, date: '2020-01-02', r: 2 }] });
      const own = { ...d, id: 'd2', sdivs: [{ t: CEL, date: '2016-12-28', x: 0.05 }] };
      out = { a: L.storedNotInData({ v: 2, decks: [d] }, sd.splits, sd.sdivs), b: L.storedNotInData({ v: 2, decks: [own] }, sd.splits, []),
              c: L.storedNotInData({ v: 2, decks: [d] }, sd.splits) };
    """)
    assert [(x["date"], x.get("sdiv", False)) for x in got["a"]] == [("2016-12-28", True), ("2020-01-02", False)]
    assert [(x["date"], x.get("sdiv", False)) for x in got["b"]] == [("2016-12-28", True), ("2020-01-02", False)]   # 포트폴리오가 저장한 sdivs 로도
    assert [(x["date"], x.get("sdiv", False)) for x in got["c"]] == [("2016-12-28", False), ("2020-01-02", False)]
    assert all("sdiv" not in x for x in got["c"]) and "sdiv" not in got["a"][1]                  # 주식배당이 아니면 main 의 모양 그대로 ({ id, t, date, r })


def test_a_blank_price_before_an_sdiv_needs_a_price():
    """#256 리뷰 S3 (스위치가 꺼져 있는 동안은 data.json 에 주식배당 줄이 없어 잠자요): 값을 비운 샀어요 · 팔았어요 는 오늘의 종가로 채워요 — 그 날짜와 오늘 사이에
    주식배당이 있으면 (저장한 것 · data.json 의 것) 그 종가는 다른 1주 기준이라 값을 받아야 해요 (records.closeIsDefault: noPrice). 그 뒤 날짜는 그대로 오늘 종가."""
    got = run("""
      const env = { today: TODAY, data: { fx: 1300, pxDate: '2026-12-14' }, fxHist: null };
      const s = { t: CEL, price: 226500 };
      const base = deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)]);
      const vd = view(base, ev(CEL, CEL_X)), sd = { ...base, sdivs: ev(CEL, CEL_X) };
      const pb = (d, date) => { const r = Rc.checkPurchase(d, CEL, { qty: '10', date }, s, env); return r.ok ? r.rec.price : r.why; };
      const ps = (d, date) => { const r = Rc.checkSale(d, CEL, { qty: '10', date }, s, env); return r.ok ? r.rec.price : r.why; };
      out = { view: [pb(vd, '2024-06-03'), pb(vd, '2024-12-26'), pb(vd, '2024-12-27'), pb(vd, '2025-01-02'), ps(vd, '2024-06-03'), ps(vd, '2025-01-02')],
              stored: [pb(sd, '2024-06-03'), pb(sd, '2025-01-02')], none: [pb(base, '2024-06-03'), ps(base, '2024-06-03')],
              cd: [Rc.closeIsDefault(vd, CEL, '2024-12-26', TODAY), Rc.closeIsDefault(vd, CEL, '2024-12-27', TODAY), Rc.closeIsDefault(vd, '005930', '2024-06-03', TODAY)] };
    """)
    assert got["view"] == ["noPrice", "noPrice", 226500, 226500, "noPrice", 226500]
    assert got["stored"] == ["noPrice", 226500] and got["none"] == [226500, 226500]
    assert got["cd"] == [False, True, True]


def test_f4_each_portfolio_rounds_down_on_its_own_like_a_brokerage_account():
    """Jack 2026-12-16 답 F4, 그대로: "Yes. Each brokerage account rounds down on its own". 두 포트폴리오에 10주씩 (0.05): 저마다 0.5주 → 0 → 10주 · 10주 (합쳐 셌다면
    20 × 0.05 = 1주 → 21). 셀트리온 여덟 해를 50주 · 50주로: 저마다 50 → 52 → 53 → 54 → 56 → 57 → 58 → 60 → 63 (한 계좌 100주의 128 이 아니라 63 + 63 = 126)."""
    got = run("""
      const two = (n, xs) => appView({ v: 2, decks: [deckOf(CEL, [buy(CEL, '2016-03-02', n, 100000)], [], { id: 'da', name: 'a' }),
        deckOf(CEL, [buy(CEL, '2016-03-02', n, 100000)], [], { id: 'db', name: 'b' })] }, dataOf(ev(CEL, xs)), TODAY);
      const one = (n, xs) => appView({ v: 2, decks: [deckOf(CEL, [buy(CEL, '2016-03-02', n, 100000)])] }, dataOf(ev(CEL, xs)), TODAY);
      out = { ten: two(10, [CEL_X[0]]).decks.map((d) => q(d, CEL)), tenOne: q(one(20, [CEL_X[0]]).decks[0], CEL),
              cel: two(50, CEL_X).decks.map((d) => [q(d, CEL), Sd.sdivAdds(d, CEL, HH).map((a) => a.n)]), celOne: q(one(100, CEL_X).decks[0], CEL) };
    """)
    assert got["ten"] == [10, 10] and got["tenOne"] == 21
    assert got["cel"] == [[63, [2, 1, 1, 2, 1, 1, 2, 3]]] * 2 and got["celOne"] == 128


def test_f2_sdiv_since_is_true_only_for_a_record_dated_before_an_sdiv_up_to_today():
    """Jack 2026-12-16 답 F2 (그의 줄 rec.sdivPrice 「주식배당 전 날짜의 거래는 거래한 가격을 직접 적어 주세요.」 를 보이는 때 · records.sdivSince): 그 종목의 주식배당
    (저장한 것 · data.json 의 것) 이 기록의 날짜 뒤 · 오늘까지에 있을 때만. 배당락 날 · 그 뒤 · 다른 종목 · 분할만 있는 날 · 오늘 뒤의 주식배당은 아니에요 (그때 빈 가격은
    오늘 종가로 받거나, 분할이면 예전 줄 그대로)."""
    got = run("""
      const base = deckOf(CEL, [buy(CEL, '2016-03-02', 100, 100000)]);
      const vd = view(base, ev(CEL, CEL_X)), sd = { ...base, sdivs: ev(CEL, [CEL_X[7]]) };
      const sp = { ...base, [H.VIEW_SPLITS]: [{ t: CEL, date: '2025-06-02', r: 2 }] };
      const late = view(base, ev(CEL, [['2026-12-28', 0.05]]));
      const f = (d, t, date) => Rc.sdivSince(d, t, date, TODAY);
      out = [f(vd, CEL, '2024-12-26'), f(vd, CEL, '2024-12-27'), f(vd, CEL, '2025-01-02'), f(vd, CEL, '2016-03-02'), f(vd, '005930', '2016-03-02'),
             f(sd, CEL, '2024-06-03'), f(sd, CEL, '2024-12-27'), f(sp, CEL, '2025-05-02'), Rc.closeIsDefault(sp, CEL, '2025-05-02', TODAY),
             f(late, CEL, '2026-12-01'), f(vd, CEL, ''), f(null, CEL, '2024-06-03'), f(base, CEL, '2024-06-03')];
    """)
    assert got == [True, False, False, True, False, True, False, False, False, False, False, False, False]
