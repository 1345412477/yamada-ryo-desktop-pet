# -*- coding: utf-8 -*-
"""验证情绪标记解析、人设拼接、面板保存。"""
import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, r'E:\WorkBuddy\2026-11-19-09-50-35')
import pet_llm

cases = [
    '哼，你才不懂。（ #生气）',
    '……随便吧 #无语',
    '贝斯今天练了三个小时。#开心',
    '什么？你再说一遍？#惊讶',
    '谢谢……#脸红',
    '在。',
    '好累，想睡觉 #困',
    '这段没有标记但带感叹号！',
]
for c in cases:
    clean, emo = pet_llm.parse_reply(c)
    print('%-28s -> %-22s %s' % (c, clean, emo or '-'))

msgs = pet_llm.build_messages('在吗', [], '09:20 记事本', '说话更懒一点')
sysmsg = msgs[0]['content']
print('\n含补充设定:', '说话更懒一点' in sysmsg)
print('含情绪规则:', '#开心' in sysmsg)
print('含桌面上下文:', '09:20' in sysmsg)

msgs2 = pet_llm.build_messages('在吗', [])
print('无人设时不含补充段:', '补充设定' not in msgs2[0]['content'])
print('DEFAULT_LLM 有 persona:', 'persona' in pet_llm.DEFAULT_LLM)
