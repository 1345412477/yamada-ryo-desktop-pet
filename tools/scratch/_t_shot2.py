# -*- coding: utf-8 -*-
import ctypes, time
from PIL import ImageGrab, Image

u = ctypes.windll.user32
u.SetProcessDPIAware()
time.sleep(7)
W, H = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
im = ImageGrab.grab(bbox=(0, 0, W, H), all_screens=True)
im.save(r'E:\WorkBuddy\2026-11-19-09-50-35\_t_desk_after.png')
print('screen', W, H, 'saved')
