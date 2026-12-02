import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QPainter, QColor, QLinearGradient, QBrush, QFont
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
    a=np.frombuffer(b,np.uint8).reshape(img.height(), img.bytesPerLine()//4, 4)[:,:img.width(),:]
    return Image.fromarray(np.ascontiguousarray(a[:,:,::-1]))  # BGRA->RGBA

def dock_at(edge, y_top, outfit, t0, hover=False, settle=1.2):
    pet.edge=None; pet._pk_amt=0.0; pet._pk_node=None
    pet._pk_hover=False; pet._pk_hv=0.0
    pet.set_outfit(outfit)
    pet.move(int(s.left()+6 if edge=='left' else s.right()-pet.width()-6), int(y_top))
    clk.t=t0; pet.dock(edge)
    pet._peek_hover_test = (lambda now: True) if hover else (lambda now: False)
    for i in range(int(settle*60)):
        clk.t = t0 + i/60.0; pet.repaint()
    return grab_rgba()

# ---------- 1) 屏幕模拟图：不同高度 ----------
MOCK_W, MOCK_H = 640, 470
mock = Image.new('RGB', (MOCK_W, MOCK_H), (226, 232, 241))
d = ImageDraw.Draw(mock)
d.rectangle([0,0,MOCK_W-1,MOCK_H-1], outline=(176,188,204))
d.line([(0,0),(0,MOCK_H)], fill=(120,134,156), width=2)
d.line([(MOCK_W-1,0),(MOCK_W-1,MOCK_H)], fill=(120,134,156), width=2)
cases = [('left', 20, 'school', 0.0), ('left', 150, 'maid', 1.0), ('left', 300, 'stage', 2.0), ('right', 90, 'school', 3.0)]
for edge, y, outfit, t0 in cases:
    im = dock_at(edge, y, outfit, t0, settle=1.4)
    px = 0 if edge=='left' else MOCK_W - pet.width()
    py = pet.y()
    mock.paste(im, (px, max(0,int(py*MOCK_H/ s.height()) if py< MOCK_H else 0)), im)
mock.save('_peek_pos_mock.png')
print('mock ok', [pet.y() for _ in range(1)])

# ---------- 2) 动作 GIF（左边缘、屏幕中部） ----------
seq=[]
school_top = 300
# 滑出
pet.edge=None; pet._pk_amt=0.0; pet.move(int(s.left()+6), school_top)
clk.t=0.0; pet.dock('left'); pet._pk_duck_at=1e18
pet._peek_hover_test=lambda now: False
for i in range(40):
    clk.t=i/60.0; pet.repaint(); seq.append(grab_rgba().convert('RGB'))
for i in range(24):
    clk.t=0.7+i/60.0; pet.repaint(); seq.append(grab_rgba().convert('RGB'))
# 躲一下
pet._pk_duck_until = 2.0
for i in range(70):
    clk.t=1.9+i/60.0; pet.repaint(); seq.append(grab_rgba().convert('RGB'))
# 悬停星空
pet._peek_hover_test=lambda now: True; pet._pk_hover_at=3.1
for i in range(78):
    clk.t=3.1+i/60.0; pet.repaint(); seq.append(grab_rgba().convert('RGB'))
# 演出服 换着探
pet._peek_hover_test=lambda now: False
pet.set_outfit('stage'); pet.edge=None; pet._pk_amt=0.0; pet.move(int(s.left()+6), 200)
clk.t=4.4; pet.dock('left'); pet._pk_duck_at=1e18
for i in range(40):
    clk.t=4.4+i/60.0; pet.repaint(); seq.append(grab_rgba().convert('RGB'))
for i in range(20):
    clk.t=5.07+i/60.0; pet.repaint(); seq.append(grab_rgba().convert('RGB'))
bg = seq[0].copy(); bg.paste((233,238,245), (0,0,bg.width,bg.height))
seq[0].save('peek_edge2.gif', save_all=True, append_images=seq[1:], duration=33, loop=0, disposal=2)
print('gif frames', len(seq), 'size', seq[0].size)
