#!/usr/bin/env bash
# Test of scripts/demo_check.sh without a VM, a GPU Pod or the public server (docs/ops/RUNBOOK.md '발표 당일 GPU 절차').
# A bare repo is origin; a dev clone holds a copy of the script (its git runs there) and a fake e2e_mock.sh; the demo
# tag commits deploy/FREEZE; a VM clone has deploy/.env (with an inference token); fake ssh runs the remote part in the
# VM clone and fake curl answers from files per URL. Every run also checks that the token shows up nowhere (output,
# result file, the arguments of ssh and curl) and that no curl call sends X-Inference-Token.
#   bash scripts/test_demo_check.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
TOKEN=secret-token-do-not-print

mkdir -p "$WORK/bin" "$WORK/state"
cat > "$WORK/bin/ssh" <<'FAKE'
#!/usr/bin/env bash
# fake ssh [-o option]... <target> "bash -s -- <repo>": run the remote script here, in the fake VM checkout
while [[ "${1:-}" == -o ]]; do shift 2; done
echo "$*" >> "$FAKE_STATE/ssh"
if [[ -f "$FAKE_STATE/ssh-fails" ]]; then echo "ssh: connect to host vm port 22: Connection refused" >&2; exit 255; fi
shift
eval "$@"
FAKE
cat > "$WORK/bin/curl" <<'FAKE'
#!/usr/bin/env bash
# fake curl: the URL is the last argument; the GPU service and the public server answer from files, else no connection
echo "$*" >> "$FAKE_STATE/curl"
case "${*: -1}" in
  http://pod.test:8002/healthz) answer="$FAKE_STATE/pod.json" ;;
  https://public.test/api/v1/healthz) answer="$FAKE_STATE/public.json" ;;
  *) answer=/no/such/answer ;;
esac
[[ -f "$answer" ]] || { echo "curl: (7) Failed to connect" >&2; exit 7; }
cat "$answer"
FAKE
chmod +x "$WORK/bin/"*
export PATH="$WORK/bin:$PATH" FAKE_STATE="$WORK/state"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.autocrlf GIT_CONFIG_VALUE_0=false  # the fake repos: no CRLF warnings
unset BESIDE_VM BESIDE_VM_REPO BESIDE_PUBLIC_URL BESIDE_WAVE3_COMMIT

# origin, the dev PC's checkout and the VM's checkout. As on the freeze day: wave3 stand-in, then the code the VM was
# deployed with (VM_SHA), then the freeze commit that adds only what the VM does not run (the GPU service and its Pod
# scripts, dev-PC scripts, the Cloud Shell scripts deploy/gcp/, docs, deploy/README.md and deploy/FREEZE) with the
# annotated tag on it. (2026-11-29: the branch for the demo changes deploy/gcp/uptime_check.sh after the VM's commit.)
git init -q --bare "$WORK/origin.git"
git clone -q "$WORK/origin.git" "$WORK/dev" 2>/dev/null
cd "$WORK/dev"
git config user.email t@example.com && git config user.name test
mkdir -p backend deploy/runpod deploy/gcp docs generation scripts
echo v1 > backend/app.txt && echo "services: {}" > deploy/docker-compose.yml && echo "# notes" > docs/x.md
echo "#!/bin/sh" > deploy/gcp/uptime_check.sh
git add -A && git commit -qm "obs wave3 stand-in"
WAVE3="$(git rev-parse HEAD)"
echo v2 > backend/app.txt && git commit -qam "demo code, deployed to the VM"
VM_SHA="$(git rev-parse HEAD)"
echo "codeCommit" > generation/app.py && echo "#!/bin/sh" > scripts/tool.sh && echo "start" > deploy/runpod/start_pod.sh
echo "# deploy" > deploy/README.md && echo "# more notes" >> docs/x.md && echo "# channel" >> deploy/gcp/uptime_check.sh
printf 'demo-1204 2026-12-01 발표 전 동결\r\nsecond line\r\n' > deploy/FREEZE   # committed from Windows: CRLF
git add -A && git commit -qm "freeze"
git tag -a demo-1204 -m "demo freeze"
TAG_SHA="$(git rev-parse HEAD)"
git tag demo-nofreeze "$VM_SHA"   # a tag without deploy/FREEZE (step 4 only)
git push -q origin HEAD:main refs/tags/demo-1204 2>/dev/null
cp "$HERE/demo_check.sh" scripts/demo_check.sh   # untracked: the copy runs its git in this checkout
cat > scripts/e2e_mock.sh <<'FAKE'
#!/usr/bin/env bash
# fake e2e_mock.sh <base url> <photo>: records how it was called, prints its progress and the measurement line
echo "TIMEOUT_SECONDS=${TIMEOUT_SECONDS:-unset} $*" >> "$FAKE_STATE/e2e"
echo "[1/4] healthz  status=ok profile=real workerType=real"
echo '{"jobId":"j1","uploadMs":100,"waitMs":12000,"downloadMs":245,"e2eMs":12345,"bytes":1000,"states":"PENDING>PROCESSING>COMPLETED"}'
FAKE
git clone -q -b main "$WORK/origin.git" "$WORK/vm" 2>/dev/null
printf 'INFERENCE_BASE_URL=http://pod.test:8002/ # GPU Pod (start_pod.sh)\nINFERENCE_TOKEN=%s\n' "$TOKEN" > "$WORK/vm/deploy/.env"
printf 'photo' > "$WORK/dog.jpg"

