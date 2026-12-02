import os, sys, time, traceback
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QImage, QPainter, QColor
from PyQt5.QtCore import Qt
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.expr = "sleepy"

img = QImage(200, 283, QImage.Format_ARGB32)
img.fill(QColor(250, 250, 252))
p = QPainter(img)
for i, off in enumerate((0.0, 0.6, 1.2, 1.8)):
    pet._t0 = time.perf_counter() - off
    try:
        pet.draw_expr_fx(p, time.perf_counter(), 100, 175, 118, 177, 0.0)
        print("ok", off)
    except Exception:
        traceback.print_exc()
p.end()
img.save(r"tools\shots\_fx_direct.png")
print("saved")
