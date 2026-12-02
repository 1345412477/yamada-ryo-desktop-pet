import sys, time
sys.path.insert(0, r"tools\shots")
from PIL import ImageGrab
import importlib.util
spec = importlib.util.spec_from_file_location("fw", r"tools\shots\_find_win.py")
# 直接硬编码坐标
box = (1147, 611, 1147+200, 611+283)
for i in range(4):
    im = ImageGrab.grab(bbox=box)
    im = im.resize((im.width*3, im.height*3), 3)
    im.save(r"tools\shots\_live_%d.png" % i)
    time.sleep(0.45)
print("ok")
