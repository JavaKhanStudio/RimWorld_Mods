#!/usr/bin/env python3
"""Harmony's logo as an SVG and as the small PNG the hall of names shows (r284).

  tools/r284/trace_logo.py HarmonyLogo.png

HarmonyLogo.png: https://github.com/pardeike/Harmony/blob/master/HarmonyLogo.png (MIT, (c) 2017 Andreas Pardeike).
Its author published no SVG (that repo's docs/logo.svg is Docfx's own mark), so docs/hall/harmony.svg is traced from it, one flat
colour a layer; the PNG is the author's own picture made smaller, never the trace.
"""
import sys
from pathlib import Path
from PIL import Image

repo = Path(__file__).resolve().parents[2]
logo = Image.open(sys.argv[1]).convert("RGBA")
W, H = logo.size
px = logo.load()


def field(value):
    """value(r, g, b, a) in 0..1 for each pixel, with an empty border so every outline closes."""
    return [[0.0] * (W + 2)] + [[0.0] + [value(*px[x, y]) for x in range(W)] + [0.0] for y in range(H)] + [[0.0] * (W + 2)]


def outlines(f):
    """Marching squares at 0.5, joined into closed lines."""
    def cut(ax, ay, bx, by):
        a, b = f[ay][ax], f[by][bx]
        t = (0.5 - a) / (b - a)
        return ax + (bx - ax) * t - 0.5, ay + (by - ay) * t - 0.5
    follow = {}
    for y in range(H + 1):
        for x in range(W + 1):
            corners = [(x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1)]
            on = [f[b][a] >= 0.5 for a, b in corners]
            leave, enter = [], []
            for i in range(4):
                j = (i + 1) % 4
                if on[i] != on[j]:
                    lo, hi = sorted((corners[i], corners[j]))
                    (leave if on[i] else enter).append(((lo, hi), cut(*lo, *hi)))
            for a, b in zip(leave, enter):
                follow[a[0]] = (b[0], a[1])
    while follow:
        start = at = next(iter(follow))
        line = []
        while at in follow:
            at, point = follow.pop(at)
            line.append(point)
        yield line


def fewer(points, off=0.22):
    """Douglas-Peucker: only the points the shape needs."""
    keep, todo = {0, len(points) - 1}, [(0, len(points) - 1)]
    while todo:
        a, b = todo.pop()
        (ax, ay), (bx, by) = points[a], points[b]
        dx, dy = bx - ax, by - ay
        length = (dx * dx + dy * dy) ** 0.5
        far, best = 0.0, None
        for i in range(a + 1, b):
            x, y = points[i]
            d = abs(dx * (y - ay) - dy * (x - ax)) / length if length > 1e-6 else ((x - ax) ** 2 + (y - ay) ** 2) ** 0.5
            if d > far:
                far, best = d, i
        if far > off:
            keep.add(best)
            todo += [(a, best), (best, b)]
    return [points[i] for i in sorted(keep)]


lit = lambda r, g, b, a: a / 255 * min(1.0, max(r, g, b) / 224)
layers = [
    ("#000000", lambda r, g, b, a: a / 255),
    ("#40c0ff", lit),
    ("#50e000", lambda r, g, b, a: min(lit(r, g, b, a), 1 - b / 255)),
    ("#ffffff", lambda r, g, b, a: a / 255 * max(0.0, (r - 80) / 175)),
]
paths = []
for colour, value in layers:
    lines = [fewer(line) for line in outlines(field(value)) if len(line) > 12]
    d = "".join("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in line) + "Z" for line in lines)
    paths.append(f'<path fill="{colour}" fill-rule="evenodd" d="{d}"/>')
(repo / "docs/hall/harmony.svg").write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">\n'
    "<!-- Harmony's logo, MIT, Copyright (c) 2017 Andreas Pardeike. Traced by tools/r284/trace_logo.py. -->\n" + "\n".join(paths) + "\n</svg>\n")

# Square, as the niche's frame is: 112 pixels, twice the 56 it is drawn at.
small = logo.resize((112, round(H * 112 / W)), Image.LANCZOS)
square = Image.new("RGBA", (112, 112), (0, 0, 0, 0))
square.paste(small, (0, (112 - small.height) // 2))
square.save(repo / "Mods/RimLib/Textures/RimLib/Hall/Harmony.png", optimize=True)
