# -*- coding: utf-8 -*-
"""纸偶切图 + 姿势预览（P0 第一步：验证切片工艺）

每套视图 = 若干「矩形切片 + 一个旋转轴」。
- 切片自带 16~40px 与相邻片的重叠，靠绘制顺序遮住接缝，所以旋转时不会露缝。
- 层级：腿 → 身体 → 裙 → 手臂 → 头 → 猫耳（后面的盖住前面的）
"""
import os
import sys
import math
from PIL import Image

CW, CH = 640, 960
ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, 'pet_assets')

# name, box(l,t,r,b), axis(x,y), z
PARTS = [
    ('leg_l',  (205, 776, 330, 950), (270, 800), 10),
    ('leg_r',  (318, 776, 414, 950), (372, 800), 10),
    ('body',   (206, 464, 434, 692), (320, 660), 20),
    ('skirt',  (106, 628, 534, 828), (320, 662), 30),
    ('arm_l',  (128, 476, 252, 700), (232, 502), 40),
    ('arm_r',  (388, 476, 512, 700), (408, 502), 40),
    ('head',   (58, 18, 588, 500),   (320, 472), 50),
    ('ear_l',  (75, 22, 226, 226),   (152, 196), 60),
    ('ear_r',  (348, 22, 500, 226),  (420, 196), 60),
]

COLORS = {
    'leg_l': (255, 150, 60), 'leg_r': (255, 195, 60),
    'body': (80, 190, 100), 'skirt': (60, 140, 235),
    'arm_l': (220, 90, 160), 'arm_r': (170, 110, 220),
    'head': (30, 170, 190), 'ear_l': (235, 70, 70), 'ear_r': (140, 190, 40),
}


def cut(src, parts=PARTS):
    """返回 [(name, image_on_canvas, axis, z, box)]，每片都是整张画布大小，方便直接叠"""
    base = Image.open(src).convert('RGBA')
    out = []
    for name, box, axis, z in parts:
        canvas = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
        canvas.paste(base.crop(box), (box[0], box[1]), base.crop(box))
        out.append((name, canvas, axis, z, box))
    out.sort(key=lambda p: p[3])
    return out


def pose(layers, angles=None, dxdy=None):
    """按轴点旋转每片，再按层级叠加"""
    angles = angles or {}
    dxdy = dxdy or {}
    canvas = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
    for name, img, axis, z, box in layers:
        a = angles.get(name, 0.0)
        d = dxdy.get(name, (0.0, 0.0))
        piece = img
        if abs(a) > 0.01:
            piece = img.rotate(-a, center=axis, resample=Image.BICUBIC)  # 正角度=顺时针倾倒
        if abs(d[0]) > 0.01 or abs(d[1]) > 0.01:
            moved = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
            moved.paste(piece, (int(round(d[0])), int(round(d[1]))), piece)
            piece = moved
        canvas.alpha_composite(piece)
    return canvas


