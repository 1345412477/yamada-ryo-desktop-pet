"""底部吸附 + 星光的循环 GIF（女仆装）"""
import sys
import time as _rt
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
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


CW, CH, TB = 168, 152, 22
try:
    F = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 11)
except Exception:
    F = ImageFont.load_default()

frames = []
N = 48
STEP = 0.075          # 3.6 秒一轮，正好覆盖一颗星 2.35 秒的周期
for i in range(N):
    clk.t = i * STEP
    for _ in range(3):
        app.processEvents()
        pet.repaint()
        app.processEvents()
    im = grab()
    bb = im.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
    canvas = Image.new('RGBA', (CW, CH), (223, 230, 240, 255))
    d = ImageDraw.Draw(canvas)
    for y in range(0, CH - TB, 26):
        d.line([(0, y), (CW, y)], fill=(231, 237, 245, 255))
    d.rectangle((0, CH - TB, CW, CH), fill=(27, 33, 44, 255))
    d.line((0, CH - TB, CW, CH - TB), fill=(104, 118, 145, 255), width=1)
    x = (CW - im.width) // 2
    py = CH - TB - bb[3]
    canvas.paste(im, (x, py), im)
    canvas = canvas.resize((CW * 2, CH * 2), Image.LANCZOS)
    frames.append(canvas.convert('RGB'))

frames[0].save('_bottom_spark.gif', save_all=True, append_images=frames[1:],
               duration=int(STEP * 1000), loop=0, optimize=True)
print('ok', len(frames), frames[0].size)
pet.close()
