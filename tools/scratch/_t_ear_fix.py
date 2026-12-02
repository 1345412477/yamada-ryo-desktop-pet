# -*- coding: utf-8 -*-
"""normal 帧的猫耳丢了黑描边（只剩细灰线+一圈虚点），用同姿势的干净帧补回来。"""
import os, shutil
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
R = r'E:\WorkBuddy\2026-11-19-09-50-35'
SRC = os.path.join(A, 'maid_stand_normal.png')
REF = os.path.join(A, 'maid_stand_blink_0.png')
ORIG = os.path.join(A, '_orig', 'maid_stand_normal_nooutline.png')

im = Image.open(SRC).convert('RGBA')
rf = Image.open(REF).convert('RGBA')
print('size', im.size, rf.size)
w, h = im.size

BAND = int(h * 0.235)          # 只动头顶这条带子，脸完全不碰
a = np.asarray(im, dtype=np.int16)
b = np.asarray(rf, dtype=np.int16)
diff = np.abs(a[:BAND, :, :3] - b[:BAND, :, :3]).max(axis=2)
ad = np.abs(a[:BAND, :, 3] - b[:BAND, :, 3])
diff = np.maximum(diff, ad)
mask = (diff > 12).astype(np.uint8) * 255
print('diff pixels', int((diff > 12).sum()), 'of', BAND * w)

# 差异可视化
vis = Image.fromarray((np.stack([mask] * 3, axis=2)).astype(np.uint8))
vis.save(R + r'\_t_ear_mask.png')

m = Image.fromarray(mask, 'L').filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(4.0))
marr = np.asarray(m, dtype=np.float32)[..., None] / 255.0
full = np.zeros((h, w, 1), dtype=np.float32)
full[:BAND] = marr

out = np.concatenate([a[..., :3].astype(np.float32), a[..., 3:4].astype(np.float32)], axis=2)
ref = np.concatenate([b[..., :3].astype(np.float32), b[..., 3:4].astype(np.float32)], axis=2)
res = out * (1.0 - full) + ref * full
res = np.clip(res, 0, 255).astype(np.uint8)
new = Image.fromarray(res, 'RGBA')

os.makedirs(os.path.dirname(ORIG), exist_ok=True)
if not os.path.exists(ORIG):
    shutil.copy2(SRC, ORIG)
    print('backup ->', ORIG)
PREVIEW = R + r'\_t_ear_fixed_full.png'
new.save(PREVIEW)
print('preview ->', PREVIEW)

# 前后对比（耳朵区放大）
def crop_rgb(img):
    box = (int(w * 0.10), int(h * 0.005), int(w * 0.90), int(h * 0.17))
    c = img.crop(box)
    bg = Image.new('RGBA', c.size, (255, 255, 255, 255))
    bg.alpha_composite(c)
    return bg.convert('RGB').resize((c.width * 3 // 2, c.height * 3 // 2), Image.LANCZOS)

old = crop_rgb(Image.open(ORIG))
nw = crop_rgb(new)
W2 = old.width
H2 = old.height
canvas = Image.new('RGB', (W2, H2 * 2 + 60), (245, 247, 250))
d = ImageDraw.Draw(canvas)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
d.text((6, 4), '修前：耳朵没有黑描边，外缘一圈虚点', fill=(30, 40, 60), font=f)
canvas.paste(old, (0, 26))
d.text((6, H2 + 34), '修后：描边补齐', fill=(30, 40, 60), font=f)
canvas.paste(nw, (0, H2 + 56))
canvas.save(R + r'\_t_ear_fix.png')
print('cmp', canvas.size)
