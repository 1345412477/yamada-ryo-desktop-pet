from PIL import Image
import numpy as np


def head_span(path, W, lo=0.12, hi=0.34):
    im = Image.open(path).convert('RGBA')
    h = max(1, int(round(im.height * W / float(im.width))))
    t = im.resize((W, h), Image.LANCZOS)
    a = np.array(t)[:, :, 3] > 8
    best = 0
    for y in range(int(h * lo), int(h * hi)):
        c = np.where(a[y])[0]
        if len(c):
            sp = int(c.max() - c.min() + 1)
            if sp > best:
                best = sp
    return best, h


cases = [('pet_assets/stand_peek_edge.png', [88]),
         ('pet_assets/maid_stand_peek_edge.png', [100, 110, 120, 130, 140]),
         ('pet_assets/stage_stand_peek_edge.png', [88, 95, 101, 108])]
for f, ws in cases:
    for W in ws:
        print(f.split('/')[-1], W, head_span(f, W))
