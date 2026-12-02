import os, sys
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as dp
import numpy as np
from PIL import Image

app = QApplication(sys.argv)
pet = dp.Pet()
pet.show()
out = os.path.join(ROOT, r"tools\shots\_blink_happy")
os.makedirs(out, exist_ok=True)
st = {"i": 0, "mode": "warm"}

def warm():
    pet.set_expr("happy")
    print("expr", pet.expr)
    QTimer.singleShot(600, start)

def start():
    pet.trigger_blink()
    print("blink_active", pet.blink_active, "i", pet.blink_i)
    t.start()

def tick():
    i = st["i"]
    p = os.path.join(out, "%02d.png" % i)
    pet.grab().save(p)
    st["i"] = i + 1
    if i >= 24:
        t.stop()
        app.quit()

t = QTimer(); t.timeout.connect(tick); t.setInterval(33)
QTimer.singleShot(300, warm)
app.exec_()

files = sorted(os.listdir(out))
for f in files:
    im = np.array(Image.open(os.path.join(out, f)).convert("RGBA"))
    white = int(((im[...,0] > 242) & (im[...,1] > 242) & (im[...,2] > 242) & (im[...,3] > 200)).sum())
    print(f, "white", white)
