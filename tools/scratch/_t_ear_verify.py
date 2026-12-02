# -*- coding: utf-8 -*-
"""修复后复核：normal 与其它站姿帧的耳朵区是否已经一致。"""
import os, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
R = r'E:\WorkBuddy\2026-11-19-09-50-35'
SKIP = ('peek', 'pupil', 'walk', 'side', 'back', 'grab', 'guitar', 'drink', 'music', 'blink.png')

files = [f for f in sorted(glob.glob(os.path.join(A, 'maid_stand_*.png')))
         if not any(s in os.path.basename(f) for s in SKIP)]
arrs, names = [], []
for fp in files:
    im = Image.open(fp).convert('RGBA')
    w, h = im.size
    c = im.crop((int(w * 0.10), int(h * 0.005), int(w * 0.90), int(h * 0.235)))
    c = c.resize((400, int(c.height * 400 / c.width)), Image.LANCZOS)
    bg = Image.new('RGBA', c.size, (246, 240, 230, 255))
    bg.alpha_composite(c)
    arrs.append(np.asarray(bg.convert('RGB'), dtype=np.float32))
    names.append(os.path.basename(fp).replace('maid_stand_', '').replace('.png', ''))

H = min(a.shape[0] for a in arrs)
arrs = [a[:H] for a in arrs]
med = np.median(np.stack(arrs), axis=0)
scores = sorted(((float(np.abs(a - med).mean()), n) for a, n in zip(arrs, names)), reverse=True)
print('top outliers:', [(n, round(s, 2)) for s, n in scores[:6]])
print('normal rank:', [i for i, (s, n) in enumerate(scores) if n == 'normal'])

# 并排：normal / blink_0 / happy
pick = ['normal', 'blink_0', 'happy']
CW = 400
out = Image.new('RGB', (CW * 3, H + 30), (250, 251, 253))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
for k, n in enumerate(pick):
    out.paste(Image.fromarray(arrs[names.index(n)].astype(np.uint8)), (k * CW, 26))
    d.text((k * CW + 6, 5), n, fill=(30, 40, 60), font=f)
out.save(R + r'\_t_ear_after.png')
print('saved')
