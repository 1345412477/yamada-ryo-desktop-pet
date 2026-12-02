from PIL import Image
import numpy as np
im = Image.open('peek_out/stage4_matte.png').convert('RGBA')
a = np.array(im); h = a.shape[0]
# 底部 4% 做柔化淡出，避免袖口被窗底硬切出一条横线
fade = int(h*0.04)
al = a[:,:,3].astype(np.float32)
for i in range(fade):
    k = 1.0 - (i+1)/float(fade)
    al[h-fade+i, :] *= (1.0 - 0.75*k*k)
a[:,:,3] = al.astype(np.uint8)
out = Image.fromarray(a, 'RGBA')
out.save('pet_assets/stage_stand_peek_edge.png')
print('saved', out.size)
