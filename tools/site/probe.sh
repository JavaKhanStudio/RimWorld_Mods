#!/usr/bin/env bash
# probe.sh BASE: the website answers as it should, from `wrangler dev` or from the live domain.
#   tools/site/probe.sh http://127.0.0.1:8816        tools/site/probe.sh https://simonbedardprog.com
# It reads what comes back, never only the status: the domain's main site answers 200 to every path.
# Needs the _site/ that was served (tools/site/build.py).
set -u
base=${1:?usage: probe.sh BASE}; site=$(cd "$(dirname "$0")/../../_site" && pwd) || exit 1
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT; bad=0; n=0
say() { [ "$1" = ok ] || { bad=$((bad + 1)); echo "BAD  $2"; }; }
while read -r f; do
  path=/${f#"$site"/}; path=${path%index.html}; [ "$path" = /rimworld/404.html ] && continue
  n=$((n + 1)); code=$(curl -s -m 20 -o "$tmp/got" -w '%{http_code}' "$base$path")
  # Cloudflare may add its own script to a page: a page is compared by its title and canonical.
  if [[ $path == */ ]]; then
    same=$(diff <(grep -oE '<title>.*</title>|<link rel="canonical"[^>]*>' "$f") <(grep -oE '<title>.*</title>|<link rel="canonical"[^>]*>' "$tmp/got") >/dev/null && echo ok)
  else same=$(cmp -s "$f" "$tmp/got" && echo ok); fi
  [ "$code" = 200 ] && [ "$same" = ok ] && say ok x || say no "$path: $code, not the file built"
done < <(find "$site/rimworld" -type f)
code=$(curl -s -m 20 -o /dev/null -w '%{http_code} %{redirect_url}' "$base/rimworld")
[[ $code =~ ^30[178]\ .*/rimworld/$ ]] && say ok x || say no "/rimworld: $code, wanted a redirect to /rimworld/"
code=$(curl -s -m 20 -o "$tmp/got" -w '%{http_code}' "$base/rimworld/no-such-page")
[ "$code" = 404 ] && grep -q 'Nothing here' "$tmp/got" && say ok x || say no "/rimworld/no-such-page: $code, wanted our 404 page"
echo "$n files, 2 rules, $bad bad"; [ $bad = 0 ]
