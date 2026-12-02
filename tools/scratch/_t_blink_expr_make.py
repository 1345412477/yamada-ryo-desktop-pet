import os
from PIL import Image
import numpy as np
A = r"pet_assets\stand_%s.png"
BOX = (166, 286, 434, 394)

def feather(size, pad=6):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    dx = np.minimum(xx, w - 1 - xx)
    dy = np.minimum(yy, h - 1 - yy)
    d = np.minimum(dx, dy).astype(np.float32)
    a = np.clip(d / pad, 0.0, 1.0)
    return Image.fromarray((a * 255).astype(np.uint8), "L")

src = Image.open(A % "blink_3").convert("RGBA")
crop = src.crop(BOX)
m = feather(crop.size, 6)
for expr in ("happy", "sleepy"):
    dst = Image.open(A % expr).convert("RGBA")
    dst.paste(crop, (BOX[0], BOX[1]), m)
    dst.save(r"pet_assets\stand_%s_blink.png" % expr)
    print("saved", expr, dst.size)
for f in ("stand_happy_blink_3.png", "stand_sleepy_blink_3.png"):
    p = os.path.join("pet_assets", f)
    if os.path.exists(p): os.remove(p); print("removed", f)
