#!/usr/bin/env bash
# Prove two tools/run-game.sh started 1 s apart in one checkout run one after the other (r34):
# board sessions share this checkout, and with it _scratch/gamedata and the sandbox mod folder.
# Each run's Player.log is copied the moment its run-game.sh returns (the next run only
# rewrites _scratch/gamedata/Player.log when it ends). Checks:
#   - both runs exited 0, and the second said it was waiting for the lock;
#   - each log has RimLib's load line, and the first log's last line is older than the second's
#     first (the two games never overlapped).
# Usage: tests/run-lock/run.sh    exit 0 only if every check passes.
set -u
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
work="$repo/_scratch/run-lock"
rm -rf "$work" && mkdir -p "$work"

run() {  # run <name>: one run-game.sh, its log copied as soon as it returns
  local log rc
  log=$("$repo/tools/run-game.sh" 2>"$work/$1.err"); rc=$?
  [ -n "$log" ] && cp "$log" "$work/$1.log"
  echo $rc >"$work/$1.rc"
}
run a & sleep 1; run b & wait

stamp() { grep -oE '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9:.]+' "$1" | sed -n "$2"; }  # first (1p) or last ($p) time
rc=0
check() {  # check <what> <command...>
  if "${@:2}"; then echo "ok   $1"; else echo "FAIL $1"; rc=1; fi
}
check "first run exited 0 (got $(cat "$work/a.rc"))" [ "$(cat "$work/a.rc")" = 0 ]
check "second run exited 0 (got $(cat "$work/b.rc"))" [ "$(cat "$work/b.rc")" = 0 ]
check "second run waited for the lock" grep -qF "another run holds" "$work/b.err"
for r in a b; do
  check "run $r: RimLib loaded" grep -qF "[RimLib] " "$work/$r.log"
done
a_end=$(stamp "$work/a.log" '$p'); b_start=$(stamp "$work/b.log" 1p)
check "first game ended ($a_end) before the second started ($b_start)" [ "$a_end" \< "$b_start" ]
cat "$work/b.err" >&2
exit $rc
