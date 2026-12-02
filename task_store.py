# -*- coding: utf-8 -*-
"""任务列表的数据层：备忘录待办 + 定时提醒。

两类任务各有一份「唯一的真相」，不互相复制：
· 备忘录待办就是 ~/.yamada_pet_memo.txt 里的每一行。勾掉的行会被写成「✓ …」，
  备忘录窗口和任务列表看到的是同一份内容，不会各记一套；删掉的任务直接从笔
  记里抹掉，所以两边的数据永远对得上。
· 定时提醒存在 ~/.yamada_pet_tasks.json，一条提醒一项，可以单独勾掉或删除。
  一次性提醒到点后自动标为完成（仍然留在列表里，方便回看）；每天重复的顺延
  到第二天。关机错过的提醒不会在启动时一股脑弹出来。
"""

import json
import os
import time

MEMO_MARK = '✓'
BULLET_CHARS = '·•-*–—'
MISSED_GRACE = 300          # 一次性提醒错过超过 5 分钟，就当它已经过去
PRUNE_DAYS = 7              # 已完成的定时提醒保留 7 天，之后自动清掉


# ---------------------------------------------------------------- memo lines --
def clean_line(raw):
    """把备忘录的一行拆成 (是否已完成, 正文)。行首的圆点/横线只是随手写的符号。"""
    s = (raw or '').strip()
    if not s:
        return None, None
    done = s.startswith(MEMO_MARK)
    if done:
        s = s[len(MEMO_MARK):].strip()
    while s and s[0] in BULLET_CHARS:
        s = s[1:].lstrip()
    if not s:
        return None, None
    return done, s


def parse_memo(text):
    """备忘录正文 -> [{text, done, line}]，顺序就是用户写的顺序。"""
    items = []
    for i, raw in enumerate((text or '').splitlines()):
        done, s = clean_line(raw)
        if s is None:
            continue
        items.append({'text': s, 'done': done, 'line': i})
    return items


def mark_line(raw, done):
    """重新写一整行：勾掉用「✓ 」，取消勾恢复成「· 」列表样式。"""
    s = (raw or '').rstrip()
    indent = s[:len(s) - len(s.lstrip())]
    body = s.strip()
    if body.startswith(MEMO_MARK):
        body = body[len(MEMO_MARK):].strip()
    while body and body[0] in BULLET_CHARS:
        body = body[1:].lstrip()
    if done:
        return indent + MEMO_MARK + ' ' + body
    return indent + '· ' + body


def _join(lines, had_final_newline):
    out = '\n'.join(lines)
    if had_final_newline and lines:
        out += '\n'
    return out


