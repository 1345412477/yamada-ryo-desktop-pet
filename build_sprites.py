# -*- coding: utf-8 -*-
"""Build transparent desktop-pet sprites: micro-expressions + natural multi-frame blink
+ grabbed / edge-peek poses. All frames share a fixed 640x960 canvas and an identical
body; only the face differs, so crossfading between frames is smooth with no ghosting.

Watermark fix: keep only foreground connected components larger than a threshold,
which drops the "AI生成 WORKBUDDY" mark (small isolated components at bottom-right).
"""
from PIL import Image, ImageDraw
import numpy as np
from collections import deque
import os

ASSET = 'yamada-ryo-cat-desktoppet_assets'
OUTDIR = 'pet_assets'
CW, CH = 640, 960
os.makedirs(OUTDIR, exist_ok=True)

# base standing anchors
BASE = {
    'stand':      f'{ASSET}/520a1d79-miora_edit_image-1795055168164-0-aed8a6e7a619.png',
    'sit':        f'{ASSET}/5faf5e46-miora_edit_image-1795055217127-0-a25558eeb76e.png',
    'maid_stand': f'{ASSET}/23bf7c47-miora_edit_image-1795055440232-0-5856aacda4aa.png',
    'maid_sit':   f'{ASSET}/a2aee94e-miora_edit_image-1795055483534-0-411cf96c8e32.png',
}
# new pose sources
GRAB = {
    'stand':      f'{ASSET}/9f13f8a0-miora_edit_image-1795062453787-0-2fa66fa4723f.png',
    'maid_stand': f'{ASSET}/7c6b2e91-miora_edit_image-1795062475880-0-d38c126377cb.png',
}
PEEK = {
    'stand':      f'{ASSET}/320b1308-miora_edit_image-1795061725607-0-eef00219698f.png',
    'maid_stand': f'{ASSET}/69071737-miora_edit_image-1795061763751-0-b7c4afa6c9af.png',
}
# AI micro-expressions for the two standing outfits
MICRO = {
    'stand': {
        'sleepy':     f'{ASSET}/f7cf6102-miora_edit_image-1795057019924-0-5c4f0ec42ba1.png',
        'blush':      f'{ASSET}/31c3b276-miora_edit_image-1795057039368-0-4ba33f07a0a6.png',
        'surprised':  f'{ASSET}/72074bb5-miora_edit_image-1795057059484-0-831fb631f6d3.png',
        'speechless': f'{ASSET}/f1b08944-miora_edit_image-1795057077133-0-2613373d306a.png',
        'closed':     f'{ASSET}/a179936d-miora_edit_image-1795057412257-0-82ec35ef1057.png',
    },
    'maid_stand': {
        'sleepy':     f'{ASSET}/5c65aedc-miora_edit_image-1795057183087-0-28ed95aa347c.png',
        'blush':      f'{ASSET}/be4e5021-miora_edit_image-1795057218802-0-f93dafc987d1.png',
        'surprised':  f'{ASSET}/3d2f23ac-miora_edit_image-1795057232788-0-e1f617ac0951.png',
        'speechless': f'{ASSET}/33eb34d3-miora_edit_image-1795057250476-0-f41ccaef29a1.png',
        'closed':     f'{ASSET}/5cab7543-miora_edit_image-1795057428980-0-b8f58debd519.png',
    },
}
BLINK_ALPHA = [0.0, 0.42, 0.85, 1.0, 0.55, 0.14]  # close fast, open slower
BLINK_DELAY = [1, 1, 2, 1, 2, 2]                    # ticks (33ms) per frame
MIN_COMPONENT = 2500                                # drop watermark (each glyph < 400px)


