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
def grab():
    img=pet.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    b=img.bits(); b.setsize(img.byteCount())
    a=np.frombuffer(b,np.uint8).reshape(img.height(), img.bytesPerLine()//4, 4)[:,:img.width(),]
    return Image.fromarray(np.ascontiguousarray(a[:,:,[2,1,0,3]]))
try: F=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
except Exception: F=ImageFont.load_default()
K=0.42; MW,MH=int(s.width()*K), int(s.height()*K)
mock=Image.new('RGB',(MW,MH),(229,235,243)); d=ImageDraw.Draw(mock)
for yy in range(0,MH,36): d.line([(0,yy),(MW,yy)],fill=(236,241,247))
d.line([(0,0),(0,MH)],fill=(120,136,160),width=3); d.line([(MW-1,0),(MW-1,MH)],fill=(120,136,160),width=3)
cases=[('left',40,'school','校服·靠上'),('left',200,'maid','女仆装·中间'),('left',350,'stage','演出服·靠下'),('right',120,'stage','右边缘·任意高度')]
for edge,y,outfit,lab in cases:
    pet.edge=None; pet._pk_amt=0; pet._pk_node=None; pet._pk_hover=False; pet._pk_hv=0
    pet.set_outfit(outfit); pet.bubble_alpha=0
    pet.move(int(s.left()+6 if edge=='left' else s.right()-pet.width()-6), int(y))
    clk.t=len(lab); pet.dock(edge); pet._peek_hover_test=lambda now: False
    for i in range(100): clk.t=len(lab)+i/60.0; pet.repaint()
    im=grab().resize((int(pet.width()*K), int(pet.height()*K)), Image.LANCZOS)
    px=0 if edge=='left' else MW-im.width; py=int(pet.y()*K)
    mock.paste(im,(px,py),im)
    tx=110 if edge=='left' else MW-170
    d.line([(0,py+im.height//2),(tx-8,py+im.height//2)], fill=(152,168,190))
    d.text((tx, py+im.height//2-9), lab, fill=(86,98,118), font=F)
mock.save('_peek_pos_mock2.png'); print('ok', mock.size)
