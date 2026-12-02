from PIL import Image
import numpy as np
files = [('pet_assets/stand_peek_edge.png','school'), ('pet_assets/maid_stand_peek_edge.png','maid'), ('peek_out/stage_matte.png','stage')]
H=520
outs=[]
for f,n in files:
    im=Image.open(f)
    if n=='stage':
        a=np.array(im)[:,:,3]; ys,xs=np.where(a>8); im=im.crop((xs.min(),ys.min(),xs.max()+1,ys.max()+1))
    w=int(im.width*H/im.height); outs.append((n, im.resize((w,H), Image.LANCZOS)))
    # 头部宽度：上部 40% 内单行最大连续不透明段
    a=np.array(outs[-1][1])[:,:,3]>24
    ys=np.where(a.any(axis=1))[0]; y0,y1=ys.min(),ys.max(); lim=y0+int((y1-y0)*0.42)
    best=0
    for y in range(y0,lim):
        row=a[y]; runs=[]; c=0
        for v in row:
            if v: c+=1
            elif c: runs.append(c); c=0
        if c: runs.append(c)
        best=max(best, max(runs) if runs else 0)
    print(n, 'canvas', im.size, 'head w @H520', best, 'head/canvas', round(best/im.width,3))
W=sum(o[1].width for o in outs)+20*len(outs)
canvas=Image.new('RGB',(W,H+30),(233,238,245))
x=10
for n,im in outs:
    canvas.paste(im,(x,15),im); x+=im.width+20
canvas.save('peek_out/_peek_scale_cmp.png'); print('saved')
