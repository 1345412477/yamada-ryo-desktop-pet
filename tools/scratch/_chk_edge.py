import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage
import numpy as np
from PIL import Image
import desktop_pet as dp, time as _rt


class C:
    t = 0.0

    def perf_counter(self):
        return self.t


clk = C(); dp.time = clk; clk.time = _rt.time
app = QApplication(sys.argv)
pet = dp.Pet(); pet.setAttribute(Qt.WA_DontShowOnScreen, True); pet.show(); app.processEvents()
s = app.primaryScreen().availableGeometry()


def grab():
    img = pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    b = img.bits(); b.setsize(img.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(img.height(), img.bytesPerLine() // 4, 4)[:, :img.width(), ]
    return Image.fromarray(np.ascontiguousarray(a[:, :, [2, 1, 0, 3]]))


out = []
cases = [('left', 'maid'), ('right', 'maid'), ('left', 'stage'), ('right', 'stage'), ('left', 'school'), ('right', 'school')]
for edge, outfit in cases:
    pet.edge = None; pet._pk_amt = 0; pet._pk_node = None; pet._pk_hover = False; pet._pk_hv = 0
    pet.set_outfit(outfit); pet.bubble_alpha = 0
    pet.move(int(s.left()) if edge == 'left' else int(s.right() - pet.width() + 1), 200)
    clk.t = 1.0
    pet.dock(edge); pet._peek_hover_test = lambda now: False
    for i in range(120):
        clk.t = 1.0 + i / 60.0
        pet.repaint()
    out.append(grab())
W = max(i.width for i in out); H = sum(i.height for i in out)
sheet = Image.new('RGB', (W, H), (229, 235, 243))
yy = 0
for i in out:
    bg = Image.new('RGBA', i.size, (229, 235, 243, 255)); bg.alpha_composite(i)
    sheet.paste(bg.convert('RGB'), (0, yy)); yy += i.height
sheet = sheet.resize((int(W * 1.6), int(H * 1.6)), Image.LANCZOS)
sheet.save('_chk_edges.png')
print('ok', sheet.size)
