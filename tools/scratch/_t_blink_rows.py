import numpy as np
from PIL import Image
A = r"pet_assets\stand_%s.png"
a = np.array(Image.open(A % "normal").convert("RGBA")).astype(np.int16)
b = np.array(Image.open(A % "blink_3").convert("RGBA")).astype(np.int16)
d = np.abs(a - b).sum(axis=2) > 18
rows = d.sum(axis=1)
print("rows with diff (y, count):")
ys = np.where(rows > 0)[0]
# 打印连续段
start = ys[0]; prev = ys[0]
for y in ys[1:]:
    if y != prev + 1:
        print("  seg y%d-%d" % (start, prev))
        start = y
    prev = y
print("  seg y%d-%d" % (start, prev))
# 每一段内峰值行
for lo, hi in [(298, 400)]:
    sub = rows[lo:hi+1]
    print("detail y%d-%d:" % (lo, hi))
    for i, v in enumerate(sub):
        if v > 0 and (i % 6 == 0):
            print("   y%d  %d" % (lo + i, v))
