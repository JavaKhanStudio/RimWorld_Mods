#!/usr/bin/env bash
# Prove the picture tool (tools/picture.sh, r166): its shortest scene and a clip at real speed, no window shown.
# Usage: tests/picture/run.sh [--headless]    exit 0 only if all three came back whole; --headless rehearses.
set -u
here=$(cd "$(dirname "$0")" && pwd)
"$here/../../tools/picture.sh" r166 "$here/Campfire.cs" --expansions "" "$@" || exit 1
[ "${1:-}" = --headless ] && exit 0
out="$here/../../_scratch/picture-Campfire"
[ -s "$out/campfire.png" ] && [ -s "$out/buttons.png" ] && [ -s "$out/walk.mp4" ] || { echo "FAIL a picture is missing in $out"; exit 1; }
seconds=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$out/walk.mp4")
[ "${seconds%.*}" = 4 ] || { echo "FAIL the clip lasts $seconds s, not 4"; exit 1; }
echo "ok   two stills, and a clip of $seconds s"
