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
        if x < 0 or y < 0 or x >= w or y >= h or bg[y, x]:
            continue
        if not (arr[y, x].max() <= tol or arr[y, x].min() >= 190):
            continue
        bg[y, x] = True
        dq.append((x + 1, y)); dq.append((x - 1, y)); dq.append((x, y + 1)); dq.append((x, y - 1))
    a = (~bg).astype(np.float32)
    for _ in range(2):
        a = np.array(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))).astype(np.float32) / 255.0
    a = np.array(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))).astype(np.float32) / 255.0
    return np.dstack([arr, a * 255]).astype(np.uint8)


def prep(rgba, dst):
    a = rgba
    op = a[:, :, 3] > 8
    ys, xs = np.where(op)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    H = y1 - y0 + 1
    # 找那条残留的窄竖边：列内几乎整段不透明、且颜色偏深灰
    cand = []
    for x in range(x0, x0 + max(4, int((x1 - x0) * 0.30))):
        colop = op[y0:y1 + 1, x]
        if colop.mean() < 0.5:
            continue
        c = a[y0:y1 + 1, x][colop][:, :3].astype(np.float32)
        if c.max(axis=1).mean() < 140 and c.std() < 26:
            cand.append(x)
    cut = (cand[-1] + 2) if cand else x0
    im = Image.fromarray(a).crop((cut, 0, a.shape[1], a.shape[0]))
    aa = np.array(im)
    o2 = aa[:, :, 3] > 8
    yy, xx = np.where(o2)
    out = im.crop((int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1))
    out.save(dst)
    print(dst, out.size, "竖边候选列", cand[:3], "...", cand[-3:] if cand else None, "count", len(cand))


prep(np.array(Image.open("peek_out/raw_maid.png").convert("RGBA")), "pet_assets/maid_stand_peek_edge.png")
prep(key_black("peek_out/raw_stage.png"), "pet_assets/stage_stand_peek_edge.png")
