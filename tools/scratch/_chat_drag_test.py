# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer, QPoint, Qt
from PyQt5.QtGui import QMouseEvent
import desktop_pet as D

app = QApplication(sys.argv)
pet = D.Pet(); pet.move(760, 380)
pet.open_chat()

def s1():
    cb = pet.chatbar
    cb.grab().save("_chat_bar4.png")
    print("size", cb.size(), "drag targets", [type(t).__name__ for t in cb._drag_targets])
    # 模拟在卡片空白处按下并拖动
    before = (cb.x(), cb.y())
    p0 = QPoint(cb.M + 10, cb.M + 8)
    p1 = QPoint(cb.M + 60, cb.M + 48)
    for ev, pos in ((QMouseEvent.MouseButtonPress, p0), (QMouseEvent.MouseMove, p1), (QMouseEvent.MouseButtonRelease, p1)):
        e = QMouseEvent(ev, pos, cb.card.mapToGlobal(pos), Qt.LeftButton,
                        Qt.LeftButton if ev != QMouseEvent.MouseButtonRelease else Qt.NoButton,
                        Qt.NoModifier)
        cb.eventFilter(cb.card, e)
    after = (cb.x(), cb.y())
    print("move", before, "->", after, "moved flag", cb._moved)
    cb.close()
    print("_off", cb._off)

def s2():
    pet.open_chat()
    print("reopened at", (pet.chatbar.x(), pet.chatbar.y()), "off", pet.chatbar._off)
    app.quit()

QTimer.singleShot(600, s1)
QTimer.singleShot(1000, s2)
app.exec_()
