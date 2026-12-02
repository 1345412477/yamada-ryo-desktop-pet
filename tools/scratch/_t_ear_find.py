# -*- coding: utf-8 -*-
"""逐帧比对女仆装站姿的耳朵区，找那一张不一样的。"""
import os, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\_t_ear_outlier.png'

SKIP = ('peek', 'pupil', 'walk', 'side', 'back', 'grab')
files = [f for f in sorted(glob.glob(os.path.join(A, 'maid_stand_*.png')))
         if not any(s in os.path.basename(f) for s in SKIP)]

arrs, names = [], []
for fp in files:
    im = Image.open(fp).convert('RGBA')
    w, h = im.size
    box = (int(w * 0.10), int(h * 0.005), int(w * 0.90), int(h * 0.235))
    c = im.crop(box)
    c = c.resize((400, int(c.height * 400 / c.width)), Image.LANCZOS)
    bg = Image.new('RGBA', c.size, (246, 240, 230, 255))
    bg.alpha_composite(c)
    arrs.append(np.asarray(bg.convert('RGB'), dtype=np.float32))
    names.append(os.path.basename(fp).replace('maid_stand_', '').replace('.png', ''))

H = min(a.shape[0] for a in arrs)
arrs = [a[:H] for a in arrs]
stack = np.stack(arrs)
med = np.median(stack, axis=0)

scores = []
for n, a in zip(names, arrs):
    d = np.abs(a - med).mean(axis=2)
    scores.append((float(d.mean()), int((d > 24).sum()), n))
scores.sort(reverse=True)
print('%-16s %8s %8s' % ('frame', 'meandiff', 'bigpx'))
for s, big, n in scores:
    print('%-16s %8.2f %8d' % (n, s, big))

# 拼图：按差异排序
CW = 400
cols, rows = 3, int(np.ceil(len(arrs) / 3.0))
cellH = H + 26
out = Image.new('RGB', (CW * cols, cellH * rows), (250, 251, 253))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
order = [n for _, _, n in scores]
idx = {n: i for i, n in enumerate(names)}
for k, n in enumerate(order):
    cx, cy = (k % cols) * CW, (k // cols) * cellH
    out.paste(Image.fromarray(arrs[idx[n]].astype(np.uint8)), (cx, cy + 22))
    s = [x for x in scores if x[2] == n][0]
    d.text((cx + 4, cy + 3), '%s  %.2f' % (n, s[0]), fill=(30, 40, 60), font=f)
out.save(OUT)
print('saved', out.size)
