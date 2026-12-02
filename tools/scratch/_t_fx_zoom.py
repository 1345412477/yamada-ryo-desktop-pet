import os
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 16)
D = r"E:\WorkBuddy\2026-11-19-09-50-35\tools\shots"
BOX = (30, 30, 175, 190)
S = 3
picks = [("speechless", 4), ("speechless", 10), ("sleepy", 4), ("sleepy", 10), ("star", 0)]
tiles = []
for e, i in picks:
    im = Image.open(os.path.join(D, "_fx_" + e, "%02d.png" % i)).convert("RGBA")
    c = im.crop(BOX).resize(((BOX[2]-BOX[0])*S, (BOX[3]-BOX[1])*S), Image.LANCZOS)
    bg = Image.new("RGBA", c.size, (248, 249, 251, 255)); bg.alpha_composite(c)
    tiles.append((e + " f%d" % i, bg))
w, h = tiles[0][1].size
pad, top = 8, 24
W = pad + (w + pad) * len(tiles); H = h + top + pad
out = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(out)
for i, (n, t) in enumerate(tiles):
    x = pad + i * (w + pad)
    out.paste(t.convert("RGB"), (x, top)); d.text((x+3, 4), n, fill=(25,25,30), font=F)
out.save(os.path.join(D, "_fx_zoom.png"))
print("ok", out.size)
