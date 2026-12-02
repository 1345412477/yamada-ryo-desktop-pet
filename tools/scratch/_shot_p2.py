# -*- coding: utf-8 -*-
"""按标题找桌宠窗口，从整屏截图里裁出它，存成 _p2_desk_shot.png。"""
import ctypes
from ctypes import wintypes

ctypes.windll.shcore.SetProcessDpiAwareness(2)
u = ctypes.windll.user32
u.SetProcessDPIAware()

TITLE = '桌宠 P2 · 网格变形'
hwnd = u.FindWindowW(None, TITLE)
print('hwnd', hwnd)
if not hwnd:
    raise SystemExit('没找到窗口，先启动 pet_p2.py')

r = wintypes.RECT()
u.GetWindowRect(hwnd, ctypes.byref(r))
print('rect', r.left, r.top, r.right, r.bottom)

from PIL import ImageGrab
pad = 90
full = ImageGrab.grab(all_screens=True)
print('screen grab', full.size)
# all_screens 时主屏起点可能是负的；用绝对坐标裁
box = (max(0, r.left - pad), max(0, r.top - pad), r.right + pad, r.bottom + pad)
print('box', box)
im = full.crop(box)
im.save('_p2_desk_shot.png')
print('saved', im.size)
