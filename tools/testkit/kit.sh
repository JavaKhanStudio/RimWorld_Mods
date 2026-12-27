# kit.sh: sourced by the run.sh of a test that plays a real game (r165). It builds and deploys the mods, installs the test
# mod beside that run.sh for one run of tools/run-game.sh, and reads the lines TestKit.cs logs. Whole example: tests/testkit.
#
#   here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd)
#   mods=${RIMWORLD_MODS:-$repo/../RimWorld_Mods}      # in this repo: mods=$repo
#   . "$mods/tools/testkit/kit.sh" || exit 2
#   kit_start "$@"           # takes the game lock (run.sh starts again under it), empties $work
#   kit_build "$repo"        # RimLib, then each mod folder given, in load order; none in this repo
#   kit_seed odyssey         # the mod list, with only these expansions; "all" keeps the five
#   kit_run 180              # the game, stopped after that many seconds; RUN_GAME_TIMEOUT wins
#   kit_read                 # prints the checks; rc=1 if one failed, none ran, or the log has an error
#   exit $rc
#
# A test red now and then (r167): TEST_REPEAT=40 TEST_GROUP=<name> [TEST_LIMIT=300] tests/<it>/run.sh plays that Group of its
# checks 40 times in one game, each turn from a fresh load, and says how often each check passed and what the failures saw. No
# TEST_GROUP: the whole test. It stops before TEST_LIMIT seconds of turns, and holds the game lock all along.
#
# Beside run.sh: one <Test>.csproj (it imports TestKit.props) and mod/About/About.xml. Between two steps a test does what
# is its own: a file in $work/seed lands in the run's data folder ($data), a picture is fetched after kit_run.
# Pictures alone need no run.sh at all: tools/picture.sh (r166). A test that also takes some compiles Pictures.cs in its .csproj, calls
# kit_hidden <ticket> before kit_run (no window, but drawn) and kit_pictures after kit_read: they land in $work, judged.
# $work = _scratch/<the test's folder name>; $log = its copy of Player.log. Set before kit_read, if needed:
#   kit_tag=<name>       the [name] of the test's lines, when the test overrides Tag (default: the .csproj's name)
#   kit_faults=<script>  prints a log with the game's own known faults blanked (Mining world: tests/game-faults.sh)
#   kit_provoked=<regex> errors the test causes on purpose
kit_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
mods=$(cd "$kit_dir/../.." && pwd)
data="$mods/_scratch/gamedata"
rc=0

kit_fail() { echo "FAIL: $*" >&2; exit 1; }
kit_step() { local out; out=$("$@" 2>&1) || { grep -m5 -i error <<<"$out" || tail -n 5 <<<"$out"; echo "FAIL: $*" >&2; return 1; }; }
kit_both() { local ok=0; wait "$1" || ok=1; wait "$2" || ok=1; [ $ok = 0 ] || exit 1; }
kit_package() { grep -v '<li>' "$1/About/About.xml" | grep -v '^      ' | sed -n 's#.*<packageId>\(.*\)</packageId>.*#\1#p' | head -n1 | tr 'A-Z' 'a-z'; }

# Said before the wait for the lock. What a turn took last time is kept out of $work, which each run empties.
kit_repeat() {
  local n=${TEST_REPEAT:-} limit=${TEST_LIMIT:-300} each what="the whole test"
  [ -n "$n" ] || return 0
  [[ $n =~ ^[1-9][0-9]*$ && $limit =~ ^[1-9][0-9]*$ ]] || kit_fail "TEST_REPEAT and TEST_LIMIT are whole numbers, not '$n' and '$limit'"
  [ -z "${TEST_GROUP:-}" ] || what="\"$TEST_GROUP\""
  kit_turn_file="$mods/_scratch/repeat/$(basename "$here")-$(tr -c 'A-Za-z0-9\n' _ <<<"${TEST_GROUP:-}")"
  [ -z "${KIT_REPEAT_SAID:-}" ] || return 0
  each=$(cat "$kit_turn_file" 2>/dev/null)
  if [ -n "$each" ]; then each="about $(awk "BEGIN { printf \"%.0f\", $n * $each }") s expected, $each s a turn last time"
  else each="no earlier run says how long a turn takes"; fi
  echo "repeat: $n turns of $what in one game, holding the game lock: $each; stopped at $limit s"
  export TEST_REPEAT TEST_LIMIT=$limit TEST_GROUP=${TEST_GROUP:-} KIT_REPEAT_SAID=1
  export WSLENV="${WSLENV:+$WSLENV:}TEST_REPEAT:TEST_GROUP:TEST_LIMIT"
}

