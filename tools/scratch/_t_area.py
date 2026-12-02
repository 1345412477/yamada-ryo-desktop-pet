from PIL import Image, ImageDraw
box = (150, 200, 470, 420)
S = 5
a = Image.open(r"pet_assets\sit_normal.png").convert("RGB").crop(box)
b = Image.open(r"tools\shots\_stand_fix\sit_blink_1.png").convert("RGB").crop(box)
W, H = (box[2]-box[0])*S, (box[3]-box[1])*S
out = Image.new("RGB", (W*2+16, H), (255,255,255))
for i, im in enumerate([a, b]):
    im = im.resize((W,H), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    if i == 1:
        d.rectangle([(176-box[0])*S, (305-box[1])*S, (415-box[0])*S, (377-box[1])*S], outline=(255,0,0), width=3)
    for y in range(200, 420, 20):
        yy = (y-box[1])*S
        d.line([(0,yy),(W,yy)], fill=(255,200,200), width=1)
        d.text((2,yy+1), str(y), fill=(200,0,0))
    out.paste(im, (i*(W+16), 0))
out.save(r"tools\shots\_changed_area.png")
print("ok", out.size)
