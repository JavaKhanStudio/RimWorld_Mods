"""rimworld-runs r9: how the mod Humanoid Alien Races draws a race facing south, from the race's own settings.

draw_rimworld.py's helper. The rules are the mod's (AlienRace.dll 1.3, 1.4 and 1.6, DrawAddons and
GraphicPaths): a race has its folder of bodies and heads, its sizes, and « body addons » (ears, tails, horns,
for some the whole visible body), each with an offset per body type, a layer, a colour channel. Which picture
of an addon a pawn has, and its colours, are the save's (look.alien, index_saves.py).
"""
import re

# Its offsets by name, facing south; a race may add its own.
OFFSETS = {"Center": (0, 0), "Tail": (0.42, -0.22), "Head": (0, 0.5)}
# Its layers are heights of RimWorld 1.4; ours are the layers of 1.5 and later (PawnRenderTreeDefs.xml).
HEIGHTS = ((-0.6, -99), (0, -1), (0.0087, 0), (0.0101, 2), (0.0203, 30), (0.0232, 50), (0.0246, 52), (0.0289, 62), (0.0304, 85), (0.0333, 90), (2, 199))


def vec(s, default=(0.0, 0.0)):
    """« (0.4, 0.2) », or one number for both."""
    v = [float(x) for x in re.findall(r"-?\d*\.?\d+", s or "")] if isinstance(s, str) else []
    return tuple(v[:2]) if len(v) > 1 else (v[0], v[0]) if v else default


def yes(v, default):
    return default if v is None else str(v).lower() == "true"


def layer(height):
    for (h0, l0), (h1, l1) in zip(HEIGHTS, HEIGHTS[1:]):
        if height <= h1:
            return l0 + (l1 - l0) * max(0, height - h0) / (h1 - h0)
    return HEIGHTS[-1][1]


