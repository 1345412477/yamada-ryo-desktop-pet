# -*- coding: utf-8 -*-
"""离屏渲染 UI 预览：把自绘浮层贴到一张模拟桌面照上，检查通透度与可读性。"""
import os
import sys
import tempfile

import numpy as np
from PyQt5.QtCore import Qt, QPoint, QRectF, QPointF
from PyQt5.QtGui import (QColor, QPainter, QPixmap, QImage, QLinearGradient, QBrush,
                         QRadialGradient, QFont)
from PyQt5.QtWidgets import QApplication

app = QApplication(sys.argv)
app.setAttribute(Qt.AA_EnableHighDpiScaling, True)

import ui_kit as ui
import desktop_pet as dp
import task_store as ts


def backdrop(w, h):
    """一张伪摄影背景：冷调窗光 + 散景，用来检验玻璃的通透度。"""
    img = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, w * 0.4, h)
    g.setColorAt(0.0, QColor('#5C7590'))
    g.setColorAt(0.45, QColor('#8FA6B8'))
    g.setColorAt(1.0, QColor('#3E4E60'))
    p.fillRect(0, 0, w, h, QBrush(g))
    rnd = np.random.RandomState(7)
    for i in range(26):
        cx, cy = rnd.randint(0, w), rnd.randint(0, h)
        r = rnd.randint(60, 300)
        c = QColor(255, 250, 240) if i % 3 else QColor(150, 190, 230)
        c.setAlpha(rnd.randint(10, 34))
        rg = QRadialGradient(QPointF(cx, cy), r)
        rg.setColorAt(0.0, c)
        c2 = QColor(c)
        c2.setAlpha(0)
        rg.setColorAt(1.0, c2)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(rg))
        p.drawEllipse(QPointF(cx, cy), r, r)
    # 一点点竖向光带，像窗框的投影
    for x in (120, 470, 900, 1240):
        lg = QLinearGradient(x, 0, x + 90, 0)
        lg.setColorAt(0.0, QColor(255, 255, 255, 0))
        lg.setColorAt(0.5, QColor(255, 255, 255, 16))
        lg.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(x, 0, 90, h, QBrush(lg))
    p.end()
    return QPixmap.fromImage(img)


