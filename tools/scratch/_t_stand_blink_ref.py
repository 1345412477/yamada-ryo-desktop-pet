# -*- coding: utf-8 -*-
"""看站姿闭眼帧是怎么画的，和坐姿对比"""
import os
import numpy as np
from PIL import Image, ImageDraw

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_stand_blink_ref.png'


def eyes_bbox(name):
    a = np.array(Image.open(os.path.join(ROOT, name)).convert('RGBA'))
    rgb = a[..., :3].astype(np.int16)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    iris = (r > 110) & (r < 215) & (g > 110) & (g < 200) & (b < 135) & (g >= b + 25) & (r >= b + 15)
    ys, xs = np.where(iris)
    if len(xs) < 40:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


names = ['stand_normal.png'] + ['stand_blink_%d.png' % i for i in range(6)]
cells = []
for n in names:
    im = Image.open(os.path.join(ROOT, n)).convert('RGBA')
    bb = eyes_bbox(n)
    if bb:
        x0, y0, x1, y1 = bb
    else:
        x0, y0, x1, y1 = 200, 300, 420, 380
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    box = (cx - 130, cy - 75, cx + 130, cy + 75)
    c = im.crop(box)
    c = c.resize((c.width * 2, c.height * 2), Image.LANCZOS)
    bg = Image.new('RGB', c.size, (250, 250, 252))
    bg.paste(c, (0, 0), c)
    cells.append((n.replace('.png', ''), bg, bb))

cw, ch = cells[0][1].size
cols = 4
rows = 2
pad = 10
W = pad + (cw + pad) * cols
H = pad + (ch + 30 + pad) * rows
cv = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(cv)
for i, (n, im, bb) in enumerate(cells):
    r, c = divmod(i, cols)
    x = pad + c * (cw + pad)
    y = pad + r * (ch + 30 + pad)
    d.text((x, y), '%s  eye=%s' % (n, bb), fill=(20, 30, 50))
    cv.paste(im, (x, y + 16))
cv.save(OUT)
print('saved', cv.size)
for n, _, bb in cells:
    print(n, bb)
