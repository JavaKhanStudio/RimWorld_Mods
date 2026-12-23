#!/usr/bin/env python3
"""r48: a readable report of runs.json, with no viewer names (counts and colony names only).

    python3 -I tools/r48/report.py <runs.json> <report.md> [colony for the episode sample]
"""
import json, sys

R = json.load(open(sys.argv[1]))
sample = sys.argv[3] if len(sys.argv) > 3 else None
streamed = [r for r in R if r["storePurchasesSeen"]]
L = [f"# Simon's RimWorld runs, read from {sum(r['files'] for r in R)} saves", "",
     f"{len(R)} runs (one world each). {len(streamed)} show Twitch store purchases: those were streamed. "
     f"{sum(1 for r in R if r['twitchMods'] and not r['storePurchasesSeen'])} more had the Twitch mods loaded and no purchase.", "",
     "## Streamed runs", "",
     "| saved | colony | version | saves | game days | hours played | colonists | who died | dead when last seen | back from death | purchases | most bought |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in streamed:
    top = ", ".join(f"{d} x{n}" for d, n in r["bought"][:3])
    L.append(f"| {r['mtimes'][0][:10]} to {r['mtimes'][1][:10]} | {r['colony'] or '(unnamed)'} | {', '.join(r['versions'])} | {r['files']} | "
             f"{r['days']} | {r['realHours']} | {r['colonistsEver']} | {r['colonistsWhoDied']} | {r['deadAtEnd']} | {r['resurrections']} | "
             f"{r['storePurchasesSeen']} | {top} |")
L += ["", "## Every other run", "", "| saved | colony | scenario | version | saves | game days | hours |", "|---|---|---|---|---|---|---|"]
for r in R:
    if not r["storePurchasesSeen"]:
        L.append(f"| {r['mtimes'][0][:10]} | {r['colony'] or '(unnamed)'} | {r['scenario']} | {', '.join(r['versions'])} | {r['files']} | {r['days']} | {r['realHours']} |")
if sample:
    r = next(r for r in R if r["colony"] == sample)
    L += ["", f"## One run, save by save: {sample}", "",
          "| saved | game day | alive | joined | died | back | left | look changes | top new tales |", "|---|---|---|---|---|---|---|---|---|"]
    for e in r["episodes"]:
        tales = ", ".join(f"{d} {n}" for d, n in e["newTales"][:4])
        L.append(f"| {e['mtime']} | {e['day']} | {e['colonists']} | {len(e['joined'])} | {len(e['died'])} | {len(e['resurrected'])} | "
                 f"{len(e['gone'])} | {len(e['lookChanged'])} | {tales} |")
    p = max(r["people"].values(), key=lambda e: len(e["looks"]))
    L += ["", f"One colonist (name withheld: it is a viewer's), look by look; kills at the end: {p.get('kills')}", ""]
    for f, lk in p["looks"]:
        L.append(f"- {f}: body {lk.get('bodyType')}, hair {lk.get('hairDef')}, xenotype {lk.get('xenotype')}, "
                 f"wears {', '.join(lk['apparel']) or 'nothing'}, holds {', '.join(lk['weapon']) or 'nothing'}"
                 + (f", body mods {', '.join(lk['missing/added'])}" if lk["missing/added"] else ""))
open(sys.argv[2], "w").write("\n".join(L) + "\n")
