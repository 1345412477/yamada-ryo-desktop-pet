from PIL import Image
W, H = 200, 300
c = Image.new("RGB", (W*6+50, H*2+20), (245,245,245))
for r, pre in enumerate(["sit", "stand"]):
    for i in range(6):
        im = Image.open(r"tools\shots\_stand_fix\%s_blink_%d.png" % (pre, i)).convert("RGBA")
        c.paste(im.resize((W,H), Image.LANCZOS).convert("RGB"), (8+i*(W+6), 10+r*(H+8)))
c.save(r"tools\shots\_preview_200.png")
print("ok", c.size)
