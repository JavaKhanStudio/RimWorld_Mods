#!/usr/bin/env bash
# crash-rate.sh [N]: does the installed game still die in its own runtime headless (r43)? Runs
# tools/run-game.sh up to N times (default 24, ~35 s each), stops at the first run that does not
# exit 0 and keeps its output and Player.log. The lock is released between runs, so other
# sessions' runs get in. Output: _scratch/r43/. Exit 0: N clean runs.
set -u
repo=$(cd "$(dirname "$0")/../.." && pwd); n=${1:-24}; out="$repo/_scratch/r43"
mkdir -p "$out"
echo "coreclr.dll: $(sha256sum /mnt/e/steam/steamapps/common/RimWorld/coreclr.dll | cut -c1-16)"
for ((i = 1; i <= n; i++)); do
  "$repo/tools/run-game.sh" >"$out/run.out" 2>"$out/run.err"; rc=$?
  echo "run $i: exit $rc, $(grep -m1 '^RimWorld exited' "$out/run.err")"
  [ $rc = 0 ] || { cat "$out/run.err"; cp "$repo/_scratch/gamedata/Player.log" "$out/failed-Player.log"; exit 1; }
  sleep 2   # a waiting session takes the lock here
done
echo "$n runs, no crash"
