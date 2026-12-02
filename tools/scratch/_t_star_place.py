import urllib.request
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

URL = "https://aka.doubaocdn.com/s/7A2awVeYZF"
p = r"tools\scratch\star_raw.png"
urllib.request.urlretrieve(URL, p)
print("downloaded", Image.open(p).size)

def bbox_of(img):
    a = np.array(img)[..., 3]
    ys, xs = np.where(a > 12)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())

def cutout(path):
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    rgb = im.convert("RGB")
    for seed in [(0,0),(w-1,0),(0,h-1),(w-1,h-1),(w//2,0),(w//2,h-1)]:
        ImageDraw.floodfill(rgb, seed, (255,0,255), thresh=34)
    arr = np.array(rgb)
    bg = (arr[...,0] >= 248) & (arr[...,1] <= 8) & (arr[...,2] >= 248)
    al = np.where(bg, 0, 255).astype(np.uint8)
    al = np.array(Image.fromarray(al).filter(ImageFilter.MinFilter(3)))
    al = np.array(Image.fromarray(al).filter(ImageFilter.GaussianBlur(0.7)))
    out = np.array(im); out[..., 3] = al
    return Image.fromarray(out)

BASE_H = 911; BOTTOM = 952; CX = 319
im = cutout(p)
x0, y0, x1, y1 = bbox_of(im)
print("raw bbox", x0, y0, x1, y1)
crop = im.crop((x0, y0, x1+1, y1+1))
s = BASE_H / crop.height
crop = crop.resize((max(1, int(round(crop.width*s))), BASE_H), Image.LANCZOS)
canvas = Image.new("RGBA", (640, 960), (0,0,0,0))
canvas.alpha_composite(crop, (CX - crop.width//2, BOTTOM - crop.height))
canvas.save(r"pet_assets\stand_star.png")
print("w", crop.width, "canvas bbox", canvas.getbbox())
