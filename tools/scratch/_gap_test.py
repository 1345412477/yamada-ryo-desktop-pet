"""把记事本摆到屏幕中间，桌宠分别贴它的左右边，贴边处各裁一条特写看有没有缝。"""
import ctypes, subprocess, sys, time
from PyQt5.QtWidgets import QApplication
from PIL import Image, ImageGrab, ImageDraw
import desktop_pet as dp

u = ctypes.windll.user32
p = subprocess.Popen(["notepad.exe"]); time.sleep(1.8)
h = []
@ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
def cb(w, _l):
    q = ctypes.c_ulong(0); u.GetWindowThreadProcessId(w, ctypes.byref(q))
    if q.value == p.pid:
        h.append(int(w))
    return True
u.EnumWindows(cb, None)
nh = h[0]
u.SetWindowPos(ctypes.c_void_p(nh), None, 480, 260, 720, 520, 0x0014)
u.SetForegroundWindow(ctypes.c_void_p(nh)); time.sleep(0.6)

app = QApplication(sys.argv)
pet = dp.Pet(); pet.show()
for _ in range(20):
    app.processEvents()
sc = pet._win_scale()
print('scale', sc, 'notepad', dp._win_rect(nh, sc))
r0 = dp._win_rect(nh, sc)

shots = {}
for edge, x in (('right', r0.left() - 200 + 1), ('left', r0.right())):
    pet.set_outfit('maid'); pet.bubble_alpha = 0
    pet.edge = None; pet._pk_amt = 0; pet._pk_node = None; pet._pk_hover = False; pet._pk_hv = 0
    pet.move(x, r0.top() + 60)
    pet.maybe_dock()
    for _ in range(110):
        app.processEvents(); time.sleep(0.02)
    print(edge, 'geom', pet.geometry())
    shots[edge] = (pet.geometry().left(), pet.geometry().top())

shot = ImageGrab.grab()
rows = []
for edge, (px, py) in shots.items():
    if edge == 'right':
        box = (px + 150, py + 40, px + 210, py + 240)      # 窗口左边界附近
    else:
        box = (px - 30, py + 40, px + 60, py + 240)        # 窗口右边界附近
    rows.append((edge, shot.crop(box).resize((int((box[2]-box[0])*2.2), int((box[3]-box[1])*2.2)), Image.LANCZOS)))

W = sum(im.width for _, im in rows) + 20
H = max(im.height for _, im in rows) + 24
out = Image.new('RGB', (W, H), (232, 238, 246))
d = ImageDraw.Draw(out)
x = 0
for edge, im in rows:
    out.paste(im, (x, 24)); x += im.width + 20
out.save('_gap_cmp.png')
print('ok', out.size)
pet.close(); p.terminate()
