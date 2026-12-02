# -*- coding: utf-8 -*-
"""量 sit_normal / sit_blink 的眼睛位置，为修闭眼帧做准备"""
import os
import numpy as np
from PIL import Image

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'


def load(n):
    return Image.open(os.path.join(ROOT, n)).convert('RGBA')


def bbox(a):
    ys, xs = np.where(a > 0)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


for n in ('sit_normal.png', 'sit_blink.png'):
    im = load(n)
    a = np.array(im)
    alpha = a[..., 3]
    print(n, 'bbox', bbox(alpha), 'size', im.size)

    rgb = a[..., :3].astype(np.int16)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    # 虹膜：偏黄绿
    iris = (r > 110) & (r < 215) & (g > 110) & (g < 200) & (b < 135) & (g >= b + 25) & (r >= b + 15)
    # 深色眼线
    dark = (r < 95) & (g < 95) & (b < 105)

    # 只看脸部区：bbox 高度的 20%~45%
    x0, y0, x1, y1 = bbox(alpha)
    hh = y1 - y0
    fy0, fy1 = int(y0 + hh * 0.20), int(y0 + hh * 0.48)
    face_slice = (slice(fy0, fy1), slice(x0, x1))

    mi = iris[face_slice]
    md = dark[face_slice]
    print('  虹膜像素', int(mi.sum()), '眼线像素', int(md.sum()))
    if mi.sum() > 50:
        ys, xs = np.where(mi)
        print('  虹膜 bbox x', int(xs.min()) + x0, int(xs.max()) + x0,
              ' y', int(ys.min()) + fy0, int(ys.max()) + fy0)
    if md.sum() > 50:
        ys, xs = np.where(md)
        print('  深色 bbox x', int(xs.min()) + x0, int(xs.max()) + x0,
              ' y', int(ys.min()) + fy0, int(ys.max()) + fy0)
