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
out = os.path.join(ROOT, r"tools\shots\_play_seq")
os.makedirs(out, exist_ok=True)
ex = [f for f in os.listdir(out) if f.endswith(".png")]
for f in ex: os.remove(os.path.join(out, f))
st = {"i": 0}

def go():
    pet.start_action("play")
    print("action", pet.action, "outfit", pet.outfit)
    t.start()

def tick():
    i = st["i"]
    pet.grab().save(os.path.join(out, "%03d.png" % i))
    st["i"] = i + 1
    if i >= 89:
        t.stop(); app.quit()

t = QTimer(); t.timeout.connect(tick); t.setInterval(28)
QTimer.singleShot(400, go)
app.exec_()

prev = None
rows = []
for f in sorted(os.listdir(out)):
    im = np.array(Image.open(os.path.join(out, f)).convert("RGBA"))
    a = im[..., 3] > 180
    white = int(((im[...,0] > 240) & (im[...,1] > 240) & (im[...,2] > 240) & a).sum())
    rgb = im[..., :3].astype(np.float32)
    if prev is not None:
        d = float(np.abs(rgb - prev)[a].mean()) if a.any() else 0.0
    else:
        d = 0.0
    prev = rgb
    rows.append((f, white, d))
for f, w, d in rows:
    flag = "  <<<" if w > 60 or d > 12 else ""
    print(f, "white", w, "deltaMAE", round(d, 2), flag)
print("max white", max(r[1] for r in rows), "max delta", round(max(r[2] for r in rows), 2))
