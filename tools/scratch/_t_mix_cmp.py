import numpy as np
from PIL import Image, ImageDraw
A = Image.open(r"tools\shots\_play_old\025.png").convert("RGBA")
B = Image.open(r"tools\shots\_play_seq\025.png").convert("RGBA")
def crop(im):
    a = np.array(im)[..., 3]
    ys, xs = np.where(a > 60)
    return im.crop((xs.min()-8, ys.min()-8, xs.max()+8, ys.max()+8))
a, b = crop(A), crop(B)
S = 2
a = a.resize((a.width*S, a.height*S), Image.LANCZOS)
b = b.resize((b.width*S, b.height*S), Image.LANCZOS)
pad, top = 12, 34
W = a.width + b.width + pad*3
H = max(a.height, b.height) + top + pad
out = Image.new("RGBA", (W, H), (247, 247, 249, 255))
out.alpha_composite(a, (pad, top))
out.alpha_composite(b, (pad*2 + a.width, top))
d = ImageDraw.Draw(out)
d.text((pad+6, 10), "BEFORE  add-blend  (washed out)", fill=(180, 40, 40, 255))
d.text((pad*2+a.width+6, 10), "AFTER  premultiplied lerp", fill=(30, 110, 60, 255))
out.convert("RGB").save(r"tools\shots\_mix_cmp.png")
print("ok", out.size)
