from PIL import Image
a = Image.open(r"pet_assets\stand_normal.png").convert("RGB")
b = Image.open(r"pet_assets\_orig\stand_blink_3_ghost.png").convert("RGB")
c = Image.open(r"pet_assets\stand_blink_3.png").convert("RGB")
box = (200, 300, 430, 420)
W=(box[2]-box[0])*5; H=(box[3]-box[1])*5
out = Image.new("RGB", (W, H*3+20), (255,255,255))
for i, im in enumerate([a,b,c]):
    out.paste(im.crop(box).resize((W,H), Image.LANCZOS), (0, i*(H+10)))
out.save(r"tools\shots\_brow_src3.png")
print("ok", out.size)
