import os, sys
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
which = os.environ.get("PREVIEW_ACT", "eat")
outdir = os.path.join(ROOT, r"tools\shots\_seq_%s" % which)
os.makedirs(outdir, exist_ok=True)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.show()
state = {"i": 0, "on": False}

def go():
    pet.start_action(which)
    state["on"] = True
    print("started", which, pet.action)

def tick():
    if not state["on"]:
        return
    i = state["i"]
    pet.grab().save(os.path.join(outdir, "%03d.png" % i))
    state["i"] = i + 1
    if i >= 59:
        timer.stop()
        print("frames", i + 1)
        app.quit()

timer = QTimer()
timer.timeout.connect(tick)
timer.setInterval(40)
QTimer.singleShot(1500, go)
QTimer.singleShot(1600, lambda: timer.start())
app.exec_()
