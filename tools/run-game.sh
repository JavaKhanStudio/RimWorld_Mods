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
# -savedatafolder does not move Application.persistentDataPath (LocalLow\Ludeon Studios\RimWorld
# by Ludeon Studios\), and mods build their own folders from it: Twitch Toolkit rewrote Simon's
# TwitchToolkit/StoreItems.json on a test run (r23). So every run:
#   - loads tools/run-sandbox FIRST in the mod list, whatever the seed says: it repoints
#     persistentDataPath at the run's data folder before any later mod reads it;
#   - run-sandbox also points Waylith's crash reports (LogDataPath/Crashes) at the run's data
#     folder (r32); one written to LocalLow anyway (a crash before run-sandbox's constructor)
#     is moved into _scratch/gamedata/Crashes/ and the run exits 7;
#   - starts the game with DOTNET_DbgMiniDumpName pointing at the run's data folder (r44): since
#     1.7.5041 the crash handler keeps Crashes/.pending/<pid>/ while the game runs, from before
#     any mod loads, at the LocalLow path RimWorld.runtimeconfig.json gives (docs/waylith.md §3);
#   - lists every file of LocalLow outside Logs/ (size, mtime) before and after, and exits 5,
#     naming them, if any changed. The run is not trusted until that is fixed.
#
# Usage: tools/run-game.sh            (no arguments: there is nothing to choose)
# RUN_GAME_SEED=<dir> seeds the data folder (the mod list) from <dir> instead of tools/gamedata:
# a test that loads a test mod passes its own Config/ModsConfig.xml (tests/patcher-failure/run.sh).
# RUN_GAME_WINDOWED=<ticket ref> drops -headless for one run: a real window on Simon's desktop, still
# muted, 1600x900, not fullscreen (Prefs.xml, put back afterwards). It needs Simon's yes ON THAT
# TICKET, each time: the first was RimWorld_TwitchMod r31, one run to screenshot a settings window.
# RUN_GAME_HIDDEN=<ticket ref> takes pictures with nothing on the desktop (rimworld-miningworld r98):
# -NoWindow, the engine draws and ScreenCapture works, but its window is never shown. Muted like the
# windowed run. No yes needed (Simon, r98: "whenever a ticket needs a picture"); it uses the graphics
# card, so only for a picture. tools/hidden-watch.ps1 watches, and stops the game if a window shows.
# Another run, or a deploy, of this checkout makes it wait (RUN_GAME_LOCK_WAIT, 1200 s; r34).
# Prints the path of the copied log. Exit code: 0 ok, 124 timed out, 9 the game failed (its
# code and Windows fault are printed: never passed on, r42), 3 if RimWorld
# is already running or the other run held the lock too long, 5 if LocalLow changed outside
# Logs/ or could not be listed after the run, 6 if the run could not be set up (the sandbox mod,
# LocalLow's list, a hidden run's mute or watcher), 7 if a crash report landed in
# LocalLow (moved out), 8 if the game crashed but exited 0 (the run wrote a crash report).
# 129, 130 or 143 if a signal (HUP, INT, TERM) stopped it: it stops its own game first, by PID,
# and skips the LocalLow and crash-report checks (r93). KILL cannot be caught: the game stays.
# 11 if a hidden run showed a window, or cannot prove that it did not (hidden-watch.log in the data folder);
# its game is stopped at once if the watcher gives no sign of life for 10 s (r227).
# 12 if the game failed before its first map: an 'Exception from asynchronous event' logged before run-sandbox's
# "the first map is ready" (or the kit's first line, for a test at the menu). No map will ever come, and a test
# that waits for one would hold the lock until the limit (r263), so its game is stopped at once and the line named.
# 10 if tasklist.exe is missing or fails, so nothing can say whether Simon is playing.
# Every crash report of the run is named on stderr.
set -u
case ${RUN_GAME_WINDOWED:-} in
  ""|r[0-9]*) ;;
  *) echo "RUN_GAME_WINDOWED is the ref of the ticket Simon said yes on (r31), not '$RUN_GAME_WINDOWED'" >&2; exit 2 ;;
esac
case ${RUN_GAME_HIDDEN:-} in
  ""|r[0-9]*) ;;
  *) echo "RUN_GAME_HIDDEN is the ref of the ticket that needs a picture, not '$RUN_GAME_HIDDEN'" >&2; exit 2 ;;
