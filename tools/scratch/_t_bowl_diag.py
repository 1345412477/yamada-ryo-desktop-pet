from PIL import Image
import numpy as np
a = np.array(Image.open(r"pet_assets\stand_beg_0.png").convert("RGBA"))
b = np.array(Image.open(r"tools\scratch\stand_beg_0_nograss.png").convert("RGBA"))
d = np.abs(a.astype(int) - b.astype(int)).sum(axis=2)
m = d > 12
ys, xs = np.where(m)
print("diff bbox", xs.min(), ys.min(), xs.max(), ys.max(), "px", m.sum())
# 找大块"恢复成原图"的区域（草被抹掉的矩形）
reg = a[505:575, 330:410]
print("unique colors in region:", len(np.unique(reg.reshape(-1,4), axis=0)))
box = (225, 495, 420, 585)
k = 5
c = Image.open(r"pet_assets\stand_beg_0.png").convert("RGBA").crop(box)
c = c.resize((c.width*k, c.height*k), Image.NEAREST)
bg = Image.new("RGB", c.size, (250, 250, 250))
bg.paste(c, (0,0), c)
bg.save(r"tools\shots\_beg_bowl_zoom.png")
print(bg.size)
