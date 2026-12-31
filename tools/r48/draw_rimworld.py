#!/usr/bin/env python3
"""rimworld-runs r7: draw each colonist as last seen, the way RimWorld draws him, from lastseen.py's file.

    ~/.cache/rimworld-assetgen/tools-venv/bin/python tools/r48/draw_rimworld.py <mods.json> <run>.json <out dir>

One <pawn id>.png a colonist (facing south, 2 x 2 cells) with <pawn id>-weapon.png, and drawn.json: per
colonist, the colour each piece was drawn in, what is NOT in his picture and why. Nothing is replaced by a near one: a hair or garment
whose mod is gone is left out and named. The art is Ludeon's and the modders': <out dir> stays private.
As in the game (Assembly-CSharp, 1.7): body, garments, head, hair and hat each on a 1.5-cell square, the
head raised by the body type's headOffset, a hat on UpperHead hiding the hair, on FullHead the beard too.
Not drawn yet, and said so: what genes and body parts add (horns, tails, fur, bionics), tattoos,
the sizes of children.
"""
import io, json, os, re, sys, zipfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../../RimWorld_AssetGen/tools"))
import extract_vanilla as vanilla  # noqa: E402  (reads the game's zstd archives and .dds.split)

CELL = 192
ORDER = {"OnSkin": 0, "Middle": 1, "Shell": 2, "Belt": 3, "Overhead": 4, "EyeCover": 5}


def colour(s):
    """« RGBA(0.2, ...) », « (162,157,152) » -> 0..1 floats; as the game: over 1 anywhere, it is in bytes."""
    v = [float(x) for x in re.findall(r"-?\d*\.?\d+", s or "")][:3]
    if len(v) < 3:
        return None
    return [x / 255 for x in v] if max(v) > 1 else v


class Art:
    def __init__(self, index):
        self.index, self.zips, self.game, self.mods, self.cache = index, [], {}, {}, {}
        for a in vanilla.archives():
            z = zipfile.ZipFile(a)
            self.zips.append(z)
            for i in z.infolist():
                if vanilla.TEXTURE.search(i.filename):
                    self.game.setdefault(vanilla.TEXTURE.sub("", i.filename.split("Textures/", 1)[-1]).lower(), (z, i))

    def mod(self, pid):
        if pid not in self.mods:
            m = self.index["mods"][pid]
            self.mods[pid] = {re.sub(r"\.\w+$", "", re.split(r"(?i)(?:^|/)textures/", t, maxsplit=1)[-1]).lower(): os.path.join(m["folder"], t)
                              for t in m["textures"]}
        return self.mods[pid]

    def get(self, path, pid=None):
        """The texture at a def's path, facing south: from the def's mod, else the game's; None: not on this machine."""
        for name in (path + "_south", path):
            key = (name.lower(), pid)
            if key not in self.cache:
                img = None
                own = self.mod(pid).get(key[0]) if pid in self.index["mods"] else None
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


def tint(tex, rgb, mask=None):
    """The game's shaders: Cutout multiplies by the colour, CutoutComplex only where the mask is red."""
    out = tex.copy()
    k = np.ones_like(tex[..., :3]) * np.array(rgb, dtype=np.float32)
    if mask is not None:
        m = np.asarray(Image.fromarray((mask[..., :3] * 255).astype("uint8")).resize(tex.shape[1::-1])).astype(np.float32)[..., :1] / 255
        k = k * m + (1 - m)
    out[..., :3] *= k
    return Image.fromarray((out * 255).clip(0, 255).astype("uint8"), "RGBA")


