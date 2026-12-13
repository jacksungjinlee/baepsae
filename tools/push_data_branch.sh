#!/bin/bash
# v17.6 Part 3a: 발행 관문(validate_data.py)을 통과한 네 JSON 을 data 브랜치에 올려요. 사이트 배포(deploy.yml)가 여기서 가져가요.
#
#   bash tools/push_data_branch.sh RECEIPT PARENT
#
# - RECEIPT: 관문 단계가 PASS 한 뒤에만 쓰는 sha256 영수증(네 파일). 없거나, 네 파일이 다 없거나, 파일이 영수증과 다르면
#   아무것도 올리지 않고 멈춰요 (관문을 거치지 않은 데이터는 data 브랜치에 절대 들어가지 않아요).
# - PARENT (v17.6 Part 3b): 이 실행이 처음에 받은 직전 발행본의 커밋을 적은 파일 (tools/prev_data.sh 의 OUT — 40자 해시, 또는
#   직전 발행본 없이 간 bootstrap 이면 'none'). 관문 · 발행 판단은 그 커밋과 비교했어요. 그래서 그 커밋 위에만 올려요:
#   지금 data 브랜치 끝이 그 커밋이 아니면 (그사이 누가 올렸거나 되돌렸어요) 아무것도 올리지 않고 멈춰요 — 오늘 파일은 지금의 끝과
#   비교한 적이 없어요. 'none' 이면 data 브랜치가 아직 없어야 해요. 다음 실행이 지금의 끝과 비교해서 다시 해요.
# - data 브랜치의 커밋에는 이 네 파일만 들어 있어요 (코드 없음). 그 부모 위에 커밋 하나를 더하고, 부모가 없으면(bootstrap · 첫 발행)
#   네 파일만 담은 첫 커밋으로 새로 만들어요. 바뀐 것이 없으면 커밋하지 않아요.
# - 강제 푸시는 하지 않아요. 확인한 뒤 푸시하기 전에 누가 먼저 올렸으면 푸시가 거절되고 실행이 빨갛게 끝나요 (사이트는 그대로예요).
#   끝은 처음에 한 번, 그리고 푸시 바로 전에 한 번 더 봐요 (#222 리뷰): 그사이 누가 data 브랜치를 더 오래된 커밋으로 되돌렸거나 지웠으면
#   오늘 커밋은 빨리 감기(지웠으면 새로 만들기)라 거절되지 않으니까요. 두 번 다 비교한 끝이어야 올려요. 두 번째 확인과 푸시 사이의 아주
#   짧은 틈까지는 막지 못해요 — 그래서 data 브랜치는 강제 푸시 · reset 이 아니라 되돌리는 커밋으로만 되돌려요 (docs/RUNBOOK.md 'Roll back').
# - 작업 폴더·현재 브랜치는 건드리지 않아요 (git 의 저수준 명령으로 커밋을 직접 만들어요).
set -euo pipefail

RECEIPT="${1:?관문 영수증 파일 경로가 필요해요}"
PARENT_FILE="${2:?직전 발행본 커밋을 적은 파일 경로가 필요해요 (tools/prev_data.sh)}"
REMOTE="${DATA_REMOTE:-origin}"
BRANCH="${DATA_BRANCH:-data}"
FILES=(corp.json data.json disc.json macro.json)

if [ ! -s "$RECEIPT" ]; then
  echo "!! 발행 관문 영수증이 없어요 ($RECEIPT) → data 브랜치에 올리지 않아요"
  exit 1
fi
listed=$(awk '{ sub(/^\*/, "", $2); print $2 }' "$RECEIPT" | sort | tr '\n' ' ')
if [ "$listed" != "corp.json data.json disc.json macro.json " ]; then
  echo "!! 영수증에 네 파일이 정확히 들어 있지 않아요 ($listed) → 올리지 않아요"
  exit 1
fi
if ! sha256sum --quiet --strict -c "$RECEIPT"; then
  echo "!! 파일이 관문을 통과한 것과 달라요 → data 브랜치에 올리지 않아요"
  exit 1
fi

# 지금 원격 data 브랜치 끝 → remote_tip (없으면 빈 값). 확인하지 못하면 아무것도 올리지 않고 멈춰요.
read_remote_tip() {
  local refs
  # 정확히 refs/heads/data 만 봐요 (ls-remote 의 이름 맞추기는 끝부분이라 refs/heads/누구/data 도 걸려요)
  if ! refs=$(git ls-remote "$REMOTE" "refs/heads/$BRANCH"); then
    echo "!! 원격 저장소에서 data 브랜치를 확인하지 못했어요 (git ls-remote 실패) → 올리지 않아요"
    exit 1
  fi
  remote_tip=$(printf '%s\n' "$refs" | awk -v r="refs/heads/$BRANCH" '$2 == r { print $1 }')
}

