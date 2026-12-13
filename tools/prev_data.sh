#!/bin/bash
# v17.6 Part 3b: 매일 실행이 데이터를 모으기 전에 '직전 발행본'을 받아 작업 폴더에 놓아요. main 에는 데이터 파일이 없어요 (3b 부터).
#
#   bash tools/prev_data.sh OUT
#
# - 직전 발행본 = 원격 data 브랜치의 끝 (사이트가 보여 주는 발행본 · 정확히 refs/heads/data). 그 커밋의 네 파일
#   (data.json · corp.json · disc.json · macro.json) 을 작업 폴더에 써요. 이 실행에서 '직전 발행본' 은 어디서나 이 커밋 하나예요:
#   - 데이터 수집 (fetch_data.py 는 작업 폴더의 파일을 읽어요: 공시 이어 쓰기 · 목록 대체 · 이어 쓰는 칸 · 같은 날 다시 하는 실행 …),
#   - 발행 판단 · 발행 관문의 비교 (--prev-ref 이 커밋 · 워크플로가 OUT 을 읽어 넘겨요),
#   - data 브랜치에 올릴 때의 부모 (tools/push_data_branch.sh: 그사이 data 브랜치 끝이 바뀌었으면 올리지 않아요).
# - PREV_REF (시험 실행의 비교 커밋 · main 에서는 '입력 확인' 단계가 막아요): data 브랜치 대신 그 커밋.
# - 직전 발행본이 없으면 멈춰요 (data 브랜치가 없음 · 그 커밋에 네 파일이 다 있지 않음): BOOTSTRAP=true 일 때만 크게 남기고 없는 채로 가요.
#   main 의 파일이나 다른 곳의 파일로 조용히 바꾸지 않아요.
# - 원격을 읽지 못하면 (망 · GitHub 장애) 세 번까지 해 보고 멈춰요 (이 실행은 빨갛게 · 사이트는 그대로 · 다음 실행이 다시 해요).
# - 공개 저장소라 토큰 없이 읽어요 (git 은 이 단계에서 토큰을 몰라요). 쓰는 것은 작업 폴더의 네 파일과 OUT 뿐이에요 (커밋 · 푸시 없음).
# - OUT: 받은 커밋의 40자 해시 한 줄 (직전 발행본 없이 가는 bootstrap 이면 'none'). GITHUB_OUTPUT 이 있으면 sha=… 도 남겨요.
set -euo pipefail
export GIT_TERMINAL_PROMPT=0

OUT="${1:?직전 발행본 커밋을 적을 파일 경로가 필요해요}"
REMOTE="${DATA_REMOTE:-origin}"
BRANCH="${DATA_BRANCH:-data}"
FILES=(data.json corp.json disc.json macro.json)
BOOT="${BOOTSTRAP:-false}"
TEST_REF="${PREV_REF:-}"

rm -f "$OUT"

finish() {   # $1 = 커밋 해시 또는 none
  printf '%s\n' "$1" > "$OUT"
  if [ -n "${GITHUB_OUTPUT:-}" ]; then echo "sha=$1" >> "$GITHUB_OUTPUT"; fi
}

no_prev() {  # 직전 발행본이 없어요: bootstrap 이면 크게 남기고 없는 채로, 아니면 멈춰요
  if [ "$BOOT" = "true" ]; then
    echo "!! $1 → bootstrap 이라 직전 발행본 없이 가요 (공시 이어 쓰기 · 비교 없이 · 처음 한 번만)"
    echo "::warning title=직전 발행본 없이 실행 (bootstrap)::$1"
    for f in "${FILES[@]}"; do
      if [ -e "$f" ]; then echo "!! 작업 폴더의 $f 는 직전 발행본이 아니라서 지워요"; rm -f -- "$f"; fi
    done
    finish none
    exit 0
  fi
  echo "!! $1 → 이 실행은 데이터를 모으지 않고 멈춰요 (사이트는 그대로예요)"
  echo "   직전 발행본 없이 돌면 공시 기록이 처음부터 다시 쌓이고 관문이 비교할 것이 없어요. 정말 처음이면 bootstrap=true 로 한 번만 (docs/RUNBOOK.md)."
  echo "::error title=직전 발행본 없음::$1 — bootstrap=true 가 아니면 실행하지 않아요"
  exit 1
}

try() {      # 원격 읽기: 세 번까지 (5초 · 10초 쉬고) · 한 번에 120초까지
  local wait
  for wait in 5 10 0; do
    if timeout 120 "$@"; then return 0; fi
    if [ "$wait" -gt 0 ]; then echo "· 원격 저장소 읽기 실패 — ${wait}초 뒤 다시 해요" >&2; sleep "$wait"; fi
  done
  return 1
}

