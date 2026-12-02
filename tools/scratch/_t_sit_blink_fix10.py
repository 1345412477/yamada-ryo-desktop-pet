# -*- coding: utf-8 -*-
"""坐姿眨眼序列 v10：硬切，不做中间态

结论（v1-v9 全部验证完）：
闭眼帧的眼线是画在上眼睑上的，跟睁眼帧的眼球没有任何中间形态对应关系。
凡是「部分透明」就必然透出眼球轮廓（原版的鬼影就是这么来的），
凡是「部分遮挡」就要自己造一条线（v5-v8 的灰块、白边、眼罩感就是这么来的）。
两张图之间根本不存在一个能自动插出来的中间态。

所以不做中间态：直接 睁 → 闭 → 睁 三档硬切。
真实眨眼本来就只有 100-200ms，6 帧里给 3 帧闭、3 帧睁，
在 200px 的桌宠尺寸上观感就是一次干脆的眨眼，比任何过渡都干净。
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
    keep[285:398, 180:420] = 255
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

    # 0 睁 / 1 闭 / 2 闭 / 3 闭 / 4 睁 / 5 睁
    states = [0, 1, 1, 1, 0, 0]
    for i, s in enumerate(states):
        (closed if s else base).save(os.path.join(OUT, 'sit_blink_%d.png' % i))
        print('saved blink_%d' % i, 'closed' if s else 'open')

