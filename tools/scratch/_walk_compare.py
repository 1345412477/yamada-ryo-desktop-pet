# -*- coding: utf-8 -*-
"""Old-vs-new walking comparison sheet + looping GIF."""
from PIL import Image, ImageDraw, ImageFont

W = 1150
PAD = 30
FONT = 'C:/Windows/Fonts/msyh.ttc'
FONTB = 'C:/Windows/Fonts/msyhbd.ttc'
BG = (252, 253, 255)

OLD = ['pet_assets/stand_walk_%d.png' % i for i in range(5)]
NEW = ['walkv2/stand_walk_%d.png' % i for i in range(4)]
OLD_LAB = ['① 接触 A', '② 下降', '③ 过渡 A', '④ 接触 B', '⑤ 过渡 B']
NEW_LAB = ['A 接触｜右脚在前', 'B 过渡｜左脚抬起', 'C 接触｜左脚在前', 'D 过渡｜右脚抬起']
OLD_ORDER = ('旧拍序  ① → ② → ③ → ④ → ② → ⑤ → ①    '
             '问题：④ 之后又回到 ②，同一张“下降”被两个方向的步态共用，左右腿接不上')
NEW_ORDER = ('新拍序  A → B → C → D → A    '
             '每 2 拍走一步；落地 → 另一只脚抬起摆过中线 → 换边落地，左右腿每一步都真正交替')


def fit(path, h):
    im = Image.open(path).convert('RGBA')
    im = im.crop(im.getbbox())
    k = h / float(im.height)
    return im.resize((max(1, int(im.width * k)), h), Image.LANCZOS)


def row(img, draw, y, paths, labels, head, note, cell_h):
    fb = ImageFont.truetype(FONTB, 21)
    fl = ImageFont.truetype(FONT, 16)
    fn = ImageFont.truetype(FONT, 15)
    draw.text((PAD, y), head, font=fb, fill=(28, 34, 44))
    y += 36
    n = len(paths)
    gap = 20
    cw = (W - PAD * 2 - gap * (n - 1)) // n
    for i, p in enumerate(paths):
        x0 = PAD + i * (cw + gap)
        draw.rounded_rectangle([x0, y, x0 + cw, y + cell_h + 6], radius=14, fill=(243, 246, 251))
        im = fit(p, cell_h - 16)
        img.alpha_composite(im, (x0 + (cw - im.width) // 2, y + 8))
        tw = draw.textlength(labels[i], font=fl)
        draw.text((x0 + (cw - tw) / 2, y + cell_h + 12), labels[i], font=fl, fill=(58, 66, 80))
    y += cell_h + 44
    draw.text((PAD, y), note, font=fn, fill=(150, 78, 40))
    return y + 34


def main():
    cell_h = 320
    img = Image.new('RGBA', (W, 1160), BG + (255,))
    draw = ImageDraw.Draw(img)
    ft = ImageFont.truetype(FONTB, 32)
    fs = ImageFont.truetype(FONT, 16)
    draw.text((PAD, 24), '行走姿势对比', font=ft, fill=(18, 22, 30))
    draw.text((PAD, 70), '同一张站立图重新绘制：旧版 5 张 / 六拍  与  新版 4 张 / 四拍（无镜像、无重复帧、每帧独立重画）',
              font=fs, fill=(110, 118, 130))
    y = 112
    y = row(img, draw, y, OLD, OLD_LAB, '旧版（5 张图，六拍循环）', OLD_ORDER, cell_h)
    y += 14
    draw.line([(PAD, y), (W - PAD, y)], fill=(228, 232, 240), width=1)
    y += 22
    row(img, draw, y, NEW, NEW_LAB, '新版（4 张图，四拍循环）', NEW_ORDER, cell_h)
    img.convert('RGB').save('walk_compare.png')
    print('walk_compare.png', img.size)

    gw, gh, sh = 300, 460, 34
    frames = []
    for i in range(4):
        im = Image.open(NEW[i]).convert('RGBA')
        im = im.crop(im.getbbox())
        k = (gh - sh - 10) / float(im.height)
        im = im.resize((max(1, int(im.width * k)), gh - sh - 10), Image.LANCZOS)
        canvas = Image.new('RGBA', (gw, gh))
        d = ImageDraw.Draw(canvas)
        for yy in range(gh):
            f = yy / float(gh - 1)
            d.line([(0, yy), (gw, yy)], fill=(int(247 + (224 - 247) * f),
                                              int(249 + (231 - 249) * f),
                                              int(253 + (240 - 253) * f), 255))
        canvas.alpha_composite(im, ((gw - im.width) // 2, gh - sh - im.height))
        d.rectangle([0, gh - sh, gw, gh], fill=(213, 220, 231, 255))
        d.line([(0, gh - sh), (gw, gh - sh)], fill=(186, 195, 209, 255), width=2)
        frames.append(canvas.convert('RGB'))
    frames[0].save('walk_v2_cycle.gif', save_all=True, append_images=frames[1:],
                   duration=200, loop=0, optimize=True, disposal=2)
    print('walk_v2_cycle.gif ok')


if __name__ == '__main__':
    main()
