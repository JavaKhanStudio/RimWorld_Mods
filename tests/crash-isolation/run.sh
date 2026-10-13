#!/usr/bin/env bash
# Prove a crash in a test run leaves its report out of Simon's LocalLow (r32). Waylith's
# CrashReporter writes to LogDataPath/Crashes, LocalLow even with -savedatafolder; run-sandbox
# repoints it. A test mod throws on a background thread (the r30 crash) once loaded; the run
# goes through tools/run-game.sh. Checks, after the run:
#   - run-game.sh exited nonzero (the game's code, or 8 when the crashed game exited 0: both seen),
#     but not 5 (LocalLow changed) nor 7 (a report landed there);
#   - LocalLow has no Crashes/ entry it did not have before;
#   - a crash report naming the test's exception is in _scratch/gamedata/Crashes/;
#   - Player.log has RunSandbox's crash-report redirect line.
# Usage: tests/crash-isolation/run.sh    exit 0 only if every check passes.
#        tests/crash-isolation/run.sh --control   the fallback: no test mod; during the run a
#   fake crash report is written straight into LocalLow/Crashes/, so run-game.sh must move it
#   into _scratch/gamedata/Crashes/, remove the Crashes/ folder it left, and exit 7.
set -u
control=0; [ "${1:-}" = --control ] && control=1
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
game_mods=${GAME_MODS:-/mnt/e/steam/steamapps/common/RimWorld/Mods}
local_low="/mnt/c/Users/Simon/AppData/LocalLow/Ludeon Studios/RimWorld by Ludeon Studios"
data="$repo/_scratch/gamedata"
name=RimLibCrashTest
work="$repo/_scratch/crash-isolation"
installed="$game_mods/$name"
trap 'rm -rf "$installed"' EXIT

rm -rf "$work" "$data/Crashes" && mkdir -p "$work/mod/1.7/Assemblies" "$work/seed"
cp -r "$repo/tools/gamedata/." "$work/seed/"
crashes_before=$(ls "$local_low/Crashes" 2>/dev/null)
if [ $control = 0 ]; then
  dotnet.exe build "$(wslpath -w "$here/CrashTest.csproj")" -nologo -v:q \
    -p:BaseIntermediateOutputPath="$(wslpath -w "$work")\\obj\\" \
    -p:OutputPath="$(wslpath -w "$work/mod/1.7/Assemblies")\\" >"$work/build.log" 2>&1 \
    || { echo "FAIL: test mod build, see ${work#$repo/}/build.log" >&2; exit 1; }
  rm -f "$work/mod/1.7/Assemblies/"*.pdb
  cp -r "$here/mod/About" "$work/mod/"
  rsync -r --delete "$work/mod/" "$installed/"
  sed -i 's#    <li>javakhanstudio.rimlib</li>#&\n    <li>javakhanstudio.rimlibcrashtest</li>#' "$work/seed/Config/ModsConfig.xml"
  grep -q rimlibcrashtest "$work/seed/Config/ModsConfig.xml" || { echo "FAIL: mod list not edited" >&2; exit 1; }
else
  fake="$local_low/Crashes/crash-r32-control.txt"
  # Only once THIS run-game.sh took its LocalLow manifest, i.e. got past its "already running"
  # guard: otherwise the fake would stay in LocalLow, or another session's run would move it.
  touch "$work/started"
  ( sleep 15; [ "$data/locallow-before.txt" -nt "$work/started" ] || exit 0
    mkdir -p "${fake%/*}"; echo "r32 control: run-game.sh moves me" >"$fake" ) &
fi

log=$(RUN_GAME_SEED="$work/seed" "$repo/tools/run-game.sh" 2>"$work/run-game.err"); game_rc=$?
wait
cat "$work/run-game.err" >&2

rc=0
check() {  # check <what> <command...>
  if "${@:2}"; then echo "ok   $1"; else echo "FAIL $1"; rc=1; fi
}
check "LocalLow Crashes/ as it was ($(ls "$local_low/Crashes" 2>/dev/null | wc -l) entries)" \
  [ "$(ls "$local_low/Crashes" 2>/dev/null)" = "$crashes_before" ]
if [ $control = 0 ]; then
  check "run-game.sh failed the run, not for LocalLow (got $game_rc; 5 or 7 = LocalLow was written)" \
    [ "$game_rc" != 0 -a "$game_rc" != 5 -a "$game_rc" != 7 ]
  check "crash report in ${data#$repo/}/Crashes/ names the test's exception" \
    grep -qlF "deliberate background-thread crash (r32)" "$data"/Crashes/crash-*.txt
  check "RunSandbox repointed crash reports" grep -qF "[RunSandbox] crash reports " "${log:-/dev/null}"
  check "the test mod ran" grep -qF "[CrashTest] throwing on a background thread" "${log:-/dev/null}"
else
  check "run-game.sh exited 7 (got $game_rc)" [ "$game_rc" = 7 ]
  check "the fake report was moved into ${data#$repo/}/Crashes/" [ -f "$data/Crashes/crash-r32-control.txt" ]
fi
exit $rc
