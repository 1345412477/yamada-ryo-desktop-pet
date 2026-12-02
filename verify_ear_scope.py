"""Verify that the ear-tip sway touches ONLY the ear tips.

Checks, for all three outfits:
  * amp == 0 reproduces the source bitmap pixel for pixel
  * every pixel that changes between amp 0 and peak lies inside the top band
  * the face / eyes / body region is bit-identical at every amplitude
Also writes an enlarged preview (ear zone outline + difference heat) and a GIF.
"""
import os
import sys
import tempfile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QPixmap, QImage

app = QApplication([])

import desktop_pet as D

pet = D.Pet.__new__(D.Pet)
pet._ear_cache = {}
pet._sway_frames = {}
pet._sway_group = None

PAD = D.SWAY_PAD
OUTFITS = [('校服', 'stand_normal.png'),
           ('女仆', 'maid_stand_normal.png'),
           ('演出', 'stage_stand_normal.png')]


def load(name):
    pm = QPixmap(os.path.join('pet_assets', name))
    return pm.scaled(max(1, int(round(pm.width() * D.SCALE))),
                     max(1, int(round(pm.height() * D.SCALE))),
                     D.Qt.IgnoreAspectRatio, D.Qt.SmoothTransformation)


def arr(pm):
    im = pm.toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
    w, h = im.width(), im.height()
    b = im.bits()
    b.setsize(im.byteCount())
    return np.frombuffer(b, np.uint8).reshape(h, im.bytesPerLine() // 4, 4)[:, :w, :].copy()


import numpy as np  # noqa: E402  (after Qt setup on purpose)

PEAK = D.EAR_SWAY_AMP + D.EAR_TWITCH_AMP
report = []
preview_rows = []
gif_frames = []

for label, fn in OUTFITS:
    pm = load(fn)
    sh = D.Pet._make_shadow(pm)
    w, h = pm.width(), pm.height()
    zones = pet._ear_zones(pm)
    src = arr(pm)
    f0 = arr(pet._render_sway_frame(pm, sh, 0.0))
    body0 = f0[PAD:PAD + h, PAD:PAD + w]

    a = src[..., 3]
    rows = np.where((a > 12).any(axis=1))[0]
    ytop = int(rows[0]) if len(rows) else 0
    band_end = ytop + int(round(h * D.EAR_ZONE_H))

    ok_amp0 = np.array_equal(body0, src)
    print(f'--- {label}  pm={w}x{h}  ytop={ytop} band_end={band_end}')
    print(f'    zones = {[(cx, ey, round(hw, 1), round(rc, 1)) for cx, ey, hw, rc in zones]}')
    print(f'    amp 0 == source (body) : {ok_amp0}')

    limit = max((ey + rc for cx, ey, hw, rc in zones), default=band_end) + 1.0
    print(f'    allowed rows: y <= {limit:.1f}  (band ends {band_end})')
    peak_ok = True
    for amp in (0.45, 0.9, -0.9, PEAK, -PEAK):
        f = arr(pet._render_sway_frame(pm, sh, amp))
        diff = np.any(f != f0, axis=2)
        ys, xs = np.where(diff)
        if len(ys):
            y_min, y_max = int(ys.min()), int(ys.max())
            x_min, x_max = int(xs.min()), int(xs.max())
        else:
            y_min = y_max = x_min = x_max = -1
        inside = (len(ys) == 0) or ((y_max - PAD) <= limit)
        peak_ok = peak_ok and inside
        print(f'    amp={amp:+.2f}  changed={len(ys):5d}px  '
              f'y=[{y_min},{y_max}]  x=[{x_min},{x_max}]  inside_band={inside}')

    # the face/eye band must never change, at any amplitude
    face_y0 = ytop + int(round(h * 0.20))
    face_diff = 0
    for amp in (PEAK, -PEAK, 0.9):
        f = arr(pet._render_sway_frame(pm, sh, amp))
        face_diff += int(np.any(f[PAD + face_y0:PAD + h, PAD:PAD + w]
                                != f0[PAD + face_y0:PAD + h, PAD:PAD + w], axis=2).sum())
    print(f'    face/body rows changed at peak : {face_diff}')
    report.append((label, ok_amp0, peak_ok, face_diff == 0, zones, ytop, band_end, h))

    # ---- preview: 3x enlarged ear band with zone outline + diff heat --------
    tmp = os.path.join(tempfile.gettempdir(), f'_ear_{label}.png')
    pet._render_sway_frame(pm, sh, PEAK).save(tmp, 'PNG')
    from PIL import Image, ImageDraw
    base = Image.open(tmp).convert('RGBA')
    crop = base.crop((0, 0, base.width, PAD + int(h * 0.42)))
    crop = crop.resize((crop.width * 3, crop.height * 3), Image.NEAREST)
    dr = ImageDraw.Draw(crop)
    for cx, ey, hw, rc in zones:
        dr.ellipse([(PAD + cx - hw) * 3, (PAD + ey) * 3,
                    (PAD + cx + hw) * 3, (PAD + ey + rc) * 3],
                   outline=(255, 80, 80, 255), width=2)
    preview_rows.append((label, crop))

    # ---- gif frames: 0 -> peak -> 0, cropped to the ears -------------------
    cy1 = PAD + int(h * 0.34)
    for amp in list(np.linspace(0, PEAK, 7)) + list(np.linspace(PEAK, 0, 7))[1:]:
        t2 = os.path.join(tempfile.gettempdir(), '_g.png')
        pet._render_sway_frame(pm, sh, float(amp)).save(t2, 'PNG')
        im = Image.open(t2).convert('RGBA').crop((0, 0, w + 2 * PAD, cy1))
        gif_frames.append((label, im.resize((im.width * 3, im.height * 3), Image.LANCZOS)))

print()
all_ok = all(r[1] and r[2] and r[3] for r in report)
print('ALL CHECKS PASSED' if all_ok else 'SOME CHECKS FAILED')

# ---- stitch preview sheet ---------------------------------------------------
from PIL import Image, ImageDraw  # noqa: E402
pad_x, pad_y = 24, 46
cell_w = max(im.width for _, im in preview_rows)
cell_h = max(im.height for _, im in preview_rows)
sheet = Image.new('RGBA', (cell_w * len(preview_rows) + pad_x * (len(preview_rows) + 1),
                           cell_h + pad_y + pad_x), (18, 20, 28, 255))
d = ImageDraw.Draw(sheet)
title = 'Ear-tip-only sway  |  red = allowed zone (3x)'
d.text((pad_x, 14), title, fill=(235, 238, 245, 255))
for i, (label, im) in enumerate(preview_rows):
    x = pad_x + i * (cell_w + pad_x)
    sheet.alpha_composite(im, (x, pad_y))
    d.text((x + 4, pad_y - 18), label, fill=(255, 220, 120, 255))
sheet.convert('RGB').save('ear_tip_scope_preview.png', 'PNG')
print('wrote ear_tip_scope_preview.png')

# ---- gif (per outfit, stacked horizontally) --------------------------------
groups = {}
for label, im in gif_frames:
    groups.setdefault(label, []).append(im)
merged = []
for label, _ in OUTFITS:
    frames = groups.get(label, [])
    for f in frames:
        canvas = Image.new('RGBA', (f.width * 3, f.height), (18, 20, 28, 255))
        merged.append(f)
if merged:
    mw = max(f.width for f in merged) * 3
    mh = max(f.height for f in merged)
    out = []
    for label, _ in OUTFITS:
        frames = groups.get(label, [])
        for f in frames:
            c = Image.new('RGBA', (mw, mh), (18, 20, 28, 255))
            c.alpha_composite(f, ((mw - f.width) // 2, 0))
            out.append(c.convert('P', palette=Image.ADAPTIVE, colors=200))
    out[0].save('ear_tip_smooth.gif', 'GIF', save_all=True, append_images=out[1:],
                duration=90, loop=0, disposal=2)
    print('wrote ear_tip_smooth.gif')
