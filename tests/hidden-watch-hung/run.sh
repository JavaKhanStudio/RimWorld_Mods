#!/usr/bin/env bash
# Prove that a hidden run whose window watcher hangs ends early, is refused, and leaves nothing behind (rimworld-miningworld r227).
# The hang is real: once the watcher has seen the game's hidden window, its powershell.exe is suspended from outside.
# Checks: run-game.sh says so and exits 11 soon after, and neither the game nor the watcher is left.
# Usage: tests/hidden-watch-hung/run.sh    exit 0 only if every check passes. Starts one hidden game, about 40 s.
set -u
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
[ -n "${GAME_LOCK_HELD:-}" ] || exec "$repo/tools/with-game-lock.sh" "$0" "$@"
. "$repo/tools/windows-path.sh"
data="$repo/_scratch/gamedata"; log="$data/hidden-watch.log"; err="$repo/_scratch/hidden-watch-hung.err"
rm -f "$log"
RUN_GAME_HIDDEN=r227 RUN_GAME_TIMEOUT=180 "$repo/tools/run-game.sh" >/dev/null 2>"$err" &
run=$!
until grep -q '^hidden window' "$log" 2>/dev/null; do
  kill -0 $run 2>/dev/null || { echo "FAIL: the run ended before the watcher saw a window:" >&2; cat "$err" >&2; exit 1; }
  sleep 0.2
done
pid=$(tr -d '\r' <"$log" | sed -n 's/^PID //p' | head -n1)
game=$(tasklist.exe /FI "IMAGENAME eq RimWorld.exe" /FO CSV /NH | tr -d '\r' | awk -F'","' '/RimWorld.exe/{print $2}')
powershell.exe -NoProfile -Command "Add-Type -Name N -Namespace S -MemberDefinition '[DllImport(\"ntdll.dll\")] public static extern int NtSuspendProcess(IntPtr h);'; [S.N]::NtSuspendProcess((Get-Process -Id $pid).Handle)" </dev/null | tr -d '\r' | grep -qx 0 \
  || { echo "FAIL: could not suspend the watcher, pid $pid" >&2; wait $run; exit 1; }
echo "watcher $pid suspended, game $game running"
SECONDS=0; wait $run; code=$?; took=$SECONDS

rc=0
check() { if "${@:2}"; then echo "ok   $1"; else echo "FAIL $1"; rc=1; fi; }
gone() { ! tasklist.exe /FI "PID eq $1" /FO CSV /NH 2>/dev/null | grep -qi "$2"; }
check "run-game.sh says the watcher is silent" grep -q 'no sign of life' "$err"
check "it exited 11 (got $code)" [ $code = 11 ]
check "it ended early: $took s after the hang" [ $took -le 45 ]
check "the game ($game) is gone" gone "$game" rimworld
check "the watcher ($pid) is gone" gone "$pid" powershell
sed 's/^/     /' "$err"
exit $rc
