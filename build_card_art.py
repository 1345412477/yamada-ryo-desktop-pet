# -*- coding: utf-8 -*-
"""Build the small action portraits used inside the reminder popup cards.

Source images come from the image-generation step (white background, 640x960).
This script

  1. floods the flat white backdrop away so the card's own light background
     shows through (character-internal white such as the apron stays intact,
     because only the region connected to the border is removed),
  2. trims to the visible silhouette,
  3. normalises every portrait to the same height on a common canvas, so the
     three outfits do not visibly change size when the user switches clothes.

Output: pet_assets/card_<action>_<outfit>.png
"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, 'pet_assets')
SRC = r'C:\Users\Lenovo\.workbuddy\plugins\data\mcp-miora\miora-media'

CANVAS_W, CANVAS_H = 640, 960
BODY_H = 900            # silhouette height after normalisation
MAX_W = 606

JOBS = [
    # (output name, source)
    ('card_water_school', os.path.join(SRC, 'miora_edit_image-1795095504580-0-2f7fd2a9bde9.png')),
    ('card_water_maid',   os.path.join(SRC, 'miora_edit_image-1795095556082-0-9875cf126373.png')),
    ('card_water_stage',  os.path.join(SRC, 'miora_edit_image-1795095568250-0-5c61db88e096.png')),
    # v2 (2026-11-19 23:20): arms redone as a wide Y so both hands are visible
    ('card_stand_school', os.path.join(SRC, 'miora_edit_image-1795101396585-0-fff10e015477.png')),
    ('card_stand_maid',   os.path.join(SRC, 'miora_edit_image-1795101450937-0-6271bef2a7a6.png')),
    ('card_stand_stage',  os.path.join(SRC, 'miora_edit_image-1795101466887-0-4621d4989db1.png')),
    ('card_guitar_maid',  os.path.join(SRC, 'miora_edit_image-1795095627554-0-8aecd2fc25b3.png')),
    ('card_guitar_school', os.path.join(ASSETS, 'stand_guitar_0.png')),
    ('card_guitar_stage', os.path.join(ASSETS, 'stage_stand_guitar_0.png')),
]

MAGIC = (255, 0, 255)


def drop_white_backdrop(im, thresh=42):
    """Remove the flat white background that touches the image border."""
    rgb = im.convert('RGB').copy()
    w, h = rgb.size
    seeds = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1),
             (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]
    for seed in seeds:
        px = rgb.getpixel(seed)
        if px == MAGIC:
            continue
        ImageDraw.floodfill(rgb, seed, MAGIC, thresh=thresh)
    out = im.convert('RGBA')
    px = out.load()
    for y in range(h):
        for x in range(w):
            if rgb.getpixel((x, y)) == MAGIC:
                r, g, b, _ = px[x, y]
                px[x, y] = (r, g, b, 0)
    return out


def normalise(im):
    """Trim to content, scale so the silhouette matches BODY_H, place it on a
    common canvas anchored to the bottom centre."""
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    w, h = im.size
    scale = min(BODY_H / float(h), MAX_W / float(w))
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    im = im.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new('RGBA', (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    x = (CANVAS_W - nw) // 2
    y = (CANVAS_H - nh) // 2
    canvas.alpha_composite(im, (x, y))
    return canvas


def main():
    made = []
    for name, src in JOBS:
        if not os.path.exists(src):
            print('MISSING', src)
            continue
        im = Image.open(src).convert('RGBA')
        if im.mode == 'RGBA' and im.getextrema()[3][0] == 255:
            im = drop_white_backdrop(im)      # fully opaque -> white backdrop
        out = normalise(im)
        dst = os.path.join(ASSETS, name + '.png')
        out.save(dst)
        a = out.split()[3]
        print('%-20s %s  bbox=%s  coverage=%.1f%%' % (
            name, out.size, a.getbbox(), 100.0 * sum(a.getdata()) / (255.0 * CANVAS_W * CANVAS_H)))
        made.append(dst)
    print('done', len(made))


if __name__ == '__main__':
    main()
