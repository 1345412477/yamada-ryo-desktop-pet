import numpy as np
from PIL import Image
im = Image.open("peek_out/raw_edge_l.png").convert("RGBA")
# 去掉模型坚持画出来的那条窄竖边（在 x≈189..195 的一条竖线），并把四周透明留白裁到内容
im = im.crop((196, 0, im.width, im.height))
a = np.array(im); op = a[:, :, 3] > 8
ys, xs = np.where(op)
box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
out = im.crop(box)
out.save("pet_assets/stand_peek_edge.png")
print("saved", out.size, "透明边界对齐：左边缘即身体被裁的位置")
arr = np.array(out); print("left col opaque frac", round(float((arr[:, 0, 3] > 8).mean()), 2))
