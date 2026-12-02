from PIL import Image
a = Image.open(r"tools\scratch\stand_beg_0_nograss.png").convert("RGBA")
b = Image.open(r"pet_assets\stand_beg_0.png").convert("RGBA")
box = (200, 430, 440, 660)
k = 3
ca = a.crop(box).resize(((box[2]-box[0])*k, (box[3]-box[1])*k), Image.LANCZOS)
cb = b.crop(box).resize(((box[2]-box[0])*k, (box[3]-box[1])*k), Image.LANCZOS)
bg = Image.new("RGB", (ca.width*2+16, ca.height), (238, 240, 246))
bg.paste(ca, (0, 0), ca)
bg.paste(cb, (ca.width+16, 0), cb)
bg.save(r"tools\shots\_beg_grass_cmp.png")
print(bg.size)
