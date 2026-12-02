# -*- coding: utf-8 -*-
"""P2 按视角眨眼验证图：8 个朝向 × 睁眼/闭眼 两行对比。"""
import os
from PIL import Image, ImageDraw, ImageFont

import pet_p2 as P

HERE = os.path.dirname(os.path.abspath(__file__))
YAWS = [0, 45, 90, 135, 180, 225, 270, 315]
SCALE = 0.46


def shot(yaw, blink):
    st = P.Stage()
    st.outfit = 'maid'
    st.yaw = float(yaw)
    st.hair = 0.0
    st.skirt = 0.0
    st.sway = 0.0
    st.blink_t = 0.06 if blink else -1.0
    im = P.render_pil(st, SCALE)
    bg = Image.new('RGBA', im.size, (238, 243, 249, 255))
    bg.alpha_composite(im)
    return bg.convert('RGB')


imgs = [[shot(y, b) for y in YAWS] for b in (False, True)]
cw, ch = imgs[0][0].size
W, H = cw * len(YAWS), ch * 2 + 34
sheet = Image.new('RGB', (W, H), (232, 238, 246))
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20)
except Exception:
    font = ImageFont.load_default()

for r, row in enumerate(imgs):
    y0 = r * ch
    for c, im in enumerate(row):
        sheet.paste(im, (c * cw, y0))
    d.text((8, y0 + 6), '睁眼' if r == 0 else '闭眼', fill=(70, 86, 110), font=font)

for c, y in enumerate(YAWS):
    st = P.Stage()
    st.yaw = float(y)
    idx, _ = st.pick()
    label = ['正面', '右侧', '背面', '左侧'][idx]
    d.text((c * cw + 8, H - 28), '%d° %s' % (y, label), fill=(70, 86, 110), font=font)

out = os.path.join(HERE, '_p2_blink_grid.png')
sheet.save(out)
print(out, sheet.size, os.path.getsize(out))
