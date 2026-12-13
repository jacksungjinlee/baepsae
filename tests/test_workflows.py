# -*- coding: utf-8 -*-
"""v17.6: workflow 들의 안전 구조 — CI(ci.yml) · 배포(deploy.yml) · 감시(watchdog.yml) · 매일 실행(update-data.yml).

- 발행 관문이 배포 · data 브랜치보다 먼저, 같은 파일에. 발행 단계에 `|| true` · continue-on-error · if: always() 없음.
- v17.6 3b: main 에는 데이터를 커밋하지 않아요 (데이터는 data 브랜치에만). 직전 발행본은 실행 처음에 받은 data 브랜치 끝 하나예요.
- data 브랜치에 쓰는 곳은 매일 실행의 한 단계뿐 (관문 영수증 확인). CI · 배포 · 감시는 저장소에 쓰지 못해요.
- 정해진 시각 6개 · 바깥 타이머 · 빈 DART 캐시 멈춤 · 확인 job 은 그대로 (자세한 것은 test_schedule.py).
- 빌드 도구 버전은 package.json 과 package-lock.json 에 정확히 같은 숫자로.
"""
import json
import os
import re
import stat
import subprocess

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, ".github", "workflows")


def load(name):
    with open(os.path.join(WF, name), encoding="utf-8") as f:
        return yaml.safe_load(f)


def text(name):
    with open(os.path.join(WF, name), encoding="utf-8") as f:
        return f.read()


def steps(wf, job):
    return wf["jobs"][job]["steps"]


def names(st):
    return [s.get("name") or s.get("uses") for s in st]


def all_steps(wf):
    for job, j in wf["jobs"].items():
        for s in j.get("steps", []):
            yield job, s


def assert_no_hidden_failure(wf, allow_always=(), allow_always_jobs=()):
    """continue-on-error 없음 · `|| true` 없음 · always() 는 허락한 단계(캐시 저장)와 허락한 job(CI 의 결과 관문 'ci')에만."""
    for job, j in wf["jobs"].items():
        assert "continue-on-error" not in j, job
        if "if" in j:
            assert "always()" not in str(j["if"]) or job in allow_always_jobs, job
    for job, s in all_steps(wf):
        n = s.get("name") or s.get("uses")
        assert "continue-on-error" not in s, n
        assert "|| true" not in (s.get("run") or ""), n
        assert "set +e" not in (s.get("run") or ""), n
        if "always()" in str(s.get("if", "")) or "!cancelled()" in str(s.get("if", "")):
            assert n in allow_always, n


ALL = ("ci.yml", "deploy.yml", "watchdog.yml", "update-data.yml", "logo-dev-check.yml", "logo-dev-fetch.yml")


def test_the_four_workflows_exist_and_nothing_else():
    assert sorted(f for f in os.listdir(WF) if f.endswith((".yml", ".yaml"))) == sorted(ALL)


@pytest.mark.parametrize("name", ALL)
def test_no_workflow_hides_a_failure(name):
    # 2026-11-11 (Jack): CI 의 마지막 job 'ci' 만 always() — 다른 job 이 실패 · 취소돼도 돌아서 빨갛게 보고하는 관문이에요
    # (그 job 이 하는 일은 결과 읽기뿐: test_ci_gate_is_named_ci_and_needs_every_job · test_ci_gate_fails_unless_every_job_succeeded).
    assert_no_hidden_failure(load(name), allow_always=("DART 캐시 저장",) if name == "update-data.yml" else (),
                             allow_always_jobs=("ci",) if name == "ci.yml" else ())


@pytest.mark.parametrize("name", ["ci.yml", "deploy.yml", "watchdog.yml", "logo-dev-check.yml", "logo-dev-fetch.yml"])
def test_only_the_daily_run_can_write_to_the_repository(name):
    wf, raw = load(name), text(name)
    assert wf["permissions"] == {"contents": "read"}
    for job, j in wf["jobs"].items():
        assert (j.get("permissions") or {}).get("contents", "read") == "read", job
    assert "git push" not in raw and "git commit" not in raw and "push_data_branch" not in raw
    assert "DART_API_KEY" not in raw and "ECOS_API_KEY" not in raw


# ── CI ──
# 2026-11-11 (Jack): 한 기계 16분이 20분 한도에 걸려 검사를 여러 job(기계)으로 나눴어요. 검사 내용은 그대로, 마지막 job 'ci' 가 관문이에요.
SMOKES = sorted(os.path.basename(f)[:-3] for f in os.listdir(os.path.join(ROOT, "tests")) if re.fullmatch(r"smoke_\w+\.py", f))
# 2026-11-12 (Jack): 브라우저는 보관본에서, apt 없이 (--with-deps 를 뺐어요 — 2026-11-11 밤 Ubuntu 패키지 서버 장애로 CI 가 멈췄어요).
# 보관본 단계와 'apt 없음'은 tests/test_screen_check.py 가 봐요.
SETUP_NEEDS = ("npm ci", "pip install -r requirements-dev.txt", "python -m playwright install chromium")


def job_run(j):
    return "\n".join(s.get("run") or "" for s in j.get("steps", []))


def work_jobs(wf):
    return {k: j for k, j in wf["jobs"].items() if k != "ci"}


def gate_script():
    return load("ci.yml")["jobs"]["ci"]["steps"][0]["run"]


def test_ci_runs_build_tests_and_smoke_on_every_pr():
    wf = load("ci.yml")
    on = wf[True]
    assert on["pull_request"] in (None, {}) and on["push"] == {"branches": ["main"]}       # 모든 PR · main
    run_all = "\n".join(job_run(j) for j in wf["jobs"].values())
    for need in ("bash build.sh", "bash build-app.sh", "bash build-styleguide.sh",
                 "git diff --exit-code --stat -- baepsae.html app.html app-preview.html styleguide.html",
                 "python -m pytest tests/", "python tests/check_text.py"):
        assert need in job_run(wf["jobs"]["checks"]), need                                 # 빌드 = 소스 · pytest · 글자 점검은 한 job 에
    assert "npm install" not in run_all
    for k, j in work_jobs(wf).items():                                                       # 모든 기계가 같은 도구 · 같은 설치
        st = j["steps"]
        assert st[0].get("uses", "").startswith("actions/checkout"), k
        node = next(s for s in st if s.get("uses", "").startswith("actions/setup-node"))
        assert re.fullmatch(r"\d+\.\d+\.\d+", node["with"]["node-version"]), k
        py = next(s for s in st if s.get("uses", "").startswith("actions/setup-python"))
        assert py["with"]["python-version"] == "3.11", k                                     # 매일 실행과 같은 파이썬
        for need in SETUP_NEEDS:
            assert need in job_run(j), (k, need)
        if "strategy" in j:
            assert j["strategy"].get("fail-fast") is False, k                                # 하나가 실패해도 나머지는 끝까지 (적어 둬야 해요)
    nodes = {next(s for s in j["steps"] if s.get("uses", "").startswith("actions/setup-node"))["with"]["node-version"]
             for j in work_jobs(wf).values()}
    assert len(nodes) == 1, nodes


