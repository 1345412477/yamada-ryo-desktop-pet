# -*- coding: utf-8 -*-
"""临时自测：起一个假的 OpenAI 兼容服务，打通 pet_llm 和 PetChat 的模型分支。"""
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

GOT = []
MODE = {'kind': 'ok'}


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0))
        raw = self.rfile.read(n).decode('utf-8')
        GOT.append((self.path, dict(self.headers), json.loads(raw)))
        if MODE['kind'] == '401':
            self.send_response(401)
            self.end_headers()
            self.wfile.write(b'{"error":{"message":"invalid key"}}')
            return
        out = {"choices": [{"message": {"content": "……嗯。别吵，我在调弦。"}}]}
        b = json.dumps(out, ensure_ascii=False).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


srv = HTTPServer(('127.0.0.1', 18099), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()

ROOT = r'E:\WorkBuddy\2026-11-19-09-50-35'
sys.path.insert(0, ROOT)
import pet_llm  # noqa
import pet_chat  # noqa

CFG = {'on': True, 'base': 'http://127.0.0.1:18099/v1',
       'model': 'test-m', 'key': 'sk-test', 'timeout': 8}

print('enabled(on+base)      :', pet_llm.enabled(CFG))
print('enabled(empty base)   :', pet_llm.enabled({'on': True, 'base': ''}))
print('enabled(off)          :', pet_llm.enabled({'on': False, 'base': 'x'}))

ok, txt = pet_llm.ask(pet_llm.build_messages('今天好累', [], '09:20，前台窗口「记事本」'), CFG)
print('ask ->', ok, txt)
path, hdrs, body = GOT[-1]
print('path                  :', path)
print('auth                  :', hdrs.get('Authorization'))
print('model                 :', body.get('model'))
print('roles                 :', [m['role'] for m in body['messages']])
print('system head           :', body['messages'][0]['content'][:26])
print('ctx carried           :', '记事本' in body['messages'][0]['content'])

ok2, msg2 = pet_llm.self_test(CFG)
print('self_test             :', ok2, msg2)

MODE['kind'] = '401'
ok3, msg3 = pet_llm.ask([{'role': 'user', 'content': 'hi'}], CFG)
print('bad key               :', ok3, msg3)
MODE['kind'] = 'ok'

ok4, msg4 = pet_llm.ask([{'role': 'user', 'content': 'hi'}],
                        dict(CFG, base='http://127.0.0.1:18098/v1'))
print('port closed           :', ok4, msg4)


class FakeTasks(object):
    def count(self):
        return (1, 2)


class FakePet(object):
    cfg = {'llm': CFG}

    def __init__(self):
        self.tasks = FakeTasks()


chat = pet_chat.PetChat(FakePet())
print('--- PetChat ---')
r1 = chat.handle('今天好累啊')
print('闲聊 ->', r1)
print('history:', len(chat.history))

# 办事类必须仍然走规则，不发给模型
before = len(GOT)
r2 = chat.handle('提醒我明天上午十点交周报')
print('提醒 ->', r2)
print('规则命中时是否发给模型:', len(GOT) - before, '（应为 0）')

r3 = chat.handle('现在几点')
print('问时间 ->', r3)
print('是否发模型:', len(GOT) - before, '（应为 0）')

before = len(GOT)
r4 = chat.handle('你觉得我该不该换个键盘')
print('开放问答 ->', r4, '| 走模型:', len(GOT) - before)

r5 = chat.handle('   ')
print('空输入 ->', repr(r5))

# 关掉模型：回到规则话术
chat2 = pet_chat.PetChat(FakePet())
chat2.pet.cfg = {'llm': dict(CFG, on=False)}
before = len(GOT)
r6 = chat2.handle('今天好累啊')
print('关模型后 ->', r6, '| 未联网:', len(GOT) - before == 0)

srv.shutdown()
print('DONE')
