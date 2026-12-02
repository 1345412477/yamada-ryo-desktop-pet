# -*- coding: utf-8 -*-
"""坐姿睁眼/闭眼帧：眼部特写（按 bbox 高度比例裁）"""
import os
from PIL import Image, ImageDraw

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_eyes_zoom.png'

names = ['sit_normal.png', 'sit_blink.png', 'sit_blink_0.png', 'sit_blink_1.png',
         'sit_blink_2.png', 'sit_blink_3.png', 'sit_blink_4.png', 'sit_blink_5.png']

crops = []
for n in names:
    im = Image.open(os.path.join(ROOT, n)).convert('RGBA')
    bb = im.getbbox()
    top, hh = bb[1], bb[3] - bb[1]
    box = (bb[0], int(top + hh * 0.21), bb[2], int(top + hh * 0.45))
    c = im.crop(box)
    scale = 460.0 / c.height
    c = c.resize((int(c.width * scale), 460), Image.LANCZOS)
    crops.append((n, c))

cols = 4
cw = max(c.width for _, c in crops)
ch = 460
pad = 14
W = pad + (cw + pad) * cols
H = pad + (ch + 34 + pad) * 2
cv = Image.new('RGB', (W, H), (248, 249, 251))
d = ImageDraw.Draw(cv)
for i, (n, c) in enumerate(crops):
    r, col = divmod(i, cols)
    x = pad + col * (cw + pad) + (cw - c.width) // 2
    y = pad + r * (ch + 34 + pad)
    d.text((x, y), n.replace('sit_', '').replace('.png', ''), fill=(30, 40, 60))
    cv.paste(c, (x, y + 22), c)
cv.save(OUT)
print('saved', cv.size)
