#!/usr/bin/env bash
# Prove tools/deploy.sh keeps the Workshop number the game wrote in its own Mods/ folder (r91):
# About/PublishedFileId.txt survives two deploys while the repo lacks it, and the repo's wins
# once it has one; a stale file beside it is still deleted. Both branches (Mods/ and --repo).
# deploy.sh runs from a scratch copy of the repo, with GAME_MODS on a scratch folder: the
# game's Mods/, the real repo and the game lock are never touched.
# Usage: tests/deploy-workshop-id/run.sh [DEPLOY.SH]   exit 0 only if every check passes (~1 s).
set -u
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
deploy=${1:-$repo/tools/deploy.sh}
work=$(mktemp -d) && trap 'rm -rf "$work"' EXIT
mkdir -p "$work/repo/tools" "$work/repo/Mods" "$work/game"
cp "$deploy" "$work/repo/tools/deploy.sh"
cp "$repo/tools/game-lock.sh" "$work/repo/tools/"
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
  echo 111 >"$about/PublishedFileId.txt"; echo old >"$about/stale.txt"
  for n in 1 2; do
    out=$(bash "$work/repo/tools/deploy.sh" "$@" 2>&1)
    check "$label: deploy $n exited 0" [ $? = 0 ]
    check "$label: deploy $n kept the game's number" grep -qsx 111 "$about/PublishedFileId.txt"
    check "$label: deploy $n said the repo lacks it" grep -qF "Workshop number 111 is not in the repo" <<<"$out"
  done
  check "$label: About.xml shipped" [ -f "$about/About.xml" ]
  check "$label: a stale file is still deleted" [ ! -e "$about/stale.txt" ]
  echo 222 >"$src/About/PublishedFileId.txt"
  out=$(bash "$work/repo/tools/deploy.sh" "$@" 2>&1)
  check "$label: the repo's number wins" grep -qsx 222 "$about/PublishedFileId.txt"
  check "$label: and nothing is said" bash -c '! grep -q "not in the repo" <<<"$1"' _ "$out"
}
try "Mods/" "$work/repo/Mods/FakeMod" FakeMod
try "--repo" "$work/FakeRepo" --repo "$work/FakeRepo"
exit $rc
