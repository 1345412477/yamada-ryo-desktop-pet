# -*- coding: utf-8 -*-
"""把用户给的两张图按"头宽"归一化后并排，看耳朵到底差在哪。"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

P1 = r'C:\Users\Lenovo\AppData\Local\DoubaoWork\User Data\ClipboardTemp\e42de1e0-a40d-4feb-9f02-01f1deac840f.png'
P2 = r'C:\Users\Lenovo\AppData\Local\DoubaoWork\User Data\ClipboardTemp\a1936b46-020a-4bef-8143-ae8cd6bca359.png'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\_t_ear_user_cmp.png'


def figure_bbox(im):
    a = np.asarray(im.convert('RGB')).astype(np.int16)
    # 与"接近白"的背景差
    diff = 255 - a.min(axis=2)
    m = diff > 26
    ys, xs = np.where(m)
    return xs.min(), ys.min(), xs.max(), ys.max()


cells = []
for tag, p in (('图1 睁眼', P1), ('图2 闭眼/困', P2)):
    im = Image.open(p).convert('RGB')
    x0, y0, x1, y1 = figure_bbox(im)
    w, h = x1 - x0, y1 - y0
    print('%s  原图 %s  人物框 %s  w=%d h=%d  w/h=%.3f'
          % (tag, im.size, (x0, y0, x1, y1), w, h, w / float(h)))
    head = im.crop((x0, y0, x1, y0 + int(h * 0.34)))
    tw = 420
    head = head.resize((tw, int(head.height * tw / float(head.width))), Image.LANCZOS)
    cells.append((tag, head, w, h))

H = max(c.height for _, c, _, _ in cells) + 40
out = Image.new('RGB', (420 * len(cells), H), (250, 251, 253))
d = ImageDraw.Draw(out)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
for i, (tag, c, w, h) in enumerate(cells):
    out.paste(c, (i * 420, 34))
    d.text((i * 420 + 6, 8), '%s  人物 %dx%d' % (tag, w, h), fill=(30, 40, 60), font=f)
out.save(OUT)
print('saved', out.size)
