import os, sys
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as dp
app = QApplication(sys.argv)
pet = dp.Pet(); pet.show()
def go():
    pet.pet_head()
    print("expr", pet.expr, "expr_left", pet.expr_left,
          "seconds %.1f~" % (pet.expr_left / 30.0))
    app.quit()
QTimer.singleShot(700, go)
app.exec_()
