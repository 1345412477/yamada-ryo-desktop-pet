# -*- coding: utf-8 -*-
"""比较 stand_guitar_0/1 两张立绘的差异区域，找出"拨弦"到底改了哪里。"""
from PIL import Image, ImageChops
import numpy as np

a = Image.open('pet_assets/stand_guitar_0.png').convert('RGBA')
b = Image.open('pet_assets/stand_guitar_1.png').convert('RGBA')
print('size', a.size, b.size)
d = np.abs(np.asarray(a, dtype=np.int16) - np.asarray(b, dtype=np.int16)).sum(axis=2)
mask = d > 24
ys, xs = np.nonzero(mask)
print('diff px', len(xs))
if len(xs):
    print('bbox', xs.min(), xs.max(), ys.min(), ys.max())
    # 按 100px 网格统计热点
    h, w = mask.shape
    for gy in range(0, h, 100):
        row = []
        for gx in range(0, w, 100):
            row.append(int(mask[gy:gy + 100, gx:gx + 100].sum()))
        print(gy, row)
Image.fromarray((mask * 255).astype(np.uint8)).save('_diff_mask.png')
