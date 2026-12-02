# -*- coding: utf-8 -*-
"""确认 thinking=disabled 只对 deepseek 生效，别的服务请求体不变。"""
import json
import sys

sys.path.insert(0, r'E:\WorkBuddy\2026-11-19-09-50-35')
import pet_llm

cap = {}


class Resp(object):
    def __init__(self, b):
        self.b = b

    def read(self):
        return self.b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_urlopen(req, timeout=None):
    cap['body'] = json.loads(req.data.decode('utf-8'))
    cap['url'] = req.full_url
    return Resp(json.dumps({"choices": [{"message": {"content": "嗯"}}]}).encode())


pet_llm.urllib.request.urlopen = fake_urlopen

CASES = [
    ('deepseek', 'https://api.deepseek.com/v1', 'deepseek-flash'),
    ('deepseek(无/v1)', 'https://api.deepseek.com', 'deepseek-flash'),
    ('ollama', 'http://127.0.0.1:11434/v1', 'qwen2.5:3b'),
    ('qwen', 'https://dashscope.aliyuncs.com/compatible-mode/v1', 'qwen-plus'),
]

for tag, base, model in CASES:
    ok, txt = pet_llm.ask([{'role': 'user', 'content': '在吗'}],
                          {'base': base, 'model': model, 'key': 'k'})
    b = cap['body']
    print('%-16s url=%s' % (tag, cap['url']))
    print('%-16s model=%-14s thinking=%s' % ('', b.get('model'), b.get('thinking')))
