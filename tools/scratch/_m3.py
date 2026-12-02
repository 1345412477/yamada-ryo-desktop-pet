import numpy as np
from PIL import Image
im = Image.open("peek_out/raw_edge_l.png").convert("RGBA").crop((196, 0, 1330, 1773))
a = np.array(im); op = a[:, :, 3] > 8
ys, xs = np.where(op)
print("bbox", xs.min(), xs.max(), ys.min(), ys.max(), "size", im.size)
y0, y1 = ys.min(), ys.max()
hh = y1 - y0
for f in range(0, 101, 5):
    y = y0 + int(hh * f / 100)
    y = min(y, y1)
    row = op[y]
    c = np.where(row)[0]
    print(f, "%  y=", y, "width", (c.max() - c.min() + 1) if len(c) else 0)
