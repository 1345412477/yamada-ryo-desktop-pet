import os
from PIL import Image, ImageDraw
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
D = os.path.join(ROOT, "tools", "shots")

def load(e, i):
    return Image.open(os.path.join(D, "_blinkfix_" + e, "%02d.png" % i)).convert("RGBA")

# 找闭眼帧：与第 0 帧差异最大的那一帧
import numpy as np
def closed_idx(e):
    base = np.array(load(e, 0)).astype(np.int16)
    best, bi = -1, 0
    for i in range(1, 26):
        d = np.abs(np.array(load(e, i)).astype(np.int16) - base).sum()
        if d > best:
            best, bi = d, i
    return bi

for e in ("happy", "sleepy"):
    print(e, "closed at", closed_idx(e))

box = (58, 34, 148, 124)
S = 4
tiles = []
for e in ("happy", "sleepy"):
    ci = closed_idx(e)
    for tag, idx in (("睁眼", 0), ("闭眼", ci)):
        c = load(e, idx).crop(box)
        c = c.resize((c.width * S, c.height * S), Image.LANCZOS)
        bg = Image.new("RGBA", c.size, (250, 250, 252, 255))
        bg.alpha_composite(c)
        tiles.append((e + " " + tag, bg))
pad, top = 10, 28
W = pad + (tiles[0][1].width + pad) * len(tiles)
H = tiles[0][1].height + top + pad
out = Image.new("RGB", (W, H), (255, 255, 255))
d = ImageDraw.Draw(out)
for i, (n, t) in enumerate(tiles):
    x = pad + i * (t.width + pad)
    out.paste(t.convert("RGB"), (x, top))
    d.text((x + 4, 8), n, fill=(20, 20, 20))
out.save(os.path.join(D, "_blinkfix_cmp.png"))
print("cmp", out.size)

frames = []
for e in ("happy", "sleepy"):
    for i in list(range(0, 18)) + list(range(18, 26)):
        im = load(e, i).resize((400, 566), Image.LANCZOS)
        bg = Image.new("RGB", im.size, (250, 250, 252))
        bg.paste(im, (0, 0), im)
        dr = ImageDraw.Draw(bg)
        dr.text((8, 6), e, fill=(40, 40, 48))
        frames.append(bg)
frames[0].save(os.path.join(D, "_blinkfix.gif"), save_all=True, append_images=frames[1:], duration=45, loop=0)
print("gif frames", len(frames))
