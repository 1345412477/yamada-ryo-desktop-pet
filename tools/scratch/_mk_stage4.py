from PIL import Image, ImageFilter
import numpy as np
def matte(src, dst):
    im = Image.open(src).convert('RGB'); a = np.array(im).astype(np.float32)
    R,G,B = a[:,:,0], a[:,:,1], a[:,:,2]
    mag = (R>165)&(G<125)&(B>120)
    bg = np.array([248.,25.,178.])
    d = np.sqrt(((a-bg)**2).sum(axis=2))
    alpha = np.where(mag, np.clip((d-14)/56.0,0,1)*255.0, 255.0)
    alpha = np.where(mag & (d>95), 255.0, alpha)
    al = Image.fromarray(alpha.astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
    alpha = np.array(al).astype(np.float32); alpha[alpha<10]=0
    A = alpha/255.0
    rgb = a.copy(); edge = (A>0.02)&(A<0.96)
    with np.errstate(divide='ignore', invalid='ignore'):
        fixed = (a - bg[None,None,:]*(1-A[:,:,None]))/np.maximum(A[:,:,None],1e-3)
    rgb[edge] = np.clip(fixed[edge],0,255)
    img = Image.fromarray(np.dstack([rgb.astype(np.uint8), alpha.astype(np.uint8)]),'RGBA')
    aa = np.array(img)[:,:,3]; ys,xs = np.where(aa>8)
    # 左边缘保持"贴着画面左沿"，所以只在需要时微裁
    return img.crop((0, ys.min(), xs.max()+1, ys.max()+1))
out = matte('peek_out/raw_stage4.png', None)
out.save('peek_out/stage4_matte.png'); print(out.size)
chk = Image.new('RGB', out.size, (255,255,255)); px = chk.load()
for yy in range(0,out.size[1],24):
    for xx in range(0,out.size[0],24):
        if (xx//24+yy//24)%2:
            for j in range(yy,min(yy+24,out.size[1])):
                for i in range(xx,min(xx+24,out.size[0])): px[i,j]=(214,222,232)
chk.paste(out,(0,0),out); chk.thumbnail((620,900)); chk.save('peek_out/stage4_check.png')
a=np.array(out)[:,:,3]>8
print('h', a.shape[0], 'w', a.shape[1])
for p in (0,10,20,30,40,50,60,70,80,90,100):
    y=min(a.shape[0]-1, int((a.shape[0]-1)*p/100)); c=np.where(a[y])[0]
    print(p, (int(c.min()),int(c.max())) if len(c) else None)
