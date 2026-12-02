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
    pet.outfit = outfit; pet.action = action; pet.action_frames = None
    pet.action_t0 = time.perf_counter() - t
    pet.action_left = 90.0
    pet._fade_t0 = 0.0; pet._fade_prev = None
    return pet.grab().toImage().convertToFormat(QImage.Format_RGB32)

def zoom(im, box, s, bg='#E8EFF7'):
    w, h = box.width() * s, box.height() * s
    out = QImage(w, h, QImage.Format_RGB32); out.fill(QColor(bg))
    p = QPainter(out); p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    p.drawImage(QRect(0, 0, w, h), im, box); p.end()
    return out

def topil(img):
    w, h = img.width(), img.height()
    b = img.bits(); b.setsize(img.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(h, img.bytesPerLine() // 4, 4)[:, :w, :3]
    return Image.fromarray(np.ascontiguousarray(a[:, :, ::-1]))

CHAR = QRect(40, 84, 120, 196)
fps = 30
# 弹贝斯：3 拍 1.65s 一循环
frames = [topil(zoom(shot('maid', 'play', 0.02 + i / fps), CHAR, 3)) for i in range(int(1.65 * fps))]
frames[0].save('play_pluck.gif', save_all=True, append_images=frames[1:], duration=33, loop=0,
               disposal=2, optimize=True)
print('play_pluck.gif', len(frames), frames[0].size)

# 看书：4.2s 一整圈（含一次翻页）
frames = [topil(zoom(shot('maid', 'read', 0.02 + i / fps), CHAR, 3)) for i in range(int(4.2 * fps))]
frames[0].save('read_flip.gif', save_all=True, append_images=frames[1:], duration=33, loop=0,
               disposal=2, optimize=True)
print('read_flip.gif', len(frames), frames[0].size)
