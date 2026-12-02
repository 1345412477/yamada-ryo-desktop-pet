"""离线出转台角度对照图，不开窗"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from PyQt5.QtWidgets import QApplication
import pet3d_p0 as P

app = QApplication(sys.argv)
angles = [0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330]
st = P.Stage()
st.outfit = 'maid'
tiles = []
for a in angles:
    st.yaw = float(a)
    st.sway = 0.0
    st.hair = 0.0
    im = P.render_pil(st, scale=0.40)
    bg = Image.new('RGBA', im.size, (238, 242, 248, 255))
    bg.alpha_composite(im)
    tiles.append((a, bg.convert('RGB')))

W, H = tiles[0][1].size
c = Image.new('RGB', (W * 6, H * 2), (238, 242, 248))
try:
    F = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception:
    F = ImageFont.load_default()
d = ImageDraw.Draw(c)
for i, (a, im) in enumerate(tiles):
    x, y = (i % 6) * W, (i // 6) * H
    c.paste(im, (x, y))
    d.text((x + 6, y + 4), '%d' % a, fill=(90, 100, 120), font=F)
c.save('_p0_sheet.png')
print('neck', st.model().neck, 'top', st.model().top, 'size', c.size)
