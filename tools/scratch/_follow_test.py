"""贴窗口上下沿时，窗口被拖动，人物是否跟着走"""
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
pet.set_outfit(pet.outfit)


def run(secs):
    """按 30 fps 逻辑帧 + 60 fps 动作帧跑一段时间"""
    t0 = _rt.perf_counter()
    while _rt.perf_counter() - t0 < secs:
        pet.animate()
        pet._motion_tick()
        app.processEvents()
        _rt.sleep(0.016)


def drag(edge):
    pet.edge = None
    pet.dock_win = None
    table[900001] = QRect(300, 120, 900, 500)
    pet.move(600, 300)
    pet.dock(edge, 900001)
    app.processEvents()
    x0, y0 = pet.x(), pet.y()
    print('dock %-5s -> pos (%d,%d) edge=%s win=%s'
          % (edge, x0, y0, pet.edge, pet.dock_win))
    # 模拟把窗口横向拖 240px、纵向 60px，一帧一帧喂
    for i in range(1, 13):
        r = table[900001]
        table[900001] = r.translated(20, 5)
        run(0.05)
    x1, y1 = pet.x(), pet.y()
    r = table[900001]
    print('   拖完窗口 -> 窗口 (%d,%d,%d,%d) 人物 (%d,%d)'
          % (r.left(), r.top(), r.width(), r.height(), x1, y1))
    ok = abs(x1 - (x0 + 240)) <= 8 and abs(y1 - (y0 + 60)) <= 8
    print('   跟随 %s (dx=%d dy=%d)' % ('OK' if ok else 'FAIL', x1 - x0, y1 - y0))
    return ok


res = []
res.append(drag('wtop'))
res.append(drag('wbot'))

# 窗口消失 -> 0.5s 内自己下来
r = table[900001]
table.pop(900001)
pet._dw_prev = _rt.perf_counter()
run(0.8)
print('窗口消失 -> edge=%s dock_win=%s' % (pet.edge, pet.dock_win))

# 拖到屏幕外（下沿跑出屏幕）-> 自己下来
table[900001] = QRect(300, 120, 900, 500)
pet._dw_prev = _rt.perf_counter()
pet.dock('wbot', 900001)
run(0.1)
print('重新吸 wbot -> edge=%s' % pet.edge)
for i in range(30):
    r = table[900001]
    table[900001] = r.translated(0, 40)
    run(0.03)
print('窗口下沿拖出屏幕 -> edge=%s pos=(%d,%d)' % (pet.edge, pet.x(), pet.y()))
print('RESULT', 'all-ok' if all(res) else 'fail')
pet.close()
