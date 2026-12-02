"""真机验证：开一个记事本窗口，把桌宠丢到它的左/右边上，看是否收纳并跟随。"""
import ctypes, subprocess, sys, time
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
import desktop_pet as dp

u = ctypes.windll.user32


def top_of_pid(pid):
    out = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, _l):
        p = ctypes.c_ulong(0)
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u.IsWindowVisible(h) and u.GetWindowTextLengthW(h) > 0:
            buf = ctypes.create_unicode_buffer(64)
            u.GetClassNameW(h, buf, 64)
            if buf.value == 'Notepad':
                out.append(int(h))
        return True

    u.EnumWindows(cb, None)
    return out


proc = subprocess.Popen(['notepad.exe'])
time.sleep(1.6)
hwnds = top_of_pid(proc.pid)
print('notepad hwnd', hwnds)
if not hwnds:
    sys.exit('no notepad window')
nh = hwnds[0]
u.SetWindowPos(ctypes.c_void_p(nh), ctypes.c_void_p(0), 700, 300, 900, 640, 0x0040)

time.sleep(0.4)
app = QApplication(sys.argv)
pet = dp.Pet(); pet.show()
for _ in range(30):
    app.processEvents(); time.sleep(0.02)

sc = app.primaryScreen()
print('screen', sc.geometry(), 'dpr', sc.devicePixelRatio())
print('notepad logical', dp._win_rect(nh))
print('candidates', [ (h, r) for h, r in dp.list_app_windows(int(pet.winId())) ][:6])

# 丢到记事本左边（离左边框 10px 以内）
rc = dp._win_rect(nh)
pet.set_outfit('school')
pet.move(rc.left() - 100, rc.top() + 200)
pet.maybe_dock()
for _ in range(90):
    app.processEvents(); time.sleep(0.02)
print('docked edge', pet.edge, 'dock_win', pet.dock_win, 'geom', pet.geometry())

# 把记事本往前挪 120px、往下挪 80px，看桌宠跟不跟
u.SetWindowPos(ctypes.c_void_p(nh), ctypes.c_void_p(0), 820, 380, 900, 640, 0x0040)
for _ in range(60):
    app.processEvents(); time.sleep(0.02)
print('after move geom', pet.geometry(), 'expected left', dp._win_rect(nh).left() - pet.width() + 1)

from PIL import ImageGrab
shot = ImageGrab.grab()
shot.save('_win_dock_shot.png')
r = dp._win_rect(nh)
f = sc.devicePixelRatio()
box = (int((r.left() - pet.width()) * f) - 20, int(r.top() * f) - 10,
       int((r.right() + pet.width()) * f) + 20, int(r.bottom() * f) + 10)
shot.crop(box).save('_win_dock_crop.png')
print('shot ok', shot.size)
pet.close()
proc.terminate()
