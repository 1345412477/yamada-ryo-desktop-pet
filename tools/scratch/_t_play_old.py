import os, sys, time, math, types
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QPixmap, QColor, QPainter
from PyQt5.QtCore import QTimer
import desktop_pet as dp

def old_mix(self, pa, pb, w):
    w = 0.0 if w < 0 else (1.0 if w > 1 else w)
    out = QPixmap(pa.size()); out.fill(QColor(0, 0, 0, 0))
    q = QPainter(out)
    q.setOpacity(1.0 - w); q.drawPixmap(0, 0, pa)
    q.setCompositionMode(QPainter.CompositionMode_Plus)
    q.setOpacity(w); q.drawPixmap(0, 0, pb)
    q.end()
    return (out, self._make_shadow(out))

app = QApplication(sys.argv)
pet = dp.Pet(); pet.show()
pet._mix = types.MethodType(old_mix, pet)
out = os.path.join(ROOT, r"tools\shots\_play_old")
os.makedirs(out, exist_ok=True)
for f in os.listdir(out):
    if f.endswith(".png"): os.remove(os.path.join(out, f))
st = {"i": 0}
def go():
    pet.start_action("play"); t.start()
def tick():
    i = st["i"]; pet.grab().save(os.path.join(out, "%03d.png" % i)); st["i"] = i + 1
    if i >= 89: t.stop(); app.quit()
t = QTimer(); t.timeout.connect(tick); t.setInterval(28)
QTimer.singleShot(400, go)
app.exec_()

import numpy as np
from PIL import Image
rows = []
for f in sorted(os.listdir(out)):
    im = np.array(Image.open(os.path.join(out, f)).convert("RGBA")).astype(np.float32)
    rgb = im[..., :3]
    body = ~((rgb[...,0] > 246) & (rgb[...,1] > 246) & (rgb[...,2] > 246))
    rows.append((f, rgb[body].mean()))
base = rows[0][1]
print("OLD Plus mix -> body mean shifts:")
for f, m in rows[::5]:
    print(f, round(m, 1), "shift", round(m - base, 1))
print("max shift", round(max(abs(r[1]-base) for r in rows), 1))

