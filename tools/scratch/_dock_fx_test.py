"""底部星光 + 窗口上下沿吸附的渲染验证"""
import sys
import time as _rt
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QRect
from PyQt5.QtGui import QImage
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import desktop_pet as dp


class Clock:
    t = 0.0

    def perf_counter(self):
        return self.t

    def __getattr__(self, k):
        return getattr(_rt, k)


clk = Clock()
clk.time = _rt.time
dp.time = clk

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()


def grab():
    img = pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    b = img.bits()
    b.setsize(img.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(img.height(), img.bytesPerLine() // 4, 4)[:, :img.width(), ]
    return Image.fromarray(np.ascontiguousarray(a[:, :, [2, 1, 0, 3]]))


try:
    F = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
except Exception:
    F = ImageFont.load_default()

# ---- 1. 底部吸附 + 星光，连着四拍 ----
pet.set_outfit('maid')
pet.bubble_alpha = 0
pet.edge = None
pet.dock('bottom')
shots = []
for t in (0.0, 0.6, 1.2, 1.8, 2.4):
    clk.t = t
    for _ in range(6):
        app.processEvents()
        pet.repaint()
        app.processEvents()
    shots.append(grab())

W = sum(s.width for s in shots[:3])
h = max(s.height for s in shots[:3])
CW, CH, TB = 900, 400, 44
canvas = Image.new('RGB', (CW, CH), (223, 230, 240))
d = ImageDraw.Draw(canvas)
for y in range(0, CH - TB, 30):
    d.line([(0, y), (CW, y)], fill=(231, 237, 245))
for i, im in enumerate(shots):
    bb = im.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
    x = 10 + i * 176
    py = CH - TB - bb[3]
    canvas.paste(im, (x, py), im)
    d.text((x + 4, py - 18), 't=%.1fs' % (0.0, 0.6, 1.2, 1.8, 2.4)[i], fill=(92, 104, 124), font=F)
d.rectangle((0, CH - TB, CW, CH), fill=(27, 33, 44))
d.line((0, CH - TB, CW, CH - TB), fill=(104, 118, 145), width=2)
canvas.save('_bottom_spark5.png')

# ---- 2. 窗口上沿 / 下沿吸附 ----
FAKE = QRect(260, 210, 900, 520)
dp._win_rect = lambda hwnd, scale=1.0: FAKE
for edge in ('wtop', 'wbot'):
    pet.edge = None
    pet.dock(edge, 424242)
    pet.repaint()
    app.processEvents()
    im = grab()
    bb = im.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
    print(edge, 'win', (pet.x(), pet.y()), 'bbox', bb,
          'fist_line_global', pet.y() + bb[3])

# ---- 3. 合成一张"窗口上下沿"示意 ----
CW2, CH2 = 980, 560
cv = Image.new('RGB', (CW2, CH2), (214, 223, 236))
d = ImageDraw.Draw(cv)
d.rectangle((40, 90, 940, 500), fill=(248, 250, 253), outline=(150, 165, 190), width=2)
d.rectangle((40, 90, 940, 128), fill=(233, 239, 248), outline=(150, 165, 190), width=2)
d.text((52, 100), '应用窗口（示意）', fill=(90, 104, 126), font=F)
d.text((60, 46), '上沿线：人探出在窗口上方', fill=(88, 100, 120), font=F)
d.text((60, 512), '下沿线：人探出在窗口下方的那条线上', fill=(88, 100, 120), font=F)
for edge, yline in (('wtop', 90), ('wbot', 500)):
    pet.edge = None
    pet.dock(edge, 424242)
    pet.repaint()
    im = grab()
    bb = im.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
    cv.paste(im, (520, yline - bb[3]), im)
cv.convert('RGB').save('_win_vdock.png')
print('ok')
pet.close()
