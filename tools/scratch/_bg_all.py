# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QPixmap, QPainter, QColor, QFont
import ui_kit as ui
import desktop_pet as D

app = QApplication(sys.argv)
pet = D.Pet(); pet.move(700, 380)
pet.open_chat()
got = {}

def s1():
    got['chat'] = pet.chatbar.grab()
    m = ui.MenuCard(pet.menu_spec()); m.show(); m.repaint()
    got['menu'] = m.grab(); m.close()
    w = D.ReminderSettings(pet); w.show()
    QTimer.singleShot(300, lambda: snap(w))
    t = ui.Toast('喝口水吧，凉的。', '山田凉'); t.show()
    QTimer.singleShot(300, lambda: (got.__setitem__('toast', t.grab()), t.close()))
    tl = D.TaskListWindow(pet); tl.show()
    QTimer.singleShot(400, lambda: snap2(tl))

def snap(w):
    got['settings'] = w.grab(); w.close()

def snap2(w):
    got['tasks'] = w.grab(); w.close()
    QTimer.singleShot(300, compose)

def compose():
    order = ['menu', 'settings', 'tasks', 'toast', 'chat']
    cells = [(k, got[k]) for k in order if k in got]
    pad = 16
    W = max(p.width() for _, p in cells) + pad * 2
    H = sum(p.height() for _, p in cells) + pad * (len(cells) + 1)
    out = QPixmap(W, H); out.fill(QColor(238, 242, 247))
    q = QPainter(out)
    y = pad
    for k, pm in cells:
        q.drawPixmap(pad, y, pm)
        y += pm.height() + pad
    q.end()
    out.save('_bg_cards_all.png')
    print('saved', out.width(), out.height(), list(got))
    app.quit()

QTimer.singleShot(700, s1)
app.exec_()
