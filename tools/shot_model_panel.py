# -*- coding: utf-8 -*-
"""截「对话模型」面板：看新增的「性格」区。"""
import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, r'E:\WorkBuddy\2026-11-19-09-50-35')
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as D

app = QApplication(sys.argv)


class FakeMem(object):
    def stats(self):
        return {'facts': 7, 'notes': 2, 'hist': 12}

    def forget_all(self):
        pass


class FakeChat(object):
    def __init__(self):
        self.mem = FakeMem()


class FakePet:
    def __init__(self):
        self.cfg = dict(D.DEFAULT_CFG)
        self.cfg['llm'] = {'on': True, 'base': 'https://api.deepseek.com/v1',
                           'model': 'deepseek-flash', 'key': 'sk-test',
                           'timeout': 25, 'persona': '说话更懒一点，偶尔毒舌但别刻薄'}
        self.chat = FakeChat()

    def save_cfg(self):
        pass


pet = FakePet()
w = D.ModelPanel(pet)
w.show()


def snap():
    w.repaint()
    pm = w.grab()
    pm.save(r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_model_panel2.png')
    print('saved', pm.width(), pm.height(), flush=True)
    app.quit()


QTimer.singleShot(800, snap)
app.exec_()
