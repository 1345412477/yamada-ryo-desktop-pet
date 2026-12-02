# -*- coding: utf-8 -*-
"""Preview: three outfits x two walk frames (gif + static sheet)."""
from PIL import Image, ImageDraw, ImageFont

GW, GH = 240, 380
H, DIP = 300, 3
FB = 'C:/Windows/Fonts/msyhbd.ttc'
FR = 'C:/Windows/Fonts/msyh.ttc'
OUTFITS = [('校服', 'stand_walk'), ('女仆装', 'maid_stand_walk'), ('演出服', 'stage_stand_walk')]


def cell(p):
    im = Image.open(p).convert('RGBA')
    im = im.crop(im.getbbox())
    k = (H - 10) / float(im.height)
    return im.resize((max(1, int(im.width * k)), H - 10), Image.LANCZOS)


def panel(im, dip=0):
    c = Image.new('RGBA', (GW, GH))
    d = ImageDraw.Draw(c)
    for yy in range(GH):
        f = yy / float(GH - 1)
        d.line([(0, yy), (GW, yy)], fill=(int(248 + (226 - 248) * f),
                                          int(250 + (233 - 250) * f),
                                          int(253 + (243 - 253) * f), 255))
    c.alpha_composite(im, ((GW - im.width) // 2, GH - 34 - im.height + 6 + dip))
    return c


def gif():
    step, fm = 50, 400
    seq = []
    for t in range(0, fm * 2, step):
        k = int(t / fm) % 2
        p = (t % fm) / float(fm)
        seq.append((k, round(DIP * max(0.0, 1.0 - p / 0.55))))
    cols = [[cell('pet_assets/%s_%d.png' % (pre, i)) for i in range(2)]
            for _, pre in OUTFITS]
    gap = 24
    W = GW * 3 + gap * 4
    frames = []
    fb = ImageFont.truetype(FB, 15)
    fs = ImageFont.truetype(FR, 12)
    for k, d in seq:
        c = Image.new('RGBA', (W, GH + 52), (252, 253, 255, 255))
        dr = ImageDraw.Draw(c)
        for j, (name, _) in enumerate(OUTFITS):
            x = gap + j * (GW + gap)
            c.alpha_composite(panel(cols[j][k], d), (x, 30))
            dr.text((x + 4, 6), name, font=fb, fill=(26, 32, 42))
            dr.text((x + 4, GH + 34), 'A 左脚在前' if k == 0 else 'B 右脚在前',
                    font=fs, fill=(120, 126, 138))
        frames.append(c.convert('RGB'))
    frames[0].save('walk_three_outfits.gif', save_all=True, append_images=frames[1:],
                   duration=step, loop=0, optimize=True, disposal=1)
    print('gif', frames[0].size, len(frames))


def sheet():
    cw, ch, pad = 196, 404, 10
    W = cw * 6 + pad * 7
    Hh = ch + 76
    img = Image.new('RGB', (W, Hh), (250, 251, 253))
    d = ImageDraw.Draw(img)
    fb = ImageFont.truetype(FB, 15)
    fs = ImageFont.truetype(FR, 12)
    for j, (name, prefix) in enumerate(OUTFITS):
        for i in range(2):
            idx = j * 2 + i
            x = pad + idx * (cw + pad)
            im = Image.open('pet_assets/%s_%d.png' % (prefix, i)).convert('RGBA')
            im = im.crop(im.getbbox())
            k = min((cw - 8) / float(im.width), (ch - 8) / float(im.height))
            im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))),
                           Image.LANCZOS)
            img.paste(im, (x + (cw - im.width) // 2, 8 + (ch - 8 - im.height)), im)
            d.rectangle([x, 8, x + cw, 8 + ch - 8], outline=(228, 232, 240))
            d.text((x + 4, 8 + ch - 2), 'A 左脚在前' if i == 0 else 'B 右脚在前',
                   font=fs, fill=(110, 118, 130))
        d.text((pad + j * 2 * (cw + pad) + 4, Hh - 26), name, font=fb, fill=(26, 32, 42))
    img.save('walk_three_outfits_pairs.png')
    print('png', img.size)


if __name__ == '__main__':
    gif()
    sheet()
