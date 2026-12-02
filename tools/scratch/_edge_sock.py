# -*- coding: utf-8 -*-
"""正面补白裙边 / 背面换黑袜：抠底、对齐原图、并排比对。"""
import os
import io
import urllib.request
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, 'pet_assets')
NAT = (640, 960)

JOBS = [
    ('正面裙边1', 'maid_stand_normal', 'https://aka.doubaocdn.com/s/KGWH5IoD2I'),
    ('正面裙边2', 'maid_stand_normal', 'https://aka.doubaocdn.com/s/Es1wGZeuoi'),
    ('背面黑袜1', 'maid_stand_back', 'https://aka.doubaocdn.com/s/bOruLkkcMA'),
    ('背面黑袜2', 'maid_stand_back', 'https://aka.doubaocdn.com/s/DbYc8VNCPF'),
]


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


def align_to(base, arr):
    bt, bb_, bx0, bx1 = bb(base)
    t, b, x0, x1 = bb(arr)
    k = (bb_ - bt) / float(max(1, b - t))
    im = Image.fromarray(arr, 'RGBA').resize(
        (int(round(NAT[0] * k)), int(round(NAT[1] * k))), Image.LANCZOS)
    tmp = np.asarray(im)
    t2, b2, x02, x12 = bb(tmp)
    out = Image.new('RGBA', NAT, (0, 0, 0, 0))
    out.paste(im, (int(round((bx0 + bx1) / 2.0 - (x02 + x12) / 2.0)), int(round(bt - t2))), im)
    return np.asarray(out).copy(), k


cache = {}


def base_of(name):
    if name not in cache:
        cache[name] = np.asarray(Image.open(os.path.join(A, name + '.png'))
                                 .convert('RGBA').resize(NAT, Image.LANCZOS))
    return cache[name]


rows = []
for label, base_name, url in JOBS:
    base = base_of(base_name)
    arr = cut_white(fetch(url).resize(NAT, Image.LANCZOS))
    al, k = align_to(base, arr)
    t, b, x0, x1 = bb(al)
    print('%s  k=%.3f  bbox top%d bot%d x%d..%d' % (label, k, t, b, x0, x1))
    rows.append((label, base, al))

# 每组：原图 + 候选1 + 候选2
groups = [('正面补裙边', rows[0][1], [rows[0][2], rows[1][2]]),
          ('背面改黑袜', rows[2][1], [rows[2][2], rows[3][2]])]
CW = 480
cells = []
for title, base, cands in groups:
    cells.append((title + ' 原图', base))
    for i, c in enumerate(cands):
        cells.append(('候选%d' % (i + 1), c))

sh = Image.new('RGB', (CW * 4 + 30, 700 * 2 + 40), (246, 248, 251))
d = ImageDraw.Draw(sh)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20)
for i, (label, a) in enumerate(cells[:4]):
    im = Image.fromarray(a, 'RGBA').resize((CW, 700), Image.LANCZOS)
    bg = Image.new('RGBA', (CW, 700), (244, 247, 252, 255))
    bg.alpha_composite(im)
    x = i * (CW + 10)
    sh.paste(bg.convert('RGB'), (x, 30))
    d.text((x + 6, 4), label, fill=(30, 40, 60), font=f)
for i, (label, a) in enumerate(cells[4:]):
    im = Image.fromarray(a, 'RGBA').resize((CW, 700), Image.LANCZOS)
    bg = Image.new('RGBA', (CW, 700), (244, 247, 252, 255))
    bg.alpha_composite(im)
    x = i * (CW + 10)
    sh.paste(bg.convert('RGB'), (x, 740))
    d.text((x + 6, 714), label, fill=(30, 40, 60), font=f)

out = os.path.join(HERE, '_edge_sock.png')
sh.save(out)
print(out, sh.size, os.path.getsize(out))
