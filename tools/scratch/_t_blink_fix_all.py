# -*- coding: utf-8 -*-
"""站姿眨眼修复 + 坐姿眉毛保留

站姿跟坐姿是同一套毛病：blink_1/2/5 半透明鬼影、blink_4 眼睛漂到衣服上，
只有 blink_3 是干净的闭眼线。所以站姿直接拿 blink_3 当闭眼底图，硬切。

额外修一个之前漏掉的瑕疵：blink_3 本身**没有眉毛**（眉毛被抹掉了），
之前坐姿借站姿时把眉毛也一起盖没了，眨眼时眉毛会一闪。
这次在掩膜里排除「原图本身是深色墨线」的像素——眉毛、上睫毛线都保住，
只覆盖眼球和闭眼线所在的浅色区域。
"""
import os
import numpy as np
from PIL import Image, ImageFilter

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35\pet_assets'
OUT = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_stand_fix'
os.makedirs(OUT, exist_ok=True)

CONF = [
    dict(name='stand', base='stand_normal.png', src='_orig/stand_blink_3_ghost.png', dy=0,
         y0=285, y1=420),
    dict(name='sit', base='sit_normal.png', src='_orig/stand_blink_3_ghost.png', dy=22,
         y0=285, y1=398),
]


def build(cfg):
    base = Image.open(os.path.join(ROOT, cfg['base'])).convert('RGBA')
    sn = Image.open(os.path.join(ROOT, 'stand_normal.png')).convert('RGBA')
    sc = Image.open(os.path.join(ROOT, cfg['src'])).convert('RGBA')

    a = np.array(sn).astype(np.int16)
    b = np.array(sc).astype(np.int16)
    d = np.abs(a[..., :3] - b[..., :3]).max(axis=2)
    m = (d > 18).astype(np.uint8) * 255

    # 眉毛一概不动。站姿自己那套本来就好看，原样保留；
    # 坐姿的眉毛比站姿细一点，如果让闭眼帧盖上去就会变粗，
    # 所以把眉毛那一带整个排除在掩膜之外，让它一直是睁眼帧的眉毛。
    ba = np.array(base).astype(np.float32)

    m_y0 = 300
    keep = np.zeros_like(m)
    keep[m_y0:cfg['y1'], 182:420] = 255
    m = np.minimum(m, keep)


    # 源图闭眼状态往前挪 dy（坐姿比站姿高 22px）
    src = np.array(sc).astype(np.float32)
    mm = np.array(Image.fromarray(m).filter(ImageFilter.MaxFilter(7))
                  .filter(ImageFilter.GaussianBlur(2.2))).astype(np.float32) / 255.0
    if cfg['dy']:
        src = np.roll(src, -cfg['dy'], axis=0)
        mm = np.roll(mm, -cfg['dy'], axis=0)

    # 滚动会把掩膜边界一起上移，这里再按目标坐标清一次，眉毛带必须干净
    mm[:m_y0, :] = 0


    # 眉毛以下到眼窝这段强制全覆盖：差异掩膜在这里会被原有的上睫毛线
    # 拽出一条半灰的残留弧，看着就像眉毛底下又接了一根粗的。
    eye_top = 335 if cfg['name'] == 'stand' else 313
    f_y0 = 300
    yy = np.arange(ba.shape[0])[:, None]
    force = ((yy >= f_y0) & (yy <= eye_top + 44)).astype(np.float32)
    xx = np.arange(ba.shape[1])[None, :].astype(np.float32)
    lx = np.clip((xx - 182.0) / 16.0, 0.0, 1.0)
    rx = np.clip((418.0 - xx) / 16.0, 0.0, 1.0)
    force = force * np.minimum(lx, rx)
    force = np.array(Image.fromarray((force * 255).astype(np.uint8))
                     .filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32) / 255.0
    mm = np.maximum(mm, force)

    out = ba * (1 - mm[..., None]) + src * mm[..., None]

    out[..., 3] = ba[..., 3]

    out[..., 3] = ba[..., 3]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def seq(name, closed, base_img):
    # 睁 / 闭 / 闭 / 闭 / 睁 / 睁
    states = [0, 1, 1, 1, 0, 0]
    for i, s in enumerate(states):
        (closed if s else base_img).save(os.path.join(OUT, '%s_blink_%d.png' % (name, i)))


if __name__ == '__main__':
    for cfg in CONF:
        closed = build(cfg)
        base_img = Image.open(os.path.join(ROOT, cfg['base'])).convert('RGBA')
        closed.save(os.path.join(OUT, '%s_blink_closed.png' % cfg['name']))
        seq(cfg['name'], closed, base_img)
        print('done', cfg['name'])


















