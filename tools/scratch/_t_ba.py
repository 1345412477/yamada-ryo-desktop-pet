# -*- coding: utf-8 -*-
"""修前 / 修后 / 眨眼帧 三联对比，交付用。"""
import os
from PIL import Image, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\_st_skirt_before_after.png'

JOBS = [('修前（平常脸）', os.path.join(A, '_orig', 'maid_stand_normal_whitehem.png')),
        ('修后（平常脸）', os.path.join(A, 'maid_stand_normal.png')),
        ('眨眼的某一帧', os.path.join(A, 'maid_stand_blink_2.png'))]

CW, CH = 400, 420
cells = []
for name, p in JOBS:
    im = Image.open(p).convert('RGBA')
    if im.size != (640, 960):
        im = im.resize((640, 960), Image.LANCZOS)
    w, h = im.size
    c = im.crop((int(w * 0.12), int(h * 0.55), int(w * 0.90), int(h * 0.99)))
    bg = Image.new('RGBA', c.size, (245, 238, 226, 255))
    bg.alpha_composite(c)
    cells.append((name, bg.convert('RGB').resize((CW, CH), Image.LANCZOS)))

out = Image.new('RGB', (CW * len(cells), CH + 42), (248, 250, 252))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 19)
for i, (n, c) in enumerate(cells):
    out.paste(c, (i * CW, 42))
    d.text((i * CW + 14, 12), n, fill=(34, 44, 66), font=f)
out.save(OUT)
print('saved', out.size)
