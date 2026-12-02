# -*- coding: utf-8 -*-
import numpy as np
from PIL import Image, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
R = r'E:\WorkBuddy\2026-11-19-09-50-35'

def ear(fp, scale=3):
    im = Image.open(fp).convert('RGBA')
    w, h = im.size
    box = (int(w * 0.10), int(h * 0.005), int(w * 0.90), int(h * 0.16))
    c = im.crop(box)
    bg = Image.new('RGBA', c.size, (255, 255, 255, 255))
    bg.alpha_composite(c)
    return bg.convert('RGB').resize((c.width * scale // 2, c.height * scale // 2), Image.LANCZOS)

a = ear(A + r'\maid_stand_normal.png')
b = ear(A + r'\maid_stand_happy.png')
W = a.width
out = Image.new('RGB', (W, a.height + b.height + 56), (245, 247, 250))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
d.text((6, 4), 'normal（异常）', fill=(20, 30, 50), font=f)
out.paste(a, (0, 24))
d.text((6, a.height + 32), 'happy（正常参考）', fill=(20, 30, 50), font=f)
out.paste(b, (0, a.height + 52))
p = R + r'\_t_ear_zoom.png'
out.save(p)
print('saved', out.size, p)
