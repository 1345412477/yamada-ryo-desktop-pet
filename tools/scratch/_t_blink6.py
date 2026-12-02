from PIL import Image, ImageDraw
import os
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35\pet_assets"
frames = ["stand_normal"] + ["stand_blink_%d" % i for i in range(6)]
box = (180, 280, 430, 420)   # 眼眉区
k = 2
tiles = []
for nm in frames:
    p = os.path.join(ROOT, nm + ".png")
    if not os.path.exists(p):
        continue
    im = Image.open(p).convert("RGBA").crop(box)
    im = im.resize((im.width*k, im.height*k), Image.LANCZOS)
    t = Image.new("RGB", (im.width, im.height + 26), (232, 236, 244))
    t.paste(im, (0, 26), im)
    ImageDraw.Draw(t).text((6, 6), nm.replace("stand_", ""), fill=(30, 40, 60))
    tiles.append(t)
w, h = tiles[0].size
sheet = Image.new("RGB", (w*len(tiles) + 8*(len(tiles)-1), h), (255, 255, 255))
for i, t in enumerate(tiles):
    sheet.paste(t, (i*(w+8), 0))
sheet.save(r"E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_blink6.png")
print(sheet.size, len(tiles))
