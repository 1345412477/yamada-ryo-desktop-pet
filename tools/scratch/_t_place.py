from PIL import Image
import numpy as np

def bbox_of(img):
    a = np.array(img)[..., 3]
    ys, xs = np.where(a > 12)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())

BASE_H = 911
BOTTOM = 952
CX = 319

for name in ["eat_grass", "question"]:
    im = Image.open(r"pet_assets\raw\%s_cut.png" % name).convert("RGBA")
    x0, y0, x1, y1 = bbox_of(im)
    crop = im.crop((x0, y0, x1+1, y1+1))
    w, h = crop.size
    s = BASE_H / h
    crop = crop.resize((max(1,int(round(w*s))), BASE_H), Image.LANCZOS)
    canvas = Image.new("RGBA", (640, 960), (0,0,0,0))
    left = CX - crop.width // 2
    top = BOTTOM - crop.height
    canvas.alpha_composite(crop, (left, top))
    canvas.save(r"pet_assets\%s_0.png" % name)
    print(name, "->", canvas.size, "placed", left, top, crop.size)
