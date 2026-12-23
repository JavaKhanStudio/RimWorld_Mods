#!/usr/bin/env python3
"""r48: read Simon's old RimWorld saves (READ ONLY) and write one JSON summary per save.

    python3 -I tools/r48/index_saves.py <saves dir> <out dir> [--jobs N] [file.rws ...]

Never writes into <saves dir>. <out dir> must be outside git: the summaries hold viewers'
Twitch names (colonists are named after viewers). A streaming parse: an element is
cleared once read, unless something that will be summarised (a pawn, a tale, a faction,
a Twitch component) is still open around it.

Per save: version, mods, scenario, world identity (name, seedString, persistentRandomValue),
the player's faction, ticksGame, real play time, every humanlike pawn (name, look, traits,
apparel, weapon, hediffs, skills, dead or alive, where it was found, records as raw
positional vals), the tales, and the Twitch Toolkit store's incident history.
"""
import json, os, sys, time
import xml.etree.ElementTree as ET
from multiprocessing import Pool

# Lists whose children may be pawns: map things, world pawns, containers, caravans.
PAWN_PARENTS = {"things", "pawnsAlive", "pawnsMothballed", "pawnsDead", "pawnsForcefullyKeptAsWorldPawns",
                "innerList", "pawns", "thingsToSave"}
SECTION_PATHS = {  # summarised at their end, held open until then
    ("savegame", "meta"), ("savegame", "game", "info"), ("savegame", "game", "scenario"),
    ("savegame", "game", "tickManager"), ("savegame", "game", "world", "info"),
    ("savegame", "game", "storyteller"),
}


def txt(el, path, default=None):
    if el is None:
        return default
    f = el.find(path)
    return f.text if f is not None and f.text is not None else default


def lis(el, path):
    f = el.find(path) if el is not None else None
    return [li.text for li in f] if f is not None else []


def name_of(el):
    n = el.find("name") if el is not None else None
    if n is None or n.get("IsNull") == "True":
        return None
    if n.find("first") is not None or n.find("nick") is not None:
        return {"first": txt(n, "first"), "nick": txt(n, "nick"), "last": txt(n, "last")}
    return {"single": txt(n, "name") or n.text}


def pawn_summary(el, where):
    story = el.find("story")
    p = {
        "id": txt(el, "id"), "def": txt(el, "def"), "kind": txt(el, "kindDef"),
        "faction": txt(el, "faction"), "where": where, "name": name_of(el),
        "gender": txt(el, "gender"),
        "bioTicks": txt(el, "ageTracker/ageBiologicalTicks"),
        "birthAbsTicks": txt(el, "ageTracker/birthAbsTicks"),
        "healthState": txt(el, "healthTracker/healthState"),
        "dead": txt(el, "healthTracker/healthState") == "Dead",
        "pos": txt(el, "pos"), "map": txt(el, "map"),
    }
    if story is not None:
        p["look"] = {k: txt(story, k) for k in (
            "childhood", "adulthood", "bodyType", "headType", "crownType", "headGraphicPath",
            "hairDef", "hairColor", "melanin", "skinColorOverride", "favoriteColor", "title")}
        p["traits"] = [(txt(t, "def"), txt(t, "degree")) for t in story.findall("traits/allTraits/li")]
    st = el.find("style")
    if st is not None:
        p["style"] = {k: txt(st, k) for k in ("beardDef", "faceTattoo", "bodyTattoo")}
    g = el.find("genes")
    if g is not None:
        p["xenotype"] = txt(g, "xenotype") or txt(g, "xenotypeName")
        p["genes"] = [txt(x, "def") for x in g.findall("endogenes/li")] + [txt(x, "def") for x in g.findall("xenogenes/li")]
    p["apparel"] = [{"def": txt(a, "def"), "stuff": txt(a, "stuff"), "color": txt(a, "colors/color") or txt(a, "color"),
                     "quality": txt(a, "quality")} for a in el.findall("apparel/wornApparel/innerList/li")]
    p["equipment"] = [{"def": txt(a, "def"), "stuff": txt(a, "stuff"), "quality": txt(a, "quality")}
                      for a in el.findall("equipment/equipment/innerList/li")]
    p["inventory"] = [txt(a, "def") for a in el.findall("inventory/innerContainer/innerList/li")]
    p["hediffs"] = [{"def": txt(h, "def"), "part": txt(h, "part/index"), "sev": txt(h, "severity")}
                    for h in el.findall("healthTracker/hediffSet/hediffs/li")]
    p["skills"] = {txt(s, "def"): [int(txt(s, "level", "0")), txt(s, "passion")] for s in el.findall("skills/skills/li")}
    p["records"] = [float(v.text) if v.text else 0.0 for v in el.findall("records/records/vals/li")]
    p["titles"] = [txt(t, "def") for t in el.findall("royalty/titles/li")]
    p["ideo"] = txt(el, "ideo/ideo")
    p["relations"] = [(txt(r, "def"), txt(r, "otherPawn")) for r in el.findall("social/directRelations/li")]
    return p


