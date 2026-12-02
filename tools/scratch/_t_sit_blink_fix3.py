# -*- coding: utf-8 -*-
"""坐姿闭眼帧重做 v3

v1 平涂一块发白，v2 用 inpaint 把黑眼线拖成了一片黑。
v3 换成：按列取眼睛下方的真实皮肤色（带一点上暗下亮的渐变）来铺，
闭眼线固定在眼裂位置、中间低两端翘，跟着眼皮一起落。
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_fix'
os.makedirs(OUT, exist_ok=True)

EYES = [
    dict(cx=365, cy=339, rx=35, ry=32),
    dict(cx=233, cy=351, rx=29, ry=27),
]

INK = (36, 33, 42)
INK2 = (104, 92, 94)


def _is_hair(px):
    return int(px[2]) > int(px[0]) + 14 and int(px[2]) > 90


def skin_columns(arr, e):
    """沿每一列，从眼睛下沿往下找一个真皮肤像素当这列的填充色。"""
    cx, cy, rx, ry = e['cx'], e['cy'], e['rx'], e['ry']
    h, w = arr.shape[:2]
    out = {}
    for x in range(int(cx - rx * 1.1), int(cx + rx * 1.1) + 1):
        if x < 0 or x >= w:
            continue
        best = None
        for dy in range(int(ry + 4), int(ry + 26)):
            y = int(cy + dy)
            if y >= h:
                break
            px = arr[y, x]
            if px[3] < 200:
                continue
            if _is_hair(px):
                continue
            r, g, b = int(px[0]), int(px[1]), int(px[2])
            if r > 200 and g > 180 and b > 165:
                best = px[:3].astype(np.float32)
                break
        if best is not None:
            out[x] = best
    return out


def make_frame(src_rgba, t):
    arr = np.array(src_rgba.convert('RGBA')).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]

    hair = (arr[..., 2] > arr[..., 0] + 14) & (arr[..., 2] > 90)
    rgb = arr[..., :3]

    lids = []
    for e in EYES:
        cx, cy, rx, ry = e['cx'], e['cy'], e['rx'], e['ry']
        cols = skin_columns(arr, e)
        if not cols:
            continue
        xs = np.array(sorted(cols.keys()))
        skins = np.stack([cols[x] for x in xs])

        xn_grid = np.clip((xx - cx) / (rx * 1.02), -1, 1)
        ell = (xn_grid ** 2 + ((yy - cy) / (ry * 1.02)) ** 2) <= 1.0

        # 眼皮：从眼睛顶部落到眼裂（cy + 0.10*ry），不再落到最底
        top = cy - ry * 0.98
        closed = cy + ry * 0.10
        lid = top + (closed - top) * t - ry * 0.10 * (1 - xn_grid ** 2)
        cover = ell & (yy < lid) & (~hair)
        if not cover.any():
            lids.append((cx, cy, rx, ry, lid, top, closed))
            continue

        # 逐列取皮肤色（左右边缘用最近的一列）
        idx = np.clip(np.searchsorted(xs, np.arange(w)), 0, len(xs) - 1)
        col_rgb = skins[idx]                       # (w,3)
        fill = np.repeat(col_rgb[None, :, :], h, axis=0)   # (h,w,3)
        # 上暗下亮一点点，别像贴纸
        grad = np.clip((yy - (cy - ry)) / (2.0 * ry), 0, 1)[..., None]
        fill = fill * (0.975 + 0.035 * grad)

        # 羽化遮罩
        m = cover.astype(np.float32)
        m = np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(0.9)), dtype=np.float32) / 255.0
        m *= ell.astype(np.float32)
        m[hair] = 0.0
        m = m[..., None]
        rgb[:] = rgb * (1 - m) + fill * m
        lids.append((cx, cy, rx, ry, lid, top, closed))

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    layer = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for cx, cy, rx, ry, lid, top, closed in lids:
        if t < 0.05:
            continue
        sxs = np.arange(cx - rx * 0.90, cx + rx * 0.90, 0.4)
        xn = np.clip((sxs - cx) / (rx * 1.0), -1, 1)
        y = top + (closed - top) * t - ry * 0.10 * (1 - xn ** 2) + ry * 0.17 * (1 - xn ** 2)
        # 两端再抬起来一点，像闭眼的弧
        y = y - ry * 0.30 * np.abs(xn) ** 2.2
        pts = list(zip(sxs.tolist(), y.tolist()))
        wide = 3.0 + 2.6 * min(1.0, t * 1.8)
        a = int(242 * min(1.0, 0.3 + t * 1.5))
        d.line(pts, fill=INK + (a,), width=int(round(wide)), joint='curve')
        if t > 0.5:
            pts2 = [(px, py + wide * 1.35) for px, py in pts]
            d.line(pts2, fill=INK2 + (int(a * 0.5),),
                   width=max(1, int(round(wide * 0.36))), joint='curve')
    layer = layer.filter(ImageFilter.GaussianBlur(0.35))
    out = Image.alpha_composite(out, layer)

    # 头发、透明区一律用原图像素
    na = np.array(out)
    keep = hair | (arr[..., 3] < 200)
    na[keep] = np.array(src_rgba.convert('RGBA'))[keep]
    na[..., 3] = arr[..., 3]
    return Image.fromarray(na)


if __name__ == '__main__':
    src = Image.open(os.path.join(ROOT, 'sit_normal.png')).convert('RGBA')
    plan = [('blink_0', 0.14), ('blink_1', 0.42), ('blink_2', 0.74),
            ('blink_3', 1.00), ('blink_4', 0.64), ('blink_5', 0.26)]
    for name, t in plan:
        im = make_frame(src, t)
        im.save(os.path.join(OUT, 'sit_%s.png' % name))
        print('saved', name, 't=%.2f' % t)
