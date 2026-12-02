# -*- coding: utf-8 -*-
"""自测：对话层新意图（记忆 / 找文件 / 清垃圾）的回复文案

只测到「问清不清」为止，不真删。
"""

import sys
import time

sys.path.insert(0, r'E:\WorkBuddy\2026-11-19-09-50-35')

import pet_chat


class FakeTasks(object):
    def pending_timers(self):
        return []

    def memo_pending(self):
        return []

    def count(self):
        return (0, 0)


class FakePet(object):
    def __init__(self):
        self.cfg = {}
        self.tasks = FakeTasks()
        self.bubble_text = ''

    def on_tasks_changed(self, *_a):
        pass

    def memo_text(self):
        return ''

    def write_memo(self, _t):
        pass

    def start_action(self, *_a, **_k):
        pass

    def stand_up(self):
        pass

    def set_outfit(self, _o):
        pass

    def toggle_outfit(self):
        pass

    def pet_head(self):
        pass

    def begin_walk(self, **_k):
        pass


def show(c, text, label=''):
    t0 = time.time()
    r = c.handle(text)
    print('%-4s %-28s -> (%4.1fs) %s' % (label, text, time.time() - t0, r))
    return r


if __name__ == '__main__':
    c = pet_chat.PetChat(FakePet())
    # 先喂几句让它记住
    for s in ('我叫小林', '我在字节上班', '我讨厌开会'):
        c._push('user', s)
        c.mem.learn(s)

    show(c, '你记得我什么')
    show(c, '帮我找一下 desktop_pet')
    show(c, '上次那个 realize 的东西在哪')
    show(c, '找一个绝对不存在的文件xyzabc')
    show(c, 'C盘满了')
    print('   pending =', (c.pending or [None])[0])
    show(c, '算了')
    show(c, '清一下回收站')
    print('   pending =', (c.pending or [None])[0])
    show(c, '不用了')
    show(c, '你记得我什么')