kit_start() {
  kit_repeat
  [ -n "${GAME_LOCK_HELD:-}" ] || exec "$mods/tools/with-game-lock.sh" "$here/run.sh" "$@"
  local projects=("$here"/*.csproj)
  [ ${#projects[@]} = 1 ] && [ -f "${projects[0]}" ] || kit_fail "one .csproj wanted in $here"
  name=$(basename "${projects[0]}" .csproj); kit_tag=${kit_tag:-$name}
  package=$(kit_package "$here/mod"); [ -n "$package" ] || kit_fail "no packageId in $here/mod/About/About.xml"
  work="$repo/_scratch/$(basename "$here")"
  installed="${GAME_MODS:-/mnt/e/steam/steamapps/common/RimWorld/Mods}/$name"
  trap 'rm -rf "$installed"' EXIT
  rm -rf "$work" && mkdir -p "$work/mod/1.7/Assemblies" "$work/seed" || exit 1
}

# Side by side where one does not read what the other writes: each build needs the dll of the one before.
kit_build() {
  local dir id one two
  kit_packages=() kit_own=RimLib
  kit_step "$mods/tools/build.sh" || exit 1
  kit_step "$mods/tools/deploy.sh" RimLib & one=$!
  for dir in "$@"; do
    id=$(kit_package "$dir"); [ -n "$id" ] || kit_fail "no packageId in $dir/About/About.xml"
    kit_packages+=("$id"); for id in "$dir"/Source/*/; do kit_own+="|$(basename "$id")"; done
    kit_step "$mods/tools/build.sh" --repo "$dir" & two=$!
    kit_both $one $two
    kit_step "$mods/tools/deploy.sh" --repo "$dir" & one=$!
  done
  kit_step dotnet.exe build "$(wslpath -w "$here/$name.csproj")" -nologo -v:q -p:TestKitDir="$(wslpath -w "$kit_dir")/" \
    -p:BaseIntermediateOutputPath="$(wslpath -w "$work")\\obj\\" -p:OutputPath="$(wslpath -w "$work/mod/1.7/Assemblies")\\" & two=$!
  kit_both $one $two
  rm -f "$work/mod/1.7/Assemblies/"*.pdb
  cp -r "$here/mod/." "$work/mod/" && rsync -r --delete "$work/mod/" "$installed/" || kit_fail "the test mod was not installed"
}

kit_seed() {
  local config="$work/seed/Config/ModsConfig.xml" x id lines=
  cp -r "$mods/tools/gamedata/." "$work/seed/"
  if [ "${1:-}" != all ]; then
    for x in royalty ideology biotech anomaly odyssey; do
      case " $* " in *" $x "*) ;; *) sed -i "/<activeMods>/,/<\/activeMods>/{/<li>ludeon.rimworld.$x<\/li>/d}" "$config" ;; esac
    done
  fi
  for id in "${kit_packages[@]}" "$package"; do lines+="\n    <li>$id</li>"; done
  sed -i "s#    <li>javakhanstudio.rimlib</li>#&$lines#" "$config"
  grep -q "<li>$package</li>" "$config" || kit_fail "mod list not edited"
}

