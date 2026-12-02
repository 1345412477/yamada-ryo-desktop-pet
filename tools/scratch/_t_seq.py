from PIL import Image
import os
d = r"tools\shots\_stand_fix"
W, H = 260, 390
c = Image.new("RGB", (W*6+60, H*2+50), (252,252,252))
for r, pre in enumerate(["sit", "stand"]):
    for i in range(6):
        im = Image.open(os.path.join(d, "%s_blink_%d.png" % (pre, i))).convert("RGBA")
        c.paste(im.resize((W,H), Image.LANCZOS).convert("RGB"), (10+i*(W+8), 30+r*(H+18)))
c.save(r"tools\shots\_confirm_seq.png")
print("ok", c.size)
