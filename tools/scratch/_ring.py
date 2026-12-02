import numpy as np
from PIL import Image, ImageFilter, ImageOps
from collections import deque

def key(src, dst, tol=24):
    arr = np.array(Image.open(src).convert("RGB")).astype(np.float32)
    h, w, _ = arr.shape
    # 1) 黑底：从边框泛洪吃掉纯黑
    bg = np.zeros((h, w), bool)
    dark = arr.max(axis=2) <= tol
    dq = deque()
    for x in range(w):
        dq.append((x, 0)); dq.append((x, h - 1))
    for y in range(h):
        dq.append((0, y)); dq.append((w - 1, y))
    while dq:
        x, y = dq.popleft()
        if x < 0 or y < 0 or x >= w or y >= h or bg[y, x]:
            continue
        if not (dark[y, x] or bg[y, x]):
            # 2) 越过黑底后，把连着的白色贴纸描边也吃掉
            if arr[y, x].min() < 190:
                continue
        bg[y, x] = True
        dq.append((x + 1, y)); dq.append((x - 1, y)); dq.append((x, y + 1)); dq.append((x, y - 1))

    a = (~bg).astype(np.float32)
    for _ in range(2):                       # 收 2px，去掉过渡脏边
        m = Image.fromarray((a * 255).astype(np.uint8))
        a = np.array(m.filter(ImageFilter.MinFilter(3))).astype(np.float32) / 255.0
    a = np.array(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))).astype(np.float32) / 255.0
    rgba = np.dstack([arr, a * 255]).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(dst)
    print(dst, "透明 %", round(100 * bg.mean(), 1))

key("peek_out/peek_left.png", "peek_out/_ring_left.png")
key("peek_out/peek_right.png", "peek_out/_ring_right.png")

# 预览
ims = []
for f in ("peek_out/_ring_left.png", "peek_out/_ring_right.png"):
    im = Image.open(f).convert("RGBA"); ims.append(im)
W = sum(i.width for i in ims) + 20
H = max(i.height for i in ims)
bgc = Image.new("RGB", (W, H), (250, 250, 250))
x = 0
for i in ims:
    bgc.paste(i, (x, 0), i); x += i.width + 20
bgc.thumbnail((1200, 800), Image.LANCZOS)
bgc.save("peek_out/_ring_preview.png")
