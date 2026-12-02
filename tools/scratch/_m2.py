import numpy as np
from PIL import Image
a = np.array(Image.open("peek_out/raw_edge_l.png").convert("RGBA"))
al = a[:, :, 3] > 8
h, w = al.shape
for x in range(120, 190, 3):
    col = al[:, x]
    if col.any():
        ys = np.where(col)[0]
        print(x, "frac", round(float(col.mean()), 2), "y", ys.min(), ys.max())
    else:
        print(x, "empty")
st = np.array(Image.open("pet_assets/stand_normal.png").convert("RGBA"))
op = st[:, :, 3] > 8
ys, xs = np.where(op)
print("stand bbox", xs.min(), xs.max(), ys.min(), ys.max(), "size", st.shape)
