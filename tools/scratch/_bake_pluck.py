# -*- coding: utf-8 -*-
"""给女仆装生成第二张拨弦帧：只把"拨弦手"的指尖那一小块往下压，
其余像素保持完全一致（羽化过渡，不产生接缝）。"""
import numpy as np
from PIL import Image, ImageFilter

SRC = 'pet_assets/maid_stand_guitar_0.png'
DST = 'pet_assets/maid_stand_guitar_1.png'

im = Image.open(SRC).convert('RGBA')
arr = np.asarray(im).astype(np.float32)
H, W = arr.shape[:2]

# 手：手腕约 (285,728)，指尖落在第 3、4 根弦上约 (341,782)
TIP = (341.0, 786.0)
SIGMA = 24.0        # 影响半径（高斯）
DROP = 10.0         # 指尖下压像素

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
d2 = (xx - TIP[0]) ** 2 + (yy - TIP[1]) ** 2
field = DROP * np.exp(-d2 / (2.0 * SIGMA * SIGMA))
field[field < 0.05] = 0.0

# 只在这一块算，避免整图重采样
x0, x1, y0, y1 = 250, 440, 700, 880
pad = 14
sub = arr[y0:y1, x0:x1]
fs = field[y0:y1, x0:x1]

ys = (np.arange(y0, y1)[:, None] + fs).round().astype(np.int32)  # 每列的位移不同
# 双线性：先算出整数部分和小数部分
base = np.floor(ys).astype(np.int32)
frac = (ys - base)[..., None]
b0 = np.clip(base, y0, y1 - 1)
b1 = np.clip(base + 1, y0, y1 - 1)
src0 = arr[b0, np.arange(x0, x1)[None, :]]
src1 = arr[b1, np.arange(x0, x1)[None, :]]
warped = src0 * (1.0 - frac) + src1 * frac

# 羽化：按位移场本身做混合权重（0 位移处完全用原图）
m = np.clip(fs / 0.9, 0.0, 1.0)[..., None]
mix = sub * (1.0 - m) + warped * m
out = arr.copy()
out[y0:y1, x0:x1] = mix
res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')

# 边缘再柔化一下，避免亚像素台阶
a = res.split()[3].filter(ImageFilter.GaussianBlur(0.4))
res.putalpha(a)
res.save(DST)
print('saved', DST, res.size, 'max drop', round(float(field.max()), 1))

# 差异统计
d = np.abs(np.asarray(res, dtype=np.int16) - np.asarray(im, dtype=np.int16)).sum(axis=2)
ys_, xs_ = np.nonzero(d > 20)
print('changed px', len(xs_), 'bbox', (xs_.min(), xs_.max(), ys_.min(), ys_.max()) if len(xs_) else None)

# 预览：手部两帧 + 叠化中间帧
crop = (255, 700, 430, 860)
frames = []
for w in (0.0, 0.25, 0.5, 0.75, 1.0):
    p = Image.blend(im.convert('RGB'), res.convert('RGB'), w).crop(crop)
    frames.append(p.resize((p.width * 3, p.height * 3), Image.LANCZOS))
sheet = Image.new('RGB', (sum(f.width for f in frames), frames[0].height), 'white')
x = 0
for f in frames:
    sheet.paste(f, (x, 0))
    x += f.width
sheet.save('_pluck_check.png')
print('preview _pluck_check.png', sheet.size)
