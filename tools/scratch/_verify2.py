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


def crop(im, box, scale):
    w, h = box.width() * scale, box.height() * scale
    out = QImage(w, h, QImage.Format_RGB32)
    out.fill(QColor('#CFDBEA'))
    p = QPainter(out)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    p.drawImage(QRect(0, 0, w, h), im, box)
    p.end()
    return out


def topil(img):
    w, h = img.width(), img.height()
    b = img.bits()
    b.setsize(img.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(h, img.bytesPerLine() // 4, 4)[:, :w, :3]
    return Image.fromarray(np.ascontiguousarray(a[:, :, ::-1]))


READ_BOX = QRect(78, 176, 56, 44)
frames = [topil(crop(shot('maid', 'read', 1.0 + i / 30.0), READ_BOX, 5)) for i in range(126)]
frames[0].save('read_flip.gif', save_all=True, append_images=frames[1:], duration=33, loop=0,
               disposal=2, optimize=True)
print('read_flip.gif', len(frames), frames[0].size)

PLAY_BOX = QRect(74, 176, 84, 62)
frames = [topil(crop(shot('maid', 'play', 1.0 + i / 30.0), PLAY_BOX, 5)) for i in range(33)]
frames[0].save('play_pluck.gif', save_all=True, append_images=frames[1:], duration=33, loop=0,
               disposal=2, optimize=True)
print('play_pluck.gif', len(frames), frames[0].size)

# 对照条
def strip(path, imgs, cols):
    w, h = imgs[0].size
    sheet = Image.new('RGB', (w * cols, h * ((len(imgs) + cols - 1) // cols)), '#CFDBEA')
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet.save(path)
    print('saved', path, sheet.size)

strip('_strip_read_maid.png',
      [topil(crop(shot('maid', 'read', 4.2 * 3 + 0.62 * (i / 11.0)), QRect(88, 178, 44, 34), 9))
       for i in range(12)], 6)
strip('_strip_play_maid.png',
      [topil(crop(shot('maid', 'play', 0.55 + 0.55 * (i / 7.0)), QRect(74, 176, 84, 62), 6))
       for i in range(8)], 4)
print('ok')

