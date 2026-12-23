#!/usr/bin/env bash
# build.sh: build every Source/<Mod>/<Mod>.csproj with the Windows SDK (dotnet.exe; there is
# no dotnet in WSL) into Mods/<Mod>/1.7/Assemblies/<Mod>.dll, and check the dll is there.
# Usage: tools/build.sh [--repo DIR] [Debug|Release]   (default Release). Exit 0 only if every mod built.
# --repo DIR builds a mod that is its own repo beside this one (Simon's d1 on rimworld-superchicken):
# DIR is the mod folder, its DIR/Source/<Mod>/<Mod>.csproj builds into DIR/1.7/Assemblies/<Mod>.dll
# against THIS checkout's RimLib.dll (-p:RimLibDir), so build RimLib first (tools/build.sh).
set -u
repo=$(cd "$(dirname "$0")/.." && pwd)
src=$repo; extra=()
if [ "${1:-}" = --repo ]; then
  [ -d "${2:-}" ] || { echo "--repo needs a directory" >&2; exit 2; }
  src=$(cd "$2" && pwd); shift 2
  extra=("-p:RimLibDir=$(wslpath -w "$repo/Mods/RimLib/1.7/Assemblies")")
fi
config=${1:-Release}
. "$repo/tools/windows-path.sh"
command -v dotnet.exe >/dev/null || { echo "dotnet.exe not found, even in /mnt/c/Program Files/dotnet (Windows SDK 10 needed)" >&2; exit 2; }

rc=0
shopt -s nullglob
projects=("$src"/Source/*/*.csproj)
[ ${#projects[@]} -gt 0 ] || { echo "no Source/*/*.csproj" >&2; exit 2; }
for proj in "${projects[@]}"; do
  mod=$(basename "$proj" .csproj)
  if [ "$src" = "$repo" ]; then dll="$repo/Mods/$mod/1.7/Assemblies/$mod.dll"; else dll="$src/1.7/Assemblies/$mod.dll"; fi
  rm -f "$dll"
  if dotnet.exe build "$(wslpath -w "$proj")" -nologo -v:q -c "$config" "${extra[@]}"; then
    if [ -f "$dll" ]; then
      echo "built $mod -> ${dll#$src/}"
    else
      echo "FAIL $mod: build passed but ${dll#$src/} is missing" >&2; rc=1
    fi
  else
    echo "FAIL $mod: dotnet.exe build failed" >&2; rc=1
  fi
done
exit $rc
