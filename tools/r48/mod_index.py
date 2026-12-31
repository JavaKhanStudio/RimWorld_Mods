#!/usr/bin/env python3
"""rimworld-runs r7: what each installed mod defines and draws, to trace a save's looks to their mods.

    python3 -I tools/r48/mod_index.py <out.json>

Reads the game's Data and every mod installed (Workshop, then the local Mods), READ ONLY. For the defs a
pawn's look is made of (garments, weapons, stuff, hair, beards, tattoos, heads, bodies, genes, furs, life
stages, styles of garments, ghouls and other mutants, bodies as their parts in the order a save counts them; RaceDef/<race>: how the mod Humanoid Alien Races is told to draw a race, and its ages): the mod
that has it, its version folder, and the fields a drawing needs, its ParentName chain merged. A mod keeps
its old versions' folders (1.2/Defs): all are read, as an old save wants the old one.
Per mod too: the list of its texture files, and the folders it loads at each version of the game (its
LoadFolders.xml, the last one wins; none: the game's own rule). The game's own textures stay in its Assets.zip.
Not applied: a mod's Patches/.
The files sit on a slow mount, so a mod is read once: ~/.cache/r48-mods keeps it until Steam's own
"timeupdated" for it changes (the game's: its Version.txt). Our local Mods are read every time.
"""
import json, os, pickle, re, sys, time
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

STEAM = "/mnt/e/steam/steamapps"
GAME = STEAM + "/common/RimWorld"
CACHE = os.path.expanduser("~/.cache/r48-mods")
KINDS = {"ThingDef", "HairDef", "BeardDef", "TattooDef", "HeadTypeDef", "BodyTypeDef", "GeneDef", "FurDef", "LifeStageDef", "BodyDef",
         "ThingStyleDef", "MutantDef", "CreepJoinerFormKindDef"}
RACE = "RaceDef"  # our name for a ThingDef with humanlike ages, or a mod's AlienRace.ThingDef_AlienRace
FIELDS = {  # path in the def -> key kept
    "label": "label", "texPath": "tex", "noGraphic": "noGraphic", "graphicPath": "headTex", "bodyNakedGraphicPath": "bodyTex",
    "headOffset": "headOffset", "graphicData/texPath": "tex", "graphicData/graphicClass": "gclass",
    "graphicData/color": "gcolor", "graphicData/drawSize": "drawSize", "graphicData/shaderType": "shader",
    "graphicData/maskPath": "mask", "graphicData/onGroundRandomRotateAngle": "angle",
    "apparel/wornGraphicPath": "worn", "wornGraphicPath": "worn", "apparel/useWornGraphicMask": "wornMask",
    "apparel/hatRenderedFrontOfFace": "frontOfFace", "apparel/shellRenderedBehindHead": "behindHead",
    "stuffProps/color": "stuffColor", "equippedAngleOffset": "heldAngle", "techLevel": "tech", "shaderType": "shader",
    "skinColorBase": "skinBase", "skinColorOverride": "skinOverride", "hairColorOverride": "hairOverride", "minMelanin": "minMelanin",
    "modExtensions/li/useSkinColorForFur": "furIsSkin",  # Vanilla Expanded Framework: a fur of the skin's colour
    "tattoosVisible": "tattoosVisible", "narrow": "narrow", "hairMeshSize": "hairSize", "beardMeshSize": "beardSize",
    "beardOffset": "beardOffset", "offsetNarrowSouth": "narrowOffset", "bodyGraphicScale": "scale",
    "bodySizeFactor": "bodySize", "bodyWidth": "bodyWidth", "headSizeFactor": "headSize", "eyeSizeFactor": "eyeSize"}
TREES = {"renderNodeProperties": "parts", "bodyTypeGraphicPaths": "furTex", "woundAnchors": "anchors"}  # kept whole, as data
RULE = 5  # raise it when read_mod keeps something else: every mod is then read again
LISTS = {"apparel/layers": "layers", "apparel/bodyPartGroups": "covers", "apparel/renderSkipFlags": "hides", "apparel/tags": "tags", "requiredGenes": "requiredGenes",
         "apparel/wornGraphicPaths": "wornAny", "forcedHeadTypes": "heads", "disablesGenes": "disables"}


