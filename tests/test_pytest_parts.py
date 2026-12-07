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


def test_parts_are_even_by_weight():
    counts = SAMPLES[2]
    for m in (2, 3):
        part = conftest.assign_parts(counts, m)
        load = [sum(c for f, c in counts.items() if part[f] == k) for k in range(1, m + 1)]
        assert max(load) - min(load) <= max(counts.values()), load       # 가장 무거운 파일 하나만큼 이내


@pytest.mark.parametrize("bad", ["", "1", "0/2", "3/2", "a/b", "1/2/3", "-1/2", "2/0"])
def test_a_wrong_part_is_refused(bad):
    with pytest.raises(ValueError):
        conftest.parse_part(bad)


def test_the_split_reads_the_checked_out_files_not_the_collection(tmp_path):
    """part_files: 준 폴더 아래의 시험 파일 (python_files 모양) 과 그 크기만 · 숨은 폴더 · __pycache__ · node_modules · 다른 파일은 빼요 ·
    'file::test' 와 파일 하나도 돼요."""
    d = tmp_path / "tests"
    (d / "sub").mkdir(parents=True)
    (d / ".hidden").mkdir()
    (d / "__pycache__").mkdir()
    (d / "node_modules").mkdir()
    (d / "test_a.py").write_text("x" * 10)
    (d / "sub" / "test_b.py").write_text("x" * 3)
    (d / "helper.py").write_text("x")
    for sub in (".hidden", "__pycache__", "node_modules"):
        (d / sub / "test_c.py").write_text("x")
    pats = ["test_*.py"]
    assert conftest.part_files(["tests"], str(tmp_path), pats) == {"tests/test_a.py": 10, "tests/sub/test_b.py": 3}
    assert conftest.part_files(["tests/test_a.py::test_x"], str(tmp_path), pats) == {"tests/test_a.py": 10}
    assert conftest.part_files([str(d / "sub")], str(tmp_path), pats) == {"tests/sub/test_b.py": 3}


def _folder(tmp_path):
    d = tmp_path / "tests"
    d.mkdir()
    shutil.copy(os.path.join(ROOT, "tests", "conftest.py"), d / "conftest.py")
    for i, n in enumerate([7, 1, 4, 4, 2, 9, 3]):
        (d / f"test_f{i}.py").write_text("import pytest\n\n@pytest.mark.parametrize('x', range(%d))\ndef test_x(x):\n    assert x >= 0\n" % n)
    # 기계마다 다르게 모일 수 있는 파일 (#221 리뷰 B1): 시험 수가 환경에 따라 · 한 기계에서는 모듈째 건너뜀
    (d / "test_varies.py").write_text("import os, pytest\n\n@pytest.mark.parametrize('x', range(int(os.environ.get('PARTS_N', '3'))))\n"
                                      "def test_v(x):\n    assert x >= 0\n")
    (d / "test_sometimes.py").write_text("import os, pytest\n\nif os.environ.get('PARTS_SKIP'):\n    pytest.skip('this machine', allow_module_level=True)\n\n"
                                         "def test_s():\n    assert True\n")
    return d


def _ids(tmp_path, d, *extra, env=None):
    r = subprocess.run([sys.executable, "-m", "pytest", str(d), "--collect-only", "-q", "-p", "no:cacheprovider", *extra],
                       cwd=tmp_path, capture_output=True, text=True, timeout=120, env={**os.environ, **(env or {})})
    return r, [ln for ln in r.stdout.splitlines() if "::" in ln]


