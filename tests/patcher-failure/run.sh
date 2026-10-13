#!/usr/bin/env bash
# Prove RimLib.Patcher.PatchAll survives a broken patch (r14): build RimLib and the test mod
# beside this script, deploy both, start the game once through tools/run-game.sh with a mod
# list that adds the test mod, and check its Player.log. The test mod is removed from the
# game's Mods/ afterwards: it is never deployed by tools/deploy.sh nor in tools/gamedata.
# Usage: tests/patcher-failure/run.sh    exit 0 only if every expected line is in the log.
set -u
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
# Deploy, test mod install and run under one hold of the game lock (tools/with-game-lock.sh, r39).
[ -n "${GAME_LOCK_HELD:-}" ] || exec "$repo/tools/with-game-lock.sh" "$0" "$@"
game_mods=${GAME_MODS:-/mnt/e/steam/steamapps/common/RimWorld/Mods}
name=RimLibPatcherTest
work="$repo/_scratch/patcher-failure"
installed="$game_mods/$name"
trap 'rm -rf "$installed"' EXIT

rm -rf "$work" && mkdir -p "$work/mod/1.7/Assemblies" "$work/seed"
"$repo/tools/build.sh" >/dev/null || { echo "FAIL: tools/build.sh" >&2; exit 1; }
"$repo/tools/deploy.sh" RimLib >/dev/null || { echo "FAIL: tools/deploy.sh RimLib" >&2; exit 1; }
dotnet.exe build "$(wslpath -w "$here/PatcherTest.csproj")" -nologo -v:q \
  -p:BaseIntermediateOutputPath="$(wslpath -w "$work")\\obj\\" \
  -p:OutputPath="$(wslpath -w "$work/mod/1.7/Assemblies")\\" >"$work/build.log" 2>&1 \
  || { echo "FAIL: test mod build, see ${work#$repo/}/build.log" >&2; exit 1; }
rm -f "$work/mod/1.7/Assemblies/"*.pdb
cp -r "$here/mod/About" "$work/mod/"
rsync -r --delete "$work/mod/" "$installed/"

# The default mod list plus the test mod, last.
cp -r "$repo/tools/gamedata/." "$work/seed/"
sed -i 's#    <li>javakhanstudio.rimlib</li>#&\n    <li>javakhanstudio.rimlibpatchertest</li>#' "$work/seed/Config/ModsConfig.xml"
grep -q rimlibpatchertest "$work/seed/Config/ModsConfig.xml" || { echo "FAIL: mod list not edited" >&2; exit 1; }

log=$(RUN_GAME_SEED="$work/seed" "$repo/tools/run-game.sh") || { echo "FAIL: run-game.sh exited $?" >&2; exit 1; }

rc=0
expect() {  # expect <what> <fixed string>
  if grep -qF -- "$2" "$log"; then echo "ok   $1"; else echo "FAIL $1: no line with '$2'"; rc=1; fi
}
expect "broken patch logged with the mod's name" \
  "[RimLib] RimLib Patcher Test (javakhanstudio.rimlibpatchertest): patch RimLibPatcherTest.Broken failed, the others still apply"
expect "count of applied and failed" \
  "[RimLib] RimLib Patcher Test (javakhanstudio.rimlibpatchertest): 2 patch classes applied, 1 failed"
expect "GoodA patched" "[RimLib] javakhanstudio.rimlibpatchertest: patched Verse.Game.FinalizeInit with RimLibPatcherTest.GoodA"
expect "GoodB patched (same method as GoodA)" "[RimLib] javakhanstudio.rimlibpatchertest: patched Verse.Game.FinalizeInit with RimLibPatcherTest.GoodB"
expect "GoodA ran" "[PatcherTest] GoodA postfix ran"
expect "GoodB ran" "[PatcherTest] GoodB postfix ran"
expect "RimLib's own postfix still ran" "[RimLib] game ready: Verse.Game.FinalizeInit ran"
exit $rc
