from PIL import Image, ImageDraw, ImageFilter
import numpy as np

def bbox_of(img):
    a = np.array(img)[..., 3]
    ys, xs = np.where(a > 12)
    return xs.min(), ys.min(), xs.max(), ys.max()

ref = Image.open(r"pet_assets\stand_normal.png").convert("RGBA")
rb = bbox_of(ref)
print("stand bbox", rb, "h", rb[3]-rb[1]+1, "w", rb[2]-rb[0]+1)

def cutout(p):
    im = Image.open(p).convert("RGBA")
    w, h = im.size
    rgb = im.convert("RGB")
    for seed in [(0,0),(w-1,0),(0,h-1),(w-1,h-1),(w//2,0)]:
        ImageDraw.floodfill(rgb, seed, (255,0,255), thresh=30)
    arr = np.array(rgb)
    bg = (arr[...,0] >= 250) & (arr[...,1] <= 6) & (arr[...,2] >= 250)
    al = np.where(bg, 0, 255).astype(np.uint8)
    al = np.array(Image.fromarray(al).filter(ImageFilter.GaussianBlur(0.6)))
    out = np.array(im)
    out[..., 3] = al
    return Image.fromarray(out)

for name in ["eat_grass", "question"]:
    im = cutout(r"pet_assets\raw\%s_raw.png" % name)
    b = bbox_of(im)
    print(name, "cut bbox", b, "h", b[3]-b[1]+1, "w", b[2]-b[0]+1)
    im.save(r"pet_assets\raw\%s_cut.png" % name)
