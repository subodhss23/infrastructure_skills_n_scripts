#!/usr/bin/env bash
# Snapshot selected files (hash, mode, owner) and verify they still match.
set -Eeuo pipefail
IFS=$'\n\t'

usage() {
  cat <<'EOF'
Usage:
  file-state-snapshot.sh snapshot --manifest FILE -- PATH [PATH...]
  file-state-snapshot.sh verify --manifest FILE

Record SHA-256, mode, uid, and gid for regular files. Directories are walked
recursively. Later, verify reports CONTENT, META, or MISSING differences and
exits non-zero. Paths are recorded as given; prefer absolute paths. Paths with
tabs or newlines are rejected. The snapshot writes only the chosen manifest.

Example:
  file-state-snapshot.sh snapshot --manifest /tmp/etc.before -- /etc/ssh/sshd_config
  file-state-snapshot.sh verify --manifest /tmp/etc.before
EOF
}

die_usage() {
  printf 'file-state-snapshot: %s\n' "$1" >&2
  printf 'Use --help for usage.\n' >&2
  exit 2
}

if [[ $# -eq 0 ]]; then
  die_usage 'missing subcommand'
fi
case "$1" in
  -h|--help) usage; exit 0 ;;
  snapshot|verify) mode=$1; shift ;;
  *) die_usage "unknown subcommand: $1" ;;
esac

manifest=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --manifest) [[ $# -ge 2 ]] || die_usage '--manifest needs a value'; manifest=$2; shift 2 ;;
    --manifest=*) manifest=${1#*=}; shift ;;
    --) shift; break ;;
    -h|--help) usage; exit 0 ;;
    -*) die_usage "unknown option: $1" ;;
    *) break ;;
  esac
done
[[ -n $manifest ]] || die_usage '--manifest is required'

file_hash() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum -- "$1" | awk 'NR == 1 {print $1}'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 -- "$1" | awk 'NR == 1 {print $1}'
  else
    printf 'file-state-snapshot: need sha256sum or shasum\n' >&2
    return 1
  fi
}

file_meta() {
  if stat -c '%a:%u:%g' /dev/null >/dev/null 2>&1; then
    stat -c '%a:%u:%g' -- "$1"
  else
    stat -f '%Lp:%u:%g' -- "$1"
  fi
}

emit_file() {
  local file=$1
  case "$file" in
    *$'\t'*|*$'\n'*)
      printf 'file-state-snapshot: path with tab or newline is unsupported: %q\n' "$file" >&2
      exit 1
      ;;
  esac
  local digest meta
  digest=$(file_hash "$file") || exit 1
  meta=$(file_meta "$file") || exit 1
  printf '%s\t%s\t%s\n' "$digest" "$meta" "$file"
}

if [[ $mode == snapshot ]]; then
  [[ $# -gt 0 ]] || die_usage 'snapshot needs at least one PATH after --'
  for target in "$@"; do
    [[ -e $target ]] || { printf 'file-state-snapshot: missing path: %s\n' "$target" >&2; exit 1; }
  done
  temp_manifest=$(mktemp "${manifest}.tmp.XXXXXX")
  trap 'rm -f -- "$temp_manifest"' EXIT
  printf '# file-state-snapshot v1\n' > "$temp_manifest"
  for target in "$@"; do
    if [[ -d $target ]]; then
      while IFS= read -r -d '' file; do
        emit_file "$file"
      done < <(find "$target" -type f -print0) >> "$temp_manifest"
    else
      emit_file "$target" >> "$temp_manifest"
    fi
  done
  LC_ALL=C sort -o "$temp_manifest" "$temp_manifest"
  mv -- "$temp_manifest" "$manifest"
  trap - EXIT
  printf 'file-state-snapshot: wrote %s\n' "$manifest"
  exit 0
fi

[[ $# -eq 0 ]] || die_usage 'verify takes no PATH arguments'
[[ -f $manifest ]] || { printf 'file-state-snapshot: manifest not found: %s\n' "$manifest" >&2; exit 1; }
checked=0
changed=0
while IFS=$'\t' read -r expected_hash expected_meta path; do
  [[ -z $path || $path == \#* ]] && continue
  checked=$((checked + 1))
  if [[ ! -e $path ]]; then
    printf 'MISSING %s\n' "$path"
    changed=$((changed + 1))
    continue
  fi
  current_hash=$(file_hash "$path") || exit 1
  current_meta=$(file_meta "$path") || exit 1
  if [[ $current_hash != "$expected_hash" ]]; then
    printf 'CONTENT %s\n' "$path"
    changed=$((changed + 1))
  fi
  if [[ $current_meta != "$expected_meta" ]]; then
    printf 'META %s (was %s, now %s)\n' "$path" "$expected_meta" "$current_meta"
    changed=$((changed + 1))
  fi
done < "$manifest"
printf 'file-state-snapshot: checked %d file(s), %d change(s)\n' "$checked" "$changed"
(( changed == 0 ))
