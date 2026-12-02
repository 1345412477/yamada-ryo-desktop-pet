# -*- coding: utf-8 -*-
import ctypes
from PIL import ImageGrab

u = ctypes.windll.user32
u.SetProcessDPIAware()
w = u.GetSystemMetrics(0)
h = u.GetSystemMetrics(1)
print('screen', w, h)
im = ImageGrab.grab(bbox=(0, 0, w, h), all_screens=True)
p = r'E:\WorkBuddy\2026-11-19-09-50-35\_t_desktop.png'
im.save(p)
print('saved', im.size)

# 顺便找一下桌宠进程
import subprocess
out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq YamadaPet_猫耳山田凉桌宠.exe'],
                     capture_output=True, text=True, encoding='gbk', errors='ignore')
print(out.stdout)
