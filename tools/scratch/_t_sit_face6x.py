# -*- coding: utf-8 -*-
"""放大看 sit_normal / sit_blink 的脸，确定眼睛和闭眼线的精确位置"""
import os
from PIL import Image, ImageDraw

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_face6x.png'

# normal 虹膜 bbox x210-391 y313-371，往外扩一圈
BOX = (170, 275, 430, 410)

pairs = []
for n in ('sit_normal.png', 'sit_blink.png'):
    im = Image.open(os.path.join(ROOT, n)).convert('RGBA')
    c = im.crop(BOX)
    c = c.resize((c.width * 5, c.height * 5), Image.LANCZOS)
    bg = Image.new('RGB', c.size, (250, 250, 252))
    bg.paste(c, (0, 0), c)
    pairs.append((n, bg))

W = pairs[0][1].width * 2 + 30
H = pairs[0][1].height + 40
cv = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(cv)
x = 10
for n, im in pairs:
    cv.paste(im, (x, 30))
    d.text((x, 10), n, fill=(20, 30, 50))
    x += im.width + 10
cv.save(OUT)
print('saved', cv.size, 'box', BOX)