esac
[ -z "${RUN_GAME_HIDDEN:-}" ] || [ -z "${RUN_GAME_WINDOWED:-}" ] || { echo "RUN_GAME_HIDDEN or RUN_GAME_WINDOWED, not both" >&2; exit 2; }
[ $# -eq 0 ] || { echo "run-game.sh takes no arguments: its flags are fixed (d1)" >&2; exit 2; }

repo=$(cd "$(dirname "$0")/.." && pwd)
game=/mnt/e/steam/steamapps/common/RimWorld
local_low="/mnt/c/Users/Simon/AppData/LocalLow/Ludeon Studios/RimWorld by Ludeon Studios"
log_dir="$local_low/Logs"
game_mods=$game/Mods
sandbox=RimWorldMods_RunSandbox
data="$repo/_scratch/gamedata"
timeout_s=${RUN_GAME_TIMEOUT:-900}

# One run at a time in this checkout (r34): tools/game-lock.sh. Already held if a test runs
# under tools/with-game-lock.sh.
. "$repo/tools/windows-path.sh"
. "$repo/tools/game-lock.sh"
game_lock "$repo" run-game

# An unanswered question is not "no": without tasklist.exe the guard would let a run start over
# a game Simon is playing (rimworld-superchicken r47). No match is exit 0 too, with an INFO line.
running=$(tasklist.exe /FI "IMAGENAME eq RimWorld.exe" 2>&1) \
  || { echo "tasklist.exe failed, cannot tell whether RimWorld is running: not starting ($running)" >&2; exit 10; }
if grep -qi rimworld.exe <<<"$running"; then
  echo "RimWorld is already running (Simon is playing?): not starting a second one" >&2
  exit 3
fi

mkdir -p "$data/Config"
# Seed the isolated data folder (the mod list to load) from the repo's copy, if there is one.
seed=${RUN_GAME_SEED:-$repo/tools/gamedata}
[ -d "$seed" ] && cp -r "$seed/." "$data/"

# The sandbox mod: built each run (~2 s), installed for the run only, first in the list.
work="$repo/_scratch/run-sandbox"
mkdir -p "$work/mod/1.7/Assemblies"
dotnet.exe build "$(wslpath -w "$repo/tools/run-sandbox/RunSandbox.csproj")" -nologo -v:q \
  -p:BaseIntermediateOutputPath="$(wslpath -w "$work")\\obj\\" \
  -p:OutputPath="$(wslpath -w "$work/mod/1.7/Assemblies")\\" >"$work/build.log" 2>&1 \
  || { echo "run-sandbox did not build (${work#$repo/}/build.log): not starting" >&2; exit 6; }
cp -r "$repo/tools/run-sandbox/mod/About" "$work/mod/"
prefs="$data/Config/Prefs.xml"
prefs_saved= watch_stop= watcher=
# Our own watcher, by the PID it wrote, if it does not end when asked: a hung one would stay for ever (r227).
stop_watcher() {
  [ -n "$watcher" ] || return 0
  touch "$watch_stop"
  local pid
  for _ in {1..20}; do kill -0 "$watcher" 2>/dev/null || { watcher=; return 0; }; sleep 0.25; done
  pid=$(tr -d '\r' <"$watch_log" 2>/dev/null | sed -n 's/^PID \([0-9]\+\)$/\1/p' | head -n1)
  echo "the window watcher did not end: stopping it (powershell.exe pid ${pid:-unknown})" >&2
  [ -n "$pid" ] && taskkill.exe /PID "$pid" /F >/dev/null 2>&1 </dev/null
  kill "$watcher" 2>/dev/null
  watcher=
}
cleanup() {
  rm -rf "${game_mods:?}/$sandbox"
  [ -n "$prefs_saved" ] && mv "$prefs_saved" "$prefs"
  stop_watcher
}
trap cleanup EXIT
rsync -r --delete "$work/mod/" "$game_mods/$sandbox/"
mods_config="$data/Config/ModsConfig.xml"
sed -i '/<li>javakhanstudio.runsandbox<\/li>/d; s#<activeMods>#&\n    <li>javakhanstudio.runsandbox</li>#' "$mods_config"
grep -q '<li>javakhanstudio.runsandbox</li>' "$mods_config" \
  || { echo "could not put run-sandbox in $mods_config: not starting" >&2; exit 6; }

# Windowed or hidden (see the header): sound off and a plain window come from Prefs.xml, read before anything
# plays; runInBackground, or the game stops drawing while Simon works in another window.
display=-headless
if [ -n "${RUN_GAME_WINDOWED:-}${RUN_GAME_HIDDEN:-}" ]; then
  display=${RUN_GAME_HIDDEN:+-NoWindow}
  [ -f "$prefs" ] || { echo "with graphics: no $prefs to mute (a headless run writes it): not starting" >&2; exit 6; }
  cp "$prefs" "$data/Prefs.before-windowed.xml"
  prefs_saved="$data/Prefs.before-windowed.xml"
  for kv in volumeMaster=0 volumeGame=0 volumeMusic=0 volumeAmbient=0 volumeUI=0 \
      screenWidth=1600 screenHeight=900 fullscreen=False runInBackground=True; do
    sed -i "s#<${kv%%=*}>[^<]*</#<${kv%%=*}>${kv#*=}</#" "$prefs"
    grep -q "<${kv%%=*}>${kv#*=}</" "$prefs" || { echo "with graphics: could not set $kv in $prefs: not starting" >&2; exit 6; }
  done
  if [ -n "${RUN_GAME_HIDDEN:-}" ]; then echo "hidden run for $RUN_GAME_HIDDEN: muted, drawn at 1600x900, no window on the desktop" >&2
  else echo "windowed run for $RUN_GAME_WINDOWED: a muted 1600x900 window opens on the desktop" >&2; fi
fi

# What LocalLow holds outside Logs/, to prove the run left it alone. Not LocalLow's own line:
# its mtime moves when a Crashes/ made by the run is removed (r32), and a file added at its top
# level is a line of its own anyway. Whole seconds: touch on /mnt/c keeps no more, and Crashes/
# gets its mtime put back after a report is moved out of it (r44).
# Listed by Windows: 1 s where find through /mnt/c takes 10 (r164). No END line = not the whole list.
manifest() {  # manifest <file>: fails if the list is not whole
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$(wslpath -w "$repo/tools/locallow-manifest.ps1")" \
    -Root "$(wslpath -w "$local_low")" >"$1" </dev/null && [ "$(tail -n1 "$1")" = END ]
}
manifest "$data/locallow-before.txt" || { echo "could not list LocalLow, so nothing could prove the run left it alone: not starting" >&2; exit 6; }
had_crashes=0; [ -d "$local_low/Crashes" ] && { had_crashes=1; crashes_mtime=$(stat -c %y "$local_low/Crashes"); }

# %p is the pid, filled in by the game. WSLENV hands the variable to a Windows program.
export DOTNET_DbgMiniDumpName="$(wslpath -m "$data")/Crashes/.pending/%p/crash.dmp"
export WSLENV="${WSLENV:+$WSLENV:}DOTNET_DbgMiniDumpName"
mkdir -p "$data/Crashes"
data_w=$(wslpath -w "$data")

# This run's game, by PID (r93): the RimWorld.exe started with our -savedatafolder. Never by image
# name: Simon may be playing. Killing the WSL side leaves the Windows process running, so it is
# asked of Windows, until two answers in a row are empty (a game still starting shows up late).
game_pids() {
  local q="Get-CimInstance Win32_Process -Filter \"Name='RimWorld.exe'\" -ErrorAction Stop"
  q+=" | Where-Object { (\"\$(\$_.CommandLine) \" -replace '\"','').Contains('-savedatafolder=$data_w ') }"
  q+=" | ForEach-Object { \$_.ProcessId }"
  powershell.exe -NoProfile -Command "$q" 2>/dev/null </dev/null | tr -d '\r'
}
stop_game() {
  local pids="(PowerShell did not answer)" pid none=0 try
  [ -n "$job" ] && kill "$job" 2>/dev/null
  for try in {1..20}; do
    # A question that failed is not "no game": ask again, and say so if it never answers.
    pids=$(set -o pipefail; game_pids) || { pids="(PowerShell did not answer)"; sleep 0.5; continue; }
    if [ -z "$pids" ]; then
      none=$((none + 1)); [ $none -eq 2 ] && return 0
    else
      none=0
      for pid in $pids; do
        echo "stopping this run's game: RimWorld.exe pid $pid" >&2
        taskkill.exe /PID "$pid" /F >/dev/null 2>&1 </dev/null
      done
    fi
    sleep 0.5
  done
  echo "this run's game may still be there: RimWorld.exe pid $pids" >&2
  return 1
}
# In the background, then wait: bash runs a trap only once a foreground command has ended, here
# the game's own timeout. exec, so $job is that timeout. The EXIT trap still cleans up after.
job=
stopped() { trap '' TERM INT HUP; echo "stopped by SIG$1" >&2; stop_game; exit "$2"; }
trap 'stopped HUP 129' HUP; trap 'stopped INT 130' INT; trap 'stopped TERM 143' TERM
# A hidden run starts only once the watcher watches.
if [ -n "${RUN_GAME_HIDDEN:-}" ]; then
  watch_log="$data/hidden-watch.log"
  watch_alive="$data/hidden-watch.alive"
  rm -f "$watch_log" "$data/hidden-watch.stop" "$watch_alive"
  watch_stop="$data/hidden-watch.stop"
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$(wslpath -w "$repo/tools/hidden-watch.ps1")" -Data "$data_w" \
    -Log "$data_w\\hidden-watch.log" -Stop "$data_w\\hidden-watch.stop" -Alive "$data_w\\hidden-watch.alive" \
    -MaxSeconds $((timeout_s + 120)) >"$data/hidden-watch.out" 2>&1 </dev/null 213>&- &
  watcher=$!
  for _ in {1..120}; do grep -q '^READY' "$watch_log" 2>/dev/null && break; kill -0 $watcher 2>/dev/null || break; sleep 0.25; done
  grep -q '^READY' "$watch_log" 2>/dev/null \
    || { echo "the window watcher did not start ($data/hidden-watch.out): not starting" >&2; exit 6; }
fi
start=$(date +%s)
: >"$data/stdout.log" # the loop below must not read the run before
( cd "$game" && exec timeout "$timeout_s" ./RimWorld.exe $display -quicktest -QuitAfterBoot \
    -NoCrashDialog -savedatafolder="$data_w" ) >"$data/stdout.log" 2>&1 &
job=$!
# Which comes first, the map or the exception that means there will be none (r263)? Asked until one of them
# is there; an exception after the map is the test's to report.
no_map= settled=
first_map() {
  [ -z "$settled" ] || return 0
  case $(grep -m1 -aoE '\[RunSandbox\] the first map is ready|\] held: |ERROR .*Exception from asynchronous event' "$data/stdout.log") in
    "") return 0 ;;
    ERROR*) settled=1 no_map=1 ;;
    *) settled=1; return 0 ;;
  esac
  echo "the game failed before its first map, so no map will come: stopping it" >&2
  stop_game
  return 1
}
# A hidden run nobody watches is worth nothing: end it when the watcher's number stops changing (not
# the file's date: Windows and WSL keep two clocks).
deaf=
if [ -n "${RUN_GAME_HIDDEN:-}" ]; then
  beat= beat_at=$SECONDS
  while kill -0 "$job" 2>/dev/null; do
    first_map || break
    b=$(cat "$watch_alive" 2>/dev/null)
    if [ "$b" != "$beat" ]; then beat=$b beat_at=$SECONDS
    elif [ $((SECONDS - beat_at)) -ge 10 ]; then
      echo "the window watcher gives no sign of life for 10 s: stopping the game" >&2
      deaf=1; stop_game; break
    fi
    sleep 1
  done
