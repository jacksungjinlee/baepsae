# -*- coding: utf-8 -*-
"""기록 시트 줄의 배율 글자 (src/v2/splitline.js ratioText · 2026-12-14): 줄이 가진 배율 그대로 (끝의 0 없이 · 소수 열째 자리까지 ·
float 찌꺼기 없이). 줄은 "1주가 {r}주로" · "{r}주가 1주로" · "1주당 {x}주" 라서 숫자가 그 줄의 것이어야 해요. 예전에는 소수 둘째 자리까지
(0.1 아래는 유효숫자 셋, #240) 로 잘라서, 작은 무상증자나 ×1.025 분할 줄이 "1.03" 으로, ×1.0644504 의 x 가 "0.0645" 로 보였을 거예요.

  1. 세션 리드가 든 값: ×1.025 → "1.025" · ×1.0644504 → "1.0644504" (분할 줄 · 무상증자 줄의 x) · 병합 1/3 → "3" · 0.2 → "5" ·
     1/1.5 → "1.5" · 2.5 → "2.5".
  2. 지금까지 실린 배율 45가지 (data 브랜치 f58bfc1b 와 main 의 발행본 20개, pxDate 11-19 ~ 12-11 · 서로 다른 줄 433개) 는 예전 글자 그대로,
     예전 글자가 반올림이던 미국 병합 넷만 빼고: UL 1.13 → 1.125 (9주 → 8주) · WTW 2.65 → 2.649 · TRI 1.1 → 1.1014428902 · 1.04 → 1.037390672.
  3. 파이프라인이 쓰는 모양의 배율 (r = round(1 + x, 7) · 깨끗한 분수 p/q) 은 글자가 정확히 그 수예요. 끝나지 않는 소수 (1 / 0.9079) 는
     소수 열째 자리까지.
  4. 0 이 아닌 수가 열째 자리에서 "0" 이 되면 (5e-11 아래 · 실릴 수 있는 줄에는 없어요) 유효숫자 셋으로 보여요 — "1주당 0주" 줄은 없어요.
     1 / (1/49) 처럼 float 찌꺼기가 있는 병합도 "49" 예요.
숫자 꼴이지 새 문구가 아니에요 (줄의 글은 src/copy/v2.js 의 승인된 rec.split · rec.merge · rec.bonus 그대로)."""
import json
import os
import random
import shutil
import subprocess
import tempfile
from decimal import Decimal, getcontext
from fractions import Fraction

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")
ESBUILD = os.path.join(ROOT, "node_modules", ".bin", "esbuild")
need_node = pytest.mark.skipif(NODE is None or not os.path.exists(ESBUILD), reason="node · esbuild 가 없어요")
_B = {}

# 지금까지 실린 배율 (줄의 종류 · r · 예전 글자 · 지금 글자). 무상증자의 글자는 x = r − 1, 병합은 1 / r.
PUBLISHED = [
    ("bonus", 1.15, "0.15", "0.15"), ("bonus", 1.2, "0.2", "0.2"), ("bonus", 1.3, "0.3", "0.3"), ("bonus", 1.5, "0.5", "0.5"),
    ("bonus", 1.8, "0.8", "0.8"), ("bonus", 2, "1", "1"), ("bonus", 3, "2", "2"), ("bonus", 4, "3", "3"),
    ("merge", 0.016666666666666666, "60", "60"), ("merge", 0.02, "50", "50"), ("merge", 0.02857142857142857, "35", "35"),
    ("merge", 0.04, "25", "25"), ("merge", 0.05, "20", "20"), ("merge", 0.05555555555555555, "18", "18"), ("merge", 0.0625, "16", "16"),
    ("merge", 0.06666666666666667, "15", "15"), ("merge", 0.08333333333333333, "12", "12"), ("merge", 0.1, "10", "10"),
    ("merge", 0.125, "8", "8"), ("merge", 0.14285714285714285, "7", "7"), ("merge", 0.2, "5", "5"), ("merge", 0.25, "4", "4"),
    ("merge", 0.3333333333333333, "3", "3"), ("merge", 0.3775009437523594, "2.65", "2.649"), ("merge", 0.4, "2.5", "2.5"),
    ("merge", 0.5, "2", "2"), ("merge", 0.8, "1.25", "1.25"), ("merge", 0.8888888888888888, "1.13", "1.125"),
    ("merge", 0.9079, "1.1", "1.1014428902"), ("merge", 0.963957, "1.04", "1.037390672"),
    ("split", 1.05, "1.05", "1.05"), ("split", 1.25, "1.25", "1.25"), ("split", 1.5, "1.5", "1.5"), ("split", 2, "2", "2"),
    ("split", 2.5, "2.5", "2.5"), ("split", 3, "3", "3"), ("split", 4, "4", "4"), ("split", 5, "5", "5"), ("split", 6, "6", "6"),
    ("split", 8, "8", "8"), ("split", 10, "10", "10"), ("split", 15, "15", "15"), ("split", 20, "20", "20"), ("split", 25, "25", "25"),
    ("split", 50, "50", "50"),
]
CHANGED = {0.3775009437523594, 0.8888888888888888, 0.9079, 0.963957}     # WTW 2016 · UL 2025 · TRI 2018 · TRI 2023 (모두 미국 병합)

