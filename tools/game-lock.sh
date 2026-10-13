# game-lock.sh: sourced by run-game.sh, deploy.sh and with-game-lock.sh; not run on its own.
# One game, and whatever changes its Mods/ folders, at a time per checkout (r34, r39): board
# sessions share this checkout, _scratch/gamedata and the game's Mods/, and a running game holds
# its dlls (deploy's rsync then fails "Permission denied"). The lock is flock on
# _scratch/run-game.lock, held on fd 213 until the process exits; the kernel drops it if the
# holder dies. It is re-entrant through an inherited fd 213: tools/with-game-lock.sh takes it and
# the run-game.sh or deploy.sh it starts finds fd 213 already on the lock; a fresh fd blocks.
# Not fd 9: the Twitch mod's own tools/run-game.sh takes its lock on 9 and would close ours.
# game_lock <repo> <what>: take it (waiting RUN_GAME_LOCK_WAIT, 1200 s by default), or exit 3.
game_lock() {
  local lock="$1/_scratch/run-game.lock" wait_s=${RUN_GAME_LOCK_WAIT:-1200}
  mkdir -p "$1/_scratch"
  [ "$(readlink /proc/$$/fd/213 2>/dev/null)" = "$(readlink -f "$lock")" ] || exec 213>>"$lock"
  if ! flock -n 213; then
    echo "${0##*/}: another run holds $lock ($(cat "$lock" 2>/dev/null)): waiting up to ${wait_s}s" >&2
    flock -w "$wait_s" 213 || { echo "${0##*/}: still held after ${wait_s}s: not starting" >&2; exit 3; }
  fi
  echo "pid $$ ${ATELIER_AGENT:-no agent} since $(date '+%F %T') ($2)" >"$lock"
}
