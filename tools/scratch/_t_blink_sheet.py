from PIL import Image, ImageDraw
import os
out = r"tools\shots\_blink_happy"
pick = ["00", "04", "08", "12", "16", "20"]
tiles = []
box = (25, 35, 175, 150)
k = 3
for p in pick:
    im = Image.open(os.path.join(out, p + ".png")).convert("RGBA").crop(box)
    im = im.resize((im.width*k, im.height*k), Image.LANCZOS)
    t = Image.new("RGB", (im.width, im.height + 24), (232, 236, 244))
    t.paste(im, (0, 24), im)
    ImageDraw.Draw(t).text((6, 6), p, fill=(30, 40, 60))
    tiles.append(t)
w, h = tiles[0].size
sheet = Image.new("RGB", (w*len(tiles) + 6*(len(tiles)-1), h), (255, 255, 255))
for i, t in enumerate(tiles):
    sheet.paste(t, (i*(w+6), 0))
sheet.save(r"tools\shots\_blink_happy_sheet.png")
print(sheet.size)
