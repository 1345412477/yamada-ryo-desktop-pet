# -*- coding: utf-8 -*-
"""贴屏探头预览 v2：保留 alpha，铺一张壁纸底色再合成，看得出真实观感。"""
import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtGui import (QImage, QPainter, QColor, QLinearGradient, QBrush)
import numpy as np
from PIL import Image

import desktop_pet as dp
import time as _rt


class Clock(object):
    t = 0.0

    def perf_counter(self):
        return self.t

    def sleep(self, s):
        pass


clk = Clock()
dp.time = clk
clk.time = _rt.time

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()
pet.outfit = 'school'


def frame():
    return pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)


def card(im, scale=2, bg='wall'):
    w, h = im.width() * scale, im.height() * scale
    out = QImage(w, h, QImage.Format_RGB32)
    p = QPainter(out)
    if bg == 'wall':
        g = QLinearGradient(0, 0, 0, h)
        g.setColorAt(0.0, QColor('#E7ECF4'))
        g.setColorAt(1.0, QColor('#C9D3E2'))
        p.setBrush(QBrush(g))
        p.setPen(Qt.NoPen)
        p.drawRect(out.rect())
    else:
        out.fill(QColor(bg))
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    p.drawImage(QRectF(0, 0, w, h), im, QRectF(0, 0, im.width(), im.height()))
    # 屏幕左/右边线
    p.setPen(QColor('#6B7789'))
    p.drawLine(0, 0, 0, h)
    p.end()
    return out


def topil(img):
    w, h = img.width(), img.height()
    b = img.bits()
    b.setsize(img.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(h, img.bytesPerLine() // 4, 4)[:, :w, :3]
    return Image.fromarray(np.ascontiguousarray(a[:, :, ::-1].copy()))


def strip(path, ims, cols, label=None):
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (w * cols, h * rows), '#C9D3E2')
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet.save(path)
    print('saved', path, sheet.size)


# ---- 左侧吸附：0 → 探头探出（60fps 推进，采样 8 帧）----
pet._pk_duck_at = 1e18
clk.t = 0.0
pet.dock('left')
pet._pk_duck_at = 1e18
grab = []
for i in range(40):          # 40 帧 @ dt=1/60 -> 0.66s
    clk.t = i / 60.0
    grab.append(frame())
strip('_peek_out_strip.png', [topil(card(grab[i])) for i in (0, 2, 5, 9, 14, 20, 28, 39)], 4)

# 稳态
clk.t = 1.6
steady = frame()
steady.scaled(steady.width() * 3, steady.height() * 3).save('_peek_steady.png')

# ---- 悬停：星光 ----
pet._peek_hover_test = lambda now: True
pet._pk_hover_at = 1.7
hframes = []
for i in range(50):
    clk.t = 1.7 + i / 60.0
    hframes.append(frame())
strip('_peek_hover_strip.png', [topil(card(hframes[i])) for i in (0, 3, 7, 12, 18, 26, 36, 49)], 4)

# ---- 躲回再探出 ----
clk.t = 2.6
pet._peek_hover_test = lambda now: False
pet._pk_duck_until = 2.95
dframes = []
for i in range(60):
    clk.t = 2.6 + i / 60.0
    dframes.append(frame())
strip('_peek_duck_strip.png', [topil(card(dframes[i])) for i in (0, 6, 12, 18, 26, 34, 44, 59)], 4)

# ---- 右侧吸附 ----
clk.t = 6.0
pet.dock('right')
pet._pk_duck_at = 1e18
r = []
for i in range(30):
    clk.t = 6.0 + i / 60.0
    r.append(frame())
strip('_peek_out_strip_r.png', [topil(card(x)) for x in (r[0], r[6], r[12], r[19], r[29])], 5)

# ---- GIF（1 倍，直接可看）----
seq = [topil(card(f, 1)) for f in grab[::2]] + [topil(card(f, 1)) for f in hframes[::2]]
seq[0].save('peek_dock.gif', save_all=True, append_images=seq[1:],
            duration=33, loop=0, disposal=2)
print('gif', len(seq))

