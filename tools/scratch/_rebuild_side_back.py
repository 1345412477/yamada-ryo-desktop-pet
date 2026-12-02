# -*- coding: utf-8 -*-
"""把选中的侧/背候选做成正式立绘：抠白底、统一身高、头部补到正面的头身比。"""
import os
import io
import shutil
import urllib.request
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, 'pet_assets')
NAT = (640, 960)
REF_TOP, REF_BOT = 42, 952
HEAD_RATIO = 0.495
TARGET_RATIO = 0.485

PICK = {
    'side': ('https://aka.doubaocdn.com/s/e7w8IOpJHN', 'maid_stand_side'),
    'back': ('https://aka.doubaocdn.com/s/vfnygvu1Do', 'maid_stand_back'),
}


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
    # 收 1px 去白晕，再补回来一点避免描边变细
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    al = (fg * 255).astype(np.uint8)
    al = cv2.GaussianBlur(al, (3, 3), 0.5)
    rgb = np.asarray(im.convert('RGB'))
    return np.dstack([rgb, al])


def prof(arr):
    m = arr[:, :, 3] > 128
    ys = np.where(m.any(axis=1))[0]
    xs = np.where(m.any(axis=0))[0]
    t, b = int(ys[0]), int(ys[-1])
    H = b - t + 1
    widths = np.array([(np.where(m[y])[0][-1] - np.where(m[y])[0][0] + 1) if m[y].any() else 0
                       for y in range(t, b + 1)])
    lo, hi = int(H * 0.40), int(H * 0.58)
    neck = lo + int(np.argmin(widths[lo:hi])) + t
    return dict(t=t, b=b, H=H, x0=int(xs[0]), x1=int(xs[-1]), neck=neck)


def unify(arr):
    p = prof(arr)
    k = (REF_BOT - REF_TOP) / float(p['b'] - p['t'])
    im = Image.fromarray(arr, 'RGBA').resize(
        (int(round(NAT[0] * k)), int(round(NAT[1] * k))), Image.LANCZOS)
    tmp = np.asarray(im)
    p2 = prof(tmp)
    out = Image.new('RGBA', NAT, (0, 0, 0, 0))
    cx = (p2['x0'] + p2['x1']) / 2.0
    out.paste(im, (int(round(NAT[0] / 2.0 - cx)), int(round(REF_TOP - p2['t']))), im)
    return np.asarray(out).copy()


def head_scale(arr, target_ratio, blur=14.0):
    """头（top..neck）等比放大 k 倍，身体原尺寸不变，整体变高后再由 unify 收回 911。

    k 由目标头高比反解：k·h / (k·h + d) = target  →  k = target·d / ((1-target)·h)
    上一版把身体段也压缩了，结果脚被挤出画布，人物矮了 37px。
    """
    p = prof(arr)
    t, b, neck = p['t'], p['b'], p['neck']
    h = float(max(1, neck - t))
    d = float(max(1, b - neck))
    k = target_ratio * d / ((1.0 - target_ratio) * h)

    hn = k * h
    Hn = int(round(hn + d))
    cx = (p['x0'] + p['x1']) / 2.0

    ys = np.arange(Hn, dtype=np.float32)[:, None]
    xs = np.arange(NAT[0], dtype=np.float32)[None, :]

    sy_head = t + ys / k
    sy_body = neck + (ys - hn)
    w = np.clip((ys - (hn - blur)) / (2 * blur), 0, 1)
    w = 0.5 - 0.5 * np.cos(w * np.pi)
    sy = sy_head * (1 - w) + sy_body * w

    kx = 1.0 + (k - 1.0) * (1 - w)
    sx = cx + (xs - cx) / kx

    sy = np.broadcast_to(sy, (Hn, NAT[0])).astype(np.float32)
    sx = np.broadcast_to(sx, (Hn, NAT[0])).astype(np.float32)
    big = cv2.remap(arr, sx, sy, interpolation=cv2.INTER_LINEAR,
                    borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    return big, k


os.makedirs(os.path.join(A, '_orig'), exist_ok=True)
report = []
for kind, (url, base) in PICK.items():
    src = cut_white(fetch(url).resize(NAT, Image.LANCZOS))
    u = unify(src)
    p1 = prof(u)
    big, k = head_scale(u, TARGET_RATIO)
    fixed = unify(big)
    p2 = prof(fixed)
    print('%s  身高统一 top %d neck %d 头高比 %.3f → k=%.3f → 回填后 top %d neck %d 头高比 %.3f' %
          (kind, p1['t'], p1['neck'], (p1['neck'] - p1['t']) / float(p1['b'] - p1['t']),
           k, p2['t'], p2['neck'], (p2['neck'] - p2['t']) / float(p2['b'] - p2['t'])))
    orig = os.path.join(A, base + '.png')
    if os.path.exists(orig) and not os.path.exists(os.path.join(A, '_orig', base + '.png')):
        shutil.copy2(orig, os.path.join(A, '_orig', base + '.png'))
    Image.fromarray(fixed, 'RGBA').save(orig)
    report.append((kind, fixed))

# 三视图并排
rows = [('正面', np.asarray(Image.open(os.path.join(A, 'maid_stand_normal.png'))
                          .convert('RGBA').resize(NAT, Image.LANCZOS)))]
for kind, arr in report:
    rows.append(('侧面' if kind == 'side' else '背面', arr))

W, Hh = 660 * len(rows) + 10, 1010
sh = Image.new('RGB', (W, Hh), (246, 248, 251))
d = ImageDraw.Draw(sh)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
BASE = 980
for i, (label, a) in enumerate(rows):
    ox = i * 660 + 20
    sh.paste(Image.fromarray(a, 'RGBA'), (ox, BASE - 960), Image.fromarray(a, 'RGBA'))
    p = prof(a)
    d.line([ox - 8, BASE - 960 + p['t'], ox + 640, BASE - 960 + p['t']], fill=(220, 60, 60), width=2)
    d.line([ox - 8, BASE, ox + 640, BASE], fill=(60, 120, 220), width=2)
    d.line([ox - 8, BASE - 960 + p['neck'], ox + 640, BASE - 960 + p['neck']],
           fill=(110, 200, 120), width=2)
    d.text((ox + 8, BASE - 966), '%s 高%d 头高比%.2f' % (label, p['H'], (p['neck'] - p['t']) / float(p['H'])),
           fill=(30, 40, 60), font=f)
out = os.path.join(HERE, '_rebuild_check.png')
sh.save(out)
print(out, os.path.getsize(out))

