from PIL import Image
import numpy as np
files=[('pet_assets/stand_normal.png','school'),('pet_assets/maid_stand_normal.png','maid'),('pet_assets/stage_stand_normal.png','stage')]
c=Image.new('RGB',(560,300),(233,238,245)); x=10
for f,n in files:
    im=Image.open(f).convert('RGBA')
    k=176.0/960.0
    im=im.resize((int(im.width*k),176), Image.LANCZOS)
    a=np.array(im)[:,:,3]>24; ys,xs=np.where(a)
    print(n,'screen h', ys.max()-ys.min()+1, 'w', int(xs.max()-xs.min()+1), 'headw-ish', end=' ')
    rows=a[ys.min():ys.min()+int((ys.max()-ys.min())*0.35)]
    print(int(max((r.nonzero()[0].max()-r.nonzero()[0].min()+1) for r in rows if r.any())))
    c.paste(im,(x, 280-im.height), im); x+=im.width+30
c.save('_stand_h_cmp.png')
