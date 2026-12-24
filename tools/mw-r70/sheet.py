"""rimworld-miningworld r70 and r71: the takes of the two sub mods' marks at 512 px, then 48 and
24 px at true size and enlarged; and the parent's mark at the same sizes.
uv run --no-project --with cairosvg --with pillow python tools/mw-r70/sheet.py <outdir>"""
import io, os, sys
import cairosvg
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "logo"))
import draw

def png(svg, n):
    return Image.open(io.BytesIO(cairosvg.svg2png(svg.encode(), output_width=n, output_height=n))).convert("RGBA")

def sheet(marks, path):
    im = Image.new("RGB", (560 * len(marks), 830), "#1b1d21")
    for i, svg in enumerate(marks):
        x = 24 + 560 * i
        big = png(svg, 512)
        im.paste(big, (x, 60), big)
        cx = x
        for n, zoom in ((48, 4), (24, 7)):
            small = png(svg, n)
            im.paste(small, (cx, 600), small)
            large = small.resize((n * zoom, n * zoom), Image.NEAREST)
            im.paste(large, (cx + n + 10, 600), large)
            cx += n * (zoom + 1) + 30
    im.save(path)

out = sys.argv[1]
sheet([draw.mark_xeno(t) for t in "abc"], os.path.join(out, "xeno.png"))
sheet([draw.mark_ideology(t) for t in "abc"], os.path.join(out, "ideology.png"))
sheet([draw.mark_miningworld()], os.path.join(out, "parent.png"))
