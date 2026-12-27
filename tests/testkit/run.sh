#!/usr/bin/env bash
# Prove the shared test kit (tools/testkit, r165) in one headless game: each hold and how to refuse it, the cleared map, the
# steady colonist, waits in ticks, a save loaded. It is also the example to copy for a mod's own test.
# Usage: tests/testkit/run.sh              exit 0 only if every check passed and no error is in the log
#        tests/testkit/run.sh --control    a check that fails and an exception: exit 0 only if the kit goes red on both, on the line of an error and on a warning of ours (r264);
#                                          and an exception of a long event in the middle of a test does not end the run (r263)
#        tests/testkit/run.sh --broken     a Def that ends the start of the game: exit 0 only if run-game.sh says so, exit 12, in under a minute (r263)
#        tests/testkit/run.sh --repeat     a check red one time in four, 40 turns in one game: exit 0 only if the report says so (r167);
#                                          then a group awaited one method lower, 3 turns in a second game, which must end ok (r260)
set -u
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd)
mods=$repo
. "$mods/tools/testkit/kit.sh" || exit 2
[ -n "${GAME_LOCK_HELD:-}" ] || "$here/errors.sh" || exit 1
[ "${1:-}" != --repeat ] || export TEST_REPEAT=${TEST_REPEAT:-40} TEST_GROUP="one in four"
kit_start "$@"
kit_build
kit_seed all
[ "${1:-}" != --control ] || { export TESTKIT_CONTROL=1 WSLENV="${WSLENV:+$WSLENV:}TESTKIT_CONTROL"; }
if [ "${1:-}" = --broken ]; then
  cp -r "$here/broken/Defs" "$installed/"
  said=$( (kit_run 180) 2>&1); sed 's/^/     /' <<<"$said"; bad=0
  want() { if grep -qE -- "$1" <<<"$said"; then echo "ok   $1"; else echo "FAIL not said: $1"; bad=1; fi; }
  want "run-game.sh exited 12$"
  want "ERROR .*Exception from asynchronous event: System.NullReferenceException"
  want " at .*ReadingPolicyDatabase"
  took=$(sed -n 's/^RimWorld exited .* after \([0-9]*\)s$/\1/p' <<<"$said")
  if [ "${took:-999}" -lt 60 ]; then echo "ok   stopped after $took s"; else echo "FAIL stopped after ${took:-no} s"; bad=1; fi
  exit $bad
fi
kit_run 180
kit_read >"$work/read.txt"; cat "$work/read.txt"
if [ "${1:-}" = --control ]; then
  [ $rc = 1 ] && grep -qF "[$kit_tag] done: 0 ok, 2 failed" "$log" && grep -qE "^[0-9]+:.*\bERROR\b.*an error line \(--control\)" "$work/read.txt" \
    && grep -qE "^[0-9]+:.* WARN .*a warning of ours \(--control\)" "$work/read.txt" \
    && grep -q 'Exception from asynchronous event: .*in the middle of a test (--control)' "$log" && { echo "ok   the control is red, as it must be"; exit 0; }
  echo "FAIL the control was not red on both, on the error line and on the warning, or the long event's exception is not in the log"; exit 1
fi
if [ "${1:-}" = --repeat ]; then
  # The report against the test's own tally of its draws, one line a turn.
  draws=$(grep -oE "draw [0-9]+: (red|green), seed .*" "$log" | tr -d '\r')
  red=$(grep -c ": red" <<<"$draws"); green=$(grep -c ": green" <<<"$draws"); n=$((red + green)); bad=0
  want() { if grep -qF -- "$1" "$log"; then echo "ok   $1"; else echo "FAIL not in the log: $1"; bad=1; fi; }
  want "the draw is green (passed $green of $n turns; failed in"
  want "the scene is fresh (passed $n of $n turns)"
  want "the end of the group (passed $green of $green turns, not reached in $red)"
  want "no exception (passed $green of $n turns; failed in"
  [ "$n" = "$TEST_REPEAT" ] && [ "$red" -gt 0 ] && [ "$green" -gt "$red" ] || { echo "FAIL $n turns of $TEST_REPEAT, $red red"; bad=1; }
  [ "$(sed 's/.*, seed //' <<<"$draws" | sort -u | wc -l)" = "$n" ] || { echo "FAIL two turns had the same world's seed"; bad=1; }
  cp "$log" "$work/Player.one-in-four.log"
  export TEST_REPEAT=3 TEST_GROUP="one below"; unset KIT_REPEAT_SAID
  kit_repeat; kit_run 180; rc=0; kit_read || bad=1
  want "a map to play on (passed 3 of 3 turns)"
  # Without such a frame in the log, the second game proves nothing.
  grep -qE '^ +at .*SetException\(' "$log" || { echo "FAIL no frame named SetException in the log"; bad=1; }
  exit $bad
fi
exit $rc
