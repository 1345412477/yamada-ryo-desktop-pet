# -*- coding: utf-8 -*-
"""量一下几个候选 normal 的裙摆白比例，看哪个跟其它帧一致；顺便出一张对比图。"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
JOBS = [('现版 normal', os.path.join(A, 'maid_stand_normal.png')),
        ('_t_normal_fix', os.path.join(A, '_t_normal_fix.png')),
        ('_orig normal', os.path.join(A, '_orig', 'maid_stand_normal.png')),
        ('blink_2（基准）', os.path.join(A, 'maid_stand_blink_2.png')),
        ('angry（基准）', os.path.join(A, 'maid_stand_angry.png'))]

BOX = (0.18, 0.58, 0.82, 0.96)      # 与实机测量同口径


def white_ratio(im):
    w, h = im.size
    c = im.crop((int(w * BOX[0]), int(h * BOX[1]), int(w * BOX[2]), int(h * BOX[3])))
    a = np.asarray(c).astype(np.float32)
    m = a[..., 3] > 200
    if not m.sum():
        return 0.0, 0.0
    lum = a[..., :3][m] @ np.array([0.299, 0.587, 0.114], np.float32)
    return float((lum > 195).mean() * 100), float(lum.mean())


cells = []
for name, p in JOBS:
    im = Image.open(p).convert('RGBA')
    if im.size != (640, 960):
        im = im.resize((640, 960), Image.LANCZOS)
    wr, ml = white_ratio(im)
    print('%-16s white %5.1f  lum %6.1f  %s' % (name, wr, ml, im.size))
    w, h = im.size
    c = im.crop((int(w * 0.10), int(h * 0.58), int(w * 0.92), int(h * 0.98)))
    bg = Image.new('RGBA', c.size, (244, 236, 222, 255))
    bg.alpha_composite(c)
    cells.append((name, bg.convert('RGB').resize((330, 330), Image.LANCZOS)))

out = Image.new('RGB', (330 * len(cells), 356), (246, 248, 251))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
for i, (n, c) in enumerate(cells):
    out.paste(c, (i * 330, 26))
    d.text((i * 330 + 8, 5), n, fill=(30, 40, 60), font=f)
out.save(r'E:\WorkBuddy\2026-11-19-09-50-35\_t_skirt_candidates.png')
print('saved')
