import os, sys
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet(); pet.show()
D = os.path.join(ROOT, r"tools\shots\_star_only")
os.makedirs(D, exist_ok=True)
for f in os.listdir(D):
    if f.endswith(".png"): os.remove(os.path.join(D, f))
st = {"i": 0}

def go():
    pet.stop_actions()
    pet.action = None
    pet.set_expr("star")
    QTimer.singleShot(800, lambda: pet.trigger_blink())
    QTimer.singleShot(830, lambda: t.start())

def tick():
    i = st["i"]
    pet.grab().save(os.path.join(D, "%02d.png" % i))
    st["i"] = i + 1
    if i >= 19:
        t.stop(); app.quit()

t = QTimer(); t.timeout.connect(tick); t.setInterval(40)
QTimer.singleShot(600, go)
app.exec_()
print("action during:", pet.action, "expr:", pet.expr)
