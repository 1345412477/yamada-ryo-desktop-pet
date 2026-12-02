# -*- coding: utf-8 -*-
import sys, time
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage
from PIL import Image
import numpy as np
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()

def img():
    return pet.grab().toImage().convertToFormat(QImage.Format_RGB32)

def arr(im):
    w, h = im.width(), im.height()
    b = im.bits(); b.setsize(im.byteCount())
    return np.frombuffer(b, np.uint8).reshape(h, im.bytesPerLine() // 4, 4)[:, :w, :4].astype(np.int16)

def pose_at(outfit, action, t, fade=False):
    pet.outfit = outfit
    pet.action = action if (t is not None or action is None) else None
    pet.action_frames = None
    pet.action_t0 = time.perf_counter() - (t or 0.0)
    pet.action_left = 90.0 if action else 0.0
    if not fade:
        pet._fade_t0 = 0.0
        pet._fade_prev = None
    else:
        pet._fade_t0 = time.perf_counter() - 0.62
        pet._fade_prev = pet.action
    app.processEvents()
    return arr(img())

for outfit in ('stand', 'maid'):
    base = pose_at(outfit, None, None)
    for act, dur in (('read', 4.2), ('play', 0.55), ('music', 0.80), ('game', 0.34)):
        # 动作开始的第一帧（env≈0）与最后收尾的帧
        a0 = pose_at(outfit, act, 0.001)
        a1 = pose_at(outfit, act, dur - 0.001)
        d0 = np.abs(a0 - base).max()
        d1 = np.abs(a1 - base).max()
        n0 = int((np.abs(a0 - base).max(axis=2) > 2).sum())
        n1 = int((np.abs(a1 - base).max(axis=2) > 2).sum())
        print('%-5s %-6s start maxdiff %3d (%4d px)   end maxdiff %3d (%4d px)'
              % (outfit, act, d0, n0, d1, n1))

# 性能：连续 120 帧 paint 耗时
for outfit, act in (('maid', 'read'), ('maid', 'play'), ('stand', 'music')):
    pet.outfit = outfit; pet.action = act; pet.action_frames = None
    pet.action_left = 90.0
    t0 = time.perf_counter()
    n = 120
    for i in range(n):
        pet.action_t0 = time.perf_counter() - 4.2 * 2 + i * 0.02
        pet.grab()
    print('%-5s %-6s %.2f ms/frame' % (outfit, act, (time.perf_counter() - t0) * 1000.0 / n))
print('ok')
