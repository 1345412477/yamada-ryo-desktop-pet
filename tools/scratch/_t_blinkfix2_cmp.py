import os
from PIL import Image, ImageDraw
D = r"E:\WorkBuddy\2026-11-19-09-50-35\tools\shots"
BOX = (45, 112, 157, 212)
S = 4
def load(e, i):
    return Image.open(os.path.join(D, "_blinkfix2_" + e, "%02d.png" % i)).convert("RGBA")
tiles = [("happy 睁眼", load("happy", 0)), ("happy 闭眼", load("happy", 5)),
         ("sleepy 睁眼", load("sleepy", 0)), ("sleepy 闭眼", load("sleepy", 5))]
out_tiles = []
for n, im in tiles:
    c = im.crop(BOX).resize(((BOX[2]-BOX[0])*S, (BOX[3]-BOX[1])*S), Image.LANCZOS)
    bg = Image.new("RGBA", c.size, (250,250,252,255)); bg.alpha_composite(c)
    out_tiles.append((n, bg))
pad, top = 10, 26
W = pad + (out_tiles[0][1].width + pad) * len(out_tiles)
H = out_tiles[0][1].height + top + pad
out = Image.new("RGB", (W, H), (255,255,255)); d = ImageDraw.Draw(out)
for i, (n, t) in enumerate(out_tiles):
    x = pad + i * (t.width + pad)
    out.paste(t.convert("RGB"), (x, top)); d.text((x+4, 7), n, fill=(20,20,20))
out.save(os.path.join(D, "_blinkfix_cmp.png"))
print("ok", out.size)
