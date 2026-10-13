#!/usr/bin/env bash
# Prove deploys wait for the game lock (r39). Before, a test's deploy.sh ran outside the lock,
# and with another session's game running, rsync failed "Permission denied" on RimLib.dll.
#   1. tests/patcher-failure and tests/tick-rate (each builds, deploys RimLib, installs a test
#      mod and runs the game) started 1 s apart: both pass, one waited on the lock.
#   2. a plain tools/run-game.sh, and tools/deploy.sh RimLib 15 s into it: the deploy waits,
#      then succeeds after the game is gone.
# Usage: tests/run-lock/deploy-overlap.sh    exit 0 only if every check passes (~3 min).
set -u
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
work="$repo/_scratch/run-lock-deploy"
rm -rf "$work" && mkdir -p "$work"
[ -z "${GAME_LOCK_HELD:-}" ] || { echo "run me outside with-game-lock.sh: I race runs on purpose" >&2; exit 2; }

job() {  # job <name> <command...>
  "${@:2}" >"$work/$1.out" 2>&1; echo $? >"$work/$1.rc"
}
rc=0
check() {  # check <what> <command...>
  if "${@:2}"; then echo "ok   $1"; else echo "FAIL $1"; rc=1; fi
}
job patcher "$repo/tests/patcher-failure/run.sh" & sleep 1; job tickrate "$repo/tests/tick-rate/run.sh" & wait
for t in patcher tickrate; do
  check "$t test passed (exit $(cat "$work/$t.rc"))" [ "$(cat "$work/$t.rc")" = 0 ]
  check "$t: no deploy failure" bash -c "! grep -qE 'Permission denied|FAIL: tools/deploy.sh' '$work/$t.out'"
done
check "one of them waited on the lock" grep -qF "another run holds" "$work/patcher.out" "$work/tickrate.out"

job game "$repo/tools/run-game.sh" &
sleep 15; job deploy "$repo/tools/deploy.sh" RimLib; wait
check "plain run exited 0 (got $(cat "$work/game.rc"))" [ "$(cat "$work/game.rc")" = 0 ]
check "deploy during the run waited on the lock" grep -qF "deploy.sh: another run holds" "$work/deploy.out"
check "then deployed (exit $(cat "$work/deploy.rc"))" [ "$(cat "$work/deploy.rc")" = 0 ]
grep -h "Permission denied" "$work"/*.out
exit $rc
