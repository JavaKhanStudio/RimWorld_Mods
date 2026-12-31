"""Draw the three board-logo candidates for r6, in the style of RimWorld's title "O"
(UI/HeroArt/RimWorldLogo, Ludeon Studios): a silver ring round a ball-tipped star,
black outline, white-to-grey gradient. Ours are redrawn, not copied.
Usage: python draw.py <outdir>          (writes a.svg b.svg c.svg)
       python draw.py --final <file>   (writes the chosen mark, worn)
       python draw.py --assetgen <file> (rimworld-assetgen's mark, r16)
       python draw.py --superchicken <file> (rimworld-superchicken's mark, r18)
       python draw.py --twitchmod <file> (rimworld-twitchmod's mark, r20)
       python draw.py --chickenification <file> (rimworld-chickenification's mark, r35)
       python draw.py --thedoc <file> (rimworld-thedoc's mark, r70)
       python draw.py --miningworld <file> (rimworld-miningworld's mark, r83)
       python draw.py --modlists <file> (rimworld-modlists' mark, r88)
       python draw.py --xeno <file> (rimworld-miningworld-xeno's mark, r70 of rimworld-miningworld)
       python draw.py --ideology <file> (rimworld-miningworld-ideology's mark, its r71)
       python draw.py --royalty <file> (rimworld-miningworld-royalty's mark, r196)
       python draw.py --anomaly <file> (rimworld-miningworld-anomaly's mark, r228 of rimworld-miningworld)
       python draw.py --mech <file> (rimworld-miningworld-mech's mark, r231 of rimworld-miningworld)
       python draw.py --mwtwitch <file> (rimworld-miningworld-twitch, r529 of rimworld-miningworld)
       python draw.py --marketing <file>   (rimworld-marketing's mark, r280, r287)
       python draw.py --geartab <file>   (rimworld-geartab's mark, r290)
       python draw.py --runs <a|b|c> <file>   (rimworld-runs, r299: takes, until Simon picks)"""
import math, re, sys, os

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

def worn(svg, metal, seed=7, grime=True):
    """The r6 finish: warmer silver, grime, chips and scratches on the metal only.
    grime=False for a metal of overlapping pieces: cairosvg applies a clipped
    translucent fill once per overlapping clip child, so the overlaps show as seams."""
    clip, wear = damage(seed, metal=metal)
    if not grime:
        wear = "".join(l for l in wear.splitlines(True) if "url(#grime)" not in l)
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

def mark_superchicken():
    """r18, rimworld-superchicken: the board's worn ring, a chicken inside wearing the
    game's ball star on its breast (the super one)."""
    shapes = [
        "M22 37 a11.5 8.5 0 0 0 23 0 a11.5 8.5 0 0 0 -23 0 Z",            # body
        "M41 33 L46.5 21.5 L51 27 L46.5 39 Z",                              # tail
        "M21 27 L27 25 L31 33 L24 36 Z",                                    # neck
        "M18.5 24 a5.5 5.5 0 0 0 11 0 a5.5 5.5 0 0 0 -11 0 Z",            # head
        "M19.2 22.6 L14.6 24.6 L19.2 26.2 Z",                               # beak
        "M29 44 H31.2 V47.4 H33.4 V49 H27 V47.4 H29 Z",                     # leg
        "M35.6 44 H37.8 V47.4 H39.8 V49 H33.6 V47.4 H35.6 Z",               # leg
    ]
    bumps = [(21.2, 18.4, 1.7), (24, 17.6, 1.8), (26.8, 18.6, 1.6), (19.4, 28.6, 1.3)]
    body = "".join(f'    <path d="{d}" fill="FILL" SW/>\n' for d in shapes)
    body += "".join(f'    <circle cx="{x}" cy="{y}" r="{r}" fill="FILL" SW/>\n' for x, y, r in bumps)
    metal = "".join(f'      <path d="{d}"/>\n' for d in shapes) + "".join(
        f'      <circle cx="{x}" cy="{y}" r="{r}"/>\n' for x, y, r in bumps)
    emblem = (f'  <path d="{star(34, 37.5, 4.6, 2.1)}" fill="#2a2a2a" stroke="#000" '
              'stroke-width="0.8" stroke-linejoin="round"/>\n'
              + "".join(f'  <circle cx="{f(x)}" cy="{f(y)}" r="1" fill="#2a2a2a" stroke="#000" '
                        'stroke-width="0.6"/>\n' for x, y in tips(34, 37.5, 4.6))
              + '  <circle cx="24.6" cy="23.2" r="1.1" fill="#000"/>\n')
    # One gradient across the whole bird, not one per piece: per-piece gradients seam.
    body = outlined(body).replace("url(#s)", "url(#bird)")
    bird = ('    <linearGradient id="bird" gradientUnits="userSpaceOnUse" x1="0" y1="16" x2="0" y2="50">\n'
            '      <stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>\n'
            '    </linearGradient>\n')
    svg = worn(HEAD.replace("  </defs>", bird + "  </defs>") + body + "</svg>\n", metal, seed=23,
               grime=False)
    svg = svg.replace('<stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>',
                      '<stop offset="0" stop-color="#e9e6df"/><stop offset="1" stop-color="#7d7871"/>')
    return svg.replace("</svg>", emblem + "</svg>")

