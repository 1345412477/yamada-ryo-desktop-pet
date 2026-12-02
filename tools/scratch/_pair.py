import numpy as np
from PIL import Image, ImageOps

def crop_alpha(src, pad=12):
    im = Image.open(src).convert("RGBA")
    a = np.array(im)[:, :, 3]
    ys, xs = np.where(a > 8)
    box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, im.width), min(ys.max() + pad, im.height))
    return im.crop(box)

left = crop_alpha("peek_out/peek_left_a.png")
right = ImageOps.mirror(left)
print("left", left.size)

# 与现有立绘并排对比风格
sprite = Image.open("pet_assets/stand_normal.png").convert("RGBA")
sh = 900
sprite = sprite.resize((int(sprite.width * sh / sprite.height), sh), Image.LANCZOS)
lh = 900
pair = left.resize((int(left.width * lh / left.height), lh), Image.LANCZOS)
canvas = Image.new("RGB", (sprite.width + pair.width * 2 + 60, lh), (250, 250, 250))
canvas.paste(sprite, (0, 0), sprite)
canvas.paste(pair, (sprite.width + 30, 0), pair)
canvas.paste(right.resize((int(right.width * lh / right.height), lh), Image.LANCZOS), (sprite.width + 40 + pair.width, 0), right.resize((int(right.width * lh / right.height), lh), Image.LANCZOS))
canvas.thumbnail((1300, 700), Image.LANCZOS)
canvas.save("peek_out/_compare.png")
left.save("peek_out/yamada_peek_left.png")
right.save("peek_out/yamada_peek_right.png")
print("ok")
