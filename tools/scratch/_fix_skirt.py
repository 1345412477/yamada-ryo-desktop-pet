# -*- coding: utf-8 -*-
"""把女仆装正面 normal 裙底那条过宽的白荷叶边收窄，跟其它帧一致。

思路：只保留贴着轮廓的最外一圈白边（dist<=KEEP），里面多出来的白全部
涂回裙子本身的黑色。围裙、袜子、脸都不动。
"""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

A = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
SRC = os.path.join(A, 'maid_stand_normal.png')
OUT = os.path.join(A, '_t_normal_fix.png')

im = Image.open(SRC).convert('RGBA')
if im.size != (640, 960):
    im = im.resize((640, 960), Image.LANCZOS)
a = np.asarray(im).copy()
h, w = a.shape[:2]
rgb = a[:, :, :3].astype(np.float32)
al = a[:, :, 3]

lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
solid = al > 120
# 到"透明背景"的距离：轮廓上为 0，往身体内部变大
dist = cv2.distanceTransform(solid.astype(np.uint8), cv2.DIST_L2, 5)

KEEP = 9.0          # 保留的最外圈白边宽度（原始像素）
Y0, Y1 = int(h * 0.695), int(h * 0.880)
X0, X1 = int(w * 0.12), int(w * 0.88)

band = np.zeros_like(solid)
band[Y0:Y1, X0:X1] = True

white = (lum > 185) & solid
# 裙子的黑：区域内偏暗像素的中位色
dark = (lum < 55) & solid & band
if dark.sum() > 500:
    ink = np.median(rgb[dark], axis=0)
else:
    ink = np.array([43.0, 43.0, 46.0])
print('ink', ink.round(1), 'dark px', int(dark.sum()))

target = white & band & (dist > KEEP)
print('white in band', int((white & band).sum()), 'to fix', int(target.sum()))

# 只染"横向成片"的白：白袜是细竖条，面积/宽度小，用形态学筛掉
mask = (target.astype(np.uint8)) * 255
mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
keep = np.zeros_like(mask)
for i in range(1, n):
    x, y, ww, hh, area = stats[i]
    if area < 250:
        continue
    if ww < hh * 1.6:          # 竖长的多半是袜子/腿，跳过
        print('skip blob area=%d w=%d h=%d' % (area, ww, hh))
        continue
    keep[lab == i] = 255

keep = cv2.GaussianBlur(keep, (3, 3), 0).astype(np.float32) / 255.0
keep *= (dist > KEEP * 0.55).astype(np.float32)     # 边界再收一点，别啃到轮廓线
keep3 = keep[..., None]

a[:, :, :3] = np.where(keep3 > 0.01,
                       (rgb * (1 - keep3) + ink * keep3).round(),
                       rgb).astype(np.uint8)

out = Image.fromarray(a, 'RGBA')
out.save(OUT)

# ---- 对比图：现版 / 修后 / blink_2 ----
imgs = [('现版', SRC), ('收窄后', OUT), ('blink_2', os.path.join(A, 'maid_stand_blink_2.png'))]
BOX = (0.12, 0.62, 0.88, 0.95)
CW, CH = 380, 340
cells = []
for name, p in imgs:
    q = Image.open(p).convert('RGBA')
    if q.size != (640, 960):
        q = q.resize((640, 960), Image.LANCZOS)
    c = q.crop((int(640 * BOX[0]), int(960 * BOX[1]),
                int(640 * BOX[2]), int(960 * BOX[3])))
    bg = Image.new('RGBA', c.size, (244, 235, 220, 255))
    bg.alpha_composite(c)
    cells.append((name, bg.convert('RGB').resize((CW, CH), Image.LANCZOS)))

sh = Image.new('RGB', (CW * 3, CH + 26), (246, 248, 251))
d = ImageDraw.Draw(sh)
f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
for i, (nm, c) in enumerate(cells):
    sh.paste(c, (i * CW, 26))
    d.text((i * CW + 8, 6), nm, fill=(30, 40, 60), font=f)
p = os.path.join(A, '..', '_t_skirt_fix.png')
sh.save(p)

# 统计
def stat(p2):
    q = Image.open(p2).convert('RGBA')
    if q.size != (640, 960):
        q = q.resize((640, 960), Image.LANCZOS)
    b = np.asarray(q).astype(np.float32)
    sub = b[int(h * 0.60):int(h * 0.95), int(w * 0.22):int(w * 0.78)]
    m = sub[..., 3] > 140
    L = sub[..., :3][m] @ np.array([0.299, 0.587, 0.114], np.float32)
    return L.mean(), (L > 200).mean() * 100, (L < 70).mean() * 100

for nm, p3 in imgs:
    m0, w0, d0 = stat(p3)
    print('%-8s meanL=%.1f white%%=%.1f dark%%=%.1f' % (nm, m0, w0, d0))
print(p)
