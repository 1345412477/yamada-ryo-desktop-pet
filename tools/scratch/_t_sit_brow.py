# -*- coding: utf-8 -*-
"""坐姿眉毛粗细对比：睁眼 / 新闭眼 / 老闭眼"""
import os
from PIL import Image

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
BOX = (185, 290, 415, 400)
S = 4

names = [('sit_normal', 'sit_normal.png'),
         ('new blink', r'..\tools\shots\_stand_fix\sit_blink_1.png'),
         ('old blink', '_orig\\sit_blink_1_ghost.png')]

ims = []
for label, f in names:
    p = os.path.normpath(os.path.join(ROOT, f))
    im = Image.open(p).convert('RGB').crop(BOX)
    im = im.resize((im.width * S, im.height * S), Image.LANCZOS)
    ims.append((label, im))

w, h = ims[0][1].size
canvas = Image.new('RGB', (w, h * len(ims) + 8 * (len(ims) - 1)), 'white')
y = 0
for label, im in ims:
    canvas.paste(im, (0, y))
    y += h + 8
out = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_brow_cmp.png'
canvas.save(out)
print('saved', canvas.size)
