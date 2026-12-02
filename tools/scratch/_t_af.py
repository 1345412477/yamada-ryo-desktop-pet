from PIL import Image
names = [("eat_grass", 2), ("question", 2)]
W, H = 300, 450
c = Image.new("RGB", (W*4+50, H), (120,140,160))
i = 0
for n, k in names:
    for f in range(k):
        im = Image.open(r"pet_assets\%s_%d.png" % (n, f)).convert("RGBA").resize((W,H), Image.LANCZOS)
        bg = Image.new("RGB", (W,H), (120,140,160))
        bg.paste(im, (0,0), im)
        c.paste(bg, (i*(W+10), 0)); i += 1
c.save(r"tools\shots\_act_frames.png")
print("ok")
