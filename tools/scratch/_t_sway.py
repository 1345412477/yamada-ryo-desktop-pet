# -*- coding: utf-8 -*-
"""把同一帧在不同耳摆幅度下渲染出来，放大耳朵看差异有多大。"""
import sys, os
import numpy as np
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QImage
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import desktop_pet as D

app = QApplication([])
pet = D.Pet()
pet.hide()
pet.set_outfit('maid')
pm, sh = pet.scaled(pet.key(), 'normal')
print('sprite', pm.width(), pm.height())
zones = pet._ear_zones(pm)
print('ear zones', zones)

AMPS = [-2.5, -1.25, 0.0, 1.25, 2.5]
shots = []
for a in AMPS:
    fr = pet.sway_frame(pm, sh, a)
    img = fr.toImage().convertToFormat(QImage.Format_ARGB32)
    w, h, bpl = img.width(), img.height(), img.bytesPerLine()
    b = img.bits()
    b.setsize(img.byteCount())
    arr = np.frombuffer(b, np.uint8).reshape(h, bpl // 4, 4)[:, :w].copy()
    shots.append((a, arr))

pad = D.SWAY_PAD
# 耳朵区域（相对 sprite）
ey0, ey1 = int(0.00 * pm.height()) + pad, int(0.24 * pm.height()) + pad
ex0, ex1 = int(0.10 * pm.width()) + pad, int(0.90 * pm.width()) + pad

base = shots[[a for a, _ in shots].index(0.0)][1]
print('%-8s %-10s %-10s' % ('amp', 'diff px', 'max diff'))
for a, arr in shots:
    if a == 0.0:
        continue
    d = np.abs(arr[..., :3].astype(np.int16) - base[..., :3].astype(np.int16)).max(axis=2)
    changed = int((d > 8).sum())
    print('%-8s %-10d %-10d' % (a, changed, int(d.max())))

CW = 300
cells = []
for a, arr in shots:
    crop = Image.fromarray(arr[ey0:ey1, ex0:ex1][..., [2, 1, 0, 3]], 'RGBA')
    bg = Image.new('RGBA', crop.size, (246, 240, 230, 255))
    bg.alpha_composite(crop)
    sc = CW / float(crop.width)
    cells.append((a, bg.convert('RGB').resize(
        (CW, int(crop.height * sc)), Image.LANCZOS)))

H = max(c.height for _, c in cells) + 34
out = Image.new('RGB', (CW * len(cells), H), (250, 251, 253))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
for i, (a, c) in enumerate(cells):
    out.paste(c, (i * CW, 30))
    d.text((i * CW + 6, 6), 'amp %+.2f' % a, fill=(30, 40, 60), font=f)
out.save(os.path.join(HERE, '_t_sway_ears.png'))
print('saved', out.size)
os._exit(0)
