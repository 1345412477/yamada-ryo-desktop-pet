# -*- coding: utf-8 -*-
"""Assemble v7 sprites (演出服 / 转身侧背 / 抱贝斯) from raw AI renders in gen/.

Workflow
--------
1. Drop every raw render into  gen/  using the EXACT target asset name, e.g.
       gen/stage_stand_normal.png     gen/stage_stand_closed.png
       gen/stage_stand_blush.png      gen/stage_stand_surprised.png
       gen/stage_sit_normal.png       gen/stage_stand_peek.png
       gen/stage_stand_grab.png       gen/stage_stand_side.png
       gen/stage_stand_back.png       gen/stage_stand_guitar_0.png ...
       gen/stand_side.png             gen/maid_stand_back.png ...
2. Run:  python build_v7.py

For each prefix ("" / "maid_" / "stage_") it:
  * mattes the white background (flood fill) and drops small isolated components
    (the AI watermark),
  * normalises every frame onto the shared 640x960 canvas, bottom aligned,
  * builds blink_0..5 by blending normal -> closed (identical body, no ghosting),
  * measures the peek sprites and writes {fist_f, head_scale} into manifest.json so
    the docked head is exactly the same size as the un-docked head for every outfit.
"""
import json
import os
from collections import deque

import numpy as np
from PIL import Image, ImageFilter

GEN = 'gen'
OUT = 'pet_assets'
CW, CH = 640, 960
MIN_COMPONENT = 2500
BLINK_ALPHA = [0.0, 0.42, 0.85, 1.0, 0.55, 0.14]
BLINK_DELAY = [1, 1, 2, 1, 2, 2]
PREFIXES = ('', 'maid_', 'stage_')
# how far below the jaw the docked reveal goes, as a fraction of head height — deep
# enough to show the neck plus the collar of that outfit, never the chest/skirt
COLLAR_F = {'': 0.13, 'maid_': 0.13, 'stage_': 0.13}
# horizontal reach of the reveal, as a fraction of the hair width. The school and stage
# outfits only carry cloth right under the chin, so the band may span the whole head;
# the maid apron flares out sideways, and a wide band drags two white bricks along.
KEEP_W_F = {'': 0.56, 'maid_': 0.17, 'stage_': 0.56}
# the docked hands: scaled to this fraction of head height, inner edge this far from the
# head centre (fraction of head width). Both are tuned so the fist top lands at the jaw
# while the fist bottom sits on the same line as the collar — hands resting on the edge.
FIST_H_F = 0.16            # fist height / head height (source hands are ~0.10)
# fist inner edge, as a fraction of head width from the head centre. The maid hands sit
# further out: pulling them in covers the apron's own ink line and the two merge into a
# single cream blob, since hand and apron are painted in almost the same colour.
FIST_IN_F = {'': 0.14, 'maid_': 0.14, 'stage_': 0.14}
# the maid hand sits directly on cream apron cloth of almost the same colour, so without
# a rim the two merge into one pale slab; a 2px ink rim restores the source-art line
OUTLINE_PX = {'': 0, 'maid_': 2, 'stage_': 0}
# Keep the fist at its own horizontal spot instead of re-homing it around the head
# centre. The maid art has the apron edge only a few px from the hand, so shifting the
# hand sideways tears a gap (or overlaps the collar); leaving it in place keeps the
# source composition intact.
FIST_ANCHOR = {'': False, 'maid_': True, 'stage_': False}
FIST_DIP = 0.12            # share of the fist that sinks below the edge line
PAD = 8
TARGET_HEAD_W = 496        # head width (px) of the approved school-uniform sprite
# bass poses are ~60px wider than the standing art; give them a bigger canvas so the
# headstock/neck never gets chopped, keeping the head at the same offset from the centre
GUITAR_CANVAS = (860, 1100)
GUITAR_PAD = (110, 70)


