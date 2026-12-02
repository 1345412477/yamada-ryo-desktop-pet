# -*- coding: utf-8 -*-
"""给校服/演出服找一块干净的书口纸色（在扇形书口上扫小窗口挑最亮的）。"""
import numpy as np
from PIL import Image

for path in ('pet_assets/stand_read.png', 'pet_assets/stage_stand_read.png'):
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.int16)
    best = []
    for y in range(505, 545, 3):
        for x in range(250, 400, 6):
            w, h = 26, 8
            blk = a[y:y + h, x:x + w]
            m = blk.reshape(-1, 3).mean(axis=0)
            sat = int(m.max() - m.min())
            lum = int(m.mean())
            if lum > 190 and sat < 30:
                best.append((lum, sat, x, y, w, h, tuple(int(v) for v in m)))
    best.sort(reverse=True)
    print('==', path)
    for t in best[:6]:
        print('  lum %d sat %d  x %d y %d (%dx%d) rgb %s' % (t[0], t[1], t[2], t[3], t[4], t[5], t[6]))
