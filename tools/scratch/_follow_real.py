"""真窗口跟随校验：把窗口按绝对坐标挪，逐步核对拳线是否压在窗口边线上"""
import sys, time as _rt
from PyQt5.QtWidgets import QApplication, QWidget
from PyQt5.QtCore import Qt, QPoint
import desktop_pet as dp

app = QApplication(sys.argv)
helper = QWidget()
helper.setWindowTitle('TEST_FOLLOW')
helper.resize(420, 300)
helper.move(320, 150)
helper.show()
app.processEvents()

pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()
pet.bubble_alpha = 0
hwnd = int(helper.winId())


def settle(secs):
    t0 = _rt.perf_counter()
    while _rt.perf_counter() - t0 < secs:
        pet.animate(); pet._motion_tick(); app.processEvents(); _rt.sleep(0.01)


def check(edge, label):
    rc = dp._win_rect(hwnd, pet._win_scale())
    line = rc.top() if edge == 'wtop' else rc.bottom()
    want = line - getattr(pet, '_dw_line_dy')
    got = pet.y()
    ok = pet.edge == edge and abs(got - want) <= 3
    print('%-22s rect=%s 拳线=%d 人物顶 %d (期望 %d) %s'
          % (label, rc.getRect(), line, got, want, 'OK' if ok else 'FAIL'))
    return ok


res = []
helper.move(320, 150)
settle(0.3)
pet.move(500, 300)
pet.dock('wbot', hwnd)
settle(0.3)
res.append(check('wbot', '吸下沿 起点'))
for i, (dx, dy) in enumerate([(60, 20), (60, 20), (-120, 40), (0, -60)]):
    g = helper.pos()
    helper.move(QPoint(g.x() + dx, g.y() + dy))
    settle(0.35)
    res.append(check('wbot', '下沿拖 %d' % (i + 1)))

helper.move(320, 260)
settle(0.35)
pet.move(500, 200)
pet.dock('wtop', hwnd)
settle(0.3)
res.append(check('wtop', '吸上沿 起点'))
for i, (dx, dy) in enumerate([(80, 10), (0, 90), (-100, -40)]):
    g = helper.pos()
    helper.move(QPoint(g.x() + dx, g.y() + dy))
    settle(0.35)
    res.append(check('wtop', '上沿拖 %d' % (i + 1)))

print('RESULT', 'all-ok' if all(res) else 'fail')
print('pet edge', pet.edge, 'dock_win', pet.dock_win)
pet.close(); helper.close()
