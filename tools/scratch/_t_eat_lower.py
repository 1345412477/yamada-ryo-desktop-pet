import numpy as np
from PIL import Image

def warp_down(im, y0, y1, d):
    a = np.array(im).astype(np.float32)
    h, w = a.shape[:2]
    ys = np.arange(h, dtype=np.float32)
    off = np.zeros(h, dtype=np.float32)
    off[:y0] = d
    m = (ys >= y0) & (ys < y1)
    k = (ys[m] - y0) / float(y1 - y0)
    off[m] = d * (1.0 - k)
    src = np.clip(ys - off, 0, h - 1.001)
    i0 = np.floor(src).astype(int)
    i1 = np.minimum(i0 + 1, h - 1)
    f = (src - i0)[:, None, None]
    out = a[i0] * (1 - f) + a[i1] * f
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

src = Image.open(r"tools\scratch\stand_eat_grass_1_bak.png").convert("RGBA")
res = warp_down(src, 350, 520, 16)
res.save(r"pet_assets\stand_eat_grass_1.png")
a = np.array(src); b = np.array(res)
print("bbox a", Image.fromarray(a).getbbox(), "bbox b", res.getbbox())
