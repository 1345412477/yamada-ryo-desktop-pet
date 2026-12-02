# -*- coding: utf-8 -*-
"""验证：PyQt5 槽函数抛异常会不会直接终止进程；自定义 excepthook 能否兜住。"""
import sys
import traceback

MODE = sys.argv[1] if len(sys.argv) > 1 else 'plain'
LOG = []


def hook(t, v, tb):
    LOG.append('hook caught: %s: %s' % (t.__name__, v))
    sys.stderr.write(''.join(traceback.format_exception(t, v, tb)))

if MODE == 'hook':
    sys.excepthook = hook

from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QApplication

app = QApplication([])


def boom():
    raise RuntimeError('boom in slot')


QTimer.singleShot(60, boom)
QTimer.singleShot(400, lambda: (print('SURVIVED', MODE, LOG), app.quit()))
app.exec_()
print('EXITED-CLEAN')
