# -*- coding: utf-8 -*-
"""扫一遍女仆装正面立绘，看裙摆那块是偏白还是偏黑。"""
import os
import glob
import numpy as np
from PIL import Image

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
files = sorted(glob.glob(os.path.join(A, 'maid_stand_*.png')))
print('%-28s %6s %6s %6s %6s' % ('file', 'W%', 'meanL', 'white%', 'dark%'))
rows = []
for f in files:
    im = Image.open(f).convert('RGBA')
    w, h = im.size
    box = (int(w * 0.22), int(h * 0.60), int(w * 0.78), int(h * 0.95))
    a = np.asarray(im.crop(box)).astype(np.float32)
    al = a[..., 3] > 140
    if al.sum() < 100:
        continue
    rgb = a[..., :3][al]
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    white = float((lum > 200).mean()) * 100
    dark = float((lum < 70).mean()) * 100
    rows.append((os.path.basename(f), w, lum.mean(), white, dark))
for n, w, m, wh, dk in rows:
    print('%-28s %6d %6.1f %6.1f %6.1f' % (n, w, m, wh, dk))
