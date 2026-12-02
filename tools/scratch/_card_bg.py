# -*- coding: utf-8 -*-
"""把生成的原创插画处理成玻璃卡片底层的背景贴图。

四张主背景裁成 4:3 横版（以脸为中心），通知条单独用一张超宽横图
（人物缩在最右侧，左边留给文字）。统一：模糊、压饱和、薄薄一层雾蓝。
预生成一次存成 jpg，运行时只做 cover 裁切，不再算模糊。
"""

import json
import os

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'pet_assets', 'card_bg')
SRC = os.path.join(OUT, 'src')       # 自己生成的原创图

# name -> (文件名, 焦点 x, 焦点 y, 单独参数)
# 星辉灿烂那张要留住星星：糊得轻一点，对比和亮度都往上抬，再把星点单独点一遍
PICKS = {
    'wall':  ('gen1.jpg', 0.55, 0.28, {}),
    'rain':  ('gen2.jpg', 0.42, 0.32, {}),
    'night': ('gen3.jpg', 0.35, 0.50, {'blur': 2.1, 'bri': 1.05, 'con': 1.20,
                                       'stars': True}),
    'bass':  ('gen4.jpg', 0.42, 0.33, {}),
}

W, H = 640, 480
BLUR = 4.2
SAT = 0.86
BRI = 0.97
CON = 1.0
VEIL = (69, 91, 121)
VEIL_A = 0.08

TOAST_W, TOAST_H = 1000, 286
TOAST_BLUR = 1.6


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def _blur(a, r):
    if r <= 0:
        return a
    pad = np.pad(a, ((0, 0), (r, r + 1)), mode='edge')
    cs = np.cumsum(pad, axis=1)
    a2 = (cs[:, 2 * r + 1:] - cs[:, :-(2 * r + 1)]) / (2 * r + 1)
    pad = np.pad(a2, ((r, r + 1), (0, 0)), mode='edge')
    cs = np.cumsum(pad, axis=0)
    return (cs[2 * r + 1:, :] - cs[:-(2 * r + 1), :]) / (2 * r + 1)


def star_boost(im, thresh=166, gain=1.0):
    """把星空那一张的星点单独点亮，并给每颗星一圈很淡的光晕。

    只认"比周围亮得多的小点"：整图按亮度取掩膜，再叠一层模糊的自己当辉光，
    天空的渐变底色不会跟着一起泛白。
    """
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    lum = a.max(axis=2)
    m = np.clip((lum - thresh) / max(1.0, 255.0 - thresh), 0.0, 1.0) ** 1.25
    a = a + (m[..., None] * (255.0 - a)) * 0.9 * gain
    halo = _blur(_blur(m, 2), 3)
    a = a + (halo[..., None] * 236.0) * 0.42
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def make(name, fn, fx, fy, blur=BLUR, bri=BRI, con=CON, stars=False):
    src = os.path.join(SRC, fn)
    im = Image.open(src).convert('RGB')
    w, h = im.size

    cw = min(w, int(h * 4 / 3))
    ch = int(cw * 3 / 4)
    left = int(clamp(fx * w - cw / 2, 0, w - cw))
    top = int(clamp(fy * h - ch / 2, 0, h - ch))
    im = im.crop((left, top, left + cw, top + ch))

    im = im.resize((W, H), Image.LANCZOS)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    im = ImageEnhance.Color(im).enhance(SAT)
    im = ImageEnhance.Brightness(im).enhance(bri)
    if con != 1.0:
        im = ImageEnhance.Contrast(im).enhance(con)
    if stars:
        im = star_boost(im)
    vein = Image.new('RGB', im.size, VEIL)
    im = Image.blend(im, vein, VEIL_A)

    out = os.path.join(OUT, name + '.jpg')
    im.save(out, 'JPEG', quality=88, optimize=True)
    return out


def make_toast():
    """通知条：整张宽幅直接用，人物已经在最右边，左边是干净的夜色。"""
    im = Image.open(os.path.join(SRC, 'toast.jpg')).convert('RGB')
    im = im.resize((TOAST_W, TOAST_H), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(TOAST_BLUR))
    im = ImageEnhance.Color(im).enhance(0.92)
    im = ImageEnhance.Brightness(im).enhance(1.0)
    vein = Image.new('RGB', im.size, VEIL)
    im = Image.blend(im, vein, 0.05)
    out = os.path.join(OUT, 'toast.jpg')
    im.save(out, 'JPEG', quality=88, optimize=True)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    meta = {}
    for name, (fn, fx, fy, opt) in PICKS.items():
        p = make(name, fn, fx, fy, **opt)
        meta[name] = {'file': name + '.jpg', 'w': W, 'h': H}
        print('%-6s %s  %d bytes' % (name, p, os.path.getsize(p)))
    p = make_toast()
    meta['toast'] = {'file': 'toast.jpg', 'w': TOAST_W, 'h': TOAST_H}
    print('%-6s %s  %d bytes' % ('toast', p, os.path.getsize(p)))
    with open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)

    prev = Image.new('RGB', (W * 2, H * 2), (24, 32, 46))
    for i, name in enumerate(PICKS):
        prev.paste(Image.open(os.path.join(OUT, name + '.jpg')),
                   ((i % 2) * W, (i // 2) * H))
    prev.save(os.path.join(HERE, '_card_bg_all.png'))
    print('preview ->', '_card_bg_all.png')


if __name__ == '__main__':
    main()
