# -*- coding: utf-8 -*-
"""量特效层实际画到的窗口像素范围（同一姿势、同一立绘，只差特效）。"""
import sys
import numpy as np

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QPointF
from PyQt5.QtGui import QImage, QPainter, QColor

import desktop_pet as dp
import action_fx

app = QApplication(sys.argv)
pet = dp.Pet()
pet.show()


def arr(img):
    w, h = img.width(), img.height()
    b = img.bits()
    b.setsize(img.byteCount())
    return np.frombuffer(b, np.uint8).reshape(h, img.bytesPerLine() // 4, 4)[:, :w, :3].astype(np.int16)


def frame(outfit, action, t, fx=True):
    pm, _ = pet.body('read' if action == 'read' else 'front')
    PW, PH = pm.width(), pm.height()
    CX, CY = 100.0, 176.0
    img = QImage(200, 283, QImage.Format_ARGB32)
    img.fill(QColor('#C9D7E6'))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.drawPixmap(int(CX - PW / 2), int(CY - PH / 2), pm)
    if fx:
        def project(u, v):
            return QPointF(CX + (u - 0.5) * PW, CY + (v - 0.5) * PH)
        action_fx.draw(p, action, t, 1.0, project, book=outfit)
    p.end()
    return arr(img)

for outfit in ('school', 'maid', 'stage'):
    pet.outfit = outfit
    base = frame(outfit, 'read', 4.2 * 3 - 0.3, fx=False)
    for t in (4.2 * 3 + 0.10, 4.2 * 3 + 0.25, 4.2 * 3 + 0.45, 4.2 * 3 + 0.58):
        cur = frame(outfit, 'read', t)
        d = np.abs(cur - base).sum(axis=2)
        ys, xs = np.nonzero(d > 24)
        if len(xs):
            print(outfit, 't=%.2f fx bbox x %d..%d y %d..%d' % (t, xs.min(), xs.max(), ys.min(), ys.max()))
        else:
            print(outfit, 't=%.2f none' % t)

# 顺带：把校服/女仆书页那块纸面在窗口里的位置打出来
for outfit in ('school', 'maid', 'stage'):
    spec = action_fx.BOOK_SPEC[outfit]
    pm, _ = pet.body('read')
    PW, PH = pm.width(), pm.height()
    pts = [(100.0 + (u - 0.5) * PW, 176.0 + (v - 0.5) * PH) for u, v in spec['quad']]
    print(outfit, 'quad in window:', ['(%.0f,%.0f)' % p for p in pts])
