from PIL import Image
import numpy as np

def skin_mask(a):
    R,G,B = a[:,:,0].astype(int), a[:,:,1].astype(int), a[:,:,2].astype(int)
    return (R>228)&(G>190)&(G<240)&(B>170)&(B<232)&(R-B>18)&(R-B<58)

def largest(m):
    from collections import deque
    seen = np.zeros_like(m, dtype=bool)
    best = (0, None, None, None, None)
    ys, xs = np.where(m)
    for y0, x0 in zip(ys[::max(1,len(ys)//400)], xs[::max(1,len(xs)//400)]):
        if seen[y0,x0]: continue
        q=deque([(y0,x0)]); seen[y0,x0]=True
        n=0; minx=maxx=x0; miny=maxy=y0
        while q:
            y,x=q.popleft(); n+=1
            if x<minx: minx=x
            if x>maxx: maxx=x
            if y<miny: miny=y
            if y>maxy: maxy=y
            for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                ny,nx=y+dy,x+dx
                if 0<=ny<m.shape[0] and 0<=nx<m.shape[1] and m[ny,nx] and not seen[ny,nx]:
                    seen[ny,nx]=True; q.append((ny,nx))
        if n>best[0]: best=(n,minx,maxx,miny,maxy)
    return best

for f in ('pet_assets/stand_peek_edge.png','pet_assets/maid_stand_peek_edge.png','pet_assets/stage_stand_peek_edge.png'):
    a=np.array(Image.open(f).convert('RGBA'))
    m=skin_mask(a)&(a[:,:,3]>8)
    n,x0,x1,y0,y1 = largest(m)
    print(f.split('/')[-1], 'skin px', n, 'bbox w', x1-x0+1, 'h', y1-y0+1, 'aspect', round((y1-y0+1)/float(x1-x0+1),2))
