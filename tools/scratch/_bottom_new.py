"""底部吸附新版效果预览（不含星光，先看构图）"""
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

TARGET = 52          # 与站姿同一头围（站姿约 56，这里略收一点）


def face(path):
    im = Image.open(path).convert("RGBA"); p = np.array(im); h, w, _ = p.shape
    R, G, B, A = p[:, :, 0].astype(int), p[:, :, 1].astype(int), p[:, :, 2].astype(int), p[:, :, 3].astype(int)
    skin = (A > 100) & (R > 205) & (R < 252) & (G > 185) & (G < 232) & (B > 170) & (B < 220) & (R - B > 12)
    best = 0
    for y in range(int(h * 0.15), int(h * 0.62)):
        c = np.where(skin[y])[0]
        if len(c):
            best = max(best, int(c.max() - c.min() + 1))
    return best, w, h


CW, CH, TB = 980, 470, 46
canvas = Image.new('RGB', (CW, CH), (223, 230, 240))
d = ImageDraw.Draw(canvas)
for y in range(0, CH - TB, 32):
    d.line([(0, y), (CW, y)], fill=(230, 236, 244))
try:
    F = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception:
    F = ImageFont.load_default()

items = [('school', '校服', 60), ('maid', '女仆装', 360), ('stage', '演出服', 660)]
shadow_layer = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
ds = ImageDraw.Draw(shadow_layer)
for tag, lab, x in items:
    path = 'peek_out/bot_%s_matte.png' % tag
    fw, w, h = face(path)
    k = TARGET / float(fw)
    im = Image.open(path).convert('RGBA').resize((max(1, int(w * k)), max(1, int(h * k))), Image.LANCZOS)
    px = x + (200 - im.width) // 2
    py = CH - TB - im.height
    # 接触阴影：手掌压在任务栏上沿的那一窄条
    ds.rounded_rectangle((px + 8, CH - TB - 10, px + im.width - 8, CH - TB + 6), radius=10, fill=(20, 26, 40, 90))
    canvas.paste(im, (px, py), im)
    d.text((px + 4, py - 22), lab, fill=(88, 100, 120), font=F)

shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(7))
canvas = Image.alpha_composite(canvas.convert('RGBA'), shadow_layer)

d = ImageDraw.Draw(canvas)
d.rectangle((0, CH - TB, CW, CH), fill=(27, 33, 44))
# 任务栏上沿一道细亮线，代表"屏沿"
d.line((0, CH - TB, CW, CH - TB), fill=(96, 110, 136), width=2)
d.rounded_rectangle((CW // 2 - 64, CH - TB + 12, CW // 2 + 64, CH - TB + 26), radius=7, fill=(60, 68, 84))
d.text((CW // 2 - 40, CH - TB + 30), "任务栏 / 屏幕底边", fill=(148, 158, 178), font=F)

canvas.convert('RGB').resize((int(CW * 1.35), int(CH * 1.35)), Image.LANCZOS).save('_bottom_new.png')
print('ok')
