# -*- coding: utf-8 -*-
"""外观设置 + 新通知条的整体效果图（不启动桌宠本体，避开托盘 COM 噪声）。"""
import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QPixmap, QPainter, QColor
import ui_kit as ui
import desktop_pet as D


class FakePet:
    def __init__(self):
        self.cfg = dict(D.DEFAULT_CFG)
        self.cfg['size_pct'] = 50

    def save_cfg(self):
        pass

    def act_mult(self, name):
        return float((self.cfg.get('act') or {}).get(name, 1.0))

    def expr_mult(self, name):
        return float((self.cfg.get('expr') or {}).get(name, 1.0))

    def set_mult(self, kind, key, value):
        self.cfg.setdefault(kind, {})[key] = round(float(value), 2)

    def restart_pet(self):
        pass

    def repaint(self):
        pass


app = QApplication(sys.argv)
pet = FakePet()
real = D.Pet()          # 只借它的菜单数据，桌宠本体不显示
real.hide()
got = {}


def s1():
    m = ui.MenuCard(real.menu_spec())
    m.show()
    m.repaint()
    got['menu'] = m.grab()
    m.close()

    lk = D.LookPanel(pet)
    lk.show()
    lk.repaint()
    QTimer.singleShot(350, lambda: snap(lk))

    t = ui.Toast('该交周报了，凉的。', '山田凉')
    t.show()
    QTimer.singleShot(350, lambda: (got.__setitem__('toast', t.grab()), t.close()))

    t2 = ui.Toast('该交周报了，凉的。顺便把上周那张表也带上，别到时候又说找不到。', '山田凉')
    t2.show()
    QTimer.singleShot(350, lambda: (got.__setitem__('toast2', t2.grab()), t2.close()))


def snap(w):
    got['look'] = w.grab()
    w.close()
    QTimer.singleShot(300, compose)


def compose():
    order = ['menu', 'look', 'toast', 'toast2']
    cells = [(k, got[k]) for k in order if k in got and not got[k].isNull()]
    pad = 18
    W = max(p.width() for _, p in cells) + pad * 2
    H = sum(p.height() for _, p in cells) + pad * (len(cells) + 1)
    out = QPixmap(W, H)
    out.fill(QColor(224, 231, 240))
    q = QPainter(out)
    q.setRenderHint(QPainter.Antialiasing, True)
    y = pad
    for k, pm in cells:
        q.drawPixmap(pad, y, pm)
        y += pm.height() + pad
    q.end()
    out.save('_look_all.png')
    print('saved', out.width(), out.height(), [k for k, _ in cells], flush=True)
    os._exit(0)


QTimer.singleShot(600, s1)
app.exec_()
