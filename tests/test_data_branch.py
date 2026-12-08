# -*- coding: utf-8 -*-
"""v17.6 Part 3a: 데이터는 data 브랜치로, 사이트는 배포 workflow 가 만들어요. Part 3b: 데이터는 data 브랜치에만 (main 에는 없어요).

- tools/push_data_branch.sh: 관문 영수증이 맞을 때만, 네 JSON 만 담은 커밋을 data 브랜치에 (처음이면 새로, 강제 푸시 없음).
  3b: 이 실행이 처음에 받은 직전 발행본(prev-data.sha) 위에만 — 그사이 끝이 바뀌었으면 올리지 않아요 (끝은 처음에 한 번, 푸시 바로 전에 한 번 더 봐요)
- tools/prev_data.sh (3b): 실행 처음에 data 브랜치 끝을 받아 네 파일을 작업 폴더에 놓고 그 커밋을 적어요 (없으면 bootstrap 이 아닌 한 멈춰요)
- tools/assemble_site.py: main 의 파일(점 파일 빼고) + data 브랜치의 네 JSON (main 의 JSON 은 절대 안 써요)
- tools/build_tag.py: 배포할 때만 <head> 에 빌드 표시 (BAEPSAE_BUILD 가 없으면 아무것도 안 바뀌어요)
- already_published.py: data 브랜치의 발행본만 봐요. 그 브랜치가 없으면 '발행 안 됨' (크게 남겨요 · 3a 때는 main 을 봤어요)
진짜 git 저장소(임시 폴더, 원격은 bare 저장소)로 돌려 봐요.
"""
import json
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import already_published as A      # noqa: E402
import build_tag as BT             # noqa: E402

PUSH = os.path.join(ROOT, "tools", "push_data_branch.sh")
PREV = os.path.join(ROOT, "tools", "prev_data.sh")
ASSEMBLE = os.path.join(ROOT, "tools", "assemble_site.py")
FILES = ("data.json", "corp.json", "disc.json", "macro.json")
ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
       "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def git(cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=ENV)
    if check and r.returncode != 0:
        raise AssertionError(r.stdout + r.stderr)
    return r.stdout.strip()


@pytest.fixture
def repo(tmp_path):
    """main 이 있는 작업 저장소와 그 원격(bare). 네 JSON 은 관문을 통과한 것처럼 영수증과 함께 놓여요."""
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    git(tmp_path, "init", "-q", "-b", "main", str(work))
    (work / "src").mkdir()
    (work / "src" / "a.js").write_text("code")
    (work / ".github").mkdir()
    (work / ".github" / "w.yml").write_text("x")
    (work / ".gitignore").write_text("dist/\n")
    for f in FILES:
        (work / f).write_text(json.dumps({"from": "main", "f": f}))
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "main")
    git(work, "remote", "add", "origin", str(origin))
    git(work, "push", "-q", "origin", "main")
    return work, origin, tmp_path / "gate-pass.sha256"


def write_data(work, tag):
    for f in FILES:
        (work / f).write_text(json.dumps({"from": "gate", "tag": tag, "f": f}))


def receipt(work, path):
    out = subprocess.run(["sha256sum", *FILES], cwd=work, capture_output=True, text=True, check=True).stdout
    path.write_text(out)


def push(work, rec, parent=None):
    """push_data_branch.sh 를 돌려요. parent: 직전 발행본 기록에 적을 것 — 주지 않으면 '직전 발행본 받기' 처럼 지금의 data 브랜치 끝
    (없으면 'none'). 기록은 영수증 옆 prev-data.sha (v17.6 3b)."""
    pf = rec.parent / "prev-data.sha"
    if parent is None:
        lines = git(work, "ls-remote", "origin", "refs/heads/data", check=False).splitlines()
        parent = next((ln.split("\t")[0] for ln in lines if ln.split("\t")[-1] == "refs/heads/data"), "none")
    pf.write_text(parent if parent.endswith("\n") or parent == "" else parent + "\n")
    return subprocess.run(["bash", PUSH, str(rec), str(pf)], cwd=work, capture_output=True, text=True, env=ENV)


def data_tip(origin):
    return git(origin, "rev-parse", "--verify", "-q", "refs/heads/data", check=False)


