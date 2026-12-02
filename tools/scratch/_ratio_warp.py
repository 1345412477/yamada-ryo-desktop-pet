# -*- coding: utf-8 -*-
"""把侧面/背面的头部按正面头身比放大（脖子为锚），出校正前后对比。

思路：先统一身高（头顶 42 / 脚底 952，与正面一致），再分段重采样——
top..neck 映射到 top..neck，纵向放大到占身高 49.5%；横向按同一比例。
脖子处斜率变化，用 10px 余弦过渡抹平。
"""
import os
import numpy as np
import cv2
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


def profile(arr):
    m = arr[:, :, 3] > 128
    t, b, x0, x1 = bbox(m)
    H = b - t + 1
    widths = np.array([(np.where(m[y])[0][-1] - np.where(m[y])[0][0] + 1) if m[y].any() else 0
                       for y in range(t, b + 1)])
    lo, hi = int(H * 0.36), int(H * 0.56)
    neck = lo + int(np.argmin(widths[lo:hi]))
    return dict(t=t, b=b, H=H, neck=neck + t)


def unify_height(arr, ref_top, ref_bot):
    t, b = profile(arr)['t'], profile(arr)['b']
    k = (ref_bot - ref_top) / float(b - t)
    im = Image.fromarray(arr, 'RGBA').resize((int(round(640 * k)), int(round(960 * k))), Image.LANCZOS)
    out = Image.new('RGBA', NAT, (0, 0, 0, 0))
    m = np.asarray(im)[:, :, 3] > 128
    t2, b2, x0, x1 = bbox(m)
    out.paste(im, (int(round(320 - (x0 + x1) / 2.0)), int(round(ref_top - t2))), im)
    return np.asarray(out).copy()


def head_warp(arr, dst_top, dst_neck, dst_bot, head_ratio, blur=10.0):
    """把 top..neck 段的纵向高度改成 head_ratio*(dst_bot-dst_top)，横向同比。"""
    p = profile(arr)
    src_top, src_neck, src_bot = p['t'], p['neck'], p['b']
    H = dst_bot - dst_top
    target_neck = dst_top + head_ratio * H
    ky = (target_neck - dst_top) / float(max(1, src_neck - src_top))
    # 横向用同样比例，头才不变形
    kx = ky

    Hh, Ww = NAT[1], NAT[0]
    ys = np.arange(Hh, dtype=np.float32)
    xs = np.arange(Ww, dtype=np.float32)
    X, Y = np.meshgrid(xs, ys)

    # y 方向：两段线性，neck 附近余弦过渡
    ya = src_top + (Y - dst_top) * ((src_neck - src_top) / float(max(1, target_neck - dst_top)))
    yb = src_neck + (Y - target_neck) * ((src_bot - src_neck) / float(max(1, dst_bot - target_neck)))
    w = np.clip((Y - (target_neck - blur)) / (2 * blur), 0, 1)
    w = 0.5 - 0.5 * np.cos(w * np.pi)          # 0 = 头段, 1 = 身段
    sy = ya * (1 - w) + yb * w

    # x 方向：头段以 cx 为中心按 kx 缩，身段 1:1
    m = arr[:, :, 3] > 128
    x0, x1 = bbox(m)[2:]
    cx = (x0 + x1) / 2.0
    xa = cx + (X - cx) / kx
    sx = xa * (1 - w) + X * w

    out = cv2.remap(arr, sx.astype(np.float32), sy.astype(np.float32),
                    interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                    borderValue=(0, 0, 0, 0))
    return out


raw = [load(n) for _, n in NAMES]
p0 = profile(raw[0])
ref_top, ref_bot = p0['t'], p0['b']
HEAD_RATIO = (p0['neck'] - p0['t']) / float(p0['b'] - p0['t'])
print('正面 头高占比 %.3f  neck=%d' % (HEAD_RATIO, p0['neck']))

fixed = [raw[0]]
for a in raw[1:]:
    u = unify_height(a, ref_top, ref_bot)
    fixed.append(head_warp(u, ref_top, p0['neck'], ref_bot, HEAD_RATIO))

for (label, _), a in zip(NAMES, fixed):
    p = profile(a)
    print('%s  top %d neck %d bot %d  头高比 %.3f' %
          (label, p['t'], p['neck'], p['b'], (p['neck'] - p['t']) / float(p['b'] - p['t'])))

W, Hh = 640 * 3 + 40, 1020
sh = Image.new('RGB', (W, Hh), (246, 248, 251))
d = ImageDraw.Draw(sh)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
BASE = 990
for i, ((label, _), a) in enumerate(zip(NAMES, fixed)):
    ox = i * 660 + 20
    im = Image.fromarray(a, 'RGBA')
    sh.paste(im, (ox, BASE - 960), im)
    p = profile(a)
    d.line([ox - 10, BASE - 960 + ref_top, ox + 650, BASE - 960 + ref_top], fill=(220, 60, 60), width=2)
    d.line([ox - 10, BASE - 960 + p['neck'], ox + 650, BASE - 960 + p['neck']], fill=(120, 200, 120), width=2)
    d.line([ox - 10, BASE, ox + 650, BASE], fill=(60, 120, 220), width=2)
    d.text((ox + 10, BASE - 950), '%s 头高比 %.2f' % (label, (p['neck'] - p['t']) / float(p['b'] - p['t'])),
           fill=(30, 40, 60), font=f)
out = os.path.join(HERE, '_ratio_fixed.png')
sh.save(out)
print(out, os.path.getsize(out))
