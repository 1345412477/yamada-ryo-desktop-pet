from PIL import Image
a = Image.open(r"pet_assets\sit_normal.png").convert("RGBA")
b = Image.open(r"tools\shots\_stand_fix\sit_blink_1.png").convert("RGBA")
c = Image.open(r"pet_assets\stand_normal.png").convert("RGBA")
d = Image.open(r"tools\shots\_stand_fix\stand_blink_1.png").convert("RGBA")
W, H = 420, 630
canvas = Image.new("RGB", (W*4+30, H), (255,255,255))
for i, im in enumerate([a,b,c,d]):
    canvas.paste(im.resize((W,H), Image.LANCZOS).convert("RGB"), (i*(W+10), 0))
out = r"tools\shots\_confirm_full.png"
canvas.save(out)
print("saved", canvas.size, out)
