# -*- coding: utf-8 -*-
"""把 sit_normal 的两只眼睛单独量出来"""
import os
import numpy as np
from PIL import Image

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
im = Image.open(os.path.join(ROOT, 'sit_normal.png')).convert('RGBA')
a = np.array(im)
rgb = a[..., :3].astype(np.int16)
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]

iris = (r > 110) & (r < 215) & (g > 110) & (g < 200) & (b < 135) & (g >= b + 25) & (r >= b + 15)
ys, xs = np.where(iris)
print('虹膜 x 范围', xs.min(), xs.max(), ' y', ys.min(), ys.max())

# x 直方图，找两只眼的分界
hist = np.bincount(xs, minlength=640)
print('x 直方图（每 20px）:')
for i in range(200, 420, 20):
    print('  %3d-%3d  %d' % (i, i + 19, hist[i:i + 20].sum()))

# 用最大间隙切两簇
order = np.sort(np.unique(xs))
gaps = np.diff(order)
k = int(np.argmax(gaps))
split = int(order[k])
print('分界 x =', split, '间隙', int(gaps[k]))

for tag, sel in (('左眼', xs <= split), ('右眼', xs > split)):
    yy, xx = ys[sel], xs[sel]
    print('%s  虹膜 bbox x %d-%d  y %d-%d  (%d px)' % (
        tag, xx.min(), xx.max(), yy.min(), yy.max(), len(xx)))

# 眼睛周围皮肤色：右眼上方 20px 处
cx, cy = 350, max(0, ys.min() - 18)
print('眼上皮肤色', a[cy, cx][:3], '脸部', a[ys.max() + 40, 330][:3])
