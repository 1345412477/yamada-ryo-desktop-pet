from PIL import Image, ImageDraw
for tag, p, box in [("sit", r"tools\shots\_stand_fix\sit_blink_1.png", (312, 286, 420, 352)),
                    ("stand", r"tools\shots\_stand_fix\stand_blink_1.png", (312, 308, 420, 374))]:
    im = Image.open(p).convert("RGB").crop(box)
    S = 9
    im = im.resize((im.width*S, im.height*S), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    for y in range(box[1], box[3], 4):
        yy = (y-box[1])*S
        d.line([(0,yy),(im.width,yy)], fill=(255,0,0) if y%20==0 else (255,180,180), width=1)
        d.text((2,yy+1), str(y), fill=(200,0,0))
    im.save(r"tools\shots\_grid_%s.png" % tag)
    print(tag, im.size)
