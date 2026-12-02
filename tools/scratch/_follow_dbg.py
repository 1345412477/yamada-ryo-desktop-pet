"""调试：wtop 跟随为什么 x 不动"""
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

pet.move(600, 300)
pet.dock('wtop', 900001)
print('dock ->', pet.x(), pet.y(), 'edge', pet.edge, 'dw_dx', getattr(pet, '_dw_dx', None),
      'line_dy', getattr(pet, '_dw_line_dy', None))

for i in range(1, 5):
    r = table[900001]
    table[900001] = r.translated(20, 5)
    for _ in range(2):
        pet.animate()
        pet._motion_tick()
        app.processEvents()
    print(i, 'rect', table[900001].getRect(), '-> pet', (pet.x(), pet.y()),
          'edge', pet.edge, 'dock_win', pet.dock_win, 'wmoved', round(pet._dw_moved_at, 3))
    _rt.sleep(0.03)
pet.close()
