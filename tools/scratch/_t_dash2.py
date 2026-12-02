# -*- coding: utf-8 -*-
import numpy as np
from PIL import Image

P = r'C:\Users\Lenovo\AppData\Local\DoubaoWork\User Data\ClipboardTemp\ade2007b-14f9-4076-8955-5c5dfedd649e.png'
im = Image.open(P).convert('RGB')
a = np.array(im).astype(int)
h, w = a.shape[:2]
g = a.mean(axis=2)

# 内容区（去掉标题栏）
CROP_TOP = 33
sub = g[CROP_TOP:, :]
print('content', sub.shape)
for thr in (252, 250, 245, 235):
    m = sub < thr
    print('thr', thr, 'count', int(m.sum()))

# 逐行看非纯白像素的 x 范围（前/后若干行）
m = sub < 250
ys, xs = np.where(m)
print('bbox in content', xs.min(), ys.min(), xs.max(), ys.max())

# 检查是否存在矩形框线：某一行/列几乎连续有像素
rowcnt = m.sum(axis=1)
colcnt = m.sum(axis=0)
print('rows with >50% width:', [(i + CROP_TOP, int(c)) for i, c in enumerate(rowcnt) if c > sub.shape[1] * 0.5][:10])
print('cols with >50% height:', [(i, int(c)) for i, c in enumerate(colcnt) if c > sub.shape[0] * 0.5][:10])

# 找最淡的灰：统计 235-252 区间的行分布
soft = (g > 235) & (g < 252)
print('soft pixels', int(soft.sum()))
ys2, xs2 = np.where(soft)
if len(ys2):
    print('soft bbox', xs2.min(), ys2.min(), xs2.max(), ys2.max())
    # 印出几个采样
    for i in range(0, min(len(ys2), 3000), 500):
        print('  ', ys2[i], xs2[i], a[ys2[i], xs2[i]])
