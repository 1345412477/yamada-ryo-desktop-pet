from PIL import Image
import numpy as np
A = r"pet_assets\stand_%s.png"
BOX = (166, 286, 434, 394)
def feather(size, pad=6):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    dx = np.minimum(xx, w - 1 - xx); dy = np.minimum(yy, h - 1 - yy)
    d = np.minimum(dx, dy).astype(np.float32)
    return Image.fromarray((np.clip(d / pad, 0, 1) * 255).astype(np.uint8), "L")
crop = Image.open(A % "blink_3").convert("RGBA").crop(BOX)
m = feather(crop.size, 6)
dst = Image.open(A % "star").convert("RGBA")
dst.paste(crop, (BOX[0], BOX[1]), m)
dst.save(A % "star_blink")
print("saved star_blink", dst.size)