# ------------------------------------------------------------------- store --
class TaskStore:
    """任务列表的唯一入口：读写 JSON、勾选记忆、提醒的顺延与删除都在这里。"""

    def __init__(self, path, read_memo, write_memo):
        self.path = path
        self.read_memo = read_memo        # () -> str，备忘录窗口开着时读编辑框
        self.write_memo = write_memo      # (str) -> None，落盘并同步编辑框
        self.timers = []
        self._seq = 1
        self.rev = 0
        self.load()

    # ---------------- 持久化 ----------------
    def load(self):
        try:
            with open(self.path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception:
            data = {}
        raw = data.get('timers') if isinstance(data, dict) else None
        self.timers = []
        for t in (raw or []):
            if not isinstance(t, dict):
                continue
            try:
                due = float(t.get('due') or 0)
            except Exception:
                due = 0.0
            self.timers.append({'id': str(t.get('id') or ''),
                                'text': str(t.get('text') or ''),
                                'due': due,
                                'repeat': bool(t.get('repeat')),
                                'done': bool(t.get('done')),
                                'done_at': float(t.get('done_at') or 0)})
        self._seq = max([self._num(t['id']) for t in self.timers] + [0]) + 1
        self.rev += 1

    @staticmethod
    def _num(tid):
        try:
            return int(str(tid).lstrip('r') or 0)
        except Exception:
            return 0

    def save(self):
        data = {'version': 1, 'timers': self.timers}
        tmp = '%s.%d.tmp' % (self.path, os.getpid())
        try:
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        except Exception:
            try:
                os.remove(tmp)
            except Exception:
                pass
        self.rev += 1

    def normalise(self, now=None):
        """启动校准：错过的、重复的、没有 id 的、太旧的完成项，都收拾一遍。"""
        now = time.time() if now is None else now
        keep = []
        for t in self.timers:
            if t['due'] <= 0:
                continue
            if not t['id']:
                t['id'] = 'r%d' % self._seq
                self._seq += 1
            if t['done']:
                done_at = t['done_at'] or t['due']
                if now - done_at > PRUNE_DAYS * 86400:
                    continue
                keep.append(t)
                continue
            if t['due'] <= now - (MISSED_GRACE):
                if t['repeat']:
                    while t['due'] <= now:
                        t['due'] += 86400
                else:
                    t['done'] = True
                    t['done_at'] = t['due']
                keep.append(t)
                continue
            keep.append(t)
        self.timers = keep
        self.rev += 1

    def signature(self):
        """UI 用来判断“要不要重画”的指纹：内容变了才重建行。"""
        return (self.rev,
                tuple((i['text'], i['done']) for i in self.memo_items()),
                tuple((t['id'], t['due'], t['done']) for t in self.timers))

    # ---------------- 备忘录 ----------------
    def memo_items(self):
        return parse_memo(self.read_memo())

    def memo_pending(self):
        return [i['text'] for i in self.memo_items() if not i['done']]

    def memo_body(self, limit=6):
        """提醒卡里只列还没勾掉的事：勾掉就等于「不用再提醒我」。"""
        items = self.memo_pending()
        if not items:
            return ''
        lines = ['· ' + s for s in items[:limit]]
        if len(items) > limit:
            lines.append('· 还有 %d 件…' % (len(items) - limit))
        return '\n'.join(lines)

    def memo_item(self, line, text):
        """按行号找当前还在的那一项；行号对不上时退回按正文找。"""
        items = self.memo_items()
        for it in items:
            if it['line'] == line and it['text'] == text:
                return it
        for it in items:
            if it['text'] == text:
                return it
        return None

    def set_memo_done(self, line, text, done):
        item = self.memo_item(line, text)
        if item is None or item['done'] == bool(done):
            return False
        src = self.read_memo()
        lines = src.splitlines()
        if item['line'] < len(lines):
            lines[item['line']] = mark_line(lines[item['line']], bool(done))
        else:
            return False
        self.write_memo(_join(lines, src.endswith('\n')))
        self.rev += 1
        return True

    def delete_memo(self, line, text):
        item = self.memo_item(line, text)
        if item is None:
            return False
        src = self.read_memo()
        lines = src.splitlines()
        if item['line'] >= len(lines):
            return False
        del lines[item['line']]
        self.write_memo(_join(lines, src.endswith('\n')))
        self.rev += 1
        return True

    # ---------------- 定时提醒 ----------------
    def pending_timers(self):
        return sorted((t for t in self.timers if not t['done']),
                      key=lambda t: t['due'])

    def done_timers(self):
        return sorted((t for t in self.timers if t['done']),
                      key=lambda t: t['done_at'] or t['due'], reverse=True)

    def next_timer(self):
        lst = self.pending_timers()
        return lst[0] if lst else None

    def count(self):
        return len(self.pending_timers()), len(self.memo_pending())

    def add_timer(self, text, due, repeat=False):
        """新提醒进列表。同一句话、差不多同一个时刻的，不重复添加。"""
        text = (text or '').strip() or '时间到了'
        due = float(due)
        for t in self.timers:
            if (not t['done'] and t['text'] == text
                    and bool(t['repeat']) == bool(repeat)
                    and abs(t['due'] - due) < 60):
                return t
        t = {'id': 'r%d' % self._seq, 'text': text, 'due': due,
             'repeat': bool(repeat), 'done': False, 'done_at': 0.0}
        self._seq += 1
        self.timers.append(t)
        self.save()
        return t

    def find_timer(self, tid):
        for t in self.timers:
            if t['id'] == tid:
                return t
        return None

    def remove_timer(self, tid):
        t = self.find_timer(tid)
        if t is None:
            return False
        self.timers.remove(t)
        self.save()
        return True

    def set_timer_done(self, tid, done=True):
        t = self.find_timer(tid)
        if t is None:
            return False
        t['done'] = bool(done)
        t['done_at'] = time.time() if done else 0.0
        self.save()
        return True

    def snooze(self, tid, secs):
        """稍后提醒：一次性的直接把到点时间往后挪；每天重复的不动它原本的
        作息，另开一条一次性的临时提醒，否则今天的重复就被挤掉了。"""
        t = self.find_timer(tid)
        if t is None:
            return None
        if t['repeat']:
            return self.add_timer(t['text'], time.time() + float(secs), False)
        t['done'] = False
        t['done_at'] = 0.0
        t['due'] = time.time() + float(secs)
        self.save()
        return t

    def due_timers(self, now=None):
        now = time.time() if now is None else now
        return [t for t in self.pending_timers() if t['due'] <= now]

    def advance(self, tid, now=None):
        """一次提醒响过之后：每天重复的滚到下一次，一次性的记为完成。"""
        now = time.time() if now is None else now
        t = self.find_timer(tid)
        if t is None:
            return None
        if t['done']:
            return t
        if t['repeat']:
            while t['due'] <= now:
                t['due'] += 86400
        else:
            t['done'] = True
            t['done_at'] = now
        self.save()
        return t

    def items(self):
        """给 UI 的扁平列表：定时提醒按到点时间排在前面，备忘录按书写顺序在后。"""
        out = []
        for t in self.pending_timers() + self.done_timers():
            out.append({'kind': 'timer', 'id': t['id'], 'text': t['text'],
                        'due': t['due'], 'repeat': t['repeat'], 'done': t['done']})
        for it in self.memo_items():
            out.append({'kind': 'memo', 'text': it['text'], 'done': it['done'],
                        'line': it['line']})
        return out
