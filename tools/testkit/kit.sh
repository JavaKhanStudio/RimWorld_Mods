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

kit_start() {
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
  log=$(RUN_GAME_TIMEOUT=${RUN_GAME_TIMEOUT:-${1:-180}} RUN_GAME_SEED="$work/seed" "$mods/tools/run-game.sh") \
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

kit_read() {
  local clean="$work/Player.clean.log"
  grep -F "[$kit_tag] " "$log" | sed 's/^/     /'
  grep -qE "\[$kit_tag\] done: [1-9][0-9]* ok, 0 failed" "$log" || { echo "FAIL the checks did not all pass (or never ran)"; rc=1; }
  if [ -n "${kit_faults:-}" ]; then "$kit_faults" "$log" >"$clean" || { echo "FAIL $kit_faults"; rc=1; }; else cp "$log" "$clean"; fi
  # [Vulkan]: overlays of other programs on this machine, in a run with graphics (docs/waylith.md §3).
  if grep -vF -e "[$kit_tag] ok" -e " ERROR [Vulkan] " "$clean" | { if [ -n "${kit_provoked:-}" ]; then grep -vE "$kit_provoked"; else cat; fi; } \
      | grep -niE "exception|\bERROR\b|($kit_own).*(could not|\bWARN)"; then echo "FAIL errors in the log"; rc=1; fi
  [ $rc = 0 ] && echo "ok   every check passed, no error in the log"
  return $rc
}