def mark_twitchmod():
    """r20, rimworld-twitchmod (the Waylith fork of ToolkitUtils): the board's worn ring,
    a chat bubble inside whose three dots are the game's balls (viewers talking to
    the game). Not Twitch's own glyph: that is their trademark."""
    bubble = ("M21 21 H43 a3.5 3.5 0 0 1 3.5 3.5 V35.5 a3.5 3.5 0 0 1 -3.5 3.5 H30.5 "
              "L23.5 46 L24.5 39 H21 a3.5 3.5 0 0 1 -3.5 -3.5 V24.5 a3.5 3.5 0 0 1 3.5 -3.5 Z")
    body = outlined(f'    <path d="{bubble}" fill="FILL" SW/>\n').replace("url(#s)", "url(#chat)")
    chat = ('    <linearGradient id="chat" gradientUnits="userSpaceOnUse" x1="0" y1="18" x2="0" y2="50">\n'
            '      <stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>\n'
            '    </linearGradient>\n')
    metal = f'      <path d="{bubble}"/>\n'
    svg = worn(HEAD.replace("  </defs>", chat + "  </defs>") + body + "</svg>\n", metal, seed=31)
    dots = "".join(f'  <circle cx="{x}" cy="30" r="2.9" fill="#2a2a2a" stroke="#000" '
                   'stroke-width="1.2"/>\n' for x in (24.5, 32, 39.5))
    return svg.replace("</svg>", dots + "</svg>")

def mark_chickenification():
    """r35, rimworld-chickenification (a viewer asks to become a chicken): the
    twitchmod chat bubble, a chicken's head where its dots were. The two parent
    boards' marks in one: chat in, chicken out."""
    bubble = ("M21 21 H43 a3.5 3.5 0 0 1 3.5 3.5 V35.5 a3.5 3.5 0 0 1 -3.5 3.5 H30.5 "
              "L23.5 46 L24.5 39 H21 a3.5 3.5 0 0 1 -3.5 -3.5 V24.5 a3.5 3.5 0 0 1 3.5 -3.5 Z")
    body = outlined(f'    <path d="{bubble}" fill="FILL" SW/>\n').replace("url(#s)", "url(#chat)")
    chat = ('    <linearGradient id="chat" gradientUnits="userSpaceOnUse" x1="0" y1="18" x2="0" y2="50">\n'
            '      <stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>\n'
            '    </linearGradient>\n')
    metal = f'      <path d="{bubble}"/>\n'
    svg = worn(HEAD.replace("  </defs>", chat + "  </defs>") + body + "</svg>\n", metal, seed=37)
    # Each piece outlined on its own: the lines between them are what draw the comb.
    ink = 'fill="#2a2a2a" stroke="#000" stroke-width="1" stroke-linejoin="round"'
    head = "".join(f'  <circle cx="{x}" cy="{y}" r="{r}" {ink}/>\n'
                   for x, y, r in ((28.4, 25.9, 1.7), (30.9, 25, 1.9), (33.4, 25.9, 1.6),
                                   (35.6, 35.2, 1.3)))
    head += f'  <path d="M35 29.6 L40.2 31.5 L35 33.4 Z" {ink}/>\n'
    head += f'  <circle cx="31" cy="31.5" r="4.9" {ink}/>\n'
    head += '  <circle cx="32.6" cy="30.3" r="1" fill="#d8d4cc"/>\n'
    return svg.replace("</svg>", head + "</svg>")

