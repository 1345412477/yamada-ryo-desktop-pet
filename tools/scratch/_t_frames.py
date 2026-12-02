from PIL import Image
import numpy as np

q = Image.open(r"pet_assets\question_0.png").convert("RGBA")
qa = np.array(q)
reg = qa[0:150, 460:640]
ys, xs = np.where(reg[...,3] > 10)
print("region px", len(xs), "bbox", (xs.min()+460, ys.min(), xs.max()+460, ys.max()) if len(xs) else None)

# ---- 疑问：第2帧问号变淡再回来（这里做淡一档）
q1 = qa.copy()
q1[0:150, 460:640, 3] = (q1[0:150, 460:640, 3].astype(np.float32) * 0.30).astype(np.uint8)
Image.fromarray(q1).save(r"pet_assets\question_1.png")

# ---- 吃草：第2帧草尖被咬掉一截
im = Image.open(r"pet_assets\eat_grass_0.png").convert("RGBA")
a = np.array(im).astype(np.int16)
r, g, b = a[...,0], a[...,1], a[...,2]
green = (g > 90) & (g > r + 25) & (g > b + 25) & (a[...,3] > 60)
ys, xs = np.where(green)
y0 = ys.min()
cut = y0 + 34
a2 = a.copy()
band = []
for y in range(y0, cut+6):
    row = green[y]
    w = 1.0 - max(0.0, (y - cut) / 6.0)
    a2[y, row, 3] = (a2[y, row, 3].astype(np.float32) * w).astype(np.int16)
Image.fromarray(np.clip(a2,0,255).astype(np.uint8)).save(r"pet_assets\eat_grass_1.png")
print("cut from", y0, "to", cut)
print("done")
