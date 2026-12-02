"""真窗口测试：另一进程开一个超高窗口，把桌宠吸到它上沿，看会不会卡住"""
import subprocess
import time
import sys
import time as _rt
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QTimer, QPoint
import desktop_pet as dp

CHILD = r'''
import sys
from PyQt5.QtWidgets import QApplication, QWidget
app = QApplication(sys.argv)
w = QWidget()
w.setWindowTitle("TEST_TALL")
w.setGeometry(300, 60, 900, 1300)
w.show()
app.exec_()
'''

child = subprocess.Popen([sys.executable, '-c', CHILD])
time.sleep(2.0)                       # 等子窗口出来

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()
pet.set_outfit('maid')
pet.bubble_alpha = 0

hwnd = None
for _ in range(20):
    for h, rc in dp.list_app_windows(int(pet.winId()), pet._win_scale()):
        buf = None
        try:
            import ctypes
            b = ctypes.create_unicode_buffer(128)
            ctypes.windll.user32.GetWindowTextW(ctypes.c_void_p(int(h)), b, 128)
            if b.value == 'TEST_TALL':
                hwnd, wrect = int(h), rc
                buf = b.value
        except Exception:
            pass
    if hwnd:
        break
    app.processEvents()
    time.sleep(0.1)

print('找到窗口', hwnd, wrect if hwnd else None)
if hwnd:
    pet.move(700, max(0, wrect.top() - 183))
    pet.maybe_dock()
    print('吸附结果 edge =', pet.edge, 'pos =', (pet.x(), pet.y()),
          '窗口上沿 =', wrect.top())

    ticks = [0]
    paints = [0]
    orig_paint = pet.paintEvent

    def paint(ev):
        paints[0] += 1
        orig_paint(ev)

    pet.paintEvent = paint
    t0 = _rt.perf_counter()
    QTimer.singleShot(2500, app.quit)
    app.exec_()
    el = _rt.perf_counter() - t0
    print('运行 %.2fs，paint %d 次  edge=%s pos=%s'
          % (el, paints[0], pet.edge, (pet.x(), pet.y())))

pet.close()
child.terminate()
print('done')
