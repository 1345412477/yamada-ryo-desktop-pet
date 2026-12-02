import numpy as np
from PIL import Image
def rows(p, x0=315, x1=415, y0=280, y1=370):
    a = np.array(Image.open(p).convert("RGB")).astype(np.int16)
    seg = a[y0:y1, x0:x1]
    g = seg.mean(axis=2)
    dark = (g < 120).sum(axis=1)
    print("==", p)
    for i, v in enumerate(dark):
        if v > 3:
            print(" y=%d  n=%d" % (y0+i, v))
rows(r"pet_assets\sit_normal.png")
rows(r"tools\shots\_stand_fix\sit_blink_1.png")
