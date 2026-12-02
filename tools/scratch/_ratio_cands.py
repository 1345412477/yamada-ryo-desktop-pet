# -*- coding: utf-8 -*-
"""下载侧/背候选，量头身比，与正面并排。"""
import os
import io
import urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
NAT = (640, 960)
CAND = [
    ('侧A', 'https://aka.doubaocdn.com/s/r0MXttLghG'),
    ('侧B', 'https://aka.doubaocdn.com/s/nPZmBhVavy'),
    ('背A', 'https://aka.doubaocdn.com/s/Bu81VilFAE'),
    ('背B', 'https://aka.doubaocdn.com/s/2YuDusBdoB'),
]


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return Image.open(io.BytesIO(r.read())).convert('RGBA')


def profile(arr):
    m = arr[:, :, 3] > 128
    ys = np.where(m.any(axis=1))[0]
    t, b = ys[0], ys[-1]
    H = b - t + 1
    widths = np.array([(np.where(m[y])[0][-1] - np.where(m[y])[0][0] + 1) if m[y].any() else 0
                       for y in range(t, b + 1)])
    lo, hi = int(H * 0.40), int(H * 0.58)
    neck = lo + int(np.argmin(widths[lo:hi]))
    return dict(t=t, b=b, H=H, neck=neck + t, head_ratio=(neck) / float(H))


rows = []
ref = np.asarray(Image.open(os.path.join(HERE, 'pet_assets', 'maid_stand_normal.png'))
                 .convert('RGBA').resize(NAT, Image.LANCZOS))


def cut_white(im):
    """从四角 flood fill 白底，得到人物 RGBA。"""
    import cv2
    a = np.asarray(im.convert('RGB')).copy()
    h, w = a.shape[:2]
    mask = np.zeros((h + 2, w + 2), np.uint8)
    for seed in [(0, 0), (w - 3, 0), (0, h - 3), (w - 3, h - 3)]:
        cv2.floodFill(a, mask, seed, (255, 0, 255), (22, 22, 22), (22, 22, 22),
                      cv2.FLOODFILL_FIXED_RANGE)
    filled = mask[1:-1, 1:-1] > 0
    rgba = np.dstack([np.asarray(im.convert('RGB')), np.where(filled, 0, 255).astype(np.uint8)])
    return rgba


rows.append(('正面(旧)', ref))
for label, url in CAND:
    try:
        im = fetch(url).resize(NAT, Image.LANCZOS)
        rows.append((label, cut_white(im)))
    except Exception as e:
        print(label, 'FAIL', e)

for label, a in rows:
    p = profile(a)
    print('%s  H=%d  top=%d bot=%d neck=%d  头高比 %.3f' %
          (label, p['H'], p['t'], p['b'], p['neck'], (p['neck'] - p['t']) / float(p['H'])))

W, Hh = 640 * len(rows) + 30, 1010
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
    d.text((ox + 8, BASE - 966), '%s 头高比 %.2f' % (label, (p['neck'] - p['t']) / float(p['H'])),
           fill=(30, 40, 60), font=f)
out = os.path.join(HERE, '_ratio_cands.png')
sh.save(out)
print(out, sh.size, os.path.getsize(out))
