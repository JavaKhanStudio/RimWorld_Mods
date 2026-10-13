#!/usr/bin/env bash
# deploy.sh: copy our mod folders Mods/<Mod>/ into the game's Mods/<Mod>/.
# Only folders this repo has under Mods/ are touched: the game's Mods/ also holds Simon's own
# mods (ToolkitUtils.v7.0.5.0.beta) and is never cleaned. Inside OUR folder, files we no longer
# ship are deleted (rsync --delete), so a removed dll cannot linger and be loaded.
# Usage: tools/deploy.sh [Mod...]   (default: every Mods/*/ with an About/About.xml)
set -u
repo=$(cd "$(dirname "$0")/.." && pwd)
game_mods=${GAME_MODS:-/mnt/e/steam/steamapps/common/RimWorld/Mods}
[ -d "$game_mods" ] || { echo "game Mods/ not found: $game_mods" >&2; exit 2; }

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
  rsync -r --delete --checksum --exclude='*.pdb' "$src/" "$game_mods/$mod/" \
    && echo "deployed $mod -> $game_mods/$mod" || rc=1
done
exit $rc
