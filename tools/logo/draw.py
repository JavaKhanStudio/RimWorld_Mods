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
       python draw.py --modlists <file> [a|b|c] (rimworld-modlists' mark, r88)"""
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

def mark_modlists(take="a"):
    """r88, rimworld-modlists (the catalogue of other people's mods, and the list for a run):
    the board's worn ring and, inside, a: a list, three balls and their lines;
    b: a puzzle piece, one mod that must fit the others; c: an open book, the catalogue."""
    circles, over = [], ""
    if take == "a":
        rows = (22.5, 32, 41.5)
        shapes = [f"M27.5 {y - 2.6} H{x} a2.6 2.6 0 0 1 0 5.2 H27.5 Z"
                  for y, x in zip(rows, (42, 45.5, 42))]
        circles = [(x, y, 3.3) for y, x in zip(rows, (21, 18.7, 21))]
    elif take == "b":
        # Body 20 to 40 by 25 to 45; a tab above and to the right, a socket left and below.
        shapes = ["M19 25 H26 C24.6 22 26 18 29.3 18 S34 22 32.6 25 H39.6 V31.7 "
                  "C42.6 30.3 46.6 31.7 46.6 35 S42.6 39.7 39.6 38.3 V45 H32.6 "
                  "C34 42 32.6 38.4 29.3 38.4 S24.6 42 26 45 H19 V38.3 "
                  "C22 39.7 25.6 38.3 25.6 35 S22 30.3 19 31.7 Z"]
    else:
        shapes = ["M32 24 C28 20.5 22.5 20 17.3 21.3 V41.8 C22.5 40.5 28 41 32 44.5 Z",
                  "M32 24 C36 20.5 41.5 20 46.7 21.3 V41.8 C41.5 40.5 36 41 32 44.5 Z"]
        lines = "".join(f"M21 {y} C23.8 {y - 0.4} 26 {y + 0.2} 28.3 {y + 1.5} "
                        f"M43 {y} C40.2 {y - 0.4} 38 {y + 0.2} 35.7 {y + 1.5} " for y in (26.5, 31.3, 36.1))
        over = f'  <path d="{lines}" fill="none" stroke="#2a2a2a" stroke-width="1.9" stroke-linecap="round"/>\n'
    pieces = "".join(f'    <path d="{d}" fill="FILL" SW/>\n' for d in shapes) + "".join(
        f'    <circle cx="{x}" cy="{y}" r="{r}" fill="FILL" SW/>\n' for x, y, r in circles)
    body = outlined(pieces).replace("url(#s)", "url(#list)")
    grad = ('    <linearGradient id="list" gradientUnits="userSpaceOnUse" x1="0" y1="16" x2="0" y2="50">\n'
            '      <stop offset="0" stop-color="#f4f4f4"/><stop offset="1" stop-color="#8c8c8c"/>\n'
            '    </linearGradient>\n')
    metal = "".join(f'      <path d="{d}"/>\n' for d in shapes) + "".join(
        f'      <circle cx="{x}" cy="{y}" r="{r}"/>\n' for x, y, r in circles)
    svg = worn(HEAD.replace("  </defs>", grad + "  </defs>") + body + "</svg>\n", metal, seed=47)
    return svg.replace("</svg>", over + "</svg>")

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
    if sys.argv[1] == "--modlists":
        with open(sys.argv[2], "w", newline="\n") as fh:
            fh.write(mark_modlists(*sys.argv[3:4]))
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
