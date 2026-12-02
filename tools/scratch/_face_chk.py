import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage
import numpy as np
import desktop_pet as dp, time as _rt


class C:
    t = 0.0

    def perf_counter(self):
        return self.t


clk = C(); dp.time = clk; clk.time = _rt.time
app = QApplication(sys.argv)
pet = dp.Pet(); pet.setAttribute(Qt.WA_DontShowOnScreen, True); pet.show(); app.processEvents()
s = app.primaryScreen().availableGeometry()


def grab():
    img = pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    b = img.bits(); b.setsize(img.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(img.height(), img.bytesPerLine() // 4, 4)[:, :img.width(), ]
    return np.ascontiguousarray(a[:, :, [2, 1, 0, 3]])


def face_span(arr):
    p = arr.astype(int)
    R, G, B, A = p[:, :, 0], p[:, :, 1], p[:, :, 2], p[:, :, 3]
    skin = (A > 100) & (R > 205) & (R < 252) & (G > 185) & (G < 232) & (B > 170) & (B < 220) & (R - B > 12)
    ys = np.where(A > 16)[0]
    top, bot = ys.min(), ys.max()
    hh = bot - top + 1
    best = 0
    for y in range(top + int(hh * 0.05), top + int(hh * 0.50)):
        c = np.where(skin[y])[0]
        if len(c):
            best = max(best, int(c.max() - c.min() + 1))
    return best, hh


for outfit in ('school', 'maid', 'stage'):
    pet.edge = None; pet._pk_amt = 0; pet._pk_node = None; pet._pk_hover = False; pet._pk_hv = 0
    pet.set_outfit(outfit); pet.bubble_alpha = 0
    pet.move(int(s.left()), 200)
    clk.t = 1.0
    pet.dock('left'); pet._peek_hover_test = lambda now: False
    for i in range(120):
        clk.t = 1.0 + i / 60.0
        pet.repaint()
    arr = grab()
    print(outfit, 'face(px)', face_span(arr)[0], 'artH', face_span(arr)[1])
