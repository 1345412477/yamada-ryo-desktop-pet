# -*- coding: utf-8 -*-
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
R = r'E:\WorkBuddy\2026-11-19-09-50-35'
FONT = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)


def band(name, lo, hi, w=320):
    im = Image.open(os.path.join(A, name)).convert('RGBA')
    W, H = im.size
    c = im.crop((int(W * 0.06), int(H * lo), int(W * 0.94), int(H * hi)))
    c = c.resize((w, int(c.height * w / c.width)), Image.LANCZOS)
    bg = Image.new('RGBA', c.size, (246, 240, 230, 255))
    bg.alpha_composite(c)
    return bg.convert('RGB')


rows = [('waist', 0.50, 0.76, ['maid_stand_blush.png', 'maid_stand_happy.png']),
        ('head', 0.0, 0.235, ['maid_stand_drowsy.png', 'maid_stand_happy.png'])]
cells = []
for tag, lo, hi, names in rows:
    cells.append((tag, [band(n, lo, hi) for n in names]))

W = 320 * 2
H = sum(max(i.height for i in imgs) + 30 for _, imgs in cells)
out = Image.new('RGB', (W, H), (250, 251, 253))
d = ImageDraw.Draw(out)
y = 0
for tag, imgs in cells:
    d.text((6, y + 4), tag, fill=(20, 30, 50), font=FONT)
    y += 24
    for k, im in enumerate(imgs):
        out.paste(im, (k * 320, y))
    y += max(i.height for i in imgs) + 6
out.save(R + r'\_t_propcheck.png')
print('ok', out.size)
