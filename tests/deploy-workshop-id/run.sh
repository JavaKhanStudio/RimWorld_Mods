#!/usr/bin/env bash
# Prove tools/deploy.sh keeps the Workshop number the game wrote in its own Mods/ folder (r91):
# About/PublishedFileId.txt survives two deploys while the repo lacks it, and the repo's wins
# once it has one; a stale file beside it is still deleted. Both branches (Mods/ and --repo).
# Also what the copy must do whatever tool makes it (r164): a file changed at the same size arrives,
# *.pdb does not, extras go at every depth, --repo ships its listed entries only, and a copy
# that fails is a failed deploy.
# deploy.sh runs from a scratch copy of the repo, with GAME_MODS on a scratch folder: the
# game's Mods/, the real repo and the game lock are never touched.
# Usage: tests/deploy-workshop-id/run.sh [DEPLOY.SH]   exit 0 only if every check passes (~10 s).
set -u
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
deploy=${1:-$repo/tools/deploy.sh}
# Mods/ is tried on a Windows drive, as in real use; --repo from a WSL folder, where dates count less.
mkdir -p "$repo/_scratch"
work=$(mktemp -d -p "$repo/_scratch" deploy-test.XXXXXX) && wsl=$(mktemp -d) && trap 'rm -rf "$work" "$wsl"' EXIT
mkdir -p "$work/repo/tools" "$work/repo/Mods" "$work/game"
cp "$deploy" "$work/repo/tools/deploy.sh"
cp "$repo/tools/game-lock.sh" "$repo/tools/windows-path.sh" "$work/repo/tools/"
export GAME_MODS="$work/game"

rc=0
check() {  # check <what> <command...>
  if "${@:2}"; then echo "ok   $1"; else echo "FAIL $1"; rc=1; fi
}
try() {  # try <label> <src mod folder> <deploy args...>
  local label=$1 src=$2 mod out about; shift 2
  mod=$(basename "$src"); about="$work/game/$mod/About"
  mkdir -p "$src/About" "$about"
  echo '<ModMetaData/>' >"$src/About/About.xml"
  mkdir -p "$src/1.7/Assemblies" "$src/Textures/Thïngs a" "$src/Defs" "$work/game/$mod/1.7/Assemblies" "$work/game/$mod/Old/deep"
  echo '<loadFolders/>' >"$src/LoadFolders.xml"; echo 1 >"$src/Textures/Thïngs a/é.png"; echo d >"$src/Defs/D.xml"
  echo dll >"$src/1.7/Assemblies/$mod.dll"; echo p >"$src/1.7/Assemblies/$mod.pdb"
  echo p >"$work/game/$mod/1.7/Assemblies/old.pdb"; echo o >"$work/game/$mod/Old/deep/o"
  echo 111 >"$about/PublishedFileId.txt"; echo old >"$about/stale.txt"
  for n in 1 2; do
    out=$(bash "$work/repo/tools/deploy.sh" "$@" 2>&1)
    check "$label: deploy $n exited 0" [ $? = 0 ]
    check "$label: deploy $n kept the game's number" grep -qsx 111 "$about/PublishedFileId.txt"
    check "$label: deploy $n said the repo lacks it" grep -qF "Workshop number 111 is not in the repo" <<<"$out"
  done
  check "$label: About.xml shipped" [ -f "$about/About.xml" ]
  check "$label: a stale file is still deleted" [ ! -e "$about/stale.txt" ]
  local g="$work/game/$mod"
  check "$label: files shipped, folders with spaces and accents too" cmp -s "$src/Textures/Thïngs a/é.png" "$g/Textures/Thïngs a/é.png"
  check "$label: LoadFolders.xml and the dll shipped" [ -f "$g/LoadFolders.xml" -a -f "$g/1.7/Assemblies/$mod.dll" ]
  check "$label: no .pdb, ours or an old one" [ -z "$(find "$g" -name '*.pdb')" ]
  check "$label: a stale folder is deleted" [ ! -e "$g/Old" ]
  echo 2 >"$src/Textures/Thïngs a/é.png"; rm -r "$src/Defs"
  mkdir -p "$src/Source" && echo s >"$src/Source/s.cs"
  bash "$work/repo/tools/deploy.sh" "$@" >/dev/null 2>&1
  check "$label: a change of the same size arrives" grep -qsx 2 "$g/Textures/Thïngs a/é.png"
  check "$label: a folder the repo dropped is deleted" [ ! -e "$g/Defs" ]
  [ "$label" != --repo ] || check "$label: Source/ does not ship" [ ! -e "$g/Source" ]
  echo 222 >"$src/About/PublishedFileId.txt"
  out=$(bash "$work/repo/tools/deploy.sh" "$@" 2>&1)
  check "$label: the repo's number wins" grep -qsx 222 "$about/PublishedFileId.txt"
  check "$label: and nothing is said" bash -c '! grep -q "not in the repo" <<<"$1"' _ "$out"
}
try "Mods/" "$work/repo/Mods/FakeMod" FakeMod
try "--repo" "$wsl/FakeRepo" --repo "$wsl/FakeRepo"
# A dll the game holds: the copy cannot be made, as when a game runs outside the lock.
. "$repo/tools/windows-path.sh"
dll="$work/game/FakeMod/1.7/Assemblies/FakeMod.dll"; echo new >"$work/repo/Mods/FakeMod/1.7/Assemblies/FakeMod.dll"
powershell.exe -NoProfile -Command "\$f=[IO.File]::Open('$(wslpath -w "$dll")','Open','Read','Read'); 'held'; Start-Sleep 15" >"$work/held" 2>&1 </dev/null &
holder=$!
for _ in {1..40}; do grep -qs held "$work/held" && break; sleep 0.25; done
bash "$work/repo/tools/deploy.sh" FakeMod >"$work/out" 2>&1; code=$?
kill $holder; wait $holder 2>/dev/null
check "a dll in use is a failed deploy (exit $code)" [ $code = 1 ]
check "and does not say deployed" bash -c '! grep -q "^deployed" "$1"' _ "$work/out"
check "and names the dll" grep -qF FakeMod.dll "$work/out"
# A file where a folder goes: Robocopy says 4 and copies nothing there.
rm -rf "$work/game/FakeMod/Textures"; echo x >"$work/game/FakeMod/Textures"
bash "$work/repo/tools/deploy.sh" FakeMod >"$work/out" 2>&1; code=$?
check "a file where a folder goes: a failed deploy, or the folder is there (exit $code)" [ $code = 1 -o -d "$work/game/FakeMod/Textures" ]
exit $rc
