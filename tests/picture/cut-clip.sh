#!/usr/bin/env bash
# Prove that tools/testkit/pictures.py is red on a clip ffmpeg cut short while exiting 0, and keeps its frames (r267). No game: seconds.
# Usage: tests/picture/cut-clip.sh    exit 0 only if the whole clip is green and each spoiled one red.
set -u
judge=$(cd "$(dirname "$0")/../../tools/testkit" && pwd)/pictures.py
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
real=$(command -v ffmpeg) || { echo "FAIL no ffmpeg"; exit 1; }
rc=0
mkdir -p "$tmp/frames" "$tmp/cut" "$tmp/word"
"$real" -v error -f lavfi -i testsrc=size=320x180:rate=30 -frames:v 40 -start_number 0 "$tmp/frames/%04d.png" || exit 1
# Stand-ins for an ffmpeg short of memory: one writes 14 frames, says why and exits 0, as in r423; one writes them all but complains.
cat >"$tmp/cut/ffmpeg" <<X
#!/usr/bin/env bash
out=\${!#}; "$real" "\${@:1:\$#-1}" -frames:v 14 "\$out"; [ -n "\${QUIET:-}" ] || echo "Error during demuxing: Cannot allocate memory" >&2; exit 0
X
cat >"$tmp/word/ffmpeg" <<X
#!/usr/bin/env bash
"$real" "\$@"; echo "Error during demuxing: Cannot allocate memory" >&2; exit 0
X
chmod +x "$tmp"/{cut,word}/ffmpeg
try() { # name, wanted exit code, frames left, words of the line, PATH's first folder
  local d="$tmp/$1" said got left
  mkdir -p "$d"; cp -r "$tmp/frames" "$d/clip.clip"
  said=$(PATH="$5:$PATH" "$judge" "$d"); got=$?
  left=$(find "$d/clip.clip" -name '*.png' 2>/dev/null | wc -l)
  if [ $got = "$2" ] && [ "$left" = "$3" ] && [[ $said == *"$4"* ]]; then echo "ok   $1: exit $got, $left frames left"
  else echo "FAIL $1: exit $got (wanted $2), $left frames left (wanted $3): $said"; rc=1; fi
}
try whole 0 0 "40 frames, 40 different" "$tmp"
try cut-short 1 40 "holds 14" "$tmp/cut"
QUIET=1 try cut-in-silence 1 40 "holds 14" "$tmp/cut"
try complained 1 40 "Cannot allocate memory" "$tmp/word"
exit $rc
