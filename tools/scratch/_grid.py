import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap, QTransform, QImage
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import desktop_pet as dp
app=QApplication(sys.argv)
try: F=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
except Exception: F=ImageFont.load_default()
cases=[('school','pet_assets/stand_peek_edge.png',88),
       ('maid','pet_assets/maid_stand_peek_edge.png',82),
       ('maid','pet_assets/maid_stand_peek_edge.png',96),
       ('maid','pet_assets/maid_stand_peek_edge.png',110),
       ('stage','pet_assets/stage_stand_peek_edge.png',95),
       ('stage','pet_assets/stage_stand_peek_edge.png',103),
       ('stage','pet_assets/stage_stand_peek_edge.png',110)]
tiles=[]
for name,f,W in cases:
    src=QPixmap(f)
    h=int(round(src.height()*(W/float(src.width()))))
    pm=src.scaled(W,h,Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
    img=QImage(pm.size(), QImage.Format_ARGB32); img.fill(0)
    from PyQt5.QtGui import QPainter
    p=QPainter(img); p.drawPixmap(0,0,pm); p.end()
    b=img.bits(); b.setsize(img.byteCount())
    a=np.frombuffer(b,np.uint8).reshape(img.height(), img.bytesPerLine()//4, 4)[:,:img.width(),]
    pil=Image.fromarray(np.ascontiguousarray(a[:,:,[2,1,0,3]]))
    tiles.append((f'{name} {W}', pil))
TW=max(t[1].width for t in tiles)+26; TH=max(t[1].height for t in tiles)+34
c=Image.new('RGB',(TW*len(tiles), TH),(232,236,242)); d=ImageDraw.Draw(c)
for i,(lab,im) in enumerate(tiles):
    c.paste(im,(i*TW+13, TH-8-im.height), im)
    d.line([(i*TW,0),(i*TW,TH)], fill=(126,140,162), width=3)
    d.text((i*TW+13, 8), lab, fill=(80,92,112), font=F)
c=c.resize((int(c.width*1.9), int(c.height*1.9)), Image.LANCZOS); c.save('_size_grid.png'); print(c.size)
