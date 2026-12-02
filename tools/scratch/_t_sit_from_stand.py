# -*- coding: utf-8 -*-
"""用站姿的闭眼，直接搬到坐姿上

量出来：站姿和坐姿的虹膜 bbox x 完全一致（210-391），y 只差 22px。
说明两套立绘的脸部布局是同一套模板，眼睛尺寸位置都没变。
所以把 stand_blink_3 里「眼睛这块的变化区」整块上移 22px 盖到 sit_normal 上，
线稿、皮肤、阴影都是原画，比自己画靠谱。
"""
import os
import numpy as np
from PIL import Image, ImageFilter

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_sit_from_stand'
os.makedirs(OUT, exist_ok=True)

DY = 22          # 站姿 -> 坐姿 的垂直偏移（坐姿更高）


def eye_change_mask(stand_normal, stand_closed, thresh=18, grow=3):
    a = np.array(stand_normal).astype(np.int16)
    b = np.array(stand_closed).astype(np.int16)
    d = np.abs(a[..., :3] - b[..., :3]).max(axis=2)
    m = (d > thresh).astype(np.uint8) * 255
    # 只在脸部范围内，别把背景/衣服的差异算进来
    h, w = m.shape
    keep = np.zeros_like(m)
    keep[280:430, 180:420] = 255
    m = np.minimum(m, keep)
    img = Image.fromarray(m)
    if grow:
        img = img.filter(ImageFilter.MaxFilter(grow * 2 + 1))
    img = img.filter(ImageFilter.GaussianBlur(2.2))
    return np.array(img).astype(np.float32) / 255.0


if __name__ == '__main__':
    sit = Image.open(os.path.join(ROOT, 'sit_normal.png')).convert('RGBA')
    s_norm = Image.open(os.path.join(ROOT, 'stand_normal.png')).convert('RGBA')
    s_closed = Image.open(os.path.join(ROOT, 'stand_blink_3.png')).convert('RGBA')

    m = eye_change_mask(s_norm, s_closed)
    print('遮罩像素占比 %.3f%%' % (100.0 * (m > 0.4).sum() / m.size))

    base = np.array(sit).astype(np.float32)
    src = np.roll(np.array(s_closed).astype(np.float32), -DY, axis=0)   # 上移 22
    mm = np.roll(m, -DY, axis=0)[..., None]

    out = base * (1 - mm) + src * mm
    out[..., 3] = base[..., 3]
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    im.save(os.path.join(OUT, 'sit_blink_from_stand.png'))

    # 对比：坐姿原睁眼 / 新做的闭眼 / 坐姿原闭眼
    c_old = Image.open(os.path.join(ROOT, 'sit_blink_3.png')).convert('RGBA')
    import PIL.ImageDraw as ImageDraw
    BOX = (180, 280, 420, 400)
    cells = [('sit_normal', sit), ('新·借站姿', im), ('原 sit_blink_3', c_old)]
    outs = []
    for n, t in cells:
        c = t.crop(BOX)
        c = c.resize((c.width * 3, c.height * 3), Image.LANCZOS)
        bg = Image.new('RGB', c.size, (250, 250, 252))
        bg.paste(c, (0, 0), c)
        outs.append((n, bg))
    W = sum(i.width for _, i in outs) + 20 * 4
    H = outs[0][1].height + 50
    cv = Image.new('RGB', (W, H), (255, 255, 255))
    d = ImageDraw.Draw(cv)
    x = 20
    for n, i in outs:
        d.text((x, 12), n, fill=(20, 30, 50))
        cv.paste(i, (x, 34))
        x += i.width + 20
    p = os.path.join(r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots', '_sit_stand_borrow.png')
    cv.save(p)
    print('saved', p, cv.size)
