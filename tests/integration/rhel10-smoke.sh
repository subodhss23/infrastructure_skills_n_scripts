#!/usr/bin/env bash
# Run representative Field Kit checks inside a RHEL 10-family systemd container.
set -Eeuo pipefail
IFS=$'\n\t'

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
REPO_ROOT=$(cd -- "$SCRIPT_DIR/../.." && pwd)
PODMAN_BIN=${PODMAN:-podman}
IMAGE="registry.access.redhat.com/ubi10/ubi-init:latest"
CONTAINER_NAME="fieldkit-rhel10-smoke-$$"
BOOT_TIMEOUT=180
CASE_TIMEOUT=120
KEEP=0
DRY_RUN=0
STARTED=0
LOG_DIR=""

usage() {
  cat <<'EOF'
Usage: tests/integration/rhel10-smoke.sh [options]

Starts a RHEL 10-family UBI init container with systemd under Podman, installs
the packages needed by six representative tools, runs them with --json, checks
their exit codes and JSON shapes, then removes the container.

Requires: Podman with a running Linux machine/connection, network access for
dnf package installation, and Python 3 on this host for JSON validation.

Options:
  --image IMAGE        container image (default: registry.access.redhat.com/ubi10/ubi-init:latest)
  --name NAME          container name (default: fieldkit-rhel10-smoke-<pid>)
  --timeout SECONDS    systemd readiness budget (default: 180)
  --case-timeout SEC   per-command timeout (default: 120)
  --keep               leave the container and logs for inspection
  --dry-run            print the planned commands without running Podman
  -h, --help           show this help

Environmental alternative: PODMAN=/path/to/podman.

The host repository is mounted read-only at /kit. The container is disposable.
It installs python3, openssh-server, firewalld, sudo, iproute, procps-ng,
util-linux, and dnf-plugins-core; creates a local smokeuser and a temporary
sudoers grant containing only /usr/bin/id; and starts sshd and firewalld.
No host configuration is changed.

Exit codes: 0 = all smoke checks passed, 1 = failure, 2 = usage error.
EOF
}

die() {
  printf 'rhel10-smoke: %s\n' "$*" >&2
  exit 1
}