def test_ci_reads_the_current_publish_before_pytest():
    """v17.6 3b: 네 데이터 파일은 main 에 없어요. 지금 발행본을 읽는 시험이 예전처럼 돌게, pytest 바로 앞에서 data 브랜치 끝을 받아요
    (매일 실행과 같은 스크립트 · 조건 없이 · 토큰 없이). 받지 못하면 그 단계가 실패해 job 이 빨강이에요."""
    st = load("ci.yml")["jobs"]["checks"]["steps"]
    n = names(st)
    i_prev = n.index("지금 발행본 받기 (data 브랜치 끝 → 작업 폴더 · 진짜 데이터를 읽는 시험용)")
    assert n[i_prev + 1] == "pytest"
    assert st[i_prev] == {"name": n[i_prev], "run": 'bash tools/prev_data.sh "$RUNNER_TEMP/prev-data.sha"'}
    assert sum("prev_data.sh" in job_run(j) for j in load("ci.yml")["jobs"].values()) == 1


def test_ci_gate_is_named_ci_and_needs_every_job():
    wf = load("ci.yml")
    g = wf["jobs"]["ci"]
    assert g["name"] == "ci" and [k for k, j in wf["jobs"].items() if j.get("name") == "ci"] == ["ci"]   # 보호 규칙이 찾는 이름은 하나
    assert sorted(g["needs"]) == sorted(work_jobs(wf)) and len(work_jobs(wf)) >= 2
    assert g["if"] == "always()"                                                             # 실패 · 취소 뒤에도 돌아서 빨갛게 보고
    assert len(g["steps"]) == 1 and "uses" not in g["steps"][0]                             # 결과 읽기뿐: 체크아웃 · 설치 · 발행 없음
    assert g["steps"][0]["env"] == {"NEEDS_JSON": "${{ toJSON(needs) }}"}
    assert "strategy" not in g


def test_ci_every_smoke_script_and_every_smoke_app_part_runs():
    wf = load("ci.yml")
    assert SMOKES == ["smoke_app", "smoke_launch", "smoke_preview", "smoke_styleguide", "smoke_v2"], SMOKES
    ran = []
    for j in work_jobs(wf).values():
        r = job_run(j)
        ran += re.findall(r"python tests/(smoke_\w+)\.py", r)
        loop = re.search(r"for t in ([^;\n]+);", r)
        if loop and 'python "tests/$t.py"' in r:
            ran += loop.group(1).split()
    assert sorted(ran) == SMOKES, ran                                                         # 다섯 모두 · 각각 한 번
    app = wf["jobs"]["smoke_app"]
    assert set(app["strategy"]["matrix"]) == {"part"}                                        # include · exclude 로 몫을 빼지 못해요
    parts = app["strategy"]["matrix"]["part"]
    m = len(parts)
    assert parts == [f"{n}/{m}" for n in range(1, m + 1)], parts                              # 1/M … M/M 빠짐 · 겹침 없이
    assert app["strategy"]["fail-fast"] is False
    runs = [s["run"].strip() for k, j in work_jobs(wf).items() for s in j["steps"] if "smoke_" in (s.get("run") or "")]
    assert 'python tests/smoke_app.py --part "${{ matrix.part }}"' in runs                    # 정확히 이 명령 (--only 같은 것을 붙이지 못해요)
    assert "python tests/smoke_v2.py" in runs
    others = [k for k, j in work_jobs(wf).items() if k != "smoke_app" and "smoke_app" in job_run(j)]
    assert not others, others                                                                 # smoke_app 은 몫으로만 (두 번 돌지 않아요)
    rest = next(s for s in wf["jobs"]["smoke_rest"]["steps"] if s.get("name", "").startswith("스모크"))["run"]
    assert 'if python "tests/$t.py"; then' in rest and "exit 1" in rest
    for t in ("smoke_preview", "smoke_styleguide", "smoke_launch"):
        assert t in rest.split("for t in ", 1)[1].split(";", 1)[0], t


def test_ci_nothing_can_quietly_skip_a_job_or_step():
    """검사 단계를 조용히 건너뛰게 하는 것은 없어요: 단계의 if 없음, job 의 if 는 관문의 always() 뿐, 관문 단계는 name · env · run 만,
    matrix 가 있는 job 은 fail-fast: false 를 적어 둬요 (GitHub 기본값은 true)."""
    wf = load("ci.yml")
    for k, j in wf["jobs"].items():
        assert "if" not in j or (k == "ci" and j["if"] == "always()"), k
        for s in j.get("steps", []):
            assert "if" not in s, (k, s.get("name") or s.get("uses"))
        if "strategy" in j:
            assert j["strategy"].get("fail-fast") is False, k
    assert set(wf["jobs"]["ci"]["steps"][0]) <= {"name", "env", "run"}


def test_ci_every_job_has_a_limit_of_20_minutes_or_less():
    for k, j in load("ci.yml")["jobs"].items():
        assert isinstance(j.get("timeout-minutes"), int) and 0 < j["timeout-minutes"] <= 20, k


def test_ci_smoke_step_really_fails_when_one_smoke_test_fails(tmp_path):
    """나머지 스모크 셋의 bash 를 그대로 돌려요: 셋 중 하나만 실패해도 단계가 실패하고, 나머지도 끝까지 돌아요."""
    smoke = next(s for s in steps(load("ci.yml"), "smoke_rest") if s.get("name", "").startswith("스모크"))["run"]
    (tmp_path / "tests").mkdir()
    for t in ("smoke_preview", "smoke_styleguide", "smoke_launch"):
        (tmp_path / "tests" / f"{t}.py").write_text(f"import sys\nprint('{t} 끝')\nsys.exit({1 if t == 'smoke_preview' else 0})\n")
    env = {"PATH": os.environ["PATH"]}
    r = subprocess.run(["bash", "-e", "-c", smoke], cwd=tmp_path, capture_output=True, text=True, env=env)
    assert r.returncode == 1 and "스모크 테스트 실패: smoke_preview" in r.stdout and "smoke_launch 끝" in r.stdout
    (tmp_path / "tests" / "smoke_preview.py").write_text("print('ok')\n")
    assert subprocess.run(["bash", "-e", "-c", smoke], cwd=tmp_path, capture_output=True, text=True, env=env).returncode == 0


@pytest.mark.parametrize("results, ok", [
    ({"checks": "success", "smoke_app": "success", "smoke_v2": "success", "smoke_rest": "success"}, True),
    ({"checks": "success", "smoke_app": "failure", "smoke_v2": "success", "smoke_rest": "success"}, False),
    ({"checks": "success", "smoke_app": "success", "smoke_v2": "cancelled", "smoke_rest": "success"}, False),
    ({"checks": "skipped", "smoke_app": "success", "smoke_v2": "success", "smoke_rest": "success"}, False),
    ({"checks": "success", "smoke_app": "success", "smoke_v2": "success", "smoke_rest": None}, False),
    ({}, False),
])
def test_ci_gate_fails_unless_every_job_succeeded(tmp_path, results, ok):
    """관문 단계의 bash 를 그대로 돌려요 (GitHub 처럼 needs 를 JSON 으로): 성공만 통과, 실패 · 취소 · 건너뜀 · 빈 결과는 실패."""
    needs = {k: {"result": v, "outputs": {}} for k, v in results.items()}
    env = {"PATH": os.environ["PATH"], "NEEDS_JSON": json.dumps(needs)}
    r = subprocess.run(["bash", "-e", "-c", gate_script()], cwd=tmp_path, capture_output=True, text=True, env=env)
    assert (r.returncode == 0) is ok, (results, r.stdout, r.stderr)