def scan_mod(folder):
    """(about, xml files, texture files) of one mod folder; one walk, as every stat costs on this mount."""
    xml, tex, bundles, about = [], [], 0, None
    for d, dirs, files in os.walk(folder):
        rel = os.path.relpath(d, folder).replace("\\", "/")
        parts = rel.lower().split("/")
        dirs[:] = [x for x in dirs if x.lower() not in ("source", ".git", "assemblies", "languages", "sounds", ".vs", "obj")]
        for f in files:
            low = f.lower()
            if low == "loadfolders.xml" and rel == ".":
                xml.append(os.path.join(d, f))
            elif low == "about.xml" and parts[-1] == "about":
                about = os.path.join(d, f)
            elif "defs" in parts and low.endswith(".xml"):
                xml.append(os.path.join(d, f))
            elif "textures" in parts and low.endswith((".png", ".dds", ".jpg")):
                tex.append(f"{rel}/{f}")
            elif "assetbundles" in parts:
                bundles += 1
    return folder, about, xml, tex, bundles


def kind_of(el):
    # A mod may use its own class name for a kind: keep what ends like one of ours.
    if not isinstance(el.tag, str):
        return None
    if el.tag.endswith("ThingDef_AlienRace") or el.tag == "ThingDef" and el.find("race/lifeStageAges") is not None and el.findtext("race/intelligence") == "Humanlike":
        return RACE
    return next((k for k in KINDS if el.tag == k or el.tag.endswith("." + k)), None) \
        or ("ThingDef" if el.tag.endswith("ThingDef") or ("." in el.tag and el.find("apparel") is not None) else None)


def read_mod(job):
    """One mod: its identity, textures, and the defs of our kinds as elements with their version folder."""
    folder, key = job
    kept = os.path.join(CACHE, re.sub(r"\W+", "_", folder[len(STEAM):]) + ".pkl")
    if key and os.path.exists(kept):
        with open(kept, "rb") as f:
            was, r = pickle.load(f)
        if was == (RULE, key):
            return r
    folder, about, xmls, tex, bundles = scan_mod(folder)
    if not about:
        r = None
    else:
        r = {"folder": folder, "textures": tex, "bundles": bundles, "bad": {}, "els": [], "loads": {}}

        def read(p):
            try:
                with open(p, "rb") as f:
                    return p, f.read()
            except OSError as e:
                return p, e
        with ThreadPoolExecutor(8) as pool:
            for p, data in pool.map(read, [about] + xmls):
                try:
                    if isinstance(data, OSError):
                        raise data
                    if p != about and not any(k.encode() in data for k in KINDS) and b"<apparel" not in data and os.path.dirname(p) != folder and b"\0" not in data[:9]:
                        continue
                    root = ET.fromstring(data)
                except (ET.ParseError, OSError, ValueError, LookupError) as e:
                    r["bad"][p] = repr(e)
                    continue
                if p == about:
                    r["pid"] = (root.findtext("packageId") or os.path.basename(folder)).strip().lower()
                    r["name"] = (root.findtext("name") or os.path.basename(folder)).strip()
                    continue
                if os.path.dirname(p) == folder:
                    # A folder for another mod is left out unless that mod is the game's.
                    r["loads"] = {v.tag.lstrip("v"): [(li.text or "").strip().strip("/") for li in v if (li.get("IfModActive") or "ludeon.").lower().startswith("ludeon.")]
                                  for v in root if isinstance(v.tag, str)}
                    continue
                ver = re.search(r"(?:^|/)v?(1\.\d)(?=/)", os.path.relpath(p, folder))
                r["els"] += [(kind_of(el), ver and ver[1], el) for el in root if kind_of(el)]
        if "pid" not in r:
            r["pid"], r["name"] = os.path.basename(folder).lower(), os.path.basename(folder)
    if key:
        with open(kept + f".{os.getpid()}", "wb") as f:
            pickle.dump(((RULE, key), r), f)
        os.replace(kept + f".{os.getpid()}", kept)
    return r


def merge(base, own):
    """A def's element laid over its parent's, as the game does: a list adds up, Inherit="False" replaces."""
    if own is None or base is None:
        return base if own is None else own
    if own.get("Inherit", "").lower() == "false" or (len(own) == 0 and (own.text or "").strip()):
        return own
    out = ET.Element(own.tag, {**base.attrib, **own.attrib})
    out.extend(merge(c, own.find(c.tag)) if c.tag != "li" else c for c in base)
    out.extend(c for c in own if c.tag == "li" or base.find(c.tag) is None)
    return out


def whole(chain, path):
    """The element at a path, its parents' under it; None: nowhere."""
    out = None
    for el in reversed(chain):
        out = merge(out, el.find(path))
    return out


def data(el):
    """An element as plain data: text, a list, or a dict (its Class kept)."""
    if len(el) == 0 and not el.get("Class"):
        return (el.text or "").strip()
    if len(el) and all(c.tag == "li" for c in el):
        return [data(c) for c in el]
    return {**({"Class": el.get("Class")} if el.get("Class") else {}), **{c.tag: data(c) for c in el}}


