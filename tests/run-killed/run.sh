#!/usr/bin/env bash
# Prove a tools/run-game.sh stopped from outside takes its game with it (r93). The script that
# started it is under an outer `timeout`, which sends TERM to both, as a caller's time limit does.
# Checks: the game was running, its PID is gone, run-game.sh exited 143, it no longer holds the game
# lock, and its sandbox mod is out of the game's Mods/.
# Usage: tests/run-killed/run.sh [path to run-game.sh]    exit 0 only if every check passes.
# Not under with-game-lock.sh: the lock run-game.sh takes and frees is what is tested. An older
# run-game.sh as the argument must sit in this checkout's tools/ (it finds the repo from its path).
set -u
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
script=${1:-$repo/tools/run-game.sh}
. "$repo/tools/windows-path.sh"
work="$repo/_scratch/run-killed"; lock="$repo/_scratch/run-game.lock"
rm -rf "$work" && mkdir -p "$work"

# The outer timeout gets the same signal by hand once the game is up, whatever the machine's speed.
timeout 1800 bash -c '"$1" >"$2/out" 2>"$2/err" & p=$!; echo $p >"$2/pid"; trap "wait $p; echo \$? >$2/rc; exit" TERM; wait $p; echo $? >"$2/rc"' \
  _ "$script" "$work" &
outer=$!
until [ -s "$work/pid" ]; do sleep 0.1; done
rg=$(cat "$work/pid")
image() { tasklist.exe /FI "IMAGENAME eq RimWorld.exe" /FO CSV /NH 2>/dev/null | tr -d '\r' | awk -F'","' '/RimWorld.exe/{print $2}'; }
# Ours is the game that appears while our run-game.sh holds the lock: it refuses to start beside another.
game=
until [ -n "$game" ]; do
  kill -0 "$rg" 2>/dev/null || { echo "FAIL: run-game.sh ended before its game started:" >&2; cat "$work/err" >&2; exit 1; }
  grep -q "^pid $rg " "$lock" 2>/dev/null && [ -f "$repo/_scratch/gamedata/stdout.log" ] \
    && [ "$repo/_scratch/gamedata/stdout.log" -nt "$lock" ] && game=$(image)
  sleep 0.5
done
echo "game running: pid $game"; sleep 5
kill -TERM $outer; wait $outer 2>/dev/null
for _ in {1..40}; do [ -s "$work/rc" ] && break; sleep 0.5; done

rc=0
check() { if "${@:2}"; then echo "ok   $1"; else echo "FAIL $1"; rc=1; fi; }
gone() { ! tasklist.exe /FI "PID eq $game" /FO CSV /NH 2>/dev/null | grep -qi rimworld; }
lock_free() { flock -n "$lock" true || ! grep -q "^pid $rg " "$lock"; }
check "its RimWorld.exe ($game) is gone" gone
check "run-game.sh exited 143 (got $(cat "$work/rc" 2>/dev/null))" [ "$(cat "$work/rc" 2>/dev/null)" = 143 ]
check "it does not hold the game lock" lock_free
# Another session's run may have started since, with a sandbox folder of its own.
check "its sandbox mod is out of Mods/" bash -c '[ ! -e "$1" ] || ! flock -n "$2" true' _ \
  "/mnt/e/steam/steamapps/common/RimWorld/Mods/RimWorldMods_RunSandbox" "$lock"
sed 's/^/     /' "$work/err"
exit $rc
