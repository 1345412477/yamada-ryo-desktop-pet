# -*- coding: utf-8 -*-
"""自测：长期记忆抽取 / 文件查找 / 垃圾扫描"""

import os
import sys
import tempfile
import time

sys.path.insert(0, r'E:\WorkBuddy\2026-11-19-09-50-35')

import pet_memory
import pet_tools


def t_memory():
    p = os.path.join(tempfile.gettempdir(), '_pet_mem_test.json')
    if os.path.exists(p):
        os.remove(p)
    m = pet_memory.Memory(p)
    cases = [
        '我叫小林', '叫我起床', '我在字节上班', '我是做前端的', '我住在成都',
        '我喜欢弹吉他', '我讨厌开会', '记住：周五要交周报',
        '我最近在做猫耳山田凉桌宠这个项目', '今天好累',
    ]
    for c in cases:
        n = m.learn(c)
        print('%-22s +%d  %s' % (c, n, m.stats()))
    print('\nfacts:', [(f['k'], f['v']) for f in m.facts])
    print('notes:', [x['v'] for x in m.notes])
    print('\nrender:')
    print(m.render())

    m.add_turn('user', '我叫小林')
    m.add_turn('pet', '……记住了。')
    m.save(force=True)
    m2 = pet_memory.Memory(p)
    print('\n重载后:', m2.stats(), m2.facts[:2], m2.hist[-2:])
    assert len(m2.facts) == len(m.facts), '落盘丢了 facts'
    os.remove(p)
    print('OK 记忆')


def t_find():
    r = pet_tools.find_files('desktop_pet', limit=5, timeout=5)
    print('\n找 desktop_pet：扫描 %d 个，命中 %d' % (r['scanned'], len(r['items'])))
    for it in r['items'][:5]:
        print('  ', it['name'], pet_tools.human_size(it['size']),
              time.strftime('%m-%d %H:%M', time.localtime(it['mtime'])))


def t_disk(do_clean=False):
    fd = pet_tools.c_drive_free()
    if fd:
        print('\nC 盘 %s / %s，已用 %.0f%%' % (
            pet_tools.human_size(fd['free']), pet_tools.human_size(fd['total']),
            fd['pct']))
    t0 = time.time()
    rows = pet_tools.scan()
    print('扫描 %.1f 秒，%d 项，共 %s' % (
        time.time() - t0, len(rows), pet_tools.human_size(sum(r['size'] for r in rows))))
    for r in rows:
        print('  %-16s %10s  %6d 个文件  %s' % (
            r['name'], pet_tools.human_size(r['size']), r['files'],
            '需管理员' if r['admin'] else ''))
    if do_clean:
        keys = [r['key'] for r in rows if not r['admin'] and r['key'] != 'recycle']
        print('\n只清安全项：', keys)
        freed, ok, bad = pet_tools.clean(keys, timeout=12)
        print('释放 %s，删 %d 个，失败 %d 个' % (
            pet_tools.human_size(freed), ok, bad))


if __name__ == '__main__':
    t_memory()
    t_find()
    t_disk('--clean' in sys.argv)
