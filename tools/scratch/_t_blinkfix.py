import os, sys
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as dp
import numpy as np
from PIL import Image

app = QApplication(sys.argv)
pet = dp.Pet(); pet.show()
st = {"i": 0, "expr": "happy", "dir": None}

def shot_dir(e):
    d = os.path.join(ROOT, r"tools\shots\_blinkfix_" + e)
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        if f.endswith(".png"): os.remove(os.path.join(d, f))
    return d

def start_expr():
    e = st["expr"]
    st["dir"] = shot_dir(e)
    pet.set_expr(e)
    QTimer.singleShot(700, fire_blink)

def fire_blink():
    print("state blink_active/drag/grab/edge/action:", pet.blink_active, pet.dragging, pet.grabbing, pet.edge, pet.action); print("blink ->", pet.trigger_blink(), "now", pet.blink_active)
    t.start()

def tick():
    i = st["i"]
    pet.grab().save(os.path.join(st["dir"], "%02d.png" % i))
    st["i"] = i + 1
    if i >= 25:
        t.stop()
        if st["expr"] == "happy":
            st["expr"] = "sleepy"; st["i"] = 0
            QTimer.singleShot(200, start_expr)
        else:
            app.quit()

t = QTimer(); t.timeout.connect(tick); t.setInterval(28)
QTimer.singleShot(600, start_expr)
app.exec_()

for e in ("happy", "sleepy"):
    d = os.path.join(ROOT, r"tools\shots\_blinkfix_" + e)
    ws = []
    for f in sorted(os.listdir(d)):
        im = np.array(Image.open(os.path.join(d, f)).convert("RGBA"))
        a = im[..., 3] > 180
        w = int(((im[...,0] > 240) & (im[...,1] > 240) & (im[...,2] > 240) & a).sum())
        ws.append(w)
    print(e, "white max", max(ws), "min", min(ws), "frames", len(ws))

