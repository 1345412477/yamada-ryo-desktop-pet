import urllib.request
from PIL import Image, ImageFilter
import numpy as np

def mag_matte(path):
    im = Image.open(path).convert('RGB'); a = np.array(im).astype(np.float32)
    R,G,B = a[:,:,0], a[:,:,1], a[:,:,2]
    bg = np.median(a[0:20, 0:20].reshape(-1,3), axis=0)
    mag = (R>165)&(G<130)&(B>110)
    d = np.sqrt(((a-bg)**2).sum(axis=2))
    alpha = np.where(mag, np.clip((d-14)/56.0,0,1)*255.0, 255.0)
    alpha = np.where(mag & (d>95), 255.0, alpha)
    al = Image.fromarray(alpha.astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
    alpha = np.array(al).astype(np.float32); alpha[alpha<10]=0
    A = alpha/255.0
    rgb = a.copy()
    fixed = np.clip((a - bg[None,None,:]*(1-A[:,:,None]))/np.maximum(A[:,:,None],1e-3), 0, 255)
    edge = (A>0.02)&(A<0.96)
    rgb[edge] = fixed[edge]
    return Image.fromarray(np.dstack([rgb.astype(np.uint8), alpha.astype(np.uint8)]),'RGBA'), bg

jobs = {'maid':('https://aka.doubaocdn.com/s/J1P4xEsKrz','pet_assets/maid_stand_peek_edge.png'),
        'stage':('https://aka.doubaocdn.com/s/bHfx4ZtEyE','pet_assets/stage_stand_peek_edge.png')}
for n,(u,dst) in jobs.items():
    p='peek_out/f_%s.png'%n
    urllib.request.urlretrieve(u,p)
    out,bg=mag_matte(p)
    aa=np.array(out)[:,:,3]
    ys,xs=np.where(aa>8)
    cut=out.crop((xs.min(), ys.min(), xs.max()+1, ys.max()+1))
    b=np.array(cut)[:,:,3]
    print(n,'bg',bg,'final',cut.size,'left cover',round(float((b[:,0]>8).mean()),3))
    cut.save(dst)
    bgimg=Image.new('RGB',cut.size,(232,236,242)); bgimg.paste(cut,(0,0),cut)
    bgimg.thumbnail((420,560), Image.LANCZOS); bgimg.save('_fx_%s.png'%n)
