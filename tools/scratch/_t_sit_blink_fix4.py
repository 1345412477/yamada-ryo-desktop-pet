# -*- coding: utf-8 -*-
"""坐姿闭眼帧重做 v4（最终思路）

发现：blink_1..5 和 blink_3 的差异**只集中在眼睛那 235×96 的框里**，
构图、光影、头发完全一致。也就是说这批帧本来就是同一张图的变体，
只是眼睛画坏了。

那就别再自己画了：直接拿 blink_3 的干净眼睛，按闭合程度从上往下盖。
肤色、睫毛线、阴影全是原画，不会有色差，也不会跳帧。
"""
import os
import numpy as np
from PIL import Image

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_fix'
os.makedirs(OUT, exist_ok=True)

# 眼睛所在的框（由 diff 量出来）
X0, Y0, X1, Y1 = 176, 288, 423, 392
FEATHER = 3.0


def blend(a, b, m):
    """a 底图，b 覆盖，m 是 (h,w,1) 0~1"""
    return a * (1 - m) + b * m


def make_frame(base_rgba, closed_rgba, t):
    a = np.array(base_rgba).astype(np.float32)
    c = np.array(closed_rgba).astype(np.float32)
    if t <= 0.01:
        return base_rgba.copy()

    h = Y1 - Y0
    cut = Y0 + h * t                  # 眼皮下沿
    yy = np.arange(a.shape[0], dtype=np.float32)[:, None, None]
    m = np.zeros((a.shape[0], a.shape[1], 1), dtype=np.float32)
    m[Y0:Y1, X0:X1, 0] = np.clip(
        (cut - np.arange(Y0, Y1, dtype=np.float32)) / FEATHER, 0, 1)[:, None]

    out = blend(a, c, m)
    out[..., 3] = a[..., 3]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


if __name__ == '__main__':
    normal = Image.open(os.path.join(ROOT, 'sit_normal.png')).convert('RGBA')
    closed = Image.open(os.path.join(ROOT, 'sit_blink_3.png')).convert('RGBA')

    plan = [('blink_0', 0.16), ('blink_1', 0.42), ('blink_2', 0.74),
            ('blink_3', 1.00), ('blink_4', 0.66), ('blink_5', 0.30)]
    for name, t in plan:
        im = make_frame(normal, closed, t)
        im.save(os.path.join(OUT, 'sit_%s.png' % name))
        print('saved', name, 't=%.2f' % t)
