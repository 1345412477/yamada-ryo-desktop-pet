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
def grab():
    img=pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    b=img.bits(); b.setsize(img.byteCount())
    a=np.frombuffer(b,np.uint8).reshape(img.height(), img.bytesPerLine()//4, 4)[:,:img.width(),]
    return Image.fromarray(np.ascontiguousarray(a[:,:,[2,1,0,3]]))
BG = Image.new('RGB', (pet.width(), pet.height()), (233,238,245))
d = ImageDraw.Draw(BG)
for y in range(BG.height):
    t = y/float(BG.height)
    d.line([(0,y),(BG.width,y)], fill=(int(236-10*t), int(241-9*t), int(248-12*t)))
BG.save('_bgcache.png')
def shot():
    im = grab(); out = BG.copy(); out.paste(im,(0,0),im)
    dd = ImageDraw.Draw(out); dd.line([(0,0),(0,out.height)], fill=(126,140,162), width=2)
    return out
pet.bubble_alpha=0
# 1) 左边缘中部滑出
pet.set_outfit('school'); pet.edge=None; pet._pk_amt=0; pet._pk_hover=False; pet._pk_hv=0
pet.move(int(s.left()+6), 300); clk.t=0; pet.dock('left'); pet._pk_duck_at=1e18
pet._peek_hover_test=lambda now: False
seq=[]
for i in range(38):
    clk.t=i/60.0; pet.repaint(); pet.bubble_alpha = 0.0; seq.append(shot())
for i in range(20):
    clk.t=0.63+i/60.0; pet.repaint(); pet.bubble_alpha = 0.0; seq.append(shot())
# 2) 躲回屏后
pet._pk_duck_until=1.8
for i in range(62):
    clk.t=1.7+i/60.0; pet.repaint(); pet.bubble_alpha = 0.0; seq.append(shot())
# 3) 悬停星光
pet._peek_hover_test=lambda now: True; pet._pk_hover_at=2.7
for i in range(72):
    clk.t=2.7+i/60.0; pet.repaint(); pet.bubble_alpha = 0.0; seq.append(shot())
# 4) 换演出服、换个高度继续探
pet._peek_hover_test=lambda now: False
pet.set_outfit('stage'); pet.edge=None; pet._pk_amt=0; pet._pk_hover=False; pet._pk_hv=0
pet.move(int(s.left()+6), 150); clk.t=4.1; pet.dock('left'); pet._pk_duck_at=1e18; pet.bubble_alpha = 0.0
for i in range(34):
    clk.t=4.1+i/60.0; pet.repaint(); pet.bubble_alpha = 0.0; seq.append(shot())
for i in range(16):
    clk.t=4.66+i/60.0; pet.repaint(); pet.bubble_alpha = 0.0; seq.append(shot())
seq[0].save('peek_edge2.gif', save_all=True, append_images=seq[1:], duration=33, loop=0, optimize=True)
print('frames', len(seq), 'kb', round(__import__('os').path.getsize('peek_edge2.gif')/1024))
