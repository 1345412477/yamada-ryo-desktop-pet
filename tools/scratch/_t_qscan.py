from PIL import Image
import numpy as np, glob, os
files = sorted(glob.glob(r"tools\shots\_seq_question\*.png"))
for f in files[:24]:
    a = np.array(Image.open(f).convert("RGB"))
    reg = a[78:112, 112:150]
    dark = ((reg[:,:,0] < 140) & (reg[:,:,2] > 60)).sum()
    print(os.path.basename(f), dark)
