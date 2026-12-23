#!/usr/bin/env python3
"""r48: group the per-save JSON from index_saves.py into runs and episodes.

    python3 -I tools/r48/runs.py <index out dir> <runs.json>

A run = one world: (world seedString, persistentRandomValue, world name). Saves of a run
are ordered by ticksGame (file dates can be copy dates). An episode = the step from one
save to the next: who joined, died, came back, left; how each colonist's look changed;
the tales that are new (by tale id, as the game drops old tales). The output holds
viewers' names: keep it out of git.
"""
import json, os, sys
from collections import Counter, defaultdict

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


def highlight(t):
    who = lambda k: (lambda n: n and (n.get("nick") or n.get("single") or n.get("first")))((t.get(k) or {}).get("name"))
    return {"def": t["def"], "day": round(int(t.get("date") or 0) / 60000, 1),
            "a": who("pawnData") or who("firstPawnData"), "b": who("secondPawnData"),
            "what": t.get("defData/def") or t.get("thingData/thingDef") or t.get("thingData/title")}


def colonists(save):
    pf = save.get("playerFaction")
    fid = pf and "Faction_" + pf["loadID"]
    return {p["id"]: p for p in save["pawns"] if p["faction"] == fid and humanlike(p)}


def main(src, dest):
    saves = []
    for f in sorted(os.listdir(src)):
        if f.endswith(".json"):
            s = json.load(open(os.path.join(src, f)))
            if "error" not in s:
                saves.append(s)
    runs = defaultdict(list)
    for s in saves:
        w = s.get("world") or {}
        runs[(w.get("seed"), w.get("prv"), w.get("name"))].append(s)
    out = []
    for key, ss in runs.items():
        ss.sort(key=lambda s: s.get("ticksGame", 0))
        tw = any("twitchtoolkit" in (m or "").lower() for s in ss for m in s.get("mods", []))
        store = [c for s in ss for c in s.get("twitch", []) if c["cls"].endswith("Store_Component")]
        bought = Counter()
        seen_logs, purchases = set(), []
        for c in store:
            ticks = dict(c.get("tickHistory") or [])
            karma = dict(c.get("karmaHistory") or [])
            for k, v in c.get("incidentHistory") or []:
                if k not in seen_logs:
                    seen_logs.add(k); bought[v] += 1
                    purchases.append([int(ticks.get(k) or 0), v, karma.get(k)])
        purchases.sort()
        tales, seen_t = [], set()
        episodes, prev, prev_tick = [], {}, -1
        everyone = {}
        for s in ss:
            cur = colonists(s)
            new_tales = []
            for t in s["tales"]:
                tid = t.get("id") or (t["def"], t.get("date"))
                if tid not in seen_t:
                    seen_t.add(tid); new_tales.append(t)
            tales += new_tales
            ep = {"file": s["file"], "mtime": s["mtime"], "version": s["version"], "ticksGame": s.get("ticksGame"),
                  "day": round((s.get("ticksGame") or 0) / 60000, 1), "realPlayTime": s.get("realPlayTime"),
                  "colonists": len([p for p in cur.values() if not p["dead"]]),
                  "joined": [], "died": [], "resurrected": [], "gone": [], "lookChanged": {},
                  "newTales": Counter(t["def"] for t in new_tales).most_common(), "kills": {},
                  "highlights": [highlight(t) for t in new_tales if t["def"] in HIGHLIGHTS],
                  "bought": [p[1] for p in purchases if prev_tick < p[0] <= (s.get("ticksGame") or 0)]}
            prev_tick = s.get("ticksGame") or 0
            for pid, p in cur.items():
                everyone.setdefault(pid, {"name": pname(p), "first": s["file"], "looks": [], "deaths": 0,
                                          "resurrections": 0})
                e = everyone[pid]; e["last"] = s["file"]; e["name"] = pname(p); e["dead"] = p["dead"]
                e["traits"] = [t[0] for t in p.get("traits", [])]; e["gender"] = p.get("gender")
                e["skills"] = {k: v[0] for k, v in p.get("skills", {}).items()}
                rec = p.get("records") or []
                e["kills"] = int(rec[0]) if rec else 0  # slot 0 is RecordDef Kills (Core loads first)
                e["killsHumanlike"] = int(rec[1]) if len(rec) > 1 else 0
                lk = look_of(p)
                if not e["looks"] or e["looks"][-1][1] != lk:
                    e["looks"].append([s["file"], lk])
                if pid not in prev:
                    ep["joined"].append(pname(p))
                else:
                    if p["dead"] and not prev[pid]["dead"]:
                        ep["died"].append(pname(p)); e["deaths"] += 1
                    if not p["dead"] and prev[pid]["dead"]:
                        ep["resurrected"].append(pname(p)); e["resurrections"] += 1
                    old = prev[pid].get("records") or [0]
                    if rec and rec[0] > old[0]:
                        ep["kills"][pname(p)] = int(rec[0] - old[0])
                    a, b = look_of(prev[pid]), lk
                    diff = {k: [a.get(k), b.get(k)] for k in set(a) | set(b) if a.get(k) != b.get(k)}
                    if diff:
                        ep["lookChanged"][pname(p)] = diff
            ep["gone"] = [pname(p) for pid, p in prev.items() if pid not in cur]
            episodes.append(ep)
            prev = cur
        kinds = Counter(t["def"] for t in tales)
        out.append({
            "world": {"seed": key[0], "prv": key[1], "name": key[2]},
            "colony": next((s["playerFaction"]["name"] for s in reversed(ss) if s.get("playerFaction") and s["playerFaction"].get("name")), None),
            "scenario": ss[-1].get("scenario"), "storyteller": ss[-1].get("storyteller"),
            "versions": sorted({s["version"].split(" ")[0] for s in ss}),
            "files": len(ss), "mtimes": [ss[0]["mtime"], max(s["mtime"] for s in ss)],
            "days": round((ss[-1].get("ticksGame") or 0) / 60000, 1),
            "realHours": round(max(float(s.get("realPlayTime") or 0) for s in ss) / 3600, 1),
            "twitchMods": tw, "storePurchasesSeen": sum(bought.values()), "bought": bought.most_common(15), "purchases": purchases,
            "colonistsEver": len(everyone),
            "deaths": sum(e["deaths"] for e in everyone.values()),
            "deadAtEnd": sum(1 for e in everyone.values() if e.get("dead")),
            "resurrections": sum(e["resurrections"] for e in everyone.values()),
            "tales": kinds.most_common(), "people": everyone, "episodes": episodes,
        })
    out.sort(key=lambda r: r["mtimes"][0])
    json.dump(out, open(dest, "w"), ensure_ascii=False, indent=1)
    print(len(saves), "saves,", len(out), "runs")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
