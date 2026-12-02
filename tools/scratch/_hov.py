import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage
import numpy as np
from PIL import Image
import desktop_pet as dp, time as _rt
class C:
    t=0.0
    def perf_counter(self): return self.t
clk=C(); dp.time=clk; clk.time=_rt.time
app=QApplication(sys.argv); pet=dp.Pet(); pet.setAttribute(Qt.WA_DontShowOnScreen, True); pet.show(); app.processEvents()
def grab():
    img=pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    b=img.bits(); b.setsize(img.byteCount())
    a=np.frombuffer(b,np.uint8).reshape(img.height(), img.bytesPerLine()//4, 4)[:,:img.width(),]
    return Image.fromarray(np.ascontiguousarray(a[:,:,[2,1,0,3]]))
pet.set_outfit('school'); pet.bubble_alpha=0
pet.edge=None; pet.move(6, 300); clk.t=0; pet.dock('left'); pet._pk_duck_at=1e18
pet._peek_hover_test=lambda now: True; pet._pk_hover_at=0.0
frames=[]
for i in range(60):
    clk.t=0.3+i/60.0; pet.repaint(); im=grab(); frames.append(im)
sel=[frames[0], frames[8], frames[16], frames[26], frames[40], frames[56]]
tiles=[]
for im in sel:
    bg=Image.new('RGB',(140,240),(233,238,245)); bg.paste(im,(0,0),im)
    tiles.append(bg.crop((0,40,140,235)))
W,H=tiles[0].size
s=Image.new('RGB',(W*len(tiles),H),(233,238,245))
for i,t in enumerate(tiles): s.paste(t,(W*i,0))
s=s.resize((int(s.width*2.4),int(s.height*2.4)), Image.LANCZOS)
s.save('_hover_png.png'); print('ok')
