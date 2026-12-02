import os
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 17)
D = r"E:\WorkBuddy\2026-11-19-09-50-35\tools\shots"
BOX = (45, 95, 162, 190); S = 4
picks = []
for i in range(40):
    im = Image.open(os.path.join(D, "_fx_star", "%02d.png" % i)).convert("RGBA")
    picks.append((i, im))
tiles = []
for i in (0, 4, 6):
    im = picks[i][1]
    c = im.crop(BOX).resize(((BOX[2]-BOX[0])*S, (BOX[3]-BOX[1])*S), Image.LANCZOS)
    bg = Image.new("RGB", c.size, (248, 249, 251)); bg.paste(c, (0, 0), c)
    tiles.append(("f%02d" % i, bg))
pad, top = 8, 24
W = pad + (tiles[0][1].width + pad) * len(tiles); H = tiles[0][1].height + top + pad
out = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(out)
for i, (n, t) in enumerate(tiles):
    x = pad + i * (t.width + pad)
    out.paste(t, (x, top)); d.text((x+3, 4), n, fill=(25,25,30), font=F)
out.save(os.path.join(D, "_star_plain_blink.png"))
print("ok", out.size)
