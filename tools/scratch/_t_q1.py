from PIL import Image
import numpy as np
q = Image.open(r"pet_assets\question_0.png").convert("RGBA")
qa = np.array(q)
reg = qa[50:136, 370:432]
print("region alpha px", (reg[...,3] > 10).sum())
qa2 = qa.copy()
qa2[50:136, 370:432, 3] = (qa2[50:136, 370:432, 3].astype(np.float32) * 0.22).astype(np.uint8)
Image.fromarray(qa2).save(r"pet_assets\question_1.png")
print("saved question_1")
