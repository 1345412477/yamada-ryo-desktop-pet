# -*- coding: utf-8 -*-
"""把几帧女仆装的裙摆裁出来并排放大，看白边到底是哪帧白、哪帧黑。"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
NAMES = ['maid_stand_normal', 'maid_stand_blink', 'maid_stand_happy',
         'maid_stand_walk_0', 'maid_stand_sit_blink_9']
NAMES = ['maid_stand_normal', 'maid_stand_blink_2', 'maid_stand_happy',
         'maid_stand_walk_0', 'maid_stand_back']
BOX = (0.10, 0.55, 0.90, 0.95)
CW, CH = 300, 300

cells = []
for n in NAMES:
    p = os.path.join(A, n + '.png')
    im = Image.open(p).convert('RGBA')
    w, h = im.size
    c = im.crop((int(w * BOX[0]), int(h * BOX[1]), int(w * BOX[2]), int(h * BOX[3])))
    bg = Image.new('RGBA', c.size, (244, 235, 220, 255))
    bg.alpha_composite(c)
    cells.append((n, bg.convert('RGB').resize((CW, CH), Image.LANCZOS)))

out = Image.new('RGB', (CW * len(cells), CH + 26), (246, 248, 251))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
for i, (n, c) in enumerate(cells):
    out.paste(c, (i * CW, 26))
    d.text((i * CW + 6, 6), n.replace('maid_stand_', ''), fill=(30, 40, 60), font=f)
p = os.path.join(A, '..', '_t_skirt_cmp.png')
out.save(p)
print(p, out.size)
