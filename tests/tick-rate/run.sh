#!/usr/bin/env bash
# How fast does game time pass in a headless quick test (r30)? Builds the test mod beside this
# script, installs it for one run of tools/run-game.sh (removed afterwards; never deployed by
# tools/deploy.sh nor in tools/gamedata), and prints its "[tickrate]" lines: Normal speed for
# 600 frames, then Ultrafast until 2500 ticks have passed.
# Usage: tests/tick-rate/run.sh [SEED]    exit 0 only if 2500 ticks passed at Ultrafast in under 60 s
# and the colonist bar could be recached (it looped forever on a 0-wide headless screen, r33).
# SEED: a data folder whose Config/ModsConfig.xml is the mod list to measure (it must list
# javakhanstudio.rimlib; the test mod goes after it). Default: tools/gamedata.
set -u
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
# Deploy, test mod install and run under one hold of the game lock (tools/with-game-lock.sh, r39).
[ -n "${GAME_LOCK_HELD:-}" ] || exec "$repo/tools/with-game-lock.sh" "$0" "$@"
game_mods=${GAME_MODS:-/mnt/e/steam/steamapps/common/RimWorld/Mods}
name=TickRateTest
work="$repo/_scratch/tick-rate"
installed="$game_mods/$name"
trap 'rm -rf "$installed"' EXIT

rm -rf "$work" && mkdir -p "$work/mod/1.7/Assemblies" "$work/seed"
"$repo/tools/build.sh" >/dev/null || { echo "FAIL: tools/build.sh" >&2; exit 1; }
"$repo/tools/deploy.sh" RimLib >/dev/null || { echo "FAIL: tools/deploy.sh RimLib" >&2; exit 1; }
dotnet.exe build "$(wslpath -w "$here/TickRateTest.csproj")" -nologo -v:q \
  -p:BaseIntermediateOutputPath="$(wslpath -w "$work")\\obj\\" \
  -p:OutputPath="$(wslpath -w "$work/mod/1.7/Assemblies")\\" >"$work/build.log" 2>&1 \
  || { echo "FAIL: test mod build, see ${work#$repo/}/build.log" >&2; exit 1; }
rm -f "$work/mod/1.7/Assemblies/"*.pdb
cp -r "$here/mod/About" "$work/mod/"
rsync -r --delete "$work/mod/" "$installed/"

# The mod list plus the test mod, after RimLib.
cp -r "${1:-$repo/tools/gamedata}/." "$work/seed/"
sed -i 's#    <li>javakhanstudio.rimlib</li>#&\n    <li>javakhanstudio.tickratetest</li>#' "$work/seed/Config/ModsConfig.xml"
grep -q tickratetest "$work/seed/Config/ModsConfig.xml" || { echo "FAIL: mod list not edited" >&2; exit 1; }

log=$(RUN_GAME_SEED="$work/seed" "$repo/tools/run-game.sh") || { echo "FAIL: run-game.sh exited $?" >&2; exit 1; }
grep -F '[tickrate]' "$log"
grep -qF '[tickrate] PASS' "$log" && grep -q '\[tickrate\] ColonistBar.GetColonistsInOrder returned' "$log"
