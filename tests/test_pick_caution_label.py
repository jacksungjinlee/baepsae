# -*- coding: utf-8 -*-
"""후보 고르기의 주의할 점 상자 (Jack, 2026-12-30 저녁 답 3 · 옵션 a) — run in Node.

주의할 점 상자는 더 이상 「{year}년 사업보고서 기준」 으로 끝나지 않아요. 그 줄은 부채비율 · 매출 · 배당 · 영업이익 줄에는 맞았지만, 같은
상자에 사업보고서에서 오지 않은 줄 (PBR 은 최근 분기 자본, 출렁임은 주가) 도 함께 놓였어요. 상자 안의 주의 문장은 그대로예요.
시험 데이터는 tests/fixtures/v2 의 삼성전자 줄에 부채비율만 높게 바꾼 것이에요 (실제 종목에 기대지 않아요).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_nio_guard_app as NG  # noqa: E402  (the same harness: tests/fixtures/v2)

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")


def run(body):
    code = NG.HARNESS + "let out;\n" + body + "\nconsole.log(JSON.stringify(out));"
    fd, path = tempfile.mkstemp(suffix=".mjs", dir=NG.bundle_dir())
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([NODE, path], cwd=NG.bundle_dir(), capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


@pytest.fixture(autouse=True, scope="module")
def cleanup():
    yield
    if "p" in NG._B:
        shutil.rmtree(NG._B.pop("p"), ignore_errors=True)


def test_the_caution_box_keeps_its_lines_and_no_longer_ends_with_the_report_year():
    got = run("""
      const L = LOAD('005930', (s) => { s.debt = 260; });
      const s = L.byT.get('005930'), co = L.coByT.get('005930');
      const ctx = E.cautionContext(L.data.stocks);
      const cau = E.cautions(s, co, ctx);
      const fy = E.fyOf(s, co);
      const html = renderToStaticMarkup(h(PK.Candidate, { c: { s, total: 70, scores: {} }, picked: false, onToggle() {}, load: L,
        st: { points: {} }, ctx, pinned: false }));
      const i = html.indexOf('data-ui-v2="caution"');
      const box = i < 0 ? '' : html.slice(i, html.indexOf('</div></div>', i) + 12);
      out = { codes: cau.items.map((x) => x.code), fy, hasBox: i >= 0, year: fy == null ? null : C2.app.reportYear.replace('{year}', fy),
        inBox: fy == null ? null : box.includes(C2.app.reportYear.replace('{year}', fy)), anyReport: box.includes('사업보고서 기준'),
        worry: box.includes(C2.pick.worry.split('{worry}')[0] || C2.pick.worry) };
    """)
    assert "debtHigh" in got["codes"], got          # the stand-in really raises the debt caution (the case that used to add the label)
    assert got["fy"] is not None, got               # and has a 사업보고서 year, so main would have drawn the label
    assert got["hasBox"] and got["worry"], got      # the box and its caution line are still there
    assert got["inBox"] is False and got["anyReport"] is False, got
