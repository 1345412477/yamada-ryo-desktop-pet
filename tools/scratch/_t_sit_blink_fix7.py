# -*- coding: utf-8 -*-
"""坐姿眨眼序列 v7：闭眼线借用站姿，中间态靠眼皮下落

闭眼帧 = sit_normal 的皮肤 + stand_blink_3 上移 22px 的闭眼线。
中间态 = 以 sit_normal 为底，把「闭眼帧」按眼皮下落的进度盖上去，
         切口上补一条和站姿同款的粗睫毛线，盖住露出来的眼白。
"""
import os
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_fix'
os.makedirs(OUT, exist_ok=True)

EYES = [
    dict(cx=365, cy=340, rx=46, ry=44),
    dict(cx=231, cy=352, rx=40, ry=38),
]
FEATHER = 0.4
INK = (32, 28, 36)
DY = 22


def build_closed():
    """坐姿闭眼帧：坐姿的脸 + 站姿的闭眼线"""
    sit = Image.open(os.path.join(ROOT, 'sit_normal.png')).convert('RGBA')
    sn = Image.open(os.path.join(ROOT, 'stand_normal.png')).convert('RGBA')
    sc = Image.open(os.path.join(ROOT, 'stand_blink_3.png')).convert('RGBA')

    a = np.array(sn).astype(np.int16)
    b = np.array(sc).astype(np.int16)
    d = np.abs(a[..., :3] - b[..., :3]).max(axis=2)
    m = (d > 18).astype(np.uint8) * 255
    keep = np.zeros_like(m)
    keep[280:430, 180:420] = 255
    m = np.minimum(m, keep)
    img = Image.fromarray(m).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(2.2))
    mm = np.array(img).astype(np.float32) / 255.0

    base = np.array(sit).astype(np.float32)
    src = np.roll(np.array(sc).astype(np.float32), -DY, axis=0)
    mm = np.roll(mm, -DY, axis=0)[..., None]
    out = base * (1 - mm) + src * mm
    out[..., 3] = base[..., 3]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def make_frame(base_rgba, closed_rgba, t):
    if t >= 0.999:
        return closed_rgba.copy()
    a = np.array(base_rgba).astype(np.float32)
    c = np.array(closed_rgba).astype(np.float32)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]

    m = np.zeros((h, w), dtype=np.float32)
    cuts = []
    for e in EYES:
        cx, cy, rx, ry = e['cx'], e['cy'], e['rx'], e['ry']
        xn = np.clip((xx - cx) / rx, -1, 1)
        ell = (xn ** 2 + ((yy - cy) / ry) ** 2) <= 1.0
        top = cy - ry * 0.95
        bot = cy + ry * 1.02
        cut = top + (bot - top) * t - ry * 0.18 * (1 - xn ** 2)
        m = np.maximum(m, (ell & (yy < cut)).astype(np.float32))
        cuts.append((cx, cy, rx, ry, top, bot))

    m = np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(FEATHER)), dtype=np.float32) / 255.0
    out = a * (1 - m[..., None]) + c * m[..., None]
    out[..., 3] = a[..., 3]

    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    layer = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    alpha = int(246 * (1 - max(0.0, (t - 0.60) / 0.40) * 0.9))
    for cx, cy, rx, ry, top, bot in cuts:
        sxs = np.arange(cx - rx * 0.60, cx + rx * 0.60, 0.4)
        xn = np.clip((sxs - cx) / (rx * 0.62), -1, 1)
        y2 = top + (bot - top) * t - ry * 0.18 * (1 - xn ** 2) + 3.0
        y2 = y2 - ry * 0.12 * np.abs(xn) ** 2.4
        wide = 4.0 + 2.0 * min(1.0, t * 1.5)
        d.line(list(zip(sxs.tolist(), y2.tolist())),
               fill=INK + (alpha,), width=int(round(wide)), joint='curve')
    layer = layer.filter(ImageFilter.GaussianBlur(0.5))
    res = Image.alpha_composite(img, layer)
    arr = np.array(res)
    arr[..., 3] = np.array(base_rgba)[..., 3]
    return Image.fromarray(arr)


if __name__ == '__main__':
    base = Image.open(os.path.join(ROOT, 'sit_normal.png')).convert('RGBA')
    closed = build_closed()
    closed.save(os.path.join(OUT, 'sit_blink_closed.png'))

    plan = [('blink_0', 0.20), ('blink_1', 0.50), ('blink_2', 0.86),
            ('blink_3', 1.00), ('blink_4', 0.68), ('blink_5', 0.30)]
    for name, t in plan:
        make_frame(base, closed, t).save(os.path.join(OUT, 'sit_%s.png' % name))
        print('saved', name, 't=%.2f' % t)
