import numpy as np
from PIL import Image

# 1) 找左边缘那条窄竖条：列内不透明占比高、且颜色深
a = np.array(Image.open("peek_out/raw_edge_l.png").convert("RGBA"))
al = a[:, :, 3]
opaque = al > 8
h, w = al.shape
colfrac = opaque.mean(axis=0)
dark = (a[:, :, :3].max(axis=2) < 100)
darkfrac = dark.mean(axis=0)
bar = [x for x in range(min(400, w)) if colfrac[x] > 0.55 and darkfrac[x] > 0.5]
print("bar cols", bar[:5], "...", bar[-5:] if bar else None, "count", len(bar))

# 2) 头部尺寸：裁掉竖条后，取 bbox 上部 62% 的最大水平宽度
cut = (bar[-1] + 1) if bar else 0
im = Image.open("peek_out/raw_edge_l.png").convert("RGBA").crop((cut, 0, w, h))
aa = np.array(im)
op = aa[:, :, 3] > 8
ys, xs = np.where(op)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
top_part = op[y0: y0 + int((y1 - y0) * 0.62)]
widths = top_part.sum(axis=1)
print("crop bbox", (x0, x1, y0, y1), "max head row width", int(widths.max()))
print("head row at frac", int(np.argmax(widths) / top_part.shape[0] * 100), "%")

# 3) 站立立绘的头部宽度（用同一套"上部 40% 最大宽度"口径，但排除耳朵：取上 35~60% 区间）
st = np.array(Image.open("pet_assets/stand_normal.png").convert("RGBA"))
sop = st[:, :, 3] > 8
sys_, sxs = np.where(sop)
sy0, sy1 = sys_.min(), sys_.max()
band = sop[sy0 + int((sy1 - sy0) * 0.28): sy0 + int((sy1 - sy0) * 0.42)]
print("stand char height", sy1 - sy0, "head width band max", int(band.sum(axis=1).max()))
