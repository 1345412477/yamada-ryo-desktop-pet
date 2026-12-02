"""贴底星光：不摸 → 没有星；摸上去 → 爆星 + 挂一颗"""
import sys
import time as _rt
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QPoint, QRect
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


class FakeCursor:
    pt = QPoint(0, 0)

    @staticmethod
    def pos():
        return FakeCursor.pt


clk = Clock()
clk.time = _rt.time
dp.time = clk
dp.QCursor = FakeCursor

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()
pet.set_outfit('maid')
pet.bubble_alpha = 0
pet.edge = None
pet.dock('bottom')
app.processEvents()


def grab():
    img = pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    b = img.bits()
    b.setsize(img.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(img.height(), img.bytesPerLine() // 4, 4)[:, :img.width(), ]
    return Image.fromarray(np.ascontiguousarray(a[:, :, [2, 1, 0, 3]]))


bb = pet.peek_bbox[(pet.peek_label(), 'bottom')]
head = QPoint(pet.x() + 100, pet.y() + 88 + bb[2] + 20)

shots = []
# 1 鼠标在别处
FakeCursor.pt = QPoint(pet.x() - 400, pet.y() - 400)
for t in (0.0, 0.4):
    clk.t = t
    for _ in range(4):
        app.processEvents(); pet.repaint(); app.processEvents()
shots.append(('不摸', grab()))

# 2 摸上去（记接触时刻）
clk.t = 0.5
FakeCursor.pt = head
pet._bd_last = None
pet._bd_hover = False
pet._bd_hv = 0.0
pet._bd_hover_at = 0.5
for t, lab in ((0.62, '摸上 0.12s'), (0.95, '摸上 0.45s'), (1.35, '摸上 0.85s')):
    clk.t = t
    for _ in range(4):
        app.processEvents(); pet.repaint(); app.processEvents()
    shots.append((lab, grab()))

# 3 移开
FakeCursor.pt = QPoint(pet.x() + 500, pet.y() + 200)
clk.t = 2.2
for _ in range(8):
    app.processEvents(); pet.repaint(); app.processEvents()
shots.append(('移开', grab()))

CW, CH, TB = 1000, 380, 40
canvas = Image.new('RGB', (CW, CH), (223, 230, 240))
d = ImageDraw.Draw(canvas)
for y in range(0, CH - TB, 30):
    d.line([(0, y), (CW, y)], fill=(231, 237, 245))
try:
    F = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
except Exception:
    F = ImageFont.load_default()
for i, (lab, im) in enumerate(shots):
    b2 = im.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
    x = 12 + i * 168
    canvas.paste(im, (x, CH - TB - b2[3]), im)
    d.text((x + 2, CH - TB - b2[3] - 18), lab, fill=(88, 100, 120), font=F)
d.rectangle((0, CH - TB, CW, CH), fill=(27, 33, 44))
canvas.resize((int(CW * 1.3), int(CH * 1.3)), Image.LANCZOS).save('_bot_hover.png')

# ---- 行走走到窗口边会不会吸 ----
table = {900001: QRect(300, 120, 900, 500)}
dp.list_app_windows = lambda own=0, scale=1.0: [(900001, QRect(300, 120, 900, 500))]
dp._win_rect = lambda hwnd, scale=1.0: table.get(int(hwnd))
pet.edge = None
pet.action = 'walk'
pet.walk_left = 0.0
pet.move(760, 480)
pet._end_walk()
app.processEvents()
print('walk end → edge', pet.edge, 'pos', (pet.x(), pet.y()))

pet.edge = None
pet.action = 'walk'
pet.move(700, 20)
pet._end_walk()
app.processEvents()
print('walk end near top → edge', pet.edge, 'pos', (pet.x(), pet.y()))
pet.close()
