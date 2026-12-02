from PIL import Image
import numpy as np
q = Image.open(r"pet_assets\question_0.png").convert("RGBA")
qa = np.array(q)
reg = qa[0:180, 340:560]
ys, xs = np.where(reg[...,3] > 10)
print("px", len(xs))
if len(xs):
    print("bbox", xs.min()+340, ys.min(), xs.max()+340, ys.max())