def mark_thedoc():
    """r70, rimworld-thedoc (a viewer asks for a surgery): the twitchmod chat bubble,
    a scalpel over a stitched cut where its dots were. The trade, not the man: his look
    was not decided yet. No medical cross: that emblem is protected.
    Simon kept it over the scalpel alone and the cut alone (r75)."""
    bubble = ("M21 21 H43 a3.5 3.5 0 0 1 3.5 3.5 V35.5 a3.5 3.5 0 0 1 -3.5 3.5 H30.5 "
              "L23.5 46 L24.5 39 H21 a3.5 3.5 0 0 1 -3.5 -3.5 V24.5 a3.5 3.5 0 0 1 3.5 -3.5 Z")
    body = outlined(f'    <path d="{bubble}" fill="FILL" SW/>\n').replace("url(#s)", "url(#chat)")
    chat = ('    <linearGradient id="chat" gradientUnits="userSpaceOnUse" x1="0" y1="18" x2="0" y2="50">\n'
            '      <stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>\n'
            '    </linearGradient>\n')
    metal = f'      <path d="{bubble}"/>\n'
    svg = worn(HEAD.replace("  </defs>", chat + "  </defs>") + body + "</svg>\n", metal, seed=41)
    ink = 'stroke="#000" stroke-width="1" stroke-linejoin="round"'
    # Drawn level round 0,0, blade to the left, then tilted into the bubble.
    tool = ('  <g transform="translate(32.2 27.2) rotate(-16)">\n'
            f'    <path d="M-1.6 -1.9 H10.6 a1.9 1.9 0 0 1 0 3.8 H-1.6 Z" fill="#2a2a2a" {ink}/>\n'
            f'    <path d="M-1.6 -1.9 H-5.4 C-8.6 -1.7 -11 0.2 -12.4 2.9 H-3.2 L-1.6 1.9 Z" fill="#f1eee8" {ink}/>\n'
            '    <path d="M2.6 0 H9.6" stroke="#8a857d" stroke-width="0.9" stroke-linecap="round"/>\n'
            '  </g>\n')
    cut = '  <path d="M26 35.7 H43.4" stroke="#000" stroke-width="1.3" stroke-linecap="round"/>\n'
    cut += ('  <path d="' + " ".join(f"M{x} 33.7 V37.7" for x in (29, 32.8, 36.6, 40.4))
            + '" stroke="#000" stroke-width="1.5" stroke-linecap="round"/>\n')
    return svg.replace("</svg>", cut + tool + "</svg>")

def mark_miningworld():
    """r83, rimworld-miningworld (the colony rides a drill down, layer by layer, for gems):
    the board's worn ring and, inside, the drill going down through the layers. The first
    mark of the family with colour (earth and red rock).
    Simon kept it over the drill's bit alone and a cut gem alone (r83)."""
    # The bit: three stepped tiers, each lower on the right, so the thread turns.
    shapes = ["M28 15.5 H36 V19 H41.5 V24 H22.5 V19 H28 Z",
              "M22.5 25.5 H41.5 L40.2 33 L24.6 30.2 Z",
              "M25.3 31.9 L39 34.4 L37.2 40.8 L27.8 38.2 Z",
              "M28.5 40 L36.1 42.1 L32.3 49.3 Z"]
    layers = ('  <g clip-path="url(#disc)">\n'
              '    <path d="M8 25 Q20 22.5 32 25 T56 25 V56 H8 Z" fill="#6b5238"/>\n'
              '    <path d="M8 34 Q20 36.5 32 34 T56 34 V56 H8 Z" fill="#4c3a2b"/>\n'
              '    <path d="M8 43 Q20 40.5 32 43 T56 43 V56 H8 Z" fill="#7d3b24"/>\n'
              '  </g>\n')
    pieces = "".join(f'    <path d="{d}" fill="FILL" SW/>\n' for d in shapes)
    body = outlined(pieces).replace("url(#s)", "url(#tool)")
    defs = ('    <linearGradient id="tool" gradientUnits="userSpaceOnUse" x1="0" y1="14" x2="0" y2="54">\n'
            '      <stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>\n'
            '    </linearGradient>\n'
            '    <clipPath id="disc"><circle cx="32" cy="32" r="20.5"/></clipPath>\n')
    metal = "".join(f'      <path d="{d}"/>\n' for d in shapes)
    return worn(HEAD.replace("  </defs>", defs + "  </defs>") + layers + body + "</svg>\n", metal, seed=43)

DRILL = ["M28 15.5 H36 V19 H41.5 V24 H22.5 V19 H28 Z",
         "M22.5 25.5 H41.5 L40.2 33 L24.6 30.2 Z",
         "M25.3 31.9 L39 34.4 L37.2 40.8 L27.8 38.2 Z",
         "M28.5 40 L36.1 42.1 L32.3 49.3 Z"]

