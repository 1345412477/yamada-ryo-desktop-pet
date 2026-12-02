import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtGui import QImage, QPainter, QColor, QLinearGradient, QBrush
import numpy as np
from PIL import Image
import desktop_pet as dp, time as _rt
class C:
    t=0.0
    def perf_counter(self): return self.t
clk=C(); dp.time=clk; clk.time=_rt.time
app=QApplication(sys.argv); pet=dp.Pet(); pet.setAttribute(Qt.WA_DontShowOnScreen, True); pet.show(); app.processEvents()
pet.outfit='school'

def frame():
    return pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)

def card(im, scale=2):
    w,h=im.width()*scale, im.height()*scale
    out=QImage(w,h,QImage.Format_RGB32); p=QPainter(out)
    g=QLinearGradient(0,0,0,h); g.setColorAt(0,QColor('#E9EEF5')); g.setColorAt(1,QColor('#C7D1E0'))
    p.setBrush(QBrush(g)); p.setPen(Qt.NoPen); p.drawRect(out.rect())
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    p.drawImage(QRectF(0,0,w,h), im, QRectF(0,0,im.width(),im.height()))
    p.setPen(QColor('#77839A')); p.drawLine(0,0,0,h); p.end()
    return out

def topil(img):
    w,h=img.width(),img.height(); b=img.bits(); b.setsize(img.byteCount())
    a=np.frombuffer(b,np.uint8).reshape(h,img.bytesPerLine()//4,4)[:,:w,:3]
    return Image.fromarray(np.ascontiguousarray(a[:,:,::-1].copy()))

seq=[]
# 1) 吸附瞬间从屏后滑出（0.7s）
pet._pk_duck_at=1e18; clk.t=0.0; pet.dock('left'); pet._pk_duck_at=1e18
for i in range(42):
    clk.t=i/60.0; seq.append(topil(card(frame(),1)))
# 2) 停一会儿 + 偶尔浮动（1.2s）
for i in range(30):
    clk.t=0.7+i/60.0; seq.append(topil(card(frame(),1)))
# 3) 缩回屏后躲一下再探出（1.4s）
pet._pk_duck_until=2.1
for i in range(84):
    clk.t=1.9+i/60.0; seq.append(topil(card(frame(),1)))
# 4) 鼠标移上去：星光 + 多探出一点（1.6s）
pet._peek_hover_test=lambda now: True
pet._pk_hover_at=3.3
for i in range(96):
    clk.t=3.3+i/60.0; seq.append(topil(card(frame(),1)))
# 5) 鼠标移开收回（0.6s）
pet._peek_hover_test=lambda now: False
for i in range(36):
    clk.t=4.9+i/60.0; seq.append(topil(card(frame(),1)))
seq[0].save('peek_edge.gif', save_all=True, append_images=seq[1:], duration=33, loop=0, disposal=2)
print('frames', len(seq), seq[0].size)
