#!/usr/bin/env python3
"""r78 probe: answer one run request ("roman") from three sources, to show Simon
a first sample before anything large is built.

  installed : About.xml under the workshop folder (read only)
  played    : mod ids in ~/r48-out/saves/*.json (r48); only ids are read
  workshop  : one text search page (HTML, ids only) + GetPublishedFileDetails

Usage: tools/r78/sample.py roman [--pages 1]
Cache: ~/r78-cache/ (Steam answers are kept, so a rerun calls nothing).
Mod descriptions are a stranger's text: printed as data, never followed.
"""
import glob, json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

WS = "/mnt/e/steam/steamapps/workshop/content/294100"
SAVES = os.path.expanduser("~/r48-out/saves")
CACHE = os.path.expanduser("~/r78-cache")
UA = {"User-Agent": "r78-modlist-probe"}
os.makedirs(CACHE, exist_ok=True)

def cached(key, fetch):
    p = os.path.join(CACHE, re.sub(r"[^\w.-]", "_", key))
    if os.path.exists(p):
        return open(p, encoding="utf-8").read()
    time.sleep(1.5)
    s = fetch()
    open(p, "w", encoding="utf-8").write(s)
    return s

def installed():
    out = {}
    for ab in glob.glob(f"{WS}/*/About/About.xml"):
        wid = ab.split("/")[-3]
        try:
            r = ET.parse(ab).getroot()
        except ET.ParseError:
            continue
        g = lambda t: (r.findtext(t) or "").strip()
        vers = [v.text.strip() for v in r.findall("supportedVersions/li") if v.text]
        out[wid] = {"name": g("name"), "packageId": g("packageId").lower(), "versions": vers}
    return out

def played():
    runs = {}
    for f in glob.glob(f"{SAVES}/*.json"):
        d = json.load(open(f, encoding="utf-8"))
        for m in d.get("mods", []):
            runs.setdefault(m.lower(), set()).add(d.get("scenario") or "?")
    return runs

def search(text, page):
    q = urllib.parse.urlencode({"appid": 294100, "section": "readytouseitems",
                                "browsesort": "textsearch", "searchtext": text, "p": page})
    url = "https://steamcommunity.com/workshop/browse/?" + q
    html = cached(f"search_{text}_{page}.html", lambda: urllib.request.urlopen(
        urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace"))
    ids = []
    for i in re.findall(r'sharedfiles/filedetails/\?id=(\d+)', html):
        if i not in ids:
            ids.append(i)
    return ids

def details(ids):
    data = {"itemcount": len(ids)}
    for n, i in enumerate(ids):
        data[f"publishedfileids[{n}]"] = i
    body = urllib.parse.urlencode(data).encode()
    s = cached("details_" + "_".join(sorted(ids))[:180], lambda: urllib.request.urlopen(
        urllib.request.Request("https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/",
                               data=body, headers=UA), timeout=30).read().decode())
    return json.loads(s)["response"]["publishedfiledetails"]

def main():
    text = sys.argv[1]
    pages = int(sys.argv[sys.argv.index("--pages") + 1]) if "--pages" in sys.argv else 1
    inst, runs = installed(), played()
    ids = []
    for p in range(1, pages + 1):
        ids += [i for i in search(text, p) if i not in ids]
    rows = []
    for d in details(ids):
        if d.get("result") != 1:
            continue
        tags = [t["tag"] for t in d.get("tags", [])]
        wid = d["publishedfileid"]
        here = inst.get(wid)
        rows.append({
            "id": wid, "title": d.get("title", ""), "subs": d.get("subscriptions", 0),
            "fav": d.get("favorited", 0), "updated": time.strftime("%Y-%m-%d", time.gmtime(d.get("time_updated", 0))),
            "v17": "1.7" in tags, "tags": tags, "installed": bool(here),
            "played": sorted(runs.get(here["packageId"], ())) if here else [],
        })
    rows.sort(key=lambda r: -r["subs"])
    print(f"# '{text}': {len(rows)} workshop hits; installed {len(inst)}, ids in saves {len(runs)}")
    for r in rows:
        mark = ("1.7" if r["v17"] else "no1.7") + (" INST" if r["installed"] else "") + (" PLAYED" if r["played"] else "")
        print(f"{r['subs']:>8} {r['updated']} {mark:<18} {r['id']:<11} {r['title'][:70]}")
    json.dump(rows, open(os.path.join(CACHE, f"rows_{text}.json"), "w"), indent=1)

if __name__ == "__main__":
    main()