else
  while [ -z "$settled" ] && kill -0 "$job" 2>/dev/null; do first_map || break; sleep 0.5; done
fi
wait "$job"
rc=$?
[ -n "$settled" ] || first_map # it ended by itself between two looks
[ -n "$deaf$no_map" ] && rc=0  # stopped by us, not a failure of the game; no END line, so it exits 11
job=
echo "RimWorld exited $rc after $(( $(date +%s) - start ))s" >&2
if [ -n "$no_map" ]; then
  # The line and its stack, as far as the first line that is not of it.
  awk '/Exception from asynchronous event/ && !n { print; n = 1; next } n && (/^\[Ref / || /^([0-9:]+)? +at /) && n++ < 9 { print; next } n { exit }' \
    "$data/stdout.log" | tr -d '\r' >&2
  rc=12
elif [ $rc -eq 124 ]; then
  stop_game
elif [ $rc -ne 0 ]; then
  # The game's own code is never passed on (r42): WSL keeps only its low byte, so a native
  # crash (0xC0000005) arrives as 5 and an unhandled .NET exception (0xE0434352) as 82, and 5
  # would read as the LocalLow guard. Windows' event log has the whole fault: name it.
  fault() {  # one line for powershell: a newline in -Command ends the statement
    local q="Get-WinEvent -FilterHashtable @{LogName='Application'; ProviderName='Application Error'; Id=1000;"
    q+=" StartTime=[DateTimeOffset]::FromUnixTimeSeconds($start).LocalDateTime} -ErrorAction SilentlyContinue"
    q+=" | Where-Object { \$_.Properties[0].Value -eq 'RimWorld.exe' } | Select-Object -First 1"
    q+=" | ForEach-Object { 'exception 0x{0} in {1}+0x{2}' -f \$_.Properties[6].Value, \$_.Properties[3].Value, \$_.Properties[7].Value }"
    powershell.exe -NoProfile -Command "$q" 2>/dev/null | tr -d '\r'
  }
  f=$(fault); [ -n "$f" ] || { sleep 3; f=$(fault); }
  echo "the game failed: exit $rc (low byte of its Windows code), ${f:-no Application Error event}: run-game.sh exits 9" >&2
  rc=9
