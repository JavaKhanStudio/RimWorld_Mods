#!/usr/bin/env python3
"""r48: write a chronicle of each streamed run into the private repo RimWorld_Runs.

    python3 -I tools/r48/chronicle.py <runs.json> <TwitchToolkit dir> <RimWorld_Runs dir>

One folder per streamed run (a run with Twitch store purchases): README.md, the chronicle
told stream day by stream day, and run.json, everything runs.py knows of it. The repo's
README.md lists every run. The output holds viewers' Twitch names: it goes only to the
private repo (Simon's answer on r48), never to RimWorld_Mods.

A stream day is the saves of one evening: a save made before 06:00 counts for the day
before. Inside it, a new part starts where Simon reloaded an older save, and where the game
leaves or rejoins the main line (runs.py), so no part mixes two branches (r57). Twitch Toolkit's day logs (Logs/<M>_<D>_log.txt) add the named purchases.
"""
import json, os, re, sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta

LABEL = {  # {a} the tale's first pawn, {b} its second, {w} the thing it names
    "KilledColonist": "{a} killed the colonist {b}", "Marriage": "{a} married {b}", "GaveBirth": "{a} gave birth to {b}",
    "Recruited": "{a} recruited {b}", "ExecutedPrisoner": "{a} executed the prisoner {b}",
    "MentalStateBerserk": "{a} went berserk", "BecameLover": "{a} and {b} became lovers",
    "GainedMasterSkillWithPassion": "{a} mastered a skill", "CraftedArt": "{a} crafted art ({w})",
    "BondedWithAnimal": "{a} bonded with {b}", "SocialFight": "{a} fought {b}",
    "KilledMajorThreat": "{a} killed {b}, a major threat", "ButcheredHumanlikeCorpse": "{a} butchered a human corpse",
    "AteRawHumanlikeMeat": "{a} ate raw human meat", "Captured": "{a} captured {b}", "TileSettled": "the colony settled a new tile",
    "CaravanAssaultSuccessful": "{a}'s caravan won an assault", "ShipPartCrash": "a ship part crashed ({a} saw it)",
    "Infestation": "an infestation ({a} saw it)", "ManhunterPack": "a manhunter pack ({a} saw it)",
    "Raid": "a raid ({a} saw it)", "KilledColonyAnimal": "{a} killed {b}, a colony animal"}


def slug(s):
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-")[:40] or "unnamed"


def stream_day(mtime):
    return (datetime.strptime(mtime, "%Y-%m-%d %H:%M") - timedelta(hours=6)).strftime("%Y-%m-%d")


def day_logs(tk):
    """{date: [purchase lines]} from Twitch Toolkit's day logs."""
    out = {}
    logs = os.path.join(tk, "Logs")
    for f in os.listdir(logs) if os.path.isdir(logs) else []:
        lines = open(os.path.join(logs, f), encoding="utf-8", errors="replace").read().splitlines()
        if not lines:
            continue
        m = re.search(r"([A-Z][a-z]+ \d+, \d{4})", lines[0])
        if not m:
            continue
        d = datetime.strptime(m.group(1), "%B %d, %Y").strftime("%Y-%m-%d")
        out[d] = [l[len("Purchase "):] for l in lines if l.startswith("Purchase ")]
    return out


def lst(names, n=12):
    names = [x for x in names if x]
    return ", ".join(names[:n]) + (f" and {len(names) - n} more" if len(names) > n else "")


def called(h, k):
    """The name of an event's pawn k ("a" or "b"), else its kind: "a yak"."""
    kind = h.get(k + "Kind")
    return h[k] or (f"{'an' if kind[0] in 'aeiou' else 'a'} {kind}" if kind else "someone")


def parts(eps):
    """A stream day's saves, cut where the line they are on changes."""
    out = []
    for e in eps:
        if not out or e["reloadedFrom"] or e["mainLine"] != out[-1][-1]["mainLine"]:
            out.append([])
        out[-1].append(e)
    return out