def ribbon(points, w0, w1=None, trim=0):
    """A line with a width, as a closed path: a clip cannot hold a stroke.
    trim drops that many points at each end, which only gave the ends their slant."""
    w1 = w0 if w1 is None else w1
    left, right = [], []
    for i, (x, y) in enumerate(points):
        (xa, ya), (xb, yb) = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        n = math.hypot(xb - xa, yb - ya)
        w = (w0 + (w1 - w0) * i / (len(points) - 1)) / 2
        dx, dy = -(yb - ya) / n * w, (xb - xa) / n * w
        if not trim <= i < len(points) - trim:
            continue
        left.append(f"{f(x + dx)},{f(y + dy)}")
        right.append(f"{f(x - dx)},{f(y - dy)}")
    return "M" + " L".join(left + right[::-1]) + " Z"

def deep(deepest, under, body, metal, over, seed):
    """A sub mod of Mining world: the parent's ring and layers (mark_miningworld), the
    deepest layer in the sub mod's own colour, its motif where the drill was."""
    layers = ('  <g clip-path="url(#disc)">\n' + under +
              '    <path d="M8 25 Q20 22.5 32 25 T56 25 V56 H8 Z" fill="#6b5238"/>\n'
              '    <path d="M8 34 Q20 36.5 32 34 T56 34 V56 H8 Z" fill="#4c3a2b"/>\n'
              f'    <path d="M8 43 Q20 40.5 32 43 T56 43 V56 H8 Z" fill="{deepest}"/>\n'
              '  </g>\n')
    defs = ('    <linearGradient id="tool" gradientUnits="userSpaceOnUse" x1="0" y1="14" x2="0" y2="54">\n'
            '      <stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>\n'
            '    </linearGradient>\n'
            '    <clipPath id="disc"><circle cx="32" cy="32" r="20.5"/></clipPath>\n')
    svg = worn(HEAD.replace("  </defs>", defs + "  </defs>") + layers + body.replace("url(#s)", "url(#tool)")
               + "</svg>\n", "".join(f'      <path d="{d}"/>\n' for d in metal), seed=seed, grime=False)
    return svg.replace("</svg>", over + "</svg>")

def pieces(shapes):
    return outlined("".join(f'    <path d="{d}" fill="FILL" SW/>\n' for d in shapes))

def mark_xeno():
    """r70 of rimworld-miningworld, its Biotech sub mod (genes and xenogerms from the insects
    of the deep): the drill become a gene. Simon kept it over an insect with a gene on its back
    and the drill grown legs."""
    def at(side, t):
        amp = 9.6 - 5 * t
        return 32 + side * amp * math.cos(t * 2.5 * math.pi), 16.5 + 32 * t
    rungs = [ribbon([at(-1, t), at(1, t)], 2) for t in (0.04, 0.34, 0.46, 0.74, 0.84)]
    body, metal = pieces(rungs), list(rungs)
    # Cut at the widest points, so each crossing is inside one piece: one strand passes over.
    for front in (False, True):
        for k, end in ((0, 0.4), (1, 0.8), (2, 1)):
            side = (1 if k % 2 else -1) * (1 if front else -1)
            step = (end - 0.4 * k) / 24
            line = [at(side, 0.4 * k + step * i) for i in range(-1, 26)]
            body += (f'    <path d="{ribbon(line, 6.8, trim=1)}" fill="#000"/>\n'
                     f'    <path d="{ribbon(line, 3.9, trim=1)}" fill="url(#s)"/>\n')
            metal.append(ribbon(line, 3.9, trim=1))
    # A short length of metal over each cut, or it shows as a hairline.
    for t in (0.4, 0.8):
        for side in (-1, 1):
            body += f'    <path d="{ribbon([at(side, t + 0.01 * i) for i in range(-2, 3)], 3.9)}" fill="url(#s)"/>\n'
    # The drill's head and tip close the two ends.
    ends = ["M21 16.4 H43 V20 H21 Z", "M27.6 44.4 H36.4 L32 50.4 Z"]
    return deep("#4f7d2c", "", body + pieces(ends), metal + ends, "", 53)

def candle(x, top, bottom, w):
    """A small lit candle, its flame above the wax."""
    k = w / 6
    y = top - 12 * k
    wax = f"M{f(x - w / 2)} {f(top)} H{f(x + w / 2)} V{f(bottom)} H{f(x - w / 2)} Z"
    return (f'  <path d="{wax}" fill="#000" stroke="#000" stroke-width="2" stroke-linejoin="round"/>\n'
            f'  <path d="{wax}" fill="url(#tool)"/>\n'
            f'  <path d="M{f(x)} {f(y)} C{f(x + 5.4 * k)} {f(y + 6 * k)} {f(x + 4 * k)} {f(y + 11 * k)} {f(x)} {f(y + 11 * k)} '
            f'C{f(x - 4 * k)} {f(y + 11 * k)} {f(x - 5.4 * k)} {f(y + 6 * k)} {f(x)} {f(y)} Z" fill="#d9a53a" stroke="#000" stroke-width="0.9"/>\n')

