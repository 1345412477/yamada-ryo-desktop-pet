from PIL import Image
a = Image.open(r"pet_assets\sit_normal.png").convert("RGB")
b = Image.open(r"tools\shots\_stand_fix\sit_blink_1.png").convert("RGB")
box = (310, 270, 420, 350)
W=(box[2]-box[0])*8; H=(box[3]-box[1])*8
out = Image.new("RGB", (W, H*2+12), (255,255,255))
out.paste(a.crop(box).resize((W,H), Image.LANCZOS), (0,0))
out.paste(b.crop(box).resize((W,H), Image.LANCZOS), (0,H+12))
out.save(r"tools\shots\_brow_zoom.png")
print("ok", out.size)