def test_first_publish_creates_the_data_branch_with_only_the_four_files(repo):
    work, origin, rec = repo
    head = git(work, "rev-parse", "HEAD")
    write_data(work, 1)
    receipt(work, rec)
    r = push(work, rec)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "처음 만들어요" in r.stdout and "::notice title=data 브랜치 처음 만듦::" in r.stdout
    tip = data_tip(origin)
    assert tip and git(origin, "ls-tree", "--name-only", tip).split() == sorted(FILES)          # 코드 없음
    assert git(origin, "rev-list", "--count", tip) == "1"                                         # main 과 이어지지 않은 첫 커밋
    assert json.loads(git(origin, "show", f"{tip}:data.json")) == {"from": "gate", "tag": 1, "f": "data.json"}
    assert git(work, "rev-parse", "HEAD") == head and git(work, "rev-parse", "--abbrev-ref", "HEAD") == "main"  # 작업 브랜치 그대로


def test_next_publish_adds_one_commit_and_unchanged_data_adds_none(repo):
    work, origin, rec = repo
    write_data(work, 1)
    receipt(work, rec)
    assert push(work, rec).returncode == 0
    first = data_tip(origin)
    write_data(work, 2)
    receipt(work, rec)
    assert push(work, rec).returncode == 0
    second = data_tip(origin)
    assert second != first and git(origin, "rev-parse", f"{second}^") == first
    assert json.loads(git(origin, "show", f"{second}:corp.json"))["tag"] == 2
    r = push(work, rec)
    assert r.returncode == 0 and "바뀐 것이 없어요" in r.stdout and data_tip(origin) == second


@pytest.mark.parametrize("how", ["no-receipt", "changed-after-gate", "receipt-missing-a-file", "empty-receipt"])
def test_data_branch_is_never_written_without_a_matching_gate_receipt(repo, how):
    work, origin, rec = repo
    write_data(work, 1)
    if how != "no-receipt":
        receipt(work, rec)
    if how == "changed-after-gate":
        (work / "data.json").write_text(json.dumps({"from": "nobody checked this"}))
    if how == "receipt-missing-a-file":
        rec.write_text("\n".join(ln for ln in rec.read_text().splitlines() if "macro.json" not in ln) + "\n")
    if how == "empty-receipt":
        rec.write_text("")
    r = push(work, rec)
    assert r.returncode != 0 and "올리지 않아요" in r.stdout
    assert not data_tip(origin)


def test_push_never_forces():
    text = open(PUSH, encoding="utf-8").read()
    pushes = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("git push")]
    assert pushes == ['git push "$REMOTE" "$commit:refs/heads/$BRANCH"']
    assert "--force" not in text and "-f " not in text and "|| true" not in text


def test_a_branch_merely_ending_in_data_is_not_the_data_branch(repo):
    """원격에 claude/x/data 만 있으면 data 브랜치는 없는 거예요 → 새로 만들어요 (그 브랜치 위에 쌓지 않아요)."""
    work, origin, rec = repo
    git(work, "push", "-q", "origin", "main:refs/heads/claude/x/data")
    write_data(work, 3)
    receipt(work, rec)
    r = push(work, rec)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "처음 만들어요" in r.stdout
    tip = data_tip(origin)
    assert tip and git(origin, "rev-list", "--count", tip) == "1"
    assert git(origin, "rev-parse", "refs/heads/claude/x/data") == git(work, "rev-parse", "main")    # 그 브랜치는 그대로


def test_a_remote_that_cannot_be_asked_stops_the_push(repo, tmp_path):
    work, origin, rec = repo
    write_data(work, 1)
    receipt(work, rec)
    git(work, "remote", "set-url", "origin", str(tmp_path / "nowhere.git"))
    r = push(work, rec)
    assert r.returncode != 0 and "확인하지 못했어요" in r.stdout


