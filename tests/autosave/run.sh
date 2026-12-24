#!/usr/bin/env bash
# Prove a headless game plays past its first daily autosave, tick 60000 (r93): the autosave waits to
# be drawn, which headless never does, so tools/run-sandbox puts it out of reach. The test mod beside
# this script plays 61000 ticks and never touches the preference.
# Usage: tests/autosave/run.sh            exit 0 only if the game can still tick after them.
#        tests/autosave/run.sh --control  the default day is put back: exit 0 only if it freezes.
set -u
control=0; [ "${1:-}" = --control ] && control=1
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
[ -n "${GAME_LOCK_HELD:-}" ] || exec "$repo/tools/with-game-lock.sh" "$0" "$@"
installed="${GAME_MODS:-/mnt/e/steam/steamapps/common/RimWorld/Mods}/AutosaveTest"
work="$repo/_scratch/autosave"
marker="$repo/_scratch/gamedata/Config/autosave-control"
trap 'rm -rf "$installed" "$marker"' EXIT

rm -rf "$work" && mkdir -p "$work/mod/1.7/Assemblies" "$work/seed"
dotnet.exe build "$(wslpath -w "$here/AutosaveTest.csproj")" -nologo -v:q \
  -p:BaseIntermediateOutputPath="$(wslpath -w "$work")\\obj\\" \
  -p:OutputPath="$(wslpath -w "$work/mod/1.7/Assemblies")\\" >"$work/build.log" 2>&1 \
  || { echo "FAIL: test mod build, see ${work#$repo/}/build.log" >&2; exit 1; }
rm -f "$work/mod/1.7/Assemblies/"*.pdb
cp -r "$here/mod/About" "$work/mod/"
rsync -r --delete "$work/mod/" "$installed/"

# This mod in RimLib's place: nothing of ours is measured.
cp -r "$repo/tools/gamedata/." "$work/seed/"
sed -i 's#    <li>javakhanstudio.rimlib</li>#    <li>javakhanstudio.autosavetest</li>#' "$work/seed/Config/ModsConfig.xml"
grep -q autosavetest "$work/seed/Config/ModsConfig.xml" || { echo "FAIL: mod list not edited" >&2; exit 1; }
rm -f "$marker"; [ $control = 1 ] && touch "$work/seed/Config/autosave-control"

RUN_GAME_TIMEOUT=${RUN_GAME_TIMEOUT:-300} RUN_GAME_SEED="$work/seed" "$repo/tools/run-game.sh" >/dev/null
game_rc=$?
log="$repo/_scratch/gamedata/Player.log"
cp "$log" "$work/Player.log"
grep -E '\[autosave\]|\[RunSandbox\] headless autosave' "$log"
if [ $control = 1 ]; then want='[autosave] FROZEN at tick'; else want='[autosave] PASS'; [ $game_rc = 0 ] || { echo "FAIL: run-game.sh exited $game_rc" >&2; exit 1; }; fi
grep -qF "$want" "$log" && echo "ok   $want" || { echo "FAIL: no '$want' in the log" >&2; exit 1; }
