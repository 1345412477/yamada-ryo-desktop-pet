# -*- coding: utf-8 -*-
"""动作测试片：歪头 / 探头 / 被风吹 / 蹦一下，看位移场还能撑多少戏。"""
import os
import math
import random

from PIL import Image

import pet_p2 as P

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 24
SCALE = 0.55


def ease(t):
    return 0.5 - 0.5 * math.cos(max(0.0, min(1.0, t)) * math.pi)


# (帧数, 起始参数, 结束参数)
SEGS = [
    (22, {}, {}),                                   # 待机
    (13, {}, {'tilt': 0.105}),                      # 歪头（左）
    (11, {'tilt': 0.105}, {}),
    (13, {}, {'tilt': -0.105}),                     # 歪头（右）
    (11, {'tilt': -0.105}, {}),
    (12, {}, {'headshift': -22}),                   # 探头（左）
    (11, {'headshift': -22}, {}),
    (12, {}, {'headshift': 22}),                    # 探头（右）
    (11, {'headshift': 22}, {}),
    (15, {}, {'wind': 24}),                         # 风从左边来
    (15, {'wind': 24}, {'wind': -22}),              # 风翻向右边
    (12, {'wind': -22}, {}),
    (14, {}, {'jump': -34}),                        # 起跳
    (12, {'jump': -34}, {'jump': 0}),               # 落地
    (16, {}, {}),                                   # 收尾
]

PARAMS = ('tilt', 'headshift', 'wind', 'jump')


def export(path, fps=FPS, scale=SCALE):
    st = P.Stage()
    st.outfit = 'maid'
    st.next_blink = 1.2
    frames = []
    dt = 1.0 / fps

    for n, a, b in SEGS:
        a0 = {k: a.get(k, 0.0) for k in PARAMS}
        b0 = {k: b.get(k, 0.0) for k in PARAMS}
        for i in range(n):
            e = ease((i + 1) / float(n))
            for k in PARAMS:
                setattr(st, k, a0[k] + (b0[k] - a0[k]) * e)
            st.step(dt)
            im = P.render_pil(st, scale)
            bg = Image.new('RGBA', im.size, (238, 243, 249, 255))
            bg.alpha_composite(im)
            frames.append(bg.convert('RGB'))

    pal = frames[0].quantize(colors=180, method=Image.MEDIANCUT)
    qs = [f.quantize(palette=pal, dither=Image.FLOYDSTEINBERG) for f in frames]
    qs[0].save(path, save_all=True, append_images=qs[1:], duration=int(1000 / fps),
               loop=0, optimize=True, disposal=2)
    return path, len(frames)


if __name__ == '__main__':
    p, n = export(os.path.join(HERE, '_p2_actions.gif'))
    print(p, n, os.path.getsize(p))

