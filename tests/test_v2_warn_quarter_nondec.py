# -*- coding: utf-8 -*-
"""(2027-01-02, #323 review) 2.0 재무 경고 카드의 근거 줄 「{y}년 {q}분기 보고서 기준」 (co.warn.quarter) 은 12월 결산인 회사에만 — run in Node.

DART 는 12월 결산이 아닌 회사의 분기 보고서를 그 회사의 회계연도로 번호를 매겨요 (3월 결산의 "2026.2Q" 는 2026-09 까지의 반기).
그런 회사 (data.json divCheck.per.ends 에 12월이 아닌 결산이 있는 회사 · src/repair.js notDecEnd) 에는 분기 쪽이 없고, 「{year}년
사업보고서 기준」 쪽은 그대로예요. 12월 결산인 회사와 기록을 쓸 수 없을 때는 예전 그대로.
"""
import json
import os
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")
MODS = {"CO": "src/v2/company.jsx", "RP": "src/repair.js", "E": "src/v2/engine.js", "CP": "src/copy/v2.js"}
FIX = os.path.join(ROOT, "tests", "fixtures", "v2")
_B = {}


def bundle_dir():
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-warnq-")
        with open(os.path.join(tmp, "entry.js"), "w", encoding="utf-8") as f:
            f.write("".join(f"export * as {k} from {json.dumps(os.path.join(ROOT, v))};\n" for k, v in MODS.items()))
        exe = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
        r = subprocess.run([exe, os.path.join(tmp, "entry.js"), "--bundle", "--format=esm", "--platform=node", "--jsx=automatic",
                            "--loader:.js=jsx", "--charset=utf8", "--external:react", "--external:react-dom", f"--outfile={tmp}/b.mjs",
                            "--log-level=error"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        os.symlink(os.path.join(ROOT, "node_modules"), os.path.join(tmp, "node_modules"))
        _B["p"] = tmp
    return _B["p"]


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B.pop("p"), ignore_errors=True)


PRE = r"""
import * as B from './b.mjs'; import { renderToStaticMarkup } from 'react-dom/server'; import { createElement as h } from 'react';
import fs from 'fs';
const { CO, RP, E, CP } = B; const C2 = CP.C;
console.warn = () => {}; console.info = () => {};
const ent = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&amp;/g, '&');
const text = (html) => ent(html.replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, '\n'));
const RAW_D = fs.readFileSync(__FIXD__, 'utf8'), RAW_C = fs.readFileSync(__FIXC__, 'utf8');
const nav = { setTab() {}, more() {}, back() {}, onWhy() {} };
const store = { data: { v: 2, decks: [] }, writable: true, key: 'baepsae2.v1', preview: false };
function world(t, end, opts = {}) {
  const DATA = JSON.parse(RAW_D), CORP = JSON.parse(RAW_C);
  const ends = {};
  for (const c of CORP.companies) if (Number.isInteger(c.fy)) (ends[c.fy + '.12'] = ends[c.fy + '.12'] || []).push(c.t);
  if (end) { for (const k of Object.keys(ends)) ends[k] = ends[k].filter((x) => x !== t); (ends[end] = ends[end] || []).push(t); }
  const co = CORP.companies.find((x) => x.t === t);
  // every check ran, nothing found: the card shows "없어요" with its source line (the fixture's own flags may differ)
  Object.assign(co, { fl: {}, flRan: ['cr', 'icr', 'l3', 'imp'], flNa: [] });
  DATA.divCheck = { v: 1, per: { v: 1, on: true, ready: true, since: '2025-08-31', ends } };
  if (opts.noRecord) delete DATA.divCheck.per;
  E.setDataShape(DATA);
  return { status: 'ok', data: DATA, corp: CORP, fresh: { md: null, days: 0, stale: false }, byT: new Map(DATA.stocks.map((s) => [s.t, s])),
    coByT: new Map(CORP.companies.map((x) => [x.t, x])), preview: false };
}
const page = (load, t) => text(renderToStaticMarkup(h(CO.Company, { load, store, setStoreData() {}, pad: 0, code: t, ctab: null, disc: null, nav })));
let out;
"""


def run(body):
    code = (PRE.replace("__FIXD__", json.dumps(os.path.join(FIX, "data.json"))).replace("__FIXC__", json.dumps(os.path.join(FIX, "corp.json")))
            + body + "\nconsole.log(JSON.stringify(out));")
    tmp = bundle_dir()
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=tmp)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=tmp, capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_warn_card_drops_the_quarter_part_for_a_year_that_does_not_end_in_december():
    got = run("""
      const t = '005930', co = JSON.parse(RAW_C).companies.find((x) => x.t === t);
      const m = /^(\\d{4})\\.([1-4])Q$/.exec(co.bq);
      const q = C2.co.warn.quarter.replace('{y}', m[1]).replace('{q}', String(Number(m[2])));
      const Y = C2.app.reportYear.replace('{year}', String(co.fy));
      // y: how many times the 사업보고서 part shows on the page (the card's own line plus any other); the same count with and without
      // the quarter part means the card's line is still there (round 2: a page line elsewhere must not stand in for it)
      const has = (txt) => ({ q: txt.includes(q), y: txt.split(Y).length - 1, both: txt.includes(q + ' · ' + Y) });
      out = { bq: co.bq, fy: co.fy, dec: has(page(world(t, null), t)), march: has(page(world(t, co.fy + '.03'), t)),
        june: has(page(world(t, co.fy + '.06'), t)), none: has(page(world(t, null, { noRecord: true }), t)) };""")
    assert got["bq"] and got["fy"], got
    n = got["dec"]["y"]
    assert n >= 1 and got["dec"] == {"q": True, "y": n, "both": True}, got          # 12월 결산: 예전 그대로
    assert got["march"] == {"q": False, "y": n, "both": False}, got                  # 3월 결산: 분기 쪽이 없고 사업보고서 쪽은 그대로
    assert got["june"] == {"q": False, "y": n, "both": False}, got                   # 6월 결산
    assert got["none"] == {"q": True, "y": n, "both": True}, got                     # 기록을 쓸 수 없으면: 예전 그대로


def test_every_warn_source_line_passes_the_flag():
    src = open(os.path.join(ROOT, "src", "v2", "company.jsx"), encoding="utf-8").read()
    assert src.count("warnSource(w, qOff)") == 4 and "warnSource(w)" not in src
    assert "const qOff = useMemo(() => notDecEnd(load.coByT.get(s.t) || null, perEndsFor(load)), [load, s]);" in src
