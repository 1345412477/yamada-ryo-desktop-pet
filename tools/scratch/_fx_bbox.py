# -*- coding: utf-8 -*-
"""量"翻页特效"实际画到窗口的哪一块：与没有特效的那一帧做差。"""
import sys
import time
import numpy as np

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage

import desktop_pet as dp
import action_fx

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()


def grab(outfit, action, t, env_on=True):
    pet.outfit = outfit
    pet.action = action
    pet.action_frames = None
    pet.action_t0 = time.perf_counter() - t
    pet.action_left = 60.0
    pet._fade_t0 = 0.0
    pet._fade_prev = None
    return pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)


def arr(img):
    w, h = img.width(), img.height()
    b = img.bits()
    b.setsize(img.byteCount())
    return np.frombuffer(b, np.uint8).reshape(h, img.bytesPerLine() // 4, 4)[:, :w, :].astype(np.int16)

for outfit in ('maid', 'school', 'stage'):
    pm, sh = pet.body('read')
    print(outfit, 'read frame size', pm.width(), pm.height())
    base = arr(grab(outfit, 'read', 4.2 * 3 - 0.2))          # 不在翻页窗口内
    for t in (4.2 * 3 + 0.12, 4.2 * 3 + 0.31, 4.2 * 3 + 0.50):
        cur = arr(grab(outfit, 'read', t))
        d = np.abs(cur - base).sum(axis=2)
        ys, xs = np.nonzero(d > 26)
        if len(xs):
            print('  t=%.2f  diff bbox x %d..%d  y %d..%d  n=%d' % (t, xs.min(), xs.max(), ys.min(), ys.max(), len(xs)))
        else:
            print('  t=%.2f  no diff' % t)

