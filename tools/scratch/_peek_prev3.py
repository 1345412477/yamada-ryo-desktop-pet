import sys, math
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtGui import QImage, QPainter, QColor, QLinearGradient, QBrush, QFont
import numpy as np
from PIL import Image
import desktop_pet as dp, time as _rt
class C:
    t=0.0
    def perf_counter(self): return self.t
clk=C(); dp.time=clk; clk.time=_rt.time
app=QApplication(sys.argv); pet=dp.Pet(); pet.setAttribute(Qt.WA_DontShowOnScreen, True); pet.show(); app.processEvents()
s=app.primaryScreen().availableGeometry()

def shoot(edge, y_top, outfit, clock, hover=False, amt_done=True):
    pet.outfit=outfit if outfit in pet.outfits else 'school'
    pet.set_outfit(pet.outfit) if hasattr(pet,'set_outfit') else None
    pet.edge=None; pet._pk_amt=0.0; pet._pk_node=None
    pet.move(int(s.left()+6 if edge=='left' else s.right()-pet.width()-6), int(y_top))
    pet.geometry  # noqa
    clk.t=clock; pet.dock(edge)
    if hover:
        pet._peek_hover_test=lambda now: True
    clk.t=clock+2.0
    for i in range(40):
        clk.t=clock+2.0+i/60.0; app.processEvents()
        pet.repaint()
    return pet.grab().toImage().convertToFormat(QImage.Format_RGB32)

def topil(img):
    b=img.bits(); b.setsize(img.byteCount())
    a=np.frombuffer(b,np.uint8).reshape(img.height(),img.bytesPerLine()//4,4)[:,:img.width(),:3]
    return Image.fromarray(np.ascontiguousarray(a[:,:,::-1].copy()))

tiles=[]
tiles.append(('校服 左·靠上', shoot('left', 60, 'school', 0.0)))
tiles.append(('校服 左·中间', shoot('left', 360, 'school', 1.0)))
tiles.append(('校服 左·悬停', shoot('left', 360, 'school', 2.0, hover=True)))
tiles.append(('女仆装 左·靠下', shoot('left', 700, 'maid', 3.0)))
tiles.append(('演出服 右·中间', shoot('right', 360, 'stage', 4.0)))
tiles.append(('演出服 右·悬停', shoot('right', 360, 'stage', 5.0, hover=True)))

TW,TH=pet.width(), pet.height()
strip=Image.new('RGB',(TW*len(tiles), TH+26),(233,238,245))
from PIL import ImageDraw
d=ImageDraw.Draw(strip)
for i,(lab,im) in enumerate(tiles):
    strip.paste(topil(im),(TW*i,24))
    d.text((TW*i+6,6), lab, fill=(90,100,120))
strip=strip.resize((strip.width*2, strip.height*2), Image.LANCZOS)
strip.save('_peek_pos_strip.png'); print('ok', strip.size)