def race(chain):
    """How a race is drawn: its alienRace settings that say so, and its ages."""
    out = {}
    for path, key in (("alienRace/graphicPaths", "graphics"), ("alienRace/styleSettings", "styles"),
                      ("alienRace/generalSettings/alienPartGenerator", "drawn"), ("race/lifeStageAges", "ages")):
        el = whole(chain, path)
        if el is not None:
            out[key] = data(el)
    out["body"] = next((el.findtext("race/body") for el in chain if el.findtext("race/body")), None)
    if isinstance(out.get("drawn"), dict):
        out["drawn"].pop("colorChannels", None)  # what a new pawn may get; the save says what this one has
    return out


def body(chain):
    """The parts of a body, in the order a save's « part » counts them (BodyDef.CacheDataRecursive): [def, its own label]."""
    out = []

    def walk(el):
        out.append([el.findtext("def"), el.findtext("customLabel")])
        for li in el.find("parts") if el.find("parts") is not None else []:
            walk(li)
    core = whole(chain, "corePart")
    if core is not None:
        walk(core)
    return {"parts": out}


def fields(chain):
    """The kept fields of a def, its parents' under its own (chain: the def first)."""
    out = {}
    for el in chain:
        for path, key in FIELDS.items():
            f = el.find(path)
            if f is not None and f.text and f.text.strip() and key not in out:
                out[key] = f.text.strip()
        for path, key in LISTS.items():
            f = el.find(path)
            if f is not None:
                out[key] = out.get(key, []) + [li.text for li in f if li.text and li.text not in out.get(key, [])]
        if el.find("race") is not None and len(el.find("race")):  # a creature; a pawn kind only names one
            return None
    for path, key in TREES.items():
        el = whole(chain, path)
        if el is not None:
            out[key] = data(el)
    return out


def main(dest):
    t0 = time.time()
    os.makedirs(CACHE, exist_ok=True)
    game = open(GAME + "/Version.txt").read().strip()
    jobs = [(f"{GAME}/Data/{d}", game) for d in sorted(os.listdir(GAME + "/Data")) if os.path.isdir(f"{GAME}/Data/{d}")]
    acf = open(STEAM + "/workshop/appworkshop_294100.acf", encoding="utf-8", errors="replace").read()
    stamp = dict(re.findall(r'"(\d+)"\s*\{[^{}]*?"timeupdated"\s*"(\d+)"', acf))
    ws = STEAM + "/workshop/content/294100"
    jobs += [(f"{ws}/{d}", stamp.get(d)) for d in sorted(os.listdir(ws))]
    jobs += [(f"{GAME}/Mods/{d}", None) for d in sorted(os.listdir(GAME + "/Mods"))]
    mods, names, raw, bad = {}, {}, [], {}
    with ProcessPoolExecutor(8) as pool:
        for r in pool.map(read_mod, jobs):
            if not r or r["pid"] in mods:
                continue
            pid = r["pid"]
            mods[pid] = {k: r[k] for k in ("folder", "name", "textures", "bundles", "loads")}
            bad.update(r["bad"])
            for kind, ver, el in r["els"]:
                if el.get("Name"):
                    names.setdefault((el.tag, el.get("Name")), []).append((pid, ver, el))
                if el.findtext("defName") and el.get("Abstract", "").lower() != "true":
                    raw.append((kind, el.findtext("defName").strip(), pid, ver, el))

    def chain(el, tag, pid, ver):
        out, seen = [el], set()
        while el.get("ParentName") and el.get("ParentName") not in seen:
            seen.add(el.get("ParentName"))
            up = names.get((el.tag, el.get("ParentName"))) or names.get((tag, el.get("ParentName"))) or []
            up = sorted(up, key=lambda u: (u[0] != pid, u[1] != ver, not u[0].startswith("ludeon.")))
            if not up:
                break
            el = up[0][2]
            out.append(el)
        return out

    defs = {}
    for kind, name, pid, ver, el in raw:
        f = {RACE: race, "BodyDef": body}.get(kind, fields)(chain(el, kind, pid, ver))
        if f is None or (kind == "ThingDef" and not ({"worn", "layers", "stuffColor", "heldAngle"} & set(f) or el.find("verbs") is not None
                                                     or el.find("tools") is not None or (el.get("ParentName") or "").find("Weapon") >= 0
                                                     or "Gun" in name or "Melee" in name)):
            continue
        defs.setdefault(f"{kind}/{name}", []).append({"mod": pid, "version": ver, **f})
    out = {"game": game, "mods": mods, "defs": defs, "unreadable": bad}
    json.dump(out, open(dest, "w"), ensure_ascii=False)
    print(len(mods), "mods,", len(defs), "defs of a look,", len(bad), "files not read,", round(time.time() - t0), "s")


if __name__ == "__main__":
    main(sys.argv[1])