def tell(eps, first):
    """The lines of one part of a stream day."""
    L = []
    if eps[0]["reloadedFrom"]:
        L.append(f"- **Reloaded from {eps[0]['reloadedFrom']}**: {eps[0]['file']} goes on from there, not from the save made before it.")
    if not eps[0]["mainLine"]:
        L.append(f"- Left behind: the colony's last save does not come from {lst([e['file'] for e in eps])}. What follows is on a line Simon did not play on.")
    joined = [n for e in eps for n in e["joined"]]
    if joined:
        L.append(f"- {'Started with' if first else 'Joined'}: {lst(joined)}")
    for key, label in (("died", "Died"), ("resurrected", "Back from death"), ("gone", "Left or lost (no body in the save)")):
        names = [n for e in eps for n in e[key]]
        if names:
            L.append(f"- {label}: {lst(names)}")
    kills = Counter()
    for e in eps:
        kills.update(e.get("kills", {}))
    if kills:
        L.append(f"- Kills: {sum(kills.values())}, most by {', '.join(f'{n} {k}' for n, k in kills.most_common(3))}")
    looks = sorted({n for e in eps for n in e["lookChanged"]})
    if looks:
        L.append(f"- New look or gear: {lst(looks, 8)}")
    hl = [h for e in eps for h in e.get("highlights", [])]
    # Births among unnamed animals get one line, not the slots of the day's events (r61).
    births = Counter(h["aKind"] for h in hl if h["def"] == "GaveBirth" and "aKind" in h and "bKind" in h)
    hl = [h for h in hl if not (h["def"] == "GaveBirth" and "aKind" in h and "bKind" in h)]
    for h in hl[:15]:
        text = LABEL.get(h["def"], "{a}: " + h["def"]).format(a=called(h, "a"), b=called(h, "b"), w=h["what"] or "?")
        L.append(f"- Game day {h['day']}: {text}")
    if len(hl) > 15:
        L.append(f"- and {len(hl) - 15} more events (run.json)")
    if births:
        L.append(f"- Animal births: {', '.join(f'{k} {n}' for k, n in births.most_common())}")
    bought = Counter(b for e in eps for b in e.get("bought", []))
    if bought:
        L.append(f"- Store: {sum(bought.values())} purchases seen: {', '.join(f'{b} x{n}' for b, n in bought.most_common(6))}")
    return L