# remote_tip 이 이 실행이 비교한 직전 발행본(expect)이 아니면 아무것도 올리지 않고 멈춰요 ('none' 이면 data 브랜치가 없어야 해요).
# $1 (있으면): 멈출 때 먼저 남기는 줄 (언제 본 끝인지)
stop_if_tip_moved() {
  local when="${1:-}"
  if [ "$expect" = "none" ]; then
    if [ -n "$remote_tip" ]; then
      if [ -n "$when" ]; then echo "!! $when"; fi
      echo "!! 이 실행은 직전 발행본 없이 돌았는데 (bootstrap) 그사이 data 브랜치가 생겼어요 (${remote_tip:0:7}) → 올리지 않아요 (그 발행본과 비교한 적이 없어요)"
      echo "::error title=data 브랜치에 올리지 않음::직전 발행본 없이 돈 실행인데 그사이 data 브랜치가 생겼어요 (${remote_tip:0:7}). 다음 실행이 그 끝과 비교해 다시 해요."
      exit 1
    fi
  elif [ "$remote_tip" != "$expect" ]; then
    if [ -n "$when" ]; then echo "!! $when"; fi
    echo "!! data 브랜치 끝이 이 실행이 비교한 직전 발행본과 달라요 (비교한 것 ${expect:0:7} · 지금 ${remote_tip:-없음}) → 올리지 않아요"
    echo "   그사이 누가 data 브랜치에 올렸거나 되돌렸어요. 오늘 파일은 지금의 끝과 비교한 적이 없어요. 다음 실행이 지금의 끝과 비교해서 다시 해요."
    echo "::error title=data 브랜치에 올리지 않음::data 브랜치 끝이 이 실행이 비교한 직전 발행본(${expect:0:7})과 달라요 (지금 ${remote_tip:0:7}). 다음 실행이 지금의 끝과 비교해 다시 해요."
    exit 1
  fi
}

read_remote_tip
# v17.6 Part 3b: 이 실행이 비교한 직전 발행본 위에만 올려요 (그사이 끝이 바뀌었으면 멈춰요)
if [ ! -s "$PARENT_FILE" ]; then
  echo "!! 이 실행이 받은 직전 발행본의 기록이 없어요 ($PARENT_FILE) → data 브랜치에 올리지 않아요"
  exit 1
fi
expect=$(head -n 1 "$PARENT_FILE")
if [ "$(wc -l < "$PARENT_FILE")" != "1" ] || ! [[ "$expect" =~ ^([0-9a-f]{40}|none)$ ]]; then
  echo "!! 직전 발행본 기록을 읽을 수 없어요 ($PARENT_FILE) → data 브랜치에 올리지 않아요"
  exit 1
fi
parent=""
stop_if_tip_moved
if [ "$expect" = "none" ]; then
  echo "!! data 브랜치가 아직 없어요 → 이 실행이 처음 만들어요 (관문을 통과한 네 파일만 담아요)"
  echo "::notice title=data 브랜치 처음 만듦::관문을 통과한 네 파일로 data 브랜치를 처음 만들어요 (v17.6). 사이트 배포가 여기서 데이터를 가져가요."
else
  git fetch -q --depth=1 "$REMOTE" "+refs/heads/$BRANCH:refs/remotes/$REMOTE/$BRANCH"
  parent=$(git rev-parse "refs/remotes/$REMOTE/$BRANCH^{commit}")
  if [ "$parent" != "$expect" ]; then
    echo "!! 받은 data 브랜치 끝(${parent:0:7})이 이 실행이 비교한 직전 발행본(${expect:0:7})과 달라요 → 올리지 않아요"
    exit 1
  fi
  echo "· data 브랜치 끝: ${parent:0:7} (이 실행이 비교한 직전 발행본 그대로)"
fi

entries=""
for f in "${FILES[@]}"; do
  blob=$(git hash-object -w -- "$f")
  entries+=$(printf '100644 blob %s\t%s' "$blob" "$f")$'\n'
done
tree=$(printf '%s' "$entries" | git mktree)

if [ -n "$parent" ] && [ "$(git rev-parse "$parent^{tree}")" = "$tree" ]; then
  echo "· data 브랜치: 바뀐 것이 없어요 (커밋하지 않아요)"
  exit 0
fi

msg="데이터 갱신 $(TZ=Asia/Seoul date +%Y-%m-%d)"
export GIT_AUTHOR_NAME="baepsae-bot" GIT_AUTHOR_EMAIL="actions@github.com"
export GIT_COMMITTER_NAME="baepsae-bot" GIT_COMMITTER_EMAIL="actions@github.com"
if [ -n "$parent" ]; then
  commit=$(git commit-tree "$tree" -p "$parent" -m "$msg")
else
  commit=$(git commit-tree "$tree" -m "$msg")
fi
# 푸시 바로 전에 끝을 한 번 더 봐요 (#222 리뷰): 처음 확인한 뒤 누가 data 브랜치를 더 오래된 커밋으로 되돌렸거나 지웠으면, 오늘 커밋은
# 빨리 감기(지웠으면 새로 만들기)라 git 이 받아들여요 — 되돌린 데이터 대신, 되돌리기 전 끝과 비교한 파일이 올라가요. 첫 확인과 똑같이 멈춰요.
read_remote_tip
stop_if_tip_moved "올리기 바로 전에 data 브랜치 끝을 다시 봤더니 처음 확인한 것과 달라요"
git push "$REMOTE" "$commit:refs/heads/$BRANCH"
echo "· data 브랜치에 올렸어요: ${commit:0:7} ($msg, 네 파일)"
