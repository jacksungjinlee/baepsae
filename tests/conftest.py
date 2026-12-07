# -*- coding: utf-8 -*-
"""pytest 공통 설정: 시험이 만드는 임시 폴더(tempfile.mkdtemp · mkstemp)를 한 실행 폴더 안에 모았다가 끝나면 지워요.

디스크를 아끼려는 정리일 뿐, 어떤 검사도 바꾸지 않아요. 묶음 파일(app.js · *.mjs · 빌드한 app.html …)이 실행마다 쌓이지 않게요.
pytest 의 tmp_path 는 pytest 가 따로 관리해요."""
import shutil
import tempfile

import pytest


@pytest.fixture(scope="session", autouse=True)
def _one_temp_dir_per_run():
    run = tempfile.mkdtemp(prefix="baepsae-tests-")
    before = tempfile.tempdir
    tempfile.tempdir = run
    try:
        yield
    finally:
        tempfile.tempdir = before
        shutil.rmtree(run, ignore_errors=True)


@pytest.fixture(autouse=True)
def _not_a_scheduled_run(monkeypatch):
    """시험은 정해진 시각 실행이 아니에요: GitHub 의 정해진 시각 실행 안에서 pytest 를 돌려도 fetch_data 의 '빈 DART 캐시 멈춤'
    (v17.5.3, GITHUB_EVENT_NAME=schedule)이 빈 캐시로 만드는 시험들을 멈추지 않게 지워요. 그 멈춤 자체는 test_schedule.py 가
    값을 직접 넣어서 시험해요. 어떤 검사도 느슨해지지 않아요."""
    monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)


# ── CI 가 pytest 를 여러 기계로 나눠 돌려요 (2026-12-07 · 2026-11-11 Jack 의 "검사를 여러 기계(job)로 나눠 동시에 돌려요. 검사 내용은 그대로예요." 와 같은
# 방식 · smoke_app 의 --part 처럼): `--part N/M` 이면 모은 시험 파일을 M 몫으로 나눠 N 번째 몫만 돌려요. 파일은 통째로 한 몫에 (모듈 fixture 가 그대로),
# 모든 파일이 정확히 한 몫에 (assign_parts · tests/test_pytest_parts.py). 몫은 시험 수로 고르게: 큰 파일부터 시험 수가 가장 적은 몫에 (같으면 앞 몫).
# 두 기계는 같은 코드로 같은 목록을 모으니 같은 나눔이에요. --part 가 없으면 (내 컴퓨터 · 매일 실행) 모두 돌아요. 어떤 시험도 바뀌거나 빠지지 않아요.
def pytest_addoption(parser):
    parser.addoption("--part", default=None, metavar="N/M",
                     help="모은 시험 파일을 M 몫으로 나눠 N 번째 몫만 돌려요 (CI 의 checks job · 파일은 통째로 한 몫에)")


def parse_part(text):
    """'N/M' → (N, M) (1 ≤ N ≤ M). 모양이 틀리면 ValueError (조용히 모두 · 아무것도 돌리지 않으면 안 돼요)."""
    try:
        n, m = (int(x) for x in str(text).split("/"))
    except (TypeError, ValueError):
        raise ValueError(f"--part 는 N/M 이어야 해요: {text!r}") from None
    if not 1 <= n <= m:
        raise ValueError(f"--part 는 1 ≤ N ≤ M 이어야 해요: {text!r}")
    return n, m


def assign_parts(counts, m):
    """{파일: 시험 수} → {파일: 몫 (1 … m)}. 모든 파일이 정확히 한 몫에 · 같은 입력이면 늘 같은 나눔."""
    load = [0] * m
    out = {}
    for f in sorted(counts, key=lambda f: (-counts[f], f)):
        k = min(range(m), key=lambda i: (load[i], i))
        out[f] = k + 1
        load[k] += counts[f]
    return out


def pytest_collection_modifyitems(config, items):
    text = config.getoption("--part")
    if text is None:
        return
    try:
        n, m = parse_part(text)
    except ValueError as e:
        raise pytest.UsageError(str(e))
    counts = {}
    for it in items:
        counts[it.nodeid.split("::")[0]] = counts.get(it.nodeid.split("::")[0], 0) + 1
    part = assign_parts(counts, m)
    keep = [it for it in items if part[it.nodeid.split("::")[0]] == n]
    drop = [it for it in items if part[it.nodeid.split("::")[0]] != n]
    files = sum(1 for v in part.values() if v == n)
    print(f"\n· pytest 몫 {n}/{m}: 시험 파일 {files:,} / {len(part):,}개 · 시험 {len(keep):,} / {len(items):,}개 (나머지는 다른 몫의 기계가 돌려요)")
    if drop:
        config.hook.pytest_deselected(items=drop)
    items[:] = keep
