# -*- coding: utf-8 -*-
"""双屏行为验证：拖到副屏不吸回主屏、朝向按所在屏判断、镜像还在。"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as D

app = QApplication(sys.argv)
pet = D.Pet()
pet.hide()

print('屏幕数', len(app.screens()))
for s in app.screens():
    print('  ', s.name(), s.geometry(), s.availableGeometry())

def probe(tag):
    print('%-18s x=%4d y=%4d  所在屏=%s  face=%2d  mix=%.2f  edge=%s'
          % (tag, pet.x(), pet.y(), pet.screen_rect(), pet.face,
             pet.face_mix(__import__('time').perf_counter()), pet.edge))

# 1) 副屏：拖过去之后不该被吸回主屏
pet.move(2200, 200)
pet.update_facing(instant=True)
probe('副屏 2200')

# 2) 松手（模拟）
pet.moved = True
pet.maybe_dock()
probe('副屏松手后')

# 3) 副屏右半边：朝向应翻成 +1
pet.move(3700, 200)
pet.update_facing(instant=True)
probe('副屏最右 3700')

# 4) 主屏左半边：应 -1
pet.move(200, 200)
pet.update_facing(instant=True)
probe('主屏左 200')

# 5) 主屏右半边：应 +1
pet.move(1200, 200)
pet.update_facing(instant=True)
probe('主屏右 1200')

# 6) undock 不该把人拉回主屏
pet.move(2200, 300)
pet.edge = 'right'
pet.undock()
probe('副屏 undock')

print('done')
pet.hide()
QTimer.singleShot(50, app.quit)
app.exec_()