def mark_ideology():
    """r71 of rimworld-miningworld, its Ideology sub mod (what the people of this world believe
    about the deep): the drill as an idol, in golden rays, small candles lit at its foot.
    Simon kept it over an eye with a gem for an iris and over three candles, and asked for
    the candles here, smaller."""
    rays = "".join(f'    <path d="M32 27 L{f(32 + 24 * math.cos(math.radians(a - 5)))},{f(27 + 24 * math.sin(math.radians(a - 5)))} '
                   f'L{f(32 + 24 * math.cos(math.radians(a + 5)))},{f(27 + 24 * math.sin(math.radians(a + 5)))} Z" fill="#d9a53a"/>\n'
                   for a in range(-170, 0, 20))
    candles = "".join(candle(*c) for c in ((19.2, 42.4, 45.6, 2.7), (23, 39.8, 47.2, 3.4), (42.4, 41.4, 46.8, 3.4)))
    return deep("#5b3a78", rays, pieces(DRILL), DRILL, candles, 59)

def shape(d, fill, ink=2.4):
    return f'  <path d="{d}" fill="{fill}" stroke="#000" stroke-width="{ink}" stroke-linejoin="round"/>\n'

BRASS = "#d9a53a"

def mark_royalty():
    """r196 of rimworld-miningworld, its Royalty sub mod (a persona blade forged from cogitite,
    which thinks): Mining world's drill, crowned, a cut stone in the crown. Simon picked it over
    the blade itself and the drill become a blade."""
    low = DRILL[1:]
    crown = (shape("M21.6 24.6 L20.8 15.4 L26.4 19 L32 12.6 L37.6 19 L43.2 15.4 L42.4 24.6 Z", BRASS)
             + shape("M32 16.6 L35 20 L32 23.4 L29 20 Z", "#6fe6d8", 1.2))
    return deep("#1d5c58", "", pieces(low), low, crown, 61)

BONE, BLOOD, GLOW = "#d9d3c4", "#c2202b", "#7fd4ff"

def dot(x, y, r, fill, ink=1.2):
    return f'  <circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{fill}" stroke="#000" stroke-width="{ink}"/>\n'

def limb(points, w0, w1, fill):
    """A tapering limb with a round end, black round it."""
    x, y = points[-1]
    d = ribbon(points, w0, w1)
    return (f'  <path d="{d}" fill="#000" stroke="#000" stroke-width="2.2" stroke-linejoin="round"/>\n'
            f'  <circle cx="{f(x)}" cy="{f(y)}" r="{f(w1 / 2 + 1.1)}" fill="#000"/>\n'
            f'  <path d="{d}" fill="{fill}"/>\n  <circle cx="{f(x)}" cy="{f(y)}" r="{f(w1 / 2)}" fill="{fill}"/>\n')

def mark_anomaly():
    """r228 of rimworld-miningworld, its Anomaly sub mod (the Hum, which frightens some and draws
    others, and three wrong places of the deep): the drill opens an eye, Simon's pick of three."""
    low = DRILL[1:]
    eye = (shape("M17.6 19.4 Q32 5.6 46.4 19.4 Q32 32.4 17.6 19.4 Z", BONE)
           + dot(32, 19, 5.9, BLOOD) + shape("M32 14.4 Q34.2 19 32 23.6 Q29.8 19 32 14.4 Z", "#000", 0.6))
    return deep("#0c0a0d", "", pieces(low), low, eye, 67)

def mark_mech():
    """r231 of rimworld-miningworld, its mechanitor sub mod (what cogitite makes for them, then
    mechs): the drill become a mech, Simon's pick of three. No crown, which is Royalty's, no gene,
    which is Xeno's."""
    low = DRILL[1:]
    head = ["M20 13.6 H44 L46 17 V24.4 H18 V17 Z"]
    arms = "".join(limb([(32 + s * 11.5, 28), (32 + s * 16.6, 31.6), (32 + s * 14.6, 38.4)], 4, 3.4, "#8fa3b5")
                   for s in (-1, 1))
    eyes = dot(26.2, 19, 3.4, GLOW) + dot(37.8, 19, 3.4, GLOW)
    return deep("#2b5c8c", "", arms + pieces(low + head), low + head, eyes, 71)

PURPLE, WHITE = "#9146ff", "#f7f4ff"

