from PIL import Image
import numpy as np
A = np.array(Image.open(r"pet_assets\stand_beg_0.png").convert("RGBA"))
B = np.array(Image.open(r"tools\scratch\stand_beg_0_nograss.png").convert("RGBA"))
for (x0,y0,x1,y1) in [(345,505,370,540),(280,535,360,545),(300,545,380,560),(240,540,300,552)]:
    a = A[y0:y1, x0:x1]
    b = B[y0:y1, x0:x1]
    print((x0,y0,x1,y1), "alphaA", a[...,3].min(), a[...,3].max(), "rgbA", a[...,:3].reshape(-1,3).mean(0).round(1),
          "| alphaB", b[...,3].min(), "rgbB", b[...,:3].reshape(-1,3).mean(0).round(1))
