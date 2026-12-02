# -*- coding: utf-8 -*-
"""把 action_fx.py 里的 _fx_read 整段换成 _read_new.txt 的新写法。"""
src = open('action_fx.py', encoding='utf-8').read()
new = open('_read_new.txt', encoding='utf-8').read()
i = src.index('def _fx_read(')
j = src.index('def _fx_music(')
src = src[:i] + new + src[j:]
open('action_fx.py', 'w', encoding='utf-8').write(src)
print('replaced')
