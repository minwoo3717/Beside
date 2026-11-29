#!/usr/bin/env bash
# Test of scripts/deploy_vm.sh without a VM: fake ssh (runs the remote part here), docker and curl on PATH, a bare repo
# as the remote. Checks that caddy is restarted whenever the running container reads another Caddyfile than the
# checkout, also when this run's pull changed nothing (an earlier run pulled the change and failed at the build), and
# that the preprocessing models are fetched into the folder compose mounts unless deploy/.env turns preprocessing off,
# and that deploy/.env values are read the way compose reads them (' #' comment, quotes) for the models and the domain,
# and that a deploy/FREEZE next to the script stops the deploy before ssh unless BESIDE_ALLOW_FROZEN=1.
#   bash scripts/test_deploy_vm.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

mkdir -p "$WORK/bin" "$WORK/state"
# deploy_vm.sh looks for deploy/FREEZE next to itself: the tests run a copy, so a FREEZE committed in this repo (the
# demo freeze) changes nothing here, and the freeze cases at the end create theirs in this temp folder only.
mkdir -p "$WORK/tool/scripts" "$WORK/tool/deploy"
cp "$HERE/deploy_vm.sh" "$WORK/tool/scripts/deploy_vm.sh"
cat > "$WORK/bin/ssh" <<'FAKE'
#!/usr/bin/env bash
# fake ssh <target> "bash -s -- <repo>": run the remote script here, in the fake VM checkout
echo "$1" >> "$FAKE_STATE/ssh"
shift
eval "$@"
FAKE
cat > "$WORK/bin/docker" <<'FAKE'
#!/usr/bin/env bash
# fake docker compose: "exec -T caddy cat" prints what the running caddy read at its last (re)start
state="$FAKE_STATE"
case " $* " in
  *" exec -T caddy cat /etc/caddy/Caddyfile "*) cat "$state/live-Caddyfile" ;;
  *" restart caddy "*) cp deploy/Caddyfile "$state/live-Caddyfile"; echo restart >> "$state/restarts" ;;
  *" up -d --build "*) [[ -f "$state/build-fails" ]] && { echo "build failed" >&2; exit 1; }; true ;;
  *) true ;;
esac
FAKE
cat > "$WORK/bin/curl" <<'FAKE'
#!/usr/bin/env bash
echo "$*" >> "$FAKE_STATE/curl"
echo '{"status":"UP"}'
FAKE
chmod +x "$WORK/bin/"*
export PATH="$WORK/bin:$PATH" FAKE_STATE="$WORK/state"
unset BESIDE_ALLOW_FROZEN
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.autocrlf GIT_CONFIG_VALUE_0=false  # the fake repos: no CRLF warnings

# the remote (GitHub) and the VM checkout
git init -q --bare "$WORK/origin.git"
git clone -q "$WORK/origin.git" "$WORK/dev" 2>/dev/null
cd "$WORK/dev"
git config user.email t@example.com && git config user.name test
mkdir deploy scripts && echo "rules v1" > deploy/Caddyfile && echo "BESIDE_DOMAIN=example.test" > deploy/.env.example
# fake fetch_models.sh: records the folder it was asked to fill
printf '#!/usr/bin/env bash\necho "$1" >> "$FAKE_STATE/fetched"\n' > scripts/fetch_models.sh && chmod +x scripts/fetch_models.sh
git add -A && git commit -qm v1 && git push -q origin HEAD:main 2>/dev/null
git clone -q -b main "$WORK/origin.git" "$WORK/vm" 2>/dev/null
cp "$WORK/vm/deploy/.env.example" "$WORK/vm/deploy/.env"
cp "$WORK/vm/deploy/Caddyfile" "$WORK/state/live-Caddyfile"   # caddy started on v1

deploy() { bash "$WORK/tool/scripts/deploy_vm.sh" user@vm "$WORK/vm" > "$WORK/state/out.txt" 2>&1; }
restarts() { [[ -f "$WORK/state/restarts" ]] && wc -l < "$WORK/state/restarts" | tr -d ' ' || echo 0; }
fail() { echo "FAIL: $*"; cat "$WORK/state/out.txt"; [[ -f "$WORK/state/err.txt" ]] && cat "$WORK/state/err.txt"; exit 1; }

deploy || fail "deploy without changes"
[[ "$(restarts)" == 0 ]] || fail "caddy restarted although its Caddyfile is current"

echo "rules v2 (new basic_auth)" > deploy/Caddyfile && git commit -qam v2 && git push -q origin HEAD:main 2>/dev/null
touch "$WORK/state/build-fails"
if deploy; then fail "the build failure did not stop the deploy"; fi
[[ "$(restarts)" == 0 ]] || fail "caddy restarted after a failed build"
rm "$WORK/state/build-fails"
deploy || fail "deploy after fixing the build"   # this run's pull changes nothing: the old check skipped caddy here
[[ "$(restarts)" == 1 ]] || fail "caddy was not restarted onto the pulled Caddyfile"
cmp -s "$WORK/state/live-Caddyfile" "$WORK/vm/deploy/Caddyfile" || fail "caddy still reads the old Caddyfile"

