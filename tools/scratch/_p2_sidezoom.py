# -*- coding: utf-8 -*-
"""侧面/背面头部放大对比，专查眨眼贴片是否错位。"""
import os
from PIL import Image, ImageDraw, ImageFont

import pet_p2 as P

HERE = os.path.dirname(os.path.abspath(__file__))
YAWS = [45, 90, 135, 225, 270]
SCALE = 1.0


def shot(yaw, blink):
    st = P.Stage()
    st.outfit = 'maid'
    st.yaw = float(yaw)
    st.hair = 0.0
    st.skirt = 0.0
    st.sway = 0.0
    st.blink_t = 0.06 if blink else -1.0
    arr, sx = st.frame()
    im = Image.fromarray(arr, 'RGBA')
    if abs(sx - 1.0) > 0.003:
        im = im.resize((max(2, int(im.width * sx)), im.height), Image.BILINEAR)
    return im


# 头部区域（自然尺寸 640x960 下）
BOX = (60, 170, 360, 370)
cells = []
for b in (False, True):
    row = []
    for y in YAWS:
        im = shot(y, b)
        W, H = im.size
        box = (int(BOX[0] * W / 480.0), int(BOX[1] * H / 720.0),
               int(BOX[2] * W / 480.0), int(BOX[3] * H / 720.0))
        c = im.crop(box)
        bg = Image.new('RGBA', c.size, (238, 243, 249, 255))
        bg.alpha_composite(c)
        row.append(bg.convert('RGB').resize((c.width * 2, c.height * 2), Image.LANCZOS))
    cells.append(row)

cw, ch = cells[0][0].size
sheet = Image.new('RGB', (cw * 5, ch * 2 + 30), (232, 238, 246))
for r, row in enumerate(cells):
    for col, c in enumerate(row):
        sheet.paste(c, (col * cw, r * ch + 30))
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
except Exception:
    font = ImageFont.load_default()
for col, y in enumerate(YAWS):
    st = P.Stage()
    st.yaw = float(y)
    idx, _ = st.pick()
    d.text((col * cw + 8, 4), '%d° %s' % (y, ['正面', '右侧', '背面', '左侧'][idx]),
           fill=(60, 76, 100), font=font)
d.text((6, ch + 34), '下排 = 闭眼', fill=(200, 90, 90), font=font)
out = os.path.join(HERE, '_p2_side_zoom.png')
sheet.save(out)
print(out, sheet.size, os.path.getsize(out))
