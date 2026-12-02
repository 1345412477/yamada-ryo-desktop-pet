# -*- coding: utf-8 -*-
"""normal 与 blink_2 在裙摆区对齐程度 + 差异区域在哪。"""
import os
import numpy as np
from PIL import Image

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'


def load(n):
    return np.asarray(Image.open(os.path.join(A, n + '.png')).convert('RGBA')
                      .resize((640, 960), Image.LANCZOS)).astype(np.float32)


a = load('maid_stand_normal')
b = load('maid_stand_blink_2')
h, w = a.shape[:2]
for y0f in (0.30, 0.45, 0.55, 0.62):
    y0 = int(h * y0f)
    A_ = a[y0:, :, :3]
    B_ = b[y0:, :, :3]
    d = np.abs(A_ - B_).max(axis=2)
    solid = (a[y0:, :, 3] > 128) | (b[y0:, :, 3] > 128)
    big = (d > 40) & solid
    print('y>%.2f  solid=%6d  diff>40=%6d (%.2f%%)  mean=%.1f'
          % (y0f, solid.sum(), big.sum(), big.sum() * 100.0 / max(1, solid.sum()),
             d[solid].mean()))

# 差异分布：按行统计
d = np.abs(a[..., :3] - b[..., :3]).max(axis=2)
solid = (a[..., 3] > 128) | (b[..., 3] > 128)
rows = ((d > 40) & solid).sum(axis=1)
band = [(i, int(rows[i:i + 40].sum())) for i in range(0, h, 40)]
print('rows(每40行):', band)