kit_run() {
  rm -rf "$data/pictures" # of the run before: never taken for this one's
  local seconds=${1:-180}; [ -z "${TEST_REPEAT:-}" ] || seconds=$((seconds + TEST_LIMIT))
  log=$(RUN_GAME_TIMEOUT=${RUN_GAME_TIMEOUT:-$seconds} RUN_GAME_SEED="$work/seed" "$mods/tools/run-game.sh") \
    || { local code=$?; grep -F "[$kit_tag] " "$data/Player.log" | tail -n 5; kit_fail "run-game.sh exited $code"; }
  cp "$log" "$work/Player.log" || exit 1
  log="$work/Player.log"; echo "log: $log"
}

kit_hidden() { export RUN_GAME_HIDDEN=$1; }

# Brings the pictures from the run's data folder to $work; a clip's frames become one .mp4.
kit_pictures() {
  mv "$data/pictures" "$work/pictures" 2>/dev/null || { echo "FAIL the run left no picture"; rc=1; return 1; }
  mv "$work/pictures"/* "$work/" 2>/dev/null; rmdir "$work/pictures"
  "$kit_dir/pictures.py" "$work" || rc=1
}

# Prints the lines of a log that turn a test red, exit 1 if there is none. The level column judges, never a word of the text: a story
# may name a Warner who could not sleep (r264). Three things count:
#   a line at the level ERROR or above, whoever wrote it;
#   a WARN written by one of our mods, so with its [name] first: the game's own warnings that only name a thing of ours do not;
#   the type of an exception (System.NullReferenceException) at any level or at none, as the runtime prints one that nobody caught.
# [Vulkan]: overlays of other programs on this machine, in a run with graphics (docs/waylith.md §3).
# A stack frame is not an error, whatever its method is called (SetException...): the line above it is (r260).
kit_errors() {
  local at='^(turn [0-9]+: )?([0-9]+-[0-9]+-[0-9]+ [0-9:.]+ +)?'
  grep -avF -e "[$kit_tag] ok" -e " ERROR [Vulkan] " "$1" | grep -avE '^(turn [0-9]+: )? +at [^ ]+\(' \
    | { if [ -n "${kit_provoked:-}" ]; then grep -avE "$kit_provoked"; else cat; fi; } \
    | grep -anE "$at(ERROR|CRIT|FATAL)|${at}WARN +\[[^]]*\] \[($kit_own)|[A-Za-z.]Exception\b|Unhandled exception"
}

kit_read() {
  local clean="$work/Player.clean.log" each
  grep -F "[$kit_tag] " "$log" | grep -vE "\] turn [0-9]+ of [0-9]+\s*$" | sed 's/^/     /'
  if [ -n "${TEST_REPEAT:-}" ]; then
    each=$(grep -F "[$kit_tag] repeated " "$log" | grep -oE '[0-9]+[.,][0-9] s a turn' | cut -d' ' -f1 | tr , .)
    [ -z "$each" ] || { mkdir -p "${kit_turn_file%/*}" && echo "$each" >"$kit_turn_file"; }
  fi
  grep -qE "\[$kit_tag\] done: [1-9][0-9]* ok, 0 failed" "$log" || { echo "FAIL the checks did not all pass (or never ran)"; rc=1; }
  if [ -n "${kit_faults:-}" ]; then "$kit_faults" "$log" >"$clean" || { echo "FAIL $kit_faults"; rc=1; }; else cp "$log" "$clean"; fi
  # An error of a repeated check is shown with its turn.
  [ -z "${TEST_REPEAT:-}" ] || { awk '/\] (turn [0-9]+ of|repeated) / { t = match($0, /turn [0-9]+ of/) ? substr($0, RSTART, RLENGTH - 3) ": " : "" } { print t $0 }' \
    "$clean" >"$clean.turns" && mv "$clean.turns" "$clean"; }
  if kit_errors "$clean"; then echo "FAIL errors in the log"; rc=1; fi
  [ $rc = 0 ] && echo "ok   every check passed, no error in the log"
  return $rc
}
