from PIL import Image, ImageDraw
im = Image.open(r"pet_assets\stand_beg_0.png").convert("RGBA")
box = (210, 460, 440, 680)
c = im.crop(box)
k = 3
c = c.resize((c.width*k, c.height*k), Image.LANCZOS)
bg = Image.new("RGB", c.size, (238, 240, 246))
bg.paste(c, (0, 0), c)
d = ImageDraw.Draw(bg)
for x in range(box[0]//20*20, box[2]+1, 20):
    px = (x - box[0]) * k
    d.line([(px, 0), (px, bg.height)], fill=(255, 120, 120), width=1)
    d.text((px + 2, 2), str(x), fill=(200, 60, 60))
for y in range(box[1]//20*20, box[3]+1, 20):
    py = (y - box[1]) * k
    d.line([(0, py), (bg.width, py)], fill=(120, 160, 255), width=1)
    d.text((2, py + 1), str(y), fill=(40, 80, 200))
bg.save(r"tools\shots\_beg_bowl_grid.png")
print(bg.size)
