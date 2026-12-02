# -*- coding: utf-8 -*-
"""贴屏探头预览：虚拟时钟把时间轴推到任意时刻，逐帧 grab 整窗再拼图/GIF。"""
import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QRect
from PyQt5.QtGui import QImage, QPainter, QColor
import numpy as np
from PIL import Image

import desktop_pet as dp
import time as _real_time


class Clock(object):
    def __init__(self):
        self.t = 0.0

    def perf_counter(self):
        return self.t

    def sleep(self, s):
        pass


clk = Clock()
dp.time = clk
clk.time = _real_time.time

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()

pet.outfit = 'school'
pet._pk_duck_at = 1e18

clk.t = 0.0
pet.dock('left')
pet._pk_duck_at = 1e18


def shot(t, hover=None):
    clk.t = t
    if hover is not None:
        pet._peek_hover_test = (lambda now: True) if hover else (lambda now: False)
    im = pet.grab().toImage().convertToFormat(QImage.Format_RGB32)
    return im


def card(im, scale=2, bg='#CBD3DE'):
    w, h = im.width() * scale, im.height() * scale
    out = QImage(w, h, QImage.Format_RGB32)
    out.fill(QColor(bg))
    p = QPainter(out)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    p.drawImage(QRect(0, 0, w, h), im, QRect(0, 0, im.width(), im.height()))
    # 画一条屏幕边线，看得出"人是从屏外探进来的"
    p.setPen(QColor('#3E4756'))
    p.drawLine(0, 0, 0, h)
    p.end()
    return out


def topil(img):
    w, h = img.width(), img.height()
    b = img.bits()
    b.setsize(img.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(h, img.bytesPerLine() // 4, 4)[:, :w, :3]
    return Image.fromarray(np.ascontiguousarray(a[:, :, ::-1]))


def strip(path, ims, cols):
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (w * cols, h * rows), '#CBD3DE')
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet.save(path)
    print('saved', path, sheet.size)


# 1) 滑出：从屏后探出来
ts = [0.0, 0.06, 0.12, 0.18, 0.24, 0.32, 0.42, 0.60]
strip('_peek_out_strip.png', [topil(card(shot(t))) for t in ts], 4)

# 2) 悬停：星光爆发
pet._peek_amt = 1.0
pet._pk_last = clk.t
pet._pk_hover_at = 2.0
hs = [2.0, 2.10, 2.20, 2.30, 2.45, 2.65, 2.9, 3.2]
strip('_peek_hover_strip.png', [topil(card(shot(t, True))) for t in hs], 4)

# 3) GIF：探出 + 悬停一小段
frames = []
for i in range(30):
    frames.append(topil(card(shot(0.0 + i / 30.0), scale=1)))
for i in range(26):
    frames.append(topil(card(shot(1.6 + i / 30.0, True), scale=1)))
for i in range(10):
    frames.append(topil(card(shot(2.5 + i / 30.0, False), scale=1)))
# 回到常态多停一会儿
for i in range(14):
    frames.append(topil(card(shot(3.0 + i / 30.0), scale=1)))
frames[0].save('peek_dock.gif', save_all=True, append_images=frames[1:],
               duration=33, loop=0, disposal=2)
print('gif ok', len(frames))

# 4) 右侧镜像验证
clk.t = 6.0
pet.dock('right')
pet._pk_duck_at = 1e18
strip('_peek_out_strip_r.png', [topil(card(shot(6.0 + t))) for t in (0.0, 0.2, 0.45, 0.8, 6.0 + 1.4)], 5)
print('ok')