# ── v17.6 3b: 이 실행이 비교한 직전 발행본 위에만 올려요 ──
def test_push_goes_only_on_top_of_the_publish_this_run_compared_with(repo):
    """관문 · 발행 판단은 실행 처음에 받은 data 브랜치 끝과 비교했어요. 그사이 끝이 바뀌었으면 (다른 실행 · 손으로 되돌림) 올리지 않아요."""
    work, origin, rec = repo
    write_data(work, 1)
    receipt(work, rec)
    assert push(work, rec).returncode == 0
    first = data_tip(origin)
    write_data(work, 2)
    receipt(work, rec)
    assert push(work, rec, parent=first).returncode == 0                          # 받은 끝 그대로 → 올려요
    second = data_tip(origin)
    assert git(origin, "rev-parse", f"{second}^") == first
    write_data(work, 3)
    receipt(work, rec)
    r = push(work, rec, parent=first)                                             # 이 실행은 first 와 비교했는데 끝은 second
    assert r.returncode != 0 and "data 브랜치 끝이 이 실행이 비교한 직전 발행본과 달라요" in r.stdout, r.stdout + r.stderr
    assert "::error title=data 브랜치에 올리지 않음::" in r.stdout
    assert data_tip(origin) == second
    git(work, "push", "-q", "-f", "origin", f"{first}:refs/heads/data")          # 손으로 되돌림 (사람이 하는 일 · 스크립트는 강제 푸시 안 해요)
    r = push(work, rec, parent=second)
    assert r.returncode != 0 and data_tip(origin) == first
    r = push(work, rec, parent=first)
    assert r.returncode == 0 and git(origin, "rev-parse", f"{data_tip(origin)}^") == first
    assert json.loads(git(origin, "show", f"{data_tip(origin)}:data.json"))["tag"] == 3


def test_a_run_without_a_previous_publish_never_writes_over_a_data_branch(repo):
    """'none' (bootstrap · data 브랜치가 없던 실행) 인데 그사이 data 브랜치가 생겼으면 올리지 않아요 (그 발행본과 비교한 적이 없어요)."""
    work, origin, rec = repo
    write_data(work, 1)
    receipt(work, rec)
    assert push(work, rec, parent="none").returncode == 0                         # 정말 없을 때만 처음 만들어요
    tip = data_tip(origin)
    write_data(work, 2)
    receipt(work, rec)
    r = push(work, rec, parent="none")
    assert r.returncode != 0 and "그사이 data 브랜치가 생겼어요" in r.stdout and data_tip(origin) == tip


@pytest.mark.parametrize("history", ["shallow", "full"])
@pytest.mark.parametrize("how", ["older", "deleted", "created"])
def test_push_checks_the_tip_again_right_before_pushing(repo, tmp_path, how, history):
    """#222 리뷰: 끝은 처음에 한 번 보고, 커밋을 만든 뒤 푸시 바로 전에 한 번 더 봐요. 그 몇 초 사이에 누가 data 브랜치를 더 오래된 커밋으로
    되돌렸거나 (강제 · older) 지웠으면 (deleted) 오늘 커밋은 빨리 감기 · 새로 만들기예요. 'none' (bootstrap) 실행인데 그사이 data 브랜치가
    생겼으면 (created) 같은 말로 멈춰요. 가짜 git 이 첫 확인을 지나 커밋을 만드는 순간 원격의 data 브랜치를 바꿔요.
    history: shallow = 스크립트 그대로 (--depth=1 로 받아요 · 매일 실행처럼 얕은 저장소), full = 전체 기록이 있는 저장소 (가짜 git 이
    --depth=1 을 빼요) — 그러면 git 은 older · deleted 를 그대로 받아들여요 (이 확인이 없으면 되돌린 데이터 대신 오늘 파일이 올라가요).
    어느 쪽이든 스크립트가 크게 멈추고 아무것도 올라가지 않아야 해요 (끝은 바뀐 그대로 · 만든 커밋은 원격에 없음)."""
    work, origin, rec = repo
    real = shutil.which("git")
    armed, made = tmp_path / "armed", tmp_path / "made.txt"
    shim_dir = tmp_path / "shim"
    shim_dir.mkdir()
    shim = shim_dir / "git"
    shim.write_text(f"""#!/bin/bash
args=()
for a in "$@"; do
  if [ "{history}" = full ] && [ "$a" = "--depth=1" ]; then continue; fi
  args+=("$a")
done
if [ "$1" = "commit-tree" ] && [ -e "{armed}" ]; then
  out=$("{real}" "${{args[@]}}") || exit $?
  echo "$out" > "{made}"
  bash "{armed}"                         # 그사이 누가 원격의 data 브랜치를 바꿔요
  echo "$out"
  exit 0
fi
exec "{real}" "${{args[@]}}"
""")
    shim.chmod(0o755)
    env = {**ENV, "PATH": f"{shim_dir}:{os.environ['PATH']}"}
    pf = rec.parent / "prev-data.sha"

    def run(parent):
        pf.write_text(parent + "\n")
        return subprocess.run(["bash", PUSH, str(rec), str(pf)], cwd=work, capture_output=True, text=True, env=env)

    if how == "created":
        parent, moved_to = "none", git(work, "rev-parse", "main")
    else:
        write_data(work, 1)
        receipt(work, rec)
        assert run("none").returncode == 0
        first = data_tip(origin)
        write_data(work, 2)
        receipt(work, rec)
        assert run(first).returncode == 0
        parent, moved_to = data_tip(origin), (first if how == "older" else "")
        assert git(origin, "rev-parse", f"{parent}^") == first                   # older: first 위로는 오늘 커밋이 빨리 감기예요
    shallow = git(work, "rev-parse", "--is-shallow-repository")
    assert shallow == ("true" if history == "shallow" and how != "created" else "false")
    write_data(work, 3)
    receipt(work, rec)
    armed.write_text(f'"{real}" --git-dir="{origin}" update-ref refs/heads/data {moved_to}' if moved_to
                     else f'"{real}" --git-dir="{origin}" update-ref -d refs/heads/data')
    r = run(parent)
    assert made.exists(), r.stdout + r.stderr                                    # 첫 확인을 지나 커밋까지 만들었어요
    if how == "created":
        assert "처음 만들어요" in r.stdout
    else:
        assert f"· data 브랜치 끝: {parent[:7]} (이 실행이 비교한 직전 발행본 그대로)" in r.stdout
    assert r.returncode != 0, r.stdout + r.stderr
    assert "올리기 바로 전에 data 브랜치 끝을 다시 봤더니 처음 확인한 것과 달라요" in r.stdout
    assert ("그사이 data 브랜치가 생겼어요" if how == "created" else "data 브랜치 끝이 이 실행이 비교한 직전 발행본과 달라요") in r.stdout
    assert "::error title=data 브랜치에 올리지 않음::" in r.stdout and "data 브랜치에 올렸어요" not in r.stdout
    assert data_tip(origin) == moved_to                                          # 바뀐 그대로 (되돌린 것 위에 아무것도 안 올라가요)
    mine = made.read_text().strip()
    assert len(mine) == 40 and subprocess.run(["git", "cat-file", "-e", mine], cwd=origin, env=ENV).returncode != 0
    if how == "older":
        assert json.loads(git(origin, "show", f"{moved_to}:data.json"))["tag"] == 1


