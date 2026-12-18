#!/usr/bin/env bash
# Wait for a host to return with a different kernel boot_id after a reboot.
set -Eeuo pipefail
IFS=$'\n\t'

usage() {
  cat <<'EOF'
Usage: wait-for-reboot.sh HOST --old-boot-id ID [--user USER] [--port 22]
                               [--timeout 600] [--interval 5] [--ssh-option OPT]
       wait-for-reboot.sh HOST --capture

Wait until SSH reaches HOST and /proc/sys/kernel/random/boot_id differs from
the boot ID captured before the reboot. It never runs a reboot command.

Capture the old ID before rebooting:
  old=$(wait-for-reboot.sh host.example --user ops --capture)
  ssh ops@host.example 'sudo systemctl reboot'
  wait-for-reboot.sh host.example --user ops --old-boot-id "$old"

Options:
  --ssh-option OPT   extra ssh -o option (repeatable, e.g. ProxyJump=bastion)
  --timeout SEC      total wait budget (default: 600)
  --interval SEC     seconds between polls (default: 5)

Exit codes: 0 = new boot ID observed, 1 = timeout/SSH error, 2 = usage error.
EOF
}

die_usage() {
  printf 'wait-for-reboot: %s\n' "$1" >&2
  printf 'Use --help for usage.\n' >&2
  exit 2
}

host=""
user=""
port=22
timeout=600
interval=5
old_boot_id=""
capture=0
ssh_options=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --user) [[ $# -ge 2 ]] || die_usage '--user needs a value'; user=$2; shift 2 ;;
    --user=*) user=${1#*=}; shift ;;
    --port) [[ $# -ge 2 ]] || die_usage '--port needs a value'; port=$2; shift 2 ;;
    --port=*) port=${1#*=}; shift ;;
    --timeout) [[ $# -ge 2 ]] || die_usage '--timeout needs a value'; timeout=$2; shift 2 ;;
    --timeout=*) timeout=${1#*=}; shift ;;
    --interval) [[ $# -ge 2 ]] || die_usage '--interval needs a value'; interval=$2; shift 2 ;;
    --interval=*) interval=${1#*=}; shift ;;
    --old-boot-id) [[ $# -ge 2 ]] || die_usage '--old-boot-id needs a value'; old_boot_id=$2; shift 2 ;;
    --old-boot-id=*) old_boot_id=${1#*=}; shift ;;
    --ssh-option) [[ $# -ge 2 ]] || die_usage '--ssh-option needs a value'; ssh_options+=("-o" "$2"); shift 2 ;;
    --ssh-option=*) ssh_options+=("-o" "${1#*=}"); shift ;;
    --capture) capture=1; shift ;;
    -h|--help) usage; exit 0 ;;
    -*) die_usage "unknown option: $1" ;;
    *)
      [[ -z $host ]] || die_usage 'only one HOST is accepted'
      host=$1
      shift
      ;;
  esac
done

[[ -n $host ]] || die_usage 'HOST is required'
[[ $port =~ ^[0-9]+$ ]] || die_usage '--port must be an integer'
[[ $timeout =~ ^[0-9]+$ ]] && (( timeout > 0 )) || die_usage '--timeout must be a positive integer'
[[ $interval =~ ^[0-9]+([.][0-9]+)?$ ]] || die_usage '--interval must be a positive number'
if (( capture == 0 )); then
  [[ -n $old_boot_id ]] || die_usage '--old-boot-id is required unless --capture is used'
fi
command -v ssh >/dev/null 2>&1 || { printf 'wait-for-reboot: ssh is required\n' >&2; exit 1; }

target=$host
if [[ -n $user ]]; then
  target="${user}@${host}"
fi

read_remote_boot_id() {
  local output
  if (( ${#ssh_options[@]} > 0 )); then
    output=$(ssh -o BatchMode=yes -o ConnectTimeout=3 -p "$port" "${ssh_options[@]}" "$target" 'cat /proc/sys/kernel/random/boot_id')
  else
    output=$(ssh -o BatchMode=yes -o ConnectTimeout=3 -p "$port" "$target" 'cat /proc/sys/kernel/random/boot_id')
  fi
  output=${output//$'\r'/}
  output=${output//$'\n'/}
  printf '%s' "$output"
}

if (( capture == 1 )); then
  if ! current=$(read_remote_boot_id); then
    printf 'wait-for-reboot: cannot read boot_id from %s\n' "$host" >&2
    exit 1
  fi
  printf '%s\n' "$current"
  exit 0
fi

start=$(date +%s)
while :; do
  if current=$(read_remote_boot_id 2>/dev/null) && [[ -n $current && $current != "$old_boot_id" ]]; then
    printf 'wait-for-reboot: host returned with new boot_id %s\n' "$current"
    exit 0
  fi
  elapsed=$(( $(date +%s) - start ))
  if (( elapsed >= timeout )); then
    printf 'wait-for-reboot: timed out after %ds waiting for a new boot_id on %s\n' "$elapsed" "$host" >&2
    exit 1
  fi
  printf 'wait-for-reboot: waiting for %s to reboot (elapsed %ds)\n' "$host" "$elapsed" >&2
  sleep "$interval"
done
