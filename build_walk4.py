# -*- coding: utf-8 -*-
"""Build the four-pose walk cycle (v2).

Four drawings per outfit, each one a distinct phase of one full stride:

    0  contact A   near leg forward, landed  (far leg behind, heel up)
    1  passing A   far leg lifted, near leg straight under the body
    2  contact B   far leg swings across and lands in front
    3  passing B   near leg lifted, far leg straight under the body

Loop order 0,1,2,3. Two beats make one step, so the legs alternate every step
and no drawing is ever a mirror of another. Contact frames are wider than the
passing frames, which is where the natural dip and lift of the body comes from.

Every frame is matched to the standing sprite by HAIR WIDTH (stable across
poses), then laid on the canvas with the lowest opaque pixel on the standing
foot line, so the support foot stays on the floor.

Source: gen/wk2_<outfit>_<0..3>.png, renders on a white backdrop.
Output: <out>/<prefix>stand_walk_<0..3>.png on the shared 640x960 canvas.
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_v7 import hair_bbox, matte_full  # noqa: E402

ASSETS = 'pet_assets'
TAGS = (('', 'school'), ('maid_', 'maid'), ('stage_', 'stage'))
CW, CH = 640, 960
FRAMES = 4


def alpha_box(im):
    return im.getchannel('A').getbbox()


def build(pre, tag, out):
    ref = Image.open(os.path.join(ASSETS, '%sstand_normal.png' % pre)).convert('RGBA')
    rb = alpha_box(ref)
    rhb = hair_bbox(ref)
    ref_hair = rhb[2] - rhb[0]
    ref_cx = (rhb[0] + rhb[2]) // 2
    ground = rb[3]

    placed = []
    for i in range(FRAMES):
        p = os.path.join('gen', 'wk3_%s_%d.png' % (tag, i))
        if not os.path.exists(p):
            print('  missing', p)
            return False
        im = matte_full(p)
        hb = hair_bbox(im)
        hw = hb[2] - hb[0]
        if hw <= 0:
            print('  no hair bbox in', p)
            return False
        k = ref_hair / float(hw)
        if abs(k - 1.0) > 0.002:
            im = im.resize((max(1, int(round(im.width * k))),
                            max(1, int(round(im.height * k)))), Image.LANCZOS)
            hb = hair_bbox(im)
        cx = (hb[0] + hb[2]) // 2
        b = alpha_box(im)
        canvas = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
        canvas.alpha_composite(im, (ref_cx - cx, ground - b[3]))
        placed.append(canvas)

    os.makedirs(out, exist_ok=True)
    for i, im in enumerate(placed):
        dst = os.path.join(out, '%sstand_walk_%d.png' % (pre, i))
        im.save(dst)
        bb = alpha_box(im)
        print('%-7s walk_%d  bbox=%s  top=%d  h=%d  k=%.3f'
              % (pre or 'school', i, bb, bb[1], bb[3] - bb[1], k))
    return True


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'walkv2'
    want = sys.argv[2:] or [t for _, t in TAGS]
    for pre, tag in TAGS:
        if tag in want:
            build(pre, tag, out)
    print('done ->', out)


if __name__ == '__main__':
    main()
