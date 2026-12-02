from PIL import Image, ImageDraw
pairs = [("sit", r"pet_assets\sit_normal.png", r"tools\shots\_stand_fix\sit_blink_1.png"),
         ("stand", r"pet_assets\stand_normal.png", r"tools\shots\_stand_fix\stand_blink_1.png")]
box = (290, 160, 430, 260)
S = 8
for tag, pa, pb in pairs:
    a = Image.open(pa).convert("RGB").crop(box)
    b = Image.open(pb).convert("RGB").crop(box)
    W, H = (box[2]-box[0])*S, (box[3]-box[1])*S
    out = Image.new("RGB", (W, H*2+14), (255,255,255))
    for i, im in enumerate([a, b]):
        im = im.resize((W,H), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        for y in range(box[1], box[3], 10):
            yy = (y-box[1])*S
            d.line([(0,yy),(W,yy)], fill=(255,150,150), width=1)
            d.text((2,yy+1), str(y), fill=(200,0,0))
        out.paste(im, (0, i*(H+14)))
    out.save(r"tools\shots\_brow200_%s.png" % tag)
    print(tag, out.size)
