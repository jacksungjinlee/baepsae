# -*- coding: utf-8 -*-
"""2026-12-07: CI 가 pytest 를 여러 기계로 나눠 돌려요 (tests/conftest.py --part N/M · 2026-11-11 Jack 의 "검사를 여러 기계(job)로 나눠 동시에
돌려요. 검사 내용은 그대로예요." 와 같은 방식 · smoke_app 의 test_smoke_parts.py 처럼). 몫을 모두 합치면 모든 시험이 정확히 한 번씩 — 빠지거나 두 번
도는 시험이 없어요. 파일은 통째로 한 몫에. CI 의 몫 목록이 1/M … M/M 을 빠짐없이 적어요."""
import os
import re
import shutil
import subprocess
import sys

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import conftest  # noqa: E402


def ci_checks():
    with open(os.path.join(ROOT, ".github", "workflows", "ci.yml"), encoding="utf-8") as f:
        return yaml.safe_load(f)["jobs"]["checks"]


SAMPLES = [
    {"tests/test_a.py": 1},
    {"tests/test_a.py": 5, "tests/test_b.py": 5, "tests/test_c.py": 5},
    {f"tests/test_{i:03d}.py": (i * 37) % 101 + 1 for i in range(175)},       # 이 저장소만큼의 파일 수 · 고르지 않은 시험 수
    {f"tests/test_{i:03d}.py": 1 for i in range(7)},
]


@pytest.mark.parametrize("m", [1, 2, 3, 4, 5, 6])
@pytest.mark.parametrize("counts", SAMPLES)
def test_every_file_goes_to_exactly_one_part_the_same_way_each_time(counts, m):
    part = conftest.assign_parts(counts, m)
    assert set(part) == set(counts)                                   # 모든 파일 · 한 번씩 (dict 라 두 몫에 갈 수 없어요)
    assert all(1 <= v <= m for v in part.values())
    assert part == conftest.assign_parts(dict(reversed(list(counts.items()))), m)    # 같은 목록이면 같은 나눔 (모으는 차례와 상관없이)


def test_parts_are_even_by_test_count():
    counts = SAMPLES[2]
    for m in (2, 3):
        part = conftest.assign_parts(counts, m)
        load = [sum(c for f, c in counts.items() if part[f] == k) for k in range(1, m + 1)]
        assert max(load) - min(load) <= max(counts.values()), load       # 가장 큰 파일 하나만큼 이내


@pytest.mark.parametrize("bad", ["", "1", "0/2", "3/2", "a/b", "1/2/3", "-1/2", "2/0"])
def test_a_wrong_part_is_refused(bad):
    with pytest.raises(ValueError):
        conftest.parse_part(bad)


def test_the_real_hook_runs_every_test_exactly_once_across_the_parts(tmp_path):
    """진짜 conftest 를 작은 시험 폴더에 두고 pytest 를 돌려요: 몫을 합치면 몫 없이 모은 것과 같고 서로 겹치지 않아요 · 틀린 몫은 멈춰요."""
    d = tmp_path / "tests"
    d.mkdir()
    shutil.copy(os.path.join(ROOT, "tests", "conftest.py"), d / "conftest.py")
    for i, n in enumerate([7, 1, 4, 4, 2, 9, 3]):
        (d / f"test_f{i}.py").write_text("import pytest\n\n@pytest.mark.parametrize('x', range(%d))\ndef test_x(x):\n    assert x >= 0\n" % n)

    def ids(*extra):
        r = subprocess.run([sys.executable, "-m", "pytest", str(d), "--collect-only", "-q", "-p", "no:cacheprovider", *extra],
                           cwd=tmp_path, capture_output=True, text=True, timeout=120)
        return r, [ln for ln in r.stdout.splitlines() if "::" in ln]

    r, full = ids()
    assert r.returncode == 0 and len(full) == 30, r.stdout + r.stderr
    for m in (2, 3):
        got = []
        for n in range(1, m + 1):
            r, part = ids("--part", f"{n}/{m}")
            assert r.returncode == 0 and part, r.stdout + r.stderr
            assert f"pytest 몫 {n}/{m}" in r.stdout                   # 몫마다 크게 남겨요 (몇 파일 · 몇 시험)
            assert len({p.split("::")[0] for p in part} & {p.split("::")[0] for p in got}) == 0      # 파일은 통째로 한 몫에
            got += part
        assert sorted(got) == sorted(full) and len(got) == len(set(got))
    r, _ = ids("--part", "3/2")
    assert r.returncode != 0 and "--part" in (r.stdout + r.stderr)        # 틀린 몫은 조용히 모두 · 아무것도 돌리지 않아요


def test_ci_runs_every_part_and_passes_it_to_pytest():
    job = ci_checks()
    assert job["strategy"]["fail-fast"] is False
    matrix = job["strategy"]["matrix"]
    assert set(matrix) == {"part"}, matrix                              # include · exclude 없이 몫 목록 그대로
    parts = [conftest.parse_part(p) for p in matrix["part"]]
    m = parts[0][1]
    assert sorted(parts) == [(n, m) for n in range(1, m + 1)], parts    # 1/M … M/M 을 빠짐없이 · 한 번씩
    step = next(s for s in job["steps"] if s.get("name") == "pytest")
    assert re.fullmatch(r"python -m pytest tests/ -q -p no:cacheprovider --part \$\{\{ matrix\.part \}\}", step["run"].strip()), step["run"]
    assert "${{ matrix.part }}" in job["name"]
