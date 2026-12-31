#!/usr/bin/env python3
"""r292: the takes of our Allow Tool rework's order buttons, 64x64 PNGs into _scratch/r292/takes/ for AllowTakes.cs.
  a  UnlimitedHugs's own icons, public domain (github.com/UnlimitedHugs/RimworldAllowTool, license.txt), copied from the clone
  b  a mark for the corner of the game's own icon: the scene draws the game's icon under it, so none of Ludeon's art is copied
  c  flat white signs of ours, as the Gear tab's icons
Usage: tools/r292/icons.py   (needs the clone: git clone --depth 1 https://github.com/UnlimitedHugs/RimworldAllowTool _scratch/r292/src)"""
import shutil
from pathlib import Path
from PIL import Image, ImageDraw

S = 8
repo = Path(__file__).resolve().parents[2]
src, out = repo / "_scratch/r292/src/Mods/AllowTool/Textures", repo / "_scratch/r292/takes"
out.mkdir(parents=True, exist_ok=True)
for name, old in {"Haul": "haulUrgently", "Similar": "selectSimilar", "Finish": "finishOff", "Harvest": "harvestGrown", "Strip": "stripMine"}.items():
    shutil.copyfile(src / f"{old}.png", out / f"a_{name}.png")

def chevron(x, y, w, h, t): return ("poly", [(x, y), (x + t, y), (x + w, y + h / 2), (x + t, y + h), (x, y + h), (x + w - t, y + h / 2)])
def box(x, y, X, Y): return ("poly", [(x, y), (X, y), (X, Y), (x, Y)])
def corners(a, b, n, t):
    r = []
    for x, dx in ((a, 1), (b, -1)):
        for y, dy in ((a, 1), (b, -1)):
            r += [box(*sorted_box(x, y, x + dx * n, y + dy * t)), box(*sorted_box(x, y, x + dx * t, y + dy * n))]
    return r
def sorted_box(x, y, X, Y): return min(x, X), min(y, Y), max(x, X), max(y, Y)
def ear(cx, top, bottom, k=1.0):
    r = [box(cx - 1.6 * k, top + 8 * k, cx + 1.6 * k, bottom), ("oval", (cx - 4 * k, top, cx + 4 * k, top + 12 * k))]
    for i in range(3):
        y = top + (8 + 9 * i) * k
        for s in (-1, 1):
            r.append(("poly", [(cx + s * 1.5 * k, y + 10 * k), (cx + s * 3 * k, y + 3 * k), (cx + s * 10 * k, y - 1 * k), (cx + s * 9 * k, y + 6 * k)]))
    return r
def dagger(): return [("poly", [(32, 50), (26, 40), (26, 18), (38, 18), (38, 40)]), box(18, 13, 46, 18), box(29, 3, 35, 13)]
GRID = [box(8 + 18 * i, 8 + 18 * j, 20 + 18 * i, 20 + 18 * j) for i in range(3) for j in range(3) if (i + j) % 2 == 0]

FLAT = {
    "Haul": [box(5, 18, 29, 46), chevron(29 + 4, 14, 14, 36, 7), chevron(29 + 17, 14, 14, 36, 7)],
    "Similar": corners(4, 60, 15, 5) + [box(16, 22, 30, 42), box(34, 22, 48, 42)],
    "Finish": dagger() + [box(8, 54, 56, 59)],
    "Harvest": ear(32, 3, 61, 1.45),
    "Strip": GRID,
}
MARK = {  # on a dark disc, in the corner
    "Haul": [chevron(17, 20, 16, 24, 7), chevron(31, 20, 16, 24, 7)],
    "Finish": [("poly", [(20, 15), (32, 27), (44, 15), (49, 20), (37, 32), (49, 44), (44, 49), (32, 37), (20, 49), (15, 44), (27, 32), (15, 20)])],
    "Harvest": [("poly", [(14, 33), (20, 27), (28, 35), (44, 18), (50, 24), (28, 46)])],
    "Strip": [box(16 + 12 * i, 16 + 12 * j, 25 + 12 * i, 25 + 12 * j) for i in range(3) for j in range(3) if (i + j) % 2 == 0],
}

def draw(shapes, color, disc=False):
    im = Image.new("RGBA", (64 * S, 64 * S), color[:3] + (0,))
    pen = ImageDraw.Draw(im)
    if disc:
        pen.ellipse([2 * S, 2 * S, 62 * S, 62 * S], fill=color); pen.ellipse([6 * S, 6 * S, 58 * S, 58 * S], fill=(24, 28, 32, 255))
    for kind, at in shapes:
        if kind == "oval": pen.ellipse([v * S for v in at], fill=color)
        else: pen.polygon([(x * S, y * S) for x, y in at], fill=color)
    return im.resize((64, 64), Image.LANCZOS)

for n, s in FLAT.items(): draw(s, (255, 255, 255, 255)).save(out / f"c_{n}.png")
draw(corners(4, 60, 15, 5), (255, 255, 255, 255)).save(out / "b_Similar.png")
for n, s in MARK.items(): draw(s, (74, 214, 224, 255), True).save(out / f"b_{n}.png")
sheet = Image.new("RGB", (5 * 140, 3 * 140), "#2b3138")
for j, t in enumerate("abc"):
    for i, n in enumerate(FLAT):
        p = out / f"{t}_{n}.png"
        if p.exists():
            im = Image.open(p).convert("RGBA").resize((128, 128)); sheet.paste(im, (i * 140 + 6, j * 140 + 6), im)
sheet.save(out / "sheet.png")
