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
pet.setAttribute(Qt.WA_DontShowOnScreen, True); pet.show(); app.processEvents()

def shot(outfit, action, t):
    pet.outfit = outfit; pet.action = action; pet.action_frames = None
    pet.action_t0 = time.perf_counter() - t
    pet.action_left = 90.0; pet._fade_t0 = 0.0; pet._fade_prev = None
    return pet.grab().toImage().convertToFormat(QImage.Format_RGB32)

def zoom(im, box, s, bg='#DDE7F2'):
    w, h = box.width()*s, box.height()*s
    out = QImage(w, h, QImage.Format_RGB32); out.fill(QColor(bg))
    p = QPainter(out); p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    p.drawImage(QRect(0,0,w,h), im, box); p.end(); return out

def topil(img):
    w, h = img.width(), img.height()
    b = img.bits(); b.setsize(img.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(h, img.bytesPerLine()//4, 4)[:, :w, :3]
    return Image.fromarray(np.ascontiguousarray(a[:, :, ::-1]))

BOX = QRect(84, 174, 50, 38)
frames = [topil(zoom(shot('maid', 'read', 0.02 + i/20.0), BOX, 7)) for i in range(int(4.2*20))]
frames[0].save('read_flip_zoom.gif', save_all=True, append_images=frames[1:], duration=50, loop=0,
               disposal=2, optimize=True)
print('read_flip_zoom.gif', len(frames), frames[0].size)
