#!/usr/bin/env python3
"""rimworld-runs r7: each colonist as last seen alive, kept as raw facts, for every run.

    python3 -I tools/r48/lastseen.py <index out dir> <runs.json> <mods.json> <out dir>

Writes <out dir>/<run folder>.json, one a run (the output holds viewers' names: keep it out of this repo):
  colonists: one a colonist: the save he is last seen alive in, his fate, and `look`: what the save says
    of body, head, skin, hair, beard, tattoos, genes, garments, weapon, nothing worked out or renamed.
    « lastSeen.alive » false: he was already dead in the first save left, his look is his body's.
  defs: every def those looks name -> its mod, by one of three ways (`how`):
    « installed »: a mod of that save's list has it today; « other mod »: only a mod the save does not list
    has it (a name can be used twice); « missing »: no installed mod has it. `maybe` then names the mods
    that every save holding the def lists and that are not installed: the one in the fewest other
    saves first, as a mod seen everywhere explains nothing. It is a lead, not a proof.
Drawings are made from this file by another step (draw_rimworld.py; Ficelle's converter), so a new
way of drawing never needs the saves again. mods.json: mod_index.py's.
"""
import json, os, re, sys
from collections import Counter, defaultdict
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chronicle import slug  # noqa: E402
from runs import colonists, pname  # noqa: E402

# Genes the game makes in code, one a skill or a drug: no file defines them, and they have no look.
GENERATED = re.compile(r"(Aptitude\w+|AddictionResistant|AddictionImmune|ChemicalDependency)_")


def folder_of(r):
    return f"{r['mtimes'][0][:10]}-{slug(r['colony'] or r['world']['name'])}"


def look(p):
    """The save's own words on how a pawn looks; an empty field is left out."""
    lk, st = p.get("look") or {}, p.get("style") or {}
    out = {k: lk.get(k) for k in ("bodyType", "headType", "crownType", "headGraphicPath", "hairDef", "hairColor",
                                  "melanin", "skinColorOverride", "favoriteColor")}
    out.update({k: st.get(k) for k in ("beardDef", "faceTattoo", "bodyTattoo")})
    out.update(xenotype=p.get("xenotype"), genes=p.get("genes"), xenogenes=p.get("xenogenes"), genesOff=p.get("genesOff"),
               more=p.get("more"), alien=p.get("alien"), apparel=p["apparel"], weapon=p["equipment"],
               body=[h for h in p["hediffs"] if h["def"] and h["part"] is not None])
    return {k: v for k, v in out.items() if v not in (None, [], {})}


def defs_of(lk):
    """(kind, def) of everything a look names that a mod must draw."""
    for a in lk.get("apparel", []) + lk.get("weapon", []):
        yield "ThingDef", a["def"]
        if a["stuff"]:
            yield "ThingDef", a["stuff"]
        if (a.get("more") or {}).get("styleDef"):
            yield "ThingStyleDef", a["more"]["styleDef"]
    for key, kind in (("hairDef", "HairDef"), ("beardDef", "BeardDef"), ("faceTattoo", "TattooDef"), ("bodyTattoo", "TattooDef"),
                      ("headType", "HeadTypeDef"), ("bodyType", "BodyTypeDef")):
        if lk.get(key):
            yield kind, lk[key]
    for g in lk.get("genes", []):
        yield "GeneDef", g


def load(path):
    s = json.load(open(path))
    if "error" in s:
        return None
    s["playerFaction"] = next((f for f in s["factions"] if f["def"] and f["def"] == s.get("playerFactionDef")), s.get("playerFaction"))
    seen = {d for p in s["pawns"] for d in defs_of(look(p))}
    return {"file": s["file"], "version": s["version"], "mtime": s["mtime"], "ticksGame": s.get("ticksGame") or 0,
            "mods": [m.lower().removesuffix("_steam") for m in s["mods"]], "modNames": s.get("modNames") or [], "seen": seen,
            "people": {i: {"name": pname(p), "full": p["name"], "dead": p["dead"], "where": p["where"], "gender": p["gender"] or "Male",
                           "kind": p["kind"], "race": p["def"], "bioTicks": p["bioTicks"], "childhood": p["look"].get("childhood"), "adulthood": p["look"].get("adulthood"),
                           "title": p["look"].get("title"), "titles": p["titles"], "traits": p.get("traits"), "ideo": p["ideo"], "look": look(p)}
                       for i, p in colonists(s).items()}}


