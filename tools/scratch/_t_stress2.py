# -*- coding: utf-8 -*-
"""压测二：吸附 / 抓取 / 弹窗，外加故意抛异常验证崩溃兜底真的生效。"""
import sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as D

HERE = os.path.dirname(os.path.abspath(__file__))
L = open(os.path.join(HERE, '_t_stress2.log'), 'w', encoding='utf-8')


def log(*a):
    L.write(' '.join(str(x) for x in a) + '\n')
    L.flush()


D._install_crash_log()
app = QApplication(sys.argv)
pet = D.Pet()
pet.show()
scr = QApplication.primaryScreen().availableGeometry()
log('screen', scr.left(), scr.top(), scr.width(), scr.height())

steps = [
    ('dock-left', lambda: (pet.move(scr.left() - 6, scr.top() + 260), pet.maybe_dock())),
    ('hover-left', lambda: (setattr(pet, '_edge_hover', True), pet.update())),
    ('undock-1', lambda: pet.undock()),
    ('dock-right', lambda: (pet.move(scr.right() - pet.width() + 6, scr.top() + 260),
                            pet.maybe_dock())),
    ('undock-2', lambda: pet.undock()),
    ('dock-bottom', lambda: (pet.move(scr.left() + 420, scr.bottom() - pet.height() + 8),
                             pet.maybe_dock())),
    ('undock-3', lambda: pet.undock()),
    ('grab', lambda: (setattr(pet, 'grabbing', True), pet.update())),
    ('grab-off', lambda: (setattr(pet, 'grabbing', False), pet.update())),
    ('dragstate', lambda: (setattr(pet, 'dragging', True), pet.update())),
    ('drag-off', lambda: (setattr(pet, 'dragging', False), pet.update())),
    ('size-extremes', lambda: [pet.set_mult('act', 'play', v) for v in (0, 3, 1)]
     and [pet.set_mult('expr', 'normal', v) for v in (0, 3, 1)]),
    ('walk-action', lambda: pet.start_action('walk')),
    ('walk-stop', lambda: pet.stop_actions()),
    ('boom-probe', lambda: QTimer.singleShot(60, boom_slot)),
    ('after-boom', lambda: pet.set_expr('happy')),
    ('after-boom-2', lambda: pet.start_action('read')),
    ('after-boom-3', lambda: pet.stop_actions()),
]

i = [0]


def boom_slot():
    """真正的槽函数异常：不被任何 try 包住，交给 PyQt -> excepthook。"""
    raise RuntimeError('故意抛的测试异常')


def step():
    if i[0] >= len(steps):
        log('ALL DONE')
        QTimer.singleShot(800, finish)
        return
    name, fn = steps[i[0]]
    i[0] += 1
    try:
        fn()
        log('ok   %s' % name)
    except Exception:
        log('FAIL %s -> %s' % (name, traceback.format_exc().strip().splitlines()[-1]))
    QTimer.singleShot(300, step)


def finish():
    err = os.path.join(os.path.expanduser('~'), '.yamada_pet_error.log')
    log('alive=yes  widget visible=%s' % pet.isVisible())
    try:
        with open(err, encoding='utf-8') as f:
            txt = f.read()
        log('crash log has 故意抛的测试异常: %s' % ('故意抛的测试异常' in txt))
        log('--- tail ---')
        log(txt[-900:])
    except Exception as e:
        log('read err', e)
    log('DONE')
    L.close()
    os._exit(0)


QTimer.singleShot(1500, step)
app.exec_()
