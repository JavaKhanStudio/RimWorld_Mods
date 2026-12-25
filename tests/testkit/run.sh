#!/usr/bin/env bash
# Prove the shared test kit (tools/testkit, r165) in one headless game: each hold and how to refuse it, the cleared map, the
# steady colonist, waits in ticks, a save loaded. It is also the example to copy for a mod's own test.
# Usage: tests/testkit/run.sh              exit 0 only if every check passed and no error is in the log
#        tests/testkit/run.sh --control    a check that fails and an exception: exit 0 only if the kit goes red on both
set -u
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd)
mods=$repo
. "$mods/tools/testkit/kit.sh" || exit 2
kit_start "$@"
kit_build
kit_seed all
[ "${1:-}" != --control ] || { export TESTKIT_CONTROL=1 WSLENV="${WSLENV:+$WSLENV:}TESTKIT_CONTROL"; }
kit_run 180
kit_read
if [ "${1:-}" = --control ]; then
  [ $rc = 1 ] && grep -qF "[$kit_tag] done: 0 ok, 2 failed" "$log" && { echo "ok   the control is red, as it must be"; exit 0; }
  echo "FAIL the control was not red on both"; exit 1
fi
exit $rc
