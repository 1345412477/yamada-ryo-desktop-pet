import os
import numpy as np
from PIL import Image, ImageDraw
D = r"E:\WorkBuddy\2026-11-19-09-50-35\tools\shots"

def load(e, i):
    return Image.open(os.path.join(D, "_blinkfix2_" + e, "%02d.png" % i)).convert("RGBA")

def headbox(im):
    a = np.array(im)[..., 3]
    ys, xs = np.where(a > 60)
    x0, x1, y0 = xs.min(), xs.max(), ys.min()
    return (max(0, x0 - 4), max(0, y0 - 6), min(im.width, x1 + 4), y0 + int((ys.max() - y0) * 0.42))

base0 = load("happy", 0)
BOX = headbox(base0)
print("head box", BOX)

def diff_idx(e):
    b = np.array(load(e, 0).crop(BOX)).astype(np.int16)
    best, bi = -1, 0
    for i in range(1, 40):
        d = np.abs(np.array(load(e, i).crop(BOX)).astype(np.int16) - b).sum()
        if d > best: best, bi = d, i
    return bi

idxs = {e: diff_idx(e) for e in ("happy", "sleepy")}
print("closed frames", idxs)

S = 4
tiles = []
for e in ("happy", "sleepy"):
    for tag, idx in (("open", 0), ("closed", idxs[e])):
        c = load(e, idx).crop(BOX)
        c = c.resize((c.width * S, c.height * S), Image.LANCZOS)
        bg = Image.new("RGBA", c.size, (250, 250, 252, 255)); bg.alpha_composite(c)
        tiles.append((e + " " + tag, bg))
pad, top = 10, 26
W = pad + (tiles[0][1].width + pad) * len(tiles)
H = tiles[0][1].height + top + pad
out = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(out)
for i, (n, t) in enumerate(tiles):
    x = pad + i * (t.width + pad)
    out.paste(t.convert("RGB"), (x, top)); d.text((x + 4, 7), n, fill=(20, 20, 20))
out.save(os.path.join(D, "_blinkfix_cmp.png"))
print("cmp", out.size)

frames = []
for e in ("happy", "sleepy"):
    for _ in range(2):
        for i in range(40):
            im = load(e, i)
            im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
            bg = Image.new("RGB", im.size, (250, 250, 252)); bg.paste(im, (0, 0), im)
            ImageDraw.Draw(bg).text((10, 8), e, fill=(40, 40, 48))
            frames.append(bg)
frames[0].save(os.path.join(D, "_blinkfix.gif"), save_all=True, append_images=frames[1:], duration=35, loop=0)
print("gif", len(frames))
