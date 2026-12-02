import os, sys, types
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer, QPointF, Qt
from PyQt5.QtGui import QColor
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet(); pet.show()
orig = dp.Pet.draw_expr_fx
log = {"n": 0}
def spy(self, p, now, cx, cy, w, h, tilt=0.0):
    p.save(); p.setOpacity(1.0); p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 0, 0))
    p.drawEllipse(QPointF(cx + w * 0.16, cy - h * 0.20), 7, 7)
    p.restore()
    log["n"] += 1
    return orig(self, p, now, cx, cy, w, h, tilt)
pet.draw_expr_fx = types.MethodType(spy, pet)

def go():
    pet.set_expr("speechless")
    QTimer.singleShot(900, shot)

def shot():
    pet.grab().save(r"tools\shots\_fx_probe.png")
    print("calls", log["n"])
    app.quit()

QTimer.singleShot(600, go)
app.exec_()