pod_answers() {   # modelLoaded, codeCommit as JSON ("" leaves the field out, as a service before WP1)
  local commit=""
  if [[ -n "$2" ]]; then commit=",\"codeCommit\":$2"; fi
  printf '{"status":"ok","device":"cuda","modelLoaded":%s,"passthrough":false,"tokenOk":null,"busyForMs":0,"loadError":null,"instanceId":"3f9c0a1b2d4e","modelVersion":"animallift@abc:latest"%s}\n' \
    "$1" "$commit" > "$WORK/state/pod.json"
}
reset() {   # everything as on a good demo day; the VM on the tag
  rm -f "$WORK/state/ssh" "$WORK/state/curl" "$WORK/state/e2e" "$WORK/state/ssh-fails"
  rm -rf "$WORK/dev/scripts/out"
  pod_answers true "\"$TAG_SHA\""
  printf '{"status":"ok","profile":"real,prod","workerType":"real"}\n' > "$WORK/state/public.json"
  git -C "$WORK/vm" checkout -q "$TAG_SHA" 2>/dev/null
}
fail() { echo "FAIL: $*"; echo "--- stdout"; cat "$WORK/state/out.txt"; echo "--- stderr"; cat "$WORK/state/err.txt"; exit 1; }
no_token() {
  local f
  for f in "$WORK/state/out.txt" "$WORK/state/err.txt" "$WORK/state/curl" "$WORK/state/ssh" "$WORK/dev/scripts/out/"*; do
    [[ -f "$f" ]] || continue
    ! grep -qF "$TOKEN" "$f" || fail "the inference token is in $f"
  done
  [[ ! -f "$WORK/state/curl" ]] || ! grep -qi 'x-inference-token' "$WORK/state/curl" || fail "curl was sent X-Inference-Token"
}
RC=0
run() {   # demo_check.sh <args> against the fakes; RC = its exit code
  RC=0
  (cd "$WORK" && BESIDE_VM=user@vm BESIDE_VM_REPO="$WORK/vm" BESIDE_PUBLIC_URL=https://public.test/ \
    BESIDE_WAVE3_COMMIT="${WAVE3_OVERRIDE:-$WAVE3}" bash "$WORK/dev/scripts/demo_check.sh" "$@") \
    > "$WORK/state/out.txt" 2> "$WORK/state/err.txt" || RC=$?
  no_token
}
line() { grep -E "^[A-Z]{4}  $1  " "$WORK/state/out.txt" || true; }   # the line of one step
expect() {   # expect <step> <status> [text in the evidence]
  local got
  got="$(line "$1")"
  [[ "$got" == "$2  $1  "* ]] || fail "step $1: expected $2, got '${got:-no line}'"
  [[ -z "${3:-}" || "$got" == *"$3"* ]] || fail "step $1: '$3' not in '$got'"
}
exit_code() { [[ "$RC" == "$1" ]] || fail "$2: exit $RC, not $1"; }

