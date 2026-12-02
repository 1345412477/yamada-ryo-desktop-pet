# -*- coding: utf-8 -*-
import ast, io, os, sys
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
R = r'E:\WorkBuddy\2026-11-19-09-50-35'
p = os.path.join(R, 'build', 'YamadaPet_猫耳山田凉桌宠', 'Analysis-00.toc')
data = ast.literal_eval(open(p, encoding='utf-8', errors='replace').read())

binaries = data[15]
groups = defaultdict(int)
big = []
for e in binaries:
    name, path = e[0], e[1]
    try:
        sz = os.path.getsize(path)
    except Exception:
        sz = 0
    top = name.split('\\')[:3]
    key = '\\'.join(top[:2]) if len(top) > 1 else top[0]
    groups[key] += sz
    big.append((sz, name))

print('=== binaries 合计 %.1f MB，分组 ===' % (sum(groups.values()) / 1048576.0))
for k, v in sorted(groups.items(), key=lambda kv: -kv[1])[:14]:
    print('%-46s %7.1f MB' % (k, v / 1048576.0))

print('\n=== 最大的 12 个 binary ===')
for s, n in sorted(big, reverse=True)[:12]:
    print('%7.1f MB  %s' % (s / 1048576.0, n))

print('\n=== pet_assets 里被打包的数据 ===')
ds = defaultdict(int)
for e in data[11]:
    name, path = e[0], e[1]
    try:
        sz = os.path.getsize(path)
    except Exception:
        sz = 0
    parts = name.split('\\')
    key = parts[1] if len(parts) > 2 else '(根)'
    ds[key] += sz
for k, v in sorted(ds.items(), key=lambda kv: -kv[1]):
    print('%-24s %7.1f MB' % (k, v / 1048576.0))