if [ -n "$TEST_REF" ]; then
  echo "· 시험 실행: 직전 발행본 대신 비교 커밋 $TEST_REF 를 받아요"
  if ! try git fetch -q --depth=1 "$REMOTE" "$TEST_REF"; then
    echo "!! 비교 커밋 $TEST_REF 를 받지 못했어요 → 멈춰요"
    exit 1
  fi
  if ! sha=$(git rev-parse --verify -q "FETCH_HEAD^{commit}"); then sha=""; fi
  where="비교 커밋 $TEST_REF"
else
  if ! refs=$(try git ls-remote "$REMOTE" "refs/heads/$BRANCH"); then
    echo "!! 원격 저장소에서 data 브랜치를 세 번 다 확인하지 못했어요 (git ls-remote 실패 · 망이나 GitHub 장애) → 멈춰요 (다음 실행이 다시 해요)"
    exit 1
  fi
  # 정확히 refs/heads/data 만 봐요 (ls-remote 의 이름 맞추기는 끝부분이라 refs/heads/누구/data 도 걸려요)
  tip=$(printf '%s\n' "$refs" | awk -v r="refs/heads/$BRANCH" '$2 == r { print $1 }')
  if [ -z "$tip" ]; then
    no_prev "data 브랜치가 없어요 (직전 발행본을 찾지 못했어요)"
  fi
  if ! try git fetch -q --depth=1 "$REMOTE" "+refs/heads/$BRANCH:refs/remotes/$REMOTE/$BRANCH"; then
    echo "!! data 브랜치를 세 번 다 받지 못했어요 → 멈춰요 (다음 실행이 다시 해요)"
    exit 1
  fi
  if ! sha=$(git rev-parse --verify -q "refs/remotes/$REMOTE/$BRANCH^{commit}"); then sha=""; fi
  if [ -n "$sha" ] && [ "$sha" != "$tip" ]; then
    echo "· data 브랜치 끝이 확인한 사이 바뀌었어요 (${tip:0:7} → ${sha:0:7}) → 받은 끝(${sha:0:7})을 직전 발행본으로 써요"
  fi
  where="data 브랜치 끝"
fi
if ! [[ "$sha" =~ ^[0-9a-f]{40}$ ]]; then
  echo "!! $where 의 커밋을 읽지 못했어요 → 멈춰요"
  exit 1
fi

missing=()
for f in "${FILES[@]}"; do
  if ! git cat-file -e "$sha:$f" 2>/dev/null; then missing+=("$f"); fi
done
if [ "${#missing[@]}" -gt 0 ]; then
  if [ "$BOOT" != "true" ]; then
    no_prev "$where ${sha:0:7} 에 ${missing[*]} 가 없어요 (직전 발행본은 네 파일이 다 있어야 해요)"
  fi
  echo "!! $where ${sha:0:7} 에 ${missing[*]} 가 없어요 → bootstrap 이라 있는 파일만 놓고 가요"
  echo "::warning title=직전 발행본 일부 없음 (bootstrap)::$where ${sha:0:7} 에 ${missing[*]} 가 없어요"
fi

for f in "${FILES[@]}"; do
  if [ -e "$f" ] || [ -L "$f" ]; then
    echo "!! 작업 폴더에 $f 가 이미 있어요 (main 에는 데이터 파일이 없어야 해요) → $where 의 것으로 바꿔요"
    rm -f -- "$f"
  fi
  if git cat-file -e "$sha:$f" 2>/dev/null; then
    git cat-file blob "$sha:$f" > "$f.prev-tmp"
    if [ ! -s "$f.prev-tmp" ]; then
      rm -f -- "$f.prev-tmp"
      if [ "$BOOT" != "true" ]; then
        no_prev "$where ${sha:0:7} 의 $f 가 비어 있어요"
      fi
      echo "!! $where ${sha:0:7} 의 $f 가 비어 있어요 → bootstrap 이라 그 파일 없이 가요"
      continue
    fi
    mv -- "$f.prev-tmp" "$f"
  fi
done

finish "$sha"
echo "· 직전 발행본: $where ${sha:0:7} · $(git log -1 --format='%s · %cI' "$sha") · 네 파일을 작업 폴더에 놓았어요"
for f in "${FILES[@]}"; do
  if [ -f "$f" ]; then echo "  · $f $(wc -c < "$f") bytes · sha256 $(sha256sum "$f" | cut -c1-12)"; fi
done
