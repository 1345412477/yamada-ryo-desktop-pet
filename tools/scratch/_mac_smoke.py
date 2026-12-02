"""模拟 darwin 平台分支：没有 pyobjc 时应该优雅退化成"只贴屏幕边"，不崩"""
import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
import desktop_pet as dp

sys.platform = 'darwin'          # 让 desktop_pet 里的平台分支走 macOS
print('_CG =', getattr(dp, '_CG', 'missing'))
print('list_app_windows ->', dp.list_app_windows(0, 1.0))
print('_win_rect ->', dp._win_rect(12345, 1.0))

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()
pet.bubble_alpha = 0

s = QApplication.primaryScreen().availableGeometry()
pet.move(s.right() - 30, 400)
pet.maybe_dock()
print('贴右边 -> edge=%s pos=(%d,%d)' % (pet.edge, pet.x(), pet.y()))
pet.edge = None
pet.move(400, s.bottom() - 30)
pet.maybe_dock()
print('贴底边 -> edge=%s pos=(%d,%d)' % (pet.edge, pet.x(), pet.y()))
pet.animate()
pet._follow_dock_win()
app.processEvents()
print('跑一帧 animate/follow 没异常, edge=%s' % pet.edge)
pet.close()