def trace(kind, name, save, index, sightings, saves, spread):
    """Which mod a def of this save comes from."""
    if kind == "GeneDef" and GENERATED.match(name):
        return {"how": "installed", "mod": "ludeon.rimworld.biotech", "modName": "Biotech", "label": None}
    has = index["defs"].get(f"{kind}/{name}", [])
    names = {n.strip().lower() for n in save["modNames"]}
    # A save of 1.0 lists its mods by Workshop number: the name tells them then.
    ours = [d for d in has if d["mod"] in save["mods"] or index["mods"][d["mod"]]["name"].lower() in names or d["mod"].startswith("ludeon.")]
    if ours:
        return {"how": "installed", "mod": ours[0]["mod"], "modName": index["mods"][ours[0]["mod"]]["name"], "label": ours[0].get("label")}
    here = {m["name"].lower() for m in index["mods"].values()}
    lists = [{n.strip() for n in saves[f]["modNames"]} for f in sightings[(kind, name)] if saves[f]["modNames"]]
    maybe = sorted((n for n in set.intersection(*lists) if n.lower() not in here), key=lambda n: (spread[n], n)) if lists else []
    out = {"how": "other mod" if has else "missing", "maybe": maybe, "sightings": len(lists)}
    if has:
        out.update(mod=has[0]["mod"], modName=index["mods"][has[0]["mod"]]["name"], label=has[0].get("label"))
    return out


def last_seen(run, saves, index, sightings, spread):
    out, defs, wants = {}, {}, {}
    for line in (True, False):  # the main line first; then those only on a line a reload left behind
        eps = [e for e in run["episodes"] if e["mainLine"] == line and e["file"] in saves]
        found = {}
        for e in sorted(eps, key=lambda e: e["ticksGame"]):
            s = saves[e["file"]]
            for pid, p in s["people"].items():
                f = found.setdefault(pid, {"first": s, "alive": None, "last": s, "p": p})
                f["last"] = s
                if not p["dead"] or not f["alive"]:
                    if not p["dead"]:
                        f["alive"] = s
                        f["p"] = p
                f["dead"] = p["dead"]
        for pid, f in found.items():
            if pid in out:
                continue
            s = f["alive"] or f["first"]
            p = s["people"][pid]
            after = next((e for e in sorted(eps, key=lambda e: e["ticksGame"]) if saves[e["file"]]["ticksGame"] > s["ticksGame"]), None)
            out[pid] = {
                "name": p["name"], "fullName": p["full"], "gender": p["gender"], "race": p["race"], "kind": p["kind"], "bioTicks": p["bioTicks"],
                "childhood": p["childhood"], "adulthood": p["adulthood"], "title": p["title"], "titles": p["titles"], "traits": p["traits"],
                "mainLine": line,
                "lastSeen": {"save": s["file"], "saved": s["mtime"], "tick": s["ticksGame"], "day": round(s["ticksGame"] / 60000, 1),
                             "version": s["version"].split(" ")[0], "alive": bool(f["alive"])},
                "fate": "dead" if f["dead"] else "alive in the last save" if f["last"]["file"] == max(eps, key=lambda e: e["ticksGame"])["file"] else "gone, no body",
                "fateSeenIn": f["last"]["file"] if not f["dead"] else after and after["file"],
                "look": p["look"]}
            for d in defs_of(p["look"]):
                wants.setdefault(d, s)
    for (kind, name), s in sorted(wants.items()):
        defs[f"{kind}/{name}"] = trace(kind, name, s, index, sightings, saves, spread)
    return {"run": folder_of(run), "colony": run["colony"], "world": run["world"], "versions": run["versions"], "colonists": out, "defs": defs}


def main(src, runs_json, mods_json, dest):
    index = json.load(open(mods_json))
    with Pool(8) as pool:
        saves = {s["file"]: s for s in pool.imap_unordered(load, [os.path.join(src, f) for f in os.listdir(src) if f.endswith(".json")], 4) if s}
    sightings = defaultdict(list)
    for s in saves.values():
        for d in s["seen"]:
            sightings[d].append(s["file"])
    spread = Counter(n.strip() for s in saves.values() for n in set(s["modNames"]))
    os.makedirs(dest, exist_ok=True)
    n, bad, runs = 0, [], json.load(open(runs_json))
    for run in runs:
        out = last_seen(run, saves, index, sightings, spread)
        name = out["run"] + ("" if run["storePurchasesSeen"] else "-" + (run["world"]["prv"] or "0"))
        for pid, c in out["colonists"].items():
            last = max(e["ticksGame"] for e in run["episodes"] if e["mainLine"] == c["mainLine"])
            if c["lastSeen"]["tick"] > last:
                bad.append(c["name"])
        # Against runs.py, which counts the same colonists on its own.
        want = set(run["people"]) | set(run["leftBehind"])
        if want != set(out["colonists"]):
            bad.append(f"{name}: {len(want)} colonists in runs.json, {len(out['colonists'])} here")
        n += len(out["colonists"])
        json.dump({"streamed": bool(run["storePurchasesSeen"]), **out}, open(os.path.join(dest, name + ".json"), "w"), ensure_ascii=False, indent=1)
    print(len(saves), "saves,", len(runs), "runs,", n, "colonists,", len(bad), "wrong", bad[:5])
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(*sys.argv[1:5]) else 0)
