"""6x close-up of the ear tips at 0 / +peak / -peak, for all three outfits."""
import os
import sys
import tempfile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QPixmap, QImage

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

SCALE_UP = 6
CELLS = []
for label, fn in OUTFITS:
    pm = load(fn)
    sh = D.Pet._make_shadow(pm)
    w, h = pm.width(), pm.height()
    row = []
    for amp in (0.0, PEAK, -PEAK):
        tmp = os.path.join(tempfile.gettempdir(), '_cu.png')
        pet._render_sway_frame(pm, sh, amp).save(tmp, 'PNG')
        im = Image.open(tmp).convert('RGBA')
        # crop: full width, top 0..34% of the sprite
        box = (0, 0, im.width, PAD + int(h * 0.34))
        c = im.crop(box)
        c = c.resize((c.width * SCALE_UP, c.height * SCALE_UP), Image.NEAREST)
        row.append((amp, c))
    CELLS.append((label, row))

cw = max(c.width for _, row in CELLS for _, c in row)
ch = max(c.height for _, row in CELLS for _, c in row)
pad = 16
head = 26
W = pad + 3 * (cw + pad)
H = head + len(CELLS) * (ch + head + pad)
sheet = Image.new('RGBA', (W, H), (16, 18, 26, 255))
d = ImageDraw.Draw(sheet)
d.text((pad, 8), 'Ear tips 6x  |  amp 0 / +peak / -peak', fill=(240, 242, 248, 255))
for r, (label, row) in enumerate(CELLS):
    y = head + r * (ch + head + pad)
    d.text((pad, y - head + 6), label, fill=(255, 214, 120, 255))
    for c, (amp, im) in enumerate(row):
        x = pad + c * (cw + pad)
        sheet.alpha_composite(im, (x, y))
        d.text((x + 4, y - head + 12), f'amp {amp:+.2f}', fill=(150, 200, 255, 255))
sheet.convert('RGB').save('ear_closeup.png', 'PNG')
print('wrote ear_closeup.png', sheet.size)
