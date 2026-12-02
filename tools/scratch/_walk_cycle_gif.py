# -*- coding: utf-8 -*-
"""Side-by-side animated comparison: old six-beat loop vs new four-beat loop."""
from PIL import Image, ImageDraw, ImageFont

FONT = 'C:/Windows/Fonts/msyh.ttc'
FB = 'C:/Windows/Fonts/msyhbd.ttc'
OLD = ['pet_assets/stand_walk_%d.png' % i for i in range(5)]
NEW = ['walkv2/stand_walk_%d.png' % i for i in range(4)]
OLD_SEQ = (0, 1, 2, 3, 1, 4)
NEW_SEQ = (0, 1, 2, 3)
OLD_DT, NEW_DT = 133.0, 200.0
H = 300
GW, GH, SH = 250, 380, 26

bg = (248, 250, 253)


def cell(path):
    im = Image.open(path).convert('RGBA')
    im = im.crop(im.getbbox())
    k = (H - 10) / float(im.height)
    return im.resize((max(1, int(im.width * k)), H - 10), Image.LANCZOS)


OLD_C = [cell(p) for p in OLD]
NEW_C = [cell(p) for p in NEW]


def panel(frames, idx):
    canvas = Image.new('RGBA', (GW, GH))
    d = ImageDraw.Draw(canvas)
    for yy in range(GH):
        f = yy / float(GH - 1)
        d.line([(0, yy), (GW, yy)], fill=(int(248 + (223 - 248) * f),
                                          int(250 + (230 - 250) * f),
                                          int(253 + (240 - 253) * f), 255))
    im = frames[idx]
    canvas.alpha_composite(im, ((GW - im.width) // 2, GH - SH - im.height + 6))
    d.rectangle([0, GH - SH, GW, GH], fill=(212, 219, 230, 255))
    d.line([(0, GH - SH), (GW, GH - SH)], fill=(184, 193, 208, 255), width=2)
    return canvas


def main():
    ticks = list(range(0, 2400, 40))
    out = []
    f = ImageFont.truetype(FB, 16)
    fs = ImageFont.truetype(FONT, 13)
    for t in ticks:
        i_old = OLD_SEQ[int(t / OLD_DT) % len(OLD_SEQ)]
        i_new = NEW_SEQ[int(t / NEW_DT) % len(NEW_SEQ)]
        canvas = Image.new('RGBA', (GW * 2 + 18, GH + 52), (252, 253, 255, 255))
        canvas.alpha_composite(panel(OLD_C, i_old), (0, 34))
        canvas.alpha_composite(panel(NEW_C, i_new), (GW + 18, 34))
        d = ImageDraw.Draw(canvas)
        d.text((4, 6), '旧 · 5 张 / 六拍（②被重复使用）', font=f, fill=(150, 74, 36))
        d.text((GW + 22, 6), '新 · 4 张 / 四拍（左右腿交替）', font=f, fill=(24, 110, 88))
        d.text((4, GH + 38), '①→②→③→④→②→⑤', font=fs, fill=(120, 126, 138))
        d.text((GW + 22, GH + 38), 'A → B → C → D → A', font=fs, fill=(96, 104, 118))
        out.append(canvas.convert('RGB'))
    out[0].save('walk_cycle_compare.gif', save_all=True, append_images=out[1:],
                duration=40, loop=0, optimize=True, disposal=1)
    print('walk_cycle_compare.gif', out[0].size, len(out), 'frames')


if __name__ == '__main__':
    main()
