import sys
sys.path.insert(0, r"E:\WorkBuddy\2026-11-19-09-50-35")
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QRect
app = QApplication([])
s = app.primaryScreen().grabWindow(0)
crop = s.copy(QRect(1140, 330, 340, 420))
crop.scaled(crop.width()*2, crop.height()*2).save(r"E:\WorkBuddy\2026-11-19-09-50-35\_exe_maid_shot.png")
print("ok", crop.width(), crop.height())