def chronicle(r, logs):
    title = r["colony"] or f"(unnamed colony on {r['world']['name']})"
    L = [f"# {title}", "",
         f"Scenario {r['scenario']}, storyteller {r['storyteller']}, RimWorld {', '.join(r['versions'])}. "
         f"World {r['world']['name']} (seed {r['world']['seed']}).", "",
         f"Saved {r['mtimes'][0][:10]} to {r['mtimes'][1][:10]}: {r['files']} saves, {r['days']} game days, "
         f"{r['realHours']} hours played. {r['colonistsEver']} colonists, {r['colonistsWhoDied']} of them died ({r['deaths']} deaths), "
         f"{r['deadAtEnd']} were dead when last seen, {r['resurrections']} came back from death. "
         f"{r['storePurchasesSeen']} store purchases seen."
         + (f" Reloaded {r['reloads']} time(s): the colonists and deaths counted here are those of the line that reached the last game day."
            if r["reloads"] else ""), ""]
    days = defaultdict(list)
    for e in r["episodes"]:
        days[stream_day(e["mtime"])].append(e)
    L += ["## Stream days", ""]
    for i, (d, eps) in enumerate(sorted(days.items()), 1):
        L += [f"### Day {i}: {d}", "",
              f"Game day {min(e['day'] for e in eps)} to {max(e['day'] for e in eps)}, {len(eps)} save(s): {', '.join(e['file'] for e in eps)}. "
              f"{eps[-1]['colonists']} colonists alive at the end.", ""]
        cut = parts(eps)
        for n, part in enumerate(cut):
            if len(cut) > 1:
                L += ([""] if n else []) + [f"Game day {part[0]['day']} to {part[-1]['day']} ({', '.join(e['file'] for e in part)}):", ""]
            L += tell(part, i == 1 and n == 0)
        if len(cut) > 1 and d in logs:
            L += ["", "The whole day:", ""]
        if d in logs:
            L.append(f"- Twitch Toolkit's log of the day names {len(logs[d])} purchases:")
            L += [f"  - {p}" for p in logs[d][:40]]
            if len(logs[d]) > 40:
                L.append(f"  - and {len(logs[d]) - 40} more")
        L.append("")
    L += ["## Colonists", "", "| name | gender | first save | last save | dead when last seen | deaths | back | kills | looks | traits |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for e in sorted(r["people"].values(), key=lambda e: -e.get("kills", 0)):
        L.append(f"| {e['name']} | {e.get('gender') or ''} | {e['first']} | {e['last']} | {'yes' if e.get('dead') else ''} | "
                 f"{e['deaths'] or ''} | {e['resurrections'] or ''} | {e.get('kills', 0)} | {len(e['looks'])} | {', '.join(e.get('traits', []))} |")
    if r["leftBehind"]:
        L += ["", f"Only on a line left behind by a reload: {lst([e['name'] for e in r['leftBehind'].values()], 40)}."]
    L += ["", "## What the game remembered (tales)", "", ", ".join(f"{d} {n}" for d, n in r["tales"][:40]), "",
          "## Limits", "",
          "- A death between two saves that left no body shows as 'left or lost', and is not counted as a death. "
          "A colonist who died and came back between two saves is not seen dying.",
          "- 'Reloaded from' names the nearest save that is left; the reload may have been of an autosave made after it. "
          "A reload shows only if saves of both lines are left.",
          "- The store keeps its last 50 purchases per save, and says 'item', not which; the day logs, where they exist, name it.",
          "- Looks are game item names; run.json has each colonist's look at each save where it changed.", ""]
    return "\n".join(L)


def main(runs_json, tk, dest):
    R = json.load(open(runs_json))
    logs = day_logs(tk)
    index = ["# RimWorld runs", "", "Read from Simon's saves by RimWorld_Mods tools/r48 (r48). "
             "Private: colonists carry viewers' Twitch names.", "",
             "[INVENTORY.md](INVENTORY.md): what is known of each run, and which mods its looks miss. "
             "In a run's folder: timeline.json and lastseen.json, the data; recap.html, the page made from them.", "", "## Streamed runs", "",
             "| saved | colony | game days | hours | colonists | who died | dead when last seen | purchases |", "|---|---|---|---|---|---|---|---|"]
    for r in R:
        if not r["storePurchasesSeen"]:
            continue
        folder = f"{r['mtimes'][0][:10]}-{slug(r['colony'] or r['world']['name'])}"
        os.makedirs(os.path.join(dest, folder), exist_ok=True)
        open(os.path.join(dest, folder, "README.md"), "w").write(chronicle(r, logs))
        json.dump(r, open(os.path.join(dest, folder, "run.json"), "w"), ensure_ascii=False, indent=1)
        index.append(f"| {r['mtimes'][0][:10]} | [{r['colony'] or '(unnamed)'}]({folder}/README.md) | {r['days']} | "
                     f"{r['realHours']} | {r['colonistsEver']} | {r['colonistsWhoDied']} | {r['deadAtEnd']} | {r['storePurchasesSeen']} |")
    index += ["", "## Other runs (no stream purchase)", "", "| saved | colony | world | scenario | saves | game days | hours |",
              "|---|---|---|---|---|---|---|"]
    for r in R:
        if not r["storePurchasesSeen"]:
            index.append(f"| {r['mtimes'][0][:10]} | {r['colony'] or '(unnamed)'} | {r['world']['name']} | {r['scenario']} | "
                         f"{r['files']} | {r['days']} | {r['realHours']} |")
    open(os.path.join(dest, "README.md"), "w").write("\n".join(index) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:4])
