#!/usr/bin/env bash
# Prove a run through tools/run-game.sh leaves Simon's LocalLow alone (r23). It loads Toolkit
# Core and Twitch Toolkit (workshop 3013877477, 3013874066), which build their folders from
# Application.persistentDataPath and once rewrote his TwitchToolkit/StoreItems.json.
# Checks, after the run:
#   - every file of LocalLow\...\TwitchToolkit\ and ToolkitCore\ has its sha256 and mtime unchanged;
#   - run-game.sh exited 0 (5 = its own LocalLow guard saw a change);
#   - Player.log has RunSandbox's redirect line, and Twitch Toolkit's folder is in the run's data.
# Safety net: both folders are snapshotted first and put back after the check, whatever happened.
# Usage: tests/locallow-isolation/run.sh    exit 0 only if every check passes.
#        tests/locallow-isolation/run.sh --control   MUST FAIL: during the run a file of our
#   own (_r23_guard_probe) is written into LocalLow, so run-game.sh's guard must exit 5. The
#   probe is deleted after the run.
set -u
control=0; [ "${1:-}" = --control ] && control=1
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
# Deploy, test mod install and run under one hold of the game lock (tools/with-game-lock.sh, r39).
[ -n "${GAME_LOCK_HELD:-}" ] || exec "$repo/tools/with-game-lock.sh" "$0" "$@"
local_low="/mnt/c/Users/Simon/AppData/LocalLow/Ludeon Studios/RimWorld by Ludeon Studios"
work="$repo/_scratch/locallow-isolation"
data="$repo/_scratch/gamedata"
owned=(TwitchToolkit ToolkitCore)

rm -rf "$work" && mkdir -p "$work/snap" "$work/seed"
fingerprint() {  # sha256 and mtime of every file of the owned folders
  ( cd "$local_low" && for d in "${owned[@]}"; do [ -d "$d" ] && find "$d" -type f; done | sort \
      | while IFS= read -r f; do printf '%s %s\n' "$(stat -c %Y "$f")" "$(sha256sum "$f")"; done )
}
for d in "${owned[@]}"; do [ -d "$local_low/$d" ] && rsync -a "$local_low/$d/" "$work/snap/$d/"; done
restore() {
  for d in "${owned[@]}"; do
    if [ -d "$work/snap/$d" ]; then rsync -a --delete "$work/snap/$d/" "$local_low/$d/"
    else rm -rf "${local_low:?}/$d"; fi
  done
}
trap restore EXIT
fingerprint >"$work/before.txt"

cp -r "$repo/tools/gamedata/." "$work/seed/"
sed -i 's#    <li>javakhanstudio.rimlib</li>#&\n    <li>nry.toolkitcore</li>\n    <li>nry.twitchtoolkit</li>#' "$work/seed/Config/ModsConfig.xml"
grep -q nry.twitchtoolkit "$work/seed/Config/ModsConfig.xml" || { echo "FAIL: mod list not edited" >&2; exit 1; }
rm -rf "$data/TwitchToolkit" "$data/ToolkitCore"

probe="$local_low/_r23_guard_probe"
RUN_GAME_SEED="$work/seed" "$repo/tools/run-game.sh" >"$work/run-game.out" &
rg=$!
if [ $control = 1 ]; then
  # 15 s after THIS run-game.sh holds the lock (its pid is in the lock file) and took its
  # "before" manifest: it may first wait for another session's run (r34), and _scratch/gamedata
  # is shared, so only the lock says whose run is on.
  lock="$repo/_scratch/run-game.lock"
  ( until grep -q "^pid $rg " "$lock" 2>/dev/null && [ "$data/locallow-before.txt" -nt "$lock" ]; do
      kill -0 $rg 2>/dev/null || exit 0; sleep 1; done
    sleep 15; echo "r23 control: delete me" >"$probe" ) &
  writer=$!
fi
wait $rg; game_rc=$?
log=$(cat "$work/run-game.out")
kill ${writer:-} 2>/dev/null; wait; rm -f "$probe"   # no probe once the run is over
fingerprint >"$work/after.txt"

rc=0
check() {  # check <what> <command...>
  if "${@:2}"; then echo "ok   $1"; else echo "FAIL $1"; rc=1; fi
}
check "LocalLow TwitchToolkit/ and ToolkitCore/: sha256 and mtime unchanged ($(wc -l <"$work/before.txt") files)" \
  cmp -s "$work/before.txt" "$work/after.txt"
check "run-game.sh exited 0 (got $game_rc)" [ "$game_rc" = 0 ]
check "RunSandbox repointed persistentDataPath" grep -qF "[RunSandbox] persistentDataPath " "$log"
check "Twitch Toolkit wrote into the run's data folder instead" [ -d "$data/TwitchToolkit" ]
[ $rc = 0 ] || diff "$work/before.txt" "$work/after.txt" | head -20
grep -F "[RunSandbox]" "$log"
exit $rc
