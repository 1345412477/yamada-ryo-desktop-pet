import numpy as np
from PIL import Image, ImageFilter
from collections import deque

def key_black(src, tol=24):
    arr = np.array(Image.open(src).convert("RGB")).astype(np.float32)
    h, w, _ = arr.shape
    bg = np.zeros((h, w), bool)
    dq = deque()
    for x in range(w):
        dq.append((x, 0)); dq.append((x, h - 1))
    for y in range(h):
        dq.append((0, y)); dq.append((w - 1, y))
    while dq:
        x, y = dq.popleft()
        if x < 0 or y < 0 or x >= w or y >= h or bg[y, x] or arr[y, x].max() > tol:
            continue
        bg[y, x] = True
        dq.append((x + 1, y)); dq.append((x - 1, y)); dq.append((x, y + 1)); dq.append((x, y - 1))
    a = (~bg).astype(np.float32)
    a = np.array(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))).astype(np.float32) / 255.0
    a = np.array(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))).astype(np.float32) / 255.0
    return np.dstack([arr, a * 255]).astype(np.uint8)

a = key_black("peek_out/raw_stage.png")
op = a[:, :, 3] > 8
ys, xs = np.where(op)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
print("bbox", x0, x1, y0, y1)
cand = []
for x in range(x0, x0 + 60):
    col = op[y0:y1 + 1, x]
    if col.mean() < 0.45:
        print("  x", x, "frac", round(float(col.mean()), 2), "skip")
        continue
    c = a[y0:y1 + 1, x][col][:, :3].astype(np.float32)
    print("  x", x, "frac", round(float(col.mean()), 2), "mean", round(float(c.max(axis=1).mean()), 1), "std", round(float(c.std()), 1))
    if c.max(axis=1).mean() < 110 and c.std() < 30:
        cand.append(x)
cut = (cand[-1] + 2) if cand else x0
im = Image.fromarray(a).crop((cut, 0, a.shape[1], a.shape[0]))
o2 = np.array(im)[:, :, 3] > 8
yy, xx = np.where(o2)
out = im.crop((int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1))
out.save("pet_assets/stage_stand_peek_edge.png")
print("cut", cut, "saved", out.size)
