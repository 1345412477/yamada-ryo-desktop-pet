# -*- coding: utf-8 -*-
"""第二轮候选：抠白底、量头身比、与正面并排。"""
import os
import io
import urllib.request
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
NAT = (640, 960)
CAND = [
    ('侧1', 'https://aka.doubaocdn.com/s/IMR7JL1dtd'),
    ('侧2', 'https://aka.doubaocdn.com/s/2bayxoMaol'),
    ('侧3', 'https://aka.doubaocdn.com/s/e7w8IOpJHN'),
    ('背1', 'https://aka.doubaocdn.com/s/OgjOS4OxmZ'),
    ('背2', 'https://aka.doubaocdn.com/s/vfnygvu1Do'),
    ('背3', 'https://aka.doubaocdn.com/s/73tiZfh5Hd'),
]


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return Image.open(io.BytesIO(r.read())).convert('RGB')


def cut_white(im):
    a = np.asarray(im.convert('RGB')).copy()
    h, w = a.shape[:2]
    mask = np.zeros((h + 2, w + 2), np.uint8)
    for seed in [(0, 0), (w - 3, 0), (0, h - 3), (w - 3, h - 3)]:
        cv2.floodFill(a, mask, seed, (255, 0, 255), (22, 22, 22), (22, 22, 22),
                      cv2.FLOODFILL_FIXED_RANGE)
    filled = mask[1:-1, 1:-1] > 0
    alpha = np.where(filled, 0, 255).astype(np.uint8)
    # 边缘收一下，去掉白晕
    k = np.ones((3, 3), np.uint8)
    alpha = cv2.erode(alpha, k, iterations=1)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0.6)
    return np.dstack([np.asarray(im.convert('RGB')), alpha])


def profile(arr):
    m = arr[:, :, 3] > 128
    ys = np.where(m.any(axis=1))[0]
    t, b = ys[0], ys[-1]
    H = b - t + 1
    widths = np.array([(np.where(m[y])[0][-1] - np.where(m[y])[0][0] + 1) if m[y].any() else 0
                       for y in range(t, b + 1)])
    lo, hi = int(H * 0.40), int(H * 0.58)
    neck = lo + int(np.argmin(widths[lo:hi]))
    return dict(t=t, b=b, H=H, neck=neck + t)


rows = []
ref = np.asarray(Image.open(os.path.join(HERE, 'pet_assets', 'maid_stand_normal.png'))
                 .convert('RGBA').resize(NAT, Image.LANCZOS))
rows.append(('正面', ref))
for label, url in CAND:
    try:
        rows.append((label, cut_white(fetch(url).resize(NAT, Image.LANCZOS))))
    except Exception as e:
        print(label, 'FAIL', e)

for label, a in rows:
    p = profile(a)
    print('%s  H=%d top=%d bot=%d neck=%d 头高比 %.3f' %
          (label, p['H'], p['t'], p['b'], p['neck'], (p['neck'] - p['t']) / float(p['H'])))

W, Hh = 660 * len(rows) + 10, 1010
sh = Image.new('RGB', (W, Hh), (246, 248, 251))
d = ImageDraw.Draw(sh)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
BASE = 980
for i, (label, a) in enumerate(rows):
    ox = i * 660 + 20
    im = Image.fromarray(a, 'RGBA')
    sh.paste(im, (ox, BASE - 960), im)
    p = profile(a)
    d.line([ox - 8, BASE - 960 + p['t'], ox + 640, BASE - 960 + p['t']], fill=(220, 60, 60), width=2)
    d.line([ox - 8, BASE, ox + 640, BASE], fill=(60, 120, 220), width=2)
    d.line([ox - 8, BASE - 960 + p['neck'], ox + 640, BASE - 960 + p['neck']], fill=(110, 200, 120), width=2)
    d.text((ox + 8, BASE - 966), '%s %.2f 高%d' % (label, (p['neck'] - p['t']) / float(p['H']), p['H']),
           fill=(30, 40, 60), font=f)
out = os.path.join(HERE, '_ratio_cands2.png')
sh.save(out)
print(out, sh.size, os.path.getsize(out))
