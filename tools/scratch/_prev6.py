import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage
import numpy as np
from PIL import Image, ImageDraw, ImageFont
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
def dock(edge,y,outfit,t0):
    pet.edge=None; pet._pk_amt=0.0; pet._pk_node=None; pet._pk_hover=False; pet._pk_hv=0.0
    pet.set_outfit(outfit); pet.bubble_alpha=0.0
    pet.move(int(s.left()+6 if edge=='left' else s.right()-pet.width()-6), int(y))
    clk.t=t0; pet.dock(edge); pet._peek_hover_test=lambda now: False
    for i in range(90):
        clk.t=t0+i/60.0; pet.repaint()
# ----- 模拟图 -----
try:
    F=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
except Exception:
    F=ImageFont.load_default()
K=0.42; MW,MH=int(s.width()*K), int(s.height()*K)
mock=Image.new('RGB',(MW,MH),(228,234,242)); d=ImageDraw.Draw(mock)
for yy in range(0,MH,36): d.line([(0,yy),(MW,yy)],fill=(235,240,246))
d.line([(0,0),(0,MH)],fill=(120,136,160),width=3); d.line([(MW-1,0),(MW-1,MH)],fill=(120,136,160),width=3)
cases=[('left',30,'school','校服·顶部'),('left',180,'maid','女仆装·中上'),('left',340,'stage','演出服·中下'),('right',110,'school','右边缘·任意高度')]
for edge,y,outfit,lab in cases:
    dock(edge,y,outfit,0.0+len(lab))
    im=grab_rgba().resize((int(pet.width()*K),int(pet.height()*K)),Image.LANCZOS)
    px=0 if edge=='left' else MW-im.width; py=int(pet.y()*K)
    mock.paste(im,(px,py),im)
    tx = 100 if edge=='left' else MW-160
    d.line([(0,py+im.height//2),(tx-8,py+im.height//2)], fill=(150,166,188))
    d.text((tx, py+im.height//2-9), lab, fill=(88,100,120), font=F)
mock.save('_peek_pos_mock.png')
# ----- GIF -----
seq=[]
pet.set_outfit('school'); pet.bubble_alpha=0.0
pet.edge=None; pet._pk_amt=0.0; pet._pk_hover=False; pet._pk_hv=0.0
pet.move(int(s.left()+6), 300); clk.t=0.0; pet.dock('left'); pet._pk_duck_at=1e18
pet._peek_hover_test=lambda now: False
for i in range(38):
    clk.t=i/60.0; pet.repaint(); seq.append(grab_rgba().convert('RGB'))
for i in range(22):
    clk.t=0.63+i/60.0; pet.repaint(); seq.append(grab_rgba().convert('RGB'))
pet._pk_duck_until=1.8
for i in range(66):
    clk.t=1.7+i/60.0; pet.repaint(); seq.append(grab_rgba().convert('RGB'))
pet._peek_hover_test=lambda now: True; pet._pk_hover_at=2.8
for i in range(78):
    clk.t=2.8+i/60.0; pet.repaint(); seq.append(grab_rgba().convert('RGB'))
pet._peek_hover_test=lambda now: False
dock('left',180,'stage',4.2)
for i in range(36):
    clk.t=4.3+i/60.0; pet.repaint(); seq.append(grab_rgba().convert('RGB'))
for i in range(18):
    clk.t=4.9+i/60.0; pet.repaint(); seq.append(grab_rgba().convert('RGB'))
seq[0].save('peek_edge2.gif', save_all=True, append_images=seq[1:], duration=33, loop=0, disposal=2)
print('gif', len(seq))
# 抽帧检查
ims=[Image.open('peek_edge2.gif')]
for idx in (10,50,100,140,200,240,260):
    try:
        from PIL import ImageSequence
    except Exception: pass
print('saved')
