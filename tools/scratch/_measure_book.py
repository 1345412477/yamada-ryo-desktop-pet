# -*- coding: utf-8 -*-
"""量看书立绘里"纸页扇形/书页"那块浅色区域的范围（各套服装分别量）。"""
import numpy as np
from PIL import Image
import glob

def measure(path):
    im = Image.open(path).convert('RGBA')
    a = np.asarray(im).astype(np.int16)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    # 纸色：亮、偏暖（R>=G>B），排除纯白背景（背景 alpha=0 已排除）
    cream = (al > 200) & (r > 200) & (g > 190) & (b > 170) & (r >= b + 10) & (r - b < 55)
    ys, xs = np.nonzero(cream)
    if not len(xs):
        return None
    # 取像素最多的那一块（按行直方图粗定位）
    return dict(path=path, n=int(len(xs)),
                x0=int(xs.min()), x1=int(xs.max()), y0=int(ys.min()), y1=int(ys.max()),
                cx=float(xs.mean()), cy=float(ys.mean()),
                w=im.size[0], h=im.size[1])

for f in ['pet_assets/stand_read.png', 'pet_assets/maid_stand_read.png',
          'pet_assets/stage_stand_read.png']:
    m = measure(f)
    print(m)
    if m:
        print('  norm u %.3f..%.3f  v %.3f..%.3f  (canvas %dx%d)' % (
            m['x0']/m['w'], m['x1']/m['w'], m['y0']/m['h'], m['y1']/m['h'], m['w'], m['h']))
        # 每 20 行统计 cream 的左右边，看纸页是斜的还是一整块
        im = Image.open(f).convert('RGBA')
        a = np.asarray(im).astype(np.int16)
        r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
        cream = (al > 200) & (r > 200) & (g > 190) & (b > 170) & (r >= b + 10) & (r - b < 55)
        for y in range(m['y0'], min(m['y1'] + 1, m['y0'] + 200), 12):
            xs = np.nonzero(cream[y])[0]
            if len(xs):
                print('   y=%4d  x %4d..%4d  count %d' % (y, xs.min(), xs.max(), len(xs)))