def tale_summary(el):
    t = {"cls": el.get("Class"), "def": txt(el, "def"), "id": txt(el, "id"), "date": txt(el, "date")}
    for k in ("pawnData", "firstPawnData", "secondPawnData"):
        pd = el.find(k)
        if pd is not None:
            t[k] = {"pawn": txt(pd, "pawn"), "name": name_of(pd), "kind": txt(pd, "kind"),
                    "faction": txt(pd, "faction")}
    for k in ("defData/def", "thingData/thingDef", "thingData/stuff", "thingData/title", "artTitle"):
        v = txt(el, k)
        if v:
            t[k] = v
    return t


def comp_summary(el):
    """A Twitch component: every keys/values dict flattened, plus short scalars."""
    out = {"cls": el.get("Class")}
    for child in el:
        keys, vals = child.find("keys"), child.find("values")
        if keys is not None and vals is not None:
            out[child.tag] = [[k.text, (v.text if len(v) == 0 else ET.tostring(v, encoding="unicode")[:300])]
                              for k, v in zip(keys, vals)]
        elif len(child) == 0:
            out[child.tag] = child.text
        else:
            out[child.tag] = [ET.tostring(li, encoding="unicode")[:300] for li in child][:500]
    return out


def index(path):
    t0 = time.time()
    r = {"file": os.path.basename(path), "size": os.path.getsize(path),
         "mtime": time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(path))),
         "pawns": [], "tales": [], "factions": [], "twitch": [], "counts": {}}
    stack, hold, seen = [], 0, set()
    for ev, el in ET.iterparse(path, events=("start", "end")):
        if ev == "start":
            parent = stack[-1] if stack else None
            stack.append(el.tag)
            tp = tuple(stack)
            keep = (tp in SECTION_PATHS or parent in PAWN_PARENTS or el.get("Class") == "Pawn"
                    or (parent == "tales") or (parent == "allFactions")
                    or (parent == "components" and len(stack) == 4))
            el.set("__h", "1" if keep else "")
            if keep:
                hold += 1
            continue
        tp = tuple(stack)
        stack.pop()
        held = el.attrib.pop("__h", "") == "1"
        parent = stack[-1] if stack else None
        if held:
            hold -= 1
            if tp == ("savegame", "meta"):
                r["version"] = txt(el, "gameVersion"); r["mods"] = lis(el, "modIds")
                r["modNames"] = lis(el, "modNames")
            elif tp == ("savegame", "game", "info"):
                r["realPlayTime"] = txt(el, "realPlayTimeInteracting"); r["startingTile"] = txt(el, "startingTile")
                r["permadeath"] = txt(el, "permadeathMode"); r["permadeathName"] = txt(el, "permadeathModeUniqueName")
            elif tp == ("savegame", "game", "scenario"):
                r["scenario"] = txt(el, "name"); r["playerFactionDef"] = txt(el, "playerFaction/factionDef")
            elif tp == ("savegame", "game", "tickManager"):
                r["ticksGame"] = int(txt(el, "ticksGame", "0")); r["gameStartAbsTick"] = txt(el, "gameStartAbsTick")
                r["startingYear"] = txt(el, "startingYear")
            elif tp == ("savegame", "game", "storyteller"):
                r["storyteller"] = txt(el, "def"); r["difficulty"] = txt(el, "difficulty")
            elif tp == ("savegame", "game", "world", "info"):
                r["world"] = {"name": txt(el, "name"), "seed": txt(el, "seedString"),
                              "prv": txt(el, "persistentRandomValue"), "coverage": txt(el, "planetCoverage")}
            elif parent == "tales":
                r["tales"].append(tale_summary(el))
            elif parent == "allFactions":
                r["factions"].append({"def": txt(el, "def"), "name": txt(el, "name"), "loadID": txt(el, "loadID"),
                                      "leader": txt(el, "leader")})
            elif parent == "components" and len(tp) == 4:
                c = el.get("Class") or ""
                if "oolkit" in c or "witch" in c:
                    r["twitch"].append(comp_summary(el))
            elif el.find("kindDef") is not None and el.find("story") is not None:
                where = parent
                if "/".join(tp).find("/maps/") >= 0 and parent == "innerList":
                    where = "map-container"
                elif "/maps/" in "/".join(tp):
                    where = "map"
                elif "worldObjects" in tp:
                    where = "caravan-or-site"
                r["pawns"].append(pawn_summary(el, where))
        if hold == 0 or held:
            if hold == 0:
                el.clear()
        if tp[:3] == ("savegame", "game", "playLog") and len(tp) == 5:
            r["counts"]["playLog"] = r["counts"].get("playLog", 0) + 1
        if tp[:3] == ("savegame", "game", "battleLog") and len(tp) == 5:
            r["counts"]["battles"] = r["counts"].get("battles", 0) + 1
        if len(tp) == 5 and tp[2] == "questManager":
            r["counts"]["quests"] = r["counts"].get("quests", 0) + 1
    # The scenario names the player's faction def; a modded one need not start with "Player" (r62).
    pf = [f for f in r["factions"] if f["def"] and f["def"] == r.get("playerFactionDef")] \
        or [f for f in r["factions"] if f["def"] and f["def"].startswith("Player")]
    r["playerFaction"] = pf[0] if pf else None
    r["seconds"] = round(time.time() - t0, 1)
    return r