# ---------------------------------------------------------------- matting
def matte_full(path):
    """RGBA with background removed + small disconnected components dropped."""
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.int16)
    h, w, _ = a.shape
    corners = np.array([a[0, 0], a[0, w - 1], a[h - 1, 0], a[h - 1, w - 1]])
    bg_col = np.median(corners, axis=0).astype(np.int16)
    diff = np.max(np.abs(a - bg_col), axis=2)
    TOL = 22
    cand = diff <= TOL

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if cand[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if cand[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and cand[ny, nx] and not visited[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))
    bg = visited
    fg = ~bg

    # keep only large connected components (watermark glyphs are tiny)
    seen = np.zeros((h, w), dtype=bool)
    keep = np.zeros((h, w), dtype=bool)
    ys_all, xs_all = np.where(fg)
    for y0, x0 in zip(ys_all, xs_all):
        if seen[y0, x0]:
            continue
        stack = [(y0, x0)]
        seen[y0, x0] = True
        comp = []
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and fg[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        if len(comp) >= MIN_COMPONENT:
            for y, x in comp:
                keep[y, x] = True
    fg = keep

    # feather the 2px ring next to the background
    ring = bg.copy()
    for _ in range(2):
        d = ring.copy()
        d[1:, :] |= ring[:-1, :]
        d[:-1, :] |= ring[1:, :]
        d[:, 1:] |= ring[:, :-1]
        d[:, :-1] |= ring[:, 1:]
        ring = d
    fringe = ring & fg
    alpha = np.where(fg, 255, 0).astype(np.float32)
    alpha[fringe] = np.clip((diff[fringe].astype(np.float32) - TOL) / 28.0 * 255, 0, 255)

    out = np.dstack([a.clip(0, 255).astype(np.uint8), alpha.astype(np.uint8)])
    return Image.fromarray(out, 'RGBA')


def content_box(rgba):
    bbox = rgba.getchannel('A').getbbox()
    if bbox is None:
        return (0, 0, rgba.width, rgba.height)
    return (max(0, bbox[0] - PAD), max(0, bbox[1] - PAD),
            min(rgba.width, bbox[2] + PAD), min(rgba.height, bbox[3] + PAD))


def place(rgba, box):
    """Crop `box` and drop it onto the shared 640x960 canvas, bottom aligned + centered."""
    cut = rgba.crop(box)
    if cut.width > CW or cut.height > CH:      # never crop the character itself
        k = min(CW / float(cut.width), CH / float(cut.height))
        cut = cut.resize((max(1, int(cut.width * k)), max(1, int(cut.height * k))), Image.LANCZOS)
    canvas = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
    canvas.alpha_composite(cut, ((CW - cut.width) // 2, CH - cut.height))
    return canvas


def resized(rgba, scale):
    if abs(scale - 1.0) < 0.01:
        return rgba
    return rgba.resize((max(1, int(rgba.width * scale)), max(1, int(rgba.height * scale))),
                       Image.LANCZOS)


# ---------------------------------------------------------------- measuring
def hair_mask(img):
    a = np.asarray(img.convert('RGBA')).astype(np.int16)
    r, g, b, al = a[:, :, 0], a[:, :, 1], a[:, :, 2], a[:, :, 3]
    return (al > 100) & (b > r + 15) & (b > 80) & (r < 170)


def head_width(img):
    m = hair_mask(img)
    xs = np.where(m)[1]
    return int(xs.max() - xs.min()) if len(xs) else 0


def hair_bbox(img):
    """(x0, y0, x1, y1) of the blue hair — the invariant that every face variant shares."""
    m = hair_mask(img)
    ys, xs = np.where(m)
    if not len(xs):
        return content_box(img)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def align_by_head(ref, ref_hb, img, size=(CW, CH), pad=(0, 0)):
    """Scale `img` so its hair is exactly as wide as the reference head, then translate
    it so both hair boxes share a top-left corner. Expression frames are separate AI
    renders whose character sits a few px off; without this the whole body jumps the
    instant the micro-expression changes.

    `size`/`pad` give poses that are WIDER than the standing frame (the bass sticks out
    past the canvas) extra room while keeping the character at the same offset from the
    canvas centre, so the runtime can keep drawing everything centred."""
    hb = hair_bbox(img)
    k = (ref_hb[2] - ref_hb[0]) / float(max(1, hb[2] - hb[0]))
    if abs(k - 1.0) > 0.005:
        img = img.resize((max(1, int(round(img.width * k))),
                          max(1, int(round(img.height * k)))), Image.LANCZOS)
        hb = hair_bbox(img)
    canvas = Image.new('RGBA', size, (0, 0, 0, 0))
    canvas.alpha_composite(img, (pad[0] + ref_hb[0] - hb[0], pad[1] + ref_hb[1] - hb[1]))
    return canvas


def fist_bottom(img, min_span=120):
    """Lowest row whose skin pixels span a wide horizontal range — that is the two
    fists gripping the ledge. A sliver of bare leg below is narrow, and legs peeking
    out under the skirt sit below 82% of the canvas, so both are ignored."""
    a = np.asarray(img.convert('RGBA')).astype(np.int16)
    r, g, b, al = a[:, :, 0], a[:, :, 1], a[:, :, 2], a[:, :, 3]
    skin = (al > 120) & (r > 175) & (g > 125) & (b > 95) & (r > g + 12)
    lo, hi = int(CH * 0.40), int(CH * 0.90)
    best = None
    for y in range(lo, hi):
        xs = np.where(skin[y])[0]
        if len(xs) and xs.max() - xs.min() >= min_span:
            best = y
    return best


# ---------------------------------------------------------------- peek masking
def _components(mask, f=4, thresh=0.45, return_lab=False):
    """Cheap downsampled connected components (no scipy in this env)."""
    h, w = mask.shape
    sh, sw = h // f, w // f
    small = mask[:sh * f, :sw * f].reshape(sh, f, sw, f).mean(axis=(1, 3)) > thresh
    lab = np.zeros((sh, sw), dtype=np.int32)
    out = []
    cur = 0
    for y in range(sh):
        for x in range(sw):
            if not small[y, x] or lab[y, x]:
                continue
            cur += 1
            q = deque([(y, x)])
            lab[y, x] = cur
            n = 0
            y0 = y1 = y
            x0 = x1 = x
            while q:
                cy, cx = q.popleft()
                n += 1
                y0, y1 = min(y0, cy), max(y1, cy)
                x0, x1 = min(x0, cx), max(x1, cx)
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < sh and 0 <= nx < sw and small[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = cur
                        q.append((ny, nx))
            out.append({'area': n * f * f, 'x0': x0 * f, 'x1': (x1 + 1) * f,
                        'y0': y0 * f, 'y1': (y1 + 1) * f, 'id': cur})
    out.sort(key=lambda c: -c['area'])
    return (out, lab) if return_lab else out


def _dilate(m, r):
    out = m.copy()
    for _ in range(r):
        d = out.copy()
        d[1:, :] |= out[:-1, :]
        d[:-1, :] |= out[1:, :]
        d[:, 1:] |= out[:, :-1]
        d[:, :-1] |= out[:, 1:]
        out = d
    return out


def _outline(im, px, color=(46, 38, 32)):
    """Grow a dark ink rim around a sprite so it stays readable on same-colour cloth."""
    if px <= 0:
        return im
    a = np.asarray(im).astype(np.uint8)
    m = a[:, :, 3] > 40
    if not m.any():
        return im
    rim = _dilate(m, px) & ~m
    out = np.zeros((a.shape[0] + px * 2, a.shape[1] + px * 2, 4), dtype=np.uint8)
    core = out[px:px + a.shape[0], px:px + a.shape[1]]
    core[rim] = (*color, 240)
    core[m] = a[m]
    return Image.fromarray(out, 'RGBA')


def _scale_rgba(im, size):
    """Resize an RGBA sprite without the dark halo a naive resize leaves around the
    transparent edge: premultiply, resample, then divide the alpha back out."""
    a = np.asarray(im).astype(np.float32)
    alp = a[:, :, 3:4] / 255.0
    pm = np.concatenate([a[:, :, :3] * alp, a[:, :, 3:4]], axis=2)
    pic = Image.fromarray(np.clip(pm, 0, 255).astype(np.uint8), 'RGBA').resize(size, Image.LANCZOS)
    # upscaled line art goes soft; a light unsharp pass keeps the ink outline crisp
    pic = pic.filter(ImageFilter.UnsharpMask(radius=1.4, percent=85, threshold=2))
    b = np.asarray(pic).astype(np.float32)
    a2 = np.clip(b[:, :, 3:4] / 255.0, 1e-3, 1.0)
    rgb = b[:, :, :3] / a2
    out = np.dstack([np.clip(rgb, 0, 255), b[:, :, 3:4]])
    return Image.fromarray(out.astype(np.uint8), 'RGBA')


def mask_peek(img, collar_f=0.17, keep_w_f=0.56, fist_in_f=0.14, outline_px=0,
              fist_anchor=False):
    """Reveal head + jaw/neck/collar + the two fists resting on the edge.

    The peek art also draws the whole torso (collar, T-shirt, logo, skirt) down to the
    knees. Keeping everything leaves a slab of clothing stuck to the taskbar; keeping
    only what sits above the jaw leaves a floating head with a cut-off chin. So take a
    narrow band under the jaw — deep enough for the collar (maid apron, school ribbon,
    stage tee) — and nothing wider than the hair silhouette.
    """
    a = np.asarray(img.convert('RGBA')).astype(np.int16)
    r, g, b, al = a[:, :, 0], a[:, :, 1], a[:, :, 2], a[:, :, 3]
    h, w = al.shape
    skin = (al > 120) & (r > 175) & (g > 125) & (b > 95) & (r > g + 12)
    # the fists are painted pale cream (240,232,222) — "warm white", not skin tone
    pale = (al > 120) & (r >= 195) & (g >= 170) & (b >= 150) & (r >= g) & (g >= b) & ((r - b) >= 8)
    yy = np.arange(h)[:, None]

    # jawline: the lowest row whose skin is a *solid* wide band (a face). The fists are
    # wide too, but they are split by the torso, so their fill ratio stays low.
    chin, face_cx = None, w / 2.0
    hits = []
    for y in range(0, h):
        xs = np.where(skin[y])[0]
        if len(xs) < 30:
            continue
        span = xs.max() - xs.min() + 1
        if span > 90 and len(xs) >= 0.55 * span:
            hits.append((y, float(xs.mean())))
    if not hits:
        return img
    chin = max(y for y, _ in hits)
    face_cx = sum(cx for y, cx in hits if y > chin - 30) / max(1, len([1 for y, _ in hits if y > chin - 30]))

    # blue hair, but only the mass connected to the crown (the navy skirt is bluish too)
    hcand = (al > 60) & (b > r + 18) & (b > 65)
    d = _dilate(hcand, 3)
    hcomps, hlab = _components(d, f=2, thresh=0.55, return_lab=True)
    hair = np.zeros((h, w), dtype=bool)
    if hcomps:
        crown = min(hcomps, key=lambda c: c['y0'])
        up = np.repeat(np.repeat(hlab == crown['id'], 2, axis=0), 2, axis=1)[:h, :w]
        hair = up

    # fists = lowest pale blobs (the neck is skin, ~100px higher, so it never qualifies)
    hp = _components(pale)
    ymax = max((c['y1'] for c in hp), default=0)
    fists = [c for c in hp if c['y0'] > chin - 12 and c['area'] >= 300
             and (c['y0'] + c['y1']) * 0.5 > ymax - 70]
    left = [c for c in fists if (c['x0'] + c['x1']) * 0.5 < face_cx]
    right = [c for c in fists if (c['x0'] + c['x1']) * 0.5 >= face_cx]
    if not left or not right:
        return img

    def union(cs):
        return (min(c['x0'] for c in cs), min(c['y0'] for c in cs),
                max(c['x1'] for c in cs), max(c['y1'] for c in cs))

    lbox, rbox = union(left), union(right)

    def fist_frames(cs, box):
        """Real extent of one hand, plus the part of it worth keeping.

        The maid peek art draws the desk edge as a black ink line straight across the
        fists, slicing each hand into a piece above the line and a piece below it.
        Only the upper piece is usable: that is the part resting on the edge, and its
        flat bottom lands exactly on our own cut line. Taking the lower piece instead
        (what used to happen) gives a bitten crescent with a sawn-off top.
        """
        x0, y0, x1, y1 = box
        cy = (y0 + y1) * 0.5
        bw, bh = max(1, x1 - x0), max(1, y1 - y0)
        big = max(c['area'] for c in cs)
        hi = None
        for c in hp:
            if c['area'] < 0.30 * big:
                continue
            ox = min(x1, c['x1']) - max(x0, c['x0'])
            if ox < 0.55 * min(bw, max(1, c['x1'] - c['x0'])):
                continue
            cc = (c['y0'] + c['y1']) * 0.5
            if not (0.45 * bh < cy - cc <= 1.6 * bh):
                continue
            hi = (c['x0'], c['y0'], c['x1'], c['y1']) if hi is None else (
                min(hi[0], c['x0']), min(hi[1], c['y0']),
                max(hi[2], c['x1']), max(hi[3], c['y1']))
        if hi is None:
            return box, box, False
        return ((min(x0, hi[0]), min(y0, hi[1]), max(x1, hi[2]), max(y1, hi[3])),
                hi, True)

    lfull, luse, lsliced = fist_frames(left, lbox)
    rfull, ruse, rsliced = fist_frames(right, rbox)

    # ---- head frame: everything is measured against the hair silhouette ----
    hys, hxs = np.where(hair)
    if len(hxs):
        hx0, hx1, hy0 = int(hxs.min()), int(hxs.max()) + 1, int(hys.min())
    else:
        hx0, hx1, hy0 = int(face_cx - 220), int(face_cx + 220), chin - 260
    head_cx = (hx0 + hx1) / 2.0
    head_h = max(80, chin - hy0)
    head_w = max(80, hx1 - hx0)
    collar_bottom = min(h - 1, chin + int(round(collar_f * head_h)))
    half = max(40.0, head_w * 0.56)            # head silhouette, same for every outfit
    neck_half = max(40.0, head_w * keep_w_f)   # only the sliver below the jaw

    # The head keeps its own outline. Below the jaw the band narrows to the neck: the
    # maid apron flares out sideways right there, and a full-width band hauls two white
    # bricks along beside the hands.
    xx = np.arange(w)[None, :]
    keep = (yy <= chin) & (np.abs(xx - head_cx) <= half)
    if keep_w_f < 0.30:
        # Below the jaw keep only what lies *between* the two fists. The maid apron flares
        # out at the shoulders, and any of it caught beside a fist reads as a white brick.
        # end the band tucked under each fist so the collar and the hands join up: a
        # free-standing edge beside a fist reads as a floating white brick
        el = head_cx - fist_in_f * head_w - 8      # a little way under the left fist
        er = head_cx + fist_in_f * head_w + 8      # ... and under the right one
        keep |= (yy > chin) & (yy <= collar_bottom) & (xx >= el) & (xx <= er)
    else:
        keep |= (yy > chin) & (yy <= collar_bottom) & (np.abs(xx - head_cx) <= neck_half)

    # the original fists are painted at hip level: pull them out of the reveal first
    hands = np.zeros((h, w), dtype=bool)
    for (x0, y0, x1, y1), sliced in ((lfull, lsliced), (rfull, rsliced)):
        boxm = np.zeros((h, w), dtype=bool)
        boxm[max(0, y0 - 8):min(h, y1 + 8), max(0, x0 - 8):min(w, x1 + 8)] = True
        # a sliced hand must be wiped as a box: the ink edge line is not pale, so a
        # pale-only mask would leave a stray black bar inside the reveal
        hands |= boxm if sliced else (_dilate(pale & boxm, 5) & boxm)
    keep &= ~hands

    out = a.astype(np.uint8).copy()
    out[:, :, 3] = np.where(keep, out[:, :, 3], 0)
    base = Image.fromarray(out, 'RGBA')

    def take_fist(box, pad_bottom=6, strict=False):
        """Cut one fist out (pale blob + its ink outline) as a standalone sprite."""
        x0, y0, x1, y1 = box
        X0, X1 = max(0, x0 - 6), min(w, x1 + 6)
        Y0, Y1 = max(0, y0 - 6), min(h, y1 + pad_bottom)
        boxm = np.zeros((h, w), dtype=bool)
        boxm[Y0:Y1, X0:X1] = True
        if strict:
            # on the white apron every fold also reads as pale; keep only the blob that
            # is this hand, otherwise a white brick rides along beside the face
            sub = pale[Y0:Y1, X0:X1]
            cs, lab = _components(sub, f=1, thresh=0.5, return_lab=True)
            if not cs:
                return None
            m = np.zeros((h, w), dtype=bool)
            m[Y0:Y1, X0:X1] = _dilate(lab == max(cs, key=lambda c: c['area'])['id'], 5)
        else:
            m = _dilate(pale & boxm, 5) & boxm
        ys, xs = np.where(m)
        if not len(ys):
            return None
        b0, b1 = max(0, int(xs.min()) - 1), min(w, int(xs.max()) + 2)
        c0, c1 = max(0, int(ys.min()) - 1), min(h, int(ys.max()) + 2)
        rgba = a.astype(np.uint8).copy()
        rgba[:, :, 3] = np.where(m, rgba[:, :, 3], 0)
        return Image.fromarray(rgba[c0:c1, b0:b1], 'RGBA')

    # ---- the fists are re-placed, not merely lifted ----
    # In the source art the hands are small and sit out at hip level. Lifted as-is they
    # read as two pale blobs floating beside the head, with a gap between hand and face
    # and another gap under the hand. So: scale each fist up to ~18% of the head height,
    # tuck it against the cheek, and put its bottom edge exactly on the collar line —
    # hand and collar then rest on the same edge, i.e. "hands on the ledge".
    for (box, sliced), side in (((luse, lsliced), 'L'), ((ruse, rsliced), 'R')):
        # a hand already cut flat by the ink edge line needs no extra bottom pad
        fist = take_fist(box, 0 if sliced else 6, strict=sliced)
        if fist is None:
            continue
        k = (FIST_H_F * head_h) / max(1.0, float(fist.height))
        k = min(2.3, max(1.0, k))
        nw = max(1, int(round(fist.width * k)))
        nh = max(1, int(round(fist.height * k)))
        sp = _outline(_scale_rgba(fist, (nw, nh)), outline_px)
        inner = fist_in_f * head_w
        if fist_anchor:
            px = int(round((box[0] + box[2]) * 0.5 - nw / 2.0))
        else:
            px = (int(round(head_cx - inner)) - nw) if side == 'L' else int(round(head_cx + inner))
        # the fist dips a little past the edge, like a hand hooked over the ledge; the
        # overhang is cut flush afterwards so the whole silhouette ends on one line
        py = int(round(collar_bottom - (1.0 - FIST_DIP) * nh))
        base.alpha_composite(sp, (px - outline_px, py - outline_px))

    arr = np.asarray(base).copy()
    arr[collar_bottom:, :, 3] = 0
    return Image.fromarray(arr, 'RGBA')


# ---------------------------------------------------------------- main
def main():
    if not os.path.isdir(OUT):
        os.makedirs(OUT, exist_ok=True)
    manifest = {}
    mpath = os.path.join(OUT, 'manifest.json')
    if os.path.exists(mpath):
        try:
            with open(mpath, 'r', encoding='utf-8') as f:
                manifest = json.load(f)
        except Exception:
            manifest = {}

    for pre in PREFIXES:
        stand_norm = os.path.join(OUT, f'{pre}stand_normal.png')
        gen_norm = os.path.join(GEN, f'{pre}stand_normal.png')
        scale = 1.0
        if os.path.exists(gen_norm):
            rgba = matte_full(gen_norm)
            hw = head_width(rgba)
            # one scale for the whole outfit: head width clamped to the approved sprite,
            # so a new outfit is never bigger/smaller than the existing ones
            scale = (TARGET_HEAD_W / float(hw)) if hw else 1.0
            rgba = resized(rgba, scale)
            box = content_box(rgba)
            normal = place(rgba, box)
            normal.save(stand_norm)
            stand_w = head_width(normal)
            print(f'{pre}stand_normal  rebuilt  scale={scale:.3f}  head={stand_w}px')
        elif os.path.exists(stand_norm):
            normal = Image.open(stand_norm).convert('RGBA')
            stand_w = head_width(normal)
            box = content_box(normal)
        else:
            print(f'[{pre or "school"}] no standing art, skipped')
            continue

        # expressions are aligned on the HEAD (not a fixed crop box): separate renders
        # drift a few px, which used to make the pet jump when the expression changed
        ref_hb = hair_bbox(normal)
        closed = None
        for label in ('sleepy', 'blush', 'surprised', 'speechless', 'closed'):
            g = os.path.join(GEN, f'{pre}stand_{label}.png')
            if not os.path.exists(g):
                continue
            placed = align_by_head(normal, ref_hb, matte_full(g))
            if label == 'closed':
                closed = placed
                continue
            placed.save(os.path.join(OUT, f'{pre}stand_{label}.png'))
            print(f'  {label} ok')

        if closed is not None:
            for i, al in enumerate(BLINK_ALPHA):
                Image.blend(normal, closed, al).save(os.path.join(OUT, f'{pre}stand_blink_{i}.png'))
            print('  blink x6 ok')

        # bass frames: same head anchor as the standing frame, so switching strum
        # frames never shifts the body (and the outfit is guaranteed identical)
        for nm in ('guitar_0', 'guitar_1'):
            g = os.path.join(GEN, f'{pre}stand_{nm}.png')
            if not os.path.exists(g):
                continue
            align_by_head(normal, ref_hb, matte_full(g),
                          size=GUITAR_CANVAS, pad=GUITAR_PAD).save(
                os.path.join(OUT, f'{pre}stand_{nm}.png'))
            print(f'  {nm} ok')

        # grab pose
        g = os.path.join(GEN, f'{pre}stand_grab.png')
        if os.path.exists(g):
            rgba = resized(matte_full(g), scale)
            place(rgba, content_box(rgba)).save(os.path.join(OUT, f'{pre}stand_grab.png'))
            print('  grab ok')

        # sitting pose: normalise by its own head width (a seated body is shorter)
        sit_norm = os.path.join(OUT, f'{pre}sit_normal.png')
        g = os.path.join(GEN, f'{pre}sit_normal.png')
        if os.path.exists(g):
            rgba = matte_full(g)
            hw = head_width(rgba)
            s_scale = (TARGET_HEAD_W / float(hw)) if hw else 1.0
            rgba = resized(rgba, s_scale)
            sbox = content_box(rgba)
            sitn = place(rgba, sbox)
            sitn.save(sit_norm)
            gc = os.path.join(GEN, f'{pre}sit_closed.png')
            if os.path.exists(gc):
                sitc = place(resized(matte_full(gc), s_scale), sbox)
                for i, al in enumerate(BLINK_ALPHA):
                    Image.blend(sitn, sitc, al).save(os.path.join(OUT, f'{pre}sit_blink_{i}.png'))
            print('  sit ok')

        # peek pose: mask down to head + the two fists, then align/measure
        g = os.path.join(GEN, f'{pre}stand_peek.png')
        src = os.path.join('peek_raw', f'{pre}stand_peek.png')
        pk_path = os.path.join(OUT, f'{pre}stand_peek.png')
        if os.path.exists(g):
            rgba = matte_full(g)
        elif os.path.exists(src):
            rgba = Image.open(src).convert('RGBA')
        elif os.path.exists(pk_path):
            rgba = Image.open(pk_path).convert('RGBA')
        else:
            rgba = None
        if rgba is not None:
            peek = place(rgba, content_box(rgba))
            peek = mask_peek(peek, COLLAR_F.get(pre, 0.28),
                             KEEP_W_F.get(pre, 0.56),
                             FIST_IN_F.get(pre, 0.14),
                             OUTLINE_PX.get(pre, 0),
                             FIST_ANCHOR.get(pre, False))
            peek.save(pk_path)
            pw = head_width(peek)
            bb = peek.getchannel('A').getbbox()
            label = pre + 'peek'
            entry = manifest.setdefault(label, {})
            if pw and stand_w:
                entry['head_scale'] = round(stand_w / float(pw), 3)
            if bb:
                entry['fist_f'] = round(min(0.95, bb[3] / float(CH)), 3)
            entry['blink_alpha'] = BLINK_ALPHA
            entry['blink_delay'] = BLINK_DELAY
            print(f'  peek ok  head_scale={entry.get("head_scale")} fist_f={entry.get("fist_f")}')

        entry = manifest.setdefault(pre + 'stand', {})
        entry.setdefault('blink_alpha', BLINK_ALPHA)
        entry.setdefault('blink_delay', BLINK_DELAY)

    with open(mpath, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print('manifest written ->', mpath)
    print('frames:', len([f for f in os.listdir(OUT) if f.endswith('.png')]))


if __name__ == '__main__':
    main()
