from PIL import Image
import numpy as np
srcs = {'school':('peek_out/m_school_matte.png', 122),
        'maid':('peek_out/m_maid_matte.png', 0),
        'stage':('peek_out/m_stage_matte.png', 0)}
for n,(p,x0) in srcs.items():
    im = Image.open(p).convert('RGBA')
    a = np.array(im)[:,:,3]
    ys, xs = np.where(a[8:] > 8) if False else np.where(a>8)
    y0,y1 = ys.min(), ys.max(); x1 = xs.max()
    cut = im.crop((x0, y0, x1+1, y1+1))
    b = np.array(cut)[:,:,3]
    print(n, 'final', cut.size, 'left col cover', round(float((b[:,0]>8).mean()),3))
    cut.save('pet_assets/%sstand_peek_edge.png' % ('' if n=='school' else n+'_'))
    bg = Image.new('RGB', cut.size, (233,238,245)); bg.paste(cut,(0,0),cut)
    bg.thumbnail((460,640), Image.LANCZOS); bg.save('_fin_%s.png'%n)