def mark_mwtwitch():
    """r529 of rimworld-miningworld, its Twitch sub mod (chat votes on where the drill digs, and
    whether it goes a layer further). Simon, after three first takes: "Go for the colors of twitch,
    and merge their logo a bit better". So Twitch's purple and white, and a square-cut chat bubble
    with two bars that is one body with the drill. Drawn here, not their glyph's file. He kept this one
    over a bubble whose tail is the drill, and a drill whose head is the bubble."""
    def bars(xs, y0, y1, w, fill):
        return "".join(f'  <path d="M{f(x - w / 2)} {y0} h{w} V{y1} h-{w} Z" fill="{fill}"/>\n' for x in xs)
    def flat(d, fill):  # the family's outline: black outside the shape, the fill whole over it
        return shape(d, "#000", 3) + f'  <path d="{d}" fill="{fill}"/>\n'
    def tiers(shapes, fills):
        return "".join(flat(d, c) for d, c in zip(shapes, fills))
    # the drill hangs from the bubble, on the middle: a white screen in a purple frame
    body = tiers(["M21.4 30 H42.4 L40.8 36.8 L24 33.6 Z", "M24.7 35.3 L40.3 38.3 L38.4 43.8 L27.9 41.3 Z",
                  "M28.7 43 L37.7 45.1 L32.4 52 Z"], (PURPLE, WHITE, PURPLE))
    body += flat("M21.5 9.5 H46.5 V23.5 L40.5 29.5 H17.5 V13.5 Z", PURPLE)
    over = ('  <path d="M23.2 12.8 H43.2 V22.2 L39.2 26.2 H20.8 V15.2 Z" fill="' + WHITE + '"/>\n'
            + bars((28.6, 36.2), 15.6, 22.4, 3.2, PURPLE))
    svg = deep("#6a2bd0", "", body, [], over, 73)
    return svg.replace("#6b5238", "#3d2a63").replace("#4c3a2b", "#2c1a4d")

def mark_modlists():
    """r88, rimworld-modlists (the catalogue of other people's mods, and the list for a run):
    the board's worn ring and, inside, a puzzle piece: one mod that must fit the others.
    Simon kept it over a list and an open book (r88)."""
    # A tab above and to the right, a socket left and below.
    piece = ("M19 25 H26 C24.6 22 26 18 29.3 18 S34 22 32.6 25 H39.6 V31.7 "
             "C42.6 30.3 46.6 31.7 46.6 35 S42.6 39.7 39.6 38.3 V45 H32.6 "
             "C34 42 32.6 38.4 29.3 38.4 S24.6 42 26 45 H19 V38.3 "
             "C22 39.7 25.6 38.3 25.6 35 S22 30.3 19 31.7 Z")
    body = outlined(f'    <path d="{piece}" fill="FILL" SW/>\n').replace("url(#s)", "url(#list)")
    grad = ('    <linearGradient id="list" gradientUnits="userSpaceOnUse" x1="0" y1="16" x2="0" y2="50">\n'
            '      <stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>\n'
            '    </linearGradient>\n')
    metal = f'      <path d="{piece}"/>\n'
    return worn(HEAD.replace("  </defs>", grad + "  </defs>") + body + "</svg>\n", metal, seed=47)

def mark_marketing():
    """r280, r287, rimworld-marketing (how the mods find their players): the board's worn ring and,
    inside, a megaphone tilted up, its call three ball-tipped rays like the title star's tips.
    Simon's pick over a magnet and a magnifying glass."""
    def turn(pts, deg=-14):  # turned here, not by a transform: the wear's clip reads the same paths
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return [(32 + (x - 32) * c - (y - 32) * s, 32 + (x - 32) * s + (y - 32) * c) for x, y in pts]
    def poly(*pts):
        return "M" + " L".join(f"{f(x)},{f(y)}" for x, y in turn(pts)) + " Z"
    # Back to front: the handle, the mouthpiece, the cone, the bell's lip.
    pieces = [poly((22.5, 34), (28.5, 36), (30.5, 46.5), (25, 46.5)),
              poly((15.5, 28), (20, 28), (20, 36), (15.5, 36)),
              poly((20, 27.5), (35.5, 20.5), (35.5, 43.5), (20, 36.5)),
              poly((35.5, 18.5), (39, 18.5), (39, 45.5), (35.5, 45.5))]
    body = "".join(outlined(f'    <path d="{d}" fill="FILL" SW/>\n') for d in pieces)
    ends = turn([(47, 23.5), (49, 32), (47, 40.5)])
    starts = turn([(43, 26), (43.5, 32), (43, 38)])
    lines = "M" + " M".join(f"{f(a)},{f(b)} L{f(x)},{f(y)}" for (a, b), (x, y) in zip(starts, ends))
    body += (f'    <path d="{lines}" stroke="#000" stroke-width="4.2" stroke-linecap="round"/>\n'
             + "".join(f'    <circle cx="{f(x)}" cy="{f(y)}" r="3" fill="#000"/>\n' for x, y in ends)
             + f'    <path d="{lines}" stroke="#d8d4cc" stroke-width="1.6" stroke-linecap="round"/>\n'
             + "".join(f'    <circle cx="{f(x)}" cy="{f(y)}" r="1.8" fill="#d8d4cc"/>\n' for x, y in ends))
    body = body.replace("url(#s)", "url(#horn)")
    grad = ('    <linearGradient id="horn" gradientUnits="userSpaceOnUse" x1="0" y1="16" x2="0" y2="48">\n'
            '      <stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>\n'
            '    </linearGradient>\n')
    metal = "".join(f'      <path d="{d}"/>\n' for d in pieces)
    return worn(HEAD.replace("  </defs>", grad + "  </defs>") + body + "</svg>\n", metal, seed=59, grime=False)

