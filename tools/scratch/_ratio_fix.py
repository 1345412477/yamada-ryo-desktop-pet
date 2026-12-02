# -*- coding: utf-8 -*-
"""三视图比例诊断：统一身高后并排，并用轮廓找出脖子/头带宽度。"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, 'pet_assets')
NAT = (640, 960)
NAMES = [('正面', 'maid_stand_normal'), ('侧面', 'maid_stand_side'), ('背面', 'maid_stand_back')]


def load(n):
    return np.asarray(Image.open(os.path.join(A, n + '.png')).convert('RGBA').resize(NAT, Image.LANCZOS))


def bbox(m):
    ys = np.where(m.any(axis=1))[0]
    xs = np.where(m.any(axis=0))[0]
    return ys[0], ys[-1], xs[0], xs[-1]


def fit(arr, ref_top, ref_bot, ref_cx):
    """等比缩放到 ref 高度，头顶/脚底/人物中心对齐。"""
    m = arr[:, :, 3] > 128
    t, b, x0, x1 = bbox(m)
    k = (ref_bot - ref_top) / float(b - t)
    im = Image.fromarray(arr, 'RGBA').resize((int(round(640 * k)), int(round(960 * k))), Image.LANCZOS)
    out = Image.new('RGBA', NAT, (0, 0, 0, 0))
    ncx = (x0 + x1) / 2.0 * k
    out.paste(im, (int(round(ref_cx - ncx)), int(round(ref_top - t * k))), im)
    return np.asarray(out).copy(), k


def profile(arr):
    m = arr[:, :, 3] > 128
    t, b, x0, x1 = bbox(m)
    H = b - t + 1
    widths = np.array([(np.where(m[y])[0][-1] - np.where(m[y])[0][0] + 1) if m[y].any() else 0
                       for y in range(t, b + 1)])
    lo, hi = int(H * 0.36), int(H * 0.56)
    neck = lo + int(np.argmin(widths[lo:hi]))
    head_w = int(widths[:neck].max())
    body_w = int(widths[int(H * 0.72):].max())
    return dict(t=t, b=b, H=H, neck=neck + t, neck_w=int(widths[neck]),
                head_w=head_w, body_w=body_w)


raw = [load(n) for _, n in NAMES]
p0 = profile(raw[0])
ref_top, ref_bot = p0['t'], p0['b']
ref_cx = (bbox(raw[0][:, :, 3] > 128)[2] + bbox(raw[0][:, :, 3] > 128)[3]) / 2.0

fitted = [raw[0]] + [fit(a, ref_top, ref_bot, ref_cx)[0] for a in raw[1:]]
print('基准 正面 H=%d top=%d bot=%d 头带=%d 身宽=%d neck=%d' %
      (p0['H'], p0['t'], p0['b'], p0['head_w'], p0['body_w'], p0['neck']))
for (label, _), a in zip(NAMES[1:], fitted[1:]):
    p = profile(a)
    print('%s 缩放后 H=%d 头带=%d (%.1f%%) 身宽=%d (%.1f%%) neck=%d' %
          (label, p['H'], p['head_w'], 100.0 * p['head_w'] / p0['head_w'],
           p['body_w'], 100.0 * p['body_w'] / p0['body_w'], p['neck']))

# 并排图
W, Hh = 640 * 3 + 40, 1020
sh = Image.new('RGB', (W, Hh), (246, 248, 251))
d = ImageDraw.Draw(sh)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
BASE = 990
for i, ((label, _), a) in enumerate(zip(NAMES, fitted)):
    ox = i * 660 + 20
    im = Image.fromarray(a, 'RGBA')
    sh.paste(im, (ox, BASE - 960), im)
    p = profile(a)
    d.line([ox - 10, BASE - 960 + ref_top, ox + 650, BASE - 960 + ref_top], fill=(220, 60, 60), width=2)
    d.line([ox - 10, BASE, ox + 650, BASE], fill=(60, 120, 220), width=2)
    d.line([ox - 10, BASE - 960 + p['neck'], ox + 650, BASE - 960 + p['neck']], fill=(120, 200, 120), width=2)
    d.text((ox + 10, BASE - 950), '%s 头带 %d  neck %d' % (label, p['head_w'], p['neck']), fill=(30, 40, 60), font=f)
out = os.path.join(HERE, '_ratio_fit.png')
sh.save(out)
print(out, os.path.getsize(out))
