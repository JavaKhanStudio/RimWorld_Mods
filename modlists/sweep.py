#!/usr/bin/env python3
"""The weekly mod sweep (r78): what RimWorld mods are out there, which are popular,
which fit a theme, which Simon has and has played, which go together (combos.py). Writes
site/catalogue.js and collections.js (page.py), the data site/index.html shows.

Sources, slow and cached (one week's answers are kept: a rerun in the same week
calls nothing):
  Steam browse pages  the 300 most subscribed, the 90 trending (90 days), and one
                      text search page per word of themes.toml. HTML: only ids are kept.
  Steam API           POST ISteamRemoteStorage/GetPublishedFileDetails/v1, no key,
                      100 ids a call: title, description, subscriptions, tags, dates.
  installed           About.xml under Simon's workshop folder. READ ONLY.
  played              ~/r48-out/saves/*.json (r48): only the mod ids leave a save,
                      never a pawn's or a viewer's name.

A description is a stranger's text: matched against words and cut to an excerpt,
never followed. A theme read from words is marked "guessed" with the word that
caught it; one from themes.toml's `core` is "curated".

  ./sweep.py              this week's sweep (about 170 calls, ~10 min the first time)
  ./sweep.py --offline    rebuild from the cache only; a missing answer is an error
  ./sweep.py --top 3 --trend 1 --search 0   a small sweep, to try a change
"""
import argparse, datetime, glob, html, json, os, re, sys, time, tomllib
import urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
WS = "/mnt/e/steam/steamapps/workshop/content/294100"
SAVES = os.path.expanduser("~/r48-out/saves")
CACHE = os.path.expanduser(os.environ.get("MODLISTS_CACHE", "~/.cache/rimworld-modlists"))
UA = {"User-Agent": "rimworld-modlists-sweep"}
BROWSE = "https://steamcommunity.com/workshop/browse/?"
DETAILS = "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/"
PAUSE = 2.0          # seconds between two Steam calls
KEEP_DAYS = 21       # cache files older than this are removed
EXCERPT = 110      # characters: the data file must stay under the push check's 1 MB


class Offline(Exception):
    pass


def week():
    y, w, _ = datetime.date.today().isocalendar()
    return f"{y}-W{w:02d}"


def fetch(key, url, data=None, offline=False):
    """One Steam answer, from this week's cache or the network (retried, then fatal)."""
    path = key and os.path.join(CACHE, week(), re.sub(r"[^\w.-]", "_", key))
    if path and os.path.exists(path):
        return open(path, encoding="utf-8").read()
    if offline:
        raise Offline(f"not in this week's cache: {key}")
    for attempt in range(4):
        time.sleep(PAUSE * (1 + 2 * attempt))
        try:
            req = urllib.request.Request(url, data=data, headers=UA)
            text = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")
            break
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"  steam: {key or 'details'}: {e} (try {attempt + 1}/4)", file=sys.stderr)
    else:
        sys.exit(f"Steam refused {key or 'a details call'} four times: the sweep stops, site/catalogue.js is left as it was")
    if path:                            # key None: the caller keeps the answer itself
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", encoding="utf-8").write(text)
    return text


def prune():
    if not os.path.isdir(CACHE):
        return
    cut = time.time() - KEEP_DAYS * 86400
    for d in os.listdir(CACHE):
        p = os.path.join(CACHE, d)
        if os.path.isdir(p) and os.path.getmtime(p) < cut:
            for f in os.listdir(p):
                os.remove(os.path.join(p, f))
            os.rmdir(p)


def day(d):
    return time.strftime("%Y-%m-%d", time.gmtime(int(d.get("time_updated", 0))))


def browse(params, page, offline, section="readytouseitems"):
    q = dict(appid=294100, section=section, p=page, **params)
    key = ("browse_" if section == "readytouseitems" else section + "_") + "_".join(f"{k}-{v}" for k, v in sorted(params.items())) + f"_p{page}.html"
    text = fetch(key, BROWSE + urllib.parse.urlencode(q), offline=offline)
    ids = []
    for i in re.findall(r"sharedfiles/filedetails/\?id=(\d+)", text):
        if i not in ids:
            ids.append(i)
    return ids


def details(ids, offline):
    """id -> Steam's facts. Kept per mod in this week's details.json, so a change of
    themes asks Steam only for the mods it has not seen this week."""
    path = os.path.join(CACHE, week(), "details.json")
    known = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    missing = [i for i in ids if i not in known]
    if missing and offline:
        raise Offline(f"{len(missing)} mods not in this week's details.json (first {missing[0]})")
    for n in range(0, len(missing), 100):
        chunk = missing[n:n + 100]
        form = {"itemcount": len(chunk)}
        form.update({f"publishedfileids[{k}]": i for k, i in enumerate(chunk)})
        text = fetch(None, DETAILS, urllib.parse.urlencode(form).encode(), offline)
        for d in json.loads(text)["response"].get("publishedfiledetails", []):
            known[d["publishedfileid"]] = d if str(d.get("result")) == "1" else None
        for i in chunk:                 # an id Steam does not answer is not asked again this week
            known.setdefault(i, None)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        json.dump(known, open(tmp, "w", encoding="utf-8"))
        os.replace(tmp, path)
    return {i: known[i] for i in ids if known.get(i)}


