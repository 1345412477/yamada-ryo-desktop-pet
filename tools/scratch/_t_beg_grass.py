from PIL import Image, ImageDraw
import math
import numpy as np

SRC = r"tools\scratch\stand_beg_0_nograss.png"
base = Image.open(SRC).convert("RGBA")
W, H = base.size
SS = 4

blades = [
    (330, 560, 290, 542, 238, 544, 5.0, 0),
    (325, 554, 285, 534, 240, 536, 4.8, 0),
    (320, 564, 280, 554, 246, 542, 4.6, 0),
    (335, 548, 296, 526, 250, 522, 4.8, 0),
    (330, 560, 372, 542, 392, 544, 5.0, 0),
    (335, 554, 376, 534, 390, 536, 4.8, 0),
    (325, 564, 366, 554, 386, 542, 4.6, 0),
    (335, 548, 374, 526, 382, 522, 4.8, 0),
    (315, 560, 300, 532, 288, 512, 5.4, 1),
    (325, 560, 315, 528, 308, 508, 6.0, 1),
    (335, 560, 338, 528, 338, 505, 6.4, 1),
    (345, 560, 360, 530, 366, 510, 6.0, 1),
    (305, 558, 285, 536, 272, 522, 5.2, 1),
    (355, 558, 376, 538, 386, 525, 5.0, 1),
    (320, 556, 308, 538, 300, 520, 5.6, 1),
    (340, 556, 352, 538, 358, 522, 5.4, 1),
]
OFF = -39
EDGE = (52, 92, 45, 255)
FILL = {0: (101, 146, 66, 255), 1: (124, 172, 81, 255)}
HI = (152, 194, 106, 255)

def bez(p0, p1, p2, t):
    u = 1 - t
    return (u*u*p0[0] + 2*u*t*p1[0] + t*t*p2[0],
            u*u*p0[1] + 2*u*t*p1[1] + t*t*p2[1])

def poly_of(b, widen=0.0):
    cx, cy, mx, my, tx, ty, half = b[:7]
    n = 44
    left, right = [], []
    for i in range(n + 1):
        t = i / n
        x, y = bez((cx, cy), (mx, my), (tx, ty), t)
        x2, y2 = bez((cx, cy), (mx, my), (tx, ty), min(1.0, t + 0.008))
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        w = (half + widen) * (1 - t) ** 0.60
        if t > 0.97:
            w *= 0.28
        w = max(w, 0.0)
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return [((px + OFF) * SS, py * SS) for px, py in (left + right[::-1])]

layer = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
d = ImageDraw.Draw(layer)
for lvl in (0, 1):
    for b in blades:
        if b[7] == lvl:
            d.polygon(poly_of(b, 1.8), fill=EDGE)
    for b in blades:
        if b[7] == lvl:
            d.polygon(poly_of(b, -1.1), fill=FILL[lvl])
    for b in blades:
        if b[7] != lvl:
            continue
        for side in (1, -1):
            pts = []
            for i in range(22):
                t = 0.08 + 0.76 * i / 21
                x, y = bez((b[0], b[1]), (b[2], b[3]), (b[4], b[5]), t)
                x2, y2 = bez((b[0], b[1]), (b[2], b[3]), (b[4], b[5]), min(1.0, t + 0.008))
                dx, dy = x2 - x, y2 - y
                ln = math.hypot(dx, dy) or 1.0
                nx, ny = -dy / ln, dx / ln
                w = b[6] * (1 - t) ** 0.60
                o = -0.30 * w * side
                pts.append(((x + nx * o + OFF) * SS, (y + ny * o) * SS))
            d.line(pts, fill=HI, width=max(2, int(1.3 * SS)), joint="curve")

layer = layer.resize((W, H), Image.LANCZOS)
out = Image.alpha_composite(base, layer)

# 碗口前沿：逐列按碗沿的弧线把原图盖回去，草根就顺着碗沿收口，不会出现一条直边
cx, cy, rx, ry = 324.0, 540.0, 94.0, 21.0
marr = np.zeros((H, W), np.uint8)
for x in range(int(cx - rx), int(cx + rx) + 1):
    if x < 0 or x >= W:
        continue
    k = (x - cx) / rx
    k = max(-1.0, min(1.0, k))
    y0 = int(round(cy + ry * math.sqrt(1.0 - k * k)))
    y0 = max(0, min(H - 1, y0))
    marr[y0:, x] = 255
mask = Image.fromarray(marr)
out.paste(base, (0, 0), mask)
out.save(r"pet_assets\stand_beg_0.png")
print("saved")
