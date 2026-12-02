"""窗口上沿吸附：修复前后那两种情况各画一张"""
import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QRect
from PyQt5.QtGui import QImage
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import desktop_pet as dp

app = QApplication(sys.argv)
pet = dp.Pet()
pet.setAttribute(Qt.WA_DontShowOnScreen, True)
pet.show()
app.processEvents()
pet.set_outfit('maid')
pet.bubble_alpha = 0


def grab():
    img = pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    b = img.bits()
    b.setsize(img.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(img.height(), img.bytesPerLine() // 4, 4)[:, :img.width(), ]
    return Image.fromarray(np.ascontiguousarray(a[:, :, [2, 1, 0, 3]]))


try:
    F = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception:
    F = ImageFont.load_default()

CW, CH = 960, 420
cv = Image.new('RGB', (CW, CH), (214, 223, 236))
d = ImageDraw.Draw(cv)

cases = [('窗口上沿留得下人：拳线正好压在线上', QRect(60, 150, 380, 240), 110),
         ('窗口贴着屏幕顶：线上方站不下人 → 不吸', QRect(520, 8, 380, 240), 560)]
for lab, rc, x in cases:
    s = app.primaryScreen().availableGeometry()
    table = {920001: rc}
    dp.list_app_windows = lambda own=0, scale=1.0, rc=rc: [(920001, rc)]
    dp._win_rect = lambda hwnd, scale=1.0, rc=rc: rc
    pet.edge = None
    pet.move(x, max(rc.top() - 183, -200))
    pet.maybe_dock()
    pet.repaint()
    app.processEvents()
    im = grab()
    bb = im.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
    # 画窗口
    d.rectangle((rc.left(), max(rc.top(), 0) + 60, rc.right(), rc.top() + rc.height()),
                fill=(248, 250, 253), outline=(150, 165, 190), width=2)
    d.rectangle((rc.left(), rc.top(), rc.right(), rc.top() + 26),
                fill=(233, 239, 248), outline=(150, 165, 190), width=2)
    if pet.edge is not None:
        cv.paste(im, (x - 100 + 100, rc.top() - bb[3]), im)
    d.text((rc.left() + 6, rc.top() - 24), lab, fill=(88, 100, 120), font=F)
    d.text((rc.left() + 6, rc.top() + rc.height() + 8),
           '吸附状态：' + ('贴上沿' if pet.edge else '不吸附'), fill=(110, 122, 140), font=F)

cv.save('_wtop_fix.png')
print('ok')
pet.close()
