import os, sys, types, math
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer, QPointF, Qt
from PyQt5.QtGui import QColor
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet(); pet.show()
orig = dp.Pet.draw_expr_fx
def spy(self, p, now, cx, cy, w, h, tilt=0.0):
    x = cx + (0.650 - 0.5) * w
    y = cy + (0.180 - 0.5) * h
    p.save(); p.setOpacity(1.0); p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 180, 0))
    p.drawEllipse(QPointF(x, y), 5, 5)
    p.restore()
    try:
        return orig(self, p, now, cx, cy, w, h, tilt)
    except Exception as e:
        print("EXC in fx:", repr(e))
pet.draw_expr_fx = types.MethodType(spy, pet)

def go():
    pet.set_expr("sleepy")
    QTimer.singleShot(900, shot)

def shot():
    pet.grab().save(r"tools\shots\_fx_probe2.png")
    app.quit()

QTimer.singleShot(600, go)
app.exec_()
print("saved")
