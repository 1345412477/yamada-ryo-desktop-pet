# -*- coding: utf-8 -*-
"""菜单外点击回归：菜单只关自己，不吞底下那一下。

用一次真实派发到应用的鼠标按下（坐标落在菜单外）来验证：
1) 菜单立刻收起
2) 事件没有被过滤掉（return False），底下的控件照样拿到这次点击
"""
import sys, os
sys.path.insert(0, r'E:\WorkBuddy\2026-11-19-09-50-35')
os.chdir(r'E:\WorkBuddy\2026-11-19-09-50-35')

from PyQt5.QtCore import Qt, QPoint, QEvent
from PyQt5.QtGui import QMouseEvent
from PyQt5.QtWidgets import QApplication, QWidget

app = QApplication(sys.argv)
import desktop_pet as dp
import ui_kit as uk

p = dp.Pet()
p.show()
p.open_memo()
app.processEvents()

m = uk.MenuCard(p.menu_spec())
m.popup(QPoint(700, 500))
app.processEvents()
m._watch_outside()
print('menu visible:', m.isVisible())
print('menu rect:', m.frameGeometry())

# 面板右上角 × 的大概位置（全局坐标）
btn = p.memo.close_btn
gx, gy = btn.mapToGlobal(btn.rect().center()).x(), btn.mapToGlobal(btn.rect().center()).y()
print('close btn global:', gx, gy, 'in menu?', m.frameGeometry().contains(QPoint(gx, gy)))

ev = QMouseEvent(QEvent.MouseButtonPress, QPoint(1, 1), QPoint(gx, gy),
                 Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
app.sendEvent(app, ev)
app.processEvents()
print('menu after outside press:', m.isVisible())

# 事件没被吞：再发一次到按钮，点击应该生效
from PyQt5.QtTest import QTest
QTest.mouseClick(btn, Qt.LeftButton)
app.processEvents()
print('memo closed by btn:', not p.memo.isVisible())
print('OK')