def mark_geartab():
    """r290, rimworld-geartab (the Gear tab as a blueprint sheet): the board's worn ring and, on
    blueprint blue, the sheet: a person with a box a side for each slot. Simon's pick over a
    breastplate and a helmet in its slot."""
    def box(x, y, w, h):
        return f"M{f(x)} {f(y)} h{f(w)} v{f(h)} h{f(-w)} Z"
    pieces = ["M32 15.5 a5.4 5.4 0 1 0 0.01 0 Z",
              "M25.6 46 V35.5 C25.6 30.5 28 28.6 32 28.6 S38.4 30.5 38.4 35.5 V46 Z"]
    slots = [box(x, y, 5.6, 5.6) for x in (16.2, 42.2) for y in (23.4, 33.4)]
    body = "".join(outlined(f'    <path d="{d}" fill="FILL" SW/>\n') for d in pieces)
    for d in slots:
        body += (f'    <path d="{d}" fill="#17344f" stroke="#000" stroke-width="4"/>\n'
                 f'    <path d="{d}" fill="#17344f" stroke="#d8ecfa" stroke-width="1.7"/>\n')
    body = body.replace("url(#s)", "url(#gear)")
    grad = ('    <linearGradient id="gear" gradientUnits="userSpaceOnUse" x1="0" y1="16" x2="0" y2="50">\n'
            '      <stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>\n'
            '    </linearGradient>\n')
    grid = "".join(f"M{v} 8 V56 M8 {v} H56 " for v in range(12, 56, 5))
    paper = ('  <circle cx="32" cy="32" r="21" fill="#23557f"/>\n'
             '  <clipPath id="sheet"><circle cx="32" cy="32" r="20.5"/></clipPath>\n'
             f'  <path d="{grid}" clip-path="url(#sheet)" stroke="#5b93bd" stroke-width="0.4"/>\n')
    metal = "".join(f'      <path d="{d}"/>\n' for d in pieces)
    head = HEAD.replace("  </defs>", grad + "  </defs>").replace(
        '  <circle cx="32" cy="32" r="25" fill="none" stroke="#000"', paper + '  <circle cx="32" cy="32" r="25" fill="none" stroke="#000"')
    return worn(head + body + "</svg>\n", metal, seed=61, grime=False)