@pytest.mark.parametrize("raw", ["", "not json", "[]", "null"])
def test_ci_gate_fails_when_it_cannot_read_the_results(tmp_path, raw):
    env = {"PATH": os.environ["PATH"], "NEEDS_JSON": raw}
    assert subprocess.run(["bash", "-e", "-c", gate_script()], cwd=tmp_path, capture_output=True, text=True, env=env).returncode == 1


def test_build_tools_are_pinned_exactly_and_match_the_lock_file():
    pkg = json.load(open(os.path.join(ROOT, "package.json"), encoding="utf-8"))
    lock = json.load(open(os.path.join(ROOT, "package-lock.json"), encoding="utf-8"))
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    assert deps == {"esbuild": "0.24.2", "react": "19.2.5", "react-dom": "19.2.5"}           # 지금 사이트를 빌드한 버전
    for name, v in deps.items():
        assert re.fullmatch(r"\d+\.\d+\.\d+", v), (name, v)                                    # ^ · ~ · 범위 없음
        assert lock["packages"][f"node_modules/{name}"]["version"] == v, name
    assert lock["packages"][""].get("devDependencies", {}) == pkg.get("devDependencies", {})


# ── 배포 ──
def test_deploy_gates_exactly_what_it_publishes():
    wf = load("deploy.yml")
    on = wf[True]
    assert on["push"] == {"branches": ["main"]} and "workflow_dispatch" in on
    assert on["workflow_run"] == {"workflows": ["시세 데이터 갱신"], "types": ["completed"], "branches": ["main"]}
    assert wf["concurrency"] == {"group": "pages", "cancel-in-progress": False}
    b = wf["jobs"]["build"]
    assert b["needs"] == "decide" and b["if"] == "needs.decide.outputs.go == 'true'"
    st = steps(wf, "build")
    co = st[0]
    assert co["uses"].startswith("actions/checkout") and co["with"]["ref"] == "main"
    n = names(st)
    i_build = next(i for i, x in enumerate(n) if x.startswith("페이지 빌드"))
    i_data = n.index("data 브랜치의 데이터 받기")
    i_site = next(i for i, x in enumerate(n) if x.startswith("올릴 폴더 만들기"))
    i_gate = next(i for i, x in enumerate(n) if x.startswith("발행 관문"))
    i_up = next(i for i, x in enumerate(n) if x.startswith("actions/upload-pages-artifact"))
    i_logos = n.index("logos 브랜치의 로고 받기")                                               # v19.3a: 회사 로고
    assert i_build < i_site < i_gate < i_up and i_data < i_logos < i_site and i_up == len(st) - 1
    assert st[i_site]["run"] == "python3 tools/assemble_site.py _site origin/data refs/remotes/origin/logos"
    data_step = st[i_data]["run"]
    assert '$2 == "refs/heads/data"' in data_step and "--heads" not in data_step              # 정확히 data 브랜치만
    logos_step = st[i_logos]["run"]
    assert '$2 == "refs/heads/logos"' in logos_step and "--heads" not in logos_step          # 정확히 logos 브랜치만
    assert "exit 1" not in logos_step and "::warning" in logos_step                          # 로고가 없어도 배포는 멈추지 않아요
    assert st[i_gate]["run"].splitlines()[0] == "python validate_data.py --live --dir _site"
    assert st[i_up]["with"]["path"] == "_site"
    assert "npm ci" in st[n.index("라이브러리 설치 (package-lock.json · requirements.txt 그대로)")]["run"]
    assert 'BAEPSAE_BUILD="$(git rev-parse HEAD)"' in st[i_build]["run"]
    for s in st:
        assert "if" not in s, s.get("name")                                                  # 빌드 job 의 단계는 늘 다 돌아요
    d = wf["jobs"]["deploy"]
    assert d["needs"] == "build" and "if" not in d
    assert d["permissions"] == {"pages": "write", "id-token": "write"}
    assert d["environment"]["name"] == "github-pages"
    assert [s.get("uses", "").split("@")[0] for s in d["steps"]] == ["actions/deploy-pages"]
    assert wf["jobs"]["decide"]["permissions"] == {"actions": "read", "pages": "read"}


def _decide(tmp_path, event, mode, conclusion="success", pushed="success", ref="refs/heads/main"):
    """deploy.yml 의 '배포할지 정하기' 단계를 가짜 gh 로 그대로 돌려요."""
    step = steps(load("deploy.yml"), "decide")[0]
    bin_ = tmp_path / "bin"
    bin_.mkdir(exist_ok=True)
    gh = bin_ / "gh"
    gh.write_text("#!/bin/bash\n"
                  'case "$*" in\n'
                  f'  *"/pages --jq .build_type"*) echo "{mode}" ;;\n'
                  f'  *"/jobs --jq"*) echo "{pushed}" ;;\n'
                  '  *) echo "unexpected gh $*" >&2; exit 9 ;;\n'
                  "esac\n")
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    out = tmp_path / "out.txt"
    out.write_text("")
    env = {"PATH": f"{bin_}:{os.environ['PATH']}", "GITHUB_REF": ref, "GITHUB_REF_NAME": ref.rsplit("/", 1)[-1],
           "GITHUB_REPOSITORY": "o/r", "GITHUB_OUTPUT": str(out), "EVENT": event, "RUN_ID": "5", "RUN_CONCLUSION": conclusion}
    r = subprocess.run(["bash", "-e", "-o", "pipefail", "-c", step["run"]], env=env, capture_output=True, text=True)
    lines = out.read_text().split()
    return r.returncode, (lines[-1] if lines else None), r.stdout


def test_deploy_decides_safely(tmp_path):
    # 브랜치 배포인 동안: 자동 계기는 건너뛰고(알림), 손으로 누른 배포만 올려요
    assert _decide(tmp_path, "push", "legacy")[:2] == (0, "go=false")
    assert _decide(tmp_path, "workflow_run", "legacy")[:2] == (0, "go=false")
    assert _decide(tmp_path, "workflow_dispatch", "legacy")[:2] == (0, "go=true")
    # GitHub Actions 배포: 코드 머지 · 손으로 · data 브랜치에 실제로 올린 데이터 실행 뒤에만
    assert _decide(tmp_path, "push", "workflow")[:2] == (0, "go=true")
    assert _decide(tmp_path, "workflow_run", "workflow")[:2] == (0, "go=true")
    assert _decide(tmp_path, "workflow_run", "workflow", pushed="skipped")[:2] == (0, "go=false")      # 건너뛴 · 시험 실행
    assert _decide(tmp_path, "workflow_run", "workflow", pushed="none")[:2] == (0, "go=false")
    assert _decide(tmp_path, "workflow_run", "workflow", conclusion="failure")[:2] == (0, "go=false")
    # main 이 아닌 곳에서는 절대 배포하지 않아요
    rc, go, _ = _decide(tmp_path, "workflow_dispatch", "workflow", ref="refs/heads/claude/x")
    assert rc == 1 and go is None


