# -*- coding: utf-8 -*-
import sys, time
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QRect
from PyQt5.QtGui import QImage, QPainter, QColor
from PIL import Image
import numpy as np
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()

def shot(outfit, action, t):
    pet.outfit = outfit
    pet.action = action
    pet.action_frames = None
    pet.action_t0 = time.perf_counter() - t
    pet.action_left = 90.0
    pet._fade_t0 = 0.0
    pet._fade_prev = None
    return pet.grab().toImage().convertToFormat(QImage.Format_RGB32)

def card(im, scale=2, bg='#CFDBEA'):
    w, h = im.width() * scale, im.height() * scale
    out = QImage(w, h, QImage.Format_RGB32)
    out.fill(QColor(bg))
    p = QPainter(out)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    p.drawImage(QRect(0, 0, w, h), im, QRect(0, 0, im.width(), im.height()))
    p.end()
    return out

def topil(img):
    w, h = img.width(), img.height()
    b = img.bits(); b.setsize(img.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(h, img.bytesPerLine() // 4, 4)[:, :w, :3]
    return Image.fromarray(np.ascontiguousarray(a[:, :, ::-1]))

def strip(path, imgs, cols):
    w, h = imgs[0].size
    sheet = Image.new('RGB', (w * cols, h * ((len(imgs) + cols - 1) // cols)), '#CFDBEA')
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet.save(path)
    print('saved', path, sheet.size)

strip('_win_play_maid.png', [topil(card(shot('maid', 'play', 0.55 * i / 7.0 + 0.02))) for i in range(8)], 4)
strip('_win_read_maid.png', [topil(card(shot('maid', 'read', 4.2 * 2 + 0.62 * i / 7.0))) for i in range(8)], 4)
print('ok')
