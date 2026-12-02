# -*- coding: utf-8 -*-
"""整窗放大（4 倍）看翻页全过程，判断纸的形状/颜色是否真的像一页纸。"""
import sys
import time

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QPoint, QRect
from PyQt5.QtGui import QImage, QPainter, QColor

import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()


def shoot(outfit, action, t):
    pet.outfit = outfit
    pet.action = action
    pet.action_frames = None
    pet.action_t0 = time.perf_counter() - t
    pet.action_left = 60.0
    pet._fade_t0 = 0.0
    pet._fade_prev = None
    return pet.grab().toImage().convertToFormat(QImage.Format_RGB32)


def strip(images, out, box, scale, cols):
    w, h = box.width(), box.height()
    rows = (len(images) + cols - 1) // cols
    sheet = QImage(w * cols * scale, h * rows * scale, QImage.Format_RGB32)
    sheet.fill(QColor('#DCE6F2'))
    p = QPainter(sheet)
    for i, im in enumerate(images):
        p.drawImage(QRect((i % cols) * w * scale, (i // cols) * h * scale,
                          w * scale, h * scale), im, box)
    p.end()
    sheet.save(out)
    print('saved', out, sheet.size())


BOX = QRect(70, 92, 100, 150)
for outfit in ('maid', 'school', 'stage'):
    imgs = [shoot(outfit, 'read', 4.2 * 3 + 0.62 * (i / 11.0)) for i in range(12)]
    strip(imgs, '_full_read_%s.png' % outfit, BOX, 4, 6)

imgs = [shoot('maid', 'play', 0.7 + 0.55 * (i / 8.0)) for i in range(8)]
strip(imgs, '_full_play_maid.png', QRect(60, 120, 120, 110), 5, 4)
print('ok')