def _decide_seq(tmp_path, answers, tries="12"):
    """'배포할지 정하기' 를 가짜 gh 로 돌리되, jobs 질문에 answers 를 차례로 답해요 (끝나면 마지막 답을 되풀이).
    기다림은 0초로 해요 (DEPLOY_STEP_WAIT). 2026-12-09: 데이터 실행이 끝난 지 몇 초 만에 물어 'none' 을 받고 배포하지 않은 일."""
    step = steps(load("deploy.yml"), "decide")[0]
    bin_ = tmp_path / "bin"
    bin_.mkdir(parents=True, exist_ok=True)
    seq = tmp_path / "answers.txt"
    seq.write_text("\n".join(answers) + "\n")
    cnt = tmp_path / "count.txt"
    cnt.write_text("0")
    gh = bin_ / "gh"
    gh.write_text("#!/bin/bash\n"
                  'case "$*" in\n'
                  '  *"/pages --jq .build_type"*) echo "workflow" ;;\n'
                  f'  *"/jobs --jq"*) n=$(cat "{cnt}"); n=$((n+1)); echo "$n" > "{cnt}"; '
                  f'a=$(sed -n "${{n}}p" "{seq}"); [ -z "$a" ] && a=$(tail -n 1 "{seq}"); echo "$a" ;;\n'
                  '  *) echo "unexpected gh $*" >&2; exit 9 ;;\n'
                  "esac\n")
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    out = tmp_path / "out.txt"
    out.write_text("")
    env = {"PATH": f"{bin_}:{os.environ['PATH']}", "GITHUB_REF": "refs/heads/main", "GITHUB_REF_NAME": "main",
           "GITHUB_REPOSITORY": "o/r", "GITHUB_OUTPUT": str(out), "EVENT": "workflow_run", "RUN_ID": "5",
           "RUN_CONCLUSION": "success", "DEPLOY_STEP_WAIT": "0", "DEPLOY_STEP_TRIES": tries}
    r = subprocess.run(["bash", "-e", "-o", "pipefail", "-c", step["run"]], env=env, capture_output=True, text=True)
    lines = out.read_text().split()
    return r.returncode, (lines[-1] if lines else None), r.stdout, int(cnt.read_text())


def test_deploy_waits_for_the_data_step_result_instead_of_skipping(tmp_path):
    # 결과가 아직 없으면(pending) 다시 물어요: 몇 번 뒤 success → 배포, skipped → 배포 안 함
    rc, go, out, n = _decide_seq(tmp_path, ["pending", "pending", "success"])
    assert (rc, go, n) == (0, "go=true", 3) and "다시 물어요" in out
    rc, go, out, n = _decide_seq(tmp_path / "b", ["pending", "skipped"])
    assert (rc, go, n) == (0, "go=false", 2)
    # 답이 처음부터 있으면 한 번만 물어요 (예전 그대로)
    for ans, want in (("success", "go=true"), ("skipped", "go=false"), ("none", "go=false"), ("failure", "go=false")):
        rc, go, out, n = _decide_seq(tmp_path / ans, [ans])
        assert (rc, go, n) == (0, want, 1), ans
    # 끝까지 결과를 못 읽으면 크게 알리고 배포해요 (data 브랜치에는 검사를 통과한 데이터만 있어요)
    rc, go, out, n = _decide_seq(tmp_path / "never", ["pending"], tries="4")
    assert (rc, go, n) == (0, "go=true", 4)
    assert "::warning title=배포 판단 · 단계 결과 못 읽음::" in out and "!! " in out


def _jobs(update=None, steps=None):
    """데이터 실행의 jobs 응답 (실제 모양을 줄인 것). update=None 이면 update job 이 아직 안 보여요."""
    jobs = [{"name": "check", "status": "completed", "conclusion": "success",
             "steps": [{"name": "Set up job", "status": "completed", "conclusion": "success"}]}]
    if update is not None:
        status, conclusion = update
        jobs.append({"name": "update", "status": status, "conclusion": conclusion, "steps": steps or []})
    return {"total_count": len(jobs), "jobs": jobs}


def _step(conclusion, name="data 브랜치에 올리기"):
    return [{"name": "Set up job", "status": "completed", "conclusion": "success"},
            {"name": name, "status": "completed" if conclusion else "in_progress", "conclusion": conclusion}]


def _decide_jq(tmp_path, answers, tries="12"):
    """'배포할지 정하기' 를 가짜 gh 로 돌리되, jobs 질문에는 deploy.yml 의 --jq 필터를 진짜 jq 로 answers 에 차례로 적용해요
    (끝나면 마지막 것을 되풀이 · "FAIL" 은 gh 가 실패한 것). 필터가 실제 응답 모양을 어떻게 읽는지까지 봐요."""
    step = steps(load("deploy.yml"), "decide")[0]
    bin_ = tmp_path / "bin"
    bin_.mkdir(parents=True, exist_ok=True)
    for i, a in enumerate(answers, 1):
        (tmp_path / f"jobs{i}.json").write_text(a if a == "FAIL" else json.dumps(a, ensure_ascii=False), encoding="utf-8")
    cnt = tmp_path / "count.txt"
    cnt.write_text("0")
    gh = bin_ / "gh"
    gh.write_text("#!/bin/bash\n"
                  'case "$*" in\n'
                  '  *"/pages --jq .build_type"*) echo "workflow" ;;\n'
                  f'  *"/jobs --jq"*) n=$(cat "{cnt}"); n=$((n+1)); echo "$n" > "{cnt}"; '
                  f'f="{tmp_path}/jobs$n.json"; [ -f "$f" ] || f="{tmp_path}/jobs{len(answers)}.json"; '
                  '[ "$(cat "$f")" = "FAIL" ] && { echo "gh: HTTP 502" >&2; exit 1; }; '
                  '[ "$3" = "--jq" ] || exit 8; jq -r "$4" "$f" ;;\n'
                  '  *) echo "unexpected gh $*" >&2; exit 9 ;;\n'
                  "esac\n")
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    out = tmp_path / "out.txt"
    out.write_text("")
    env = {"PATH": f"{bin_}:{os.environ['PATH']}", "GITHUB_REF": "refs/heads/main", "GITHUB_REF_NAME": "main",
           "GITHUB_REPOSITORY": "o/r", "GITHUB_OUTPUT": str(out), "EVENT": "workflow_run", "RUN_ID": "5",
           "RUN_CONCLUSION": "success", "DEPLOY_STEP_WAIT": "0", "DEPLOY_STEP_TRIES": tries}
    r = subprocess.run(["bash", "-e", "-c", step["run"]], env=env, capture_output=True, text=True)
    lines = out.read_text().split()
    return r.returncode, (lines[-1] if lines else None), r.stdout, int(cnt.read_text())


