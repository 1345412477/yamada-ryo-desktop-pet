# -*- coding: utf-8 -*-
"""扫描 pet_assets 里每张 PNG 的边界：看最外圈是否有断续的（虚线状）不透明像素。"""
import os, glob
import numpy as np
from PIL import Image

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
rows = []
for fp in sorted(glob.glob(os.path.join(A, '*.png'))):
    im = Image.open(fp).convert('RGBA')
    a = np.array(im)
    h, w = a.shape[:2]
    al = a[..., 3]
    edge = {
        'T': al[0, :], 'B': al[-1, :], 'L': al[:, 0], 'R': al[:, -1],
        'T2': al[1, :], 'B2': al[-2, :], 'L2': al[:, 1], 'R2': al[:, -2],
    }
    hits = {k: int((v > 8).sum()) for k, v in edge.items()}
    tot = sum(hits.values())
    if tot:
        rows.append((os.path.basename(fp), (w, h), hits))

print('files with edge pixels:', len(rows))
for n, sz, hh in rows[:40]:
    print('%-34s %-12s %s' % (n, sz, {k: v for k, v in hh.items() if v}))
