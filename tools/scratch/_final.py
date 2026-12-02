import numpy as np
from PIL import Image, ImageOps

src = Image.open("peek_out/_ring_left.png").convert("RGBA")
a = np.array(src)[:, :, 3]
ys, xs = np.where(a > 8)
pad = 14
box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, src.width), min(ys.max() + pad, src.height))
left = src.crop(box)
right = ImageOps.mirror(left)
left.save("peek_out/yamada_peek_left.png")
right.save("peek_out/yamada_peek_right.png")
print(left.size, right.size)

# 一对并排预览（左右各留白，避免竖边贴在一起）
gap = 120
W = left.width * 2 + gap
H = left.height
card = Image.new("RGB", (W, H), (252, 252, 252))
card.paste(left, (0, 0), left)
card.paste(right, (left.width + gap, 0), right)
card.save("peek_out/yamada_peek_pair.png")
card.copy().resize((W // 2, H // 2), Image.LANCZOS).save("peek_out/_pair_small.png")
print("pair ok", card.size)
