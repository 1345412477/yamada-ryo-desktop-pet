"""模拟拖拽 + 松手：看贴着超高窗口上沿时会不会反复吸附/脱附"""
import sys
import time as _rt
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QRect, QPoint, QPointF, QEvent
from PyQt5.QtGui import QMouseEvent
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()
pet.set_outfit('maid')

RECT = QRect(300, 120, 900, 1200)          # 超高窗口
table = {910001: RECT}
dp.list_app_windows = lambda own=0, scale=1.0: [(910001, RECT)]
dp._win_rect = lambda hwnd, scale=1.0: table.get(int(hwnd))

calls = []
orig_dock = pet.dock
orig_undock = pet.undock


def dock(edge, hwnd=None):
    calls.append(('dock', edge))
    orig_dock(edge, hwnd)


def undock():
    calls.append(('undock', pet.edge))
    orig_undock()


pet.dock = dock
pet.undock = undock

pet.edge = None
pet.move(700, max(0, RECT.top() - 183))
pet.maybe_dock()
app.processEvents()
print('初始吸附', pet.edge, (pet.x(), pet.y()))

# 模拟：按住 → 往下拖 40px → 松手
g = pet.frameGeometry().topLeft()
press = QPoint(g.x() + 100, g.y() + 120)


def send(kind, pos, buttons=Qt.LeftButton):
    btn = Qt.NoButton if kind == QEvent.MouseButtonRelease else Qt.LeftButton
    ev = QMouseEvent(kind, QPointF(pet.mapFromGlobal(pos)), QPointF(pos),
                     btn, buttons, Qt.NoModifier)
    QApplication.sendEvent(pet, ev)


send(QEvent.MouseButtonPress, press)
print('按下后', pet.edge, 'dragging', pet.dragging)

for dy in range(5, 45, 5):
    send(QEvent.MouseMove, QPoint(press.x(), press.y() + dy))
    app.processEvents()
print('拖到', (pet.x(), pet.y()))

send(QEvent.MouseButtonRelease, QPoint(press.x(), press.y() + 40))
app.processEvents()
print('松手后', pet.edge, (pet.x(), pet.y()))
print('dock/undock 调用序列', calls)
pet.close()
