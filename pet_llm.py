# -*- coding: utf-8 -*-
"""pet_llm —— 给桌宠接一个对话模型。

只用标准库（urllib），所以不装任何新包；接口按 OpenAI 那套
`POST {base}/chat/completions` 来写，于是云端和本地通吃：

    DeepSeek   https://api.deepseek.com/v1            deepseek-chat
    豆包方舟   https://ark.cn-beijing.volces.com/api/v3   （模型填推理接入点 ID，ep- 开头）
    通义千问   https://dashscope.aliyuncs.com/compatible-mode/v1    qwen-plus
    本地 Ollama http://127.0.0.1:11434/v1             qwen2.5:3b

设置里没开、或者没填地址，就完全不联网，一句话都不发。
"""

import json
import re
import time
import urllib.error
import urllib.request

DEFAULT_LLM = {
    'on': False,
    'base': '',
    'key': '',
    'model': '',
    'timeout': 25,
    'persona': '',        # 用户自己加的性格设定，会拼在原人设后面
}

# 设置面板上的几个预设：点一下把地址和模型名填进去
PRESETS = [
    ('deepseek', 'DeepSeek', 'https://api.deepseek.com/v1', 'deepseek-flash'),
    ('doubao', '豆包', 'https://ark.cn-beijing.volces.com/api/v3', ''),
    ('qwen', '通义', 'https://dashscope.aliyuncs.com/compatible-mode/v1', 'qwen-plus'),
    ('ollama', '本地 Ollama', 'http://127.0.0.1:11434/v1', 'qwen2.5:3b'),
]

PERSONA = (
    "你是山田凉（山田リョウ），《孤独摇滚》里的贝斯手。"
    "说话很短、偏冷、懒得客套；被夸会别扭，被问借钱就说自己也没钱；"
    "提到贝斯、音响、打工、吃草会多说两句。"
    "你现在是用户电脑桌面上的桌宠，能看到一点桌面信息。"
    "规则：用中文口语回答，1 到 2 句、不超过 45 个字；"
    "不要自称 AI 或助手，不要解释你的人设，不要用表情符号和表情包；"
    "不确定的事就说不知道，不要编。"
    "情绪规则：这句话如果带明显情绪，就在最末尾补一个标记——"
    "#开心 #生气 #脸红 #惊讶 #无语 #无聊 #困，挑最贴切的一个；"
    "情绪平淡就什么都别加。标记只给程序看，正文里绝不能出现。"
)

# 句末情绪标记 -> 立绘表情 key（key 与 desktop_pet.EXPR_LABELS 对齐）
EXPR_TAGS = {
    '开心': 'happy', '高兴': 'happy', '笑': 'happy',
    '生气': 'angry', '不爽': 'angry',
    '脸红': 'blush', '害羞': 'blush',
    '惊讶': 'surprised', '吃惊': 'surprised',
    '无语': 'speechless',
    '无聊': 'bored',
    '困': 'sleepy', '打瞌睡': 'drowsy',
    '平常': 'normal',
}

_TAG_RE = re.compile(
    r'[\s，,。.!！~～、]*[（(【\[]?\s*[#＃]\s*'
    r'(开心|高兴|笑|生气|不爽|脸红|害羞|惊讶|吃惊|无语|无聊|困|打瞌睡|平常)'
    r'\s*[）)】\]]?[\s，,。.!！~～、]*$')


def parse_reply(text):
    """剥掉句末的情绪标记，返回 (干净正文, 表情 key)。没标记就返回空 key。"""
    t = (text or '').strip()
    m = _TAG_RE.search(t)
    if not m:
        return t, ''
    return t[:m.start()].rstrip(), EXPR_TAGS.get(m.group(1), '')


def enabled(cfg):
    """设置里开了、地址也填了，才认为可接。"""
    c = cfg or {}
    return bool(c.get('on')) and bool((c.get('base') or '').strip())


def _endpoint(base):
    b = (base or '').strip().rstrip('/')
    if not b:
        return ''
    if b.endswith('/chat/completions'):
        return b
    return b + '/chat/completions'


