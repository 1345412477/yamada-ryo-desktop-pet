# -*- coding: utf-8 -*-
import numpy as np
from PIL import Image

P = r'C:\Users\Lenovo\AppData\Local\DoubaoWork\User Data\ClipboardTemp\ade2007b-14f9-4076-8955-5c5dfedd649e.png'
im = Image.open(P).convert('RGBA')
a = np.array(im)
print('size', im.size, 'mode', im.mode)
print('alpha minmax', a[..., 3].min(), a[..., 3].max())
# 找非白像素范围
rgb = a[..., :3].astype(int)
nonwhite = (rgb.min(axis=2) < 240)
ys, xs = np.where(nonwhite)
print('content bbox', xs.min(), ys.min(), xs.max(), ys.max())

# 逐行打印最外几行的非白像素分布
for y in range(0, 6):
    row = np.where(nonwhite[y])[0]
    print('row', y, 'count', len(row), row[:20] if len(row) else '')
for y in range(im.size[1] - 4, im.size[1]):
    row = np.where(nonwhite[y])[0]
    print('row', y, 'count', len(row), row[:20] if len(row) else '')
for x in range(0, 6):
    col = np.where(nonwhite[:, x])[0]
    print('col', x, 'count', len(col), col[:20] if len(col) else '')
for x in range(im.size[0] - 4, im.size[0]):
    col = np.where(nonwhite[:, x])[0]
    print('col', x, 'count', len(col), col[:20] if len(col) else '')

# 裁人物区域放大保存
box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
print('crop box', box, 'wh', box[2]-box[0], box[3]-box[1])
im.crop(box).resize(((box[2]-box[0])*3, (box[3]-box[1])*3), Image.NEAREST).save(
    r'E:\WorkBuddy\2026-11-19-09-50-35\_t_dash_crop.png')
