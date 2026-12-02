import os
from PIL import Image, ImageDraw
import numpy as np
P = r"pet_assets\stand_%s.png"
names = ["normal", "blink_3", "happy", "sleepy"]
ims = []
for n in names:
    im = Image.open(P % n).convert("RGBA")
    ims.append((n, im))
box = (150, 250, 450, 470)
S = 2
tiles = []
for n, im in ims:
    c = im.crop(box)
    c = c.resize((c.width*S, c.height*S), Image.LANCZOS)
    bg = Image.new("RGBA", c.size, (250, 250, 252, 255))
    bg.alpha_composite(c)
    tiles.append((n, bg))
pad, top = 10, 30
W = pad + (tiles[0][1].width + pad) * len(tiles)
H = tiles[0][1].height + top + pad
out = Image.new("RGB", (W, H), (255, 255, 255))
d = ImageDraw.Draw(out)
for i, (n, t) in enumerate(tiles):
    x = pad + i * (t.width + pad)
    out.paste(t.convert("RGB"), (x, top))
    d.text((x+4, 8), n, fill=(20, 20, 20))
out.save(r"tools\shots\_eyes4.png")
print("ok", out.size)
