# -*- coding: utf-8 -*-
"""Build the action-pose sprite frames (drink / read / music / game).

Two sources, one normalisation step:

* drink  <- pet_assets/card_water_<outfit>.png, the popup portrait that already
            shows the same character full-body on a clean transparent canvas.
* read / music / game <- gen/<prefix>stand_<name>.png, raw AI renders on a white
            backdrop.

Every frame is matched to the approved standing sprite the same way the
expression frames were: scale so the blue hair is exactly as wide as the
reference, then translate so both hair boxes share a top-left corner. That keeps
the character's head at the same size and spot, so switching actions never makes
the head jump.
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_v7 import hair_bbox, matte_full  # noqa: E402

OUT = 'pet_assets'
CARD_SUFFIX = {'': 'school', 'maid_': 'maid', 'stage_': 'stage'}
NAMES = ('drink', 'read', 'music', 'game', 'guitar_0')
CW, CH = 640, 960
GUITAR_CANVAS = (860, 1100)


def align_by_body(ref, ref_hb, img, size=(CW, CH)):
    """Match an action pose to the standing sprite by BODY, not by head width.

    The standing sprites and the popup portraits have slightly different head-to-
    body ratios, so scaling on hair width alone makes the portrait ~5% too tall
    and the shoes get clipped by the canvas. Instead:
      * scale so the opaque content is exactly as tall as the reference,
      * centre on the blue-hair bbox (a prop held in one hand cannot drag it off),
      * sit the feet on the same baseline as the reference.
    """
    ra = ref.getchannel('A').getbbox()
    ia = img.getchannel('A').getbbox()
    ref_h = ra[3] - ra[1]
    k = ref_h / float(max(1, ia[3] - ia[1]))
    if abs(k - 1.0) > 0.004:
        img = img.resize((max(1, int(round(img.width * k))),
                          max(1, int(round(img.height * k)))), Image.LANCZOS)
        ia = img.getchannel('A').getbbox()
    hb = hair_bbox(img)
    ref_cx = (ref_hb[0] + ref_hb[2]) // 2
    cx = (hb[0] + hb[2]) // 2
    canvas = Image.new('RGBA', size, (0, 0, 0, 0))
    canvas.alpha_composite(img, (ref_cx - cx, ra[3] - ia[3]))
    return canvas


def source_for(pre, name):
    """(path, needs_matte) for one outfit/action pair, or None if missing."""
    if name == 'drink':
        p = os.path.join(OUT, 'card_water_%s.png' % CARD_SUFFIX[pre])
        return (p, False) if os.path.exists(p) else None
    if name == 'guitar_0':                     # only the maid outfit needs this
        p = os.path.join(OUT, 'card_guitar_%s.png' % CARD_SUFFIX[pre])
        return (p, False) if os.path.exists(p) else None
    p = os.path.join('gen', '%sstand_%s.png' % (pre, name))
    return (p, True) if os.path.exists(p) else None


def main():
    only = sys.argv[1:] or list(NAMES)
    for pre in ('', 'maid_', 'stage_'):
        normal = Image.open(os.path.join(OUT, '%sstand_normal.png' % pre)).convert('RGBA')
        ref_hb = hair_bbox(normal)
        for name in only:
            if name == 'guitar_0' and pre != 'maid_':
                continue                       # school / stage already ship 2 frames
            src = source_for(pre, name)
            if src is None:
                print('  missing %-6s %-8s skipped' % (pre or 'school', name))
                continue
            path, need_matte = src
            img = matte_full(path) if need_matte else Image.open(path).convert('RGBA')
            if name == 'guitar_0':
                # bass poses live on the wider 860x1100 canvas and are scaled
                # against the existing bass frame, so the character keeps the same
                # on-screen size as the other outfits while strumming
                gref = Image.open(os.path.join(OUT, 'stand_guitar_0.png')).convert('RGBA')
                placed = align_by_body(gref, hair_bbox(gref), img, GUITAR_CANVAS)
            else:
                placed = align_by_body(normal, ref_hb, img)
            dst = os.path.join(OUT, '%sstand_%s.png' % (pre, name))
            placed.save(dst)
            bb = placed.getchannel('A').getbbox()
            print('%-7s %-8s size=%s alpha=%s h=%d' %
                  (pre or 'school', name, placed.size, bb, bb[3] - bb[1]))
    print('done')


if __name__ == '__main__':
    main()