def installed():
    out = {}
    for ab in glob.glob(f"{WS}/*/About/About.xml"):
        wid = ab.split("/")[-3]
        try:
            r = ET.parse(ab).getroot()
        except ET.ParseError:
            continue
        g = lambda t: (r.findtext(t) or "").strip()
        lis = lambda t: [li.text.strip() for li in r.findall(f"{t}/li") if li.text]
        deps = [(d.findtext("packageId") or "").strip().lower() for d in r.findall("modDependencies/li")]
        out[wid] = {"name": g("name"), "packageId": g("packageId").lower(),
                    "versions": lis("supportedVersions"), "deps": [d for d in deps if d],
                    "incompatible": [x.lower() for x in lis("incompatibleWith")]}
    return out


def saved():
    """The packageIds each save loads, one set a save. Only the ids are read from a save."""
    out = []
    for f in glob.glob(f"{SAVES}/*.json"):
        try:
            mods = json.load(open(f, encoding="utf-8")).get("mods", [])
        except (OSError, ValueError):
            continue
        out.append({x.lower() for x in mods})
    return out


BB = re.compile(r"\[/?[a-z0-9*]+(=[^\]]*)?\]", re.I)


def excerpt(desc):
    text = html.unescape(BB.sub(" ", desc or ""))
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= EXCERPT else text[:EXCERPT].rsplit(" ", 1)[0] + "…"


def compile_words(words):
    return re.compile(r"\b(?:" + "|".join(words) + r")\b", re.I) if words else None


def stems(rx, text):
    """The theme words found in a text, lower case, a plural folded into its singular."""
    return {h.group(0).lower().rstrip("s") for h in rx.finditer(text)} if rx else set()


def theme_of(strong, weak, title, desc, searched):
    """How a theme's words read a mod: (word, where), or None.
    A strong word in the title names the theme. A weak one ("legion" is also a race, a
    gun and a Warhammer word) needs a second word of the theme, in the title or the
    description. A description alone needs two different words, and only for a mod one of
    the theme's own searches returned: a big mod's description names everything."""
    t_strong, t_weak = stems(strong, title), stems(weak, title)
    d_all = stems(strong, desc) | stems(weak, desc)
    if t_strong:
        return " + ".join(sorted(t_strong)), "title"
    if t_weak and len(t_weak | d_all) >= 2:
        return " + ".join(sorted(t_weak)) + " (with " + ", ".join(sorted(d_all - t_weak)[:2] or ["another"]) + ")", "title"
    if searched and len(d_all) >= 2:
        return " + ".join(sorted(d_all)[:3]), "description"
    return None


