# -*- coding: utf-8 -*-
"""对话模型设置面板的效果图 + 交互自测。"""
import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QPixmap, QPainter, QColor
import ui_kit as ui
import desktop_pet as D

ROOT = os.path.dirname(os.path.abspath(__file__))


class FakePet:
    def __init__(self):
        self.cfg = dict(D.DEFAULT_CFG)
        self.cfg['llm'] = {"on": False, "base": "", "key": "", "model": "", "timeout": 25}

    def save_cfg(self):
        self.last = dict(self.cfg)


app = QApplication(sys.argv)
pet = FakePet()
got = {}


def step1():
    p = D.ModelPanel(pet)
    p.show()
    p.repaint()
    QTimer.singleShot(400, lambda: shot(p, 'model_off'))


def shot(w, key):
    got[key] = w.grab()
    if key == 'model_off':
        # 点「本地 Ollama」预设，再打开开关
        w._preset('ollama')
        w.toggle.set_on(True, emit=True)     # 走真实点击那条路
        print('toggle is_on:', w.toggle.is_on())
        w.repaint()
        print('preset base :', w.base.text())
        print('preset model:', w.model.text())
        print('cfg saved   :', pet.cfg['llm'])
        print('state       :', w.state.text())
        QTimer.singleShot(300, lambda: shot(w, 'model_on'))
    else:
        w.close()
        QTimer.singleShot(300, compose)


def compose():
    cells = [got['model_off'], got['model_on']]
    pad = 18
    W = sum(p.width() for p in cells) + pad * (len(cells) + 1)
    H = max(p.height() for p in cells) + pad * 2
    out = QPixmap(W, H)
    out.fill(QColor(224, 231, 240))
    q = QPainter(out)
    x = pad
    for pm in cells:
        q.drawPixmap(x, pad, pm)
        x += pm.width() + pad
    q.end()
    out.save(os.path.join(ROOT, '_model_panel.png'))
    print('saved', out.width(), out.height(), flush=True)
    os._exit(0)


QTimer.singleShot(400, step1)
app.exec_()
