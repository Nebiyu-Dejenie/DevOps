#!/usr/bin/env python3
"""Small web service for release experiments. VERSION=v1 PORT=9101 ERROR_RATE=0.0 python3 app.py"""
import os, random, signal, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
V, RATE = os.getenv("VERSION", "v1"), float(os.getenv("ERROR_RATE", "0"))
class App(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def do_GET(self):
        time.sleep(0.005); bad = self.path != "/health" and random.random() < RATE; body = f"{V}\n".encode()
        self.send_response(500 if bad else 200); self.send_header("X-Version", V); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
class Quiet(ThreadingHTTPServer):
    def handle_error(self, *a): pass                  # closed connections are normal when a client leaves
s = Quiet(("127.0.0.1", int(os.getenv("PORT", "9101"))), App); s.daemon_threads = False
signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=s.shutdown).start()); s.serve_forever(); s.server_close()
