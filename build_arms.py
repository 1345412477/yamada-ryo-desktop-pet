# -*- coding: utf-8 -*-
"""Build arm-sway variants of EVERY expression frame.
Only arm pixels (lower-side band) are swapped from the AI sway pose onto each
base frame; face/body stay pixel-identical. This lets arm swing run during
blinks and micro-expressions without any ghosting."""
from PIL import Image, ImageFilter
import numpy as np
from collections import deque
import os

ASSET = 'yamada-ryo-cat-desktoppet_assets'
OUT = 'pet_assets'
CW, CH = 640, 960
ARM_Y0, ARM_Y1 = 465, 740

# standing keys that get arm swing; source base + AI sway source
PAIRS = {
    'stand': ('520a1d79-miora_edit_image-1795055168164-0-aed8a6e7a619.png', '_sway_school.png'),
    'maid_stand': ('23bf7c47-miora_edit_image-1795055440232-0-5856aacda4aa.png', '_sway_maid.png'),
}
FRAMES = ['normal', 'happy'] + [f'blink_{i}' for i in range(6)] + \
         ['sleepy', 'blush', 'surprised', 'speechless']


def matte_full(path):
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.int16)
    h, w, _ = a.shape
    bg = np.median(np.array([a[0,0], a[0,w-1], a[h-1,0], a[h-1,w-1]]), axis=0)
    d = np.max(np.abs(a - bg), axis=2)
    cand = d <= 22
    vis = np.zeros((h, w), bool); q = deque()
    def seed(y, x):
        if cand[y,x] and not vis[y,x]:
            vis[y,x] = True; q.append((y,x))
    for x in range(w):
        seed(0,x); seed(h-1,x)
    for y in range(h):
        seed(y,0); seed(y,w-1)
    while q:
        y,x = q.popleft()
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
            ny,nx=y+dy,x+dx
            if 0<=ny<h and 0<=nx<w and cand[ny,nx] and not vis[ny,nx]:
                vis[ny,nx]=True; q.append((ny,nx))
    ring = vis.copy()
    for _ in range(2):
        e = ring.copy()
        e[1:,:]|=ring[:-1,:]; e[:-1,:]|=ring[1:,:]
        e[:,1:]|=ring[:,:-1]; e[:,:-1]|=ring[:,1:]
        ring = e
    fringe = ring & ~vis
    al = np.where(vis,0,255).astype(np.float32)
    al[fringe] = np.clip((d[fringe].astype(np.float32)-22)/28*255,0,255)
    return Image.fromarray(np.dstack([a.clip(0,255).astype(np.uint8), al.astype(np.uint8)]), 'RGBA')


def place(im, box):
    c = im.crop(box)
    cv = Image.new('RGBA', (CW, CH), (0,0,0,0))
    cv.alpha_composite(c, ((CW-c.width)//2, CH-c.height))
    return cv


def dilate(mask, n):
    m = mask.copy()
    for _ in range(n):
        e = m.copy()
        e[1:,:]|=m[:-1,:]; e[:-1,:]|=m[1:,:]
        e[:,1:]|=m[:,:-1]; e[:,:-1]|=m[:,1:]
        m = e
    return m


for key,(base_f, sway_f) in PAIRS.items():
    base = matte_full(f'{ASSET}/{base_f}')
    sway = matte_full(f'{OUT}/{sway_f}')
    box = base.getchannel('A').getbbox()
    pad = 6
    box = (max(0,box[0]-pad),max(0,box[1]-pad),min(base.width,box[2]+pad),min(base.height,box[3]+pad))
    bp = place(base, box)
    sp = place(sway, box)
    ba = np.array(bp).astype(np.int16)
    sa = np.array(sp).astype(np.int16)

    d = np.max(np.abs(ba[:,:,:3]-sa[:,:,:3]), axis=2)
    alpha_diff = np.abs(ba[:,:,3]-sa[:,:,3])
    strong = (d > 34) | (alpha_diff > 60)
    band = np.zeros_like(strong); band[ARM_Y0:ARM_Y1,:] = True
    strong &= band
    strong = dilate(strong, 3)
    mask_img = Image.fromarray(strong.astype(np.uint8)*255, 'L').filter(ImageFilter.GaussianBlur(2.0))
    mask = np.asarray(mask_img).astype(np.float32)/255.0

    for name in FRAMES:
        p = f'{OUT}/{key}_{name}.png'
        if not os.path.exists(p):
            continue
        fr = np.array(Image.open(p).convert('RGBA')).astype(np.float32)
        out = fr.copy()
        for c in range(4):
            out[:,:,c] = fr[:,:,c]*(1-mask) + sa[:,:,c]*mask
        Image.fromarray(np.clip(out,0,255).astype(np.uint8),'RGBA').save(f'{OUT}/{key}_{name}_swing.png')

    print(key, 'mask px', int(strong.sum()), 'frames', len(FRAMES))

print('done')