@pytest.mark.parametrize("bad", ["", "\n", "abc\n", ("a" * 39) + "\n", ("A" * 40) + "\n", ("a" * 40) + "\n" + ("b" * 40) + "\n",
                                 "None\n", " none\n", "missing"])
def test_push_needs_a_readable_record_of_the_previous_publish(repo, bad):
    """기록이 없거나 · 비었거나 · 40자 해시('none') 한 줄이 아니면 아무것도 올리지 않아요 (처음 만들지도 않아요)."""
    work, origin, rec = repo
    write_data(work, 1)
    receipt(work, rec)
    pf = rec.parent / "prev-data.sha"
    if bad == "missing":
        r = subprocess.run(["bash", PUSH, str(rec), str(pf) + ".없음"], cwd=work, capture_output=True, text=True, env=ENV)
    else:
        pf.write_text(bad)
        r = subprocess.run(["bash", PUSH, str(rec), str(pf)], cwd=work, capture_output=True, text=True, env=ENV)
    assert r.returncode != 0 and "올리지 않아요" in r.stdout, (bad, r.stdout, r.stderr)
    assert not data_tip(origin)
    r = subprocess.run(["bash", PUSH, str(rec)], cwd=work, capture_output=True, text=True, env=ENV)  # 기록 경로를 주지 않으면 멈춰요
    assert r.returncode != 0 and not data_tip(origin)


# ── v17.6 3b: 직전 발행본 받기 (tools/prev_data.sh) ──
@pytest.fixture
def remote(tmp_path):
    """원격(bare): main 은 코드만, data 브랜치는 네 파일의 발행본 두 개. 작업 폴더는 main 을 받은 것 (데이터 파일 없음)."""
    origin, seed, work = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "work"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    git(tmp_path, "init", "-q", "-b", "main", str(seed))
    (seed / "a.js").write_text("code")
    git(seed, "add", "a.js")
    git(seed, "commit", "-q", "-m", "code")
    git(seed, "remote", "add", "origin", str(origin))
    git(seed, "push", "-q", "origin", "main")
    tips = []
    for tag in (1, 2):
        git(seed, "checkout", "-q", "--orphan", f"d{tag}") if tag == 1 else git(seed, "checkout", "-q", "d1")
        git(seed, "rm", "-rqf", "--cached", ".", check=False)
        for f in FILES:
            (seed / f).write_text(json.dumps({"pub": tag, "f": f}))
        git(seed, "add", *FILES)
        git(seed, "commit", "-q", "-m", f"pub {tag}")
        tips.append(git(seed, "rev-parse", "HEAD"))
    git(seed, "push", "-q", "origin", f"{tips[1]}:refs/heads/data")
    git(tmp_path, "clone", "-q", "-b", "main", str(origin), str(work))
    return work, origin, tips, tmp_path / "prev-data.sha"


