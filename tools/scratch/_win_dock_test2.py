"""验证：贴应用窗口右边 + 窗口关闭后自动放下。"""
import ctypes, subprocess, sys, time
from PyQt5.QtWidgets import QApplication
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
nh = top_of_pid(proc.pid)[0]
app = QApplication(sys.argv)
pet = dp.Pet(); pet.show()
for _ in range(30):
    app.processEvents(); time.sleep(0.02)

rc = dp._win_rect(nh)
pet.set_outfit('stage')
pet.move(rc.right() + 60, rc.top() + 260)
pet.maybe_dock()
for _ in range(90):
    app.processEvents(); time.sleep(0.02)
print('right-edge dock: edge', pet.edge, 'geom', pet.geometry(), 'win right', dp._win_rect(nh).right())

proc.terminate()
for _ in range(40):
    app.processEvents(); time.sleep(0.02)
print('after close: dock_win', pet.dock_win, 'edge', pet.edge)
pet.close()
