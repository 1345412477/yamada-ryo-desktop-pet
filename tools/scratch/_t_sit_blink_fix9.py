# -*- coding: utf-8 -*-
"""坐姿眨眼序列 v9：只用闭眼帧做 alpha 缓入缓出，不画任何线

前面 v1-v8 都在「造一个中间态」：画线、切口、平移取样。
但中间态越造越假——灰块、白边、眼罩感、眼球错位。
真正的问题是这个原画的闭眼线本身就长在闭眼帧里，
一旦想把它「抬起一点」就必须重新造形状，而重造一定失真。

v9 放弃中间态的形状，只做透明度过渡：
睁眼帧 → 闭眼帧按 0.55/0.80/0.95/1.00/0.75/0.30 叠合。
闭眼帧的线始终是原画的那一条，粗细弧度都对，
过渡时眼睛是「淡下去」而不是「被一块灰糊住」。
"""
import os
import numpy as np
from PIL import Image, ImageFilter

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_fix'
os.makedirs(OUT, exist_ok=True)
DY = 22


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


if __name__ == '__main__':
    base = Image.open(os.path.join(ROOT, 'sit_normal.png')).convert('RGBA')
    closed = build_closed()
    closed.save(os.path.join(OUT, 'sit_blink_closed.png'))

    plan = [0.55, 0.80, 0.95, 1.00, 0.75, 0.30]
    for i, t in enumerate(plan):
        if t >= 0.999:
            fr = closed.copy()
        else:
            fr = Image.blend(base, closed, t)
        fr.save(os.path.join(OUT, 'sit_blink_%d.png' % i))
        print('saved blink_%d  %.2f' % (i, t))