def test_deploy_reads_the_real_jobs_answer_shapes(tmp_path):
    assert subprocess.run(["jq", "--version"], capture_output=True).returncode == 0   # GitHub 러너에는 jq 가 있어요
    publish = _jobs(("completed", "success"), _step("success"))                         # 48098518203 (발행)
    dry = _jobs(("completed", "success"), _step("skipped"))                             # 48098865533 (시험 실행)
    skiprun = _jobs(("completed", "skipped"))                                           # 48059305094 (이미 발행 · update 통째로 건너뜀)
    warn = "::warning title=배포 판단 · 단계 결과 못 읽음::"
    # 끝난 실행은 한 번 묻고 끝나요: 발행 → 배포 · 시험 실행 → 안 함 · 이미 발행돼 건너뛴 실행 → 안 함 (기다리지도, 경고하지도 않아요)
    for name, ans, want in (("pub", publish, "go=true"), ("dry", dry, "go=false"), ("skip", skiprun, "go=false")):
        rc, go, out, n = _decide_jq(tmp_path / name, [ans])
        assert (rc, go, n) == (0, want, 1), name
        assert warn not in out and "다시 물어요" not in out, name
    # 아직 다 안 보이는 모양은 pending: update job 없음 · 진행 중 · (건너뛰지 않았는데) 단계 목록이 빔 ·
    # 그 단계가 목록에 없음 · 그 단계 결과가 null · gh 실패 → 다시 묻고, 다음 답이 발행이면 배포해요
    lagging = {
        "no_update_job": _jobs(None),
        "in_progress": _jobs(("in_progress", None), _step(None)),
        "empty_steps": _jobs(("completed", "success")),
        "step_not_listed": _jobs(("completed", "success"), _step("success", name="발행 관문")),
        "step_null": _jobs(("completed", "success"), _step(None)),
        "gh_failed": "FAIL",
    }
    for name, ans in lagging.items():
        rc, go, out, n = _decide_jq(tmp_path / name, [ans, publish])
        assert (rc, go, n) == (0, "go=true", 2), name
        assert "다시 물어요" in out and warn not in out, name
        rc, go, out, n = _decide_jq(tmp_path / (name + "_dry"), [ans, ans, dry])
        assert (rc, go, n) == (0, "go=false", 3), name
    # 끝까지 못 읽으면 크게 알리고 배포해요 · 마지막 질문 뒤에는 "다시 물어요" 라고 하지 않아요
    rc, go, out, n = _decide_jq(tmp_path / "never", [_jobs(("completed", "success"))], tries="3")
    assert (rc, go, n) == (0, "go=true", 3) and warn in out
    assert out.count("다시 물어요") == 2
    rc, go, out, n = _decide_jq(tmp_path / "never_gh", ["FAIL"], tries="3")
    assert (rc, go, n) == (0, "go=true", 3) and warn in out and out.count("묻지 못했어요") == 3


def _data_repo(tmp_path, commit_t):
    """data 브랜치 하나를 가진 작은 저장소 (끝 커밋의 시각 = commit_t, 유닉스 초). file:// 로 받아요 (얕게 · blob 없이)."""
    repo = tmp_path / "datarepo"
    repo.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "GIT_AUTHOR_NAME": "baepsae-bot", "GIT_AUTHOR_EMAIL": "actions@github.com",
           "GIT_COMMITTER_NAME": "baepsae-bot", "GIT_COMMITTER_EMAIL": "actions@github.com",
           "GIT_AUTHOR_DATE": f"@{commit_t} +0000", "GIT_COMMITTER_DATE": f"@{commit_t} +0000"}
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], env=env, check=True, capture_output=True, text=True).stdout.strip()
    git("init", "-q")
    git("config", "uploadpack.allowFilter", "true")
    (repo / "data.json").write_text('{"pxDate": "2026-12-08"}')
    blob = git("hash-object", "-w", "data.json")
    tree = subprocess.run(["git", "-C", str(repo), "mktree"], input=f"100644 blob {blob}\tdata.json\n", env=env, check=True,
                          capture_output=True, text=True).stdout.strip()
    commit = git("commit-tree", tree, "-m", "데이터 갱신")
    git("update-ref", "refs/heads/data", commit)
    return f"file://{repo}", commit


def _decide_behind(tmp_path, fetch_at, commit_t, conclusion="success", pushed="skipped", runs="ok", data="ok",
                   older="2020-01-01T00:00:00Z"):
    """'배포할지 정하기' 를 돌리되, 데이터 실행이 data 브랜치에 올리지 않았을 때 사이트가 data 브랜치를 따라잡았는지 보는 부분까지.
    fetch_at: 마지막으로 성공한 배포(실행 902)의 'data 브랜치의 데이터 받기' 시작 시각 (그보다 새 성공한 실행 901 은 데이터를 받지
    않은 배포예요 · 더 오래된 실행 903 은 older 에 받았어요) · commit_t: data 브랜치 끝 커밋의 시각 (유닉스 초) · runs="fail": 배포 실행 목록 API 실패 · data="fail": data 브랜치를
    받지 못함. 진짜 git 으로 file:// 저장소에서 받아요 (네트워크 없음)."""
    step = steps(load("deploy.yml"), "decide")[0]
    bin_ = tmp_path / "bin"
    bin_.mkdir(parents=True, exist_ok=True)
    url, commit = _data_repo(tmp_path, commit_t)
    if data == "fail":
        url = f"file://{tmp_path}/no-such-repo"
    asked = tmp_path / "asked.txt"
    gh = bin_ / "gh"
    gh.write_text("#!/bin/bash\n"
                  f'echo "$2" >> "{asked}"\n'
                  'case "$*" in\n'
                  '  *"/pages --jq .build_type"*) echo "workflow" ;;\n'
                  f'  *"/actions/runs/5/jobs --jq"*) echo "{pushed}" ;;\n'
                  + ('  *"/actions/workflows/deploy.yml/runs?status=success&per_page=100 --jq"*) printf "901\\n902\\n903\\n" ;;\n'
                     if runs == "ok" else
                     '  *"/actions/workflows/deploy.yml/runs?status=success&per_page=100 --jq"*) echo "gh: HTTP 502" >&2; exit 1 ;;\n') +
                  '  *"/actions/runs/901/jobs --jq"*) echo "" ;;\n'
                  f'  *"/actions/runs/902/jobs --jq"*) echo "{fetch_at}" ;;\n'
                  f'  *"/actions/runs/903/jobs --jq"*) echo "{older}" ;;\n'
                  '  *) echo "unexpected gh $*" >&2; exit 9 ;;\n'
                  "esac\n")
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    out = tmp_path / "out.txt"
    out.write_text("")
    env = {"PATH": f"{bin_}:{os.environ['PATH']}", "GITHUB_REF": "refs/heads/main", "GITHUB_REF_NAME": "main",
           "GITHUB_REPOSITORY": "o/r", "GITHUB_OUTPUT": str(out), "EVENT": "workflow_run", "RUN_ID": "5",
           "GITHUB_RUN_ID": "999", "RUN_CONCLUSION": conclusion, "DEPLOY_STEP_WAIT": "0", "DEPLOY_STEP_TRIES": "2",
           "DEPLOY_DATA_URL": url, "HOME": str(tmp_path)}
    r = subprocess.run(["bash", "-e", "-c", step["run"]], env=env, capture_output=True, text=True)
    lines = out.read_text().split()
    return r.returncode, lines, r.stdout, asked.read_text().split() if asked.exists() else []


