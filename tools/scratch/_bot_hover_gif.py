"""贴底悬停星光的完整循环：不摸 → 摸上来爆星 → 挂着眨 → 移开收回"""
import sys
import time as _rt
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QImage
import numpy as np
from PIL import Image, ImageDraw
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


CW, CH, TB = 168, 150, 20
bb = pet.peek_bbox[(pet.peek_label(), 'bottom')]
head = QPoint(pet.x() + 100, pet.y() + 88 + bb[2] + 18)
away = QPoint(pet.x() - 500, pet.y() - 500)
# 时间轴：0.55 秒摸上来、2.05 秒移开
HOVER_ON, HOVER_OFF = 0.55, 2.05
pet._bd_hover_at = HOVER_ON

frames = []
N = 56
STEP = 0.06
for i in range(N):
    t = i * STEP
    clk.t = t
    FakeCursor.pt = head if HOVER_ON <= t < HOVER_OFF else away
    for _ in range(3):
        app.processEvents()
        pet.repaint()
        app.processEvents()
    im = grab()
    b2 = im.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
    canvas = Image.new('RGBA', (CW, CH), (223, 230, 240, 255))
    d = ImageDraw.Draw(canvas)
    for y in range(0, CH - TB, 24):
        d.line([(0, y), (CW, y)], fill=(231, 237, 245, 255))
    d.rectangle((0, CH - TB, CW, CH), fill=(27, 33, 44, 255))
    d.line((0, CH - TB, CW, CH - TB), fill=(104, 118, 145, 255), width=1)
    canvas.paste(im, ((CW - im.width) // 2, CH - TB - b2[3]), im)
    frames.append(canvas.resize((CW * 2, CH * 2), Image.LANCZOS).convert('RGB'))

frames[0].save('_bot_hover.gif', save_all=True, append_images=frames[1:],
               duration=int(STEP * 1000), loop=0, optimize=True)
print('ok', len(frames), frames[0].size)
pet.close()
