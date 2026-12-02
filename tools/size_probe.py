# -*- coding: utf-8 -*-
import ast, io, os, sys
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
R = r'E:\WorkBuddy\2026-11-19-09-50-35'
p = os.path.join(R, 'build', 'YamadaPet_猫耳山田凉桌宠', 'Analysis-00.toc')
data = ast.literal_eval(open(p, encoding='utf-8', errors='replace').read())

for idx in (3, 5, 11, 14, 15, 18, 19):
    part = data[idx]
    print('=== part', idx, 'len', len(part))
    for x in part[:3]:
        print('   ', repr(x)[:150])

def total(part):
    s = 0
    for e in part:
        try:
            s += os.path.getsize(e[1])
        except Exception:
            pass
    return s

for idx in (3, 5, 11, 14, 15, 18, 19):
    try:
        print('part', idx, '合计 %.1f MB' % (total(data[idx]) / 1048576.0))
    except Exception as ex:
        print('part', idx, 'err', ex)
