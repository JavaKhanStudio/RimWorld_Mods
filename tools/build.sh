#!/usr/bin/env bash
# build.sh: build every Source/<Mod>/<Mod>.csproj with the Windows SDK (dotnet.exe; there is
# no dotnet in WSL) into Mods/<Mod>/1.7/Assemblies/<Mod>.dll, and check the dll is there.
# Usage: tools/build.sh [Debug|Release]   (default Release). Exit 0 only if every mod built.
set -u
repo=$(cd "$(dirname "$0")/.." && pwd)
config=${1:-Release}
command -v dotnet.exe >/dev/null || { echo "dotnet.exe not on PATH (Windows SDK 10 needed)" >&2; exit 2; }

rc=0
shopt -s nullglob
projects=("$repo"/Source/*/*.csproj)
[ ${#projects[@]} -gt 0 ] || { echo "no Source/*/*.csproj" >&2; exit 2; }
for proj in "${projects[@]}"; do
  mod=$(basename "$proj" .csproj)
  dll="$repo/Mods/$mod/1.7/Assemblies/$mod.dll"
  rm -f "$dll"
  if dotnet.exe build "$(wslpath -w "$proj")" -nologo -v:q -c "$config"; then
    if [ -f "$dll" ]; then
      echo "built $mod -> ${dll#$repo/}"
    else
      echo "FAIL $mod: build passed but ${dll#$repo/} is missing" >&2; rc=1
    fi
  else
    echo "FAIL $mod: dotnet.exe build failed" >&2; rc=1
  fi
done
exit $rc
