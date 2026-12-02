import numpy as np
from PIL import Image, ImageFilter, ImageOps

def clean(src, dst, erode=3, blur=1.2):
    im = Image.open(src).convert("RGBA")
    arr = np.array(im).astype(np.float32)
    a = (arr[:, :, 3] > 60)
    for _ in range(erode):
        a = a & np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1)
    am = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))
    arr[:, :, 3] = np.array(am).astype(np.float32)
    Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA").save(dst)
    print(dst, "ok")

clean("peek_out/yamada_peek_left.png", "peek_out/yamada_peek_left.png")
clean("peek_out/yamada_peek_right.png", "peek_out/yamada_peek_right.png")

im = Image.open("peek_out/yamada_peek_left.png").convert("RGBA")
bg = Image.new("RGB", im.size, (248, 248, 248)); bg.paste(im, (0, 0), im)
bg.crop((260, 240, 760, 640)).resize((1000, 800), Image.LANCZOS).save("peek_out/_zoom_edge2.png")