class FakePet:
    outfit = 'school'
    cfg = {
        'water_on': True, 'water_min': 30, 'water_next': 0,
        'stand_on': True, 'stand_min': 45, 'stand_next': 0,
        'memo_on': False, 'memo_min': 60, 'memo_next': 0,
        'popup_on': True,
    }

    def _fmt_left(self, s):
        s = max(0, int(s))
        return '%d:%02d' % (s // 60, s % 60)

    def _fmt_dur(self, s):
        s = max(0, int(s))
        return '%d 分 %02d 秒' % (s // 60, s % 60)

    def test_reminder(self, k):
        pass

    def preview_popup(self):
        pass

    def open_schedule(self):
        pass

    def preview_schedule(self, text=''):
        pass

    def preview_bubble(self):
        pass

    def start_datetime(self, *a):
        pass

    def cancel_timer(self):
        pass

    def toggle_reminder(self, k):
        pass

    def set_reminder_minutes(self, k, v):
        pass

    def set_popup_mode(self, on):
        pass

    def save_cfg(self):
        pass

    def snooze_reminder(self, kind, tid=None):
        pass

    def open_tasklist(self):
        pass

    def on_tasks_changed(self, why=None):
        pass

    def card_portrait(self, kind):
        for name in ('card_drink_school.png', 'stand_normal.png'):
            path = dp.res_path(name)
            if os.path.exists(path):
                return QPixmap(path)
        return QPixmap()

    def memo_text(self):
        return '· 下午三点交预算表\n· 记得买拨片\n· 周五排练'

    def open_memo(self):
        pass


fake = FakePet()
import time
fake.cfg['water_next'] = time.time() + 12 * 60 + 41
fake.cfg['stand_next'] = time.time() + 33 * 60 + 5

# ---- 任务列表：真数据层 + 假备忘录，勾选/删除都走同一套接口 ---------------
PREVIEW_MEMO = {'text': '· 下午三点交预算表\n· 记得买拨片\n'
                        '· 周五排练完把谱子发给老师\n· 贝斯弦松了，换一套\n✓ 给琴箱除潮'}
_store_path = os.path.join(tempfile.gettempdir(), 'pet_preview_tasks.json')
try:
    os.remove(_store_path)
except OSError:
    pass
fake.tasks = ts.TaskStore(_store_path, lambda: PREVIEW_MEMO['text'],
                          lambda t: PREVIEW_MEMO.update(text=t))
_now = time.time()
fake.tasks.add_timer('下午三点交预算表', _now + 19 * 60 + 26, False)
fake.tasks.add_timer('吃药', _now + 3 * 3600 + 25 * 60, False)
fake.tasks.add_timer('练琴 30 分钟', _now + 86400 + 9 * 3600, True)
fake.tasks.timers.append({'id': 'r9', 'text': '给管理处的发票', 'due': _now - 900,
                          'repeat': False, 'done': True, 'done_at': _now - 800})
fake.tasks.rev += 1


def spec():
    return [
        ('header', 'YAMADA RYO', '站姿中'),
        ('label', '换装'),
        ('chips', [('school', '校服', True), ('maid', '女仆装', False),
                   ('stage', '演出服', False)]),
        ('label', '动作'),
        ('chips', [('@stand', '站姿', True), ('sit', '坐下', False),
                   ('walk', '行走', False), ('play', '弹贝斯', False),
                   ('drink', '喝水', False), ('read', '看书', False),
                   ('music', '听音乐', False), ('game', '玩游戏', False)]),
        ('sep',),
        ('item', 'tasks', '任务列表', False, '5'),
        ('item', 'memo', '备忘录', False, '>'),
        ('item', 'settings', '提醒设置', False, '>'),
        ('sep',),
        ('item', 'hide', '隐藏到托盘', False, ''),
        ('item', 'quit', '退出', False, ''),
    ]


def grab(widget):
    widget.setAttribute(Qt.WA_DontShowOnScreen, True)
    widget.show()
    app.processEvents()
    pm = widget.grab()
    return pm


def compose(items, out, size=(1480, 980), bg=backdrop):
    canvas = QPixmap(*size)
    canvas.fill(Qt.transparent)
    p = QPainter(canvas)
    p.drawPixmap(0, 0, bg(*size))
    for w, x, y in items:
        pm = grab(w)
        p.drawPixmap(x, y, pm)
        x2, y2 = x + pm.width(), y + pm.height()
    p.end()
    canvas.save(out)
    print('saved', out)


menu = ui.MenuCard(spec())
compose([(menu, 78, 54)], 'ui_menu.png')

settings = dp.ReminderSettings(fake)
memo = dp.MemoWindow(True, lambda: True, True)
dialog = dp.ReminderDialog(fake, 'timer', '时间到了，别忘了三点前把预算表交上去。')
compose([(settings, 40, 40), (memo, 760, 40), (dialog, 760, 600)],
        'ui_panels.png', size=(1500, 1180))

memo_d = dp.ReminderDialog(fake, 'memo', '该翻一眼备忘录了。')
compose([(memo_d, 60, 60)], 'ui_dialog_memo.png', size=(700, 620))

# ---- 玻璃通知条（替掉系统托盘气泡）--------------------------------------
avatar = QPixmap(dp.res_path('tray.png'))
t_new = ui.Toast('猫耳山田凉桌宠', '……喝口水吧，嗓子都干了。', avatar, 5.5)
t_new._left = 5.5 * 0.86
t_old = ui.Toast('定时提醒', '……时间到了，别忘了三点前把预算表交上去。', avatar, 5.5)
t_old._left = 5.5 * 0.38
compose([(t_old, 560, 44), (t_new, 560, 210)], 'ui_toast.png', size=(900, 356))

sched = dp.ScheduleSheet(fake)
compose([(menu, 70, 60), (sched, 430, 60)],
        'ui_schedule.png', size=(1120, 700))

tasks_win = dp.TaskListWindow(fake)
_empty_path = os.path.join(tempfile.gettempdir(), 'pet_preview_tasks_empty.json')
try:
    os.remove(_empty_path)
except OSError:
    pass
_keep = fake.tasks
fake.tasks = ts.TaskStore(_empty_path, lambda: '', lambda t: None)
empty_win = dp.TaskListWindow(fake)
fake.tasks = _keep
compose([(tasks_win, 50, 20), (empty_win, 620, 20)],
        'ui_tasks.png', size=(1180, 740))

conf = ui.ConfirmSheet('删除任务', '「下午三点交预算表」\n删掉后备忘录里这一行也会一起消失，不能撤销。')
compose([(conf, 70, 70)], 'ui_confirm.png', size=(520, 300))
print('done')
