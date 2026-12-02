from PIL import Image
names = [r"pet_assets\stand_normal.png", r"pet_assets\eat_grass_0.png", r"pet_assets\question_0.png"]
W, H = 320, 480
c = Image.new("RGB", (W*3+30, H), (245,245,245))
for i, p in enumerate(names):
    im = Image.open(p).convert("RGBA").resize((W,H), Image.LANCZOS)
    bg = Image.new("RGB", (W,H), (245,245,245))
    bg.paste(im, (0,0), im)
    c.paste(bg, (i*(W+10), 0))
c.save(r"tools\shots\_new_actions.png")
print("ok")
