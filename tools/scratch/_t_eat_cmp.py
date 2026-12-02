from PIL import Image
a = Image.open(r"pet_assets\stand_eat_grass_0.png").convert("RGBA")
b = Image.open(r"pet_assets\stand_eat_grass_1.png").convert("RGBA")
box = (120, 150, 520, 700)
ca, cb = a.crop(box), b.crop(box)
k = 2
ca = ca.resize((ca.width*k, ca.height*k), Image.LANCZOS)
cb = cb.resize((cb.width*k, cb.height*k), Image.LANCZOS)
bg = Image.new("RGB", (ca.width*2+20, ca.height), (232, 236, 244))
bg.paste(ca, (0, 0), ca)
bg.paste(cb, (ca.width+20, 0), cb)
bg.save(r"tools\shots\_eat_head_cmp.png")
print(bg.size)
