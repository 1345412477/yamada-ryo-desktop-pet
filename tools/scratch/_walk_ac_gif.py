# -*- coding: utf-8 -*-
"""What if the walk used only the two contact frames A and C?

Produces:
  walk_AC_cycle.gif        - the bare two-frame loop (0.4 s per frame)
  walk_AC_dip.gif          - two drawings, but with a 3 px absorption dip per beat
  walk_loop_compare.gif    - three loops side by side, all 0.8 s per two steps
"""
from PIL import Image, ImageDraw, ImageFont

FONT = 'C:/Windows/Fonts/msyh.ttc'
FONTB = 'C:/Windows/Fonts/msyhbd.ttc'

A = 'walkv2/stand_walk_0.png'   # contact, right foot forward
B = 'walkv2/stand_walk_1.png'   # passing, left foot lifted
C = 'walkv2/stand_walk_2.png'   # contact, left foot forward
D = 'walkv2/stand_walk_3.png'   # passing, right foot lifted

GW, GH, SH = 250, 380, 26
H = 300
DIP_PX = 3


def cell(path):
    im = Image.open(path).convert('RGBA')
    im = im.crop(im.getbbox())
    k = (H - 10) / float(im.height)
    return im.resize((max(1, int(im.width * k)), H - 10), Image.LANCZOS)


FRAMES = {k: cell(v) for k, v in (('A', A), ('B', B), ('C', C), ('D', D))}


def panel(key, dip=0):
    canvas = Image.new('RGBA', (GW, GH))
    d = ImageDraw.Draw(canvas)
    for yy in range(GH):
        f = yy / float(GH - 1)
        d.line([(0, yy), (GW, yy)], fill=(int(248 + (223 - 248) * f),
                                          int(250 + (230 - 250) * f),
                                          int(253 + (240 - 253) * f), 255))
    im = FRAMES[key]
    canvas.alpha_composite(im, ((GW - im.width) // 2, GH - SH - im.height + 6 + dip))
    d.rectangle([0, GH - SH, GW, GH], fill=(212, 219, 230, 255))
    d.line([(0, GH - SH), (GW, GH - SH)], fill=(184, 193, 208, 255), width=2)
    return canvas


def save_gif(name, frames, dt):
    frames[0].save(name, save_all=True, append_images=frames[1:],
                   duration=dt, loop=0, optimize=True, disposal=1)
    print(name, frames[0].size, len(frames), 'frames', dt, 'ms')


def make_ac():
    save_gif('walk_AC_cycle.gif',
             [panel('A').convert('RGB'), panel('C').convert('RGB')], 400)


def make_dip():
    # two drawings only, four beats: land / absorb / land / absorb
    seq = [panel('A', 0), panel('A', DIP_PX),
           panel('C', 0), panel('C', DIP_PX)]
    save_gif('walk_AC_dip.gif', [p.convert('RGB') for p in seq], 200)


def make_compare():
    f = ImageFont.truetype(FONTB, 15)
    fs = ImageFont.truetype(FONT, 12)
    heads = [('4 帧循环（A B C D）', '每 0.2 s 一拍 · 有抬腿'),
             ('只用 A / C', '每 0.4 s 一帧 · 无抬腿'),
             ('A / C + 落地微沉', '两张图 · 每 0.2 s 一拍')]
    widths = GW * 3 + 18 * 2
    out = []
    for t in range(0, 2400, 40):
        k4 = int(t / 200.0) % 4
        k2 = int(t / 400.0) % 2
        kd = int(t / 200.0) % 4
        c4 = panel(('A', 'B', 'C', 'D')[k4])
        c2 = panel(('A', 'C')[k2])
        cd = panel(('A', 'C')[kd // 2], DIP_PX if kd % 2 else 0)
        canvas = Image.new('RGBA', (widths, GH + 52), (252, 253, 255, 255))
        for j, p in enumerate((c4, c2, cd)):
            canvas.alpha_composite(p, (j * (GW + 18), 34))
        d = ImageDraw.Draw(canvas)
        for j, (h1, h2) in enumerate(heads):
            x = j * (GW + 18)
            d.text((x + 4, 6), h1, font=f, fill=(24, 110, 88) if j == 0 else
                   (150, 74, 36) if j == 1 else (40, 78, 140))
            d.text((x + 4, GH + 38), h2, font=fs, fill=(120, 126, 138))
        out.append(canvas.convert('RGB'))
    save_gif('walk_loop_compare.gif', out, 40)


if __name__ == '__main__':
    make_ac()
    make_dip()
    make_compare()
