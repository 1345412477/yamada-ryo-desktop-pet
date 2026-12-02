from PIL import Image
import os
d = r"pet_assets\_orig"
names = ["stand_blink_%d_ghost.png" % i for i in range(6)]
W, H = 300, 450
c = Image.new("RGB", (W*6+50, H+40), (250,250,250))
for i, n in enumerate(names):
    im = Image.open(os.path.join(d, n)).convert("RGBA")
    c.paste(im.resize((W,H), Image.LANCZOS).convert("RGB"), (i*(W+10), 30))
c.save(r"tools\shots\_orig_stand_blink.png")
print("ok", c.size)
