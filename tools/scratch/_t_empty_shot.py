# -*- coding: utf-8 -*-
"""空任务列表的样子——确认那圈虚线框。"""
import sys, io, os, tempfile
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as D
import task_store

app = QApplication(sys.argv)


class FakePet:
    def __init__(self):
        self.cfg = dict(D.DEFAULT_CFG)
        p = os.path.join(tempfile.gettempdir(), '_tl_empty_%d.json' % os.getpid())
        self.tasks = task_store.TaskStore(p, lambda: '', lambda s: None)

    def save_cfg(self):
        pass

    def open_memo(self):
        pass

    def open_reminder_settings(self):
        pass

    def open_schedule(self):
        pass

    def open_tasklist(self):
        pass

    def say(self, *a, **k):
        pass


pet = FakePet()
w = D.TaskListWindow(pet)
w.show()


def snap():
    w.resize(w.width(), max(w.height(), 260))
    w.repaint()
    pm = w.grab()
    pm.save(r'E:\WorkBuddy\2026-11-19-09-50-35\_t_emptybox.png')
    print('saved', pm.width(), pm.height(), flush=True)
    app.quit()


QTimer.singleShot(700, snap)
app.exec_()
