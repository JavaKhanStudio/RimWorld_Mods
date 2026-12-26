#!/usr/bin/env bash
# picture.sh: photograph the game, no window shown, no sound (r166). A ticket writes one C# file, its scene: what stands where, the
# camera, the zoom, the name of each picture or clip. The rest is here and in tools/testkit (Pictures.cs shows the shortest scene).
#
# Usage: tools/picture.sh <ticket> <Scene.cs> [--mod DIR]... [--expansions "odyssey ..."] [--headless]
#   <ticket>       the ref of the ticket that needs the picture: r123
#   <Scene.cs>     one class : PictureScene, in the ticket's tools/r<N>/. System, Linq, Tasks, RimWorld, UnityEngine, Verse are there
#   --mod DIR      a mod of ours in its own repo, built, deployed and loaded, its classes in reach; several in load order
#   --expansions   only these (royalty ideology biotech anomaly odyssey; "" for none); all five if not said
#   --headless     the rehearsal: every step, no picture. Quicker, and the graphics card stays free: run it first
# The pictures (<name>.png, <name>.mp4) go to _scratch/picture-<Scene>/ of the scene's repo; it prints each.
# Exit 0 only if every picture is there and not blank, every Check() passed and the log has no error. Longer than 240 s: RUN_GAME_TIMEOUT.
set -u
usage() { [ $# = 0 ] || echo "picture.sh: $*" >&2; sed -n '5,10p' "$0" | sed 's/^# //' >&2; exit 2; }
tool=$(cd "$(dirname "$0")" && pwd)/picture.sh; args=("$@")
[ $# -ge 2 ] || usage
ticket=$1 scene=$2; shift 2
[[ $ticket =~ ^r[0-9]+$ ]] || usage "'$ticket' is not the ref of a ticket"
[ -f "$scene" ] && [[ $scene == *.cs ]] || usage "no scene at $scene"
extra=() expansions=all headless=0
while [ $# -gt 0 ]; do
  case $1 in
    --mod) [ -f "${2:-}/About/About.xml" ] || usage "no mod at '${2:-}'"; extra+=("$(cd "$2" && pwd)"); shift 2 ;;
    --expansions) [ $# -ge 2 ] || usage "--expansions which?"; expansions=$2; shift 2
      for x in $expansions; do case $x in all|royalty|ideology|biotech|anomaly|odyssey) ;; *) usage "no expansion '$x'" ;; esac; done ;;
    --headless) headless=1; shift ;;
    *) usage "what is '$1'?" ;;
  esac
done
scene=$(realpath "$scene"); class=$(basename "$scene" .cs)
[[ $class =~ ^[A-Za-z][A-Za-z0-9]*$ ]] || usage "'$class' cannot name a mod: letters and digits"
repo=$(git -C "$(dirname "$scene")" rev-parse --show-toplevel) || usage "$scene is in no repo"
[ -n "${GAME_LOCK_HELD:-}" ] || exec "${tool%/*}/with-game-lock.sh" "$tool" ${args[@]+"${args[@]}"}

# The test mod around the scene, written for this run: kit.sh wants a .csproj and mod/About/About.xml in $here.
here="$repo/_scratch/picture-src/picture-$class"
rm -rf "$here" && mkdir -p "$here/mod/About" || exit 1
refs="<Reference Include=\"$(wslpath -w "${tool%/*}/../Mods/RimLib")\\1.7\\Assemblies\\*.dll\" Private=\"false\" />"
for dir in ${extra[@]+"${extra[@]}"}; do refs+="<Reference Include=\"$(wslpath -w "$dir")\\1.7\\Assemblies\\*.dll\" Private=\"false\" />"; done
usings=; for u in System System.Linq System.Threading.Tasks RimWorld UnityEngine Verse; do usings+="<Using Include=\"$u\" />"; done
cat >"$here/Picture$class.csproj" <<XML
<Project Sdk="Microsoft.NET.Sdk">
  <Import Project="\$(TestKitDir)TestKit.props" />
  <PropertyGroup><EnableDefaultCompileItems>false</EnableDefaultCompileItems></PropertyGroup>
  <ItemGroup>
    <Compile Include="\$(TestKitDir)Pictures.cs" /><Compile Include="$(wslpath -w "$scene")" />
    $usings
    $refs
  </ItemGroup>
</Project>
XML
cat >"$here/mod/About/About.xml" <<XML
<?xml version="1.0" encoding="utf-8"?>
<ModMetaData>
  <name>Picture $class</name>
  <author>JavaKhanStudio</author>
  <packageId>javakhanstudio.picture.$(tr 'A-Z' 'a-z' <<<"$class")</packageId>
  <supportedVersions><li>1.7</li></supportedVersions>
  <description>Never shipped: made by tools/picture.sh for $ticket.</description>
</ModMetaData>
XML

. "${tool%/*}/testkit/kit.sh" || exit 2
kit_start
kit_build ${extra[@]+"${extra[@]}"}
kit_seed $expansions
for dir in ${extra[@]+"${extra[@]}"}; do [ ! -x "$dir/tests/game-faults.sh" ] || kit_faults="$dir/tests/game-faults.sh"; done
[ $headless = 1 ] || kit_hidden "$ticket"
kit_run 240
kit_read
[ $headless = 1 ] && { [ $rc = 0 ] && echo "ok   rehearsed, no picture asked"; exit $rc; }
kit_pictures
exit $rc
