"""Remove the flat light-gray background from the generated character image.
Produces a transparent PNG with softly feathered edges, cropped to content.
Uses border flood-fill so interior light areas (face, white shirt) stay solid.
"""
from PIL import Image
import numpy as np
from collections import deque

SRC = 'yamada-ryo-cat-desktoppet_assets/23e55452-miora_edit_image-1795053230784-0-f864439fc485.png'
OUT = 'pet_assets/yamada_cut.png'

img = Image.open(SRC).convert('RGB')
a = np.asarray(img).astype(np.int16)
h, w, _ = a.shape

BG = np.array([238, 237, 235], dtype=np.int16)
diff = np.max(np.abs(a - BG), axis=2)

TOL = 20
cand = diff <= TOL

# Flood fill from the border only -> connected background region.
visited = np.zeros((h, w), dtype=bool)
q = deque()
def seed(y, x):
    if cand[y, x] and not visited[y, x]:
        visited[y, x] = True
        q.append((y, x))
for x in range(w):
    seed(0, x); seed(h - 1, x)
for y in range(h):
    seed(y, 0); seed(y, w - 1)
while q:
    y, x = q.popleft()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ny, nx = y + dy, x + dx
        if 0 <= ny < h and 0 <= nx < w and cand[ny, nx] and not visited[ny, nx]:
            visited[ny, nx] = True
            q.append((ny, nx))

bg = visited
# Dilate background by 2px to find the foreground fringe ring.
ring = bg.copy()
for _ in range(2):
    d = ring.copy()
    d[1:, :] |= ring[:-1, :]
    d[:-1, :] |= ring[1:, :]
    d[:, 1:] |= ring[:, :-1]
    d[:, :-1] |= ring[:, 1:]
    ring = d
fringe = ring & ~bg

# Default: background transparent, everything else fully opaque.
alpha = np.where(bg, 0, 255).astype(np.float32)
# In the fringe ring, fade based on colour distance from background.
d = diff[fringe].astype(np.float32)
alpha[fringe] = np.clip((d - TOL) / 28.0 * 255.0, 0, 255)
alpha = alpha.astype(np.uint8)

rgba = np.dstack([a.clip(0, 255).astype(np.uint8), alpha])
out = Image.fromarray(rgba, 'RGBA')

bbox = out.getchannel('A').getbbox()
pad = 6
bbox = (max(0, bbox[0]-pad), max(0, bbox[1]-pad),
        min(w, bbox[2]+pad), min(h, bbox[3]+pad))
out = out.crop(bbox)

import os
os.makedirs('pet_assets', exist_ok=True)
out.save(OUT)
# preview
pv = Image.new('RGBA', out.size, (60, 120, 180, 255))
pv.alpha_composite(out)
pv.convert('RGB').save('pet_assets/_preview.png')
print('saved', OUT, 'size', out.size, 'bbox', bbox)
