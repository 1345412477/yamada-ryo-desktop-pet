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

def frame():
    return pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)

def card(im, scale=2):
    w,h = im.width()*scale, im.height()*scale
    out=QImage(w,h,QImage.Format_RGB32); p=QPainter(out)
    g=QLinearGradient(0,0,0,h); g.setColorAt(0,QColor('#E7ECF4')); g.setColorAt(1,QColor('#C9D3E2'))
    p.setBrush(QBrush(g)); p.setPen(Qt.NoPen); p.drawRect(out.rect())
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    p.drawImage(QRectF(0,0,w,h), im, QRectF(0,0,im.width(),im.height()))
    p.setPen(QColor('#6B7789')); p.drawLine(0,0,0,h); p.end()
    return out

def topil(img):
    w,h=img.width(),img.height(); b=img.bits(); b.setsize(img.byteCount())
    a=np.frombuffer(b,np.uint8).reshape(h,img.bytesPerLine()//4,4)[:,:w,:3]
    return Image.fromarray(np.ascontiguousarray(a[:,:,::-1].copy()))

for outfit, tag in (('maid','maid'), ('school','school')):
    pet.outfit = outfit
    pet._pk_duck_at = 1e18
    clk.t = 0.0
    pet.dock('left'); pet._pk_duck_at = 1e18
    fr=[]
    for i in range(40):
        clk.t=i/60.0; fr.append(frame())
    pet._peek_hover_test = lambda now: True
    pet._pk_hover_at = 0.9
    hf=[]
    for i in range(45):
        clk.t=0.9+i/60.0; hf.append(frame())
    pet._peek_hover_test = lambda now: False
    ims=[topil(card(fr[i])) for i in (5,14,39)] + [topil(card(hf[i])) for i in (6,14,26)]
    w,h=ims[0].size
    sheet=Image.new('RGB',(w*len(ims),h),'#C9D3E2')
    for i,im in enumerate(ims): sheet.paste(im,(i*w,0))
    sheet.save('_peek_check_%s.png'%tag)
    print('saved', tag, sheet.size)
