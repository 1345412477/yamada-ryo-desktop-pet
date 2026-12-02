# -*- coding: utf-8 -*-
"""Compose the new micro-expression frames from the raw AI renders in gen/.

The AI renders are full-body images on a white backdrop whose character sits a few
pixels off the approved sprite. For every outfit this script

  1. floods the white backdrop away (same matte as build_v7),
  2. scales the render so the blue hair is exactly as wide as the standing frame,
  3. translates it so both hair boxes share a top-left corner,
  4. writes pet_assets/<prefix>stand_<label>.png on the shared 640x960 canvas.

Only the requested labels are touched; every other frame stays byte-identical.
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_v7 import align_by_head, hair_bbox, matte_full  # noqa: E402

OUT = 'pet_assets'
# prefix, labels to (re)compose
JOBS = {
    '': ['angry', 'bored', 'drowsy', 'happy'],
    'maid_': ['angry', 'bored', 'drowsy', 'happy'],
    'stage_': ['angry', 'bored', 'drowsy', 'happy', 'sleepy', 'speechless'],
}


def main():
    for pre, labels in JOBS.items():
        normal = Image.open(os.path.join(OUT, f'{pre}stand_normal.png')).convert('RGBA')
        ref_hb = hair_bbox(normal)
        for lab in labels:
            src = os.path.join('gen', f'{pre}stand_{lab}.png')
            if not os.path.exists(src):
                print(f'  missing {src}, skipped')
                continue
            placed = align_by_head(normal, ref_hb, matte_full(src))
            placed.save(os.path.join(OUT, f'{pre}stand_{lab}.png'))
            bb = placed.getchannel('A').getbbox()
            print(f'{pre or "school:":7s}{lab:11s} bbox={bb}')
    print('done')


if __name__ == '__main__':
    main()
