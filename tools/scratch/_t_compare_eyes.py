# -*- coding: utf-8 -*-
"""站姿和坐姿的眼睛尺寸是否一致？能不能直接借用站姿的闭眼线"""
import os
import numpy as np
from PIL import Image

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'


def iris_bbox(name):
    a = np.array(Image.open(os.path.join(ROOT, name)).convert('RGBA'))
    rgb = a[..., :3].astype(np.int16)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    iris = (r > 110) & (r < 215) & (g > 110) & (g < 200) & (b < 135) & (g >= b + 25) & (r >= b + 15)
    ys, xs = np.where(iris)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()), len(xs)


for n in ('stand_normal.png', 'sit_normal.png', 'maid_stand_normal.png'):
    print(n, iris_bbox(n))

# 站姿 / 坐姿 右眼（画面右那只）单独量
def right_eye(name):
    a = np.array(Image.open(os.path.join(ROOT, name)).convert('RGBA'))
    rgb = a[..., :3].astype(np.int16)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    iris = (r > 110) & (r < 215) & (g > 110) & (g < 200) & (b < 135) & (g >= b + 25) & (r >= b + 15)
    ys, xs = np.where(iris)
    sel = xs > (xs.min() + xs.max()) / 2
    return int(xs[sel].min()), int(ys[sel].min()), int(xs[sel].max()), int(ys[sel].max())


for n in ('stand_normal.png', 'sit_normal.png'):
    print(n, '右眼', right_eye(n))
