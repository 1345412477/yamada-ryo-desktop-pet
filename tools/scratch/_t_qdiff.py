from PIL import Image
import numpy as np, glob
files = sorted(glob.glob(r"tools\shots\_seq_question\*.png"))
a0 = np.array(Image.open("tools\shots\_live_act_question.png").convert("RGB")).astype(np.int16)
for i in (0, 11, 12, 22, 33):
    a = np.array(Image.open(files[i]).convert("RGB")).astype(np.int16)
    d = np.abs(a - a0).sum(axis=2)
    m = d > 40
    ys, xs = np.where(m)
    if len(ys):
        print(i, "px", m.sum(), "bbox", xs.min(), ys.min(), xs.max(), ys.max())
    else:
        print(i, "no diff")