die_usage() {
  printf 'rhel10-smoke: %s\n' "$*" >&2
  printf 'Use --help for usage.\n' >&2
  exit 2
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --image) [[ $# -ge 2 ]] || die_usage '--image needs a value'; IMAGE=$2; shift 2 ;;
    --image=*) IMAGE=${1#*=}; shift ;;
    --name) [[ $# -ge 2 ]] || die_usage '--name needs a value'; CONTAINER_NAME=$2; shift 2 ;;
    --name=*) CONTAINER_NAME=${1#*=}; shift ;;
    --timeout) [[ $# -ge 2 ]] || die_usage '--timeout needs a value'; BOOT_TIMEOUT=$2; shift 2 ;;
    --timeout=*) BOOT_TIMEOUT=${1#*=}; shift ;;
    --case-timeout) [[ $# -ge 2 ]] || die_usage '--case-timeout needs a value'; CASE_TIMEOUT=$2; shift 2 ;;
    --case-timeout=*) CASE_TIMEOUT=${1#*=}; shift ;;
    --keep) KEEP=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die_usage "unknown argument: $1" ;;
  esac
done

[[ -n $IMAGE ]] || die_usage '--image must not be empty'
[[ -n $CONTAINER_NAME ]] || die_usage '--name must not be empty'
[[ $BOOT_TIMEOUT =~ ^[0-9]+$ ]] && (( BOOT_TIMEOUT > 0 )) || die_usage '--timeout must be a positive integer'
[[ $CASE_TIMEOUT =~ ^[0-9]+$ ]] && (( CASE_TIMEOUT > 0 )) || die_usage '--case-timeout must be a positive integer'

if (( DRY_RUN == 1 )); then
  printf 'rhel10-smoke: would run %s with image %s\n' "$PODMAN_BIN" "$IMAGE"
  printf '  podman run --detach --name %s --systemd=always --security-opt label=disable --cap-add=NET_ADMIN --volume %s:/kit:ro %s\n' "$CONTAINER_NAME" "$REPO_ROOT" "$IMAGE"
  printf '  install: python3 openssh-server firewalld sudo iproute procps-ng util-linux dnf-plugins-core\n'
  printf '  checks: diagnostic_suite.py sshd_policy_audit.py firewall_explain.py dnf_update_impact.py sudo_policy_explainer.py reboot_preflight.py\n'
  exit 0
fi

command -v "$PODMAN_BIN" >/dev/null 2>&1 || die "Podman command not found: $PODMAN_BIN"
command -v python3 >/dev/null 2>&1 || die 'host python3 is required for JSON validation'
command -v timeout >/dev/null 2>&1 || die 'host timeout command is required'

for required in \
  scripts/diagnostics/diagnostic_suite.py \
  scripts/security/sshd_policy_audit.py \
  scripts/network/firewall_explain.py \
  scripts/operations/dnf_update_impact.py \
  scripts/operations/sudo_policy_explainer.py \
  scripts/operations/reboot_preflight.py; do
  [[ -f "$REPO_ROOT/$required" ]] || die "missing smoke target: $required"
done

LOG_DIR=$(mktemp -d "${TMPDIR:-/tmp}/rhel10-smoke.XXXXXX")

cleanup() {
  local status=$?
  trap - EXIT INT TERM
  if (( STARTED == 1 && KEEP == 0 )); then
    "$PODMAN_BIN" rm --force --time 5 "$CONTAINER_NAME" >/dev/null 2>&1 || true
  fi
  if (( status != 0 || KEEP == 1 )); then
    printf 'rhel10-smoke: logs: %s\n' "$LOG_DIR" >&2
    if (( KEEP == 1 && STARTED == 1 )); then
      printf 'rhel10-smoke: container kept: %s\n' "$CONTAINER_NAME" >&2
    fi
  else
    rm -rf -- "$LOG_DIR"
  fi
  exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

run_bounded() {
  local seconds=$1
  shift
  timeout --kill-after=10 "$seconds" "$@"
}

say() {
  printf 'rhel10-smoke: %s\n' "$*" >&2
}

say "starting $IMAGE"
if ! "$PODMAN_BIN" run --detach --name "$CONTAINER_NAME" \
  --systemd=always --stop-signal=SIGRTMIN+3 \
  --security-opt label=disable \
  --cap-add=NET_ADMIN \
  --volume "$REPO_ROOT:/kit:ro" \
  "$IMAGE" > "$LOG_DIR/run.log" 2>&1; then
  cat "$LOG_DIR/run.log" >&2
  die 'podman run failed; check that the Podman machine/connection is running'
fi
STARTED=1

state=""
deadline=$((SECONDS + BOOT_TIMEOUT))
while (( SECONDS < deadline )); do
  state=$("$PODMAN_BIN" exec "$CONTAINER_NAME" systemctl is-system-running 2>/dev/null || true)
  case "$state" in
    running|degraded) break ;;
  esac
  sleep 2
done
if [[ $state != running && $state != degraded ]]; then
  "$PODMAN_BIN" logs "$CONTAINER_NAME" > "$LOG_DIR/container.log" 2>&1 || true
  die "systemd did not become ready within ${BOOT_TIMEOUT}s (state: ${state:-unknown})"
fi
if [[ $state == degraded ]]; then
  "$PODMAN_BIN" exec "$CONTAINER_NAME" systemctl --failed --no-legend --plain > "$LOG_DIR/failed-units.log" 2>&1 || true
  cat "$LOG_DIR/failed-units.log" >&2
  die 'systemd entered degraded state before the smoke checks'
fi
say "systemd is running"

say 'installing smoke dependencies'
if ! run_bounded 600 "$PODMAN_BIN" exec "$CONTAINER_NAME" \
  dnf -y --setopt=install_weak_deps=False install \
  python3 openssh-server firewalld sudo iproute procps-ng util-linux dnf-plugins-core \
  > "$LOG_DIR/dnf-install.log" 2>&1; then
  tail -n 40 "$LOG_DIR/dnf-install.log" >&2
  die 'dependency installation inside the smoke container failed'
fi

say 'starting sshd and firewalld'
if ! "$PODMAN_BIN" exec "$CONTAINER_NAME" systemctl enable --now sshd firewalld > "$LOG_DIR/services.log" 2>&1; then
  cat "$LOG_DIR/services.log" >&2
  die 'could not start sshd/firewalld in the smoke container'
fi

if ! "$PODMAN_BIN" exec "$CONTAINER_NAME" useradd --create-home --shell /bin/bash smokeuser > "$LOG_DIR/useradd.log" 2>&1; then
  cat "$LOG_DIR/useradd.log" >&2
  die 'could not create the disposable smokeuser'
fi
printf 'smokeuser ALL=(ALL) NOPASSWD: /usr/bin/id\n' > "$LOG_DIR/rhel10-smoke.sudoers"
if ! "$PODMAN_BIN" cp "$LOG_DIR/rhel10-smoke.sudoers" "$CONTAINER_NAME:/etc/sudoers.d/rhel10-smoke" >/dev/null 2>&1 \
  || ! "$PODMAN_BIN" exec "$CONTAINER_NAME" chmod 0440 /etc/sudoers.d/rhel10-smoke \
  || ! "$PODMAN_BIN" exec "$CONTAINER_NAME" visudo -cf /etc/sudoers.d/rhel10-smoke > "$LOG_DIR/visudo.log" 2>&1; then
  cat "$LOG_DIR/visudo.log" 2>/dev/null >&2 || true
  die 'could not install the disposable sudoers test rule'
fi

say 'running representative smoke checks'

run_case() {
  local slug=$1
  local allowed_codes=$2
  shift 2
  local output="$LOG_DIR/$slug.json"
  local error="$LOG_DIR/$slug.err"
  local status=0
  if run_bounded "$CASE_TIMEOUT" "$PODMAN_BIN" exec "$CONTAINER_NAME" "$@" > "$output" 2> "$error"; then
    status=0
  else
    status=$?
  fi
  printf '%s\n' "$status" > "$LOG_DIR/$slug.rc"
  if [[ " $allowed_codes " != *" $status "* ]]; then
    printf '\n--- %s stderr ---\n' "$slug" >&2
    tail -n 30 "$error" >&2 || true
    printf '\n--- %s stdout (truncated) ---\n' "$slug" >&2
    head -c 2000 "$output" >&2 || true
    printf '\n' >&2
    printf 'rhel10-smoke: FAIL: %s exited %s (allowed: %s)\n' "$slug" "$status" "$allowed_codes" >&2
    return 1
  fi
  say "ok $slug (exit $status)"
}

run_case diagnostic_suite 0 \
  python3 /kit/scripts/diagnostics/diagnostic_suite.py --json \
  --checks os,memory,disk,systemd,listeners --disk-path /
run_case sshd_policy_audit 0 \
  python3 /kit/scripts/security/sshd_policy_audit.py --json
run_case firewall_explain 0 \
  python3 /kit/scripts/network/firewall_explain.py --port 22 --zone public --json
run_case dnf_update_impact 0 \
  python3 /kit/scripts/operations/dnf_update_impact.py --json
run_case sudo_policy_explainer 0 \
  python3 /kit/scripts/operations/sudo_policy_explainer.py smokeuser --json
run_case reboot_preflight "0 1" \
  python3 /kit/scripts/operations/reboot_preflight.py --json

python3 - "$LOG_DIR" <<'PY'
import json
import pathlib
import sys

root = pathlib.Path(sys.argv[1])

def expect(condition: object, slug: str, message: str) -> None:
    if not condition:
        raise SystemExit(f"{slug}: {message}")

for slug in ("diagnostic_suite", "sshd_policy_audit", "firewall_explain", "dnf_update_impact", "sudo_policy_explainer", "reboot_preflight"):
    path = root / f"{slug}.json"
    expect(path.is_file(), slug, "missing JSON output")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{slug}: invalid JSON: {exc}") from exc
    expect(isinstance(data, dict), slug, "output is not a JSON object")
    if slug == "diagnostic_suite":
        expect(isinstance(data.get("checks"), list) and data["checks"], slug, "checks list missing")
    elif slug == "sshd_policy_audit":
        expect(isinstance(data.get("settings"), dict), slug, "settings missing")
        expect(isinstance(data.get("findings"), list), slug, "findings list missing")
    elif slug == "firewall_explain":
        expect(isinstance(data.get("decision"), dict), slug, "decision missing")
    elif slug == "dnf_update_impact":
        expect("pending_updates" in data, slug, "pending_updates missing")
        expect(isinstance(data.get("updates"), list), slug, "updates list missing")
    elif slug == "sudo_policy_explainer":
        expect(isinstance(data.get("rules"), list), slug, "rules list missing")
        expect(data.get("user") == "smokeuser", slug, "user should be smokeuser")
    elif slug == "reboot_preflight":
        expect(data.get("verdict") in {"READY", "REVIEW", "BLOCKED"}, slug, "unexpected verdict")

print("rhel10-smoke: JSON validation passed for all six checks")
PY

say "PASS: RHEL 10-family smoke checks passed for $IMAGE"
