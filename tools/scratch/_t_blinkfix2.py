import os, sys
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet(); pet.show()
st = {"i": 0, "expr": "happy", "dir": None}

def mkdir(e):
    d = os.path.join(ROOT, r"tools\shots\_blinkfix2_" + e)
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        if f.endswith(".png"): os.remove(os.path.join(d, f))
    return d

def start_expr():
    e = st["expr"]; st["i"] = 0; st["dir"] = mkdir(e)
    pet.set_expr(e); QTimer.singleShot(600, lambda: t.start())

def tick():
    i = st["i"]
    if i == 3:
        pet.trigger_blink()
    pet.grab().save(os.path.join(st["dir"], "%02d.png" % i))
    st["i"] = i + 1
    if i >= 39:
        t.stop()
        if st["expr"] == "happy":
            st["expr"] = "sleepy"; QTimer.singleShot(200, start_expr)
        else:
            app.quit()

t = QTimer(); t.timeout.connect(tick); t.setInterval(40)
QTimer.singleShot(500, start_expr)
app.exec_()
print("done")
