# -*- coding: utf-8 -*-
"""pet_memory —— 长期记忆

存在 ~/.yamada_pet_memory.json，三块：

    facts  用户说过的事实（名字、工作、城市、喜好），键值对，重复提就覆盖
    notes  用户明确让「记住」的整句话
    hist   最近 40 条对话，重启后接着聊

抽取只走本地正则，一个 token 都不花。原则是宁可漏，不能瞎记：
「叫我起床」不会被记成名字，「我喜欢吃」不会记成爱好（太短的不收）。
"""

import json
import os
import re
import threading
import time

PATH = os.path.join(os.path.expanduser('~'), '.yamada_pet_memory.json')

MAX_FACTS = 20
MAX_NOTES = 12
MAX_HIST = 40
HIST_GIVE = 10          # 每次发给模型的最近条数

_LOCK = threading.RLock()


def _now():
    return int(time.time())


class Memory(object):
    def __init__(self, path=PATH):
        self.path = path
        self.facts = []      # [{'k': '名字', 'v': '小林', 'ts': 123}]
        self.notes = []      # [{'v': '周五要交周报', 'ts': 123}]
        self.hist = []       # [['user', '...'], ['pet', '...']]
        self._dirty = False
        self._last_save = 0.0
        self.load()

    # -- 落盘 --------------------------------------------------------------
    def load(self):
        try:
            with open(self.path, 'r', encoding='utf-8') as f:
                d = json.load(f)
        except Exception:
            return
        if not isinstance(d, dict):
            return
        for it in (d.get('facts') or []):
            if isinstance(it, dict) and it.get('k') and it.get('v'):
                self.facts.append({'k': str(it['k'])[:12], 'v': str(it['v'])[:40],
                                   'ts': int(it.get('ts') or 0)})
        for it in (d.get('notes') or []):
            if isinstance(it, dict) and it.get('v'):
                self.notes.append({'v': str(it['v'])[:60], 'ts': int(it.get('ts') or 0)})
        for pair in (d.get('hist') or []):
            if isinstance(pair, (list, tuple)) and len(pair) == 2:
                self.hist.append([str(pair[0]), str(pair[1])[:200]])
        self.facts = self.facts[-MAX_FACTS:]
        self.notes = self.notes[-MAX_NOTES:]
        self.hist = self.hist[-MAX_HIST:]

    def save(self, force=False):
        """节流写盘：改完 1.5 秒内只写一次，force 立刻写。"""
        with _LOCK:
            t = time.time()
            if not force and t - self._last_save < 1.5:
                return
            self._last_save = t
            data = {'facts': self.facts, 'notes': self.notes,
                    'hist': self.hist[-MAX_HIST:], 'at': _now()}
            tmp = self.path + '.tmp'
            try:
                with open(tmp, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=1)
                os.replace(tmp, self.path)
            except Exception:
                pass

    # -- 记 ----------------------------------------------------------------
    def put_fact(self, k, v):
        v = (v or '').strip(' ，,。.!！?？~～的')
        if not v or len(v) > 40:
            return False
        with _LOCK:
            for it in self.facts:
                if it['k'] == k:
                    if it['v'] == v:
                        it['ts'] = _now()
                        return False
                    it['v'] = v
                    it['ts'] = _now()
                    self.save()
                    return True
            self.facts.append({'k': k, 'v': v, 'ts': _now()})
            self.facts = self.facts[-MAX_FACTS:]
            self.save()
            return True

    def put_note(self, text):
        v = (text or '').strip(' ，,。.!！?？~～')
        if not v:
            return False
        with _LOCK:
            for it in self.notes:
                if it['v'] == v:
                    it['ts'] = _now()
                    return False
            self.notes.append({'v': v[:60], 'ts': _now()})
            self.notes = self.notes[-MAX_NOTES:]
            self.save()
            return True

    # -- 从一句话里学 ------------------------------------------------------
    def learn(self, text):
        """返回这次新记住/更新了几条。"""
        s = (text or '').strip()
        if not s:
            return 0
        n = 0

        # 明确要求记住：优先整句存 note
        m = re.search(r'(?:你)?(?:要|帮我)?记住[：:，,\s]*(.{2,50})$', s)
        if m:
            body = m.group(1).strip(' ，,。.!！?？')
            if body:
                self.put_note(body)
                n += 1

        for k, v in _extract(s):
            if self.put_fact(k, v):
                n += 1
        return n

    # -- 给模型看的 --------------------------------------------------------
    def render(self, limit=12):
        rows = []
        for it in self.facts[-limit:]:
            rows.append('· %s：%s' % (it['k'], it['v']))
        for it in self.notes[-4:]:
            rows.append('· 用户让你记着：%s' % it['v'])
        if not rows:
            return ''
        return ('\n你记得这些（用户以前亲口说过的，用得上再自然提起，'
                '不要一条条念出来，也不要显得在背资料）：\n' + '\n'.join(rows))

    def brief(self):
        """气泡里那句「我记住了」用。"""
        bits = []
        if self.facts:
            bits.append('%d 件事' % len(self.facts))
        if self.notes:
            bits.append('%d 条叮嘱' % len(self.notes))
        return '、'.join(bits) if bits else '空的'

    def forget_all(self):
        with _LOCK:
            self.facts = []
            self.notes = []
            self.save(force=True)

    # -- 历史 --------------------------------------------------------------
    def add_turn(self, who, txt):
        with _LOCK:
            self.hist.append([who, (txt or '')[:200]])
            self.hist = self.hist[-MAX_HIST:]
            self.save()

    def recent(self, n=HIST_GIVE):
        """给模型的最近几轮，去掉最末尾这条（它是要发的问题本身）。"""
        h = self.hist[-n:]
        if h and h[-1][0] == 'user':
            h = h[:-1]
        return [(w, t) for w, t in h]

    def stats(self):
        return {'facts': len(self.facts), 'notes': len(self.notes), 'hist': len(self.hist)}