def matte_full(path):
    """Return full-size RGBA with background removed (flood fill), no crop.
    Also drops small disconnected foreground components (the AI watermark).
    """
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.int16)
    h, w, _ = a.shape
    BG = np.median(np.array([a[0,0], a[0,w-1], a[h-1,0], a[h-1,w-1]]), axis=0).astype(np.int16)
    diff = np.max(np.abs(a - BG), axis=2)
    TOL = 22
    cand = diff <= TOL
    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    def seed(y, x):
        if cand[y, x] and not visited[y, x]:
            visited[y, x] = True; q.append((y, x))
    for x in range(w):
        seed(0, x); seed(h-1, x)
    for y in range(h):
        seed(y, 0); seed(y, w-1)
    while q:
        y, x = q.popleft()
        for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
            ny, nx = y+dy, x+dx
            if 0 <= ny < h and 0 <= nx < w and cand[ny,nx] and not visited[ny,nx]:
                visited[ny,nx] = True; q.append((ny,nx))
    bg = visited
    fg = ~bg

    # --- drop small disconnected foreground components (watermark) ---
    seen = np.zeros((h, w), dtype=bool)
    keep = np.zeros((h, w), dtype=bool)
    ys_all, xs_all = np.where(fg)
    for y0, x0 in zip(ys_all, xs_all):
        if seen[y0, x0]:
            continue
        comp = [(y0, x0)]; seen[y0, x0] = True
        cnt = 0
        while comp:
            y, x = comp.pop(); cnt += 1
            for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
                ny, nx = y+dy, x+dx
                if 0 <= ny < h and 0 <= nx < w and fg[ny,nx] and not seen[ny,nx]:
                    seen[ny,nx] = True; comp.append((ny,nx))
        if cnt >= MIN_COMPONENT:
            # re-walk to mark this component (bounded by size, fine)
            stack = [(y0, x0)]; mark = []
            while stack:
                y, x = stack.pop(); mark.append((y,x))
                for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
                    ny, nx = y+dy, x+dx
                    if 0 <= ny < h and 0 <= nx < w and fg[ny,nx] and not keep[ny,nx]:
                        keep[ny,nx] = True; stack.append((ny,nx))
    fg = keep

    # --- soft edge feathering from flood-fill background ring ---
    ring = bg.copy()
    for _ in range(2):
        d = ring.copy()
        d[1:,:] |= ring[:-1,:]; d[:-1,:] |= ring[1:,:]
        d[:,1:] |= ring[:,:-1]; d[:,:-1] |= ring[:,1:]
        ring = d
    fringe = ring & fg
    alpha = np.where(fg, 255, 0).astype(np.float32)
    alpha[fringe] = np.clip((diff[fringe].astype(np.float32)-TOL)/28.0*255, 0, 255)
    return Image.fromarray(np.dstack([a.clip(0,255).astype(np.uint8), alpha.astype(np.uint8)]), 'RGBA')


def shared_crop_box(base_rgba):
    bbox = base_rgba.getchannel('A').getbbox()
    pad = 6
    return (max(0,bbox[0]-pad), max(0,bbox[1]-pad),
            min(base_rgba.width,bbox[2]+pad), min(base_rgba.height,bbox[3]+pad))


def detect_eyes(im):
    arr = np.asarray(im.convert('RGB')).astype(np.int16)
    r, g, b = arr[:,:,0], arr[:,:,1], arr[:,:,2]
    mask = (r>115)&(r<215)&(g>125)&(g<215)&(b<145)&(g-b>38)&(r-b>38)
    ys, xs = np.where(mask)
    h, w = arr.shape[:2]
    if len(xs) < 20:
        return [(int(w*0.22),int(h*0.33),int(w*0.42),int(h*0.40)),
                (int(w*0.55),int(h*0.33),int(w*0.75),int(h*0.40))]
    mid = (xs.min()+xs.max())/2
    boxes = []
    for lo, hi in [(xs.min(), mid), (mid, xs.max())]:
        sel = (xs>=lo)&(xs<=hi)
        if sel.sum() < 10: continue
        boxes.append((int(xs[sel].min()), int(ys[sel].min()),
                      int(xs[sel].max()), int(ys[sel].max())))
    return boxes


