import os, sys
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QGuiApplication
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.show()

def go():
    pet.broke_alert('账户余额不足')

def shot():
    scr = QGuiApplication.primaryScreen()
    pm = scr.grabWindow(0)
    w, h = pm.width(), pm.height()
    print("screen", w, h)
    crop = pm.copy(int(w * 0.50), int(h * 0.55), w - int(w * 0.50), h - int(h * 0.55))
    crop.save(os.path.join(ROOT, r"tools\shots\_notify_preview.png"))
    print("saved", crop.width(), crop.height())
    app.quit()

QTimer.singleShot(1000, go)
QTimer.singleShot(2600, shot)
app.exec_()
