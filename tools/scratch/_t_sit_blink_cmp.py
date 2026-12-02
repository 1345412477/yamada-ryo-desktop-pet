# -*- coding: utf-8 -*-
"""新旧闭眼帧对比：上排原版（糊），下排重做"""
import os
from PIL import Image, ImageDraw

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
NEW = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_fix'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_fix_cmp.png'

BOX = (170, 270, 440, 415)      # 脸部
names = ['blink_0', 'blink_1', 'blink_2', 'blink_3', 'blink_4', 'blink_5']

rows = []
for base, tag in ((ROOT, '原版'), (NEW, '重做')):
    cells = []
    for n in names:
        p = os.path.join(base, 'sit_%s.png' % n)
        im = Image.open(p).convert('RGBA').crop(BOX)
        im = im.resize((int(im.width * 2.0), int(im.height * 2.0)), Image.LANCZOS)
        bg = Image.new('RGB', im.size, (249, 249, 251))
        bg.paste(im, (0, 0), im)
        cells.append((n, bg))
    rows.append((tag, cells))

cw, ch = rows[0][1][0][1].size
pad = 8
W = pad + (cw + pad) * 6
H = 30 + (ch + 34 + pad) * 2 + pad
cv = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(cv)
y = 6
for tag, cells in rows:
    d.text((pad, y), tag, fill=(20, 30, 50))
    y += 20
    x = pad
    for n, im in cells:
        cv.paste(im, (x, y + 12))
        d.text((x + 2, y - 2), n, fill=(60, 70, 90))
        x += cw + pad
    y += ch + 34

cv.save(OUT)
print('saved', cv.size)
