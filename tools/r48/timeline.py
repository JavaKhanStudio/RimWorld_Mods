#!/usr/bin/env python3
"""rimworld-runs r7: a run's timeline, its events dated and the ones that matter marked, for every run.

    python3 -I tools/r48/timeline.py <index out dir> <runs.json> <out dir>

Needs an index made since r7 (its archive, graphs and corpses). One <run folder>.json a run (viewers' names:
never in this repo). Only the run's main line counts: what a reload undid is not told.
  events: {day, tick, kind, mark, text, who, by, from, until, source}. mark 3: a turn in the story (a colonist
    dies, a birth, a marriage); 2: what a recap tells (an arrival, a raid, a quest done, lovers); 1: the
    rest, kept. source: « letter » the game's own letter, « corpse », « tale », « saves »: seen only by
    comparing two saves, so between days `from` and `until`; « graph »: the colony's count fell, who is not said.
  graphs: colonists and wealth, one value every half day since day 0.
  covered: the days the letters cover. The game keeps its last 200 or so: between two saves far apart,
    or before the first, letters are lost, and only tales, bodies and the graphs speak.
All ticks here count from the colony's start; a tale's date has gameStartAbsTick taken off first.
"""
import json, os, re, sys
from collections import defaultdict
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lastseen import folder_of  # noqa: E402
from runs import colonists, pname  # noqa: E402

DAY = 60000
# A letter's label -> (kind, mark); the first that matches. The rest goes by the letter's own def.
LABELS = [(re.compile(p, re.I), k, m) for p, k, m in (
    (r"viewer joins|new recruit|wanderer joins|man in black|refugee arrived|join offer|wants to join|^recruited", "arrival", 2),
    (r" revenge$|^mad ", "trouble", 1), (r"marriage|wedding", "love", 3), (r"new lovers", "love", 2), (r"proposal|break ?up|divorce", "love", 1),
    (r"baby born|gave birth|birth of", "birth", 3), (r"pregnan", "birth", 2), (r"revived$|^resurrected", "back", 3),
    (r"quest completed|base destroyed|battle won", "win", 2), (r"defeated$", "win", 3), (r"legendary", "craft", 2), (r"masterwork", "craft", 1),
    (r"research finished", "research", 1), (r"psylink|title gained", "power", 1),
    (r"^(berserk|tantrum|daze|food binge|sad wander|insulting spree|hide in room|corpse obsession|murderous rage|fire starting spree|"
     r"catatonic|run wild|gave up|sadistic rage|slaughterer|crisis of belief|confusion|insane ramblings|\w+ binge)", "breakdown", 1),
    (r"^(raid|siege|infestation|mechanoid cluster|manhunter pack|prison break|ambush|defoliator ship|psychic ship|ship landed)", "threat", 2))]
DEFS = {"ThreatBig": ("threat", 2), "NewQuest_ThreatBig": ("threat", 2), "Bossgroup": ("threat", 3), "Void_ThreatBig": ("threat", 2),
        "BabyBirth": ("birth", 3), "ThreatSmall": ("trouble", 1), "NegativeEvent": ("trouble", 1), "NewQuest": ("quest", 1)}
TALES = {"BecameLover": ("love", 2, "{a} and {b} became lovers"), "Marriage": ("love", 3, "{a} married {b}"),
         "KilledMajorThreat": ("win", 2, "{a} killed {b}, a major threat"), "Raid": ("threat", 2, "Raid"),
         "Infestation": ("threat", 2, "Infestation"), "ManhunterPack": ("threat", 2, "Manhunter pack"), "ShipPartCrash": ("threat", 2, "A ship part crashed"),
         "MentalStateBerserk": ("breakdown", 1, "{a} went berserk"), "GainedMasterSkillWithPassion": ("craft", 1, "{a} mastered a skill"),
         "Captured": ("arrest", 2, "{a} arrested {b}"), "SocialFight": ("breakdown", 1, "{a} fought {b}"), "TileSettled": ("win", 2, "The colony settled a new tile"),
         "CaravanAssaultSuccessful": ("win", 2, "{a}'s caravan won an assault")}
GIFT = re.compile(r"<i>from</i>\s*<color=[^>]*>([^<]+)</color>")


