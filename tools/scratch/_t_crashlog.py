# -*- coding: utf-8 -*-
import os, sys, io, tempfile
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import desktop_pet as D

t = tempfile.mkdtemp()
p = os.path.join(t, 'err.log')

# 1) 上次异常退出
with open(p, 'w', encoding='utf-8') as f:
    f.write('\n===== 启动 2026-12-01 10:00:00 =====\n')
    f.write('--- 异常 10:05:02 ---\nTraceback (most recent call last):\nTypeError: x\n')
print('1 异常:', repr(D._last_crash_note(p)))

# 2) 上次正常退出
with open(p, 'w', encoding='utf-8') as f:
    f.write('\n===== 启动 2026-12-01 10:00:00 =====\n')
    f.write('===== 正常退出 2026-12-01 11:00:00 =====\n')
print('2 正常:', repr(D._last_crash_note(p)))

# 3) 线程异常
with open(p, 'w', encoding='utf-8') as f:
    f.write('\n===== 启动 2026-12-01 10:00:00 =====\n')
    f.write('--- 线程 ask 异常 10:00:05 ---\n')
print('3 线程:', repr(D._last_crash_note(p)))

# 4) 空/无
print('4 不存在:', repr(D._last_crash_note(os.path.join(t, 'none.log'))))

# 5) 轮转
big = os.path.join(t, 'big.log')
with open(big, 'w', encoding='utf-8') as f:
    f.write('x' * (1100 * 1024))
D._rotate_log(big)
print('5 轮转:', os.path.exists(big), os.path.exists(big + '.1'),
      os.path.getsize(big + '.1') if os.path.exists(big + '.1') else 0)

# 6) 小日志不轮转
small = os.path.join(t, 's.log')
open(small, 'w').write('hi')
D._rotate_log(small)
print('6 小文件保留:', os.path.exists(small), os.path.exists(small + '.1'))
