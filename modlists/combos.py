#!/usr/bin/env python3
"""The combinations (r86): which mods go together, from two sources that saw them together.

  Steam collections   a themed collection IS a combination someone made. One browse page
                      per theme word (themes.toml's `collections`, else its first two
                      `search` words), the theme read from the TITLE by the same rule as a
                      mod's; the most favourited are kept.
                      ISteamRemoteStorage/GetCollectionDetails/v1 (no key) lists the mods.
  Simon's saves       the theme's mods his saves load together. Only mod ids leave a save.

Steam's API answers 0 subscribers for every collection, the popular ones too (checked
2026-12-23 on 60 of them), so a collection's popularity here is its favourites.

sweep.py calls this; the answer is site/collections.js (page.write_combos).
"""
import json, os, urllib.parse
import sweep

COLLECTION = "https://api.steampowered.com/ISteamRemoteStorage/GetCollectionDetails/v1/"
PER_THEME = 8        # collections a theme shows
MIN_FAV = 5          # under this it is someone's private list, not a recommendation
MIN_MODS = 3
PLAYED = 3           # combinations of his saves a theme shows
TITLE = 70           # characters of a title kept for a mod the catalogue does not hold


def words_of(theme):
    return theme["collections"] if "collections" in theme else theme.get("search", [])[:2]


def cached(name, ids, call, offline):
    """id -> what `call(chunk)` answers, kept in this week's <name>.json, 100 ids a call."""
    path = os.path.join(sweep.CACHE, sweep.week(), name + ".json")
    known = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    missing = [i for i in ids if i not in known]
    if missing and offline:
        raise sweep.Offline(f"{len(missing)} ids not in this week's {name}.json (first {missing[0]})")
    for n in range(0, len(missing), 100):
        chunk = missing[n:n + 100]
        known.update({i: None for i in chunk})      # not answered: not asked again this week
        known.update(call(chunk))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(known, f)
        os.replace(path + ".tmp", path)
    return {i: known[i] for i in ids}


def post(url, count, ids):
    form = {count: len(ids), **{f"publishedfileids[{k}]": i for k, i in enumerate(ids)}}
    return json.loads(sweep.fetch(None, url, urllib.parse.urlencode(form).encode()))["response"]


def ask_children(ids):
    """collection -> its mods, in its order (filetype 0; a linked collection is a 2)."""
    out = {}
    for c in post(COLLECTION, "collectioncount", ids).get("collectiondetails", []):
        if str(c.get("result")) == "1":
            kids = sorted(c.get("children", []), key=lambda k: k.get("sortorder", 0))
            out[c["publishedfileid"]] = [k["publishedfileid"] for k in kids if k.get("filetype") == 0]
    return out


def ask_mods(ids):
    """mod -> [title, declares 1.7]: all the page needs of a mod outside the catalogue."""
    out = {}
    for d in post(sweep.DETAILS, "itemcount", ids).get("publishedfiledetails", []):
        if str(d.get("result")) == "1":
            out[d["publishedfileid"]] = [d.get("title", ""), any(t["tag"] == "1.7" for t in d.get("tags", []))]
    return out


def pick(themes, rx, found, facts):
    """theme -> the ids of its collections, most favourited first. found: id -> themes searched."""
    out = {}
    for key in themes:
        mine = []
        for i, searched in found.items():
            d = facts.get(i)
            if not d or key not in searched or int(d.get("favorited", 0)) < MIN_FAV:
                continue
            got = sweep.theme_of(*rx[key], d.get("title", ""), "", False)
            if got:
                mine.append(i)
        out[key] = sorted(mine, key=lambda i: -int(facts[i].get("favorited", 0)))
    return out


def played(themes, mods, saves):
    """theme -> [(how many saves, the theme's mods they load together)]. A mod only its
    description put in the theme does not count: too weak a guess to call it a combination."""
    out = {}
    for key in themes:
        of = {m["packageId"]: m["id"] for m in mods if m["packageId"] and not m["translation"]
              and key in m["themes"] and m["themes"][key].get("where") != "description"}
        count = {}
        for s in saves:
            both = frozenset(of[p] for p in s if p in of)
            if len(both) > 1:
                count[both] = count.get(both, 0) + 1
        best = sorted(count.items(), key=lambda x: (-x[1], -len(x[0]), sorted(x[0])))[:PLAYED]
        out[key] = [{"saves": n, "mods": sorted(ids)} for ids, n in best]
    return out


def build(themes, rx, mods, saves, offline):
    found = {}
    for key, t in themes.items():
        for word in words_of(t):
            for i in sweep.browse({"browsesort": "textsearch", "searchtext": word}, 1, offline, "collections"):
                found.setdefault(i, set()).add(key)
    facts = sweep.details(sorted(found), offline)
    picks = pick(themes, rx, found, facts)
    kids = cached("collections", sorted({i for p in picks.values() for i in p}), ask_children, offline)
    picks = {k: [i for i in p if len(kids[i] or []) >= MIN_MODS][:PER_THEME] for k, p in picks.items()}
    kept = sorted({i for p in picks.values() for i in p})
    have = {m["id"] for m in mods}
    outside = sorted({m for i in kept for m in kids[i]} - have)
    seen = cached("children", outside, ask_mods, offline)
    cols = {}
    for i in kept:
        d = facts[i]
        here = [m for m in kids[i] if m in have or seen.get(m)]
        cols[i] = {"title": d.get("title", ""), "fav": int(d.get("favorited", 0)),
                   "updated": sweep.day(d), "gone": len(kids[i]) - len(here), "mods": here}
    return {"week": sweep.week(), "themes": picks, "played": played(themes, mods, saves), "collections": cols,
            "mods": {i: [v[0][:TITLE], int(v[1])] for i, v in seen.items() if v}}