def plain(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>|\(\*\w+\)|\(/\w+\)", "", s or "")).strip()


def load(path):
    s = json.load(open(path))
    if "error" in s:
        return None
    s["playerFaction"] = next((f for f in s["factions"] if f["def"] and f["def"] == s.get("playerFactionDef")), s.get("playerFaction"))
    return {"file": s["file"], "tick": s.get("ticksGame") or 0, "start": int(s.get("gameStartAbsTick") or 0), "archive": s.get("archive", []),
            "corpses": s.get("corpses", {}), "tales": s["tales"], "ours": (s["playerFaction"] or {}).get("loadID") or "0", "graphs": {k: v for k, v in s.get("graphs", {}).items() if k in ("FreeColonists", "Wealth_Total")},
            "people": {i: (pname(p), p["dead"]) for i, p in colonists(s).items()}}


def letters(line):
    """The main line's letters, once each, and the spans of ticks they cover."""
    seen, spans = {}, []
    for s in line:
        ticks = sorted(a["tick"] for a in s["archive"])
        for a in s["archive"]:
            if a["cls"] != "Message" and a["tick"] <= s["tick"]:
                seen.setdefault((a["cls"], a["id"], a["tick"]), a)
        if ticks:
            spans.append([ticks[-200] if len(ticks) >= 200 else 0, s["tick"]])
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return sorted(seen.values(), key=lambda a: a["tick"]), out


def timeline(run, saves):
    line = sorted((saves[e["file"]] for e in run["episodes"] if e["mainLine"] and e["file"] in saves), key=lambda s: s["tick"])
    names = {"Thing_" + i: n for s in line for i, (n, _) in s["people"].items()}
    post, covered = letters(line)
    ev, end = [], line[-1]

    def add(tick, kind, mark, text, source, who=(), **more):
        ev.append({"day": round(tick / DAY, 1), "tick": tick, "kind": kind, "mark": mark, "text": text, "source": source,
                   "who": [names[w] for w in who if w in names], "ids": [w[6:] for w in who if w in names], **more})

    died, came = defaultdict(list), {}
    for a in post:
        label, text, who = plain(a["label"]), plain(a["text"]), [w for w in a["targets"] or [] if w in names]
        by = GIFT.search(a["text"] or "")
        if a["def"] == "Death" or a["cls"] == "DeathLetter":
            # Its target is the body, or nothing: the label's name, among the colonists, tells too.
            who = who or [w for w, n in names.items() if label.lower() == f"death: {n}".lower()]
            if who:
                died[who[0]].append(a["tick"])
                add(a["tick"], "death", 3, text.split(" should be buried")[0].split(". ")[0].rstrip(".") + ".", "letter", who[:1])
            continue
        # A viewer's purchase is a gift, unless what he bought happens to the colony: a raid, a colonist.
        kind, mark = next(((k, m) for p, k, m in LABELS if p.search(label)), ("gift", 1) if by else DEFS.get(a["def"], ("other", 1)))
        if kind == "arrival":
            for w in who:
                came.setdefault(w, a["tick"])
        # « Viewer Joins », « New lovers »: the letter's targets say who.
        people = " and ".join(dict.fromkeys(names[w] for w in who))
        say = label or text[:80]
        if people and mark > 1 and not any(names[w].lower() in say.lower() for w in who):
            say = f"{people} joined, a viewer" if say == "Viewer Joins" else f"{people}: {say[0].lower() + say[1:]}"
        add(a["tick"], kind, mark, say, "letter", who, detail=text[:200], **({"by": by[1]} if by else {}))

    # Deaths and arrivals no letter tells: a body's own date, a tale, else the two saves they fall between.
    killed = {}
    for s in line:
        for t in s["tales"]:
            b = t.get("secondPawnData") or {}
            if t["def"] == "KilledColonist" and b.get("pawn") in names:
                a = (t.get("firstPawnData") or {})
                n = a.get("name") or {}
                killed[b["pawn"]] = (int(t["date"] or 0) - s["start"], n.get("nick") or n.get("single") or n.get("first") or "someone")
    prev = None
    for s in line:
        since = prev["tick"] if prev else 0
        for i, (n, dead) in s["people"].items():
            w, old = "Thing_" + i, prev and prev["people"].get(i)
            span = {"from": round(since / DAY, 1), "until": round(s["tick"] / DAY, 1)}
            if dead and not (old and old[1]) and not [t for t in died[w] if since < t <= s["tick"]]:
                body = s["corpses"].get(w, -1)
                if w in killed and since < killed[w][0] <= s["tick"]:
                    add(killed[w][0], "death", 3, f"{n} was killed by {killed[w][1]}.", "tale", [w])
                elif since < body <= s["tick"]:
                    add(body, "death", 3, f"{n} died.", "corpse", [w])
                else:
                    add(s["tick"], "death", 3, f"{n} died.", "saves", [w], **span)
                died[w].append(ev[-1]["tick"])
            if not old and prev and w not in came:
                add(s["tick"], "arrival", 2, f"{n} joined.", "saves", [w], **span)
            if old and old[1] and not dead and not any(e["kind"] == "back" and i in e["ids"] and since < e["tick"] <= s["tick"] for e in ev):
                add(s["tick"], "back", 3, f"{n} came back from death.", "saves", [w], **span)
        for i, (n, dead) in (prev["people"] if prev else {}).items():
            if i not in s["people"] and not dead and not died["Thing_" + i]:
                add(s["tick"], "lost", 2, f"{n} is gone: no body in the save.", "saves", ["Thing_" + i],
                    **{"from": round(since / DAY, 1), "until": round(s["tick"] / DAY, 1)})
        prev = s

    # Tales, where no letter says the same thing at the same hour.
    told = set()
    for s in line:
        for t in s["tales"]:
            if t["def"] not in TALES or (t["id"], t["date"]) in told:
                continue
            told.add((t["id"], t["date"]))
            kind, mark, text = TALES[t["def"]]
            tick = int(t["date"] or 0) - s["start"]
            if kind == "arrest":
                taken = t.get("secondPawnData") or {}
                if taken.get("pawn") not in names:
                    continue
                if taken.get("faction") != "Faction_" + s["ours"]:  # not yet a colonist: a prisoner taken
                    text = "{a} captured {b}, not yet a colonist"
            if any(e["kind"] == kind and abs(e["tick"] - tick) < 2500 and e["source"] == "letter" for e in ev):
                continue
            a, b = t.get("pawnData") or t.get("firstPawnData") or {}, t.get("secondPawnData") or {}
            who = [p.get("name") or {} for p in (a, b)]
            called = [names.get(p.get("pawn")) or n.get("nick") or n.get("single") or n.get("first") or (re.sub(r"(?<=[a-z])(?=[A-Z])", " ", (p.get("kind") or "someone").split("_")[-1]).lower()) for n, p in zip(who, (a, b))]
            add(tick, kind, mark, text.format(a=called[0], b=called[1]), "tale", [p.get("pawn") for p in (a, b)] if "{a}" in text else [])

    graphs = {k: v for k, v in end["graphs"].items() if isinstance(v, list)}
    count = graphs.get("FreeColonists", [])
    step = DAY // 2 if count and abs(len(count) * DAY // 2 - end["tick"]) < 2 * DAY else None
    # The count tells losses the first save came too late for; a dated death within a day explains one.
    first = line[0]["tick"]
    dated = [e["tick"] for e in ev if e["kind"] in ("death", "arrest") and e["source"] != "saves"]
    for n in range(1, len(count)) if step else ():
        fell, tick = int(count[n - 1] - count[n]), n * step
        near = [t for t in dated if abs(t - tick) <= DAY]
        if fell > len(near) and tick < first:
            add(tick, "lost", 2, f"The colony went from {int(count[n - 1])} to {int(count[n])} colonists.", "graph")
    ev.sort(key=lambda e: (e["tick"], -e["mark"]))
    return {"run": folder_of(run), "colony": run["colony"], "days": round(end["tick"] / DAY, 1), "saves": [[s["file"], round(s["tick"] / DAY, 1)] for s in line],
            "covered": [[round(a / DAY, 1), round(b / DAY, 1)] for a, b in covered], "stepDays": step and step / DAY, "graphs": graphs, "events": ev}


def main(src, runs_json, dest):
    with Pool(8) as pool:
        saves = {s["file"]: s for s in pool.imap_unordered(load, [os.path.join(src, f) for f in os.listdir(src) if f.endswith(".json")], 4) if s}
    os.makedirs(dest, exist_ok=True)
    runs, bad, dated, deaths, kinds = json.load(open(runs_json)), [], 0, 0, defaultdict(int)
    for run in runs:
        t = timeline(run, saves)
        # No event after the run's last save or before its start; every death runs.py counts is told.
        bad += [f"{t['run']}: {e['text']} on day {e['day']}" for e in t["events"] if not 0 <= e["tick"] <= t["days"] * DAY + DAY / 10]
        mine = [e for e in t["events"] if e["kind"] == "death"]
        if len(mine) < run["deaths"]:
            bad.append(f"{t['run']}: {len(mine)} deaths told, runs.json has {run['deaths']}")
        deaths, dated = deaths + len(mine), dated + sum(e["source"] != "saves" for e in mine)
        for e in t["events"]:
            kinds[e["kind"]] += 1
        json.dump({"streamed": bool(run["storePurchasesSeen"]), **t}, open(os.path.join(dest, t["run"] + ("" if run["storePurchasesSeen"] else "-" + (run["world"]["prv"] or "0")) + ".json"), "w"),
                  ensure_ascii=False, indent=1)
    print(len(runs), "runs,", sum(kinds.values()), "events,", deaths, "colonists' deaths,", dated, "of them dated to the hour,", len(bad), "wrong")
    print(dict(kinds), *bad[:12], sep="\n")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(*sys.argv[1:4]) else 0)
