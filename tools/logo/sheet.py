"""Marks side by side at 400, 52 and 24 px (the last two also enlarged), to judge them at the board's sizes.
Usage: uv run --no-project --with cairosvg --with pillow python sheet.py <out.png> <mark.svg>..."""
import cairosvg,io,sys
from PIL import Image
def r(p,s): return Image.open(io.BytesIO(cairosvg.svg2png(url=p,output_width=s,output_height=s))).convert('RGBA')
fs=sys.argv[2:]; out=Image.new('RGB',(440*len(fs),620),'#8a8a8a')
for i,p in enumerate(fs):
    x=440*i
    for im,at in ((r(p,400),(20,20)),(r(p,52),(30,460)),(r(p,24),(95,474)),(r(p,52).resize((130,130),0),(140,440)),(r(p,24).resize((130,130),0),(285,440))):
        out.paste(im,(x+at[0],at[1]),im)
out.save(sys.argv[1])
