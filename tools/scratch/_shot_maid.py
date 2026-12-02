# -*- coding: utf-8 -*-
"""实机截图：女仆装站姿 / 眨眼 / 开心，三帧放大拼图。"""
import sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QPixmap, QPainter, QColor
import desktop_pet as D

HERE = os.path.dirname(os.path.abspath(__file__))
L = open(os.path.join(HERE, '_shot_maid.log'), 'w', encoding='utf-8')


def log(*a):
    L.write(' '.join(str(x) for x in a) + '\n')
    L.flush()


def hook(t, v, tb):
    log('EXC', ''.join(traceback.format_exception(t, v, tb)))


sys.excepthook = hook

app = QApplication(sys.argv)
pet = D.Pet()
pet.show()
pet.set_outfit('maid')
pet.blink_timer.stop()
shots = []


def snap(tag):
    pm = pet.grab()
    shots.append((tag, pm))
    log('snap', tag, pm.width(), pm.height())


def step():
    try:
        pet.set_expr('normal')
        pet.prev_expr = None
        pet.mix = 1.0
        snap('站姿 · 平常')
        pet.blink_active = True
        pet.blink_i = 2
        snap('眨眼')
        pet.blink_active = False
        pet.set_expr('happy')
        pet.prev_expr = None
        pet.mix = 1.0
        snap('开心')
    except Exception:
        log('ERR', traceback.format_exc())
    QTimer.singleShot(400, lambda: compose())


def compose():
    try:
        z = 2.6
        cells = []
        for t, p in shots:
            cells.append((t, p.scaled(int(p.width() * z), int(p.height() * z),
                                      Qt.IgnoreAspectRatio, Qt.SmoothTransformation)))
        pad = 22
        W = sum(c.width() for _, c in cells) + pad * (len(cells) + 1)
        H = max(c.height() for _, c in cells) + pad * 2
        out = QPixmap(W, H)
        out.fill(QColor(226, 232, 240))
        q = QPainter(out)
        x = pad
        for _, c in cells:
            q.drawPixmap(x, pad, c)
            x += c.width() + pad
        q.end()
        ok = out.save(os.path.join(HERE, '_st_maid_fixed.png'))
        log('saved', ok, out.width(), out.height())
    except Exception:
        log('COMPOSE ERR', traceback.format_exc())
    L.close()
    os._exit(0)


QTimer.singleShot(1600, step)
app.exec_()
