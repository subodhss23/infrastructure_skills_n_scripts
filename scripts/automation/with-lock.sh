#!/usr/bin/env bash
# Run a command under a simple directory lock to prevent overlapping runs.
set -Eeuo pipefail
IFS=$'\n\t'

usage() {
  cat <<'EOF'
Usage: with-lock.sh --lock LOCKDIR [--wait SECONDS] [--timeout SECONDS] -- CMD [ARGS...]

Prevent overlapping runs with an atomic mkdir lock. The lock directory is
created in the same filesystem as LOCKDIR and removed on exit. A lock whose
recorded PID is no longer alive is treated as stale and reclaimed.

  --wait SECONDS     wait up to this long for the lock (default: 0)
  --timeout SECONDS  kill the command after this long (0 = no limit)

Uses the command's stdout/stderr unchanged. Exit status is the command's
status, 75 when the lock is busy, and 124 when the command times out.

Example:
  with-lock.sh --lock /run/lock/report.lock --wait 30 --timeout 300 -- /usr/local/bin/report

The lock path must be on a local filesystem and writable by the caller.
EOF
}

die_usage() {
  printf 'with-lock: %s\n' "$1" >&2
  printf 'Use --help for usage.\n' >&2
  exit 2
}

lock_dir=""
wait_seconds=0
timeout_seconds=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --lock) [[ $# -ge 2 ]] || die_usage '--lock needs a value'; lock_dir=$2; shift 2 ;;
    --lock=*) lock_dir=${1#*=}; shift ;;
    --wait) [[ $# -ge 2 ]] || die_usage '--wait needs a value'; wait_seconds=$2; shift 2 ;;
    --wait=*) wait_seconds=${1#*=}; shift ;;
    --timeout) [[ $# -ge 2 ]] || die_usage '--timeout needs a value'; timeout_seconds=$2; shift 2 ;;
    --timeout=*) timeout_seconds=${1#*=}; shift ;;
    -h|--help) usage; exit 0 ;;
    --) shift; break ;;
    *) die_usage "unknown option: $1" ;;
  esac
done

[[ -n $lock_dir ]] || die_usage '--lock is required'
[[ $# -gt 0 ]] || die_usage 'CMD is required after --'
[[ $wait_seconds =~ ^[0-9]+$ ]] || die_usage '--wait must be a non-negative integer'
[[ $timeout_seconds =~ ^[0-9]+$ ]] || die_usage '--timeout must be a non-negative integer'
if (( timeout_seconds > 0 )); then
  command -v timeout >/dev/null 2>&1 || { printf 'with-lock: timeout command is required for --timeout\n' >&2; exit 1; }
fi

lock_owned=0
cleanup() {
  if (( lock_owned == 1 )); then
    rm -f -- "$lock_dir/pid"
    rmdir -- "$lock_dir" 2>/dev/null || true
    lock_owned=0
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

acquire_lock() {
  if mkdir -- "$lock_dir" 2>/dev/null; then
    if ! printf '%s\n' "$$" > "$lock_dir/pid"; then
      rmdir -- "$lock_dir" 2>/dev/null || true
      printf 'with-lock: cannot write lock owner file\n' >&2
      exit 1
    fi
    lock_owned=1
    return 0
  fi

  if [[ -f $lock_dir/pid ]]; then
    local owner=""
    owner=$(cat -- "$lock_dir/pid" 2>/dev/null || true)
    if [[ $owner =~ ^[0-9]+$ ]] && ! kill -0 "$owner" 2>/dev/null; then
      local stale="${lock_dir}.stale.$$.$RANDOM"
      if mv -- "$lock_dir" "$stale" 2>/dev/null; then
        rm -rf -- "$stale"
      fi
    fi
  fi
  return 1
}

deadline=$((SECONDS + wait_seconds))
while ! acquire_lock; do
  if (( SECONDS >= deadline )); then
    printf 'with-lock: lock busy: %s\n' "$lock_dir" >&2
    exit 75
  fi
  sleep 0.2
done

printf 'with-lock: acquired %s\n' "$lock_dir" >&2
started=$SECONDS
if (( timeout_seconds > 0 )); then
  set +e
  timeout --kill-after=5 "$timeout_seconds" "$@"
  status=$?
  set -e
else
  set +e
  "$@"
  status=$?
  set -e
fi
printf 'with-lock: command exited %d after %ds\n' "$status" "$((SECONDS - started))" >&2
exit "$status"
