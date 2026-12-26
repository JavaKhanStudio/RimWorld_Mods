#!/usr/bin/env bash
# r168: what the static texture atlas costs a headless start. Starts with it and without it, in turn, under one hold of the game lock.
# Usage: tools/r168/run.sh [pairs, default 3]    about 1 minute a pair; one line of times a start, exit 0 if every start played
set -u
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd)
mods=$repo
. "$mods/tools/testkit/kit.sh" || exit 2
kit_start "$@"
kit_build
kit_seed all
export R168_SKIP WSLENV="${WSLENV:+$WSLENV:}R168_SKIP"
for ((i = 1; i <= ${1:-3}; i++)); do
  for R168_SKIP in 0 1; do
    t=$(date +%s.%N)
    kit_run 180 >/dev/null
    t=$(awk "BEGIN { printf \"%.1f\", $(date +%s.%N) - $t }")
    cp "$log" "$work/Player-$i-$R168_SKIP.log"
    echo "start $i, whole run $t s: $(grep -oE 'times: .*' "$log" | tr -d '\r')"
    kit_read >"$work/read.txt" || rc=1
    [ $rc = 0 ] || { cat "$work/read.txt"; exit 1; }
  done
done
exit $rc
