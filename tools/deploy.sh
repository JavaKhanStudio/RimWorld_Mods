#!/usr/bin/env bash
# deploy.sh: copy our mod folders Mods/<Mod>/ into the game's Mods/<Mod>/.
# Only folders this repo has under Mods/ are touched: the game's Mods/ also holds Simon's own
# mods (ToolkitUtils.v7.0.5.0.beta) and is never cleaned. Inside OUR folder, files we no longer
# ship are deleted (rsync --delete), so a removed dll cannot linger and be loaded.
# One file of the game's side is kept: About/PublishedFileId.txt, the Workshop number the game
# writes there at a mod's first upload. Deleted, the next upload makes a second Workshop page.
# Once the repo has the file, the repo's wins.
# Usage: tools/deploy.sh [Mod...]   (default: every Mods/*/ with an About/About.xml)
#        tools/deploy.sh --repo DIR    a mod that is its own repo beside this one (d1 on
#   rimworld-superchicken): DIR is the mod folder, deployed as Mods/<Mod>/ where <Mod> is its
#   Source/<Mod>/. Only what the game reads ships (About/, LoadFolders.xml, 1.*/, Defs/, Patches/,
#   Languages/, Textures/, Sounds/): Source/, tools/, tests/ and git files stay in the repo.
set -u
repo=$(cd "$(dirname "$0")/.." && pwd)
game_mods=${GAME_MODS:-/mnt/e/steam/steamapps/common/RimWorld/Mods}
[ -d "$game_mods" ] || { echo "game Mods/ not found: $game_mods" >&2; exit 2; }
# A running game holds its dlls, and a run loading Mods/ must not see them swapped: deploy
# waits for the game lock (tools/game-lock.sh, r39), already held under with-game-lock.sh.
. "$repo/tools/game-lock.sh"
game_lock "$repo" deploy

# "protect" stops deletion only (--delete-excluded too): a number the repo has is still copied.
keep_id=(--filter='protect /About/PublishedFileId.txt')
say_id() {  # say_id SRC MOD: tell when the game's folder alone knows the Workshop number
  local id="$game_mods/$2/About/PublishedFileId.txt"
  if [ -f "$id" ] && [ ! -f "$1/About/PublishedFileId.txt" ]; then
    echo "NOTE $2: Workshop number $(tr -d '\r\n' <"$id") is not in the repo yet: copy $id to $1/About/ and commit it"
  fi
}

if [ "${1:-}" = --repo ]; then
  [ -f "${2:-}/About/About.xml" ] || { echo "--repo needs a mod folder with About/About.xml" >&2; exit 2; }
  src=$(cd "$2" && pwd)
  shopt -s nullglob; projects=("$src"/Source/*/*.csproj)
  [ ${#projects[@]} -le 1 ] || { echo "--repo: more than one Source/*/*.csproj in $src" >&2; exit 2; }
  if [ ${#projects[@]} = 1 ]; then
    mod=$(basename "${projects[0]}" .csproj)
    [ -f "$src/1.7/Assemblies/$mod.dll" ] || { echo "skip $mod: not built (run tools/build.sh --repo $2)" >&2; exit 1; }
  else
    mod=$(basename "$src")
  fi
  # Only these top-level entries ship; --delete-excluded removes anything else from Mods/<Mod>/.
  filters=(--exclude='*.pdb')
  for p in About LoadFolders.xml '1.*' Defs Patches Languages Textures Sounds; do
    filters+=(--include="/$p" --include="/$p/***")
  done
  filters+=(--exclude='*')
  rsync -r --delete --delete-excluded --checksum "${keep_id[@]}" "${filters[@]}" "$src/" "$game_mods/$mod/" \
    && echo "deployed $mod -> $game_mods/$mod" && say_id "$src" "$mod"
  exit
fi

if [ $# -gt 0 ]; then mods=("$@"); else
  mods=(); for d in "$repo"/Mods/*/About/About.xml; do mods+=("$(basename "$(dirname "$(dirname "$d")")")"); done
fi
rc=0
for mod in "${mods[@]}"; do
  src="$repo/Mods/$mod"
  case "$mod" in ""|.|..|*/*) echo "bad mod name: '$mod'" >&2; rc=1; continue;; esac
  [ -f "$src/About/About.xml" ] || { echo "skip $mod: no Mods/$mod/About/About.xml" >&2; rc=1; continue; }
  [ -f "$src/1.7/Assemblies/$mod.dll" ] || [ ! -d "$repo/Source/$mod" ] \
    || { echo "skip $mod: not built (run tools/build.sh)" >&2; rc=1; continue; }
  rsync -r --delete --checksum "${keep_id[@]}" --exclude='*.pdb' "$src/" "$game_mods/$mod/" \
    && echo "deployed $mod -> $game_mods/$mod" && say_id "$src" "$mod" || rc=1
done
exit $rc
