# -*- coding: utf-8 -*-
"""猫耳山田凉 · 对话层

这一层负责三件事：听懂人话、按山田凉的语气回答、顺手把事办了。

办事（提醒 / 待办 / 查安排 / 干活 / 控制）永远走本地规则，因为规则不会误删东西；
只有"闲聊和开放问答"才交给模型，模型没开就回落到写好的话术。
接模型见 pet_llm.py，设置面板里填地址和模型名即可。

能力
----
· 定时提醒：明天下午三点 / 十分钟后 / 每天八点 / 下周一早上九点
· 待办备忘：记一下……（写进备忘录，和任务列表同一份）
· 查安排：今天还有什么事 / 我还有几件没做
· 轻量干活：看当前窗口、报时间、查天气、盘桌面文件
· 控制：换衣服、坐下、站起来、弹贝斯、走两步、别说了
· 闲聊：短句、冷、偶尔毒舌，不客服
"""

import datetime as dt
import json
import os
import random
import re
import ssl
import subprocess
import sys
import time
import urllib.parse
import urllib.request

try:
    import pet_llm
except Exception:            # 单独跑这一层做自测时允许缺
    pet_llm = None

try:
    import pet_memory
except Exception:
    pet_memory = None

try:
    import pet_tools
except Exception:
    pet_tools = None

