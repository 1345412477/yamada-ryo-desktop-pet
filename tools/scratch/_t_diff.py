import numpy as np
from PIL import Image
a = np.array(Image.open(r"pet_assets\sit_normal.png").convert("RGBA")).astype(np.int16)
b = np.array(Image.open(r"tools\shots\_stand_fix\sit_blink_1.png").convert("RGBA")).astype(np.int16)
d = np.abs(a - b).max(axis=2)
print("max", d.max())
vis = (np.clip(d, 0, 60) / 60 * 255).astype(np.uint8)
Image.fromarray(vis).crop((180, 230, 460, 400)).resize((280*4, 170*4), Image.NEAREST).save(r"tools\shots\_diffmap.png")
ys, xs = np.where(d > 18)
print("changed bbox", xs.min(), xs.max(), ys.min(), ys.max())
