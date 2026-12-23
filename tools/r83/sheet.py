"""r83: the mining world takes at 512 px, then 48 and 24 px at true size and enlarged,
and (kin) the family's marks at the same sizes.
uv run --no-project --with cairosvg --with pillow python tools/r83/sheet.py <outdir>"""
import io, os, sys
import cairosvg
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "logo"))
import draw

def png(svg, n):
    return Image.open(io.BytesIO(cairosvg.svg2png(svg.encode(), output_width=n, output_height=n))).convert("RGBA")

def sheet(marks, path):
    im = Image.new("RGB", (552 * len(marks) + 40, 840), "#1b1d21")
    d = ImageDraw.Draw(im)
    font = ImageFont.load_default(28)
    for i, (name, svg) in enumerate(marks):
        x = 40 + 552 * i
        d.text((x, 14), name, fill="#fff", font=font)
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
sheet([(t.upper(), draw.mark_miningworld(t)) for t in "abc"], os.path.join(out, "takes.png"))
sheet([("rimworld", draw.mark_final()), ("superchicken", draw.mark_superchicken()),
       ("assetgen", draw.mark_assetgen())], os.path.join(out, "kin.png"))
