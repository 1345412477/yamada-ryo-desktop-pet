from PIL import Image
import numpy as np
p = r"pet_assets\stand_question_1.png"
im = Image.open(p).convert("RGBA")
a = np.array(im)
reg = a[50:136, 370:432, 3]
print("before", (reg > 10).sum())
a[50:136, 370:432, 3] = 0
Image.fromarray(a).save(p)
im2 = np.array(Image.open(p).convert("RGBA"))
print("after", (im2[50:136, 370:432, 3] > 10).sum())
