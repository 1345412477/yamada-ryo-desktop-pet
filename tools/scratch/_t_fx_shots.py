import os, sys
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet(); pet.show()
todo = ["speechless", "sleepy", "star"]
st = {"i": 0, "k": 0, "dir": None}

def mkdir(e):
    d = os.path.join(ROOT, r"tools\shots\_fx_" + e)
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        if f.endswith(".png"): os.remove(os.path.join(d, f))
    return d

def start():
    e = todo[st["k"]]
    st["i"] = 0; st["dir"] = mkdir(e)
    pet.set_expr(e)
    QTimer.singleShot(700, lambda: t.start())

def tick():
    i = st["i"]
    pet.grab().save(os.path.join(st["dir"], "%02d.png" % i))
    st["i"] = i + 1
    if i >= 39:
        t.stop()
        st["k"] += 1
        if st["k"] < len(todo):
            QTimer.singleShot(250, start)
        else:
            app.quit()

t = QTimer(); t.timeout.connect(tick); t.setInterval(40)
QTimer.singleShot(600, start)
app.exec_()
print("exprs loaded:", pet.EXPRS.get(pet.key()))
