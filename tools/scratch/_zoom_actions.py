# -*- coding: utf-8 -*-
"""放大看：翻页与拨弦的逐帧细节（裁到书/琴的那块，放大 6 倍）。"""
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


def strip(images, cols, out, box, scale=6, label=None):
    w, h = box.width(), box.height()
    rows = (len(images) + cols - 1) // cols
    sheet = QImage(w * cols * scale, h * rows * scale, QImage.Format_RGB32)
    sheet.fill(QColor('#DCE6F2'))
    p = QPainter(sheet)
    for i, im in enumerate(images):
        p.drawImage(QRect((i % cols) * w * scale, (i // cols) * h * scale, w * scale, h * scale),
                    im, box)
    p.end()
    sheet.save(out)
    print('saved', out, sheet.size())


# 先看一帧全图，确定裁框
one = shoot('maid', 'read', 0.0)
print('window', one.size())
one.save('_win_maid_read.png')

BOOK_BOX = QRect(96, 156, 60, 46)
GEAR_BOX = QRect(86, 164, 86, 68)

imgs = [shoot('maid', 'read', 4.2 * 3 + 0.62 * (i / 11.0)) for i in range(12)]
strip(imgs, 6, '_zoom_read_maid.png', BOOK_BOX)

imgs = [shoot('school', 'read', 4.2 * 3 + 0.62 * (i / 11.0)) for i in range(12)]
strip(imgs, 6, '_zoom_read_school.png', BOOK_BOX)

imgs = [shoot('maid', 'play', 0.7 + 0.55 * (i / 8.0)) for i in range(8)]
strip(imgs, 4, '_zoom_play_maid.png', GEAR_BOX, scale=6)
print('ok')

