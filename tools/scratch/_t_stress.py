# -*- coding: utf-8 -*-
"""压测：把常用交互全走一遍，看有没有异常被 excepthook 记下来。"""
import sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as D

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_t_stress.log')
L = open(LOG, 'w', encoding='utf-8')


def log(*a):
    L.write(' '.join(str(x) for x in a) + '\n')
    L.flush()


D._install_crash_log()

app = QApplication(sys.argv)
D.app_holder = app
pet = D.Pet()
pet.show()

steps = []


def add(name, fn):
    steps.append((name, fn))


EXPRS = ['happy', 'sleepy', 'surprised', 'speechless', 'angry', 'bored',
         'drowsy', 'blush', 'normal']
ACTS = ['sit', 'walk', 'play', 'drink', 'read', 'music', 'game']
OUTFITS = ['maid', 'stage', 'school', 'maid']

for e in EXPRS:
    add('expr:' + e, lambda e=e: pet.set_expr(e))
for a in ACTS:
    add('act:' + a, lambda a=a: pet.start_action(a))
    add('act-stop:' + a, lambda: pet.stop_actions())
for o in OUTFITS:
    add('outfit:' + o, lambda o=o: pet.set_outfit(o))
add('head', lambda: pet.pet_head())
add('menu', lambda: D.ui.MenuCard(pet.menu_spec()).close())
add('chatbar', lambda: pet.open_chat())
add('say1', lambda: pet.chat_say('现在几点了'))
add('say2', lambda: pet.chat_say('记一下明天交周报'))
add('say3', lambda: pet.chat_say('把桌面整理一下'))
add('say4', lambda: pet.chat_say('随便聊两句'))
add('memo', lambda: pet.open_memo())
add('tasks', lambda: pet.open_tasklist())
add('look', lambda: pet.open_look_panel())
add('modelpanel', lambda: pet.open_model_panel())
add('remind', lambda: pet.open_reminder_settings())
add('closeall', lambda: [w.close() for w in (pet.memo, pet.tasklist, pet.look,
                                             pet.model_panel, pet.reminder_dialog)
                         if w is not None])

i = [0]


def step():
    if i[0] >= len(steps):
        log('ALL STEPS DONE', len(steps))
        QTimer.singleShot(1200, finish)
        return
    name, fn = steps[i[0]]
    i[0] += 1
    try:
        fn()
        log('ok   %s' % name)
    except Exception:
        log('FAIL %s -> %s' % (name, traceback.format_exc().strip().splitlines()[-1]))
    QTimer.singleShot(260, step)


def finish():
    err = os.path.join(os.path.expanduser('~'), '.yamada_pet_error.log')
    log('--- crash log ---')
    try:
        with open(err, encoding='utf-8') as f:
            tail = f.read()[-3000:]
        log(tail if '异常' in tail else '(无异常)')
    except Exception as e:
        log('log read err', e)
    log('DONE')
    L.close()
    os._exit(0)


QTimer.singleShot(1500, step)
app.exec_()
