# -*- coding: utf-8 -*-
"""把表情倍率调成小数，反复跑 animate，确认不再抛 TypeError。"""
import sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PyQt5.QtWidgets import QApplication
import desktop_pet as D

app = QApplication(sys.argv)
pet = D.Pet()
pet.hide()
pet.blink_timer.stop()
pet.idle_timer.stop()

pet.cfg['expr'] = {'normal': 0.5, 'happy': 1.5, 'bored': 2.5, 'sleepy': 0.5}
pet.cfg['act'] = {'play': 0.5, 'walk': 2.5}

bad = 0
seen = {}
for i in range(400):
    pet.expr_left = 0                      # 每次都触发一次表情抽签
    try:
        pet.animate()
    except Exception:
        bad += 1
        if bad == 1:
            print('FAIL at iter', i)
            print(traceback.format_exc()[-500:])
    seen[pet.expr] = seen.get(pet.expr, 0) + 1

print('iterations 400  exceptions', bad)
print('expr distribution', seen)
print('PASS' if bad == 0 else 'FAIL')
os._exit(0)