deploy || fail "second deploy"
[[ "$(restarts)" == 1 ]] || fail "caddy restarted again with nothing to change"

# models: every deploy asks fetch_models.sh (it skips what is already there) for compose's folder
[[ "$(sort -u "$WORK/state/fetched")" == "backend/models" ]] || fail "models not fetched into backend/models"
echo "BESIDE_MODELS_DIR=/opt/beside/models" >> "$WORK/vm/deploy/.env"
rm "$WORK/state/fetched"
deploy || fail "deploy with BESIDE_MODELS_DIR"
[[ "$(cat "$WORK/state/fetched")" == "/opt/beside/models" ]] || fail "models not fetched into BESIDE_MODELS_DIR"
# deploy/.env is read the way compose reads it: ' #' starts a comment, quotes go, spaces inside quotes stay
echo "BESIDE_MODELS_DIR=/opt/beside/models # outside the repo" >> "$WORK/vm/deploy/.env"
rm "$WORK/state/fetched"
deploy || fail "deploy with a comment after BESIDE_MODELS_DIR"
[[ "$(cat "$WORK/state/fetched")" == "/opt/beside/models" ]] || fail "comment kept in BESIDE_MODELS_DIR: $(cat "$WORK/state/fetched")"
echo "BESIDE_MODELS_DIR='/opt/beside models'" >> "$WORK/vm/deploy/.env"
rm "$WORK/state/fetched"
deploy || fail "deploy with a quoted BESIDE_MODELS_DIR"
[[ "$(cat "$WORK/state/fetched")" == "/opt/beside models" ]] || fail "quoted BESIDE_MODELS_DIR changed: $(cat "$WORK/state/fetched")"
echo "BESIDE_DOMAIN=example.test # team domain" >> "$WORK/vm/deploy/.env"
rm -f "$WORK/state/curl"
deploy || fail "deploy with a comment after BESIDE_DOMAIN"
grep -qF -- "--resolve example.test:443:127.0.0.1 https://example.test/api/v1/healthz" "$WORK/state/curl" \
  || fail "healthz not asked at https://example.test: $(cat "$WORK/state/curl")"
printf 'PREPROCESS_CHECK_ENABLED=false\nPREPROCESS_CUTOUT_ENABLED=false\n' >> "$WORK/vm/deploy/.env"
rm "$WORK/state/fetched"
deploy || fail "deploy with preprocessing off"
[[ ! -f "$WORK/state/fetched" ]] || fail "models fetched although preprocessing is off"

# deploy freeze (deploy/README.md '배포 동결'): a deploy/FREEZE next to the script stops it before ssh with exit 3, its
# first line and the way out on stderr. BESIDE_ALLOW_FROZEN=1, and no other value, deploys anyway with one warning line.
printf 'demo-1204 2026-12-01 발표 전 동결\r\nsecond line: details\r\n' > "$WORK/tool/deploy/FREEZE"   # committed from Windows: CRLF
frozen() { env "$@" bash "$WORK/tool/scripts/deploy_vm.sh" user@vm "$WORK/vm" > "$WORK/state/out.txt" 2> "$WORK/state/err.txt"; }
for allow in "" BESIDE_ALLOW_FROZEN=0 BESIDE_ALLOW_FROZEN=yes; do
  rm -f "$WORK/state/ssh"
  rc=0
  frozen $allow || rc=$?
  [[ "$rc" == 3 ]] || fail "frozen deploy (${allow:-no override}) ended with exit $rc, not 3"
  [[ ! -e "$WORK/state/ssh" ]] || fail "frozen deploy (${allow:-no override}) called ssh"
  grep -qF 'demo-1204 2026-12-01 발표 전 동결' "$WORK/state/err.txt" || fail "the first line of FREEZE is not on stderr"
  grep -qF '긴급 배포는 BESIDE_ALLOW_FROZEN=1' "$WORK/state/err.txt" || fail "no hint at BESIDE_ALLOW_FROZEN=1"
  ! grep -qF 'second line' "$WORK/state/err.txt" || fail "more than the first line of FREEZE on stderr"
  ! grep -q $'\r' "$WORK/state/err.txt" || fail "carriage return of FREEZE on stderr"
done
rm -f "$WORK/state/ssh"
frozen BESIDE_ALLOW_FROZEN=1 || fail "BESIDE_ALLOW_FROZEN=1 did not deploy"
[[ "$(wc -l < "$WORK/state/ssh")" -eq 1 ]] || fail "BESIDE_ALLOW_FROZEN=1 did not ssh once"
grep -qF '[4/4]' "$WORK/state/out.txt" || fail "BESIDE_ALLOW_FROZEN=1 did not reach the healthz step"
[[ "$(grep -c 'BESIDE_ALLOW_FROZEN=1' "$WORK/state/err.txt")" == 1 ]] || fail "not one warning line with BESIDE_ALLOW_FROZEN=1"
grep -F 'BESIDE_ALLOW_FROZEN=1' "$WORK/state/err.txt" | grep -qF 'demo-1204' || fail "the warning does not name the freeze"
echo "deploy_vm.sh: caddy restart, model and freeze checks ok"
