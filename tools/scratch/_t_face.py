from PIL import Image, ImageDraw
box = (200, 230, 460, 380)
S = 6
a = Image.open(r"pet_assets\sit_normal.png").convert("RGB").crop(box)
b = Image.open(r"tools\shots\_stand_fix\sit_blink_1.png").convert("RGB").crop(box)
W, H = (box[2]-box[0])*S, (box[3]-box[1])*S
out = Image.new("RGB", (W*2+14, H), (255,255,255))
for i, im in enumerate([a, b]):
    out.paste(im.resize((W,H), Image.LANCZOS), (i*(W+14), 0))
out.save(r"tools\shots\_sit_face_cmp.png")
print("ok", out.size)
