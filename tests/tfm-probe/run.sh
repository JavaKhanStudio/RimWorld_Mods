#!/usr/bin/env bash
# Build the probe for each TargetFramework with the Windows SDK; print one verdict per tfm.
# A trailing backslash before a quote escapes it in Windows argv: the paths end in '/'.
# Usage: tests/tfm-probe/run.sh [tfm...]   (default: net10.0 net8.0 net472)
set -u
here=$(cd "$(dirname "$0")" && pwd)
. "$here/../../tools/windows-path.sh"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
for tfm in "${@:-net10.0 net8.0 net472}"; do
  for t in $tfm; do
    log="$out/$t.log"
    dotnet.exe build "$(wslpath -w "$here/TfmProbe.csproj")" -nologo -v:q \
      -p:ProbeTfm="$t" \
      -p:BaseIntermediateOutputPath="$(wslpath -w "$out")\\obj-$t/" \
      -p:OutputPath="$(wslpath -w "$out")\\bin-$t/" >"$log" 2>&1
    rc=$?
    errs=$(grep -oE '(error|warning) [A-Z]+[0-9]+' "$log" | sort | uniq -c | tr -s ' ' | tr '\n' ';')
    if [ $rc -eq 0 ]; then echo "$t BUILDS ${errs}"; else echo "$t FAILS ${errs}"; fi
    grep -E ' error ' "$log" | sed 's/^.*error /    error /; s/\[.*$//' | sort -u | head -3
  done
done