def prev(work, out, **env):
    bin_ = out.parent / "bin"
    bin_.mkdir(exist_ok=True)
    sl = bin_ / "sleep"                                                           # 다시 해 보기 전에 쉬는 시간은 시험에서 건너뛰어요
    sl.write_text(f'#!/bin/bash\necho "$1" >> "{out.parent}/slept.txt"\n')
    sl.chmod(0o755)
    e = {**ENV, "PATH": f"{bin_}:{os.environ['PATH']}", "BOOTSTRAP": "", "PREV_REF": "", "GITHUB_OUTPUT": str(out.parent / "gh-out.txt"), **env}
    for k in ("DATA_REMOTE", "DATA_BRANCH"):
        e.pop(k, None)
    return subprocess.run(["bash", PREV, str(out)], cwd=work, capture_output=True, text=True, env=e)


def test_prev_data_puts_the_data_branch_tip_in_the_workspace_and_records_it(remote):
    work, origin, tips, out = remote
    assert not any((work / f).exists() for f in FILES)                            # main 에는 데이터가 없어요
    r = prev(work, out)
    assert r.returncode == 0, r.stdout + r.stderr
    assert out.read_text() == tips[1] + "\n"
    assert f"sha={tips[1]}" in (out.parent / "gh-out.txt").read_text()
    for f in FILES:
        assert json.loads((work / f).read_text()) == {"pub": 2, "f": f}
    assert git(work, "status", "--porcelain", "--untracked-files=no") == ""      # 커밋 · 브랜치 그대로 (작업 폴더에 파일만)
    assert git(work, "rev-parse", "--abbrev-ref", "HEAD") == "main"
    # 작업 폴더에 다른 파일이 있으면 (main 에 데이터가 다시 들어왔거나 남은 파일) 크게 남기고 data 브랜치 끝의 것으로 바꿔요
    (work / "data.json").write_text('{"stale": true}')
    r = prev(work, out)
    assert r.returncode == 0 and "작업 폴더에 data.json 가 이미 있어요" in r.stdout
    assert json.loads((work / "data.json").read_text()) == {"pub": 2, "f": "data.json"}


def test_prev_data_stops_without_a_data_branch_unless_bootstrap(remote):
    work, origin, tips, out = remote
    git(work, "push", "-q", "origin", ":refs/heads/data")
    git(work, "push", "-q", "origin", "main:refs/heads/claude/x/data")             # 이름이 data 로 끝나는 다른 브랜치는 data 브랜치가 아니에요
    (work / "data.json").write_text('{"left": true}')
    r = prev(work, out)
    assert r.returncode != 0 and "::error title=직전 발행본 없음::" in r.stdout and "data 브랜치가 없어요" in r.stdout
    assert not out.exists()                                                       # 기록이 없으면 뒤의 단계가 모두 멈춰요
    r = prev(work, out, BOOTSTRAP="true")
    assert r.returncode == 0 and out.read_text() == "none\n", r.stdout + r.stderr
    assert "::warning title=직전 발행본 없이 실행 (bootstrap)::" in r.stdout
    assert not any((work / f).exists() for f in FILES)                            # 직전 발행본이 아닌 파일은 지워요


