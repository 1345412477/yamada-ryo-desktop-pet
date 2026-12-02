from PIL import Image, ImageFilter
import numpy as np

def dilate(m):
    out = m.copy()
    out[1:,:] |= m[:-1,:]; out[:-1,:] |= m[1:,:]
    out[:,1:] |= m[:,:-1]; out[:,:-1] |= m[:,1:]
    return out

def black_matte(path, tol=30):
    im = Image.open(path).convert('RGB'); a = np.array(im).astype(np.float32)
    dark = (a[:,:,0] < tol) & (a[:,:,1] < tol) & (a[:,:,2] < tol)
    seed = np.zeros_like(dark)
    seed[0,:] = dark[0,:]; seed[-1,:] = dark[-1,:]
    seed[:,0] = dark[:,0]; seed[:,-1] = dark[:,-1]
    reg = seed
    for _ in range(4000):
        nxt = dilate(reg) & dark
        if (nxt == reg).all():
            break
        reg = nxt
    alpha = np.where(reg, 0.0, 255.0).astype(np.float32)
    al = Image.fromarray(alpha.astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
    alpha = np.array(al).astype(np.float32); alpha[alpha < 12] = 0
    A = alpha / 255.0
    rgb = a.copy()
    edge = (A > 0.02) & (A < 0.97)
    with np.errstate(divide='ignore', invalid='ignore'):
        rgb[edge] = np.clip(a[edge] / np.maximum(A[edge][:,None], 1e-3), 0, 255)
    out = Image.fromarray(np.dstack([rgb.astype(np.uint8), alpha.astype(np.uint8)]), 'RGBA')
    return out

for n in ('school','maid'):
    o = black_matte('peek_out/n_%s.png'%n)
    aa = np.array(o)[:,:,3]
    ys,xs = np.where(aa>8)
    print(n, 'bbox', xs.min(), xs.max(), ys.min(), ys.max(), 'inner holes?', end=' ')
    # 检查身体内部是否有大片透明（抠穿）
    inner = aa[ys.min()+40:ys.max()-40, xs.min()+40:xs.max()-40]
    print(round(float((inner<8).mean()),3))
    o.save('peek_out/n_%s_matte.png'%n)
