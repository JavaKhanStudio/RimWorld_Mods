#!/usr/bin/env bash
# Which lines of a log turn a test red (kit_errors in tools/testkit/kit.sh, r264), on lines written here: no game, one second.
# tests/testkit/run.sh runs it first. Usage: tests/testkit/errors.sh     exit 0 only if every line is judged as it must be
set -u
here=$(cd "$(dirname "$0")" && pwd)
. "$here/../../tools/testkit/kit.sh" || exit 2
kit_tag=MiningWorldTest kit_own='RimLib|MiningWorld' bad=0
file=$(mktemp) || exit 2; trap 'rm -f "$file"' EXIT
t='2026-12-27 09:34:45.418 '
judge() { # red|green, the line
  local got=green; printf '%s\r\n' "$2" >"$file"; ! kit_errors "$file" >/dev/null || got=red
  if [ $got = "$1" ]; then echo "ok   $1: ${2:0:110}"; else echo "FAIL $got, not $1: $2"; bad=1; fi
}
judge green "$t INFO [Verse] [MiningWorldTest] past: <color=#D09B61FF>Warner</color> polished the lamps of a city where it is always night"
judge green "$t INFO [Verse] [MiningWorld] she warned them, could not sleep, made an error, and all without exception"
judge green "$t INFO [Verse] [MiningWorldTest] ok   System.Exception: a check that wants one"
judge green "$t WARN [Verse] Discarding pawn MiningWorld_Herder49544, but he is referenced by a battle log entry"
judge green "$t WARN [UnityStubs] DrawTexture (Graphics.cs:445): Stub! You may not get expected results!"
judge green "$t""ERROR [Vulkan] [General] [Loader Message] loader_get_json: Failed to open JSON file"
judge green "  at System.Threading.Tasks.Task.SetException(Exception e)"
judge red   "$t WARN [Verse] [MiningWorld] no room for a day lamp"
judge red   "$t WARN [Verse] [RimLib] could not read it"
judge red   "turn 3: $t WARN [Verse] [MiningWorldTest] a warning in a repeated check"
judge red   "$t""ERROR [Verse] [MiningWorld] the trip could not be shown"
judge red   "$t""ERROR [Verse] Config error in Something of the game: no label"
judge red   "$t INFO [Verse] [MiningWorld] caught: System.NullReferenceException: Object reference not set"
judge red   "Unhandled exception. System.InvalidOperationException: nobody caught it"
judge red   "ERROR game-faults.sh: no log ''"
exit $bad
