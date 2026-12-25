#!/usr/bin/env bash
# Prove that RUN_GAME_HIDDEN takes pictures with no window on the desktop (rimworld-miningworld r98): one of the main menu, one of the
# quick test's map, none of them blank, and tools/hidden-watch.ps1 saw the game's window stay hidden from start to end.
# The map comes twice (r219): with the mouse at the bottom left, its tooltip showing, then held off the screen, with none.
# Usage: tests/hidden-picture/run.sh             the hidden run; pictures in _scratch/hidden-picture/. Exit 0 only if all is proved.
#        tests/hidden-picture/run.sh --headless  the rehearsal: the same steps without the graphics card, no picture.
set -u
headless=0; [ "${1:-}" = --headless ] && headless=1
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
[ -n "${GAME_LOCK_HELD:-}" ] || exec "$repo/tools/with-game-lock.sh" "$0" "$@"
installed="${GAME_MODS:-/mnt/e/steam/steamapps/common/RimWorld/Mods}/HiddenPictureTest"
work="$repo/_scratch/hidden-picture"
data="$repo/_scratch/gamedata"
trap 'rm -rf "$installed"' EXIT

rm -rf "$work" && mkdir -p "$work/mod/1.7/Assemblies" "$work/seed"
dotnet.exe build "$(wslpath -w "$here/HiddenPictureTest.csproj")" -nologo -v:q \
  -p:BaseIntermediateOutputPath="$(wslpath -w "$work")\\obj\\" \
  -p:OutputPath="$(wslpath -w "$work/mod/1.7/Assemblies")\\" >"$work/build.log" 2>&1 \
  || { echo "FAIL: test mod build, see ${work#$repo/}/build.log" >&2; exit 1; }
rm -f "$work/mod/1.7/Assemblies/"*.pdb "$data/hidden-menu.png" "$data/hidden-tooltip.png" "$data/hidden-map.png"
cp -r "$here/mod/About" "$work/mod/"
rsync -r --delete "$work/mod/" "$installed/"
cp -r "$repo/tools/gamedata/." "$work/seed/"
sed -i 's#    <li>javakhanstudio.rimlib</li>#    <li>javakhanstudio.hiddenpicturetest</li>#' "$work/seed/Config/ModsConfig.xml"
grep -q hiddenpicturetest "$work/seed/Config/ModsConfig.xml" || { echo "FAIL: mod list not edited" >&2; exit 1; }

[ $headless = 1 ] || export RUN_GAME_HIDDEN=${RUN_GAME_HIDDEN:-r98}
RUN_GAME_TIMEOUT=${RUN_GAME_TIMEOUT:-180} RUN_GAME_SEED="$work/seed" "$repo/tools/run-game.sh" >/dev/null
rc=$?
cp "$data/Player.log" "$work/"; [ $headless = 1 ] || cp "$data/hidden-watch.log" "$work/"
grep -F '[hidden-picture]' "$work/Player.log"
[ $rc = 0 ] || { echo "FAIL: run-game.sh exited $rc" >&2; exit 1; }
grep -qF '[hidden-picture] done' "$work/Player.log" || { echo "FAIL: the test mod did not finish" >&2; exit 1; }
[ $headless = 1 ] && { echo "ok   rehearsed: both steps reached, no picture asked"; exit 0; }
cp "$data/hidden-menu.png" "$data/hidden-tooltip.png" "$data/hidden-map.png" "$work/" || { echo "FAIL: a picture is missing" >&2; exit 1; }
grep -qE '\[hidden-picture\] tooltip: screen .* mouse 60,17, tooltips [1-9]' "$work/Player.log" \
  || { echo "FAIL: the mouse at the bottom left gave no tooltip: the test proves nothing" >&2; exit 1; }
for p in menu map; do
  grep -qE "\[hidden-picture\] $p: screen .* mouse -10000,-10000, tooltips 0" "$work/Player.log" \
    || { echo "FAIL: $p: the mouse is not held off the screen, or a tooltip shows" >&2; exit 1; }
done
echo "ok   a tooltip with the mouse at the bottom left, none once it is held"
python3 - "$work/hidden-menu.png" "$work/hidden-tooltip.png" "$work/hidden-map.png" <<'PY' || exit 1
import sys
from PIL import Image, ImageStat
bad = 0
for f in sys.argv[1:]:
    im = Image.open(f).convert('RGB'); st = ImageStat.Stat(im)
    spread, colours = max(st.stddev), len(im.resize((200, 112)).getcolors(30000))
    ok = spread > 10 and colours > 200
    bad |= not ok
    print(f"{'ok  ' if ok else 'FAIL'} {f.rsplit('/', 1)[1]}: {im.width}x{im.height}, {colours} colours, spread {spread:.0f}")
sys.exit(bad)
PY
echo "ok   three pictures, and no window showed"
