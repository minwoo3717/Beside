#!/usr/bin/env bash
# Demo checks in one command (docs/ops/RUNBOOK.md '발표 당일 GPU 절차'): was the freeze kept (tag, VM and GPU Pod
# commit), and on the demo day (T-2h) is everything up. One line per step, "PASS|WARN|FAIL|SKIP  <step>  <evidence>",
# then a summary; exit 1 when a step failed, 2 on a usage error. A failed step does not stop the ones after it.
# The lines also go to scripts/out/demo-check-<UTC time>.txt.
#   BESIDE_VM=beside-gcp scripts/demo_check.sh --freeze-only demo-1204     # after the freeze: no job
#   BESIDE_VM=beside-gcp scripts/demo_check.sh demo-1204 ~/photos/dog.jpg   # T-2h, the GPU Pod up: one job
# Steps:
#   1-tag        the tag in this checkout and on origin (git ls-remote) name the same commit
#   2-wave3      the tag contains BESIDE_WAVE3_COMMIT (obs wave3 e222ec1: start_pod.sh telemetry, ship_logs.py)
#   3-vm-head    the VM's checkout is on the tag, or differs from it only outside what the VM runs (VM_PATHS: backend/
#                and deploy/ without deploy/runpod/, deploy/gcp/, deploy/FREEZE and *.md). The VM is not redeployed for
#                the freeze commit; generation/ and deploy/runpod/ are the GPU Pod's, which step 5 checks by its
#                codeCommit; deploy/gcp/ is run from Cloud Shell or the dev PC (gcloud), never on the VM.
#   4-freeze     the tag commits deploy/FREEZE (deploy/README.md '배포 동결'; WARN when not). Read from the tag, not
#                the VM: the guard in scripts/deploy_vm.sh keeps that commit off the VM.
#   5-pod        the GPU service's /healthz, asked from the VM at deploy/.env INFERENCE_BASE_URL: modelLoaded true and
#                codeCommit = the tag's commit. With --freeze-only no answer is a WARN (the Pod is made at T-2h).
#   6-public     $BESIDE_PUBLIC_URL/api/v1/healthz: status ok, workerType real
#   7-e2e        TIMEOUT_SECONDS=600 scripts/e2e_mock.sh <public url> <photo>; SKIP with --freeze-only or no photo
# Read-only: git in this checkout (it must know the tag and the VM's commit), one ssh (the VM checkout's HEAD and the
# service's open /healthz; the inference token is neither read nor sent), curl.
# env: BESIDE_VM (required, the ssh target as for scripts/deploy_vm.sh), BESIDE_VM_REPO (default ~/Beside),
#      BESIDE_PUBLIC_URL (default https://beside-team.duckdns.org), BESIDE_WAVE3_COMMIT (default e222ec1; the tests set it)
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
FREEZE_ONLY=0
if [[ "${1:-}" == --freeze-only ]]; then FREEZE_ONLY=1; shift; fi
TAG="${1:-}"
PHOTO="${2:-}"
TARGET="${BESIDE_VM:-}"
if [[ -z "$TAG" || -z "$TARGET" ]]; then
  echo "usage: BESIDE_VM=<user@vm> $0 [--freeze-only] <tag> [photo]   (env BESIDE_VM_REPO, BESIDE_PUBLIC_URL)" >&2
  exit 2
fi
DEFAULT_REPO='~/Beside'   # expanded on the VM, not here
REPO="${BESIDE_VM_REPO:-$DEFAULT_REPO}"
PUBLIC_URL="${BESIDE_PUBLIC_URL:-https://beside-team.duckdns.org}"
PUBLIC_URL="${PUBLIC_URL%/}"
WAVE3="${BESIDE_WAVE3_COMMIT:-e222ec1f28771747f27c035034512b71e6b1a925}"
# What the VM runs (step 3): docker compose builds backend/ and reads deploy/. Not deploy/runpod/ (the GPU Pod's start
# scripts), deploy/FREEZE (the freeze marker) or documentation. '*' in a pathspec also matches '/'.
VM_PATHS=(backend deploy ':(exclude)deploy/runpod' ':(exclude)deploy/gcp' ':(exclude)deploy/FREEZE' ':(exclude)*.md')
VM_PATHS_TEXT="backend/, deploy/ (not runpod/, gcp/, FREEZE, *.md)"

