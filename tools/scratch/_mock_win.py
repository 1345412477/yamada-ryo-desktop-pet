"""模拟图：桌宠收纳到应用窗口的左右边缘（假窗口，界面风格与桌宠一致）。"""
import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()

W, H = 940, 470
WIN = (215, 60)                       # 假窗口在画布里的位置
WW, WH = 470, 330


def grab():
    img = pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    b = img.bits(); b.setsize(img.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(img.height(), img.bytesPerLine() // 4, 4)[:, :img.width(), ]
    return Image.fromarray(np.ascontiguousarray(a[:, :, [2, 1, 0, 3]]))


canvas = Image.new('RGB', (W, H), (226, 232, 241))
d = ImageDraw.Draw(canvas)
for y in range(0, H, 34):
    d.line([(0, y), (W, y)], fill=(233, 238, 245))
try:
    F = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
    F2 = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
except Exception:
    F = F2 = ImageFont.load_default()

# 假的"应用窗口"：圆角浅卡 + 一条淡色标题栏
box = (WIN[0], WIN[1], WIN[0] + WW, WIN[1] + WH)
mask = Image.new('L', canvas.size, 0)
ImageDraw.Draw(mask).rounded_rectangle(box, radius=10, fill=255)
card = Image.new('RGB', canvas.size, (252, 253, 255))
canvas = Image.composite(card, canvas, mask)
d = ImageDraw.Draw(canvas)
d.rounded_rectangle(box, radius=10, outline=(208, 219, 232), width=1)
d.rounded_rectangle((box[0], box[1], box[2], box[1] + 30), radius=10, fill=(240, 244, 250))
d.text((box[0] + 14, box[1] + 8), "某个应用窗口", fill=(96, 110, 130), font=F)
for i in range(7):
    yy = box[1] + 56 + i * 24
    d.rounded_rectangle((box[0] + 18, yy, box[0] + 18 + 150 + (i * 23) % 120, yy + 8),
                        radius=4, fill=(228, 234, 242))

cases = [('right', WIN[0] - 200 + 1, WIN[1] + 60, 'school', '贴窗口左边'),
         ('left', WIN[0] + WW, WIN[1] + 40, 'maid', '贴窗口右边')]
for edge, x, y, outfit, lab in cases:
    pet.set_outfit(outfit)
    pet.bubble_alpha = 0
    pet.edge = edge; pet._pk_amt = 1.0; pet._pk_hv = 0.0
    pet._pk_hover = False; pet._pk_node = None
    pet._pk_last = None; pet._pk_duck_until = 1e9
    pet._peek_hover_test = lambda now: False
    pet.move(x, y)
    for i in range(40):
        app.processEvents()
        pet.update(); app.processEvents()
    im = grab()
    canvas.paste(im, (x, y), im)
    d.text((x + 6, y - 18), lab, fill=(86, 98, 118), font=F2)

canvas = canvas.resize((int(W * 1.25), int(H * 1.25)), Image.LANCZOS)
canvas.save('_win_edge_mock.png')
print('ok', canvas.size)
pet.close()
