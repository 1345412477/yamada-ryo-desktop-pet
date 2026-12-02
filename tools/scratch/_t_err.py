# -*- coding: utf-8 -*-
"""模拟各种接口错误码，确认提示是人话。"""
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

MODE = {'code': 402}
BODIES = {
    402: {"error": {"message": "Insufficient Balance", "type": "unknown_error"}},
    401: {"error": {"message": "Authentication Fails", "type": "authentication_error"}},
    400: {"error": {"message": "Model Not Exist", "type": "invalid_request_error"}},
    422: {"error": {"message": "Unprocessable Entity: max_tokens too large"}},
}


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0))
        self.rfile.read(n)
        code = MODE['code']
        b = json.dumps(BODIES.get(code, {"error": {"message": "?"}})).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


srv = HTTPServer(('127.0.0.1', 18111), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()

sys.path.insert(0, r'E:\WorkBuddy\2026-11-19-09-50-35')
import pet_llm

CFG = {'on': True, 'base': 'http://127.0.0.1:18111/v1', 'model': 'm', 'key': 'k'}
for c in (402, 401, 400, 422):
    MODE['code'] = c
    ok, msg = pet_llm.ask([{'role': 'user', 'content': 'hi'}], CFG)
    print('%d -> %s' % (c, msg))

srv.shutdown()