mkdir -p "$HERE/out"
RESULT="$HERE/out/demo-check-$(date -u +%Y%m%dT%H%M%SZ).txt"
: > "$RESULT"
SSH_ERR="$(mktemp)"
trap 'rm -f "$SSH_ERR"' EXIT

PASS=0 WARN=0 FAIL=0 SKIP=0
say() { printf '%s\n' "$1" | tee -a "$RESULT"; }
report() {   # report <PASS|WARN|FAIL|SKIP> <step> <evidence>
  case "$1" in
    PASS) PASS=$((PASS + 1)) ;;
    WARN) WARN=$((WARN + 1)) ;;
    FAIL) FAIL=$((FAIL + 1)) ;;
    SKIP) SKIP=$((SKIP + 1)) ;;
  esac
  say "$1  $2  $3"
}
g() { git -C "$ROOT" "$@"; }
# A flat string, number or true/false/null value of a one-line JSON body, empty when the key is missing (no jq, as
# scripts/e2e_mock.sh).
json_field() {
  sed -n "s/.*\"$2\"[[:space:]]*:[[:space:]]*\"\{0,1\}\([^\",}]*\)\"\{0,1\}.*/\1/p" <<< "$1" | awk 'NR == 1'
}

TAG_SHA=""
check_tag() {
  TAG_SHA="$(g rev-parse -q --verify "refs/tags/$TAG^{commit}" 2>/dev/null || true)"
  if [[ -z "$TAG_SHA" ]]; then
    report FAIL 1-tag "no tag $TAG in this checkout (git fetch --tags origin)"
    return 0
  fi
  local remote origin_sha
  if ! remote="$(GIT_TERMINAL_PROMPT=0 g ls-remote --tags origin "refs/tags/$TAG" "refs/tags/$TAG^{}" 2>/dev/null)"; then
    report FAIL 1-tag "$TAG = ${TAG_SHA:0:7} here, git ls-remote origin failed"
    return 0
  fi
  # an annotated tag: the line ending in ^{} names its commit; a lightweight tag: its own line does
  origin_sha="$(awk -v ref="refs/tags/$TAG" '$2 == ref "^{}" {peeled = $1} $2 == ref {own = $1}
                END {print (peeled != "" ? peeled : own)}' <<< "$remote")"
  if [[ -z "$origin_sha" ]]; then
    report FAIL 1-tag "$TAG = ${TAG_SHA:0:7} here, not on origin (git push origin $TAG)"
  elif [[ "$origin_sha" != "$TAG_SHA" ]]; then
    report FAIL 1-tag "$TAG = ${TAG_SHA:0:7} here, ${origin_sha:0:7} on origin"
  else
    report PASS 1-tag "$TAG = ${TAG_SHA:0:7} here and on origin"
  fi
}

check_wave3() {
  if [[ -z "$TAG_SHA" ]]; then
    report FAIL 2-wave3 "no tag commit (step 1)"
    return 0
  fi
  local rc=0
  g merge-base --is-ancestor "$WAVE3" "$TAG_SHA" 2>/dev/null || rc=$?
  case "$rc" in
    0) report PASS 2-wave3 "$TAG contains ${WAVE3:0:7} (obs wave3: start_pod.sh telemetry, ship_logs.py)" ;;
    1) report FAIL 2-wave3 "$TAG does not contain ${WAVE3:0:7} (obs wave3: start_pod.sh telemetry, ship_logs.py)" ;;
    *) report FAIL 2-wave3 "${WAVE3:0:7} unknown in this checkout (git fetch 필요)" ;;
  esac
}

