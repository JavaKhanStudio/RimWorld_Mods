#!/usr/bin/env bash
# r101: one Mining world test with the time of every shell step, so build, start and checks can be told apart.
# Usage: tools/r101/trace-run.sh <test> <out dir>     then: tools/r101/phases.py <out dir>
# SHELLOPTS carries xtrace into build.sh, deploy.sh and run-game.sh; fd 214 keeps the trace out of their output.
set -u
repo=$(cd "$(dirname "$0")/../.." && pwd); t=$1; out=$2; mkdir -p "$out"
exec 214>"$out/trace.txt"
export BASH_XTRACEFD=214 PS4='+$EPOCHREALTIME ${BASH_SOURCE##*/}:$LINENO ' RUN_GAME_LOCK_WAIT=${RUN_GAME_LOCK_WAIT:-7000}
echo "asked $(date +%s.%N)" >"$out/times.txt"
"$repo/tools/with-game-lock.sh" env SHELLOPTS=xtrace bash -c 'echo "locked $(date +%s.%N)" >>"$1/times.txt"; exec "$2"' _ "$out" \
  "$repo/../RimWorld_MiningWorld/tests/$t/run.sh" >"$out/out.txt" 2>&1
echo "ended $(date +%s.%N) rc $?" >>"$out/times.txt"
