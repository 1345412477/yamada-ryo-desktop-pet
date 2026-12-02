import os
import numpy as np
from PIL import Image, ImageDraw
D = r"E:\WorkBuddy\2026-11-19-09-50-35\tools\shots"
BOX = (51, 88, 151, 164)
def load(e, i):
    return Image.open(os.path.join(D, "_blinkfix2_" + e, "%02d.png" % i)).convert("RGBA")
for e in ("happy", "sleepy"):
    idxs = list(range(0, 16))
    S = 3
    w = (BOX[2]-BOX[0])*S; h = (BOX[3]-BOX[1])*S
    cols = 8; rows = 2
    out = Image.new("RGB", (cols*w + 8*(cols+1), rows*(h+22) + 8), (255,255,255))
    d = ImageDraw.Draw(out)
    for k, i in enumerate(idxs):
        c = load(e, i).crop(BOX).resize((w, h), Image.LANCZOS)
        bg = Image.new("RGBA", (w, h), (250,250,252,255)); bg.alpha_composite(c)
        cx = 8 + (k % cols) * (w + 8); cy = 8 + (k // cols) * (h + 22)
        out.paste(bg.convert("RGB"), (cx, cy + 16))
        d.text((cx + 3, cy + 2), "f%02d" % i, fill=(20,20,20))
    out.save(os.path.join(D, "_blinkfix2_grid_%s.png" % e))
    print(e, out.size)