fi

# Nothing showed: no hit, and the watcher saw this run's game and its window, hidden, to the end,
# and heard Windows tell of that window (created).
if [ -n "${RUN_GAME_HIDDEN:-}" ]; then
  touch "$watch_stop"
  for _ in {1..40}; do grep -qE '^(END|FAILED)' "$watch_log" && break; sleep 0.25; done  # never a bare wait: the lock is held
  sed 's/^/hidden-watch: /' "$watch_log" >&2
  grep -q '^HIT' "$watch_log" && { echo "a window of the hidden run SHOWED on the desktop: do not use this mode until that is understood" >&2; unhidden=1; }
  grep -qE '^END games [1-9][0-9]* hidden-windows [1-9][0-9]* hits 0 .* created [1-9]' "$watch_log" || { echo "no proof that the hidden run stayed hidden" >&2; unhidden=1; }
  stop_watcher
fi

# Crash reports: they go to $data/Crashes; any in LocalLow newer than the start is this run's
# (r32) and is moved there too, so the next run does not compare against it. A report is a file
# (crash-<date>.txt), or since 1.7.5041 a <date> folder or .zip; one the handler did not finish
# stays in .pending/<pid>/ with more than the two files every run has there (r44).
reports() {  # reports <Crashes dir>: this run's reports in it, NUL-separated
  [ -d "$1" ] || return 0
  find "$1" -mindepth 1 -maxdepth 1 ! -name .pending -newermt "@$start" -print0
  [ -d "$1/.pending" ] || return 0
  find "$1/.pending" -mindepth 2 -maxdepth 2 -type f -newermt "@$start" \
    ! -name context.json ! -name system.txt ! -name '*.tmp' -printf '%h\0' | sort -zu
}
if [ -d "$local_low/Crashes" ]; then
  while IFS= read -r -d '' f; do
    mv "$f" "$data/Crashes/" && echo "crash report written to LocalLow, moved: ${f#$local_low/} -> ${data#$repo/}/Crashes/" >&2
    crash_moved=1
  done < <(reports "$local_low/Crashes")
  if [ $had_crashes = 0 ]; then rmdir "$local_low/Crashes" 2>/dev/null
  elif [ "${crash_moved:-0}" = 1 ]; then touch -d "$crashes_mtime" "$local_low/Crashes"; fi