def test_prev_data_stops_when_the_tip_lacks_a_file_unless_bootstrap(remote, tmp_path):
    work, origin, tips, out = remote
    seed = tmp_path / "seed"
    git(seed, "rm", "-q", "disc.json")
    git(seed, "commit", "-q", "-m", "disc 없음")
    git(seed, "push", "-q", "origin", "HEAD:refs/heads/data")
    r = prev(work, out)
    assert r.returncode != 0 and "disc.json 가 없어요" in r.stdout and "::error title=직전 발행본 없음::" in r.stdout and not out.exists()
    r = prev(work, out, BOOTSTRAP="true")
    assert r.returncode == 0 and out.read_text().strip() == git(seed, "rev-parse", "HEAD")
    assert "::warning title=직전 발행본 일부 없음 (bootstrap)::" in r.stdout
    assert not (work / "disc.json").exists() and (work / "data.json").exists()
    (seed / "corp.json").write_text("")                                           # 빈 파일도 직전 발행본이 아니에요
    (seed / "disc.json").write_text("{}")
    git(seed, "add", "corp.json", "disc.json")
    git(seed, "commit", "-q", "-m", "빈 corp")
    git(seed, "push", "-q", "origin", "HEAD:refs/heads/data")
    r = prev(work, out)
    assert r.returncode != 0 and "corp.json 가 비어 있어요" in r.stdout and not out.exists()


def test_prev_data_uses_the_test_compare_commit_when_given(remote):
    work, origin, tips, out = remote
    r = prev(work, out, PREV_REF=tips[0])                                         # 시험 실행: data 브랜치 끝 대신 그 커밋
    assert r.returncode == 0, r.stdout + r.stderr
    assert out.read_text() == tips[0] + "\n" and json.loads((work / "macro.json").read_text())["pub"] == 1
    r = prev(work, out, PREV_REF="f" * 40)                                        # 받지 못하면 멈춰요 (세 번 해 보고)
    assert r.returncode != 0 and not out.exists()
    assert (out.parent / "slept.txt").read_text().split() == ["5", "10"]


def test_prev_data_stops_when_the_remote_cannot_be_read(remote, tmp_path):
    work, origin, tips, out = remote
    git(work, "remote", "set-url", "origin", str(tmp_path / "없는 곳.git"))
    r = prev(work, out)
    assert r.returncode != 0 and "세 번 다 확인하지 못했어요" in r.stdout and not out.exists()
    assert not any((work / f).exists() for f in FILES)


def test_prev_data_never_writes_to_git_and_never_takes_a_token():
    text = open(PREV, encoding="utf-8").read()
    code = "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))
    for bad in ("git push", "git commit", "git add", "git checkout", "git reset", "GITHUB_TOKEN", "extraheader", "|| true", "set +e"):
        assert bad not in code, bad
    assert "set -euo pipefail" in code


def test_fetch_data_stops_a_daily_run_that_has_no_previous_publish(tmp_path, monkeypatch, capsys):
    """v17.6 3b: 매일 실행에서 직전 발행본 파일이 작업 폴더에 없으면 데이터를 받기 전에 멈춰요 (bootstrap 만 예외 · 크게).
    예: 병합 전에 만들어진 실행이 예전 워크플로로 새 main 을 받으면 '직전 발행본 받기' 단계가 없어요."""
    import fetch_data as F
    monkeypatch.chdir(tmp_path)
    daily = {"GITHUB_WORKFLOW": F.DAILY_WORKFLOW}
    assert F.DAILY_WORKFLOW == "시세 데이터 갱신"
    with open(os.path.join(ROOT, ".github", "workflows", "update-data.yml"), encoding="utf-8") as f:
        assert f.readline().strip() == f"name: {F.DAILY_WORKFLOW}"                 # 이름이 바뀌면 검사가 조용히 꺼지지 않게
    with pytest.raises(RuntimeError, match="직전 발행본 파일이 작업 폴더에 없어요"):
        F.prev_files_guard(daily)
    for f in FILES[:3]:
        (tmp_path / f).write_text("{}")
    with pytest.raises(RuntimeError, match="macro.json"):
        F.prev_files_guard(daily)
    assert F.prev_files_guard({**daily, "BOOTSTRAP": "true"}) == ["macro.json"]
    assert "bootstrap: 직전 발행본 파일 1개 없이" in capsys.readouterr().out
    (tmp_path / "macro.json").write_text("{}")
    assert F.prev_files_guard(daily) == []
    for f in FILES:
        (tmp_path / f).unlink()
    assert F.prev_files_guard({"GITHUB_WORKFLOW": "ci"}) == [] and F.prev_files_guard({}) == []   # 손 실행 · 시험은 받지 않아요
    # main() 이 데이터를 받기 전에 (읽기 · DART · 다운로드 전에) 이 검사를 해요
    monkeypatch.setenv("GITHUB_WORKFLOW", F.DAILY_WORKFLOW)
    for k in ("GITHUB_REF", "BAEPSAE_SELFTEST", "SAMPLE_KR", "BOOTSTRAP", "DRY_RUN"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("DART_MODE", "cache")
    monkeypatch.setattr(F, "read_prev_data", lambda *a, **k: (_ for _ in ()).throw(AssertionError("검사 전에 읽었어요")))
    with pytest.raises(RuntimeError, match="직전 발행본 파일이 작업 폴더에 없어요"):
        F.main()


# ── 사이트 폴더 ──
def test_site_takes_data_only_from_the_data_branch(repo, tmp_path):
    work, origin, rec = repo
    write_data(work, 7)
    receipt(work, rec)
    assert push(work, rec).returncode == 0
    for f in FILES:                                   # 작업 폴더의 JSON 은 main 의 것으로 되돌려요
        git(work, "checkout", "--", f)
    git(work, "fetch", "-q", "origin", "+refs/heads/data:refs/remotes/origin/data")
    out = tmp_path / "_site"
    r = subprocess.run([sys.executable, ASSEMBLE, str(out), "origin/data"], cwd=work, capture_output=True, text=True, env=ENV)
    assert r.returncode == 0, r.stdout + r.stderr
    got = sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file())
    assert got == sorted(["src/a.js", *FILES])                                   # 점 파일(.github · .gitignore) 없음
    for f in FILES:
        assert json.loads((out / f).read_text())["tag"] == 7                       # main 의 JSON 이 아니에요


