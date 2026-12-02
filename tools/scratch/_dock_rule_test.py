"""吸附规则校验：只吸最上层窗口、全屏时只吸桌面边、窗口上下沿"""
import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QRect
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()
pet.bubble_alpha = 0
s = app.primaryScreen().availableGeometry()
print('usable', s.left(), s.top(), s.right(), s.bottom())

W = QRect(300, 120, 900, 700)


def fake(wins):
    table = {}
    for i, r in enumerate(wins):
        table[900001 + i] = r
    dp.list_app_windows = lambda own=0, scale=1.0: [(900001 + i, r)
                                                    for i, r in enumerate(wins)]
    dp._win_rect = lambda hwnd, scale=1.0: table.get(int(hwnd))


def case(name, wins, x, y):
    fake(wins)
    pet.edge = None
    pet.dock_win = None
    pet.move(x, y)
    pet.maybe_dock()
    print('%-22s edge=%-6s pos=%s' % (name, pet.edge, (pet.x(), pet.y())))


# 1 正常窗口：人物贴着它的上沿
case('win top', [W], 700, W.top() - dp.CHAR_TOP - dp.CHAR_H // 2 - 10)
# 2 正常窗口：人物贴着它的下沿
case('win bottom', [W], 700, W.bottom() - dp.CHAR_TOP - dp.CHAR_H // 2 - 10)
# 3 正常窗口：人物贴着它右边
case('win right edge', [W], W.right() - 20, W.top() + 200)
# 4 正常窗口：人物贴着它左边
case('win left edge', [W], W.left() - 190, W.top() + 200)
# 5 全屏（最大化）窗口 → 不该吸窗口边，只认桌面边
case('fullscreen win', [QRect(s.left(), s.top(), s.width(), s.height())], 700, 900)
# 6 最上层是另一个小窗口，压住大窗口
case('stacked, top small', [QRect(900, 300, 500, 400), W], 1050, 700)
# 7 桌面右边缘（无窗口）
case('screen right', [], s.right() - 150, 600)
# 8 桌面底边（无窗口）
case('screen bottom', [], 800, s.bottom() - 150)
pet.close()
