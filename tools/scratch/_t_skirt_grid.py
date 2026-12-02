# -*- coding: utf-8 -*-
"""把女仆装各帧的裙摆裁出来拼一张图，看哪几帧裙子颜色不对。"""
import os
import sys
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, 'pet_assets')

# 裙摆大概范围（原图 640x960）
BOX = (110, 520, 540, 800)

NAMES = ['maid_stand_normal', 'maid_stand_blink', 'maid_stand_blink_0',
         'maid_stand_blink_1', 'maid_stand_blink_2', 'maid_stand_blink_3',
         'maid_stand_blink_4', 'maid_stand_blink_5', 'maid_stand_happy',
         'maid_stand_sleepy', 'maid_stand_surprised', 'maid_stand_speechless',
         'maid_stand_angry', 'maid_stand_bored', 'maid_stand_drowsy',
         'maid_stand_blush', 'maid_stand_drink', 'maid_stand_read',
         'maid_stand_music', 'maid_stand_game', 'maid_stand_walk_0',
         'maid_stand_walk_1', 'maid_stand_guitar_0', 'maid_stand_guitar_1',
         'maid_sit_normal']

CW, CH = 200, 130
COLS = 5
PAD = 6
LBL = 16

rows = (len(NAMES) + COLS - 1) // COLS
W = COLS * (CW + PAD) + PAD
H = rows * (CH + PAD + LBL) + PAD
out = Image.new('RGB', (W, H), (226, 232, 240))
d = ImageDraw.Draw(out)

stats = []
for i, nm in enumerate(NAMES):
    p = os.path.join(ASSETS, nm + '.png')
    if not os.path.exists(p):
        print('MISSING', nm)
        continue
    im = Image.open(p).convert('RGBA')
    crop = im.crop(BOX)
    # 裙摆主色：取下半部不透明像素的中位色
    px = crop.crop((30, 60, BOX[2] - BOX[0] - 30, BOX[3] - BOX[1] - 10)).convert('RGB')
    arr = list(px.getdata())
    arr = [c for c in arr if not (c[0] > 245 and c[1] > 245 and c[2] > 245)]
    if arr:
        arr.sort(key=lambda c: sum(c))
        mid = arr[len(arr) // 2]
        dark = sum(1 for c in arr if sum(c) < 300) / float(len(arr))
    else:
        mid, dark = (0, 0, 0), 0
    stats.append((nm, mid, dark))

    thumb = crop.resize((CW, CH), Image.LANCZOS)
    bg = Image.new('RGB', (CW, CH), (255, 255, 255))
    bg.paste(thumb, (0, 0), thumb)
    x = PAD + (i % COLS) * (CW + PAD)
    y = PAD + (i // COLS) * (CH + PAD + LBL)
    out.paste(bg, (x, y))
    d.text((x + 2, y + CH + 2), nm.replace('maid_stand_', '')[:20], fill=(40, 50, 60))

out.save(os.path.join(ROOT, '_t_skirt_grid.png'))
print('saved', out.size)
print('%-24s %-16s %s' % ('frame', 'median', 'dark%%'))
for nm, mid, dark in stats:
    print('%-24s %-16s %.2f' % (nm.replace('maid_stand_', ''), str(mid), dark))
