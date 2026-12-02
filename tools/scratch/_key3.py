import numpy as np
from PIL import Image
from collections import deque

def matte_black(src, dst, tol=24):
    arr = np.array(Image.open(src).convert("RGB")).astype(np.float32)
    h, w, _ = arr.shape
    dark = arr.max(axis=2) <= tol
    bg = np.zeros((h, w), bool)
    dq = deque()
    for x in range(w):
        dq.append((x, 0)); dq.append((x, h - 1))
    for y in range(h):
        dq.append((0, y)); dq.append((w - 1, y))
    while dq:
        x, y = dq.popleft()
        if x < 0 or y < 0 or x >= w or y >= h or bg[y, x] or not dark[y, x]:
            continue
        bg[y, x] = True
        dq.append((x + 1, y)); dq.append((x - 1, y)); dq.append((x, y + 1)); dq.append((x, y - 1))

    known = ~bg
    F = arr.copy()
    for _ in range(3):
        unk = ~known
        if not unk.any():
            break
        acc = np.zeros_like(F); cnt = np.zeros((h, w), np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = np.roll(known, (dy, dx), (0, 1)) & unk
            F += np.roll(F, (dy, dx), (0, 1)) * 0  # noop
            acc += np.roll(arr, (dy, dx), (0, 1)) * k[..., None]
            cnt += k
        fill = cnt > 0
        F[fill] = acc[fill] / cnt[fill][:, None]
        known |= fill

    edge = np.zeros((h, w), bool)
    ring = bg.copy()
    for _ in range(2):
        ring = ring | (np.roll(bg, 1, 0) & ~bg) | (np.roll(bg, -1, 0) & ~bg) | (np.roll(bg, 1, 1) & ~bg) | (np.roll(bg, -1, 1) & ~bg)
    edge = (~bg) & ring

    alpha = np.where(bg, 0.0, 1.0)
    a_est = np.clip(arr.max(axis=2) / np.maximum(F.max(axis=2), 1e-3), 0, 1)
    alpha = np.where(edge, a_est, alpha)

    out = arr.copy()
    a3 = np.maximum(alpha, 1e-3)[..., None]
    dec = (arr - (1 - a3) * 0.0) / a3
    out = np.where(edge[..., None], np.clip(dec, 0, 255), out)

    rgba = np.dstack([out, np.clip(alpha, 0, 1) * 255]).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(dst)
    print(dst, "透明 %", round(100 * bg.mean(), 1))

matte_black("peek_out/peek_left.png", "peek_out/peek_left_a.png")
matte_black("peek_out/peek_right.png", "peek_out/peek_right_a.png")

back = Image.new("RGB", (1330 * 2 + 20, 1773), (250, 250, 250))
for i, f in enumerate(["peek_out/peek_left_a.png", "peek_out/peek_right_a.png"]):
    im = Image.open(f).convert("RGBA")
    back.paste(im, (i * (1330 + 20), 0), im)
back.thumbnail((1200, 800), Image.LANCZOS)
back.save("peek_out/_check_white.png")
