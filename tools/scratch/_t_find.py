from PIL import Image
import numpy as np

# 草的绿色 bbox
im = Image.open(r"pet_assets\eat_grass_0.png").convert("RGBA")
a = np.array(im).astype(np.int16)
r, g, b = a[...,0], a[...,1], a[...,2]
green = (g > 90) & (g > r + 25) & (g > b + 25) & (a[...,3] > 60)
ys, xs = np.where(green)
print("grass bbox", xs.min(), ys.min(), xs.max(), ys.max(), green.sum())

# 问号 bbox（深色、在头顶上方）
q = Image.open(r"pet_assets\question_0.png").convert("RGBA")
qa = np.array(q).astype(np.int16)
dark = (qa[...,:3].mean(axis=2) < 120) & (qa[...,3] > 60)
top = dark[:160, :]
ys2, xs2 = np.where(top)
print("q mark bbox", xs2.min(), ys2.min(), xs2.max(), ys2.max())
