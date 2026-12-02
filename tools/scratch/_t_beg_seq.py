import os, sys
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
outdir = os.path.join(ROOT, r"tools\shots\_seq_beg")
os.makedirs(outdir, exist_ok=True)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.show()
st = {"i": 0, "on": False}

def go():
    pet.broke_alert('账户余额不足')
    st["on"] = True

def tick():
    if not st["on"]:
        return
    i = st["i"]
    pet.grab().save(os.path.join(outdir, "%03d.png" % i))
    st["i"] = i + 1
    if i >= 59:
        t.stop(); print("frames", i + 1); app.quit()

t = QTimer(); t.timeout.connect(tick); t.setInterval(40)
QTimer.singleShot(1500, go)
QTimer.singleShot(1600, t.start)
app.exec_()
