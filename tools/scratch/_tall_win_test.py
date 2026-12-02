"""复现：贴超高窗口上沿会不会卡住"""
import sys
import time as _rt
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QRect, QTimer, QPoint
import desktop_pet as dp


class FakeCursor:
    pt = QPoint(0, 0)

    @staticmethod
    def pos():
        return FakeCursor.pt


dp.QCursor = FakeCursor

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()
pet.set_outfit('maid')
pet.bubble_alpha = 0
s = app.primaryScreen().availableGeometry()


def run_case(name, rect, hold=1.6):
    table = {910000: rect}
    dp.list_app_windows = lambda own=0, scale=1.0: [(910000, rect)]
    dp._win_rect = lambda hwnd, scale=1.0: table.get(int(hwnd))
    pet.edge = None
    pet.move(700, max(0, rect.top() - 183))
    ok = True
    t0 = _rt.perf_counter()
    try:
        pet.maybe_dock()
        print('%-28s edge=%-6s pos=%s' % (name, pet.edge, (pet.x(), pet.y())))
        FakeCursor.pt = QPoint(pet.x() + 100, pet.y() + 120)
        QTimer.singleShot(int(hold * 1000), app.quit)
        app.exec_()
    except Exception as e:
        ok = False
        print(name, 'EXCEPTION', e)
    print('   elapsed %.2fs ok=%s edge=%s pos=%s' % (_rt.perf_counter() - t0, ok,
                                                     pet.edge, (pet.x(), pet.y())))


# 比屏幕还高、顶边在屏外
run_case('tall, top off-screen', QRect(300, -200, 900, 1200))
# 顶边贴着屏幕顶
run_case('tall, top at 0', QRect(300, 0, 900, 1030))
# 正常高度
run_case('normal', QRect(300, 120, 900, 600))
print('done')
pet.close()
