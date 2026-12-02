"""抹掉横线笔画：用笔画正上方的皮肤像素补齐，保留下巴与衣领"""
from PIL import Image
import numpy as np

SRC = 'peek_out/maid_bot_small_matte.png'
im = Image.open(SRC).convert('RGBA')
a = np.array(im)
H, W = a.shape[:2]

x0, x1, y0, y1 = 348, 610, 850, 882
sub = a[y0:y1, x0:x1].copy()
alpha = sub[:, :, 3]
lum = sub[:, :, 0] * 0.3 + sub[:, :, 1] * 0.59 + sub[:, :, 2] * 0.11
line = (alpha > 8) & (lum < 140)

keep = np.zeros_like(line)
for r in range(line.shape[0]):
    runs, s = [], None
    for i, v in enumerate(line[r]):
        if v and s is None:
            s = i
        elif not v and s is not None:
            runs.append((s, i - 1)); s = None
    if s is not None:
        runs.append((s, len(line[r]) - 1))
    for s, e in runs:
        if e - s >= 40:
            keep[r, s:e + 1] = True

out = sub.copy()
for r in range(keep.shape[0]):
    for c in np.where(keep[r])[0]:
        u = r - 1
        while u >= 0 and keep[u, c]:
            u -= 1
        src = u if u >= 0 else None
        if src is None:
            d = r + 1
            while d < keep.shape[0] and keep[d, c]:
                d += 1
            src = d if d < keep.shape[0] else None
        if src is None:
            continue
        out[r, c] = sub[src, c]

a[y0:y1, x0:x1] = out
img = Image.fromarray(a, 'RGBA')
bb = img.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
img = img.crop(bb)
img.save('peek_out/maid_bot_small_clean.png')

t = img.crop((0, 0, img.width, min(918 - bb[1], img.height)))
bb2 = t.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
t = t.crop(bb2)
t.save('peek_out/maid_bot_small_cut.png')
print('ok', img.size, t.size, int(keep.sum()))
