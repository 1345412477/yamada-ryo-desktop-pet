# -*- coding: utf-8 -*-
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = r'E:\WorkBuddy\2026-11-19-09-50-35'
A = os.path.join(R, 'pet_assets')

old = Image.open(os.path.join(A, '_orig', 'maid_stand_normal_nooutline.png')).convert('RGBA')
new = Image.open(R + r'\_t_ear_fixed_full.png').convert('RGBA')
ref = Image.open(os.path.join(A, 'maid_stand_blink_0.png')).convert('RGBA')
w, h = new.size
BAND = int(h * 0.235)

# BAND 附近是否还有差异（接缝检查）
a = np.asarray(new, dtype=np.int16)
b = np.asarray(ref, dtype=np.int16)
for y in range(BAND - 12, BAND + 12):
    d = np.abs(a[y, :, :3] - b[y, :, :3]).max()
    print(y, d)

def head(img):
    box = (0, int(h * 0.0), w, int(h * 0.40))
    c = img.crop(box)
    bg = Image.new('RGBA', c.size, (255, 255, 255, 255))
    bg.alpha_composite(c)
    return bg.convert('RGB').resize((c.width // 2, c.height // 2), Image.LANCZOS)

cells = [('修前', head(old)), ('修后', head(new)), ('参考 blink_0', head(ref))]
W = cells[0][1].width
H = cells[0][1].height
out = Image.new('RGB', (W, (H + 28) * 3), (245, 247, 250))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
y = 0
for tag, c in cells:
    d.text((6, y + 4), tag, fill=(30, 40, 60), font=f)
    out.paste(c, (0, y + 24))
    y += H + 28
out.save(R + r'\_t_ear_fix_full.png')
print('saved', out.size)
