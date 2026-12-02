# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw
import numpy as np

def keyed(src, dst, tol=26):
    im = Image.open(src).convert("RGBA")
    w, h = im.size
    px = im.load()
    # 从四周边缘做泛洪：只清外面的白底，角色内部的白色（手、衣领）保留
    seen = np.zeros((h, w), dtype=bool)
    from collections import deque
    dq = deque()
    for x in range(w):
        dq.append((x, 0)); dq.append((x, h - 1))
    for y in range(h):
        dq.append((0, y)); dq.append((w - 1, y))
    while dq:
        x, y = dq.popleft()
        if x < 0 or y < 0 or x >= w or y >= h or seen[y, x]:
            continue
        r, g, b, a = px[x, y]
        if abs(r - 255) > tol or abs(g - 255) > tol or abs(b - 255) > tol:
            continue
        seen[y, x] = True
        px[x, y] = (255, 255, 255, 0)
        dq.append((x + 1, y)); dq.append((x - 1, y)); dq.append((x, y + 1)); dq.append((x, y - 1))
    # 边缘一圈半透明的白，按邻接透明度羽化一下
    arr = np.array(im)
    a = arr[:, :, 3].astype(np.float32)
    for _ in range(2):
        pad = np.pad(a, 1, mode="edge")
        nb = (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]) / 4.0
        a = np.where(a > 0, np.minimum(a, np.maximum(a, nb * 1.6 + 40)), a)
    arr[:, :, 3] = np.clip(a, 0, 255).astype(np.uint8)
    Image.fromarray(arr, "RGBA").save(dst)
    print(dst, "ok")

keyed("peek_out/peek_left.png", "peek_out/peek_left_alpha.png")
keyed("peek_out/peek_right.png", "peek_out/peek_right_alpha.png")