class Race:
    def __init__(self, rules, colonist, stage, parts=None):
        self.c, self.lk, self.stage = colonist, colonist["look"], stage
        g = rules.get("graphics") or {}
        if isinstance(g, list):  # 1.3 and before: one entry a stage of life; the one with none is for all
            g = next((x for x in g if isinstance(x, dict) and "lifeStageDefs" not in x), {})
        self.graphics, self.drawn = g if isinstance(g, dict) else {}, rules.get("drawn") or {}
        self.styles = {s["key"]: s.get("value") or {} for s in rules.get("styles") or [] if isinstance(s, dict) and "key" in s}
        self.age = next((a for a in rules.get("ages") or [] if a.get("def") == stage), {})
        self.save = self.lk.get("alien") or {}
        gone = [int(h["part"]) for h in self.lk.get("body", []) if h["def"] == "MissingBodyPart" and str(h["part"]).isdigit()]
        self.parts, self.lost_unknown = parts, bool(gone) and bool(self.drawn.get("bodyAddons"))
        self.left = [p for i, p in enumerate(parts or []) if i not in gone]
        self.female = colonist["gender"] == "Female"

    def styled(self, kind):
        return yes((self.styles.get(kind) or {}).get("hasStyle"), True)

    def size(self, head):
        """The race's own scale of the body, or of the head and all it wears."""
        def one(keys):
            for where in (self.age, self.drawn):
                for k in keys:
                    v = vec(where.get(k))
                    if v != (0, 0):
                        return v
        body = one(["customFemaleDrawSize"] * self.female + ["customDrawSize"]) or (1, 1)
        return (one(["customFemaleHeadDrawSize"] * self.female + ["customHeadDrawSize"]) or body) if head else body

    def head_offset(self):
        def pick(k):
            return self.age.get(k) if self.age.get(k) not in (None, "") else self.drawn.get(k)
        up = vec(pick("headFemaleOffset") if self.female and pick("headFemaleOffset") else pick("headOffset"))[1]
        way = vec((pick("headOffsetDirectional") or {}).get("south")) if isinstance(pick("headOffsetDirectional"), dict) else (0, 0)
        own = self.offset(pick("headFemaleOffsetSpecific") if self.female and pick("headFemaleOffsetSpecific") else pick("headOffsetSpecific"))
        return way[0] + own[0], up + way[1] + own[1]

    def offset(self, o):
        """An offset facing south for this body and head: (x, up, height)."""
        s = (o or {}).get("south") if isinstance(o, dict) else None
        if not isinstance(s, dict):
            return (*vec(s), 0.0)
        x, y = vec(s.get("offset"))
        for table, name in (("bodyTypes", self.lk.get("bodyType")), ("headTypes", self.lk.get("headType")), ("crownTypes", self.save.get("crownType"))):
            t = s.get(table)
            dx, dy = vec(t.get(name)) if isinstance(t, dict) else (0, 0)
            x, y = x + dx, y + dy
        return x, y, float(s.get("layerOffset") or 0)

    def colours(self, channel):
        two = (self.save.get("colours") or {}).get(channel)
        return two or ["(1, 1, 1)", "(1, 1, 1)"]

    def applies(self, table, name):
        c, lk = self.c, self.lk
        return {"hediffGraphics": lambda: any(h["def"] == name for h in lk.get("body", [])),
                "raceGraphics": lambda: c["race"] == name,
                "genderGraphics": lambda: (c["gender"] or "None") == name,
                "bodytypeGraphics": lambda: lk.get("bodyType") == name,
                "headtypeGraphics": lambda: lk.get("headType") == name,
                "backstoryGraphics": lambda: name in (c.get("childhood"), c.get("adulthood")),
                "traitGraphics": lambda: any(t[0] == name for t in c.get("traits") or []),
                "ageGraphics": lambda: self.stage == name,
                "geneGraphics": lambda: name in lk.get("genes", []) and name not in lk.get("genesOff", [])}[table]()

    def best(self, g, has):
        """The paths of a graphic for this pawn: its first table that fits is followed down, the deepest with a picture wins."""
        def paths(x):
            if isinstance(x, str):
                return [x] if x else []
            p = x.get("paths") if isinstance(x.get("paths"), list) and x.get("paths") else [x["path"]] if x.get("path") else []
            return p if any(has(q) for q in p) else [q for q in x.get("pathsFallback") or [] if q] or p
        out, at = paths(g), g
        while isinstance(at, dict):
            sub = next((v for table in ("hediffGraphics", "raceGraphics", "genderGraphics", "bodytypeGraphics", "headtypeGraphics", "backstoryGraphics",
                                        "traitGraphics", "ageGraphics", "geneGraphics") if isinstance(at.get(table), dict)
                        for k, v in at[table].items() if self.applies(table, k)), None)
            if sub is None:
                break
            if any(has(q) for q in paths(sub)):
                out = paths(sub)
            at = sub
        return out

    def picture(self, g, has, saved):
        """(path, how many it was picked from): variant n of « Tail » is « Tail<n> », of the first « Tail »."""
        every = []
        for p in self.best(g, has):
            n = 0
            while has(p + (str(n) if n else "")):
                every.append(p + (str(n) if n else ""))
                n += 1
        if not every:
            return None, 0
        return every[(int(saved) if saved is not None else 0) % len(every)], 1 if saved is not None else len(every)

    def body(self, has):
        g = self.graphics.get("body")
        if isinstance(g, dict) and len(g) and not str(g.get("path", "")).endswith("/"):
            return self.picture(g, has, self.save.get("bodyVariant"))[0]
        path = g if isinstance(g, str) else (g or {}).get("path")
        if not path:
            return None
        kind = {"Baby": "Child"}.get(self.lk.get("bodyType"), self.lk.get("bodyType"))
        return next((p for p in (f"{path}{self.c['gender']}_Naked_{kind}", f"{path}Naked_{kind}", path) if has(p)), None)

    def head(self, has, head):
        """head: the HeadTypeDef of the save's head, if its mod is here."""
        if self.lk.get("headGraphicPath") and has(self.lk["headGraphicPath"]):
            return self.lk["headGraphicPath"]
        g, plain = self.graphics.get("head"), (head or {}).get("headTex")
        if isinstance(g, dict) and any(k.endswith("Graphics") for k in g):
            return self.picture(g, has, self.save.get("headVariant"))[0]
        path = g if isinstance(g, str) else (g or {}).get("path")
        if not path:
            return plain if plain and has(plain) else None
        if plain:
            name = plain.split("/")[-1]
            bare = re.sub(r"^(Male|Female)_", "", name)
            for p in (f"{path}{self.c['gender']}_{bare}", f"{path}{self.c['gender']}{bare}", path + bare, path + name):
                if has(p):
                    return p
            if head.get("requiredGenes") and has(plain):
                return plain
        return path if has(path) else None

    def mask(self, part, has):
        g = self.graphics.get(part + "Masks")
        return self.picture(g, has, self.save.get(part + "MaskVariant"))[0] if g else None

    def addons(self, has, worn):
        """Each body addon to draw: dict(path, offset, layer, size, head, colours, angle), and what is not sure of it."""
        named = {o["name"]: o.get("offsets") for o in self.drawn.get("offsetDefaults") or [] if isinstance(o, dict) and "name" in o}
        for i, a in enumerate(self.drawn.get("bodyAddons") or []):
            if not isinstance(a, dict) or not self.shown(a, worn):
                continue
            variants, colours = self.save.get("variants") or [], self.save.get("partColours") or []
            path, choice = self.picture(a, has, variants[i] if i < len(variants) else None)
            name = a.get("name") or a.get("bodyPartLabel") or (a.get("path") or "?").split("/")[-1]
            if not path:
                if self.best(a, has):
                    yield None, f"body part {name}: its picture is not found"
                continue
            default = a.get("defaultOffset") or "Center"
            x0, y0 = self.offset(named[default])[:2] if default in named else OFFSETS.get(default, (0, 0))
            x, y, h = self.offset(a.get("femaleOffsets") if self.female and a.get("femaleOffsets") else a.get("offsets"))
            channel = a.get("colorChannel") or "skin"
            two = list(self.colours(channel))
            if channel == "skin" and self.lk.get("skinColorOverride"):
                two[0] = self.lk["skinColorOverride"]
            own = colours[i] if i < len(colours) else [None, None]
            yield {"path": path, "offset": (x0 + x, y0 + y), "layer": layer(0.3 + h if yes(a.get("inFrontOfBody"), False) else -0.3 - h),
                   "size": vec(a.get("drawSize"), (1, 1)), "scaled": yes(a.get("scaleWithPawnDrawsize"), False), "head": yes(a.get("alignWithHead"), False),
                   "colours": [own[0] or a.get("colorOverrideOne") or two[0], own[1] or a.get("colorOverrideTwo") or two[1]],
                   "post": float(a.get("colorPostFactor") or 1), "angle": float(a.get("angle") or 0)}, \
                f"body part {name}: the save does not say which of {choice} pictures, the first drawn" if choice > 1 else None

    def shown(self, a, worn):
        c, lk = self.c, self.lk
        genes = set(lk.get("genes", [])) - set(lk.get("genesOff", []))
        hide = set(a.get("hiddenUnderApparelFor") or []), set(a.get("hiddenUnderApparelTag") or [])
        # A body addon goes with its part: gone, it is not drawn, but for a part the race never had where it may be.
        part, label = a.get("bodyPart"), a.get("bodyPartLabel")
        if self.parts and (part or label) and not yes(a.get("drawWithoutPart"), False) \
                and not any((not part or p[0] == part) and (not label or label == p[1]) for p in self.left):
            return False
        return (yes(a.get("drawForFemale" if self.female else "drawForMale"), True) and yes(a.get("drawUndrafted"), True)
                and a.get("bodyTypeRequirement") in (None, "", lk.get("bodyType")) and (not a.get("geneRequirement") or a["geneRequirement"] in genes)
                and (not a.get("backstoryRequirement") or a["backstoryRequirement"] in (c.get("childhood"), c.get("adulthood")))
                and (not a.get("raceRequirement") or c["race"] in a["raceRequirement"]) and c["race"] not in (a.get("raceBlacklist") or [])
                and not any(not yes(x.get("frontOfFace"), False) and set(x.get("covers", [])) & hide[0] or set(x.get("tags", [])) & hide[1] for x in worn))
