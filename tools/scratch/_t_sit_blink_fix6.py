# -*- coding: utf-8 -*-
"""坐姿闭眼帧重做 v6

v5 的问题：眼皮切过眼球时，切口露出白眼球，形成一条白边。
真实作画里眼皮边缘就是睫毛线——所以 v6 在切口上补一条睫毛线把它压住，
越接近全闭越淡，最后交给 blink_3 自带的闭眼线。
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
FEATHER = 0.9
INK = (38, 34, 44)


def make_frame(base_rgba, closed_rgba, t):
    a = np.array(base_rgba).astype(np.float32)
    c = np.array(closed_rgba).astype(np.float32)
    if t <= 0.01:
        return base_rgba.copy()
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
        m = np.maximum(m, (ell & (yy < cut + 3.0)).astype(np.float32))
        cuts.append((cx, cy, rx, ry, top, bot))

    m = np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(FEATHER)), dtype=np.float32) / 255.0
    out = a * (1 - m[..., None]) + c * m[..., None]
    out[..., 3] = a[..., 3]

    # 切口上补睫毛线，压住露出来的眼白
    if t < 0.97:
        img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
        layer = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        alpha = int(238 * (1 - max(0.0, (t - 0.55) / 0.45)))
        for cx, cy, rx, ry, top, bot in cuts:
            sxs = np.arange(cx - rx * 0.86, cx + rx * 0.86, 0.4)
            xn = np.clip((sxs - cx) / rx, -1, 1)
            yy2 = top + (bot - top) * t - ry * 0.18 * (1 - xn ** 2) + 3.0
            yy2 = yy2 - ry * 0.10 * np.abs(xn) ** 2.4        # 两端上翘
            wide = 3.0 + 1.6 * min(1.0, t * 1.4)
            d.line(list(zip(sxs.tolist(), yy2.tolist())),
                   fill=INK + (alpha,), width=int(round(wide)), joint='curve')
        layer = layer.filter(ImageFilter.GaussianBlur(0.45))
        out_img = Image.alpha_composite(img, layer)
        arr = np.array(out_img)
        arr[..., 3] = a[..., 3].astype(np.uint8)
        return Image.fromarray(arr)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


if __name__ == '__main__':
    normal = Image.open(os.path.join(ROOT, 'sit_normal.png')).convert('RGBA')
    closed = Image.open(os.path.join(ROOT, 'sit_blink_3.png')).convert('RGBA')
    plan = [('blink_0', 0.22), ('blink_1', 0.52), ('blink_2', 0.90),
            ('blink_3', 1.00), ('blink_4', 0.72), ('blink_5', 0.32)]
    for name, t in plan:
        make_frame(normal, closed, t).save(os.path.join(OUT, 'sit_%s.png' % name))
        print('saved', name, 't=%.2f' % t)
