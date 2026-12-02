# -*- coding: utf-8 -*-
"""取书页纸色，并重新烘焙更克制的女仆拨弦帧（只动指尖，不糊边）。"""
import numpy as np
from PIL import Image

def paper_rgb(path, box):
    im = Image.open(path).convert('RGB')
    a = np.asarray(im.crop(box)).reshape(-1, 3)
    return tuple(int(v) for v in a.mean(axis=0))

print('stand band', paper_rgb('pet_assets/stand_read.png', (225, 512, 370, 538)))
print('maid  band', paper_rgb('pet_assets/maid_stand_read.png', (200, 552, 430, 620)))

# ---- 女仆拨弦帧（第二版）----
SRC = 'pet_assets/maid_stand_guitar_0.png'
DST = 'pet_assets/maid_stand_guitar_1.png'
im = Image.open(SRC).convert('RGBA')
arr = np.asarray(im).astype(np.float32)
H, W = arr.shape[:2]

TIP = (334.0, 782.0)      # 指尖（落在第 3、4 根弦上）
SX, SY = 17.0, 15.0       # 影响范围（只包住指节，不碰下方拾音器）
DROP = 6.5

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
field = DROP * np.exp(-(((xx - TIP[0]) / SX) ** 2 + ((yy - TIP[1]) / SY) ** 2) / 2.0)
field[field < 0.06] = 0.0

x0, x1, y0, y1 = 296, 372, 742, 812
sub = arr[y0:y1, x0:x1]
fs = field[y0:y1, x0:x1]
rows = np.arange(y0, y1)[:, None]
ys = rows + fs
base = np.floor(ys).astype(np.int32)
frac = (ys - base)[..., None]
b0 = np.clip(base, 0, H - 1)
b1 = np.clip(base + 1, 0, H - 1)
cols = np.arange(x0, x1)[None, :]
src0 = arr[b0, cols]
src1 = arr[b1, cols]
warped = src0 * (1.0 - frac) + src1 * frac

m = np.clip(fs / (DROP * 0.55), 0.0, 1.0)[..., None]
out = arr.copy()
out[y0:y1, x0:x1] = sub * (1.0 - m) + warped * m
res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')
res.save(DST)

d = np.abs(np.asarray(res, dtype=np.int16) - np.asarray(im, dtype=np.int16)).sum(axis=2)
ys_, xs_ = np.nonzero(d > 16)
print('changed px', len(xs_), 'bbox', (int(xs_.min()), int(xs_.max()), int(ys_.min()), int(ys_.max())))

crop = (270, 730, 400, 830)
frames = []
for w in (0.0, 0.35, 0.7, 1.0):
    p = Image.blend(im, res, w).crop(crop)
    frames.append(p.resize((p.width * 5, p.height * 5), Image.NEAREST, ))
sheet = Image.new('RGB', (sum(f.width for f in frames), frames[0].height), 'white')
x = 0
for f in frames:
    sheet.paste(f, (x, 0))
    x += f.width
sheet.save('_pluck_check.png')
print('preview', sheet.size)
