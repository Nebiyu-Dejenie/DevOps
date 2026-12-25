#!/usr/bin/env python3
"""A fictional partner bank. MODE=ok|reject|timeout|error, PORT=8086. It answers POST with a status."""
import json, os, time
from http.server import BaseHTTPRequestHandler, HTTPServer

class Partner(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0)); mode = os.getenv("MODE", "ok")
        if mode == "timeout": time.sleep(4)            # the partner may still complete the payment
        body = json.dumps({"status": "FAILED" if mode == "reject" else "SUCCESS"}).encode()
        try:
            self.send_response(500 if mode == "error" else 200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        except BrokenPipeError: pass
    def log_message(self, *_): pass

HTTPServer((os.getenv("BIND", "127.0.0.1"), int(os.getenv("PORT", "8086"))), Partner).serve_forever()
