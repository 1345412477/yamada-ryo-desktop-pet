"""旧版趴边三套，按同一头围对齐到任务栏，量拳头大小（用于对比女仆装）"""
from PIL import Image, ImageDraw, ImageFont
import numpy as np


def face_span(im):
    p = np.array(im); R, G, B, A = [p[:, :, i].astype(int) for i in range(4)]
    skin = (A > 100) & (R > 205) & (R < 252) & (G > 185) & (G < 232) & (B > 170) & (B < 220) & (R - B > 12)
    h, w = skin.shape
    best = 0
    for y in range(int(h * 0.10), int(h * 0.45)):
        c = np.where(skin[y])[0]
        if len(c):
            best = max(best, int(c.max() - c.min() + 1))
    return best


TARGET = 52
CW, CH, TB = 900, 380, 44
canvas = Image.new('RGB', (CW, CH), (223, 230, 240))
d = ImageDraw.Draw(canvas)
for y in range(0, CH - TB, 30):
    d.line([(0, y), (CW, y)], fill=(231, 237, 245))
try:
    F = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception:
    F = ImageFont.load_default()

for i, (tag, lab) in enumerate([('stand_peek', '校服'), ('maid_stand_peek', '女仆装'), ('stage_stand_peek', '演出服')]):
    im = Image.open('pet_assets/%s.png' % tag).convert('RGBA')
    bb = im.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
    im = im.crop(bb)
    fw = face_span(im)
    k = TARGET / float(fw)
    im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    px = 40 + i * 280
    py = CH - TB - im.height + 2
    canvas.paste(im, (px, py), im)
    a = np.array(im)[:, :, 3] > 16
    # 手所在的高度带：画面最下面 25%
    band = a[int(im.height * 0.75):, :]
    xs = [np.where(r)[0] for r in band if r.any()]
    span = max(int(x.max() - x.min() + 1) for x in xs) if xs else 0
    d.text((px, py - 20), '%s  底部跨度 %d px' % (lab, span), fill=(88, 100, 120), font=F)

d.rectangle((0, CH - TB, CW, CH), fill=(27, 33, 44))
d.line((0, CH - TB, CW, CH - TB), fill=(96, 110, 136), width=2)
canvas.resize((int(CW * 1.5), int(CH * 1.5)), Image.LANCZOS).save('_bottom_old3.png')
print('ok')
