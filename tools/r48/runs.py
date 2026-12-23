#!/usr/bin/env python3
"""r48: group the per-save JSON from index_saves.py into runs and episodes.

    python3 -I tools/r48/runs.py <index out dir> <runs.json>

A run = one game: (world seedString, persistentRandomValue, world name, gameStartAbsTick).
The start tick matters: a seed can be used again, which gives the same world and another game.

A run is a tree, not a list: Simon reloads an older save, or keeps side saves (r57). The
parent of a save is the latest earlier save it can be a continuation of (see continues()).
The main line = the ancestors of the save with the most game time; the run's totals are
its own. An episode = the step from a save's PARENT to it: who joined, died, came back,
left; how each colonist's look changed; the tales that are new. Episodes are in the order
they were saved; "reloadedFrom" is set where a save does not go on from the one saved just
before it. The output holds viewers' names: keep it out of git.
"""
import json, os, re, sys
from collections import Counter, defaultdict
from multiprocessing import Pool

LOOK_KEYS = ("bodyType", "headType", "crownType", "hairDef", "hairColor", "melanin", "skinColorOverride")


def pname(p):
    n = p.get("name") or {}
    return n.get("nick") or n.get("single") or n.get("first") or p["id"]


def humanlike(p):
    # Modded robots and mechanoids carry a story, skills, even a head and hair: never a backstory.
    # Babies have no backstory yet: their body type says it.
    lk = p.get("look") or {}
    return bool(lk.get("childhood") or lk.get("adulthood") or lk.get("bodyType") in ("Baby", "Child"))


def look_of(p):
    lk = {k: v for k, v in (p.get("look") or {}).items() if k in LOOK_KEYS and v}
    st = {k: v for k, v in (p.get("style") or {}).items() if v and not v.startswith("No")}
    return {**lk, **st, "xenotype": p.get("xenotype"),
            "apparel": sorted(a["def"] for a in p.get("apparel", [])),
            "weapon": [e["def"] for e in p.get("equipment", [])],
            "missing/added": sorted({h["def"] for h in p.get("hediffs", []) if h["def"] and (
                "Missing" in h["def"] or "Bionic" in h["def"] or "Prosthetic" in h["def"] or "Archotech" in h["def"]
                or "Scar" in h["def"] or "Implant" in h["def"])})}


HIGHLIGHTS = {"KilledColonist", "Marriage", "GaveBirth", "Recruited", "ExecutedPrisoner", "MentalStateBerserk",
              "BecameLover", "GainedMasterSkillWithPassion", "CraftedArt", "BondedWithAnimal", "SocialFight",
              "KilledMajorThreat", "ButcheredHumanlikeCorpse", "AteRawHumanlikeMeat", "Captured", "TileSettled",
              "CaravanAssaultSuccessful", "ShipPartCrash", "Infestation", "ManhunterPack", "Raid", "KilledColonyAnimal"}


def kind_words(kind):
    """A pawn kind def in plain words: AA_Aerofleet -> aerofleet, Mech_CentipedeBlaster -> centipede blaster."""
    parts = kind.split("_")
    kept = [w for w in parts if not re.fullmatch(r"[A-Z0-9]{2,}|(CA)?Mech|PawnKind", w)] or parts
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", " ".join(kept)).lower()


def highlight(t, start):
    """start = the save's gameStartAbsTick: a tale is dated in absolute ticks, a save in ticksGame (r59).
    aKind, bKind: set only for a pawn with no name, mostly animals and mechanoids (r61)."""
    a, b = t.get("pawnData") or t.get("firstPawnData") or {}, t.get("secondPawnData") or {}
    who = lambda p: (lambda n: n.get("nick") or n.get("single") or n.get("first"))(p.get("name") or {})
    h = {"def": t["def"], "day": round((int(t.get("date") or 0) - start) / 60000, 1), "a": who(a), "b": who(b),
         "what": t.get("defData/def") or t.get("thingData/thingDef") or t.get("thingData/title")}
    for k, p in (("a", a), ("b", b)):
        if not h[k] and p.get("kind"):
            h[k + "Kind"] = kind_words(p["kind"])
    return h


def colonists(save):
    pf = save.get("playerFaction")
    if not pf:
        return {}  # never compare with None: that is every pawn of no faction
    fid = "Faction_" + (pf["loadID"] or "0")  # the game leaves id 0 out of the file
    return {p["id"]: p for p in save["pawns"] if p["faction"] == fid and humanlike(p)}


