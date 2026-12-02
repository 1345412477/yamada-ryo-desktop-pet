# -*- coding: utf-8 -*-
"""坐姿眨眼序列 v8：眼皮真正「滑下来」，不再画线

v7 自己在切口上画线，线条又硬又长，糊成灰块。
v8 改成：把闭眼帧在眼睛椭圆内**整体向下平移**，平移量 = 闭合进度 × 眼裂到眼顶的距离。
t=1 时就是干净的闭眼帧（站姿的线），t 小时只露出下半只眼球。
完全不画新线，线的形状、粗细、弧度都是原画。
"""
import os
import numpy as np
from PIL import Image, ImageFilter

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_fix'
os.makedirs(OUT, exist_ok=True)

EYES = [
    dict(cx=365, cy=340, rx=44, ry=42, shift=40),
    dict(cx=231, cy=352, rx=38, ry=36, shift=36),
]
DY = 22
FEATHER = 1.6


def build_closed():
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
    samp_y = yy.copy()
    for e in EYES:
        cx, cy, rx, ry = e['cx'], e['cy'], e['rx'], e['ry']
        xn = np.clip((xx - cx) / rx, -1, 1)
        ell = (xn ** 2 + ((yy - cy) / ry) ** 2) <= 1.0
        # 闭合越多，取源越靠下（dy 越小）
        dy = (1.0 - t) * e['shift']
        m = np.maximum(m, ell.astype(np.float32))
        # 只在椭圆内改取样行
        samp_y = np.where(ell, yy - dy, samp_y)

    m = np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(FEATHER)), dtype=np.float32) / 255.0

    sy = np.clip(samp_y, 0, h - 1).astype(np.int32)
    src_pix = c[sy, xx.clip(0, w - 1)]
    out = a * (1 - m[..., None]) + src_pix * m[..., None]
    out[..., 3] = a[..., 3]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


if __name__ == '__main__':
    base = Image.open(os.path.join(ROOT, 'sit_normal.png')).convert('RGBA')
    closed = build_closed()
    closed.save(os.path.join(OUT, 'sit_blink_closed.png'))

    plan = [('blink_0', 0.999), ('blink_1', 0.55), ('blink_2', 0.85),
            ('blink_3', 1.00), ('blink_4', 0.60), ('blink_5', 0.999)]
    # blink_0 / blink_5 直接给睁眼
    for name, t in plan:
        if name in ('blink_0', 'blink_5'):
            base.save(os.path.join(OUT, 'sit_%s.png' % name))
        else:
            make_frame(base, closed, t).save(os.path.join(OUT, 'sit_%s.png' % name))
        print('saved', name, 't=%.2f' % t)
