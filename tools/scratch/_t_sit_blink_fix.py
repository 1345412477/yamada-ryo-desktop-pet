# -*- coding: utf-8 -*-
"""坐姿闭眼帧重做：以 sit_normal 为底，程序化生成眼皮下落的中间态

原来那 5 帧（blink_1..5）是另外生成的，构图/缩放和 normal 不一致，
眼睛还带半透明鬼影，眨眼时会跳 + 糊。

这里改成：同一张 normal，按 t（0 睁 → 1 全闭）把眼皮压下来，
线稿用深色弧线补，肤色从眼睛上方的真实像素取，不碰头发。
"""
import os
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_fix'
os.makedirs(OUT, exist_ok=True)

# 两只眼的椭圆（由虹膜 bbox 量出来，刚好包住眼白和眼线，别吃到上面的刘海）
EYES = [
    dict(cx=365, cy=339, rx=35, ry=32),   # 右眼（画面右，完整）
    dict(cx=233, cy=351, rx=29, ry=27),   # 左眼（被刘海遮住大半）
]

INK = np.array([36, 33, 42], dtype=np.float32)     # 闭眼线颜色
LINE_W = 5.0                                        # 线宽


def _is_hair(px):
    return int(px[2]) > int(px[0]) + 14 and int(px[2]) > 90


def skin_of(arr, cx, cy, rx, ry):
    """从眼睛两侧的脸颊取皮肤色，正上方是睫毛和眼白，不能用。"""
    h, w = arr.shape[:2]
    pts = [(-rx - 12, 6), (rx + 12, 6), (-rx - 10, -8), (rx + 10, -8),
           (-16, ry + 20), (16, ry + 20), (0, ry + 24), (-rx - 16, ry * 0.4),
           (rx + 16, ry * 0.4)]
    vals = []
    for dx, dy in pts:
        x, y = int(cx + dx), int(cy + dy)
        if 0 <= x < w and 0 <= y < h:
            px = arr[y, x]
            if px[3] > 200 and not _is_hair(px):
                vals.append(px[:3].astype(np.float32))
    if not vals:
        return np.array([245, 235, 228], dtype=np.float32)
    return np.median(np.stack(vals), axis=0)


def make_frame(src_rgba, t):
    """t=0 睁眼，t=1 全闭。返回 PIL RGBA。"""
    arr = np.array(src_rgba).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    rgb = arr[..., :3]
    alpha_ch = arr[..., 3]

    hair = (rgb[..., 2] > rgb[..., 0] + 14) & (rgb[..., 2] > 90)   # 蓝发，别动

    for e in EYES:
        cx, cy, rx, ry = e['cx'], e['cy'], e['rx'], e['ry']
        skin = skin_of(arr, cx, cy, rx, ry)

        # 眼皮下沿：t=0 在眼睛顶部，t=1 落到底部
        xn = (xx - cx) / (rx * 0.96)
        xn = np.clip(xn, -1.0, 1.0)
        top = cy - ry * 0.98
        bot = cy + ry * 1.02
        lid = top + (bot - top) * t - ry * 0.10 * (1.0 - xn * xn)

        ell = (xn * xn + ((yy - cy) / (ry * 1.0)) ** 2) <= 1.0
        cover = ell & (yy < lid) & (~hair)

        # 软边：边界羽化一点点，别把发际线糊开
        m = np.zeros((h, w), dtype=np.float32)
        m[cover] = 1.0
        m = np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(0.8)), dtype=np.float32) / 255.0
        m *= ell.astype(np.float32)
        m[hair] = 0.0

        for c in range(3):
            rgb[..., c] = rgb[..., c] * (1 - m) + skin[c] * m

        # 眼皮下沿画一条睫毛线（只在中段画，两端淡出）
        if t > 0.02:
            line_alpha = np.clip((lid - (yy - 0.5)) / LINE_W, 0, 1) * \
                         np.clip(((yy + 0.5) - (lid - LINE_W)) / LINE_W, 0, 1)
            span = np.clip((1.0 - np.abs(xn) ** 3) * 1.6, 0, 1)
            la = np.clip(line_alpha * span, 0, 1)
            la = np.array(Image.fromarray((la * 255).astype(np.uint8)).filter(
                ImageFilter.GaussianBlur(0.6)), dtype=np.float32) / 255.0
            la[hair] = 0.0
            la *= np.clip(t * 3.0, 0, 1)          # 刚开始闭合时线很淡
            for c in range(3):
                rgb[..., c] = rgb[..., c] * (1 - la) + INK[c] * la

    arr[..., :3] = np.clip(rgb, 0, 255)
    arr[..., 3] = alpha_ch
    return Image.fromarray(arr.astype(np.uint8))


if __name__ == '__main__':
    src = Image.open(os.path.join(ROOT, 'sit_normal.png')).convert('RGBA')
    plan = [('blink_0', 0.16), ('blink_1', 0.45), ('blink_2', 0.75),
            ('blink_3', 1.00), ('blink_4', 0.66), ('blink_5', 0.30)]
    for name, t in plan:
        im = make_frame(src, t)
        im.save(os.path.join(OUT, 'sit_%s.png' % name))
        print('saved', name, 't=%.2f' % t)
