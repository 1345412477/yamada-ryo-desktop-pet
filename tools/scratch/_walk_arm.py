# -*- coding: utf-8 -*-
"""Align the two contact frames that carry the arm swing, then build previews.

Source: gen/wk6_school_<0..1>.png (white backdrop)
Output: walkv6/stand_walk_<0..1>.png on the shared 640x960 canvas
        walk_AC_arm.gif          two-frame loop, 0.4 s per frame
        walk_arm_compare.gif     no-arm A/C | arm A/C | arm A/C + dip
"""
import os

from PIL import Image, ImageDraw, ImageFont

from build_walk4 import alpha_box  # noqa: E402  (same helpers)
from build_v7 import hair_bbox, matte_full  # noqa: E402

CW, CH = 640, 960
REF = 'pet_assets/stand_normal.png'
SRC = ['gen/wk12_school_0.png', 'gen/wk8_school_1.png']
OUT = 'walkv10'
GW, GH, SH = 250, 380, 26
H = 300
DIP = 3
FONT = 'C:/Windows/Fonts/msyh.ttc'
FONTB = 'C:/Windows/Fonts/msyhbd.ttc'


def build():
    ref = Image.open(REF).convert('RGBA')
    rb = alpha_box(ref)
    rhb = hair_bbox(ref)
    ref_hair = rhb[2] - rhb[0]
    ref_cx = (rhb[0] + rhb[2]) // 2
    ground = rb[3]
    os.makedirs(OUT, exist_ok=True)
    out = []
    for i, p in enumerate(SRC):
        im = matte_full(p)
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
        dst = os.path.join(OUT, 'stand_walk_%d.png' % i)
        canvas.save(dst)
        bb = alpha_box(canvas)
        print('%s  top=%d  h=%d  k=%.3f' % (dst, bb[1], bb[3] - bb[1], k))
        out.append(canvas)
    return out


def cell(path):
    im = Image.open(path).convert('RGBA')
    im = im.crop(im.getbbox())
    k = (H - 10) / float(im.height)
    return im.resize((max(1, int(im.width * k)), H - 10), Image.LANCZOS)


def panel(im, dip=0):
    canvas = Image.new('RGBA', (GW, GH))
    d = ImageDraw.Draw(canvas)
    for yy in range(GH):
        f = yy / float(GH - 1)
        d.line([(0, yy), (GW, yy)], fill=(int(248 + (223 - 248) * f),
                                          int(250 + (230 - 250) * f),
                                          int(253 + (240 - 253) * f), 255))
    canvas.alpha_composite(im, ((GW - im.width) // 2, GH - SH - im.height + 6 + dip))
    d.rectangle([0, GH - SH, GW, GH], fill=(212, 219, 230, 255))
    d.line([(0, GH - SH), (GW, GH - SH)], fill=(184, 193, 208, 255), width=2)
    return canvas


def save(name, frames, dt):
    frames[0].save(name, save_all=True, append_images=frames[1:],
                   duration=dt, loop=0, optimize=True, disposal=1)
    print(name, frames[0].size, len(frames), 'frames')


def gifs():
    arm = [cell(os.path.join(OUT, 'stand_walk_%d.png' % i)) for i in range(2)]
    old = [cell('walkv2/stand_walk_%d.png' % i) for i in (0, 2)]

    save('walk_AC_final.gif', [panel(p).convert('RGB') for p in arm], 400)

    f = ImageFont.truetype(FONTB, 13)
    fs = ImageFont.truetype(FONT, 11)
    heads = [('之前：双臂垂放', 'A → C'),
             ('现在：单臂前摆', 'A → B'),
             ('加落地微沉', '每拍 3px')]
    W = GW * 3 + 36
    out = []
    for t in range(0, 2400, 50):
        k = int(t / 400.0) % 2
        cols = [panel(old[k]), panel(arm[k]),
                panel(arm[k], DIP if (int(t / 200.0) % 2) else 0)]
        c = Image.new('RGBA', (W, GH + 64), (252, 253, 255, 255))
        for j, p in enumerate(cols):
            c.alpha_composite(p, (j * (GW + 18), 32))
        d = ImageDraw.Draw(c)
        for j, (h1, h2) in enumerate(heads):
            x = j * (GW + 18)
            d.text((x + 4, 6), h1, font=f,
                   fill=(24, 110, 88) if j == 1 else (120, 126, 138))
            d.text((x + 4, GH + 40), h2, font=fs, fill=(120, 126, 138))
        out.append(c.convert('RGB'))
    save('walk_arm_compare_final.gif', out, 50)


if __name__ == '__main__':
    build()
    gifs()
