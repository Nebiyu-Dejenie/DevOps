"""Smallest useful service: /health, / and a clean stop. Start: PORT=8080 python3 app.py  (real projects: gunicorn or uvicorn)"""
import os, signal, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class App(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/slow": time.sleep(1.5)
        b = b'{"runtime":"python","status":"ok"}\n'
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
s = ThreadingHTTPServer((os.getenv("BIND", "127.0.0.1"), int(os.getenv("PORT", "8080"))), App); s.daemon_threads = False
signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=s.shutdown).start())
print("started on port", s.server_port, flush=True); s.serve_forever(); s.server_close(); print("stopped cleanly")
