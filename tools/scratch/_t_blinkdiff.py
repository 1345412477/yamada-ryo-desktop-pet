from PIL import Image
import numpy as np
P = r"pet_assets\stand_blink_%d.png"
ims = {i: np.array(Image.open(P % i).convert("RGBA")).astype(np.int16) for i in range(6)}
def diff(a, b):
    d = np.abs(ims[a] - ims[b]).sum(axis=2)
    m = d > 18
    ys, xs = np.where(m)
    if len(ys) == 0:
        return "0 px"
    return "%d px  bbox x%d-%d y%d-%d" % (m.sum(), xs.min(), xs.max(), ys.min(), ys.max())
for a, b in [(0,1),(1,2),(2,3),(3,4),(4,5),(1,3),(1,4)]:
    print("blink_%d vs blink_%d : %s" % (a, b, diff(a,b)))