def test_the_real_hook_runs_every_test_exactly_once_across_the_parts(tmp_path):
    """진짜 conftest 를 작은 시험 폴더에 두고 pytest 를 돌려요: 몫을 합치면 몫 없이 모은 것과 같고 서로 겹치지 않아요 · 파일은 통째로 한 몫에 ·
    몫마다 같은 나눔 지문 · 틀린 몫은 멈춰요."""
    d = _folder(tmp_path)
    r, full = _ids(tmp_path, d)
    assert r.returncode == 0 and len(full) == 30 + 3 + 1, r.stdout + r.stderr
    for m in (2, 3):
        got, marks = [], set()
        for n in range(1, m + 1):
            r, part = _ids(tmp_path, d, "--part", f"{n}/{m}")
            assert r.returncode == 0 and part, r.stdout + r.stderr
            line = next(ln for ln in r.stdout.splitlines() if f"pytest 몫 {n}/{m}" in ln)   # 몫마다 크게 남겨요 (몇 파일 · 몇 시험 · 지문)
            marks.add(re.search(r"나눔 지문 ([0-9a-f]{10})", line).group(1))
            assert len({p.split("::")[0] for p in part} & {p.split("::")[0] for p in got}) == 0      # 파일은 통째로 한 몫에
            got += part
        assert sorted(got) == sorted(full) and len(got) == len(set(got))
        assert len(marks) == 1                                                                  # 몫마다 같은 나눔
    r, _ = _ids(tmp_path, d, "--part", "3/2")
    assert r.returncode != 0 and "--part" in (r.stdout + r.stderr)        # 틀린 몫은 조용히 모두 · 아무것도 돌리지 않아요


@pytest.mark.parametrize("m", [2, 3])
def test_a_file_collected_differently_on_one_machine_moves_no_other_file(tmp_path, m):
    """#221 리뷰 B1: 몫마다 다른 기계라 어느 파일의 시험 수가 다르거나 (날짜 · 환경) 한 기계에서 모듈째 건너뛰어도, 다른 파일은 모두 정확히 한 몫에서
    돌아요 (나눔이 모은 시험이 아니라 체크아웃한 파일로 정해져요). 그 파일 자체만 그 기계의 답대로예요."""
    d = _folder(tmp_path)
    envs = [{"PARTS_N": "3"}, {"PARTS_N": "11", "PARTS_SKIP": "1"}, {"PARTS_N": "0"}]
    files, marks = [], set()
    for n in range(1, m + 1):
        r, part = _ids(tmp_path, d, "--part", f"{n}/{m}", env=envs[n - 1])
        assert r.returncode in (0, 5), r.stdout + r.stderr
        marks |= {mm.group(1) for mm in re.finditer(r"나눔 지문 ([0-9a-f]{10})", r.stdout)}
        files += sorted({p.split("::")[0] for p in part})
    fixed = sorted(f"tests/test_f{i}.py" for i in range(7))
    assert sorted(f for f in files if "test_f" in f) == fixed                 # 다른 파일은 모두 · 한 번씩
    assert len(marks) == 1


def test_a_test_from_a_file_outside_the_split_stops_the_run(tmp_path):
    """#221 2차 리뷰 S1: pytest 가 모으는데 나눔 목록 (part_files) 에 없는 파일의 시험 (여기서는 pytest 가 기본으로 모으는 test*.txt doctest) 은 어느 몫에도
    들지 않을 수 있어요 → 몫마다 UsageError (4) 로 멈춰요 (조용히 빠지지 않아요)."""
    d = _folder(tmp_path)
    (d / "test_doc.txt").write_text(">>> 1 + 1\n2\n")
    for n in (1, 2):
        r, _ = _ids(tmp_path, d, "--part", f"{n}/2")
        assert r.returncode == 4 and "나눔 목록에 없는" in (r.stdout + r.stderr), r.stdout + r.stderr


def test_a_part_with_no_tests_fails_loudly(tmp_path):
    """몫에 시험이 하나도 없으면 pytest 가 '시험 없음' (5) 으로 끝나요 → 그 단계가 실패해요 (조용히 통과하지 않아요)."""
    d = tmp_path / "tests"
    d.mkdir()
    shutil.copy(os.path.join(ROOT, "tests", "conftest.py"), d / "conftest.py")
    for i in range(2):
        (d / f"test_g{i}.py").write_text("def test_g():\n    assert True\n")
    r = subprocess.run([sys.executable, "-m", "pytest", str(d), "-q", "-p", "no:cacheprovider", "--part", "3/3"],
                       cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert r.returncode == 5, r.stdout + r.stderr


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
