# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw
im = Image.open('pet_assets/maid_stand_read.png').convert('RGB')
box = (240, 520, 400, 680)
c = im.crop(box).resize(((box[2]-box[0])*4, (box[3]-box[1])*4), Image.NEAREST)
d = ImageDraw.Draw(c)
for x in range(240, 401, 10):
    px = (x-240)*4
    d.line([(px,0),(px,c.height)], fill=(255,0,0) if x%50==0 else (255,160,160), width=1)
    if x % 50 == 0:
        d.text((px+2, 2), str(x), fill=(200,0,0))
for y in range(520, 681, 10):
    py = (y-520)*4
    d.line([(0,py),(c.width,py)], fill=(0,0,255) if y%50==0 else (150,150,255), width=1)
    if y % 50 == 0:
        d.text((2, py+2), str(y), fill=(0,0,200))
c.save('_grid_maid2.png')
print(c.size)
