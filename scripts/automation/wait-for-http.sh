#!/usr/bin/env bash
# Wait for an HTTP(S) endpoint to return an accepted status before continuing.
set -Eeuo pipefail
IFS=$'\n\t'

usage() {
  cat <<'EOF'
Usage: wait-for-http.sh --url URL [--expect 200] [--timeout 60] [--interval 2]

Retry GET requests until URL returns an expected HTTP status. Defaults:
expect=200, timeout=60 seconds, interval=2 seconds. Response bodies are not
printed. Does not follow redirects or change the target.

Examples:
  wait-for-http.sh --url http://127.0.0.1:8080/healthz
  wait-for-http.sh --url https://example.test/ready --expect 200,204 --timeout 120

Exit codes: 0 = ready, 1 = timed out/runtime error, 2 = usage error.
EOF
}

die_usage() {
  printf 'wait-for-http: %s\n' "$1" >&2
  printf 'Use --help for usage.\n' >&2
  exit 2
}

url=""
expect="200"
timeout=60
interval=2

while [[ $# -gt 0 ]]; do
  case "$1" in
    --url)
      [[ $# -ge 2 ]] || die_usage '--url needs a value'
      url=$2
      shift 2
      ;;
    --url=*)
      url=${1#*=}
      shift
      ;;
    --expect)
      [[ $# -ge 2 ]] || die_usage '--expect needs a value'
      expect=$2
      shift 2
      ;;
    --expect=*)
      expect=${1#*=}
      shift
      ;;
    --timeout)
      [[ $# -ge 2 ]] || die_usage '--timeout needs a value'
      timeout=$2
      shift 2
      ;;
    --timeout=*)
      timeout=${1#*=}
      shift
      ;;
    --interval)
      [[ $# -ge 2 ]] || die_usage '--interval needs a value'
      interval=$2
      shift 2
      ;;
    --interval=*)
      interval=${1#*=}
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      die_usage "unknown option: $1"
      ;;
  esac
done

[[ -n $url ]] || die_usage '--url is required'
[[ $expect =~ ^[0-9]{3}(,[0-9]{3})*$ ]] || die_usage '--expect must be comma-separated HTTP status codes'
[[ $timeout =~ ^[0-9]+$ ]] && (( timeout > 0 )) || die_usage '--timeout must be a positive integer'
[[ $interval =~ ^[0-9]+([.][0-9]+)?$ ]] || die_usage '--interval must be a positive number'
command -v curl >/dev/null 2>&1 || { printf 'wait-for-http: curl is required\n' >&2; exit 1; }

start=$SECONDS
attempt=0
while :; do
  attempt=$((attempt + 1))
  if http_code=$(curl -sS -o /dev/null -w '%{http_code}' --connect-timeout 5 --max-time 10 "$url"); then
    curl_status=0
  else
    curl_status=$?
    http_code="000"
  fi

  if [[ $http_code =~ ^[0-9]{3}$ ]] && [[ ",$expect," == *",$http_code,"* ]]; then
    printf 'wait-for-http: ready after %d attempt(s): HTTP %s %s\n' "$attempt" "$http_code" "$url"
    exit 0
  fi

  elapsed=$((SECONDS - start))
  if (( elapsed >= timeout )); then
    printf 'wait-for-http: timed out after %ds (last HTTP %s, curl %d)\n' "$elapsed" "$http_code" "$curl_status" >&2
    exit 1
  fi
  printf 'wait-for-http: attempt %d: HTTP %s (curl %d); retrying in %ss\n' "$attempt" "$http_code" "$curl_status" "$interval" >&2
  sleep "$interval"
done
