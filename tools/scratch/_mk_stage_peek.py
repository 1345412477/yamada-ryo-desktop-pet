from PIL import Image, ImageFilter
import numpy as np
im = Image.open('peek_out/raw_stage_m.png').convert('RGB')
a = np.array(im).astype(np.float32)
R,G,B = a[:,:,0], a[:,:,1], a[:,:,2]
bg = np.array([253.,17.,197.])
d = np.sqrt(((a-bg)**2).sum(axis=2))
# 只把"洋红那一类"判成背景：R 高、G 极低、B 中高
mag = (R>170)&(G<120)&(B>130)
alpha = np.where(mag, np.clip((d-16)/58.0,0,1)*255.0, 255.0)
# 距离远的洋红残留也压掉
alpha = np.where(mag & (d>90), 255.0, alpha)
al = Image.fromarray(alpha.astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
alpha = np.array(al).astype(np.float32)
alpha[alpha<10]=0
A = alpha/255.0
# 去洋红污染：alpha 低的边缘用 bg 反推
rgb = a.copy()
edge = (A>0.02)&(A<0.96)
with np.errstate(divide='ignore', invalid='ignore'):
    fixed = (a - bg[None,None,:]*(1-A[:,:,None]))/np.maximum(A[:,:,None],1e-3)
rgb[edge] = np.clip(fixed[edge], 0, 255)
out = np.dstack([rgb.astype(np.uint8), alpha.astype(np.uint8)])
Image.fromarray(out,'RGBA').save('peek_out/stage_matte.png')
ys,xs = np.where(alpha>8)
print('bbox', xs.min(), xs.max(), ys.min(), ys.max())
op = alpha>8
for p in (10,20,30,40,50,60,70,80,90):
    y=int(ys.min()+(ys.max()-ys.min())*p/100); c=np.where(op[y])[0]
    print(p, y, (int(c.min()),int(c.max()), int(c.max()-c.min())) if len(c) else None)
# 棋盘预览
chk = Image.new('RGB', im.size, (255,255,255))
px = chk.load()
for yy in range(0, im.size[1], 24):
    for xx in range(0, im.size[0], 24):
        if (xx//24 + yy//24) % 2: 
            for j in range(yy, min(yy+24, im.size[1])):
                for i in range(xx, min(xx+24, im.size[0])):
                    px[i,j]=(214,222,232)
chk.paste(Image.open('peek_out/stage_matte.png'), (0,0), Image.open('peek_out/stage_matte.png'))
chk.thumbnail((760,1014)); chk.save('peek_out/stage_check.png')
print('ok')
