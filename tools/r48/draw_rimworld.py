#!/usr/bin/env python3
"""rimworld-runs r7: draw each colonist as last seen, the way RimWorld draws him, from lastseen.py's file.

    ~/.cache/rimworld-assetgen/tools-venv/bin/python tools/r48/draw_rimworld.py <mods.json> <run>.json <out dir>

One <pawn id>.png a colonist (facing south, 2 x 2 cells) with <pawn id>-weapon.png, and drawn.json: per
colonist, the colour each piece was drawn in, what is NOT in his picture and why. Nothing is replaced by a near one: a hair or garment
whose mod is gone is left out and named. The art is Ludeon's and the modders': <out dir> stays private.
As in the game (Assembly-CSharp, 1.7: PawnRenderTreeDefs.xml, PawnRenderNode*): every piece has a layer, a
square of its own size and an offset, all for the pawn's body, head and stage of life; what a gene adds is its
renderNodeProperties; a hat on UpperHead hides the hair, on FullHead the beard and eyes too, unless it says
otherwise. A race of Humanoid Alien Races is drawn by its own settings (alien.py), at the version of the save.
Not drawn yet, and said so: animals made colonists, and what a hediff (a bionic part, a scar, a lost ear) changes.
"""
import io, json, os, re, sys, zipfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../../RimWorld_AssetGen/tools"))
import extract_vanilla as vanilla  # noqa: E402  (reads the game's zstd archives and .dds.split)
from alien import Race, vec, yes  # noqa: E402

CELL, SPAN = 192, 6  # pixels a cell; cells of the sheet a pawn is laid on, then cut to 2 x 2 or what he fills
ORDER = {"OnSkin": 0, "Middle": 1, "Shell": 2, "Belt": 3, "Overhead": 4, "EyeCover": 5}


def colour(s):
    """« RGBA(0.2, ...) », « (162,157,152) » -> 0..1 floats; as the game: over 1 anywhere, it is in bytes."""
    v = [float(x) for x in re.findall(r"-?\d*\.?\d+", s or "")][:3]
    if len(v) < 3:
        return None
    return [x / 255 for x in v] if max(v) > 1 else v


class Art:
    def __init__(self, index):
        self.index, self.zips, self.game, self.mods, self.cache, self.version = index, [], {}, {}, {}, ""
        for a in vanilla.archives():
            z = zipfile.ZipFile(a)
            self.zips.append(z)
            for i in z.infolist():
                if vanilla.TEXTURE.search(i.filename):
                    self.game.setdefault(vanilla.TEXTURE.sub("", i.filename.split("Textures/", 1)[-1]).lower(), (z, i))

    def mod(self, pid):
        """A mod's pictures at the version of the save: {path: (rank, file)}, rank 0 for one it does not load then."""
        key = (pid, self.version)
        if key not in self.mods:
            m, v = self.index["mods"][pid], self.version
            loads = m.get("loads") or {}
            at = max((x for x in loads if x <= v), default=None) or min((x for x in loads if x[:1].isdigit()), default=None)
            order = loads[at] if at else ["", "Common", v]  # the last one wins
            rank = {f.lower(): n + 1 for n, f in enumerate(order)}
            files = {}
            for t in m["textures"]:
                where, name = re.match(r"(?i)(?:\./)?(?:(.*?)/)?textures/(.*)", t).groups()
                name = re.sub(r"\.\w+$", "", name).lower()
                best = rank.get((where or "").lower(), 0)
                if best >= files.get(name, (-1,))[0]:
                    files[name] = (best, os.path.join(m["folder"], t))
            self.mods[key] = files
        return self.mods[key]

    def first(self, path, pid=None, nth=0):
        """A picture of a folder: of piles the first, the one of a single thing; of a random pick the one its number gives
        (Graphic_Random: the number, over how many there are); None: which one is not known."""
        own = self.mod(pid) if pid in self.index["mods"] else {}
        inside = sorted(k for k in own if k.startswith(path.lower() + "/")) or sorted(k for k in self.game if k.startswith(path.lower() + "/"))
        inside = [k for k in inside if not k.endswith("_m")]
        return self.get(inside[(nth or 0) % len(inside)], pid) if inside and (nth is not None or len(inside) == 1) else None

    def get(self, path, pid=None):
        """The texture at a def's path, facing south: from the def's mod, else the game's; None: not on this machine.
        With none facing south the game shows the back, else the side (Graphic_Multi.Init)."""
        names = (path,) if path.endswith("_southm") else (path + "_south", path + "_north", path + "_east", path)
        for name in names:
            key = (name.lower(), pid, self.version)
            if key not in self.cache:
                img = None
                own = self.mod(pid).get(key[0], (0, None))[1] if pid in self.index["mods"] else None
                if own:
                    img = Image.open(own)
                elif key[0] in self.game:
                    z, i = self.game[key[0]]
                    data = vanilla.read_member(z, i)
                    img = Image.open(io.BytesIO(vanilla.join(data) if i.filename.endswith(".split") else data))
                if img:
                    img = np.array(img.convert("RGBA"), dtype=np.float32) / 255
                    img[img[..., 3] < 0.06] = 0  # the game's cutout drops it; compressed textures leave a haze there
                self.cache[key] = img
            if self.cache[key] is not None:
                return self.cache[key]