CN_NUM = {'零': 0, '〇': 0, '一': 1, '二': 2, '两': 2, '三': 3, '四': 4,
          '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}

DAYWORD = {'今天': 0, '今晚': 0, '今早': 0, '今儿': 0,
           '明天': 1, '明晚': 1, '明早': 1, '明儿': 1,
           '后天': 2, '大后天': 3}

PERIOD_H = {'凌晨': 3, '早上': 8, '早晨': 8, '上午': 9, '中午': 12,
            '下午': 15, '傍晚': 18, '晚上': 20, '夜里': 22}

WEEK_CN = {'一': 0, '二': 1, '三': 2, '四': 3, '五': 4, '六': 5, '日': 6, '天': 6}

# 成都，用户默认所在地；没有写死在界面里，只是天气查询的默认点
DEFAULT_LATLON = (30.66, 104.07)


def _num(s):
    """把「三」「十二」「两」这类中文数字换成 int。"""
    s = (s or '').strip()
    if not s:
        return None
    if s.isdigit():
        return int(s)
    s = s.replace('零', '').replace('〇', '')
    if not s:
        return 0
    if s == '十':
        return 10
    if '十' in s:
        a, b = s.split('十', 1)
        hi = CN_NUM.get(a, 1) if a else 1
        lo = CN_NUM.get(b, 0) if b else 0
        return hi * 10 + lo
    return CN_NUM.get(s)


def _hm(d):
    return d.strftime('%H:%M')


def _day_word(d, now=None):
    now = now or dt.datetime.now()
    n = (d.date() - now.date()).days
    if n == 0:
        return '今天'
    if n == 1:
        return '明天'
    if n == 2:
        return '后天'
    return '%d月%d日' % (d.month, d.day)


def parse_when(text, now=None):
    """从一句话里抠出时间。返回 dict 或 None。

    {'at': datetime, 'repeat': bool, 'span': (start, end)}
    """
    now = now or dt.datetime.now()
    s = (text or '').strip()
    if not s:
        return None

    # 1) 相对时间：十分钟后 / 一小时以后 / 半小时后 / 20秒后
    m = re.search(r'([半\d一二两三四五六七八九十]+)\s*(个)?\s*(小时|钟头|分钟|分|秒)\s*(之)?后', s)
    if m:
        n = 0.5 if m.group(1) == '半' else _num(m.group(1))
        if n:
            unit = m.group(3)
            sec = n * (3600 if unit in ('小时', '钟头') else 60 if unit in ('分钟', '分') else 1)
            return {'at': now + dt.timedelta(seconds=sec), 'repeat': False,
                    'span': m.span(), 'rel': True}

    # 2) 每天 / 每周
    repeat = bool(re.search(r'每天|天天|每日', s))
    weekly = re.search(r'(每)?(周|星期|礼拜)([一二三四五六日天])', s)

    # 3) 日期词
    day_delta = None
    dw = None
    for w, dlt in DAYWORD.items():
        i = s.find(w)
        if i >= 0:
            dw, day_delta = w, dlt
            break

    # 4) 时段 + 点
    m = re.search(r'(凌晨|早上|早晨|上午|中午|下午|傍晚|晚上|夜里|晚)?\s*'
                  r'(\d{1,2}|[一二两三四五六七八九十]{1,3})\s*[点時时:：]\s*'
                  r'(\d{1,2}|[一二三四五六七八九十]{1,3}|半)?\s*(分)?', s)
    at = None
    if m and (m.group(2) or '').strip():
        period = m.group(1)
        hh = _num(m.group(2))
        mm_raw = m.group(3)
        mm = 0
        if mm_raw == '半':
            mm = 30
        elif mm_raw:
            mm = _num(mm_raw) or 0
        if hh is not None and 0 <= hh <= 24:
            if period:
                if period in ('下午', '傍晚', '晚上', '晚', '夜里') and hh < 12:
                    hh += 12
                elif period == '中午' and hh < 12:
                    hh = 12
            else:
                # 没有时段：1~6 点按傍晚算，7~11 看是否已过，12 点整，13 点以上照旧
                if 1 <= hh <= 6:
                    hh += 12
            if hh >= 24:
                hh -= 24
            base = now.replace(hour=0, minute=0, second=0, microsecond=0)
            if weekly and weekly.group(3):
                target = WEEK_CN[weekly.group(3)]
                delta = (target - now.weekday()) % 7
                base = base + dt.timedelta(days=delta)
            elif day_delta is not None:
                base = base + dt.timedelta(days=day_delta)
            at = base.replace(hour=hh, minute=mm)
            if at <= now:
                if day_delta is not None or weekly:
                    at += dt.timedelta(days=7 if weekly else 1)
                else:
                    at += dt.timedelta(days=1)
            return {'at': at, 'repeat': repeat or bool(weekly),
                    'span': m.span(), 'rel': False}

    if day_delta is not None and at is None:
        # 只有「明天」没给点：给个下午默认值不合理，返回一个日期提示位
        base = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return {'at': base + dt.timedelta(days=day_delta), 'repeat': False,
                'span': (s.find(dw), s.find(dw) + len(dw)), 'date_only': True}

    return None


def strip_when(text, span):
    """把时间短语从正文里摘掉，剩下的才是「要提醒的事」。"""
    if not span:
        return text
    a, b = span
    out = (text[:a] + ' ' + text[b:]).strip()
    return re.sub(r'^[，,、\s]+|[，,、\s]+$', '', out)


DIRT_RE = re.compile(
    r'(今天|明天|后天|大后天|今晚|明晚|今早|明早|今儿|明儿|凌晨|早上|早晨|上午|'
    r'中午|下午|傍晚|晚上|夜里|每天|天天|每日|每?周[一二三四五六日天]|'
    r'星期[一二三四五六日天]|礼拜[一二三四五六日天]|之?后|的时候)')


def clean_what(text):
    """去掉「提醒我 / 叫我 / 记得」这类壳，剩下的当提醒内容。"""
    s = (text or '').strip()
    s = re.sub(r'^(那个|嗯|呃|麻烦你?|帮我|请|能不能|可以)?\s*', '', s)
    s = re.sub(r'(提醒我一下|提醒我|提醒下我|叫我一下|叫我|记得|别忘了|记得要)', '', s)
    s = re.sub(r'^(要|去|一下)', '', s)
    s = DIRT_RE.sub('', s)
    s = re.sub(r'[，,、\s]+', ' ', s).strip(' 。.!！?？')
    return s


# ------------------------------------------------------------------ 人设话术 --
class Talk(object):
    """话术库。短、平、不热情，但信息给准。"""

    HI = ['嗯。', '在。', '……有事？', '嗯，我在。']
    BYE = ['……去吧。', '嗯，走吧。', '好。']
    THANKS = ['不用谢。', '嗯。', '……这没什么。']
    PRAISE = ['……知道就好。', '嗯，我确实不错。', '别夸了，会当真的。']
    IDLE = ['……贝斯弦有点锈了。', '草，好吃。', '今天也没钱。',
            '要听我弹一段吗。', '……有点困。', '别一直盯着我看。']
    NO_MONEY = ['钱包是空的。', '……你请我？', '钱的事别提。']
    EAT = ['草。', '……路边的草，嚼起来是甜的。', '饿了就吃草，很省钱。']
    BASS = ['贝斯是本体。', '……想听？', '低音才是骨架。']

    @classmethod
    def pick(cls, lst):
        return random.choice(lst)


# ------------------------------------------------------------------ 干活小工具 --
def front_window_title():
    """当前最前面那个窗口的标题（Windows）。"""
    if sys.platform != 'win32':
        return ''
    try:
        import ctypes
        u = ctypes.windll.user32
        hwnd = u.GetForegroundWindow()
        if not hwnd:
            return ''
        n = u.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(n + 2)
        u.GetWindowTextW(hwnd, buf, n + 2)
        return buf.value.strip()
    except Exception:
        return ''


def front_process_name():
    if sys.platform != 'win32':
        return ''
    try:
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        k = ctypes.windll.kernel32
        hwnd = u.GetForegroundWindow()
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        h = k.OpenProcess(0x1000, False, pid.value)
        if not h:
            return ''
        buf = ctypes.create_unicode_buffer(512)
        size = wintypes.DWORD(512)
        k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
        k.CloseHandle(h)
        return os.path.basename(buf.value)
    except Exception:
        return ''


def desktop_stats():
    """桌面第一层的文件按后缀归类，只统计不动手。"""
    home = os.path.expanduser('~')
    cands = [os.path.join(home, 'Desktop'), os.path.join(home, 'OneDrive', 'Desktop')]
    desk = next((p for p in cands if os.path.isdir(p)), None)
    if not desk:
        return None
    groups = {}
    total = 0
    size = 0
    for name in os.listdir(desk):
        p = os.path.join(desk, name)
        if not os.path.isfile(p):
            continue
        total += 1
        ext = (os.path.splitext(name)[1] or '无后缀').lower()
        groups[ext] = groups.get(ext, 0) + 1
        try:
            size += os.path.getsize(p)
        except Exception:
            pass
    top = sorted(groups.items(), key=lambda kv: -kv[1])[:4]
    return {'dir': desk, 'total': total, 'size': size, 'top': top}


def weather_now(city_code='101270101'):
    """国内免 key 的天气（itboy 接口，成都默认）。失败返回 None。"""
    q = 'http://t.weather.itboy.net/api/weather/city/%s' % city_code
    try:
        req = urllib.request.Request(q, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as r:
            d = json.loads(r.read().decode('utf-8'))
        data = d.get('data') or {}
        fc = (data.get('forecast') or [{}])[0]
        hi = re.sub(r'[^\d-]', '', fc.get('high') or '')
        lo = re.sub(r'[^\d-]', '', fc.get('low') or '')
        return {
            't': data.get('wendu'),
            'type': fc.get('type') or '',
            'high': hi, 'low': lo,
            'notice': (fc.get('notice') or '')[:40],
            'city': (d.get('cityInfo') or {}).get('city', ''),
        }
    except Exception:
        return None


WCODE = {0: '晴', 1: '晴间多云', 2: '多云', 3: '阴', 45: '雾', 48: '雾凇',
         51: '小毛毛雨', 53: '毛毛雨', 55: '大毛毛雨', 61: '小雨', 63: '中雨',
         65: '大雨', 71: '小雪', 73: '中雪', 75: '大雪', 80: '阵雨', 81: '强阵雨',
         82: '暴雨', 95: '雷阵雨', 96: '雷阵雨带冰雹'}


# ------------------------------------------------------------------ 对话主体 --
def _tidy_reply(txt):
    """模型的话要过一遍：去引号、压成一行、别念自己的名字、别超过三行气泡。"""
    t = (txt or '').strip()
    if not t:
        return ''
    t = re.sub(r'\s+', ' ', t.replace('\n', ' ')).strip()
    t = t.strip('“”"\'「」')
    for pre in ('山田凉：', '山田凉:', '山田：', '我：'):
        if t.startswith(pre):
            t = t[len(pre):].strip()
    return t[:70]


class PetChat(object):
    def __init__(self, pet):
        self.pet = pet
        self.pending = None          # (kind, data) 等待用户补一句话
        self.mem = None
        try:
            if pet_memory is not None:
                self.mem = pet_memory.load()
        except Exception:
            self.mem = None
        self.history = list(self.mem.hist) if self.mem else []   # 重启接着聊
        self.history = self.history[-12:]
        self.last_topic = None
        self.last_expr = ''          # 模型这句话带的情绪，交给桌宠换表情

    # -- 对外唯一入口 ------------------------------------------------------
    def handle(self, text):
        text = (text or '').strip()
        if not text:
            return ''
        self._push('user', text)

        # 等待补全的上下文优先
        if self.pending:
            r = self._resume(text)
            if r:
                self._push('pet', r)
                return r

        # 顺手记：用户随口说的事实，本地正则抽，不花 token
        if self.mem is not None and not self.pending:
            try:
                self.mem.learn(text)
            except Exception:
                pass

        # 办事类：这些只走规则，模型不碰，免得它把"整理桌面"理解成删文件
        for fn in (self._memory, self._remind, self._todo, self._query,
                   self._find, self._disk, self._work, self._control):
            try:
                r = fn(text)
            except Exception:
                r = None
            if r:
                self._push('pet', r)
                return r

        # 闲聊和开放问答：模型开着就交给它，失败再回落话术
        cfg = getattr(self.pet, 'cfg', {}) or {}
        llm_cfg = cfg.get('llm') or {}
        self.last_expr = ''
        if pet_llm is not None and pet_llm.enabled(llm_cfg):
            try:
                ok, txt = pet_llm.ask(
                    pet_llm.build_messages(text, self.history[:-1],
                                           self._llm_context(),
                                           llm_cfg.get('persona') or '',
                                           self.mem.render() if self.mem else ''),
                    llm_cfg)
            except Exception:
                ok, txt = False, ''
            if not ok and pet_llm.is_broke(txt):
                # 钱没了不是"她不会说话"，是没钱了：举碗提醒一次，再回落到本地话术
                try:
                    self.pet.broke_alert(txt)
                except Exception:
                    pass
            if ok:
                clean, emo = pet_llm.parse_reply(txt)
                r = _tidy_reply(clean)
                if r:
                    self.last_expr = emo
                    self._push('pet', r)
                    return r

        r = None
        try:
            r = self._small(text)
        except Exception:
            r = None
        if r:
            self._push('pet', r)
            return r
        r = Talk.pick(Talk.IDLE)
        self._push('pet', r)
        return r

    def _push(self, who, txt):
        self.history.append((who, txt))
        self.history = self.history[-12:]
        if self.mem is not None:
            try:
                self.mem.add_turn(who, txt)
            except Exception:
                pass

    def _llm_context(self):
        """给模型一点点当下的信息，问"我在干嘛"才接得上。只取现成的，不联网。"""
        bits = [time.strftime('%H:%M')]
        try:
            t = front_window_title()
            if t:
                bits.append('前台窗口「%s」' % t[:24])
        except Exception:
            pass
        try:
            timers, memos = self.pet.tasks.count()
            n = int(timers) + int(memos)
            if n:
                bits.append('待办 %d 件' % n)
        except Exception:
            pass
        return '，'.join(bits)

    # -- 补全 --------------------------------------------------------------
    def _resume(self, text):
        kind, data = self.pending
        if kind == 'remind_time':
            what, d0 = data
            w = parse_when(text)
            if not w:
                return None
            self.pending = None
            if d0 and not w.get('rel'):
                at = dt.datetime.combine(d0, w['at'].time())
                if at <= dt.datetime.now():
                    at += dt.timedelta(days=1)
                w = dict(w)
                w['at'] = at
            return self._make_timer(what, w)
        if kind == 'confirm_clean':
            self.pending = None
            if re.search(r'^(好|要|嗯|行|可以|去吧|整理|是的|对)', text):
                return self._do_clean_desktop()
            return '……那就先放着。'
        if kind == 'confirm_disk':
            self.pending = None
            if re.search(r'^(好|要|嗯|行|可以|去吧|清|删|是的|对|都清)', text):
                return self._do_disk_clean(data or [])
            return '……那就留着。'
        if kind == 'confirm_recycle':
            self.pending = None
            if re.search(r'^(好|要|嗯|行|可以|去吧|清|删|空|是的|对)', text):
                ok = pet_tools.empty_recycle() if pet_tools is not None else False
                return '……清空了。' if ok else '……没清成，可能被占用了。'
            return '……那就留着。'
        if kind == 'todo_text':
            self.pending = None
            body = text.strip(' 。.!！?？')
            return self._append_memo(body) if body else '……算了。'
        self.pending = None
        return None

    # -- 提醒 --------------------------------------------------------------
    def _remind(self, text):
        # 「你记得我什么」是在问记忆，不是让你定闹钟
        if re.search(r'记(得|住)(我)?(什么|啥|多少|哪些|几条)', text):
            return None
        if not re.search(r'提醒|叫我|闹钟|定时|记得|别忘|蹲一下|到点', text):
            # 「每天八点吃早饭」这种没有「提醒」字样也算
            if not (re.search(r'每天|每周', text) and parse_when(text)):
                return None

        what = clean_what(text)
        w = parse_when(text)
        if w and not w.get('date_only'):
            what = clean_what(strip_when(text, w.get('span')))
            return self._make_timer(what, w)
        if w and w.get('date_only'):
            # 只说了「明天」，问几点，顺便记住日期
            self.pending = ('remind_time', (what, w['at'].date()))
            return '%s几点？' % _day_word(w['at'])
        # 完全没时间
        self.pending = ('remind_time', (what or '提醒', None))
        if what and what != '提醒':
            return '「%s」几点？' % what
        return '几点？'

    def _make_timer(self, what, w):
        at = w['at']
        repeat = bool(w.get('repeat'))
        what = (what or '').strip() or '时间到了'
        try:
            self.pet.tasks.add_timer(what, at.timestamp(), repeat)
            self.pet.on_tasks_changed(None)
        except Exception:
            return '……这条没记上，任务存储出错了。'
        n = len(self.pet.tasks.pending_timers())
        lead = ('每天 ' + _hm(at)) if repeat else ('%s %s' % (_day_word(at), _hm(at)))
        tail = '……记下了。' if n <= 1 else '……列表里 %d 条了。' % n
        return '%s，%s。%s' % (lead, what, tail)

    # -- 待办 / 备忘 --------------------------------------------------------
    def _todo(self, text):
        m = re.match(r'^(?:记一下|记一笔|记个待办|加个待办|待办|备忘|帮我记|记下|记：|记:)'
                     r'[：:，,\s]*(.*)$', text)
        if not m:
            return None
        body = (m.group(1) or '').strip(' 。.!！?？')
        if not body:
            self.pending = ('todo_text', None)
            return '记什么？'
        return self._append_memo(body)

    def _append_memo(self, body):
        try:
            cur = self.pet.memo_text() or ''
            if cur and not cur.endswith('\n'):
                cur += '\n'
            self.pet.write_memo(cur + '· ' + body + '\n')
            self.pet.on_tasks_changed(None)
        except Exception:
            return '……备忘没写进去。'
        n = len(self.pet.tasks.memo_pending())
        return '「%s」。……记在备忘里了，还剩 %d 件。' % (body, n)

    # -- 查安排 ------------------------------------------------------------
    def _query(self, text):
        if re.search(r'还有(什么|啥|几)|有没有事|安排|日程|待办(有|还剩)|剩下(什么|啥)|要做(什么|啥)|任务', text):
            timers = self.pet.tasks.pending_timers()
            memos = self.pet.tasks.memo_pending()
            if not timers and not memos:
                return '……空的。今天没什么事。'
            parts = []
            if timers:
                t = timers[0]
                parts.append('%s %s 要%s' % (_day_word(dt.datetime.fromtimestamp(t['due'])),
                                            time.strftime('%H:%M', time.localtime(t['due'])),
                                            t['text']))
                if len(timers) > 1:
                    parts.append('后面还有 %d 条定时' % (len(timers) - 1))
            if memos:
                parts.append('备忘里 %d 件没勾' % len(memos))
            return '%s。' % '，'.join(parts)
        if re.search(r'几点|什么时间|现在.*(时间|几点)|日期|今天几号|星期几', text):
            now = dt.datetime.now()
            wk = '一二三四五六日'[now.weekday()]
            return '现在 %s，%d月%d日 星期%s。' % (now.strftime('%H:%M'), now.month, now.day, wk)
        return None

    # -- 记忆 --------------------------------------------------------------
    def _memory(self, text):
        if self.mem is None:
            return None
        if re.search(r'(记忆|记的|记性).{0,5}(清空|忘记|忘掉|删掉|重置|清零)|'
                     r'(清空|忘掉|删掉|重置|忘了).{0,4}记忆|你忘了我吧', text):
            self.mem.forget_all()
            return '……清空了。重新认识吧。'
        if re.search(r'你(都)?记(得|住)我(什么|啥|多少|哪些)|记(得|住)(我)?(什么|啥|多少)|'
                     r'(记忆|记性).{0,4}(多少|几条|多大|有几)', text):
            st = self.mem.stats()
            if not st['facts'] and not st['notes']:
                return '……还没记住你什么。多聊几句。'
            bits = ['%s %s' % (it['k'], it['v']) for it in self.mem.facts[-3:]]
            bits += ['「%s」' % it['v'] for it in self.mem.notes[-2:]]
            return '记住 %d 件事、%d 条叮嘱。……%s。' % (
                st['facts'], st['notes'], '，'.join(bits))
        return None

    # -- 找文件 ------------------------------------------------------------
    _FIND_STOP = ('帮我找', '帮忙找', '帮我', '帮忙', '麻烦', '给我', '你', '能不能', '可以',
                  '找一下', '找找', '搜一下', '搜搜', '查一下', '查查', '找', '搜', '查', '翻',
                  '一下', '一个', '那个', '这个', '那份', '这份', '些', '个', '的',
                  '文件', '文档', '图片', '照片', '视频', '表格', '截图',
                  '在哪', '在哪里', '哪儿', '哪里', '位置', '路径', '放哪', '放到',
                  '有没有', '看看', '我的', '我', '上次', '之前', '刚才', '那次', '那会儿',
                  '东西', '玩意', '玩意儿', '那玩意',
                  '吗', '呢', '了', '啊', '吧', '呀', '在', '里')

    def _kw_of(self, text):
        s = text
        for w in self._FIND_STOP:
            s = s.replace(w, ' ')
        s = re.sub(r'[，,。.!！?？、:：;；"“”\'‘’（）()【】\[\]~～]', ' ', s)
        return re.sub(r'\s+', ' ', s).strip()

    def _find(self, text):
        if pet_tools is None:
            return None
        if not re.search(r'找|搜|查|翻|在哪|哪里|哪儿|路径|放哪', text):
            return None
        # 别抢别人的活
        if re.search(r'提醒|叫我|闹钟|待办|备忘|记一下|天气|几点|窗口|'
                     r'[Cc][盘]|清理|清一下|垃圾|缓存|换装|坐下|站起来|记忆', text):
            return None
        kw = self._kw_of(text)
        recent_only = not kw
        if not recent_only and len(kw) > 24:
            kw = kw[:24]
        r = pet_tools.find_files(kw, limit=8, recent_only=recent_only)
        items = r.get('items') or []
        if not items:
            tail = '……没找到。' if kw else '……最近没什么文件。'
            if r.get('cut'):
                tail += '（只翻了一部分目录）'
            return tail
        top = items[0]
        where = self._short_path(top['path'])
        when = self._ago(top['mtime'])
        extra = ''
        if len(items) > 1:
            extra = '……另外 %d 个同名/相近的。' % (len(items) - 1)
        if r.get('cut'):
            extra += '（翻到一半先给你）'
        return '「%s」，%s，%s。%s' % (top['name'][:24], where, when, extra)

    def _short_path(self, path):
        """路径太长，只留「末级目录」。"""
        try:
            d = os.path.dirname(path)
            home = os.path.expanduser('~')
            for k, v in (('Desktop', '桌面'), ('Downloads', '下载'), ('Documents', '文档')):
                if k in d:
                    return v + '\\' + os.path.basename(d)
            if os.path.normcase(d).startswith(os.path.normcase(home)):
                d = d[len(home):].lstrip('\\')
                return d or '家目录'
            parts = d.split(os.sep)
            return '\\'.join(parts[-2:]) if len(parts) > 2 else d
        except Exception:
            return '本机'

    @staticmethod
    def _ago(ts):
        try:
            d = time.time() - float(ts)
        except Exception:
            return ''
        if d < 3600:
            return '%d 分钟前' % max(1, int(d // 60))
        if d < 86400:
            return '%d 小时前' % int(d // 3600)
        if d < 86400 * 2:
            return '昨天'
        if d < 86400 * 30:
            return '%d 天前' % int(d // 86400)
        return time.strftime('%Y-%m-%d', time.localtime(ts))

    # -- 清垃圾 ------------------------------------------------------------
    def _disk(self, text):
        if pet_tools is None:
            return None
        # 「整理桌面」「清一下下载文件夹」是搬文件，不是清垃圾
        if re.search(r'桌面|文件夹|下载|文档|归档', text) and not re.search(r'[Cc][盘]', text):
            return None
        want_c = bool(re.search(r'[Cc][盘]|系统盘', text))
        want_clean = bool(re.search(r'清理|清一下|清一清|清清|清下|扫|腾|垃圾|缓存|空间不够|满了|满了', text))
        if re.search(r'回收站', text) and re.search(r'清|删|空', text):
            sz, n = pet_tools.recycle_stats()
            if sz <= 0:
                return '回收站本来就是空的。'
            self.pending = ('confirm_recycle', None)
            return '回收站 %s、%d 个文件，清空就找不回来了。…真要清？' % (
                pet_tools.human_size(sz), n)
        if not (want_c and want_clean) and not want_clean:
            return None
        if not want_clean:
            return None
        rows = pet_tools.scan()
        if not rows:
            return '……没扫到什么能清的。挺干净。'
        total = sum(r['size'] for r in rows)
        fd = pet_tools.c_drive_free()
        lead = ('C 盘剩 %s。' % pet_tools.human_size(fd['free'])) if fd else ''
        top = rows[:2]
        desc = '、'.join('%s %s' % (r['name'], pet_tools.human_size(r['size'])) for r in top)
        self.pending = ('confirm_disk', rows)
        return '%s能清 %s：%s%s。……清吗？' % (
            lead, pet_tools.human_size(total), desc, '等' if len(rows) > 2 else '')

    def _do_disk_clean(self, rows):
        keys = [r['key'] for r in rows
                if not r.get('admin') and r.get('key') != 'recycle']
        if not keys:
            return '……都得要管理员，或者只有回收站，没动。'
        freed, ok_n, bad_n = pet_tools.clean(keys)
        fd = pet_tools.c_drive_free()
        tail = '，C 盘现在剩 %s' % pet_tools.human_size(fd['free']) if fd else ''
        skip = [r['name'] for r in rows if r.get('admin') or r.get('key') == 'recycle']
        note = ('；%s 没动' % '、'.join(skip[:2])) if skip else ''
        if freed <= 0:
            return '……一个也没删掉，可能都被占用了。'
        return '清了 %d 个，腾出 %s%s%s。' % (ok_n, pet_tools.human_size(freed), tail, note)

    # -- 干活 --------------------------------------------------------------
    def _work(self, text):
        # 当前窗口
        if re.search(r'(我|你)?(现在)?在(看|用|开|做)(什么|啥)|当前(窗口|应用|程序)|前面(是|在)', text):
            title = front_window_title()
            proc = front_process_name()
            if not title and not proc:
                return '……没看到什么窗口。'
            name = proc.replace('.exe', '') if proc else '不知道什么程序'
            short = title[:26] + ('…' if len(title) > 26 else '')
            if short and short.lower() == name.lower():
                return '%s。……在忙这个？' % name
            return '「%s」，%s。……要我看内容吗？' % (short or name, name)

        # 天气
        if re.search(r'天气|下雨|气温|冷不冷|热不热|带伞', text):
            w = weather_now()
            if not w or w.get('t') in (None, ''):
                return '……天气查不到，网断了？'
            desc = w.get('type') or '说不好'
            tail = ''
            if w.get('high') and w.get('low'):
                tail = '，%s~%s 度。' % (w['low'], w['high'])
            t = str(w['t'])
            if t.endswith('.0'):
                t = t[:-2]
            return '外面 %s 度，%s%s' % (t, desc, tail)

        # 桌面盘点 / 清理
        if '桌面' in text and re.search(r'乱|整|清|收|文件|堆|多|杂', text):
            st = desktop_stats()
            if not st or st['total'] == 0:
                return '桌面是空的。……挺自律。'
            top = '、'.join('%s %d 个' % (e.lstrip('.'), c) for e, c in st['top'])
            self.pending = ('confirm_clean', st)
            if re.search(r'整|清|收', text):
                return '桌面 %d 个文件，%s。……都挪进「桌面归档」按类型分？' % (
                    st['total'], top)
            return '桌面 %d 个文件，主要是 %s。……要我整理吗？' % (st['total'], top)

        # 打开程序 / 网址这类先不做，直说
        if re.search(r'^(打开|启动|关掉|关闭)\s*\S+', text):
            return '……这个我还做不到，得你自己来。'
        return None

    def _do_clean_desktop(self):
        st = desktop_stats()
        if not st:
            return '……找不到桌面目录。'
        base = os.path.join(st['dir'], '桌面归档')
        moved = 0
        try:
            for name in os.listdir(st['dir']):
                p = os.path.join(st['dir'], name)
                if not os.path.isfile(p) or name.startswith('.'):
                    continue
                ext = (os.path.splitext(name)[1] or '无后缀').lower().lstrip('.')
                sub = os.path.join(base, ext or '无后缀')
                os.makedirs(sub, exist_ok=True)
                dst = os.path.join(sub, name)
                if os.path.exists(dst):
                    stem, sfx = os.path.splitext(name)
                    dst = os.path.join(sub, '%s_%d%s' % (stem, int(time.time()), sfx))
                os.replace(p, dst)
                moved += 1
        except Exception as e:
            return '……挪到一半出错了，动了 %d 个。' % moved
        if not moved:
            return '没什么可挪的。'
        return '挪了 %d 个，按后缀分好了。……桌面干净了。' % moved

    # -- 控制 --------------------------------------------------------------
    def _control(self, text):
        p = self.pet
        if re.search(r'(别|不要|停止|闭嘴|安静)(说|念|讲|吵)', text) or text in ('别说了', '安静'):
            p.bubble_text = ''
            p.bubble_alpha = 0.0
            p.bubble_left = 0
            return '……'
        if re.search(r'坐下|坐一会|坐着', text):
            p.start_action('sit', quiet=True)
            return '嗯，坐会儿。'
        if re.search(r'站起来|起立|站好', text):
            p.stand_up()
            return '……好。'
        if re.search(r'弹|来一段', text) and '弹窗' not in text:
            p.start_action('play', quiet=True)
            return Talk.pick(Talk.BASS)
        if re.search(r'走两步|散个步|走走|溜达', text):
            p.begin_walk(quiet=True)
            return '……跟上。'
        if re.search(r'换.{0,4}(装|衣|服)|换装|穿.{0,4}(校服|女仆|演出)', text):
            if re.search(r'女仆', text):
                p.set_outfit('maid')
                return '……女仆装。'
            if re.search(r'演出|舞台', text):
                p.set_outfit('stage')
                return '……演出服，要上台了？'
            if re.search(r'校服|上学', text):
                p.set_outfit('school')
                return '……校服。'
            p.toggle_outfit()
            return '……换了。'
        if re.search(r'摸摸|摸头|抱抱|抱一下', text):
            p.pet_head()
            return '……嗯。'
        return None

    # -- 闲聊 --------------------------------------------------------------
    def _small(self, text):
        t = text.strip('。.!！?？~ ')
        if re.search(r'^(你好|嗨|hi|hello|在吗|在不在|喂)', t, re.I):
            return Talk.pick(Talk.HI)
        if re.search(r'^(再见|拜拜|晚安|走了|我走了)', t):
            return Talk.pick(Talk.BYE)
        if re.search(r'谢谢|多谢|感谢', t):
            return Talk.pick(Talk.THANKS)
        if re.search(r'厉害|好看|可爱|喜欢你|真棒|帅', t):
            return Talk.pick(Talk.PRAISE)
        if re.search(r'你(叫|是)(什么|谁)|名字', t):
            return '山田凉。贝斯手。……记住了。'
        if re.search(r'(没钱|穷|借钱|请客|多少钱)', t):
            return Talk.pick(Talk.NO_MONEY)
        if re.search(r'(吃|饿|草)', t):
            return Talk.pick(Talk.EAT)
        if re.search(r'(贝斯|弹琴|音乐|乐队)', t):
            return Talk.pick(Talk.BASS)
        if re.search(r'(累|困|烦|难受|压力)', t):
            return '……那就歇会儿。事不会跑。'
        if re.search(r'(你是谁|介绍一下自己|自我介绍)', t):
            return '山田凉。结束乐队的贝斯。喜欢独处，也喜欢草。'
        if re.search(r'(能做什么|会什么|帮我|功能|怎么用)', t):
            return '能记提醒、记待办、看你在忙什么、报天气。……说人话就行。'
        if len(t) <= 12:
            return Talk.pick(Talk.IDLE)
        return None
