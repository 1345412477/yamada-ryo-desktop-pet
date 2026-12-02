# -*- coding: utf-8 -*-
"""现版 normal / _orig normal / blink_2 的裙摆并排放大。"""
import os
from PIL import Image, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
JOBS = [('现版 normal', os.path.join(A, 'maid_stand_normal.png')),
        ('_orig normal', os.path.join(A, '_orig', 'maid_stand_normal.png')),
        ('blink_2', os.path.join(A, 'maid_stand_blink_2.png'))]
BOX = (0.12, 0.60, 0.88, 0.97)
CW, CH = 380, 380
cells = []
for name, p in JOBS:
    im = Image.open(p).convert('RGBA')
    if im.size != (640, 960):
        im = im.resize((640, 960), Image.LANCZOS)
    w, h = im.size
    c = im.crop((int(w * BOX[0]), int(h * BOX[1]), int(w * BOX[2]), int(h * BOX[3])))
    bg = Image.new('RGBA', c.size, (244, 235, 220, 255))
    bg.alpha_composite(c)
    cells.append((name, bg.convert('RGB').resize((CW, CH), Image.LANCZOS)))

out = Image.new('RGB', (CW * 3, CH + 26), (246, 248, 251))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
for i, (n, c) in enumerate(cells):
    out.paste(c, (i * CW, 26))
    d.text((i * CW + 8, 6), n, fill=(30, 40, 60), font=f)
p = os.path.join(A, '..', '_t_skirt3.png')
out.save(p)
print(p, out.size)
