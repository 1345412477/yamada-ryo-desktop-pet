# -*- coding: utf-8 -*-
"""真机抓帧（日志写文件，避免 stdout 丢失）。"""
import sys, os, traceback
import numpy as np
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QImage

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = open(os.path.join(HERE, '_t_skirt_live.log'), 'w', encoding='utf-8')


def log(*a):
    LOG.write(' '.join(str(x) for x in a) + '\n')
    LOG.flush()


sys.path.insert(0, HERE)
import desktop_pet as D

log('imported', D.CHAR_W, D.CHAR_H, D.CHAR_TOP)
app = QApplication(sys.argv)
log('app ok')
pet = D.Pet()
log('pet ok')
pet.show()
log('shown, outfit=', pet.outfit)
pet.set_outfit('maid')
log('outfit now', pet.outfit, 'pos', pet.pos().x(), pet.pos().y(),
    'size', pet.width(), pet.height())

frames = []
N = 48
step = [0]


def tick():
    try:
        pm = pet.grab()
        img = pm.toImage().convertToFormat(QImage.Format_ARGB32)
        w, h = img.width(), img.height()
        b = img.bits()
        b.setsize(img.byteCount())
        arr = np.frombuffer(b, np.uint8).reshape(h, img.bytesPerLine() // 4, 4)[:, :w]
        cw, ch = D.CHAR_W, D.CHAR_H
        x0 = int(w / 2 - cw / 2 + cw * 0.15)
        x1 = int(w / 2 + cw / 2 - cw * 0.15)
        y0 = int(D.CHAR_TOP + ch * 0.58)
        y1 = int(D.CHAR_TOP + ch * 0.96)
        sub = arr[y0:y1, x0:x1]
        m = sub[..., 3] > 200
        if m.sum() < 50:
            frames.append((0.0, 0.0))
        else:
            rgb = sub[..., :3][m].astype(np.float32)
            lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
            frames.append((float(lum.mean()),
                           float((lum > 195).mean() * 100)))
        step[0] += 1
        if step[0] == 10:
            pm.save(os.path.join(HERE, '_t_skirt_f10.png'))
            img.save(os.path.join(HERE, '_t_skirt_f10_raw.png'))
            log('snapshot saved, img', w, h)
    except Exception:
        log('tick error', traceback.format_exc()[-400:])
    if step[0] >= N:
        QTimer.singleShot(30, report)
        return
    QTimer.singleShot(60, tick)


def report():
    ls = [f[0] for f in frames]
    ws = [f[1] for f in frames]
    log('lum min %.1f max %.1f spread %.1f' % (min(ls), max(ls), max(ls) - min(ls)))
    log('white%% min %.1f max %.1f' % (min(ws), max(ws)))
    log('lum series: ' + ' '.join('%.0f' % v for v in ls))
    log('whi series: ' + ' '.join('%.0f' % v for v in ws))
    big = [(i, round(frames[i][0] - frames[i - 1][0], 1))
           for i in range(1, len(frames)) if abs(frames[i][0] - frames[i - 1][0]) > 10]
    log('jumps>10: %s count=%d' % (big[:10], len(big)))
    log('DONE')
    LOG.close()
    os._exit(0)


log('scheduling')
QTimer.singleShot(1200, tick)
app.exec_()
