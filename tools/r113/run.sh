#!/usr/bin/env bash
# r113: does RPG Style Inventory Revamped (Workshop 2478833213) work on RimWorld 1.7, alone and with Mining world? One hidden run; the pictures and
# the log go to _scratch/r113/. The mod is fetched from its author's GitHub at a fixed commit: it has no licence, so none of it is kept here.
# Mining world runs as deployed in the game's Mods/. Usage: tools/r113/run.sh    then read the pictures.
set -u
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd)
. "$repo/tools/windows-path.sh"
work="$repo/_scratch/r113"; data="$repo/_scratch/gamedata"
mods=${GAME_MODS:-/mnt/e/steam/steamapps/common/RimWorld/Mods}
rpg="$work/rpg"; commit=b70dfc3f6a36a1ee5c4163877b04625534ca3faa
mkdir -p "$work"
if [ "$(git -C "$rpg" rev-parse HEAD 2>/dev/null)" != $commit ]; then
  rm -rf "$rpg"; git clone -q -- https://github.com/catgirlfighter/-1.0-RPG-Style-Inventory-V3.0- "$rpg" && git -C "$rpg" checkout -q $commit || exit 1
fi
if [ -z "${GAME_LOCK_HELD:-}" ]; then   # built before the lock, so a compile error costs no wait
  rm -rf "$work/mod"; mkdir -p "$work/mod/1.7/Assemblies"
  dotnet.exe build "$(wslpath -w "$here/shot/GearTabShot.csproj")" -nologo -v:q -p:RpgDll="$(wslpath -w "$rpg/1.7/Assemblies/Sandy_Detailed_RPG_Inventory.dll")" \
    -p:BaseIntermediateOutputPath="$(wslpath -w "$work")\\obj\\" -p:OutputPath="$(wslpath -w "$work/mod/1.7/Assemblies")\\" >"$work/build.log" 2>&1 \
    || { grep -m8 error "$work/build.log"; exit 1; }
  rm -f "$work/mod/1.7/Assemblies/"*.pdb; cp -r "$here/shot/mod/." "$work/mod/"
  [ "${1:-}" = --build ] && exit 0
  exec "$repo/tools/with-game-lock.sh" "$0"
fi
trap 'rm -rf "$mods/GearTabShot" "$mods/GearTabShotRpg"' EXIT
rsync -r --delete "$work/mod/" "$mods/GearTabShot/"
rsync -r --delete --include='/About/***' --include='/1.7/***' --include='/Textures/***' --include='/Languages/***' --exclude='*' "$rpg/" "$mods/GearTabShotRpg/"
rm -rf "$work/seed"; cp -r "$repo/tools/gamedata/." "$work/seed/"
sed -i 's#    <li>javakhanstudio.rimlib</li>#&\n    <li>javakhanstudio.miningworld</li>\n    <li>sandy.rpgstyleinventory.avilmask.revamped</li>\n    <li>javakhanstudio.geartabshot</li>#' "$work/seed/Config/ModsConfig.xml"
rm -f "$data"/gear-*.png "$work"/gear-*.png
RUN_GAME_HIDDEN=${RUN_GAME_HIDDEN:-r113} RUN_GAME_TIMEOUT=${RUN_GAME_TIMEOUT:-300} RUN_GAME_SEED="$work/seed" "$repo/tools/run-game.sh" >/dev/null; rc=$?
cp "$data/Player.log" "$work/"; cp "$data"/gear-*.png "$work/"
grep -F '[gear-shot]' "$work/Player.log"
echo "errors and warnings in the log:"; grep -nE '\b(ERROR|WARN)' "$work/Player.log" | grep -v UnityStubs | cut -c1-300 | head -30
exit $rc