def draw(c, defs, art):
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

    canvas = Image.new("RGBA", (2 * CELL, 2 * CELL))

    def put(img, up=0.0, size=1.5):
        px = round(size * CELL)
        img = img.resize((px, px), Image.LANCZOS)
        canvas.alpha_composite(img, (CELL - px // 2, max(0, CELL - px // 2 - round((up - 0.12) * CELL))))

    # Skin: an override, a skin gene, else the old saves' melanin (none written = 0).
    skin = colour(lk.get("skinColorOverride"))
    base, off = None, set(lk.get("genesOff", []))
    for g in [g for g in lk.get("genes", []) if g not in off] if not skin else []:
        x = (d("GeneDef", g) or {})
        skin = skin or colour(x.get("skinOverride"))
        base = colour(x.get("skinBase")) or base
    skin = skin or base
    if not skin and c["lastSeen"]["version"] < "1.4":
        steps = sorted((float(x[0]["minMelanin"]), colour(x[0]["skinBase"])) for k, x in index.items()
                       if k.startswith("GeneDef/") and "minMelanin" in x[0] and "skinBase" in x[0])
        skin = [rgb for m, rgb in steps if m <= float(lk.get("melanin") or 0)][-1]
    if not skin:
        skin = [0.95, 0.85, 0.7]
        notes.append("skin colour not found, a plain one drawn")
    body = d("BodyTypeDef", lk.get("bodyType"))
    if not body:
        gone(("body", "BodyTypeDef"), lk.get("bodyType"))
        return None, missing, notes
    put(tint(art.get(body["bodyTex"], body["mod"]), skin))
    up = float(re.findall(r"-?[\d.]+", body.get("headOffset", "(0, 0.34)"))[1])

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
    covers = {g for w in worn for g in w[2].get("covers", [])}

    def wear(a, x, rgb, top):
        if "worn" not in x:
            return  # the game draws nothing on the pawn for it (a shield belt)
        path = x["worn"] if top else f"{x['worn']}_{lk['bodyType']}"
        tex = art.get(path, x["mod"])
        if tex is None and "Belt" in x.get("layers", []):
            return  # worn as a pack, on the back: the body hides it from the front
        if tex is None:
            missing.append({"what": "garment", "def": a["def"], "why": "no texture", "maybe": []})
            return
        mask = art.get(path + "_southm", x["mod"]) if x.get("wornMask", "").lower() == "true" else None
        put(tint(tex, rgb, mask), up if top else 0)

    for rank, a, x, rgb in worn:
        if rank < 4:
            wear(a, x, rgb, False)
    head = d("HeadTypeDef", lk["headType"]) if lk.get("headType") else None
    path = head["headTex"] if head and "headTex" in head else lk.get("headGraphicPath")
    tex = art.get(path, head and head["mod"]) if path else None
    if tex is None:
        if lk.get("headType"):
            gone(("head", "HeadTypeDef"), lk["headType"])
        g = "Female" if c["gender"] == "Female" else "Male"
        tex = art.get(f"Things/Pawn/Humanlike/Heads/{g}/{g}_{lk.get('crownType') or 'Average'}_Normal")
        notes.append("the head's own picture not found, a plain one drawn")
    put(tint(tex, skin), up)
    hair_rgb = colour(lk.get("hairColor"))
    for key, kind, what, hidden in (("beardDef", "BeardDef", "beard", "FullHead" in covers),
                                    ("hairDef", "HairDef", "hair", bool({"UpperHead", "FullHead"} & covers))):
        name = lk.get(key)
        if not name or name in ("NoBeard", "Bald"):
            continue
        x = d(kind, name)
        tex = art.get(x["tex"], x["mod"]) if x and "tex" in x else None
        if x and "noGraphic" in x:
            continue
        if tex is None:
            gone((what, kind), name) if not x else missing.append({"what": what, "def": name, "why": "no texture", "maybe": []})
            missing[-1]["hidden"] = hidden
        elif not hidden:
            if not hair_rgb:
                notes.append("the save gives no hair colour, drawn white")
            put(tint(tex, hair_rgb or [1, 1, 1]), up)
    for rank, a, x, rgb in worn:
        if rank >= 4:
            wear(a, x, rgb, True)
    for key, what in (("faceTattoo", "face tattoo"), ("bodyTattoo", "body tattoo")):
        if lk.get(key) and not lk[key].startswith("NoTattoo"):
            notes.append(f"{what} {lk[key]} not drawn")
    if lk["bodyType"] in ("Baby", "Child"):
        notes.append("a child, drawn at a grown pawn's size")
    if lk.get("more", {}).get("furDef"):
        notes.append(f"fur {lk['more']['furDef']} not drawn")
    if c["race"] != "Human":
        notes.append(f"race {c['race']}: drawn as a human")

    weapon = None
    for w in lk.get("weapon", [])[:1]:
        x = d("ThingDef", w["def"])
        tex = art.get(x["tex"], x["mod"]) if x and "tex" in x else None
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
        img, missing, notes = draw(c, run["defs"], art)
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
