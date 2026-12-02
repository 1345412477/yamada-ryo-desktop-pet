# -*- coding: utf-8 -*-
"""Extract a movable pupil per eye so the pet can look at the cursor (Live2D-style).

For every outfit it writes, into pet_assets/:
  * <key>_pupil_<i>.png   the pupil sprite (tight crop, transparent elsewhere)
  * eyes.json             geometry: pupil box inside the 640x960 canvas, a cover-ellipse
                          that hides the painted pupil, and the iris colours used to
                          repaint that hole.

At runtime the pet draws the frame, repaints the two little holes with an iris-coloured
ellipse and stamps the pupil sprites at an offset driven by the mouse position.
"""
import json
import os

import numpy as np
from PIL import Image

OUT = 'pet_assets'
CW, CH = 640, 960
KEYS = ('stand', 'maid_stand', 'stage_stand')


def comps(mask, min_area=80):
    h, w = mask.shape
    lab = np.zeros((h, w), dtype=np.int32)
    out = []
    cur = 0
    for y0, x0 in zip(*np.where(mask)):
        if lab[y0, x0]:
            continue
        cur += 1
        stack = [(y0, x0)]
        lab[y0, x0] = cur
        pts = []
        while stack:
            y, x = stack.pop()
            pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = cur
                    stack.append((ny, nx))
        if len(pts) >= min_area:
            ys = [p[0] for p in pts]
            xs = [p[1] for p in pts]
            out.append({'id': cur, 'area': len(pts), 'x0': min(xs), 'x1': max(xs),
                        'y0': min(ys), 'y1': max(ys)})
    out.sort(key=lambda c: -c['area'])
    return out, lab


def build(key):
    path = os.path.join(OUT, f'{key}_normal.png')
    if not os.path.exists(path):
        return None
    im = Image.open(path).convert('RGBA')
    a = np.asarray(im).astype(np.int16)
    r, g, b, al = a[:, :, 0], a[:, :, 1], a[:, :, 2], a[:, :, 3]
    mx = np.maximum(np.maximum(r, g), b)

    # olive iris: green≈red, both well above blue
    iris = (al > 200) & (g > b + 18) & (r > b + 12) & (r > 55) & (r < 215) & (np.abs(r - g) < 40)
    ic, ilab = comps(iris, min_area=400)
    if len(ic) < 2:
        print(f'  [{key}] iris not found, skipped')
        return None

    eyes = []
    for i, c in enumerate(ic[:2]):
        x0, x1, y0, y1 = c['x0'], c['x1'], c['y0'], c['y1']
        box = np.zeros_like(iris)
        box[y0:y1 + 1, x0:x1 + 1] = True
        dark = (al > 200) & (mx < 105) & box
        # ignore the ink outline: it hugs the iris bbox border
        inner = np.zeros_like(dark)
        inner[y0 + 3:y1 - 2, x0 + 3:x1 - 2] = True
        pc, plab = comps(dark & inner, min_area=60)
        if not pc:
            print(f'  [{key}] pupil {i} not found')
            continue
        p = pc[0]
        px0, py0, px1, py1 = p['x0'], p['y0'], p['x1'], p['y1']
        pm = (plab == p['id'])

        # pupil sprite (1px pad so the anti-aliased rim travels with it)
        sx0, sy0 = max(0, px0 - 1), max(0, py0 - 1)
        sx1, sy1 = min(CW, px1 + 2), min(CH, py1 + 2)
        patch = np.zeros((sy1 - sy0, sx1 - sx0, 4), dtype=np.uint8)
        sub = a[sy0:sy1, sx0:sx1]
        sub_mask = pm[sy0:sy1, sx0:sx1]
        patch[:, :, :3] = np.where(sub_mask[:, :, None], sub[:, :, :3], 0)
        patch[:, :, 3] = np.where(sub_mask, 255, 0)
        sprite = Image.fromarray(patch, 'RGBA')
        sprite.save(os.path.join(OUT, f'{key}_pupil_{i}.png'))

        # iris colours above / below the pupil, used to repaint the hole
        ring = (ilab == c['id']) & ~pm
        upper = ring & (np.arange(CH)[:, None] < (py0 + py1) // 2)
        lower = ring & (np.arange(CH)[:, None] >= (py0 + py1) // 2)

        def med(m):
            if not m.any():
                return [110, 110, 80]
            px = a[:, :, :3][m]
            return [int(v) for v in np.median(px, axis=0)]

        eyes.append({
            'file': f'{key}_pupil_{i}.png',
            'x': int(sx0), 'y': int(sy0),
            'w': int(sx1 - sx0), 'h': int(sy1 - sy0),
            'cx': float((px0 + px1) / 2.0), 'cy': float((py0 + py1) / 2.0),
            'rx': float((px1 - px0) / 2.0 + 4.0), 'ry': float((py1 - py0) / 2.0 + 4.0),
            'top': med(upper), 'bottom': med(lower),
            'maxdx': round((x1 - x0) * 0.28, 1),
            'maxdy': round((y1 - y0) * 0.22, 1),
        })
        print(f'  [{key}] eye {i}: pupil {px1 - px0 + 2}x{py1 - py0 + 2} '
              f'in {x1 - x0 + 1}x{y1 - y0 + 1} iris')

    return {'w': CW, 'h': CH, 'eyes': eyes} if len(eyes) == 2 else None


def main():
    data = {}
    for k in KEYS:
        e = build(k)
        if e:
            data[k] = e
    with open(os.path.join(OUT, 'eyes.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print('eyes.json ->', {k: len(v['eyes']) for k, v in data.items()})


if __name__ == '__main__':
    main()
