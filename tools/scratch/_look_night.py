import sys, os
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QPixmap, QPainter, QColor
import ui_kit as ui
import desktop_pet as D
class FakePet:
    def __init__(s):
        s.cfg = dict(D.DEFAULT_CFG); s.cfg.update({"size":"m","lively":"mid"}); s.lively=1.0
    def save_cfg(s): pass
    def set_lively(s,k): s.cfg["lively"]=k
    def restart_pet(s): pass
    def repaint(s): pass
app = QApplication(sys.argv)
pet = FakePet()
real = D.Pet(); real.hide()
got = {}
def go():
    ui.set_card_bg("night", None)
    m = ui.MenuCard(real.menu_spec()); m.show(); m.repaint(); got['menu'] = m.grab(); m.close()
    lk = D.LookPanel(pet); lk.show(); lk.repaint()
    QTimer.singleShot(350, lambda: snap(lk))
def snap(w):
    got['look'] = w.grab(); w.close()
    QTimer.singleShot(250, compose)
def compose():
    cells = [('menu', got['menu']), ('look', got['look'])]
    pad = 18
    W = max(p.width() for _, p in cells) + pad*2
    H = sum(p.height() for _, p in cells) + pad*3
    out = QPixmap(W, H); out.fill(QColor(224,231,240))
    q = QPainter(out); y = pad
    for k, pm in cells:
        q.drawPixmap(pad, y, pm); y += pm.height() + pad
    q.end(); out.save('_look_night.png')
    print("saved", flush=True)
    os._exit(0)
QTimer.singleShot(600, go)
app.exec_()