# 예전 ratioText (2026-12-14 전, main 96e0944d) — 위 '예전 글자' 가 정말 예전 글자인지 여기서 다시 계산해요
OLD = """(r) => { const n = Number(r);
  return n > 0 && n < 0.1 ? n.toLocaleString('ko-KR', { maximumSignificantDigits: 3 }) : n.toLocaleString('ko-KR', { maximumFractionDigits: 2 }); }"""


def node(body, data):
    if "p" not in _B:
        tmp = tempfile.mkdtemp(prefix="baepsae-ratio-text-")
        with open(os.path.join(tmp, "entry.js"), "w", encoding="utf-8") as f:
            f.write(f"export * as S from {json.dumps(os.path.join(ROOT, 'src/v2/splitline.js'))};\n")
            f.write(f"export * as Fm from {json.dumps(os.path.join(ROOT, 'src/v2/format.js'))};\n")
        r = subprocess.run([ESBUILD, os.path.join(tmp, "entry.js"), "--bundle", "--format=esm", "--platform=node", f"--outfile={tmp}/m.mjs",
                            "--log-level=error", "--loader:.js=jsx", "--charset=utf8", "--external:react", "--external:react-dom"],
                           cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        _B["p"] = tmp
    code = ("import { S, Fm } from './m.mjs';\nconsole.warn = () => {}; console.info = () => {};\n"
            f"const data = {json.dumps(data, ensure_ascii=False)};\nlet out;\n" + body + "\nprocess.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", code], cwd=_B["p"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    if "p" in _B:
        shutil.rmtree(_B.pop("p"), ignore_errors=True)


def bonus_rc(t, d, r):
    return [t, d, r, "bonus", "20261101000001", "fric", {}]


def exact(q):
    """분수 q 의 소수 글자 (끝나는 소수일 때만 · 1,234.5 꼴) — 끝나지 않으면 None."""
    q = Fraction(q)
    den = q.denominator
    for p in (2, 5):
        while den % p == 0:
            den //= p
    if den != 1:
        return None
    getcontext().prec = 50
    d = (Decimal(q.numerator) / Decimal(q.denominator)).normalize()
    return format(d, ",f")


@need_node
def test_a_split_or_bonus_row_shows_its_ratio_exactly_and_a_merge_its_inverse():
    data = {"rows": [bonus_rc("111110", "2026-12-16", 1.025), bonus_rc("222220", "2026-12-16", 1.0644504)]}
    got = node("""
      const bonus = S.bonusRows({ splitsKr: { rows: data.rows } });
      const L_ = (t, date, r) => S.splitLine({ date, r }, t, bonus, '2026-12-14');
      out = { tpl: Fm.C.rec,
              split1025: L_('333330', '2026-12-16', 1.025), split1064: L_('333330', '2026-12-17', 1.0644504),
              bonus1025: L_('111110', '2026-12-16', 1.025), bonus1064: L_('222220', '2026-12-16', 1.0644504),
              third: L_('444440', '2026-03-02', 1 / 3), fifth: L_('444440', '2026-03-02', 0.2), oneAndHalf: L_('444440', '2026-03-02', 1 / 1.5),
              twoAndHalf: L_('444440', '2026-03-02', 0.4), split25: L_('444440', '2026-03-02', 2.5), ul: L_('UL', '2025-12-09', 0.8888888888888888),
              txt: [1.025, 1.0644504, 1.025 - 1, 1.0644504 - 1, 1 / (1 / 3), 1 / 0.2, 1 / (1 / 1.5), 2.5, 1.3 - 1, 1.15 - 1, 1234.5, 0.05].map(S.ratioText) };
    """, data)
    rec = got["tpl"]
    fill = lambda tpl, **kw: tpl.replace("{date}", kw["date"]).replace("{r}", kw.get("r", "")).replace("{x}", kw.get("x", ""))  # noqa: E731
    assert got["split1025"] == fill(rec["split"], date="12월 16일", r="1.025") and "1.03주" not in got["split1025"]
    assert got["split1064"] == fill(rec["split"], date="12월 17일", r="1.0644504")
    assert got["bonus1025"] == fill(rec["bonus"], date="12월 16일", x="0.025")
    assert got["bonus1064"] == fill(rec["bonus"], date="12월 16일", x="0.0644504") and "0.0645" not in got["bonus1064"]
    assert got["third"] == fill(rec["merge"], date="3월 2일", r="3") and got["fifth"] == fill(rec["merge"], date="3월 2일", r="5")
    assert got["oneAndHalf"] == fill(rec["merge"], date="3월 2일", r="1.5") and got["twoAndHalf"] == fill(rec["merge"], date="3월 2일", r="2.5")
    assert got["split25"] == fill(rec["split"], date="3월 2일", r="2.5")
    assert got["ul"] == fill(rec["merge"], date="2025년 12월 9일", r="1.125")
    assert got["txt"] == ["1.025", "1.0644504", "0.025", "0.0644504", "3", "5", "1.5", "2.5", "0.3", "0.15", "1,234.5", "0.05"]


@need_node
def test_every_published_ratio_reads_as_before_except_four_rounded_us_merges():
    got = node("""
      const old = %s;
      const v = (k, r) => (k === 'bonus' ? r - 1 : k === 'split' ? r : 1 / r);
      out = data.map(([k, r]) => [old(v(k, r)), S.ratioText(v(k, r))]);
    """ % OLD, PUBLISHED)
    assert len(PUBLISHED) == 45 and len({(k, r) for k, r, _, _ in PUBLISHED}) == 45
    for (k, r, before, now), (old, new) in zip(PUBLISHED, got):
        assert old == before, (k, r, old, before)                 # '예전 글자' 칸이 정말 예전 함수의 글자예요
        assert new == now, (k, r, new, now)
        assert (new != old) == (r in CHANGED), (k, r, old, new)   # 바뀌는 것은 반올림이던 넷뿐
    changed = sorted((r, old, new) for (k, r, _, _), (old, new) in zip(PUBLISHED, got) if old != new)
    assert changed == [(0.3775009437523594, "2.65", "2.649"), (0.8888888888888888, "1.13", "1.125"), (0.9079, "1.1", "1.1014428902"),
                       (0.963957, "1.04", "1.037390672")]


@need_node
def test_pipeline_shaped_ratios_read_exactly_with_no_float_noise():
    rnd = random.Random(20261214)
    xs = (round(rnd.uniform(0.001, 3), rnd.randint(1, 7)) for _ in range(1500))
    ups = sorted({round(1 + x, 7) for x in xs if x > 0}                       # a row's r is over 1 (x = 0 is no event)
                 | {1.025, 1.0644504, 1.0429778, 1.035520179, 1.0499999, 1.1, 1.3, 1.15, 2, 10, 50, 1000, 1234.5})
    fracs = sorted({(p, q) for q in range(2, 21) for p in range(1, q)} | {(1, n) for n in range(2, 101)} | {(8, 9), (9079, 10000), (1000, 2649)})
    data = {"ups": ups, "merges": [p / q for p, q in fracs]}
    got = node("""
      out = { split: data.ups.map((r) => S.ratioText(r)), x: data.ups.map((r) => S.ratioText(r - 1)), merge: data.merges.map((r) => S.ratioText(1 / r)) };
    """, data)
    for r, s, x in zip(ups, got["split"], got["x"]):
        assert s == format(Decimal(repr(r)).normalize(), ",f"), (r, s)          # 분할 줄: 줄의 r 그대로
        assert x == format((Decimal(repr(r)) - 1).normalize(), ",f"), (r, x)    # 무상증자 줄: r − 1 그대로 (0.30000000000000004 아님)
    n_exact = 0
    for (p, q), m in zip(fracs, got["merge"]):
        want = exact(Fraction(q, p))
        if want is not None and len(want.split(".")[-1]) <= 10:
            n_exact += 1
            assert m == want, (p, q, m)                                         # 1/3 → "3" · 2/3 → "1.5" · 8/9 → "1.125"
        else:
            frac = m.split(".")[1] if "." in m else ""
            assert len(frac) <= 10 and not frac.endswith("0"), (p, q, m)
            assert abs(Fraction(Decimal(m.replace(",", ""))) - Fraction(q, p)) <= Fraction(1, 2 * 10 ** 10), (p, q, m)
    assert n_exact >= 100
    for s in got["split"] + got["x"] + got["merge"]:
        assert "e" not in s.lower() and "NaN" not in s and not (("." in s) and s.endswith("0")) and s not in ("", "0"), s


@need_node
def test_a_tiny_nonzero_ratio_never_reads_zero_and_float_noise_never_shows():
    got = node("""
      out = { tiny: [1e-12, 4e-11, -1e-12, 2e-10].map(S.ratioText), zero: S.ratioText(0),
              noise: [1 / (1 / 49), 1 / (5 / 9), 1.3 - 1, 1 / (1 / 3)].map(S.ratioText) };
    """, {})
    assert got["tiny"] == ["0.000000000001", "0.00000000004", "-0.000000000001", "0.0000000002"]
    assert all(t not in ("0", "-0") for t in got["tiny"])
    assert got["zero"] == "0"
    assert got["noise"] == ["49", "1.8", "0.3", "3"]
