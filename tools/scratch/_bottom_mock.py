"""底部吸附现状预览：桌宠扒在任务栏上沿（三套服装）。"""
import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet(); pet.setAttribute(Qt.WA_DontShowOnScreen, True); pet.show(); app.processEvents()
s = app.primaryScreen().availableGeometry()


def grab():
    img = pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    b = img.bits(); b.setsize(img.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(img.height(), img.bytesPerLine() // 4, 4)[:, :img.width(), ]
    return Image.fromarray(np.ascontiguousarray(a[:, :, [2, 1, 0, 3]]))


CW, CH = 760, 430
TB = 46                                  # 任务栏高度
canvas = Image.new('RGB', (CW, CH), (222, 229, 239))
d = ImageDraw.Draw(canvas)
for y in range(0, CH - TB, 30):
    d.line([(0, y), (CW, y)], fill=(229, 235, 243))
try:
    F = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
except Exception:
    F = ImageFont.load_default()

outfits = [('school', '校服'), ('maid', '女仆装'), ('stage', '演出服')]
xs = [30, 270, 510]
for (outfit, lab), x in zip(outfits, xs):
    pet.set_outfit(outfit); pet.bubble_alpha = 0
    pet.edge = None
    pet.dock('bottom')
    for _ in range(40):
        app.processEvents(); pet.repaint(); app.processEvents()
    im = grab()
    bb = im.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
    py = CH - TB - bb[3]                      # 让最下面那排不透明像素压在任务栏上沿
    canvas.paste(im, (x, py), im)
    d.text((x + 10, py - 20), lab, fill=(90, 102, 122), font=F)

# 任务栏
d.rectangle((0, CH - TB, CW, CH), fill=(28, 34, 46))
d.rounded_rectangle((CW // 2 - 60, CH - TB + 10, CW // 2 + 60, CH - TB + 22), radius=6, fill=(64, 72, 90))
d.text((CW // 2 - 34, CH - TB + 26), "任务栏 / 屏幕底边", fill=(150, 160, 180), font=F)

canvas.resize((int(CW * 1.6), int(CH * 1.6)), Image.LANCZOS).save('_bottom_now.png')
print('ok', (CW, CH))
pet.close()
