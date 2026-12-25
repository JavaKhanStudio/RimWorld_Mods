#!/usr/bin/env bash
# deploy.sh: copy our mod folders Mods/<Mod>/ into the game's Mods/<Mod>/.
# Only folders this repo has under Mods/ are touched: the game's Mods/ also holds Simon's own
# mods (ToolkitUtils.v7.0.5.0.beta) and is never cleaned. Inside OUR folder, files we no longer
# ship are deleted, so a removed dll cannot linger and be loaded.
# Windows' own Robocopy does it: rsync through /mnt took 18 to 49 s on Mining world's 957 files (r164).
# A file is copied when its size or date differs from the game's copy.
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
. "$repo/tools/windows-path.sh"
. "$repo/tools/game-lock.sh"
game_lock "$repo" deploy

mirror() {  # mirror SRC DST ABOUT: DST becomes SRC, without *.pdb; ABOUT is the game's About folder
  local src dst id out rc
  mkdir -p "$2" "$3" || return 1
  # On a WSL folder Robocopy takes dates 2 s apart for equal, and a quick edit of the same size
  # would not ship (seen, r164): rsync reads the files there. "protect" stops deletion only.
  case "$(realpath "$1") $(realpath "$2")" in /mnt/[a-z]/*" /mnt/"[a-z]/*) ;; *)
    rsync -r --delete --checksum --filter='protect PublishedFileId.txt' --exclude='*.pdb' "$1/" "$2/"; return ;;
  esac
  src=$(wslpath -w "$1") && dst=$(wslpath -w "$2") && id="$(wslpath -w "$3")\\PublishedFileId.txt" || return 1
  # /XF with a full path of the game's side stops deletion only: a number the repo has is still copied.
  # /R /W: without them a locked file is tried a million times, 30 s apart. /XJ: links are not followed.
  out=$(robocopy.exe "$src" "$dst" /E /PURGE /XF '*.pdb' "$id" /COPY:DT /DCOPY:T /XJ /R:2 /W:1 /MT:8 \
    /NP /NJH /NJS /NDL </dev/null 2>&1); rc=$?
  # Its exit code is bits: 1 copied, 2 extras, 4 mismatch, 8 failed, 16 refused. Its words follow
  # Windows' language (French here): never read them.
  [ $rc -lt 4 ] && return 0
  echo "robocopy failed (exit $rc): $1 -> $2" >&2
  iconv -c -f CP850 -t UTF-8 <<<"$out" | tr -d '\r' | grep -v '^[[:space:]]*$' | tail -n 12 >&2
  return 1
}
no_pdb() { rm -f "$1"/1.*/Assemblies/*.pdb; }  # /XF '*.pdb' keeps an old one of the game's side too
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
  # Only these top-level entries ship; anything else is removed from Mods/<Mod>/.
  dst="$game_mods/$mod"
  ships() { case $1 in About|LoadFolders.xml|1.*|Defs|Patches|Languages|Textures|Sounds) [ -e "$src/$1" ];; *) false;; esac; }
  mkdir -p "$dst" || exit 1
  shopt -s dotglob
  for f in "$dst"/*; do ships "${f##*/}" || rm -rf "$f" || exit 1; done
  for f in "$src"/*; do
    p=${f##*/}; ships "$p" || continue
    if [ -d "$f" ]; then mirror "$f" "$dst/$p" "$dst/About" || exit 1
    else cp "$f" "$dst/$p" || exit 1; fi
  done
  no_pdb "$dst"
  echo "deployed $mod -> $dst"; say_id "$src" "$mod"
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
  mirror "$src" "$game_mods/$mod" "$game_mods/$mod/About" && no_pdb "$game_mods/$mod" \
    && echo "deployed $mod -> $game_mods/$mod" && say_id "$src" "$mod" || rc=1
done
exit $rc
