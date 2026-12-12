#!/bin/bash
# Runs the jd-to-agent skill headless in a staging folder and streams its
# stream-json output to stdout, keeping a copy in <run>/build.log.
#   build.sh <run-dir> <claude-bin> <permission-mode> <prompt-file> [add-dir...]
set -uo pipefail
run=$1 claude=$2 mode=$3 prompt=$4
shift 4
cd "$run" || { echo "cannot enter $run"; exit 2; }
adds=()
for d in "$@"; do adds+=(--add-dir "$d"); done
/bin/bash "$(dirname "$0")/clean-env.sh" "$claude" -p "$(cat "$prompt")" \
  --output-format stream-json --verbose \
  --permission-mode "$mode" \
  "${adds[@]}" 2>&1 | tee -a "$run/build.log"
exit "${PIPESTATUS[0]}"