def test_deploy_catches_up_when_the_site_is_behind_the_data_branch(tmp_path):
    # 2026-12-09 (#225 리뷰 · #226): 올린 게 없는 실행 뒤의 배포가 발행한 실행 뒤의 기다리던 배포를 취소할 수 있어요 (concurrency: pages).
    # 그래서 마지막으로 성공한 배포가 data 브랜치 끝 커밋보다 먼저 데이터를 받았으면 따라잡는 배포를 해요 (화면 검사를 늘 돌려요).
    tip = 1796746863                                                  # 2026-12-08T16:21:03Z (data 46bc7ffc 의 커밋 시각)
    after, before = "2026-12-08T16:23:10Z", "2026-12-08T16:20:00Z"
    warn = "::warning title=배포 · 사이트가 data 브랜치보다 뒤처짐::"
    unknown = "::warning title=배포 판단 · 따라잡기 확인 못 함::"
    for pushed in ("skipped", "none"):
        rc, go, out, asked = _decide_behind(tmp_path / f"same_{pushed}", after, tip, pushed=pushed)
        assert (rc, go) == (0, ["go=false"]) and warn not in out and unknown not in out, pushed   # 따라잡았으면 배포하지 않아요
        assert "repos/o/r/actions/runs/902/jobs" in asked and "repos/o/r/actions/runs/903/jobs" not in asked   # 처음 찾은 것에서 멈춰요
        rc, go, out, _ = _decide_behind(tmp_path / f"behind_{pushed}", before, tip, pushed=pushed)
        assert (rc, go) == (0, ["catchup=true", "go=true"]) and warn in out and "!! " in out, pushed
    # 커밋 뒤 DEPLOY_CATCHUP_MARGIN(30초) 안에 받았으면 아직 못 받았을 수도 있어서 뒤처졌다고 봐요 · 31초 뒤면 따라잡았어요
    rc, go, out, _ = _decide_behind(tmp_path / "edge30", "2026-12-08T16:21:33Z", tip)
    assert go == ["catchup=true", "go=true"]
    rc, go, out, _ = _decide_behind(tmp_path / "edge31", "2026-12-08T16:21:34Z", tip)
    assert go == ["go=false"]
    # 실패하거나 취소된 데이터 실행 뒤에도 같은 비교를 해요
    for conclusion in ("failure", "cancelled"):
        rc, go, out, _ = _decide_behind(tmp_path / f"c_same_{conclusion}", after, tip, conclusion=conclusion)
        assert (rc, go) == (0, ["go=false"]), conclusion
        rc, go, out, _ = _decide_behind(tmp_path / f"c_behind_{conclusion}", before, tip, conclusion=conclusion)
        assert (rc, go) == (0, ["catchup=true", "go=true"]) and warn in out, conclusion
    # 알 수 없으면 예전처럼 배포하지 않고 경고해요: 배포 실행 목록 API 실패 · 데이터를 받은 성공한 배포가 없음 · data 브랜치를 받지 못함
    rc, go, out, asked = _decide_behind(tmp_path / "runs_fail", after, tip, runs="fail")
    assert (rc, go) == (0, ["go=false"]) and unknown in out and "알지 못했어요" in out
    assert not any("/runs/90" in a for a in asked)
    rc, go, out, _ = _decide_behind(tmp_path / "no_fetch", "", tip, older="")
    assert (rc, go) == (0, ["go=false"]) and unknown in out
    # 가장 새 성공한 실행이 데이터를 받지 않았으면 그보다 오래된 실행을 봐요 (903 이 2020 년에 받았으면 뒤처졌어요)
    rc, go, out, asked = _decide_behind(tmp_path / "older", "", tip)
    assert go == ["catchup=true", "go=true"] and "repos/o/r/actions/runs/903/jobs" in asked and "실행 903" in out
    rc, go, out, _ = _decide_behind(tmp_path / "data_fail", after, tip, data="fail")
    assert (rc, go) == (0, ["go=false"]) and unknown in out
    # 발행한 실행 뒤에는 비교 없이 배포해요 (예전 그대로 · 따라잡는 배포가 아니에요)
    rc, go, out, asked = _decide_behind(tmp_path / "published", before, tip, pushed="success")
    assert (rc, go) == (0, ["go=true"]) and not any("deploy.yml/runs" in a for a in asked)


def test_a_catchup_deploy_always_runs_the_screen_checks():
    # 따라잡는 배포의 데이터는 그 배포의 계기(올린 게 없는 실행)가 검사한 것이 아니에요: 배포 판단의 catchup 이 build job 의
    # DEPLOY_CATCHUP 으로 가고, tools/deploy_check.py need 가 그때는 늘 검사해요 (tests/test_deploy_check.py).
    wf = load("deploy.yml")
    assert wf["jobs"]["decide"]["outputs"]["catchup"] == "${{ steps.when.outputs.catchup }}"
    assert wf["jobs"]["build"]["env"]["DEPLOY_CATCHUP"] == "${{ needs.decide.outputs.catchup == 'true' && '1' || '0' }}"
    run = steps(wf, "decide")[0]["run"]
    # 두 길: 사이트가 뒤처진 따라잡는 배포 · 데이터 실행이 올렸는지 끝내 읽지 못하고 하는 배포 (#226 2차 리뷰) — 둘 다 go=true 바로 앞에
    marks = [m.start() for m in re.finditer(re.escape('echo "catchup=true" >> "$GITHUB_OUTPUT"'), run)]
    assert len(marks) == 2
    for i in marks:
        assert run[i:].split("\n", 2)[1].strip() == 'echo "go=true" >> "$GITHUB_OUTPUT"'


def test_an_unreadable_upload_result_deploys_with_the_screen_checks(tmp_path):
    # #226 2차 리뷰: 'data 브랜치에 올리기' 결과를 끝내 읽지 못해 배포할 때도 (#225) 그 데이터를 계기가 된 실행이 검사했다고 볼 수 없어요
    # (data_bound 가 바로 앞에 발행한 실행의 커밋을 이 실행 것으로 볼 수 있어요) → catchup=true 로 화면 검사를 늘 돌려요
    rc, go, out, n = _decide_jq(tmp_path, ["FAIL"], tries="2")
    assert (rc, go, n) == (0, "go=true", 2)
    assert (tmp_path / "out.txt").read_text().split() == ["catchup=true", "go=true"]
    assert "배포 전 화면 검사를 돌려요" in out


def _fetch_jq():
    """'배포할지 정하기' 가 성공한 배포의 jobs 응답에서 'data 브랜치의 데이터 받기' 가 시작한 시각을 읽는 --jq 필터 (deploy.yml 그대로)."""
    run = steps(load("deploy.yml"), "decide")[0]["run"]
    m = re.search(r'actions/runs/\$run/jobs" \\\n\s*--jq \'([^\']*)\'', run)
    assert m, "jobs 필터를 찾지 못했어요"
    return m.group(1)


