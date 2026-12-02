import os, sys, time, traceback
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QImage, QPainter, QColor
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.expr = "star"
img = QImage(200, 283, QImage.Format_ARGB32)
img.fill(QColor(250, 250, 252))
p = QPainter(img)
ok = 0
for off in (0.0, 0.3, 0.6, 0.9, 1.2, 1.5):
    pet._t0 = 0.0
    try:
        pet.draw_expr_fx(p, 100.0 + off, 100, 175, 118, 177, 0.0)
        ok += 1
    except Exception:
        traceback.print_exc()
p.end()
img.save(r"tools\shots\_star_direct.png")
print("calls", ok)
