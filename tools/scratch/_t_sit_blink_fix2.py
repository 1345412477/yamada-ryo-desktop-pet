# -*- coding: utf-8 -*-
"""坐姿闭眼帧重做 v2

v1 用平涂肤色，眼睛位置发白成一块，闭眼线也太淡。
v2 改成：
  · 用 cv2.inpaint 从眼睛周围真实皮肤长回来，保留渐变
  · 闭眼线按原版风格画两条弧：上睫毛粗黑，下睫毛细灰
仍以 sit_normal 为唯一底图，构图不跳。
"""
import os
import numpy as np
import cv2
from PIL import Image, ImageFilter

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_fix'
os.makedirs(OUT, exist_ok=True)

EYES = [
    dict(cx=365, cy=339, rx=35, ry=32),   # 右眼
    dict(cx=233, cy=351, rx=29, ry=27),   # 左眼（被刘海盖住大半）
]

INK = (34, 31, 40)
INK2 = (96, 86, 88)


def _is_hair(px):
    return int(px[2]) > int(px[0]) + 14 and int(px[2]) > 90


def make_frame(src_rgba, t):
    im = src_rgba.convert('RGBA')
    arr = np.array(im)
    rgb = arr[..., :3]
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]

    hair = (rgb[..., 2].astype(np.int16) > rgb[..., 0].astype(np.int16) + 14) & (rgb[..., 2] > 90)
    alpha_bg = arr[..., 3]

    # ---- 1. 决定每只眼要盖掉多大一块，统一 inpaint ----
    mask = np.zeros((h, w), dtype=np.uint8)
    lids = []
    for e in EYES:
        cx, cy, rx, ry = e['cx'], e['cy'], e['rx'], e['ry']
        xn = np.clip((xx - cx) / (rx * 0.96), -1, 1)
        top = cy - ry * 0.98
        bot = cy + ry * 1.02
        lid = top + (bot - top) * t - ry * 0.16 * (1 - xn * xn)
        ell = (xn * xn + ((yy - cy) / ry) ** 2) <= 1.0
        cover = ell & (yy < lid) & (~hair)
        mask[cover] = 255
        lids.append((cx, cy, rx, ry, lid))

    # 稍微扩一点，让羽化有余量
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=1)
    mask[hair] = 0
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    patched = cv2.inpaint(bgr, mask, 4, cv2.INPAINT_TELEA)
    rgb[:] = cv2.cvtColor(patched, cv2.COLOR_BGR2RGB)

    # ---- 2. 眼皮下沿画睫毛线 ----
    out = Image.fromarray(arr)
    layer = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    from PIL import ImageDraw
    d = ImageDraw.Draw(layer)
    for cx, cy, rx, ry, lid in lids:
        if t <= 0.03:
            continue
        xs = np.arange(cx - rx * 0.88, cx + rx * 0.88, 0.5)
        xn = np.clip((xs - cx) / (rx * 0.96), -1, 1)
        curve = cy - ry * 0.98 + (ry * 2.0) * t - ry * 0.16 * (1 - xn * xn)
        # 两端往外抬一点，像眼皮的弧度
        curve = curve - ry * 0.22 * (np.abs(xn) ** 2.4)
        pts = list(zip(xs.tolist(), curve.tolist()))
        width = 3 + 3 * min(1.0, t * 2.2)
        a = int(235 * min(1.0, 0.25 + t * 1.6))
        d.line(pts, fill=INK + (a,), width=int(round(width)), joint='curve')
        # 下缘一道细的灰色睫毛影
        if t > 0.55:
            pts2 = [(x, y + width * 1.5) for x, y in pts]
            d.line(pts2, fill=INK2 + (int(a * 0.55),), width=max(1, int(width * 0.4)),
                   joint='curve')
    layer = layer.filter(ImageFilter.GaussianBlur(0.4))
    out = Image.alpha_composite(out, layer)
    # 头发盖回去（inpaint 可能动到发丝边缘）
    na = np.array(out)
    keep = hair & (alpha_bg > 0)
    na[keep] = arr[keep]
    return Image.fromarray(na)


if __name__ == '__main__':
    src = Image.open(os.path.join(ROOT, 'sit_normal.png')).convert('RGBA')
    plan = [('blink_0', 0.14), ('blink_1', 0.42), ('blink_2', 0.74),
            ('blink_3', 1.00), ('blink_4', 0.64), ('blink_5', 0.26)]
    for name, t in plan:
        im = make_frame(src, t)
        im.save(os.path.join(OUT, 'sit_%s.png' % name))
        print('saved', name, 't=%.2f' % t)
