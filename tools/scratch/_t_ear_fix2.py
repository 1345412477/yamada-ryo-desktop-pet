# -*- coding: utf-8 -*-
"""normal 帧缺黑描边（耳朵最明显），以同姿势的 blink_0 为基准把头顶带补回来。"""
import os, shutil
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
R = r'E:\WorkBuddy\2026-11-19-09-50-35'
SRC = os.path.join(A, 'maid_stand_normal.png')
ORIG = os.path.join(A, '_orig', 'maid_stand_normal_nooutline.png')
REF = os.path.join(A, 'maid_stand_blink_0.png')

im = Image.open(SRC).convert('RGBA')
rf = Image.open(REF).convert('RGBA')
w, h = im.size
BAND = int(h * 0.30)

a = np.asarray(im, dtype=np.int16)
b = np.asarray(rf, dtype=np.int16)
diff = np.abs(a[:BAND, :, :3] - b[:BAND, :, :3]).max(axis=2)
diff = np.maximum(diff, np.abs(a[:BAND, :, 3] - b[:BAND, :, 3]))
mask = (diff > 10).astype(np.uint8) * 255
print('diff px', int((diff > 10).sum()))

m = Image.fromarray(mask, 'L').filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(3.0))
marr = (np.asarray(m, dtype=np.float32) / 255.0)[..., None]
full = np.zeros((h, w, 1), dtype=np.float32)
full[:BAND] = marr

out = np.concatenate([a[..., :3].astype(np.float32), a[..., 3:4].astype(np.float32)], axis=2)
ref = np.concatenate([b[..., :3].astype(np.float32), b[..., 3:4].astype(np.float32)], axis=2)
res = np.clip(out * (1.0 - full) + ref * full, 0, 255).astype(np.uint8)
new = Image.fromarray(res, 'RGBA')

os.makedirs(os.path.dirname(ORIG), exist_ok=True)
if not os.path.exists(ORIG):
    shutil.copy2(SRC, ORIG)
new.save(R + r'\_t_ear_fixed_full.png')

# 边界残留检查
for y in range(BAND - 8, min(h, BAND + 8)):
    print(y, int(np.abs(res[y, :, :3].astype(int) - b[y, :, :3]).max()))

def head(img):
    c = img.crop((0, 0, w, int(h * 0.42)))
    bg = Image.new('RGBA', c.size, (255, 255, 255, 255))
    bg.alpha_composite(c)
    return bg.convert('RGB').resize((c.width // 2, c.height // 2), Image.LANCZOS)

cells = [('修前（耳朵没描边）', head(Image.open(ORIG))), ('修后', head(new)), ('参考 blink_0', head(rf))]
W, H = cells[0][1].size
out2 = Image.new('RGB', (W, (H + 28) * 3), (245, 247, 250))
d = ImageDraw.Draw(out2)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
y = 0
for tag, c in cells:
    d.text((6, y + 4), tag, fill=(30, 40, 60), font=f)
    out2.paste(c, (0, y + 24))
    y += H + 28
out2.save(R + r'\_t_ear_fix_full.png')
print('saved', out2.size)
