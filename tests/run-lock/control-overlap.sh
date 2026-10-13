#!/usr/bin/env bash
# Prove tests/locallow-isolation/run.sh --control writes its LocalLow probe only during its OWN
# game (r38): it is started together with a plain tools/run-game.sh, in both orders. The plain
# run must exit 0, and the control's run must still exit 5 (the control script exits 1 then).
# Usage: tests/run-lock/control-overlap.sh    exit 0 only if every check passes (~3 min).
set -u
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
work="$repo/_scratch/run-lock-overlap"
rm -rf "$work" && mkdir -p "$work"

plain()   { "$repo/tools/run-game.sh" >"$work/$1.plain.out" 2>&1; echo $? >"$work/$1.plain.rc"; }
control() { "$repo/tests/locallow-isolation/run.sh" --control >"$work/$1.control.out" 2>&1; echo $? >"$work/$1.control.rc"; }

rc=0
check() {  # check <what> <command...>
  if "${@:2}"; then echo "ok   $1"; else echo "FAIL $1"; rc=1; fi
}
for order in control-first plain-first; do
  if [ $order = control-first ]; then control $order & sleep 1; plain $order & wait
  else plain $order & sleep 1; control $order & wait; fi
  check "$order: plain run exited 0 (got $(cat "$work/$order.plain.rc"))" [ "$(cat "$work/$order.plain.rc")" = 0 ]
  check "$order: control's own run exited 5" grep -qF "FAIL run-game.sh exited 0 (got 5)" "$work/$order.control.out"
  check "$order: the probe is what changed" grep -qE "^> _r23_guard_probe" "$work/$order.control.out"
done
exit $rc
