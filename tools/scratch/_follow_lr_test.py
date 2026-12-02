"""左右探头：窗口被拖走要跟着走；窗口挪出屏 / 缩得比她还矮时要自己下来"""
import sys, time as _rt
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QRect
import desktop_pet as dp

app = QApplication(sys.argv)
table = {900001: QRect(300, 120, 900, 500)}
dp._win_rect = lambda hwnd, scale=1.0: table.get(int(hwnd))
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()
pet.bubble_alpha = 0


def run(secs):
    t0 = _rt.perf_counter()
    while _rt.perf_counter() - t0 < secs:
        pet.animate(); pet._motion_tick(); app.processEvents(); _rt.sleep(0.012)


def dock(edge):
    pet.edge = None; pet.dock_win = None
    pet.move(600, 300)
    pet.dock(edge, 900001)
    app.processEvents()
    print('dock %-4s -> (%d,%d) edge=%s' % (edge, pet.x(), pet.y(), pet.edge))
    return pet.x(), pet.y()


res = []
# 1 正常跟随：窗口横竖挪，人物贴着窗口右边走（edge='left'）
for edge in ('left', 'right'):
    table[900001] = QRect(300, 120, 900, 500)
    x0, y0 = dock(edge)
    for i in range(6):
        r = table[900001]
        table[900001] = r.translated(30, 45)
        run(0.06)
    r = table[900001]
    want_x = r.right() if edge == 'left' else r.left() - dp.WIN_W + 1
    ok = pet.edge == edge and abs(pet.x() - want_x) <= 2
    print('  %-4s 跟随 -> (%d,%d) 期望 x=%d edge=%s %s'
          % (edge, pet.x(), pet.y(), want_x, pet.edge, 'OK' if ok else 'FAIL'))
    res.append(ok)

# 2 窗口被拖到屏幕下面 -> 放不下，自己下来
table[900001] = QRect(300, 120, 900, 500)
dock('left')
for i in range(26):
    r = table[900001]
    table[900001] = r.translated(0, 40)
    run(0.05)
    if pet.edge is None:
        print('  窗口下移 %d px 后自己下来 -> edge=%s pos=(%d,%d)'
              % ((i + 1) * 40, pet.edge, pet.x(), pet.y()))
        break
else:
    print('  窗口拖到屏底仍未下来 edge=%s' % pet.edge)
res.append(pet.edge is None)

# 3 窗口被缩得比她还矮 -> 放不下，自己下来
table[900001] = QRect(300, 120, 900, 500)
dock('right')
table[900001] = QRect(300, 120, 900, 220)
run(0.15)
print('  窗口缩到高 220 -> edge=%s pos=(%d,%d)' % (pet.edge, pet.x(), pet.y()))
res.append(pet.edge is None)

# 4 窗口被拖出屏幕右侧（贴边那条线出屏）-> 自己下来
table[900001] = QRect(300, 120, 900, 500)
dock('right')
for i in range(30):
    r = table[900001]
    table[900001] = r.translated(60, 0)
    run(0.05)
    if pet.edge is None:
        print('  窗口右移 %d px 后自己下来' % ((i + 1) * 60))
        break
else:
    print('  窗口拖出屏仍在 edge=%s' % pet.edge)
res.append(pet.edge is None)
print('RESULT', 'all-ok' if all(res) else 'fail')
pet.close()