# (a) all good: the tag on origin, containing wave3 and deploy/FREEZE, the VM on it, the Pod on it, public real, one job
reset
run demo-1204 "$WORK/dog.jpg"
exit_code 0 "(a)"
[[ "$(grep -c '^PASS  ' "$WORK/state/out.txt")" == 7 ]] || fail "(a) not 7 PASS lines"
! grep -qE '^(WARN|FAIL|SKIP)  ' "$WORK/state/out.txt" || fail "(a) a step did not pass"
expect 1-tag PASS "${TAG_SHA:0:7}"
expect 4-freeze PASS "demo-1204 2026-12-01 발표 전 동결"
! grep -q $'\r' "$WORK/state/out.txt" || fail "(a) carriage return of FREEZE in the output"
! grep -qF 'second line' "$WORK/state/out.txt" || fail "(a) more than the first line of FREEZE in the output"
expect 5-pod PASS "codeCommit ${TAG_SHA:0:7}"
expect 7-e2e PASS "e2eMs=12345"
[[ "$(cat "$WORK/state/e2e")" == "TIMEOUT_SECONDS=600 https://public.test $WORK/dog.jpg" ]] \
  || fail "(a) e2e_mock.sh called as: $(cat "$WORK/state/e2e")"
[[ "$(wc -l < "$WORK/state/ssh")" -eq 1 ]] || fail "(a) not one ssh"
results=("$WORK/dev/scripts/out/"demo-check-*.txt)
[[ ${#results[@]} == 1 && -f "${results[0]}" ]] || fail "(a) no result file in scripts/out"
cmp -s "${results[0]}" "$WORK/state/out.txt" || fail "(a) the result file differs from the output"

# (b) the Pod runs another commit: FAIL, exit 1, and the steps after it still run. A short codeCommit (7 hex) is fine.
reset
pod_answers true "\"$WAVE3\""
run demo-1204 "$WORK/dog.jpg"
exit_code 1 "(b)"
expect 5-pod FAIL "${WAVE3:0:7}"
expect 6-public PASS
expect 7-e2e PASS
reset
pod_answers true "\"${TAG_SHA:0:7}\""
run demo-1204
exit_code 0 "(b) short codeCommit"
expect 5-pod PASS

# (c) no codeCommit (a service before WP1) or null (git failed on the Pod): FAIL. So is a model not loaded.
for commit in "" null; do
  reset
  pod_answers true "$commit"
  run demo-1204
  exit_code 1 "(c) codeCommit ${commit:-missing}"
  expect 5-pod FAIL "no codeCommit"
done
reset
pod_answers false "\"$TAG_SHA\""
run demo-1204
exit_code 1 "(c) modelLoaded false"
expect 5-pod FAIL "modelLoaded false"

# (d) the freeze day: the VM still runs the commit before the freeze, which differs from the tag only in what the VM
# does not run (generation/, scripts/, deploy/runpod/, deploy/gcp/, deploy/README.md, deploy/FREEZE, docs/): PASS without
# a redeploy.
# So is a VM on a later commit that changes docs/ only.
reset
git -C "$WORK/vm" checkout -q "$VM_SHA"
run demo-1204
exit_code 0 "(d) VM before the freeze commit"
expect 3-vm-head PASS "${VM_SHA:0:7}"
git checkout -q -b vm-docs "$TAG_SHA"
echo "more notes" >> docs/x.md && git commit -qam "docs only"
DOCS_SHA="$(git rev-parse HEAD)"
git checkout -q -b vm-backend "$TAG_SHA"
echo v3 > backend/app.txt && git commit -qam "backend change"
BACKEND_SHA="$(git rev-parse HEAD)"
git checkout -q -b vm-compose "$TAG_SHA"
echo "services: {backend: {}}" > deploy/docker-compose.yml && git commit -qam "compose change"
COMPOSE_SHA="$(git rev-parse HEAD)"
git push -q origin vm-docs vm-backend vm-compose 2>/dev/null
git -C "$WORK/vm" fetch -q origin
reset
git -C "$WORK/vm" checkout -q "$DOCS_SHA"
run demo-1204
exit_code 0 "(d) docs only after the tag"
expect 3-vm-head PASS "${DOCS_SHA:0:7}"

# (e) the VM's commit changes what the VM runs, backend/ or deploy/ outside runpod/: FAIL, exit 1, the file named
reset
git -C "$WORK/vm" checkout -q "$BACKEND_SHA"
run demo-1204
exit_code 1 "(e) backend"
expect 3-vm-head FAIL "backend/app.txt"
reset
git -C "$WORK/vm" checkout -q "$COMPOSE_SHA"
run demo-1204
exit_code 1 "(e) compose"
expect 3-vm-head FAIL "deploy/docker-compose.yml"

# (e2) step 4 reads deploy/FREEZE from the tag, not from the VM: a tag without it is a WARN (exit 0), whatever the VM has
reset
printf 'other freeze\n' > "$WORK/vm/deploy/FREEZE"
run --freeze-only demo-nofreeze
expect 4-freeze WARN "no deploy/FREEZE in demo-nofreeze"
rm "$WORK/vm/deploy/FREEZE"

# (f) --freeze-only never calls e2e_mock.sh. The Pod is made at T-2h: no answer is a WARN then, a FAIL on the demo day.
reset
run --freeze-only demo-1204 "$WORK/dog.jpg"
exit_code 0 "(f)"
[[ ! -e "$WORK/state/e2e" ]] || fail "(f) --freeze-only called e2e_mock.sh"
expect 7-e2e SKIP
reset
rm "$WORK/state/pod.json"
run --freeze-only demo-1204
exit_code 0 "(f) Pod off"
expect 5-pod WARN
reset
rm "$WORK/state/pod.json"
run demo-1204
exit_code 1 "(f) Pod off on the demo day"
expect 5-pod FAIL "no answer"

# (g) the VM is on a commit this checkout does not know: WARN, fetch first
reset
git -C "$WORK/vm" -c user.email=t@example.com -c user.name=vm commit -q --allow-empty -m "made on the VM"
run demo-1204
exit_code 0 "(g)"
expect 3-vm-head WARN "git fetch 필요"

# (h) ssh fails: the VM steps say so; the tag's FREEZE, the public and e2e steps still run
reset
touch "$WORK/state/ssh-fails"
run demo-1204 "$WORK/dog.jpg"
exit_code 1 "(h)"
expect 3-vm-head FAIL "Connection refused"
expect 4-freeze PASS
expect 5-pod FAIL
expect 6-public PASS
expect 7-e2e PASS

# (i) steps 1 and 2: BESIDE_WAVE3_COMMIT not in the tag or unknown here; the local tag moved away from origin's
reset
WAVE3_OVERRIDE="$DOCS_SHA" run demo-1204
expect 2-wave3 FAIL "does not contain ${DOCS_SHA:0:7}"
WAVE3_OVERRIDE=0123456789abcdef0123456789abcdef01234567 run demo-1204
expect 2-wave3 FAIL "git fetch 필요"
git tag -f -a demo-1204 -m "moved" "$WAVE3" >/dev/null
run demo-1204
exit_code 1 "(i) moved tag"
expect 1-tag FAIL "${TAG_SHA:0:7} on origin"
git tag -f -a demo-1204 -m "demo freeze" "$TAG_SHA" >/dev/null

# usage: no BESIDE_VM or no tag is exit 2 before anything runs
reset
RC=0
(cd "$WORK" && bash "$WORK/dev/scripts/demo_check.sh" demo-1204) > "$WORK/state/out.txt" 2> "$WORK/state/err.txt" || RC=$?
exit_code 2 "no BESIDE_VM"
[[ ! -e "$WORK/state/ssh" ]] || fail "ssh called without BESIDE_VM"
echo "demo_check.sh: tag, wave3, VM, freeze, Pod, public and e2e checks ok"
