# -*- coding: utf-8 -*-
"""Build the walking frames of the classic five-pose walk cycle.

Poses (one outfit, five drawings, six-beat loop):
    0 contact A   right leg forward, left arm forward
    1 down        weight lowest, support knee bent
    2 passing A   left leg lifted and carried past the midline
    3 contact B   left leg forward, right arm forward
    4 passing B   right leg lifted and carried past the midline
Loop order: 0, 1, 2, 3, 1, 4

Alignment matters more than scaling here. Every frame is matched to the
standing sprite by HAIR WIDTH (a stable scale cue that does not change with the
pose), then laid on the canvas with the lowest opaque pixel on the shared ground
line. That keeps the foot on the floor and lets the head rise and fall the way a
real gait does: the contact frames are the lowest, the passing frames the
highest. Scaling each frame to the standing HEIGHT (the old behaviour) cancels
exactly that bob, and stretching a lifted-leg frame makes the whole character
grow.

Source: gen/wk_<outfit>_<0..4>.png, raw renders on a white backdrop.
Output: pet_assets/<prefix>stand_walk_<0..4>.png on the shared 640x960 canvas.
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_v7 import hair_bbox, matte_full  # noqa: E402

OUT = 'pet_assets'
TAGS = (('', 'school'), ('maid_', 'maid'), ('stage_', 'stage'))
CW, CH = 640, 960
FRAMES = 5


def alpha_box(im):
    return im.getchannel('A').getbbox()


def build(pre, tag):
    ref = Image.open(os.path.join(OUT, '%sstand_normal.png' % pre)).convert('RGBA')
    rb = alpha_box(ref)
    rhb = hair_bbox(ref)
    ref_hair = rhb[2] - rhb[0]
    ref_cx = (rhb[0] + rhb[2]) // 2
    ground = rb[3]                      # standing foot line

    placed = []
    for i in range(FRAMES):
        p = os.path.join('gen', 'wk_%s_%d.png' % (tag, i))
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

    for i, im in enumerate(placed):
        dst = os.path.join(OUT, '%sstand_walk_%d.png' % (pre, i))
        im.save(dst)
        bb = alpha_box(im)
        print('%-7s walk_%d  bbox=%s  h=%d  k=%.3f'
              % (pre or 'school', i, bb, bb[3] - bb[1], k))
    return True


def main():
    want = sys.argv[1:] or [t for _, t in TAGS]
    for pre, tag in TAGS:
        if tag in want:
            build(pre, tag)
    print('done')


if __name__ == '__main__':
    main()
