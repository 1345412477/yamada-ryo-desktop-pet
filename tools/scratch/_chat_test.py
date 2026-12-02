# -*- coding: utf-8 -*-
import os, tempfile, datetime as dt
import pet_chat as C
from task_store import TaskStore

class FakePet:
    def __init__(self):
        self.dir = tempfile.mkdtemp()
        self.memo_p = os.path.join(self.dir, 'memo.txt')
        self.tasks = TaskStore(os.path.join(self.dir, 'tasks.json'),
                               self.memo_text, self.write_memo)
        self.outfit = 'maid'
        self.bubble_text = ''; self.bubble_alpha = 1.0; self.bubble_left = 5
    def memo_text(self):
        return open(self.memo_p, encoding='utf-8').read() if os.path.exists(self.memo_p) else ''
    def write_memo(self, t):
        open(self.memo_p, 'w', encoding='utf-8').write(t)
    def on_tasks_changed(self, why=None): pass
    def say(self, t, frames=0): print('   [say]', t)
    def start_action(self, n, quiet=False): print('   [action]', n)
    def stand_up(self): print('   [stand]')
    def begin_walk(self, quiet=False): print('   [walk]')
    def set_outfit(self, o): print('   [outfit]', o)
    def toggle_outfit(self): print('   [outfit toggle]')
    def pet_head(self): print('   [pet]')

pet = FakePet()
ch = C.PetChat(pet)
cases = [
 '你好',
 '明天下午三点提醒我交周报',
 '十分钟后提醒我喝水',
 '每天八点叫我起床',
 '后天提醒我面试',      # 只给日期 -> 反问几点
 '下午四点',            # 补时间
 '记一下 周五前把合同发给张总',
 '我还有什么事',
 '现在是几点',
 '看一下我现在在用什么窗口',
 '天气怎么样',
 '桌面太乱了',
 '好',                  # 确认整理
 '换女仆装',
 '弹一段',
 '你是谁',
 '谢谢',
 '草',
 '',
]
for c in cases:
    print('>>', c)
    print('  ', ch.handle(c))
print('--- tasks ---')
for t in pet.tasks.pending_timers():
    print(' ', dt.datetime.fromtimestamp(t['due']).strftime('%m-%d %H:%M'), t['text'], 'repeat', t['repeat'])
print('--- memo ---')
print(pet.memo_text())
