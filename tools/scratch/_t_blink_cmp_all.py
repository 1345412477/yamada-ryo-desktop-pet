# -*- coding: utf-8 -*-
"""站姿/坐姿新旧眨眼对比图"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
NEW = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_stand_fix'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_blink_all_cmp.png'

BOX = (180, 280, 420, 420)
S = 3


def crop(im):
    c = im.crop(BOX)
    return c.resize((c.width * S, c.height * S), Image.LANCZOS)


def row(prefix, files):
    ims = []
    for f in files:
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            ims.append((f, Image.open(p).convert('RGB')))
    return ims


rows = []
for tag, prefix in [('stand', 'stand'), ('sit', 'sit')]:
    old = [f'{prefix}_blink_{i}.png' for i in range(6)]
    new = [f'{prefix}_blink_{i}.png' for i in range(6)]
    rows.append((tag + ' 原版', [Image.open(os.path.join(ROOT, f)).convert('RGB') for f in old]))
    rows.append((tag + ' 修复', [Image.open(os.path.join(NEW, f)).convert('RGB') for f in new]))

w, h = crop(rows[0][1][0]).size
pad = 26
canvas = Image.new('RGB', (w * 6 + 6 * 4, (h + pad) * len(rows) + 4), 'white')
d = ImageDraw.Draw(canvas)
try:
    font = ImageFont.truetype('msyh.ttc', 18)
except Exception:
    font = ImageFont.load_default()

y = 2
for label, ims in rows:
    for i, im in enumerate(ims):
        x = i * (w + 4)
        canvas.paste(crop(im), (x, y + pad))
        if i == 0:
            d.text((x + 2, y + 3), label, fill='#222', font=font)
    y += h + pad
canvas.save(OUT)
print('saved', canvas.size)
