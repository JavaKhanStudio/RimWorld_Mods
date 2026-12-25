#!/usr/bin/env python3
"""indexnow.py: tell the search engines that take IndexNow which pages the live website has.

  tools/site/indexnow.py [--dry-run]

Reads the LIVE sitemap, never the built one: only what is online is sent. Refuses when the site does
not serve the key (docs/site/site.toml), or when the sitemap names an address outside the site.
Model: SynAndKaya tools/indexnow.mjs.
"""
import argparse, json, re, sys, tomllib, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
API = "https://api.indexnow.org/indexnow"


def call(url, data=None):
    headers = {"User-Agent": "indexnow-submit/1.0", "Content-Type": "application/json; charset=utf-8"}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=20) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except OSError as e:
        sys.exit(f"indexnow.py: {url}: {e}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="check the live site, send nothing")
    a = ap.parse_args()
    s = tomllib.loads((ROOT / "docs/site/site.toml").read_text(encoding="utf-8"))
    base, key = s["base"], s["indexnow_key"]
    at = f"{base}{key}.txt"
    code, got = call(at)
    if code != 200 or got.strip() != key:   # the content, not the status: the main site answers 200 to anything
        sys.exit(f"indexnow.py: the live site does not serve the key at {at} ({code}): deploy first (docs/site.md)")
    code, got = call(base + "sitemap.xml")
    urls = re.findall(r"<loc>([^<]+)</loc>", got) if code == 200 else []
    if not urls or any(not u.startswith(base) for u in urls):
        sys.exit(f"indexnow.py: the live sitemap ({code}) names {urls or 'no page'}: every address must start with {base}")
    print("\n".join(urls))
    if a.dry_run:
        return print(f"dry run: {len(urls)} addresses not sent")
    body = {"host": urlsplit(base).hostname, "key": key, "keyLocation": at, "urlList": urls}
    code, got = call(API, json.dumps(body).encode())
    print(f"{API}: {code} {got.strip()[:300]}")
    if code not in (200, 202):
        sys.exit(1)


if __name__ == "__main__":
    main()
