# -*- coding: utf-8 -*-
"""真实 Pet 上跑一遍异步对话：慢接口时先冒「……」，回包后换成正文。"""
import sys, io, os, json, time, threading
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from http.server import BaseHTTPRequestHandler, HTTPServer
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer

DELAY = 1.3
HITS = []


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(n)
        HITS.append(json.loads(body.decode('utf-8')))
        time.sleep(DELAY)
        b = json.dumps({"choices": [{"message": {
            "content": "困就睡。贝斯又不会长腿跑了。"}}]},
            ensure_ascii=False).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


srv = HTTPServer(('127.0.0.1', 18099), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desktop_pet as D

app = QApplication(sys.argv)
pet = D.Pet()
pet.hide()
pet.cfg['llm'] = {'on': True, 'base': 'http://127.0.0.1:18099/v1',
                  'model': 'test-m', 'key': 'k', 'timeout': 10}

said = []
exps = []
pet.say = lambda t, frames=0: said.append(t)
pet.set_expr = lambda e: exps.append(e)
pet.chatbar = None

T0 = time.time()
QTimer.singleShot(200, lambda: pet.chat_say('今天好累'))


def check():
    print('%.1fs said=%r expr=%r' % (time.time() - T0, said, exps), flush=True)
    if len(said) >= 2 or time.time() - T0 > 6:
        print('requests=%d' % len(HITS), flush=True)
        if HITS:
            print('model=%s roles=%s' % (HITS[-1].get('model'),
                  [m['role'] for m in HITS[-1]['messages']]), flush=True)
        print('PASS' if len(said) == 2 and said[0] == '……' else 'CHECK', flush=True)
        srv.shutdown()
        os._exit(0)
    QTimer.singleShot(300, check)


QTimer.singleShot(500, check)
app.exec_()