# What the VM answers to the one ssh: key=value lines. The repo path comes as $1 (a leading ~ is expanded there).
IFS= read -r -d '' REMOTE_SCRIPT <<'REMOTE' || true
set -u
cd "${1/#\~/$HOME}" 2>/dev/null || { echo "error=no checkout at $1 on the VM"; exit 0; }
echo "head=$(git rev-parse -q --verify HEAD 2>/dev/null)"
# INFERENCE_BASE_URL read the way compose reads deploy/.env (scripts/deploy_vm.sh env_value); nothing else of it is read.
env_value() {
  local v
  v="$(sed -n "s/^$1=//p" deploy/.env | tail -n1 | tr -d '\r')"
  v="${v#"${v%%[![:space:]]*}"}"
  case "$v" in
    \"*\"*) v="${v#\"}"; v="${v%%\"*}" ;;
    \'*\'*) v="${v#\'}"; v="${v%%\'*}" ;;
    *) v="${v%% #*}"; v="${v%"${v##*[![:space:]]}"}" ;;
  esac
  printf '%s' "$v"
}
url=""
if [[ -f deploy/.env ]]; then url="$(env_value INFERENCE_BASE_URL)"; fi
echo "podUrl=${url%/}"
body=""
if [[ -n "$url" ]]; then body="$(curl -sS --max-time 10 "${url%/}/healthz" 2>/dev/null | tr -d '\r\n')"; fi
echo "pod=$body"
REMOTE

VM_ERROR="" VM_HEAD="" POD_URL="" POD_BODY="" PROBE=""
probe_value() { awk -v key="$1=" 'index($0, key) == 1 {print substr($0, length(key) + 1); exit}' <<< "$PROBE"; }
vm_probe() {
  local rc=0
  PROBE="$(ssh -o ConnectTimeout=15 -o BatchMode=yes "$TARGET" "bash -s -- $(printf '%q' "$REPO")" \
           <<< "$REMOTE_SCRIPT" 2> "$SSH_ERR")" || rc=$?
  if [[ "$rc" != 0 ]]; then
    VM_ERROR="ssh $TARGET failed (exit $rc): $(awk 'NF {line = $0} END {print line}' "$SSH_ERR" | tr -d '\r')"
    return 0
  fi
  VM_ERROR="$(probe_value error)"
  VM_HEAD="$(probe_value head)"
  POD_URL="$(probe_value podUrl)"
  POD_BODY="$(probe_value pod)"
}

check_vm_head() {
  if [[ -n "$VM_ERROR" ]]; then
    report FAIL 3-vm-head "$VM_ERROR"
    return 0
  fi
  if [[ -z "$VM_HEAD" ]]; then
    report FAIL 3-vm-head "no git HEAD in $REPO on the VM"
    return 0
  fi
  if [[ -z "$TAG_SHA" ]]; then
    report FAIL 3-vm-head "VM ${VM_HEAD:0:7}, no tag commit to compare (step 1)"
    return 0
  fi
  if [[ "$VM_HEAD" == "$TAG_SHA" ]]; then
    report PASS 3-vm-head "VM ${VM_HEAD:0:7} = $TAG"
    return 0
  fi
  if ! g cat-file -e "$VM_HEAD^{commit}" 2>/dev/null; then
    report WARN 3-vm-head "VM ${VM_HEAD:0:7} unknown in this checkout (git fetch 필요)"
    return 0
  fi
  local changed n
  if ! changed="$(g diff --name-only "$VM_HEAD" "$TAG_SHA" -- "${VM_PATHS[@]}" 2>/dev/null)"; then
    report FAIL 3-vm-head "VM ${VM_HEAD:0:7}: git diff with $TAG failed"
    return 0
  fi
  if [[ -z "$changed" ]]; then
    report PASS 3-vm-head "VM ${VM_HEAD:0:7} != $TAG ${TAG_SHA:0:7}, the same in what the VM runs ($VM_PATHS_TEXT)"
  else
    n="$(awk 'END {print NR}' <<< "$changed")"
    report FAIL 3-vm-head "VM ${VM_HEAD:0:7} != $TAG ${TAG_SHA:0:7}, $n file(s) the VM runs differ ($VM_PATHS_TEXT): $(
      awk 'NR <= 3 {printf "%s%s", (NR > 1 ? " " : ""), $0} END {if (NR > 3) printf " ..."}' <<< "$changed")"
  fi
}

check_freeze() {
  if [[ -z "$TAG_SHA" ]]; then
    report WARN 4-freeze "no tag commit (step 1)"
    return 0
  fi
  local freeze first
  if ! freeze="$(g show "$TAG_SHA:deploy/FREEZE" 2>/dev/null)"; then
    report WARN 4-freeze "no deploy/FREEZE in $TAG (deploy/README.md '배포 동결')"
    return 0
  fi
  first="$(awk 'NR == 1' <<< "$freeze" | tr -d '\r')"
  report PASS 4-freeze "deploy/FREEZE in $TAG: ${first:-<empty first line>}"
}

