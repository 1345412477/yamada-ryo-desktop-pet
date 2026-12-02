import numpy as np
from PIL import Image
from collections import deque

def matte(src, dst, tol=60):
    im = Image.open(src).convert("RGB")
    arr = np.array(im).astype(np.float32)
    h, w, _ = arr.shape
    near_white = (255 - arr.min(axis=2)) <= tol          # 近白
    bg = np.zeros((h, w), bool)
    dq = deque()
    for x in range(w):
        dq.append((x, 0)); dq.append((x, h - 1))
    for y in range(h):
        dq.append((0, y)); dq.append((w - 1, y))
    while dq:
        x, y = dq.popleft()
        if x < 0 or y < 0 or x >= w or y >= h or bg[y, x] or not near_white[y, x]:
            continue
        bg[y, x] = True
        dq.append((x + 1, y)); dq.append((x - 1, y)); dq.append((x, y + 1)); dq.append((x, y - 1))

    alpha = np.where(bg, 0.0, 1.0)
    # 用最近的实心像素颜色作为前景 F 估计，把边缘像素对白底去污染
    F = arr.copy()
    known = ~bg
    for _ in range(3):
        unk = ~known
        if not unk.any():
            break
        acc = np.zeros_like(F); cnt = np.zeros((h, w), np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = np.roll(known, (dy, dx), (0, 1)) & unk
            a_ = np.roll(F, (dy, dx), (0, 1))
            acc += a_ * k[..., None]; cnt += k
        fill = cnt > 0
        F[fill] = acc[fill] / cnt[fill][:, None]
        known |= fill
    ring = bg.copy()
    for _ in range(2):                                   # 背景往外不发，往里扩 2px 作为过渡带
        ring = ring | (np.roll(ring, 1, 0) & ~bg | np.roll(ring, -1, 0) & ~bg |
                       np.roll(ring, 1, 1) & ~bg | np.roll(ring, -1, 1) & ~bg)
    edge = (~bg) & ring
    d = (255.0 - arr); dF = (255.0 - F)
    den = (dF ** 2).sum(axis=2) + 1e-3
    a_est = np.clip((d * dF).sum(axis=2) / den, 0, 1)
    a_est = np.where(den < 30, 1.0, a_est)
    alpha = np.where(edge, a_est, alpha)
    out = arr.copy()
    a3 = np.maximum(alpha, 1e-3)[..., None]
    dec = (arr - (1 - a3) * 255.0) / a3
    out = np.where(edge[..., None], np.clip(dec, 0, 255), out)

    rgba = np.dstack([out, np.clip(alpha, 0, 1) * 255]).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(dst)
    print(dst, "透明 %", round(100 * bg.mean(), 1))

matte("peek_out/peek_left.png", "peek_out/peek_left_alpha.png")
matte("peek_out/peek_right.png", "peek_out/peek_right_alpha.png")
