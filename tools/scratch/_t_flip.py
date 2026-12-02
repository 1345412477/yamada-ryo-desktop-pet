# -*- coding: utf-8 -*-
"""把同一帧水平翻转，看左右耳互换后差别有多大——验证"转身镜像"是不是原因。"""
import os
from PIL import Image, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\_t_flip_ears.png'

im = Image.open(os.path.join(A, 'maid_stand_normal.png')).convert('RGBA')
w, h = im.size
flip = im.transpose(Image.FLIP_LEFT_RIGHT)

BOX = (int(w * 0.10), int(h * 0.01), int(w * 0.90), int(h * 0.23))
CW = 560

cells = []
for tag, src in (('原朝向', im), ('镜像后（转身回来）', flip)):
    c = src.crop(BOX)
    bg = Image.new('RGBA', c.size, (246, 240, 230, 255))
    bg.alpha_composite(c)
    cells.append((tag, bg.convert('RGB').resize(
        (CW, int(c.height * CW / float(c.width))), Image.LANCZOS)))

H = sum(c.height for _, c in cells) + 30 * len(cells) + 10
out = Image.new('RGB', (CW, H), (250, 251, 253))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
y = 8
for tag, c in cells:
    d.text((8, y), tag, fill=(30, 40, 60), font=f)
    y += 26
    out.paste(c, (0, y))
    y += c.height + 6
out.save(OUT)
print('saved', out.size)
