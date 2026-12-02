# -*- coding: utf-8 -*-
"""放大看拨弦手与书页区域，量锚点。"""
from PIL import Image

def crop(src, box, out, scale=3):
    im = Image.open(src).convert('RGBA')
    c = im.crop(box)
    bg = Image.new('RGBA', c.size, (255, 255, 255, 255))
    bg.alpha_composite(c)
    bg = bg.resize((c.width * scale, c.height * scale), Image.LANCZOS)
    bg.save(out)
    print(out, box, c.size, 'scale', scale)

crop('pet_assets/maid_stand_guitar_0.png', (240, 690, 420, 870), '_maid_hand.png', 3)
crop('pet_assets/stand_read.png', (120, 470, 520, 700), '_book_zoom.png', 2)
