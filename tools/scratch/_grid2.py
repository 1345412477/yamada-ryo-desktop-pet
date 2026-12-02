# -*- coding: utf-8 -*-
"""高倍网格：量女仆装看书立绘里书页纸面的精确边界。"""
from PIL import Image, ImageDraw

def grid(src, box, out, scale, step=20):
    im = Image.open(src).convert('RGBA')
    c = im.crop(box)
    bg = Image.new('RGBA', c.size, (250, 250, 250, 255))
    bg.alpha_composite(c)
    big = bg.resize((c.width * scale, c.height * scale), Image.LANCZOS).convert('RGB')
    d = ImageDraw.Draw(big)
    x0, y0 = box[0], box[1]
    for sx in range(x0 - x0 % step, box[2], step):
        px = (sx - x0) * scale
        d.line([(px, 0), (px, big.height)], fill=(220, 40, 60), width=1)
        d.text((px + 2, 1), str(sx), fill=(180, 20, 40))
    for sy in range(y0 - y0 % step, box[3], step):
        py = (sy - y0) * scale
        d.line([(0, py), (big.width, py)], fill=(30, 110, 220), width=1)
        d.text((1, py + 1), str(sy), fill=(20, 80, 180))
    big.save(out)
    print(out, big.size)

grid('pet_assets/maid_stand_read.png', (140, 490, 480, 680), '_grid_maid_book.png', 4)
grid('pet_assets/stand_read.png', (150, 480, 430, 580), '_grid_stand_book.png', 5)
