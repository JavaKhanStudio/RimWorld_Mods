#!/usr/bin/env bash
# with-game-lock.sh <command...>: run a command holding the game lock (tools/game-lock.sh, r39).
# A test wraps everything that touches the game's Mods/ and its run in it, so no other
# session's game starts, or deploys, in between:
#   [ -n "${GAME_LOCK_HELD:-}" ] || exec "$repo/tools/with-game-lock.sh" "$0" "$@"
# The run-game.sh and deploy.sh it starts take the same lock again through fd 213, without waiting.
set -u
[ $# -gt 0 ] || { echo "usage: with-game-lock.sh <command...>" >&2; exit 2; }
repo=$(cd "$(dirname "$0")/.." && pwd)
. "$repo/tools/windows-path.sh"
. "$repo/tools/game-lock.sh"
game_lock "$repo" "with-game-lock: ${1##*/}"
export GAME_LOCK_HELD=1
"$@"
