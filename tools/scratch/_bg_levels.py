# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QPixmap, QPainter, QColor, QFont
import ui_kit as ui
import desktop_pet as D

app = QApplication(sys.argv)
pet = D.Pet(); pet.move(700, 380)

def run():
    cells = []
    for name in ('wall', 'rain'):
        for a in (0.48, 0.66, 0.84):
            ui.CARD_PHOTO_ALPHA = a
            m = ui.MenuCard(pet.menu_spec()); m._photo = name
            m.show(); m.repaint()
            cells.append(('%s %.2f' % (name, a), m.grab()))
            m.close()
    ui.CARD_PHOTO_ALPHA = 0.66
    cw, ch = cells[0][1].width(), cells[0][1].height()
    out = QPixmap(cw * 3 + 40, ch * 2 + 70); out.fill(QColor(232, 236, 242))
    q = QPainter(out)
    f = QFont('Microsoft YaHei'); f.setPixelSize(15); q.setFont(f)
    for i, (lab, pm) in enumerate(cells):
        cx = (i % 3) * (cw + 10) + 10
        cy = (i // 3) * (ch + 30) + 30
        q.drawPixmap(cx, cy, pm)
        q.setPen(QColor(30, 40, 60))
        q.drawText(cx + 4, cy - 8, lab)
    q.end()
    out.save('_bg_levels.png')
    print('saved')
    app.quit()

QTimer.singleShot(600, run)
app.exec_()
