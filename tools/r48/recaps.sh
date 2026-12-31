#!/usr/bin/env bash
# rimworld-runs r7: from the saves to the recaps, for old runs and new ones. Run it again after playing:
#   tools/r48/recaps.sh                     the data of every run, the streamed ones' into RimWorld_Runs, and INVENTORY.md
#   tools/r48/recaps.sh <run folder> ...    and the pictures and recap.html of these runs
# Only saves that are new or were saved again are read. The saves themselves are never written.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); repos=$(cd "$here/../../.." && pwd)
saves="/mnt/c/Users/Simon/AppData/LocalLow/Ludeon Studios/RimWorld by Ludeon Studios/Saves"
work=~/r48-out; runs="$repos/RimWorld_Runs"; draw=~/.cache/rimworld-assetgen/tools-venv/bin/python
python3 -I "$here/index_saves.py" "$saves" $work/saves --jobs 6 | grep -v '^skip' || true
python3 -I "$here/runs.py" $work/saves $work/runs.json & a=$!
python3 -I "$here/mod_index.py" $work/mods.json & b=$!
wait $a; wait $b
python3 -I "$here/lastseen.py" $work/saves $work/runs.json $work/mods.json $work/lastseen & a=$!
python3 -I "$here/timeline.py" $work/saves $work/runs.json $work/timelines & b=$!
wait $a; wait $b
python3 -I "$here/chronicle.py" $work/runs.json "$(dirname "$saves")/TwitchToolkit" "$runs"
streamed=$(cd "$runs" && ls -d 20*/ | tr -d /)
for r in $streamed; do
  cp $work/lastseen/$r.json "$runs/$r/lastseen.json"; cp $work/timelines/$r.json "$runs/$r/timeline.json"
done
echo "$streamed" | xargs -P6 -I{} "$draw" "$here/draw_rimworld.py" $work/mods.json $work/lastseen/{}.json $work/pics/{}
python3 -I "$here/inventory.py" $work/lastseen $work/timelines $work/pics "$runs/INVENTORY.md"
for r in "$@"; do
  mkdir -p "$runs/$r/last-seen"; rm -rf "$runs/$r/last-seen/rimworld"; cp -r $work/pics/$r "$runs/$r/last-seen/rimworld"
  python3 -I "$here/recap.py" "$runs/$r"
done