# ------------------------------------------------------------------ 对照图
def make_check(src, out_png):
    base = Image.open(src).convert('RGBA')
    layers = cut(src)

    # 1 原图
    p1 = Image.new('RGBA', (CW, CH), (255, 255, 255, 255))
    p1.alpha_composite(base)

    # 2 分区（彩色半透明 + 边界）
    p2 = Image.new('RGBA', (CW, CH), (255, 255, 255, 255))
    for name, img, axis, z, box in layers:
        tint = Image.new('RGBA', (CW, CH), COLORS[name] + (105,))
        mask = img.split()[3].point(lambda v: 255 if v > 20 else 0)
        p2.paste(tint, (0, 0), mask)
    from PIL import ImageDraw
    d = ImageDraw.Draw(p2)
    for name, img, axis, z, box in layers:
        d.rectangle(box, outline=COLORS[name] + (255,), width=2)
        ax, ay = axis
        d.line([(ax - 9, ay), (ax + 9, ay)], fill=(20, 20, 20, 255), width=2)
        d.line([(ax, ay - 9), (ax, ay + 9)], fill=(20, 20, 20, 255), width=2)
        d.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=(255, 255, 255, 255))

    # 3 分离展示（3x3）
    cell_w, cell_h = 300, 340
    p3 = Image.new('RGBA', (cell_w * 3 + 40, cell_h * 3 + 40), (246, 248, 251, 255))
    from PIL import ImageDraw
    d3 = ImageDraw.Draw(p3)
    for i, (name, img, axis, z, box) in enumerate(sorted(layers, key=lambda p: p[0])):
        cx = (i % 3) * cell_w + 20
        cy = (i // 3) * cell_h + 20
        bb = img.split()[3].getbbox()
        tile = Image.new('RGBA', (cell_w - 24, cell_h - 24), (255, 255, 255, 255))
        if bb:
            sp = img.crop(bb)
            sc = min((cell_w - 40) / sp.width, (cell_h - 70) / sp.height, 1.0)
            sp = sp.resize((max(1, int(sp.width * sc)), max(1, int(sp.height * sc))), Image.LANCZOS)
            tile.alpha_composite(sp, ((tile.width - sp.width) // 2, 40 + (tile.height - 50 - sp.height) // 2))
        p3.paste(tile, (cx, cy))
        d3.rectangle([cx, cy, cx + cell_w - 24, cy + cell_h - 24], outline=COLORS[name] + (255,), width=2)
        d3.text((cx + 8, cy + 8), '%s  %dx%d' % (name, box[2] - box[0], box[3] - box[1]),
                fill=COLORS[name] + (255,))
    p3 = p3.crop((0, 0, 20 + 3 * cell_w + 4, 20 + 3 * cell_h + 4))

    # 拼图
    pad = 24
    W = CW * 2 + p3.width + pad * 4
    H = max(CH, p3.height) + pad * 2 + 46
    out = Image.new('RGBA', (W, H), (250, 251, 253, 255))
    out.alpha_composite(p1, (pad, pad + 40))
    out.alpha_composite(p2, (pad * 2 + CW, pad + 40))
    out.alpha_composite(p3, (pad * 3 + CW * 2, pad + 40))
    from PIL import ImageDraw, ImageFont
    try:
        f = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 26)
    except Exception:
        f = None
    d = ImageDraw.Draw(out)
    d.text((pad, 8), '① 原图', font=f, fill=(40, 46, 58, 255))
    d.text((pad * 2 + CW, 8), '② 切片分区（框=切片边界，十字=旋转轴，叠色=该片像素）', font=f, fill=(40, 46, 58, 255))
    d.text((pad * 3 + CW * 2, 8), '③ 单片（每片都是整画布，靠重叠边遮缝）', font=f, fill=(40, 46, 58, 255))
    out.convert('RGB').resize((W // 2, H // 2), Image.LANCZOS).save(out_png)
    return out_png


# ------------------------------------------------------------------ 姿势验证
def make_pose(src, out_png):
    layers = cut(src)
    shots = [
        ('原姿势', {}, {}),
        ('歪头 -7° + 耳 9°', {'head': -7, 'ear_l': 9, 'ear_r': 7}, {}),
        ('左臂 11° / 右臂 -7°', {'arm_l': 11, 'arm_r': -7, 'head': -3}, {}),
        ('裙摆 3° + 身体 2° + 猫耳 16°', {'skirt': 3, 'body': 2, 'head': 5, 'ear_l': 16, 'ear_r': 13},
         {'head': (4, 0), 'skirt': (3, 0)}),
    ]
    cells = []
    for label, ang, dd in shots:
        im = pose(layers, ang, dd)
        bg = Image.new('RGBA', (CW, CH), (238, 243, 249, 255))
        bg.alpha_composite(im)
        cells.append((label, bg))
    pad = 18
    W = CW * len(cells) + pad * (len(cells) + 1)
    H = CH + pad * 2 + 40
    out = Image.new('RGBA', (W, H), (250, 251, 253, 255))
    from PIL import ImageDraw, ImageFont
    try:
        f = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 24)
    except Exception:
        f = None
    d = ImageDraw.Draw(out)
    for i, (label, im) in enumerate(cells):
        x = pad + i * (CW + pad)
        out.alpha_composite(im, (x, pad + 36))
        d.text((x, pad + 6), label, font=f, fill=(40, 46, 58, 255))
    out.convert('RGB').resize((W // 2, H // 2), Image.LANCZOS).save(out_png)
    return out_png


def save_parts(src, view='normal', outfit='maid'):
    d = os.path.join(ROOT, 'parts', outfit, view)
    os.makedirs(d, exist_ok=True)
    layers = cut(src)
    for name, img, axis, z, box in layers:
        img.save(os.path.join(d, name + '.png'))
    with open(os.path.join(d, 'rig.json'), 'w', encoding='utf-8') as f:
        import json
        json.dump({'view': view, 'outfit': outfit,
                   'parts': [{'name': n, 'box': b, 'axis': a, 'z': z}
                             for n, _, a, z, b in layers]}, f, ensure_ascii=False, indent=1)
    return d


if __name__ == '__main__':
    src = os.path.join(ASSETS, 'maid_stand_normal.png')
    print(save_parts(src))
    print(make_check(src, os.path.join(ROOT, '_cut_check.png')))
    print(make_pose(src, os.path.join(ROOT, '_cut_pose.png')))


