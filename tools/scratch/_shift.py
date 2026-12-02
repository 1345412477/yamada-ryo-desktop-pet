# -*- coding: utf-8 -*-
"""判断 guitar_0 / guitar_1 到底是整体位移还是局部形变。"""
import numpy as np
from PIL import Image

a = np.asarray(Image.open('pet_assets/stand_guitar_0.png').convert('RGB'), dtype=np.float32)
b = np.asarray(Image.open('pet_assets/stand_guitar_1.png').convert('RGB'), dtype=np.float32)
al = np.asarray(Image.open('pet_assets/stand_guitar_0.png').convert('RGBA'))[..., 3]

def score(dx, dy):
    bb = np.roll(np.roll(b, dy, axis=0), dx, axis=1)
    m = (al > 40) & (np.roll(np.roll(al, dy, axis=0), dx, axis=1) > 40)
    return float(np.abs(a - bb)[m].mean())

best = min(((score(dx, dy), dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)),
           key=lambda t: t[0])
print('best shift', best)
print('at 0,0', score(0, 0))
