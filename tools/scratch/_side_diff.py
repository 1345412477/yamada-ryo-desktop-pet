# -*- coding: utf-8 -*-
"""查侧视闭眼贴片到底改动了哪些像素：睁/闭/差异 三联图 + 差分包围盒。"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, 'pet_assets')
NAT = (640, 960)

op = Image.open(os.path.join(A, 'maid_stand_side.png')).convert('RGBA').resize(NAT, Image.LANCZOS)
cl = Image.open(os.path.join(A, 'maid_eyes_closed_side.png')).convert('RGBA').resize(NAT, Image.LANCZOS)

o = np.asarray(op).astype(np.int16)
c = np.asarray(cl).astype(np.int16)
diff = np.abs(c[:, :, :3] - o[:, :, :3]).max(axis=2)
diff = np.where((o[:, :, 3] > 40) | (c[:, :, 3] > 40), diff, 0)

for thr in (12, 24, 40):
    ys, xs = np.where(diff > thr)
    if len(ys):
        print('thr>%d  bbox x %d..%d  y %d..%d  count %d' % (thr, xs.min(), xs.max(), ys.min(), ys.max(), len(ys)))

# 三联
bg = Image.new('RGB', (NAT[0] * 3, NAT[1]), (238, 243, 249))
for i, im in enumerate([op, cl]):
    b = Image.new('RGBA', NAT, (238, 243, 249, 255))
    b.alpha_composite(im)
    bg.paste(b.convert('RGB'), (i * NAT[0], 0))
hm = np.zeros((NAT[1], NAT[0], 3), np.uint8)
hm[:, :, 0] = np.clip(diff * 4, 0, 255)
bg.paste(Image.fromarray(hm), (2 * NAT[0], 0))

# 画框
from PIL import ImageDraw
d = ImageDraw.Draw(bg)
BOX = (133, 262, 228, 352)
for i in range(3):
    d.rectangle([i * NAT[0] + BOX[0], BOX[1], i * NAT[0] + BOX[2], BOX[3]], outline=(255, 0, 0), width=3)
out = os.path.join(HERE, '_side_diff.png')
bg.resize((bg.width // 2, bg.height // 2), Image.LANCZOS).save(out)
print(out, os.path.getsize(out))
