#!/usr/bin/env bash
# probe.sh BASE: the website answers as it should, from `wrangler dev` or from the live domain.
#   tools/site/probe.sh http://127.0.0.1:8816        tools/site/probe.sh https://simonbedardprog.com
# It reads what comes back, never only the status: the domain's main site answers 200 to every path.
# Needs the _site/ that was served (tools/site/build.py).
set -u
base=${1:?usage: probe.sh BASE}; site=$(cd "$(dirname "$0")/../../_site" && pwd) || exit 1
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT; bad=0; n=0
say() { [ "$1" = ok ] || { bad=$((bad + 1)); echo "BAD  $2"; }; }
one() { # one built file against what the address answers; prints a BAD line, or nothing
  f=$1; path=/${f#"$site"/}; path=${path%index.html}; got=$(mktemp -p "$tmp")
  code=$(curl -s -m 20 -o "$got" -w '%{http_code}' "$base$path")
  # Cloudflare may add its own script to a page: a page is compared by its title and canonical.
  if [[ $path == */ ]]; then
    same=$(diff <(grep -oE '<title>.*</title>|<link rel="canonical"[^>]*>' "$f") <(grep -oE '<title>.*</title>|<link rel="canonical"[^>]*>' "$got") >/dev/null && echo ok)
  else same=$(cmp -s "$f" "$got" && echo ok); fi
  [ "$code" = 200 ] && [ "$same" = ok ] || echo "BAD  $path: $code, not the file built"
}
export -f one; export site base tmp
find "$site/rimworld" -type f ! -path "$site/rimworld/404.html" -print0 > "$tmp/list"
n=$(tr -cd '\0' < "$tmp/list" | wc -c); [ "$n" -gt 0 ] || say no "no built file in $site"
xargs -0 -P 8 -I{} bash -c 'one "$1"' _ {} < "$tmp/list" > "$tmp/bad" || say no "a check did not run"
cat "$tmp/bad"; bad=$((bad + $(wc -l < "$tmp/bad")))
code=$(curl -s -m 20 -o /dev/null -w '%{http_code} %{redirect_url}' "$base/rimworld")
[[ $code =~ ^30[178]\ .*/rimworld/$ ]] && say ok x || say no "/rimworld: $code, wanted a redirect to /rimworld/"
code=$(curl -s -m 20 -o "$tmp/got" -w '%{http_code}' "$base/rimworld/no-such-page")
[ "$code" = 404 ] && grep -q 'Nothing here' "$tmp/got" && say ok x || say no "/rimworld/no-such-page: $code, wanted our 404 page"
echo "$n files, 2 rules, $bad bad"; [ $bad = 0 ]
