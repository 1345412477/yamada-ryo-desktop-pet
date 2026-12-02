from PIL import Image
a = Image.open(r"pet_assets\sit_normal.png").convert("RGB")
b = Image.open(r"tools\shots\_stand_fix\sit_blink_1.png").convert("RGB")
box = (200, 280, 430, 400)
W = (box[2]-box[0])*5; H = (box[3]-box[1])*5
c = Image.new("RGB", (W, H*2+10), (255,255,255))
c.paste(a.crop(box).resize((W,H), Image.LANCZOS), (0,0))
c.paste(b.crop(box).resize((W,H), Image.LANCZOS), (0,H+10))
c.save(r"tools\shots\_confirm_sit_eyes.png")
print("ok", c.size)
