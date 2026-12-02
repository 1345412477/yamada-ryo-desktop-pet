# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw, ImageFont

R = r'E:\WorkBuddy\2026-11-19-09-50-35'
a = Image.open(R + r'\_t_emptybox_before.png').convert('RGB')
b = Image.open(R + r'\_t_emptybox.png').convert('RGB')
pad, gap = 22, 14
W = a.width + pad * 2
H = a.height + b.height + pad * 2 + gap + 30 * 2
out = Image.new('RGB', (W, H), (232, 238, 246))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
y = pad
d.text((pad, y), '改前：一圈虚线', fill=(40, 52, 72), font=f)
y += 26
out.paste(a, (pad, y))
y += a.height + gap
d.text((pad, y), '改后：只留极淡底色，与其它面板一致', fill=(40, 52, 72), font=f)
y += 26
out.paste(b, (pad, y))
out.save(R + r'\_t_empty_cmp.png')
print('ok', out.size)