def mark_runs(take):
    """r299, rimworld-runs (the recaps of Simon's past runs): the board's worn ring and, on the
    brown of an old photograph, take a a clock turned back, b a colonist's photo, c a chronicle
    with a timeline across its pages."""
    dark = "#4a3524"
    def ink(d, w=1.6):  # a line drawn on the silver
        return f'    <path d="{d}" fill="none" stroke="#1c1712" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>\n'
    if take == "a":
        # An open ring, clockwise from its arrow at the upper left; the hands say an hour gone by.
        def arc(r, a0, a1, sweep):
            x, y = 32 + r * math.cos(math.radians(a1)), 32 + r * math.sin(math.radians(a1))
            return f"A{r} {r} 0 1 {sweep} {f(x)} {f(y)}", (32 + r * math.cos(math.radians(a0)), 32 + r * math.sin(math.radians(a0)))
        go, (x0, y0) = arc(16, -140, 135, 1)
        back, (x1, y1) = arc(11.6, 135, -140, 0)
        pieces = [f"M{f(x0)} {f(y0)} {go} L{f(x1)} {f(y1)} {back} Z",
                  "M15.7 18.3 L26.2 27.1 L14.2 31.6 Z",
                  "M31.4 24 H34.6 V31.2 L39.2 34.2 L37.5 36.9 L31.4 33 Z"]
        body = "".join(outlined(f'    <path d="{d}" fill="FILL" SW/>\n') for d in pieces)
    elif take == "b":
        # The photo's white border, its dark window, and the colonist: hair, face, shoulders.
        frame = "M18 15.5 H46 V48.5 H18 Z"
        pieces = [frame]
        body = (outlined(f'    <path d="{frame}" fill="FILL" SW/>\n')
                + '    <path d="M21 18.5 H43 V41.5 H21 Z" fill="#8a6a45" stroke="#1c1712" stroke-width="1.2"/>\n'
                '    <path d="M23.6 41.5 C23.6 35.6 27 33.6 32 33.6 S40.4 35.6 40.4 41.5 Z" fill="#b5482f" stroke="#1c1712" stroke-width="1.5"/>\n'
                '    <circle cx="32" cy="28.2" r="6.1" fill="#ecc9a0" stroke="#1c1712" stroke-width="1.5"/>\n'
                '    <path d="M25.5 28.6 C24.6 22.6 28 20.6 32.2 20.6 S39.6 22.8 38.5 28.6 C37.4 26.4 35.6 25.6 33 25.8 C30 26 27 26 25.5 28.6 Z" fill="#33231a" stroke="#1c1712" stroke-width="1"/>\n'
                '    <circle cx="29.8" cy="29.2" r="0.9" fill="#1c1712"/><circle cx="34.2" cy="29.2" r="0.9" fill="#1c1712"/>\n'
                + ink("M25 45.2 H39", 1.5))
    else:
        left = "M32 21 C28 17.6 21 17.4 14.6 19 V43.6 C21 42 28 42.4 32 45.8 Z"
        right = "M32 21 C36 17.6 43 17.4 49.4 19 V43.6 C43 42 36 42.4 32 45.8 Z"
        pieces = [left, right]
        body = "".join(outlined(f'    <path d="{d}" fill="FILL" SW/>\n') for d in pieces)
        body += ink("M32 21 V45.8", 1.4) + ink("M15.5 31.4 C21 30 28 30.4 32 33.4 C36 30.4 43 30 48.5 31.4", 1.9)
        for x, y, c in ((19, 30.8, "#1c1712"), (26.5, 31, "#1c1712"), (36.8, 31.2, "#1c1712"), (44.4, 30.7, "#c8452c")):
            body += f'    <circle cx="{x}" cy="{y}" r="{3.6 if c != "#1c1712" else 2.5}" fill="{c}" stroke="#1c1712" stroke-width="0.8"/>\n'
    body = body.replace("url(#s)", "url(#past)")
    grad = ('    <linearGradient id="past" gradientUnits="userSpaceOnUse" x1="0" y1="14" x2="0" y2="50">\n'
            '      <stop offset="0" stop-color="#f6f1e6"/><stop offset="1" stop-color="#a0968a"/>\n'
            '    </linearGradient>\n')
    ground = f'  <circle cx="32" cy="32" r="21" fill="{dark}"/>\n'
    metal = "".join(f'      <path d="{d}"/>\n' for d in pieces) if take != "b" else ""
    head = HEAD.replace("  </defs>", grad + "  </defs>").replace(
        '  <circle cx="32" cy="32" r="25" fill="none" stroke="#000"', ground + '  <circle cx="32" cy="32" r="25" fill="none" stroke="#000"')
    return worn(head + body + "</svg>\n", metal, seed=67, grime=False)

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
    if sys.argv[1] == "--superchicken":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_superchicken())
        sys.exit()
    if sys.argv[1] == "--chickenification":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_chickenification())
        sys.exit()
    if sys.argv[1] == "--thedoc":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_thedoc())
        sys.exit()
    if sys.argv[1] == "--miningworld":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_miningworld())
        sys.exit()
    if sys.argv[1] in ("--xeno", "--ideology"):
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write({"--xeno": mark_xeno, "--ideology": mark_ideology}[sys.argv[1]]())
        sys.exit()
    if sys.argv[1] == "--royalty":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_royalty())
        sys.exit()
    if sys.argv[1] == "--anomaly":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_anomaly())
        sys.exit()
    if sys.argv[1] == "--mech":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_mech())
        sys.exit()
    if sys.argv[1] == "--mwtwitch":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_mwtwitch())
        sys.exit()
    if sys.argv[1] == "--marketing":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_marketing())
        sys.exit()
    if sys.argv[1] == "--geartab":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_geartab())
        sys.exit()
    if sys.argv[1] == "--runs":   # --runs <a|b|c> <file>, until Simon picks
        with open(sys.argv[3], "w", newline="\n") as fh:
            fh.write(mark_runs(sys.argv[2]))
        sys.exit()
    if sys.argv[1] == "--modlists":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_modlists())
        sys.exit()
    if sys.argv[1] == "--twitchmod":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_twitchmod())
        sys.exit()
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