def tale_key(t):
    return (int(t["id"] or 0), t["def"], t.get("date"))  # the game leaves id 0 out of the file


def load(path):
    """One save, slimmed to what main() uses; None when index_saves.py could not read it."""
    s = json.load(open(path))
    if "error" in s:
        return None
    # Again here, as an index made before r62 misses a modded player faction.
    s["playerFaction"] = next((f for f in s["factions"] if f["def"] and f["def"] == s.get("playerFactionDef")), s.get("playerFaction"))
    s["colonists"] = colonists(s)
    del s["pawns"]
    s["ticksGame"] = s.get("ticksGame") or 0
    s["play"] = float(s.get("realPlayTime") or 0)
    s["counts"] = [{k[0]: k for k in map(tale_key, s["tales"])},
                   {int(p[0]): p[:3] for p in purchases_of(s)}]
    return s


def continues(a, b):
    """Can save b be a's own game, played on? The game numbers its tales in one rising count
    and drops old ones, so going on from a: a number both hold is the same tale, and a tale
    a does not hold has a higher number than all of a's. Two branches use the same numbers
    for different tales. The Twitch store numbers its purchases the same way, and tells apart
    branches too short to have a tale. Play time and file date never go down along a line."""
    if a["play"] > b["play"] + 1 or a["mtime"] > b["mtime"]:
        return False
    for old, new in zip(a["counts"], b["counts"]):
        top = max(old, default=-1)
        if any(old[i] != k if i in old else i <= top for i, k in new.items()):
            return False
    return True


def lines(ss):
    """{file: parent save or None} and the set of files on the main line."""
    ss = sorted(ss, key=lambda s: (s["ticksGame"], s["mtime"]))
    parent = {b["file"]: next((a for a in reversed(ss[:i]) if continues(a, b)), None) for i, b in enumerate(ss)}
    main_line, s = set(), ss[-1]
    while s:
        main_line.add(s["file"])
        s = parent[s["file"]]
    return parent, main_line


def purchases_of(s):
    out = []
    for c in s.get("twitch", []):
        if c["cls"].endswith("Store_Component"):
            ticks, karma = dict(c.get("tickHistory") or []), dict(c.get("karmaHistory") or [])
            out += [(k, int(ticks.get(k) or 0), v, karma.get(k)) for k, v in c.get("incidentHistory") or []]
    return out


def step(prev, cur):
    """What changed from the colonists of one save to those of the next on its line."""
    ep = {"joined": [], "died": [], "resurrected": [], "gone": [], "lookChanged": {}, "kills": {}}
    for pid, p in cur.items():
        if pid not in prev:
            ep["joined"].append(pname(p))
            if p["dead"]:  # joined and died between two saves (r60)
                ep["died"].append(pname(p))
            continue
        old = prev[pid]
        if p["dead"] and not old["dead"]:
            ep["died"].append(pname(p))
        if not p["dead"] and old["dead"]:
            ep["resurrected"].append(pname(p))
        rec, was = p.get("records") or [0], old.get("records") or [0]
        if rec[0] > was[0]:
            ep["kills"][pname(p)] = int(rec[0] - was[0])
        a, b = look_of(old), look_of(p)
        diff = {k: [a.get(k), b.get(k)] for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}
        if diff:
            ep["lookChanged"][pname(p)] = diff
    ep["gone"] = [pname(p) for pid, p in prev.items() if pid not in cur]
    return ep


def note_person(everyone, s, pid, p, was):
    e = everyone.setdefault(pid, {"name": pname(p), "first": s["file"], "looks": [], "deaths": 0, "resurrections": 0})
    e["last"] = s["file"]; e["name"] = pname(p); e["dead"] = p["dead"]
    e["traits"] = [t[0] for t in p.get("traits", [])]; e["gender"] = p.get("gender")
    e["skills"] = {k: v[0] for k, v in p.get("skills", {}).items()}
    rec = p.get("records") or []
    e["kills"] = int(rec[0]) if rec else 0  # slot 0 is RecordDef Kills (Core loads first)
    e["killsHumanlike"] = int(rec[1]) if len(rec) > 1 else 0
    e["deaths"] += p["dead"] and not (was and was["dead"])  # first seen dead is a death too (r60)
    e["resurrections"] += bool(was and was["dead"] and not p["dead"])
    lk = look_of(p)
    if not e["looks"] or e["looks"][-1][1] != lk:
        e["looks"].append([s["file"], lk])


