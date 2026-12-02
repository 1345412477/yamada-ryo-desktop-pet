from PIL import Image, ImageFilter
import numpy as np
A = r"pet_assets\stand_%s.png"
n = np.array(Image.open(A % "normal").convert("RGBA")).astype(np.int16)
b = np.array(Image.open(A % "blink_3").convert("RGBA")).astype(np.int16)
star = Image.open(A % "star").convert("RGBA")
blink = Image.open(A % "blink_3").convert("RGBA")

# 只补"眼球真正变了"的那几块：以 normal→blink_3 的差异为蒙版，
# 刘海、腮红、嘴这些没变的地方一个像素都不动，所以不会再切掉额头头发
d = (np.abs(n[..., :3] - b[..., :3]).max(axis=2) > 16)
d[:286, :] = False
d[396:, :] = False
mask = Image.fromarray((d * 255).astype(np.uint8), "L")
mask = mask.filter(ImageFilter.MaxFilter(5))
mask = mask.filter(ImageFilter.GaussianBlur(1.4))
star.paste(blink, (0, 0), mask)
star.save(A % "star_blink")
print("mask px", int((np.array(mask) > 40).sum()))

# 对照图：star 睁眼 / star 闭眼
box = (150, 240, 470, 470); S = 2
tiles = [("星星眼 睁", Image.open(A % "star").convert("RGBA")), ("星星眼 闭", star)]
out = Image.new("RGB", ((box[2]-box[0])*S*2 + 30, (box[3]-box[1])*S + 20), (255, 255, 255))
for i, (nm, im) in enumerate(tiles):
    c = im.crop(box).resize(((box[2]-box[0])*S, (box[3]-box[1])*S), Image.LANCZOS)
    bg = Image.new("RGBA", c.size, (250, 250, 252, 255)); bg.alpha_composite(c)
    out.paste(bg.convert("RGB"), (10 + i * (c.width + 10), 10))
out.save(r"tools\shots\_star_blink_cmp.png")
print("cmp", out.size)
