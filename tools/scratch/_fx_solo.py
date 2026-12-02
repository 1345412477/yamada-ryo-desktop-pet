# -*- coding: utf-8 -*-
"""单独看特效层：同一张立绘 + 特效，位置算法与真窗口完全一致（cx=100, cy=176）。"""
import sys

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QPointF, QRect
from PyQt5.QtGui import QImage, QPainter, QColor

import desktop_pet as dp
import action_fx

app = QApplication(sys.argv)
pet = dp.Pet()
pet.show()
pm, _ = pet.body('read')
PW, PH = pm.width(), pm.height()
CX, CY = 100.0, 176.0


def frame(action, t, outfit):
    img = QImage(200, 283, QImage.Format_ARGB32)
    img.fill(QColor('#C9D7E6'))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.drawPixmap(int(CX - PW / 2), int(CY - PH / 2), pm)

    def project(u, v):
        return QPointF(CX + (u - 0.5) * PW, CY + (v - 0.5) * PH)

    action_fx.draw(p, action, t, 1.0, project, book=outfit, sheet={'pm': pm, 'cx': CX, 'cy': CY, 'sx': 1.0, 'sy': 1.0, 'ox': int(-PW / 2), 'oy': int(-PH / 2)})
    p.end()
    return img


def strip(imgs, out, box, scale, cols):
    w, h = box.width(), box.height()
    rows = (len(imgs) + cols - 1) // cols
    sheet = QImage(w * cols * scale, h * rows * scale, QImage.Format_ARGB32)
    sheet.fill(QColor('#C9D7E6'))
    p = QPainter(sheet)
    for i, im in enumerate(imgs):
        p.drawImage(QRect((i % cols) * w * scale, (i // cols) * h * scale, w * scale, h * scale),
                    im, box)
    p.end()
    sheet.save(out)
    print('saved', out, sheet.size())


for outfit in ('maid', 'school', 'stage'):
    pet.outfit = outfit
    imgs = [frame('read', 4.2 * 3 + 0.62 * (i / 11.0), outfit) for i in range(12)]
    strip(imgs, '_fx_read_%s.png' % outfit, QRect(58, 150, 84, 60), 8, 6)

pet.outfit = 'maid'
imgs = [frame('play', 0.7 + 0.55 * (i / 8.0), 'maid') for i in range(8)]
strip(imgs, '_fx_play_maid.png', QRect(66, 160, 78, 56), 8, 4)
print('ok')