def programmatic_closed(base, eyes):
    """Fallback closed-eye frame (for sit poses) drawn to match the ink style."""
    arr = np.asarray(base.convert('RGBA')).copy()
    img = Image.fromarray(arr, 'RGBA')
    d = ImageDraw.Draw(img)
    sc = arr[int(arr.shape[0]*0.42), int(arr.shape[1]*0.30), :3]
    skin = tuple(int(v) for v in sc) + (255,)
    line = (40, 36, 44, 255)
    for (ex0, ey0, ex1, ey1) in eyes:
        cx, cy = (ex0+ex1)/2, (ey0+ey1)/2
        cw, chh = ex1-ex0, ey1-ey0
        px = cw*0.85 + 12
        d.ellipse([cx-px, cy-(chh*1.0+16), cx+px, cy+(chh*0.75+12)], fill=skin)
        half = cw*1.15
        d.arc([cx-half, cy-10, cx+half, cy+12], start=12, end=168, fill=line, width=6)
    return img


def place(cut, box):
    c = cut.crop(box)
    canvas = Image.new('RGBA', (CW, CH), (0,0,0,0))
    ox = (CW - c.width)//2
    oy = CH - c.height
    canvas.alpha_composite(c, (ox, oy))
    return canvas, box, (ox, oy)


def place_auto(rgba):
    """Like place() but uses the image's own bbox (for new poses)."""
    box = shared_crop_box(rgba)
    return place(rgba, box)


def save(name, img):
    img.save(f'{OUTDIR}/{name}.png')


manifest = {}
for key, path in BASE.items():
    base_rgba = matte_full(path)
    box = shared_crop_box(base_rgba)
    normal, _, _ = place(base_rgba, box)

    # eyes in canvas coords (for programmatic fallbacks)
    cut = base_rgba.crop(box)
    eyes = detect_eyes(cut)
    ox, oy = (CW - cut.width)//2, CH - cut.height
    eyes_c = [(x0+ox, y0+oy, x1+ox, y1+oy) for (x0,y0,x1,y1) in eyes]

    save(f'{key}_normal', normal)

    # closed-eye source: AI for standing, programmatic for sitting
    if key in MICRO and 'closed' in MICRO[key]:
        closed_rgba = matte_full(MICRO[key]['closed'])
        closed, _, _ = place(closed_rgba, box)
    else:
        closed = programmatic_closed(normal, eyes_c)

    # multi-frame blink by alpha-blending normal -> closed (body identical)
    blink = [Image.blend(normal, closed, a) for a in BLINK_ALPHA]
    for i, fr in enumerate(blink):
        save(f'{key}_blink_{i}', fr)

    # micro-expressions
    exprs = []
    if key in MICRO:
        for label, src in MICRO[key].items():
            if label == 'closed':
                continue
            m_rgba = matte_full(src)
            m, _, _ = place(m_rgba, box)
            save(f'{key}_{label}', m)
            exprs.append(label)

    # grabbed pose (full body, own bbox)
    if key in GRAB:
        g_rgba = matte_full(GRAB[key])
        g, _, _ = place_auto(g_rgba)
        save(f'{key}_grab', g)

    # edge-peek pose (full body, own bbox)
    if key in PEEK:
        pk_rgba = matte_full(PEEK[key])
        pk, _, _ = place_auto(pk_rgba)
        save(f'{key}_peek', pk)

    manifest[key] = {
        'blink_alpha': BLINK_ALPHA,
        'blink_delay': BLINK_DELAY,
        'micro': exprs,
        'eyes': [tuple(round(v) for v in e) for e in eyes_c],
    }
    print(key, 'micro', exprs, 'eyes', manifest[key]['eyes'])

# write manifest for the app
import json
with open(f'{OUTDIR}/manifest.json', 'w', encoding='utf-8') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)

# remove obsolete assets from previous builds
for f in os.listdir(OUTDIR):
    if '_spin_' in f or '_mirror' in f or '_swing' in f or 'happy' in f or f.startswith('_'):
        os.remove(os.path.join(OUTDIR, f))
print('done. frames:', len([f for f in os.listdir(OUTDIR) if f.endswith('.png')]))
