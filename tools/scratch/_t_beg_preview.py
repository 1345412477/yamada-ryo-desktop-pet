import os, sys
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as dp
import pet_llm

app = QApplication(sys.argv)
pet = dp.Pet()
pet.show()

def go():
    print("broke?", pet_llm.is_broke('账户余额不足，去平台充值'),
          pet_llm.is_broke('接口报错 400：{"message":"Insufficient Balance"}'),
          pet_llm.is_broke('连不上：timeout'))
    print("alert ->", pet.broke_alert('账户余额不足'))

QTimer.singleShot(1200, go)
def shot():
    pet.grab().save(os.path.join(ROOT, r"tools\shots\_live_beg.png"))
    print("action:", pet.action, "size", pet.width(), pet.height())
    app.quit()
QTimer.singleShot(3800, shot)
app.exec_()
