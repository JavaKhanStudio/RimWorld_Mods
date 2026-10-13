"""Draw the three board-logo candidates for r6, in the style of RimWorld's title "O"
(UI/HeroArt/RimWorldLogo, Ludeon Studios): a silver ring round a ball-tipped star,
black outline, white-to-grey gradient. Ours are redrawn, not copied.
Usage: python draw.py <outdir>          (writes a.svg b.svg c.svg)
       python draw.py --final <file>   (writes the chosen mark, worn)
       python draw.py --assetgen <file> (rimworld-assetgen's mark, r16)"""
import math, sys, os

HEAD = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="s" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>
    </linearGradient>
  </defs>
  <rect width="64" height="64" rx="12" fill="#2a2a2a"/>
  <circle cx="32" cy="32" r="25" fill="none" stroke="#000" stroke-width="10"/>
  <circle cx="32" cy="32" r="25" fill="none" stroke="url(#s)" stroke-width="7"/>
'''

def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")

def star(cx, cy, ro, ri, n=5, rot=-90):
    pts = []
    for k in range(2 * n):
        r = ro if k % 2 == 0 else ri
        a = math.radians(rot + k * 180 / n)
        pts.append(f"{f(cx + r * math.cos(a))},{f(cy + r * math.sin(a))}")
    return "M" + " L".join(pts) + " Z"

def tips(cx, cy, ro, n=5, rot=-90):
    return [(cx + ro * math.cos(math.radians(rot + k * 360 / n)),
             cy + ro * math.sin(math.radians(rot + k * 360 / n))) for k in range(n)]

def outlined(body):
    """Each shape twice: a black outline under, the silver fill over."""
    return (body.replace("FILL", "#000").replace("SW", 'stroke="#000" stroke-width="3" stroke-linejoin="round"')
            + body.replace("FILL", "url(#s)").replace("SW", ""))

def balls(points, r):
    return "".join(f'    <circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="FILL" SW/>\n' for x, y in points)

def mark_a():
    # The game's ring and ball star, one tip turned into a hook: we hook the game.
    t = tips(32, 32, 14)
    body = f'    <path d="{star(32, 32, 14, 6.5)}" fill="FILL" SW/>\n' + balls(t[1:], 2.6)
    hook = ('    <path d="M32 18 V13.5 a3.2 3.2 0 1 1 6.4 0 v1.2" fill="none" stroke="#000" '
            'stroke-width="5.4" stroke-linecap="round"/>\n'
            '    <path d="M32 18 V13.5 a3.2 3.2 0 1 1 6.4 0 v1.2" fill="none" stroke="url(#s)" '
            'stroke-width="2.6" stroke-linecap="round"/>\n')
    return HEAD + outlined(body) + hook + "</svg>\n"

def mark_b():
    # The ring round a ball-tipped gear: RimLib, the works every mod runs on.
    n, ro, ri = 6, 13.5, 8.5
    pts = []
    for k in range(4 * n):
        r = ro if k % 4 in (1, 2) else ri
        a = math.radians(-90 + (k - 1.5) * 360 / (4 * n))
        pts.append(f"{f(32 + r * math.cos(a))},{f(32 + r * math.sin(a))}")
    gear = "M" + " L".join(pts) + " Z"
    t = tips(32, 32, 14.5, n=6)
    body = (f'    <path d="{gear}" fill="FILL" SW/>\n' + balls(t, 2.4)
            + '    <circle cx="32" cy="32" r="3.6" fill="#2a2a2a" stroke="#000" stroke-width="1.5"/>\n')
    return HEAD + outlined(body) + "</svg>\n"

def damage(seed=7, metal=None):
    """Chips and scratches over the silver, like the grunge on the game's title:
    sparse at the top, thicker toward the bottom. Clipped to the silver only."""
    import random
    rnd = random.Random(seed)
    n, ro, ri = 6, 13.5, 8.5
    clip = ('    <clipPath id="metal">\n'
            '      <path d="M32 3.5 a28.5 28.5 0 1 0 0.01 0 Z M32 10.5 a21.5 21.5 0 1 1 -0.01 0 Z"/>\n')
    pts = []
    for k in range(4 * n):
        r = ro if k % 4 in (1, 2) else ri
        a = math.radians(-90 + (k - 1.5) * 360 / (4 * n))
        pts.append(f"{f(32 + r * math.cos(a))},{f(32 + r * math.sin(a))}")
    if metal is None:
        metal = '      <path d="M' + " L".join(pts) + ' Z"/>\n' + "".join(
            f'      <circle cx="{f(x)}" cy="{f(y)}" r="2.4"/>\n' for x, y in tips(32, 32, 14.5, n=6))
    clip += metal
    clip += '    </clipPath>\n'
    out = []
    for _ in range(170):
        x, y = rnd.uniform(3, 61), 3 + 58 * rnd.random() ** 0.6
        size = rnd.uniform(0.25, 0.9) * (0.6 + 0.6 * (y / 64))
        poly = []
        for j in range(rnd.randint(3, 5)):
            a = j * 2 * math.pi / 5 + rnd.uniform(-0.4, 0.4)
            r = size * rnd.uniform(0.5, 1.3)
            poly.append(f"{f(x + r * math.cos(a))},{f(y + r * math.sin(a) * 0.7)}")
        out.append("M" + " L".join(poly) + " Z")
    chips = '    <path d="' + " ".join(out) + '" fill="#141414"/>\n'
    lines = []
    for _ in range(9):
        x, y = rnd.uniform(6, 58), rnd.uniform(14, 60)
        a, l = rnd.uniform(-0.5, 0.5), rnd.uniform(2, 6)
        lines.append(f"M{f(x)},{f(y)} L{f(x + l * math.cos(a))},{f(y + l * math.sin(a))}")
    scratches = ('    <path d="' + " ".join(lines) + '" stroke="#1c1c1c" stroke-width="0.45" '
                 'stroke-linecap="round" fill="none"/>\n')
    rust = ('    <circle cx="32" cy="32" r="30" fill="url(#grime)" opacity="0.55"/>\n')
    return clip, '  <g clip-path="url(#metal)">\n' + rust + chips + scratches + '  </g>\n'

def sparkle(cx, cy, ro, ri, ball):
    """A four-point star with ball tips: the asset generator's spark."""
    shape = star(cx, cy, ro, ri, n=4)
    return shape, [(x, y, ball) for x, y in tips(cx, cy, ro, n=4)]

def worn(svg, metal, seed=7):
    """The r6 finish: warmer silver, grime, chips and scratches on the metal only."""
    clip, wear = damage(seed, metal=metal)
    svg = svg.replace('<stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>',
                      '<stop offset="0" stop-color="#e9e6df"/><stop offset="1" stop-color="#7d7871"/>')
    grime = ('    <radialGradient id="grime" cx="0.5" cy="0.85" r="0.75">\n'
             '      <stop offset="0" stop-color="#5a4a3a" stop-opacity="0.6"/>'
             '<stop offset="1" stop-color="#5a4a3a" stop-opacity="0"/>\n'
             '    </radialGradient>\n')
    svg = svg.replace("  </defs>", grime + clip + "  </defs>")
    return svg.replace("</svg>", wear + "</svg>")

def mark_assetgen():
    """r16, rimworld-assetgen: the board's worn ring, a big and a small ball spark inside
    (the generator), a sibling of the rimworld mark rather than a new one."""
    big, bb = sparkle(29.5, 34, 13, 5.6, 2.5)
    small, sb = sparkle(41.5, 21, 5.5, 2.5, 1.3)
    body = "".join(f'    <path d="{d}" fill="FILL" SW/>\n' for d in (big, small))
    body += "".join(f'    <circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="FILL" SW/>\n' for x, y, r in bb + sb)
    metal = "".join(f'      <path d="{d}"/>\n' for d in (big, small)) + "".join(
        f'      <circle cx="{f(x)}" cy="{f(y)}" r="{r}"/>\n' for x, y, r in bb + sb)
    return worn(HEAD + outlined(body) + "</svg>\n", metal, seed=11)

def mark_final():
    """r6, Simon's choice: fig. 5 (mark B), worn like the game's title."""
    clip, worn = damage()
    svg = mark_b()
    svg = svg.replace('<stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>',
                      '<stop offset="0" stop-color="#e9e6df"/><stop offset="1" stop-color="#7d7871"/>')
    grime = ('    <radialGradient id="grime" cx="0.5" cy="0.85" r="0.75">\n'
             '      <stop offset="0" stop-color="#5a4a3a" stop-opacity="0.6"/>'
             '<stop offset="1" stop-color="#5a4a3a" stop-opacity="0"/>\n'
             '    </radialGradient>\n')
    svg = svg.replace("  </defs>", grime + clip + "  </defs>")
    hub = '  <circle cx="32" cy="32" r="3.6" fill="#2a2a2a" stroke="#000" stroke-width="1.5"/>\n'
    return svg.replace("</svg>", worn + hub + "</svg>")

def mark_c():
    # The title's squared R inside the ring, the ball star small at its shoulder.
    r = ("M21 45 V19 H32 a7 7 0 0 1 0 14 H30 L39 45 H33.5 L25.5 33.5 V45 Z "
         "M25.5 23 V29.5 H31.5 a3.25 3.25 0 0 0 0 -6.5 Z")
    body = f'    <path d="{r}" fill="FILL" fill-rule="evenodd" SW/>\n'
    s = star(44, 20.5, 5, 2.3)
    small = f'    <path d="{s}" fill="FILL" SW/>\n' + balls(tips(44, 20.5, 5), 1.2)
    return HEAD + outlined(body) + outlined(small) + "</svg>\n"

if __name__ == "__main__":
    if sys.argv[1] == "--assetgen":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_assetgen())
        sys.exit()
    if sys.argv[1] == "--final":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_final())
        sys.exit()
    out = sys.argv[1]
    for name, fn in (("a", mark_a), ("b", mark_b), ("c", mark_c)):
        with open(os.path.join(out, name + ".svg"), "w", newline="\n") as fh:
            fh.write(fn())
