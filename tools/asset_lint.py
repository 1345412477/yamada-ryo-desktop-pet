# -*- coding: utf-8 -*-
"""素材巡检：同一套服装的站姿帧，按横带跟"全组中位数"比对，找被改坏的那一帧。

为什么需要它
------------
立绘是几十张手工叠出来的，历史上补裙边、修描边、抠图都会只动其中一两张。
肉眼很难发现"只有这一帧耳朵描边丢了"，但像素差异分数一眼就能看出来——
2026-12-01 的耳朵问题就是这么找出来的（异常 11.09，其它帧 0.5~1.3）。

用法
----
    python tools/asset_lint.py                 # 默认巡检女仆装站姿
    python tools/asset_lint.py maid_stand      # 指定前缀
    python tools/asset_lint.py maid_stand --thr 2.0
    python tools/asset_lint.py maid_stand --png _lint.png   # 顺带出一张对比图

退出码 1 表示有帧超过阈值，方便挂到打包前检查。
"""
import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, 'pet_assets')
FONT = 'C:/Windows/Fonts/msyh.ttc'

# 横带：名字 -> (起始高度比例, 结束高度比例)
BANDS = {
    'head': (0.000, 0.235),      # 猫耳 + 蕾丝头饰，最容易在补图时被误伤
    'waist': (0.500, 0.760),     # 围裙、裙摆（以前"一会白一会黑"就出在这）
    'feet': (0.800, 1.000),      # 鞋、袜、裙底
}

EXCLUDE = ('peek', 'pupil', 'walk', 'side', 'back', 'grab',
           'guitar', 'drink', 'music')   # 姿势本身不同的帧不参与比对

# 这些帧手里有道具（书 / 手柄 / 杯子），中段本来就被挡住，
# 差异偏大是内容不同，不是素材坏了，只标"道具"不告警。
PROPS = ('read', 'game', 'drink', 'music', 'guitar')


def is_prop(name):
    return any(p in name for p in PROPS)


def load_frames(prefix):
    pat = os.path.join(ASSETS, prefix + '*.png')
    files = sorted(glob.glob(pat))
    keep = []
    for fp in files:
        n = os.path.basename(fp)
        if any(x in n for x in EXCLUDE):
            continue
        if n.endswith('_blink.png'):        # 早期废帧，代码里已不引用
            continue
        keep.append(fp)
    return keep


def band_patch(fp, band, width=400):
    lo, hi = BANDS[band]
    im = Image.open(fp).convert('RGBA')
    w, h = im.size
    c = im.crop((int(w * 0.06), int(h * lo), int(w * 0.94), int(h * hi)))
    if c.width == 0 or c.height == 0:
        return None
    c = c.resize((width, max(1, int(c.height * width / float(c.width)))), Image.LANCZOS)
    bg = Image.new('RGBA', c.size, (246, 240, 230, 255))
    bg.alpha_composite(c)
    return np.asarray(bg.convert('RGB'), dtype=np.float32)


def best_shift(a, ref, rng=3):
    """帧之间常有 1~2px 的整体位移（手绘叠图难免），先对齐再比，免得误报。"""
    best = (1e9, 0, 0)
    small_a = a[::2, ::2]
    small_r = ref[::2, ::2]
    for dy in range(-rng, rng + 1):
        for dx in range(-rng, rng + 1):
            b = np.roll(np.roll(small_a, dy, axis=0), dx, axis=1)
            d = float(np.abs(b - small_r).mean())
            if d < best[0]:
                best = (d, dy, dx)
    _, dy, dx = best
    return np.roll(np.roll(a, dy * 2, axis=0), dx * 2, axis=1)


def lint(prefix, thr, bands, png=None):
    files = load_frames(prefix)
    if len(files) < 3:
        print('帧太少（%d），没法比对' % len(files))
        return 1

    names = [os.path.basename(f)[len(prefix):-4] or 'base' for f in files]
    worst = []
    cells = []

    for band in bands:
        arrs = []
        for fp in files:
            a = band_patch(fp, band)
            arrs.append(a)
        hs = [a.shape[0] for a in arrs if a is not None]
        if not hs:
            continue
        H = min(hs)
        arrs = [a[:H] for a in arrs if a is not None]
        med = np.median(np.stack(arrs), axis=0)

        rows = []
        for n, a in zip(names, arrs):
            a2 = best_shift(a, med)
            d = np.abs(a2 - med).mean(axis=2)
            rows.append((float(d.mean()), int((d > 24).sum()), n))
        rows.sort(reverse=True)

        print('\n[%s] %d 帧  中位差异 0 = 与全组一致，>%.1f 需要看一眼' % (band, len(arrs), thr))
        print('  %-14s %8s %8s  %s' % ('frame', 'diff', 'bigpx', ''))
        for s, big, n in rows:
            if s > thr and is_prop(n):
                flag = '  （道具帧，正常）'
            elif s > thr:
                flag = '  <-- 可疑'
            else:
                flag = ''
            print('  %-14s %8.2f %8d%s' % (n, s, big, flag))
            if s > thr and not is_prop(n):
                worst.append((band, n, s))
        if rows:
            cells.append((band, names, arrs, rows))

    if png and cells:
        render(png, cells, thr)

    if worst:
        print('\n共 %d 处超阈值：' % len(worst))
        for band, n, s in worst:
            print('  %-6s %-14s %.2f' % (band, n, s))
        print('表情帧（困倦/脸红等）头身本来就有微差，肉眼确认不是描边丢失即可。')
        return 1
    print('\n全部在阈值内。')
    return 0


def render(path, cells, thr):
    cols = 4
    cw = 400
    rows_total = 0
    for band, names, arrs, _ in cells:
        rows_total += int(np.ceil(len(arrs) / float(cols))) + 1
    ch = cells[0][2][0].shape[0] + 26
    out = Image.new('RGB', (cw * cols, ch * rows_total), (250, 251, 253))
    d = ImageDraw.Draw(out)
    f = ImageFont.truetype(FONT, 14)
    y = 0
    for band, names, arrs, rows in cells:
        order = [n for _, _, n in rows]
        idx = {n: i for i, n in enumerate(names)}
        d.text((6, y + 4), '[%s] 按差异从大到小' % band, fill=(20, 30, 50), font=f)
        y += 24
        for k, n in enumerate(order):
            cx = (k % cols) * cw
            cy = y + (k // cols) * ch
            out.paste(Image.fromarray(arrs[idx[n]].astype(np.uint8)), (cx, cy + 20))
            s = [v for v, _, nm in rows if nm == n][0]
            color = (190, 60, 60) if s > thr else (60, 80, 110)
            d.text((cx + 4, cy + 2), '%s  %.2f' % (n, s), fill=color, font=f)
        y += int(np.ceil(len(order) / float(cols))) * ch
    out.save(path)
    print('对比图 ->', path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('prefix', nargs='?', default='maid_stand')
    ap.add_argument('--thr', type=float, default=2.5)
    ap.add_argument('--bands', default='head,waist,feet')
    ap.add_argument('--png', default='')
    a = ap.parse_args()
    bands = [b.strip() for b in a.bands.split(',') if b.strip() in BANDS]
    sys.exit(lint(a.prefix, a.thr, bands, a.png or None))


if __name__ == '__main__':
    main()
