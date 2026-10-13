#!/usr/bin/env bash
# run-game.sh: the only way an agent starts RimWorld (Simon's decision d1, answer C:
# "an agent may launch it, but only with -quicktest and the sound off").
#
# The flags are fixed here, never taken from the caller:
#   -headless       no window, no graphics device, audio on the null output (docs/waylith.md §3)
#   -quicktest      straight into a generated test map
#   -QuitAfterBoot  the game shuts itself down once loaded
#   -savedatafolder Simon's own config, mod list and saves are never read or written:
#                   the run uses _scratch/gamedata/ (gitignored), seeded from tools/gamedata/
#   -NoCrashDialog  a crash ends the process instead of waiting on a dialog nobody sees
# A timeout kills it if it does not quit. Then the run's Player.log is copied beside the data.
#
# Usage: tools/run-game.sh            (no arguments: there is nothing to choose)
# RUN_GAME_SEED=<dir> seeds the data folder (the mod list) from <dir> instead of tools/gamedata:
# a test that loads a test mod passes its own Config/ModsConfig.xml (tests/patcher-failure/run.sh).
# Prints the path of the copied log; exit code is the game's (124 = timed out).
set -u
[ $# -eq 0 ] || { echo "run-game.sh takes no arguments: its flags are fixed (d1)" >&2; exit 2; }

repo=$(cd "$(dirname "$0")/.." && pwd)
game=/mnt/e/steam/steamapps/common/RimWorld
log_dir="/mnt/c/Users/Simon/AppData/LocalLow/Ludeon Studios/RimWorld by Ludeon Studios/Logs"
data="$repo/_scratch/gamedata"
timeout_s=${RUN_GAME_TIMEOUT:-900}

if tasklist.exe /FI "IMAGENAME eq RimWorld.exe" 2>/dev/null | grep -qi rimworld.exe; then
  echo "RimWorld is already running (Simon is playing?): not starting a second one" >&2
  exit 3
fi

mkdir -p "$data/Config"
# Seed the isolated data folder (the mod list to load) from the repo's copy, if there is one.
seed=${RUN_GAME_SEED:-$repo/tools/gamedata}
[ -d "$seed" ] && cp -r "$seed/." "$data/"

start=$(date +%s)
( cd "$game" && timeout "$timeout_s" ./RimWorld.exe -headless -quicktest -QuitAfterBoot \
    -NoCrashDialog -savedatafolder="$(wslpath -w "$data")" ) >"$data/stdout.log" 2>&1
rc=$?
echo "RimWorld exited $rc after $(( $(date +%s) - start ))s" >&2
if [ $rc -eq 124 ]; then
  taskkill.exe /IM RimWorld.exe /F >/dev/null 2>&1
fi

if [ -f "$log_dir/Player.log" ] && [ "$(stat -c %Y "$log_dir/Player.log")" -ge "$start" ]; then
  cp "$log_dir/Player.log" "$data/Player.log"
  echo "$data/Player.log"
else
  echo "no Player.log written by this run (looked in $log_dir); stdout in $data/stdout.log" >&2
  [ $rc -eq 0 ] && rc=4
fi
exit $rc
