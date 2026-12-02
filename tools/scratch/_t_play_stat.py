import os
import numpy as np
from PIL import Image
out = r"tools\shots\_play_seq"
rows = []
for f in sorted(os.listdir(out)):
    im = np.array(Image.open(os.path.join(out, f)).convert("RGBA")).astype(np.float32)
    rgb = im[..., :3]
    body = ~((rgb[...,0] > 246) & (rgb[...,1] > 246) & (rgb[...,2] > 246))
    v = rgb[body]
    rows.append((f, v.mean(), float(v.std()), int(body.sum())))
base = rows[0][1]
print("frame  bodyMean  shift  areaPx")
for f, m, s, n in rows:
    sh = m - base
    flag = "  <<<" if abs(sh) > 3 else ""
    print(f, round(m, 1), round(sh, 1), n, flag)
print("max shift", round(max(abs(r[1]-base) for r in rows), 1))
