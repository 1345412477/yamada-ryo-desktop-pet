import os, sys, types
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet(); pet.show()
orig = dp.Pet.draw_expr_fx
def spy(self, p, now, cx, cy, w, h, tilt=0.0):
    print("FX called: expr=%s w=%.1f h=%.1f cx=%.1f cy=%.1f" % (self.expr, w, h, cx, cy))
    return orig(self, p, now, cx, cy, w, h, tilt)
pet.draw_expr_fx = types.MethodType(spy, pet)

def probe():
    print("state pose=%s action=%s edge=%s drag=%s blink=%s prev=%s expr=%s mix=%.2f" % (
        pet.pose, pet.action, pet.edge, pet.dragging, pet.blink_active,
        pet.prev_expr, pet.expr, pet.mix))
    pet.set_expr("speechless")
    QTimer.singleShot(900, after)

def after():
    print("after set: prev=%s expr=%s mix=%.2f" % (pet.prev_expr, pet.expr, pet.mix))
    pet.repaint()
    QTimer.singleShot(200, lambda: app.quit())

QTimer.singleShot(600, probe)
app.exec_()
print("done")
