# -*- coding: utf-8 -*-
"""修女仆装 normal 的裙摆：以一致的 blink_2 为基准，只替换裙摆以下有差异的像素。

只出结果图，不覆盖原图（确认后再替换）。
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35'

src = Image.open(os.path.join(A, 'maid_stand_normal.png')).convert('RGBA')
ref = Image.open(os.path.join(A, 'maid_stand_blink_2.png')).convert('RGBA')
if src.size != (640, 960):
    src = src.resize((640, 960), Image.LANCZOS)
if ref.size != (640, 960):
    ref = ref.resize((640, 960), Image.LANCZOS)

s = np.asarray(src).astype(np.float32)
r = np.asarray(ref).astype(np.float32)
h, w = s.shape[:2]

lw = np.array([0.299, 0.587, 0.114], np.float32)
ls = s[..., :3] @ lw
lr = r[..., :3] @ lw

diff = np.abs(ls - lr)
# 只在"两帧都有实体"的地方比较，且只看腰以下，避开眼睛和脸
both = (s[..., 3] > 100) & (r[..., 3] > 100)
band = np.zeros_like(both)
band[int(h * 0.52):int(h * 0.98), :] = True
core = (diff > 16) & both & band

# 膨胀 + 羽化，避免硬接缝
grown = ndimage.binary_dilation(core, np.ones((9, 9), bool))
feather = ndimage.gaussian_filter(grown.astype(np.float32), 4.0)
mask = np.clip(feather * 1.35, 0.0, 1.0)[..., None]

out = s * (1.0 - mask) + r * mask
out[..., 3] = np.where(mask[..., 0] > 0.02,
                       np.maximum(s[..., 3], r[..., 3] * mask[..., 0]),
                       s[..., 3])
res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')
res.save(os.path.join(OUT, '_normal_fixed.png'))


def white_ratio(im):
    a = np.asarray(im).astype(np.float32)
    yy0, yy1 = int(h * 0.60), int(h * 0.94)
    xx0, xx1 = int(w * 0.18), int(w * 0.82)
    sub = a[yy0:yy1, xx0:xx1]
    m = sub[..., 3] > 200
    lum = sub[..., :3][m] @ lw
    return float((lum > 195).mean() * 100), float(lum.mean())


for nm, im in (('现版 normal', src), ('修正后', res), ('blink_2', ref)):
    wr, ml = white_ratio(im)
    print('%-12s white %5.1f  lum %6.1f' % (nm, wr, ml))

print('mask px %.0f (%.2f%%)' % (mask[..., 0].sum(), mask[..., 0].mean() * 100))

# 三联对比图
cells = []
for name, im in (('现版 normal', src), ('修正后', res), ('blink_2 基准', ref)):
    c = im.crop((int(w * 0.10), int(h * 0.52), int(w * 0.92), int(h * 0.98)))
    bg = Image.new('RGBA', c.size, (244, 236, 222, 255))
    bg.alpha_composite(c)
    cells.append((name, bg.convert('RGB').resize((340, 340), Image.LANCZOS)))

vis = np.zeros((h, w, 3), np.uint8)
vis[..., 0] = np.clip(ls, 0, 255)
vis[..., 1] = np.clip(ls, 0, 255)
vis[..., 2] = np.clip(ls, 0, 255)
over = core.astype(np.float32)
vis[..., 0] = np.clip(vis[..., 0] + over * 160, 0, 255)
vis[..., 1] = np.clip(vis[..., 1] * (1 - over * 0.7), 0, 255)
vis[..., 2] = np.clip(vis[..., 2] * (1 - over * 0.7), 0, 255)
dv = Image.fromarray(vis).crop((int(w * 0.10), int(h * 0.45), int(w * 0.92), int(h * 0.98)))
dv = dv.resize((340, 340), Image.LANCZOS)
cells.append(('差异区（红）', dv))

out_im = Image.new('RGB', (340 * len(cells), 366), (246, 248, 251))
d = ImageDraw.Draw(out_im)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
for i, (n, c) in enumerate(cells):
    out_im.paste(c, (i * 340, 26))
    d.text((i * 340 + 8, 5), n, fill=(30, 40, 60), font=f)
out_im.save(os.path.join(OUT, '_t_normal_fix_check.png'))
print('saved _normal_fixed.png / _t_normal_fix_check.png')
