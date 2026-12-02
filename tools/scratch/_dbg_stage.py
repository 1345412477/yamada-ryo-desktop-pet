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
def topil(img):
    b=img.bits(); b.setsize(img.byteCount())
    a=np.frombuffer(b,np.uint8).reshape(img.height(),img.bytesPerLine()//4,4)[:,:img.width(),:3]
    return Image.fromarray(np.ascontiguousarray(a[:,:,::-1].copy()))
pet.set_outfit('stage')
tiles=[]
for expr in ('normal','blink_3','blush','happy','surprised'):
    pet.expr=expr; pet.mix=1.0; clk.t=1.0; app.processEvents(); pet.repaint()
    tiles.append((expr, topil(pet.grab().toImage().convertToFormat(QImage.Format_RGB32))))
pet.edge=None
for act in ('guitar','read','drink','music','walk'):
    pet.action=act; pet.action_t0=0.35; clk.t=1.0; app.processEvents(); pet.repaint()
    tiles.append((act, topil(pet.grab().toImage().convertToFormat(QImage.Format_RGB32))))
W,H=pet.width(),pet.height()
strip=Image.new('RGB',(W*len(tiles), H+22),(233,238,245)); d=ImageDraw.Draw(strip)
for i,(n,im) in enumerate(tiles):
    strip.paste(im,(W*i,20)); d.text((W*i+6,4), n, fill=(90,100,120))
strip=strip.resize((int(strip.width*1.6), int(strip.height*1.6)), Image.LANCZOS)
strip.save('_stage_frames.png'); print('ok')
