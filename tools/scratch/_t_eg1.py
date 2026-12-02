from PIL import Image
import numpy as np
im = Image.open(r"pet_assets\eat_grass_0.png").convert("RGBA")
a = np.array(im).astype(np.int16)
r, g, b = a[...,0], a[...,1], a[...,2]
green = (g > 90) & (g > r + 25) & (g > b + 25) & (a[...,3] > 60)
ys, xs = np.where(green)
y0 = ys.min(); cut = y0 + 58
a2 = a.copy()
for y in range(y0, cut+8):
    row = green[y]
    w = 1.0 - max(0.0, (y - cut) / 8.0)
    a2[y, row, 3] = (a2[y, row, 3].astype(np.float32) * w).astype(np.int16)
Image.fromarray(np.clip(a2,0,255).astype(np.uint8)).save(r"pet_assets\eat_grass_1.png")
print("ok", y0, cut)