def tint(tex, rgb, mask=None, second=None, alpha=1.0, over=None):
    """The game's shaders: Cutout multiplies by the colour; CutoutComplex by the first where the mask is red, by the
    second where it is green; CutoutSkinOverlay (a tattoo, a fur) keeps to the skin it lies on (over)."""
    def like(img):
        return np.asarray(Image.fromarray((img * 255).clip(0, 255).astype("uint8")).resize(tex.shape[1::-1])).astype(np.float32) / 255
    out = tex.copy()
    k = np.ones_like(tex[..., :3]) * np.array(rgb, dtype=np.float32)
    if mask is not None:
        m = like(mask[..., :3])
        red, green = m[..., :1], m[..., 1:2] if second else 0
        k = k * red + (np.array(second, dtype=np.float32) * green if second else 0) + np.clip(1 - red - green, 0, 1)
    out[..., :3] *= k
    out[..., 3] *= alpha * (like(over)[..., 3] if over is not None else 1)
    return Image.fromarray((out * 255).clip(0, 255).astype("uint8"), "RGBA")


def dice(seed):
    """The game's Rand.Value after PushState(seed), one after the other (Verse/Rand.cs, MurmurHash.cs)."""
    m, i = 0xFFFFFFFF, 0
    while True:
        k = i * 3432918353 & m
        k = (k << 15 | k >> 17) * 461845907 & m
        h = (seed ^ k) & m
        h = ((h << 13 | h >> 19) & m) * 5 + 3864292196 & m
        h ^= 0xA8F3B65A
        h = (h ^ h >> 16) * 2246822507 & m
        h = (h ^ h >> 13) * 3266489909 & m
        h ^= h >> 16
        yield ((h + 2 ** 31) % 2 ** 32) / 4294967295  # as a signed int, less the lowest one
        i += 1


# What a gene may ask for that is drawn here as the game does; a mod's own code is not.
NODES = {"PawnRenderNode", "PawnRenderNode_AttachmentHead", "PawnRenderNode_Fur"}
WORKERS = {"PawnRenderNodeWorker", "PawnRenderNodeWorker_FlipWhenCrawling", "PawnRenderNodeWorker_AttachmentBody", "PawnRenderNodeWorker_Body",
           "PawnRenderNodeWorker_Head", "PawnRenderNodeWorker_Fur", "PawnRenderNodeWorker_Eye"}


