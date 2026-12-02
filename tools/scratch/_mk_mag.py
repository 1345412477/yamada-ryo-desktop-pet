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

urls = {'school':'https://aka.doubaocdn.com/s/KsnIWG4Twh',
        'maid':'https://aka.doubaocdn.com/s/BSR4xpVc2z',
        'stage':'https://aka.doubaocdn.com/s/RxWClnDhvE'}
for n,u in urls.items():
    p='peek_out/m_%s.png'%n
    urllib.request.urlretrieve(u,p)
    out,bg = mag_matte(p)
    a=np.array(out)[:,:,3]
    cov=(a>8).mean(axis=0)
    fullcols=[i for i,c in enumerate(cov[:400]) if c>0.9]
    print(n, 'bg', bg, 'first opaque col', int(np.where(cov>0.02)[0][0]), 'fullcols', (fullcols[0], fullcols[-1]) if fullcols else None)
    out.save('peek_out/m_%s_matte.png'%n)
