# -*- coding: utf-8 -*-
"""面板开关回归：菜单项状态、toggle 语义、收托盘时连带收起。"""
import sys, os
sys.path.insert(0, r'E:\WorkBuddy\2026-11-19-09-50-35')
os.chdir(r'E:\WorkBuddy\2026-11-19-09-50-35')

from PyQt5.QtWidgets import QApplication
app = QApplication(sys.argv)

import desktop_pet as dp

p = dp.Pet()
p.show()

spec = p.menu_spec()
items = {s[1]: s[3] for s in spec if s[0] == 'item'}
print('初始 checked:', items)

p.open_memo()
app.processEvents()
print('memo 打开后 checked:', {s[1]: s[3] for s in p.menu_spec() if s[0] == 'item'}['memo'])
print('memo isVisible:', p.memo.isVisible())

p.toggle_panel('memo')
app.processEvents()
print('toggle 一次后 memo isVisible:', p.memo.isVisible())

p.toggle_panel('memo')
app.processEvents()
print('toggle 两次后 memo isVisible:', p.memo.isVisible())

p.open_tasklist()
p.open_reminder_settings()
app.processEvents()
print('tasklist/settings 可见:', p.tasklist.isVisible(), p.settings.isVisible())
p.close_panels()
app.processEvents()
print('close_panels 之后:', p.tasklist.isVisible(), p.settings.isVisible(), p.memo.isVisible())

print('OK')
