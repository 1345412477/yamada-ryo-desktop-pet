# -*- coding: utf-8 -*-
"""把新侧视闭眼图对齐到 maid_stand_side.png，差分定出眼睛框，存成贴片。"""
import os
import io
import urllib.request
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, 'pet_assets')
NAT = (640, 960)
CLOSED_URL = 'https://aka.doubaocdn.com/s/IOn6RDajQw'


def fetch(url):
    r = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return Image.open(io.BytesIO(urllib.request.urlopen(r, timeout=60).read())).convert('RGB')


def cut_white(im):
    a = np.asarray(im.convert('RGB')).copy()
    h, w = a.shape[:2]
    mk = np.zeros((h + 2, w + 2), np.uint8)
    for s in [(0, 0), (w - 3, 0), (0, h - 3), (w - 3, h - 3)]:
        cv2.floodFill(a, mk, s, (255, 0, 255), (20, 20, 20), (20, 20, 20),
                      cv2.FLOODFILL_FIXED_RANGE)
    fg = (mk[1:-1, 1:-1] == 0).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    al = cv2.GaussianBlur((fg * 255).astype(np.uint8), (3, 3), 0.5)
    return np.dstack([np.asarray(im.convert('RGB')), al])


def bb(a):
    m = a[:, :, 3] > 128
    ys = np.where(m.any(axis=1))[0]
    xs = np.where(m.any(axis=0))[0]
    return int(ys[0]), int(ys[-1]), int(xs[0]), int(xs[-1])


base = np.asarray(Image.open(os.path.join(A, 'maid_stand_side.png')).convert('RGBA').resize(NAT, Image.LANCZOS))
bt, bb_, bx0, bx1 = bb(base)

cl = cut_white(fetch(CLOSED_URL).resize(NAT, Image.LANCZOS))
ct, cb, cx0, cx1 = bb(cl)

# 按高度缩放 + 头顶/中心对齐
k = (bb_ - bt) / float(max(1, cb - ct))
im = Image.fromarray(cl, 'RGBA').resize((int(round(NAT[0] * k)), int(round(NAT[1] * k))), Image.LANCZOS)
tmp = np.asarray(im)
ct2, cb2, cx02, cx12 = bb(tmp)
out = Image.new('RGBA', NAT, (0, 0, 0, 0))
out.paste(im, (int(round((bx0 + bx1) / 2.0 - (cx02 + cx12) / 2.0)), int(round(bt - ct2))), im)
fitted = np.asarray(out).copy()
print('base bbox', bt, bb_, bx0, bx1)
print('closed fitted bbox', bb(fitted), 'k=%.3f' % k)

d = np.abs(fitted[:, :, :3].astype(np.int16) - base[:, :, :3].astype(np.int16)).max(axis=2)
mask = (d > 25).astype(np.uint8)
mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
n, lab, stats, cent = cv2.connectedComponentsWithStats(mask, 8)
order = sorted(range(1, n), key=lambda i: -stats[i][4])[:4]
print('差异块:')
for i in order:
    x, y, w, h, area = stats[i]
    print('   area %d  x %d..%d y %d..%d' % (area, x, x + w, y, y + h))

# 取最大块作为眼睛，外扩
x, y, w, h, area = stats[order[0]]
pad_x, pad_y = 34, 30
box = (max(0, x - pad_x), max(0, y - pad_y), min(NAT[0], x + w + pad_x), min(NAT[1], y + h + pad_y))
print('EYE_BOX(640x960) =', box)

Image.fromarray(fitted, 'RGBA').save(os.path.join(A, 'maid_eyes_closed_side.png'))

# 对比图
W, Hh = NAT[0] * 2 + 20, NAT[1]
sh = Image.new('RGB', (W, Hh), (240, 244, 250))
for i, arr in enumerate([base, fitted]):
    im2 = Image.fromarray(arr, 'RGBA')
    bg = Image.new('RGBA', NAT, (240, 244, 250, 255))
    bg.alpha_composite(im2)
    sh.paste(bg.convert('RGB'), (i * (NAT[0] + 20), 0))
hm = np.zeros((NAT[1], NAT[0], 3), np.uint8)
hm[:, :, 0] = np.clip(d * 3, 0, 255)
sh.paste(Image.fromarray(hm), (NAT[0] + 10, 0))
dr = ImageDraw.Draw(sh)
dr.rectangle([box[0], box[1], box[2], box[3]], outline=(255, 0, 0), width=3)
out2 = os.path.join(HERE, '_side_closed_new.png')
sh.resize((sh.width // 2, sh.height // 2), Image.LANCZOS).save(out2)
print(out2, os.path.getsize(out2))
