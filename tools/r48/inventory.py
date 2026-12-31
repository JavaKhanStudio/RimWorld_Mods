#!/usr/bin/env python3
"""rimworld-runs r7: what is known and what is not, run by run: INVENTORY.md for the private repo.

    python3 -I tools/r48/inventory.py <lastseen dir> <timelines dir> <pictures dir> <INVENTORY.md>

<pictures dir>/<run>/drawn.json is draw_rimworld.py's. Streamed runs only. No name of a viewer is written here.
"""
import glob, json, os, re, sys
from collections import Counter, defaultdict

WHY = ((r"drawn as a human|race .*body's picture", "another race"), (r"^an animal", "an animal"), (r"^gene part", "gene part"), (r"^body part", "a race's own part"),
       (r"its style|which of its", "a garment's make"), (r"^fur", "fur"), (r"tattoo", "tattoo"), (r"^a child", "child"), (r"^skin colour", "skin colour"),
       (r"head's own", "head"), (r"^colour of|: colour of", "a material's colour"), (r"no hair colour", "hair colour"))


def main(seen_dir, times_dir, pics, dest):
    rows, why, family, total = [], Counter(), defaultdict(dict), Counter()
    for f in sorted(glob.glob(os.path.join(seen_dir, "*.json"))):
        r = json.load(open(f))
        if not r["streamed"]:
            continue
        name = r["run"]
        t, d = json.load(open(os.path.join(times_dir, name + ".json"))), json.load(open(os.path.join(pics, name, "drawn.json")))
        looks = {k: v for k, v in r["defs"].items()}
        bad = {k: v for k, v in looks.items() if v["how"] != "installed"}
        for pid, x in d.items():
            kinds = {next((w for p, w in WHY if re.search(p, n)), "other") for n in x["notes"]} | {"a piece whose mod is gone" if m["why"] in ("missing", "other mod") else "a piece with no picture"
                                                                                                     for m in x["missing"] if not m.get("hidden")}
            why.update(kinds)
            total["whole"] += x["drawn"] and not kinds
        for k, v in bad.items():
            kind, thing = k.split("/")
            # One mod's things share a prefix (VFEV_), or a kind: they are asked together, below.
            fam = family[re.match(r"[A-Za-z0-9]+(?=_)", thing)[0] if "_" in thing and not re.match(r"Apparel_|Leather_|Gun_|Face_|Body_", thing) else "hair" if kind == "HairDef" else k]
            fam.setdefault(k, [v, set()])[1].add(name)
        deaths = [e for e in t["events"] if e["kind"] == "death"]
        cover = sum(b - a for a, b in t["covered"])
        n = len(r["colonists"])
        whole = sum(1 for x in d.values() if x["drawn"] and not x["notes"] and not [m for m in x["missing"] if not m.get("hidden")])
        total.update(colonists=n, defs=len(looks), bad=len(bad), deaths=len(deaths), dated=sum(e["source"] != "saves" for e in deaths))
        rows.append(f"| [{r['colony'] or '(unnamed)'}]({name}/) | {', '.join(sorted({v[:3] for v in r['versions']}))} | {n} | {whole} | {len(looks)} | {len(bad)} | "
                    f"{sum(e['source'] != 'saves' for e in deaths)} of {len(deaths)} | {round(100 * cover / max(t['days'], .1))}% |")
    gone = defaultdict(lambda: [set(), set()])
    for word, fam in family.items():
        votes, best = Counter(), {}
        for v, _ in fam.values():
            for rank, m in enumerate([v["modName"]] if v.get("modName") else v["maybe"]):
                votes[m] += 1
                best[m] = min(rank, best.get(m, 999))
        lead = max(votes, key=lambda m: (word.lower() in m.lower(), votes[m], -best[m])) if votes else None
        for k, (v, runs) in fam.items():
            mine = lead if lead and (lead in v.get("maybe", []) or lead == v.get("modName")) else (v.get("maybe") or [None])[0]
            sure = mine and (word.lower() in mine.lower() or votes[mine] >= 3 or len(v.get("maybe", [])) == 1 or v.get("modName"))
            g = gone[mine if sure else "not told apart"]
            g[0].add(k.split("/")[1])
            g[1].update(runs)
    L = ["# Inventory of the streamed runs", "", f"Made by RimWorld_Mods tools/r48/inventory.py from the saves. {len(rows)} runs, {total['colonists']} colonists; "
         f"{total['whole']} can be drawn whole in RimWorld's style today. What the others lack is listed below: their data is kept all the same.", "",
         "| run | RimWorld | colonists | drawn whole | things worn or borne | of a mod not here | deaths dated | days with letters |", "|---|---|---|---|---|---|---|---|", *rows, "",
         "## What keeps a colonist from being drawn whole", "", "| what | colonists |", "|---|---|", *[f"| {k} | {v} |" for k, v in why.most_common()], "",
         "## Things whose mod is not on this machine", "", "The mod is a lead: the one not installed that every save holding the thing lists, and that explains the most things of the same family (one prefix, or hair). « Not told apart »: several mods fit.", "",
         "| likely mod | things | runs | examples |", "|---|---|---|---|",
         *[f"| {k} | {len(v[0])} | {len(v[1])} | {', '.join(sorted(v[0])[:4])} |" for k, v in sorted(gone.items(), key=lambda g: -len(g[1][0]))], ""]
    open(dest, "w").write("\n".join(L))
    print(len(rows), "runs", dict(total), dict(why))


if __name__ == "__main__":
    main(*sys.argv[1:5])
