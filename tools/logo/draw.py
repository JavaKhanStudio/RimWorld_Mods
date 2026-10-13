"""Draw the three board-logo candidates for r6, in the style of RimWorld's title "O"
(UI/HeroArt/RimWorldLogo, Ludeon Studios): a silver ring round a ball-tipped star,
black outline, white-to-grey gradient. Ours are redrawn, not copied.
Usage: python draw.py <outdir>   (writes a.svg b.svg c.svg)"""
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

def mark_c():
    # The title's squared R inside the ring, the ball star small at its shoulder.
    r = ("M21 45 V19 H32 a7 7 0 0 1 0 14 H30 L39 45 H33.5 L25.5 33.5 V45 Z "
         "M25.5 23 V29.5 H31.5 a3.25 3.25 0 0 0 0 -6.5 Z")
    body = f'    <path d="{r}" fill="FILL" fill-rule="evenodd" SW/>\n'
    s = star(44, 20.5, 5, 2.3)
    small = f'    <path d="{s}" fill="FILL" SW/>\n' + balls(tips(44, 20.5, 5), 1.2)
    return HEAD + outlined(body) + outlined(small) + "</svg>\n"

if __name__ == "__main__":
    out = sys.argv[1]
    for name, fn in (("a", mark_a), ("b", mark_b), ("c", mark_c)):
        with open(os.path.join(out, name + ".svg"), "w", newline="\n") as fh:
            fh.write(fn())