def run(args):
    path, out = args
    dest = os.path.join(out, os.path.basename(path)[:-4] + ".json")
    if os.path.exists(dest):
        return path, "skip"
    try:
        r = index(path)
    except Exception as e:  # a truncated or odd save: record it, do not stop the batch
        r = {"file": os.path.basename(path), "error": repr(e)}
    with open(dest + ".tmp", "w") as f:
        json.dump(r, f, ensure_ascii=False)
    os.replace(dest + ".tmp", dest)
    return path, r.get("seconds", r.get("error"))


if __name__ == "__main__":
    saves, out = sys.argv[1], sys.argv[2]
    rest = sys.argv[3:]
    jobs = 3
    if rest[:1] == ["--jobs"]:
        jobs, rest = int(rest[1]), rest[2:]
    if os.path.realpath(out).startswith(os.path.realpath(saves)):
        sys.exit("out dir must not be inside the saves folder")
    os.makedirs(out, exist_ok=True)
    files = [os.path.join(saves, f) for f in (rest or sorted(os.listdir(saves))) if f.endswith(".rws")]
    files.sort(key=os.path.getsize)
    with Pool(jobs) as pool:
        for path, res in pool.imap_unordered(run, [(f, out) for f in files]):
            print(res, os.path.basename(path), flush=True)
