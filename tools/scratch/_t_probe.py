import os, sys
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
sys.path.insert(0, ROOT)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.show()

def probe():
    ks = [k for k in pet.body_cache.keys() if 'question' in str(k) or 'eat' in str(k)]
    print("cache keys:", ks)
    print("outfit:", repr(pet.outfit), "pose:", repr(pet.pose))
    pet.start_action('question')
    print("action:", pet.action, "t0:", pet.action_t0)
    fr = pet.display_frames()
    print("frames:", len(fr), [x[0].size() for x in fr])
    print("SWAP:", dp.PLAY_SWAP_SECS.get('question'))
    app.quit()

QTimer.singleShot(800, probe)
app.exec_()
