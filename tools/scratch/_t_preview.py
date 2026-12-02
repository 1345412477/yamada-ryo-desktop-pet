import os, sys
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
which = os.environ.get("PREVIEW_ACT", "eat")
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.show()

def go():
    pet.start_action(which)
    print("started", which, "->", pet.action)

def shot():
    try:
        pet.grab().save(os.path.join(ROOT, r"tools\shots\_live_act_%s.png" % which))
        print("saved", which, pet.width(), pet.height())
    except Exception as e:
        print("ERR", e)
    app.quit()

QTimer.singleShot(1500, go)
QTimer.singleShot(3600, shot)
app.exec_()