check_pod() {
  if [[ -n "$VM_ERROR" ]]; then
    report FAIL 5-pod "not checked: $VM_ERROR"
    return 0
  fi
  if [[ -z "$POD_URL" ]]; then
    report FAIL 5-pod "no INFERENCE_BASE_URL in deploy/.env on the VM"
    return 0
  fi
  if [[ -z "$POD_BODY" ]]; then
    if [[ "$FREEZE_ONLY" == 1 ]]; then
      report WARN 5-pod "no answer from $POD_URL/healthz (before T-2h the Pod is off)"
    else
      report FAIL 5-pod "no answer from $POD_URL/healthz"
    fi
    return 0
  fi
  local loaded commit instance problems=() joined
  loaded="$(json_field "$POD_BODY" modelLoaded)"
  commit="$(json_field "$POD_BODY" codeCommit)"
  instance="$(json_field "$POD_BODY" instanceId)"
  if [[ -z "$commit" || "$commit" == null ]]; then
    problems+=("no codeCommit (a service before 2b42f56, or git failed on the Pod)")
  elif [[ -z "$TAG_SHA" ]]; then
    problems+=("codeCommit ${commit:0:12}, no tag commit to compare (step 1)")
  elif ! [[ "$commit" =~ ^[0-9a-f]{7,40}$ && "$TAG_SHA" == "$commit"* ]]; then
    problems+=("codeCommit ${commit:0:12} != $TAG ${TAG_SHA:0:7}")
  fi
  if [[ "$loaded" != true ]]; then problems+=("modelLoaded ${loaded:-missing}"); fi
  if [[ ${#problems[@]} == 0 ]]; then
    report PASS 5-pod "modelLoaded true, codeCommit ${commit:0:7} = $TAG, instanceId ${instance:-?}"
  else
    joined="$(printf '%s; ' "${problems[@]}")"
    report FAIL 5-pod "${joined%; }"
  fi
}

check_public() {
  local body status worker
  if ! body="$(curl -fsS --max-time 10 "$PUBLIC_URL/api/v1/healthz" 2>/dev/null)"; then
    report FAIL 6-public "no answer from $PUBLIC_URL/api/v1/healthz"
    return 0
  fi
  body="$(tr -d '\r\n' <<< "$body")"
  status="$(json_field "$body" status)"
  worker="$(json_field "$body" workerType)"
  if [[ "$status" == ok && "$worker" == real ]]; then
    report PASS 6-public "$PUBLIC_URL status ok, workerType real"
  else
    report FAIL 6-public "$PUBLIC_URL status ${status:-?}, workerType ${worker:-?} (want ok, real)"
  fi
}

check_e2e() {
  if [[ "$FREEZE_ONLY" == 1 ]]; then
    report SKIP 7-e2e "--freeze-only"
    return 0
  fi
  if [[ -z "$PHOTO" ]]; then
    report SKIP 7-e2e "no photo given"
    return 0
  fi
  if [[ ! -f "$PHOTO" ]]; then
    report FAIL 7-e2e "photo not found: $PHOTO"
    return 0
  fi
  echo "      7-e2e: scripts/e2e_mock.sh $PUBLIC_URL <photo>, up to 600 s" >&2
  local out rc=0 last
  out="$(TIMEOUT_SECONDS=600 bash "$HERE/e2e_mock.sh" "$PUBLIC_URL" "$PHOTO" 2>&1)" || rc=$?
  last="$(awk 'NF {line = $0} END {print line}' <<< "$out")"
  if [[ "$rc" == 0 ]]; then
    report PASS 7-e2e "jobId $(json_field "$last" jobId), e2eMs=$(json_field "$last" e2eMs), states $(json_field "$last" states)"
  else
    report FAIL 7-e2e "e2e_mock.sh exit $rc: $last"
  fi
}

MODE=""
if [[ "$FREEZE_ONLY" == 1 ]]; then MODE=" --freeze-only"; fi
say "demo_check $TAG$MODE  vm $TARGET:$REPO  public $PUBLIC_URL  $(date -u +%Y-%m-%dT%H:%M:%SZ)"
check_tag
check_wave3
vm_probe
check_vm_head
check_freeze
check_pod
check_public
check_e2e
say "summary  PASS $PASS  WARN $WARN  FAIL $FAIL  SKIP $SKIP  (${RESULT#"$ROOT/"})"
[[ "$FAIL" == 0 ]] || exit 1
