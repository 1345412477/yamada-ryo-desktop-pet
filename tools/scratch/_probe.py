# -*- coding: utf-8 -*-
"""数值探针：读出立绘里书页那块的窗口坐标（沿几条竖线扫颜色）。"""
import sys

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QPointF
from PyQt5.QtGui import QImage, QPainter, QColor

import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.show()

for outfit, prefix in (('school', ''), ('maid', 'maid_'), ('stage', 'stage_')):
    pet.outfit = outfit
    pm, _ = pet.body('read')
    img = QImage(200, 283, QImage.Format_ARGB32)
    img.fill(QColor('#000000'))
    p = QPainter(img)
    p.drawPixmap(int(100 - pm.width() / 2), int(176 - pm.height() / 2), pm)
    p.end()
    print('==', outfit, 'pm', pm.width(), pm.height())
    for x in (80, 100, 120):
        runs = []
        cur = None
        for y in range(120, 240):
            c = img.pixelColor(x, y)
            lum = (c.red() + c.green() + c.blue()) / 3.0
            bright = c.alpha() > 40 and lum > 150
            if bright and cur is None:
                cur = y
            elif not bright and cur is not None:
                runs.append((cur, y - 1, y - cur))
                cur = None
        if cur is not None:
            runs.append((cur, 239, 240 - cur))
        print('  x=%d bright runs' % x, runs)
