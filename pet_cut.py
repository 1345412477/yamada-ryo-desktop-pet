# -*- coding: utf-8 -*-
"""纸偶分层：小片在下、身体在上 —— 前面那片天然挡住后面那片的根，不用羽化也不会露洞。

层序（从下到上）：under 补片 → 小片（耳朵/手臂） → base 身体
- 耳朵：不挖洞，直接放在 base 下面。耳根被发带压住，转动时只看到耳尖在动，物理正确。
- 手臂：挖洞（否则原位置的袖子会重影），洞底用「向身体内侧平移的袖子副本」填一层，
  所以手臂转开后看到的是袖内衬，不是背景。
输出 parts2/<outfit>/<view>/{base,under,<part>}.png + rig.json
"""
import os
import json
from PIL import Image

CW, CH = 640, 960
ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, 'pet_assets')

# name, piece_box, axis, dig(挖洞), under_dx(补片平移), z
RIG = {
    'normal': [
        ('ear_l', (49, 0, 252, 252), (152, 196), False, 0, 10),
        ('ear_r', (322, 0, 526, 252), (420, 196), False, 0, 10),
        ('arm_l', (104, 452, 276, 724), (232, 502), True, 34, 20),
        ('arm_r', (364, 452, 536, 724), (408, 502), True, -34, 20),
    ],
    'side': [
        ('ear_1', (172, 0, 330, 230), (268, 158), False, 0, 10),
        ('arm_1', (171, 401, 309, 719), (248, 452), True, 34, 20),
    ],
    'back': [
        ('ear_l', (79, 0, 241, 206), (160, 160), False, 0, 10),
        ('ear_r', (294, 0, 461, 206), (378, 160), False, 0, 10),
        ('arm_l', (89, 521, 186, 694), (150, 570), True, 24, 20),
        ('arm_r', (399, 521, 494, 694), (440, 570), True, -24, 20),
    ],
}


def build(src, rig, outdir):
    base = Image.open(src).convert('RGBA')
    hole = base.copy()
    under = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
    pieces = []

    for name, box, axis, dig, dx, z in rig:
        if dig:
            # 补片：把同一块内容朝身体内侧平移一段，铺在洞底
            patch = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
            patch.paste(base.crop(box), (box[0] + dx, box[1]), base.crop(box))
            under.alpha_composite(patch)
            hole.paste((0, 0, 0, 0), box)
        piece = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
        piece.paste(base.crop(box), (box[0], box[1]), base.crop(box))
        pieces.append({'name': name, 'box': box, 'axis': axis, 'z': z, 'img': piece})

    os.makedirs(outdir, exist_ok=True)
    hole.save(os.path.join(outdir, 'base.png'))
    under.save(os.path.join(outdir, 'under.png'))
    meta = {'parts': []}
    for p in pieces:
        p['img'].save(os.path.join(outdir, p['name'] + '.png'))
        meta['parts'].append({'name': p['name'], 'file': p['name'] + '.png',
                              'box': list(p['box']), 'axis': list(p['axis']), 'z': p['z']})
    with open(os.path.join(outdir, 'rig.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    return hole, under, pieces


def compose(base, under, pieces, angles):
    out = under.copy()
    for p in sorted(pieces, key=lambda x: x['z']):
        a = angles.get(p['name'], 0.0)
        img = p['img']
        if abs(a) > 0.01:
            img = img.rotate(-a, center=p['axis'], resample=Image.BICUBIC)
        out.alpha_composite(img)
    out.alpha_composite(base)
    return out


TESTS = {
    'normal': {'ear_l': 22, 'ear_r': -16, 'arm_l': 12, 'arm_r': -10},
    'side': {'ear_1': 22, 'arm_1': 12},
    'back': {'ear_l': 22, 'ear_r': -16, 'arm_l': 10, 'arm_r': -10},
}


def main():
    for view, rig in RIG.items():
        src = os.path.join(ASSETS, 'maid_stand_%s.png' % view)
        outdir = os.path.join(ROOT, 'parts2', 'maid', view)
        base, under, pieces = build(src, rig, outdir)
        im = compose(base, under, pieces, TESTS[view])
        bg = Image.new('RGBA', (CW, CH), (238, 243, 249, 255))
        bg.alpha_composite(im)
        bg.save(os.path.join(ROOT, '_cut2_%s.png' % view))
        print(view, 'ok')


if __name__ == '__main__':
    main()