fi
# A crashed game may exit 0 under -NoCrashDialog (seen, and 82 the next run; r32): the report is what says it crashed.
# The handler takes a managed crash before Windows logs it (no event 1000): the first line of its
# summary.txt names the exception instead (r44).
summary() {
  case $1 in
    *.zip) python3 -Ic 'import sys,zipfile; print(zipfile.ZipFile(sys.argv[1]).read("summary.txt").decode("utf-8","replace").splitlines()[0])' "$1" 2>/dev/null ;;
    *) head -n1 "$1/summary.txt" 2>/dev/null ;;
  esac
}
run_crashes=$(reports "$data/Crashes" | while IFS= read -r -d '' f; do
  s=$(summary "$f"); echo "crash report of this run: ${f#$repo/}${s:+ ($s)}"; done)
[ -n "$run_crashes" ] && { echo "$run_crashes" >&2; [ $rc -eq 0 ] && rc=8; }

if ! manifest "$data/locallow-after.txt"; then
  echo "could not list LocalLow after the run: nothing proves that it was left alone" >&2
  locallow_changed=1
elif ! cmp -s "$data/locallow-before.txt" "$data/locallow-after.txt"; then
  echo "LocalLow CHANGED outside Logs/ during this run (r23): Simon's data was written. Lines (< before, > after):" >&2
  diff "$data/locallow-before.txt" "$data/locallow-after.txt" | grep '^[<>]' >&2
  locallow_changed=1
fi

if [ -f "$log_dir/Player.log" ] && [ "$(stat -c %Y "$log_dir/Player.log")" -ge "$start" ]; then
  cp "$log_dir/Player.log" "$data/Player.log"
  echo "$data/Player.log"
else
  echo "no Player.log written by this run (looked in $log_dir); stdout in $data/stdout.log" >&2
  [ $rc -eq 0 ] && rc=4
fi
[ "${unhidden:-0}" = 1 ] && rc=11
[ "${crash_moved:-0}" = 1 ] && rc=7
[ "${locallow_changed:-0}" = 1 ] && rc=5
exit $rc