def site_with_docs(work, rec):
    """data 브랜치에 데이터를 올리고, main 에 docs/ 같은 파일들을 더해요 (Jack 2026-11-06: docs/ 는 사이트에 올리지 않아요)."""
    write_data(work, 3)
    receipt(work, rec)
    assert push(work, rec).returncode == 0
    for f in FILES:
        git(work, "checkout", "--", f)
    for rel in ("docs/a.png", "docs/design/b.md", "Docs/c.txt", "x/docs/d.js", "docs.js"):
        (work / rel).parent.mkdir(parents=True, exist_ok=True)
        (work / rel).write_text("x")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "docs")
    git(work, "fetch", "-q", "origin", "+refs/heads/data:refs/remotes/origin/data")


def test_site_leaves_out_docs_in_any_letter_case(repo, tmp_path):
    work, origin, rec = repo
    site_with_docs(work, rec)
    out = tmp_path / "_site"
    r = subprocess.run([sys.executable, ASSEMBLE, str(out), "origin/data"], cwd=work, capture_output=True, text=True, env=ENV)
    assert r.returncode == 0, r.stdout + r.stderr
    got = sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file())
    assert got == sorted(["src/a.js", "x/docs/d.js", "docs.js", *FILES])          # 맨 위 docs/ · Docs/ 만 빠져요
    assert "docs/ 의 파일 3개는 올리지 않아요" in r.stdout


def test_site_stops_if_docs_gets_in_anyway(repo, tmp_path, monkeypatch):
    import assemble_site as AS
    work, origin, rec = repo
    site_with_docs(work, rec)
    monkeypatch.setattr(AS, "site_files", lambda paths: [p for p in paths if not p.startswith(".") and p not in FILES])
    with pytest.raises(SystemExit, match="docs/ 가 들어갔어요"):
        AS.assemble(str(work), str(tmp_path / "_site"), "origin/data")


def test_site_refuses_a_data_ref_without_the_four_files(repo, tmp_path):
    work, origin, rec = repo
    out = tmp_path / "_site"
    git(work, "checkout", "-q", "--orphan", "half")
    git(work, "rm", "-rq", "--cached", ".")
    (work / "data.json").write_text("{}")
    git(work, "add", "data.json")
    git(work, "commit", "-q", "-m", "half")
    r = subprocess.run([sys.executable, ASSEMBLE, str(out), "half"], cwd=work, capture_output=True, text=True, env=ENV)
    assert r.returncode != 0 and "corp.json" in (r.stdout + r.stderr)


# ── 빌드 표시 ──
HTML = '<!DOCTYPE html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n<title>x</title>\n</head>\n<body>s</body></html>'


