# -*- coding: utf-8 -*-
"""在看书立绘里精确量出"纸"的像素范围（把皮肤、白衣服排除掉）。"""
import numpy as np
from PIL import Image

def paper_mask(path):
    a = np.asarray(Image.open(path).convert('RGBA')).astype(np.int16)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    rr, gg, bb = r.astype(int), g.astype(int), b.astype(int)
    v = np.maximum(np.maximum(rr, gg), bb)
    mn = np.minimum(np.minimum(rr, gg), bb)
    sat = v - mn
    paper = (al > 200) & (v > 168) & (v < 250) & (sat < 26) & (rr - gg < 16) & (gg - bb > -6)
    # 白衣服：几乎纯白且饱和极低 -> 也排除（纸没有衣服那么白）
    white = (v > 236) & (sat < 10)
    return paper & ~white, a

for path, xr, yr in (('pet_assets/maid_stand_read.png', (140, 480), (470, 700)),
                     ('pet_assets/stand_read.png', (140, 480), (470, 700)),
                     ('pet_assets/stage_stand_read.png', (140, 480), (470, 700))):
    m, a = paper_mask(path)
    sub = m[yr[0]:yr[1], xr[0]:xr[1]]
    print('==', path)
    ys = []
    for y in range(0, sub.shape[0], 6):
        xs = np.nonzero(sub[y])[0]
        if len(xs) > 6:
            ys.append((y + yr[0], xs.min() + xr[0], xs.max() + xr[0], len(xs)))
    for row in ys[:40]:
        print('  y=%4d  x %4d..%4d  n=%d' % row)
