# windows-path.sh: sourced by build.sh, run-game.sh, with-game-lock.sh and tests/tfm-probe; not run on its own.
# A board worker's session runs under systemd, whose PATH holds no Windows folder: dotnet.exe,
# tasklist.exe, taskkill.exe and powershell.exe are then "command not found" (rimworld-superchicken
# r47). Append the folders they live in when missing, last, so nothing already on PATH changes.
# Exported: a test under with-game-lock.sh calls dotnet.exe itself.
for _dir in "/mnt/c/Program Files/dotnet" /mnt/c/Windows/System32 \
    /mnt/c/Windows/System32/WindowsPowerShell/v1.0; do
  case ":$PATH:" in *":$_dir:"*) ;; *) PATH="$PATH:$_dir" ;; esac
done
unset _dir
export PATH
