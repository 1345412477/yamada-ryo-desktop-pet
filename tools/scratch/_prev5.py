import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage
import numpy as np
from PIL import Image, ImageDraw
import desktop_pet as dp, time as _rt
class C:
    t=0.0
    def perf_counter(self): return self.t
clk=C(); dp.time=clk; clk.time=_rt.time
app=QApplication(sys.argv); pet=dp.Pet(); pet.setAttribute(Qt.WA_DontShowOnScreen, True); pet.show(); app.processEvents()
s=app.primaryScreen().availableGeometry()

def grab_rgba():
    img = pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    b=img.bits(); b.setsize(img.byteCount())
    a=np.frombuffer(b,np.uint8).reshape(img.height(), img.bytesPerLine()//4, 4)[:,:img.width(),]
    return Image.fromarray(np.ascontiguousarray(a[:,:,[2,1,0,3]]))

K = 0.42
MOCK_W, MOCK_H = int(s.width()*K), int(s.height()*K)
mock = Image.new('RGB', (MOCK_W, MOCK_H), (228,234,242))
d = ImageDraw.Draw(mock)
d.line([(0,0),(0,MOCK_H)], fill=(130,144,166), width=2)
d.line([(MOCK_W-1,0),(MOCK_W-1,MOCK_H)], fill=(130,144,166), width=2)
for yy in range(0, MOCK_H, 40):
    d.line([(0,yy),(MOCK_W,yy)], fill=(236,241,247))
cases = [('left', 40, 'school', 0.0), ('left', 190, 'maid', 1.0), ('left', 330, 'stage', 2.0), ('right', 120, 'school', 3.0)]
for edge, y, outfit, t0 in cases:
    pet.edge=None; pet._pk_amt=0.0; pet._pk_node=None; pet._pk_hover=False; pet._pk_hv=0.0
    pet.set_outfit(outfit); pet.bubble_alpha=0.0
    pet.move(int(s.left()+6 if edge=='left' else s.right()-pet.width()-6), int(y))
    clk.t=t0; pet.dock(edge)
    pet._peek_hover_test=lambda now: False
    for i in range(84):
        clk.t=t0+i/60.0; pet.repaint()
    im = grab_rgba().resize((int(pet.width()*K), int(pet.height()*K)), Image.LANCZOS)
    px = 0 if edge=='left' else MOCK_W-im.width
    mock.paste(im, (px, int(pet.y()*K)), im)
mock.save('_peek_pos_mock.png'); print('ok', mock.size)
