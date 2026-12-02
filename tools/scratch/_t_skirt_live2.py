# -*- coding: utf-8 -*-
"""真机连抓 90 帧，把'裙子最白'和'裙子最黑'的帧存下来，看到底差在哪。"""
import sys, os, traceback
import numpy as np
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QImage

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = open(os.path.join(HERE, '_t_skirt_live2.log'), 'w', encoding='utf-8')


def log(*a):
    LOG.write(' '.join(str(x) for x in a) + '\n')
    LOG.flush()


sys.path.insert(0, HERE)
import desktop_pet as D

app = QApplication(sys.argv)
pet = D.Pet()
pet.show()
pet.set_outfit('maid')
pet.blink_timer.stop()          # 先排除眨眼
log('outfit', pet.outfit, 'win', pet.width(), pet.height(),
    'char', D.CHAR_W, D.CHAR_H)

samples = []
step = [0]
N = 90


def grab_rgb():
    pm = pet.grab()
    img = pm.toImage().convertToFormat(QImage.Format_ARGB32)
    w, h, bpl = img.width(), img.height(), img.bytesPerLine()
    b = img.bits()
    b.setsize(img.byteCount())
    arr = np.frombuffer(b, np.uint8).reshape(h, bpl // 4, 4)[:, :w]
    return pm, arr.copy()


def tick():
    try:
        pm, arr = grab_rgb()
        top = getattr(pet, '_char_top', D.CHAR_TOP)
        cw, ch = D.CHAR_W, D.CHAR_H
        w = arr.shape[1]
        x0 = int(w / 2 - cw / 2 + cw * 0.18)
        x1 = int(w / 2 + cw / 2 - cw * 0.18)
        y0 = int(top + ch * 0.60)
        y1 = int(top + ch * 0.94)
        sub = arr[y0:y1, x0:x1]
        m = sub[..., 3] > 200
        if m.sum() < 50:
            white = 0.0
        else:
            rgb = sub[..., :3][m].astype(np.float32)
            lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
            white = float((lum > 195).mean() * 100)
        samples.append((white, step[0], pm.copy()))
        step[0] += 1
    except Exception:
        log('tick error', traceback.format_exc()[-300:])
    if step[0] >= N:
        QTimer.singleShot(20, report)
        return
    QTimer.singleShot(55, tick)


def report():
    ws = [s[0] for s in samples]
    log('white%% min %.1f max %.1f spread %.1f' % (min(ws), max(ws), max(ws) - min(ws)))
    log('series: ' + ' '.join('%.1f' % v for v in ws))
    lo = min(samples, key=lambda s: s[0])
    hi = max(samples, key=lambda s: s[0])
    lo[2].save(os.path.join(HERE, '_dbg_skirt_lo.png'))
    hi[2].save(os.path.join(HERE, '_dbg_skirt_hi.png'))
    log('lo frame %d white %.1f | hi frame %d white %.1f'
        % (lo[1], lo[0], hi[1], hi[0]))
    log('state now: expr=%s action=%s blink=%s mix=%.2f fade=%d'
        % (pet.expr, pet.action, pet.blink_active, getattr(pet, 'mix', -1),
           len(getattr(pet, '_fade_prev', None) or [])))
    log('DONE')
    LOG.close()
    os._exit(0)


QTimer.singleShot(1400, tick)
app.exec_()
