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
out = os.path.join(ROOT, r"tools\shots\_expr_sleepy")
os.makedirs(out, exist_ok=True)
st = {"i": 0}

def go():
    pet.set_expr("sleepy")
    print("expr", pet.expr, "mix", pet.mix, "prev", pet.prev_expr)
    t.start()

def tick():
    i = st["i"]
    pet.grab().save(os.path.join(out, "%02d.png" % i))
    st["i"] = i + 1
    if i >= 19:
        t.stop(); app.quit()

t = QTimer(); t.timeout.connect(tick); t.setInterval(28)
QTimer.singleShot(500, go)
app.exec_()

for f in sorted(os.listdir(out)):
    im = np.array(Image.open(os.path.join(out, f)).convert("RGBA"))
    a = im[..., 3] > 180
    white = int(((im[...,0] > 240) & (im[...,1] > 240) & (im[...,2] > 240) & a).sum())
    bright = float(im[..., :3][a].mean())
    print(f, "white", white, "meanRGB", round(bright, 1))