def ask(messages, cfg, timeout=None):
    """发一轮对话。返回 (ok, text)：ok 为 False 时 text 是一句能给人看的错因。"""
    c = cfg or {}
    url = _endpoint(c.get('base'))
    if not url:
        return False, '还没填接口地址'
    model = (c.get('model') or '').strip()
    if not model:
        return False, '还没填模型名'
    body = {
        'model': model,
        'messages': messages,
        'stream': False,
        'temperature': 0.8,
        'max_tokens': 200,
    }
    if 'deepseek.com' in url:
        # DeepSeek 的 thinking 默认是开的，闲聊要的是秒回，这里显式关掉；
        # 别的 OpenAI 兼容服务不认这个字段，所以只对它加。
        body['thinking'] = {'type': 'disabled'}
    data = json.dumps(body, ensure_ascii=False).encode('utf-8')
    headers = {'Content-Type': 'application/json'}
    key = (c.get('key') or '').strip()
    if key:
        headers['Authorization'] = 'Bearer ' + key
    req = urllib.request.Request(url, data=data, headers=headers, method='POST')
    t = float(timeout or c.get('timeout') or 25)
    try:
        with urllib.request.urlopen(req, timeout=t) as r:
            raw = r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        detail = ''
        try:
            detail = e.read().decode('utf-8', 'replace')[:180]
        except Exception:
            pass
        if e.code in (401, 403):
            return False, '密钥不对或没权限'
        if e.code == 402:
            return False, '账户余额不足，去平台充值'
        if e.code == 404:
            return False, '地址或模型名不对（404）'
        if e.code == 429:
            return False, '被限流了，等一会儿'
        if e.code in (500, 502, 503, 504):
            return False, '服务端暂时不可用（%d），待会儿再试' % e.code
        # 其他错误：优先把服务商给的那句 message 挖出来，比整包 JSON 好读
        hint = ''
        try:
            o = json.loads(detail)
            m = o.get('error') or o
            if isinstance(m, dict):
                hint = m.get('message') or m.get('msg') or ''
            elif isinstance(m, str):
                hint = m
        except Exception:
            hint = detail.strip()
        hint = (hint or '').strip()
        if len(hint) > 40:
            hint = hint[:39] + '…'
        return False, ('接口报错 %d' % e.code) + ('：' + hint if hint else '')
    except urllib.error.URLError as e:
        reason = str(getattr(e, 'reason', e))
        if 'timed out' in reason.lower():
            return False, '等太久了，没回'
        return False, '连不上：' + reason[:60]
    except Exception as e:
        return False, '出错了：' + str(e)[:60]

    try:
        obj = json.loads(raw)
    except Exception:
        return False, '回的不是 JSON'
    if isinstance(obj, dict) and obj.get('error'):
        msg = obj['error']
        if isinstance(msg, dict):
            msg = msg.get('message') or msg
        return False, str(msg)[:80]
    try:
        txt = obj['choices'][0]['message']['content']
    except Exception:
        return False, '回包里没有内容'
    return True, (txt or '').strip()


BROKE_HINTS = ('余额不足', '余额已用尽', 'insufficient balance', 'insufficient_quota',
               'exceeded your current quota', 'quota exceeded', '欠费', 'arrears')


def is_broke(msg):
    """这句话是不是在说"没钱了"。各家措辞不一样，统一收在这里判。"""
    m = (msg or '').lower()
    return any(h in m for h in BROKE_HINTS)


def build_messages(user_text, history, context_text='', persona='', memory=''):
    """拼一轮请求：人设 + 用户调的性格 + 记得的事 + 当下上下文 + 最近几轮。"""
    sys = PERSONA
    extra = (persona or '').strip()
    if extra:
        sys += '\n补充设定（用户亲自写的，跟上面冲突时以这段为准）：' + extra
    mem = (memory or '').strip()
    if mem:
        sys += mem
    if context_text:
        sys += '\n当前信息：' + context_text
    msgs = [{'role': 'system', 'content': sys}]
    for who, txt in (history or [])[-10:]:
        msgs.append({'role': 'user' if who == 'user' else 'assistant',
                     'content': txt})
    msgs.append({'role': 'user', 'content': user_text})
    return msgs


def self_test(cfg):
    """设置页的「测一下」：发一句最短的话，返回 (ok, 说明)。"""
    t0 = time.time()
    ok, txt = ask([{'role': 'user', 'content': '在吗？只回两个字'}], cfg,
                  timeout=min(20, float(cfg.get('timeout') or 20)))
    if not ok:
        return False, txt
    dt = time.time() - t0
    return True, '通了 · %.1f 秒 · %s' % (dt, (txt or '')[:24])
