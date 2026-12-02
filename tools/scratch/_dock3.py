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
tiles=[]
for outfit in ('school','maid','stage'):
    pet.edge=None; pet._pk_amt=0; pet._pk_node=None; pet._pk_hover=False; pet._pk_hv=0
    pet.set_outfit(outfit); pet.bubble_alpha=0
    pet.move(int(s.left()+6), 300); clk.t=0; pet.dock('left'); pet._pk_duck_at=1e18
    pet._peek_hover_test=lambda now: False
    for i in range(100):
        clk.t=i/60.0; pet.repaint()
    im=grab(); tiles.append(im)
    print(outfit, 'art px', pet.edge_peek[outfit]['left'][0].size())
W,H=pet.width(), pet.height()
c=Image.new('RGB',(W*3, H),(232,236,242))
for i,im in enumerate(tiles):
    c.paste(im,(W*i,0),im)
d=ImageDraw.Draw(c)
for i in range(3): d.line([(W*i,0),(W*i,H)], fill=(120,134,156), width=2)
c=c.resize((int(c.width*2.2), int(c.height*2.2)), Image.LANCZOS); c.save('_dock_cmp3.png'); print('ok')
