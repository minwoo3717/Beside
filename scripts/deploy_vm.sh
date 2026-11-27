#!/usr/bin/env bash
# Update the Beside VM to the latest main: ssh -> git pull --ff-only -> docker compose up -d --build -> healthz.
# Runs from a dev PC (Git Bash / macOS / Linux) that can ssh into the VM. First-time setup: deploy/README.md.
#   scripts/deploy_vm.sh ubuntu@203.0.113.10                  # repo on the VM at ~/Beside
#   scripts/deploy_vm.sh ubuntu@203.0.113.10 /srv/Beside      # a path with ~ must be quoted ('~/x'), else it expands here
#   BESIDE_VM=ubuntu@203.0.113.10 BESIDE_VM_REPO=/srv/Beside scripts/deploy_vm.sh
#   BESIDE_ALLOW_FROZEN=1 scripts/deploy_vm.sh ubuntu@203.0.113.10    # deploy although deploy/FREEZE is committed (exit 3 otherwise)
# Restarting the backend fails jobs that are PENDING/PROCESSING at that moment (INTERNAL_ERROR, the app retries):
# deploy when nobody is generating a model.
set -euo pipefail

DEFAULT_REPO='~/Beside'   # expanded on the VM, not here
TARGET="${1:-${BESIDE_VM:-}}"
REPO="${2:-${BESIDE_VM_REPO:-$DEFAULT_REPO}}"
if [[ -z "$TARGET" ]]; then
  echo "usage: $0 <user@vm> [repo path on the VM, default ~/Beside]   (or env BESIDE_VM, BESIDE_VM_REPO)" >&2
  exit 2
fi

# Deploy freeze (deploy/README.md '배포 동결'): a deploy/FREEZE in the checkout this script runs from stops the deploy
# here, before ssh. Its first line says which freeze, e.g. "demo-1204 2026-12-01 발표 전 동결".
FREEZE="$(dirname "$0")/../deploy/FREEZE"
if [[ -f "$FREEZE" ]]; then
  FROZEN="$(head -n1 "$FREEZE" | tr -d '\r')"
  if [[ "${BESIDE_ALLOW_FROZEN:-}" != 1 ]]; then
    echo "deploy frozen (deploy/FREEZE): ${FROZEN:-<empty first line>}" >&2
    echo "긴급 배포는 BESIDE_ALLOW_FROZEN=1 $0 $TARGET" >&2
    exit 3
  fi
  echo "warning: deploy/FREEZE (${FROZEN:-<empty first line>}) is set, deploying anyway: BESIDE_ALLOW_FROZEN=1" >&2
fi

# The remote part gets the repo path as $1 (quoted with %q so spaces survive; a leading ~ is expanded there).
# bash reads this script from stdin, so commands inside get </dev/null and cannot swallow the rest of it.
ssh "$TARGET" "bash -s -- $(printf '%q' "$REPO")" <<'REMOTE'
set -euo pipefail
cd "${1/#\~/$HOME}"
COMPOSE=(docker compose -f deploy/docker-compose.yml --env-file deploy/.env)
[[ -f deploy/.env ]] || { echo "deploy/.env is missing on the VM (cp deploy/.env.example deploy/.env, see deploy/README.md)" >&2; exit 1; }

OLD="$(git rev-parse HEAD)"
echo "[1/4] git pull --ff-only   (was $(git rev-parse --short HEAD))"
git pull --ff-only </dev/null
git --no-pager log --oneline -1

# The first-photo check and the cutout (on in real,prod) need their models in the folder compose mounts at
# /app/models; the server refuses to start without them. fetch_models.sh only downloads what is missing or wrong.
# env_value reads a value the way compose reads deploy/.env: a value in matching quotes is what is inside them;
# otherwise ' #' starts a comment and the spaces around the value go. Spaces inside the value stay.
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
if [[ "$(env_value PREPROCESS_CHECK_ENABLED)" == false && "$(env_value PREPROCESS_CUTOUT_ENABLED)" == false ]]; then
  echo "[2/4] preprocessing off in deploy/.env: no models needed"
else
  MODELS="$(env_value BESIDE_MODELS_DIR)"
  MODELS="${MODELS:-backend/models}"   # compose's default ../backend/models, seen from deploy/
  echo "[2/4] preprocessing models in $MODELS"
  bash scripts/fetch_models.sh "$MODELS" </dev/null
fi

echo "[3/4] docker compose up -d --build"
"${COMPOSE[@]}" up -d --build </dev/null
# Caddyfile is a single-file bind mount: git replaces the file, the running container keeps the old one until restart.
# Compare with what the running caddy reads, not with this run's pull: an earlier run may have pulled the change and
# then failed at the build, or someone pulled by hand, and the old rules (Basic auth routes) would stay live.
if ! "${COMPOSE[@]}" exec -T caddy cat /etc/caddy/Caddyfile </dev/null | cmp -s - deploy/Caddyfile; then
  echo "      caddy runs another deploy/Caddyfile than the checkout -> restart caddy"
  "${COMPOSE[@]}" restart caddy </dev/null
fi

# Through Caddy on this VM (TLS + proxy + backend), without depending on hairpin routing to the public IP.
DOMAIN="$(env_value BESIDE_DOMAIN)"
echo "[4/4] https://$DOMAIN/api/v1/healthz"
for _ in $(seq 1 60); do
  if out="$(curl -fsS --max-time 5 --resolve "$DOMAIN:443:127.0.0.1" "https://$DOMAIN/api/v1/healthz" 2>/dev/null)"; then
    echo "$out"
    "${COMPOSE[@]}" ps </dev/null
    exit 0
  fi
  sleep 2
done
echo "no healthz answer within 120 s. Logs: docker compose -f deploy/docker-compose.yml logs --tail 100 backend caddy" >&2
"${COMPOSE[@]}" ps </dev/null
exit 1
REMOTE

echo "deployed. From outside: curl https://<domain>/api/v1/healthz  (checks: deploy/README.md '확인')"
