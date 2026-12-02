import numpy as np
from PIL import Image, ImageDraw, ImageFilter
A = r"pet_assets\stand_%s.png"
BOX = (166, 286, 434, 394)   # 双眼+鼻梁，与 blink_0/blink_3 差异区对齐

def feather(size, pad=7):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    dx = np.minimum(xx, w - 1 - xx)
    dy = np.minimum(yy, h - 1 - yy)
    d = np.minimum(dx, dy).astype(np.float32)
    a = np.clip(d / pad, 0.0, 1.0)
    return Image.fromarray((a * 255).astype(np.uint8), "L")

src = Image.open(A % "blink_3").convert("RGBA")
crop = src.crop(BOX)
m = feather(crop.size, 7)

def make(expr, out_name):
    dst = Image.open(A % expr).convert("RGBA")
    dst.paste(crop, (BOX[0], BOX[1]), m)
    dst.save(r"pet_assets\%s" % out_name)
    return dst

h = make("happy", "stand_happy_blink_3.png")
s = make("sleepy", "stand_sleepy_blink_3.png")

# 对比图
box = (150, 250, 450, 470); S = 2
tiles = [("happy 睁眼", Image.open(A % "happy").convert("RGBA")),
         ("happy 闭眼", h),
         ("sleepy 睁眼", Image.open(A % "sleepy").convert("RGBA")),
         ("sleepy 闭眼", s)]
pad, top = 10, 30
ts = []
for n, im in tiles:
    c = im.crop(box); c = c.resize((c.width*S, c.height*S), Image.LANCZOS)
    bg = Image.new("RGBA", c.size, (250, 250, 252, 255)); bg.alpha_composite(c)
    ts.append((n, bg))
W = pad + (ts[0][1].width + pad) * len(ts)
H = ts[0][1].height + top + pad
out = Image.new("RGB", (W, H), (255, 255, 255))
d = ImageDraw.Draw(out)
for i, (n, t) in enumerate(ts):
    x = pad + i * (t.width + pad)
    out.paste(t.convert("RGB"), (x, top))
    d.text((x + 4, 8), n, fill=(20, 20, 20))
out.save(r"tools\shots\_eyes_blink_try.png")
print("ok", out.size)

