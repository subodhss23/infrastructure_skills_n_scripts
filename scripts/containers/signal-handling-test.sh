#!/usr/bin/env bash
# Verify that a container handles SIGTERM and exits within a deadline.
set -Eeuo pipefail
IFS=$'\n\t'

usage() {
  cat <<'EOF'
Usage: signal-handling-test.sh --image IMAGE [--runtime auto|podman|docker]
                               [--timeout 20] [--expected-exit 0]
                               [--ready-delay 1] [--name NAME] [-- ARGS...]

Start an isolated container, send SIGTERM, measure shutdown time, and assert
the exit code. Assets are removed with the runtime afterwards. This is a
container conformance test; it never touches a production workload.

  --runtime auto     use podman if installed, otherwise docker
  --ready-delay SEC  wait before sending SIGTERM (default: 1)
  -- ARGS...         passed as the container command arguments

Exit codes: 0 = passed, 1 = failed/timeout/runtime error, 2 = usage error.
EOF
}

die_usage() {
  printf 'signal-handling-test: %s\n' "$1" >&2
  printf 'Use --help for usage.\n' >&2
  exit 2
}

image=""
runtime="auto"
timeout=20
expected_exit=0
ready_delay=1
name=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --image) [[ $# -ge 2 ]] || die_usage '--image needs a value'; image=$2; shift 2 ;;
    --image=*) image=${1#*=}; shift ;;
    --runtime) [[ $# -ge 2 ]] || die_usage '--runtime needs a value'; runtime=$2; shift 2 ;;
    --runtime=*) runtime=${1#*=}; shift ;;
    --timeout) [[ $# -ge 2 ]] || die_usage '--timeout needs a value'; timeout=$2; shift 2 ;;
    --timeout=*) timeout=${1#*=}; shift ;;
    --expected-exit) [[ $# -ge 2 ]] || die_usage '--expected-exit needs a value'; expected_exit=$2; shift 2 ;;
    --expected-exit=*) expected_exit=${1#*=}; shift ;;
    --ready-delay) [[ $# -ge 2 ]] || die_usage '--ready-delay needs a value'; ready_delay=$2; shift 2 ;;
    --ready-delay=*) ready_delay=${1#*=}; shift ;;
    --name) [[ $# -ge 2 ]] || die_usage '--name needs a value'; name=$2; shift 2 ;;
    --name=*) name=${1#*=}; shift ;;
    -h|--help) usage; exit 0 ;;
    --) shift; break ;;
    -*) die_usage "unknown option: $1" ;;
    *) die_usage "unexpected argument: $1 (put container arguments after --)" ;;
  esac
done

[[ -n $image ]] || die_usage '--image is required'
[[ $runtime =~ ^(auto|podman|docker)$ ]] || die_usage '--runtime must be auto, podman, or docker'
[[ $timeout =~ ^[0-9]+$ ]] && (( timeout > 0 )) || die_usage '--timeout must be a positive integer'
[[ $ready_delay =~ ^[0-9]+([.][0-9]+)?$ ]] || die_usage '--ready-delay must be a positive number'
[[ $expected_exit =~ ^[0-9]+$ ]] || die_usage '--expected-exit must be a non-negative integer'
[[ -n $name ]] || name="signal-test-$$-$RANDOM"

if [[ $runtime == auto ]]; then
  if command -v podman >/dev/null 2>&1; then
    runtime=podman
  elif command -v docker >/dev/null 2>&1; then
    runtime=docker
  else
    printf 'signal-handling-test: podman or docker is required\n' >&2
    exit 1
  fi
fi
command -v "$runtime" >/dev/null 2>&1 || { printf 'signal-handling-test: %s not found\n' "$runtime" >&2; exit 1; }

started=0
cleanup() {
  if (( started == 1 )); then
    "$runtime" rm -f "$name" >/dev/null 2>&1 || true
    started=0
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

printf 'signal-handling-test: starting %s container %s\n' "$runtime" "$name" >&2
"$runtime" run -d --name "$name" "$image" "$@" >/dev/null
started=1

sleep "$ready_delay"
running=$("$runtime" inspect -f '{{.State.Running}}' "$name" 2>/dev/null || true)
if [[ $running != true ]]; then
  printf 'signal-handling-test: container was not running before SIGTERM (running=%s)\n' "${running:-unknown}" >&2
  exit 1
fi

started_at=$SECONDS
"$runtime" kill --signal TERM "$name" >/dev/null
while (( SECONDS - started_at < timeout )); do
  running=$("$runtime" inspect -f '{{.State.Running}}' "$name" 2>/dev/null || printf 'false')
  [[ $running == true ]] || break
  sleep 0.2
done

if [[ ${running:-true} == true ]]; then
  printf 'signal-handling-test: FAIL: still running %ds after SIGTERM\n' "$timeout" >&2
  exit 1
fi

exit_code=$("$runtime" inspect -f '{{.State.ExitCode}}' "$name")
oom_killed=$("$runtime" inspect -f '{{.State.OOMKilled}}' "$name" 2>/dev/null || printf 'false')
elapsed=$((SECONDS - started_at))
if [[ $oom_killed == true ]]; then
  printf 'signal-handling-test: FAIL: container was OOM-killed\n' >&2
  exit 1
fi
if [[ $exit_code != "$expected_exit" ]]; then
  printf 'signal-handling-test: FAIL: exit code %s, expected %s after %ds\n' "$exit_code" "$expected_exit" "$elapsed" >&2
  exit 1
fi
printf 'signal-handling-test: PASS: image %s exited %s in %ds after SIGTERM\n' "$image" "$exit_code" "$elapsed"
exit 0
