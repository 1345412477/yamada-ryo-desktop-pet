# -*- coding: utf-8 -*-
"""逐个状态抓一帧，量下半身白色占比：哪个状态让裙摆突然变白/变黑。"""
import sys, os
import numpy as np
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QImage
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = open(os.path.join(HERE, '_t_states.log'), 'w', encoding='utf-8')


def log(*a):
    LOG.write(' '.join(str(x) for x in a) + '\n')
    LOG.flush()


sys.path.insert(0, HERE)
import desktop_pet as D

app = QApplication(sys.argv)
pet = D.Pet()
pet.show()
pet.set_outfit('maid')
pet.blink_timer.stop()

EXPRS = ['normal', 'happy', 'sleepy', 'surprised', 'speechless', 'angry',
         'bored', 'drowsy', 'blush']
ACTS = ['sit', 'walk', 'play', 'drink', 'read', 'music', 'game']


def measure(tag, save=False):
    pm = pet.grab()
    img = pm.toImage().convertToFormat(QImage.Format_ARGB32)
    w, h, bpl = img.width(), img.height(), img.bytesPerLine()
    b = img.bits()
    b.setsize(img.byteCount())
    arr = np.frombuffer(b, np.uint8).reshape(h, bpl // 4, 4)[:, :w].copy()
    top = getattr(pet, '_char_top', D.CHAR_TOP)
    cw, ch = D.CHAR_W, D.CHAR_H
    x0 = int(w / 2 - cw / 2 + cw * 0.16)
    x1 = int(w / 2 + cw / 2 - cw * 0.16)
    y0 = int(top + ch * 0.58)
    y1 = int(top + ch * 0.96)
    sub = arr[y0:y1, x0:x1]
    m = sub[..., 3] > 200
    if not m.sum():
        log('%-12s empty' % tag)
        return 0.0
    lum = sub[..., :3][m].astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
    log('%-12s white %5.1f  lum %5.1f  cover %4.1f'
        % (tag, float((lum > 195).mean() * 100), float(lum.mean()), float(m.mean() * 100)))
    if save:
        Image.fromarray(arr[..., [2, 1, 0, 3]], 'RGBA').save(
            os.path.join(HERE, '_st_%s.png' % tag))
    return float((lum > 195).mean() * 100)


def stage_exprs():
    log('== 表情 ==')
    for e in EXPRS:
        pet.set_expr(e)
        pet.prev_expr = None
        pet.mix = 1.0
        measure(e, save=(e in ('normal', 'happy')))
    log('== 眨眼 ==')
    pet.set_expr('normal')
    pet.prev_expr = None
    pet.mix = 1.0
    vals = []
    pet.blink_active = True
    for i in range(6):
        pet.blink_i = i
        vals.append(measure('blink%d' % i, save=(i == 2)))
    pet.blink_active = False
    log('blink spread %.1f' % (max(vals) - min(vals)))
    QTimer.singleShot(250, lambda: next_act(0))


def next_act(i):
    if i >= len(ACTS):
        QTimer.singleShot(50, finish)
        return
    a = ACTS[i]
    try:
        pet.start_action(a)
    except Exception as e:
        log('start_action %s failed %s' % (a, e))
    QTimer.singleShot(1000, lambda: after(i, a))


def after(i, a):
    measure('act_' + a, save=(a in ('sit', 'play', 'read')))
    try:
        pet.stop_actions()
    except Exception:
        pass
    QTimer.singleShot(500, lambda: next_act(i + 1))


def finish():
    log('DONE')
    LOG.close()
    os._exit(0)


QTimer.singleShot(1200, stage_exprs)
app.exec_()
