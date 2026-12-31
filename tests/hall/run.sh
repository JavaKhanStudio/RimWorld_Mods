#!/usr/bin/env bash
# The hall of names (r284): its button in the main menu, everybody named by two mods in it once, a seventh name on a second page.
# Drawn with no window (RUN_GAME_HIDDEN): headless, the game never draws its menu. _scratch/hall/menu.png and hall-<page>.png.
# Usage: tests/hall/run.sh           with the made-up names of mod/Defs
#        tests/hall/run.sh --real    with the names our mods' repos beside this one give
set -u
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd)
mods=$repo
. "$mods/tools/testkit/kit.sh" || exit 2
kit_start "$@"
kit_build
if [ "${1:-}" = --real ]; then
  rm "$installed/Defs/HallNames.xml"
  for file in "$repo"/../RimWorld_*/{Defs,Common/Defs}/HallNames.xml; do
    [ ! -f "$file" ] || cp "$file" "$installed/Defs/$(basename "${file%%/Defs/*}")-$(cksum <<<"$file" | cut -d' ' -f1).xml"
  done
fi
kit_seed all
kit_hidden r284
kit_run 180
kit_read
kit_pictures
exit $rc
