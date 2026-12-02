# -*- coding: utf-8 -*-
"""把所有女仆装站姿帧的猫耳裁出来对比，并量耳朵的外框尺寸，看哪几帧不一样。"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\_t_ear_grid.png'

NAMES = ['normal'] + ['blink_%d' % i for i in range(6)] + \
        ['happy', 'sleepy', 'surprised', 'speechless', 'angry', 'bored',
         'drowsy', 'blush']

print('%-16s %-22s %6s %6s %6s' % ('frame', 'ear bbox', 'w', 'h', 'px'))
rows = []
for nm in NAMES:
    p = os.path.join(A, 'maid_stand_%s.png' % nm)
    if not os.path.exists(p):
        print('MISSING', nm)
        continue
    im = Image.open(p).convert('RGBA')
    a = np.asarray(im)
    h, w = a.shape[:2]
    band = a[:int(h * 0.26), :, 3] > 120            # 只看头顶那一带
    ys, xs = np.where(band)
    if len(xs):
        bbox = (xs.min(), ys.min(), xs.max(), ys.max())
        bw, bh = xs.max() - xs.min(), ys.max() - ys.min()
    else:
        bbox, bw, bh = (0, 0, 0, 0), 0, 0
    rows.append((nm, bbox, bw, bh, int(band.sum())))
    print('%-16s %-22s %6d %6d %6d' % (nm, str(bbox), bw, bh, band.sum()))

CW, CH = 250, 120
COLS = 4
cells = []
for nm, bbox, bw, bh, px in rows:
    im = Image.open(os.path.join(A, 'maid_stand_%s.png' % nm)).convert('RGBA')
    w, h = im.size
    c = im.crop((int(w * 0.12), int(h * 0.02), int(w * 0.88), int(h * 0.21)))
    bg = Image.new('RGBA', c.size, (246, 240, 230, 255))
    bg.alpha_composite(c)
    cells.append((nm, bg.convert('RGB').resize((CW, CH), Image.LANCZOS), bw, bh))

r = (len(cells) + COLS - 1) // COLS
out = Image.new('RGB', (COLS * CW, r * (CH + 24)), (250, 251, 253))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
for i, (nm, c, bw, bh) in enumerate(cells):
    x = (i % COLS) * CW
    y = (i // COLS) * (CH + 24)
    out.paste(c, (x, y + 20))
    d.text((x + 4, y + 3), '%s  w%d' % (nm, bw), fill=(30, 40, 60), font=f)
out.save(OUT)
print('saved', out.size)
