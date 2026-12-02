# -*- coding: utf-8 -*-
"""Contact sheet of every action at live size, rendered from the runtime cache so
the preview shows exactly what the desktop pet draws (including the body-height
normalisation applied to the bass frames)."""
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import numpy as np
from PIL import Image, ImageDraw
from PyQt5.QtGui import QImage
from PyQt5.QtWidgets import QApplication

app = QApplication([])
import desktop_pet as D  # noqa: E402

pet = D.Pet()

ROWS = [('', '校服'), ('maid_', '女仆装'), ('stage_', '演出服')]
COLS = [('normal', '站姿'), ('sit', '坐下'), ('guitar_0', '弹贝斯'),
        ('drink', '喝水'), ('read', '看书'), ('music', '听音乐'),
        ('game', '玩游戏')]
CW, CHH = 170, 214
ZOOM = 2.4


def to_pil(pm):
    img = pm.toImage().convertToFormat(QImage.Format_RGBA8888)
    w, h = img.width(), img.height()
    ptr = img.bits()
    ptr.setsize(img.byteCount())
    a = np.frombuffer(ptr, np.uint8).reshape(h, img.bytesPerLine() // 4, 4)[:, :w, :]
    return Image.fromarray(a.copy(), 'RGBA')


def cell(pre, name):
    outfit = {v: k for k, v in D.OUTFIT_PREFIX.items()}[pre]
    pet.outfit = outfit
    if name == 'normal':
        pm = pet.scaled(pre + 'stand', 'normal')[0]
    elif name == 'sit':
        pm = pet.scaled(pre + 'sit', 'normal')[0]
    else:
        pm = pet.body_cache[(outfit, name)][0]
    return to_pil(pm)


W = len(COLS) * (CW + 10) + 10
H = len(ROWS) * (CHH + 10) + 66
out = Image.new('RGB', (int(W * ZOOM), int(H * ZOOM)), (23, 26, 35))
d = ImageDraw.Draw(out)
d.text((14, 10), '动作预览 · 三套服装 × 7 种状态（按实机尺寸放大）', fill=(235, 241, 252))
for ci, (_, label) in enumerate(COLS):
    d.text(((10 + ci * (CW + 10) + 14) * ZOOM, 44 * ZOOM), label, fill=(150, 168, 196))
for ri, (pre, _) in enumerate(ROWS):
    for ci, (name, _) in enumerate(COLS):
        im = cell(pre, name)
        card = Image.new('RGBA', (CW, CHH), (38, 42, 54, 255))
        card.paste(im, ((CW - im.width) // 2, (CHH - im.height) // 2), im)
        card = card.resize((int(CW * ZOOM), int(CHH * ZOOM)), Image.LANCZOS)
        out.paste(card, (int((10 + ci * (CW + 10)) * ZOOM),
                         int((62 + ri * (CHH + 10)) * ZOOM)), card)
out.save('action_preview.png')
print(out.size, 'saved')