# ------------------------------------------------------------------ 抽取规则 --
_BAD_NAME = {'起床', '起来', '别', '你', '我', '他', '她', '一下', '一声', '一声儿',
             '过去', '过来', '进来', '出去', '安静', '停下', '等等', '看看'}

_RULES = [
    ('名字', r'(?:我叫|我名字叫|我名字是|我的名字是|我名儿叫|喊我|可以叫我|管我叫)\s*'
             r'([\u4e00-\u9fa5A-Za-z][\u4e00-\u9fa5A-Za-z0-9_]{0,11})'),
    ('职业', r'我是(?:做|干)([\u4e00-\u9fa5A-Za-z/]{2,10})的'),
    ('工作', r'我在([\u4e00-\u9fa5A-Za-z0-9·]{2,14})(?:上班|工作|实习|打工|读书|上学|念书)'),
    ('城市', r'我(?:住在?|人在|生活在|定居在)\s*([\u4e00-\u9fa5]{2,8})'),
    ('在做的事', r'我(?:最近|现在|正在|这阵子)?在(?:做|搞|写|开发|维护|折腾)'
                r'([\u4e00-\u9fa5A-Za-z0-9 \-]{2,18}?)(?:这个|项目|的|，|,|。|$)'),
    ('喜欢', r'我(?:很|特别|超|挺|最)?(?:喜欢|爱|迷上了?|在追|在玩)\s*'
            r'([\u4e00-\u9fa5A-Za-z0-9 \-]{2,14})'),
    ('不喜欢', r'我(?:很|特别|超|挺|最)?(?:讨厌|不喜欢|受不了|烦|怕)\s*'
              r'([\u4e00-\u9fa5A-Za-z0-9 \-]{2,14})'),
    ('生日', r'我(?:的)?生日(?:是)?\s*(\d{1,2}\s*月\s*\d{1,2}\s*[日号]?)'),
]


def _extract(s):
    out = []
    for k, pat in _RULES:
        m = re.search(pat, s)
        if not m:
            continue
        v = (m.group(1) or '').strip(' ，,。.!！?？~～的')
        if k == '名字' and v in _BAD_NAME:
            continue
        if len(v) < 2:
            continue
        out.append((k, v))
    return out


def load():
    return Memory()