def main(src, dest):
    files = [os.path.join(src, f) for f in sorted(os.listdir(src)) if f.endswith(".json")]
    with Pool(6) as pool:
        saves = [s for s in pool.imap(load, files, 4) if s]
    runs = defaultdict(list)
    for s in saves:
        w = s.get("world") or {}
        runs[(w.get("seed"), w.get("prv"), w.get("name"), s.get("gameStartAbsTick"))].append(s)
    out = []
    for key, ss in runs.items():
        parent, main_line = lines(ss)
        ss.sort(key=lambda s: (s["mtime"], s["ticksGame"]))
        end = max((s for s in ss if s["file"] in main_line), key=lambda s: s["ticksGame"])
        tw = any("twitchtoolkit" in (m or "").lower() for s in ss for m in s.get("mods", []))
        # The store numbers its purchases in one count too: two branches can use one number twice.
        purchases = sorted({p for s in ss for p in purchases_of(s)}, key=lambda p: (p[1], p[0]))
        bought = Counter(p[2] for p in purchases)
        tales, seen, episodes, last = {}, {}, [], None
        everyone, left_behind = {}, {}
        for s in ss:  # a parent is never saved after its child
            par = parent[s["file"]]
            prev = par["colonists"] if par else {}
            cur, on_main = s["colonists"], s["file"] in main_line
            before = seen[par["file"]] if par else set()
            new_tales = [t for t in s["tales"] if tale_key(t) not in before]
            seen[s["file"]] = before | set(map(tale_key, new_tales))
            tales.update((tale_key(t), t["def"]) for t in new_tales if on_main)
            since = par["ticksGame"] if par else -1
            episodes.append({
                "file": s["file"], "mtime": s["mtime"], "version": s["version"], "ticksGame": s["ticksGame"],
                "day": round(s["ticksGame"] / 60000, 1), "realPlayTime": s.get("realPlayTime"),
                "parent": par and par["file"], "mainLine": on_main,
                "reloadedFrom": par["file"] if par and last and par is not last else None,
                "colonists": len([p for p in cur.values() if not p["dead"]]), **step(prev, cur),
                "newTales": Counter(t["def"] for t in new_tales).most_common(),
                "highlights": [highlight(t, int(s.get("gameStartAbsTick") or 0)) for t in new_tales if t["def"] in HIGHLIGHTS],
                "bought": [p[2] for p in sorted(purchases_of(s), key=lambda p: p[1]) if since < p[1] <= s["ticksGame"]]})
            for pid, p in cur.items():
                note_person(everyone if on_main else left_behind, s, pid, p, prev.get(pid))
            last = s
        left_behind = {pid: e for pid, e in left_behind.items() if pid not in everyone}
        kinds = Counter(tales.values())
        out.append({
            "world": {"seed": key[0], "prv": key[1], "name": key[2]}, "gameStartAbsTick": key[3],
            "colony": next((s["playerFaction"]["name"] for s in reversed(ss) if s.get("playerFaction") and s["playerFaction"].get("name")), None),
            "scenario": end.get("scenario"), "storyteller": end.get("storyteller"),
            "versions": sorted({s["version"].split(" ")[0] for s in ss}),
            "files": len(ss), "mtimes": [ss[0]["mtime"], ss[-1]["mtime"]],
            "days": round(end["ticksGame"] / 60000, 1),
            "realHours": round(max(s["play"] for s in ss) / 3600, 1),
            "reloads": sum(1 for e in episodes if e["reloadedFrom"]),
            "twitchMods": tw, "storePurchasesSeen": sum(bought.values()), "bought": bought.most_common(15),
            "purchases": [list(p[1:]) for p in purchases],
            "colonistsEver": len(everyone),
            "deaths": sum(e["deaths"] for e in everyone.values()),
            "colonistsWhoDied": sum(1 for e in everyone.values() if e["deaths"]),
            "deadAtEnd": sum(1 for e in everyone.values() if e.get("dead")),
            "resurrections": sum(e["resurrections"] for e in everyone.values()),
            "tales": kinds.most_common(), "people": everyone, "leftBehind": left_behind, "episodes": episodes,
        })
    out.sort(key=lambda r: r["mtimes"][0])
    json.dump(out, open(dest, "w"), ensure_ascii=False, indent=1)
    print(len(saves), "saves,", len(out), "runs,", sum(r["reloads"] for r in out), "reloads")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
