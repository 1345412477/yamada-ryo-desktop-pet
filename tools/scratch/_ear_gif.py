"""Preview GIF: whole body (proves nothing but the ear tips move) next to a 4x
close-up of the ear tips, for all three outfits."""
import os
import sys
import tempfile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QPixmap

app = QApplication([])
import desktop_pet as D

pet = D.Pet.__new__(D.Pet)
pet._ear_cache = {}
pet._sway_frames = {}
pet._sway_group = None
PAD = D.SWAY_PAD
PEAK = D.EAR_SWAY_AMP + D.EAR_TWITCH_AMP
OUTFITS = [('School', 'stand_normal.png'),
           ('Maid', 'maid_stand_normal.png'),
           ('Stage', 'stage_stand_normal.png')]


def load(name):
    pm = QPixmap(os.path.join('pet_assets', name))
    return pm.scaled(max(1, int(round(pm.width() * D.SCALE))),
                     max(1, int(round(pm.height() * D.SCALE))),
                     D.Qt.IgnoreAspectRatio, D.Qt.SmoothTransformation)


from PIL import Image, ImageDraw  # noqa: E402

# one full gentle cycle: 0 -> +peak -> 0 -> -peak -> 0
amps = list(np.linspace(0, PEAK, 5)) + list(np.linspace(PEAK, -PEAK, 9))[1:] \
       + list(np.linspace(-PEAK, 0, 5))[1:]

ZOOM = 4
panels = []
for label, fn in OUTFITS:
    pm = load(fn)
    sh = D.Pet._make_shadow(pm)
    w, h = pm.width(), pm.height()
    frames = []
    for amp in amps:
        tmp = os.path.join(tempfile.gettempdir(), '_gf.png')
        pet._render_sway_frame(pm, sh, float(amp)).save(tmp, 'PNG')
        im = Image.open(tmp).convert('RGBA')
        # left: full sprite; right: ear band zoomed
        full = im.copy()
        ear = im.crop((0, 0, im.width, PAD + int(h * 0.20)))
        ear = ear.resize((ear.width * ZOOM, ear.height * ZOOM), Image.LANCZOS)
        cell = Image.new('RGBA', (full.width + 12 + ear.width,
                                  max(full.height, ear.height)), (14, 16, 22, 255))
        cell.alpha_composite(full, (0, (cell.height - full.height) // 2))
        cell.alpha_composite(ear, (full.width + 12, 0))
        frames.append(cell)
    panels.append((label, frames))

cw = max(f.width for _, fr in panels for f in fr)
ch = max(f.height for _, fr in panels for f in fr)
head = 30
W = cw + 32
H = head + 3 * (ch + 12) + 12
gif = []
for i in range(len(amps)):
    sheet = Image.new('RGBA', (W, H), (14, 16, 22, 255))
    d = ImageDraw.Draw(sheet)
    d.text((14, 9), 'Ear-tip only sway   (left: whole sprite motionless, right: 4x tips)',
           fill=(236, 239, 246, 255))
    for r, (label, frames) in enumerate(panels):
        y = head + r * (ch + 12)
        d.text((14, y - 12), label, fill=(255, 212, 120, 255))
        sheet.alpha_composite(frames[i], (16, y))
    gif.append(sheet.convert('P', palette=Image.ADAPTIVE, colors=180))
gif[0].save('ear_tip_smooth.gif', 'GIF', save_all=True, append_images=gif[1:],
            duration=80, loop=0, disposal=2)
print('wrote ear_tip_smooth.gif', gif[0].size, len(gif), 'frames')

# contact sheet: 6 evenly spaced phases, tips zoomed
picks = np.linspace(0, len(amps) - 1, 6).astype(int)
tiles = []
for label, fn in OUTFITS:
    pm = load(fn)
    sh = D.Pet._make_shadow(pm)
    h = pm.height()
    row = []
    for i in picks:
        tmp = os.path.join(tempfile.gettempdir(), '_cs.png')
        pet._render_sway_frame(pm, sh, float(amps[i])).save(tmp, 'PNG')
        im = Image.open(tmp).convert('RGBA').crop((0, 0, pm.width() + 2 * PAD,
                                                   PAD + int(h * 0.185)))
        row.append(im.resize((im.width * 3, im.height * 3), Image.LANCZOS))
    tiles.append((label, row))
tw, th = tiles[0][1][0].size
sheet = Image.new('RGBA', (32 + 6 * (tw + 8), 34 + 3 * (th + 22)), (14, 16, 22, 255))
d = ImageDraw.Draw(sheet)
d.text((16, 10), 'Ear tips at 6 phases  (amp 0 ... +peak ... -peak ... 0)', fill=(236, 239, 246, 255))
for r, (label, row) in enumerate(tiles):
    y = 34 + r * (th + 22)
    d.text((16, y - 14), label, fill=(255, 212, 120, 255))
    for c, im in enumerate(row):
        sheet.alpha_composite(im, (16 + c * (tw + 8), y))
sheet.convert('RGB').save('ear_tip_cycle.png', 'PNG')
print('wrote ear_tip_cycle.png', sheet.size)
