# -*- coding: utf-8 -*-
"""坐姿各帧 + 卡片图的裙摆是否也一致。"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
LW = np.array([0.299, 0.587, 0.114], np.float32)

JOBS = ['maid_sit_normal', 'maid_sit_blink', 'maid_sit_blink_0',
        'maid_sit_blink_1', 'maid_sit_blink_2', 'maid_sit_blink_3',
        'maid_sit_blink_4', 'maid_sit_blink_5']

print('%-20s %6s %6s' % ('frame', 'white%', 'lum'))
cells = []
for nm in JOBS:
    p = os.path.join(A, nm + '.png')
    if not os.path.exists(p):
        print('MISSING', nm)
        continue
    im = Image.open(p).convert('RGBA')
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    sub = a[int(h * 0.58):int(h * 0.98), int(w * 0.14):int(w * 0.86)]
    m = sub[..., 3] > 200
    lum = sub[..., :3][m] @ LW
    wr = float((lum > 195).mean() * 100)
    print('%-20s %6.1f %6.1f' % (nm, wr, float(lum.mean())))
    c = im.crop((int(w * 0.12), int(h * 0.55), int(w * 0.88), int(h * 0.99)))
    bg = Image.new('RGBA', c.size, (244, 236, 222, 255))
    bg.alpha_composite(c)
    cells.append((nm.replace('maid_sit_', ''), bg.convert('RGB').resize((180, 180),
                                                                        Image.LANCZOS)))

# 卡片图
for nm in ('card_stand_maid', 'card_guitar_maid'):
    p = os.path.join(A, nm + '.png')
    if not os.path.exists(p):
        continue
    im = Image.open(p).convert('RGBA')
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    print('%-20s size %dx%d' % (nm, w, h))
    c = im.resize((180, int(180 * h / w)), Image.LANCZOS)
    bg = Image.new('RGBA', c.size, (244, 236, 222, 255))
    bg.alpha_composite(c)
    cells.append((nm, bg.convert('RGB')))

COLS = 5
CW = CH = 180
out = Image.new('RGB', (COLS * CW, 2 * (CH + 22)), (246, 248, 251))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
for i, (n, c) in enumerate(cells):
    x = (i % COLS) * CW
    y = (i // COLS) * (CH + 22)
    out.paste(c, (x, y + 18))
    d.text((x + 4, y + 3), n, fill=(30, 40, 60), font=f)
out.save(r'E:\WorkBuddy\2026-11-19-09-50-35\_t_sit_card.png')
print('saved')