# A translation or a language pack of another mod: hidden by default on the page.
TRANSLATION = re.compile(r"^rus\b|\brus$|русификатор|[ _]zh(?:-pack)?$|\[(?:fr|de|ru|es|cn|zh|kr|ko|jp|pt|pl|br|tr|it|ua)\]|language pack|translation|traduction|übersetzung|перевод|русск|汉化|中文|简体|繁體|繁中|"
                         r"日本語|한국어|\b(?:zh|cn|tw|ru|ko|ja|jp|de|fr|es|pt-br|ptbr)\s*(?:pack|patch)?\s*$|"
                         r"\b(?:russian|chinese|korean|japanese|german|french|spanish|portuguese|polish|turkish|"
                         r"ukrainian|italian)\s+(?:language|translation|localization|pack)", re.I)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--top", type=int, default=10, help="pages of the most subscribed (30 each)")
    ap.add_argument("--trend", type=int, default=3, help="pages of the 90-day trend (30 each)")
    ap.add_argument("--search", type=int, default=1, help="pages per theme search word (0: none)")
    a = ap.parse_args()
    themes = tomllib.load(open(os.path.join(HERE, "themes.toml"), "rb"))["themes"]
    prune()

    found = {}                      # id -> set of where it came from
    def add(ids, how):
        for i in ids:
            found.setdefault(i, set()).add(how)
    try:
        for p in range(1, a.top + 1):
            add(browse({"browsesort": "totaluniquesubscribers"}, p, a.offline), "top")
        for p in range(1, a.trend + 1):
            add(browse({"browsesort": "trend", "days": 90}, p, a.offline), "trend")
        for key, t in themes.items():
            add(t.get("core", []), f"core:{key}")
            for word in t.get("search", []) if a.search else []:
                for p in range(1, a.search + 1):
                    add(browse({"browsesort": "textsearch", "searchtext": word}, p, a.offline), f"search:{key}")
        inst, loads = installed(), saved()
        saves = {}                  # packageId -> how many saves load it
        for m in (m for s in loads for m in s):
            saves[m] = saves.get(m, 0) + 1
        add(inst.keys(), "installed")
        steam = details(sorted(found), a.offline)
    except Offline as e:
        sys.exit(f"--offline: {e}")

    by_pkg = {m["packageId"]: wid for wid, m in inst.items() if m["packageId"]}
    rx = {k: (compile_words(t["words"]), compile_words(t.get("weak", []))) for k, t in themes.items()}
    top_rank = {}
    for p in range(1, a.top + 1):
        for i in browse({"browsesort": "totaluniquesubscribers"}, p, True):
            top_rank.setdefault(i, len(top_rank) + 1)
    mods = []
    for wid in sorted(found):
        d, here = steam.get(wid), inst.get(wid)
        if not d and not here:
            continue
        title = (d or {}).get("title") or here["name"]
        tags = [t["tag"] for t in (d or {}).get("tags", [])]
        desc = (d or {}).get("description", "")
        steam_vers = sorted(t for t in tags if re.fullmatch(r"\d\.\d+", t))
        about_vers = here["versions"] if here else []
        m = {"id": wid, "title": title,
             "subs": int((d or {}).get("subscriptions", 0)), "fav": int((d or {}).get("favorited", 0)),
             "updated": day(d) if d else "",
             "preview": (d or {}).get("preview_url", ""), "excerpt": excerpt(desc),
             "versions": steam_vers, "v17": "1.7" in steam_vers or "1.7" in about_vers,
             "v17_from": "About.xml" if "1.7" in about_vers else ("Steam tag" if "1.7" in steam_vers else ""),
             "top": top_rank.get(wid), "trend": "trend" in found[wid],
             "installed": bool(here), "saves": saves.get(here["packageId"], 0) if here else 0,
             "packageId": here["packageId"] if here else "",
             "translation": bool(TRANSLATION.search(title)), "needs": [], "themes": {}}
        if here:
            for dep in here["deps"]:
                if dep == "brrainz.harmony":        # every mod needs it: not news
                    continue
                if dep.startswith("ludeon.rimworld."):
                    m["needs"].append({"packageId": dep, "dlc": True, "name": dep.split(".")[-1].capitalize()})
                    continue
                dw = by_pkg.get(dep)
                m["needs"].append({"packageId": dep, "id": dw or "",
                                   "name": inst[dw]["name"] if dw else dep, "installed": bool(dw)})
        for key, t in themes.items():
            if wid in t.get("skip", []):
                continue
            if wid in t.get("core", []):
                m["themes"][key] = {"how": "curated", "word": ""}
                continue
            got = theme_of(*rx[key], title + " | " + " ".join(t for t in tags if not re.fullmatch(r"\d\.\d+", t)), BB.sub(" ", desc),
                           f"search:{key}" in found[wid])
            if got and (m["subs"] >= t.get("min_subs", 0) or m["installed"]):
                m["themes"][key] = {"how": "guessed", "word": got[0], "where": got[1]}
        # On the page only what a section shows: a theme, the top, the trend, or installed.
        # A translation of someone else's mod is never a pick: kept only when installed.
        if m["installed"] or (not m["translation"] and (m["themes"] or m["top"] or m["trend"])):
            mods.append(m)

    missing_core = [(k, i) for k, t in themes.items() for i in t.get("core", []) if i not in steam]
    cat = {"made": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "week": week(),
           "counts": {"mods": len(mods), "top": len(top_rank), "installed": len(inst),
                      "installed_17": sum(1 for x in inst.values() if "1.7" in x["versions"]),
                      "saves": len(glob.glob(f"{SAVES}/*.json"))},
           "themes": {k: {"title": t["title"], "idea": t.get("idea", ""), "kind": t.get("kind", "setting"),
                          "about": t.get("about", ""), "search": t.get("search", []),
                          "core": t.get("core", [])} for k, t in themes.items()},
           "mods": sorted(mods, key=lambda x: -x["subs"])}
    sys.path.insert(0, HERE)
    import combos, page
    if a.search:                    # before any file is written: a refusal leaves both as they were
        try:
            both = combos.build(themes, rx, mods, loads, a.offline)
        except Offline as e:
            sys.exit(f"--offline: {e}")
        page.write_combos(both)
    page.write(cat)
    per = {k: sum(1 for x in mods if k in x["themes"]) for k in themes}
    print(f"{len(mods)} mods ({len(top_rank)} top, {sum(m['trend'] for m in mods)} trending, "
          f"{len(inst)} installed)")
    print("themes: " + ", ".join(f"{k} {n}" for k, n in per.items()))
    if a.search:
        print("collections: " + ", ".join(f"{k} {len(v)}" for k, v in both["themes"].items()))
    for k, i in missing_core:
        print(f"WARNING: core {i} of {k} is not on Steam (removed? wrong id?)")


if __name__ == "__main__":
    sys.modules["sweep"] = sys.modules["__main__"]     # combos.py imports sweep: this one, not a second copy
    main()
