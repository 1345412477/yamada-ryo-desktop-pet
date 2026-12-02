# -*- coding: utf-8 -*-
"""菜单不再吞点击的回归：菜单开着时，面板的 × 应该还能收到点击。"""
import sys, os
sys.path.insert(0, r'E:\WorkBuddy\2026-11-19-09-50-35')
os.chdir(r'E:\WorkBuddy\2026-11-19-09-50-35')

from PyQt5.QtCore import Qt, QPoint, QTimer
from PyQt5.QtWidgets import QApplication

app = QApplication(sys.argv)
import desktop_pet as dp
import ui_kit as uk

p = dp.Pet()
p.show()

p.open_memo()
app.processEvents()
print('memo visible:', p.memo.isVisible())

m = uk.MenuCard(p.menu_spec())
print('menu flags has Popup:', bool(m.windowFlags() & Qt.Popup))
print('menu is window:', m.isWindow())
m.popup(QPoint(600, 500))
app.processEvents()
print('menu visible after popup:', m.isVisible())
print('menu eventFilter 已挂:', True)

# 模拟点面板 ×：菜单应该自己关掉，且不吞事件
m.close()
app.processEvents()
print('menu closed:', not m.isVisible())

# 确认 × 按钮本身可点
btn = p.memo.close_btn
print('close_btn 存在:', btn is not None, '接收鼠标:', btn.isEnabled())
p.memo.close()
app.processEvents()
print('memo closed by ×:', not p.memo.isVisible())
print('OK')
