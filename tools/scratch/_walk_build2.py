# -*- coding: utf-8 -*-
"""Build two-frame walk cycles for maid / stage outfits.

Source (white backdrop):
    gen/wk13_maid_0.png , gen/wk13_maid_1.png
    gen/wk13_stage_0.png, gen/wk13_stage_1.png
Reference for scaling / baseline:
    pet_assets/maid_stand_normal.png , pet_assets/stage_stand_normal.png
Output:
    pet_assets/maid_stand_walk_0|1.png
    pet_assets/stage_stand_walk_0|1.png
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_v7 import hair_bbox, matte_full          # noqa: E402
from build_walk4 import alpha_box                   # noqa: E402

CW, CH = 640, 960

JOBS = {
    'maid': ('pet_assets/maid_stand_normal.png',
             ['gen/wk13_maid_0.png', 'gen/wk13_maid_1.png']),
    'stage': ('pet_assets/stage_stand_normal.png',
              ['gen/wk13_stage_0.png', 'gen/wk13_stage_1.png']),
}


def place(ref_path, src_path):
    ref = Image.open(ref_path).convert('RGBA')
    rb = alpha_box(ref)
    rhb = hair_bbox(ref)
    ref_hair = rhb[2] - rhb[0]
    ref_cx = (rhb[0] + rhb[2]) // 2
    ground = rb[3]

    im = matte_full(src_path)
    hb = hair_bbox(im)
    k = ref_hair / float(hb[2] - hb[0])
    if abs(k - 1.0) > 0.002:
        im = im.resize((max(1, int(round(im.width * k))),
                        max(1, int(round(im.height * k)))), Image.LANCZOS)
        hb = hair_bbox(im)
    cx = (hb[0] + hb[2]) // 2
    b = alpha_box(im)
    canvas = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
    canvas.alpha_composite(im, (ref_cx - cx, ground - b[3]))
    return canvas


def equalize(a, b):
    """Stretch the shorter frame vertically so both have the same height."""
    ba, bb = alpha_box(a), alpha_box(b)
    ha, hb = ba[3] - ba[1], bb[3] - bb[1]
    if abs(ha - hb) <= 1:
        return a, b
    tall, short = (a, b) if ha > hb else (b, a)
    target = max(ha, hb)
    for _ in range(6):
        sbox = alpha_box(short)
        h = sbox[3] - sbox[1]
        if abs(h - target) <= 1:
            break
        k = target / float(h)
        tmp = short.resize((short.width, max(1, int(round(short.height * k)))),
                           Image.LANCZOS)
        nbox = alpha_box(tmp)
        canvas = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
        canvas.alpha_composite(tmp, (0, sbox[3] - nbox[3]))
        short = canvas
    return (tall, short) if tall is a else (short, tall)


def main():
    for tag, (ref, srcs) in JOBS.items():
        assert len(srcs) == 2
        f0 = place(ref, srcs[0])
        f1 = place(ref, srcs[1])
        f0, f1 = equalize(f0, f1)
        for i, im in enumerate((f0, f1)):
            dst = 'pet_assets/%s_stand_walk_%d.png' % (tag, i)
            im.save(dst)
            bb = alpha_box(im)
            print('%-34s top=%3d h=%3d bottom=%3d' % (dst, bb[1], bb[3] - bb[1], bb[3]))


if __name__ == '__main__':
    main()