def test_deploy_reads_when_the_last_good_deploy_fetched_its_data_with_real_jq(tmp_path):
    # #226 2차 리뷰: 필터를 진짜 jq 로 (실제 jobs 응답 모양: 48118132938 · 48115274977 을 줄인 것), 그리고 필터가 build job 과 그 단계의
    # 실제 이름을 읽는지 — 이름을 바꾸고 필터를 그대로 두면 모든 판단이 '알 수 없음' 이 돼요
    assert subprocess.run(["jq", "--version"], capture_output=True).returncode == 0
    jq = _fetch_jq()
    wf = load("deploy.yml")
    assert wf["jobs"]["build"].get("name", "build") == "build" and 'select(.name == "build"' in jq
    assert "data 브랜치의 데이터 받기" in names(steps(wf, "build")) and 'select(.name == "data 브랜치의 데이터 받기"' in jq
    fetch = {"name": "data 브랜치의 데이터 받기", "status": "completed", "conclusion": "success", "started_at": "2026-12-08T17:26:31Z"}
    setup = {"name": "Set up job", "status": "completed", "conclusion": "success", "started_at": "2026-12-08T17:26:20Z"}
    decide = {"name": "decide", "status": "completed", "conclusion": "success", "steps": [setup]}

    def build(conclusion, stps):
        return {"name": "build", "status": "completed", "conclusion": conclusion, "steps": stps}
    deploy = {"name": "deploy", "status": "completed", "conclusion": "success", "steps": [setup]}
    cases = {
        "deployed": ([decide, build("success", [setup, fetch]), deploy], "2026-12-08T17:26:31Z"),
        "noop": ([decide, build("skipped", []), {**deploy, "conclusion": "skipped", "steps": []}], ""),
        "noop_null_steps": ([decide, {"name": "build", "status": "completed", "conclusion": "skipped", "steps": None}], ""),
        "build_failed_after_fetch": ([decide, build("failure", [setup, fetch])], ""),
        "fetch_skipped": ([decide, build("success", [setup, {**fetch, "conclusion": "skipped"}])], ""),
        "success_no_steps": ([decide, {"name": "build", "status": "completed", "conclusion": "success", "steps": None}], ""),
    }
    for name, (jobs, want) in cases.items():
        f = tmp_path / f"{name}.json"
        f.write_text(json.dumps({"total_count": len(jobs), "jobs": jobs}, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run(["jq", "-r", jq, str(f)], capture_output=True, text=True)
        assert (r.returncode, r.stdout.strip()) == (0, want), (name, r.stderr)


def test_deploy_reads_the_step_that_really_wrote_the_data_branch():
    step = steps(load("deploy.yml"), "decide")[0]["run"]
    upd = load("update-data.yml")
    assert 'select(.name == "update")' in step and "update" in upd["jobs"]
    assert 'select(.name == "data 브랜치에 올리기")' in step
    assert "data 브랜치에 올리기" in names(steps(upd, "update"))


# ── 감시 ──
def test_watchdog_triggers_permissions_and_keepalive():
    wf = load("watchdog.yml")
    on = wf[True]
    crons = [c["cron"] for c in on["schedule"]]
    daily = next(c for c in crons if c.split()[2:] == ["*", "*", "*"])                    # 주말 포함 매일 (healthchecks.io 1일 주기)
    m, h = (int(x) for x in daily.split()[:2])
    assert 15 * 60 + 30 < ((h * 60 + m + 9 * 60) % (24 * 60)) < 18 * 60 and m not in (0, 30)   # 15:30 KST 뒤
    assert len(crons) == 2
    monthly = next(c for c in crons if c.split()[2:] == ["1", "*", "*"])
    assert on["workflow_run"] == {"workflows": ["시세 데이터 갱신", "Deploy"], "types": ["completed"], "branches": ["main"]}
    assert on["workflow_dispatch"]["inputs"]["selftest"]["default"] == "none"
    assert wf["concurrency"] == {"group": "watchdog", "cancel-in-progress": False}
    w, k = wf["jobs"]["watch"], wf["jobs"]["keepalive"]
    assert w["permissions"] == {"contents": "read", "issues": "write", "actions": "read", "pages": "read"}
    assert k["permissions"] == {"actions": "write"}
    assert w["if"] == f"github.event_name != 'schedule' || github.event.schedule != '{monthly}'"
    assert k["if"] == f"github.event_name == 'schedule' && github.event.schedule == '{monthly}'"
    keep = k["steps"][0]["run"]
    assert "update-data.yml watchdog.yml" in keep and "-X PUT" in keep and "/enable" in keep and "exit 1" in keep
    st = steps(wf, "watch")
    n = names(st)
    sleep = st[n.index("Pages 캐시 기다리기 (10분, max-age=600)")]
    assert sleep["run"] == "sleep 600" and "github.event_name == 'workflow_run'" in sleep["if"]
    check = st[n.index("사이트 점검")]
    assert check["run"] == "python3 watchdog.py" and check["env"]["HC_PING_URL"] == "${{ secrets.HC_PING_URL }}"
    assert n.index("지금 점검할지 (데이터 실행 · 배포 뒤)") < n.index("Pages 캐시 기다리기 (10분, max-age=600)") < n.index("사이트 점검")


def test_watchdog_names_match_the_workflows_it_follows():
    import sys
    sys.path.insert(0, ROOT)
    import watchdog as W
    assert load("update-data.yml")["name"] == W.DATA_NAME and load("deploy.yml")["name"] == W.DEPLOY_NAME
    assert W.DRY_MARK in load("update-data.yml")["run-name"]
    assert set(load("deploy.yml")["jobs"]) == {"decide", "build", "deploy"}


# ── 매일 실행 (update-data.yml) ──
# v19.1c (Jack, 2026-11-07): 14:47 KST 재시도를 더해 일곱 번 — 그날 마지막 실행이 앱의 '늦음' 시각(staleAfter)의 기준이에요
SEVEN = ["47 18 * * 1-5", "13 20 * * 1-5", "43 21 * * 1-5", "17 23 * * 1-5", "53 1 * * 1-6", "37 4 * * 1-6", "47 5 * * 1-6"]


def test_daily_run_keeps_its_seven_starts_timer_and_queue():
    wf = load("update-data.yml")
    assert [c["cron"] for c in wf[True]["schedule"]] == SEVEN
    assert wf[True]["workflow_dispatch"]["inputs"]["timer"] == {
        "description": wf[True]["workflow_dispatch"]["inputs"]["timer"]["description"], "type": "boolean", "default": False}
    assert wf["concurrency"] == {"group": "update-data-${{ inputs.dry_run && 'dry' || 'live' }}", "cancel-in-progress": False}
    assert wf["run-name"] == "${{ inputs.dry_run && '시세 데이터 갱신 · 시험 실행' || '시세 데이터 갱신' }}"
    assert wf["permissions"] == {"contents": "write"}


def test_daily_run_gate_comes_before_the_data_branch_and_nothing_writes_main():
    """v17.6 3b: 발행은 'data 브랜치에 올리기' 한 단계뿐이에요 (마지막 단계). main 에 데이터를 커밋하는 단계('커밋 & 푸시')는 없어요.
    3a 의 같은 시험(test_daily_run_gate_comes_before_main_and_data_branch)이 본 것은 그대로 data 단계에서 봐요: 관문 뒤 · 영수증 · main 에서만."""
    st = steps(load("update-data.yml"), "update")
    n = names(st)
    assert "커밋 & 푸시" not in n
    i_gate, i_data = n.index("발행 관문 (validate_data.py)"), n.index("data 브랜치에 올리기")
    assert i_gate < i_data == len(st) - 1
    gate = st[i_gate]["run"].strip().splitlines()
    i_v = next(i for i, ln in enumerate(gate) if ln.strip().startswith("python validate_data.py"))
    i_r = next(i for i, ln in enumerate(gate) if "gate-pass.sha256" in ln)
    assert i_v < i_r == len(gate) - 1                                                         # 영수증은 관문이 통과한 다음 줄에서만
    assert gate[i_r].strip() == 'sha256sum data.json corp.json disc.json macro.json > "$RUNNER_TEMP/gate-pass.sha256"'
    assert "if" not in st[i_gate]
    data_run = st[i_data]["run"]
    assert st[i_data]["if"] == "${{ !inputs.dry_run && steps.hold.outputs.hold != 'true' }}"
    assert data_run.index('sha256sum --quiet --strict -c "$RUNNER_TEMP/gate-pass.sha256"') < data_run.index("push_data_branch.sh")
    assert '[ "$GITHUB_REF" != "refs/heads/main" ]' in data_run and "exit 1" in data_run
    assert data_run.strip().splitlines()[-1].strip() == \
        'bash tools/push_data_branch.sh "$RUNNER_TEMP/gate-pass.sha256" "$RUNNER_TEMP/prev-data.sha"'
    # 이 워크플로 어디에서도 git 으로 커밋 · 푸시하지 않아요 (data 브랜치는 push_data_branch.sh 만 · 그 스크립트는 data 브랜치에만 써요)
    for s_ in st:
        run = s_.get("run") or ""
        for bad in ("git add", "git commit", "git push"):
            assert bad not in run, (s_.get("name"), bad)
    assert sum("push_data_branch.sh" in (s_.get("run") or "") for s_ in st) == 1


def test_daily_run_pins_the_previous_publish_before_collecting():
    """v17.6 3b: 데이터를 모으기 전에 직전 발행본(data 브랜치 끝)을 한 번 받아 커밋을 적어요 ($RUNNER_TEMP/prev-data.sha). 데이터 수집 ·
    발행 판단 · 관문 · data 브랜치 단계가 모두 그 하나를 써요. 그 단계는 토큰을 받지 않고 조건 없이 돌아요 (실패하면 실행이 멈춰요)."""
    st = steps(load("update-data.yml"), "update")
    n = names(st)
    i_prev = n.index("직전 발행본 받기 (data 브랜치 끝 → 작업 폴더)")
    prev = st[i_prev]
    assert prev["run"].strip() == 'bash tools/prev_data.sh "$RUNNER_TEMP/prev-data.sha"'
    assert set(prev) == {"name", "run"}                                                       # if · env(토큰) · continue-on-error 없음
    assert n.index("입력 확인") < i_prev < n.index("DART 캐시 불러오기") < n.index("데이터 수집")
    for name in ("발행 판단 (2차 출처 날 확인 비율 바닥 · 같은 날 다시 발행은 더 나을 때만)", "발행 관문 (validate_data.py)"):
        run = st[n.index(name)]["run"]
        code = "\n".join(ln for ln in run.splitlines() if not ln.strip().startswith("#"))
        assert 'prev=$(cat "$RUNNER_TEMP/prev-data.sha")' in code, name
        assert 'if [ "$prev" != "none" ]; then args="$args --prev-ref $prev"' in code, name
        assert "PREV_REF" not in code and "git " not in code and "HEAD" not in code, name     # 다른 곳에서 직전 발행본을 찾지 않아요
    hold = st[n.index("발행 판단 (2차 출처 날 확인 비율 바닥 · 같은 날 다시 발행은 더 나을 때만)")]["run"]
    assert 'else args="$args --no-prev"; fi' in hold


def test_main_has_no_data_files_and_ignores_them():
    """v17.6 3b: 네 데이터 파일은 main 에 없어요 (data 브랜치에만). 손으로 받아 둔 사본이 실수로 커밋되지 않게 .gitignore 에 있어요."""
    tracked = subprocess.run(["git", "ls-files", "--", "data.json", "corp.json", "disc.json", "macro.json"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.split()
    assert tracked == []
    with open(os.path.join(ROOT, ".gitignore"), encoding="utf-8") as f:
        ign = {ln.strip() for ln in f}
    assert {"/data.json", "/corp.json", "/disc.json", "/macro.json"} <= ign


def test_daily_run_gate_receipt_line_only_runs_after_a_pass(tmp_path):
    """관문 단계의 bash 를 가짜 validate_data.py 로 그대로 돌려요: 관문이 실패하면 영수증이 생기지 않아야 해요.
    v17.6 3b: 직전 발행본은 '직전 발행본 받기' 가 적은 커밋 ($RUNNER_TEMP/prev-data.sha) — 그 기록이 없으면 관문도 영수증도 없어요."""
    gate = next(s for s in steps(load("update-data.yml"), "update") if s.get("name") == "발행 관문 (validate_data.py)")["run"]
    for f in ("data.json", "corp.json", "disc.json", "macro.json"):
        (tmp_path / f).write_text("{}")
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    sha = "ab" * 20
    for rc, prev, boot, want, want_args in ((1, sha, "false", False, None), (0, sha, "false", True, ["validate_data.py", "--prev-ref", sha]),
                                            (0, None, "false", False, None),
                                            (0, "none", "true", True, ["validate_data.py", "--bootstrap"])):
        py = bin_ / "python"
        py.write_text(f'#!/bin/bash\necho "$@" > "{tmp_path}/args.txt"\nexit {rc}\n')
        py.chmod(py.stat().st_mode | stat.S_IEXEC)
        for f in ("gate-pass.sha256", "args.txt", "prev-data.sha"):
            if (tmp_path / f).exists():
                (tmp_path / f).unlink()
        if prev is not None:
            (tmp_path / "prev-data.sha").write_text(prev + "\n")
        rec = tmp_path / "gate-pass.sha256"
        env = {"PATH": f"{bin_}:{os.environ['PATH']}", "RUNNER_TEMP": str(tmp_path), "BOOTSTRAP": boot, "PREV_REF": ""}
        r = subprocess.run(["bash", "-e", "-o", "pipefail", "-c", gate], cwd=tmp_path, env=env, capture_output=True, text=True)
        assert (r.returncode == 0) is want and rec.exists() is want, (rc, prev, r.stdout, r.stderr)
        if prev is None:
            assert not (tmp_path / "args.txt").exists()                                       # 기록이 없으면 관문을 부르지도 않아요
        if want_args:
            assert (tmp_path / "args.txt").read_text().split() == want_args