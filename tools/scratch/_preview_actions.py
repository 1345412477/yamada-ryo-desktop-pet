# -*- coding: utf-8 -*-
"""离屏渲染：看书翻页（校服/女仆装）与弹贝斯（女仆装）逐帧取图。

不显示窗口，直接 grab()，跟真窗口同一条绘制路径。
"""
import sys
import time
import math

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QImage, QPainter, QColor

import desktop_pet as dp

app = QApplication(sys.argv)

pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()


def shoot(outfit, action, t, tag, path=None):
    pet.outfit = outfit
    pet.action = action
    pet.action_frames = None
    pet.action_t0 = time.perf_counter() - t
    pet.action_left = 60.0
    pet._fade_t0 = 0.0
    pet._fade_prev = None
    pm = pet.grab()
    img = pm.toImage().convertToFormat(QImage.Format_RGB32)
    return img


def strip(images, cols, out, scale=2):
    w, h = images[0].width(), images[0].height()
    rows = (len(images) + cols - 1) // cols
    sheet = QImage(w * cols * scale, h * rows * scale, QImage.Format_RGB32)
    sheet.fill(QColor('#EFEFF2'))
    p = QPainter(sheet)
    for i, im in enumerate(images):
        p.drawImage(QPoint((i % cols) * w * scale, (i // cols) * h * scale),
                    im.scaled(w * scale, h * scale, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
    p.end()
    sheet.save(out)
    print('saved', out, sheet.size())


# ---- 看书翻页：一个翻页窗口里的 12 个时刻 ----
for outfit in ('school', 'maid'):
    imgs = []
    win = 0.62
    for i in range(12):
        t = 4.2 * 3 + win * (i / 11.0)          # 落在某个翻页窗口内
        imgs.append(shoot(outfit, 'read', t, i))
    strip(imgs, 6, '_read_%s.png' % outfit)


# ---- 弹贝斯：整拍里的 8 个时刻（女仆装，两张帧叠化）----
for outfit in ('maid',):
    imgs = []
    for i in range(8):
        t = 0.7 + 0.55 * (i / 8.0)
        imgs.append(shoot(outfit, 'play', t, i))
    strip(imgs, 4, '_play_%s.png' % outfit, scale=3)
print('ok')
