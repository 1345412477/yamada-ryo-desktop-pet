"""Create alternate expression frames (blink / happy) from the base cutout.
All frames share identical geometry so swapping them gives clean animation.
"""
from PIL import Image, ImageDraw
import numpy as np

BASE = 'pet_assets/yamada_cut.png'
SKIN = (251, 239, 231, 255)
LINE = (38, 34, 40, 255)

base = Image.open(BASE).convert('RGBA')

# Eye socket boxes (x0,y0,x1,y1) in base image coordinates, cleaned up from
# the iris detection: left eye ~x150-205, right eye ~x268-330, y318-358.
EYES = [(146, 315, 208, 362), (266, 313, 332, 360)]


def cover_eyes(img):
    """Paint over the eyes with skin tone, returning a fresh RGBA image."""
    out = img.copy()
    d = ImageDraw.Draw(out)
    for (x0, y0, x1, y1) in EYES:
        d.ellipse([x0, y0, x1, y1], fill=SKIN)
    return out


def make_blink():
    img = cover_eyes(base)
    d = ImageDraw.Draw(img)
    for (x0, y0, x1, y1) in EYES:
        cy = y0 + (y1 - y0) * 0.52
        # gentle downward-curved closed eye
        d.arc([x0+4, cy-9, x1-4, cy+11], start=15, end=165, fill=LINE, width=5)
        # small lash flick on outer corner
        d.line([(x0+2, cy+2), (x0-3, cy-3)], fill=LINE, width=4)
    return img


def make_happy():
    img = cover_eyes(base)
    d = ImageDraw.Draw(img)
    for (x0, y0, x1, y1) in EYES:
        cy = y0 + (y1 - y0) * 0.55
        # upward curved smiling eyes (^ shape)
        d.arc([x0+3, cy-6, x1-3, cy+16], start=200, end=340, fill=LINE, width=5)
    return img


blink = make_blink()
happy = make_happy()
blink.save('pet_assets/yamada_blink.png')
happy.save('pet_assets/yamada_happy.png')

# side by side preview on sky background
W, H = base.size
pv = Image.new('RGBA', (W*3, H), (120, 170, 210, 255))
for i, im in enumerate([base, blink, happy]):
    pv.alpha_composite(im, (i*W, 0))
pv.convert('RGB').save('pet_assets/_expr_preview.png')
print('saved blink/happy', base.size)
