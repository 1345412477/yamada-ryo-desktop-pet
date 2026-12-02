# -*- coding: utf-8 -*-
"""坐姿闭眼帧重做 v5

v4 用矩形横切，眨眼像戴了个眼罩。v5 改成：
每只眼睛一个椭圆遮罩，眼皮下沿走一条两端上翘的弧线，
贴的仍然是 blink_3 的原画皮肤和睫毛线，只是把「眼罩」改成「眼皮」。
"""
import os
import numpy as np
from PIL import Image, ImageFilter

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_fix'
os.makedirs(OUT, exist_ok=True)

EYES = [
    dict(cx=365, cy=340, rx=46, ry=44),
    dict(cx=231, cy=352, rx=40, ry=38),
]
FEATHER = 0.8


def make_frame(base_rgba, closed_rgba, t):
    a = np.array(base_rgba).astype(np.float32)
    c = np.array(closed_rgba).astype(np.float32)
    if t <= 0.01:
        return base_rgba.copy()
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]

    m = np.zeros((h, w), dtype=np.float32)
    for e in EYES:
        cx, cy, rx, ry = e['cx'], e['cy'], e['rx'], e['ry']
        xn = np.clip((xx - cx) / rx, -1, 1)
        ell = (xn ** 2 + ((yy - cy) / ry) ** 2) <= 1.0
        top = cy - ry * 0.95
        bot = cy + ry * 0.95
        # 眼皮下沿：两端上翘，中间低
        cut = top + (bot - top) * t - ry * 0.22 * (1 - xn ** 2)
        part = ell & (yy < cut)
        m = np.maximum(m, part.astype(np.float32))

    m = np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(FEATHER)), dtype=np.float32) / 255.0
    out = a * (1 - m[..., None]) + c * m[..., None]
    out[..., 3] = a[..., 3]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


if __name__ == '__main__':
    normal = Image.open(os.path.join(ROOT, 'sit_normal.png')).convert('RGBA')
    closed = Image.open(os.path.join(ROOT, 'sit_blink_3.png')).convert('RGBA')
    plan = [('blink_0', 0.20), ('blink_1', 0.55), ('blink_2', 0.85),
            ('blink_3', 1.00), ('blink_4', 0.70), ('blink_5', 0.30)]
    for name, t in plan:
        make_frame(normal, closed, t).save(os.path.join(OUT, 'sit_%s.png' % name))
        print('saved', name, 't=%.2f' % t)