def test_build_tag_only_when_asked(tmp_path, monkeypatch):
    p = tmp_path / "p.html"
    p.write_text(HTML)
    monkeypatch.delenv("BAEPSAE_BUILD", raising=False)
    assert BT.main([str(p)]) == 0 and p.read_text() == HTML                      # 커밋하는 빌드는 그대로
    monkeypatch.setenv("BAEPSAE_BUILD", "c" * 40)
    BT.main([str(p)])
    assert p.read_text() == HTML.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="baepsae-build" content="' + "c" * 40 + '">')
    with pytest.raises(SystemExit):
        BT.main([str(p)])                                                        # 두 번 달지 않아요
    with pytest.raises(SystemExit):
        BT.tag(HTML, "main")                                                     # 커밋 해시만
    with pytest.raises(SystemExit):
        BT.tag("<html><body>no head</body></html>", "c" * 40)


def test_every_build_script_tags_every_page_it_writes():
    want = {"build.sh": "python3 tools/build_tag.py baepsae.html",
            "build-app.sh": 'python3 tools/build_tag.py "$OUT/app.html" "$OUT/app-preview.html"',
            "build-styleguide.sh": "python3 tools/build_tag.py styleguide.html"}
    for f, line in want.items():
        text = open(os.path.join(ROOT, f), encoding="utf-8").read()
        assert text.rstrip().splitlines()[-1] == line, f                           # 페이지를 다 쓴 뒤 마지막 줄


def test_real_pages_take_the_tag_right_after_charset():
    for f in ("baepsae.html", "app.html", "app-preview.html", "styleguide.html"):
        html = open(os.path.join(ROOT, f), encoding="utf-8").read()
        assert 'name="baepsae-build"' not in html, f                               # 커밋한 페이지에는 없어요
        out = BT.tag(html, "d" * 40)
        assert out.count('name="baepsae-build"') == 1 and out.index("baepsae-build") < out.index("</head>")


# ── already_published: data 브랜치 ──
class Done:
    def __init__(self, rc=0, out=b""):
        self.returncode, self.stdout = rc, out


def fake_git(heads=("data",), ls_rc=0, show=None, fail_show=False):
    """heads: 원격에 있는 브랜치 이름들 (ls-remote 는 끝부분을 맞추니 'x/data' 도 나와요)."""
    seen = []

    def run(cmd, **kw):
        seen.append(cmd)
        if cmd[:2] == ["git", "ls-remote"]:
            out = "".join(f"{'a' * 40}\trefs/heads/{h}\n" for h in heads if h == "data" or h.endswith("/data"))
            return Done(ls_rc, out.encode())
        if cmd[:2] == ["git", "show"]:
            if fail_show:
                raise subprocess.CalledProcessError(128, cmd)
            return Done(0, json.dumps(show).encode())
        return Done(0)
    run.seen = seen
    return run


def test_already_published_reads_the_data_branch():
    run = fake_git(("data",), show={"pxDate": "2026-11-04", "usPxDate": "2026-11-04"})
    assert A.read_published(run) == {"pxDate": "2026-11-04", "usPxDate": "2026-11-04"}
    assert run.seen[0] == ["git", "ls-remote", "origin", "refs/heads/data"]
    assert ["git", "fetch", "--depth=1", "origin", "+refs/heads/data:refs/remotes/origin/data"] in run.seen
    assert run.seen[-1] == ["git", "show", "origin/data:data.json"]
    assert A.main.__defaults__[1] is A.read_published                         # 정해진 시각 실행이 쓰는 기본값


def test_already_published_never_reads_main_when_the_branch_is_missing(capsys):
    """v17.6 3b: main 에는 데이터가 없어요 → data 브랜치가 없으면 '발행 안 됨' (= 실행 · 크게 남겨요). 3a 의 시험
    (test_already_published_falls_back_to_main_only_when_the_branch_is_missing) 은 그때 main 의 data.json 을 봤어요."""
    assert not hasattr(A, "read_main")
    run = fake_git(())
    assert A.read_published(run) is None
    assert "data 브랜치가 없어요 → 발행 안 됨으로 봐요" in capsys.readouterr().out
    assert not any("main" in " ".join(c) for c in run.seen)                  # main 을 받지도 읽지도 않아요
    run = fake_git(("claude/data",))
    assert A.read_published(run) is None                                     # 다른 브랜치의 '…/data' 는 data 가 아니에요
    assert not any("main" in " ".join(c) for c in run.seen)
    assert A.read_published(fake_git(ls_rc=128)) is None                     # 물어보지 못하면 '발행 안 됨' (= 실행)
    assert A.read_published(fake_git(fail_show=True)) is None