def draw(c, defs, art, pawn_id=""):
    lk, missing, notes = c["look"], [], []
    index = art.index["defs"]

    def d(kind, name):
        """The installed def of this name from the mod the save's own came from; None: that mod is gone."""
        t = defs.get(f"{kind}/{name}") or {}
        if t.get("how") != "installed":
            return None
        have = [x for x in index.get(f"{kind}/{name}", []) if x["mod"] == t["mod"]]
        v = c["lastSeen"]["version"][:3]
        return next((x for x in have if x["version"] == v), have[-1] if have else None)

    def gone(what, name):
        t = defs.get(f"{what[1]}/{name}") or {}
        missing.append({"what": what[0], "def": name, "why": t.get("how", "?"), "maybe": t.get("maybe", [])})

    modern = c["lastSeen"]["version"] >= "1.4"  # Biotech's sizes of children, the parts of genes
    pieces, art.version = [], c["lastSeen"]["version"][:3]

    def put(layer, img, size, at=(0.0, 0.0), angle=0.0):
        """size in cells (wide, high), at: its middle from the pawn's (right, up)."""
        pieces.append((layer, len(pieces), img, size, at, angle))

    def named(key):
        """The def of this name where no save names it (a race, a fur, a stage of life): the save's version, else the nearest after."""
        have = index.get(key, [])
        v = c["lastSeen"]["version"][:3]
        return next((x for x in have if x["version"] == v), None) or next((x for x in have if (x["version"] or "9") >= v), have[-1] if have else None)

    # A ghoul, a creepjoiner of a set form: known by the heads only they have; a body, a skin and a hair colour of their own.
    form = next((x[0] for k, x in index.items() if k.startswith(("MutantDef/", "CreepJoinerFormKindDef/")) and lk.get("headType") in x[0].get("heads", [])), {})

    # Skin: an override, what a race's mod wrote, a skin gene, else the old saves' melanin (none written = 0).
    skin, wrote = colour(lk.get("skinColorOverride")), (lk.get("alien") or {}).get("colours", {})
    skin = skin or colour((wrote.get("skinBase") or [None])[0]) or colour((wrote.get("skin") or [None])[0])
    skin = colour(form.get("skinOverride")) or skin
    active = [g for g in lk.get("genes", []) if g not in set(lk.get("genesOff", [])) | set(form.get("disables", []))]
    base = None
    for g in active if not skin else []:
        x = (d("GeneDef", g) or {})
        skin = skin or colour(x.get("skinOverride"))
        base = colour(x.get("skinBase")) or base
    skin = skin or base
    if not skin and c["lastSeen"]["version"] < "1.4":
        steps = sorted((float(x[0]["minMelanin"]), colour(x[0]["skinBase"])) for k, x in index.items()
                       if k.startswith("GeneDef/") and "minMelanin" in x[0] and "skinBase" in x[0])
        skin = [rgb for m, rgb in steps if m <= float(lk.get("melanin") or 0)][-1]
    if not lk.get("bodyType"):
        return None, missing, ["an animal among the colonists, not drawn"]
    if not skin:
        skin = [0.95, 0.85, 0.7]
        notes.append("skin colour not found, a plain one drawn")
    body = d("BodyTypeDef", lk.get("bodyType"))
    if not body:
        gone(("body", "BodyTypeDef"), lk.get("bodyType"))
        return None, missing, notes

    # His race, its mod, and his stage of life.
    human = c["race"] in ("Human", "CreepJoiner")  # Anomaly's, a human in all he is drawn by
    rules = named("RaceDef/" + c["race"]) if not human else None
    pid = rules["mod"] if rules else None
    if not human and not rules:
        notes.append(f"race {c['race']}: its mod is gone, drawn as a human")
    years = float(c.get("bioTicks") or 0) / 3600000
    ages = [a for a in (rules or named("RaceDef/Human") or {}).get("ages") or [] if isinstance(a, dict) and a.get("def")]
    stage = max((a for a in ages if float(a.get("minAge") or 0) <= years), key=lambda a: float(a.get("minAge") or 0), default={}).get("def")
    life = (named(f"LifeStageDef/{stage}") if stage and modern else None) or {}
    parts = (named(f"BodyDef/{rules['body']}") or {}).get("parts") if rules and rules.get("body") else None
    race = Race(rules, c, stage, parts) if rules else None

    def has(path):  # as the race's mod is at this version: an older picture of it would be drawn over the new ones
        own = art.mod(pid) if pid else {}
        return any(own.get(path.lower() + way, (0,))[0] or path.lower() + way in art.game for way in ("_south", "_north", "_east", ""))
    wide, small = float(life.get("bodyWidth") or 1.5), float(life.get("headSize") or 1)
    bw, bh = race.size(False) if race else (1, 1)
    hw, hh = race.size(True) if race else (1, 1)
    on_body = (wide * bw, wide * bh)
    head = d("HeadTypeDef", lk["headType"]) if lk.get("headType") else None
    hair_w, hair_h = vec((head or {}).get("hairSize"), (1.5, 1.5))
    on_head = (hair_w * small * hw, hair_h * small * hh)
    up = float(re.findall(r"-?[\d.]+", body.get("headOffset", "(0, 0.34)"))[1]) * float(life.get("bodySize") or 1) ** 0.5
    at_head = (0.0, up)
    if race:
        dx, dy = race.head_offset()
        at_head = (dx, up + dy)

    def second(channel):
        return (colour((wrote.get(channel) or [None, None])[1]) or [0, 0, 0]) if race else None

    path = race.body(has) if race else None
    if race and not path and race.graphics.get("body"):
        notes.append(f"race {c['race']}: its body's picture not found, a human's drawn")
    body_tex = art.get(path or body["bodyTex"], pid if path else body["mod"])
    if race and path:
        mask = race.mask("body", has)
        put(0, tint(body_tex, skin, art.get(mask, pid) if mask else art.get(path + "_southm", pid), second("skin")), on_body)
    else:
        if lk["bodyType"] in (form.get("furTex") or {}):
            body_tex = art.get(form["furTex"][lk["bodyType"]], form["mod"])
        put(0, tint(body_tex, skin), on_body)

    worn = []
    for a in lk.get("apparel", []):
        x = d("ThingDef", a["def"])
        if not x:
            gone(("garment", "ThingDef"), a["def"])
            continue
        rgb = colour(a["color"])
        if not rgb and a["stuff"]:
            s = d("ThingDef", a["stuff"])
            if not s:
                notes.append(f"{a['def']}: colour of {a['stuff']} unknown, drawn undyed")
            rgb = colour((s or {}).get("stuffColor")) or [0.8, 0.8, 0.8]
        worn.append((max((ORDER.get(y, 2) for y in x.get("layers", [])), default=0), a, x, rgb or colour(x.get("gcolor")) or [1, 1, 1]))
    worn.sort(key=lambda w: w[0])
    hides = set()
    for _, _, x, _ in worn:
        cover = set(x.get("covers", []))
        hides |= set(x["hides"]) if "hides" in x else ({"Hair"} if cover & {"UpperHead", "FullHead"} else set()) | ({"Beard", "Eyes"} if "FullHead" in cover else set())

    def wear(a, x, rgb, top, layer):
        style = (a.get("more") or {}).get("styleDef")  # an ideology's own make of the garment
        if style:
            s = d("ThingStyleDef", style)
            if not s:
                notes.append(f"{a['def']}: its style {style} not found, drawn plain")
            elif s.get("worn"):
                x = {**x, "worn": s["worn"], "mod": s["mod"], "wornAny": None}
        if x.get("wornAny"):  # Apparel.WornGraphicPath: the garment's number picks one
            if a.get("id") is None:
                notes.append(f"{a['def']}: which of its {len(x['wornAny'])} pictures is not known, the first drawn")
            x = {**x, "worn": x["wornAny"][(a.get("id") or 0) % len(x["wornAny"])]}
        if "worn" not in x:
            return  # the game draws nothing on the pawn for it (a shield belt, trousers)
        paths = [x["worn"]] if top else [f"{x['worn']}_{lk['bodyType']}"]
        clothes = race.graphics.get("apparel") if race else None
        if isinstance(clothes, dict) and not top and isinstance(clothes.get("bodyTypeFallback"), str):
            paths.append(f"{x['worn']}_{clothes['bodyTypeFallback']}")
        # Garments the game draws whatever the body: a pack, or one of Vanilla Expanded's warcaskets.
        paths += [x["worn"]] if x["worn"].startswith("Things/Pawn/Warcasketlike/") else []
        path, tex = next(((p, t) for p in paths for t in [art.get(p, x["mod"])] if t is not None), (None, None))
        if tex is None and "Belt" in x.get("layers", []):
            return  # worn as a pack, on the back: the body hides it from the front
        if tex is None:
            missing.append({"what": "garment", "def": a["def"], "why": "no texture", "maybe": []})
            return
        mask = art.get(path + "_southm", x["mod"]) if x.get("wornMask", "").lower() == "true" else None
        put(layer, tint(tex, rgb, mask), on_head if top else on_body, at_head if top else (0, 0))

    for n, (rank, a, x, rgb) in enumerate(worn):
        wear(a, x, rgb, rank >= 4, (70 if rank >= 4 else 20) + n * 0.5)

    path, where = (race.head(has, head), pid) if race and (race.graphics.get("head") or lk.get("headGraphicPath")) else (None, None)
    if path and art.get(path, where) is None:
        path = None
    if not path:
        path = head["headTex"] if head and "headTex" in head else lk.get("headGraphicPath")
        where = head and head["mod"]
        if race and race.graphics.get("head") and path and art.get(path, where) is not None:
            notes.append("the head's own picture not found in its race, its plain one drawn")
    head_tex = art.get(path, where) if path else None
    if head_tex is None:
        if lk.get("headType"):
            gone(("head", "HeadTypeDef"), lk["headType"])
        g = "Female" if c["gender"] == "Female" else "Male"
        path, where = f"Things/Pawn/Humanlike/Heads/{g}/{g}_{lk.get('crownType') or 'Average'}_Normal", None
        head_tex = art.get(path)
        notes.append("the head's own picture not found, a plain one drawn")
    mask = race.mask("head", has) if race else None
    put(50, tint(head_tex, skin, *((art.get(mask, pid) if mask else art.get(path + "_southm", where), second("skin")) if race else ())),
        (1.5 * small * hw, 1.5 * small * hh), at_head)

    hair_rgb = colour(form.get("hairOverride")) or colour(lk.get("hairColor"))
    for key, kind, what, flag, layer in (("beardDef", "BeardDef", "beard", "Beard", 60), ("hairDef", "HairDef", "hair", "Hair", 62)):
        name, hidden = lk.get(key), flag in hides
        if not name or name in ("NoBeard", "Bald") or race and not race.styled(kind):
            continue
        x = d(kind, name)
        if x and "noGraphic" in x:
            continue
        tex = art.get(x["tex"], x["mod"]) if x and "tex" in x else None
        if tex is None:
            gone((what, kind), name) if not x else missing.append({"what": what, "def": name, "why": "no texture", "maybe": []})
            missing[-1]["hidden"] = hidden
        elif not hidden:
            if not hair_rgb:
                notes.append("the save gives no hair colour, drawn white")
            size, at = on_head, at_head
            if what == "beard":
                bx, by = vec((head or {}).get("beardSize"), (1.5, 1.5))
                size = (bx * small * hw, by * small * hh)
                for o in ((head or {}).get("beardOffset"), x.get("narrowOffset") if (head or {}).get("narrow") else None):
                    o = [float(v) for v in re.findall(r"-?\d*\.?\d+", o or "")]
                    at = (at[0] + o[0], at[1] + o[2]) if len(o) == 3 else at
            put(layer, tint(tex, hair_rgb or [1, 1, 1], art.get(x["tex"] + "_southm", x["mod"]) if race else None, second("hair")), size, at)

    # Tattoos: the skin's colour, four fifths there, only where there is skin; some genes hide them.
    genes = [(g, d("GeneDef", g)) for g in active]
    seen = all(yes((x or {}).get("tattoosVisible"), True) and not any(yes(y.get("tattoosVisible"), True) is False for y in index.get(f"GeneDef/{g}", [])) for g, x in genes)
    for key, what, layer, size, at, over in (("bodyTattoo", "body tattoo", 2, on_body, (0, 0), body_tex), ("faceTattoo", "face tattoo", 52, on_head, at_head, head_tex)):
        name = lk.get(key)
        if not name or name.startswith("NoTattoo") or not seen or race and not race.styled("TattooDef"):
            continue
        x = d("TattooDef", name)
        tex = art.get(x["tex"], x["mod"]) if x and "tex" in x else None
        if tex is None:
            if not x or "noGraphic" not in x:
                notes.append(f"{what} {name} not drawn")
            continue
        rgb = colour((wrote.get("tattoo") or [None])[0]) if race else None
        put(layer, tint(tex, rgb or skin, alpha=0.8, over=over), size, at)

    # What genes add: ears, horns, tails, eyes, a fur.
    scale = sum(vec(body.get("scale"), (1, 1))) / 2
    furred = False
    for g, x in genes:
        have = [y for y in index.get(f"GeneDef/{g}", []) if x and y["mod"] == x["mod"] and y.get("parts")]
        x = x if x and x.get("parts") else next((y for y in have if (y["version"] or "9") >= c["lastSeen"]["version"][:3]), have[-1] if have else None)
        for part in (x or {}).get("parts") or []:
            what = f"gene part {g}"
            node, eye = part.get("nodeClass", ""), part.get("Class", "").endswith("Properties_Eye")
            south = {**(part.get("drawData") or {}).get("defaultData", {}), **(part.get("drawData") or {}).get("dataSouth", {})}
            layer = float(south.get("layer") or part.get("baseLayer") or 0)
            if "South" not in part.get("visibleFacing", ["South"]) or (part.get("skipFlag") or ("Eyes" if eye else None)) in hides:
                continue
            if part.get("workerClass", "PawnRenderNodeWorker") not in WORKERS or part.get("nodeClass", "PawnRenderNode") not in NODES:
                if "OnlyDrafted" not in part.get("workerClass", ""):  # last seen standing at ease
                    notes.append(f"{what}: drawn by its mod's own code, left out")
                continue
            rgb = {"Hair": hair_rgb, "Skin": skin}.get(part.get("colorType")) or colour(part.get("color")) or [1, 1, 1]
            rgb = [v * float(part.get("colorRGBPostFactor") or 1) for v in rgb]
            if node == "PawnRenderNode_Fur":
                furred = True
                name = lk.get("more", {}).get("furDef")
                f = named(f"FurDef/{name}") if name else None
                path = (f or {}).get("furTex", {}).get(lk["bodyType"])
                tex = art.get(path, f["mod"]) if path else None
                if tex is None:
                    notes.append(f"fur {name} not drawn")
                    continue
                own = any(yes(y.get("furIsSkin"), False) for y in index.get(f"GeneDef/{g}", []))  # Vanilla Expanded Framework
                put(layer, tint(tex, skin if own else hair_rgb or [1, 1, 1], over=None), on_body)
                continue
            by_body, female = part.get("bodyTypeGraphicPaths") or {}, c["gender"] == "Female"
            many = (female and part.get("texPathsFemale")) or (not (female and part.get("texPathFemale")) and part.get("texPaths")) or []
            path = by_body.get(lk["bodyType"]) or (many[0] if many else None) or (female and part.get("texPathFemale")) or part.get("texPath")
            tex = art.get(path, x["mod"]) if path else None
            if tex is None:
                notes.append(f"{what}: its picture is not found")
                continue
            if len(many) > 1 and not by_body.get(lk["bodyType"]):
                notes.append(f"{what}: the save does not say which of {len(many)} pictures, the first drawn")
            at_part = [float(v) for v in re.findall(r"-?\d*\.?\d+", south.get("offset") or "")] or [0, 0, 0]
            ox, oy = at_part[0], at_part[-1]
            zoom = float((part.get("drawData") or {}).get("scale") or 1) * (float((part.get("drawData") or {}).get("childScale") or 1) if lk["bodyType"] == "Child" else 1)
            if yes((part.get("drawData") or {}).get("scaleOffsetByBodySize"), False):
                ox, oy = ox * scale, oy * scale
            if part.get("workerClass") == "PawnRenderNodeWorker_AttachmentBody":
                zoom *= scale
            if eye:
                zoom *= float(life.get("eyeSize") or 1)
                eyes = [y for y in body.get("anchors", []) if y.get("tag") == part.get("anchorTag") and y.get("rotation") == "South"]
                e = [float(v) for v in re.findall(r"-?\d*\.?\d+", eyes[0].get("offset") or "")] if eyes else [0, 0, 0]
                ox, oy = ox + e[0], oy + e[-1]
            size = vec(part.get("overrideMeshSize"), None) if node != "PawnRenderNode_AttachmentHead" and not eye else on_head
            size = size or on_body
            sx, sy = vec(part.get("drawSize"), (1, 1))
            img = tint(tex, rgb)
            if yes(south.get("flip"), False) != yes(part.get("flipGraphic"), False):
                img = img.transpose(Image.FLIP_LEFT_RIGHT)
            on = at_head if part.get("parentTagDef") in ("Head", "ApparelHead") else (0, 0)
            put(layer, img, (size[0] * sx * zoom, size[1] * sy * zoom), (on[0] + ox, on[1] + oy), float(south.get("rotationOffset") or 0))
    if lk.get("more", {}).get("furDef") and not furred:
        notes.append(f"fur {lk['more']['furDef']} not drawn")

    if race:
        for a, doubt in race.addons(has, [x for _, _, x, _ in worn]):
            if doubt:
                notes.append(doubt)
            if a:
                k, two = a["post"], [colour(v) or [0, 0, 0] for v in a["colours"]]
                w, h = (hw, hh) if a["head"] else (bw, bh)
                base = (1.5 * small if a["head"] else wide) if a["scaled"] else 1.5
                w, h = (w * base, h * base) if a["scaled"] else (base, base)
                ox, oy = at_head if a["head"] else (0, 0)
                put(a["layer"], tint(art.get(a["path"], pid), [v * k for v in two[0]], art.get(a["path"] + "_southm", pid), [v * k for v in two[1]]),
                    (w * a["size"][0], h * a["size"][1]), (ox + a["offset"][0], oy + a["offset"][1]), a["angle"])
        if parts is None and race.lost_unknown:
            notes.append("body part lost: which is not known, all of its race's drawn")
    if lk["bodyType"] == "Baby" and modern and c["lastSeen"].get("alive", True):
        roll = dice(int(re.search(r"\d+$", pawn_id)[0]) if re.search(r"\d+$", pawn_id) else 0)
        light = 0.6 + next(roll) * 0.29
        put(10, tint(art.get("Things/Pawn/Humanlike/Apparel/SwaddledBaby/Swaddled_Child"), [light - 0.1 + next(roll) * 0.2 for _ in range(3)]), on_body)

    canvas = Image.new("RGBA", (SPAN * CELL, SPAN * CELL))
    for _, _, img, (w, h), (x, y), angle in sorted(pieces, key=lambda q: q[:2]):
        w, h = max(1, round(w * CELL)), max(1, round(h * CELL))
        img = img.resize((w, h), Image.LANCZOS)
        if angle:
            img = img.rotate(-angle, Image.BICUBIC, expand=True)
        left, top = round(SPAN * CELL / 2 + x * CELL - img.width / 2), round(SPAN * CELL / 2 - (y - 0.12) * CELL - img.height / 2)
        sheet = Image.new("RGBA", canvas.size)
        sheet.paste(img, (left, top))
        canvas.alpha_composite(sheet)
    box = canvas.getbbox() or (0, 0, 1, 1)
    half = max([CELL] + [abs(v - SPAN * CELL // 2) for v in box])  # a big race is shown whole, smaller
    canvas = canvas.crop([SPAN * CELL // 2 - half] * 2 + [SPAN * CELL // 2 + half] * 2).resize((2 * CELL, 2 * CELL), Image.LANCZOS)

    weapon = None
    for w in lk.get("weapon", [])[:1]:
        x = d("ThingDef", w["def"])
        tex = art.get(x["tex"], x["mod"]) if x and "tex" in x else None
        if tex is None and x and "tex" in x and x.get("gclass") in ("Graphic_StackCount", "Graphic_Random"):
            tex = art.first(x["tex"], x["mod"], w.get("id") if x["gclass"] == "Graphic_Random" else 0)
        if tex is None:
            gone(("weapon", "ThingDef"), w["def"]) if not x else missing.append({"what": "weapon", "def": w["def"], "why": "no texture", "maybe": []})
        else:
            s = w["stuff"] and d("ThingDef", w["stuff"])
            weapon = tint(tex, colour(w.get("color")) or colour((s or {}).get("stuffColor")) or colour(x.get("gcolor")) or [1, 1, 1])
            weapon.thumbnail((128, 128))
    shades = {a["def"]: "#" + "".join(f"{min(255, round(v * 255)):02x}" for v in rgb) for _, a, _, rgb in worn}
    return (canvas, weapon, shades), missing, notes


def main(mods_json, run_json, dest):
    run = json.load(open(run_json))
    art = Art(json.load(open(mods_json)))
    os.makedirs(dest, exist_ok=True)
    report, whole = {}, 0
    for pid, c in run["colonists"].items():
        img, missing, notes = draw(c, run["defs"], art, pid)
        if img:
            img[0].save(os.path.join(dest, pid + ".png"))
            if img[1]:
                img[1].save(os.path.join(dest, pid + "-weapon.png"))
        report[pid] = {"drawn": bool(img), "weapon": bool(img and img[1]), "colours": img[2] if img else {}, "missing": missing, "notes": notes}
        whole += bool(img) and not notes and not [m for m in missing if not m.get("hidden")]
    json.dump(report, open(os.path.join(dest, "drawn.json"), "w"), ensure_ascii=False, indent=1)
    print(f"{run['run']}: {len(report)} colonists, {whole} drawn whole")


if __name__ == "__main__":
    main(*sys.argv[1:4])
